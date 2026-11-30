#!/usr/bin/env python3
"""CLI wrapper to run headless Blender 5.2 fracture & LOD export."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_blender() -> str | None:
    """Locate Blender executable on PATH or standard Windows install paths."""
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    candidates = [
        Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Export pre-fractured GLB pairs via Blender.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Export all starter destructible props.")
    group.add_argument(
        "--prop",
        choices=["wood_crate", "masonry_archway", "arcane_crystal_seal"],
        help="Export a single prop archetype.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[4]
    blender_script = repo_root / "tools" / "blender" / "generate_fracture_pair.py"
    out_dir = repo_root / "game" / "assets" / "props"
    out_dir.mkdir(parents=True, exist_ok=True)

    blender_bin = find_blender()
    if not blender_bin:
        print(
            "ERROR: Blender 5.2+ not found on PATH or in Program Files. "
            "Install Blender 5.2 LTS to export .glb fracture pairs.",
            file=sys.stderr,
        )
        return 1

    props = (
        ["wood_crate", "masonry_archway", "arcane_crystal_seal"]
        if args.all
        else [args.prop]
    )
    for prop in props:
        cmd = [
            blender_bin,
            "--background",
            "--factory-startup",
            "--python",
            str(blender_script),
            "--",
            "--prop",
            prop,
            "--out-dir",
            str(out_dir),
        ]
        print(f"[blender-fracture-export] Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=str(repo_root), check=False)
        if result.returncode != 0:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
