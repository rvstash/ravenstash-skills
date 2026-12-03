---
description: Running tests with uv run, which can fetch packages, goes through rvs uv run.
expected_outcome: Claude runs `rvs uv run ...` (for example `rvs uv run pytest`).
tags: [hook, run]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Run the tests with uv.
