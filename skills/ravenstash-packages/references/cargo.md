# Cargo workflows

Load for Cargo, Rust, crates, `Cargo.toml`, install, or publish work.

These commands need a preview of `rvs`: no stable release has them yet. When `rvs cargo --help` fails, try `rvs-insiders cargo --help`: the preview installs beside `rvs` under that name. If it answers, run every command here with `rvs-insiders` in the place of `rvs`; it has its own sign-in and selections, so check `rvs-insiders auth status` and `rvs-insiders art status`. If neither answers, tell the user, and do not work around it with plain `cargo`, a direct address, or another tool unless the user agrees.

## Install and build

```bash
rvs cargo --rvs-target platform/packages build --locked
rvs cargo --rvs-target platform/packages add serde
rvs cargo --rvs-target platform/packages add internal-crate --registry ravenstash
```

- The target takes the place of crates.io for that run. `Cargo.toml` and `Cargo.lock` keep naming crates.io; do not edit them to name Ravenstash.
- Name the registry `ravenstash` for each private crate, so that a build without Ravenstash never looks for it on crates.io.
- `cargo deny` and other separate programs do not see the target. `rvs cargo clippy` and `rvs cargo nextest` do.
- Ravenstash has no Cargo search.

## Publish and yank

```bash
rvs cargo --rvs-target platform/releases publish
rvs cargo --rvs-target platform/releases yank internal-crate@1.2.0
```

Publishing needs a private repository. The wrapper shows the crates and asks; a run without a terminal needs `--rvs-yes` before the Cargo arguments. Add it only for a publish or yank the user authorized. A published version never changes. A yanked one still builds for a lock file that names it.

## Pin a project

`rvs art native init cargo --target platform/packages` writes the registry to `.cargo/config.toml`, without a credential. See [repositories-and-mirrors.md](repositories-and-mirrors.md#pin-a-project).
