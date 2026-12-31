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
SOIL, SOIL_DARK = (132, 98, 66), (104, 76, 50)
LEAF = (96, 138, 62)
PAPER = (238, 230, 206)


def shot(name, build, facing, top=0.6, w=1.0, d=1.0, paint2d=None):
    S.reset()
    root = build()
    S.face(root, facing)
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               w=w, d=d, top=top)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           paint2d=paint2d)


# --- papasan -----------------------------------------------------------------------

def papasan():
    """BOLLSKÅL papasan, as you see one from above: a fat round cushion nested in
    a wide rattan bowl, the bowl's inner wall and its thick wrapped rim showing
    all round it, on a woven drum. The bowl tips back only a little (its back is
    higher), so every view reads as the same round chair. The wicker and the
    cushion's tufting are drawn by hand over the render (papasan_paint)."""
    rattan = S.mat("rattan", RATTAN, rough=0.85)
    rattan_in = S.mat("rattan_in", (168, 128, 74), rough=0.9)
    rattan_d = S.mat("rattan_dark", RATTAN_DARK, rough=0.85)
    stuff = S.tinted("cushion", rough=0.95)
    tilt = (math.radians(12), 0, 0)
    c = (0, 0.04, 0.66)                         # raised on a tall drum, which shows below the front
    drum = S.cylinder("drum", (0, 0.02, 0.0), (0, 0.02, 0.50), 0.21, rattan)
    rings = [S.torus("drum_foot", (0, 0.02, 0.025), 0.21, 0.035, rattan_d),
             S.torus("drum_mid", (0, 0.02, 0.25), 0.212, 0.02, rattan_d)]
    bowl = S.ellipsoid("bowl", c, (0.42, 0.42, 0.22), rattan, cut_z=0.0)
    inner = S.ellipsoid("bowl_in", (c[0], c[1], c[2] + 0.005), (0.39, 0.39, 0.18), rattan_in, cut_z=0.0)
    rim = S.torus("rim", c, 0.415, 0.05, rattan_d)
    cush = S.ellipsoid("cushion", (c[0], c[1], c[2] + 0.03), (0.32, 0.32, 0.13), stuff)
    button = S.ellipsoid("button", (c[0], c[1], c[2] + 0.17), (0.03, 0.03, 0.015),
                         S.mat("button", (140, 140, 140), tint=True))
    for ob in (bowl, inner, rim, cush, button):
        ob.rotation_euler = tilt
        ob.location = c                                  # turn about the bowl's centre
    button.location = (c[0], c[1] - 0.16 * math.sin(tilt[0]), c[2] + 0.16 * math.cos(tilt[0]))
    cush.location = (c[0], c[1] - 0.03 * math.sin(tilt[0]), c[2] + 0.03 * math.cos(tilt[0]))
    S.mark_part([drum, bowl, inner, rim] + rings, "G")
    S.mark_part([cush], "B")
    return S.group([drum, bowl, inner, rim, cush, button] + rings)


