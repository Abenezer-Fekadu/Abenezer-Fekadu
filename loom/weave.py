#!/usr/bin/env python3
"""Weaves the pictures of the profile README, stitch by stitch.

    python3 loom/weave.py        # writes assets/*.svg

Everything is drawn on a grid of stitches, like tibeb, the woven border of
Ethiopian cotton. To add a project, write a motif: a function that puts
(x, y) -> (colour, phase) into a dict. Stitches light up phase after phase.
"""
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

GREEN, RED, GOLD, INDIGO = "#0b6e4f", "#c8202f", "#f6b91a", "#1d2a6b"
TEAL, INK, COTTON, PLUM, SKY, ORANGE = "#0d7480", "#15161d", "#f7f5ef", "#6a1f5c", "#7cc4ea", "#ee6c2b"

# ---------------------------------------------------------------- letters

SMALL = {
    "A": "..#..|.#.#.|#...#|#...#|#####|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.", "E": "#####|#....|#....|####.|#....|#....|#####",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#", "I": "#|#|#|#|#|#|#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|##..#|##..#|#.#.#|#..##|#..##|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#", "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..", "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#", "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####", " ": "..|..|..|..|..|..|..",
}

# "Dimts" (voice) and "selam" (hello) in Ge'ez script
DIMTS = """...............................##...|....####......############....###...|...######....##############...###...
..###..#####.##..###.##..##..######.|..##...########..###.##..##.#######.|..#######.#####..###.##.###.##...###
..######....###..###.#####.###....##|..###........#######.####..#########|..###.........#####........#########
...##...........###........###....##|.########.......##.........###...###|##########......##..........##...###
##########.....###..........#######.|##.......#.....##............#####.."""
SELAM = """...##............................|...##........##.....############.|...##........###...##############
.######......###...##..##.###..##|.#######....####..###..##.###..##|###..###...######.###..##.###.###
##....##...##.###..##..##.######.|##....##..###..##..######..####..|##....##..##...##...#####........
##....##..##...###....###........|##....##..##....##....##.........|##....##........##...###.........
##....##........###..##..........|##....##.........##..##.........."""


def bitmap(text):
    return [(x, y) for y, row in enumerate(text.replace("\n", "|").split("|")) for x, c in enumerate(row) if c == "#"]


def word(text):
    """Cells of a word in the small alphabet, and its width."""
    cells, x = [], 0
    for ch in text:
        glyph = SMALL[ch]
        cells += [(x + i, j) for i, j in bitmap(glyph)]
        x += len(glyph.split("|")[0]) + 1
    return cells, x - 1


def poly(points, w, h):
    """Cells of a w x h box whose centre is inside a polygon."""
    out = []
    for y in range(h):
        for x in range(w):
            px, py, inside = x + .5, y + .5, False
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax:
                    inside = not inside
            if inside:
                out.append((x, y))
    return out


# ---------------------------------------------------------------- cloth

