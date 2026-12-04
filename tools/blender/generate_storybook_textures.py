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
    """Muted warm parchment-sandstone & dove-grey storybook flagstones (no loud rainbow bricks)."""
    rng = random.Random(123)
    img = gouache_wash((122, 114, 102), seed=124, blotch_amp=8)  # Soft warm sepia mortar
    draw = ImageDraw.Draw(img)
    palette = [
        (184, 174, 154),  # Warm sandstone
        (172, 166, 154),  # Parchment stone
        (164, 160, 152),  # Dove-grey flagstone
        (188, 176, 150),  # Soft ochre-tan
        (152, 160, 140),  # Subtle mossy stone
    ]
    rows = 7
    rh = SIZE // rows
    for r in range(rows):
        y0 = r * rh
        cols = 5 if r % 2 == 0 else 4
        cw = SIZE / cols
        off = (cw * 0.5) if r % 2 == 1 else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off) + rng.randint(-8, 8)
            x1 = int((c + 1) * cw + off) + rng.randint(-8, 8)
            if x1 - x0 < 36:
                continue
            base = palette[rng.randint(0, len(palette) - 1)]
            d = rng.randint(-8, 8)
            br = max(0, min(255, base[0] + d))
            bg = max(0, min(255, base[1] + d))
            bb = max(0, min(255, base[2] + d))
            rect = [x0 + 6, y0 + 6, x1 - 6, y0 + rh - 6]
            draw.rounded_rectangle(rect, radius=20, fill=(br - 16, bg - 16, bb - 16), outline=(96, 86, 78), width=3)
            draw.rounded_rectangle([rect[0] + 6, rect[1] + 5, rect[2] - 7, rect[3] - 8], radius=16, fill=(br, bg, bb))
            # Subtle mossy corner tuft on occasional stones
            if rng.random() < 0.18:
                mx = rect[0] + rng.randint(4, 18)
                my = rect[3] - rng.randint(6, 18)
                draw.ellipse([mx - 10, my - 7, mx + 10, my + 7], fill=(124, 144, 98))
    img = img.filter(ImageFilter.GaussianBlur(radius=1.0))
    arr = np.asarray(img, dtype=np.float32)
    np_rng = np.random.default_rng(125)
    arr = np.clip(arr + np_rng.normal(0.0, 3.8, arr.shape), 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(out_path)


def make_grass_meadow(out_path: Path) -> None:
    """Lush hand-painted gouache meadow grass with soft brush strokes & subtle wildflowers."""
    img = gouache_wash((116, 144, 88), seed=211, blotch_amp=16)
    draw = ImageDraw.Draw(img)
    rng = random.Random(212)
    # Soft curved gouache grass tufts
    for _ in range(720):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        h = rng.randint(18, 44)
        lean = rng.randint(-12, 12)
        col = rng.choice([(92, 124, 70), (132, 160, 96), (106, 136, 78), (146, 170, 104)])
        draw.line([(x, y), (x + lean, y - h)], fill=col, width=rng.randint(3, 6))
    # Subtle tiny cream & golden wildflower flecks
    for _ in range(95):
        fx = rng.randint(12, SIZE - 12)
        fy = rng.randint(12, SIZE - 12)
        fcol = rng.choice([(236, 228, 194), (228, 198, 118), (218, 226, 206)])
        r = rng.randint(3, 6)
        draw.ellipse([fx - r, fy - r, fx + r, fy + r], fill=fcol)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    img.save(out_path)


def make_cliff_rock(out_path: Path) -> None:
    """Stratified natural storybook cliff rock with lichen & sepia fracture lines (NO brick grid)."""
    img = gouache_wash((128, 124, 118), seed=311, blotch_amp=16)
    draw = ImageDraw.Draw(img)
    rng = random.Random(312)
    # Organic stratified rock bands
    for _ in range(42):
        y = rng.randint(0, SIZE)
        pts = []
        for x in range(0, SIZE + 64, 64):
            pts.append((x, y + rng.randint(-22, 22)))
        col = rng.choice([(104, 100, 96), (146, 140, 132), (114, 112, 108)])
        draw.line(pts, fill=col, width=rng.randint(10, 26))
    # Soft lichen & moss patches
    for _ in range(38):
        cx = rng.randint(0, SIZE)
        cy = rng.randint(0, SIZE)
        rx = rng.randint(24, 72)
        ry = rng.randint(14, 42)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(118, 134, 96))
    img = img.filter(ImageFilter.GaussianBlur(radius=2.4))
    draw = ImageDraw.Draw(img)
    # Delicate hand-inked rock fracture creases
    for _ in range(28):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        pts = [(x, y)]
        for _seg in range(4):
            x += rng.randint(-70, 90)
            y += rng.randint(-35, 35)
            pts.append((x, y))
        draw.line(pts, fill=(76, 70, 66), width=3)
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
    make_grass_meadow(out_dir / "gouache_grass_meadow.png")
    make_cliff_rock(out_dir / "gouache_cliff_rock.png")
    print(f"[storybook-textures] Generated 12 1024x1024 gouache textures in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