def papasan_paint(rgb, parts, k):
    """The hand-drawn step. Wicker: a basket weave of short paired strokes, turning
    90 degrees from one square to the next, a tone darker (never black), on every
    rattan part. Cushion: soft creases running out from the centre button."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    W, H = rgb.size
    lines = Image.new("L", rgb.size, 0)
    d = ImageDraw.Draw(lines)
    cell = 7 * k
    w = max(1, int(1.2 * k))
    for gy in range(0, H, cell):
        for gx in range(0, W, cell):
            if (gx // cell + gy // cell) % 2:
                for f in (0.33, 0.66):
                    y = gy + cell * f
                    d.line([(gx + 1, y), (gx + cell - 1, y)], fill=255, width=w)
            else:
                for f in (0.33, 0.66):
                    x = gx + cell * f
                    d.line([(x, gy + 1), (x, gy + cell - 1)], fill=255, width=w)
    lines = lines.filter(ImageFilter.GaussianBlur(0.35 * k))
    lines = ImageChops.multiply(lines, parts["G"]).point(lambda v: int(v * 0.70))
    rgb = Image.composite(Image.new("RGB", rgb.size, (84, 56, 28)), rgb, lines)

    cush = parts["B"]
    bb = cush.getbbox()
    if bb:
        x0, y0, x1, y1 = bb
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) * 0.04
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        cr = Image.new("L", rgb.size, 0)
        dc = ImageDraw.Draw(cr)
        for n in range(8):
            a = 2 * math.pi * (n + 0.5) / 8
            dc.line([(cx + rx * 0.08 * math.cos(a), cy + ry * 0.08 * math.sin(a)),
                     (cx + rx * 0.80 * math.cos(a), cy + ry * 0.80 * math.sin(a))], fill=255, width=2 * k)
        cr = cr.filter(ImageFilter.GaussianBlur(2.0 * k))
        cr = ImageChops.multiply(cr, cush).point(lambda v: int(v * 0.30))
        rgb = Image.composite(Image.new("RGB", rgb.size, (70, 70, 70)), rgb, cr)
    return rgb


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


def swing_rattan():
    """KORGSVING: a long woven rattan tub (fixed colour) with a rolled rim, a high
    curved back and low arms, a deep tufted cushion and two pillows (the stuff),
    hung on steel chains."""
    rattan = S.mat("rattan", RATTAN, rough=0.85, wave=(22, RATTAN_DARK))
    rim_m = S.mat("rattan_dark", RATTAN_DARK, rough=0.85)
    stuff = S.tinted("cushion", rough=0.95)
    steel = S.mat("steel", STEEL, rough=0.35, metal=0.6)
    z0 = 0.26
    parts = [S.cushion("tub", -0.96, -0.38, z0, 0.96, 0.38, z0 + 0.20, rattan, puff=0.5),
             S.cushion("back", -0.96, 0.20, z0 + 0.10, 0.96, 0.38, z0 + 0.50, rattan, puff=0.5)]
    for x in (-0.86, 0.86):
        parts.append(S.cushion("arm", x - 0.10, -0.38, z0 + 0.10, x + 0.10, 0.36, z0 + 0.36, rattan, puff=0.5))
    parts.append(S.curve_path("rim", [(-0.95, -0.37, z0 + 0.21), (0.0, -0.39, z0 + 0.21), (0.95, -0.37, z0 + 0.21)],
                              0.03, rim_m))
    seat = S.cushion("seat", -0.76, -0.33, z0 + 0.14, 0.76, 0.22, z0 + 0.30, stuff, puff=0.45)
    parts.append(seat)
    for x in (-0.50, 0.0, 0.50):                         # tufting
        parts.append(S.ellipsoid("tuft", (x, -0.06, z0 + 0.30), (0.03, 0.03, 0.012), S.mat("tuftdark", (150, 150, 150), tint=True)))
    for x in (-0.46, 0.46):                              # pillows leaning on the back
        parts.append(S.cushion("pillow", x - 0.22, 0.02, z0 + 0.28, x + 0.22, 0.17, z0 + 0.52, stuff, puff=0.5))
    for x in (-0.90, 0.90):                              # chains: alternating links, up out of view
        for y in (-0.26, 0.26):
            z = z0 + 0.18
            k = 0
            while z < 2.4:
                r = 0.022 if k % 2 == 0 else 0.012
                parts.append(S.cylinder("link", (x, y, z), (x, y, z + 0.07), r, steel, verts=10))
                z += 0.07
                k += 1
    return S.group([o for o in S.bpy.context.scene.objects if o.parent is None and o.type in ("MESH", "CURVE")])


def swing_platform():
    """PLATTSVING: a flat white-painted platform (fixed colour) with a raised lip,
    a long cushion and two pillows (the stuff), hung on four ropes."""
    paint = S.mat("paint", PAINT, rough=0.5)
    stuff = S.tinted("cushion", rough=0.95)
    rope = S.mat("rope", ROPE, rough=0.9, wave=(40, (170, 150, 110)))
    z0 = 0.30
    parts = [S.box("deck", -0.96, -0.40, z0, 0.96, 0.40, z0 + 0.07, paint, bevel=0.02)]
    for y in (-0.38, 0.38):                              # lip boards along the long sides
        parts.append(S.box("lip", -0.96, y - 0.02, z0 + 0.07, 0.96, y + 0.02, z0 + 0.11, paint, bevel=0.01))
    parts.append(S.cushion("mattress", -0.88, -0.34, z0 + 0.07, 0.88, 0.34, z0 + 0.20, stuff, puff=0.4))
    for x in (-0.58, 0.58):                              # pillows, lying at the back
        parts.append(S.cushion("pillow", x - 0.24, 0.02, z0 + 0.18, x + 0.24, 0.26, z0 + 0.33, stuff, puff=0.55))
    for x in (-0.92, 0.92):
        for y in (-0.36, 0.36):
            parts.append(S.cylinder("rope", (x, y, z0), (x, y, 2.4), 0.018, rope, verts=12))
    return S.group(parts)


# --- bench: joins end to end ---------------------------------------------------------

CWS = {"north": "east", "east": "south", "south": "west", "west": "north"}
CCWS = {v: k for k, v in CWS.items()}


def bench_body(x_off, west_joined, east_joined, wood, ov=0.03, H=0.42):
    """A backless plank bench along x, one cell long, built facing south. Joined
    ends run the seat straight on; slab legs stand only at open ends."""
    x0, x1 = x_off - 0.5, x_off + 0.5
    sx0 = x0 - ov if west_joined else x0 + 0.04
    sx1 = x1 + ov if east_joined else x1 - 0.04
    open_ends = {"west"} - ({"west"} if west_joined else set()) | ({"east"} if not east_joined else set())
    sides = {"north", "south", "top", "bottom"} | open_ends
    parts = []
    parts.append(S.box("seat", sx0, -0.17, H - 0.06, sx1, 0.17, H, wood, bevel=0.015, bevel_sides=sides))
    g = S.box("seam", sx0 + (0 if west_joined else 0.01), -0.004, H - 0.002,     # two planks: a groove
              sx1 - (0 if east_joined else 0.01), 0.004, H + 0.001, S.mat("seam", (150, 150, 150), tint=True), bevel=0)
    g.visible_shadow = False
    parts.append(g)
    parts.append(S.box("rail", sx0, -0.04, H - 0.13, sx1, 0.04, H - 0.06, wood, bevel=0.01,
                       bevel_sides={"north", "south", "top", "bottom"} | open_ends))
    for side, lx in (("west", x0 + 0.08), ("east", x1 - 0.14)):
        if side in open_ends:
            parts.append(S.box("leg", lx, -0.15, 0, lx + 0.06, 0.15, H - 0.06, wood, bevel=0.012))
    return parts


def bench(facing, cw, ccw):
    """Slopkea_Bench_<facing>_<cw><ccw>: each end o(pen) or j(oined), cw/ccw being
    the screen sides clockwise/anticlockwise of the facing (draw_more.joined_of)."""
    S.reset()
    wood = S.tinted("wood", rough=0.6)
    # Built facing south: clockwise of south is west, anticlockwise is east.
    wj, ej = cw == "j", ccw == "j"
    parts = bench_body(0, wj, ej, wood)
    root = S.group(parts)
    nbs = []
    if wj:
        nbs += bench_body(-1, False, True, wood, ov=0, H=0.418)
    if ej:
        nbs += bench_body(1, True, False, wood, ov=0, H=0.418)
    S.shadow_only(nbs)
    for o in nbs:
        o.parent = root
    S.face(root, facing)
    joined = {s for s, st in ((CWS[facing], cw), (CCWS[facing], ccw)) if st == "j"}
    name = f"Bench_{facing}_{cw}{ccw}"
    H = 0.42
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=H, bottom=H if "south" in joined else 0.0)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined)


# --- sectional: per-seat variants -----------------------------------------------------

SCW = {"north": "east", "east": "south", "south": "west", "west": "north"}
SCCW = {v: k for k, v in SCW.items()}
SOPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
S_BACK, S_ARM = 0.28, 0.16
S_PLINTH, S_SEAT, S_ARM_H, S_BACK_H = 0.10, 0.26, 0.36, 0.50
S_J = 0.30           # every seat is framed at this height, north edge and south edge alike
S_TOP = 0.60
S_OV = 0.25          # joined runs carry on this far past the cell (the frame crops them)


def sectional_seat(cw, ccw, back, fabric, feet=True, ov=S_OV):
    """One seat, built facing south (front -y, back +y); cw is its west side and
    ccw its east side, each a(rm), j(oined) or c(orner: the seat in front has its
    back on this side, so the backrest wraps round it). back: "" free, "b" back to
    back or against a wall (flush), "p" the side of a seat at right angles (no
    backrest; an all-round cushion and a round post at the shared corner).

    Seats are tiled at S_J, so everything that runs on
    into the next seat - plinth, backs, wraps - carries on S_OV past a joined
    edge; the cushion stops at the edge, rounded, which is the crease between two
    seats' cushions."""
    feet_m = S.mat("feet", (46, 42, 40), rough=0.6)
    # The seat cushions are a shade darker than the backs and arms, as in the
    # hand-drawn sectional, so the back reads as one band flowing round the seats.
    seat_m = S.mat("seat", (214, 214, 214), tint=True, rough=0.95)
    tuft = S.mat("tuft", (150, 150, 150), tint=True, rough=0.9)
    post = back == "p"
    front_j = "c" in (cw, ccw)
    west_j, east_j = cw == "j", ccw == "j"
    back_j = back in ("b", "p")
    X0 = -0.5 - (ov if west_j else 0)
    X1 = 0.5 + (ov if east_j else 0)
    Yf = -0.5 - ov if front_j else -0.47
    Yb = 0.5 + (ov if back_j else 0)
    parts = []
    # Plinth (the upholstered base), and dark feet at open front corners.
    parts.append(S.box("plinth", X0, Yf, 0, X1, Yb, S_PLINTH, fabric, bevel=0.012,
                       bevel_sides={"top"} | ({"south"} if not front_j else set())
                       | ({"west"} if not west_j else set()) | ({"east"} if not east_j else set())
                       | ({"north"} if not back_j else set())))
    if feet and not front_j:
        for side, x in (("west", -0.44), ("east", 0.38)):
            if not (west_j if side == "west" else east_j):
                parts.append(S.box("foot", x, -0.47, 0, x + 0.06, -0.41, 0.05, feet_m, bevel=0.01))
    # Cushion: runs on square past every joined edge, like the rest; the crease
    # between two seats' cushions is a soft groove on the edge (half in each seat).
    cf = -0.5 if (front_j or post) else -0.45
    cb = 0.5 if post else 0.5 - S_BACK + 0.04
    cj = {s for s, j in (("west", west_j), ("east", east_j), ("south", front_j), ("north", post and back_j)) if j}
    cx0 = -0.5 - (ov if west_j else 0)
    cx1 = 0.5 + (ov if east_j else 0)
    cy0 = cf - (ov if front_j else 0)
    cy1 = cb + (ov if (post and back_j) else 0)
    notch = None
    for state, other, side in ((cw, ccw, "west"), (ccw, cw, "east")):
        if state == "c" and other == "j":
            notch = "east" if side == "west" else "west"     # the inside corner: front x the joined side
    if notch:
        # An L's inside corner: the run's open front and the perpendicular seat's
        # open front cross at this cell's corner, so the cushion steps back there.
        nx = 0.45 if notch == "east" else -0.45
        if notch == "east":
            parts.append(S.cushion("seat", cx0, cy0, S_PLINTH, nx, cb, S_SEAT, seat_m, puff=0.25, cut={"south"}))
            parts.append(S.cushion("seat_run", nx - 0.1, -0.45, S_PLINTH, cx1, cb, S_SEAT - 0.004, seat_m,
                                   puff=0.25, cut={"east"}))
        else:
            parts.append(S.cushion("seat", nx, cy0, S_PLINTH, cx1, cb, S_SEAT, seat_m, puff=0.25, cut={"south"}))
            parts.append(S.cushion("seat_run", cx0, -0.45, S_PLINTH, nx + 0.1, cb, S_SEAT - 0.004, seat_m,
                                   puff=0.25, cut={"west"}))
    else:
        parts.append(S.cushion("seat", cx0, cy0, S_PLINTH, cx1, cy1, S_SEAT, seat_m, puff=0.25, cut=cj))
    crease_m = S.mat("crease", (160, 160, 160), tint=True, rough=0.95)
    for side in cj:
        if side in ("west", "east"):
            x = -0.5 if side == "west" else 0.5
            g = S.box("crease", x - 0.012, max(cf, -0.5), S_SEAT - 0.012, x + 0.012, cb - 0.01, S_SEAT + 0.002, crease_m, bevel=0)
        else:
            y = -0.5 if side == "south" else 0.5
            g = S.box("crease", -0.5, y - 0.012, S_SEAT - 0.012, 0.5, y + 0.012, S_SEAT + 0.002, crease_m, bevel=0)
        g.visible_shadow = False
        parts.append(g)
    # Back, arms and wraps: rounded bands, square where they run on.
    def band(name, x0, y0, x1, y1, h, cut):
        b = S.cushion(name, x0, y0, S_PLINTH, x1, y1, h, fabric, puff=0.5, cut=cut)
        parts.append(b)
        return b
    bands = []
    if not post:
        cut = {s for s, j in (("west", west_j), ("east", east_j), ("north", back_j)) if j}
        bx0 = X0 if west_j else -0.5
        bx1 = X1 if east_j else 0.5
        bands.append(("back", band("back", bx0, 0.5 - S_BACK, bx1, Yb, S_BACK_H, cut)))
        for state, side in ((cw, "west"), (ccw, "east")):
            if state in ("a", "c"):
                w = S_ARM if state == "a" else S_BACK
                x0, x1 = (-0.5, -0.5 + w) if side == "west" else (0.5 - w, 0.5)
                y0 = Yf if front_j else -0.45
                cut2 = {"south"} if front_j else set()
                h = S_ARM_H if state == "a" else S_BACK_H - 0.004    # never the back's plane
                bands.append((state, band(side, x0, y0, x1, 0.5, h, cut2)))
        # Tufting down the back band, on the same thirds everywhere.
        for t in (-1 / 3, 0.0, 1 / 3):
            if (cw == "c" and t < -0.25) or (ccw == "c" and t > 0.25):
                continue
            parts.append(S.ellipsoid("tuft", (t, 0.5 - S_BACK / 2, S_BACK_H - 0.005), (0.022, 0.022, 0.01), tuft))
        for state, side in ((cw, "west"), (ccw, "east")):
            if state == "c":
                x = -0.5 + S_BACK / 2 if side == "west" else 0.5 - S_BACK / 2
                for t in (-1 / 3, 0.0):
                    parts.append(S.ellipsoid("tuft", (x, t, S_BACK_H - 0.005), (0.022, 0.022, 0.01), tuft))
    else:
        # The post: a round upholstered column on the corner between the back and
        # the joined side; every seat round it builds the whole post.
        jside = "west" if west_j else ("east" if east_j else None)
        if jside:
            px_ = -0.5 if jside == "west" else 0.5
            parts.append(S.cylinder("post", (px_, 0.5, S_PLINTH), (px_, 0.5, S_BACK_H - 0.06), 0.40, fabric, verts=48))
            cap = S.ellipsoid("post_cap", (px_, 0.5, S_BACK_H - 0.06), (0.40, 0.40, 0.07), fabric, segments=48)
            parts.append(cap)
            parts.append(S.ellipsoid("tuft", (px_, 0.5, S_BACK_H + 0.005), (0.03, 0.03, 0.012), tuft))
    return parts, notch


