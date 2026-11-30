#!/usr/bin/env python3
"""Validate Project AetherSpire .tres catalogs for duplicate IDs, cross-references, and orphan res:// paths."""

from __future__ import annotations

import re
import sys
from pathlib import Path

RES_PATH_RE = re.compile(r'"(res://[^"]+)"')
ID_RE = re.compile(r'^id\s*=\s*&"([^"]+)"', re.MULTILINE)
SCRIPT_CLASS_RE = re.compile(r'script_class="([^"]+)"')
RARITY_RE = re.compile(r'^rarity\s*=\s*(\d+)', re.MULTILINE)
MYTHIC_DROP_RE = re.compile(r'^guaranteed_mythic_item_id\s*=\s*&"([^"]+)"', re.MULTILINE)
ACT_RE = re.compile(r'^act\s*=\s*(\d+)', re.MULTILINE)
REWARD_ITEMS_RE = re.compile(r'^reward_item_ids\s*=\s*Array\[StringName\]\(\[(.*?)\]\)', re.MULTILINE)
STRINGNAME_RE = re.compile(r'&"([^"]+)"')


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    game_dir = repo_root / "game"
    catalog_dirs = [
        game_dir / "spells" / "data",
        game_dir / "rpg" / "data",
        game_dir / "world" / "data",
    ]

    seen_ids: dict[str, Path] = {}
    item_rarities: dict[str, int] = {}
    boss_mythic_refs: list[tuple[Path, str]] = []
    quest_reward_refs: list[tuple[Path, str]] = []
    quest_acts = {"main": 0, "side": 0, "companion": 0}
    counts = {"SpellData": 0, "ItemData": 0, "EnemyProfile": 0, "BossProfile": 0, "DistrictData": 0, "QuestData": 0}
    errors: list[str] = []
    checked_files = 0

    for base_dir in catalog_dirs:
        if not base_dir.exists():
            continue
        for tres_file in sorted(base_dir.rglob("*.tres")):
            checked_files += 1
            text = tres_file.read_text(encoding="utf-8")

            sc_match = SCRIPT_CLASS_RE.search(text)
            sc_name = sc_match.group(1) if sc_match else ""
            if not sc_name:
                errors.append(f"{tres_file}: missing script_class header")
            elif sc_name in counts:
                counts[sc_name] += 1

            id_match = ID_RE.search(text)
            res_id = ""
            if not id_match:
                errors.append(f"{tres_file}: missing or empty id = &\"...\"")
            else:
                res_id = id_match.group(1)
                if res_id in seen_ids:
                    errors.append(
                        f"Duplicate resource id '&{res_id}' in {tres_file} and {seen_ids[res_id]}"
                    )
                seen_ids[res_id] = tres_file

            if sc_name == "ItemData" and res_id:
                rm = RARITY_RE.search(text)
                item_rarities[res_id] = int(rm.group(1)) if rm else 0

            if sc_name == "BossProfile":
                mm = MYTHIC_DROP_RE.search(text)
                if not mm:
                    errors.append(f"{tres_file}: BossProfile missing guaranteed_mythic_item_id")
                else:
                    boss_mythic_refs.append((tres_file, mm.group(1)))

            if sc_name == "QuestData":
                am = ACT_RE.search(text)
                act_val = int(am.group(1)) if am else 0
                if act_val in (0, 1, 2):
                    quest_acts["main"] += 1
                elif act_val == 3:
                    quest_acts["side"] += 1
                elif act_val == 4:
                    quest_acts["companion"] += 1
                rm = REWARD_ITEMS_RE.search(text)
                if rm:
                    for item_id in STRINGNAME_RE.findall(rm.group(1)):
                        quest_reward_refs.append((tres_file, item_id))

            for match in RES_PATH_RE.finditer(text):
                res_path = match.group(1)
                rel = res_path.removeprefix("res://")
                target = game_dir / rel
                if not target.exists():
                    errors.append(f"{tres_file}: broken reference '{res_path}' (missing {target})")

    # Milestone 4 catalog count & cross-reference assertions
    if counts["ItemData"] < 120:
        errors.append(f"Expected >= 120 ItemData resources, found {counts['ItemData']}")
    if counts["EnemyProfile"] != 12:
        errors.append(f"Expected 12 EnemyProfile families, found {counts['EnemyProfile']}")
    if counts["BossProfile"] != 5:
        errors.append(f"Expected 5 BossProfile bosses, found {counts['BossProfile']}")
    if quest_acts["main"] < 18:
        errors.append(f"Expected >= 18 Main Quests, found {quest_acts['main']}")
    if quest_acts["companion"] < 9:
        errors.append(f"Expected >= 9 Companion Quests, found {quest_acts['companion']}")
    if quest_acts["side"] < 30:
        errors.append(f"Expected >= 30 Side Quests, found {quest_acts['side']}")

    for boss_file, mythic_id in boss_mythic_refs:
        if mythic_id not in item_rarities:
            errors.append(f"{boss_file}: guaranteed_mythic_item_id '&{mythic_id}' does not exist in ItemData catalog")
        elif item_rarities[mythic_id] != 4:
            errors.append(f"{boss_file}: guaranteed_mythic_item_id '&{mythic_id}' is not MYTHIC (rarity={item_rarities[mythic_id]})")

    for q_file, reward_id in quest_reward_refs:
        if reward_id not in item_rarities:
            errors.append(f"{q_file}: reward_item_id '&{reward_id}' does not exist in ItemData catalog")

    print(
        f"[validate_catalog] Checked {checked_files} .tres catalog files, {len(seen_ids)} unique IDs "
        f"(Spells={counts['SpellData']}, Items={counts['ItemData']}, Enemies={counts['EnemyProfile']}, "
        f"Bosses={counts['BossProfile']}, Districts={counts['DistrictData']}, Quests={counts['QuestData']})."
    )
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("[validate_catalog] PASS: Zero duplicate IDs, valid boss Mythic drops, and zero orphan res:// references.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
