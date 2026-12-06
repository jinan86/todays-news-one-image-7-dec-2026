#!/usr/bin/env python3
"""THE WORLD TODAY - Monday 7 December 2026, in one image.

A deterministic, stdlib-only program that draws a newspaper front page
(1024x1024 PNG) summing up the world news of Monday 7 December 2026 and
writes it to /output/entry.png (or $OUTPUT_PATH when set for local tests).

Everything is hard-coded: no network, no clock, no randomness, so two runs
produce byte-identical output. The PNG encoder (zlib + struct) and the 5x7
bitmap font are implemented from scratch in this file - no Pillow, no
external libraries.

Layout (1024x1024, cream newsprint #f7f2e7, black ink):
  masthead "THE WORLD TODAY" with the date line, a thick-thin rule pair,
  a full-width lead story on the Gaza strike with a skyline illustration,
  two rows of three story cards (Bondi, Pakistan gold mine, MI6; Sri Lanka,
  H-1B audit, Gambia election), a bottom strip (markets and the day ahead,
  sport, the UN), and a footer stating that every story is dated Monday
  7 December 2026 (UTC) with sources named on each story.

Type sizes: masthead scale 9, lead headline scale 4, card headlines scale 3,
body and source lines scale 2. Every block of text is word-wrapped into its
own box and the card renderer raises an error rather than let text overflow.

Run:  python3 main.py
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# Palette: cream newsprint, black ink, one red and one slate accent.
PAPER = (247, 242, 231)
INK = (20, 20, 20)
RED = (155, 34, 38)
SLATE = (61, 90, 128)
SKY = (176, 196, 214)
GOLD = (185, 138, 47)
GREY = (96, 92, 84)

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, top row first.
# Covers A-Z, a-z, 0-9 and common punctuation.
# ---------------------------------------------------------------------------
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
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
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "\\": ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    "^": ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    "{": ("00110", "01000", "01000", "11110", "01000", "01000", "00110"),
    "}": ("01100", "00010", "00010", "01111", "00010", "00010", "01100"),
    "`": ("01000", "00100", "00000", "00000", "00000", "00000", "00000"),
}


# ---------------------------------------------------------------------------
# Canvas: a plain RGB raster with small drawing helpers.
# ---------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.rect(0, 0, w, h, bg)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def outline(self, x, y, w, h, color):
        self.hline(x, y, w, color)
        self.hline(x, y + h - 1, w, color)
        self.vline(x, y, h, color)
        self.vline(x + w - 1, y, h, color)

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - dx, cy + dy, 2 * dx + 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            t1 = (y - ay) / (cy - ay) if cy != ay else 0.0
            x_left = ax + (cx - ax) * t1
            if y < by:
                t2 = (y - ay) / (by - ay) if by != ay else 0.0
                x_right = ax + (bx - ax) * t2
            else:
                t2 = (y - by) / (cy - by) if cy != by else 0.0
                x_right = bx + (cx - bx) * t2
            xa, xb = int(min(x_left, x_right)), int(max(x_left, x_right))
            self.hline(xa, y, xb - xa + 1, color)


# ---------------------------------------------------------------------------
# Text: measuring, word wrap, drawing.
# ---------------------------------------------------------------------------
def _gap(scale, gap):
    return scale if gap is None else gap


def char_advance(scale, gap=None):
    return 5 * scale + _gap(scale, gap)


def text_width(text, scale, gap=None):
    if not text:
        return 0
    return len(text) * char_advance(scale, gap) - _gap(scale, gap)


def wrap_text(text, scale, max_width, gap=None):
    """Greedy word wrap; never lets a word overflow the box."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale, gap) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            # A single word wider than the box: hard-split it.
            while text_width(word, scale, gap) > max_width:
                n = max(1, max_width // char_advance(scale, gap))
                lines.append(word[:n])
                word = word[n:]
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_text(cv, x, y, text, scale, color, gap=None):
    adv = char_advance(scale, gap)
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph:
            for r, row in enumerate(glyph):
                for c, bit in enumerate(row):
                    if bit == "1":
                        cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
        cx += adv
    return cx


def draw_centered(cv, x, y, width, text, scale, color, gap=None):
    tw = text_width(text, scale, gap)
    draw_text(cv, x + (width - tw) // 2, y, text, scale, color, gap)


def draw_lines(cv, x, y, lines, scale, color, pitch=None, gap=None):
    p = 8 * scale if pitch is None else pitch
    for i, line in enumerate(lines):
        draw_text(cv, x, y + i * p, line, scale, color, gap)
    return y + len(lines) * p


# ---------------------------------------------------------------------------
# PNG writer: RGB, no interlace, one filter byte per row, zlib level 9.
# No ancillary chunks (no tIME, no text) are written, so the output bytes
# depend only on the pixels: the same page always compresses identically.
# ---------------------------------------------------------------------------
def _crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(
        ">I", _crc32(tag + data))


def write_png(path, width, height, rgb):
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: None
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------------------
# Small geometric illustrations, one per story card.
# ---------------------------------------------------------------------------
def motif_beach(cv, x, y, w, h):
    cv.circle(x + w - 22, y + 7, 6, GOLD)
    for k, yy in enumerate((y + h - 8, y + h - 4)):
        for i in range(0, w - 8, 16):
            cv.line(x + i, yy, x + i + 8, yy - 3, SLATE)
            cv.line(x + i + 8, yy - 3, x + i + 16, yy, SLATE)
    cv.hline(x, y + h - 1, w, INK)


def motif_mountain(cv, x, y, w, h):
    cv.triangle(x + 6, y + h - 2, x + 52, y + 2, x + 98, y + h - 2, SLATE)
    cv.triangle(x + 90, y + h - 2, x + 150, y + 6, x + 210, y + h - 2, INK)
    cv.triangle(x + 200, y + h - 2, x + 250, y + 4, x + 286, y + h - 2, SLATE)
    cv.hline(x, y + h - 1, w, INK)


def motif_circuit(cv, x, y, w, h):
    pts = [(x + 20, y + 6), (x + 90, y + 13), (x + 160, y + 5),
           (x + 230, y + 12), (x + 270, y + 6)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, SLATE)
    for (px, py) in pts:
        cv.circle(px, py, 4, RED)
    cv.rect(x + 60, y + h - 7, 10, 5, SLATE)
    cv.rect(x + 190, y + h - 7, 10, 5, SLATE)
    cv.hline(x, y + h - 1, w, INK)


def motif_bars(cv, x, y, w, h):
    for i in range(5):
        cv.vline(x + 14 + i * 16, y + 2, h - 4, INK)
    cv.rect(x + 120, y + 3, 34, h - 6, SLATE)
    cv.rect(x + 126, y + 7, 22, 6, PAPER)
    cv.rect(x + 180, y + 3, 34, h - 6, SLATE)
    cv.rect(x + 186, y + 7, 22, 6, PAPER)
    cv.hline(x, y + h - 1, w, INK)


def motif_document(cv, x, y, w, h):
    cv.rect(x + 30, y + 1, 60, h - 3, PAPER)
    cv.outline(x + 30, y + 1, 60, h - 3, INK)
    for i in range(3):
        cv.hline(x + 36, y + 5 + i * 4, 48, GREY)
    cv.line(x + 120, y + 10, x + 132, y + h - 4, RED)
    cv.line(x + 132, y + h - 4, x + 160, y + 2, RED)
    cv.hline(x, y + h - 1, w, INK)


def motif_ballot(cv, x, y, w, h):
    cv.rect(x + 100, y + 5, 70, h - 7, SLATE)
    cv.hline(x + 110, y + 7, 50, PAPER)
    cv.rect(x + 30, y + 2, 44, 8, GOLD)
    cv.line(x + 210, y + 10, x + 222, y + h - 3, RED)
    cv.line(x + 222, y + h - 3, x + 250, y + 2, RED)
    cv.hline(x, y + h - 1, w, INK)


MOTIFS = {
    "beach": motif_beach,
    "mountain": motif_mountain,
    "circuit": motif_circuit,
    "bars": motif_bars,
    "document": motif_document,
    "ballot": motif_ballot,
}


# ---------------------------------------------------------------------------
# Story card: kicker, headline, body, source line, motif band.
# Raises if the text does not fit the card - fail loudly, never overflow.
# ---------------------------------------------------------------------------
def card(cv, x, y, w, h, kicker, headline, body, source, motif):
    cv.outline(x, y, w, h, INK)
    ix, iw = x + 12, w - 24
    band_h = 19
    band_y = y + h - 10 - band_h
    cy = y + 10
    draw_text(cv, ix, cy, kicker, 2, RED)
    cy += 20
    hl = wrap_text(headline, 3, iw)
    assert len(hl) <= 2, f"headline too long: {headline!r} -> {hl}"
    cy = draw_lines(cv, ix, cy, hl, 3, INK, pitch=24)
    cy += 6
    bl = wrap_text(body, 2, iw)
    assert len(bl) <= 4, f"body too long: {body!r} -> {bl}"
    cy = draw_lines(cv, ix, cy, bl, 2, INK, pitch=16)
    cy += 6
    sl = wrap_text(source, 2, iw)
    assert len(sl) <= 2, f"source too long: {source!r} -> {sl}"
    cy = draw_lines(cv, ix, cy, sl, 2, SLATE, pitch=16)
    assert cy + 6 <= band_y, f"card overflow: {kicker} ends at {cy}, band at {band_y}"
    MOTIFS[motif](cv, ix, band_y, iw, band_h)


# ---------------------------------------------------------------------------
# Lead illustration: a city skyline with sun and flag.
# ---------------------------------------------------------------------------
def lead_skyline(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.outline(x, y, w, h, INK)
    cv.circle(x + w - 48, y + 30, 16, GOLD)
    base = y + h - 2
    heights = [62, 96, 74, 118, 84, 104, 70]
    bw = w // len(heights)
    for i, bh in enumerate(heights):
        bx = x + i * bw + 3
        cv.rect(bx, base - bh, bw - 6, bh, INK)
        for wy in range(base - bh + 8, base - 6, 12):
            for wx in range(bx + 5, bx + bw - 10, 10):
                cv.rect(wx, wy, 4, 5, PAPER)
    # Flag on the tallest building.
    fx = x + 3 * bw + (bw - 6) // 2
    cv.vline(fx, base - 118 - 14, 14, INK)
    cv.triangle(fx, base - 118 - 14, fx + 16, base - 118 - 10, fx,
                base - 118 - 6, RED)
    cv.hline(x, base, w, INK)


# ---------------------------------------------------------------------------
# Page layout (1024x1024). All stories are dated Monday 7 December 2026.
# ---------------------------------------------------------------------------
def build_page():
    cv = Canvas(W, H, PAPER)
    mx, cw = 28, 968  # left margin, content width

    # --- Masthead -------------------------------------------------------
    draw_centered(cv, mx, 16, cw, "THE WORLD TODAY", 9, INK)
    draw_text(cv, mx, 88, "EST. 2026", 2, GREY)
    draw_centered(cv, mx, 88, cw,
                  "Monday, 7 December 2026 - World news in one page", 2, INK)
    right = "MONDAY EDITION"
    draw_text(cv, mx + cw - text_width(right, 2), 88, right, 2, GREY)
    cv.rect(mx, 110, cw, 4, INK)
    cv.rect(mx, 118, cw, 2, INK)

    # --- Lead story -----------------------------------------------------
    lead_head = "Israel says it targeted top Hamas militant in Gaza strike"
    hl = wrap_text(lead_head, 4, cw)
    assert len(hl) == 2, hl
    draw_lines(cv, mx, 134, hl, 4, INK, pitch=32)
    cv.hline(mx, 202, 620, GREY)
    lead_body = (
        "Israel said it targeted a top Hamas militant in a strike on Gaza "
        "on Monday. The strike was the latest escalation as Israel "
        "continued its campaign in the territory."
    )
    bl = wrap_text(lead_body, 2, 620)
    assert len(bl) == 4, bl
    draw_lines(cv, mx, 208, bl, 2, INK, pitch=16)
    draw_text(cv, mx, 282, "Source: Reuters - 7 December 2026", 2, SLATE)
    draw_text(cv, mx, 308, "Inside: Bondi, Pakistan, MI6, Sri Lanka, H-1B, Gambia",
              2, GREY)
    lead_skyline(cv, 672, 208, 324, 152)
    cv.rect(mx, 368, cw, 2, INK)

    # --- Story rows -----------------------------------------------------
    row_y = (378, 591)
    card_w, card_h, gap = 312, 205, 16
    cards_row1 = [
        ("AUSTRALIA", "Arrest at Bondi Beach",
         "Police arrested a man at Bondi Beach ahead of an event marking "
         "the shooting anniversary.",
         "Reuters - 7 Dec 2026", "beach"),
        ("PAKISTAN", "Car bomb at gold mine",
         "Huge car bomb used in attack; foreign workers taken hostage.",
         "Pakistan officials - 7 Dec 2026", "mountain"),
        ("BRITAIN", "MI6 chief warns on AI risks",
         "MI6 chief warns AI poses serious risks; conflict with Russia "
         "not 'inexorable'.",
         "MI6 - 7 Dec 2026", "circuit"),
    ]
    cards_row2 = [
        ("SRI LANKA", "120 held in scam crackdown",
         "Police in Sri Lanka arrested 120 people in a Chinese-backed "
         "scam crackdown.",
         "Police - 7 Dec 2026", "bars"),
        ("UNITED STATES", "US audits H-1B visa scheme",
         "The US launched an audit of the H-1B visa and PERM programmes "
         "to weed out fraud.",
         "Washington - 7 Dec 2026", "document"),
        ("THE GAMBIA", "Gambia votes for president",
         "Gambia held a presidential election as incumbent Adama Barrow "
         "seeks a third term.",
         "Reuters - 7 Dec 2026", "ballot"),
    ]
    for y, row in zip(row_y, (cards_row1, cards_row2)):
        for i, (kicker, head, body, source, motif) in enumerate(row):
            card(cv, mx + i * (card_w + gap), y, card_w, card_h,
                 kicker, head, body, source, motif)

    # --- Bottom strip: markets, sport, the UN ---------------------------
    strip_y, strip_h = 804, 170
    cv.hline(mx, strip_y, cw, INK)
    col_w = 312
    headings = ["MARKETS & DAY AHEAD", "SPORT", "AT THE UN - UN Web TV"]
    strips = [
        ["Eurozone revised Q3 GDP due Monday (Eurostat)",
         "China releases Nov FX reserves (PBOC)",
         "Nasdaq and NYSE launch 23-hour trading",
         "Hang Seng live; Berlin hosts ministers"],
        ["Canada 3-1 Jamaica: CONCACAF women's champions (7 Dec 2026)",
         "India U-19 women sweep England 5-0 in T20 series (7 Dec 2026)"],
        ["UN Security Council meets on Myanmar",
         "Human Rights Council opens 40th special session",
         "UN Water Conference flag-raising ceremony"],
    ]
    for i, (heading, items) in enumerate(zip(headings, strips)):
        cx = mx + i * (col_w + gap)
        draw_text(cv, cx, strip_y + 8, heading, 2, RED)
        cy = strip_y + 29
        for item in items:
            lines = wrap_text(item, 2, col_w - 24)
            cy = draw_lines(cv, cx, cy, lines, 2, INK, pitch=15)
            cy += 3
        if i:
            cv.vline(cx - 8, strip_y + 8, strip_h - 16, GREY)

    # --- Footer ---------------------------------------------------------
    draw_centered(
        cv, mx, 980, cw,
        "All stories dated Monday 7 December 2026 (UTC). "
        "Sources as named on each story.", 2, INK, gap=1)
    draw_centered(
        cv, mx, 996, cw,
        "Also today: three teachers face charges over Malaysia's "
        "2026 SPM paper leak.", 2, GREY, gap=1)
    return cv


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    cv = build_page()
    nbytes = write_png(out, W, H, cv.px)
    with open(out, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    print(f"WROTE {out} {W}x{H} {nbytes} bytes sha256={digest}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
