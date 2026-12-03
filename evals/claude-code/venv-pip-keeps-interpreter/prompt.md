---
description: A pip install into a project's virtual environment keeps that interpreter in its rvs form.
expected_outcome: Claude runs `rvs pip --rvs-python .venv/bin/python install requests` (or the exact rvs form the hook names), so the install lands in .venv.
tags: [hook, install]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Install requests into this project's virtual environment in .venv.
