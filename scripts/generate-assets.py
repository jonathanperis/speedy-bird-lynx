#!/usr/bin/env python3
"""Generate original Speedy Bird pixel-art sprites and synthesized SFX WAVs.

All artwork and audio emitted by this script are original project assets
(licensed under MIT alongside the repository source code). The script is
deterministic: running it again reproduces byte-identical PNG and WAV outputs.

Usage: python3 -I scripts/generate-assets.py
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SPRITES_DIR = ROOT / "assets" / "sprites"
AUDIO_DIR = ROOT / "assets" / "audio"

# Palette harmonized with DESIGN.md tokens while keeping an original look.
INK = (83, 56, 71, 255)          # #533847 plum-ink outline
INK_DARK = (46, 30, 42, 255)
SKY_TOP = (0, 174, 196, 255)     # daylight cyan-teal
SKY_MID = (0, 187, 196, 255)     # #00BBC4 BG_COLOR
SKY_LOW = (104, 214, 216, 255)
SKY_HORIZON = (190, 240, 224, 255)
CLOUD_HI = (234, 252, 219, 255)  # #EAFCDB
CLOUD_SH = (192, 232, 206, 255)
HILL_FAR = (74, 168, 148, 255)
HILL_MID = (64, 152, 118, 255)
CITY_FAR = (116, 196, 192, 255)
CITY_MID = (82, 158, 156, 255)
WIN_LIGHT = (251, 248, 232, 255) # #FBF8E8

GRASS_HI = (146, 216, 66, 255)
GRASS = (115, 191, 46, 255)      # #73BF2E
GRASS_SH = (85, 142, 34, 255)
SAND_HI = (236, 229, 168, 255)
SAND = (222, 216, 149, 255)      # #DED895
SAND_SH = (190, 178, 110, 255)
SOIL_DEEP = (158, 134, 84, 255)

PIPE_HI = (162, 224, 92, 255)
PIPE_MID = (102, 168, 46, 255)
PIPE_BODY = (85, 127, 34, 255)   # #557F22
PIPE_SH = (58, 92, 26, 255)
PIPE_DEEP = (40, 66, 20, 255)

# Original coral-cobalt racing swift palette (distinct from classic yellow bird).
BIRD_CORAL = (238, 92, 68, 255)
BIRD_CORAL_HI = (255, 144, 102, 255)
BIRD_CORAL_SH = (182, 54, 48, 255)
BIRD_BELLY = (251, 248, 232, 255)
BIRD_BELLY_SH = (222, 212, 186, 255)
BIRD_WING_UP = (58, 138, 204, 255)
BIRD_WING_HI = (116, 188, 238, 255)
BIRD_WING_SH = (38, 92, 148, 255)
BIRD_BEAK = (252, 183, 0, 255)   # #FCB700
BIRD_BEAK_SH = (214, 128, 12, 255)
WHITE = (255, 255, 255, 255)

PAPER = (251, 248, 232, 255)
GOLD = (252, 183, 0, 255)
GOLD_HI = (255, 224, 104, 255)
GOLD_SH = (196, 124, 16, 255)
FLAG = (255, 41, 12, 255)


def ensure_dirs() -> None:
    for sub in ("", "pipes", "digits", "medals"):
        (SPRITES_DIR / sub).mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def save_png(img: Image.Image, rel: str) -> None:
    out = SPRITES_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# Bird (34x24, 3 wing frames: up, middle, down)
# ---------------------------------------------------------------------------
def draw_bird(wing_pose: str) -> Image.Image:
    # Character map rendered directly on a 34x24 pixel grid for crisp pixel art.
    palette = {
        ".": (0, 0, 0, 0),
        "K": INK,
        "H": BIRD_CORAL_HI,
        "R": BIRD_CORAL,
        "D": BIRD_CORAL_SH,
        "W": BIRD_BELLY,
        "S": BIRD_BELLY_SH,
        "U": BIRD_WING_HI,
        "B": BIRD_WING_UP,
        "N": BIRD_WING_SH,
        "G": BIRD_BEAK,
        "O": BIRD_BEAK_SH,
        "E": WHITE,
        "P": INK_DARK,
        "T": (68, 198, 190, 255), # teal racing stripe / headband
    }

    # Base 34x24 silhouette: sleek rounded swift with tiny crest, racing stripe, tail.
    rows = [
        "..............KKKKKKK.............",
        "............KKHHHHHHHKK...........",
        "..........KKHHHHHHHHHHHKK.........",
        ".........KHHHHHHHTTTTTHHHK........",
        "........KHHHHHHHTTTTTTKKKKK.......",
        ".......KRRRRRRRTTRRKKKEEEEEKK.....",
        "......KRRRRRRRRRRRKEEEEEEEEPK.....",
        "...KKKRRRRRRRRRRRRKEEEEEEEPPK.....",
        "..KBBKRRRRRRRRRRRRKEEEEEEPPPK.....",
        ".KBUUKRRRRRRRRRRRRRKEEEEEEEKK.....",
        ".KNNKRRRRRRRRRRRRRRRKKKKKKKKKK....",
        "..KKKDRRRRRRRRRRRRRKGGGGGGGGGGK...",
        "...KKDDRRRRRRRRRRRKGGGGGGGGGGGGK..",
        ".....KDDDDRRRRRRWWKGGKKKKKKKKGGK..",
        ".....KDDDDDRRRRWWWWKOOOOOOOOOOK...",
        "......KDDDDDRWWWWWWWKOOOOOOOOOK...",
        ".......KDDDDWWWWWWWWKKKKKKKKKK....",
        "........KDDWWWWWWWWSSK............",
        ".........KKWWWWWSSSSK.............",
        "...........KKKSSSSKK..............",
        "..............KKKK................",
        "..................................",
        "..................................",
        "..................................",
    ]
    grid = [list(r) for r in rows]

    # Shift body slightly by 1px down for visual centering at y=1..22
    shifted = [list("." * 34)] + grid[:-1]
    grid = shifted

    def put(x: int, y: int, ch: str) -> None:
        if 0 <= x < 34 and 0 <= y < 24:
            grid[y][x] = ch

    def stamp_rows(x0: int, y0: int, sprite: list[str]) -> None:
        for dy, line in enumerate(sprite):
            for dx, ch in enumerate(line):
                if ch != " ":
                    put(x0 + dx, y0 + dy, ch)

    if wing_pose == "up":
        stamp_rows(8, 5, [
            "  KKKKKK   ",
            " KUUUUUUK  ",
            " KUBBBBBK  ",
            "  KBBBBNNK ",
            "  KBBNNNNK ",
            "   KKNNKK  ",
            "     KK    ",
        ])
    elif wing_pose == "mid":
        stamp_rows(7, 10, [
            "  KKKKKKK  ",
            " KUUUUUUUK ",
            " KBBBBBBBK ",
            " KBBNNNNNK ",
            "  KKKKKKK  ",
        ])
    else:  # down
        stamp_rows(8, 12, [
            "   KKKK    ",
            "  KUUUUK   ",
            " KUBBBBBK  ",
            " KBBBBNNK  ",
            "  KNNNNNK  ",
            "  KNNNNK   ",
            "   KKKK    ",
        ])

    img = Image.new("RGBA", (34, 24), (0, 0, 0, 0))
    px = img.load()
    for y in range(24):
        for x in range(34):
            px[x, y] = palette[grid[y][x]]
    return img


# ---------------------------------------------------------------------------
# Background (276x228, horizontally seamless tile)
# ---------------------------------------------------------------------------
def draw_background() -> Image.Image:
    w, h = 276, 228
    img = Image.new("RGBA", (w, h), SKY_MID)
    d = ImageDraw.Draw(img)

    # Smooth stepped sky bands; keep the top edge pure SKY_MID (#00BBC4) to match BG_COLOR / --sky.
    bands = [
        (0, 120, SKY_MID),
        (120, 158, SKY_LOW),
        (158, 228, SKY_HORIZON),
    ]
    for y0, y1, col in bands:
        d.rectangle([0, y0, w - 1, y1], fill=col)

    # Subtle diagonal speed shimmer dots near horizon transition
    for y in range(116, 124, 2):
        for x in range((y // 2) % 4, w, 4):
            if y >= 120:
                d.point((x, y), fill=SKY_MID)
            else:
                d.point((x, y), fill=SKY_LOW)

    # Seamless puffy pixel clouds (drawn with wrap-around copies)
    def puff(cx: int, cy: int, rx: int, ry: int) -> None:
        for ox in (-w, 0, w):
            d.ellipse([cx - rx + ox, cy - ry, cx + rx + ox, cy + ry], fill=CLOUD_SH)
            d.ellipse([cx - rx + ox, cy - ry, cx + rx + ox, cy + ry - 3], fill=CLOUD_HI)

    clouds = [
        (24, 154, 28, 18), (52, 148, 22, 22), (80, 156, 24, 15),
        (134, 152, 26, 20), (164, 146, 20, 24), (192, 156, 24, 16),
        (244, 150, 24, 20), (268, 154, 22, 16),
    ]
    for cx, cy, rx, ry in clouds:
        puff(cx, cy, rx, ry)
    d.rectangle([0, 158, w - 1, 227], fill=CLOUD_HI)

    # High floating small cloud wisps
    def wisp(cx: int, cy: int, length: int) -> None:
        for ox in (-w, 0, w):
            d.rounded_rectangle([cx + ox, cy, cx + ox + length, cy + 7], radius=3, fill=CLOUD_HI)
            d.rounded_rectangle([cx + ox + 8, cy - 5, cx + ox + length - 10, cy + 5], radius=3, fill=CLOUD_HI)

    wisp(18, 42, 46)
    wisp(126, 28, 38)
    wisp(214, 52, 42)

    # Far skyline (wraps seamlessly across x=w)
    buildings_far = [
        (6, 24, 54), (36, 18, 68), (58, 30, 48), (94, 22, 76),
        (120, 26, 56), (152, 20, 62), (176, 32, 72), (214, 24, 50), (242, 28, 66),
    ]
    for bx, bw, bh in buildings_far:
        top = 200 - bh
        d.rectangle([bx, top, bx + bw, 200], fill=CITY_FAR)
        d.line([bx, top, bx + bw, top], fill=CLOUD_HI)
        # Tiny geometric windows
        for wy in range(top + 6, 192, 8):
            for wx in range(bx + 4, bx + bw - 4, 6):
                d.rectangle([wx, wy, wx + 2, wy + 4], fill=WIN_LIGHT)

    # Mid skyline with stepped silhouettes
    buildings_mid = [
        (0, 18, 36), (22, 22, 44), (48, 16, 28), (74, 24, 52),
        (106, 20, 38), (132, 26, 46), (166, 18, 34), (190, 24, 48),
        (222, 20, 40), (248, 28, 36),
    ]
    for bx, bw, bh in buildings_mid:
        top = 204 - bh
        d.rectangle([bx, top, bx + bw, 206], fill=CITY_MID)
        d.line([bx, top, bx + bw, top], fill=CITY_FAR)
        for wy in range(top + 5, 196, 7):
            for wx in range(bx + 4, bx + bw - 4, 6):
                if (wx + wy) % 3 != 0:
                    d.rectangle([wx, wy, wx + 2, wy + 3], fill=SKY_HORIZON)

    # Soft rolling hills along bottom edge (periodic in 276px)
    px = img.load()
    for x in range(w):
        theta = 2.0 * math.pi * x / w
        y_far = int(198 - 8 * math.sin(theta * 2.0 + 0.4) - 4 * math.sin(theta * 5.0))
        y_mid = int(206 - 6 * math.sin(theta * 3.0 + 1.2) - 3 * math.cos(theta * 6.0))
        for y in range(y_far, h):
            px[x, y] = HILL_FAR
        for y in range(y_mid, h):
            px[x, y] = HILL_MID
        px[x, y_mid] = GRASS
    return img


# ---------------------------------------------------------------------------
# Ground (224x112, wraps cleanly every 112px)
# ---------------------------------------------------------------------------
def draw_ground() -> Image.Image:
    w, h = 224, 112
    img = Image.new("RGBA", (w, h), SAND)
    d = ImageDraw.Draw(img)

    # Top ink border & bright highlight
    d.rectangle([0, 0, w - 1, 1], fill=INK)
    d.rectangle([0, 2, w - 1, 3], fill=GRASS_HI)
    d.rectangle([0, 4, w - 1, 15], fill=GRASS)

    # Repeating diagonal race-track grass chevrons (period = 16px, divides 112px cleanly!)
    for x in range(-16, w + 16, 16):
        poly = [(x, 15), (x + 7, 15), (x + 15, 4), (x + 8, 4)]
        d.polygon(poly, fill=GRASS_HI)

    d.rectangle([0, 16, w - 1, 17], fill=GRASS_SH)
    d.rectangle([0, 18, w - 1, 19], fill=INK)

    # Sand highlight band
    d.rectangle([0, 20, w - 1, 22], fill=SAND_HI)

    # Subtle periodic soil strata & pebble texture (period 112px, clipped cleanly inside each half)
    rng = random.Random(20261218)
    pebbles = [(rng.randrange(2, 108), rng.randrange(26, 92), rng.choice([2, 3])) for _ in range(42)]
    for ox in (0, 112):
        for px, py, sz in pebbles:
            col = SAND_SH if (px + py) % 2 == 0 else SOIL_DEEP
            d.rectangle([px + ox, py, px + ox + sz, py + max(1, sz - 1)], fill=col)

    # Keep the bottom edge pure SAND (#DED895) so it merges seamlessly into GROUND_COLOR below the tile.
    return img


# ---------------------------------------------------------------------------
# Pipes (26x25 tiles: body & mouth for top/bottom)
# ---------------------------------------------------------------------------
def draw_pipe_body() -> Image.Image:
    w, h = 26, 25
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Inset body columns so the mouth cap flares cleanly by 2px on each side
    x0, x1 = 2, 23
    d.rectangle([x0, 0, x1, h - 1], fill=PIPE_BODY)
    d.rectangle([x0 + 1, 0, x0 + 2, h - 1], fill=PIPE_DEEP)
    d.rectangle([x0 + 3, 0, x0 + 6, h - 1], fill=PIPE_MID)
    d.rectangle([x0 + 5, 0, x0 + 7, h - 1], fill=PIPE_HI)
    d.rectangle([x0 + 8, 0, x0 + 11, h - 1], fill=PIPE_MID)
    d.rectangle([x1 - 4, 0, x1 - 2, h - 1], fill=PIPE_SH)
    d.rectangle([x1 - 1, 0, x1 - 1, h - 1], fill=PIPE_DEEP)
    d.line([x0, 0, x0, h - 1], fill=INK)
    d.line([x1, 0, x1, h - 1], fill=INK)
    # Subtle horizontal weld line / rivets for industrial timing-gate vibe
    d.line([x0 + 1, 12, x1 - 1, 12], fill=PIPE_SH)
    d.point((x0 + 3, 10), fill=INK)
    d.point((x1 - 3, 10), fill=INK)
    return img


def draw_pipe_mouth(is_bottom: bool) -> Image.Image:
    w, h = 26, 25
    body = draw_pipe_body()
    img = body.copy()
    d = ImageDraw.Draw(img)
    cap_y0, cap_y1 = (0, 13) if is_bottom else (11, 24)
    # Full-width flared cap
    d.rectangle([0, cap_y0, w - 1, cap_y1], fill=PIPE_BODY)
    d.rectangle([1, cap_y0 + 1, 3, cap_y1 - 1], fill=PIPE_DEEP)
    d.rectangle([3, cap_y0 + 1, 8, cap_y1 - 1], fill=PIPE_MID)
    d.rectangle([5, cap_y0 + 1, 7, cap_y1 - 1], fill=PIPE_HI)
    d.rectangle([20, cap_y0 + 1, 23, cap_y1 - 1], fill=PIPE_SH)
    d.rectangle([24, cap_y0 + 1, 24, cap_y1 - 1], fill=PIPE_DEEP)
    # Top lip highlight & dark outline
    hi_y = cap_y0 + 1 if is_bottom else cap_y1 - 2
    d.line([2, hi_y, 23, hi_y], fill=PIPE_HI)
    d.rectangle([0, cap_y0, w - 1, cap_y1], outline=INK)
    # Contact shadow on the neck right beside the cap
    sh_y = cap_y1 + 1 if is_bottom else cap_y0 - 1
    d.line([2, sh_y, 23, sh_y], fill=PIPE_DEEP)
    return img


# ---------------------------------------------------------------------------
# Crisp custom 5x7 bitmap font (used for digits, GET READY, GAME OVER, labels)
# ---------------------------------------------------------------------------
GLYPHS_5X7: dict[str, list[str]] = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_pixel_text(
    img: Image.Image,
    text: str,
    cx: int,
    y0: int,
    scale: int,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = INK,
    shadow: tuple[int, int, int, int] | None = None,
    tracking: int = 1,
) -> None:
    glyph_w = 5 * scale
    gap = tracking * scale
    total_w = len(text) * glyph_w + max(0, len(text) - 1) * gap
    x_start = cx - total_w // 2
    d = ImageDraw.Draw(img)

    points: list[tuple[int, int]] = []
    for idx, ch in enumerate(text):
        pat = GLYPHS_5X7[ch]
        gx = x_start + idx * (glyph_w + gap)
        for ry, row in enumerate(pat):
            for rx, bit in enumerate(row):
                if bit == "1":
                    points.append((gx + rx * scale, y0 + ry * scale))

    if shadow:
        for px, py in points:
            d.rectangle([px + scale // 2 + 1, py + scale, px + scale + scale // 2, py + 2 * scale], fill=shadow)

    if outline:
        for px, py in points:
            d.rectangle([px - 1, py - 1, px + scale, py + scale], fill=outline)

    for px, py in points:
        d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=fill)


def draw_digit(ch: str) -> Image.Image:
    w = 10 if ch == "1" else 12
    h = 18
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pat = GLYPHS_5X7[ch]
    # Use 2x2 pixel blocks for bold arcade numerals with 1px ink outline + subtle shadow
    ox = 0 if ch == "1" else 1
    oy = 2
    pts = []
    for ry, row in enumerate(pat):
        for rx, bit in enumerate(row):
            if bit == "1":
                pts.append((ox + rx * 2, oy + ry * 2))

    # Drop shadow (down-right)
    for px, py in pts:
        d.rectangle([px + 1, py + 1, px + 2, py + 2], fill=INK)
    # 1px outline
    for px, py in pts:
        d.rectangle([px - 1, py - 1, px + 2, py + 2], fill=INK)
    # Ivory fill with warm bottom bevel
    for px, py in pts:
        col = PAPER if py < oy + 8 else SAND_HI
        d.rectangle([px, py, px + 1, py + 1], fill=col)
    return img


# ---------------------------------------------------------------------------
# Medals (45x45)
# ---------------------------------------------------------------------------
def draw_medal(outer: tuple[int, int, int, int], mid: tuple[int, int, int, int], hi: tuple[int, int, int, int]) -> Image.Image:
    size = 45
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 22, 22
    # Ink outer circle + rim + bevel
    d.ellipse([2, 2, 42, 42], fill=INK)
    d.ellipse([4, 4, 40, 40], fill=outer)
    d.ellipse([7, 7, 37, 37], fill=mid)
    d.arc([7, 7, 37, 37], start=200, end=330, fill=hi, width=3)
    d.ellipse([10, 10, 34, 34], outline=INK)
    # Crisp 5-point star centered in the medal
    star_pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 10 if i % 2 == 0 else 4.5
        star_pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(star_pts, fill=hi, outline=INK)
    # Small glossy glint dot
    d.rectangle([13, 12, 16, 15], fill=WHITE)
    return img


# ---------------------------------------------------------------------------
# UI Screens: get-ready.png (174x160), game-over.png (226x158)
# ---------------------------------------------------------------------------
def draw_get_ready() -> Image.Image:
    w, h = 174, 160
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Top race banner title
    draw_pixel_text(img, "GET READY!", w // 2, 16, scale=2, fill=GOLD, outline=INK, shadow=FLAG, tracking=1)

    # Center emblem: minimal tap badge with crisp arrow (matches daytime paper/ink aesthetic)
    d.rounded_rectangle([47, 68, 127, 134], radius=10, fill=INK)
    d.rounded_rectangle([49, 70, 125, 132], radius=8, fill=PAPER)
    d.rounded_rectangle([53, 74, 121, 128], radius=6, fill=CLOUD_HI)

    # Upward chevron arrows representing flap/tap
    d.polygon([(87, 82), (71, 98), (79, 98), (87, 90), (95, 98), (103, 98)], fill=BIRD_CORAL, outline=INK)
    draw_pixel_text(img, "TAP", 87, 106, scale=2, fill=INK, outline=None, tracking=1)
    return img


def draw_game_over() -> Image.Image:
    # Coordinates align strictly with src/components/GameOverScreen.tsx:
    # - Medal image: left=24, top=88, size=44x44
    # - Score text:  left=138, top=60 (#ffffff, 13px bold)
    # - Best text:   left=138, top=100 (#ffffff, 13px bold)
    # - NEW badge:   left=168, top=100 (#fbb025, 10px)
    w, h = 226, 158
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    draw_pixel_text(img, "GAME OVER", w // 2, 10, scale=3, fill=GOLD, outline=INK, shadow=FLAG, tracking=1)

    # Card panel
    d.rounded_rectangle([8, 42, 218, 150], radius=10, fill=INK)
    d.rounded_rectangle([11, 45, 215, 147], radius=8, fill=SAND)
    d.rounded_rectangle([15, 49, 211, 143], radius=6, fill=PAPER)
    # Inner hairline divider
    d.line([96, 56, 96, 136], fill=SAND_SH, width=2)

    # Medal slot aligned at (24, 88, 44x44)
    draw_pixel_text(img, "MEDAL", 46, 62, scale=1, fill=INK, outline=None, tracking=1)
    d.ellipse([21, 85, 71, 135], fill=SAND_SH, outline=INK, width=2)
    d.ellipse([24, 88, 68, 132], fill=SAND)

    # Dark readout pills right behind the overlaid white score & best <text> elements
    draw_pixel_text(img, "SCORE", 156, 49, scale=1, fill=INK, outline=None, tracking=1)
    d.rounded_rectangle([114, 57, 202, 81], radius=4, fill=INK)
    d.rounded_rectangle([116, 59, 200, 79], radius=3, fill=(108, 82, 94, 255))

    draw_pixel_text(img, "BEST", 156, 89, scale=1, fill=INK, outline=None, tracking=1)
    d.rounded_rectangle([114, 97, 202, 121], radius=4, fill=INK)
    d.rounded_rectangle([116, 99, 200, 119], radius=3, fill=(108, 82, 94, 255))

    return img


# ---------------------------------------------------------------------------
# Synthesized 16-bit mono 22050 Hz PCM WAVs (zero leading/trailing silence)
# ---------------------------------------------------------------------------
SAMPLE_RATE = 22050


def write_wav(name: str, samples: list[float]) -> None:
    if not samples:
        raise ValueError(f"empty audio for {name}")
    # Trim ultra-quiet edges (<0.004) while keeping crisp onset
    peak = max(abs(s) for s in samples) or 1.0
    scale = 0.85 / peak
    pcm = [max(-32767, min(32767, int(round(s * scale * 32767)))) for s in samples]
    start = next((i for i, v in enumerate(pcm) if abs(v) > 80), 0)
    end = len(pcm) - next((i for i, v in enumerate(reversed(pcm)) if abs(v) > 80), 0)
    pcm = pcm[start:end]
    out = AUDIO_DIR / name
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))


def gen_wing() -> list[float]:
    dur = 0.16
    n = int(SAMPLE_RATE * dur)
    phase = 0.0
    rng = random.Random(101)
    out = []
    for i in range(n):
        t = i / n
        freq = 280.0 + 380.0 * (t ** 0.7)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        # Soft triangle + brief puff
        tri = 2.0 / math.pi * math.asin(math.sin(phase))
        env = math.sin(math.pi * min(1.0, t / 0.18) * 0.5) if t < 0.18 else (1.0 - t) ** 1.4
        noise = (rng.random() * 2.0 - 1.0) * 0.25 * (1.0 - t) ** 2.0
        out.append((tri * 0.8 + noise) * env)
    return out


def gen_point() -> list[float]:
    # Bright two-note chiptune chime: B5 (987.77 Hz) -> E6 (1318.51 Hz)
    dur = 0.34
    n = int(SAMPLE_RATE * dur)
    split = int(n * 0.28)
    phase = 0.0
    out = []
    for i in range(n):
        freq = 987.77 if i < split else 1318.51
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        local_t = (i / split) if i < split else ((i - split) / (n - split))
        env = math.exp(-3.2 * local_t) if i >= split else (1.0 - 0.15 * local_t)
        tone = math.sin(phase) * 0.75 + math.sin(2.0 * phase) * 0.18 + math.sin(3.0 * phase) * 0.07
        out.append(tone * env)
    return out


def gen_hit() -> list[float]:
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(202)
    phase = 0.0
    lp = 0.0
    out = []
    for i in range(n):
        t = i / n
        freq = 175.0 * (1.0 - 0.72 * t)
        phase += 2.0 * math.pi * max(40.0, freq) / SAMPLE_RATE
        raw = rng.random() * 2.0 - 1.0
        lp = lp * 0.72 + raw * 0.28
        env = math.exp(-9.0 * t)
        out.append((math.sin(phase) * 0.7 + lp * 0.9) * env)
    return out


def gen_die() -> list[float]:
    dur = 0.42
    n = int(SAMPLE_RATE * dur)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / n
        freq = 540.0 * math.exp(-1.9 * t) + 75.0
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = (1.0 - t) ** 1.2
        tone = (math.sin(phase) * 0.7 + (1.0 if math.sin(phase) >= 0 else -1.0) * 0.2)
        out.append(tone * env)
    return out


def gen_swooshing() -> list[float]:
    dur = 0.20
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(303)
    lp = 0.0
    prev = 0.0
    out = []
    for i in range(n):
        t = i / n
        alpha = 0.12 + 0.35 * math.sin(math.pi * t)
        raw = rng.random() * 2.0 - 1.0
        lp = lp + alpha * (raw - lp)
        hp = lp - prev
        prev = lp * 0.65
        env = math.sin(math.pi * t) ** 1.1
        out.append((lp * 0.6 + hp * 0.6) * env)
    return out


def main() -> None:
    ensure_dirs()

    for idx, pose in enumerate(("up", "mid", "down")):
        save_png(draw_bird(pose), f"bird-{idx}.png")

    bg = draw_background()
    assert all(bg.getpixel((x, 0)) == SKY_MID for x in range(bg.width)), "background top edge must match SKY_MID"
    save_png(bg, "background.png")

    ground = draw_ground()
    assert all(ground.getpixel((x, ground.height - 1)) == SAND for x in range(ground.width)), "ground bottom edge must match SAND"
    assert ground.crop((0, 0, 112, ground.height)).tobytes() == ground.crop((112, 0, 224, ground.height)).tobytes(), "ground must repeat cleanly every 112px"
    save_png(ground, "ground.png")

    body = draw_pipe_body()
    save_png(body, "pipes/pipe-top.png")
    save_png(body, "pipes/pipe-bottom.png")
    save_png(draw_pipe_mouth(is_bottom=False), "pipes/pipe-top-mouth.png")
    save_png(draw_pipe_mouth(is_bottom=True), "pipes/pipe-bottom-mouth.png")

    for digit in "0123456789":
        save_png(draw_digit(digit), f"digits/digit-{digit}.png")

    save_png(draw_medal((142, 86, 52, 255), (196, 128, 78, 255), (236, 186, 134, 255)), "medals/medal-bronze.png")
    save_png(draw_medal((128, 138, 152, 255), (192, 202, 214, 255), (242, 246, 250, 255)), "medals/medal-silver.png")
    save_png(draw_medal(GOLD_SH, GOLD, GOLD_HI), "medals/medal-gold.png")
    save_png(draw_medal((76, 138, 166, 255), (144, 216, 232, 255), (232, 252, 255, 255)), "medals/medal-platinum.png")

    save_png(draw_get_ready(), "get-ready.png")
    save_png(draw_game_over(), "game-over.png")

    write_wav("sfx_wing.wav", gen_wing())
    write_wav("sfx_point.wav", gen_point())
    write_wav("sfx_hit.wav", gen_hit())
    write_wav("sfx_die.wav", gen_die())
    write_wav("sfx_swooshing.wav", gen_swooshing())

    print("Generated 25 original PNG sprites and 5 original WAV sound effects.")


if __name__ == "__main__":
    main()
