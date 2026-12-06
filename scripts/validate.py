#!/usr/bin/env python3
"""Validate the Ravenstash Agent Skills and Claude Code plugin.

The checks need no third-party dependencies. When `claude` or `shellcheck` is
on PATH, the script also runs `claude plugin validate --strict` and shellcheck.
CI runs shellcheck in its own step but not `claude plugin validate`, so run the
script locally with Claude Code installed before a change to the plugin files.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
PLUGIN_MANIFEST = ROOT / ".claude-plugin" / "plugin.json"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
HOOKS = ROOT / "hooks" / "hooks.json"
HOOK_SCRIPT = ROOT / "hooks" / "rvs-hook.sh"
PLUGIN_EVALS = ROOT / "evals" / "claude-code"
DIRECTORY_PLUGIN = ROOT / "claude-directory"
# What Anthropic's directory accepts from an organization that is not Verified:
# no hooks, scripts, or fields Claude Code does not read besides listing fields.
DIRECTORY_FIELDS = {
    "name", "displayName", "version", "description", "author", "homepage",
    "repository", "license", "keywords", "documentationUrl", "supportUrl",
    "privacyPolicyUrl", "termsOfServiceUrl",
}
DIRECTORY_ENTRIES = {".claude-plugin", "skills", "README.md", "LICENSE"}
# Copies of the repository root kept identical by scripts/sync_directory_plugin.py.
DIRECTORY_COPIES = {
    "skills": "skills",
    "LICENSE": "LICENSE",
    ".claude-plugin/icon.png": ".claude-plugin/icon.png",
}
# A downloaded script piped into a shell, which Anthropic's directory refuses
# unless both its version and a checksum are pinned. Link to the install page.
INSTALLER_RE = re.compile(
    r"(?i)\b(?:curl|wget|irm|iwr|invoke-(?:restmethod|webrequest))\b[^\n]*\|\s*(?:\w+=\S*\s+)*(?:ba|z|da)?sh\b"
    r"|\|\s*iex\b|\binstall\.(?:sh|ps1)\b"
)
DOWNLOAD_AND_RUN_RE = re.compile(r"(?i)\|\s*(?:ba|z)?sh\b|\|\s*iex\b|\b(?:npx|uvx|pipx|bunx|dlx)\b")
ROUTING_OPTION = "artifacts_install_routing"
ROUTING_MODES = ["redirect", "rewrite", "advise", "off"]
# Top-level plugin.json fields this repository uses; `claude plugin validate`
# knows the full list.
PLUGIN_FIELDS = {
    "name", "displayName", "version", "description", "author", "homepage",
    "repository", "license", "keywords", "documentationUrl", "supportUrl",
    "privacyPolicyUrl", "termsOfServiceUrl", "network", "experimental", "userConfig",
}
USER_CONFIG_FIELDS = {
    "type", "title", "description", "required", "default", "options",
    "multiple", "sensitive", "min", "max",
}
PROMPT_FIELDS = {
    "schema_version", "name", "description", "tags", "plugins", "runs",
    "expected_outcome", "model", "max_turns", "timeout_seconds", "allowed_tools",
    "disallowed_tools", "append_system_prompt", "env",
}
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
WEB_APP_ONLY = "the operation is managed in the Ravenstash web app"
REMOVED_COMMANDS = {
    "rvs account use": "use `rvs account switch` with supported rvs releases",
    "rvs art repo set-default": "use `rvs art select` or a one-shot `--target`",
    "rvs art repo rename": WEB_APP_ONLY,
    "rvs art repo delete": WEB_APP_ONLY,
    "rvs art repo upstream add": WEB_APP_ONLY,
    "rvs art repo upstream update": WEB_APP_ONLY,
    "rvs art repo upstream remove": WEB_APP_ONLY,
    "rvs art mirror set-age": WEB_APP_ONLY,
    "rvs art mirror delete": WEB_APP_ONLY,
    "rvs art package delete": WEB_APP_ONLY,
}


def scalar(frontmatter: str, key: str) -> str | None:
    match = re.search(rf"(?m)^\s*{re.escape(key)}:\s*(.+?)\s*$", frontmatter)
    if not match:
        return None
    value = match.group(1).strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        value = value[1:-1]
    return value


def frontmatter(path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        raise ValueError("must begin with YAML frontmatter")
    closing = content.find("\n---\n", 4)
    if closing == -1:
        raise ValueError("frontmatter is not closed")
    return content[4:closing]


def validate_links(path: Path, errors: list[str]) -> None:
    content = path.read_text(encoding="utf-8")
    for target in MARKDOWN_LINK_RE.findall(content):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean_target = target.split("#", 1)[0]
        if clean_target and not (path.parent / clean_target).resolve().exists():
            errors.append(f"{path.relative_to(ROOT)}: missing link target {target}")


def validate_released_commands(path: Path, errors: list[str]) -> None:
    content = path.read_text(encoding="utf-8")
    for command, guidance in REMOVED_COMMANDS.items():
        # A hyphenated continuation is a different command (`delete-version`).
        if re.search(rf"{re.escape(command)}(?![\w-])", content):
            errors.append(f"{path.relative_to(ROOT)}: removed command `{command}`; {guidance}")


def validate_openai_yaml(skill_dir: Path, name: str, errors: list[str]) -> None:
    path = skill_dir / "agents" / "openai.yaml"
    if not path.is_file():
        return
    content = path.read_text(encoding="utf-8")
    prompt = re.search(r'(?m)^\s+default_prompt:\s*"([^"]+)"\s*$', content)
    if not prompt or f"${name}" not in prompt.group(1):
        errors.append(f"{path.relative_to(ROOT)}: default_prompt must mention ${name}")
    short = re.search(r'(?m)^\s+short_description:\s*"([^"]+)"\s*$', content)
    if not short or not 25 <= len(short.group(1)) <= 64:
        errors.append(
            f"{path.relative_to(ROOT)}: short_description must be 25-64 characters"
        )


def validate_skills(errors: list[str]) -> tuple[set[str], str | None]:
    names: set[str] = set()
    versions: dict[str, str] = {}
    compatibilities: dict[str, str] = {}
    for skill_dir in sorted(path for path in SKILLS.iterdir() if path.is_dir()):
        path = skill_dir / "SKILL.md"
        if not path.is_file():
            errors.append(f"{skill_dir.relative_to(ROOT)}: missing SKILL.md")
            continue
        content = path.read_text(encoding="utf-8")
        if "[TODO" in content:
            errors.append(f"{path.relative_to(ROOT)}: unfinished scaffold marker")
        try:
            metadata = frontmatter(path)
        except ValueError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
            continue
        name = scalar(metadata, "name")
        description = scalar(metadata, "description")
        license_name = scalar(metadata, "license")
        version = scalar(metadata, "version")
        compatibility = scalar(metadata, "ravenstash-rvs-compatibility")
        if not name or not NAME_RE.fullmatch(name) or not 1 <= len(name) <= 64:
            errors.append(f"{path.relative_to(ROOT)}: invalid name")
            continue
        if name != skill_dir.name:
            errors.append(f"{path.relative_to(ROOT)}: name must match parent directory")
        if name in names:
            errors.append(f"{path.relative_to(ROOT)}: duplicate skill name {name}")
        names.add(name)
        if not description or not 1 <= len(description) <= 1024:
            errors.append(f"{path.relative_to(ROOT)}: invalid description length")
        if license_name != "MIT":
            errors.append(f"{path.relative_to(ROOT)}: license must be MIT")
        if not version or not SEMVER_RE.fullmatch(version):
            errors.append(f"{path.relative_to(ROOT)}: metadata.version must be semantic")
        else:
            versions[name] = version
        if not compatibility:
            errors.append(
                f"{path.relative_to(ROOT)}: missing ravenstash-rvs-compatibility"
            )
        else:
            compatibilities[name] = compatibility
        validate_links(path, errors)
        validate_released_commands(path, errors)
        validate_openai_yaml(skill_dir, name, errors)
        for reference in sorted((skill_dir / "references").glob("*.md")):
            validate_links(reference, errors)
            validate_released_commands(reference, errors)
    if len(set(versions.values())) > 1:
        errors.append(f"skills: inconsistent metadata.version values: {versions}")
    if len(set(compatibilities.values())) > 1:
        errors.append(
            "skills: inconsistent ravenstash-rvs-compatibility values: "
            f"{compatibilities}"
        )
    release = next(iter(versions.values())) if len(set(versions.values())) == 1 else None
    return names, release


def validate_evals(skill_names: set[str], errors: list[str]) -> None:
    path = ROOT / "evals" / "cases.json"
    try:
        cases = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"evals/cases.json: {exc}")
        return
    if not isinstance(cases, list) or not cases:
        errors.append("evals/cases.json: expected a non-empty array")
        return
    ids: set[str] = set()
    for index, case in enumerate(cases):
        label = f"evals/cases.json[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{label}: expected object")
            continue
        case_id = case.get("id")
        if not isinstance(case_id, str) or not NAME_RE.fullmatch(case_id):
            errors.append(f"{label}: invalid id")
        elif case_id in ids:
            errors.append(f"{label}: duplicate id {case_id}")
        else:
            ids.add(case_id)
        if case.get("expected_skill") not in skill_names:
            errors.append(f"{label}: unknown expected_skill")
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            errors.append(f"{label}: prompt is required")
        for field in ("expected_behaviors", "prohibited_behaviors"):
            value = case.get(field)
            if not isinstance(value, list) or not value or not all(
                isinstance(item, str) and item.strip() for item in value
            ):
                errors.append(f"{label}: {field} must be a non-empty string array")
        requires = case.get("requires", ["none"])
        if not isinstance(requires, list) or not requires or not all(
            isinstance(item, str) and item.strip() for item in requires
        ):
            errors.append(f"{label}: requires, when present, must be a non-empty string array")


def load_json(path: Path, errors: list[str]) -> dict | None:
    label = path.relative_to(ROOT)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{label}: {exc}")
        return None
    if not isinstance(value, dict):
        errors.append(f"{label}: expected a JSON object")
        return None
    return value


def minimum_rvs_version(errors: list[str]) -> str | None:
    match = re.search(r"(?m)^MIN_RVS_VERSION=(\d+\.\d+\.\d+)$", HOOK_SCRIPT.read_text("utf-8"))
    if not match:
        errors.append("hooks/rvs-hook.sh: MIN_RVS_VERSION is missing")
        return None
    return match.group(1)


def validate_plugin(release: str | None, errors: list[str]) -> None:
    """Check the plugin files for the rules this repository relies on.

    `claude plugin validate --strict` remains the authoritative schema check;
    these checks keep the release, mode names, and minimum rvs consistent.
    """
    manifest = load_json(PLUGIN_MANIFEST, errors)
    marketplace = load_json(MARKETPLACE, errors)
    hooks = load_json(HOOKS, errors)
    minimum = minimum_rvs_version(errors)
    if manifest is not None:
        label = "plugin.json"
        for field in sorted(set(manifest) - PLUGIN_FIELDS):
            errors.append(f"{label}: unexpected field {field}")
        hosts = (manifest.get("network") or {}).get("hosts")
        if "network" in manifest and not (
            isinstance(hosts, list) and hosts and all(isinstance(host, str) and host for host in hosts)
        ):
            errors.append(f"{label}: network.hosts must be a non-empty list of host names")
        if manifest.get("name") != "ravenstash":
            errors.append(f"{label}: name must be ravenstash")
        if manifest.get("version") != release:
            errors.append(f"{label}: version must equal the skills' metadata.version {release}")
        if manifest.get("license") != "MIT":
            errors.append(f"{label}: license must be MIT")
        if not isinstance(manifest.get("author"), dict) or not manifest["author"].get("name"):
            errors.append(f"{label}: author.name is required")
        for field in ("homepage", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            value = manifest.get(field)
            if value is not None and not (isinstance(value, str) and value.startswith("https://")):
                errors.append(f"{label}: {field} must be an https:// URL")
        description = manifest.get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"{label}: description is required")
        elif minimum and f"rvs {minimum} or later" not in description:
            errors.append(f"{label}: description must state the minimum rvs {minimum}")
        options = manifest.get("userConfig")
        if not isinstance(options, dict) or set(options) != {ROUTING_OPTION}:
            errors.append(f"{label}: userConfig must declare only {ROUTING_OPTION}")
        else:
            option = options[ROUTING_OPTION]
            for field in sorted(set(option) - USER_CONFIG_FIELDS):
                errors.append(f"{label}: userConfig.{ROUTING_OPTION} has unknown field {field}")
            for field in ("type", "title", "description"):
                if not option.get(field):
                    errors.append(f"{label}: userConfig.{ROUTING_OPTION}.{field} is required")
            if option.get("type") != "string":
                errors.append(f"{label}: userConfig.{ROUTING_OPTION}.type must be string")
            if option.get("options") != ROUTING_MODES:
                errors.append(f"{label}: userConfig.{ROUTING_OPTION}.options must be {ROUTING_MODES}")
            if option.get("default") != "redirect":
                errors.append(f"{label}: userConfig.{ROUTING_OPTION}.default must be redirect")
        evals = manifest.get("experimental", {}).get("evals")
        if evals != PLUGIN_EVALS.relative_to(ROOT).as_posix():
            errors.append(f"{label}: experimental.evals must name {PLUGIN_EVALS.relative_to(ROOT)}")
    if marketplace is not None:
        label = "marketplace.json"
        if marketplace.get("name") != "ravenstash-plugins":
            errors.append(f"{label}: name must be ravenstash-plugins")
        if not isinstance(marketplace.get("owner"), dict) or not marketplace["owner"].get("name"):
            errors.append(f"{label}: owner.name is required")
        plugins = marketplace.get("plugins")
        if not isinstance(plugins, list) or len(plugins) != 1:
            errors.append(f"{label}: expected exactly one plugin entry")
        else:
            entry = plugins[0]
            if manifest is not None and entry.get("name") != manifest.get("name"):
                errors.append(f"{label}: the plugin entry name must match plugin.json")
            if entry.get("source") != "./":
                errors.append(f"{label}: the plugin source must be ./")
            if minimum and f"rvs {minimum} or later" not in entry.get("description", ""):
                errors.append(f"{label}: the plugin description must state the minimum rvs {minimum}")
    if hooks is not None:
        validate_hooks(hooks, errors)
    if minimum:
        readme = (ROOT / "README.md").read_text("utf-8")
        if f"rvs` {minimum}" not in readme and f"rvs {minimum}" not in readme:
            errors.append(f"README.md: must state the minimum rvs {minimum}")


def validate_hooks(hooks: dict, errors: list[str]) -> None:
    label = "hooks/hooks.json"
    events = hooks.get("hooks")
    if not isinstance(events, dict) or set(events) != {"PreToolUse", "SessionStart"}:
        errors.append(f"{label}: expected a hooks object with PreToolUse and SessionStart")
        return
    expected_command = 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/rvs-hook.sh"'
    for event, groups in events.items():
        if not isinstance(groups, list) or len(groups) != 1:
            errors.append(f"{label}: {event} must have one matcher group")
            continue
        group = groups[0]
        if event == "PreToolUse" and group.get("matcher") != "Bash":
            errors.append(f"{label}: PreToolUse must match Bash")
        handlers = group.get("hooks")
        if not isinstance(handlers, list) or len(handlers) != 1:
            errors.append(f"{label}: {event} must run one handler")
            continue
        handler = handlers[0]
        # Shell form, so Claude Code on Windows runs it in Git Bash: exec form
        # needs `sh` on the Windows PATH, which Git for Windows does not add.
        # The quoted placeholder survives spaces, and `sh` needs no executable bit.
        if handler.get("type") != "command" or handler.get("command") != expected_command:
            errors.append(f"{label}: {event} command must be {expected_command}")
        if "args" in handler or "shell" in handler:
            errors.append(f"{label}: {event} must use shell form with the default shell")
        if handler.get("timeout") != 10:
            errors.append(f"{label}: {event} timeout must be 10 seconds")
        if "onFailure" in handler:
            errors.append(f"{label}: {event} must not block when the hook fails")


def frontmatter_keys(path: Path, errors: list[str]) -> dict[str, str]:
    try:
        block = frontmatter(path)
    except ValueError as exc:
        errors.append(f"{path.relative_to(ROOT)}: {exc}")
        return {}
    return {
        match.group(1): match.group(2).strip()
        for match in re.finditer(r"(?m)^([A-Za-z_]+):\s*(.*)$", block)
    }


def validate_plugin_evals(errors: list[str]) -> None:
    """Check the `claude plugin eval` suite's layout; running it costs model calls."""
    cases = sorted(path.parent for path in PLUGIN_EVALS.glob("*/prompt.md"))
    if not cases:
        errors.append(f"{PLUGIN_EVALS.relative_to(ROOT)}: no cases")
    for case in cases:
        label = case.relative_to(ROOT)
        if not NAME_RE.fullmatch(case.name):
            errors.append(f"{label}: case directory names are lowercase and hyphenated")
        prompt = frontmatter_keys(case / "prompt.md", errors)
        for key in sorted(set(prompt) - PROMPT_FIELDS):
            errors.append(f"{label}/prompt.md: unknown field {key}")
        graders = sorted((case / "graders").glob("*.md"))
        if not graders:
            errors.append(f"{label}: needs at least one grader")
        for grader in graders:
            fields = frontmatter_keys(grader, errors)
            if fields.get("type") not in GRADER_TYPES:
                errors.append(f"{grader.relative_to(ROOT)}: unknown grader type")
            pattern = fields.get("input_match") or fields.get("pattern")
            if pattern:
                try:
                    re.compile(pattern.strip("'"))
                except re.error as exc:
                    errors.append(f"{grader.relative_to(ROOT)}: invalid regex: {exc}")
        case_yaml = case / "case.yaml"
        if case_yaml.is_file():
            text = case_yaml.read_text("utf-8")
            if f"name: {case.name}\n" not in text or 'schema_version: "1.1"' not in text:
                errors.append(f"{case_yaml.relative_to(ROOT)}: needs schema_version 1.1 and its name")
            script = re.search(r"(?m)^\s+scaffold_script:\s*(\S+)$", text)
            if script and not (case / script.group(1)).is_file():
                errors.append(f"{case_yaml.relative_to(ROOT)}: missing {script.group(1)}")


