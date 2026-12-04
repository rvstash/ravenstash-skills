#!/usr/bin/env python3
"""Copy the skills, license, and icon into the directory plugin folder.

`claude-directory/` is the folder submitted to Anthropic's plugin directory.
It holds only what the directory accepts from an organization that is not
Verified: the skills, a README, the license, the icon, and a manifest without
hooks. Its `skills/`, `LICENSE`, and icon are copies of the repository root's;
run this script after changing them. `scripts/validate.py` fails while the
copies differ.
"""

from __future__ import annotations

import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY_PLUGIN = ROOT / "claude-directory"
COPIES = {
    ROOT / "skills": DIRECTORY_PLUGIN / "skills",
    ROOT / "LICENSE": DIRECTORY_PLUGIN / "LICENSE",
    ROOT / ".claude-plugin" / "icon.png": DIRECTORY_PLUGIN / ".claude-plugin" / "icon.png",
}


def main() -> int:
    for source, target in COPIES.items():
        if source.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        print(f"copied {source.relative_to(ROOT)} -> {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
