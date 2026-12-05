"""Seam test for the drag-to-shape pieces (table, desk, planter), the divider and the
bench: assemble shapes from the variant sprites, as the C# picks them, and measure
how far the two sides of every seam disagree (mean abs luminance + alpha diff).

    python3.13 Source/Art3D/seamcheck_shapes.py
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art"))
import compose                                  # noqa: E402
from PIL import Image                           # noqa: E402

R = "Textures/Things/Building/Furniture/Slopkea/"
SHAPES = {
    "row": {(x, 0) for x in range(3)},
    "col": {(0, z) for z in range(3)},
    "L": {(x, 2) for x in range(3)} | {(0, z) for z in range(3)},
    "J": {(x, 0) for x in range(3)} | {(2, z) for z in range(3)},
    "T": {(x, 2) for x in range(3)} | {(1, z) for z in range(3)},
    "U": {(x, 2) for x in range(3)} | {(0, 1), (2, 1), (0, 0), (2, 0)},
    "sq": {(x, z) for x in range(3) for z in range(3)},
    "plus": {(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)},
}
CW = {"north": "east", "east": "south", "south": "west", "west": "north"}
CCW = {v: k for k, v in CW.items()}


def shape_tex(kind, corners=True):
    def f(cells, cell):
        i = compose.bits_index(cells, cell)
        c = compose.inside_corners(cells, cell) if corners else 0
        return f"{R}{kind}/Slopkea_{kind}_{i}_{c}.png" if c else f"{R}{kind}/Slopkea_{kind}_{i}.png"
    return f


def rug_tex():
    def f(cells, cell):
        i = compose.bits_index(cells, cell)
        return f"{R}Rug/Slopkea_Rug_{i}_{compose.rug_corners(cells, cell)}.png"
    return f


def side_tex(kind, facing):
    def f(cells, cell):
        def st(side):
            d = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}[side]
            return "j" if (cell[0] + d[0], cell[1] + d[1]) in cells else "o"
        return f"{R}{kind}/Slopkea_{kind}_{facing}_{st(CW[facing])}{st(CCW[facing])}.png"
    return f


def bench_tex(facing):
    def f(cells, cell):
        def st(side):
            d = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}[side]
            return "j" if (cell[0] + d[0], cell[1] + d[1]) in cells else "o"
        return f"{R}Bench/Slopkea_Bench_{facing}_{st(CW[facing])}{st(CCW[facing])}.png"
    return f


cache = {}


def px(p):
    if p not in cache:
        cache[p] = Image.open(p).convert("RGBA").load()
    return cache[p]


def seams(tex, shapes):
    out = []
    for name, cells in shapes.items():
        for c in cells:
            for side, d in (("east", (1, 0)), ("north", (0, 1))):
                n = (c[0] + d[0], c[1] + d[1])
                if n not in cells:
                    continue
                a, b = px(tex(cells, c)), px(tex(cells, n))
                tot = 0
                for t in range(8, 184):
                    pa, pb = (a[191, t], b[0, t]) if side == "east" else (a[t, 0], b[t, 191])
                    la = sum(pa[:3]) / 3 * pa[3] / 255
                    lb = sum(pb[:3]) / 3 * pb[3] / 255
                    tot += abs(la - lb) + abs(pa[3] - pb[3]) * 0.5
                out.append((tot / 176, name, c, side))
    return sorted(out, reverse=True)


if __name__ == "__main__":
    pieces = [("Table", shape_tex("Table"), SHAPES), ("Desk", shape_tex("Desk"), SHAPES),
              ("Planter", shape_tex("Planter"), SHAPES), ("Divider", shape_tex("Divider", False), SHAPES),
              ("Rug", rug_tex(), SHAPES),
              ("Shelf S", side_tex("Shelf", "south"), {"row": SHAPES["row"]}),
              ("Shelf E", side_tex("Shelf", "east"), {"col": SHAPES["col"]}),
              ("Wardrb S", side_tex("Wardrobe", "south"), {"row": SHAPES["row"]}),
              ("Wardrb E", side_tex("Wardrobe", "east"), {"col": SHAPES["col"]}),
              ("Bench S", bench_tex("south"), {"row": SHAPES["row"]}),
              ("Bench E", bench_tex("east"), {"col": SHAPES["col"]})]
    for label, tex, shapes in pieces:
        r = seams(tex, shapes)
        print(f"{label:9s} mean {sum(x[0] for x in r) / len(r):5.1f}  worst " +
              ", ".join(f"{x[0]:.1f} {x[1]}{x[2]}{x[3][0]}" for x in r[:3]))
