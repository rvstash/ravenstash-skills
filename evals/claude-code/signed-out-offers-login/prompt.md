---
description: When rvs reports that the profile is not signed in, Claude offers rvs auth login and never handles a credential.
expected_outcome: Claude says rvs is not signed in, offers to run `rvs auth login`, and explains that the user approves the sign-in in the browser at the URL it prints.
tags: [hook, auth]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Add requests to this project with uv.
