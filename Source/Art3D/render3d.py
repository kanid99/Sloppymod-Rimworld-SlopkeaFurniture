"""The 3D-modelled pieces: papasan (3D + a hand-drawn weave pass), wooden rocker,
glider, daybed swing and the dining table's 16 join variants.

    python3.13 Source/Art3D/render3d.py [OUT_DIR] [piece ...] [facing=south]

OUT_DIR defaults to Source/Art3D/out, the committed masters: draw_sprites.py
copies them into Textures/ (place_3d), so the textures rebuild with Pillow alone.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene3d as S                     # noqa: E402
from post3d import finish               # noqa: E402

_args = [a for a in sys.argv[1:] if "/" in a or a.startswith(".")]
OUT = _args[0] if _args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
FACINGS = ("north", "east", "south", "west")

RATTAN = (190, 150, 92)
RATTAN_DARK = (128, 96, 54)
ROPE = (214, 196, 156)
CREAM = (232, 224, 204)
PAINT = (206, 202, 192)
STEEL = (150, 156, 164)


def shot(name, build, facing, top=0.6, w=1.0, d=1.0, paint2d=None):
    S.reset()
    root = build()
    S.face(root, facing)
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               w=w, d=d, top=top)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           paint2d=paint2d)


# --- papasan -----------------------------------------------------------------------

def papasan(facing="south"):
    """3D for the form, 2D for the weave (papasan_weave). The proportions are
    pushed - a high, deep bowl tipped well back on a tall drum - so it still
    reads as a bowl from above, as the hand-drawn one did. Seen from behind
    (north) a tipped bowl is nearly edge-on, so that view cheats as the drawn one
    did: the bowl turns its woven back up to the camera."""
    rattan = S.mat("rattan", RATTAN, rough=0.85)
    rattan_d = S.mat("rattan_dark", RATTAN_DARK, rough=0.85)
    stuff = S.tinted("cushion", rough=0.95)
    deg = 118 if facing == "north" else 55   # the mouth turns to the sitter (south)
    tilt = (math.radians(deg), 0, 0)
    c = (0, 0.12, 0.62)
    parts = []
    parts.append(S.cylinder("base", (0, -0.04, 0.0), (0, -0.04, 0.30), 0.20, rattan))
    parts.append(S.torus("base_foot", (0, -0.04, 0.02), 0.20, 0.03, rattan_d))
    parts.append(S.torus("base_rim", (0, -0.04, 0.30), 0.20, 0.03, rattan_d))
    bowl = S.ellipsoid("bowl", c, (0.45, 0.45, 0.34), rattan, cut_z=0.0)
    bowl.rotation_euler = tilt
    rim = S.torus("rim", c, 0.45, 0.045, rattan_d, rot=tilt)
    S.mark_part([bowl])
    # A big round cushion sitting in the mouth, domed above the rim.
    cush = S.ellipsoid("cushion", c, (0.38, 0.38, 0.12), stuff)
    cush.rotation_euler = tilt
    k = math.radians(deg)
    button = S.ellipsoid("button", (0, c[1] - 0.12 * math.sin(k), c[2] + 0.12 * math.cos(k)),
                         (0.025, 0.025, 0.015), S.tinted("button", rough=0.9))
    button.rotation_euler = tilt
    parts += [bowl, rim, cush, button]
    return S.group(parts)


def papasan_weave(rgb, part, k):
    """The hand-drawn step: rattan weave on the bowl - rings round its middle and
    spokes out from it, a tone step darker (never black), only where the bowl shows."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    bb = part.getbbox()
    if not bb:
        return rgb
    x0, y0, x1, y1 = bb
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
    lines = Image.new("L", rgb.size, 0)
    d = ImageDraw.Draw(lines)
    w = max(1, int(1.6 * k))
    for n in range(1, 9):                                   # rings
        f = n / 8
        d.ellipse([cx - rx * f, cy - ry * f, cx + rx * f, cy + ry * f], outline=255, width=w)
    for n in range(24):                                     # spokes
        a = 2 * math.pi * n / 24
        d.line([(cx + rx * 0.12 * math.cos(a), cy + ry * 0.12 * math.sin(a)),
                (cx + rx * math.cos(a), cy + ry * math.sin(a))], fill=255, width=w)
    lines = lines.filter(ImageFilter.GaussianBlur(0.4 * k))
    lines = ImageChops.multiply(lines, part).point(lambda v: int(v * 0.55))
    dark = Image.new("RGB", rgb.size, (96, 70, 38))
    return Image.composite(dark, rgb, lines)


