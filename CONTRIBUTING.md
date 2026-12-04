# Contributing

Keep changes focused on one demonstrated Ravenstash workflow, product boundary, or eval gap.

1. Verify the behavior against the released `rvs` command and current public documentation.
2. Update the narrowest `SKILL.md` or reference file that owns the decision.
3. Add or revise an eval case when the change addresses agent routing, command selection, context safety, credentials, or mutation behavior. Behaviors that depend on the Claude Code plugin also get a `claude plugin eval` case under `evals/claude-code/` and `"requires"` in `evals/cases.json`.
4. After changing `skills/`, `LICENSE`, or the plugin icon, run `python3 scripts/sync_directory_plugin.py` to refresh the copies in `claude-directory/`. Run `python3 scripts/validate.py` and `git diff --check`. For a change to `.claude-plugin/`, `hooks/`, or `skills/`, also run `claude plugin validate . --strict`.
5. Describe the compatible `rvs` version and the observable behavior reviewed in the pull request.

The Claude Code plugin's hook is a thin shim: routing decisions belong in `rvs integration claude-code hook` in the [Ravenstash CLI repository](https://github.com/rvstash/ravenstash-cli), not in `hooks/rvs-hook.sh`. A shim change keeps it POSIX `sh`, passes `shellcheck -s sh`, and comes with a test in `tests/test_rvs_hook.py`. A plugin release bumps `.claude-plugin/plugin.json` `version` together with every skill's `metadata.version`.

Do not add generic prompting advice, duplicate public manuals, real account names, credentials, internal environment URLs, or speculative product behavior.
