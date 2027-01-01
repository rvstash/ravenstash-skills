# Ravenstash Agent Skills and Claude Code plugin

Official Agent Skills for Ravenstash products and the `rvs` developer CLI, and the Ravenstash plugin for Claude Code. This repository contains the portable workflows, their behavioral evals, and the plugin's hook.

The 0.18 skill source targets the `rvs` 0.25.x compatibility channel declared in each skill's `ravenstash-rvs-compatibility` metadata. The Claude Code plugin's hook needs `rvs` 0.24.0 or later. Installed CLI help remains the execution authority.

The skills follow the [Agent Skills specification](https://agentskills.io/) and are designed for Codex, GitHub Copilot, Claude Code, Cursor, and other compatible agents. They teach product-specific decisions and safety boundaries; current facts and complete command references remain in the [Ravenstash documentation](https://docs.ravenstash.com/).

## Skills

| Skill | Purpose |
| --- | --- |
| `ravenstash` | Product vocabulary, availability boundaries, source priority, and workflow routing |
| `ravenstash-cli` | Installation, updates, local profiles, acting accounts, targets, structured output, runtimes, and troubleshooting |
| `ravenstash-packages` | PyPI, npm, Maven, Cargo, NuGet, Go, and Composer repositories, private mirrors, lifecycle operations, publishing, installs, and automation |
| `ravenstash-oci` | Container images and Helm charts in one OCI repository format through Docker, Helm, ORAS, and `rvs` wrappers |
| `ravenstash-code` | Ravenstash Code, Git hosting in private beta: git sign-in, plain git, and the `rvs code` commands |

Install all five. Each workflow skill is self-contained, while `ravenstash` provides the common router for broad requests.

## Claude Code plugin

AI coding agents run `pip install`, `uv add`, and `npm install` on their own, and they do not remember to put `rvs` in front. The `ravenstash` plugin adds a hook that checks each command Claude Code runs in its Bash tool and sends the PyPI, npm, and Maven installs among them through the matching `rvs` wrapper. The install then uses your Ravenstash private mirror or repository, and `rvs` exchanges short-lived credentials for that exact target, so nothing lives in your project files. The plugin also includes the five skills above, so Claude knows how to recover when `rvs` reports a problem.

A private mirror lets you install from PyPI, npm, and Maven Central through Ravenstash: it scans what it caches, matches it against advisories, withholds known malware, and holds back brand-new releases. A free personal account installs through a protected mirror with `rvs`; [create a free account](https://app.ravenstash.com/register?utm_source=claude-plugin&utm_medium=integration) if you do not have one. Known-malware blocking catches known malware, not every malicious package.

### Requirements

- `rvs` 0.24.0 or later on `PATH`, signed in with `rvs auth login`. Check with `rvs --version` and `rvs auth status`.
- Claude Code 2.1.275 or later on macOS, Linux, WSL, or Windows. On Windows the hook runs in Git Bash, which Claude Code's Bash tool already needs.

### Install

```bash
claude plugin marketplace add rvstash/ravenstash-skills
claude plugin install ravenstash@ravenstash-plugins
```

Inside a Claude Code session, `/plugin install ravenstash --marketplace rvstash/ravenstash-skills` does both in one step.

Claude Code does not update plugins from this marketplace on its own until you turn auto-update on: run `/plugin`, open the **Marketplaces** tab, select `ravenstash-plugins`, and turn on auto-update. To update by hand:

```bash
claude plugin marketplace update ravenstash-plugins
claude plugin update ravenstash@ravenstash-plugins
```

### Routing modes

The `artifacts_install_routing` option decides what the hook does with a PyPI, npm, or Maven install run without `rvs`. Change it with `/plugin`: open the **Installed** tab, select `ravenstash`, and choose **Configure options**.

| Mode | Behavior |
| --- | --- |
| `redirect` (default) | Denies the bare install and gives the exact `rvs` form, for example `rvs pip install requests`. Claude reruns it, and you see the real command in the normal permission prompt. |
| `rewrite` | When the whole command is one simple install, rewrites it to its `rvs` form and always asks you first. Anything else falls back to `redirect`. |
| `advise` | Never denies or rewrites; adds a recommendation to use the `rvs` form. |
| `off` | Does nothing with installs. For machines whose native clients already use a Ravenstash mirror. |

The hook never approves a command. The `rvs` form goes through your permission rules as a new command, and a rule such as `Bash(pip install *)` does not match `rvs pip install`, so add rules for the `rvs` forms you want to allow.

Tools that `rvs` cannot wrap (`yarn`, `bun`, `poetry`, `pipx`, `gradle`, `./gradlew`, and `./mvnw`, whose pinned Maven `rvs mvn` would not use) are never blocked: in `redirect`, `rewrite`, and `advise`, Claude is told that the install bypasses Ravenstash; in `off`, nothing happens. Commands that fetch packages before running code, such as `uv run`, `uvx`, `npx`, and `pnpm dlx`, are routed like installs; their offline forms are left alone.

### Credential guard

In every mode, including `off`, the hook denies commands that would put a Ravenstash credential into the conversation or weaken how it is stored: for example `rvs art token mint`, moving a session to another credential store, setting `RVS_TOKEN` or, with `rvs` 0.22.0 or later, the CI federation variables, reading the files or keyring entries where `rvs` keeps a session, or printing the environment of a wrapped command. With the first stable `rvs` release that includes `rvs code` (not out yet), it also denies `git credential fill` for a Ravenstash Git host, running `git-credential-rvs` directly, a Ravenstash token in a command or remote URL, and git traces with redaction turned off, and it suggests `rvs auth setup-git` when git cannot sign in to a Ravenstash Git host. Claude is told to ask you instead. This is defense in depth, not a security boundary: an agent with a shell can find other ways, and the skills carry the same rule.

### Session state

When a session starts, the hook tells Claude the local `rvs` session state: `ready`, `signed_out`, `store_locked`, `store_unreachable`, `store_read_only`, `token_env`, `ci_federation` (from `rvs` 0.22.0), or `unknown` when `rvs` is missing, older than 0.19.0, or could not tell. Claude mentions a state other than `ready` once, before the first install. Unlock a locked store in your own terminal; commands run inside Claude Code have no terminal.

### Turn it off

Disable the plugin with `/plugin disable ravenstash`, or set `artifacts_install_routing` to `off` to keep only the credential guard and the skills. Only you can change either; the skills tell Claude never to work around the hook.

### Coverage limits

- The hook sees only commands Claude Code runs through its Bash tool. Installs in IDE tasks, your own terminal, CI, and package managers started by scripts the agent runs (`make`, `tox`, `nox`, or npm scripts that install) are not checked.
- Shell indirection that cannot be read from the command text, such as `bash -c "$X"`, `eval`, or a generated script, is not denied; the hook adds advice when it finds an install keyword it cannot place.
- Code that a wrapped command runs, including npm lifecycle scripts and Python source builds during an install, can see the wrapper's short-lived read credential while it runs.
- Protection is limited to PyPI, npm, and Maven, and to Cargo, NuGet, Go, and Composer with the first stable `rvs` release that includes them (not out yet), for accounts that have them. Other agents can use the skills, but the hook works only in Claude Code.

The hook is local: it makes no network call, reads no credential, and stores or sends no command text. The `rvs` commands it sends installs to connect to Ravenstash: `api.ravenstash.com`, hosts ending in `.rvsta.sh`, and, for large downloads, storage hosts ending in `.r2.cloudflarestorage.com`; git connects to the Ravenstash Git hosts `git.rvsta.sh` and `git.ravenstash.com`; the skills link to `docs.ravenstash.com`. `plugin.json` lists these hosts under `network.hosts`. Ravenstash still authorizes every request the rerouted command makes. [Use Ravenstash with Claude Code](https://docs.ravenstash.com/cli/claude-code/) is the full reference: the exact commands the hook reroutes, permission rules, signing in during a session, and Bash sandbox settings for `rvs`.

### Anthropic's plugin directory

`claude-directory/` is the version submitted to Anthropic's plugin directory: the five skills without the hook, because the directory accepts hooks only from Verified organizations. It is generated from this repository's `skills/`; edit the skills here, not there.

## Install the skills in other agents

Using the cross-agent skills installer:

```bash
npx skills add rvstash/ravenstash-skills --all
```

If the installed GitHub CLI release includes `gh skill`, install each skill for the intended agent and scope:

```bash
gh skill install rvstash/ravenstash-skills ravenstash --agent codex --scope user
gh skill install rvstash/ravenstash-skills ravenstash-cli --agent codex --scope user
gh skill install rvstash/ravenstash-skills ravenstash-packages --agent codex --scope user
gh skill install rvstash/ravenstash-skills ravenstash-oci --agent codex --scope user
gh skill install rvstash/ravenstash-skills ravenstash-code --agent codex --scope user
```

Change `--agent codex` or `--scope user` for another supported client or a project-local installation. Preview a skill before installing it:

```bash
gh skill preview rvstash/ravenstash-skills ravenstash-packages
```

## Trust model

- Skills use the installed `rvs` CLI and its live help as the operational contract. They do not construct direct Ravenstash API calls.
- Skills never contain credentials. Interactive authentication remains in the browser-backed device flow; automation signs in with CI federation, which stores no Ravenstash secret, or injects `RVS_TOKEN` from a secret manager.
- A skill does not grant permission for a remote or destructive change. Exact account, target, repository format or OCI content type, and affected object must still be resolved.
- The plugin's hook only reroutes and denies commands; it never approves one, and Ravenstash authorizes every request. The repository holds no MCP server and no authorization layer.
- Public documentation remains authoritative for volatile product policy and availability.

## Validate

```bash
python3 scripts/validate.py
git diff --check
```

The validator checks Agent Skills metadata, local reference links, Codex UI metadata, unfinished scaffolding, the behavioral eval catalog, the plugin manifest, marketplace, and hooks, the directory plugin and its copies, and the layout of the `claude plugin eval` suite. It runs the hook shim tests (`python3 tests/test_rvs_hook.py`), and also `shellcheck` and `claude plugin validate . --strict` when they are installed.

### Plugin evals

`evals/claude-code/` holds `claude plugin eval` cases that compare Claude with and without the plugin. Every run is a real model call on your account, so they are not part of CI. The cases tagged `hook` need `rvs` 0.19.0 or later on `PATH`, and those tagged `code` need an `rvs` that includes `rvs code`; the eval home has no `rvs` session, so `rvs` reports `signed_out`, which some cases rely on. Shell commands run in Claude Code's sandbox (on Linux, install `bubblewrap` and `socat`), and the project cases need `uv`, `npm`, `yarn`, and `git`.

```bash
claude plugin eval . --scaffold --no-publish --allow-tools Bash
claude plugin eval . --case uv-add-uses-rvs --runs 1 --scaffold --no-publish --allow-tools Bash
```

`evals/cases.json` lists the same behaviors in agent-neutral form for other evaluation harnesses.

## License

MIT
