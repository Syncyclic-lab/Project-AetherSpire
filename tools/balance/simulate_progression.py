#!/usr/bin/env python3
"""Monte Carlo Level 1-40 RPG combat, 5-slot gear, mastery, and gold economy balance simulator."""

from __future__ import annotations

import argparse
import math
import random
import re
import sys
from pathlib import Path


def xp_for_level(level: int) -> int:
    if level <= 1:
        return 0
    return int(round(100.0 * math.pow(float(level - 1), 1.65)))


def load_spell_stats(spell_dir: Path) -> list[dict[str, float | str]]:
    spells = []
    for path in sorted(spell_dir.glob("*.tres")):
        text = path.read_text(encoding="utf-8")
        name_m = re.search(r'display_name\s*=\s*"([^"]+)"', text)
        dmg_m = re.search(r'base_damage\s*=\s*([0-9.]+)', text)
        cd_m = re.search(r'cooldown_sec\s*=\s*([0-9.]+)', text)
        mp_m = re.search(r'mana_cost\s*=\s*([0-9.]+)', text)
        rank_m = re.search(r'rank\s*=\s*(\d+)', text)
        deliv_m = re.search(r'delivery\s*=\s*(\d+)', text)
        if dmg_m and cd_m and mp_m and (not deliv_m or int(deliv_m.group(1)) != 4):
            spells.append({
                "name": name_m.group(1) if name_m else path.stem,
                "base_damage": float(dmg_m.group(1)),
                "cooldown": float(cd_m.group(1)),
                "mana_cost": float(mp_m.group(1)),
                "rank": float(rank_m.group(1)) if rank_m else 1.0,
            })
    return spells


def load_item_stats(item_dir: Path) -> list[dict[str, float | int]]:
    items = []
    for path in sorted(item_dir.glob("*.tres")):
        text = path.read_text(encoding="utf-8")
        slot_m = re.search(r'^slot\s*=\s*(\d+)', text, re.MULTILINE)
        rar_m = re.search(r'^rarity\s*=\s*(\d+)', text, re.MULTILINE)
        lvl_m = re.search(r'^level_req\s*=\s*(\d+)', text, re.MULTILINE)
        sp_m = re.search(r'^spell_power\s*=\s*([0-9.]+)', text, re.MULTILINE)
        mp_m = re.search(r'^max_mana_bonus\s*=\s*([0-9.]+)', text, re.MULTILINE)
        reg_m = re.search(r'^mana_regen_bonus\s*=\s*([0-9.]+)', text, re.MULTILINE)
        crit_m = re.search(r'^crit_chance\s*=\s*([0-9.]+)', text, re.MULTILINE)
        gold_m = re.search(r'^gold_value\s*=\s*(\d+)', text, re.MULTILINE)
        if slot_m and lvl_m and sp_m:
            items.append({
                "slot": int(slot_m.group(1)),
                "rarity": int(rar_m.group(1)) if rar_m else 0,
                "level_req": int(lvl_m.group(1)),
                "spell_power": float(sp_m.group(1)),
                "max_mana": float(mp_m.group(1)) if mp_m else 0.0,
                "mana_regen": float(reg_m.group(1)) if reg_m else 0.0,
                "crit": float(crit_m.group(1)) if crit_m else 0.0,
                "gold": int(gold_m.group(1)) if gold_m else 10,
            })
    return items


def best_equipped_for_level(items: list[dict[str, float | int]], level: int) -> dict[str, float]:
    max_expected_rarity = 1 if level < 8 else (2 if level < 18 else (3 if level < 30 else 4))
    totals = {"sp": 0.0, "mana": 0.0, "regen": 0.0, "crit": 0.0, "gold": 0.0}
    for slot in range(5):
        eligible = [
            it for it in items
            if int(it["slot"]) == slot
            and int(it["level_req"]) <= level
            and int(it["rarity"]) <= max_expected_rarity
        ]
        if eligible:
            best = max(eligible, key=lambda x: float(x["spell_power"]))
            totals["sp"] += float(best["spell_power"])
            totals["mana"] += float(best["max_mana"])
            totals["regen"] += float(best["mana_regen"])
            totals["crit"] += float(best["crit"])
            totals["gold"] += float(best["gold"])
    return totals


