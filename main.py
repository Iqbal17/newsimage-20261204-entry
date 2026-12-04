#!/usr/bin/env python3
"""Sum up 4 December 2026 world news in one image.

Draws a 1024x1024 newspaper front page with a 5x7 bitmap font and a
hand-written PNG encoder. Standard library only, fully deterministic:
no randomness, no timestamps, no network.
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (251, 246, 234)   # warm newsprint
CARD = (255, 255, 255)
NAVY = (15, 42, 74)
RED = (178, 34, 34)
INK = (24, 24, 24)
GREY = (90, 90, 90)
RULE = (15, 42, 74)

ACCENTS = [
    (198, 84, 32),    # 1 Mercosur  - burnt orange
    (0, 51, 153),     # 2 EU         - EU blue
    (34, 120, 70),    # 3 Lebanon    - cedar green
    (176, 128, 0),    # 4 Bitcoin    - gold dark
    (0, 120, 110),    # 5 EVs        - teal
    (60, 90, 140),    # 6 Cyclone    - storm blue
]

PANELS = [
    (220, 235, 245),
    (0, 51, 153),
    (225, 240, 220),
    (250, 235, 200),
    (215, 240, 235),
    (225, 232, 240),
]

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '+': ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ';': ("00000", "01100", "00000", "01100", "00100", "01000", "00000"),
    ':': ("00000", "01100", "00000", "01100", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, scale) <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                j = base + (xx - x0) * 3
                self.px[j], self.px[j + 1], self.px[j + 2] = color

    def hline(self, x, y, length, color, thick=1):
        self.rect(x, y, length, thick, color)

    def vline(self, x, y, length, color, thick=1):
        self.rect(x, y, thick, length, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if thick == 1:
                self.set(x0, y0, color)
            else:
                self.rect(x0 - thick // 2, y0 - thick // 2, thick, thick, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            span = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - span, yy, span * 2 + 1, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # scanline fill of a triangle
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts

        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)

        for y in range(ay, cy + 1):
            if y < by:
                xa = edge(ax, ay, bx, by, y)
                xb = edge(ax, ay, cx, cy, y)
            else:
                xa = edge(bx, by, cx, cy, y)
                xb = edge(ax, ay, cx, cy, y)
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            self.rect(lo, y, hi - lo + 1, 1, color)

    def polygon(self, points, color):
        # simple scanline fill for a convex-ish polygon
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
            if len(xs) >= 2:
                xs.sort()
                self.rect(int(xs[0]), y, int(xs[-1]) - int(xs[0]) + 1, 1, color)

    def glyph(self, x, y, ch, scale, color):
        rows = FONT.get(ch.upper(), FONT['?'])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == '1':
                    self.rect(x + rx * scale, y + ry * scale, scale, scale, color)

    def text(self, x, y, s, scale, color, bold=False):
        cx = x
        off = max(1, scale // 3) if bold else 0
        for ch in s:
            self.glyph(cx, y, ch, scale, color)
            if bold:
                self.glyph(cx + off, y, ch, scale, color)
            cx += 6 * scale
        return cx

    def text_center(self, y, s, scale, color, bold=False):
        w = text_width(s, scale) + (max(1, scale // 3) if bold else 0)
        return self.text((self.w - w) // 2, y, s, scale, color, bold=bold)


# ---------------------------------------------------------------- pictograms
def picto_flags(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    flag_colors = [(90, 160, 220), (40, 140, 70), (240, 200, 40),
                   (200, 60, 50), (30, 60, 140)]
    step = (size - 12) // 5
    for i, fc in enumerate(flag_colors):
        px = x + 6 + i * step
        cv.vline(px, y + 22, 62, NAVY, 3)
        cv.rect(px + 2, y + 22, 15, 16, fc)
    cv.hline(x + 6, y + 84, size - 12, NAVY, 3)


def picto_eu_stars(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    cx, cy = x + size // 2, y + size // 2
    for i in range(12):
        a = 2 * math.pi * i / 12 - math.pi / 2
        sx = int(cx + 34 * math.cos(a))
        sy = int(cy + 34 * math.sin(a))
        cv.rect(sx - 3, sy - 1, 7, 3, (255, 210, 60))
        cv.rect(sx - 1, sy - 3, 3, 7, (255, 210, 60))


def picto_cedar(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    cx = x + size // 2
    green = (24, 110, 55)
    cv.triangle(cx - 34, y + 62, cx, y + 22, cx + 34, y + 62, green)
    cv.triangle(cx - 28, y + 76, cx, y + 40, cx + 28, y + 76, green)
    cv.triangle(cx - 20, y + 88, cx, y + 56, cx + 20, y + 88, green)
    cv.rect(cx - 4, y + 88, 8, 12, (120, 80, 40))


def picto_bitcoin(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    cx, cy = x + size // 2, y + size // 2
    cv.disc(cx, cy, 38, (240, 178, 40))
    cv.disc(cx, cy, 32, (250, 205, 80))
    # bold "B" centred
    bs = 6
    bw = text_width("B", bs)
    cv.text(cx - bw // 2, cy - 21, "B", bs, NAVY, bold=True)


def picto_ev_car(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    # lightning bolt above the car
    bolt = [(x + 62, y + 10), (x + 76, y + 10), (x + 68, y + 30),
            (x + 78, y + 30), (x + 58, y + 58), (x + 66, y + 34),
            (x + 56, y + 34)]
    cv.polygon(bolt, (240, 190, 20))
    # car body
    cv.rect(x + 12, y + 58, 84, 22, (0, 120, 110))
    cv.rect(x + 28, y + 42, 52, 18, (0, 120, 110))
    cv.rect(x + 34, y + 47, 40, 10, (220, 240, 245))
    cv.disc(x + 30, y + 82, 10, NAVY)
    cv.disc(x + 78, y + 82, 10, NAVY)
    cv.disc(x + 30, y + 82, 4, (200, 200, 200))
    cv.disc(x + 78, y + 82, 4, (200, 200, 200))
    cv.hline(x + 10, y + 94, 88, NAVY, 2)


def picto_cyclone(cv, x, y, size, bg):
    cv.rect(x, y, size, size, bg)
    cx, cy = x + size // 2, y + size // 2 - 6
    # concentric storm rings
    for r, col in [(38, (60, 90, 140)), (28, (90, 120, 170)), (18, (120, 150, 195))]:
        cv.disc(cx, cy, r, col)
        cv.disc(cx, cy, r - 4, bg)
    cv.disc(cx, cy, 8, (60, 90, 140))
    # wind streaks
    for i, wy in enumerate((y + 82, y + 90, y + 98)):
        cv.hline(x + 14 + i * 8, wy, 60 - i * 10, (60, 90, 140), 3)


PICTOS = [picto_flags, picto_eu_stars, picto_cedar,
          picto_bitcoin, picto_ev_car, picto_cyclone]

# ---------------------------------------------------------------- the stories
# Verified 4 December 2026 stories (any time zone), sources in comments.
STORIES = [
    {
        "kicker": "SOUTH AMERICA",
        "headline": "MILEI TAKES MERCOSUR CHAIR",
        "summary": "Leaders meet in Montevideo as Argentina takes the "
                   "chair, split over solo US trade deals.",
        # Mercosur.int; Reuters diary; 111next, 2-3 Dec 2026
    },
    {
        "kicker": "EUROPE",
        "headline": "EU JUSTICE MINISTERS MEET",
        "summary": "Ministers gather in Brussels for the justice "
                   "session on migration and security.",
        # Reuters diary, Friday 4 December 2026
    },
    {
        "kicker": "MIDDLE EAST",
        "headline": "BELGIUM'S KING IN LEBANON",
        "summary": "King Philippe begins a two-day visit to Beirut, "
                   "meeting the president, PM and speaker.",
        # Reuters diary, 4-5 December 2026
    },
    {
        "kicker": "MARKETS",
        "headline": "BITCOIN STILL SLIDING",
        "summary": "Crypto's rout runs into Friday. Bitcoin holds near "
                   "$52,000 after a 14% plunge on AI fears.",
        # CNN; Bacoor Dec-4 market snapshot; Bloomberg via OnCoin
    },
    {
        "kicker": "ENERGY",
        "headline": "EVS PASS HYBRIDS IN GERMANY",
        "summary": "Pure electric cars outsold hybrids in Germany in "
                   "November as petrol and diesel sales fell.",
        # news-world.net, dated 4 December 2026
    },
    {
        "kicker": "WEATHER",
        "headline": "BOMB CYCLONE OFF URUGUAY",
        "summary": "A fast-strengthening storm forms over the South "
                   "Atlantic, bringing strong winds to Uruguay.",
        # news-world.net, dated 4 December 2026
    },
]

# ---------------------------------------------------------------- page
def draw_page():
    cv = Canvas(W, H, PAPER)

    # masthead
    cv.rect(0, 0, W, 138, NAVY)
    cv.text_center(45, "THE WORLD TODAY", 7, CARD, bold=True)
    cv.rect(0, 138, W, 6, RED)

    # date + tagline
    cv.text_center(164, "FRIDAY, 4 DECEMBER 2026", 5, NAVY, bold=True)
    cv.text_center(210, "SIX STORIES FROM ONE DAY - MONTEVIDEO TO BRUSSELS",
                   2, GREY)
    cv.hline(32, 236, W - 64, RULE, 2)

    # story grid: 3 columns x 2 rows
    cell_w, cell_h = 304, 330
    xs = [32, 360, 688]
    ys = [250, 604]
    for idx, st in enumerate(STORIES):
        cx = xs[idx % 3]
        cy = ys[idx // 3]
        accent = ACCENTS[idx]
        # card
        cv.rect(cx, cy, cell_w, cell_h, CARD)
        cv.rect(cx, cy, cell_w, 3, accent)
        cv.hline(cx, cy + cell_h - 1, cell_w, NAVY, 1)
        cv.vline(cx, cy, cell_h, NAVY, 1)
        cv.vline(cx + cell_w - 1, cy, cell_h, NAVY, 1)
        cv.hline(cx, cy, cell_w, NAVY, 1)
        # pictogram (top-left) + kicker beside it
        px, py = cx + 12, cy + 12
        PICTOS[idx](cv, px, py, 108, PANELS[idx])
        cv.rect(px, py, 108, 2, accent)
        tx = cx + 132
        kicker_lines = wrap_text(st["kicker"], 2, cell_w - 132 - 12)
        ky = cy + 18
        for ln in kicker_lines[:2]:
            cv.text(tx, ky, ln, 2, accent, bold=True)
            ky += 20
        cv.rect(tx, ky + 2, 42, 3, accent)
        # headline, full width, large scale
        lines = wrap_text(st["headline"], 4, cell_w - 24)
        hy = cy + 132
        for ln in lines[:3]:
            cv.text(cx + 12, hy, ln, 4, INK, bold=True)
            hy += 34
        # summary
        slines = wrap_text(st["summary"], 2, cell_w - 24)
        sy = cy + 242
        for ln in slines[:4]:
            cv.text(cx + 12, sy, ln, 2, INK)
            sy += 20

    # footer
    cv.hline(32, 948, W - 64, RULE, 2)
    cv.text_center(962, "4 DECEMBER 2026 - WORLD NEWS IN ONE IMAGE", 2, NAVY,
                   bold=True)
    cv.text_center(988, "SOURCES: REUTERS - CNN - MERCOSUR - EU COUNCIL",
                   2, GREY)
    return cv


# ---------------------------------------------------------------- PNG encode
def png_bytes(cv):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv.px[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b""))


def main():
    cv = draw_page()
    data = png_bytes(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
