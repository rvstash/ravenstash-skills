#!/usr/bin/env python3
"""Check documented rvs commands and options against the installed rvs."""

import os
import re
import shlex
import subprocess
import sys
from functools import cache
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# rvs passes everything except its own --rvs-* options to these native tools.
NATIVE_TOOLS = {
    *("cargo", "composer", "docker", "dotnet", "go", "helm", "mvn", "npm", "oras", "pip"),
    *("pnpm", "python", "twine", "uv"),
}
SHELL_FENCES = {"", "bash", "console", "sh", "shell", "yaml", "yml"}
TEXT_SUFFIXES = {".md", ".yml", ".yaml"}
FENCE = re.compile(r"^\s*(```|~~~)\s*([\w-]*)")
CI_KEYS = re.compile(r"^\s*-?\s*(run|script|before_script|after_script):", re.MULTILINE)
YAML_NAME = re.compile(r"^\s*-?\s*name:")
INVOCATION = re.compile(r"(?:^|[\s(|;&`])rvs\s+([^|;&`)#\n]+)")
HELP_ENVIRONMENT = {**os.environ, "COLUMNS": "200", "NO_COLOR": "1", "TERM": "dumb"}
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
# Commands and options that the examples may show before the pinned rvs has
# them, with the first release that has them. They are skipped while the
# installed rvs is older and checked like everything else from that release on,
# so raising the pin makes them strict again. Remove an entry once the pin has
# passed it. A key is a command path without `rvs` ("auth ci") or an option.
FIRST_RELEASE: dict[str, tuple[int, int, int]] = {}
# Commands that no stable rvs release has yet, such as Ravenstash Code's: they
# are always skipped. Move each to FIRST_RELEASE with its release when it ships.
UNRELEASED: frozenset[str] = frozenset(
    {
        *("code", "auth setup-git", "ssh-key", "gpg-key"),
        *("cargo", "composer", "dotnet", "go", "art package publish"),
    }
)


def command_lines(path: Path) -> list[tuple[int, str]]:
    """Return shell and YAML lines, joining backslash continuations."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    selected: list[tuple[int, str]] = []
    if path.suffix != ".md" and not CI_KEYS.search(text):
        # Only CI definitions run commands; other YAML is metadata or prose.
        return []
    if path.suffix == ".md":
        language = None
        for number, line in enumerate(lines, 1):
            fence = FENCE.match(line)
            if fence:
                language = None if language is not None else fence.group(2).lower()
                continue
            if language in SHELL_FENCES:
                selected.append((number, line))
    else:
        selected = [
            (number, line) for number, line in enumerate(lines, 1) if not YAML_NAME.match(line)
        ]

    joined: list[tuple[int, str]] = []
    pending = ""
    start = 0
    for number, line in selected:
        if not pending:
            start = number
        stripped = line.rstrip()
        if stripped.endswith("\\"):
            pending += stripped[:-1] + " "
            continue
        joined.append((start, pending + line))
        pending = ""
    if pending:
        joined.append((start, pending))
    return [(number, line) for number, line in joined if not line.lstrip().startswith("#")]


@cache
def help_text(arguments: tuple[str, ...]) -> str | None:
    result = subprocess.run(
        ["rvs", *arguments, "--help"],
        capture_output=True,
        env=HELP_ENVIRONMENT,
        text=True,
        check=False,
    )
    return result.stdout if result.returncode == 0 else None


@cache
def installed_version() -> tuple[int, ...]:
    result = subprocess.run(["rvs", "--version"], capture_output=True, text=True, check=False)
    match = VERSION.search(result.stdout)
    return tuple(int(part) for part in match.groups()) if match else (0, 0, 0)


def not_released(name: str) -> bool:
    if name in UNRELEASED:
        return True
    release = FIRST_RELEASE.get(name)
    return release is not None and installed_version() < release


def first_release(name: str) -> str:
    """The first release that has *name*, as the skip notice shows it."""
    release = FIRST_RELEASE.get(name)
    return "no stable release yet" if release is None else ".".join(map(str, release))


def check_invocation(arguments: list[str], skipped: set[str]) -> list[str]:
    global_options = []
    while arguments and arguments[0].startswith("-"):
        global_options.append(arguments.pop(0))
    errors = [
        f"`rvs` has no {option} global option"
        for option in global_options
        if not re.search(rf"(?<![\w-]){re.escape(option)}(?![\w-])", help_text(()) or "")
    ]
    if not arguments:
        return errors
    command = arguments[0]
    if not_released(command):
        skipped.add(f"rvs {command}")
        return errors
    if command in NATIVE_TOOLS:
        options = [argument for argument in arguments if argument.startswith("--rvs-")]
        help_path = (command,)
    else:
        positional = []
        for argument in arguments:
            if argument.startswith("-"):
                break
            positional.append(argument)
        options = [argument for argument in arguments if argument.startswith("--")]
        help_path = tuple(positional)
        for length in range(2, len(help_path) + 1):
            name = " ".join(help_path[:length])
            if not_released(name):
                skipped.add(f"rvs {name}")
                return errors

    command_help = help_text(help_path)
    if command_help is None:
        return [f"`rvs {' '.join(help_path)}` is not an rvs command"]
    known = command_help + (help_text(()) or "")
    for option in options:
        name = option.split("=", 1)[0]
        if not_released(name):
            skipped.add(name)
            continue
        if not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", known):
            errors.append(f"`rvs {' '.join(help_path)}` has no {name} option")
    return errors


def main() -> int:
    if help_text(()) is None:
        print("rvs is not installed or does not run", file=sys.stderr)
        return 2
    errors: list[str] = []
    skipped: set[str] = set()
    checked = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts or path.suffix not in TEXT_SUFFIXES:
            continue
        for number, line in command_lines(path):
            for match in INVOCATION.finditer(line):
                try:
                    arguments = shlex.split(match.group(1))
                except ValueError:
                    arguments = match.group(1).split()
                if not arguments:
                    continue
                checked += 1
                for error in check_invocation(arguments, skipped):
                    errors.append(f"{path.relative_to(ROOT)}:{number}: {error}")
    if errors:
        print("\n".join(errors))
        return 1
    version = subprocess.run(["rvs", "--version"], capture_output=True, text=True, check=False)
    print(f"Checked {checked} rvs invocations against {version.stdout.strip()}.")
    if skipped:
        print(
            "Not checked until the installed rvs has them: "
            + ", ".join(
                f"{name} ({first_release(name.removeprefix('rvs '))})"
                for name in sorted(skipped)
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