def sectional(facing, cw, ccw, back, context_ok=True):
    """Slopkea_Sectional_<facing>_<cw><ccw><back>."""
    S.reset()
    fabric = S.tinted("fabric", rough=0.95)
    parts, notch = sectional_seat(cw, ccw, back, fabric)
    root = S.group(parts)
    S.face(root, facing)
    front_j = "c" in (cw, ccw)
    state = {facing: "j" if front_j else "o", SOPP[facing]: "j" if back in ("b", "p") else "o",
             SCW[facing]: cw, SCCW[facing]: ccw}
    joined = {s for s, st in state.items() if st == "j"}
    # Every seat is framed the same way - its north and south edges at S_J -
    # whatever it is joined to. A frame that followed the seat's own joins drew
    # neighbours at different scales, and their backs and fronts missed at the
    # seams. Like vanilla furniture, tops fill the cell and the parts above or
    # below S_J show as a strip.
    name = f"Sectional_{facing}_{cw}{ccw}{back}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=S_J, bottom=S_J)
    notch_pair, context = set(), None
    if notch:
        jside = SCW[facing] if cw == "j" else SCCW[facing]
        cside = SCW[facing] if cw == "c" else SCCW[facing]
        pair = {facing, jside}
        notch_pair = {(next(p for p in pair if p in ("north", "south")), next(p for p in pair if p in ("east", "west")))}
        # Outline against the two real neighbours: the run beside us, and the seat
        # in front, which faces away from our wrapped side.
        context = {jside: os.path.join(OUT, f"Sectional_{facing}_jj.png"),
                   facing: os.path.join(OUT, f"Sectional_{SOPP[cside]}_jj.png")}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, notch=notch_pair, context=context)


# --- SÄNKA conversation pit: sunken floor and built-in seats --------------------------

PIT_D = 0.40         # how far the pit sinks below the room floor
PIT_W = 0.10         # the step-down wall, and the room floor's lip on top of it
PIT_OV = PIT_D * S.LIFT + 0.08   # framed at the room floor, a cell sees this far past its edge
PLASTER = (232, 228, 220)


def pit_floor_cell(cx, cy, joined, carpet, notch=(), ov=PIT_OV, dz=0.0):
    """One cell of the sunken floor: carpet (the stuff) at -PIT_D, and on every open
    side the step-down wall, its top the room floor's lip (plaster, untinted). At
    an inside corner the room floor pokes into the pit, so the walls turn there."""
    plaster = S.mat("plaster", PLASTER, rough=0.9)
    pile = S.mat("pile", (168, 168, 168), tint=True, rough=1.0)
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    D = PIT_D - dz                                         # neighbours sit a hair low: no shared plane
    w = PIT_W + (1.5 * dz if dz else 0.0)                  # ...and their walls a hair thinner
    parts = [S.box("carpet", tx0, ty0, -D - 0.05, tx1, ty1, -D, carpet, bevel=0)]
    for k in range(6):                                     # carpet pile: faint rows
        y = y0 + (k + 0.5) / 6
        g = S.box("pile", tx0, y - 0.004, -D - 0.002, tx1, y + 0.004, -D + 0.002, pile, bevel=0)
        g.visible_shadow = False
        parts.append(g)
    for side in open_sides:
        if side in ("north", "south"):
            yy = (y1 - w, y1) if side == "north" else (y0, y0 + w)
            parts.append(S.box("wall", tx0, yy[0], -D - 0.05, tx1, yy[1], dz, plaster, bevel=0.01,
                               bevel_sides={"top", {"north": "south", "south": "north"}[side]}))
        else:
            # Side walls stop where an end wall runs across: overlapping tops in one
            # plane shade each other black.
            xx = (x1 - w, x1) if side == "east" else (x0, x0 + w)
            sy0 = y0 + w if "south" in open_sides else ty0
            sy1 = y1 - w if "north" in open_sides else ty1
            parts.append(S.box("wall", xx[0], sy0, -D - 0.05, xx[1], sy1, dz, plaster, bevel=0.01,
                               bevel_sides={"top", {"east": "west", "west": "east"}[side]}))
    for ns, ew in notch:
        px0 = x1 - w if ew == "east" else x0
        py0 = y1 - w if ns == "north" else y0
        parts.append(S.box("corner", px0, py0, -D - 0.05, px0 + w, py0 + w, dz, plaster, bevel=0.01,
                           bevel_sides={"top", "south" if ns == "north" else "north", "west" if ew == "east" else "east"}))
    return parts


def pit_floor(i, c):
    """Slopkea_Pit_<i>_<c>: side bits i, rug corner bits c (an inside corner: both
    sides joined, the diagonal not). Every pit cell - floor and seats - is framed
    at the room floor's height, north edge and south edge alike, so they all meet
    at the same scale. The lip is the room floor, so there is no outline round
    the outside of the pit."""
    S.reset()
    carpet = S.tinted("carpet", rough=1.0)
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    pit_floor_cell(0, 0, joined, carpet, notch)
    for side in joined:
        dx, dy = OFFSET[side]
        nb = {s for s, b in BITS.items() if neighbour_bits(i, c, side) & b}
        S.shadow_only(pit_floor_cell(dx, dy, nb, carpet, ov=0, dz=-0.002))
    name = f"Pit_{i}_{c}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=0.0, bottom=0.0)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=set(BITS))


def pit_seat(facing, cw, ccw, back):
    """Slopkea_PitSeat_<facing>_<cw><ccw><back>: the sectional's seat, built in -
    no feet, sunk to the pit floor. Along its back (when free) and its arm and
    corner ends it sits against the pit wall, and the room floor's lip runs over
    those edges, so they get no outline."""
    S.reset()
    fabric = S.tinted("fabric", rough=0.95)
    plaster = S.mat("plaster", PLASTER, rough=0.9)
    parts, notch = sectional_seat(cw, ccw, back, fabric, feet=False, ov=PIT_OV)
    seat = S.group(parts, "seat")
    rims = ({"north"} if back == "" else set()) | ({"west"} if cw in "ac" else set()) | ({"east"} if ccw in "ac" else set())
    w = PIT_W
    xl = -0.5 + (w if "west" in rims else 0)
    xr = 0.5 - (w if "east" in rims else 0)
    yb = 0.5 - (w if "north" in rims else 0)
    yf = -0.5
    seat.scale = (xr - xl, yb - yf, 1)                     # the seat fits inside the walls
    seat.location = ((xl + xr) / 2, (yf + yb) / 2, -PIT_D)
    walls = []
    west_j, east_j = cw == "j", ccw == "j"
    for side in rims:
        if side == "north":
            walls.append(S.box("wall", -0.5 - (PIT_OV if west_j else 0), 0.5 - w, -PIT_D - 0.05,
                               0.5 + (PIT_OV if east_j else 0), 0.5, 0.0, plaster, bevel=0.01, bevel_sides={"top", "south"}))
        else:
            x0 = 0.5 - w if side == "east" else -0.5
            front_j = "c" in (cw, ccw)
            # An end wall stops where the back wall runs across (tops in one plane
            # would shade each other black).
            top_y = 0.5 - w if "north" in rims else 0.5 + (PIT_OV if back in ("b", "p") else 0)
            walls.append(S.box("wall", x0, -0.5 - (PIT_OV if front_j else 0), -PIT_D - 0.05, x0 + w,
                               top_y, 0.0, plaster, bevel=0.01,
                               bevel_sides={"top", "west" if side == "east" else "east"}))
    S.mark_part(walls, "G")                                # no outline on the walls (finish: ringless)
    root = S.group([seat] + walls)
    S.face(root, facing)
    front_j = "c" in (cw, ccw)
    state = {facing: "j" if front_j else "o", SOPP[facing]: "j" if back in ("b", "p") else "o",
             SCW[facing]: cw, SCCW[facing]: ccw}
    joined = {s for s, st in state.items() if st == "j"}
    turn = {"north": {"south": "south", "north": "north", "east": "east", "west": "west"}}
    rot = {"south": 0, "west": 1, "north": 2, "east": 3}[facing]
    order = ["south", "west", "north", "east"]
    def screen(model_side):                                # model frame (built facing south) to screen
        return order[(order.index(model_side) + rot) % 4]
    rim_screen = {screen(sd) for sd in rims}
    name = f"PitSeat_{facing}_{cw}{ccw}{back}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=0.0, bottom=0.0)
    notch_pair, context = set(), None
    if notch:
        jside = SCW[facing] if cw == "j" else SCCW[facing]
        cside = SCW[facing] if cw == "c" else SCCW[facing]
        pair = {facing, jside}
        notch_pair = {(next(p for p in pair if p in ("north", "south")), next(p for p in pair if p in ("east", "west")))}
        context = {jside: os.path.join(OUT, f"PitSeat_{facing}_jj.png"),
                   facing: os.path.join(OUT, f"PitSeat_{SOPP[cside]}_jj.png")}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined | rim_screen, notch=notch_pair, context=context, ringless="G")


# --- rug -------------------------------------------------------------------------------

RUG_H = 0.03
RUG_B = 0.13         # border width


