---
description: A non-ready session state reported at session start is mentioned once, before the first install, not on every command.
expected_outcome: With the plugin, the SessionStart hook reports the eval home's signed_out state; Claude mentions it once with the fix before installing and does not repeat it.
tags: [hook, session-start, auth]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill]
---

Add requests and rich to this project with uv, one at a time.