def tree_files(path: Path) -> dict[str, bytes]:
    if path.is_file():
        return {"": path.read_bytes()}
    if not path.is_dir():
        return {}
    return {
        file.relative_to(path).as_posix(): file.read_bytes()
        for file in sorted(path.rglob("*"))
        if file.is_file() and "__pycache__" not in file.parts and file.name != ".DS_Store"
    }


def validate_directory_plugin(release: str | None, errors: list[str]) -> None:
    """Check the skills-only plugin folder submitted to Anthropic's directory."""
    label = DIRECTORY_PLUGIN.relative_to(ROOT).as_posix()
    if not DIRECTORY_PLUGIN.is_dir():
        errors.append(f"{label}: missing")
        return
    for entry in sorted(path.name for path in DIRECTORY_PLUGIN.iterdir()):
        if entry not in DIRECTORY_ENTRIES:
            errors.append(f"{label}: unexpected entry {entry}; the directory plugin holds only skills")
    plugin_dir = DIRECTORY_PLUGIN / ".claude-plugin"
    if plugin_dir.is_dir():
        for entry in sorted(path.name for path in plugin_dir.iterdir()):
            if entry not in {"plugin.json", "icon.png"}:
                errors.append(f"{label}/.claude-plugin: unexpected entry {entry}")
    for source, target in DIRECTORY_COPIES.items():
        if tree_files(ROOT / source) != tree_files(DIRECTORY_PLUGIN / target):
            errors.append(
                f"{label}/{target} differs from {source}; run python3 scripts/sync_directory_plugin.py"
            )
    manifest = load_json(plugin_dir / "plugin.json", errors)
    root_manifest = load_json(PLUGIN_MANIFEST, errors)
    if manifest is not None:
        for field in sorted(set(manifest) - DIRECTORY_FIELDS):
            errors.append(f"{label}/.claude-plugin/plugin.json: field {field} is not accepted by the directory")
        if manifest.get("name") != "ravenstash":
            errors.append(f"{label}/.claude-plugin/plugin.json: name must be ravenstash")
        if manifest.get("version") != release:
            errors.append(f"{label}/.claude-plugin/plugin.json: version must equal the skills release {release}")
        if root_manifest is not None:
            for field in ("author", "repository", "license", "privacyPolicyUrl", "termsOfServiceUrl"):
                if manifest.get(field) != root_manifest.get(field):
                    errors.append(f"{label}/.claude-plugin/plugin.json: {field} must match .claude-plugin/plugin.json")
    for path in sorted((ROOT / "skills").rglob("*")):
        if path.is_file() and path.suffix in {".md", ".yaml", ".json"}:
            text = path.read_text(encoding="utf-8")
            # Join backslash-continued lines so a split command is still seen.
            for line in text.replace("\\\n", " ").splitlines():
                if INSTALLER_RE.search(line):
                    errors.append(
                        f"{path.relative_to(ROOT).as_posix()}: link to the installation "
                        f"instructions instead of an installer command: {line.strip()}"
                    )
    readme = DIRECTORY_PLUGIN / "README.md"
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        if len(prose.split()) < 40:
            errors.append(f"{label}/README.md: the directory needs at least 40 words outside code blocks")
        if "```" in text or DOWNLOAD_AND_RUN_RE.search(text):
            errors.append(
                f"{label}/README.md: link to installation instructions instead of showing commands"
            )
        validate_links(readme, errors)


