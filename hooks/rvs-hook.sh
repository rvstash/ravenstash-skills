#!/bin/sh
# Ravenstash plugin hook for Claude Code (PreToolUse on Bash, and SessionStart).
#
# This shim only decides whether to call rvs. Every routing decision, the
# credential guard, and the session-state report come from
# `rvs integration claude-code hook`, which reads the hook input on stdin and
# prints the hook decision on stdout. rvs 0.19.0 added it. Its guard for Git
# credentials comes with the first stable rvs release that includes rvs code.
#
# The shim:
# - reads the hook input once;
# - for PreToolUse, exits silently when the Bash command has none of the
#   keywords rvs acts on, which saves the rvs start-up on most commands;
# - passes the rvs decision through unchanged when rvs exits 0;
# - never exits 2, which Claude Code treats as "block": a missing rvs, an rvs
#   without that command, or any rvs failure becomes one warning on standard
#   error and no decision.
#
# It reads no credential, makes no network call, and stores nothing.

MIN_RVS_VERSION=0.24.0

# Install and launcher keywords, then the credential-guard keywords, in lower
# case: the command is lowercased before the search, as rvs compares tool names
# without case (`PIP.EXE` on Windows). A command without any of them cannot get
# a decision from rvs. `rvs` also matches the Ravenstash Git hosts and Git
# tokens; `credential` matches `git credential` and the rvs credential files,
# and `git_trace` the git trace variables.
KEYWORDS="pip uv npm npx pnpm pnpx yarn bun poetry pipx mvn gradle build
cargo dotnet nuget composer
rvs ravenstash credential git_trace netrc pass secret-tool security"

warn() {
    printf 'Ravenstash plugin: %s\n' "$1" >&2
}

# Print the SessionStart context used when rvs cannot report the session state.
# The text is fixed, so it needs no JSON escaping.
session_unknown() {
    printf '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"Ravenstash CLI session for the selected profile: unknown. %s"}}\n' "$1"
}

payload=$(cat)

event=pre_tool_use
unchecked="this command was not checked"
case $payload in
    *'"hook_event_name":"SessionStart"'* | *'"hook_event_name": "SessionStart"'*)
        event=session_start
        unchecked="the Ravenstash session state is unknown"
        ;;
esac

if [ "$event" = pre_tool_use ]; then
    # Look only at the text from the tool input onwards: the command is inside
    # it, and the working directory or transcript path that usually comes first
    # cannot then trigger the slow path. Without that key, the whole input is
    # searched, which can only call rvs more often, never less.
    command_part=$(printf '%s' "${payload#*\"tool_input\":}" | tr '[:upper:]' '[:lower:]')
    found=
    for keyword in $KEYWORDS; do
        case $command_part in
            *"$keyword"*)
                found=1
                break
                ;;
        esac
    done
    # `go` is a part of many words, so it counts only as a word of its own. A new
    # line in the command is the two characters `\n` in the JSON text.
    case $command_part in
        *[!a-z0-9]go[[:space:]]* | *'\ngo '* | *[!a-z0-9]go.exe*) found=1 ;;
    esac
    if [ -z "$found" ]; then
        exit 0
    fi
fi

if ! command -v rvs >/dev/null 2>&1; then
    warn "rvs was not found on PATH, so $unchecked. Install rvs $MIN_RVS_VERSION or later."
    if [ "$event" = session_start ]; then
        session_unknown "rvs is not installed or not on PATH; the Ravenstash plugin needs rvs $MIN_RVS_VERSION or later to report it."
    fi
    exit 0
fi

err_file=$(mktemp 2>/dev/null) || err_file=
trap 'if [ -n "$err_file" ]; then rm -f "$err_file"; fi' EXIT

# The trailing ".STATUS" keeps any trailing newlines of the decision intact.
output=$(
    printf '%s\n' "$payload" |
        rvs integration claude-code hook 2>"${err_file:-/dev/null}"
    printf '.%s' "$?"
)
status=${output##*.}
output=${output%.*}

if [ "$status" = 0 ]; then
    if [ -n "$err_file" ] && [ -s "$err_file" ]; then
        cat "$err_file" >&2
    fi
    printf '%s' "$output"
    exit 0
fi

if [ "$status" = 2 ]; then
    # Typer's usage error: this rvs has no `rvs integration claude-code hook`.
    warn "this rvs release has no 'rvs integration claude-code hook' (exit status 2), so $unchecked. Update rvs to $MIN_RVS_VERSION or later."
    if [ "$event" = session_start ]; then
        session_unknown "The installed rvs is older than $MIN_RVS_VERSION; the Ravenstash plugin needs rvs $MIN_RVS_VERSION or later to report it."
    fi
else
    warn "'rvs integration claude-code hook' failed with exit status $status, so $unchecked."
    if [ "$event" = session_start ]; then
        session_unknown "rvs could not report it (exit status $status)."
    fi
fi
exit 0
