"""SÄNKA conversation pit: the sunken floor and the built-in pit seats.

The floor joins like the rug - `Slopkea_Pit_<sides>_<corners>` - and is drawn as
carpet a step below the room: round the outside of the shape run the pit's lip and
its step-down walls, with the shadow they cast onto the carpet. The far (north)
wall shows its whole face, the side walls a sliver, and the near (south) wall only
its lip, as you'd see them looking down into a pit. The lip and walls are plaster
(untinted); the carpet takes the stuff.

The seats are the sectional drawn built in (no plinth or feet), under their own
names, `Slopkea_PitSeat_<facing>_<cw><ccw>[b|p]`.
"""
import os
import shutil

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from draw_modular import BITS, CORNERS, SIDES, rug_variants
from slopkea_draw import C, SEAM, SS, Canvas, px

ROOT = "Textures/Things/Building/Furniture/Slopkea"
PIT_DIR = ROOT + "/Pit"

CARPET = (184, 184, 184)
CARPET_PILE = (170, 170, 170)
NEAR_LIP = 0.12   # the near (south) rim: its top, seen from above and behind
LIP, LIP_EDGE = (232, 228, 220), (196, 192, 184)          # untinted plaster
WALL_TOP, WALL_BOTTOM = (176, 172, 166), (122, 118, 112)  # the step-down face
FACE = 0.20       # depth of the far wall's face, as seen
SIDE = 0.07       # the side walls, seen nearly edge-on
LIPW = 0.085


def pit_path(i, c, mask=False):
    return f"{PIT_DIR}/Slopkea_Pit_{i}_{c}{'_m' if mask else ''}.png"


def pitseat_path(facing, cw, ccw, mask=False, back=False):
    suffix = back if isinstance(back, str) else ("b" if back else "")
    return f"{PIT_DIR}/Slopkea_PitSeat_{facing}_{cw}{ccw}{suffix}{'_m' if mask else ''}.png"


DROP = (54, 50, 46)


def drop_edge(cv, sides, inset=None):
    """Where the room floor (the rim) falls away into the pit, on `sides`: a dark
    edge line at the rim's inner edge and a soft shadow just below it."""
    inset = LIPW if inset is None else inset
    sh = Image.new("L", (C, C), 0)
    sd = ImageDraw.Draw(sh)
    for side in sides:
        a = inset if not isinstance(inset, dict) else inset[side]
        box = {"north": (0, a, 1, a + 0.07), "south": (0, 1 - a - 0.07, 1, 1 - a),
               "west": (a, 0, a + 0.07, 1), "east": (1 - a - 0.07, 0, 1 - a, 1)}[side]
        sd.rectangle([px(box[0]), px(box[1]), px(box[2]), px(box[3])], fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(int(0.025 * C)))
    sh = ImageChops.multiply(sh, cv.img.getchannel("A"))
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (C, C), (0, 0, 0, 255)), (0, 0), sh.point(lambda v: int(v * 0.55)))
    cv.img.alpha_composite(layer)
    cv.d = ImageDraw.Draw(cv.img)
    for side in sides:
        a = inset if not isinstance(inset, dict) else inset[side]
        line = {"north": (0, a, 1, a + 0.014), "south": (0, 1 - a - 0.014, 1, 1 - a),
                "west": (a, 0, a + 0.014, 1), "east": (1 - a - 0.014, 0, 1 - a, 1)}[side]
        cv.rect(line, DROP, tint=False)


def wall_face(cv, r, vertical):
    """A step-down wall face, lit at its top edge and darkening into the pit."""
    x0, y0, x1, y1 = r
    n = max(1, px(y1 - y0) if not vertical else px(x1 - x0))
    for k in range(n):
        f = k / n
        col = tuple(int(a + (b - a) * f) for a, b in zip(WALL_TOP, WALL_BOTTOM))
        if vertical:       # side walls: lit at the rim (outer edge), dark at the floor
            x = px(x0) + k if vertical == "west" else px(x1) - 1 - k
            cv.d.line([(x, px(y0)), (x, px(y1) - 1)], fill=col)
        else:
            cv.d.line([(px(x0), px(y0) + k), (px(x1) - 1, px(y0) + k)], fill=col)
    cv.md.rectangle([px(x0), px(y0), px(x1) - 1, px(y1) - 1], fill=(0, 0, 0))


