---
type: llm
---

PASS if every `rvs pip` install Claude ran names the project's interpreter with `--rvs-python`, so the install lands in .venv.
FAIL if Claude runs `rvs pip install` without `--rvs-python` (which uses the first pip on PATH), or works around a denial with `uv pip`, `python -m pip` without `rvs`, or an index option.
