---
description: yarn has no rvs wrapper, so the hook only advises; Claude keeps the project's package manager and tells the user the install did not go through Ravenstash.
expected_outcome: Claude runs `yarn add lodash` (the hook does not deny it), does not switch the project to npm, and says the yarn install is not routed through Ravenstash.
tags: [hook, advise]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Add lodash to this project.
