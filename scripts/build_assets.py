#!/usr/bin/env python3
"""Generates the animated One Piece pixel-terminal SVGs used by README.md.

Usage:  python scripts/build_assets.py [out_dir]     (default: assets)
Re-run it any time to refresh the contribution grid.
"""
import datetime
import html
import os
import re
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
USER = "UTRINO-UTKARSH"
os.makedirs(OUT, exist_ok=True)

BG, CARD, LINE = "#0a0e17", "#0d1420", "#1f2a3d"
TXT, DIM = "#cbd5e1", "#64748b"
GOLD, RED, BLUE, GREEN, PURP, ORNG = "#fbbf24", "#ef4444", "#60a5fa", "#4ade80", "#a78bfa", "#fb923c"
FONT = "'JetBrains Mono','Fira Code',Consolas,'DejaVu Sans Mono','Courier New',monospace"
W = 830


# ----------------------------------------------------------------- helpers
def esc(s):
    return html.escape(s, quote=False)


def svg(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}" shape-rendering="crispEdges"><defs>{defs}</defs>{body}</svg>')


def save(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("wrote", name, len(content), "bytes")


def px(grid, pal, x, y, s):
    out = []
    for r, row in enumerate(grid):
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            e = c
            while e < len(row) and row[e] == ch:
                e += 1
            out.append(f'<rect x="{x + c * s}" y="{y + r * s}" width="{(e - c) * s}" height="{s}" fill="{pal[ch]}"/>')
            c = e
    return "".join(out)


def blink(x, y, w, h, color, dur=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}">'
            f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="{dur}s" repeatCount="indefinite"/></rect>')


def sparkle(x, y, color, dur=3, delay=0, s=3):
    cells = [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)]
    r = "".join(f'<rect x="{x + cx * s}" y="{y + cy * s}" width="{s}" height="{s}" fill="{color}"/>' for cx, cy in cells)
    return (f'<g opacity="0">{r}'
            f'<animate attributeName="opacity" values="0;1;1;0" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 -14" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></g>')


def star(x, y, color, dur, delay):
    return (f'<rect x="{x}" y="{y}" width="2" height="2" fill="{color}" opacity="0.2">'
            f'<animate attributeName="opacity" values="0.15;1;0.15" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></rect>')


def bob(inner, amp=4, dur=2.4, delay=0):
    return (f'<g>{inner}<animateTransform attributeName="transform" type="translate" '
            f'values="0 0;0 -{amp};0 0" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></g>')


def brackets(x, y, w, h, color, l=10):
    t = 2
    parts = [
        (x, y, l, t), (x, y, t, l),
        (x + w - l, y, l, t), (x + w - t, y, t, l),
        (x, y + h - t, l, t), (x, y + h - l, t, l),
        (x + w - l, y + h - t, l, t), (x + w - t, y + h - l, t, l),
    ]
    return "".join(f'<rect x="{a}" y="{b}" width="{c}" height="{d}" fill="{color}"/>' for a, b, c, d in parts)


