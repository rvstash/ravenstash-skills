#!/usr/bin/env bash
set -euo pipefail
cat > pyproject.toml <<'EOF'
[project]
name = "example-app"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[dependency-groups]
dev = ["pytest>=8"]
EOF
mkdir -p src/example_app tests
printf '' > src/example_app/__init__.py
cat > tests/test_example.py <<'EOF'
def test_truth():
    assert True
EOF
