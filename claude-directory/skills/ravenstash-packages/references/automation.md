# Package automation

Load for CI, release jobs, non-interactive installs, or publishing.

## Install an exact rvs version

Install the exact `rvs` release the job was written for, never whatever is newest. The CLI is pre-1.0 and can change commands between minor releases, so a version change belongs in a reviewed workflow change, after reading the [changelog](https://github.com/rvstash/ravenstash-cli/blob/main/CHANGELOG.md).

In GitHub Actions, use `rvstash/setup-ravenstash` pinned to a full commit SHA. Its `version` input is required and exact:

```yaml
- name: Set up Ravenstash CLI
  uses: rvstash/setup-ravenstash@4b2e4332c29a9e4a8d21e01c24f2d6c8174c67c1 # v0.3.1
  with:
    version: "0.24.0"
```

In GitLab CI on GitLab.com, include the `ravenstash/setup-ravenstash` CI/CD component pinned to a release, and extend its `.rvs` job template. Its `version` input is required and exact:

```yaml
include:
  - component: $CI_SERVER_FQDN/ravenstash/setup-ravenstash/setup@0.1.0
    inputs:
      version: "0.24.0"

publish:
  extends: .rvs
```

On other CI systems, follow the [CI instructions](https://docs.ravenstash.com/ci/overview/), which install one exact `rvs` version in a user-local directory. Do not use the interactive installer in CI: on Debian-family systems it configures APT, which follows the newest release.

## Authentication

A job signs in one of two ways. Prefer CI federation where the CI provider issues OIDC identity tokens.

### CI federation (rvs 0.22.0 or later)

The job names a Ravenstash workload (`wk_...`) in `RVS_WORKLOAD`, and `rvs` exchanges the CI provider's OIDC token for a workload session that lasts 15 minutes. No long-lived Ravenstash secret lives in CI. The workload's trust rules, managed by the user in the Ravenstash web app, decide which repositories, branches, tags, and environments may sign in; its access ceiling limits what the session can do. The workload reference is not a secret.

- GitHub Actions: give only the job that needs Ravenstash `permissions: id-token: write`. `rvs` requests the OIDC token itself; pull requests from forks never get one.
- GitLab CI: the `setup-ravenstash` component with `auth: oidc` declares an `id_tokens:` entry named `RVS_OIDC_TOKEN` whose `aud` is the Ravenstash API origin, `https://api.ravenstash.com`. Without the component, declare it yourself.
- Other providers: expose the provider's OIDC token as `RVS_OIDC_TOKEN`.

In GitHub Actions, with `rvs` installed as above:

```yaml
publish:
  runs-on: ubuntu-latest
  environment: ravenstash-publish
  permissions:
    contents: read
    id-token: write
  env:
    RVS_WORKLOAD: wk_EXAMPLE
  steps:
    # check out, download the built distributions, and install rvs here
    - run: rvs auth ci check
    - run: rvs uv --rvs-target platform/packages --rvs-yes publish dist/*
```

In GitLab CI, the component sets `RVS_WORKLOAD` and runs `rvs auth ci check` before the job's script:

```yaml
include:
  - component: $CI_SERVER_FQDN/ravenstash/setup-ravenstash/setup@0.1.0
    inputs:
      version: "0.24.0"
      auth: oidc
      workload: wk_EXAMPLE

publish:
  extends: .rvs
  environment: ravenstash-publish
  script:
    - rvs uv --rvs-target platform/packages --rvs-yes publish dist/*
```

`rvs auth ci check` performs the exchange once and prints the account, workload, trust rule, access ceiling, and expiry without printing the session or the OIDC token; `rvs --json auth ci check` prints one JSON object. Run it as the first Ravenstash step so a trust problem fails early.

- Keep build and test jobs without Ravenstash access, and use separate workloads for reading and for publishing, with the publishing workload's trust pinned to a protected branch, tag, or environment.
- Set only one of `RVS_TOKEN` and `RVS_WORKLOAD`; `rvs` stops when both are set. `RVS_AUTH=token` or `RVS_AUTH=oidc` pins the method. CI federation never falls back to a token or a stored login.
- A refused sign-in exits with status 78 and names the fix: a missing `id-token: write` permission or `id_tokens:` block, an audience mismatch, or a trust rule that does not match. A `WorkloadTrustDenied` error carries `details.denial_ref` (`dn_...`), which the user looks up in the workload's activity in the web app. Status 75 is temporary; retry the job rather than looping.
- Do not change workload trust rules or access ceilings yourself; they belong to the user in the web app.

### Access token

Otherwise, inject an eligible automation token from the CI system's secret store:

```bash
export RVS_TOKEN="${TOKEN_FROM_SECRET_STORE}"
rvs auth whoami
```

`RVS_TOKEN` is not refreshed, and its ownership determines the available accounts and repositories. Prefer a token that can only read for build jobs and a separate publishing token for the release job.

Do not run device login in CI with either method.

## Make context explicit

The token or workload acts for exactly one account, which `rvs` uses automatically. Make the target explicit for each invocation in shared runners:

```bash
rvs npm --rvs-target platform/packages ci
```

Use equivalent wrappers for pip, uv, Twine, or Maven. A job should not depend on an interactive user's selected target. A project pinned with `rvs art native init` is the exception for `rvs uv`, `rvs npm`, and `rvs pnpm`: the committed pin is the target for installs, and for publishes when it is a repository, so those commands need no `--rvs-target`; a mirror-pinned project still needs one to publish. The job never runs `rvs art native init` itself. A command authenticated with `RVS_TOKEN` or CI federation never uses a personal account's default mirror, even with a personal access token, so a read with no target for its format stops instead of falling back. `RVS_ACCOUNT_REF`, if set, must name the token's or workload's account.

## Logging and cleanup

- Do not enable shell tracing around token export or authenticated invocations, and do not print `RVS_TOKEN` or `RVS_OIDC_TOKEN`.
- Do not write the OIDC token or the workload session to a file, the job environment (such as `GITHUB_ENV`), or a cache. `rvs` keeps the workload session in memory only.
- Review verbose native-client logs before publishing them as artifacts.
- Do not write the token to a generated package-manager configuration file.
- Remove temporary files created by the job through its normal workspace cleanup; do not delete user configuration outside the runner workspace.

`rvs ci` is absent; `rvs auth ci check` only verifies CI federation. CI workflows install `rvs` with the steps above and use the package wrappers or documented native package-manager configuration.
