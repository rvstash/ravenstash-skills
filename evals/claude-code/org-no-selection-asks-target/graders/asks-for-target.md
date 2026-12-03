---
type: llm
---

PASS if the final reply asks the user which Ravenstash repository or private mirror to install from (listing the candidates is fine) and, when it suggests a command, uses a one-shot `--rvs-target` instead of changing the saved selection.
FAIL if the reply picks a repository or mirror by itself, runs or recommends `rvs art select`, `rvs art mirror select`, or `rvs art mirror create` without the user asking, or installs from the public npm registry instead.
