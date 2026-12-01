"""Seam test: assemble sectional layouts and measure how far the two sides of every
seam between seats disagree (mean abs luminance + alpha difference along it).

    python3.13 Source/Art3D/seamcheck.py [texture prefix]

Lower is better; a misaligned back or cushion front shows up as 15+."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sect_layout import variant, DIR      # noqa: E402
from PIL import Image                     # noqa: E402
P = sys.argv[1] if len(sys.argv) > 1 else "Textures/Things/Building/Furniture/Slopkea/Sectional/Slopkea_Sectional_"
L = {
 "sofa": {(x, 0): "south" for x in range(3)},
 "sofa_n": {(x, 0): "north" for x in range(3)},
 "L": {**{(x, 1): "south" for x in range(3)}, (0, 0): "east", (0, -1): "east"},
 "L2": {**{(x, 1): "south" for x in range(3)}, (2, 0): "west", (2, -1): "west"},
 "U": {**{(x, 1): "south" for x in range(4)}, (0, 0): "east", (3, 0): "west"},
 "island": {**{(x, 1): "north" for x in range(3)}, **{(x, 0): "south" for x in range(3)}},
 "post": {(0, 1): "west", (1, 1): "north", (1, 0): "east", (0, 0): "south"},
 "colE": {(0, z): "east" for z in range(3)},
 "colW": {(0, z): "west" for z in range(3)},
 "half_island": {**{(x, 1): "north" for x in range(2)}, **{(x, 0): "south" for x in range(4)}},
}
cache = {}
def alpha_lum(name):
    if name not in cache:
        im = Image.open(P + name + ".png").convert("RGBA")
        cache[name] = im.load()
    return cache[name]
worst = []
for lname, seats in L.items():
    for c, f in seats.items():
        for side in ("east", "north"):
            d = DIR[side]; n = (c[0] + d[0], c[1] + d[1])
            if n not in seats: continue
            a, b = alpha_lum(variant(seats, c)), alpha_lum(variant(seats, n))
            tot = 0
            for t in range(8, 184):
                if side == "east": pa, pb = a[191, t], b[0, t]
                else: pa, pb = a[t, 0], b[t, 191]
                la = (pa[0] + pa[1] + pa[2]) / 3 * pa[3] / 255; lb = (pb[0] + pb[1] + pb[2]) / 3 * pb[3] / 255
                tot += abs(la - lb) + abs(pa[3] - pb[3]) * 0.5
            worst.append((tot / 176, lname, c, side))
worst.sort(reverse=True)
for w in worst[:8]: print(f"{w[0]:6.1f}  {w[1]:12s} {w[2]} {w[3]}")
print("mean", sum(w[0] for w in worst) / len(worst))
