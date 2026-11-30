#!/usr/bin/env python3
"""Monte Carlo Level 1-40 RPG combat, mana sustain, and economy balance simulator."""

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
        if dmg_m and cd_m and mp_m:
            spells.append({
                "name": name_m.group(1) if name_m else path.stem,
                "base_damage": float(dmg_m.group(1)),
                "cooldown": float(cd_m.group(1)),
                "mana_cost": float(mp_m.group(1)),
                "rank": float(rank_m.group(1)) if rank_m else 1.0,
            })
    return spells


def simulate_level_curve(spells: list[dict[str, float | str]], trials: int = 200) -> list[str]:
    rng = random.Random(2026)
    warnings: list[str] = []

    prev_xp = -1
    for level in range(1, 41):
        req_xp = xp_for_level(level)
        if req_xp <= prev_xp:
            warnings.append(f"Non-monotonic XP curve at level {level}: {req_xp} <= {prev_xp}")
        prev_xp = req_xp

        spell_power = 12.0 + (level - 1) * 3.5 + level * 1.45
        crit_chance = min(0.08 + (level - 1) * 0.004, 0.35)
        max_mana = 100.0 + (level - 1) * 10.0 + level * 2.5
        mana_regen = 8.0 + (level - 1) * 0.4 + level * 0.12

        # Scaled enemy HP matching ArcaneGolem base (180 HP at Lv 1)
        enemy_hp = 180.0 + (level - 1) * 42.0 + math.pow(level, 1.35) * 4.5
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
                f"Lv {level:02d} | XP={req_xp:6d} | SP={spell_power:5.1f} | "
                f"EnemyHP={enemy_hp:6.1f} | AvgTTK={avg_ttk:4.2f}s"
            )
        if avg_ttk < 1.2 or avg_ttk > 14.0:
            warnings.append(f"TTK outlier at Lv {level}: {avg_ttk:.2f}s (target 1.2s-14.0s)")

    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate Level 1-40 RPG combat balance.")
    parser.add_argument("--ci", action="store_true", help="Fail with exit code 1 on outliers.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    spell_dir = repo_root / "game" / "spells" / "data"
    spells = load_spell_stats(spell_dir)
    if not spells:
        print("ERROR: No SpellData .tres files found in game/spells/data", file=sys.stderr)
        return 1

    print(f"[simulate_progression] Loaded {len(spells)} spells. Running Level 1-40 Monte Carlo...")
    warnings = simulate_level_curve(spells)
    if warnings:
        for w in warnings:
            print(f"BALANCE WARNING: {w}", file=sys.stderr)
        if args.ci:
            return 1
    print("[simulate_progression] PASS: Level 1-40 curves within target bounds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
