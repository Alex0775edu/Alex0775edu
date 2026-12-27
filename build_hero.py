#!/usr/bin/env python3
"""Draw the pixel hero for the GitHub profile README.

hero.svg        landscape banner (wide screens)
hero-mobile.svg portrait banner (phones)

The portrait is a dithered pixel reduction of Aditya's own GitHub avatar: the
photo is cropped to head and shoulders, reduced to a grid of small cells, and
each cell picks one step of a crimson ramp through an ordered (Bayer) dither so
the face keeps its detail at a small cell size. The name is drawn from a
hand-coded 5x7 bitmap font so it stays blocky at any size.

Run: python3 build_hero.py
"""

from PIL import Image

AVATAR = "avatar.png"
CROP = (126, 44, 356, 330)          # head and shoulders inside the avatar ring
BG = "#050506"
RAMP = ["#050506", "#2a0808", "#6d1210", "#b8211b", "#ff3b30", "#ff8f80"]
ACCENT = "#ff3b30"
RULE_DIM = "#3a0a0a"
DIM = "#8a8a92"
MID = "#c9c9d1"

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def portrait(cols=58, rows=72):
    """Return (col, row, level) for every cell of the dithered portrait.

    The studio backdrop is lime-green and the ring behind him is dark green, so
    green-dominant cells are dropped to the darkest step and the figure keeps a
    clean edge. The white shirt is held down so it cannot out-shine the face.
    """
    im = Image.open(AVATAR).convert("RGB").crop(CROP).resize((cols, rows), Image.LANCZOS)
    px = im.load()
    top = len(RAMP) - 1
    cells = []
    for r in range(rows):
        for c in range(cols):
            cr, cg, cb = px[c, r]
            lum = (0.299 * cr + 0.587 * cg + 0.114 * cb) / 255.0
            sat = max(cr, cg, cb) - min(cr, cg, cb)
            if cg > 1.12 * max(cr, cb) and cg > 90:
                level = 0                      # lime backdrop
            elif lum > 0.86 and sat < 26:
                level = 1                      # white shirt
            elif lum < 0.13:
                level = 0                      # deepest shadow: no stray dots
            else:
                v = min(1.0, max(0.0, (lum - 0.06) / 0.80))
                f = v * top
                base = int(f)
                frac = f - base
                th = (BAYER[r % 4][c % 4] + 0.5) / 16.0
                level = min(top, base + (1 if frac > th else 0))
            cells.append((c, r, level))
    return cells, cols, rows


def rects(cells, px_size, x0, y0):
    """Run-length merge each row of cells into as few rects as possible."""
    out = []
    by_row = {}
    for c, r, lvl in cells:
        by_row.setdefault(r, []).append((c, lvl))
    for r in sorted(by_row):
        row = sorted(by_row[r])
        start = cur = None
        run = 0
        for c, lvl in row:
            if start is None:
                start, cur, run = c, lvl, 1
            elif lvl == cur and c == start + run:
                run += 1
            else:
                out.append((start, r, run, cur))
                start, cur, run = c, lvl, 1
        if start is not None:
            out.append((start, r, run, cur))
    return [
        '<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
        % (x0 + c * px_size, y0 + r * px_size, run * px_size, px_size, RAMP[lvl])
        for c, r, run, lvl in out
    ]


def bitmap_text(text, scale, x0, y0, fill):
    """Draw text with the 5x7 bitmap font, one rect per lit run."""
    out = []
    x = x0
    for ch in text:
        glyph = FONT[ch]
        for r, row in enumerate(glyph):
            c = 0
            while c < len(row):
                if row[c] == "1":
                    run = 1
                    while c + run < len(row) and row[c + run] == "1":
                        run += 1
                    out.append(
                        '<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>'
                        % (x + c * scale, y0 + r * scale, run * scale, scale, fill)
                    )
                    c += run
                else:
                    c += 1
        x += (len(glyph[0]) + 2) * scale
    return out, x - x0 - 2 * scale


def mono(text, x, y, size, fill, ls):
    return (
        '<text x="%d" y="%d" font-family="ui-monospace, SFMono-Regular, Menlo, '
        'Consolas, monospace" font-size="%d" letter-spacing="%s" fill="%s">%s</text>'
        % (x, y, size, ls, fill, text)
    )


def build(width, height, portrait_px, portrait_xy, name_parts,
          rule, lines, out_path):
    cells, _, _ = portrait()
    alt = ("Aditya Kumar: pixel portrait and name banner. CSE diploma 2027, "
           "full-stack developer, Mahamaya Polytechnic / BTEUP.")
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" role="img" aria-label="%s">'
        % (width, height, width, height, alt),
        '<rect width="%d" height="%d" fill="%s"/>' % (width, height, BG),
    ]
    parts += rects(cells, portrait_px, *portrait_xy)
    name_w = 0
    for text, scale, x, y, fill in name_parts:
        letters, w = bitmap_text(text, scale, x, y, fill)
        parts += letters
        name_w = max(name_w, x + w)
    rx1, ry, rx2 = rule
    parts.append('<rect x="%d" y="%d" width="%d" height="2" fill="%s"/>' % (rx1, ry, rx2 - rx1, RULE_DIM))
    parts.append('<rect x="%d" y="%d" width="%d" height="2" fill="%s"/>' % (rx1, ry, min(140, rx2 - rx1), ACCENT))
    for text, y, size, fill, ls in lines:
        parts.append(mono(text, rx1, y, size, fill, ls))
    parts.append("</svg>")
    open(out_path, "w").write("\n".join(parts))
    return name_w


desktop_w = build(
    width=1200, height=340,
    portrait_px=4, portrait_xy=(52, 52),
    name_parts=[("ADITYA", 11, 352, 70, ACCENT), ("KUMAR", 6, 852, 105, RAMP[3])],
    rule=(352, 196, 1148),
    lines=[
        ("CSE DIPLOMA 2027  ·  FULL-STACK DEVELOPER", 244, 21, MID, "2.0"),
        ("MAHAMAYA POLYTECHNIC  ·  BTEUP  ·  SKILLSUM INNOVATIONS", 282, 14, DIM, "1.6"),
    ],
    out_path="hero.svg",
)

mobile_w = build(
    width=600, height=600,
    portrait_px=5, portrait_xy=(155, 22),
    name_parts=[("ADITYA", 8, 47, 412, ACCENT), ("KUMAR", 4, 397, 440, RAMP[3])],
    rule=(60, 496, 540),
    lines=[
        ("CSE DIPLOMA 2027", 536, 21, MID, "2.2"),
        ("FULL-STACK DEVELOPER", 566, 21, MID, "2.2"),
    ],
    out_path="hero-mobile.svg",
)

print("desktop name width", desktop_w, "mobile name width", mobile_w)
