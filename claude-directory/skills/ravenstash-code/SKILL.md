---
name: ravenstash-code
description: Use Ravenstash Code, Git hosting in private beta, with plain git and the rvs code commands. Use for Git remotes on git.rvsta.sh or git.ravenstash.com, git sign-in with rvs auth setup-git or SSH keys, cloning and pushing, pull requests, checks and commit statuses, issues, and rvs code repo, pr, issue, label, release, or webhook; do not use for package or OCI repositories.
license: MIT
metadata:
  author: Ravenstash
  version: "0.17.0"
  ravenstash-rvs-compatibility: "0.24.x"
---

# Ravenstash Code

Ravenstash Code is Git hosting, in private beta. Plain `git` clones, fetches, and pushes. `rvs code` does what git cannot, with `gh`'s nouns, verbs, options, and `--json` field names. A Git repository is not a package repository: `rvs art repo` never manages one.

## Preflight

1. Run `rvs --version`. `rvs code` needs the first stable `rvs` release that includes it, which is not out yet; when `rvs code --help` fails, tell the user instead of working around it. Check `rvs code <group> <command> --help` before using a `gh` option, because some are absent.
2. Check `rvs auth status` before authenticated work.
3. Resolve the Git repository. In a checkout, `rvs code` uses the remote on a Ravenstash Git host (`git remote -v`): `origin`, otherwise the only one. Outside a checkout, or for another Git repository, pass `-R NAMESPACE/REPO`, a stable `in/cr_...` or `gn/cr_...` reference, or a clone URL.
4. `NAMESPACE/REPO` is looked up in the selected account, otherwise in every account the user belongs to. On `RepositoryTargetAmbiguous` (several matches) or `AmbiguousRepository` (several Ravenstash remotes, exit 2), ask the user which one, then pass the stable reference the error lists. Never pick by name similarity. Pass `--account` only when the user names an account.

## Set up git

Over HTTPS, git signs in through `rvs`:

```bash
rvs auth setup-git
```

This writes three entries for each Ravenstash Git host in the global git configuration and touches nothing else. git then gets a short-lived token from `rvs` for each Git repository it fetches or pushes, and the token is never written to disk. The command needs no sign-in, but every push or fetch needs `rvs` signed in. It changes the user's global git configuration, so offer it and run it only when the user agrees.

Over SSH, the user's public key must be on their account, and `rvs` must be told to use SSH:

```bash
rvs ssh-key add ~/.ssh/id_ed25519.pub
rvs code config set git_protocol ssh
```

Add a key or change the protocol only when the user asks. Read [references/git-setup.md](references/git-setup.md) for helper failures, SSH and signing keys, CI, and removing the setup.

## Credential boundary

