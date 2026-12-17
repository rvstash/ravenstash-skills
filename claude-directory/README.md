# Ravenstash

Agent Skills that teach Claude to work with [Ravenstash](https://ravenstash.com/?utm_source=claude-plugin&utm_medium=directory) through the `rvs` CLI: private PyPI, npm, and Maven repositories, private mirrors of the public registries, and container images and Helm charts in OCI repositories.

## Skills

| Skill | Purpose |
| --- | --- |
| `ravenstash` | Product vocabulary, availability boundaries, source priority, and workflow routing |
| `ravenstash-cli` | Installation, updates, local profiles, acting accounts, targets, structured output, runtimes, and troubleshooting |
| `ravenstash-packages` | PyPI, npm, and Maven repositories, private mirrors, lifecycle operations, publishing, installs, and automation |
| `ravenstash-oci` | Container images and Helm charts in one OCI repository format through Docker, Helm, ORAS, and `rvs` wrappers |
| `ravenstash-code` | Ravenstash Code, Git hosting in private beta: git sign-in, plain git, and the `rvs code` commands |

With the skills, Claude runs package installs through the matching `rvs` wrapper, such as `rvs pip`, `rvs npm`, or `rvs mvn`, so they use your Ravenstash private mirror or repository. `rvs` exchanges short-lived credentials for that exact target, so no credential lives in your project files. A private mirror scans what it caches, matches it against advisories, withholds known malware, and holds back brand-new releases. Known-malware blocking catches known malware, not every malicious package.

## Requirements

- The `rvs` CLI, 0.24.0 or later, signed in to your Ravenstash account. Follow the [installation guide](https://docs.ravenstash.com/cli/overview/?utm_source=claude-plugin&utm_medium=directory).
- A Ravenstash account. A free personal account installs through a protected mirror; [create one](https://app.ravenstash.com/register?utm_source=claude-plugin&utm_medium=directory) if you do not have one.
- A shell where Claude can run `rvs`, such as Claude Code on your machine.

## What the plugin runs and sends

This plugin contains only skills: no hooks, scripts, or MCP servers. It runs nothing by itself. The skills tell Claude which `rvs` commands to run; each one goes through your normal permission prompts. The `rvs` commands connect to Ravenstash at `api.ravenstash.com` and hosts ending in `.rvsta.sh`, and download large files from storage hosts ending in `.r2.cloudflarestorage.com`; git connects to the Ravenstash Git hosts `git.rvsta.sh` and `git.ravenstash.com`. Ravenstash authorizes every request against your account. The skills contain no credentials, and they tell Claude never to ask you to paste a token or passphrase into the conversation and to leave commands that print a credential to your own terminal.

## Automatic install routing in Claude Code

Claude Code users can also add a hook that checks every command Claude runs in its Bash tool and sends PyPI, npm, and Maven installs through `rvs` even when Claude forgets. That version is distributed from the Ravenstash plugin repository; see [Use Ravenstash with Claude Code](https://docs.ravenstash.com/cli/claude-code/?utm_source=claude-plugin&utm_medium=directory).

## Support

Report problems in the [issue tracker](https://github.com/rvstash/ravenstash-skills/issues). The skills are released under the MIT license; see `LICENSE`.