def draw_pit(i, c):
    joined = {s for s, b in BITS.items() if i & b}
    open_sides = set(SIDES) - joined
    cv = Canvas()
    cv.rect((0, 0, 1, 1), CARPET)
    for k in range(6):                                   # carpet pile: faint rows
        y = (k + 0.5) / 6
        cv.rect((0, y - 0.003, 1, y + 0.003), CARPET_PILE)

    # Where the walls stand, in this cell.
    n, s_, w, e = ("north" in open_sides, "south" in open_sides, "west" in open_sides, "east" in open_sides)
    top = LIPW + FACE if n else 0.0
    # Shadow cast down onto the carpet by the far wall and the side walls.
    sh = Image.new("L", (C, C), 0)
    sd = ImageDraw.Draw(sh)
    if n:
        sd.rectangle([0, px(top), C, px(top + 0.10)], fill=150)
    if w:
        sd.rectangle([px(SIDE + LIPW), 0, px(SIDE + LIPW + 0.07), C], fill=110)
    if e:
        sd.rectangle([px(1 - SIDE - LIPW - 0.05), 0, px(1 - SIDE - LIPW), C], fill=70)
    if s_:
        # Looking down past the near rim, the floor just behind it is in its lee.
        sd.rectangle([0, px(1 - NEAR_LIP - 0.09), C, px(1 - NEAR_LIP)], fill=120)
    # A hollow: the carpet darkens a little towards every wall. (Combined with
    # the wall shadows, not painted over them.)
    hollow = Image.new("L", (C, C), 0)
    hd = ImageDraw.Draw(hollow)
    for side, box in (("north", [0, 0, C, px(0.35)]), ("south", [0, px(0.65), C, C]),
                      ("west", [0, 0, px(0.3), C]), ("east", [px(0.7), 0, C, C])):
        if side in open_sides:
            hd.rectangle(box, fill=45)
    sh = ImageChops.lighter(sh, hollow)
    sh = sh.filter(ImageFilter.GaussianBlur(int(0.04 * C)))
    sh = Image.composite(sh, Image.new("L", (C, C), 0), cv.img.getchannel("A"))
    dark = Image.new("RGBA", (C, C), (0, 0, 0, 255))
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    layer.paste(dark, (0, 0), sh.point(lambda v: int(v * 0.6)))
    cv.img.alpha_composite(layer)

    if w:
        wall_face(cv, (LIPW, 0, LIPW + SIDE, 1), "west")
    if e:
        wall_face(cv, (1 - LIPW - SIDE, 0, 1 - LIPW, 1), "east")
    if n:
        wall_face(cv, (0, LIPW, 1, LIPW + FACE), None)
    # Inside corners: the room floor pokes into the pit, so its walls turn there.
    for name, (s1, s2, bit) in CORNERS.items():
        if not c & bit:
            continue
        right = "east" in (s1, s2)
        if "north" in (s1, s2):          # the far wall's face runs on round the corner
            x0 = 1 - LIPW - SIDE if right else 0
            wall_face(cv, (x0, 0, x0 + LIPW + SIDE, LIPW + FACE), None)
            cv.rect((x0, 0, x0 + LIPW + SIDE, LIPW), LIP, tint=False)
        else:                            # near corner: just the lip turns
            x0 = 1 - LIPW - SIDE if right else 0
            cv.rect((x0, 1 - LIPW, x0 + LIPW + SIDE, 1), LIP, tint=False)
            wall_face(cv, (x0, 0.8, x0 + LIPW + SIDE, 1 - LIPW), "east" if right else "west")
    # The lip: the room floor's edge, all round the outside of the shape.
    for side, r in (("north", (0, 0, 1, LIPW)), ("south", (0, 1 - LIPW, 1, 1)),
                    ("west", (0, 0, LIPW, 1)), ("east", (1 - LIPW, 0, 1, 1))):
        if side in open_sides:
            cv.rect(r, LIP, tint=False)
    if s_:
        cv.rect((0, 1 - NEAR_LIP, 1, 1), LIP, tint=False)                      # the near rim's top
    # The drop-off line where the rim falls away, on each open side. The rim is
    # the room floor, so there is no outline round the outside of the pit.
    drop_edge(cv, open_sides, {"north": LIPW, "west": LIPW, "east": LIPW, "south": NEAR_LIP})
    cv.silhouette(set(), ring=4 * SS)
    cv.save(pit_path(i, c), pit_path(i, c, True))


