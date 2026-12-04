#!/usr/bin/env python3
"""Generate 512x512 hand-painted-style seamless textures for Modern Wizard101 prototype."""

from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SIZE = 512


def clamp_rgb(r: float, g: float, b: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(r))),
        max(0, min(255, int(g))),
        max(0, min(255, int(b))),
    )


def make_cobblestone(out_path: Path) -> None:
    rng = random.Random(42)
    img = Image.new("RGB", (SIZE, SIZE), (44, 32, 58))  # Deep plum mortar
    draw = ImageDraw.Draw(img)

    rows = 8
    row_h = SIZE // rows
    for r in range(rows):
        y0 = r * row_h
        cols = 6 if r % 2 == 0 else 5
        col_w = SIZE / cols
        offset = (col_w * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * col_w + offset) + rng.randint(-4, 4)
            x1 = int((c + 1) * col_w + offset) + rng.randint(-4, 4)
            pad = 5
            # Warm cobblestone palette (tan-lavender with subtle golden variation)
            base_r = 128 + rng.randint(-18, 22)
            base_g = 110 + rng.randint(-14, 18)
            base_b = 148 + rng.randint(-18, 20)

            rect = [x0 + pad, y0 + pad, x1 - pad, y0 + row_h - pad]
            if rect[2] <= rect[0] + 6 or rect[3] <= rect[1] + 6:
                continue

            # Dark bevel shadow
            draw.rounded_rectangle(rect, radius=12, fill=clamp_rgb(base_r * 0.72, base_g * 0.68, base_b * 0.80))
            # Mid stone body
            inner = [rect[0] + 3, rect[1] + 3, rect[2] - 4, rect[3] - 5]
            draw.rounded_rectangle(inner, radius=10, fill=clamp_rgb(base_r, base_g, base_b))
            # Top-left painterly warm highlight
            hi = [inner[0] + 3, inner[1] + 2, inner[2] - 8, inner[1] + max(8, (inner[3] - inner[1]) // 2)]
            draw.rounded_rectangle(hi, radius=7, fill=clamp_rgb(base_r + 22, base_g + 18, base_b + 14))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(out_path)


def make_roof_shingles(out_path: Path) -> None:
    rng = random.Random(101)
    img = Image.new("RGB", (SIZE, SIZE), (54, 24, 84))
    draw = ImageDraw.Draw(img)

    rows = 8
    cols = 8
    rh = SIZE // rows
    cw = SIZE // cols
    for r in range(rows + 1):
        y = r * rh
        off = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x = c * cw + off
            pr = 126 + rng.randint(-18, 22)
            pg = 54 + rng.randint(-12, 16)
            pb = 178 + rng.randint(-20, 22)
            # Scalloped rounded shingle bottom
            box = [x + 2, y - rh // 2, x + cw - 2, y + rh - 3]
            draw.rounded_rectangle(box, radius=20, fill=clamp_rgb(pr * 0.62, pg * 0.55, pb * 0.70))
            inner = [x + 4, y - rh // 2 + 2, x + cw - 4, y + rh - 8]
            draw.rounded_rectangle(inner, radius=18, fill=clamp_rgb(pr, pg, pb))
            hi = [x + 9, y + 4, x + cw - 12, y + rh - 14]
            draw.rounded_rectangle(hi, radius=12, fill=clamp_rgb(pr + 28, pg + 20, pb + 26))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(out_path)


def make_timber_planks(out_path: Path) -> None:
    rng = random.Random(202)
    img = Image.new("RGB", (SIZE, SIZE), (52, 28, 14))
    draw = ImageDraw.Draw(img)

    planks = 6
    ph = SIZE // planks
    for p in range(planks):
        y0 = p * ph
        y1 = (p + 1) * ph
        wr = 132 + rng.randint(-14, 16)
        wg = 82 + rng.randint(-10, 12)
        wb = 44 + rng.randint(-8, 10)
        draw.rectangle([0, y0 + 3, SIZE, y1 - 3], fill=clamp_rgb(wr, wg, wb))
        # Subtle warm grain streaks
        for _ in range(18):
            gy = rng.randint(y0 + 6, y1 - 6)
            delta = rng.randint(-18, 18)
            draw.line(
                [(0, gy), (SIZE, gy + rng.randint(-2, 2))],
                fill=clamp_rgb(wr + delta, wg + delta * 0.7, wb + delta * 0.5),
                width=rng.randint(1, 3),
            )
        # Stylized wood knot
        kx = rng.randint(60, SIZE - 60)
        ky = rng.randint(y0 + 18, y1 - 18)
        draw.ellipse([kx - 16, ky - 7, kx + 16, ky + 7], fill=clamp_rgb(wr - 28, wg - 22, wb - 14))
        draw.ellipse([kx - 8, ky - 3, kx + 8, ky + 3], fill=clamp_rgb(wr - 42, wg - 32, wb - 20))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(out_path)


def make_carved_stone(out_path: Path) -> None:
    rng = random.Random(303)
    img = Image.new("RGB", (SIZE, SIZE), (62, 54, 78))
    draw = ImageDraw.Draw(img)

    rows = 4
    rh = SIZE // rows
    for r in range(rows):
        y0 = r * rh
        cols = 3 if r % 2 == 0 else 4
        cw = SIZE // cols
        off = (cw // 2) if r % 2 == 1 else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + off
            x1 = x0 + cw
            sr = 166 + rng.randint(-14, 16)
            sg = 156 + rng.randint(-12, 14)
            sb = 178 + rng.randint(-14, 16)
            draw.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y0 + rh - 4], radius=10, fill=clamp_rgb(sr * 0.78, sg * 0.75, sb * 0.84))
            draw.rounded_rectangle([x0 + 8, y0 + 8, x1 - 9, y0 + rh - 10], radius=8, fill=clamp_rgb(sr, sg, sb))
            draw.rounded_rectangle([x0 + 12, y0 + 10, x1 - 18, y0 + rh // 2], radius=6, fill=clamp_rgb(sr + 18, sg + 16, sb + 14))

    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(out_path)


def make_plaster_wall(out_path: Path) -> None:
    rng = random.Random(404)
    img = Image.new("RGB", (SIZE, SIZE), (236, 222, 194))
    draw = ImageDraw.Draw(img)

    for _ in range(260):
        cx = rng.randint(0, SIZE)
        cy = rng.randint(0, SIZE)
        rx = rng.randint(14, 48)
        ry = rng.randint(10, 36)
        delta = rng.randint(-14, 12)
        col = clamp_rgb(236 + delta, 220 + delta, 192 + delta * 0.9)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)

    img = img.filter(ImageFilter.GaussianBlur(radius=6.0))
    img.save(out_path)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "game" / "assets" / "prototypes" / "textures"
    out_dir.mkdir(parents=True, exist_ok=True)

    make_cobblestone(out_dir / "cobblestone_albedo.png")
    make_roof_shingles(out_dir / "roof_shingles_albedo.png")
    make_timber_planks(out_dir / "timber_planks_albedo.png")
    make_carved_stone(out_dir / "carved_stone_albedo.png")
    make_plaster_wall(out_dir / "plaster_wall_albedo.png")
    print(f"[stylized-textures] Generated 5 seamless textures in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