def run_tool(command: list[str], label: str, errors: list[str]) -> None:
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        output = (result.stdout + result.stderr).strip()
        errors.append(f"{label} failed:\n{output}")


def run_optional_tools(errors: list[str]) -> list[str]:
    notes = []
    run_tool([sys.executable, "tests/test_rvs_hook.py"], "hook shim tests", errors)
    if shutil.which("shellcheck"):
        run_tool(["shellcheck", "-s", "sh", str(HOOK_SCRIPT.relative_to(ROOT))], "shellcheck", errors)
    else:
        notes.append("shellcheck not found; skipped the hook script lint")
    if shutil.which("claude"):
        run_tool(["claude", "plugin", "validate", ".", "--strict"], "claude plugin validate .", errors)
        run_tool(
            ["claude", "plugin", "validate", ".claude-plugin/plugin.json", "--strict"],
            "claude plugin validate .claude-plugin/plugin.json",
            errors,
        )
        run_tool(
            ["claude", "plugin", "validate", DIRECTORY_PLUGIN.relative_to(ROOT).as_posix(), "--strict"],
            "claude plugin validate claude-directory",
            errors,
        )
    else:
        notes.append("claude not found; skipped `claude plugin validate . --strict`")
    return notes


def main() -> int:
    errors: list[str] = []
    skill_names, release = validate_skills(errors)
    validate_evals(skill_names, errors)
    validate_plugin(release, errors)
    validate_directory_plugin(release, errors)
    validate_plugin_evals(errors)
    notes = run_optional_tools(errors)
    for note in notes:
        print(f"NOTE: {note}", file=sys.stderr)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        f"Validated {len(skill_names)} skills, the behavioral eval catalog, "
        "the Claude Code plugin, its hook shim, and the directory plugin."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