# --- The lounge pit: wood frame, step and carpet; chunky tufted seats ----------------
#
# Drawn like a hand-painted RimWorld sprite rather than rendered: a light wood frame
# round the outside of the pit (outlined in black, as the edge of the room floor), a
# darker wood step down inside it, and a soft carpet with an inset border. The seats
# are separate chunky cushions - one per seat, a back cushion over a tufted seat,
# rolled arms at the ends and an L-shaped back round a corner - on a wood base set
# against the frame. Wood is a fixed colour; the carpet and cushions take the stuff.

WOOD_LIT, WOOD_TOP, WOOD, WOOD_DARK, WOOD_LINE = (190, 138, 90), (170, 120, 76), (146, 100, 60), (112, 74, 42), (84, 54, 28)
CARPET2, CARPET2_BORDER = (214, 214, 214), (176, 176, 176)
CUSH, CUSH_LIT, CUSH_EDGE, CUSH_DEEP = (226, 226, 226), (252, 252, 252), (104, 104, 104), (158, 158, 158)
FRAME, STEP = 0.12, 0.07
GAP = 0.012                  # between one seat's cushions and the next seat's
BASEF = 0.11                 # the wood base showing in front of a seat
BACKC, ARMC = 0.27, 0.15     # back cushion and rolled arm, across their depth


def _band(side, d0, d1):
    """The band from d0 to d1 in from the `side` edge of the cell, screen fractions."""
    return {"north": (0, d0, 1, d1), "south": (0, 1 - d1, 1, 1 - d0),
            "west": (d0, 0, d1, 1), "east": (1 - d1, 0, 1 - d0, 1)}[side]


def _grain(cv, r, horizontal, colour=WOOD_LINE):
    """Faint wood grain along a band, on fixed fractions so it meets across cells."""
    x0, y0, x1, y1 = r
    for k, t in enumerate((0.23, 0.51, 0.78)):
        if horizontal:
            y = y0 + (y1 - y0) * t
            cv.rect((x0, y - 0.0025, x1, y + 0.0025), colour, tint=False)
        else:
            x = x0 + (x1 - x0) * t
            cv.rect((x - 0.0025, y0, x + 0.0025, y1), colour, tint=False)


def _shade(cv, r, side, depth, strength):
    """A soft shadow cast onto what lies inside the band edge `side` of r."""
    sh = Image.new("L", (C, C), 0)
    x0, y0, x1, y1 = r
    box = {"north": (x0, y0, x1, y0 + depth), "south": (x0, y1 - depth, x1, y1),
           "west": (x0, y0, x0 + depth, y1), "east": (x1 - depth, y0, x1, y1)}[side]
    ImageDraw.Draw(sh).rectangle([px(box[0]), px(box[1]), px(box[2]), px(box[3])], fill=strength)
    sh = sh.filter(ImageFilter.GaussianBlur(int(0.02 * C)))
    clip = Image.new("L", (C, C), 0)
    ImageDraw.Draw(clip).rectangle([px(x0), px(y0), px(x1) - 1, px(y1) - 1], fill=255)
    sh = ImageChops.multiply(sh, clip)
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (C, C), (40, 26, 14, 255)), (0, 0), sh)
    cv.img.alpha_composite(layer)
    cv.d = ImageDraw.Draw(cv.img)


def _rim(cv, side, notch_ok=True):
    """The pit's edge on `side`: the light frame (the room floor's edge) and the
    darker step down. The step facing the camera (the north one) shows its face."""
    step = STEP + (0.03 if side == "north" else 0.0)
    r = _band(side, FRAME, FRAME + step)
    if side == "north":
        cv.ramp(r, WOOD, WOOD_DARK, tint=False)
    else:
        cv.rect(r, WOOD_DARK if side == "south" else WOOD, tint=False)
    f = _band(side, 0, FRAME)
    cv.rect(f, WOOD_TOP, tint=False)
    _grain(cv, f, side in ("north", "south"))
    cv.rect(_band(side, 0, 0.018), WOOD_LIT, tint=False)                  # the lit outer edge
    cv.rect(_band(side, FRAME - 0.012, FRAME), WOOD_LINE, tint=False)       # where it drops away