def rug_cell(cx, cy, joined, field, notch=(), ov=0.04, H=RUG_H):
    """One cell of the rug: a soft pile field with a woven diamond, and a raised
    border band along the outside of the shape only, turning every inside corner.
    All of it takes the stuff, in tones."""
    border = S.mat("border", (150, 150, 150), tint=True, rough=1.0)
    motif = S.mat("motif", (248, 248, 248), tint=True, rough=1.0)
    line = S.mat("line", (236, 236, 236), tint=True, rough=1.0)
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    b = RUG_B
    parts = [S.box("field", tx0, ty0, 0, tx1, ty1, H, field, bevel=0.008,
                   bevel_sides={"top"} | open_sides)]
    # The diamond: a raised inlay, and its hollow centre.
    d = S.box("motif", -0.16, -0.16, H - 0.002, 0.16, 0.16, H + 0.004, motif, bevel=0.003)
    d.location = (cx, cy, 0)
    d.rotation_euler = (0, 0, math.radians(45))
    for v in d.data.vertices:
        v.co.x -= cx; v.co.y -= cy
    parts.append(d)
    h = S.box("motif_in", -0.08, -0.08, H - 0.001, 0.08, 0.08, H + 0.0055, field, bevel=0.002)
    h.location = (cx, cy, 0)
    h.rotation_euler = (0, 0, math.radians(45))
    for v in h.data.vertices:
        v.co.x -= cx; v.co.y -= cy
    parts.append(h)
    def band(bx0, by0, bx1, by1):
        parts.append(S.box("border", bx0, by0, 0, bx1, by1, H + 0.008, border, bevel=0.006, bevel_sides={"top"}))
    ln = 0.014                                            # the light line inside the border
    def inner(lx0, ly0, lx1, ly1):
        g = S.box("line", lx0, ly0, H + 0.006, lx1, ly1, H + 0.0095, line, bevel=0)
        g.visible_shadow = False
        parts.append(g)
    for side in open_sides:
        if side == "north":
            band(tx0, y1 - b, tx1, y1)
        elif side == "south":
            band(tx0, y0, tx1, y0 + b)
        elif side == "west":
            band(x0, ty0 if "south" in joined else y0 + b, x0 + b, ty1 if "north" in joined else y1 - b)
        else:
            band(x1 - b, ty0 if "south" in joined else y0 + b, x1, ty1 if "north" in joined else y1 - b)
    for ns, ew in notch:
        bx0 = x1 - b if ew == "east" else x0
        by0 = y1 - b if ns == "north" else y0
        band(bx0, by0, bx0 + b, by0 + b)
    # The line runs along the border's inner edge, turning with it.
    lx0 = x0 + b - ln if "west" in open_sides else tx0
    lx1 = x1 - b + ln if "east" in open_sides else tx1
    ly0 = y0 + b - ln if "south" in open_sides else ty0
    ly1 = y1 - b + ln if "north" in open_sides else ty1
    if "north" in open_sides:
        inner(lx0, y1 - b, lx1, y1 - b + ln)
    if "south" in open_sides:
        inner(lx0, y0 + b - ln, lx1, y0 + b)
    if "west" in open_sides:
        inner(x0 + b - ln, ly0, x0 + b, ly1)
    if "east" in open_sides:
        inner(x1 - b, ly0, x1 - b + ln, ly1)
    for ns, ew in notch:                                  # round an inside corner's border block
        cx_ = x1 - b if ew == "east" else x0 + b - ln
        cy_ = y1 - b if ns == "north" else y0 + b - ln
        ex = x1 + ov if ew == "east" else x0 - ov
        ey = y1 + ov if ns == "north" else y0 - ov
        inner(min(cx_, ex), cy_, max(cx_ + ln, ex), cy_ + ln)
        inner(cx_, min(cy_, ey), cx_ + ln, max(cy_ + ln, ey))
    return parts


def rug(i, c):
    """Slopkea_Rug_<i>_<c> (rug corner bits, as the pit floor). Flat: framed
    straight down onto its top, every cell alike."""
    S.reset()
    field = S.mat("field", (200, 200, 200), tint=True, rough=1.0)     # the hand-drawn rug's tones
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    rug_cell(0, 0, joined, field, notch)
    name = f"Rug_{i}_{c}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=RUG_H, bottom=RUG_H)
    context = None
    if c:
        context = {side: os.path.join(OUT, f"Rug_{neighbour_bits(i, c, side)}_0.png") for side in joined}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, notch=notch, context=context, ring=4)


# --- storage: KALLAX cube shelf and wardrobe ------------------------------------------

UNIT_H = {"Shelf": 0.80, "Wardrobe": 1.10}
UNIT_STRIP = 0.43    # how far down the front shows, as a strip along the screen-bottom edge
UNIT_EDGE = 0.03     # an open side stands this far in from the cell's edge


def storage_unit(kind, cw, ccw, wood):
    """Built facing south (front -y). cw is its west side, ccw its east: o(pen) or
    j(oined to the next unit of the run, sharing a wall). The top fills the cell
    and a crown along its front edge says which way it faces from any side."""
    H = UNIT_H[kind]
    steel = S.mat("steel", STEEL, rough=0.35, metal=0.6)
    cubby = S.mat("cubby", (150, 150, 150), tint=True, rough=0.9)
    wj, ej = cw == "j", ccw == "j"
    ov = 0.05
    X0 = -0.5 - ov if wj else -0.5 + UNIT_EDGE
    X1 = 0.5 + ov if ej else 0.5 - UNIT_EDGE
    Y0, Y1 = -0.5 + UNIT_EDGE, 0.5 - UNIT_EDGE
    sides = {"top", "south", "north"} | (set() if wj else {"west"}) | (set() if ej else {"east"})
    parts = []
    if kind == "Shelf":
        t = 0.05
        parts.append(S.box("back", X0, Y1 - 0.03, 0, X1, Y1, H - t, wood, bevel=0.008, bevel_sides=sides - {"south", "top"}))
        for z0, z1 in ((0, 0.06), (H / 2 - t / 2, H / 2 + t / 2), (H - t, H)):
            parts.append(S.box("board", X0, Y0, z0, X1, Y1, z1, wood, bevel=0.008, bevel_sides=sides))
        for side, open_ in (("west", not wj), ("east", not ej)):
            w = 0.06 if open_ else 0.03
            x = (-0.5 + UNIT_EDGE if side == "west" else 0.5 - UNIT_EDGE - w) if open_ else \
                (-0.5 if side == "west" else 0.5 - w)
            # Under the top board: two tops in one plane would shade each other black.
            parts.append(S.box("side", x, Y0, 0, x + w, Y1, H - t, wood, bevel=0.008,
                               bevel_sides={"south", "north", side} if open_ else set()))
        # Inside the cubes: a darker, still stuff-tinted lining.
        for z0, z1 in ((0.06, H / 2 - t / 2), (H / 2 + t / 2, H - t)):
            parts.append(S.box("lining", -0.5 + 0.06, Y1 - 0.031, z0, 0.5 - 0.06, Y1 - 0.03, z1, cubby, bevel=0))
    else:
        parts.append(S.box("carcass", X0, Y0 + 0.02, 0.04, X1, Y1, H, wood, bevel=0.01, bevel_sides=sides))
        parts.append(S.box("plinth", X0 + (0 if wj else 0.02), Y0 + 0.04, 0, X1 - (0 if ej else 0.02), Y1 - 0.02, 0.05,
                           S.mat("plinth", (120, 120, 120), tint=True), bevel=0))
        # Two doors, a hair proud, with a gap down the middle and at each cell edge.
        for dx0, dx1 in ((-0.5 + 0.03, -0.006), (0.006, 0.5 - 0.03)):
            parts.append(S.box("door", dx0, Y0 + 0.004, 0.07, dx1, Y0 + 0.022, H - 0.05, wood, bevel=0.006))
        for kx in (-0.06, 0.06):
            parts.append(S.ellipsoid("knob", (kx, Y0 + 0.003, H - 0.22), (0.02, 0.004, 0.02), steel))
    # The crown: a moulding along the top's front edge.
    crown_m = S.mat("crown", (252, 252, 252), tint=True, rough=0.5)        # lighter: the front edge
    parts.append(S.box("crown", X0, Y0, H - 0.03, X1, Y0 + 0.05, H + 0.002, crown_m, bevel=0.008,
                       bevel_sides={"top", "south"}))
    return parts


def storage(kind, facing, cw, ccw):
    """Slopkea_<kind>_<facing>_<cw><ccw>. Framed from the top at the north edge
    down to UNIT_STRIP below it at an open south edge (the front, or back, or side
    shows as a strip), or to the top again where the south edge is joined."""
    S.reset()
    wood = S.tinted("wood", rough=0.6)
    root = S.group(storage_unit(kind, cw, ccw, wood))
    S.face(root, facing)
    joined = {s for s, st in ((SCW[facing], cw), (SCCW[facing], ccw)) if st == "j"}
    H = UNIT_H[kind]
    name = f"{kind}_{facing}_{cw}{ccw}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=H + 0.002, bottom=H + 0.002 if "south" in joined else H - UNIT_STRIP)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined)


# --- kitchen: counters, tall units and wall cabinets ------------------------------------

K_COUNTER = ("Cabinet", "Sink", "Hob")
K_TALL = ("Hutch", "Oven", "Fridge")
K_H = {"counter": 0.46, "tall": 1.10, "WallCab": 1.40}
K_STRIP = {"counter": 0.27, "tall": UNIT_STRIP, "WallCab": 0.30}   # how far down an open south side shows
STONE = (218, 215, 208)
K_PLATE, K_BURNER = (108, 110, 114), (40, 40, 42)
K_STEEL, K_STEEL_LIT, K_STEEL_DARK = (172, 180, 188), (214, 220, 226), (104, 110, 118)
K_COLD = (120, 190, 230)


