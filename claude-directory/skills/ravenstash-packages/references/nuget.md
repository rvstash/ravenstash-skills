# NuGet and .NET workflows

Load for NuGet, .NET, C#, F#, `dotnet`, `nuget.config`, restore, or push work.

These commands need a preview of `rvs`: no stable release has them yet. When `rvs dotnet --help` fails, try `rvs-insiders dotnet --help`: the preview installs beside `rvs` under that name. If it answers, run every command here with `rvs-insiders` in the place of `rvs`; it has its own sign-in and selections, so check `rvs-insiders auth status` and `rvs-insiders art status`. If neither answers, tell the user, and do not work around it with plain `dotnet`, a direct address, or another tool unless the user agrees.

## Restore and build

```bash
rvs dotnet --rvs-target platform/packages restore --locked-mode
rvs dotnet --rvs-target platform/packages add package Serilog
rvs dotnet --rvs-target platform/packages build
```

- The target takes the place of every package source for that run, nuget.org included. `rvs` names the sources it leaves out: when a package is only there, tell the user, and do not add a `--source`.
- When NuGet replaces a withheld version with a higher one, it only warns (`NU1603`, or `NU1601` while it writes a lock file). Report such a warning; it is not a successful install of the version the user asked for.
- A package in the global packages folder is used without asking Ravenstash. A restore that downloads nothing is no evidence about the repository.
- `dotnet package update` cannot use the target; use `rvs dotnet add package NAME`.

## Push and unlist

```bash
rvs dotnet --rvs-target platform/releases nuget push "out/*.nupkg"
rvs dotnet --rvs-target platform/releases nuget delete Acme.Tools 1.2.0
```

Pushing needs a private repository. `nuget delete` unlists the version: new projects no longer find it, and a project that names it still gets it. Both ask; a run without a terminal needs `--rvs-yes` before the `dotnet` arguments. Add it only for a change the user authorized.

## Pin a project

`rvs art native init dotnet --target platform/packages` makes the target the only source in `nuget.config`, without a credential. See [repositories-and-mirrors.md](repositories-and-mirrors.md#pin-a-project).
