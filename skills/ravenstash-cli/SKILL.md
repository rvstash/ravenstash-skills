---
name: ravenstash-cli
description: Install, update, authenticate, inspect, and troubleshoot the Ravenstash rvs CLI, including local profiles, acting accounts, artifact targets, git sign-in setup with rvs auth setup-git, SSH and GPG keys, shell integration, structured output, and managed Python, Node.js, or Java runtimes. Use for rvs setup and local CLI context; use a registry workflow skill for package or OCI operations and ravenstash-code for Git repositories.
license: MIT
metadata:
  author: Ravenstash
  version: "0.18.1"
  ravenstash-rvs-compatibility: "0.25.x"
---

# Ravenstash CLI

Use `rvs` for Ravenstash login, local context, repository discovery, and temporary native-tool authentication. Native tools still own package formats, lock files, builds, and dependency resolution.

## Preflight

1. Check for the CLI with `command -v rvs`.
2. If present, run `rvs --version`. This source targets the `0.25.x` releases and was verified against `v0.25.1`; if the installed command differs, use its help and current release notes rather than forcing these examples.
3. Discover exact syntax with `rvs --help` and `rvs <group> --help`. Never guess a subcommand or option.
4. Before authenticated work, inspect `rvs auth status` and `rvs status`, which verifies the signed-in user and shows the profile, acting account, API, and one target line per format: the selected repository or mirror, the default mirror used automatically, or `not selected`. For package work, use `rvs art status` as needed. Both status commands only read.

For installation, signed updates, runtime management, or shell changes, read [references/install-update-runtime.md](references/install-update-runtime.md). For local profiles, acting accounts, per-format selection, the default personal mirror, and target precedence, read [references/auth-and-context.md](references/auth-and-context.md).

## Structured output

Place the global flag before the command:

```bash
rvs --json auth status
rvs --json status
rvs --json art repo list
```

Ravenstash commands emit one JSON result. Output from native passthrough tools retains the native tool's format. Do not move `--json` after the command or assume native output becomes JSON.

## Authentication boundary

- Interactive sessions use `rvs auth login` and browser-backed device authorization. Do not request a Ravenstash password. When a command reports that the profile is signed out, offer to run `rvs auth login`; with the keyring or file store it needs no terminal input, prints an approval URL and code, and waits. Relay both: the user's approval in the browser is the consent step.
- Verify server identity with `rvs auth whoami`; do not infer it only from local metadata.
- Each local profile keeps its session in one store: the OS keyring, an obfuscated file only the user can read where no keyring exists, or the passphrase-protected rvs vault. Do not inspect, copy, or print credentials from any store, and do not run `rvs auth storage set` unless the user asked to move the session.
- Never unlock a store. When a command exits with status 69, or `rvs auth status` reports `store_locked`, `store_unreachable`, or `store_read_only`, stop and relay the fix `rvs` printed; the user unlocks the vault with `rvs auth storage unlock` or the keyring through their desktop session in their own terminal, then you retry once. A command run through your shell tool, including a shell escape typed into the agent session, has no terminal, so it cannot unlock anything. On macOS, the Keychain asks again after every `rvs` update: the user runs `rvs auth status` in their own terminal and chooses Always Allow.
- Never ask the user to paste a passphrase, token, or recovery code into the conversation, set `RVS_TOKEN`, `RVS_WORKLOAD`, `RVS_AUTH`, `RVS_OIDC_TOKEN`, `RVS_CREDENTIAL_STORE`, or `RVS_HOME` to work around a session problem, switch the credential store, or suggest plaintext storage. Leave commands that print a credential, such as `rvs art token mint`, to the user's own terminal.
- When your environment reports the Ravenstash session state at session start (the Claude Code plugin does), mention a state other than `ready` once, before the first command that needs the session, with its fix; do not repeat it on every command. `unknown` means `rvs` is missing, older than 0.19.0, or could not tell.
- Unattended jobs sign in with CI federation (`rvs` 0.22.0 or later): `RVS_WORKLOAD` names a Ravenstash workload, and `rvs` exchanges the CI provider's OIDC token for a 15-minute session kept only in memory. `rvs auth ci check` verifies it without printing a credential. Otherwise they use `RVS_TOKEN` supplied by a secret manager. Do not run device login in CI, write a token or session to project files or the job environment, or print it. See [references/auth-and-context.md](references/auth-and-context.md#automation).
- `RVS_TOKEN` and `RVS_WORKLOAD` take precedence over profile credentials, are never both used, and are not refreshed by device login. A refused CI sign-in exits with status 78 and names the fix; 75 is temporary.

