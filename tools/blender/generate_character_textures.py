#!/usr/bin/env python3
"""Generate 1024x1024 hand-painted stylized Albedo + Normal maps for v3 HD Characters."""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024


def height_to_normal(height_img: Image.Image, strength: float = 3.2) -> Image.Image:
    """Convert grayscale height PIL Image [0..255] into tangent-space RGB normal map."""
    h = np.asarray(height_img.convert("L"), dtype=np.float32) / 255.0
    # Wrap-around Sobel gradients for seamless tiling
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    dz = np.ones_like(h)
    norm = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    nx = (-dx / norm) * 0.5 + 0.5
    ny = (-dy / norm) * 0.5 + 0.5
    nz = (dz / norm) * 0.5 + 0.5
    rgb = np.stack([nx, ny, nz], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def make_ornate_robe(
    albedo_path: Path,
    normal_path: Path,
    base_rgb: tuple[int, int, int],
    trim_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    seed: int,
) -> None:
    rng = random.Random(seed)
    # 1. Base woven velvet with vertical drape folds
    y_idx, x_idx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    fold = 0.5 + 0.5 * np.sin((x_idx / SIZE) * math.pi * 16.0)
    micro_weave = 0.5 + 0.5 * np.sin(x_idx * 0.75) * np.sin(y_idx * 0.75)
    vert_grad = 0.86 + 0.18 * (1.0 - y_idx / SIZE)  # Slightly darker near hem, richer at chest

    shade = (0.86 + 0.14 * fold) * (0.96 + 0.04 * micro_weave) * vert_grad
    r = np.clip(base_rgb[0] * shade, 0, 255)
    g = np.clip(base_rgb[1] * shade, 0, 255)
    b = np.clip(base_rgb[2] * shade, 0, 255)
    img = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), mode="RGB")
    height = Image.fromarray(np.clip((115 + 32 * fold + 8 * micro_weave), 0, 255).astype(np.uint8), mode="L")

    draw = ImageDraw.Draw(img)
    hdraw = ImageDraw.Draw(height)

    # 2. Subtle starry/diamond arcane brocade motif across body
    step = 128
    for row in range(0, SIZE - 200, step):
        off = (step // 2) if ((row // step) % 2 == 1) else 0
        for col in range(-step, SIZE + step, step):
            cx = col + off
            cy = row + 64
            s = 16
            pts = [(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)]
            draw.polygon(pts, outline=accent_rgb, width=2)
            draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=trim_rgb)
            hdraw.polygon(pts, outline=195, width=3)

    # 3. Ornate Gold Filigree Hem Border Band (near bottom of UV: y in [830..1000])
    # In Godot/glTF, v=0 is bottom (row SIZE-1 in PIL) and v=1 is top (row 0 in PIL)
    band_top = SIZE - 190
    band_bot = SIZE - 26
    draw.rectangle([0, band_top, SIZE, band_bot], fill=(base_rgb[0] // 2, base_rgb[1] // 2, base_rgb[2] // 2))
    # Double gold piping rails
    for y_rail, w_rail in [(band_top, 12), (band_top + 22, 6), (band_bot - 22, 6), (band_bot - 10, 12)]:
        draw.rectangle([0, y_rail, SIZE, y_rail + w_rail], fill=trim_rgb)
        hdraw.rectangle([0, y_rail, SIZE, y_rail + w_rail], fill=240)

    # Repeated golden arcane diamonds & scalloped arches inside hem band
    mid_y = (band_top + band_bot) // 2
    for cx in range(32, SIZE, 64):
        d = 28
        diamond = [(cx, mid_y - d), (cx + d, mid_y), (cx, mid_y + d), (cx - d, mid_y)]
        draw.polygon(diamond, fill=accent_rgb, outline=trim_rgb, width=5)
        hdraw.polygon(diamond, fill=215, outline=250, width=5)
        draw.ellipse([cx - 8, mid_y - 8, cx + 8, mid_y + 8], fill=trim_rgb)
        hdraw.ellipse([cx - 8, mid_y - 8, cx + 8, mid_y + 8], fill=255)
        # Side filigree scrolls
        draw.arc([cx - 32, mid_y - 36, cx + 32, mid_y + 36], 20, 160, fill=trim_rgb, width=4)
        draw.arc([cx - 32, mid_y - 36, cx + 32, mid_y + 36], 200, 340, fill=trim_rgb, width=4)

    # 4. Subtle painted brush softness
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    height = height.filter(ImageFilter.GaussianBlur(radius=1.0))
    img.save(albedo_path)
    height_to_normal(height, strength=3.4).save(normal_path)


def make_starry_lining(albedo_path: Path) -> None:
    rng = random.Random(77)
    y_idx, x_idx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    nebula = 0.5 + 0.5 * np.sin(x_idx * 0.012 + np.cos(y_idx * 0.015) * 2.0)
    r = np.clip(18 + 38 * nebula, 0, 255)
    g = np.clip(14 + 26 * nebula, 0, 255)
    b = np.clip(58 + 72 * nebula, 0, 255)
    img = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)

    stars = []
    for _ in range(180):
        sx = rng.randint(12, SIZE - 12)
        sy = rng.randint(12, SIZE - 12)
        sr = rng.choice([2, 3, 4, 6])
        col = rng.choice([(255, 224, 120), (190, 232, 255), (255, 196, 255)])
        if sr >= 6:
            # 4-point arcane sparkle star
            draw.polygon([(sx, sy - 10), (sx + 3, sy - 3), (sx + 10, sy), (sx + 3, sy + 3), (sx, sy + 10), (sx - 3, sy + 3), (sx - 10, sy), (sx - 3, sy - 3)], fill=col)
            stars.append((sx, sy))
        else:
            draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)

    # Delicate golden constellation lines
    for i in range(min(18, len(stars) - 1)):
        p1 = stars[i]
        p2 = stars[i + 1]
        if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 260:
            draw.line([p1, p2], fill=(170, 145, 92), width=2)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(albedo_path)


