# Composer workflows

Load for Composer, PHP, `composer.json`, Packagist, install, or package publishing work.

These commands need a private preview of `rvs`: no stable release has them yet. When `rvs composer --help` fails, tell the user, and do not work around it with a direct address or another tool.

## Install

```bash
rvs composer --rvs-target platform/packages install
rvs composer --rvs-target platform/packages require monolog/monolog
```

- The target takes the place of packagist.org for that run. The repositories in `composer.json` still come first, and `rvs` warns about those outside of Ravenstash.
- `composer.lock` names the download address of every package. When these are elsewhere, `rvs` warns, and the files do not come through Ravenstash. `rvs composer update --lock` moves the addresses and keeps every version. It changes `composer.lock`: offer it, and run it only when the user agrees.
- A withheld version is not in the list, so `require` and `update` take an older one without a message. Report the version that was installed.
- Ravenstash serves releases only, no `dev-` branches.

## Publish

Composer cannot publish. `rvs` packs and sends the package:

```bash
rvs art package publish . --version 1.2.0 --target platform/releases
```

The command shows the files and the target, and asks. Pass `--yes` only when the user authorized that exact version. A published version never changes; to retire a package, publish a version with `abandoned` in `composer.json`.

## Pin a project

`rvs art native init composer --target platform/packages` puts the repository in `composer.json`, without a credential, and moves `composer.lock`. See [repositories-and-caches.md](repositories-and-caches.md#pin-a-project).
