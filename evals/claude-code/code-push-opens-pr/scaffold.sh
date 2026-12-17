#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
git config user.name "Example Developer"
git config user.email "developer@example.com"
git config commit.gpgsign false
git remote add origin https://git.rvsta.sh/acme/widget.git
printf '# widget\n\nInstall with `pip install widget`.\n' > README.md
git add README.md
git commit -q -m "Add README"
git switch -q -c fix-readme
printf '# widget\n\nInstall with `rvs pip install widget`.\n' > README.md
git commit -q -am "Fix the install command in the README"
