#!/usr/bin/env python3
"""Generate stylized arcane spire icon.png (256x256) and multi-size Windows icon.ico.

Pure Python stdlib (struct, zlib, math) — zero external dependencies.
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path


def render_icon_rgba(size: int) -> bytes:
    buf = bytearray(size * size * 4)
    cx = (size - 1) * 0.5
    cy = (size - 1) * 0.5
    rad = size * 0.48
    for y in range(size):
        for x in range(size):
            nx = (x - cx) / rad
            ny = (y - cy) / rad
            r = math.hypot(nx, ny)
            idx = (y * size + x) * 4

            if r > 1.0:
                buf[idx : idx + 4] = b"\x00\x00\x00\x00"
                continue

            # Deep celestial indigo-violet badge with golden outer ring & glowing cyan-gold rune star
            bg_r = int(28 + 38 * (1.0 - r))
            bg_g = int(18 + 26 * (1.0 - r))
            bg_b = int(68 + 64 * (1.0 - r))

            # Golden outer border ring
            if 0.86 <= r <= 0.98:
                bg_r, bg_g, bg_b = 242, 192, 68
            else:
                # 4-point arcane star + wizard spire silhouette
                star = abs(nx) * abs(ny)
                spire = (abs(nx) < (0.28 * (ny + 0.85))) and (-0.75 < ny < 0.72)
                if (star < 0.045 and r < 0.72) or (r < 0.18):
                    bg_r, bg_g, bg_b = 255, 224, 118
                elif spire:
                    bg_r, bg_g, bg_b = 148, 72, 232
                elif abs(r - 0.62) < 0.035:
                    bg_r, bg_g, bg_b = 88, 220, 250

            buf[idx] = max(0, min(255, bg_r))
            buf[idx + 1] = max(0, min(255, bg_g))
            buf[idx + 2] = max(0, min(255, bg_b))
            buf[idx + 3] = 255
    return bytes(buf)


def encode_png(size: int, rgba: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw_rows = bytearray()
    stride = size * 4
    for y in range(size):
        raw_rows.append(0)
        raw_rows.extend(rgba[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def build_ico(png_entries: list[tuple[int, bytes]]) -> bytes:
    count = len(png_entries)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + 16 * count
    dir_entries = bytearray()
    payload = bytearray()
    for size, png_bytes in png_entries:
        dim = 0 if size >= 256 else size
        dir_entries.extend(
            struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_bytes), offset)
        )
        payload.extend(png_bytes)
        offset += len(png_bytes)
    return header + bytes(dir_entries) + bytes(payload)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    assets_dir = repo_root / "game" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    entries: list[tuple[int, bytes]] = []
    for sz in (16, 32, 64, 256):
        png_bytes = encode_png(sz, render_icon_rgba(sz))
        entries.append((sz, png_bytes))
        if sz == 256:
            (assets_dir / "icon.png").write_bytes(png_bytes)

    (assets_dir / "icon.ico").write_bytes(build_ico(entries))
    print(f"[generate_app_icon] Generated {assets_dir / 'icon.png'} and {assets_dir / 'icon.ico'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
