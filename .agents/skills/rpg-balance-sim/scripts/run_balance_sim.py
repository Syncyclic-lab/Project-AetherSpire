#!/usr/bin/env python3
"""Run catalog validation and Level 1-40 RPG balance simulation."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parents[4]
    validator = repo_root / "tools" / "balance" / "validate_catalog.py"
    simulator = repo_root / "tools" / "balance" / "simulate_progression.py"

    for cmd in [
        [sys.executable, str(validator)],
        [sys.executable, str(simulator), "--ci"],
    ]:
        print(f"[rpg-balance-sim] Running: {' '.join(cmd)}")
        res = subprocess.run(cmd, cwd=str(repo_root), check=False)
        if res.returncode != 0:
            return res.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