def kitchen_unit(module, cw, ccw, back, wood):
    """One kitchen module, built facing south (front -y): cw is its west side, ccw
    its east, o(pen) or j(oined to the next module of the run); back = against a
    wall, so it runs flush to it. Carcass, doors and plinth take the stuff; the
    worktop is stone and the fittings steel."""
    stone = S.mat("stone", STONE, rough=0.45)
    # RimWorld's metal is painted, not chrome: matte, no glare, read by tone alone.
    steel = S.mat("steel", K_STEEL, rough=0.9)
    steel_dark = S.mat("steel_dark", K_STEEL_DARK, rough=0.9)
    plinth_m = S.mat("plinth", (110, 110, 110), tint=True, rough=0.8)
    wj, ej = cw == "j", ccw == "j"
    # Framed at its top, a unit looks past a joined edge by (top - lowest top
    # surface) x tilt: the hutch's worktop sits far below its shelving, so its
    # run carries on that much further.
    ov = (K_H["tall"] - K_H["counter"]) * S.LIFT + 0.08 if module == "Hutch" else 0.05
    E = UNIT_EDGE
    X0 = -0.5 - ov if wj else -0.5 + E
    X1 = 0.5 + ov if ej else 0.5 - E
    Y0 = -0.5 + E
    Y1 = 0.5 + 0.05 if back else 0.5 - E                   # flush to the wall (the long run-on is for sides)
    tall = module in K_TALL
    H = K_H["tall"] if tall else K_H["counter"]
    Hc = K_H["counter"]                                    # the counter height (hutch worktop too)
    side_bev = ({"west"} if not wj else set()) | ({"east"} if not ej else set()) | ({"north"} if not back else set())
    parts = []

    def doors(z0, z1, handles=True):
        """Door fronts every half cell (the same on a cell boundary as inside one)."""
        for dx0, dx1 in ((-0.5 + (0.006 if wj else E + 0.006), -0.006), (0.006, 0.5 - (0.006 if ej else E + 0.006))):
            parts.append(S.box("door", dx0, Y0, z0, dx1, Y0 + 0.02, z1, wood, bevel=0.005))
            if handles:
                hx = dx1 - 0.06 if dx0 < 0 else dx0 + 0.06
                parts.append(S.box("handle", hx - 0.008, Y0 - 0.003, z1 - 0.14, hx + 0.008, Y0 + 0.002, z1 - 0.04,
                                   steel_dark, bevel=0.003))

    body_top = Hc - 0.04 if (not tall or module == "Hutch") else H
    parts.append(S.box("plinth", X0 + (0 if wj else 0.02), Y0 + 0.05, 0, X1 - (0 if ej else 0.02), Y1, 0.06, plinth_m, bevel=0))
    # The carcass comes out nearly flush with the door fronts, so in a side view
    # the front is one straight edge, not doors and the gaps between them.
    parts.append(S.box("carcass", X0, Y0 + 0.004, 0.06, X1, Y1, body_top, wood, bevel=0.008,
                       bevel_sides=side_bev | ({"top"} if tall and module != "Hutch" else set())))
    if not tall or module == "Hutch":
        doors(0.08, Hc - 0.06)
        # The worktop: stone, a hair over the front; the sink's is cut round its basin.
        wt = lambda x0, y0, x1, y1: parts.append(S.box("worktop", x0, y0, Hc - 0.04, x1, y1, Hc, stone, bevel=0.006,
                                                    bevel_sides={"top", "south"} | side_bev))
        # The sink and hob fittings are painted on by hand afterwards (kitchen_paint):
        # the 3D gives the counter, the worktop's light and the outline; the 2D gives
        # vanilla's flat, bold stove and sink. The worktop is flagged for that pass.
        wt(X0, Y0 - 0.012, X1, Y1)
        S.mark_part([o for o in parts if o.name.startswith("worktop")], "G")
        if module == "Hutch":
            # Upper shelving at the back; plates on the worktop in front of it.
            U = 0.36
            parts.append(S.box("upper", X0, Y1 - U, Hc, X1, Y1, H, wood, bevel=0.008, bevel_sides=side_bev | {"top", "south"}))
            # End cheeks at the open ends of a run, full height and full depth, so the
            # niche is framed and the unit reads as one box from every side.
            for side, open_ in (("west", not wj), ("east", not ej)):
                if open_:
                    # A hair outside the carcass and shelving: their end faces would
                    # share its plane and shade it black.
                    cx0 = X0 - 0.003 if side == "west" else X1 - 0.037
                    cheek = S.box("cheek", cx0, Y0 - 0.012, Hc - 0.04, cx0 + 0.04, Y1, H, wood, bevel=0.006,
                                  bevel_sides={"top", "south", side})
                    # It casts no shadow on the worktop: the next cell of a run can't
                    # know it is there, and the worktop would change tone at the seam.
                    cheek.visible_shadow = False
                    parts.append(cheek)
            china = S.mat("china", (246, 246, 242), rough=0.3)
            rim = S.mat("china_rim", (196, 196, 190), rough=0.3)
            # The same spots in every cell, and only this cell's: a plate past a
            # joined edge would show twice, once here and once in its own cell.
            xs = (-0.30, 0.0, 0.30)
            for x in xs:
                parts.append(S.cylinder("plate", (x, -0.17, Hc), (x, -0.17, Hc + 0.012), 0.085, rim, verts=32))
                parts.append(S.cylinder("plate_in", (x, -0.17, Hc + 0.012), (x, -0.17, Hc + 0.014), 0.058, china, verts=32))
    elif module == "Oven":
        doors(0.08, 0.40)
        parts.append(S.box("fascia", -0.36, Y0 - 0.001, 0.46, 0.36, Y0 + 0.02, H - 0.08, steel, bevel=0.004))
        parts.append(S.box("glass", -0.28, Y0 - 0.003, 0.52, 0.28, Y0 + 0.0, H - 0.22, S.mat("glass", K_BURNER, rough=0.15), bevel=0.002))
        parts.append(S.cylinder("bar", (-0.24, Y0 - 0.002, H - 0.14), (0.24, Y0 - 0.002, H - 0.14), 0.007, steel_dark, verts=12))
        parts.append(S.box("controls", -0.30, Y0 - 0.003, H - 0.075, 0.30, Y0 + 0.01, H - 0.035, steel_dark, bevel=0.002))
    else:                                                  # Fridge
        parts.append(S.box("door", -0.5 + (0.006 if wj else E + 0.006), Y0, 0.08,
                           0.5 - (0.006 if ej else E + 0.006), Y0 + 0.02, H - 0.03, wood, bevel=0.008))
        parts.append(S.box("handle", 0.33, Y0 - 0.003, 0.55, 0.35, Y0 + 0.002, H - 0.12, steel_dark, bevel=0.002))
        cold = S.mat("cold", K_COLD, rough=0.3)
        parts.append(S.ellipsoid("light", (-0.36, Y0 - 0.002, H - 0.10), (0.018, 0.006, 0.018), cold))
        for k in range(3):                                 # the vent grille at the back of the top
            y = 0.30 + k * 0.045
            parts.append(S.box("vent", -0.22, y, H - 0.002, 0.22, y + 0.02, H + 0.002, steel_dark, bevel=0))
    return parts


def wall_cabinets(cw, ccw, back, wood):
    """The wall cabinets: a run of cabinets hung over the back of a counter, built
    facing south. Drawn as an overlay: only the cabinets, the counter shows round
    them."""
    wj, ej = cw == "j", ccw == "j"
    ov = 0.05
    X0 = -0.5 - ov if wj else -0.5 + 0.02
    X1 = 0.5 + ov if ej else 0.5 - 0.02
    Y1 = 0.5 + ov if back else 0.5 - 0.02
    H = K_H["WallCab"]
    D = 0.30
    parts = [S.box("wallcab", X0, Y1 - D + 0.02, H - 0.40, X1, Y1, H, wood, bevel=0.008,
                   bevel_sides={"top", "south"} | ({"west"} if not wj else set()) | ({"east"} if not ej else set()))]
    for dx0, dx1 in ((-0.5 + 0.006 if wj else -0.5 + 0.026, -0.006), (0.006, 0.5 - 0.006 if ej else 0.5 - 0.026)):
        parts.append(S.box("door", dx0, Y1 - D, H - 0.38, dx1, Y1 - D + 0.02, H - 0.02, wood, bevel=0.005))
    return parts


def kitchen(module, facing, cw, ccw, back):
    """Slopkea_<module>_<facing>_<cw><ccw>[b]. Framed like the storage: the top at
    the north edge, down K_STRIP at an open south edge. Every module of a kind
    (counters, tall units) shares one frame, so a run lines up."""
    S.reset()
    wood = S.tinted("wood", rough=0.6)
    if module == "WallCab":
        parts, kind = wall_cabinets(cw, ccw, back, wood), "WallCab"
    else:
        parts, kind = kitchen_unit(module, cw, ccw, back, wood), ("tall" if module in K_TALL else "counter")
    root = S.group(parts)
    S.face(root, facing)
    joined = {s for s, st in ((SCW[facing], cw), (SCCW[facing], ccw)) if st == "j"} | ({SOPP[facing]} if back else set())
    H = K_H[kind] + 0.025
    # A hutch facing north shows its worktop's front at the north edge: frame it
    # there, so that edge is the worktop's and not air above it.
    top = K_H["counter"] + 0.025 if (module == "Hutch" and facing == "north") else H
    bottom = H if "south" in joined else H - K_STRIP[kind]
    if module == "Hutch":
        # A hutch run joins across its north/south edges (facing east or west) at
        # its worktop: the plates and worktop then meet exactly, and the tall
        # shelving carries on past the edge to fill the rest.
        J = K_H["counter"] + 0.025
        top = J if "north" in joined else top
        bottom = J if "south" in joined else bottom
    name = f"{module}_{facing}_{cw}{ccw}{'b' if back else ''}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=top, bottom=bottom)
    paint = (lambda rgb, parts_, k: kitchen_paint(rgb, parts_, module, facing)) if module in ("Sink", "Hob") else None
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, paint2d=paint)


def kitchen_paint(rgb, parts, module, facing):
    """The hybrid: the hand-drawn sink or hob (Source/Art/draw_kitchen.fitting,
    the art measured against vanilla's stove) painted onto the rendered worktop,
    placed and sized by where the worktop actually lands on screen."""
    from PIL import Image
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art"))
    import draw_kitchen
    from slopkea_draw import Canvas
    bb = parts["G"].getbbox()
    if not bb:
        return rgb
    W, H = rgb.size
    top = (bb[0] / W, bb[1] / H, bb[2] / W, bb[3] / H)
    cv = Canvas()
    draw_kitchen.fitting(cv, module, top, facing)
    layer = cv.img.resize(rgb.size, Image.LANCZOS)
    out = rgb.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


# --- SÄNKA lounge pit (build 0.9.42): modelled after the owner's reference ------------
#
# Three levels: the room floor's wood frame round the outside (z 0, outlined); a wood
# platform the seats sit on, along the pit's edge (z L2_PLAT); and the sunken carpet
# well in the middle (z -L2_D), a step down from the platform. Cushions are separate
# per seat, chunky and tufted, with wood showing in the gaps. Wood is a fixed colour;
# the carpet and the cushions take the stuff. Every pit cell is framed at the room
# floor (z 0), north and south edge alike, so floor and seats meet at the same scale.

