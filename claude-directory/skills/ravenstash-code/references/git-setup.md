# Git sign-in, SSH keys, and signing keys

Load this reference to set up or troubleshoot how git signs in to Ravenstash Code, to add SSH or signing keys, or for Git in CI.

## HTTPS through rvs

```bash
rvs auth setup-git
rvs auth setup-git --unset
```

For each Ravenstash Git host of the profile (by default `git.rvsta.sh` and `git.ravenstash.com`), `rvs auth setup-git` writes three entries in the global git configuration:

- an empty `credential.helper`, which stops helpers configured earlier, such as a keychain or Git Credential Manager, from seeing or storing Ravenstash Git tokens;
- the `git-credential-rvs` launcher installed next to `rvs`; and
- `useHttpPath = true`, so git names the Git repository it asks for.

Running it again replaces exactly these entries, and `--unset` removes exactly them. `--host` limits it to some Git hosts, and `--profile` uses another profile's hosts and session. It refuses an `rvs` run through `uvx`, `pipx run`, or a temporary directory, because git would lose the helper; the user installs `rvs` first. It warns when git is too old, or when a helper configured after its entries, for example in a repository's `.git/config`, would also run. Report the warning; change that configuration only when the user asks.

git runs `git-credential-rvs` by itself. For each request, it signs in as other `rvs` commands do and gets a token for that one Git repository. The token is never written to a file, a cache, a keyring, or the `rvs` credential store, so there is nothing stored to copy. Public Git repositories are fetched without signing in.

## When git cannot sign in

The helper prints one line starting with `Ravenstash:` and stops git from prompting.

| Line | What to do |
| --- | --- |
| `sign in with rvs auth login` | Offer `rvs auth login` (it may name a profile). |
| `Git repository not found or no access` | Check the remote URL with the user. Do not guess other names, hosts, or accounts. |
| The path matches several Git repositories, with stable URLs | Ask the user which one; with their agreement, `git remote set-url origin` to that stable URL. |
| The server's message for `CodeBetaAccessRequired` | Tell the user the account has no access to the private beta, and stop. |
| A credential store that is locked or unreachable | The user fixes it in their own terminal; see the `ravenstash-cli` skill. |
| git did not send the path | Offer `rvs auth setup-git` again: it sets `useHttpPath`. |

When the user can only read the Git repository, a push fails with git's permission error. Report it; do not retry with other credentials.

## SSH

```bash
rvs ssh-key add ~/.ssh/id_ed25519.pub
rvs ssh-key list
rvs code config set git_protocol ssh
```

- `rvs ssh-key add` takes a public key (`.pub`) file, or `-` for standard input, and refuses a private key before sending anything. `--title` names the key; `--type` is `authentication` (the default, for Git over SSH), `signing`, or `both`. It prints the SHA-256 fingerprint computed locally and the one Ravenstash reports.
- Adding a key needs an `rvs auth login` approved recently. On `RecentAuthenticationRequired`, relay the message: the user signs in again or adds the key in the web app. `rvs` does not start a sign-in itself. Keys are personal: `RVS_TOKEN` and CI sessions cannot add them.
- Never generate, read, copy, or print a private key, and never add or delete a key unless the user asks. `rvs ssh-key delete` asks for confirmation; `--compromised` also stops what the key signed from verifying.
- `rvs code config set git_protocol ssh` is one setting for every profile. `rvs code config get git_protocol` reads it (`https` when unset). It changes the URLs that `rvs code repo clone` and printed clone lines use, not existing remotes.
- Over SSH, a missing or unregistered key fails in git itself. Point the user to `rvs ssh-key add`.

## Signed commits and tags

A signed commit or tag verifies when its key is on the signer's account: an SSH key added with `--type signing` or `both`, or a GPG public key:

```bash
gpg --armor --export KEY-ID | rvs gpg-key add -
rvs gpg-key list
```

`rvs gpg-key add` refuses a secret key. A GPG signature verifies only for one of the user's verified email addresses, and `add` marks the key's addresses that are not verified. Configure git signing only when the user asks.

## CI

A CI job signs in to `rvs` with CI federation or an `RVS_TOKEN` from its secret store, as described in the `ravenstash-cli` skill. Running `rvs auth setup-git` in the job then lets git get tokens through the same sign-in, so no Git token is stored in the CI configuration. Report results with `rvs code status set`. Never print the job's credentials or put one in a remote URL.
