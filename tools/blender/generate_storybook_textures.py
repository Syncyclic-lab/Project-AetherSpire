#!/usr/bin/env python3
"""Generate 1024x1024 matte hand-painted gouache & inked storybook textures for v4."""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024


def gouache_wash(base_rgb: tuple[int, int, int], seed: int, blotch_amp: int = 16) -> Image.Image:
    rng = random.Random(seed)
    img = Image.new("RGB", (SIZE, SIZE), base_rgb)
    draw = ImageDraw.Draw(img)
    for _ in range(420):
        cx = rng.randint(0, SIZE)
        cy = rng.randint(0, SIZE)
        rx = rng.randint(24, 96)
        ry = rng.randint(18, 84)
        d = rng.randint(-blotch_amp, blotch_amp)
        col = tuple(max(0, min(255, c + d)) for c in base_rgb)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(radius=9.0))
    # Subtle cold-press watercolor pigment speckles
    arr = np.asarray(img, dtype=np.float32)
    np_rng = np.random.default_rng(seed)
    noise = np_rng.normal(0.0, 4.5, arr.shape)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def make_fabric_navy(out_path: Path) -> None:
    img = gouache_wash((56, 72, 104), seed=11, blotch_amp=14)
    draw = ImageDraw.Draw(img)
    # Subtle stitched seam lines
    for y in [SIZE - 52, SIZE - 36]:
        for x in range(8, SIZE, 28):
            draw.line([(x, y), (x + 14, y)], fill=(196, 178, 148), width=3)
    img.save(out_path)


def make_fabric_teal(out_path: Path) -> None:
    img = gouache_wash((58, 108, 96), seed=22, blotch_amp=15)
    draw = ImageDraw.Draw(img)
    # Subtle hand-inked botanical rune stitch marks (matching Ref #1)
    rng = random.Random(23)
    for _ in range(28):
        x = rng.randint(64, SIZE - 64)
        y = rng.randint(64, SIZE - 140)
        draw.line([(x, y), (x, y + 36)], fill=(34, 62, 54), width=4)
        draw.arc([x - 14, y - 6, x + 14, y + 18], 0, 270, fill=(34, 62, 54), width=3)
    img.save(out_path)


