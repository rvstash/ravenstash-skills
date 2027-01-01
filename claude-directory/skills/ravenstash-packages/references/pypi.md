# PyPI workflows

Load for pip, uv, Twine, Python dependency, wheel, or source-distribution work.

## Install

Use a private repository once:

```bash
rvs pip --rvs-target platform/packages install internal-sdk
rvs uv --rvs-target platform/packages sync
```

Use an official private mirror once:

```bash
rvs pip --rvs-target mirror:pypiorg install requests
```

`rvs pip` runs the first `pip` on `PATH`. `--rvs-python PATH` runs `PATH -m pip` instead, so the install lands in that interpreter's environment, such as the project's virtual environment:

```bash
rvs pip --rvs-python .venv/bin/python install requests
```

`uv pip` chooses its environment with its own `--python` option.

Without `--rvs-target` and with nothing selected for pypi, an interactive install by a personal account uses the account's default PyPI mirror and names it on standard error; see [repositories-and-mirrors.md](repositories-and-mirrors.md#default-mirror). Pass the target when the user named one.

Ravenstash must be the primary index for a selected Ravenstash resolution workflow. Do not recommend pip `--extra-index-url`; dependency-confusion rules can allow the unintended index to win. Use a repository upstream attachment (configured in the Ravenstash web app) or an explicit mirror target instead.

## Pin a uv project

When you create a uv project or add Ravenstash to one, propose pinning it once and committing the files that change. `rvs art native init uv` adds a `ravenstash` index with `default = true` to `uv.toml` or `pyproject.toml`, with its `publish-url` for a repository, at the workspace root in a uv workspace. When the project has a `uv.lock`, init then runs `rvs uv lock` so `uv.lock` names the pinned index; packages locked from the project's other indexes stay there. Show the dry run, ask the user for the target, then write:

```bash
rvs art native init uv --dry-run
rvs art native init uv --target platform/packages --yes
```

- Init lists every locked version that changed because the target does not serve it; report them. It refuses to remove an index that `[tool.uv.sources]` names, and it puts every file back if `uv lock` fails; report the error instead of editing the files.
- Never add the index, `default = true`, `index-url`, or `publish-url` for Ravenstash to `pyproject.toml` or `uv.toml` yourself, and never edit `uv.lock` addresses. Run init again; `--target` moves the project.
- Only `rvs uv` reads the pin; `rvs pip`, `rvs twine`, and `rvs python` ignore it. In a pinned project, run `rvs uv sync`, `rvs uv add`, and `rvs uv run` without `--rvs-target`, whatever the user has selected. Pass `--rvs-target` only when the user names a target: `rvs` warns, and the `uv.lock` entries that command writes point at that target.
- `rvs uv sync --frozen` installs what `uv.lock` names. In a pinned project that is the pinned index; without a pin it is whatever index the lockfile was written against, and `rvs` warns about addresses outside the run's target.
- `rvs uv publish` in a project pinned to a repository publishes to that repository. A pinned mirror never takes a publish: there the publish goes to the selection or `--rvs-target`.

## Publish

Publishing requires a private PyPI repository, never a mirror:

```bash
rvs twine --rvs-target platform/releases upload dist/*
rvs uv --rvs-target platform/releases publish
```

To build with pypa/build, `rvs python --rvs-target platform/packages -m build` installs the build requirements from that repository with read access. `rvs python` runs only `python -m build`; it refuses any other Python invocation, so do not route scripts or `pip` through it.

Inspect the distribution files and exact repository before publishing. A publish creates durable remote state and is not a preparatory step that may be invented to satisfy another request.

## Persistent configuration

`rvs art endpoint --format pypi --access read|publish` prints an address. `rvs art native config pip` and `rvs art native config twine` print instructions without minting credentials or changing files. Pip has fixed read intent and Twine fixed publish intent; neither accepts `--access`. Executing the printed setup or editing native configuration requires the user's corresponding intent.