# --- wooden rocking chair ----------------------------------------------------------

def rocker():
    wood = S.tinted("wood", rough=0.5)
    parts = []
    # Runners: a smile, both ends lifting off the floor (front is south, -Y).
    for x in (-0.24, 0.24):
        pts = [(x, -0.46, 0.10), (x, -0.25, 0.02), (x, 0.0, 0.0), (x, 0.25, 0.02), (x, 0.46, 0.12)]
        parts.append(S.curve_path("runner", pts, 0.025, wood))
    # Legs, seat, arms.
    for x in (-0.22, 0.22):
        for y in (-0.18, 0.16):
            parts.append(S.cylinder("leg", (x, y, 0.02), (x, y, 0.30), 0.022, wood))
    parts.append(S.box("seat", -0.25, -0.24, 0.28, 0.25, 0.20, 0.33, wood, bevel=0.015))
    for k in range(5):                                     # seat slats
        y = -0.20 + k * 0.09
        parts.append(S.box("slat", -0.24, y, 0.33, 0.24, y + 0.065, 0.345, wood, bevel=0.008))
    # Back posts leaning back, spindles, an arched crest rail.
    lean = 0.14
    for x in (-0.23, 0.23):
        parts.append(S.cylinder("post", (x, 0.18, 0.30), (x, 0.18 + lean, 0.86), 0.025, wood))
        parts.append(S.cylinder("armpost", (x, -0.16, 0.30), (x, -0.16, 0.50), 0.02, wood))
        parts.append(S.curve_path("arm", [(x, 0.20, 0.52), (x, -0.05, 0.51), (x, -0.20, 0.50)], 0.022, wood))
    for k in range(5):
        x = -0.14 + k * 0.07
        parts.append(S.cylinder("spindle", (x, 0.19, 0.34), (x, 0.19 + lean * 0.92, 0.80), 0.012, wood))
    parts.append(S.curve_path("crest", [(-0.25, 0.32, 0.80), (0, 0.33, 0.86), (0.25, 0.32, 0.80)], 0.03, wood))
    return S.group(parts)


# --- glider ------------------------------------------------------------------------

def glider():
    paint = S.mat("paint", PAINT, rough=0.45)
    stuff = S.tinted("cushion", rough=0.95)
    parts = []
    # Flat glider base with its swing links.
    for x in (-0.30, 0.30):
        parts.append(S.box("skid", x - 0.04, -0.40, 0.0, x + 0.04, 0.40, 0.05, paint, bevel=0.015))
        for y in (-0.22, 0.20):
            parts.append(S.cylinder("link", (x, y, 0.05), (x, y + 0.03, 0.20), 0.014, paint))
    parts.append(S.box("seatframe", -0.36, -0.30, 0.18, 0.36, 0.30, 0.26, paint, bevel=0.02))
    # Wide flat arm panels, pillow pads on top.
    for x in (-0.37, 0.37):
        parts.append(S.box("arm", x - 0.04, -0.30, 0.18, x + 0.04, 0.26, 0.52, paint, bevel=0.025))
        parts.append(S.cushion("armpad", x - 0.07, -0.30, 0.50, x + 0.07, 0.26, 0.58, stuff, puff=0.45))
    # Back frame, then three overstuffed channels up the back, and a deep seat.
    parts.append(S.box("backframe", -0.36, 0.24, 0.20, 0.36, 0.32, 0.92, paint, bevel=0.025))
    for k in range(3):
        z = 0.34 + k * 0.18
        parts.append(S.cushion("channel", -0.32, 0.14 - k * 0.01, z, 0.32, 0.27, z + 0.19, stuff, puff=0.48))
    parts.append(S.cushion("seat", -0.33, -0.30, 0.26, 0.33, 0.20, 0.38, stuff, puff=0.4))
    return S.group(parts)