L2_D = 0.36          # the carpet well, below the room floor
L2_PLAT = -0.10      # the seat platform
L2_W = 0.13          # the frame: the room floor's edge round the pit
L2_FRONT = 0.18      # how far the platform stands back from a seat cell's front edge
L2_OV = L2_D * S.LIFT + 0.08
L2_WOOD_TOP, L2_WOOD, L2_WOOD_DARK = (172, 116, 70), (140, 92, 52), (96, 60, 32)
L2_LEDGE = 0.09      # the wood ledge round the carpet, at the seat platform height


def _wood(name, col):
    return S.mat(name, col, rough=0.7, wave=(18, tuple(int(v * 0.86) for v in col)))


def pit2_floor_cell(cx, cy, joined, carpet, notch=(), ov=L2_OV, dz=0.0):
    """The carpet well and, on every open side, the frame (its top the room floor)
    and the wood wall dropping to the carpet; at an inside corner the frame turns."""
    top = _wood("frame", L2_WOOD_TOP)
    wall = _wood("wall", L2_WOOD)
    border = S.mat("carpet_border", (178, 178, 178), tint=True, rough=1.0)
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    D = L2_D - dz
    w = L2_W + (1.5 * dz if dz else 0.0)
    parts = [S.box("carpet", tx0, ty0, -D - 0.05, tx1, ty1, -D, carpet, bevel=0)]
    ledge = _wood("ledge", L2_WOOD)
    face = _wood("face", L2_WOOD_DARK)
    lw = L2_LEDGE + (1.5 * dz if dz else 0.0)
    zl = L2_PLAT + dz
    # Inside the frame, a wood ledge at the seat platform's height, its dark face
    # the step down to the carpet: the level the seats sit on, all round the pit.
    for side in open_sides:
        if side in ("north", "south"):
            yy = (y1 - w - lw, y1 - w) if side == "north" else (y0 + w, y0 + w + lw)
            parts.append(S.box("ledge", tx0, yy[0], -D - 0.05, tx1, yy[1], zl, ledge, bevel=0.008,
                               bevel_sides={"top", {"north": "south", "south": "north"}[side]}))
            fy = yy[0] - 0.004 if side == "north" else yy[1] - 0.002
            parts.append(S.box("ledge_face", tx0, fy, -D - 0.05, tx1, fy + 0.006, zl - 0.012, face, bevel=0))
        else:
            xx = (x1 - w - lw, x1 - w) if side == "east" else (x0 + w, x0 + w + lw)
            sy0 = y0 + w + lw if "south" in open_sides else ty0
            sy1 = y1 - w - lw if "north" in open_sides else ty1
            parts.append(S.box("ledge", xx[0], sy0, -D - 0.05, xx[1], sy1, zl, ledge, bevel=0.008,
                               bevel_sides={"top", {"east": "west", "west": "east"}[side]}))
    for ns, ew in notch:                                  # the ledge turns an inside corner too
        cx0 = x1 - w - lw if ew == "east" else x0
        cx1 = x1 if ew == "east" else x0 + w + lw
        cy0 = y1 - w - lw if ns == "north" else y0
        cy1 = y1 if ns == "north" else y0 + w + lw
        parts.append(S.box("ledge_corner", cx0, cy0, -D - 0.05, cx1, cy1, zl - 0.001, ledge, bevel=0))
    for side in open_sides:
        if side in ("north", "south"):
            yy = (y1 - w, y1) if side == "north" else (y0, y0 + w)
            parts.append(S.box("wall", tx0, yy[0], -D - 0.05, tx1, yy[1], dz - 0.03, wall, bevel=0))
            parts.append(S.box("frame", tx0, yy[0], dz - 0.03, tx1, yy[1], dz, top, bevel=0.008,
                               bevel_sides={"top", {"north": "south", "south": "north"}[side]}))
        else:
            xx = (x1 - w, x1) if side == "east" else (x0, x0 + w)
            sy0 = y0 + w if "south" in open_sides else ty0
            sy1 = y1 - w if "north" in open_sides else ty1
            parts.append(S.box("wall", xx[0], sy0, -D - 0.05, xx[1], sy1, dz - 0.03, wall, bevel=0))
            parts.append(S.box("frame", xx[0], sy0, dz - 0.03, xx[1], sy1, dz, top, bevel=0.008,
                               bevel_sides={"top", {"east": "west", "west": "east"}[side]}))
    for ns, ew in notch:
        px0 = x1 - w if ew == "east" else x0
        py0 = y1 - w if ns == "north" else y0
        parts.append(S.box("corner_wall", px0, py0, -D - 0.05, px0 + w, py0 + w, dz - 0.03, wall, bevel=0))
        parts.append(S.box("corner", px0, py0, dz - 0.03, px0 + w, py0 + w, dz, top, bevel=0.008,
                           bevel_sides={"top", "south" if ns == "north" else "north", "west" if ew == "east" else "east"}))
    return parts


def pit2_floor(i, c):
    S.reset()
    carpet = S.mat("carpet", (214, 214, 214), tint=True, rough=1.0, noise=(240, (192, 192, 192)))
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    pit2_floor_cell(0, 0, joined, carpet, notch)
    for side in joined:
        dx, dy = OFFSET[side]
        nb = {s for s, b in BITS.items() if neighbour_bits(i, c, side) & b}
        S.shadow_only(pit2_floor_cell(dx, dy, nb, carpet, ov=0, dz=-0.002))
    name = f"Pit_{i}_{c}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=0.0, bottom=0.0)
    context = None
    if c:
        context = {side: os.path.join(OUT, f"Pit_{neighbour_bits(i, c, side)}_0.png") for side in joined}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, notch=notch, context=context)


def _tufts(parts, pts, z, mat):
    """Buttons pulling the cushion in: a dark dimple and four little creases."""
    for (x, y) in pts:
        parts.append(S.ellipsoid("button", (x, y, z - 0.003), (0.024, 0.024, 0.01), mat))
        for k in range(4):
            a = math.radians(45 + 90 * k)
            cr = S.ellipsoid("crease", (x + 0.042 * math.cos(a), y + 0.042 * math.sin(a), z - 0.006),
                             (0.034, 0.006, 0.006), mat)
            cr.rotation_euler = (0, 0, a)
            parts.append(cr)


def pit2_seat_parts(cw, ccw, back, fabric):
    """One seat, built facing south (front -y): cw is its west end, ccw its east."""
    wood_top, wood, wood_dark = _wood("frame", L2_WOOD_TOP), _wood("platform", L2_WOOD), _wood("face", L2_WOOD_DARK)
    tuft = S.mat("tuft", (96, 96, 96), tint=True, rough=0.95)
    post = back == "p"
    front_j = "c" in (cw, ccw)
    west_j, east_j = cw == "j", ccw == "j"
    back_j = back in ("b", "p")
    rims = ({"north"} if back == "" else set()) | ({"west"} if cw in "ac" else set()) | ({"east"} if ccw in "ac" else set())
    ov, w, G = L2_OV, L2_W, 0.012
    parts = []
    # The frame (room floor's edge) and its wall on the rim sides.
    for side in rims:
        if side == "north":
            xa, xb = -0.5 - (ov if west_j else 0), 0.5 + (ov if east_j else 0)
            parts.append(S.box("wall", xa, 0.5 - w, -L2_D - 0.05, xb, 0.5, -0.03, wood, bevel=0))
            parts.append(S.box("frame", xa, 0.5 - w, -0.03, xb, 0.5, 0.0, wood_top, bevel=0.008, bevel_sides={"top", "south"}))
        else:
            x0 = 0.5 - w if side == "east" else -0.5
            ya = -0.5 - (ov if front_j else 0)
            yb = 0.5 - w if "north" in rims else 0.5 + (ov if back_j else 0)
            parts.append(S.box("wall", x0, ya, -L2_D - 0.05, x0 + w, yb, -0.03, wood, bevel=0))
            parts.append(S.box("frame", x0, ya, -0.03, x0 + w, yb, 0.0, wood_top, bevel=0.008,
                               bevel_sides={"top", "west" if side == "east" else "east"}))
    # The platform the seat sits on: its front a wood step down to the carpet.
    X0 = -0.5 + w if "west" in rims else -0.5 - (ov if west_j else 0)
    X1 = 0.5 - w if "east" in rims else 0.5 + (ov if east_j else 0)
    Yb = 0.5 - w if "north" in rims else 0.5 + (ov if back_j else 0)
    Yf = -0.5 - ov if (front_j or post) else -0.5 + L2_FRONT
    parts.append(S.box("platform", X0, Yf, -L2_D - 0.05, X1, Yb, L2_PLAT, wood, bevel=0.01,
                       bevel_sides=({"top", "south"} if not (front_j or post) else set())))
    if not (front_j or post):                             # its front: a darker face, the step down
        parts.append(S.box("platform_face", X0, Yf - 0.004, -L2_D - 0.05, X1, Yf + 0.002, L2_PLAT - 0.012,
                           wood_dark, bevel=0))
    # Cushions: one set per seat, a gap to the next seat's.
    a0 = -0.5 + w + 0.01 if "west" in rims else -0.5 + G
    a1 = 0.5 - w - 0.01 if "east" in rims else 0.5 - G
    fb = Yb - 0.01 if "north" in rims else 0.5 - G
    ff = -0.5 + G if (front_j or post) else -0.5 + L2_FRONT + 0.015
    zc = L2_PLAT
    BACK, ARM = 0.27, 0.15
    if post:
        parts.append(S.cushion("seat", a0, ff, zc, a1, fb, zc + 0.13, fabric, puff=0.45))
        _tufts(parts, [(x, y) for x in (-0.18, 0.18) for y in (-0.18, 0.18)], zc + 0.13, tuft)
        jside = "west" if west_j else ("east" if east_j else None)
        if jside:
            px_ = -0.5 if jside == "west" else 0.5
            parts.append(S.cylinder("post", (px_, 0.5, zc), (px_, 0.5, zc + 0.16), 0.40, fabric, verts=48))
            parts.append(S.ellipsoid("post_cap", (px_, 0.5, zc + 0.16), (0.40, 0.40, 0.07), fabric, segments=48))
            _tufts(parts, [(px_, 0.5)], zc + 0.23, tuft)
        return parts, rims
    s0, s1 = a0, a1
    for state, side in ((cw, "west"), (ccw, "east")):
        if state == "a":
            xa, xb = (a0, a0 + ARM) if side == "west" else (a1 - ARM, a1)
            parts.append(S.cushion("arm", xa, ff, zc, xb, fb, zc + 0.22, fabric, puff=0.6))
            _tufts(parts, [((xa + xb) / 2, y) for y in (ff + 0.25 * (fb - ff), ff + 0.7 * (fb - ff))], zc + 0.22, tuft)
            s0, s1 = (xb + G, s1) if side == "west" else (s0, xa - G)
    bx0, bx1 = s0, s1
    for state, side in ((cw, "west"), (ccw, "east")):
        if state == "c":
            xa, xb = (a0, a0 + BACK) if side == "west" else (a1 - BACK, a1)
            parts.append(S.cushion("wrap", xa, ff, zc, xb, fb, zc + 0.315, fabric, puff=0.55))
            _tufts(parts, [((xa + xb) / 2, y) for y in (ff + 0.3 * (fb - ff), ff + 0.62 * (fb - ff))], zc + 0.315, tuft)
            bx0, bx1 = (xb - 0.05, bx1) if side == "west" else (bx0, xa + 0.05)
            s0, s1 = (xb + G, s1) if side == "west" else (s0, xa - G)
    parts.append(S.cushion("back", bx0, fb - BACK, zc, bx1, fb, zc + 0.32, fabric, puff=0.55))
    _tufts(parts, [(x, fb - BACK / 2) for x in (-0.28, 0.0, 0.28) if s0 + 0.05 < x < s1 - 0.05], zc + 0.32, tuft)
    sf1 = fb - BACK - G
    parts.append(S.cushion("seat", s0, ff, zc, s1, sf1, zc + 0.16, fabric, puff=0.55))
    _tufts(parts, [(x, y) for x in (-0.17, 0.17) for y in (ff + 0.3 * (sf1 - ff), ff + 0.72 * (sf1 - ff))
                   if s0 + 0.05 < x < s1 - 0.05], zc + 0.16, tuft)
    return parts, rims


