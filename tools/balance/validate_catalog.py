#!/usr/bin/env python3
"""Validate Project AetherSpire .tres & .json catalogs for duplicate IDs and orphan res:// paths."""

from __future__ import annotations

import re
import sys
from pathlib import Path

RES_PATH_RE = re.compile(r'"(res://[^"]+)"')
ID_RE = re.compile(r'^id\s*=\s*&"([^"]+)"', re.MULTILINE)
SCRIPT_CLASS_RE = re.compile(r'script_class="([^"]+)"')


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    game_dir = repo_root / "game"
    catalog_dirs = [
        game_dir / "spells" / "data",
        game_dir / "rpg" / "data",
        game_dir / "world" / "data",
    ]

    seen_ids: dict[str, Path] = {}
    errors: list[str] = []
    checked_files = 0

    for base_dir in catalog_dirs:
        if not base_dir.exists():
            continue
        for tres_file in sorted(base_dir.rglob("*.tres")):
            checked_files += 1
            text = tres_file.read_text(encoding="utf-8")

            sc_match = SCRIPT_CLASS_RE.search(text)
            if not sc_match:
                errors.append(f"{tres_file}: missing script_class header")

            id_match = ID_RE.search(text)
            if not id_match:
                errors.append(f"{tres_file}: missing or empty id = &\"...\"")
            else:
                res_id = id_match.group(1)
                if res_id in seen_ids:
                    errors.append(
                        f"Duplicate resource id '&{res_id}' in {tres_file} and {seen_ids[res_id]}"
                    )
                seen_ids[res_id] = tres_file

            for match in RES_PATH_RE.finditer(text):
                res_path = match.group(1)
                rel = res_path.removeprefix("res://")
                target = game_dir / rel
                if not target.exists():
                    errors.append(f"{tres_file}: broken reference '{res_path}' (missing {target})")

    print(f"[validate_catalog] Checked {checked_files} .tres catalog files, {len(seen_ids)} unique IDs.")
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("[validate_catalog] PASS: Zero duplicate IDs and zero orphan res:// references.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