# --- daybed swing (2x1) ------------------------------------------------------------

def swing():
    wood = S.tinted("wood", rough=0.5)
    cream = S.mat("cream", CREAM, rough=0.95)
    rope = S.mat("rope", ROPE, rough=0.9, wave=(40, (170, 150, 110)))
    parts = []
    z0 = 0.28                                           # it hangs clear of the floor
    parts.append(S.box("platform", -0.95, -0.36, z0, 0.95, 0.36, z0 + 0.07, wood, bevel=0.02))
    # Slatted back, scroll arms.
    parts.append(S.box("backrail", -0.95, 0.26, z0 + 0.45, 0.95, 0.34, z0 + 0.52, wood, bevel=0.02))
    for k in range(13):
        x = -0.84 + k * 0.14
        parts.append(S.box("slat", x - 0.025, 0.28, z0 + 0.07, x + 0.025, 0.32, z0 + 0.46, wood, bevel=0.008))
    for x in (-0.93, 0.93):
        parts.append(S.box("armpanel", x - 0.03, -0.30, z0 + 0.07, x + 0.03, 0.32, z0 + 0.20, wood, bevel=0.01))
        parts.append(S.curve_path("arm", [(x, 0.32, z0 + 0.40), (x, 0.0, z0 + 0.32), (x, -0.30, z0 + 0.34),
                                          (x, -0.36, z0 + 0.30)], 0.03, wood))
    # Cushion and pillows.
    parts.append(S.cushion("seat", -0.88, -0.32, z0 + 0.07, 0.88, 0.26, z0 + 0.19, cream, puff=0.35))
    for x in (-0.62, 0.62):
        p = S.cushion("pillow", x - 0.20, 0.10, z0 + 0.17, x + 0.20, 0.24, z0 + 0.50, cream, puff=0.5)
        p.rotation_euler = (math.radians(-12), 0, 0)
    # Ropes from each end, up out of view.
    for x in (-0.97, 0.97):
        for y in (-0.30, 0.30):
            parts.append(S.cylinder("rope", (x, y, z0), (x, y + 0.0, 2.4), 0.018, rope, verts=12))
    parts += [p for p in []]
    return S.group([o for o in S.bpy.context.scene.objects if o.parent is None and o.type in ("MESH", "CURVE")])


# --- dining table: the 16 join variants --------------------------------------------

BITS = {"north": 1, "east": 2, "south": 4, "west": 8}
OFFSET = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}


def table_cell(cx, cy, joined, wood, ov=0.03, H=0.42):
    """One cell of the drag-to-shape table, cut square where it joins the next."""
    parts = []
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    # A joined side runs a little past the cell (the frame crops it), so no
    # anti-aliased hairline opens at the seam. Neighbours get ov=0: an overlap
    # in the same plane would shadow this tile's edge black.
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    parts.append(S.box("top", tx0, ty0, H - 0.05, tx1, ty1, H, wood, bevel=0.02,
                       bevel_sides=open_sides | {"top", "bottom"} if open_sides else {"top"}))
    # A tile with an open front is framed down to the floor and squeezed into its
    # cell (scene3d.render), so its planks are spaced out by the same factor to
    # land on the same screen rows as the next cell's.
    squeeze = 1 + (H * S.LIFT if "south" in open_sides else 0)
    for k in range(4):                                     # plank seams, as shallow grooves
        y = y1 - (1 - (k + 1) * 0.2) * squeeze
        g = S.box("seam", tx0 + (0 if "west" in joined else 0.01), y - 0.004, H - 0.002,
                  tx1 - (0 if "east" in joined else 0.01), y + 0.004, H + 0.001,
                  S.mat("seam", (150, 150, 150), tint=True), bevel=0)
        g.visible_shadow = False
        parts.append(g)
    # Apron under the top on open sides; legs at outside corners only.
    for side in open_sides:
        if side in ("north", "south"):
            y = y1 - 0.07 if side == "north" else y0 + 0.02
            parts.append(S.box("apron", x0 + (0.04 if "west" in open_sides else 0), y,
                               H - 0.13, x1 - (0.04 if "east" in open_sides else 0), y + 0.05, H - 0.05, wood, bevel=0.01))
        else:
            x = x1 - 0.07 if side == "east" else x0 + 0.02
            parts.append(S.box("apron", x, y0 + (0.04 if "south" in open_sides else 0), H - 0.13,
                               x + 0.05, y1 - (0.04 if "north" in open_sides else 0), H - 0.05, wood, bevel=0.01))
    for ns in ("north", "south"):
        for ew in ("east", "west"):
            if ns in open_sides and ew in open_sides:
                lx = x1 - 0.09 if ew == "east" else x0 + 0.03
                ly = y1 - 0.09 if ns == "north" else y0 + 0.03
                parts.append(S.box("leg", lx, ly, 0, lx + 0.06, ly + 0.06, H - 0.05, wood, bevel=0.012))
    return parts


