---
name: ravenstash-packages
description: Use Ravenstash private PyPI, npm, Maven, Cargo, NuGet, Go, and Composer repositories and read-only private mirrors through rvs and native package tools. Use for repository or mirror discovery and creation, pinning a uv, npm, or pnpm project to one repository or mirror, dependency installation (including installs that were denied, blocked, quarantined, or held back by a minimum release age), package publishing, dependency audits, version lifecycle operations, package tags (npm dist-tags), upstream inspection, and CI package access; do not use for Container or Helm OCI workflows.
license: MIT
metadata:
  author: Ravenstash
  version: "0.18.0"
  ravenstash-rvs-compatibility: "0.25.x"
---

# Ravenstash Packages

Use the package-release lanes of Ravenstash Artifacts without collapsing private repositories, private mirrors, acting accounts, or formats into one implicit destination.

## Preflight

Repository management lives under `rvs art repo`. The product also supports Container images and Helm charts in one OCI repository format; those operations use the separate OCI workflow.

1. Run `rvs --version` and use `rvs <group> --help` for exact syntax.
2. Inspect authentication with `rvs auth status` and, when identity matters, `rvs auth whoami`.
3. Resolve the acting account and target with `rvs art status`, an explicit `--account`, a one-shot `--target`, or wrapper `--rvs-account` and `--rvs-target`. `rvs art status` only reads and shows one line per format: the selected repository or mirror, the default mirror used automatically, or `not selected`.
4. Prefer the one-shot forms when the user did not request a saved selection change, and always when the user named a repository or mirror. In a pinned project, pass no target unless the user named one; see [Project pin](#project-pin).
5. Resolve the format. Never publish to a mirror or use a package-release workflow against OCI content.

## Route the workflow

- For repository, package lifecycle, upstream, or mirror work, read [references/repositories-and-mirrors.md](references/repositories-and-mirrors.md).
- For Python installs or publishing, read [references/pypi.md](references/pypi.md).
- For npm or pnpm installs, publishing, or package tags (npm distribution tags such as `latest` or `beta`), read [references/npm.md](references/npm.md).
- For Maven installs or deployments, read [references/maven.md](references/maven.md).
- For Cargo (Rust), read [references/cargo.md](references/cargo.md); for NuGet and .NET, [references/nuget.md](references/nuget.md); for Go modules, [references/go.md](references/go.md); for Composer (PHP), [references/composer.md](references/composer.md). No stable `rvs` release has these four formats yet, and an account may not have them. The preview that has them installs beside `rvs` as `rvs-insiders`; use it for these formats when `rvs` lacks them.
- For unattended jobs, read [references/automation.md](references/automation.md) in addition to the ecosystem reference.

Load only the references needed by the request.

## Native-wrapper boundary

Prefer the appropriate wrapper when the native client needs temporary Ravenstash authentication:

```bash
rvs pip --rvs-target platform/packages install internal-sdk
rvs uv --rvs-target platform/packages sync
rvs twine --rvs-target platform/releases upload dist/*
rvs npm --rvs-target platform/packages ci
rvs pnpm --rvs-target platform/packages install --frozen-lockfile
rvs mvn --rvs-target platform/packages verify
```

Arguments after the Ravenstash wrapper options belong to the native tool. Do not assume their output follows `rvs --json`.

Without `--rvs-target`, `rvs uv`, `rvs npm`, and `rvs pnpm` use the project pin first (see [Project pin](#project-pin)). Otherwise each wrapper uses the target selected for its format: pypi for `pip`, `uv`, `twine`, and `python`; npm for `npm` and `pnpm`; maven for `mvn`. When nothing is selected for that format, an install or other read by a personal account signed in with `rvs auth login` uses the account's default mirror of the format and names it in a note on standard error. Publishing, deletion, organization accounts, and automation with `RVS_TOKEN` or CI federation never use it. Do not rely on that fallback when the user named a target; report the mirror named in the note when a read used it, and do not treat such a read as evidence about private packages.

`rvs cargo`, `rvs dotnet`, `rvs go`, and `rvs composer` work the same way for their formats, `cargo`, `nuget`, `go`, and `composer`.

The wrappers must not cause a skill or agent to copy tokens into `.npmrc`, `pip.conf`, `.pypirc`, `settings.xml`, `pyproject.toml`, or `uv.toml`.

## Project pin

`rvs art native init` pins a uv, npm, or pnpm project to one repository or mirror, so everyone who installs it, and CI, downloads through the same target. It writes the registry in the tool's own project configuration (a default index in `pyproject.toml` or `uv.toml` for uv, `registry=` in the project `.npmrc` for npm and pnpm), moves the lockfile to it, and never writes a credential. Without a tool name (`uv`, `npm`, or `pnpm`) it detects the tools from the project files, so create the project first: init needs a `pyproject.toml` for uv and a `package.json` for npm and pnpm. If `rvs art native init --help` fails, the installed `rvs` predates the command: report its version instead of writing the pin another way.

- When you create a uv, npm, or pnpm project, or add Ravenstash to one, propose pinning it once with `rvs art native init` in the project root and committing the files it changes. Do not propose it again for a project that is already pinned.
- An agent shell has no terminal, so init cannot offer its list or ask before writing. Run `rvs art native init --dry-run` first and show the user its output: the target, every file change, and who needs read access. Without `--target`, the dry run names the target init recommends.
- Ask the user which repository or mirror to pin (`rvs art repo list` and `rvs art mirror list` show them), and never choose it yourself. A repository pin needs read access to that repository for everyone who installs the project; a mirror pin (`mirror:npmjs`, `mirror:pypiorg`, or a custom mirror) reads through each person's own mirror of that source. When the user picks a target the dry run did not show, run `rvs art native init --dry-run --target TARGET` and show that output too.
- Then run `rvs art native init --target TARGET --yes` with the user's answer. `--yes` without `--target` pins the saved selection; use that form only when the user chose it.
- Report what init printed: the files it wrote, which belong in the commit, and any locked versions that changed.
- Never write or edit the pin by hand: no `[[tool.uv.index]]` with `default = true`, `index-url`, or `.npmrc` `registry=` for a Ravenstash address, and no edits to lockfile addresses. Run init again instead; `--target` moves the project to another target. Init replaces a default index or registry that is not Ravenstash only with `--replace`; pass it only when the user agrees to replace that registry.
- Inside a pinned project, `rvs uv`, `rvs npm`, and `rvs pnpm` use the pin before the selection and say so when the selection differs. Install without `--rvs-target`, even when the user's selection differs from the pin. Pass `--rvs-target` only when the user names a target: `rvs` warns, and lockfile entries that command writes point at that target until init runs again. `--rvs-native-config override` puts the selection before the pin for installs; pass it only when the user asks.
- A pinned repository also receives publishes. A pinned mirror never takes a publish: a publish in a mirror-pinned project goes to the selection or `--rvs-target`.

## Installs through rvs

Run dependency installs, and commands that fetch packages before they run code, through the wrapper of their tool: `rvs uv add|sync|lock|run`, `rvs uv tool run`, `rvs pip install`, `rvs python -m build`, `rvs npm ci|install`, `rvs npm exec -- TOOL` for `npx TOOL`, `rvs pnpm install`, `rvs pnpm dlx`, and `rvs mvn`.

- `yarn`, `bun`, `poetry`, `pipx`, `gradle`, and `./gradlew` have no wrapper, and `rvs mvn` runs the Maven on `PATH`, not the version `./mvnw` pins. Keep the project's package manager and lockfile, and tell the user once that those installs do not go through Ravenstash.
- Forms that cannot fetch packages need no wrapper: `uv run --offline`, `uv run --no-sync`, `npx --no`, `npx --offline`, and `pnpm exec`. When `rvs` cannot run a command because the profile is signed out, its store is locked, or Ravenstash is unreachable, tell the user why; if the environment is already installed, you may suggest the offline form.
- An organization account has no default mirror: when the wrapper stops because nothing is selected for the format, ask the user which repository or mirror to use (`rvs art repo list` and `rvs art mirror list` show them), pass the answer as a one-shot `--rvs-target`, and run `rvs art select` only when the user asks to save it.

## Blocks, quarantine, and age holds

Ravenstash withholds known malware, a repository's policy can quarantine a version, and a minimum release age holds back brand-new releases. When an install fails for one of these reasons, report the package, version, and reason that `rvs` or the native tool printed, and stop. Never get around it with another index or registry (`--index-url`, `--extra-index-url`, `--default-index`, `--registry`), a direct download URL, another mirror, or the native tool without `rvs`. The user decides what happens next; you may suggest an earlier version that resolves, and change a requirement only when the user agrees.

## Dependency audits

`rvs art audit` only reads. It checks the exact npm and PyPI versions a project uses, from its lockfiles, an installed environment (`--env`, `--python`), or a CycloneDX SBOM (`--sbom`), against the repository or mirror selected for each format. It never resolves version ranges, installs anything, or runs package code, and it sends only package names and versions.

```bash
rvs art audit
rvs art audit --target platform/packages --fail-on high
rvs --json art audit
```

- Audit against the repository or mirror the project installs from. When the user names no target and the project pins one (`rvs art native init`), use the pin. A preview of `rvs` does so by itself; `rvs` 0.25 looks only at the selection, so pass the pinned target with `--target` there. A comment above the pinned address names it.
- `rvs art audit` never uses the default mirror: without a target, the audit of that format stops. Do not choose the default mirror, or another target, for the user: ask, and pass the answer with `--target` instead of saving it with `rvs art select`. A mirror given with `--target` applies only to its own format.
- Exit status 1 means findings at or above `--fail-on` (`critical`, `high`, `moderate`, `low`, `blocked`, or `none`); 2 means a format could not be audited. Report both; neither is an error to retry.
- Report what the audit did not check: packages the target does not serve, requirements without an exact pin, dependencies from Git, a URL, or a local path, and checks that are still running, incomplete, or not included in the account's plan. Many packages not served usually means the project installs from somewhere else.
- A `blocked` decision means the repository withholds that version; follow [Blocks, quarantine, and age holds](#blocks-quarantine-and-age-holds). Suggest a fixed version the audit lists, and change a lockfile or requirement only when the user agrees.
- A preview of `rvs` also reads Cargo, NuGet, Go, and Composer projects; `rvs art audit --help` lists the formats that the installed one knows. When it lacks the project's format, use `rvs-insiders art audit` if that is installed; otherwise say which lockfile was left out.
- `rvs npm audit` runs npm's own audit through the npm target and only reads. `rvs npm audit fix` changes the lockfile and `node_modules`: run it only when the user asks.

## Plan limits

When `rvs pip`, `uv`, `twine`, `python`, `npm`, `pnpm`, or `mvn` fails because the account has used its monthly read allowance or, when publishing, filled its storage, `rvs` may add one line on standard error with the reset date or how to free space and the billing link; the tool's exit status does not change. A command that `rvs` itself refuses prints a code such as `(ArtifactReadLimitExceeded)` or `(StorageQuotaExceeded)`. Report the limit and that line, and stop. Do not retry in a loop or move the install or publish to another repository, mirror, account, or registry to get around it, and delete packages or clear a mirror to free space only when the user asks. `rvs art usage` shows the account's reads, storage, and reset date, and only reads.

## When the Ravenstash hook denied or rerouted a command

The Ravenstash plugin for Claude Code checks Bash commands before they run. Its `artifacts_install_routing` setting, which only the user changes, decides what happens to an install run without `rvs`.

- **Denied with an `rvs` form in the reason:** run that form as given, in the same directory with the same arguments, including any `--rvs-python` interpreter. Do not translate it into another tool (`python -m pip`, `uv pip`), add index options, or retry the bare command.
- **Rewritten:** the user sees the `rvs` form in a permission prompt, and their answer is final.
- **Advice added to the context:** use the `rvs` form when the tool has a wrapper; otherwise tell the user the install does not go through Ravenstash.
- **Denied because the command would expose or weaken a Ravenstash credential:** do not look for another way. Tell the user what you needed; they run it in their own terminal.
- **Session state reported at session start:** when it is not `ready`, tell the user once, before the first install, with its fix (`signed_out`: offer `rvs auth login`; `store_locked`: the user unlocks the store in their own terminal; `unknown`: `rvs` is missing, older than 0.19.0, or could not tell). Do not repeat it on every command.

Only the user turns the hook off, with `/plugin disable ravenstash` or `artifacts_install_routing` set to `off`. Never change that setting, edit Claude Code settings or hooks, or use shell indirection (`bash -c`, `eval`, a generated script) to get a command past it.

## Mutation boundary

- Listing, showing, resolving URLs, and checking current context are read-only.
- Creating repositories or mirrors, selecting or clearing saved context (per format), configuring persistent native clients, publishing, yanking, deprecating, and deleting versions or OCI content mutate local or remote state. Deleted versions go to the repository trash and are restored only in the web app.
- Renaming or deleting a repository, changing its upstreams, changing a private mirror's age policy, deleting a mirror, and deleting a whole package are web-app-only. Route them to the Ravenstash web app; do not invent an `rvs` command or call the API directly.
- Before a mutation, report the exact acting account, namespace/repository or mirror, format, package/version when applicable, and intended change.
- Package tags exist only for npm and, unlike OCI tags, move. Setting, moving, or deleting one changes what installs resolve: listing tags never authorizes it, and it needs the exact package, tag, and version as well. A repository changes only its own tags; a tag that comes from an upstream is changed in its source. Report such a refusal instead of retrying or trying another route.
- Do not pass `--yes` to deletion commands merely to suppress the CLI's confirmation. Use it only when the user explicitly authorized that exact deletion and the target has been independently resolved.

## Completion

Verify the result with the narrowest read operation available. Report target identity and changed state without reproducing secret-bearing environment or verbose native-client logs.
