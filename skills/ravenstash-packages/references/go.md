# Go module workflows

Load for Go modules, `go.mod`, `GOPROXY`, `go get`, or module publishing.

These commands need a preview of `rvs`: no stable release has them yet. When `rvs go --help` fails, try `rvs-insiders go --help`: the preview installs beside `rvs` under that name. If it answers, run every command here with `rvs-insiders` in the place of `rvs`; it has its own sign-in and selections, so check `rvs-insiders auth status` and `rvs-insiders art status`. If neither answers, tell the user, and do not work around it with plain `go`, a direct address, or another tool unless the user agrees.

## Download and build

```bash
rvs go --rvs-target platform/packages mod download
rvs go --rvs-target platform/packages get golang.org/x/text@latest
rvs go --rvs-target platform/packages build ./...
```

- The target is the only module proxy for that run. Go never goes on to `proxy.golang.org` or a Git server, so do not set `GOPROXY`, `GOPRIVATE`, or `GOFLAGS` to get a module that the target does not serve.
- A private module that is new to `go.sum` fails in the public checksum database. `rvs` then prints a `go env -w GONOSUMDB=...` command. It changes the user's Go settings: offer it, and run it only when the user agrees. Never turn the database off for all modules.

## Publish

The `go` command cannot publish. `rvs` packs and sends the module:

```bash
rvs art package publish . --version v1.2.0 --target platform/releases
```

The version starts with `v`, and `v2` and later need a module path that ends in `/v2`. The command shows the files, uncommitted changes, and target, and asks. Pass `--yes` only when the user authorized that exact version. A published version never changes; to withdraw one, publish a new version with a `retract` line in `go.mod`.

## No project pin

Go has no project file that names a module proxy, so `rvs art native init` cannot pin a Go project. Each person selects the target with `rvs art select platform/packages --format go`, which needs the user's request, and runs `rvs go`.
