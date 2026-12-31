"""Assemble conversation pits (floor cells, then the seats standing on them) from
the variant sprites, picking each variant as the C# does, and measure the seams.

    python3.13 Source/Art3D/pit_layout.py [OUT.png] [texture dir]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sect_layout import variant, DIR       # noqa: E402
from PIL import Image, ImageChops          # noqa: E402

BITS = {"north": 1, "east": 2, "south": 4, "west": 8}
CORNERS = (("north", "east", 1), ("south", "east", 2), ("south", "west", 4), ("north", "west", 8))


def step(c, d):
    return (c[0] + DIR[d][0], c[1] + DIR[d][1])


def floor_name(cells, c):
    i = sum(b for s, b in BITS.items() if step(c, s) in cells)
    k = sum(b for s1, s2, b in CORNERS if step(c, s1) in cells and step(c, s2) in cells
            and step(step(c, s1), s2) not in cells)
    return f"Pit_{i}_{k}"


PITS = {
    "lounge": ({(x, y) for x in range(4) for y in range(4)},
               {**{(x, 3): "south" for x in range(4)}, **{(0, y): "east" for y in range(3)}}),
    "facing": ({(x, y) for x in range(3) for y in range(4)},
               {**{(x, 3): "south" for x in range(3)}, **{(x, 0): "north" for x in range(3)}}),
    "Lpit": ({(x, y) for x in range(4) for y in range(2, 4)} | {(x, y) for x in range(2) for y in range(2)},
             {**{(x, 3): "south" for x in range(4)}}),
}


def tint(path, col):
    im = Image.open(path + ".png").convert("RGBA")
    m = Image.open(path + "_m.png").convert("RGB").getchannel("R")
    x = ImageChops.multiply(im, Image.new("RGBA", im.size, col + (255,)))
    x = Image.composite(x, im, m)
    x.putalpha(im.getchannel("A"))
    return x


PREFIX = ""                 # "Slopkea_" for the shipped textures (Textures/.../Pit)


def draw(cells, seats, d, cell_px=192, carpet=(150, 140, 125), fabric=(120, 130, 150)):
    xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
    W, H = (max(xs) - min(xs) + 1) * cell_px, (max(ys) - min(ys) + 1) * cell_px
    floor = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pos = lambda c: ((c[0] - min(xs)) * cell_px, (max(ys) - c[1]) * cell_px)
    for c in cells:
        floor.alpha_composite(tint(os.path.join(d, PREFIX + floor_name(cells, c)), carpet).resize((cell_px, cell_px)), pos(c))
    full.alpha_composite(floor)
    for c in sorted(seats, key=lambda c: -c[1]):
        sp = tint(os.path.join(d, PREFIX + "PitSeat_" + variant(seats, c)), fabric).resize((cell_px, cell_px))
        full.alpha_composite(sp, pos(c))
    return full


def seams(cells, seats, d):
    """Mean abs difference across every seam between two cells, each cell seen as
    in game: its floor, with its seat (if any) over it."""
    def cell_img(c):
        im = Image.open(os.path.join(d, PREFIX + floor_name(cells, c) + ".png")).convert("RGBA")
        if c in seats:
            im.alpha_composite(Image.open(os.path.join(d, PREFIX + "PitSeat_" + variant(seats, c) + ".png")).convert("RGBA"))
        return im.load()
    imgs = {c: cell_img(c) for c in cells}
    out = []
    for c in cells:
        for side, dd in (("east", (1, 0)), ("north", (0, 1))):
            n = (c[0] + dd[0], c[1] + dd[1])
            if n not in cells:
                continue
            a, b = imgs[c], imgs[n]
            tot = 0
            for t in range(8, 184):
                pa, pb = (a[191, t], b[0, t]) if side == "east" else (a[t, 0], b[t, 191])
                tot += abs(sum(pa[:3]) - sum(pb[:3])) / 3 + abs(pa[3] - pb[3]) * 0.5
            out.append((tot / 176, c, side))
    return sorted(out, reverse=True)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "pits.png"
    d = sys.argv[2] if len(sys.argv) > 2 else "Textures/Things/Building/Furniture/Slopkea/Pit"
    PREFIX = "Slopkea_" if "Textures" in d or os.path.exists(os.path.join(d, "Slopkea_Pit_0_0.png")) else ""
    ims = [draw(c, s, d, 144) for c, s in PITS.values()]
    W = sum(i.width for i in ims) + 40 * len(ims) + 20
    bg = Image.new("RGBA", (W, max(i.height for i in ims) + 60), (118, 104, 84, 255))
    x = 30
    for i in ims:
        bg.alpha_composite(i, (x, 30)); x += i.width + 40
    bg.save(out)
    for name, (c, st) in PITS.items():
        r = seams(c, st, d)
        print(f"{name:8s} mean {sum(x[0] for x in r) / len(r):5.1f}  worst " +
              ", ".join(f"{x[0]:.1f} {x[1]}{x[2][0]}" for x in r[:3]))