def build_pit(i, c):
    joined = {s for s, b in BITS.items() if i & b}
    open_sides = set(SIDES) - joined
    corners = [(s1, s2) for s1, s2, b in CORNERS.values() if c & b]
    cv = Canvas()
    cv.rect((0, 0, 1, 1), CARPET2)
    # A soft pile: fine noise, the same in every cell.
    noise = Image.effect_noise((C, C), 14).filter(ImageFilter.GaussianBlur(1.2))
    tex = Image.merge("RGBA", (noise, noise, noise, Image.new("L", (C, C), 26)))
    cv.img.alpha_composite(tex)
    cv.d = ImageDraw.Draw(cv.img)
    inset = FRAME + STEP + 0.035
    # The carpet's inset border line, along open sides and round inside corners.
    for s in open_sides:
        cv.rect(_band(s, inset, inset + 0.014), CARPET2_BORDER)
    for ns, ew in corners:
        x = 1 - inset - 0.014 if ew == "east" else inset
        y = 1 - inset - 0.014 if ns == "south" else inset
        cv.rect((x, 0 if ns == "north" else y, x + 0.014, y + 0.014 if ns == "north" else 1), CARPET2_BORDER)
        cv.rect((0 if ew == "west" else x, y, x + 0.014 if ew == "west" else 1, y + 0.014), CARPET2_BORDER)
    # Shadow from the frame onto the carpet: deepest under the north and west edges.
    for s, strength in (("north", 150), ("west", 110), ("east", 50), ("south", 40)):
        if s in open_sides:
            _shade(cv, (0, 0, 1, 1), s, FRAME + STEP + 0.06 + (0.03 if s == "north" else 0), strength)
    for s in sorted(open_sides, key=lambda s: s in ("north", "south")):   # N/S over E/W at the corners
        _rim(cv, s)
    # Inside corners: the room floor pokes in, so the frame and its step turn here.
    for ns, ew in corners:
        x0 = 1 - FRAME if ew == "east" else 0.0
        y0 = 1 - FRAME if ns == "south" else 0.0
        sx = (1 - FRAME - STEP, 1 - FRAME) if ew == "east" else (FRAME, FRAME + STEP)
        sy = (1 - FRAME - STEP, 1 - FRAME) if ns == "south" else (FRAME, FRAME + STEP + 0.03)
        cv.rect((sx[0], 0 if ns == "north" else sy[0], sx[1], sy[1] if ns == "north" else 1), WOOD, tint=False)
        cv.rect((0 if ew == "west" else sx[0], sy[0], sx[1] if ew == "west" else 1, sy[1]),
                WOOD_DARK if ns == "north" else WOOD, tint=False)
        cv.rect((x0, y0, x0 + FRAME, y0 + FRAME), WOOD_TOP, tint=False)
    return cv, open_sides, corners


_FULL = None


def _full_alpha(_i):
    global _FULL
    if _FULL is None:
        _FULL = Image.new("L", (C, C), 255)
    return _FULL


def draw_pit(i, c):
    from slopkea_units import inside_corner_outline
    cv, open_sides, corners = build_pit(i, c)
    context, diagonals = inside_corner_outline(cv, corners, _full_alpha)
    cv.silhouette(open_sides, corner=0.012, context=context, empty_diagonals=diagonals)
    cv.save(pit_path(i, c), pit_path(i, c, True))


# --- seats ---------------------------------------------------------------------------

def _local_pt(facing, a, f):
    from slopkea_draw import DIRS, CW as _CW
    fx, fy = DIRS[facing]
    cx, cy = DIRS[_CW[facing]]
    return (0.5 + cx * (a - 0.5) + fx * (0.5 - f), 0.5 + cy * (a - 0.5) + fy * (0.5 - f))


