"""Assemble sectional layouts from variant sprites, mirroring Building_SlopkeaSectional."""
import sys
from PIL import Image, ImageChops, ImageDraw
DIR = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}
CW = {"north": "east", "east": "south", "south": "west", "west": "north"}
CCW = {v: k for k, v in CW.items()}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
def step(c, d): return (c[0] + DIR[d][0], c[1] + DIR[d][1])
def variant(seats, cell):
    f = seats[cell]
    def side(sd):
        if step(cell, sd) in seats: return "j"
        fr = step(cell, f)
        if fr in seats and seats[fr] == OPP[sd]: return "c"
        return "a"
    b = step(cell, OPP[f])
    back = "" if b not in seats else ("b" if seats[b] == OPP[f] else ("p" if seats[b] != f else ""))
    return f"{f}_{side(CW[f])}{side(CCW[f])}{back}"
def tint(p, col):
    im = Image.open(p + ".png").convert("RGBA"); m = Image.open(p + "_m.png").convert("RGB").getchannel("R")
    x = ImageChops.multiply(im, Image.new("RGBA", im.size, col + (255,))); x = Image.composite(x, im, m); x.putalpha(im.getchannel("A")); return x
def draw(seats, prefix, col, cell_px=96):
    xs = [c[0] for c in seats]; ys = [c[1] for c in seats]
    W, H = (max(xs) - min(xs) + 1) * cell_px, (max(ys) - min(ys) + 1) * cell_px
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for c in sorted(seats, key=lambda c: -c[1]):
        sp = tint(prefix + variant(seats, c), col).resize((cell_px, cell_px), Image.LANCZOS)
        im.alpha_composite(sp, ((c[0] - min(xs)) * cell_px, (max(ys) - c[1]) * cell_px))
    return im
LAYOUTS = {
    "sofa": {(x, 0): "south" for x in range(3)},
    "L": {**{(x, 1): "south" for x in range(3)}, (0, 0): "east", (0, -1): "east"},
    "U": {**{(x, 1): "south" for x in range(4)}, (0, 0): "east", (3, 0): "west"},
    "island": {**{(x, 1): "north" for x in range(3)}, **{(x, 0): "south" for x in range(3)}},
    "post": {(0, 1): "west", (1, 1): "north", (1, 0): "east", (0, 0): "south"},
    "column": {(0, z): "east" for z in range(3)},
}
if __name__ == "__main__":
    prefix, out = sys.argv[1], sys.argv[2]
    cols = [(120, 130, 150), (170, 70, 60), (150, 150, 140)]
    imgs = [draw(s, prefix, cols[k % 3]) for k, s in enumerate(LAYOUTS.values())]
    W = sum(i.width for i in imgs) + 30 * len(imgs) + 20; H = max(i.height for i in imgs) + 40
    bg = Image.new("RGBA", (W, H), (118, 104, 84, 255)); x = 20
    for i in imgs: bg.alpha_composite(i, (x, 20)); x += i.width + 30
    bg.save(out)
