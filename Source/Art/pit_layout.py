"""Whole conversation pits put together from the shipped pieces, picking each one as ConversationPit.cs does.
    python3 Source/Art/pit_layout.py [OUT.png]"""
import sys

from PIL import Image, ImageChops

from draw_pit import CELL, MARGIN, OPP, PIT_DIR, QUARTERS, piece_name, pitseat_path, quarter_box

DIR = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}
LONG = {"N": "north", "E": "east", "S": "south", "W": "west"}
CW = {"N": "E", "E": "S", "S": "W", "W": "N"}


def step(c, *ds):
    for d in ds:
        c = (c[0] + DIR[d][0], c[1] + DIR[d][1])
    return c


class Pit:
    """cells: every pit cell (floor or seat); seats: {cell: facing}, facing N E S W."""

    def __init__(self, cells, seats, fabrics=None):
        self.cells, self.seats, self.fabrics = set(cells) | set(seats), seats, fabrics or {}

    def has_steps(self, c, side):
        """An open edge with a seat somewhere along it is a way in: steps. Otherwise it's only framed."""
        for way in (CW[side], OPP[CW[side]]):
            p = c
            while p in self.cells and step(p, side) not in self.cells:
                if p in self.seats:
                    return True
                p = step(p, way)
        return False

    def floor_side(self, c, side):
        n = step(c, side)
        if n not in self.cells:
            return "S" if self.has_steps(c, side) else "T"
        # A seat facing north with its back to the pit's edge hides its own ledge.
        hidden = side == "S" and self.seats.get(n) == "N" and step(n, "S") not in self.cells
        return "L" if n in self.seats and not hidden else "J"

    def seat_side(self, c, side):
        n = step(c, side)
        return "O" if n not in self.cells else "J" if n in self.seats else "F"

    def pieces(self, c):
        for q, (ns, ew) in QUARTERS.items():
            seat = c in self.seats
            side = self.seat_side if seat else self.floor_side
            a, b, diagonal = side(c, ns), side(c, ew), False
            cn, ce, cd = step(c, ns), step(c, ew), step(c, ns, ew)
            if seat:
                if a != "O" and b != "O" and cd not in self.cells:
                    a = b = "O"; diagonal = True
            elif a == b == "J" and cn not in self.seats and ce not in self.seats:
                x, y = self.floor_side(ce, ns), self.floor_side(cn, ew)
                if x != "J" and y != "J" and (x == "L") == (y == "L"):
                    a, b, diagonal = x, y, True
            yield q, ("B" if seat else "F"), a, b, diagonal

    def variant(self, c):
        f = self.seats[c]
        def side(s):
            if step(c, s) in self.seats: return "j"
            return "c" if self.seats.get(step(c, f)) == OPP[s] else "a"
        b = self.seats.get(step(c, OPP[f]))
        back = "" if b is None or b == f else "b" if b == OPP[f] else "p"
        return LONG[f], side(CW[f]), side(OPP[CW[f]]), back

    def draw(self, carpet=(176, 138, 92), fabric=(212, 87, 30)):
        xs, ys = [c[0] for c in self.cells], [c[1] for c in self.cells]
        im = Image.new("RGBA", ((max(xs) - min(xs) + 1) * CELL + 2 * MARGIN, (max(ys) - min(ys) + 1) * CELL + 2 * MARGIN))
        at = lambda c: (MARGIN + (c[0] - min(xs)) * CELL, MARGIN + (max(ys) - c[1]) * CELL)
        for c in sorted(self.cells, key=lambda c: c in self.seats):
            for q, kind, a, b, d in self.pieces(c):
                n = f"{PIT_DIR}/{piece_name(kind, q, a, b, d)}"
                p = tint(n + ".png", n + "_m.png", carpet) if kind == "F" else Image.open(n + ".png")
                x0, y0, _, _ = quarter_box(q)
                im.alpha_composite(p, (at(c)[0] + x0, at(c)[1] + y0))
        for c in self.seats:
            f, cw, ccw, back = self.variant(c)
            im.alpha_composite(tint(pitseat_path(f, cw, ccw, back=back), pitseat_path(f, cw, ccw, True, back),
                                    self.fabrics.get(c, fabric)), at(c))
        return im


def tint(path, mask, colour):
    im = Image.open(path).convert("RGBA")
    x = Image.composite(ImageChops.multiply(im, Image.new("RGBA", im.size, colour + (255,))), im,
                        Image.open(mask).convert("RGB").getchannel("R"))
    x.putalpha(im.getchannel("A"))
    return x


def box(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}


YELLOW = (220, 152, 34)
north, west = {(x, 3): "S" for x in range(4)}, {(0, y): "E" for y in range(3)}
PITS = {   # the first three are the owner's reference picture
    "L": Pit(box(0, 2, 3, 3) | box(0, 0, 1, 3), {**north, **west}),
    "U": Pit(box(0, 0, 3, 3), {**north, **west, **{(3, y): "W" for y in range(3)}},
             {c: YELLOW for c in ((2, 3), (0, 2), (3, 2), (0, 0), (3, 0))}),
    "facing": Pit(box(0, 0, 2, 3), {**{(x, 3): "S" for x in range(3)}, **{(x, 0): "N" for x in range(3)}}),
    "empty": Pit(box(0, 0, 3, 2) | box(0, 3, 1, 3), {}),
    "ring": Pit(box(0, 0, 4, 4), {**{(x, 4): "S" for x in range(5)}, **{(0, y): "E" for y in range(4)}, **{(4, y): "W" for y in range(4)},
                                  (1, 0): "N", (3, 0): "N"}),
    "island": Pit(box(0, 0, 5, 4), {**{(x, 2): "S" for x in range(1, 3)}, (4, 2): "W", (4, 3): "N"}),
}

if __name__ == "__main__":
    ims = [p.draw() for p in PITS.values()]
    rows = [ims[:3], ims[3:]]
    W = max(sum(i.width for i in r) for r in rows)
    bg = Image.new("RGBA", (W, sum(max(i.height for i in r) for r in rows)), (118, 112, 96, 255))
    y = 0
    for r in rows:
        x = 0
        for i in r:
            bg.alpha_composite(i, (x, y)); x += i.width
        y += max(i.height for i in r)
    bg.convert("RGB").save(sys.argv[1] if len(sys.argv) > 1 else "pits.png")