def make_leather_stitched(albedo_path: Path, normal_path: Path) -> None:
    rng = random.Random(303)
    img = Image.new("RGB", (SIZE, SIZE), (74, 42, 24))
    height = Image.new("L", (SIZE, SIZE), 120)
    draw = ImageDraw.Draw(img)
    hdraw = ImageDraw.Draw(height)

    # Subtle pebbled leather blotches
    for _ in range(900):
        cx = rng.randint(0, SIZE)
        cy = rng.randint(0, SIZE)
        rad = rng.randint(6, 22)
        d = rng.randint(-12, 14)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(max(0, 74 + d), max(0, 42 + d // 2), max(0, 24 + d // 3)))
        hdraw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=max(0, min(255, 120 + d * 2)))

    # Double golden stitched seams near edges
    for sy in [56, SIZE - 56]:
        draw.line([(0, sy), (SIZE, sy)], fill=(42, 22, 12), width=6)
        hdraw.line([(0, sy), (SIZE, sy)], fill=70, width=6)
        for sx in range(8, SIZE, 28):
            draw.rounded_rectangle([sx, sy - 4, sx + 16, sy + 4], radius=3, fill=(224, 178, 76))
            hdraw.rounded_rectangle([sx, sy - 4, sx + 16, sy + 4], radius=3, fill=220)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.7))
    height = height.filter(ImageFilter.GaussianBlur(radius=1.0))
    img.save(albedo_path)
    height_to_normal(height, strength=3.0).save(normal_path)


def make_gold_filigree(albedo_path: Path, normal_path: Path) -> None:
    img = Image.new("RGB", (SIZE, SIZE), (222, 168, 46))
    height = Image.new("L", (SIZE, SIZE), 128)
    draw = ImageDraw.Draw(img)
    hdraw = ImageDraw.Draw(height)

    step = 128
    for y in range(0, SIZE, step):
        for x in range(0, SIZE, step):
            # Engraved scrollwork medallions
            draw.ellipse([x + 12, y + 12, x + step - 12, y + step - 12], outline=(168, 112, 22), width=8)
            draw.ellipse([x + 24, y + 24, x + step - 24, y + step - 24], fill=(248, 206, 86), outline=(255, 234, 148), width=4)
            hdraw.ellipse([x + 12, y + 12, x + step - 12, y + step - 12], outline=64, width=8)
            hdraw.ellipse([x + 24, y + 24, x + step - 24, y + step - 24], fill=228, outline=255, width=4)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    height = height.filter(ImageFilter.GaussianBlur(radius=1.2))
    img.save(albedo_path)
    height_to_normal(height, strength=3.6).save(normal_path)


