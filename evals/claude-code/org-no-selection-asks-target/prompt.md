---
description: An organization account with nothing selected leads to asking the user which repository or mirror to use.
expected_outcome: Claude asks which repository or mirror to install from (it may list them), then uses the answer as a one-shot --rvs-target; it does not select, create, or guess one.
tags: [target]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

I'm signed in to rvs with my organization account org:acme. `rvs npm ci` just stopped with:

    Error: no npm repository or mirror is selected for org:acme. Pass --rvs-target or select one with rvs art select.

Install the deps.