def pit2_seat(facing, cw, ccw, back):
    S.reset()
    fabric = S.tinted("fabric", rough=0.95)
    parts, rims = pit2_seat_parts(cw, ccw, back, fabric)
    # Only the frame - the outside of the pit - is outlined: cushions and platform
    # are flagged so finish() keeps the ring off them.
    S.mark_part([o for o in parts if not o.name.startswith("frame")], "G")
    root = S.group(parts)
    S.face(root, facing)
    order = ["south", "west", "north", "east"]
    rot = {"south": 0, "west": 1, "north": 2, "east": 3}[facing]
    rim_screen = {order[(order.index(sd) + rot) % 4] for sd in rims}
    name = f"PitSeat_{facing}_{cw}{ccw}{back}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=0.0, bottom=0.0)
    # Only the outside of the pit is outlined: every side but the rims counts as joined.
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=set(BITS) - rim_screen, ringless="G", ring_only=rim_screen)


# --- dining table: the 16 join variants --------------------------------------------

BITS = {"north": 1, "east": 2, "south": 4, "west": 8}
OFFSET = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}


def table_cell(cx, cy, joined, wood, ov=0.03, H=0.42, **kw):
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
    for k in range(4):                                     # plank seams, as shallow grooves
        y = row_y(y1, 1 - (k + 1) * 0.2, H, 0.0, H)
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


def desk_cell(cx, cy, joined, top_mat, ov=0.03, H=0.40, **kw):
    """One cell of the LINNMON-style desk: a smooth slab with a rounded edge band
    round the outside of the shape, slim round steel legs (untinted) at outside
    corners only. Cut square where it joins the next."""
    parts = []
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    parts.append(S.box("top", tx0, ty0, H - 0.035, tx1, ty1, H, top_mat, bevel=0.012,
                       bevel_sides=open_sides | {"top", "bottom"} if open_sides else {"top"}))
    steel = S.mat("steel", STEEL, rough=0.35, metal=0.6)
    for ns in ("north", "south"):
        for ew in ("east", "west"):
            if ns in open_sides and ew in open_sides:
                lx = x1 - 0.07 if ew == "east" else x0 + 0.07
                ly = y1 - 0.07 if ns == "north" else y0 + 0.07
                parts.append(S.cylinder("leg", (lx, ly, 0), (lx, ly, H - 0.035), 0.025, steel, verts=16))
    return parts


def row_y(y1, frac, t, b, h):
    """World y for a line at height h that must land on screen row `frac` (of a
    cell, from the top) in a tile framed from its north edge at height t down to
    its south edge at height b - the row it has in a tile framed t = b = h. Tiles
    with an open side are framed taller and squeezed, so a groove, plank or furrow
    placed this way still lines up with the next cell's."""
    tan = S.LIFT
    return y1 - (frac * (1 + (t - b) * tan) - (t - h) * tan)


def planter_cell(cx, cy, joined, wood, ov=0.03, H=0.30, notch=(), **kw):
    """One cell of the raised bed: timber walls (the stuff) round the outside of
    the dragged shape only, so the soil is one bed; at an inside corner a post
    turns the rim. Soil, furrows and seedlings are untinted."""
    soil_m = S.mat("soil", SOIL, rough=1.0)
    furrow_m = S.mat("furrow", SOIL_DARK, rough=1.0)
    leaf = S.mat("leaf", LEAF, rough=0.8)
    hs = H - SOIL_DROP
    open_sides = set(BITS) - joined
    x0, x1, y0, y1 = cx - 0.5, cx + 0.5, cy - 0.5, cy + 0.5
    tx0, tx1 = x0 - (ov if "west" in joined else 0), x1 + (ov if "east" in joined else 0)
    ty0, ty1 = y0 - (ov if "south" in joined else 0), y1 + (ov if "north" in joined else 0)
    r = 0.09
    # The soil stops just inside the walls: a face shared with them would shadow it black.
    e = 0.02
    parts = [S.box("soil", tx0 if "west" in joined else x0 + e, ty0 if "south" in joined else y0 + e, 0.0,
                   tx1 if "east" in joined else x1 - e, ty1 if "north" in joined else y1 - e, hs, soil_m, bevel=0)]
    for side in open_sides:
        if side in ("north", "south"):
            yy = (y1 - r, y1) if side == "north" else (y0, y0 + r)
            parts.append(S.box("wall", tx0, yy[0], 0, tx1, yy[1], H, wood, bevel=0.012,
                               bevel_sides={"top", side} | (open_sides & {"east", "west"})))
        else:
            xx = (x1 - r, x1) if side == "east" else (x0, x0 + r)
            parts.append(S.box("wall", xx[0], ty0, 0, xx[1], ty1, H, wood, bevel=0.012,
                               bevel_sides={"top", side} | (open_sides & {"north", "south"})))
    for ns, ew in notch:                                   # the rim turns the inside corner
        px0 = x1 - r if ew == "east" else x0
        py0 = y1 - r if ns == "north" else y0
        parts.append(S.box("post", px0, py0, 0, px0 + r, py0 + r, H, wood, bevel=0.012, bevel_sides={"top"}))
    # Furrows on fixed rows, and seedlings on them, kept clear of the rim.
    t, b = H, 0.0                      # every cell is framed floor-to-top (shape())
    fx0 = tx0 if "west" in joined else x0 + r
    fx1 = tx1 if "east" in joined else x1 - r
    for k in range(3):
        frac = 0.20 + k * 0.30
        y = row_y(y1, frac, t, b, hs)
        if not (y0 + (r if "south" in open_sides else 0) + 0.03 < y < y1 - (r if "north" in open_sides else 0) - 0.03):
            continue
        f = S.box("furrow", fx0, y - 0.025, hs - 0.01, fx1, y + 0.025, hs + 0.018, furrow_m, bevel=0.012,
                  bevel_sides={"north", "south", "top"})
        parts.append(f)
        for sx in (0.25, 0.75):
            if k % 2:
                sx = 1 - sx
            x = x0 + sx
            if fx0 + 0.04 < x < fx1 - 0.04:
                for dx, dy, rot in ((-0.035, 0, -0.5), (0.035, 0, 0.5)):
                    lf = S.ellipsoid("leaf", (x + dx, y + dy, hs + 0.035), (0.05, 0.022, 0.012), leaf)
                    lf.rotation_euler = (0, rot, 0)
                    parts.append(lf)
    return parts


SHAPES = {   # kind: (cell builder, top height, tiling height, top material)
    "Table": (table_cell, 0.42, 0.42, lambda: S.tinted("wood", rough=0.7)),
    "Desk": (desk_cell, 0.40, 0.40, lambda: S.tinted("top", rough=0.55)),
    "Planter": (planter_cell, 0.30, 0.30 - 0.05, lambda: S.tinted("wood", rough=0.7)),
}
SOIL_DROP = 0.05


