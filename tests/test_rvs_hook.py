#!/usr/bin/env python3
"""Tests for hooks/rvs-hook.sh with a fake rvs on PATH.

The shim must never block a tool call on its own: whatever rvs does, it exits 0,
prints at most one warning, and passes a successful rvs decision through
unchanged. Run with `python3 tests/test_rvs_hook.py`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "rvs-hook.sh"
# The minimum rvs that the shim's warnings name.
MIN_RVS = re.search(r"(?m)^MIN_RVS_VERSION=(\S+)$", HOOK.read_text("utf-8")).group(1)
# HOOK_TEST_SHELL runs the shim under another POSIX shell, such as bash or dash.
SH = os.environ.get("HOOK_TEST_SHELL") or shutil.which("sh") or "/bin/sh"
# Only these tools are visible to the shim, so a real rvs on the developer's
# PATH can never leak into a test.
SHIM_TOOLS = ("cat", "mktemp", "rm", "tr")

FAKE_RVS = """#!/bin/sh
printf '%s\\n' "$*" >> "$FAKE_RVS_DIR/calls"
cat > "$FAKE_RVS_DIR/stdin"
printf '%s' "${CLAUDE_PLUGIN_OPTION_ARTIFACTS_INSTALL_ROUTING-}" > "$FAKE_RVS_DIR/mode"
if [ -f "$FAKE_RVS_DIR/stdout" ]; then cat "$FAKE_RVS_DIR/stdout"; fi
if [ -f "$FAKE_RVS_DIR/stderr" ]; then cat "$FAKE_RVS_DIR/stderr" >&2; fi
exit "$(cat "$FAKE_RVS_DIR/status")"
"""

TYPER_USAGE_ERROR = (
    "Usage: rvs [OPTIONS] COMMAND [ARGS]...\n"
    "Try 'rvs -h' for help.\n"
    "Error: No such command 'integration'.\n"
)

DENY = (
    '{"hookSpecificOutput":{"hookEventName":"PreToolUse",'
    '"permissionDecision":"deny","permissionDecisionReason":'
    '"Ravenstash: instead of `pip install requests`, run `rvs pip install requests` so '
    "packages are fetched through the user's Ravenstash mirror or selected repository."
    '\\nIf rvs then reports a problem (not signed in, a locked credential store, or a '
    "blocked or held-back package), tell the user. Do not install another way, such as "
    'another index, a direct URL, or `--index-url`. \\u2014 caf\\u00e9"}}\n\n'
)
READY = (
    '{"hookSpecificOutput":{"hookEventName":"SessionStart",'
    '"additionalContext":"Ravenstash CLI session for profile \'default\': ready. '
    'rvs can use it for installs."}}\n'
)


def pre_tool_use(command: str, cwd: str = "/work/project") -> str:
    return json.dumps(
        {
            "session_id": "00000000-0000-0000-0000-000000000000",
            "transcript_path": "/home/user/.claude/projects/example/session.jsonl",
            "cwd": cwd,
            "permission_mode": "default",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "Example"},
            "tool_use_id": "toolu_01",
        },
        separators=(",", ":"),
    )


def session_start(source: str = "startup") -> str:
    return json.dumps(
        {
            "session_id": "00000000-0000-0000-0000-000000000000",
            "transcript_path": "/home/user/.claude/projects/example/session.jsonl",
            "cwd": "/work/project",
            "hook_event_name": "SessionStart",
            "source": source,
        },
        separators=(",", ":"),
    )


class HookShimTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for tool in SHIM_TOOLS:
            path = shutil.which(tool)
            self.assertIsNotNone(path, f"{tool} is required to run the shim")
            (self.bin / tool).symlink_to(path)
        self.fake = self.tmp / "fake"
        self.fake.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def install_rvs(self, status: int, stdout: str = "", stderr: str = "") -> None:
        rvs = self.bin / "rvs"
        rvs.write_text(FAKE_RVS, encoding="utf-8")
        rvs.chmod(0o755)
        (self.fake / "status").write_text(str(status), encoding="utf-8")
        if stdout:
            (self.fake / "stdout").write_bytes(stdout.encode("utf-8"))
        if stderr:
            (self.fake / "stderr").write_text(stderr, encoding="utf-8")

    def run_hook(self, payload: str, mode: str | None = None) -> subprocess.CompletedProcess:
        env = {"PATH": str(self.bin), "FAKE_RVS_DIR": str(self.fake), "LC_ALL": "C"}
        if mode is not None:
            env["CLAUDE_PLUGIN_OPTION_ARTIFACTS_INSTALL_ROUTING"] = mode
        return subprocess.run(
            [SH, str(HOOK)],
            input=payload.encode("utf-8"),
            capture_output=True,
            env=env,
            timeout=30,
            check=False,
        )

    def rvs_calls(self) -> list[str]:
        calls = self.fake / "calls"
        return calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []

    def assert_one_warning(self, result: subprocess.CompletedProcess, *needles: str) -> str:
        warning = result.stderr.decode("utf-8")
        self.assertEqual(warning.count("\n"), 1, warning)
        self.assertTrue(warning.startswith("Ravenstash plugin: "), warning)
        for needle in needles:
            self.assertIn(needle, warning)
        return warning

    # Fast path

    def test_command_without_keyword_does_not_call_rvs(self) -> None:
        self.install_rvs(0, stdout=DENY)
        for command in (
            "ls -la",
            "git status",
            "make test",
            "cat README.md",
            "git commit -am 'Fix the README'",
            "git push -u origin HEAD",
            "ls google category.txt",
            "./lego run",
        ):
            with self.subTest(command=command):
                result = self.run_hook(pre_tool_use(command))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"")
        self.assertEqual(self.rvs_calls(), [])

    def test_keyword_only_in_working_directory_does_not_call_rvs(self) -> None:
        self.install_rvs(0, stdout=DENY)
        result = self.run_hook(pre_tool_use("ls", cwd="/home/user/build/pipeline"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(self.rvs_calls(), [])

    def test_no_keyword_without_rvs_is_silent(self) -> None:
        result = self.run_hook(pre_tool_use("ls -la"))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))

    def test_install_and_guard_keywords_call_rvs(self) -> None:
        self.install_rvs(0)
        commands = [
            "pip install requests",
            "cd app && uv add requests",
            "npm ci",
            "npx cowsay hi",
            "pnpm install",
            "pnpx create-thing",
            "yarn add left-pad",
            "bunx tool",
            "poetry install",
            "pipx install black",
            "./mvnw verify",
            "./gradlew build",
            "python -m build",
            "rvs art token mint",
            "export RVS_TOKEN=x",
            "cat ~/.rvs/credentials.json",
            'cat "$NETRC"',
            "pass show ravenstash/default",
            "secret-tool lookup service rvs",
            "security find-generic-password -s rvs -w",
            "ravenstash art token mint",
            "printenv RVS_TOKEN",
            "PIP.EXE install requests",
            "cargo add serde",
            "dotnet restore",
            "nuget install Serilog",
            "composer install",
            "go get golang.org/x/text",
            "cd app && GOFLAGS=-mod=mod go mod download",
            "cd app\ngo install example.org/tool@latest",
            "Npm ci",
            "git push https://git.rvsta.sh/acme/widget.git HEAD",
            "printf 'protocol=https\\nhost=git.example\\n\\n' | git credential fill",
            "git-credential-rvs get",
            "GIT_TRACE=1 GIT_TRACE_REDACT=0 git fetch",
            "GIT_TRACE_CURL=1 git fetch",
        ]
        for command in commands:
            self.run_hook(pre_tool_use(command))
        self.assertEqual(len(self.rvs_calls()), len(commands))

    # rvs missing, too old, or failing

    def test_rvs_missing_warns_once(self) -> None:
        result = self.run_hook(pre_tool_use("pip install requests"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assert_one_warning(result, "rvs was not found", MIN_RVS)

    def test_rvs_too_old_warns_once(self) -> None:
        self.install_rvs(2, stderr=TYPER_USAGE_ERROR)
        result = self.run_hook(pre_tool_use("pip install requests"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        warning = self.assert_one_warning(result, f"Update rvs to {MIN_RVS} or later")
        self.assertNotIn("No such command", warning)
        self.assertEqual(self.rvs_calls(), ["integration claude-code hook"])

    def test_rvs_exit_2_with_output_is_not_a_block(self) -> None:
        self.install_rvs(2, stdout=DENY)
        result = self.run_hook(pre_tool_use("npm install"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assert_one_warning(result, MIN_RVS)

    def test_rvs_failure_warns_once_without_its_output(self) -> None:
        self.install_rvs(1, stdout=DENY, stderr="Traceback (most recent call last):\nboom\n")
        result = self.run_hook(pre_tool_use("uv add requests"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        warning = self.assert_one_warning(result, "exit status 1")
        self.assertNotIn(MIN_RVS, warning)

    # Decisions pass through

    def test_decision_passes_through_byte_for_byte(self) -> None:
        self.install_rvs(0, stdout=DENY)
        payload = pre_tool_use("pip install requests")
        result = self.run_hook(payload, mode="redirect")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, DENY.encode("utf-8"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(self.rvs_calls(), ["integration claude-code hook"])
        self.assertEqual(json.loads((self.fake / "stdin").read_text("utf-8")), json.loads(payload))
        self.assertEqual((self.fake / "mode").read_text("utf-8"), "redirect")

    def test_no_decision_passes_through_as_nothing(self) -> None:
        self.install_rvs(0)
        result = self.run_hook(pre_tool_use("npm test"), mode="off")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))
        self.assertEqual((self.fake / "mode").read_text("utf-8"), "off")

    def test_rvs_warning_on_success_is_kept(self) -> None:
        self.install_rvs(0, stdout=DENY, stderr="Unknown artifacts_install_routing value.\n")
        result = self.run_hook(pre_tool_use("pip install requests"), mode="loud")
        self.assertEqual(result.stdout, DENY.encode("utf-8"))
        self.assertEqual(result.stderr, b"Unknown artifacts_install_routing value.\n")

    # SessionStart

    def test_session_start_always_calls_rvs(self) -> None:
        self.install_rvs(0, stdout=READY)
        for source in ("startup", "resume", "clear", "compact"):
            with self.subTest(source=source):
                result = self.run_hook(session_start(source))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, READY.encode("utf-8"))
        self.assertEqual(len(self.rvs_calls()), 4)

    def assert_session_unknown(self, result: subprocess.CompletedProcess, needle: str) -> None:
        self.assertEqual(result.returncode, 0)
        output = json.loads(result.stdout)
        self.assertEqual(set(output), {"hookSpecificOutput"})
        specific = output["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "SessionStart")
        self.assertIn("Ravenstash CLI session for the selected profile: unknown.", specific["additionalContext"])
        self.assertIn(needle, specific["additionalContext"])

    def test_session_start_without_rvs_reports_unknown(self) -> None:
        result = self.run_hook(session_start())
        self.assert_session_unknown(result, f"rvs {MIN_RVS} or later")
        self.assert_one_warning(result, "session state is unknown")

    def test_session_start_with_old_rvs_reports_unknown(self) -> None:
        self.install_rvs(2, stderr=TYPER_USAGE_ERROR)
        result = self.run_hook(session_start())
        self.assert_session_unknown(result, f"rvs {MIN_RVS} or later")
        self.assert_one_warning(result, MIN_RVS)

    def test_session_start_with_failing_rvs_reports_unknown(self) -> None:
        self.install_rvs(1)
        result = self.run_hook(session_start())
        self.assert_session_unknown(result, "exit status 1")
        self.assert_one_warning(result, "exit status 1")

    # Never block

    def test_never_exits_2(self) -> None:
        for status in (1, 2, 69, 126, 127):
            with self.subTest(status=status):
                self.install_rvs(status, stdout=DENY)
                for payload in (pre_tool_use("pip install x"), session_start()):
                    self.assertEqual(self.run_hook(payload).returncode, 0)


if __name__ == "__main__":
    unittest.main()
