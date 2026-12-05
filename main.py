#!/usr/bin/env python3
"""news-image-20261205: draw one front page summing up Saturday 5 December 2026.

Pure stdlib Python. No network, no clock, no randomness: the same input always
produces the same PNG bytes. Writes entry.png into MAKEFUN_OUTPUT_DIR (or
/output, or ./out when neither exists).

Layout: masthead with the date, one lead market story with a drawn chart,
four featured stories with pictograms, a twelve-item index of the rest of
the day, and a source line. Every story was first reported on 5 December
2026 (verified against live news sources before the build).
"""

import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (252, 245, 226)
INK = (24, 24, 24)
RED = (176, 22, 22)
GREY = (98, 92, 84)
RULE = (198, 186, 166)
LIGHT = (238, 228, 206)
BLUE = (28, 68, 120)
GREEN = (34, 110, 60)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 pixels, "#" on, "." off. Text is uppercased
# before drawing; anything outside the table becomes a space.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", "..#..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#..#", "#..##"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "<": ("....#", "...#.", "..#..", ".#...", "..#..", "...#.", "....#"),
    ">": ("#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."),
    "[": (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    "]": (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.##.", "#....", ".###."),
}

CHAR_W = 6  # glyph 5 px + 1 px gap, before scaling


def clean(text):
    """Normalise to the font's alphabet: ASCII, uppercased, dashes unified."""
    out = []
    for ch in text.upper():
        if ch in FONT:
            out.append(ch)
        elif ch in "\u2013\u2014":
            out.append("-")
        elif ch in "\u2018\u2019":
            out.append("'")
        elif ch in "\u201c\u201d":
            out.append('"')
        elif ch == "\u00b7":
            out.append("*")
        else:
            out.append(" ")
    return "".join(out)


def text_width(text, scale):
    return len(clean(text)) * CHAR_W * scale - scale


def wrap(text, max_px, scale):
    """Greedy word wrap: returns lines that each fit inside max_px."""
    words = clean(text).split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.set(x, y, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, color, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill and d <= r * r:
                    self.set(xx, yy, color)
                elif not fill and r * r - 2 * r <= d <= r * r:
                    self.set(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle via scanline rows between sorted vertices."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            if y < by:
                xa = ax + (bx - ax) * (y - ay) / max(1, by - ay)
                xb = ax + (cx - ax) * (y - ay) / max(1, cy - ay)
            else:
                xa = bx + (cx - bx) * (y - by) / max(1, cy - by)
                xb = ax + (cx - ax) * (y - ay) / max(1, cy - ay)
            lo, hi = sorted([int(round(xa)), int(round(xb))])
            for x in range(lo, hi + 1):
                self.set(x, y, color)

    def text(self, x, y, s, scale, color):
        s = clean(s)
        for ci, ch in enumerate(s):
            glyph = FONT.get(ch, FONT[" "])
            ox = x + ci * CHAR_W * scale
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] in "1#":
                        self.rect(ox + col * scale, y + row * scale,
                                  scale, scale, color)
        return x + len(s) * CHAR_W * scale

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def block(self, x, y, s, scale, color, max_px, leading=None):
        """Wrapped paragraph; returns y just below the last line."""
        lh = leading or (7 * scale + 3 * scale)
        for line in wrap(s, max_px, scale):
            self.text(x, y, line, scale, color)
            y += lh
        return y


# ------------------------------------------------------------------ content
LEAD_HEAD = "BITCOIN SLIDES BELOW $50,000"
LEAD_DECK = ("THE CRYPTOCURRENCY SINKS UNDER $50,000 FOR THE FIRST TIME IN "
             "THE SLIDE AS FEARS OVER ENCRYPTION SECURITY DEEPEN AND "
             "CRYPTO FEAR HITS A RECORD LOW.")
LEAD_STAT = "BTC UNDER $50K * FEAR AT RECORD LOW"

FEATURED = [
    ("LEBANON", "GRENADE BLAST WOUNDS 3 SOLDIERS",
     "AMID HEZBOLLAH PROTESTS IN LEBANON", "blast"),
    ("INDIA", "RBI LIFTS RATE TO 6 PERCENT",
     "HALF-POINT HIKE TO TAME INFLATION", "bank"),
    ("UNITED STATES", "BOLTON JAILED FOR SIX MONTHS",
     "EX-TRUMP ADVISER OVER CLASSIFIED FILES", "bars"),
    ("CUBA", "HAVANA CONDEMNS AIRSPACE INCURSION",
     "MILITARY JET FLIES OVER THE CAPITAL", "jet"),
]

INDEX = [
    "FORT HOOD EXECUTION TO GO AHEAD TODAY",
    "WOOLWORTHS BREACH HITS 14M SHOPPERS",
    "GUKESH DRAWS GAME 9; SINDAROV LEADS",
    "SPACEX FALCON 9 TO LAUNCH NROL-132",
    "VANCE MEETS GULF ENVOYS ON IRAN",
    "RAINS FLOOD GAZA DISPLACEMENT CAMPS",
    "CHEETAH QUADS BORN AT KUNO PARK",
    "HUANG NUCLEAR CLEARANCE SPARKS US ROW",
    "DUTERTE BLASTS 'PERSECUTION' AT TRIAL",
    "NARANG TAKES OLYMPIC HELM UNOPPOSED",
    "AMARINDER SINGH REJOINS CONGRESS",
    "TRUMP DEFENDS NVIDIA CHIEF",
]

FOOTER = ("SOURCES: WSJ * AL JAZEERA * BBC * REUTERS * THE HINDU * "
          "5 DEC 2026  •  DRAWN BY A PROGRAM, NO PHOTOGRAPHS")


# ------------------------------------------------------------------ icons
def icon(c, kind, x, y, s, color):
    """Small pictogram inside a s x s box at (x, y)."""
    if kind == "blast":  # starburst: radiating lines from a centre
        cx, cy = x + s // 2, y + s // 2
        c.circle(cx, cy, s // 8, color)
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (-1, -1), (1, -1), (-1, 1),
                       (2, 1), (-2, -1), (2, -1), (-2, 1),
                       (1, 2), (-1, -2), (1, -2), (-1, 2)]:
            c.line(cx, cy, cx + dx * s // 4, cy + dy * s // 4, color)
    elif kind == "bank":  # bank front: roof, columns, base
        c.triangle(x, y + s // 4, x + s // 2, y, x + s, y + s // 4, color)
        for i in range(4):
            cx = x + s // 8 + i * s // 4
            c.rect(cx, y + s // 3, s // 12, s // 2, color)
        c.rect(x, y + s * 5 // 6, s, s // 12, color)
    elif kind == "bars":  # prison bars
        for i in range(4):
            cx = x + s // 8 + i * s // 4
            c.rect(cx, y, s // 12, s, color)
        c.rect(x, y, s, s // 10, color)
        c.rect(x, y + s * 9 // 10, s, s // 10, color)
    elif kind == "jet":  # simple jet silhouette, nose to the right
        c.triangle(x + s // 2, y + s // 2, x + s, y + s // 2,
                   x + s // 2, y + s * 3 // 4, color)
        c.rect(x, y + s * 5 // 12, s * 7 // 10, s // 6, color)
        c.triangle(x + s // 4, y + s * 5 // 12, x + s // 2, y,
                   x + s // 2, y + s * 5 // 12, color)
        c.triangle(x + s // 4, y + s * 7 // 12, x + s // 2, y + s,
                   x + s // 2, y + s * 7 // 12, color)


def chart(c, x, y, w, h):
    """Descending candlesticks for the Bitcoin slide."""
    c.rect(x, y, w, h, (255, 255, 255))
    c.rect(x, y, w, 2, RULE)
    c.rect(x, y + h - 2, w, 2, RULE)
    c.rect(x, y, 2, h, RULE)
    c.rect(x + w - 2, y, 2, h, RULE)
    for gy in range(1, 4):
        yy = y + h * gy // 4
        for xx in range(x + 4, x + w - 4, 8):
            c.set(xx, yy, RULE)
    values = [96, 93, 95, 88, 86, 90, 82, 78, 80, 72, 68, 70, 62, 58, 60, 52]
    n = len(values)
    bw = (w - 16) // n
    for i, v in enumerate(values):
        top = y + 8 + (100 - v) * (h - 32) // 100
        bx = x + 8 + i * bw
        c.rect(bx + 1, y + 6, 3, top - y - 6, RED)
        c.rect(bx, top, bw - 3, y + h - 24 - top, RED)
    c.text(x + 8, y + h - 16, "DEC 1", 1, GREY)
    c.text(x + w - 44, y + h - 16, "DEC 5", 1, GREY)


# ------------------------------------------------------------------ layout
def draw():
    c = Canvas(W, H, PAPER)
    c.rect(6, 6, W - 12, H - 12, PAPER)
    c.rect(6, 6, W - 12, 3, INK)
    c.rect(6, H - 9, W - 12, 3, INK)
    c.rect(6, 6, 3, H - 12, INK)
    c.rect(W - 9, 6, 3, H - 12, INK)

    # Masthead
    c.text_centred(W // 2, 26, "THE WORLD TODAY", 6, INK)
    c.hline(40, 108, W - 80, RED, 4)
    c.text_centred(W // 2, 122, "SATURDAY 5 DECEMBER 2026", 3, RED)
    c.hline(40, 152, W - 80, INK, 2)
    c.text_centred(W // 2, 162,
                   "ONE DAY IN ONE PICTURE - THE WORLD NEWS", 2, GREY)

    # Lead story
    ly = 196
    c.text(40, ly, "MARKETS  —  LEAD STORY", 2, RED)
    c.hline(40, ly + 22, 560, INK, 2)
    hy = ly + 34
    hy = c.block(40, hy, LEAD_HEAD, 3, INK, 560, leading=30)
    hy = c.block(40, hy + 6, LEAD_DECK, 2, INK, 560, leading=20)
    c.text(40, hy + 10, LEAD_STAT, 2, GREY)
    chart(c, 640, ly, 344, 190)

    # Featured 2x2 grid
    gy = 420
    c.hline(40, gy, W - 80, INK, 2)
    c.text(40, gy + 10, "THE DAY'S OTHER BIG STORIES", 2, RED)
    cell_w, cell_h = 472, 148
    for i, (kick, head, deck, kind) in enumerate(FEATURED):
        cx = 40 + (i % 2) * (cell_w + 0)
        cy = 460 + (i // 2) * cell_h
        if i % 2 == 1:
            cx = 40 + cell_w
        icon(c, kind, cx, cy + 8, 64, BLUE if kind in ("bank", "jet") else RED)
        tx = cx + 80
        c.text(tx, cy + 8, kick, 2, RED)
        y = c.block(tx, cy + 30, head, 2, INK, cell_w - 90, leading=20)
        c.block(tx, y + 2, deck, 2, GREY, cell_w - 90, leading=18)
        if i % 2 == 0:
            c.vline(40 + cell_w - 4, cy, cell_h - 12, RULE, 2)
        if i < 2:
            c.hline(40, cy + cell_h - 8, W - 80, RULE, 2)

    # Index
    iy = 770
    c.hline(40, iy, W - 80, INK, 2)
    c.text(40, iy + 10, "ALSO TODAY  —  5 DECEMBER", 2, RED)
    col_w = 472
    for i, item in enumerate(INDEX):
        col = i % 2
        row = i // 2
        ix = 40 + col * col_w
        iyy = 802 + row * 27
        c.text(ix, iyy, "*", 2, RED)
        c.block(ix + 18, iyy, item, 2, INK, col_w - 24, leading=18)

    # Footer
    c.hline(40, 968, W - 80, INK, 2)
    c.text_centred(W // 2, 980, FOOTER, 1, GREY)
    return c


# ------------------------------------------------------------------ png out
def write_png(c, path):
    raw = bytearray()
    for y in range(c.h):
        raw.append(0)
        raw += c.px[y * c.w * 3:(y + 1) * c.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else "out")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(draw(), path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