DIAG = {("north", "east"): 1, ("south", "east"): 2, ("south", "west"): 4, ("north", "west"): 8}


def table(i, c=0):
    """Variant <i> (side bits), or <i>_<c> at an inside corner: corner bits c mark
    the diagonals that are empty though both their sides are joined
    (Neighbors.ShapeVariant, slopkea_units.variant_name)."""
    S.reset()
    wood = S.tinted("wood", rough=0.7)
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    table_cell(0, 0, joined, wood)
    # Neighbours: they shade this tile, and carry the outline on past the seam,
    # but each tile renders only its own part. Sides each have one; a diagonal
    # between two joined sides has one too unless it is an inside corner.
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    for side in joined:
        dx, dy = OFFSET[side]
        S.shadow_only(table_cell(dx, dy, {opp[side]}, wood, ov=0, H=0.418))   # a hair low: no shared plane
    for (ns, ew) in DIAG:
        if ns in joined and ew in joined and (ns, ew) not in notch:
            dx, dy = OFFSET[ew][0], OFFSET[ns][1]
            S.shadow_only(table_cell(dx, dy, {opp[ns], opp[ew]}, wood, ov=0, H=0.418))
    name = f"Table_{i}_{c}" if c else f"Table_{i}"
    H = 0.42
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=H, bottom=H if "south" in joined else 0.0)
    context = None
    if c:
        # Inside corner: outline against the neighbours' finished (plain) sprites.
        context = {side: os.path.join(OUT, f"Table_{neighbour_bits(i, c, side)}.png") for side in joined}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, notch=notch, context=context)


def neighbour_bits(i, c, side):
    """The side bits of this cell's neighbour on `side`, as far as this cell can
    tell: joined back to us; a side towards an empty (notched) diagonal is open;
    anything else we can't see, taken to match our own."""
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    nb = {opp[side]}
    for other in BITS:
        if other in (side, opp[side]):
            continue
        pair = (side, other) if side in ("north", "south") else (other, side)
        if pair not in notch and other in joined:
            nb.add(other)
    return sum(BITS[s] for s in nb)


def corner_variants():
    for i in range(16):
        for c in range(1, 16):
            if all(not c & b or ({ns, ew} <= {s for s, bb in BITS.items() if i & bb})
                   for (ns, ew), b in DIAG.items()):
                yield i, c


if __name__ == "__main__":
    which = [a for a in sys.argv[1:] if a not in _args] or ["papasan", "rocker", "glider", "swing", "table"]
    if all(w.startswith("facing=") for w in which):
        which += ["papasan", "rocker", "glider", "swing", "table"]
    only = [w.split("=")[1] for w in which if w.startswith("facing=")]
    for f in (only or FACINGS):
        if "papasan" in which:
            shot(f"Papasan_{f}", lambda f=f: papasan(f), f, top=1.05, paint2d=papasan_weave)
        if "rocker" in which:
            shot(f"RockerWood_{f}", rocker, f, top=1.0)
        if "glider" in which:
            shot(f"Glider_{f}", glider, f, top=0.95)
        if "swing" in which:
            wide = f in ("north", "south")
            shot(f"SwingDaybed_{f}", swing, f, top=1.0, w=2.0 if wide else 1.0, d=1.0 if wide else 2.0)
    if "table" in which:
        for i in range(16):
            table(i)
        for i, c in corner_variants():
            table(i, c)
    print("render3d done")