def make_fabric_crimson(out_path: Path) -> None:
    img = gouache_wash((144, 52, 54), seed=33, blotch_amp=16)
    draw = ImageDraw.Draw(img)
    # Quilted gold scrollwork embroidery (matching Ref #2 shoulder pad)
    step = 128
    for r in range(0, SIZE, step):
        for c in range(0, SIZE, step):
            draw.arc([c + 14, r + 14, c + step - 14, r + step - 14], 20, 320, fill=(214, 168, 86), width=4)
            draw.ellipse([c + step // 2 - 8, r + step // 2 - 8, c + step // 2 + 8, r + step // 2 + 8], outline=(214, 168, 86), width=3)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(out_path)


def make_fabric_ochre(out_path: Path) -> None:
    img = gouache_wash((142, 122, 82), seed=44, blotch_amp=18)
    draw = ImageDraw.Draw(img)
    # Layered scalloped feather-cloak ink strokes
    rows, cols = 8, 8
    rh, cw = SIZE // rows, SIZE // cols
    for r in range(rows + 1):
        off = (cw // 2) if r % 2 == 1 else 0
        for c in range(-1, cols + 1):
            x, y = c * cw + off, r * rh
            draw.arc([x + 6, y - rh // 2, x + cw - 6, y + rh - 6], 15, 165, fill=(68, 52, 38), width=4)
            draw.line([(x + cw // 2, y), (x + cw // 2, y + rh - 16)], fill=(178, 158, 114), width=3)
    img.save(out_path)


def make_mushroom_cap(out_path: Path) -> None:
    img = gouache_wash((156, 178, 108), seed=55, blotch_amp=18)
    draw = ImageDraw.Draw(img)
    # Soft painterly cap contour rings & natural spots (matching Ref #1)
    rng = random.Random(56)
    for y in range(120, SIZE - 120, 140):
        draw.line([(0, y), (SIZE, y + rng.randint(-12, 12))], fill=(128, 152, 86), width=5)
    for _ in range(42):
        cx = rng.randint(40, SIZE - 40)
        cy = rng.randint(40, SIZE - 40)
        rx = rng.randint(14, 34)
        ry = rng.randint(10, 24)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(184, 202, 134))
    img = img.filter(ImageFilter.GaussianBlur(radius=2.5))
    img.save(out_path)


def make_fur_cream(out_path: Path) -> None:
    img = gouache_wash((232, 224, 202), seed=66, blotch_amp=14)
    draw = ImageDraw.Draw(img)
    rng = random.Random(67)
    for _ in range(380):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        draw.arc([x - 18, y - 14, x + 18, y + 18], 20, 160, fill=(142, 128, 108), width=3)
    img.save(out_path)


def make_steel_brushed(out_path: Path) -> None:
    img = gouache_wash((168, 178, 184), seed=77, blotch_amp=16)
    draw = ImageDraw.Draw(img)
    rng = random.Random(78)
    for _ in range(140):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        ln = rng.randint(40, 180)
        col = (212, 220, 224) if rng.random() > 0.45 else (112, 122, 132)
        draw.line([(x, y), (x + ln, y + rng.randint(-12, 12))], fill=col, width=2)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    img.save(out_path)


def make_linen_wraps(out_path: Path) -> None:
    img = gouache_wash((196, 188, 164), seed=88, blotch_amp=14)
    draw = ImageDraw.Draw(img)
    # Diagonal inked bandage wrap bands (matching Ref #1 forearm & scabbard wraps!)
    for offset in range(-SIZE, SIZE * 2, 74):
        draw.line([(offset, 0), (offset + SIZE // 3, SIZE)], fill=(48, 38, 34), width=6)
        draw.line([(offset + 8, 0), (offset + SIZE // 3 + 8, SIZE)], fill=(220, 212, 190), width=4)
    img.save(out_path)


def make_leather_worn(out_path: Path) -> None:
    img = gouache_wash((106, 68, 46), seed=99, blotch_amp=16)
    draw = ImageDraw.Draw(img)
    for sy in [48, SIZE - 48]:
        draw.line([(0, sy), (SIZE, sy)], fill=(58, 34, 22), width=5)
        for sx in range(8, SIZE, 28):
            draw.line([(sx, sy - 6), (sx + 14, sy - 6)], fill=(186, 152, 108), width=3)
    img.save(out_path)


def make_cobble_storybook(out_path: Path) -> None:
    rng = random.Random(123)
    img = Image.new("RGB", (SIZE, SIZE), (108, 104, 92))  # Warm dusty mortar
    draw = ImageDraw.Draw(img)
    rows = 8
    rh = SIZE // rows
    for r in range(rows):
        y0 = r * rh
        cols = 6 if r % 2 == 0 else 5
        cw = SIZE / cols
        off = (cw * 0.5) if r % 2 == 1 else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off) + rng.randint(-6, 6)
            x1 = int((c + 1) * cw + off) + rng.randint(-6, 6)
            if x1 - x0 < 28:
                continue
            # Muted warm parchment-stone & mossy-sage storybook palette (ZERO neon!)
            mossy = rng.random() < 0.22
            br = (146 if mossy else 174) + rng.randint(-14, 14)
            bg = (160 if mossy else 166) + rng.randint(-12, 12)
            bb = (122 if mossy else 150) + rng.randint(-12, 12)
            rect = [x0 + 7, y0 + 7, x1 - 7, y0 + rh - 7]
            draw.rounded_rectangle(rect, radius=18, fill=(br - 24, bg - 24, bb - 24), outline=(58, 50, 48), width=4)
            draw.rounded_rectangle([rect[0] + 6, rect[1] + 5, rect[2] - 8, rect[3] - 9], radius=14, fill=(br, bg, bb))
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(out_path)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "game" / "assets" / "prototypes" / "textures_v4"
    out_dir.mkdir(parents=True, exist_ok=True)

    make_fabric_navy(out_dir / "gouache_fabric_navy.png")
    make_fabric_teal(out_dir / "gouache_fabric_teal.png")
    make_fabric_crimson(out_dir / "gouache_fabric_crimson.png")
    make_fabric_ochre(out_dir / "gouache_fabric_ochre.png")
    make_mushroom_cap(out_dir / "gouache_mushroom_cap.png")
    make_fur_cream(out_dir / "gouache_fur_cream.png")
    make_steel_brushed(out_dir / "gouache_steel_brushed.png")
    make_linen_wraps(out_dir / "gouache_linen_wraps.png")
    make_leather_worn(out_dir / "gouache_leather_worn.png")
    make_cobble_storybook(out_dir / "gouache_cobble_storybook.png")
    print(f"[storybook-textures] Generated 10 1024x1024 gouache textures in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