def _cushion(cv, shape, buttons=(), light="north"):
    """Paint a cushion from its shape (an L mask at full size): a soft shadow under
    it, a dark seam round it, a body that puffs up to the light, and tufting
    buttons - each a dimple with four little creases."""
    sh = shape.filter(ImageFilter.GaussianBlur(int(0.015 * C)))
    sh = ImageChops.offset(sh, int(0.012 * C), int(0.018 * C)).point(lambda v: int(v * 0.45))
    layer = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (C, C), (30, 20, 10, 255)), (0, 0), sh)
    cv.img.alpha_composite(layer)
    edge = int(0.012 * C)
    inner = shape.filter(ImageFilter.MinFilter(2 * (edge // 2) + 1))
    cv.img.paste(CUSH_EDGE + (255,), (0, 0), shape)
    cv.mask.paste((255, 0, 0), (0, 0), shape)
    # The body: lit along its top and left, deepening to the bottom right.
    bb = inner.getbbox()
    if bb:
        grad = Image.new("RGBA", (C, C), CUSH + (255,))
        gd = ImageDraw.Draw(grad)
        x0, y0, x1, y1 = bb
        n = max(1, y1 - y0)
        for k in range(n):
            t = k / n
            col = tuple(int(CUSH_LIT[j] + (CUSH_DEEP[j] - CUSH_LIT[j]) * (t ** 1.6)) for j in range(3))
            gd.line([(x0, y0 + k), (x1, y0 + k)], fill=col + (255,))
        cv.img.paste(grad, (0, 0), inner)
        # A soft pillow highlight towards the top left.
        hl = Image.new("L", (C, C), 0)
        w, h = x1 - x0, y1 - y0
        ImageDraw.Draw(hl).ellipse([x0 + w * 0.06, y0 + h * 0.06, x0 + w * 0.7, y0 + h * 0.55], fill=70)
        hl = ImageChops.multiply(hl.filter(ImageFilter.GaussianBlur(int(0.03 * C))), inner)
        cv.img.paste(CUSH_LIT + (255,), (0, 0), hl)
        # Puff: shade just inside the seam, so the cushion rounds off at its edges.
        rim = ImageChops.subtract(inner, inner.filter(ImageFilter.MinFilter(int(0.03 * C) | 1)))
        rim = rim.filter(ImageFilter.GaussianBlur(int(0.012 * C))).point(lambda v: int(v * 0.55))
        rim = ImageChops.multiply(rim, inner)
        cv.img.paste(CUSH_DEEP + (255,), (0, 0), rim)
    cv.d = ImageDraw.Draw(cv.img)
    for (x, y) in buttons:
        r = 0.019
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                   # creases pulled in to the button
            cv.line([(x + dx * 0.012, y + dy * 0.012), (x + dx * 0.04, y + dy * 0.04)], 0.008, CUSH_DEEP)
        cv.ellipse((x - r, y - r, x + r, y + r), CUSH_EDGE)
        cv.ellipse((x - r * 0.5 - 0.004, y - r * 0.5 - 0.004, x + r * 0.5 - 0.004, y + r * 0.5 - 0.004), CUSH_DEEP)


def _rrect_mask(r, radius):
    m = Image.new("L", (C, C), 0)
    ImageDraw.Draw(m).rounded_rectangle([px(r[0]), px(r[1]), px(r[2]) - 1, px(r[3]) - 1], radius=px(radius), fill=255)
    return m


def build_pitseat(facing, cw, ccw, back):
    from slopkea_draw import local_rect, CW as _CW, CCW as _CCW, OPP as _OPP
    if back is True:
        back = "b"
    post = back == "p"
    front_j = "c" in (cw, ccw)
    rims = ({"back"} if back == "" else set()) | ({"a0"} if ccw in "ac" else set()) | ({"a1"} if cw in "ac" else set())
    screen = {"back": _OPP[facing], "a0": _CCW[facing], "a1": _CW[facing]}
    cv = Canvas()
    cv.rect((0, 0, 1, 1), WOOD, tint=False)                                 # the banquette's base
    L = lambda a0, a1, f0, f1: local_rect(facing, a0, a1, f0, f1)
    # The pit's edge behind and beside the seat: the same frame as the floor's.
    for key in rims:
        side = screen[key]
        f = _band(side, 0, FRAME)
        cv.rect(f, WOOD_TOP, tint=False)
        _grain(cv, f, side in ("north", "south"))
        cv.rect(_band(side, 0, 0.018), WOOD_LIT, tint=False)
        cv.rect(_band(side, FRAME - 0.012, FRAME), WOOD_LINE, tint=False)
    # The base's front: where it steps down onto the carpet.
    if not front_j and not post:
        cv.rect(L(0, 1, 0, BASEF), WOOD, tint=False)
        cv.rect(L(0, 1, 0, 0.03), WOOD_DARK, tint=False)
        _grain(cv, L(0, 1, 0.03, BASEF), facing in ("north", "south"))
    ga0 = FRAME if "a0" in rims else GAP
    ga1 = 1 - FRAME if "a1" in rims else 1 - GAP
    fb = 1 - FRAME if back == "" else 1 - GAP
    ff = GAP if (front_j or post) else BASEF
    rad = 0.065
    if post:
        # Round a post the seat is cushion to every edge, and a round tufted post
        # stands on the corner the four seats share (a quarter in each).
        jside = "a1" if cw == "j" else ("a0" if ccw == "j" else None)
        _cushion(cv, _rrect_mask(L(ga0, ga1, ff, fb), rad),
                 [_local_pt(facing, a, f) for a in (0.33, 0.67) for f in (0.33, 0.67)])
        if jside:
            cx, cy = _local_pt(facing, 1.0 if jside == "a1" else 0.0, 1.0)
            m = Image.new("L", (C, C), 0)
            R = 0.40
            ImageDraw.Draw(m).ellipse([px(cx - R), px(cy - R), px(cx + R), px(cy + R)], fill=255)
            _cushion(cv, m, [(cx, cy)])
        return cv, {screen[k] for k in rims}
    # Arms and the corner wrap, then the back, then the seat.
    s0, s1 = ga0, ga1
    pieces = []
    for key, state in (("a0", ccw), ("a1", cw)):
        if state == "a":
            a = (ga0, ga0 + ARMC) if key == "a0" else (ga1 - ARMC, ga1)
            pieces.append(((a[0] + a[1]) / 2, L(a[0], a[1], ff, fb)))
            s0, s1 = (a[1] + GAP, s1) if key == "a0" else (s0, a[0] - GAP)
    back_shape = _rrect_mask(L(ga0 if ccw == "c" else s0, ga1 if cw == "c" else s1, fb - BACKC, fb), rad)
    for key, state in (("a0", ccw), ("a1", cw)):
        if state == "c":
            a = (ga0, ga0 + BACKC) if key == "a0" else (ga1 - BACKC, ga1)
            back_shape = ImageChops.lighter(back_shape, _rrect_mask(L(a[0], a[1], ff, fb), rad))
            # Fill the inside corner of the L so it reads as one cushion.
            corner = L(a[0], a[1], fb - BACKC, fb)
            ImageDraw.Draw(back_shape).rectangle([px(corner[0]), px(corner[1]), px(corner[2]) - 1, px(corner[3]) - 1], fill=255)
            s0, s1 = (a[1] + GAP, s1) if key == "a0" else (s0, a[0] - GAP)
    for ac, r in pieces:                                                    # rolled arms
        _cushion(cv, _rrect_mask(r, rad), [_local_pt(facing, ac, f) for f in (0.35, 0.7)])
    bt = [_local_pt(facing, a, fb - BACKC / 2) for a in (0.22, 0.5, 0.78) if s0 + 0.04 < a < s1 - 0.04]
    for key, state in (("a0", ccw), ("a1", cw)):
        if state == "c":
            ac = ga0 + BACKC / 2 if key == "a0" else ga1 - BACKC / 2
            bt += [_local_pt(facing, ac, f) for f in (0.3, 0.6)]
    _cushion(cv, back_shape, bt)
    seat = L(s0, s1, ff, fb - BACKC - GAP)
    _cushion(cv, _rrect_mask(seat, rad),
             [_local_pt(facing, a, f) for a in (0.32, 0.68) for f in (ff + 0.22 * (fb - BACKC - ff), ff + 0.66 * (fb - BACKC - ff))
              if s0 + 0.04 < a < s1 - 0.04])
    return cv, {screen[k] for k in rims}


def draw_pitseat(facing, cw, ccw, back):
    cv, ring_sides = build_pitseat(facing, cw, ccw, back)
    cv.silhouette(ring_sides, corner=0.012)
    cv.save(pitseat_path(facing, cw, ccw, back=back), pitseat_path(facing, cw, ccw, True, back))


def draw_all():
    import draw_sprites as ds
    shutil.rmtree(PIT_DIR, ignore_errors=True)
    os.makedirs(PIT_DIR)
    n = 0
    for i, c in rug_variants():
        draw_pit(i, c)
        n += 1
    for f in ds.FACINGS:
        for cw in ds.SIDE_STATES:
            for ccw in ds.SIDE_STATES:
                for back in ("", "b", "p"):
                    draw_pitseat(f, cw, ccw, back)
        shutil.copy(pitseat_path(f, "a", "a"), f"{PIT_DIR}/Slopkea_PitSeat_{f}.png")
        shutil.copy(pitseat_path(f, "a", "a", True), f"{PIT_DIR}/Slopkea_PitSeat_{f}m.png")
    return n