def tibeb(x, y, h, colours):
    """The border: stepped diamonds in a row, each with a heart."""
    period, mid = h * 2 - 2, (h - 1) // 2
    d = abs((x % period) - (h - 1)) + abs(y - mid) * 2
    if y in (0, h - 1):
        return colours[0]
    n = (x // period) % (len(colours) - 1)
    if d <= 1:
        return colours[0]
    if d <= h - 1:
        return colours[1 + n]
    if h < d <= h + 2:
        return colours[1 + (n + 1) % (len(colours) - 1)]
    return None


def stitches(cells, size, attr=""):
    """One path for many stitches. Neighbours in a row keep a thread of ground between them."""
    s = size - 1.4
    d = "".join(f"M{x * size + .7:g} {y * size + .7:g}h{s:g}v{s:g}h-{s:g}z" for x, y in sorted(cells, key=lambda c: (c[1], c[0])))
    return f"<path {attr}d=\"{d}\"/>"


def layers(art, size, phases, prefix="p"):
    groups = {}
    for cell, (colour, phase) in art.items():
        groups.setdefault((colour, None if phase is None else phase % phases), []).append(cell)
    out = []
    for (colour, phase), cells in sorted(groups.items(), key=lambda g: (g[0][0], -1 if g[0][1] is None else g[0][1])):
        cls = "" if phase is None else f'class="{prefix} {prefix}{phase}" '
        out.append(stitches(cells, size, f'{cls}fill="{colour}" '))
    return "\n".join(out)


# ---------------------------------------------------------------- patches

W, H, S = 80, 50, 10


def patch(name, title, line, ground, ink, border, art, phases, seconds, low=.28, label=None, unofficial=False):
    art = dict(art)
    cells, width = word(label or title.upper())
    for x, y in cells:
        art[(x + 5, y + 31)] = (ink, None)
    for x in range(W):
        for y in range(5):
            c = tibeb(x + 4, y, 5, border)
            if c:
                art[(x, y)] = (c, None)
    font = "font-family=\"-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif\""
    badge = f'<rect x="590" y="322" width="160" height="42" rx="21" fill="none" stroke="{ink}" stroke-width="2.5"/><text x="670" y="351" text-anchor="middle" fill="{ink}" {font} font-size="25" font-weight="600">Unofficial</text>' if unofficial else ""
    delays = "".join(f".p{i}{{animation-delay:{(i / phases - 1) * seconds:.2f}s}}" for i in range(phases))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" role="img" aria-label="{title}: {line}">
<style>
.p{{animation:p {seconds}s ease-in-out infinite}}{delays}
@keyframes p{{0%,55%,100%{{opacity:{low}}}20%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.p{{animation:none}}}}
</style>
<defs><clipPath id="c"><rect width="800" height="500" rx="14"/></clipPath>
<pattern id="t" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M0 0h10M0 5h10" stroke="#000" stroke-opacity=".09"/><path d="M0 0v10" stroke="#fff" stroke-opacity=".05"/></pattern></defs>
<g clip-path="url(#c)"><rect width="800" height="500" fill="{ground}"/><rect width="800" height="500" fill="url(#t)"/>
{layers(art, S, phases)}
<text x="50" y="442" fill="{ink}" {font} font-size="31" font-weight="500">{line}</text>{badge}</g>
</svg>
"""
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")


def lemad():
    """One river of money that parts into three."""
    a = {}
    for x in range(W):
        t = min(1, max(0, (x - 24) / 34))
        t = t * t * (3 - 2 * t)
        for k, (top, end, thick, colour) in enumerate([(12, 8, 6, GOLD), (18, 18, 4, COTTON), (22, 26, 3, ORANGE)]):
            y0 = round(top + (end - top) * t)
            for y in range(y0, y0 + thick):
                a[(x, y)] = (colour, x // 2 + (y % 2))
    return a


def dimts():
    """A voice, and the word it becomes."""
    a = {}
    for i in range(14):
        x = 5 + i * 2
        h = round(2 + 8 * abs(math.sin(i * .9)) * math.sin((i + 1) / 15 * math.pi) + (i % 3))
        for y in range(18 - h, 18 + h + 1):
            a[(x, y)] = (GOLD if abs(y - 18) < h * .6 else COTTON, i + abs(y - 18) // 3)
    for x, y in bitmap(DIMTS):
        a[(x + 39, y + 11)] = (COTTON, None)
    return a


def hop():
    """A small parcel hops from the laptop to the phone."""
    a = {}
    for x in range(6, 28):
        for y in range(14, 28):
            edge = x in (6, 7, 26, 27) or y in (14, 15, 26, 27)
            a[(x, y)] = (INK if edge else COTTON, None)
    for x in range(3, 31):
        a[(x, 28)] = (INK, None)
    for x in range(61, 73):
        for y in range(9, 29):
            edge = x in (61, 72) or y in (9, 10, 27, 28)
            a[(x, y)] = (INK if edge else COTTON, None)
    for i in range(9):
        t = i / 8
        cx, cy = round(31 + 26 * t), round(20 - 2 * t - 36 * t * (1 - t))
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                a[(cx + dx, cy + dy)] = (RED, i)
    return a


def hoshi():
    """Hoshi is Japanese for star."""
    a = {}
    cx, cy = 40, 18
    for x in range(W):
        for y in range(6, 30):
            dx, dy = abs(x - cx), abs(y - cy)
            if dx + dy <= 11 and (dx <= 1 or dy <= 1 or dx + dy <= 6 or abs(dx - dy) <= 0):
                r = dx + dy
                a[(x, y)] = (COTTON if r <= 2 else GOLD if r <= 7 else ORANGE, 12 - r)
    rnd = random.Random(11)
    for _ in range(34):
        x, y = rnd.randrange(3, 77), rnd.randrange(7, 29)
        if abs(x - cx) + abs(y - cy) > 16:
            a[(x, y)] = (rnd.choice([COTTON, SKY, GOLD]), rnd.randrange(12))
    return a


def lumen():
    """A play button that throws light."""
    a = {}
    for x in range(28, 77):
        for y in range(6, 30):
            dx, dy = x - 25, y - 18
            if abs(dy) <= dx * .42 and (round(math.atan2(dy, dx) * 16) % 2 == 0):
                a[(x, y)] = (GOLD if dx < 20 else ORANGE if dx < 36 else RED, -(dx // 3) % 12)
    for (x, y) in poly([(6, 7), (28, 18.5), (6, 30)], 30, 31):
        a[(x, y)] = (COTTON, None)
    # the lit stitches travel away from the button
    return {c: (col, None if p is None else 12 - p) for c, (col, p) in a.items()}


def tessera():
    """A card laid from small tiles, answering the phone."""
    a = {}
    tiles = [GOLD, RED, COTTON, ORANGE, INDIGO, SKY]
    rnd = random.Random(4)
    half = [[rnd.choice(tiles) for _ in range(6)] for _ in range(4)]
    for x in range(6, 42):
        for y in range(8, 29):
            u, v = (x - 6) // 3, (y - 8) // 3
            if (x, y) in ((6, 8), (41, 8), (6, 28), (41, 28)):
                continue
            a[(x, y)] = (half[min(v, 6 - v)][min(u, 11 - u)], None)
    for x in range(46, 77):
        for y in range(6, 30):
            dx, dy = x - 41, y - 18
            r = math.hypot(dx, dy)
            if abs(dy) <= dx * .85 and 8 < r < 34 and int(r) % 6 < 2:
                a[(x, y)] = (COTTON, int(r) // 6 * 2)
    return a


def apex():
    """A peak, built from the ground up."""
    a = {}
    for y in range(7, 30):
        w = y - 7
        for x in range(40 - w, 40 + w + 1):
            band = (y - 7 + abs(x - 40)) % 8
            a[(x, y)] = (RED if band == 0 else INK, 29 - y)
    for cx, top in ((13, 19), (67, 16)):
        for y in range(top, 30):
            for x in range(cx - (y - top), cx + (y - top) + 1):
                a.setdefault((x, y), (GREEN if cx == 13 else INDIGO, None))
    return {c: v for c, v in a.items() if 0 <= c[0] < W}


def selam():
    a = {(x + 24, y + 11): (COTTON, None) for x, y in bitmap(SELAM)}
    for cx in (12, 68):
        for x in range(cx - 8, cx + 9):
            for y in range(10, 27):
                d = abs(x - cx) + abs(y - 18)
                if d <= 8:
                    a[(x, y)] = ([COTTON, GOLD, GOLD, RED, RED, GOLD, ORANGE, ORANGE, GOLD][d], 8 - d)
    return a


# ---------------------------------------------------------------- the big cloth

BIG = {
    "A": [(0, 17), (0, 7), (6.5, 0), (7.5, 0), (14, 7), (14, 17), (10, 17), (10, 13), (4, 13), (4, 17)],
    "B": [(0, 0), (10, 0), (14, 4), (14, 6), (11.5, 8.5), (14, 11), (14, 13), (10, 17), (0, 17)],
    "E": [(0, 0), (13, 0), (13, 4), (4, 4), (4, 7), (11, 7), (11, 10), (4, 10), (4, 13), (13, 13), (13, 17), (0, 17)],
    "N": [(0, 0), (4, 0), (10, 9), (10, 0), (14, 0), (14, 17), (10, 17), (4, 8), (4, 17), (0, 17)],
    "Z": [(0, 0), (14, 0), (14, 4), (5.5, 13), (14, 13), (14, 17), (0, 17), (0, 13), (8.5, 4), (0, 4)],
    "R": [(0, 0), (10, 0), (14, 4), (14, 7), (11, 10), (14, 14), (14, 17), (10, 17), (10, 15), (6, 11), (4, 11), (4, 17), (0, 17)],
}
HOLES = {"A": [(4, 8, 10, 10)], "B": [(4, 4, 10, 7), (4, 10, 10, 13)], "R": [(4, 4, 10, 7)]}


def header(theme, ground, ink, thread, colours, fringe):
    w, h, s = 150, 41, 8
    art = {}
    for x in range(w):
        for y in range(9):
            c = tibeb(x + 13, y, 9, colours)
            if c:
                art[(x, y)] = art[(x, h - 1 - y)] = (c, None)
    x0 = 10
    for i, ch in enumerate("ABENEZER"):
        for x, y in poly(BIG[ch], 14, 17):
            if any(ax <= x < bx and ay <= y < by for ax, ay, bx, by in HOLES.get(ch, [])):
                continue
            # a coloured thread runs through all the letters, slantwise
            lit = (x0 + x + y) % 16 == 0
            art[(x0 + x, y + 12)] = (colours[1 + (x0 + x + y) // 16 % (len(colours) - 1)] if lit else ink, (x0 + x + y) // 16 if lit else None)
        x0 += 13 + 3 if ch == "E" else 14 + 3
    wpx, hpx = w * s, h * s
    passes = h // 2 + 1
    warp = "".join(f"M{x} 0V{hpx}" for x in range(4, wpx, 8))
    tassels = "".join(f"M{x} {hpx}v{18 + (x // 8 * 7) % 9}" for x in range(4, wpx, 8))
    delays = "".join(f".p{i}{{animation-delay:{5.5 + i * .35:.2f}s}}" for i in range(12))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wpx} {hpx + 30}" role="img" aria-label="Abenezer, woven into cloth">
<style>
.w{{animation:w 5s steps({passes}) both}}
@keyframes w{{from{{transform:translateY(-{hpx + 8}px)}}to{{transform:none}}}}
.d{{animation:d 5s steps({passes}) both,o 5.2s both}}
@keyframes d{{from{{transform:translateY(0)}}to{{transform:translateY({hpx}px)}}}}
@keyframes o{{0%,94%{{opacity:1}}100%{{opacity:0}}}}
.s{{animation:s {5 / passes:.4f}s ease-in-out {passes} alternate both}}
@keyframes s{{from{{transform:translateX(-90px)}}to{{transform:translateX({wpx}px)}}}}
.p{{animation:p 6s ease-in-out infinite}}{delays}
@keyframes p{{0%,30%,100%{{fill:{ink}}}12%{{fill:{colours[1]}}}}}
@media (prefers-reduced-motion:reduce){{.w,.d,.s,.p{{animation:none}}}}
</style>
<defs><clipPath id="c"><rect class="w" width="{wpx}" height="{hpx}"/></clipPath></defs>
<path d="{warp}{tassels}" stroke="{fringe}" stroke-width="1.6" stroke-linecap="round" fill="none"/>
<g clip-path="url(#c)"><rect width="{wpx}" height="{hpx}" fill="{ground}"/>
<path d="{''.join(f'M0 {y}H{wpx}' for y in range(4, hpx, 8))}" stroke="{thread}" stroke-width="1"/>
{layers(art, s, 12)}</g>
<g class="d" opacity="0"><g class="s"><path d="M0 0L18-9H72L90 0L72 9H18Z" fill="#9a5b2c"/><path d="M24-4H66V4H24Z" fill="{colours[1]}"/></g></g>
</svg>
"""
    (OUT / f"cloth-{theme}.svg").write_text(svg, encoding="utf-8")


def main():
    OUT.mkdir(exist_ok=True)
    header("light", "#fdfdfb", INK, "#ecebe6", [INK, GREEN, GOLD, RED, INDIGO], "#cfccc2")
    header("dark", "#171a26", COTTON, "#222637", [COTTON, "#1fa577", GOLD, "#e8414e", "#6d82ea"], "#3d4358")
    patch("lemad", "Lemad", "Your bank's messages, as one clear picture", GREEN, COTTON, [COTTON, GOLD, RED], lemad(), 12, 2.4, .5)
    patch("dimts", "Dimts", "Amharic and English speech to text, offline", RED, COTTON, [COTTON, GOLD, INK], dimts(), 9, 1.8, .3)
    patch("hop", "Hop", "Send anything between your devices", GOLD, INK, [INK, RED, GREEN], hop(), 9, 2.2, .12)
    patch("hoshi", "Hoshi", "Anime and manga, with AniList and MAL", INDIGO, COTTON, [COTTON, GOLD, ORANGE], hoshi(), 12, 3.6, .35, unofficial=True)
    patch("lumen", "Lumen", "A video player to use, or to build in", INK, COTTON, [COTTON, GOLD, RED], lumen(), 12, 2.4, .25)
    patch("tessera", "Tessera", "Gives your old cards a new job", TEAL, COTTON, [COTTON, GOLD, ORANGE], tessera(), 12, 2.6, .15)
    patch("apex", "Apex", "Your Vercel deployments, on your phone", COTTON, INK, [INK, RED, GREEN], apex(), 23, 4, .82, unofficial=True)
    patch("selam", "Selam", "It means hello. Say it back on LinkedIn", PLUM, COTTON, [COTTON, GOLD, RED], selam(), 9, 3, .45, label="SAY HI")


if __name__ == "__main__":
    main()
