#!/usr/bin/env python3
"""
Deterministic generator for Create: Ammoworks Reintroduced assets & data:
  - Extracts and tints textures from /tmp/prma.jar (pure-Python PNG RGBA manipulation)
  - Generates item models, fluid blockstates/models, en_us.json & ko_kr.json
  - Generates all 51 Create 6.0.10 + TaCZ 1.21.1 JSON recipes
"""

from __future__ import annotations

import json
import struct
import urllib.request
import zipfile
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MOD_ID = "create_ammoworks"
ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "src" / "main" / "resources"
ASSETS = RES / "assets" / MOD_ID
DATA = RES / "data" / MOD_ID
PRMA_JAR = Path("/tmp/prma.jar")
PRMA_URL = "https://cdn.modrinth.com/data/xs8lcts0/versions/kPQmixfM/prma-1.20.1-0.4.4-cr6.0-SIMPLE-beta-all.jar?mr_download_reason=standalone"


# ---------------------------------------------------------------------------
# Pure-Python PNG reader/writer & RGBA tinting (no external Pillow required)
# ---------------------------------------------------------------------------

def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png_rgba(raw: bytes) -> Tuple[int, int, List[bytearray]]:
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    pos = 8
    width = height = bit_depth = color_type = 0
    palette: List[Tuple[int, int, int]] = []
    trns: bytes = b""
    idat = bytearray()

    while pos < len(raw):
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        ctype = raw[pos + 4:pos + 8]
        cdata = raw[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", cdata)
        elif ctype == b"PLTE":
            palette = [(cdata[i], cdata[i + 1], cdata[i + 2]) for i in range(0, len(cdata), 3)]
        elif ctype == b"tRNS":
            trns = cdata
        elif ctype == b"IDAT":
            idat.extend(cdata)
        elif ctype == b"IEND":
            break

    if bit_depth not in (4, 8):
        raise ValueError(f"Unsupported bit_depth={bit_depth}")

    if bit_depth == 4:
        bpp = 1
        stride = (width + 1) // 2
    else:
        bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
        stride = width * bpp
    decompressed = zlib.decompress(bytes(idat))

    rows: List[bytearray] = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(height):
        filt = decompressed[idx]
        idx += 1
        cur = bytearray(decompressed[idx:idx + stride])
        idx += stride
        if filt == 1:
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + _paeth(a, b, c)) & 0xFF
        rows.append(cur)
        prev = cur

    rgba_rows: List[bytearray] = []
    for row in rows:
        out = bytearray(width * 4)
        for x in range(width):
            if color_type == 6:
                out[x * 4:x * 4 + 4] = row[x * 4:x * 4 + 4]
            elif color_type == 2:
                out[x * 4:x * 4 + 3] = row[x * 3:x * 3 + 3]
                out[x * 4 + 3] = 255
            elif color_type == 3:
                pi = ((row[x >> 1] >> (4 if (x & 1) == 0 else 0)) & 0x0F) if bit_depth == 4 else row[x]
                r, g, b = palette[pi]
                a = trns[pi] if pi < len(trns) else 255
                out[x * 4:x * 4 + 4] = bytes((r, g, b, a))
            elif color_type == 4:
                v, a = row[x * 2], row[x * 2 + 1]
                out[x * 4:x * 4 + 4] = bytes((v, v, v, a))
            elif color_type == 0:
                v = row[x]
                out[x * 4:x * 4 + 4] = bytes((v, v, v, 255))
        rgba_rows.append(out)
    return width, height, rgba_rows