## Context safety

- Keep authenticated user, local profile, acting account, target, repository format, and OCI content type separate.
- Prefer one-shot `--profile`, `--account`, and `--target` options when the user asks for one operation in a different context. Do not persist a switch unless requested.
- Selection is kept per format (pypi, npm, maven, oci). Without `--format`, `rvs art select TARGET` changes every format the target has and `rvs art clear` clears every format; pass `--format` when the user asked to change only some formats. Never run either unless the user asked to change saved selection.
- A personal account's interactive reads fall back to its default mirror when nothing is selected for pypi, npm, or maven, and `rvs` names that mirror on standard error. When the user named a target, pass it explicitly instead of relying on that fallback, and report the mirror named in the note when it was used. Automation with `RVS_TOKEN` or CI federation never gets the default mirror and must not depend on an interactive selection.
- If a selector is ambiguous, stop and present the stable choices. Never choose by name similarity.
- Runtime shell shims change a startup file and require user intent.

## Git sign-in and keys

These commands set up plain git for Ravenstash Code Git repositories; use `ravenstash-code` for the Git workflow itself.

```bash
rvs auth setup-git
rvs ssh-key add ~/.ssh/id_ed25519.pub
rvs gpg-key list
rvs code config set git_protocol ssh
```

- `rvs auth setup-git` writes three entries for each Ravenstash Git host of the profile in the global git configuration, so git gets a short-lived token from `rvs` for each Git repository, never written to disk. It needs no sign-in. Offer it and run it only when the user agrees; `--unset` removes exactly those entries, and `--profile` uses another profile.
- `rvs ssh-key add|list|delete` manages the user's SSH public keys for Git over SSH (`--type authentication`, the default) and for signing (`signing` or `both`). `rvs gpg-key add|list|delete` manages GPG public keys for signing. Adding a key needs a recent `rvs auth login`; `RVS_TOKEN` and CI sessions cannot add keys. Never read or print a private key, and add or delete keys only when asked.
- `rvs code config set git_protocol https|ssh` chooses the clone URLs `rvs code` uses, for every profile; `rvs code config get git_protocol` reads it. Change it only when asked.
- Never run `git credential fill`, `git credential approve`, or `git-credential-rvs` yourself, or put a token in a remote URL: git runs the helper itself.

## Plan usage and limits

- `rvs art usage` only reads. It shows the acting account's artifact reads this period against the monthly allowance with the UTC date reads reset, storage used against the storage limit (split into private packages and images and private mirrors when Ravenstash reports it), and the billing link when a limit is reached. Use `--account` for another account and `rvs --json art usage` for structured output. Organization members who are not owners or administrators get an error naming who can read usage; relay it.
- A plan refusal prints Ravenstash's explanation followed by a code such as `(ArtifactReadLimitExceeded)`, `(StorageQuotaExceeded)`, `(RepositoryLimitReached)`, or `(FeatureNotAvailable)`; under root `--json` the error carries `http_status`, `code`, and `details`. Tell the user the explanation, the reset date, and the billing link, and stop. Do not retry in a loop or switch profile, account, repository, or mirror to get around it. Plan and billing changes belong to the user in the web app, and freeing storage by deleting packages or clearing a mirror needs the user's explicit request.

## Unsupported groups

Use `rvs art`, including its `repo` subgroup, for package repositories, and `rvs code repo` for Git repositories. The duplicate `artifacts` spelling, top-level `repo`, and `ci` group are absent. CI package access uses an automation token and the documented package-manager or `rvs` workflow.

## Completion

Report the installed version and effective local profile, acting account, and target when relevant, the verification command used, and any local files or shell configuration changed. Never include credential material.