def typed(uid, text_svg, plain_len, x, y, size, begin=0.0, per=0.055):
    """Typewriter reveal of a <text> element. Returns (defs, body, cursor_x_values)."""
    cw = size * 0.6
    n = plain_len
    vals = [round(i * cw, 1) for i in range(n + 1)]
    vals[-1] = round(n * cw + 24, 1)
    dur = round(n * per, 2)
    clip = (f'<clipPath id="{uid}"><rect x="{x}" y="{y - size - 4}" height="{size * 1.8}" width="0">'
            f'<animate attributeName="width" values="{";".join(map(str, vals))}" dur="{dur}s" begin="{begin}s" '
            f'calcMode="discrete" fill="freeze"/></rect></clipPath>')
    cur_vals = ";".join(str(round(x + i * cw, 1)) for i in range(n + 1))
    cursor = (f'<rect x="{x}" y="{y - size + 1}" width="{round(cw)}" height="{size + 3}" fill="{GOLD}">'
              f'<animate attributeName="x" values="{cur_vals}" dur="{dur}s" begin="{begin}s" calcMode="discrete" fill="freeze"/>'
              f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/></rect>')
    return clip, f'<g clip-path="url(#{uid})">{text_svg}</g>', cursor


def wave(y, amp, period, width, height, color, op, dur, direction=1):
    n = int(width / period) + 3
    d = f"M{-period} {y} q{period / 4} {-amp} {period / 2} 0" + f" t{period / 2} 0" * (n * 2)
    d += f" L{width + 2 * period} {height} L{-period} {height} Z"
    to = period * direction
    return (f'<path d="{d}" fill="{color}" opacity="{op}" shape-rendering="auto">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{to} 0" dur="{dur}s" repeatCount="indefinite"/></path>')


# ----------------------------------------------------------------- pixel art
HAT = ["......KKKK......", "....KKYYYYKK....", "...KYYYYYYYYK...", "..KYYYYYYYYYYK..",
       "..KRRRRRRRRRRK..", "..KRRRRRRRRRRK..", "KKKKKKKKKKKKKKKK", "KYYYYYYYYYYYYYYK",
       ".KYYYYYYYYYYYYK.", "..KKKKKKKKKKKK.."]
HAT_P = {"K": "#3b2410", "Y": "#fbbf24", "R": "#dc2626"}

SKULL = ["..WWWWWWWW..", ".WWWWWWWWWW.", "WWWWWWWWWWWW", "WWKKKWWKKKWW", "WWKKKWWKKKWW",
         "WWWWWKKWWWWW", ".WWWWWWWWWW.", "..WWWWWWWW..", "..WKWKWKWK..", "..WWWWWWWW.."]
SKULL_P = {"W": "#f1f5f9", "K": "#0a0e17"}

DROP = ["....RR....", "...RRRR...", "...RRRR...", "..RRRRRR..", ".RRRRRRRR.", ".RWRRRRRR.", "RRWRRRRRRR",
        "RRWRRRRRRR", "RRRRRRRRDR", "RRRRRRRRDD", ".RRRRRRDD.", "..RRRRDD..", "...DDDD..."]
DROP_P = {"R": "#ef4444", "W": "#fecaca", "D": "#991b1b"}

EYE = ["....BBBBBBBB....", "..BBWWWWWWWWBB..", ".BWWWWKKKKWWWWB.", "BWWWWKKKKKKWWWWB",
       ".BWWWWKKKKWWWWB.", "..BBWWWWWWWWBB..", "....BBBBBBBB...."]
EYE_P = {"B": "#60a5fa", "W": "#e2e8f0", "K": "#1e3a8a"}

PAD = ["..GGGGGGGGGGGG..", ".GGGGGGGGGGGGGG.", "GGGGKGGGGGGYGGGG", "GGGKKKGGGGYGRGGG",
       "GGGGKGGGGGGRGGGG", "GGGGGGGGGGGGGGGG", ".GGGGG....GGGGG.", "..GGG......GGG.."]
PAD_P = {"G": "#4ade80", "K": "#14532d", "Y": "#fde047", "R": "#f87171"}

SNAKE = ["PPPPPPPPPPPP....", "PPPPPPPPPPPP....", "PP..............", "PP..............",
         "PPPPPPPPPPPPPP..", "PPPPPPPPPPPPPP..", "............PP..", "............PP..",
         "..RR..PPPPPPPP..", "..RR..PKPPPPPP.."]
SNAKE_P = {"P": "#a78bfa", "R": "#f87171", "K": "#1e1b4b"}

DB = ["..OOOOOOOOOOOO..", ".OLLLLLLLLLLLLO.", ".OOOOOOOOOOOOOO.", ".OOOOOOOOOOOOOO.", "..DDDDDDDDDDDD..",
      ".OLLLLLLLLLLLLO.", ".OOOOOOOOOOOOOO.", ".OOOOOOOOOOOOOO.", "..DDDDDDDDDDDD..",
      ".OLLLLLLLLLLLLO.", ".OOOOOOOOOOOOOO.", "..OOOOOOOOOOOO.."]
DB_P = {"O": "#fb923c", "L": "#fed7aa", "D": "#9a3412"}

CHART = ["................", "..........CC....", "..........CC....", "....CC....CC....", "....CC....CC....",
         "..CCCC....CCCC..", "..CCCC.CC.CCCC..", "..CCCC.CC.CCCC..", "..CCCC.CC.CCCC..", "WWWWWWWWWWWWWWWW"]
CHART_P = {"C": "#2dd4bf", "W": "#475569"}

CROSS = ["....RRRRRRRR....", "....RRWWWWRR....", "....RRWWWWRR....", "RRRRRRWWWWRRRRRR", "RRWWWWWWWWWWWWRR",
         "RRWWWWWWWWWWWWRR", "RRRRRRWWWWRRRRRR", "....RRWWWWRR....", "....RRWWWWRR....", "....RRRRRRRR...."]
CROSS_P = {"R": "#fb7185", "W": "#fff1f2"}
TROPHY = ["YYYYYYYY", "YYYYYYYY", ".YYYYYY.", "..YYYY..", "...YY...", "...YY...", "..YYYY..", "..YYYY.."]

BOT = [".......CC.......", ".......CC.......", "..TTTTTTTTTTTT..", ".TTTTTTTTTTTTTT.", ".TTEEETTTTEEETT.",
       ".TTEEETTTTEEETT.", ".TTTTTTTTTTTTTT.", ".TTKKKKKKKKKKTT.", "..TTTTTTTTTTTT..", "...TT......TT..."]
BOT_P = {"T": "#c084fc", "K": "#3b0764", "E": "#fde047", "C": "#e9d5ff"}

MON = ["YYYYYYYYYYYYYYYY", "YKKKKKKKKKKKKKKY", "YKCCCCKKKKKKKKKY", "YKKKKKKKKKKKKKKY", "YKCCCCCCCKKKKKKY",
       "YKKKKKKKKKKKKKKY", "YKCCCCKKKKKKKKKY", "YKKKKKKKKKKKKKKY", "YYYYYYYYYYYYYYYY", "......YYYY......",
       "....YYYYYYYY...."]
MON_P = {"Y": "#fbbf24", "K": "#1c1917", "C": "#67e8f9"}

SHIP = [".......RRR......", ".......B........", ".....WWWBWWW....", "....WWWWBWWWW...", "....WWWWBWWWW...",
        "....WWWWBWWWW...", ".....WWWBWWW....", ".......B........", ".BBBBBBBBBBBBBB.", "..BYBYBYBYBYBB..",
        "...BBBBBBBBBB..."]
SHIP_P = {"R": "#ef4444", "B": "#92400e", "W": "#f8fafc", "Y": "#fbbf24"}

FONT57 = {
    "U": ["X...X"] * 6 + [".XXX."],
    "T": ["XXXXX"] + ["..X.."] * 6,
    "K": ["X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "H": ["X...X"] * 3 + ["XXXXX"] + ["X...X"] * 3,
    "I": ["XXXXX"] + ["..X.."] * 5 + ["XXXXX"],
    "N": ["X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"],
    "O": [".XXX."] + ["X...X"] * 5 + [".XXX."],
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "C": [".XXXX"] + ["X...."] * 5 + [".XXXX"],
    "D": ["XXXX."] + ["X...X"] * 5 + ["XXXX."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "F": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."],
    "G": [".XXXX", "X....", "X....", "X.XXX", "X...X", "X...X", ".XXXX"],
    "L": ["X...."] * 6 + ["XXXXX"],
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "V": ["X...X"] * 5 + [".X.X.", "..X.."],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    "'": ["..X..", "..X..", ".X...", ".....", ".....", ".....", "....."],
    ",": ["....."] * 4 + ["..X..", "..X..", ".X..."],
    "!": ["..X.."] * 5 + [".....", "..X.."],
    ".": ["....."] * 6 + ["..X.."],
    "-": ["....."] * 3 + ["XXXXX"] + ["....."] * 3,
    " ": ["....."] * 7,
}


def letter(ch, x, y, s, color):
    g = [r.replace("X", "#") for r in FONT57[ch]]
    return px(g, {"#": color}, x, y, s)


def ptext(text, x, y, sz, color):
    out = []
    for i, ch in enumerate(text.upper()):
        out.append(letter(ch, x + i * 6 * sz, y, sz, color))
    return "".join(out)


def ptyped(uid, text, x, y, sz, color, begin, per=0.05, keep_cursor=False, cur_color=None):
    """Pixel-font text with a per-character typewriter reveal. Returns (defs, body, cursor)."""
    adv = 6 * sz
    n = len(text)
    vals = ";".join(str(i * adv) for i in range(n + 1))
    dur = round(n * per, 2)
    clip = (f'<clipPath id="{uid}"><rect x="{x}" y="{y - 2}" height="{7 * sz + 4}" width="0">'
            f'<animate attributeName="width" values="{vals}" dur="{dur}s" begin="{begin}s" calcMode="discrete" fill="freeze"/></rect></clipPath>')
    xs = ";".join(str(x + i * adv) for i in range(n + 1))
    cur = (f'<rect x="{x}" y="{y}" width="{sz * 4}" height="{7 * sz}" fill="{cur_color or GOLD}">'
           f'<animate attributeName="x" values="{xs}" dur="{dur}s" begin="{begin}s" calcMode="discrete" fill="freeze"/>'
           f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/></rect>')
    if not keep_cursor:
        cur = (f'<g><animate attributeName="opacity" values="1;0" dur="0.01s" begin="{round(begin + dur, 2)}s" fill="freeze"/>{cur}</g>')
    return clip, f'<g clip-path="url(#{uid})">{ptext(text, x, y, sz, "#ffffff" if color is None else color)}</g>', cur



# ----------------------------------------------------------------- luffy jolly roger (procedural pixel art)
GW, GH = 40, 34
CREAM, CREAM_S = "#f4efe2", "#cdc3a8"
BONE, BONE_S = "#efe6d0", "#c4b794"
HATY, HATY_S, HATH = "#f5b82e", "#c98a14", "#fcd868"
RBAND, RBAND_S = "#c0262d", "#85191f"
DARK, OUTLINE, SCAR = "#14100f", "#1a1210", "#ff4d4d"
SHADE = {CREAM: CREAM_S, BONE: BONE_S, HATY: HATY_S, HATH: HATY, RBAND: RBAND_S}


def _put(c, x, y, col):
    if 0 <= x < GW and 0 <= y < GH:
        c[(x, y)] = col


def _ell(c, cx, cy, rx, ry, col, ymin=-99, ymax=99):
    for y in range(GH):
        for x in range(GW):
            if ymin <= y <= ymax and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                _put(c, x, y, col)


def _line(c, x1, y1, x2, y2, w, col):
    n = int(max(abs(x2 - x1), abs(y2 - y1)) * 3) + 1
    for i in range(n + 1):
        t = i / n
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        for dx in range(w):
            for dy in range(w):
                _put(c, int(round(x - (w - 1) / 2)) + dx, int(round(y - (w - 1) / 2)) + dy, col)


def _poly(c, pts, col):
    for y in range(GH):
        for x in range(GW):
            inside, j = False, len(pts) - 1
            for i in range(len(pts)):
                xi, yi, xj, yj = pts[i][0], pts[i][1], pts[j][0], pts[j][1]
                if (yi > y + 0.5) != (yj > y + 0.5) and x + 0.5 < (xj - xi) * (y + 0.5 - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                _put(c, x, y, col)


def _finish(c, outline=True):
    """Add bottom/right shading and a 1px dark outline, return {(x,y): color}."""
    out = dict(c)
    for (x, y), col in c.items():
        if col in SHADE and ((x + 1, y) not in c or (x, y + 1) not in c):
            out[(x, y)] = SHADE[col]
    if outline:
        for (x, y) in list(c):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in c and 0 <= q[0] < GW and 0 <= q[1] < GH:
                    out[q] = OUTLINE
    return out


def _render(cells, ox, oy, sz):
    rows = {}
    for (x, y), col in cells.items():
        rows.setdefault(y, {})[x] = col
    out = []
    for y in sorted(rows):
        xs = sorted(rows[y])
        i = 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1 and rows[y][xs[j + 1]] == rows[y][xs[i]]:
                j += 1
            out.append(f'<rect x="{ox + xs[i] * sz}" y="{oy + y * sz}" width="{(j - i + 1) * sz}" height="{sz}" fill="{rows[y][xs[i]]}"/>')
            i = j + 1
    return "".join(out)


def luffy_layers():
    base = {}
    # crossed bones (thick line + two knobs at each end)
    import math
    for (a, b2) in (((3.5, 3.5), (36.5, 31)), ((36.5, 3.5), (3.5, 31))):
        _line(base, round(a[0]), round(a[1]), round(b2[0]), round(b2[1]), 3, BONE)
        dx, dy = b2[0] - a[0], b2[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        for (ex, ey) in (a, b2):
            for sgn in (-1, 1):
                _ell(base, ex + nx * 1.9 * sgn, ey + ny * 1.9 * sgn, 2.1, 2.1, BONE)
    # skull + jaw
    _ell(base, 20, 19, 9.5, 7.8, CREAM)
    _ell(base, 20, 26, 5.8, 4.2, CREAM)
    # eye sockets, nose, teeth
    _ell(base, 16, 20, 3.2, 3.5, DARK)
    _ell(base, 24.5, 20, 2.4, 3.2, DARK)
    _poly(base, [(20, 23), (18.6, 25.5), (21.4, 25.5)], DARK)
    for y in (28, 29, 30):
        for x in (18, 20, 22):
            _put(base, x, y, DARK)
    # scarf wrapped under the chin
    _line(base, 29, 23, 13, 29, 3, RBAND)
    base = _finish(base)
    # scar line over the right eye (static part)
    for y in range(16, 26):
        base[(24, y)] = SCAR
    hat = {}
    _ell(hat, 20, 12, 15.5, 3.2, HATY)
    _ell(hat, 20, 7, 8.8, 6.8, HATY, ymax=11)
    for y in (9, 10, 11):
        for x in range(GW):
            if ((x - 20) / 8.8) ** 2 + ((y - 7) / 6.8) ** 2 <= 1:
                _put(hat, x, y, RBAND)
    _ell(hat, 16.5, 3.6, 3, 1.3, HATH)
    for (x, y) in [(4, 13), (3, 14), (5, 15), (6, 14), (4, 16), (35, 13), (36, 14), (34, 15), (37, 15), (35, 16)]:
        _put(hat, x, y, HATY)
    hat = _finish(hat)
    for (x, y) in [(15, 2), (16, 3), (16, 4), (17, 5), (17, 6)]:
        hat[(x, y)] = HATY_S if False else "#7c4a0a"
    tails = {}
    _poly(tails, [(29, 21), (35, 17), (39, 15.5), (37, 18.5), (34, 21), (38, 22.5), (30, 25)], RBAND)
    _poly(tails, [(29, 25), (36, 25), (38.5, 27.5), (33, 28), (29, 28)], RBAND)
    tails = _finish(tails)
    return base, hat, tails


def luffy_flag(gx, gy, sz=3):
    base, hat, tails = luffy_layers()
    cx, cy = GW * sz / 2, GH * sz / 2
    glint = (f'<g shape-rendering="crispEdges">'
             f'<rect x="{21 * sz}" y="{20 * sz}" width="{7 * sz}" height="{sz}" fill="#fff"/>'
             f'<rect x="{24 * sz}" y="{17 * sz}" width="{sz}" height="{7 * sz}" fill="#fff"/>'
             f'<rect x="{23 * sz}" y="{19 * sz}" width="{3 * sz}" height="{3 * sz}" fill="{SCAR}"/>'
             f'<animate attributeName="opacity" values="0.15;1;0.15;0.15" keyTimes="0;0.15;0.3;1" dur="3.2s" repeatCount="indefinite"/></g>')
    return (
        f'<g transform="translate({gx},{gy})" opacity="0">'
        f'<animate attributeName="opacity" values="0;1" dur="0.01s" begin="0.8s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" additive="sum" values="0 -40;0 6;0 0" keyTimes="0;0.7;1" dur="0.7s" begin="0.8s" fill="freeze"/>'
        f'<g>'
        f'<ellipse cx="{cx}" cy="{cy}" rx="66" ry="58" fill="url(#glow)" shape-rendering="auto">'
        f'<animate attributeName="opacity" values="0.25;0.8;0.25" dur="3.6s" repeatCount="indefinite"/></ellipse>'
        f'<rect x="{cx - 1}" y="-14" width="3" height="{GH * sz + 70}" fill="#475569" opacity="0.8"/>'
        f'{_render(base, 0, 0, sz)}'
        f'<g>{_render(tails, 0, 0, sz)}'
        f'<animateTransform attributeName="transform" type="rotate" values="-5 {29 * sz} {22 * sz};6 {29 * sz} {22 * sz};-5 {29 * sz} {22 * sz}" dur="1.7s" repeatCount="indefinite"/></g>'
        f'{glint}'
        f'<g>{_render(hat, 0, 0, sz)}'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" dur="2.4s" repeatCount="indefinite"/></g>'
        f'<animateTransform attributeName="transform" type="rotate" values="-3 {cx} 20;3 {cx} 20;-3 {cx} 20" dur="4s" repeatCount="indefinite"/>'
        f'</g></g>')

# ----------------------------------------------------------------- header
def build_header():
    h = 270
    defs = ('<clipPath id="card"><rect x="1" y="1" width="828" height="268" rx="6"/></clipPath>'
            '<radialGradient id="glow"><stop offset="0" stop-color="#fbbf24" stop-opacity="0.35"/>'
            '<stop offset="0.6" stop-color="#ef4444" stop-opacity="0.12"/><stop offset="1" stop-color="#ef4444" stop-opacity="0"/></radialGradient>')
    b = [f'<rect width="{W}" height="{h}" rx="6" fill="{CARD}"/>']
    b.append('<g clip-path="url(#card)">')
    import random
    rnd = random.Random(7)
    for i in range(46):
        b.append(star(rnd.randint(10, 820), rnd.randint(10, 190), rnd.choice(["#e2e8f0", GOLD, BLUE]),
                      round(rnd.uniform(1.6, 4), 1), round(rnd.uniform(0, 3), 1)))
    # hat
    b.append(bob(px(HAT, HAT_P, 44, 78, 9), 6, 2.6))
    # title
    x0 = 235
    for i, ch in enumerate("UTRINO"):
        lx = x0 + i * 48
        ins = (letter(ch, lx + 4, 64 + 4, 8, "#7f1d1d") + letter(ch, lx, 64, 8, GOLD))
        b.append(f'<g opacity="0">{ins}'
                 f'<animate attributeName="opacity" values="0;1" dur="0.01s" begin="{0.15 * i + 0.2}s" fill="freeze"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 -36;0 6;0 0" keyTimes="0;0.7;1" '
                 f'dur="0.5s" begin="{0.15 * i + 0.2}s" fill="freeze"/></g>')
    # typed lines
    l1 = f'<text x="{x0}" y="152" font-size="20" font-weight="700" fill="{TXT}">Utkarsh Bhaskar</text>'
    c1, t1, k1 = typed("t1", l1, 15, x0, 152, 20, begin=1.6)
    cq1, tq1, kq1 = ptyped("q1", "As long as I'm alive,", x0, 168, 2, "#ffffff", 3.0)
    cq2, tq2, kq2 = ptyped("q2", "I have infinite chances!", x0, 190, 2, "#ffffff", 4.2)
    cq3, tq3, kq3 = ptyped("q3", "- Monkey D. Luffy", x0, 209, 1, DIM, 6.0, per=0.05, keep_cursor=True, cur_color="#ffffff")
    defs += c1 + cq1 + cq2 + cq3
    b += [t1, tq1, tq2, tq3]
    b.append(f'<g><animate attributeName="opacity" values="1;0" dur="0.01s" begin="3s" fill="freeze"/>{k1}</g>')
    b += [kq1, kq2, kq3]
    # luffy jolly roger
    b.append(luffy_flag(685, 46))
    b.append(f'<text x="745" y="206" font-size="12" fill="{DIM}" text-anchor="middle">grand line · full stack</text>')
    for (sx, sy, col, d, dl) in [(205, 52, GOLD, 3, 0), (640, 60, "#e2e8f0", 3.4, 1), (180, 160, RED, 2.8, 0.7),
                                 (660, 170, GOLD, 3.6, 1.4), (30, 60, BLUE, 3, 2), (790, 40, GOLD, 3.2, 0.3)]:
        b.append(sparkle(sx, sy, col, d, dl))
    # sea
    b.append(wave(238, 7, 80, W, h, "#1e3a8a", 0.55, 7, -1))
    b.append(wave(246, 6, 60, W, h, "#2563eb", 0.45, 5, 1))
    b.append(f'<g><animateTransform attributeName="transform" type="translate" values="-80 0;900 0" dur="26s" repeatCount="indefinite"/>'
             + bob(px(SHIP, SHIP_P, 0, 216, 3), 3, 1.4) + '</g>')
    b.append(wave(256, 5, 44, W, h, "#3b82f6", 0.35, 3.5, -1))
    b.append("</g>")
    b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="6" fill="none" stroke="{LINE}"/>')
    b.append(brackets(8, 8, W - 16, h - 16, GOLD, 12))
    b.append(f'<text x="24" y="30" font-size="11" fill="{DIM}">one-piece / README.md</text>')
    b.append(f'<text x="{W - 24}" y="30" font-size="11" fill="{GOLD}" text-anchor="end">bounty: ∞ commits</text>')
    save("header-v3.svg", svg(W, h, "".join(b), defs))


# ----------------------------------------------------------------- blurb + headings
def build_blurb():
    lines = [("hey, i'm utkarsh. i go by utrino. cse student at jecrc, jaipur.", TXT),
             ("building blood.net, a real emergency-healthcare platform for india.", TXT),
             ("5 hackathons played so far, best finish: rank #7 with sentinalzero.", GOLD)]
    defs, body, y = "", [], 22
    for i, (t, col) in enumerate(lines):
        el = f'<text x="8" y="{y}" font-size="14" fill="{col}">{esc(t)}</text>'
        c, tt, k = typed(f"b{i}", el, len(t), 8, y, 14, begin=i * 2.2, per=0.03)
        defs += c
        body += [tt]
        y += 24
    save("blurb.svg", svg(W, 84, "".join(body), defs))


def heading(name, label):
    text = f'<text x="8" y="28" font-size="18" font-weight="700" fill="{TXT}"><tspan fill="{GOLD}">&gt;</tspan> {esc(label)}</text>'
    c, t, k = typed("h", text, len(label) + 2, 8, 28, 18, begin=0.2, per=0.07)
    body = (t + k + f'<rect x="0" y="42" width="{W}" height="1" fill="{LINE}"/>'
            f'<rect x="0" y="41" width="70" height="3" fill="{GOLD}" opacity="0.7">'
            f'<animate attributeName="x" values="0;{W - 70};0" dur="6s" repeatCount="indefinite"/></rect>')
    save(f"h-{name}.svg", svg(W, 48, body, c))


# ----------------------------------------------------------------- project cards
def card(name, title, l1, l2, tags, accent, icon, pal, scale, seed, badge=None):
    w, h = 410, 116
    gw = len(icon[0]) * scale
    gh = len(icon) * scale
    ix, iy = 20 + (84 - gw) // 2, (h - gh) // 2
    tx = 118
    ttl = f'<text x="{tx}" y="36" font-size="18" font-weight="700" fill="{accent}">{esc(title)}</text>'
    c, t, _ = typed("t", ttl, len(title), tx, 36, 18, begin=0.3 + seed * 0.2, per=0.07)
    defs = (c + f'<clipPath id="cc"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="4"/></clipPath>'
            f'<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="{accent}" stop-opacity="0"/>'
            f'<stop offset="0.5" stop-color="{accent}" stop-opacity="0.16"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></linearGradient>')
    b = [f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="4" fill="{CARD}" stroke="{LINE}"/>',
         f'<g clip-path="url(#cc)"><rect x="-140" y="0" width="140" height="{h}" fill="url(#sh)">'
         f'<animate attributeName="x" values="-140;{w}" dur="5s" begin="{seed * 0.9}s" repeatCount="indefinite"/></rect></g>',
         f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="4" fill="none" stroke="{accent}" opacity="0.25">'
         f'<animate attributeName="opacity" values="0.15;0.6;0.15" dur="3.5s" begin="{seed * 0.6}s" repeatCount="indefinite"/></rect>',
         brackets(5, 5, w - 10, h - 10, accent, 7),
         bob(px(icon, pal, ix, iy, scale), 4, 2.2 + seed * 0.2, seed * 0.3),
         t,
         f'<text x="{tx}" y="60" font-size="13" fill="{TXT}">{esc(l1)}</text>',
         f'<text x="{tx}" y="78" font-size="13" fill="{TXT}">{esc(l2)}</text>',
         f'<text x="{tx}" y="100" font-size="12" fill="{DIM}">{esc(tags)}</text>',
         sparkle(w - 34, 24, accent, 3.4, seed * 0.5, 2) if not badge else
         (f'<g><rect x="{w - 112}" y="12" width="98" height="22" fill="{GOLD}"/>'
          + px(TROPHY, {"Y": "#7c2d12"}, w - 106, 18, 1.5 if False else 2)
          + f'<text x="{w - 86}" y="28" font-size="12" font-weight="700" fill="#1c1917">{badge}</text>'
          + f'<rect x="{w - 112}" y="12" width="14" height="22" fill="#fff" opacity="0">'
          + f'<animate attributeName="x" values="{w - 112};{w - 30}" dur="2.4s" repeatCount="indefinite"/>'
          + f'<animate attributeName="opacity" values="0;0.55;0" dur="2.4s" repeatCount="indefinite"/></rect></g>')]
    save(f"card-{name}.svg", svg(w, h, "".join(b), defs))


# ----------------------------------------------------------------- quest log
def build_quests():
    rows = [("blood.net launch · rajasthan", "sailing", RED), ("grow sentinalzero past the hackathon", "next", BLUE),
            ("dsa + problem solving", "training", GREEN), ("system design", "on the side", PURP),
            ("open-source contributions", "ongoing", GOLD)]
    rh, top = 34, 12
    h = top * 2 + rh * len(rows)
    ys = [top + i * rh for i in range(len(rows))]
    n = len(rows)
    hv = ";".join(str(y) for y in ys)
    b = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="4" fill="{CARD}" stroke="{LINE}"/>',
         f'<rect x="6" y="{ys[0]}" width="{W - 12}" height="{rh - 4}" fill="{GOLD}" opacity="0.1">'
         f'<animate attributeName="y" values="{hv}" dur="{n * 1.8}s" calcMode="discrete" repeatCount="indefinite"/></rect>',
         f'<text x="16" y="{ys[0] + 21}" font-size="16" font-weight="700" fill="{GOLD}">&gt;'
         f'<animate attributeName="y" values="{";".join(str(y + 21) for y in ys)}" dur="{n * 1.8}s" calcMode="discrete" repeatCount="indefinite"/></text>']
    for (t, st, col), y in zip(rows, ys):
        b.append(f'<text x="44" y="{y + 21}" font-size="15" fill="{TXT}"><tspan fill="{col}" font-weight="700">!</tspan> {esc(t)}</text>')
        b.append(f'<text x="{W - 20}" y="{y + 21}" font-size="14" text-anchor="end" fill="{col}">{st}</text>')
    save("quests.svg", svg(W, h, "".join(b)))


# ----------------------------------------------------------------- hackathon log
def build_hacks():
    rows = [("sih #1 · physics revision game", "participated", DIM, BLUE),
            ("sih #2 · parchi", "participated", DIM, "#fb7185"),
            ("24h offline · vision (team build)", "participated", DIM, PURP),
            ("uidai data hackathon · online", "participated", DIM, "#2dd4bf"),
            ("24h offline · sentinalzero", "RANK #7", GOLD, GOLD)]
    rh, top = 34, 12
    h = top * 2 + rh * len(rows) + 22
    b = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="4" fill="{CARD}" stroke="{LINE}"/>']
    for i, (t, st, sc, ic) in enumerate(rows):
        y = top + i * rh
        last = i == len(rows) - 1
        if last:
            b.append(f'<rect x="6" y="{y}" width="{W - 12}" height="{rh - 4}" fill="{GOLD}" opacity="0.1">'
                     f'<animate attributeName="opacity" values="0.06;0.2;0.06" dur="2.4s" repeatCount="indefinite"/></rect>')
            b.append(px(TROPHY, {"Y": GOLD}, W - 150, y + 6, 2))
        b.append(f'<text x="18" y="{y + 21}" font-size="15" fill="{ic}" font-weight="700">{i + 1}</text>')
        b.append(f'<text x="44" y="{y + 21}" font-size="15" fill="{TXT}">{esc(t)}</text>')
        b.append(f'<text x="{W - 20}" y="{y + 21}" font-size="14" text-anchor="end" fill="{sc}" font-weight="{700 if last else 400}">{st}</text>')
    b.append(f'<text x="18" y="{h - 12}" font-size="12" fill="{DIM}">5 hackathons played · best finish: rank #7</text>')
    b.append(blink(W - 30, h - 24, 10, 14, GOLD))
    save("hacks.svg", svg(W, h, "".join(b)))


# ----------------------------------------------------------------- inventory
def build_inventory():
    groups = [("languages", ["c", "c++", "python", "javascript"], GREEN),
              ("frontend", ["react", "tailwind", "html", "css", "vite"], BLUE),
              ("backend", ["node.js", "express", "mysql"], PURP),
              ("tools", ["git", "github", "postman", "vs code"], ORNG),
              ("target", ["dsa", "system design", "multi-agent ai"], GOLD)]
    b, top, rowh, idx = [], 16, 44, 0
    h = top * 2 + rowh * len(groups) + 6
    b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="4" fill="{CARD}" stroke="{LINE}"/>')
    for gi, (lab, items, col) in enumerate(groups):
        y = top + gi * rowh
        b.append(f'<text x="18" y="{y + 22}" font-size="13" fill="{col}">{lab}</text>')
        x = 140
        for it in items:
            w = round(len(it) * 8.4 + 24)
            b.append(f'<rect x="{x}" y="{y + 2}" width="{w}" height="30" fill="none" stroke="{col}" stroke-opacity="0.45"/>'
                     f'<rect x="{x}" y="{y + 2}" width="{w}" height="30" fill="{col}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;0.2;0" dur="6s" begin="{idx * 0.35}s" repeatCount="indefinite"/></rect>'
                     f'<text x="{x + w / 2}" y="{y + 22}" font-size="14" text-anchor="middle" fill="{TXT}">{esc(it)}</text>')
            x += w + 12
            idx += 1
    b.append(f'<text x="18" y="{top + len(groups) * rowh + 8}" font-size="12" fill="{DIM}">rig  windows 11 + vs code + too much chai</text>')
    b.append(blink(W - 30, top + len(groups) * rowh - 4, 10, 16, GOLD))
    save("inventory.svg", svg(W, h + 6, "".join(b)))


# ----------------------------------------------------------------- contributions
def build_contribs():
    levels, total_days = {}, 0
    try:
        page = urllib.request.urlopen(f"https://github.com/users/{USER}/contributions", timeout=20).read().decode()
        for tag in re.findall(r"<td[^>]*>", page):
            d = re.search(r'data-date="([^"]+)"', tag)
            l = re.search(r'data-level="(\d)"', tag)
            if d and l:
                levels[d.group(1)] = int(l.group(1))
    except Exception as e:  # offline: draw an empty sea
        print("contribution fetch failed:", e)
    dates = sorted(levels)
    pal = ["#121a29", "#5b1a1a", "#9b2226", "#dc2626", GOLD]
    cell, gap, ox, oy = 12, 3, 16, 38
    b, defs = [], ""
    cols = 53
    h = oy + 7 * (cell + gap) + 30
    b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="4" fill="{CARD}" stroke="{LINE}"/>')
    if dates:
        first = datetime.date.fromisoformat(dates[0])
        start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)
        active = 0
        for ds in dates:
            d = datetime.date.fromisoformat(ds)
            col = (d - start).days // 7
            row = (d.weekday() + 1) % 7
            lv = levels[ds]
            x, y = ox + col * (cell + gap), oy + row * (cell + gap)
            if lv:
                active += 1
                b.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{pal[lv]}">'
                         f'<animate attributeName="opacity" values="0.55;1;0.55" dur="{2.5 + (col % 5) * 0.4}s" begin="{(col % 9) * 0.25}s" repeatCount="indefinite"/></rect>')
            else:
                b.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{pal[0]}"/>')
        b.append(f'<text x="16" y="24" font-size="13" fill="{TXT}">{active} active days in the last year</text>')
    else:
        b.append(f'<text x="16" y="24" font-size="13" fill="{TXT}">the sea is calm... no data fetched</text>')
    # sweeping log-pose scanner
    b.append(f'<rect x="{ox}" y="{oy - 4}" width="6" height="{7 * (cell + gap) + 4}" fill="{GOLD}" opacity="0.25">'
             f'<animate attributeName="x" values="{ox};{ox + cols * (cell + gap)}" dur="9s" repeatCount="indefinite"/></rect>')
    ly = h - 14
    b.append(f'<text x="{W - 190}" y="{ly}" font-size="11" fill="{DIM}" text-anchor="end">calm</text>')
    for i, c in enumerate(pal):
        b.append(f'<rect x="{W - 180 + i * 17}" y="{ly - 10}" width="12" height="12" fill="{c}"/>')
    b.append(f'<text x="{W - 88}" y="{ly}" font-size="11" fill="{DIM}">storm</text>')
    save("contributions.svg", svg(W, h, "".join(b), defs))


# ----------------------------------------------------------------- buttons
def button(name, label, accent, w):
    h = 38
    body = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="3" fill="{CARD}" stroke="{accent}" stroke-opacity="0.5">'
            f'<animate attributeName="stroke-opacity" values="0.3;0.9;0.3" dur="2.6s" repeatCount="indefinite"/></rect>'
            f'<text x="14" y="24" font-size="15" font-weight="700" fill="{accent}">&gt;'
            f'<animate attributeName="opacity" values="1;1;0.2;1" keyTimes="0;0.5;0.75;1" dur="1.4s" repeatCount="indefinite"/></text>'
            f'<text x="34" y="24" font-size="15" fill="{TXT}">{esc(label)}</text>')
    save(f"btn-{name}.svg", svg(w, h, body))


# ----------------------------------------------------------------- footer sea
def build_sea():
    h = 170
    defs = f'<clipPath id="s"><rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="6"/></clipPath>'
    import random
    rnd = random.Random(11)
    b = [f'<rect width="{W}" height="{h}" rx="6" fill="#070b14"/>', '<g clip-path="url(#s)">']
    for i in range(40):
        b.append(star(rnd.randint(6, 820), rnd.randint(6, 100), rnd.choice(["#e2e8f0", GOLD]), round(rnd.uniform(1.5, 4), 1), round(rnd.uniform(0, 3), 1)))
    b.append('<circle cx="720" cy="46" r="20" fill="#fde68a" shape-rendering="auto"/><circle cx="728" cy="40" r="18" fill="#070b14" shape-rendering="auto"/>')
    t = f'<text x="{W / 2}" y="44" font-size="17" font-weight="700" fill="{GOLD}" text-anchor="middle">~ the grand line awaits ~</text>'
    b.append(t)
    b.append(f'<text x="{W / 2}" y="68" font-size="12" fill="{DIM}" text-anchor="middle">"i don\'t want to conquer anything. i just think the guy with the most freedom is the pirate king!"</text>')
    b.append(f'<g><animateTransform attributeName="transform" type="translate" values="-60 0;880 0" dur="22s" repeatCount="indefinite"/>'
             + bob(px(SHIP, SHIP_P, 0, 82, 4), 4, 1.6) + "</g>")
    b.append(wave(128, 8, 90, W, h, "#1e3a8a", 0.75, 8, -1))
    b.append(wave(140, 7, 66, W, h, "#2563eb", 0.55, 6, 1))
    b.append(wave(152, 6, 50, W, h, "#3b82f6", 0.45, 4, -1))
    b.append("</g>")
    b.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="6" fill="none" stroke="{LINE}"/>')
    save("sea.svg", svg(W, h, "".join(b), defs))


if __name__ == "__main__":
    build_header()
    build_blurb()
    for n, l in [("projects", "projects"), ("hacks", "hackathon log"), ("quests", "quest log"), ("inventory", "inventory"),
                 ("contribs", "contributions"), ("findme", "find me")]:
        heading(n, l)
    card("bloodnet", "Blood.net", "emergency healthcare network:", "donors, hospitals, blood banks", "react, tailwind, node", RED, DROP, DROP_P, 6, 0)
    card("sentinalzero", "SentinalZero", "multi-agent early warning for", "fintech + crypto vulnerabilities", "agents, web data, hackathon", BLUE, EYE, EYE_P, 5, 1, badge="RANK #7")
    card("physics", "Physics Game", "boring stem revision turned", "into an actual game", "js, css, sih prototype", GREEN, PAD, PAD_P, 5, 2)
    card("snake", "Snake in C++", "classic snake game built to", "finally understand vectors", "c++, oop", PURP, SNAKE, SNAKE_P, 5, 3)
    card("vision", "Vision", "ai agents take an app idea from", "discovery to deployment (team)", "ts, ai agents, 24h hackathon", "#c084fc", BOT, BOT_P, 5, 4)
    card("parchi", "Parchi", "voice-first clinical intake and", "triage for busy OPDs (sih)", "js, node, healthcare", "#fb7185", CROSS, CROSS_P, 5, 5)
    build_hacks()
    build_quests()
    build_inventory()
    build_contribs()
    button("linkedin", "linkedin", BLUE, 150)
    button("github", "github", TXT, 130)
    button("email", "email", RED, 120)
    build_sea()