def encode_png_rgba(width: int, height: int, rgba_rows: List[bytearray]) -> bytes:
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw = bytearray()
    for row in rgba_rows:
        raw.append(0)
        raw.extend(row)
    idat = zlib.compress(bytes(raw), 9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def tint_png(raw: bytes, rgb_mult: Tuple[float, float, float], desaturate: float = 0.0) -> bytes:
    w, h, rows = decode_png_rgba(raw)
    rm, gm, bm = rgb_mult
    for row in rows:
        for i in range(0, len(row), 4):
            a = row[i + 3]
            if a == 0:
                continue
            r, g, b = row[i], row[i + 1], row[i + 2]
            if desaturate > 0.0:
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                r = r * (1.0 - desaturate) + lum * desaturate
                g = g * (1.0 - desaturate) + lum * desaturate
                b = b * (1.0 - desaturate) + lum * desaturate
            row[i] = max(0, min(255, int(r * rm)))
            row[i + 1] = max(0, min(255, int(g * gm)))
            row[i + 2] = max(0, min(255, int(b * bm)))
    return encode_png_rgba(w, h, rows)


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 1. Textures, Models, Blockstates, Lang
# ---------------------------------------------------------------------------

MC_CLIENT_JAR = ROOT / "build" / "moddev" / "artifacts" / "neoforge-21.1.268-client-extra-aka-minecraft-resources.jar"


def _grain_hash(x: int, y: int, seed: int = 0) -> float:
    n = (x * 73856093 ^ y * 19349663 ^ seed * 83492791) & 0xFFFFFFFF
    n = ((n >> 13) ^ n) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _make_canvas(w: int = 16, h: int = 16) -> List[bytearray]:
    return [bytearray(w * 4) for _ in range(h)]


def _set_px(rows: List[bytearray], x: int, y: int, rgba: Tuple[int, int, int, int]) -> None:
    if 0 <= y < len(rows) and 0 <= x * 4 < len(rows[y]):
        rows[y][x * 4:x * 4 + 4] = bytes(rgba)


def _draw_pixel_sprite(
    pattern: List[str],
    palette: Dict[str, Tuple[int, int, int]],
) -> bytes:
    """Draw a crisp 16x16 RGBA sprite from a 16-row ASCII pattern."""
    rows = _make_canvas(16, 16)
    for y, line in enumerate(pattern[:16]):
        for x, ch in enumerate(line[:16]):
            if ch in palette:
                r, g, b = palette[ch]
                _set_px(rows, x, y, (r, g, b, 255))
    return encode_png_rgba(16, 16, rows)


def generate_textures() -> None:
    if not MC_CLIENT_JAR.is_file():
        raise FileNotFoundError(f"Missing Minecraft resources jar: {MC_CLIENT_JAR}")

    with zipfile.ZipFile(MC_CLIENT_JAR, "r") as mcz:
        powder_w, powder_h, powder_rows = decode_png_rgba(
            mcz.read("assets/minecraft/textures/block/white_concrete_powder.png")
        )
        bucket_w, bucket_h, bucket_rows = decode_png_rgba(
            mcz.read("assets/minecraft/textures/item/bucket.png")
        )
        water_w, water_h, water_rows = decode_png_rgba(
            mcz.read("assets/minecraft/textures/item/water_bucket.png")
        )

    # ------------------------------------------------------------------
    # 1. Coarse Flowing-Powder Fluid Textures (non-interpolated)
    # ------------------------------------------------------------------
    fluid_dir = ASSETS / "textures" / "block" / "fluid"
    fluid_dir.mkdir(parents=True, exist_ok=True)

    # 5-step discrete granular powder palettes
    powder_palettes: Dict[str, List[Tuple[int, int, int]]] = {
        "standard_gunpowder_mix": [
            (34, 34, 38),
            (54, 54, 60),
            (74, 74, 82),
            (98, 98, 106),
            (132, 132, 140),
        ],
        "refined_gunpowder_mix": [
            (36, 48, 54),
            (58, 76, 86),
            (84, 110, 122),
            (114, 144, 156),
            (164, 196, 208),
        ],
        "boosted_gunpowder_mix": [
            (46, 34, 30),
            (70, 48, 38),
            (138, 72, 32),
            (228, 124, 36),
            (255, 190, 64),
        ],
    }

    def sample_grain_color(name: str, x: int, y: int, seed: int) -> Tuple[int, int, int]:
        px = x % powder_w
        py = y % powder_h
        r = powder_rows[py][px * 4]
        g = powder_rows[py][px * 4 + 1]
        b = powder_rows[py][px * 4 + 2]
        lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
        # Normalize concrete_powder luminance around 0.85..1.0 and blend with sharp per-pixel grain hash
        norm_lum = max(0.0, min(1.0, (lum - 0.72) / 0.28))
        grain = 0.45 * norm_lum + 0.55 * _grain_hash(x, y, seed)
        pal = powder_palettes[name]
        if name == "boosted_gunpowder_mix":
            # ~60% dark scorched gunpowder, ~25% ember-coated, ~15% bright blaze flecks
            if grain < 0.30:
                return pal[0]
            if grain < 0.60:
                return pal[1]
            if grain < 0.85:
                return pal[2]
            if grain < 0.94:
                return pal[3]
            return pal[4]
        idx = min(4, int(grain * 5.0))
        return pal[idx]

    still_mcmeta = json.dumps({"animation": {"frametime": 3, "interpolate": False}}, indent=2) + "\n"
    flow_mcmeta = json.dumps({"animation": {"frametime": 1, "interpolate": False}}, indent=2) + "\n"

    col_phase = [0, 3, 1, 5, 2, 7, 4, 0, 6, 2, 5, 1, 4, 7, 3, 6]
    for seed_idx, name in enumerate(FLUIDS):
        # Still: 16x256 (16 frames of 16x16)
        still_rows: List[bytearray] = []
        for frame in range(16):
            for y in range(16):
                row = bytearray(16 * 4)
                for x in range(16):
                    shift_y = (y - ((frame + col_phase[x]) // 2)) % 16
                    tumble_x = (x + (1 if ((frame + y) % 7 == 0) else 0)) % 16
                    cr, cg, cb = sample_grain_color(name, tumble_x, shift_y, seed_idx + 11)
                    row[x * 4:x * 4 + 4] = bytes((cr, cg, cb, 255))
                still_rows.append(row)
        (fluid_dir / f"{name}_still.png").write_bytes(encode_png_rgba(16, 256, still_rows))
        (fluid_dir / f"{name}_still.png.mcmeta").write_text(still_mcmeta, encoding="utf-8")

        # Flow: 32x512 (16 frames of 32x32)
        flow_rows: List[bytearray] = []
        for frame in range(16):
            for y in range(32):
                row = bytearray(32 * 4)
                for x in range(32):
                    shift_y = (y - (frame * 2 + (x % 3))) % 32
                    cr, cg, cb = sample_grain_color(name, x, shift_y, seed_idx + 29)
                    row[x * 4:x * 4 + 4] = bytes((cr, cg, cb, 255))
                flow_rows.append(row)
        (fluid_dir / f"{name}_flow.png").write_bytes(encode_png_rgba(32, 512, flow_rows))
        (fluid_dir / f"{name}_flow.png.mcmeta").write_text(flow_mcmeta, encoding="utf-8")

    # ------------------------------------------------------------------
    # 2. Granular Powder Bucket Textures (16x16)
    # ------------------------------------------------------------------
    item_dir = ASSETS / "textures" / "item"
    item_dir.mkdir(parents=True, exist_ok=True)

    fill_mask = set()
    for y in range(bucket_h):
        for x in range(bucket_w):
            b_px = bucket_rows[y][x * 4:x * 4 + 4]
            w_px = water_rows[y][x * 4:x * 4 + 4]
            if b_px != w_px:
                fill_mask.add((x, y))
    # Add 1px heaped/bumpy powder mound along top of fill
    heaped_mask = set(fill_mask)
    for x, y in list(fill_mask):
        if (x, y - 1) not in fill_mask and y - 1 >= 0 and (x % 2 == 0):
            heaped_mask.add((x, y - 1))

    for seed_idx, name in enumerate(FLUIDS):
        rows = [bytearray(r) for r in bucket_rows]
        for x, y in heaped_mask:
            cr, cg, cb = sample_grain_color(name, x, y, seed_idx + 41)
            _set_px(rows, x, y, (cr, cg, cb, 255))
        (item_dir / f"{name}_bucket.png").write_bytes(encode_png_rgba(16, 16, rows))

    # ------------------------------------------------------------------
    # 3. Clean 16x16 Placeholder Item Textures (37 items)
    # ------------------------------------------------------------------
    PAL_BRASS = {"O": (74, 52, 18), "S": (168, 124, 42), "M": (222, 178, 72), "H": (250, 222, 132)}
    PAL_ANNEALED = {"O": (78, 42, 24), "S": (172, 104, 54), "M": (220, 148, 84), "H": (248, 196, 136)}
    PAL_COPPER = {"O": (76, 36, 22), "S": (164, 84, 52), "M": (214, 122, 82), "H": (244, 168, 130)}
    PAL_ZINC = {"O": (44, 58, 60), "S": (110, 136, 138), "M": (158, 186, 186), "H": (206, 228, 226)}
    PAL_IRON = {"O": (46, 46, 50), "S": (116, 116, 122), "M": (168, 168, 174), "H": (220, 220, 226)}
    PAL_SHOTGUN = {
        "O": (74, 52, 18), "S": (168, 124, 42), "M": (222, 178, 72), "H": (250, 222, 132),
        "R": (92, 20, 20), "r": (186, 44, 44), "h": (224, 72, 72), "D": (42, 42, 46),
    }

    def add_incomplete(pal: Dict[str, Tuple[int, int, int]]) -> Dict[str, Tuple[int, int, int]]:
        p = dict(pal)
        p["D"] = (48, 48, 54)
        p["P"] = (92, 92, 100)
        return p

    sprites: Dict[str, Tuple[List[str], Dict[str, Tuple[int, int, int]]]] = {
        # Blanks (10x10 stamped disc)
        "brass_blank": ([
            "................",
            "................",
            ".....OOOOOO.....",
            "...OOHMMMMSSO...",
            "..OHMMHHHHMMSSO.",
            "..OMHHMMMMMMMSO.",
            ".OHMMHMMMMMMSSSO",
            ".OMMMMMMMMMMSSSO",
            ".OMMMMMMMMMMSSSO",
            ".OSMMMMMMMMSSSO.",
            "..OSSSSSSSSSSO..",
            "..OSSSSSSSSSSO..",
            "...OSSSSSSSSO...",
            ".....OOOOOO.....",
            "................",
            "................",
        ], PAL_BRASS),
        "annealed_brass_blank": ([
            "................",
            "................",
            ".....OOOOOO.....",
            "...OOHMMMMSSO...",
            "..OHMMHHHHMMSSO.",
            "..OMHHMMMMMMMSO.",
            ".OHMMHMMMMMMSSSO",
            ".OMMMMMMMMMMSSSO",
            ".OMMMMMMMMMMSSSO",
            ".OSMMMMMMMMSSSO.",
            "..OSSSSSSSSSSO..",
            "..OSSSSSSSSSSO..",
            "...OSSSSSSSSO...",
            ".....OOOOOO.....",
            "................",
            "................",
        ], PAL_ANNEALED),

        # Casings (8)
        "small_pistol_casing": ([
            "................",
            "................",
            "................",
            "................",
            "......OOOO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            "....OSSSSSSO....",
            "....OOOOOOOO....",
            "................",
            "................",
            "................",
        ], PAL_BRASS),
        "heavy_pistol_casing": ([
            "................",
            "................",
            "................",
            ".....OOOOOO.....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
        ], PAL_BRASS),
        "shotgun_hull": ([
            "................",
            "................",
            ".....RRRRRR.....",
            "....RhrrrrrR....",
            "....RhrrrrrR....",
            "....RhrrrrrR....",
            "....RrrrrrrR....",
            "....RrrrrrrR....",
            "....RrrrrrrR....",
            "....OOOOOOOO....",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
        ], PAL_SHOTGUN),
        "small_rifle_casing": ([
            "................",
            "......OOOO......",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            "....OOHMMSOO....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
        ], PAL_ANNEALED),
        "medium_rifle_casing": ([
            "................",
            ".....OOOOOO.....",
            "....OHMMMMSO....",
            "....OMMMMSSO....",
            "...OOHMMMMSSOO..",
            "...OHMMMMMMSSO..",
            "...OHMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OSSSSSSSSSO..",
            "..OSSSSSSSSSSSO.",
            "..OOOOOOOOOOOOO.",
            "................",
            "................",
            "................",
        ], PAL_ANNEALED),
        "battle_rifle_casing": ([
            ".....OOOOOO.....",
            "....OHMMMMSO....",
            "....OHMMMMSO....",
            "....OMMMMSSO....",
            "...OOHMMMMSSOO..",
            "...OHMMMMMMSSO..",
            "...OHMMMMMMSSO..",
            "...OHMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OSSSSSSSSSO..",
            "..OSSSSSSSSSSSO.",
            "..OOOOOOOOOOOOO.",
            "................",
            "................",
        ], PAL_ANNEALED),
        "magnum_casing": ([
            ".....OOOOOO.....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
        ], PAL_ANNEALED),
        "antimateriel_casing": ([
            ".....OOOOOO.....",
            "....OHMMMMSO....",
            "....OHMMMMSO....",
            "...OOHMMMMSSOO..",
            "..OOHMMMMMMSSOO.",
            "..OHMMMMMMMMSSO.",
            "..OHMMMMMMMMSSO.",
            "..OHMMMMMMMMSSO.",
            "..OHMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OSSSSSSSSSSSO.",
            ".OSSSSSSSSSSSSSO",
            ".OOOOOOOOOOOOOOO",
            "................",
        ], PAL_ANNEALED),

        # Incomplete Casings (8)
        "incomplete_small_pistol_casing": ([
            "................",
            "................",
            "................",
            "......DDDD......",
            ".....ODPPDO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            "....OSSSSSSO....",
            "....OOOOOOOO....",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_BRASS)),
        "incomplete_heavy_pistol_casing": ([
            "................",
            "................",
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_BRASS)),
        "incomplete_shotgun_hull": ([
            "................",
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....RhrrrrrR....",
            "....RhrrrrrR....",
            "....RrrrrrrR....",
            "....RrrrrrrR....",
            "....RrrrrrrR....",
            "....OOOOOOOO....",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_SHOTGUN)),
        "incomplete_small_rifle_casing": ([
            "......DDDD......",
            ".....ODPPDO.....",
            ".....OHMMSO.....",
            "....OOHMMSOO....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_ANNEALED)),
        "incomplete_medium_rifle_casing": ([
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OMMMMSSO....",
            "...OOHMMMMSSOO..",
            "...OHMMMMMMSSO..",
            "...OHMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OSSSSSSSSSO..",
            "..OSSSSSSSSSSSO.",
            "..OOOOOOOOOOOOO.",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_ANNEALED)),
        "incomplete_battle_rifle_casing": ([
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OHMMMMSO....",
            "....OMMMMSSO....",
            "...OOHMMMMSSOO..",
            "...OHMMMMMMSSO..",
            "...OHMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OMMMMMMMSSO..",
            "...OSSSSSSSSSO..",
            "..OSSSSSSSSSSSO.",
            "..OOOOOOOOOOOOO.",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_ANNEALED)),
        "incomplete_magnum_casing": ([
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            "...OSSSSSSSSSO..",
            "...OOOOOOOOOOO..",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_ANNEALED)),
        "incomplete_antimateriel_casing": ([
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OHMMMMSO....",
            "...OOHMMMMSSOO..",
            "..OOHMMMMMMSSOO.",
            "..OHMMMMMMMMSSO.",
            "..OHMMMMMMMMSSO.",
            "..OHMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OMMMMMMMMMSSO.",
            "..OSSSSSSSSSSSO.",
            ".OSSSSSSSSSSSSSO",
            ".OOOOOOOOOOOOOOO",
            "................",
            "................",
        ], add_incomplete(PAL_ANNEALED)),

        # Bullet Sub-parts (9)
        "unformed_copper_bullet": ([
            "................",
            "................",
            "................",
            "................",
            "......OOOO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_COPPER),
        "zinc_core": ([
            "................",
            "................",
            ".......OO.......",
            "......OHSO......",
            "......OHSO......",
            "......OMSO......",
            "......OMSO......",
            "......OMSO......",
            "......OSSO......",
            "......OSSO......",
            ".......OO.......",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_ZINC),
        "copper_jacket": ([
            "................",
            "................",
            "................",
            ".....OO..OO.....",
            "....OHSOOSSO....",
            "....OHS..SSO....",
            "....OMS..SSO....",
            "....OMS..SSO....",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            ".....OOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_COPPER),
        "iron_core": ([
            "................",
            "................",
            "......OOOO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_IRON),
        "zinc_jacket": ([
            "................",
            "................",
            "....OO....OO....",
            "...OHSO..OSSO...",
            "...OHS....SSO...",
            "...OMS....SSO...",
            "...OMS....SSO...",
            "...OMMMMMMSSO...",
            "...OSSSSSSSSO...",
            "....OOOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_ZINC),
        "iron_penetrator": ([
            "................",
            ".......OO.......",
            "......OHSO......",
            "......OHSO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_IRON),
        "copper_jacket": ([
            "................",
            "................",
            ".....OO..OO.....",
            "....OHSOOSSO....",
            "....OHS..SSO....",
            "....OMS..SSO....",
            "....OMS..SSO....",
            "....OMS..SSO....",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            ".....OOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_BRASS),
        "heavy_iron_penetrator": ([
            ".......OO.......",
            "......OHSO......",
            "......OHSO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_IRON),
        "heavy_copper_jacket": ([
            "................",
            "....OO....OO....",
            "...OHSO..OSSO...",
            "...OHS....SSO...",
            "...OHS....SSO...",
            "...OMS....SSO...",
            "...OMS....SSO...",
            "...OMS....SSO...",
            "...OMMMMMMSSO...",
            "...OSSSSSSSSO...",
            "....OOOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_BRASS),

        # Finished Bullets (6)
        "light_copper_bullet": ([
            "................",
            "................",
            ".......OO.......",
            "......OHSO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_COPPER),
        "fmj_bullet": ([
            "................",
            ".......OO.......",
            "......OHSO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_COPPER),
        "heavy_bullet": ([
            "................",
            "................",
            ".....OOOOOO.....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            ".....OOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_ZINC),
        "ap_bullet": ([
            ".......OO.......",
            "......OSSO......",
            ".....OSSSSO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], PAL_BRASS),
        "precision_heavy_bullet": ([
            ".......OO.......",
            "......OHSO......",
            "......OHSO......",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            ".....OSSSSSO....",
            "......OOOOO.....",
            "................",
            "................",
            "................",
            "................",
        ], PAL_BRASS),
        "shotgun_pellet_cluster": ([
            "................",
            "................",
            "....OOO..OOO....",
            "...OHMSOOHMSO...",
            "...OMSSOOMSSO...",
            "....OOO..OOO....",
            ".......OOO......",
            "......OHMSO.....",
            "....OOOMSSOOOO..",
            "...OHMSO.OHMMSO.",
            "...OMSSO.OMMSSO.",
            "....OOO...OOOO..",
            "................",
            "................",
            "................",
            "................",
        ], PAL_IRON),

        # Incomplete Bullets (4)
        "incomplete_fmj_bullet": ([
            "................",
            ".......OO.......",
            "......ODPO......",
            ".....ODPPDO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_COPPER)),
        "incomplete_heavy_bullet": ([
            "................",
            "................",
            ".....DDDDDD.....",
            "....ODPPPPDO....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OSSSSSSSO...",
            ".....OOOOOOO....",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_ZINC)),
        "incomplete_ap_bullet": ([
            ".......DD.......",
            "......ODPO......",
            ".....ODPPDO.....",
            ".....OHMMSO.....",
            ".....OHMMSO.....",
            ".....OMMSSO.....",
            ".....OMMSSO.....",
            ".....OSSSSO.....",
            "......OOOO......",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_BRASS)),
        "incomplete_precision_heavy_bullet": ([
            ".......DD.......",
            "......ODPO......",
            "......ODPO......",
            ".....ODPPDO.....",
            ".....OHMMSO.....",
            "....OHMMMMSSO...",
            "....OHMMMMSSO...",
            "....OMMMMMSSO...",
            "....OMMMMMSSO...",
            ".....OSSSSSO....",
            "......OOOOO.....",
            "................",
            "................",
            "................",
            "................",
            "................",
        ], add_incomplete(PAL_BRASS)),
    }

    for item_id, (pattern, pal) in sprites.items():
        (item_dir / f"{item_id}.png").write_bytes(_draw_pixel_sprite(pattern, pal))

    print(f"Generated {len(sprites) + len(FLUIDS)} 16x16 item textures and {len(FLUIDS) * 2} granular powder fluid textures.")


ALL_ITEMS = [
    "standard_gunpowder_mix_bucket",
    "refined_gunpowder_mix_bucket",
    "boosted_gunpowder_mix_bucket",
    "brass_blank",
    "annealed_brass_blank",
    "small_pistol_casing",
    "heavy_pistol_casing",
    "shotgun_hull",
    "small_rifle_casing",
    "medium_rifle_casing",
    "battle_rifle_casing",
    "magnum_casing",
    "antimateriel_casing",
    "incomplete_small_pistol_casing",
    "incomplete_heavy_pistol_casing",
    "incomplete_shotgun_hull",
    "incomplete_small_rifle_casing",
    "incomplete_medium_rifle_casing",
    "incomplete_battle_rifle_casing",
    "incomplete_magnum_casing",
    "incomplete_antimateriel_casing",
    "unformed_copper_bullet",
    "zinc_core",
    "iron_core",
    "zinc_jacket",
    "copper_jacket",
    "heavy_copper_jacket",
    "light_copper_bullet",
    "fmj_bullet",
    "heavy_bullet",
    "ap_bullet",
    "precision_heavy_bullet",
    "shotgun_pellet_cluster",
    "incomplete_fmj_bullet",
    "incomplete_heavy_bullet",
    "incomplete_ap_bullet",
    "incomplete_precision_heavy_bullet",
]

FLUIDS = ["standard_gunpowder_mix", "refined_gunpowder_mix", "boosted_gunpowder_mix"]


def generate_models_and_lang() -> None:
    for item_id in ALL_ITEMS:
        write_json(
            ASSETS / "models" / "item" / f"{item_id}.json",
            {
                "parent": "minecraft:item/generated",
                "textures": {"layer0": f"{MOD_ID}:item/{item_id}"},
            },
        )

    for fluid_id in FLUIDS:
        write_json(
            ASSETS / "blockstates" / f"{fluid_id}.json",
            {"variants": {"": {"model": f"{MOD_ID}:block/{fluid_id}"}}},
        )
        write_json(
            ASSETS / "models" / "block" / f"{fluid_id}.json",
            {"textures": {"particle": f"{MOD_ID}:block/fluid/{fluid_id}_still"}},
        )

    en_us = {
        "itemGroup.create_ammoworks": "Create: Ammoworks Reintroduced",
        "emi.category.create_ammoworks.ammo_overview": "Ammo Production Overview",
        "gui.create_ammoworks.ammo_overview.title": "Ammo Production Overview",
        "gui.create_ammoworks.ammo_overview.casing": "Casing",
        "gui.create_ammoworks.ammo_overview.bullet": "Bullet",
        "gui.create_ammoworks.ammo_overview.propellant": "Propellant",
        "gui.create_ammoworks.ammo_overview.assembly": "Assembly",
        "gui.create_ammoworks.ammo_overview.yield": "1 Blank → %sx",
        "gui.create_ammoworks.ammo_overview.blasting": "Bulk Blasting (Annealing)",
        "gui.create_ammoworks.ammo_overview.propellant_mb": "%s mB",
        "fluid_type.create_ammoworks.standard_gunpowder_mix": "Standard Gunpowder Mix",
        "fluid_type.create_ammoworks.refined_gunpowder_mix": "Refined Gunpowder Mix",
        "fluid_type.create_ammoworks.boosted_gunpowder_mix": "Boosted Gunpowder Mix",
        "block.create_ammoworks.standard_gunpowder_mix": "Standard Gunpowder Mix",
        "block.create_ammoworks.refined_gunpowder_mix": "Refined Gunpowder Mix",
        "block.create_ammoworks.boosted_gunpowder_mix": "Boosted Gunpowder Mix",
        "item.create_ammoworks.standard_gunpowder_mix_bucket": "Standard Gunpowder Mix Bucket",
        "item.create_ammoworks.refined_gunpowder_mix_bucket": "Refined Gunpowder Mix Bucket",
        "item.create_ammoworks.boosted_gunpowder_mix_bucket": "Boosted Gunpowder Mix Bucket",
        "item.create_ammoworks.brass_blank": "Brass Blank",
        "item.create_ammoworks.annealed_brass_blank": "Annealed Brass Blank",
        "item.create_ammoworks.small_pistol_casing": "Small Pistol Casing",
        "item.create_ammoworks.heavy_pistol_casing": "Heavy Pistol Casing",
        "item.create_ammoworks.shotgun_hull": "Shotgun Hull",
        "item.create_ammoworks.small_rifle_casing": "Small Rifle Casing",
        "item.create_ammoworks.medium_rifle_casing": "Medium Rifle Casing",
        "item.create_ammoworks.battle_rifle_casing": "Battle Rifle Casing",
        "item.create_ammoworks.magnum_casing": "Magnum Casing",
        "item.create_ammoworks.antimateriel_casing": "Antimateriel Casing",
        "item.create_ammoworks.incomplete_small_pistol_casing": "Incomplete Small Pistol Casing",
        "item.create_ammoworks.incomplete_heavy_pistol_casing": "Incomplete Heavy Pistol Casing",
        "item.create_ammoworks.incomplete_shotgun_hull": "Incomplete Shotgun Hull",
        "item.create_ammoworks.incomplete_small_rifle_casing": "Incomplete Small Rifle Casing",
        "item.create_ammoworks.incomplete_medium_rifle_casing": "Incomplete Medium Rifle Casing",
        "item.create_ammoworks.incomplete_battle_rifle_casing": "Incomplete Battle Rifle Casing",
        "item.create_ammoworks.incomplete_magnum_casing": "Incomplete Magnum Casing",
        "item.create_ammoworks.incomplete_antimateriel_casing": "Incomplete Antimateriel Casing",
        "item.create_ammoworks.unformed_copper_bullet": "Unformed Copper Bullet",
        "item.create_ammoworks.zinc_core": "Zinc Core",
        "item.create_ammoworks.iron_core": "Iron Core",
        "item.create_ammoworks.zinc_jacket": "Zinc Jacket",
        "item.create_ammoworks.copper_jacket": "Copper Jacket",
        "item.create_ammoworks.heavy_copper_jacket": "Heavy Copper Jacket",
        "item.create_ammoworks.light_copper_bullet": "Light Copper Bullet",
        "item.create_ammoworks.fmj_bullet": "FMJ Bullet",
        "item.create_ammoworks.heavy_bullet": "Heavy Bullet",
        "item.create_ammoworks.ap_bullet": "AP Bullet",
        "item.create_ammoworks.precision_heavy_bullet": "Precision Heavy Bullet",
        "item.create_ammoworks.shotgun_pellet_cluster": "Shotgun Pellet Cluster",
        "item.create_ammoworks.incomplete_fmj_bullet": "Incomplete FMJ Bullet",
        "item.create_ammoworks.incomplete_heavy_bullet": "Incomplete Heavy Bullet",
        "item.create_ammoworks.incomplete_ap_bullet": "Incomplete AP Bullet",
        "item.create_ammoworks.incomplete_precision_heavy_bullet": "Incomplete Precision Heavy Bullet",
    }

    ko_kr = {
        "itemGroup.create_ammoworks": "Create: Ammoworks Reintroduced",
        "emi.category.create_ammoworks.ammo_overview": "탄약 제조 공정도",
        "gui.create_ammoworks.ammo_overview.title": "탄약 제조 공정도",
        "gui.create_ammoworks.ammo_overview.casing": "탄피",
        "gui.create_ammoworks.ammo_overview.bullet": "탄두",
        "gui.create_ammoworks.ammo_overview.propellant": "장약",
        "gui.create_ammoworks.ammo_overview.assembly": "조립",
        "gui.create_ammoworks.ammo_overview.yield": "원판 1개 → %s개",
        "gui.create_ammoworks.ammo_overview.blasting": "대량 제련 (열처리)",
        "gui.create_ammoworks.ammo_overview.propellant_mb": "%s mB",
        "fluid_type.create_ammoworks.standard_gunpowder_mix": "표준 화약 믹스",
        "fluid_type.create_ammoworks.refined_gunpowder_mix": "정제 화약 믹스",
        "fluid_type.create_ammoworks.boosted_gunpowder_mix": "강장 화약 믹스",
        "block.create_ammoworks.standard_gunpowder_mix": "표준 화약 믹스",
        "block.create_ammoworks.refined_gunpowder_mix": "정제 화약 믹스",
        "block.create_ammoworks.boosted_gunpowder_mix": "강장 화약 믹스",
        "item.create_ammoworks.standard_gunpowder_mix_bucket": "표준 화약 믹스 양동이",
        "item.create_ammoworks.refined_gunpowder_mix_bucket": "정제 화약 믹스 양동이",
        "item.create_ammoworks.boosted_gunpowder_mix_bucket": "강장 화약 믹스 양동이",
        "item.create_ammoworks.brass_blank": "황동 원판",
        "item.create_ammoworks.annealed_brass_blank": "열처리 황동 원판",
        "item.create_ammoworks.small_pistol_casing": "소형 권총·PDW 탄피",
        "item.create_ammoworks.heavy_pistol_casing": "중·대구경 권총 탄피",
        "item.create_ammoworks.shotgun_hull": "산탄 외피",
        "item.create_ammoworks.small_rifle_casing": "소구경 돌격소총 탄피",
        "item.create_ammoworks.medium_rifle_casing": "중구경 돌격소총 탄피",
        "item.create_ammoworks.battle_rifle_casing": "전투소총 탄피",
        "item.create_ammoworks.magnum_casing": "대구경 매그넘 탄피",
        "item.create_ammoworks.antimateriel_casing": "대물·저격 탄피",
        "item.create_ammoworks.incomplete_small_pistol_casing": "미완성 소형 권총·PDW 탄피",
        "item.create_ammoworks.incomplete_heavy_pistol_casing": "미완성 중·대구경 권총 탄피",
        "item.create_ammoworks.incomplete_shotgun_hull": "미완성 산탄 외피",
        "item.create_ammoworks.incomplete_small_rifle_casing": "미완성 소구경 돌격소총 탄피",
        "item.create_ammoworks.incomplete_medium_rifle_casing": "미완성 중구경 돌격소총 탄피",
        "item.create_ammoworks.incomplete_battle_rifle_casing": "미완성 전투소총 탄피",
        "item.create_ammoworks.incomplete_magnum_casing": "미완성 대구경 매그넘 탄피",
        "item.create_ammoworks.incomplete_antimateriel_casing": "미완성 대물·저격 탄피",
        "item.create_ammoworks.unformed_copper_bullet": "미성형 구리 탄두",
        "item.create_ammoworks.zinc_core": "아연 탄심",
        "item.create_ammoworks.iron_core": "철 탄심",
        "item.create_ammoworks.zinc_jacket": "아연 피갑",
        "item.create_ammoworks.copper_jacket": "구리 피갑",
        "item.create_ammoworks.heavy_copper_jacket": "중량 구리 피갑",
        "item.create_ammoworks.light_copper_bullet": "경량 구리 탄두",
        "item.create_ammoworks.fmj_bullet": "표준 피갑 탄두 (FMJ)",
        "item.create_ammoworks.heavy_bullet": "중량 둔두 탄두",
        "item.create_ammoworks.ap_bullet": "철갑 탄두 (AP)",
        "item.create_ammoworks.precision_heavy_bullet": "정밀 대구경 탄두",
        "item.create_ammoworks.shotgun_pellet_cluster": "산탄 펠릿 다발",
        "item.create_ammoworks.incomplete_fmj_bullet": "미완성 표준 피갑 탄두",
        "item.create_ammoworks.incomplete_heavy_bullet": "미완성 중량 둔두 탄두",
        "item.create_ammoworks.incomplete_ap_bullet": "미완성 철갑 탄두",
        "item.create_ammoworks.incomplete_precision_heavy_bullet": "미완성 정밀 대구경 탄두",
    }

    write_json(ASSETS / "lang" / "en_us.json", en_us)
    write_json(ASSETS / "lang" / "ko_kr.json", ko_kr)


# ---------------------------------------------------------------------------
# 2. Recipes (51 total)
# ---------------------------------------------------------------------------

def seq_deploy(transitional: str, item_id: str) -> dict:
    return {
        "type": "create:deploying",
        "ingredients": [{"item": transitional}, {"item": item_id}],
        "results": [{"id": transitional}],
    }


def seq_press(transitional: str) -> dict:
    return {
        "type": "create:pressing",
        "ingredients": [{"item": transitional}],
        "results": [{"id": transitional}],
    }


def seq_fill(transitional: str, fluid_id: str, amount: int) -> dict:
    return {
        "type": "create:filling",
        "ingredients": [
            {"item": transitional},
            {"type": "neoforge:single", "amount": amount, "fluid": fluid_id},
        ],
        "results": [{"id": transitional}],
    }


def generate_recipes() -> int:
    count = 0

    # --- 1. Propellant Mixing (3) ---
    write_json(DATA / "recipe" / "mixing" / "standard_gunpowder_mix.json", {
        "type": "create:mixing",
        "ingredients": [
            {"tag": "c:gunpowders"},
            {"type": "neoforge:single", "amount": 100, "fluid": "minecraft:water"},
        ],
        "results": [{"amount": 100, "id": f"{MOD_ID}:standard_gunpowder_mix"}],
    })
    count += 1

    write_json(DATA / "recipe" / "mixing" / "refined_gunpowder_mix.json", {
        "type": "create:mixing",
        "heat_requirement": "heated",
        "ingredients": [
            {"tag": "c:nuggets/zinc"},
            {"type": "neoforge:single", "amount": 500, "fluid": f"{MOD_ID}:standard_gunpowder_mix"},
        ],
        "results": [{"amount": 500, "id": f"{MOD_ID}:refined_gunpowder_mix"}],
    })
    count += 1

    write_json(DATA / "recipe" / "mixing" / "boosted_gunpowder_mix.json", {
        "type": "create:mixing",
        "heat_requirement": "heated",
        "ingredients": [
            {"item": "minecraft:blaze_powder"},
            {"type": "neoforge:single", "amount": 1000, "fluid": f"{MOD_ID}:refined_gunpowder_mix"},
        ],
        "results": [{"amount": 1000, "id": f"{MOD_ID}:boosted_gunpowder_mix"}],
    })
    count += 1

    # --- 2. Blanks & Casings (10) ---
    write_json(DATA / "recipe" / "cutting" / "brass_blank.json", {
        "type": "create:cutting",
        "ingredients": [{"tag": "c:plates/brass"}],
        "processing_time": 100,
        "results": [{"count": 1, "id": f"{MOD_ID}:brass_blank"}],
    })
    count += 1

    write_json(DATA / "recipe" / "blasting" / "annealed_brass_blank.json", {
        "type": "minecraft:blasting",
        "category": "misc",
        "cookingtime": 100,
        "experience": 0.1,
        "ingredient": {"item": f"{MOD_ID}:brass_blank"},
        "result": {"count": 1, "id": f"{MOD_ID}:annealed_brass_blank"},
    })
    count += 1

    casing_cuts = [
        ("brass_blank", "small_pistol_casing", 32),
        ("brass_blank", "heavy_pistol_casing", 16),
        ("brass_blank", "shotgun_hull", 8),
        ("annealed_brass_blank", "small_rifle_casing", 16),
        ("annealed_brass_blank", "medium_rifle_casing", 12),
        ("annealed_brass_blank", "battle_rifle_casing", 10),
        ("annealed_brass_blank", "magnum_casing", 8),
        ("annealed_brass_blank", "antimateriel_casing", 4),
    ]
    for src, out, qty in casing_cuts:
        write_json(DATA / "recipe" / "cutting" / f"{out}.json", {
            "type": "create:cutting",
            "ingredients": [{"item": f"{MOD_ID}:{src}"}],
            "processing_time": 100,
            "results": [{"count": qty, "id": f"{MOD_ID}:{out}"}],
        })
        count += 1

    # --- 3. Bullet Sub-parts & Finished Bullets (12) ---
    bullet_cuts = [
        ("tag", "c:plates/copper", "unformed_copper_bullet", 32),
        ("tag", "c:ingots/zinc", "zinc_core", 32),
        ("tag", "c:ingots/iron", "iron_core", 24),
        ("tag", "c:plates/zinc", "zinc_jacket", 24),
        ("tag", "c:plates/copper", "copper_jacket", 24),
        ("tag", "c:plates/copper", "heavy_copper_jacket", 8),
    ]
    for kind, src, out, qty in bullet_cuts:
        write_json(DATA / "recipe" / "cutting" / f"{out}.json", {
            "type": "create:cutting",
            "ingredients": [{kind: src}],
            "processing_time": 100,
            "results": [{"count": qty, "id": f"{MOD_ID}:{out}"}],
        })
        count += 1

    write_json(DATA / "recipe" / "pressing" / "light_copper_bullet.json", {
        "type": "create:pressing",
        "ingredients": [{"item": f"{MOD_ID}:unformed_copper_bullet"}],
        "results": [{"id": f"{MOD_ID}:light_copper_bullet"}],
    })
    count += 1

    write_json(DATA / "recipe" / "milling" / "shotgun_pellet_cluster.json", {
        "type": "create:milling",
        "ingredients": [{"tag": "c:nuggets/iron"}],
        "processing_time": 50,
        "results": [{"count": 2, "id": f"{MOD_ID}:shotgun_pellet_cluster"}],
    })
    count += 1

    bullet_assemblies = [
        ("fmj_bullet", "unformed_copper_bullet", "zinc_core", 1),
        ("heavy_bullet", "zinc_jacket", "iron_core", 1),
        ("ap_bullet", "copper_jacket", "iron_core", 1),
        ("precision_heavy_bullet", "heavy_copper_jacket", "iron_core", 2),
    ]
    for out, base, core, presses in bullet_assemblies:
        trans = f"{MOD_ID}:incomplete_{out}"
        steps = [seq_deploy(trans, f"{MOD_ID}:{core}")] + [seq_press(trans) for _ in range(presses)]
        write_json(DATA / "recipe" / "sequenced_assembly" / f"{out}.json", {
            "type": "create:sequenced_assembly",
            "ingredient": {"item": f"{MOD_ID}:{base}"},
            "loops": 1,
            "results": [{"id": f"{MOD_ID}:{out}"}],
            "sequence": steps,
            "transitional_item": {"id": trans},
        })
        count += 1

    # --- 4. Final 23 Ammo Sequenced Assembly Recipes ---
    stack_sizes = {
        "12g": 36, "22wmr": 64, "300blk": 50, "308": 48, "30_06": 36,
        "338": 30, "357mag": 48, "45_70": 48, "45acp": 60, "46x30": 60,
        "500mag": 42, "50ae": 48, "50bmg": 30, "545x39": 60, "556x45": 60,
        "57x28": 60, "58x42": 60, "68x51fury": 60, "762x25": 60, "762x39": 60,
        "762x54": 60, "792x57": 36, "9mm": 60,
    }
    T1 = f"{MOD_ID}:standard_gunpowder_mix"
    T2 = f"{MOD_ID}:refined_gunpowder_mix"
    T3 = f"{MOD_ID}:boosted_gunpowder_mix"

    # (ammo_id, casing, pre_press, fluid, mb, bullet)
    ammo_specs = [
        # Group 1: small_pistol_casing
        ("22wmr", "small_pistol_casing", False, T1, 1, "light_copper_bullet"),
        ("9mm", "small_pistol_casing", False, T2, 2, "fmj_bullet"),
        ("46x30", "small_pistol_casing", True, T2, 2, "ap_bullet"),
        ("57x28", "small_pistol_casing", False, T3, 2, "ap_bullet"),
        # Group 2: heavy_pistol_casing
        ("762x25", "heavy_pistol_casing", False, T1, 2, "fmj_bullet"),
        ("45acp", "heavy_pistol_casing", False, T2, 3, "heavy_bullet"),
        ("357mag", "heavy_pistol_casing", True, T2, 5, "heavy_bullet"),
        ("50ae", "heavy_pistol_casing", False, T3, 8, "precision_heavy_bullet"),
        # Group 3: small_rifle_casing
        ("545x39", "small_rifle_casing", False, T1, 3, "light_copper_bullet"),
        ("556x45", "small_rifle_casing", False, T2, 3, "fmj_bullet"),
        ("58x42", "small_rifle_casing", True, T2, 3, "ap_bullet"),
        # Group 4: medium_rifle_casing
        ("762x39", "medium_rifle_casing", False, T1, 4, "fmj_bullet"),
        ("300blk", "medium_rifle_casing", False, T2, 3, "heavy_bullet"),
        ("68x51fury", "medium_rifle_casing", True, T2, 5, "ap_bullet"),
        # Group 5: battle_rifle_casing
        ("762x54", "battle_rifle_casing", False, T1, 6, "fmj_bullet"),
        ("792x57", "battle_rifle_casing", False, T2, 5, "ap_bullet"),
        ("30_06", "battle_rifle_casing", True, T2, 8, "ap_bullet"),
        ("308", "battle_rifle_casing", False, T3, 7, "fmj_bullet"),
        # Group 6: magnum_casing
        ("45_70", "magnum_casing", False, T3, 8, "heavy_bullet"),
        ("500mag", "magnum_casing", True, T3, 12, "precision_heavy_bullet"),
        # Group 7: antimateriel_casing
        ("338", "antimateriel_casing", False, T3, 18, "precision_heavy_bullet"),
        ("50bmg", "antimateriel_casing", True, T3, 30, "precision_heavy_bullet"),
        # Group 8: shotgun_hull
        ("12g", "shotgun_hull", False, T1, 12, "shotgun_pellet_cluster"),
    ]

    for ammo_id, casing, pre_press, fluid, mb, bullet in ammo_specs:
        trans = f"{MOD_ID}:incomplete_{casing}"
        steps = []
        if pre_press:
            steps.append(seq_press(trans))
        steps.append(seq_fill(trans, fluid, mb))
        steps.append(seq_deploy(trans, f"{MOD_ID}:{bullet}"))
        steps.append(seq_press(trans))

        write_json(DATA / "recipe" / "sequenced_assembly" / f"ammo_{ammo_id}.json", {
            "type": "create:sequenced_assembly",
            "ingredient": {"item": f"{MOD_ID}:{casing}"},
            "loops": 1,
            "results": [
                {
                    "id": "tacz:ammo",
                    "count": 1,
                    "components": {
                        "minecraft:custom_data": {"AmmoId": f"tacz:{ammo_id}"},
                        "minecraft:max_stack_size": stack_sizes[ammo_id],
                    },
                }
            ],
            "sequence": steps,
            "transitional_item": {"id": trans},
        })
        count += 1

    print(f"Generated {count} recipe files.")
    return count


def main() -> None:
    generate_textures()
    generate_models_and_lang()
    generate_recipes()


if __name__ == "__main__":
    main()
