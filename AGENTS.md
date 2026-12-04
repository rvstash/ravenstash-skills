# AGENTS.md

This file is the complete operating guide for automated contributors to the Ravenstash Agent Skills repository; it relies on nothing outside this repository.

## Agent workflow

- Reviews and investigations are read-only. For implementation, complete the authorized local change and run the smallest relevant verification.
- Do not commit, push, release, or publish unless the user explicitly requests it. Report changed files and verification results.

## Repository role

- This is the canonical source for portable `SKILL.md` workflows that teach AI agents how to use released Ravenstash products and the `rvs` CLI.
- The repository root is also a Claude Code marketplace `ravenstash-plugins` (`.claude-plugin/marketplace.json`) and its single plugin `ravenstash` (`.claude-plugin/plugin.json`, source `./`). The plugin loads `skills/` unchanged and adds `hooks/hooks.json`, which runs `hooks/rvs-hook.sh` for Bash commands and at session start.
- `claude-directory/` is the folder submitted to Anthropic's plugin directory: the same `ravenstash` plugin without the hook, because the directory accepts no hooks, scripts, or other executable files from an organization that is not Verified. It holds only `.claude-plugin/plugin.json` (directory-accepted fields only: no `network`, `experimental`, or `userConfig`), `README.md`, and copies of `skills/`, `LICENSE`, and `.claude-plugin/icon.png`. Run `python3 scripts/sync_directory_plugin.py` after changing any of those; `scripts/validate.py` fails while the copies differ. Its README links to installation instructions instead of showing commands.
- It is not the public product documentation, a copy of the CLI command reference, an MCP server, or an authorization layer. The hook only reroutes or denies commands; it never approves one, and Ravenstash authorizes every request.
- Skills live under `skills/<name>/SKILL.md`. Conditional detail belongs in that skill's `references/` directory.

## Claude Code plugin

- One plugin serves every Ravenstash product that works through `rvs`; skills stay per product. A product-specific hook behavior gets its own `userConfig` option named after the product, as `artifacts_install_routing` is for Artifacts.
- Detection, routing modes, the credential guard, and the session-state report live in `rvs integration claude-code hook`, a compatibility contract with the `rvs` release. `hooks/rvs-hook.sh` stays a thin POSIX `sh` shim: it skips Bash commands without a candidate keyword, passes a successful `rvs` decision through unchanged, and turns a missing or failing `rvs` into one warning and no decision. It must never exit 2, which Claude Code treats as a block, and must never read a credential or call the network.
- `artifacts_install_routing` takes `redirect` (default), `rewrite`, `advise`, or `off`. The credential guard stays on in every mode. Nothing an agent can put in a command turns the hook off.
- The plugin `version` equals the skills' `metadata.version`. The minimum `rvs` (`MIN_RVS_VERSION` in the shim) is stated in `plugin.json`, the marketplace entry, and `README.md`; raise all of them together.
- Hook guidance in skills applies only "when the Ravenstash hook denied or rerouted a command"; everything else stays agent-neutral.
- Plugin copy uses only the approved product claims and their limits: PyPI, npm, and Maven only; known malware, not every malicious package; protection only for installs the hook can see. Never say the plugin prevents supply-chain attacks.

## Sources of truth

Before changing product or command claims, verify them against:

1. The released `rvs` binary and its `--help` output.
2. <https://docs.ravenstash.com/> and its `llms.txt` entrypoint.
3. The public [Ravenstash CLI repository](https://github.com/rvstash/ravenstash-cli) and its release notes.

Do not copy private architecture, internal service routes, environment hosts, customer data, or unreleased credentials into this repository. Examples use public hosts, documentation-safe names, and obvious placeholders.

## Skill authoring

- Follow the Agent Skills specification: lowercase hyphenated directory/name, concise discriminating description, and progressive disclosure.
- Keep each workflow skill self-contained. It may recommend another installed skill, but it must not fail merely because a sibling directory was not installed.
- Encode Ravenstash-specific decisions, safety invariants, failure boundaries, and success checks. Link to public docs instead of copying an exhaustive manual.
- Preserve user scope. A skill never turns a read request into a create, publish, switch, configure, yank, or delete operation.
- Require the exact local profile, acting account, target, repository format or OCI content type, and object identity where ambiguity could affect another resource.
- Never include token values or instructions to persist credentials.
- Verify the supported CLI compatibility channel and command surface from the skill metadata, pinned released binary, and its `--help` output. Do not encode a release-specific command inventory in this instruction file or invent commands and products that the supported release does not expose.
- Do not add skills for roadmap products until a released customer workflow gives the skill something concrete to operate or interpret.

## Versioning

- Skill releases use independent semantic versioning.
- Keep `metadata.version` consistent across all files changed for one release, and set `.claude-plugin/plugin.json` `version` to the same value.
- State the supported `rvs` compatibility channel in operational skill frontmatter.
- A CLI command-surface change requires coordinated skill review before the affected release is considered supported.

## Verification

Run from this repository:

```bash
python3 scripts/validate.py
git diff --check
claude plugin validate . --strict
```

`scripts/validate.py` also runs the hook shim tests (`tests/test_rvs_hook.py`, with a fake `rvs` on `PATH`), and `shellcheck` and `claude plugin validate . --strict` when they are installed. CI runs the shim tests and `shellcheck`, but not `claude plugin validate`, so run it locally before a plugin change lands.

CI also runs `scripts/check_rvs_commands.py` against the pinned CLI release in `.github/workflows/validate.yml`; keep that version equal to the release named in the skills. Commands and options listed in its `FIRST_RELEASE` table are skipped while the pinned `rvs` is older than their first release and checked again once the pin reaches it; remove an entry after that. Also exercise changed command examples against that binary. Model evals must judge behavior and side effects, not merely wording. `claude plugin eval` cases under `evals/claude-code/` call the model on the runner's account; run them only when asked.