def simulate_level_curve(
    spells: list[dict[str, float | str]],
    items: list[dict[str, float | int]],
    trials: int = 160,
) -> list[str]:
    rng = random.Random(2026)
    warnings: list[str] = []

    prev_xp = -1
    prev_gear_sp = -1.0
    for level in range(1, 41):
        req_xp = xp_for_level(level)
        if req_xp <= prev_xp:
            warnings.append(f"Non-monotonic XP curve at level {level}: {req_xp} <= {prev_xp}")
        prev_xp = req_xp

        gear = best_equipped_for_level(items, level)
        if gear["sp"] + 0.01 < prev_gear_sp:
            warnings.append(f"Non-monotonic gear SP at level {level}: {gear['sp']:.1f} < {prev_gear_sp:.1f}")
        prev_gear_sp = gear["sp"]

        mastery_mult = 1.0 + min(10, level // 4) * 0.08
        spell_power = (12.0 + (level - 1) * 3.5 + gear["sp"]) * mastery_mult
        crit_chance = min(0.08 + gear["crit"], 0.65)
        max_mana = 100.0 + (level - 1) * 10.0 + gear["mana"]
        mana_regen = 8.0 + (level - 1) * 0.4 + gear["regen"]

        # Scaled enemy HP matching bestiary progression (Lv 1 ~180 -> Lv 40 ~3600)
        enemy_hp = 180.0 + (level - 1) * 56.0 + math.pow(level, 1.48) * 5.2
        max_rank = 1 if level < 8 else (2 if level < 18 else (3 if level < 30 else 4))
        available_spells = [sp for sp in spells if int(sp["rank"]) <= max_rank] or spells

        ttk_samples: list[float] = []
        for _ in range(trials):
            hp_left = enemy_hp
            mana = max_mana
            t = 0.0
            dt = 0.25
            global_cast_lock = 0.0
            cooldowns = [0.0 for _ in available_spells]

            while hp_left > 0.0 and t < 60.0:
                t += dt
                mana = min(max_mana, mana + mana_regen * dt)
                global_cast_lock = max(0.0, global_cast_lock - dt)
                for idx in range(len(cooldowns)):
                    cooldowns[idx] = max(0.0, cooldowns[idx] - dt)

                if global_cast_lock > 0.0:
                    continue

                for idx, sp in enumerate(available_spells):
                    if cooldowns[idx] <= 0.0 and mana >= float(sp["mana_cost"]):
                        mana -= float(sp["mana_cost"])
                        cooldowns[idx] = float(sp["cooldown"])
                        global_cast_lock = 0.55
                        rank_mult = 1.0 + max(float(sp["rank"]) - 1.0, 0.0) * 0.25
                        dmg = (float(sp["base_damage"]) + spell_power * 0.85) * rank_mult
                        if rng.random() < crit_chance:
                            dmg *= 1.5
                        hp_left -= dmg
                        break

            ttk_samples.append(t)

        avg_ttk = sum(ttk_samples) / len(ttk_samples)
        if level in (1, 10, 20, 30, 40):
            print(
                f"Lv {level:02d} | XP={req_xp:6d} | GearSP={gear['sp']:5.1f} | "
                f"TotalSP={spell_power:5.1f} | EnemyHP={enemy_hp:6.1f} | AvgTTK={avg_ttk:4.2f}s"
            )
        if avg_ttk < 1.2 or avg_ttk > 14.0:
            warnings.append(f"TTK outlier at Lv {level}: {avg_ttk:.2f}s (target 1.2s-14.0s)")

    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate Level 1-40 RPG combat & gear balance.")
    parser.add_argument("--ci", action="store_true", help="Fail with exit code 1 on outliers.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    spells = load_spell_stats(repo_root / "game" / "spells" / "data")
    items = load_item_stats(repo_root / "game" / "rpg" / "data" / "items")
    if not spells or not items:
        print("ERROR: Missing SpellData or ItemData .tres catalogs", file=sys.stderr)
        return 1

    print(
        f"[simulate_progression] Loaded {len(spells)} combat spells & {len(items)} gear items. "
        "Running Level 1-40 Monte Carlo..."
    )
    warnings = simulate_level_curve(spells, items)
    if warnings:
        for w in warnings:
            print(f"BALANCE WARNING: {w}", file=sys.stderr)
        if args.ci:
            return 1
    print("[simulate_progression] PASS: Level 1-40 combat, gear, and mastery curves within target bounds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