- Never put a token, user name, or password in a remote URL, a command, a file, or the git configuration.
- Never run `git credential fill`, `git credential approve`, `git-credential-rvs`, or `git credential-rvs` yourself. git runs the helper on its own, and their output is a credential.
- Never set `GIT_TRACE_REDACT=0`. Review any git trace before sharing it.
- When git asks for a user name or password, or authentication fails for a Ravenstash Git host, git is not set up. Offer `rvs auth setup-git`; do not ask the user for a credential.
- A failure line from the helper starts with `Ravenstash:`. Relay it and follow [references/git-setup.md](references/git-setup.md#when-git-cannot-sign-in).

## Clone, commit, and push

```bash
rvs code repo clone acme/widget
git switch -c fix-readme
git commit -am "Fix the README"
git push -u origin HEAD
```

`rvs code repo clone` runs `git clone` with the HTTPS or SSH URL that `git_protocol` chooses. `--https` or `--ssh` overrides it for one command.

- Commit and push only what the user's request covers, on the branch it covers.
- Never force-push (`--force`, `--force-with-lease`, a `+` refspec), push other branches, or delete a remote branch unless the user asked for exactly that.
- A push refused by a branch rule is final. Report it, and offer a pull request when the user wants the change merged.

## Pull requests

```bash
rvs code pr create --title "Fix the README" --body "Corrects the install command."
rvs code pr view --json number,url,state,headRefName
rvs code pr checks
rvs code pr merge 7 --squash --match-head-commit 3f2c1a9
```

- `pr create` never pushes. When the branch is not pushed, it stops with the exact `git push` command; run that command if pushing is in scope, then create again. Without a terminal, give `--title` with `--body` or `--body-file`, or use `--fill`. Report the pull request URL it prints.
- A pull request is named by its number, URL, or head branch. Without one, a command uses the current branch's pull request.
- `pr checks` exits 1 when a check failed and 8 while one is pending; `--watch` waits for the result. Exit 8 does not mean failure.
- Merge, close, reopen, mark ready, review, edit, `update-branch`, and `revert` only when the user asked. To merge, use the method the user named (`--merge`, `--squash`, or `--rebase`; one is required without a terminal). Pass `--match-head-commit` with the head commit you checked. Add `--delete-branch` or `--auto` only when asked.
- Use `--admin` only when the user explicitly asks to bypass the branch rules; it needs `--reason`. When the rules block a merge, the error lists what is missing. Report it.
- Before `pr checkout`, check `git status`, and never discard local changes to switch branches.

## Commit statuses from CI

CI that runs outside Ravenstash reports each check on the commit it built:

```bash
rvs code status set "$COMMIT_SHA" --state pending --context ci/build --target-url "$BUILD_URL"
rvs code status set "$COMMIT_SHA" --state success --context ci/build --description "Build passed"
```

States are `pending`, `success`, `failure`, and `error`. The newest status of each context counts, and `rvs code status list REF` shows them. The job signs in as other `rvs` automation does; see the `ravenstash-cli` skill. Report the status the CI result supports; never set one to unblock a merge.

## Issues and other groups

```bash
rvs code issue list --state open --json number,title,url
rvs code issue create --title "Crash on start" --body-file report.md
rvs code issue comment 12 --body "Fixed by pull request 7."
```

`rvs code issue`, `label`, `release`, `webhook`, and `repo` follow `gh`; read their `--help` first. A pull request's number is not an issue number. Creating, commenting, closing, labeling, and editing change shared state: do them only when asked.

- `webhook create` and `webhook edit --rotate-secret` print the webhook secret once, and `repo create --import-from` reads the source's token from standard input. Leave these to the user's own terminal.
- `repo delete`, `rename`, and `archive` need the typed name in a terminal or `--yes`. `repo sync --force` discards a fork's own commits. Use `--yes` or `--force` only when the user authorized that exact change to that exact Git repository.

## Output and failures

`--json FIELDS` takes `gh`'s field names, such as `number,url,state`; `--json` alone lists them and exits 2. Root `rvs --json code ...` prints whole objects, and errors as one object with `code`, `message`, and `hint`. Exit status 2 is a usage error; commands that run git end with git's status.

- `CodeBetaAccessRequired`: the account has no access to the private beta. Tell the user, relay the server's message and any link it gives, and stop. Do not retry with another profile or account, create a package repository, or move the work to another Git host.
- Signed out, or exit 69: follow the `ravenstash-cli` skill. Offer `rvs auth login`; the user unlocks a store in their own terminal.
- `NotFound` covers both missing and not accessible. Check the name and account; never try other names or accounts.
- `FeatureNotEnabled`, `PermissionDenied`, `RateLimited`: report them. Do not loop.

## When the Ravenstash hook denied or advised a git command

- **Denied because it would expose a credential** (a `git credential` request, the helper, a token in a command or URL, or unredacted traces): do not look for another way. Tell the user what you needed; they run it in their own terminal.
- **Advice that git cannot sign in to a Ravenstash Git host:** offer `rvs auth setup-git`, and rerun the git command once the user agrees and it has run.

## Completion

Report the Git repository (`NAMESPACE/REPO`), the branch and commit pushed, the URL and number of any pull request or issue, check states, and any git configuration you changed. Never include a token.