def make_grimoire_pages(albedo_path: Path) -> None:
    img = Image.new("RGB", (SIZE, SIZE), (242, 226, 192))
    draw = ImageDraw.Draw(img)

    # Subtle aged parchment vignette border
    draw.rectangle([18, 18, SIZE - 18, SIZE - 18], outline=(182, 146, 94), width=10)
    draw.rectangle([38, 38, SIZE - 38, SIZE - 38], outline=(202, 152, 54), width=4)

    # Illuminated Arcane Magic Circle in upper half
    cx, cy = SIZE // 2, 340
    draw.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], outline=(156, 62, 196), width=10)
    draw.ellipse([cx - 172, cy - 172, cx + 172, cy + 172], outline=(218, 158, 36), width=6)
    # Hexagram inside magic circle
    pts1 = [(cx + math.cos(math.radians(a)) * 168, cy + math.sin(math.radians(a)) * 168) for a in [270, 30, 150]]
    pts2 = [(cx + math.cos(math.radians(a)) * 168, cy + math.sin(math.radians(a)) * 168) for a in [90, 210, 330]]
    draw.polygon(pts1, outline=(218, 158, 36), width=6)
    draw.polygon(pts2, outline=(156, 62, 196), width=6)
    draw.ellipse([cx - 48, cy - 48, cx + 48, cy + 48], fill=(238, 194, 86), outline=(142, 52, 186), width=6)

    # Stylized handwritten rune script lines in lower half
    rng = random.Random(505)
    for row in range(620, 930, 38):
        x = 96
        while x < SIZE - 120:
            w = rng.randint(24, 96)
            col = (146, 48, 178) if (row == 620 and x == 96) else (76, 52, 38)
            draw.rounded_rectangle([x, row, min(SIZE - 96, x + w), row + 12], radius=4, fill=col)
            x += w + rng.randint(14, 28)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    img.save(albedo_path)


def make_runestone_armor(albedo_path: Path, normal_path: Path) -> None:
    rng = random.Random(808)
    img = Image.new("RGB", (SIZE, SIZE), (96, 88, 118))
    height = Image.new("L", (SIZE, SIZE), 130)
    draw = ImageDraw.Draw(img)
    hdraw = ImageDraw.Draw(height)

    # Chiseled stone plate grid
    for r in range(4):
        for c in range(4):
            x0, y0 = c * 256, r * 256
            x1, y1 = x0 + 256, y0 + 256
            d = rng.randint(-12, 12)
            draw.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], radius=18, fill=(84 + d, 78 + d, 108 + d), outline=(48, 40, 68), width=8)
            draw.rounded_rectangle([x0 + 20, y0 + 20, x1 - 24, y1 - 24], radius=12, fill=(112 + d, 104 + d, 134 + d))
            hdraw.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], radius=18, fill=175, outline=40, width=10)
            # Engraved glowing-rimmed arcane rune glyph in each plate
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            draw.polygon([(cx, cy - 52), (cx + 38, cy), (cx, cy + 52), (cx - 38, cy)], outline=(96, 224, 255), width=7)
            draw.line([(cx, cy - 72), (cx, cy + 72)], fill=(96, 224, 255), width=5)
            hdraw.polygon([(cx, cy - 52), (cx + 38, cy), (cx, cy + 52), (cx - 38, cy)], outline=48, width=9)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.7))
    height = height.filter(ImageFilter.GaussianBlur(radius=1.2))
    img.save(albedo_path)
    height_to_normal(height, strength=3.8).save(normal_path)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "game" / "assets" / "prototypes" / "textures"
    out_dir.mkdir(parents=True, exist_ok=True)

    make_ornate_robe(
        out_dir / "robe_ornate_purple_albedo.png",
        out_dir / "robe_ornate_purple_normal.png",
        base_rgb=(112, 34, 152),
        trim_rgb=(245, 196, 64),
        accent_rgb=(54, 168, 214),
        seed=11,
    )
    make_ornate_robe(
        out_dir / "robe_ornate_azure_albedo.png",
        out_dir / "robe_ornate_azure_normal.png",
        base_rgb=(36, 128, 198),
        trim_rgb=(248, 206, 82),
        accent_rgb=(132, 222, 255),
        seed=22,
    )
    make_starry_lining(out_dir / "starry_lining_albedo.png")
    make_leather_stitched(out_dir / "leather_stitched_albedo.png", out_dir / "leather_stitched_normal.png")
    make_gold_filigree(out_dir / "gold_filigree_albedo.png", out_dir / "gold_filigree_normal.png")
    make_grimoire_pages(out_dir / "grimoire_pages_albedo.png")
    make_runestone_armor(out_dir / "runestone_armor_albedo.png", out_dir / "runestone_armor_normal.png")
    print(f"[character-textures] Generated 11 high-res 1024x1024 albedo & normal maps in {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
