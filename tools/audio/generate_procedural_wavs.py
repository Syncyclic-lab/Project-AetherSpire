#!/usr/bin/env python3
"""Generate 100% procedural CC0 WAV audio stems, spell SFX, and Jolt debris Foley.

Pure Python stdlib (wave, math, struct, random) — zero external dependencies.
Outputs 16-bit 22050Hz mono WAV files into game/assets/audio/.
"""

from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 22050


def write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        clamped = [max(-0.98, min(0.98, s)) for s in samples]
        raw = struct.pack(f"<{len(clamped)}h", *[int(s * 32767.0) for s in clamped])
        wf.writeframes(raw)


def gen_stem_exploration(duration: float = 4.0) -> list[float]:
    notes = [261.63, 329.63, 392.00, 523.25, 440.00, 392.00, 329.63, 293.66]
    total = int(SAMPLE_RATE * duration)
    step_len = total // len(notes)
    out = []
    for i in range(total):
        t = i / SAMPLE_RATE
        note_idx = min(i // step_len, len(notes) - 1)
        local_t = (i % step_len) / SAMPLE_RATE
        freq = notes[note_idx]
        env = math.exp(-local_t * 3.2) * min(1.0, local_t * 40.0)
        pad = 0.14 * math.sin(2.0 * math.pi * 130.81 * t)
        harp = 0.28 * env * (math.sin(2.0 * math.pi * freq * t) + 0.35 * math.sin(4.0 * math.pi * freq * t))
        out.append(pad + harp)
    return out


def gen_stem_combat(duration: float = 4.0) -> list[float]:
    bass_notes = [146.83, 146.83, 174.61, 196.00, 146.83, 130.81, 164.81, 196.00]
    total = int(SAMPLE_RATE * duration)
    step_len = total // len(bass_notes)
    out = []
    for i in range(total):
        t = i / SAMPLE_RATE
        idx = min(i // step_len, len(bass_notes) - 1)
        local_t = (i % step_len) / SAMPLE_RATE
        freq = bass_notes[idx]
        pulse = math.exp(-local_t * 5.5)
        bass = 0.32 * pulse * (math.sin(2.0 * math.pi * freq * t) + 0.5 * math.sin(4.0 * math.pi * freq * t))
        arp = 0.16 * math.sin(2.0 * math.pi * (freq * 4.0) * t) * (0.5 + 0.5 * math.sin(2.0 * math.pi * 4.0 * t))
        out.append(bass + arp)
    return out


def gen_stem_boss(duration: float = 4.0) -> list[float]:
    total = int(SAMPLE_RATE * duration)
    out = []
    for i in range(total):
        t = i / SAMPLE_RATE
        beat = (i % (SAMPLE_RATE // 2)) / SAMPLE_RATE
        hit = math.exp(-beat * 8.0)
        drone = 0.28 * math.sin(2.0 * math.pi * 110.0 * t) + 0.18 * math.sin(2.0 * math.pi * 164.81 * t)
        brass = 0.24 * hit * math.sin(2.0 * math.pi * 220.0 * t + 0.6 * math.sin(2.0 * math.pi * 55.0 * t))
        out.append(drone + brass)
    return out


def gen_spell_sfx(base_freq: float, end_freq: float, noise_mix: float, duration: float = 0.45) -> list[float]:
    rng = random.Random(int(base_freq * 10))
    total = int(SAMPLE_RATE * duration)
    out = []
    phase = 0.0
    for i in range(total):
        u = i / max(total - 1, 1)
        freq = base_freq + (end_freq - base_freq) * u
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.sin(math.pi * min(1.0, u * 8.0)) * math.exp(-u * 4.2)
        tone = math.sin(phase) + 0.35 * math.sin(phase * 2.0)
        noise = rng.uniform(-1.0, 1.0)
        out.append(0.55 * env * ((1.0 - noise_mix) * tone + noise_mix * noise))
    return out


def gen_debris_foley(material: str, duration: float = 0.28) -> list[float]:
    rng = random.Random(hash(material) & 0xFFFF)
    total = int(SAMPLE_RATE * duration)
    out = []
    for i in range(total):
        t = i / SAMPLE_RATE
        u = i / max(total - 1, 1)
        if material == "wood":
            env = math.exp(-u * 11.0)
            s = 0.6 * math.sin(2.0 * math.pi * 240.0 * t) + 0.4 * rng.uniform(-1.0, 1.0)
        elif material == "masonry":
            env = math.exp(-u * 8.5)
            s = 0.5 * math.sin(2.0 * math.pi * 115.0 * t) + 0.5 * rng.uniform(-1.0, 1.0)
        else:
            # arcane crystal chime shatter
            env = math.exp(-u * 6.5)
            s = (
                0.45 * math.sin(2.0 * math.pi * 1480.0 * t)
                + 0.35 * math.sin(2.0 * math.pi * 2217.0 * t)
                + 0.2 * rng.uniform(-1.0, 1.0)
            )
        out.append(0.62 * env * s)
    return out


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    audio_dir = repo_root / "game" / "assets" / "audio"

    assets = {
        "stem_exploration.wav": gen_stem_exploration(),
        "stem_combat.wav": gen_stem_combat(),
        "stem_boss.wav": gen_stem_boss(),
        "sfx_cast_pyre.wav": gen_spell_sfx(320.0, 140.0, 0.45),
        "sfx_cast_frost.wav": gen_spell_sfx(1240.0, 1860.0, 0.20),
        "sfx_cast_tempest.wav": gen_spell_sfx(680.0, 180.0, 0.55),
        "sfx_cast_astral.wav": gen_spell_sfx(520.0, 1040.0, 0.15),
        "sfx_combo_burst.wav": gen_spell_sfx(440.0, 1320.0, 0.30, 0.65),
        "sfx_debris_wood.wav": gen_debris_foley("wood"),
        "sfx_debris_masonry.wav": gen_debris_foley("masonry"),
        "sfx_debris_crystal.wav": gen_debris_foley("crystal"),
    }

    for fname, samples in assets.items():
        write_wav(audio_dir / fname, samples)

    print(f"[generate_procedural_wavs] Generated {len(assets)} procedural WAV assets in {audio_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