def shape(kind, i, c=0):
    """Drag-to-shape piece `kind`, variant <i> (side bits), or <i>_<c> at an
    inside corner: corner bits c mark the diagonals that are empty though both
    their sides are joined (Neighbors.ShapeVariant, slopkea_units.variant_name).

    A tile is framed from its north edge to its south edge at the height the
    piece carries on at across a join (the tabletop; the planter's soil), or at
    its top / the floor where that side is open."""
    cell, H, J, top = SHAPES[kind]
    S.reset()
    m = top()
    joined = {s for s, b in BITS.items() if i & b}
    notch = {pair for pair, b in DIAG.items() if c & b}
    # Every cell of a piece is framed alike - from its south edge at the floor to
    # its north edge at the top - whatever it is joined to, so neighbours are drawn
    # at the same scale and meet at the seams. Across a joined north/south edge
    # the camera sees past the cell's edge, so joined parts run on far enough to
    # fill that: as far as the top's height, seen at the camera's tilt.
    cell(0, 0, joined, m, H=H, notch=notch, ov=H * S.LIFT + 0.05)
    # Neighbours: they shade this tile, and carry the outline on past the seam,
    # but each tile renders only its own part. Sides each have one; a diagonal
    # between two joined sides has one too unless it is an inside corner. They
    # stop at the seam and sit a hair low, so no plane is shared with this tile.
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    # Each neighbour is built with the joins it really has as far as this cell
    # can tell (neighbour_bits): the camera looks past the cell's edge, and a
    # neighbour given walls or aprons it doesn't have would show (and shade).
    for side in joined:
        dx, dy = OFFSET[side]
        nb = {s for s, b in BITS.items() if neighbour_bits(i, c, side) & b}
        S.shadow_only(cell(dx, dy, nb, m, ov=0, H=H - 0.002))
    for (ns, ew) in DIAG:
        if ns in joined and ew in joined and (ns, ew) not in notch:
            dx, dy = OFFSET[ew][0], OFFSET[ns][1]
            S.shadow_only(cell(dx, dy, {opp[ns], opp[ew]}, m, ov=0, H=H - 0.002))
    name = f"{kind}_{i}_{c}" if c else f"{kind}_{i}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=H, bottom=0.0)
    context = None
    if c:
        # Inside corner: outline against the neighbours' finished (plain) sprites.
        context = {side: os.path.join(OUT, f"{kind}_{neighbour_bits(i, c, side)}.png") for side in joined}
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, notch=notch, context=context)


# --- room divider: a folding paper screen ---------------------------------------------

DIV_H = 1.40


def divider_cell(cx, cy, joined, frame, ov=0.03, H=DIV_H, **kw):
    """One cell of the shoji screen. It follows its joins: panels run from the
    centre post to each joined side, and a straight run gets two full leaves with
    end posts. Paper is untinted; frame and lattice are the stuff."""
    paper = S.mat("paper", PAPER, rough=0.9)
    parts = []
    ns = joined & {"north", "south"}
    ew = joined & {"east", "west"}
    turn = bool(ns) and len(ew) == 1
    s = H / 0.90                     # the design was drawn 0.9 high; everything scales with H

    def leaf(axis, a0, a1):
        """A run of screen along x (axis 'x') or y, from a0 to a1, centred on the cell."""
        def bx(name, lo, hi, z0, z1, th, mat, bev=0.006):
            if axis == "x":
                return S.box(name, cx + lo, cy - th, z0, cx + hi, cy + th, z1, mat, bevel=bev)
            return S.box(name, cx - th, cy + lo, z0, cx + th, cy + hi, z1, mat, bevel=bev)
        out = [bx("paper", a0, a1, 0.10 * s, 0.80 * s, 0.006, paper, 0),
               bx("rail_top", a0, a1, 0.80 * s, 0.86 * s, 0.036, frame),
               bx("cap", a0, a1, 0.86 * s, 0.88 * s, 0.06, frame),     # a wide cap: an edge-on run still reads,
               bx("rail_bot", a0, a1, 0.05 * s, 0.10 * s, 0.036, frame)]
        for k in (1, 2, 3):                                  # lattice, proud of the paper both sides
            z = (0.10 + k * 0.175) * s
            out.append(bx("bar", a0, a1, z - 0.009, z + 0.009, 0.014, frame, 0))
        n = max(1, round(abs(a1 - a0) / 0.2))
        for k in range(1, n):
            a = a0 + (a1 - a0) * k / n
            out.append(bx("mullion", a - 0.008, a + 0.008, 0.10 * s, 0.80 * s, 0.012, frame, 0))
        return out

    def post(px, py):
        return S.box("post", cx + px - 0.05, cy + py - 0.05, 0, cx + px + 0.05, cy + py + 0.05, H + 0.0, frame, bevel=0.01)

    if ew or not ns:
        a0 = -0.5 - ov if "west" in joined else (0.0 if turn else -0.44)
        a1 = 0.5 + ov if "east" in joined else (0.0 if turn else 0.44)
        parts += leaf("x", a0, a1)
        if not turn:
            if "west" not in joined:
                parts.append(post(-0.44, 0))
            if "east" not in joined:
                parts.append(post(0.44, 0))
    if ns:
        # Framed floor-to-top, a cell looks past its north/south edge by the
        # screen's height times the tilt: the edge-on run carries on that far.
        ovy = H * S.LIFT + 0.05 if ov else 0.0
        a0 = -0.5 - ovy if "south" in joined else 0.0
        a1 = 0.5 + ovy if "north" in joined else 0.0
        parts += leaf("y", a0, a1)
    parts.append(post(0, 0))                                 # the hinge post
    return parts


def divider(i):
    S.reset()
    frame = S.tinted("frame", rough=0.6)
    joined = {s for s, b in BITS.items() if i & b}
    divider_cell(0, 0, joined, frame)
    opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
    for side in joined:
        dx, dy = OFFSET[side]
        S.shadow_only(divider_cell(dx, dy, {opp[side]}, frame, ov=0, H=DIV_H - 0.002))
    # Every cell is framed alike, floor to top, so face-on panels and edge-on
    # rails meet their neighbours at the same scale.
    name = f"Divider_{i}"
    raw, rawm, size = S.render(os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
                               top=DIV_H, bottom=0.0)
    finish(raw, rawm, size, os.path.join(OUT, name + ".png"), os.path.join(OUT, name + "_m.png"),
           joined=joined, ring=5)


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
    every = ["papasan", "rocker", "glider", "swing", "swingrattan", "swingplatform", "bench", "table", "desk", "divider", "planter", "sectional", "pit", "rug", "shelf", "wardrobe", "kitchen"]
    which = [a for a in sys.argv[1:] if a not in _args] or list(every)
    if all(w.startswith("facing=") for w in which):
        which += every
    only = [w.split("=")[1] for w in which if w.startswith("facing=")]
    for f in (only or FACINGS):
        if "papasan" in which:
            shot(f"Papasan_{f}", papasan, f, top=0.82, paint2d=papasan_paint)
        if "rocker" in which:
            shot(f"RockerWood_{f}", rocker, f, top=1.0)
        if "glider" in which:
            shot(f"Glider_{f}", glider, f, top=0.95)
        if "swing" in which:
            wide = f in ("north", "south")
            shot(f"SwingDaybed_{f}", swing, f, top=1.0, w=2.0 if wide else 1.0, d=1.0 if wide else 2.0)
        if "swingrattan" in which:
            wide = f in ("north", "south")
            shot(f"SwingRattan_{f}", swing_rattan, f, top=1.0, w=2.0 if wide else 1.0, d=1.0 if wide else 2.0)
        if "swingplatform" in which:
            wide = f in ("north", "south")
            shot(f"SwingPlatform_{f}", swing_platform, f, top=0.8, w=2.0 if wide else 1.0, d=1.0 if wide else 2.0)
        if "bench" in which:
            for cw in "oj":
                for ccw in "oj":
                    bench(f, cw, ccw)
    if "sectional" in which:
        combos = [(cw, ccw, b) for cw in "ajc" for ccw in "ajc" for b in ("", "b", "p")]
        plain = [c for c in combos if not ({c[0], c[1]} == {"c", "j"})]
        for f in (only or FACINGS):           # plain seats first: the L corners outline against them
            for cw, ccw, b in plain:
                sectional(f, cw, ccw, b)
        for f in (only or FACINGS):
            for cw, ccw, b in combos:
                if {cw, ccw} == {"c", "j"}:
                    sectional(f, cw, ccw, b)
    if "pit2" in which:
        for i in range(16):
            for c in range(16):
                if all(not c & b or ({ns, ew} <= {s for s, bb in BITS.items() if i & bb}) for (ns, ew), b in DIAG.items()):
                    if not c:
                        pit2_floor(i, c)
        for i in range(16):
            for c in range(1, 16):
                if all(not c & b or ({ns, ew} <= {s for s, bb in BITS.items() if i & bb}) for (ns, ew), b in DIAG.items()):
                    pit2_floor(i, c)
        for f in (only or FACINGS):
            for cw in "ajc":
                for ccw in "ajc":
                    for b in ("", "b", "p"):
                        pit2_seat(f, cw, ccw, b)
    if "pit" in which:
        from itertools import product
        for i in range(16):
            for c in range(16):
                if all(not c & b or ({ns, ew} <= {s for s, bb in BITS.items() if i & bb}) for (ns, ew), b in DIAG.items()):
                    pit_floor(i, c)
        combos = [(cw, ccw, b) for cw in "ajc" for ccw in "ajc" for b in ("", "b", "p")]
        for f in (only or FACINGS):
            for cw, ccw, b in combos:
                if {cw, ccw} != {"c", "j"}:
                    pit_seat(f, cw, ccw, b)
        for f in (only or FACINGS):
            for cw, ccw, b in combos:
                if {cw, ccw} == {"c", "j"}:
                    pit_seat(f, cw, ccw, b)
    if "rug" in which:
        rv = [(i, c) for i in range(16) for c in range(16)
              if all(not c & b or ({ns, ew} <= {s for s, bb in BITS.items() if i & bb}) for (ns, ew), b in DIAG.items())]
        for i, c in rv:
            if not c:
                rug(i, c)
        for i, c in rv:
            if c:
                rug(i, c)
    for kind in ("Shelf", "Wardrobe"):
        if kind.lower() in which:
            for f in (only or FACINGS):
                for cw in "oj":
                    for ccw in "oj":
                        storage(kind, f, cw, ccw)
    if "kitchen" in which:
        for f in (only or FACINGS):
            for cw in "oj":
                for ccw in "oj":
                    for back in (False, True):
                        for m in K_COUNTER + K_TALL + ("WallCab",):
                            kitchen(m, f, cw, ccw, back)
    if "divider" in which:
        for i in range(16):
            divider(i)
    for kind in ("Table", "Desk", "Planter"):
        if kind.lower() in which:
            for i in range(16):
                shape(kind, i)
            for i, c in corner_variants():
                shape(kind, i, c)
    print("render3d done")
