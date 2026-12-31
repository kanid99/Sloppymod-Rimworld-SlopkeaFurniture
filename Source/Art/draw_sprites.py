"""Draws every Slopkea texture. Run from the repo root: python3 Source/Art/draw_sprites.py

The joining pieces join up with their neighbours, and a building's texture is baked
into the map mesh, so each one is drawn as a set of per-cell VARIANTS rather
than as overlays turned on the fly. The C# picks the variant from its
neighbours; verify_art.py checks the two agree.
"""
import os
import shutil

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from slopkea_units import CORNER, corner_variants, corners_of, inside_corner_outline, variant_name
from slopkea_draw import (C, px, SS, LIFT, CCW, CW, OPP, SEAM, TOP, TOP_LIT, WALL, WALL_DARK, FOOT,
                          Canvas, local_rect)

ROOT = "Textures/Things/Building/Furniture/Slopkea"
TABLE_DIR = ROOT + "/Table"
SECT_DIR = ROOT + "/Sectional"
ROCKER_DIR = ROOT + "/RockingChair"
ROCKER_KINDS = ("Wood", "Cloth")

# Table variant index: bit set = a table segment is joined on that side.
# Same bit order as the TrashPower pipe atlas: N=1, E=2, S=4, W=8.
BITS = {"north": 1, "east": 2, "south": 4, "west": 8}

# Sectional side states, per side of the seat: arm, joined, corner backrest.
SIDE_STATES = "ajc"
FACINGS = ("north", "east", "south", "west")

# Sectional layout, in cells, in the seat's own frame.
ARM = 0.16
BACK = 0.28
GAP = 0.02
H_PLINTH, H_CUSHION, H_ARM, H_BACK = 0.06, 0.10, 0.22, 0.32

# Table layout, in screen fractions.
TABLE_TOP_END = 0.76     # where the top face stops when the front (south) is open
TABLE_APRON_END = 0.85   # apron (the table's wall) below it; legs below that


def table_path(i, c=0):
    return f"{TABLE_DIR}/Slopkea_Table_{variant_name(i, c)}.png"


def sect_path(facing, cw, ccw, mask=False, back=False):
    """`back`: what the seat's back meets.
    "b" (or True): another seat back to back with it, or a wall - the back runs flush.
    "p": the side of a perpendicular seat - seats arranged back-to-side round a
         square. Then there is no backrest at all: the seat is an all-round
         cushion, and an upholstered round post stands where the seats meet."""
    suffix = back if isinstance(back, str) else ("b" if back else "")
    return f"{SECT_DIR}/Slopkea_Sectional_{facing}_{cw}{ccw}{suffix}{'_m' if mask else ''}.png"


_TABLE_ALPHA = {}


def table_alpha(i):
    if i not in _TABLE_ALPHA:
        _TABLE_ALPHA[i] = build_table(i).img.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    return _TABLE_ALPHA[i]


def draw_table(i, c=0):
    build_table(i, c).save(table_path(i, c))


def build_table(i, c=0):
    """Side bits i; c marks inside corners (see slopkea_units.corner_variants)."""
    joined = {s for s, b in BITS.items() if i & b}
    open_sides = set(BITS) - joined
    cv = Canvas()
    south_open = "south" in open_sides
    top_end = TABLE_TOP_END if south_open else 1.0

    cv.rect((0, 0, 1, top_end), TOP)
    # Planks run east-west on fixed world fractions, so seams line up across cells.
    for y in (1 / 3, 2 / 3):
        if y < top_end:
            cv.rect((0, y - 0.004, 1, y + 0.004), SEAM)
    # Butt joints: one identical mark per plank row, staggered.
    for y0, y1, x in ((0, 1 / 3, 0.25), (1 / 3, 2 / 3, 0.75), (2 / 3, top_end, 0.25)):
        if y1 > y0:
            cv.rect((x - 0.004, y0, x + 0.004, min(y1, top_end)), SEAM)
    if "north" in open_sides:
        cv.rect((0, 0, 1, 0.02), TOP_LIT)
    if south_open:
        cv.rect((0, top_end, 1, TABLE_APRON_END), WALL)
        cv.rect((0, top_end, 1, top_end + 0.008), WALL_DARK)
        # Legs only at outside corners: the apron runs on under a joined side.
        # Chunky, like VFE's: a leg reads at play zoom or it is not there.
        if "west" in open_sides:
            cv.rect((0.04, TABLE_APRON_END, 0.19, 1.0), WALL)
            cv.rect((0.04, TABLE_APRON_END, 0.07, 1.0), TOP)
        if "east" in open_sides:
            cv.rect((0.81, TABLE_APRON_END, 0.96, 1.0), WALL)
            cv.rect((0.81, TABLE_APRON_END, 0.84, 1.0), TOP)
    context, diagonals = inside_corner_outline(cv, corners_of(c), table_alpha)
    cv.silhouette(open_sides, corner=CORNER, context=context, empty_diagonals=diagonals)   # square, like vanilla's tables
    return cv


_RUN_ALPHA = {}


def run_alpha(facing, pit=False):
    """The finished silhouette of a plain run seat (joined both sides), at working
    resolution. An inside corner is outlined against these, its real neighbours."""
    key = (facing, pit)
    if key not in _RUN_ALPHA:
        cv = build_sectional(facing, "j", "j", pit=pit)
        _RUN_ALPHA[key] = cv.img.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    return _RUN_ALPHA[key]


def open_front(alpha, facing):
    """The band of a run seat's cell left empty in front of it, as a pixel range
    (lo, hi) along the facing axis."""
    x0, y0, x1, y1 = alpha.getbbox()
    return {"north": (0, y0), "west": (0, x0), "south": (y1, C), "east": (x1, C)}[facing]


def side_inset(state):
    return {"a": ARM + GAP, "c": BACK + GAP, "j": 0.0}[state]


BACK_OUT, BACK_IN = (248, 248, 248), (192, 192, 192)   # backrest: rolled outer edge to seat side


CREASE = 0.045          # how far a crease fades into the seat, in cells
CREASE_DEPTH = 0.15     # how dark it is on the cell edge


def crease(cv, r, edge):
    """Shade rect r towards its `edge` side (a screen side): CREASE_DEPTH dark on
    that edge, fading to nothing across the rect. Only where something is drawn."""
    x0, y0, x1, y1 = (px(v) for v in r)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    across = w if edge in ("east", "west") else h
    ramp = Image.new("L", (across, 1))
    ramp.putdata([int(255 * CREASE_DEPTH * (1 - k / float(across)) ** 1.6) for k in range(across)])
    if edge in ("east", "south"):
        ramp = ramp.transpose(Image.FLIP_LEFT_RIGHT)       # darkest at the far end
    if edge in ("north", "south"):
        ramp = ramp.transpose(Image.ROTATE_270)            # run it down the screen
    alpha = ramp.resize((w, h))
    alpha = ImageChops.multiply(alpha, cv.img.crop((x0, y0, x1, y1)).getchannel("A"))
    shade = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    shade.putalpha(alpha)
    cv.img.alpha_composite(shade, (x0, y0))


def draw_sectional(facing, cw, ccw, back=False, pit=False):
    cv = build_sectional(facing, cw, ccw, back, pit)
    if pit:
        from draw_pit import pitseat_path
        cv.save(pitseat_path(facing, cw, ccw, back=back), pitseat_path(facing, cw, ccw, mask=True, back=back))
    else:
        cv.save(sect_path(facing, cw, ccw, back=back), sect_path(facing, cw, ccw, mask=True, back=back))


def build_sectional(facing, cw, ccw, back=False, pit=False):
    """One seat of the sectional, drawn so the backrest FLOWS.

    The back and arms are bands of constant width along the seat's outer edges,
    drawn the same way whichever way they face: lightest along the rolled outer
    edge, darker towards the seat, casting a soft shadow onto the cushion. They
    are drawn as one union, so where two backs meet at a corner the band simply
    carries on and the shading meets in a natural diagonal - no stitched mitre,
    and a ring of seats reads as one continuous back all the way round.
    """
    cv = Canvas()
    if back is True:
        back = "b"
    post = back == "p"
    # A corner seat's front runs straight into the perpendicular seat in front of
    # it (which sees us as a joined side), so there is no silhouette there either.
    front_joined = "c" in (cw, ccw)
    # Back to back with another seat (or against a wall), the back runs flush:
    # two back bands meet as one spine, their rolled edges a ridge down it.
    screen_state = {facing: "j" if front_joined else "open", OPP[facing]: "j" if back in ("b", "p") else "open",
                    CW[facing]: cw, CCW[facing]: ccw}
    open_sides = {s for s, st in screen_state.items() if st != "j"}
    joined_sides = set(screen_state) - open_sides

    def runs_on(r):
        """Screen sides where this rect reaches a joined cell edge."""
        x0, y0, x1, y1 = r
        touch = {"north": y0 <= 1e-6, "south": y1 >= 1 - 1e-6,
                 "west": x0 <= 1e-6, "east": x1 >= 1 - 1e-6}
        return {s for s in joined_sides if touch[s]}

    # Plinth. It stops short of an open screen-bottom edge so the feet show.
    south_open = "south" in open_sides
    plinth = (0, 0, 1, 0.93 if south_open else 1.0)
    if not pit:                              # a pit seat is built in: no plinth, no feet
        cv.slab(plinth, H_PLINTH, face=WALL, wall=WALL_DARK, joined=runs_on(plinth))
    if south_open and not pit:
        if "west" in open_sides:
            cv.rect((0.05, 0.90, 0.15, 1.0), FOOT, tint=False)
        if "east" in open_sides:
            cv.rect((0.85, 0.90, 0.95, 1.0), FOOT, tint=False)

    # The seat cushion fills the seat; the backs and arms are laid over its edges.
    # Round a post the cushion runs to every edge alike, so all four sides of
    # the island match.
    f0 = 0.0 if (front_joined or post) else 0.05
    cushion = local_rect(facing, 0, 1, f0, 1)
    cv.slab(cushion, H_CUSHION, joined=runs_on(cushion))
    # Between two cushions: a soft crease, darkest on the cell edge and fading
    # into each seat, the way vanilla's couch parts its cushions. It used to be
    # a hard line, which marked every cell of a run.
    if ccw == "j":
        crease(cv, local_rect(facing, 0, CREASE, f0, 1), CCW[facing])
    if cw == "j":
        crease(cv, local_rect(facing, 1 - CREASE, 1, f0, 1), CW[facing])
    if post:
        crease(cv, local_rect(facing, 0, 1, 1 - CREASE, 1), OPP[facing])    # meets the next seat's side

    # Bands: (screen rect, the screen side that is its rolled outer edge, height).
    # Round a post there are none: the seat is cushion all round.
    bands = [] if post else [(local_rect(facing, 0, 1, 1 - BACK, 1), OPP[facing], H_BACK)]
    for state, side, lo in ((ccw, CCW[facing], True), (cw, CW[facing], False)):
        if state == "j" or post:
            continue
        w = ARM if state == "a" else BACK
        span = (0, w) if lo else (1 - w, 1)
        bands.append((local_rect(facing, span[0], span[1], f0, 1), side, H_ARM if state == "a" else H_BACK))

    def box(r):
        return [px(r[0]), px(r[1]), px(r[2]) - 1, px(r[3]) - 1]

    union = Image.new("L", (C, C), 0)
    shade = Image.new("L", (C, C), 0)      # 255 at a band's outer edge, 0 at its seat edge
    for r, outer, h in bands:
        ImageDraw.Draw(union).rectangle(box(r), fill=255)
        x0, y0, x1, y1 = box(r)
        g = Image.new("L", (C, C), 0)
        gd = ImageDraw.Draw(g)
        across = (x1 - x0) if outer in ("east", "west") else (y1 - y0)
        top = 255 if h >= H_BACK else 215          # arms sit a step lower than the back
        for k in range(across + 1):
            v = int(top * (1 - k / max(1, across)) ** 1.4)
            if outer == "north":
                gd.line([(x0, y0 + k), (x1, y0 + k)], fill=v)
            elif outer == "south":
                gd.line([(x0, y1 - k), (x1, y1 - k)], fill=v)
            elif outer == "west":
                gd.line([(x0 + k, y0), (x0 + k, y1)], fill=v)
            else:
                gd.line([(x1 - k, y0), (x1 - k, y1)], fill=v)
        shade = ImageChops.lighter(shade, g)

    # The post: a round upholstered column centred on the corner where the seats
    # meet - a quarter of it falls in each seat, so four seats make one round post.
    post_at = None
    if post:
        jside = CW[facing] if cw == "j" else (CCW[facing] if ccw == "j" else None)
        if jside:
            pair = {OPP[facing], jside}
            post_at = (1.0 if "east" in pair else 0.0, 1.0 if "south" in pair else 0.0)
            R = 0.42
            pxc, pyc, pr = px(post_at[0]), px(post_at[1]), px(R)
            ImageDraw.Draw(union).ellipse([pxc - pr, pyc - pr, pxc + pr, pyc + pr], fill=255)
            g = Image.new("L", (C, C), 0)
            gd = ImageDraw.Draw(g)
            for k in range(pr, 0, -2):           # lit on top, rolling off at the rim
                v = int(255 * (1 - k / pr) ** 0.55)
                gd.ellipse([pxc - k, pyc - k, pxc + k, pyc + k], fill=v)
            shade = ImageChops.lighter(shade, g)

    # Soft shadow the bands cast onto the cushion, all round their seat side.
    grow = union
    for _ in range(int(0.05 * C) // 2):
        grow = grow.filter(ImageFilter.MaxFilter(5))
    cast = ImageChops.subtract(grow, union).filter(ImageFilter.GaussianBlur(int(0.02 * C)))
    cast = ImageChops.multiply(cast, cv.img.getchannel("A")).point(lambda v: int(v * 0.42))
    dark = Image.new("RGBA", (C, C), (0, 0, 0, 255))
    shadow = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    shadow.paste(dark, (0, 0), cast)
    cv.img.alpha_composite(shadow)

    # The bands themselves, as one shape.
    band_rgb = Image.composite(Image.new("RGBA", (C, C), BACK_OUT + (255,)),
                               Image.new("RGBA", (C, C), BACK_IN + (255,)), shade)
    cv.img.paste(band_rgb, (0, 0), union)
    cv.mask.paste((255, 0, 0), (0, 0), union)

    # Height, the way vanilla's couch shows it: where a back or an arm runs along
    # the screen-bottom edge, its face towards the camera is a darker strip under
    # its top. A back is taller than an arm, so its strip is deeper.
    if "south" in open_sides and not pit:
        for r, outer, h in bands:
            if outer != "south":
                continue
            depth = 0.11 if h >= H_BACK else 0.07
            cv.rect((r[0], r[3] - depth, r[2], r[3]), WALL)
            cv.rect((r[0], r[3] - depth, r[2], r[3] - depth + 0.014), WALL_DARK)

    # Tufting: identical buttons down the middle of each back band, on the same
    # thirds of a cell everywhere, so they line up across seats.
    for r, outer, h in bands:
        if h < H_BACK:
            continue
        x0, y0, x1, y1 = r
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        along = ([(x0 + t * (x1 - x0), cy) for t in (1 / 6, 1 / 2, 5 / 6)] if outer in ("north", "south")
                 else [(cx, y0 + t * (y1 - y0)) for t in (1 / 6, 1 / 2, 5 / 6)])
        for bx, by in along:
            if any(o != outer and b[0] <= bx <= b[2] and b[1] <= by <= b[3]
                   for b, o, _ in bands if _ >= H_BACK):
                continue                          # not in the corner square twice
            cv.ellipse((bx - 0.018, by - 0.018, bx + 0.018, by + 0.018), SEAM)
    if post_at:
        # Tufting: one button at the post's crown (a quarter in each seat) and a
        # ring of four - one per seat, pointing into it.
        x, y = post_at
        cv.ellipse((x - 0.03, y - 0.03, x + 0.03, y + 0.03), SEAM)
        bx = x + (0.17 if x == 0 else -0.17)
        by = y + (0.17 if y == 0 else -0.17)
        cv.ellipse((bx - 0.018, by - 0.018, bx + 0.018, by + 0.018), SEAM)
    if pit:
        # Built into a pit: the room's floor rim runs along the seat's outer edges
        # (its back, and any open end), above the cushions - which is what makes
        # the seat read as sitting below floor level.
        from draw_pit import LIP, LIP_EDGE, LIPW
        rims = []
        if back == "":
            rims.append(OPP[facing])
        for state, side in ((cw, CW[facing]), (ccw, CCW[facing])):
            if state in ("a", "c"):
                rims.append(side)
        for side in rims:
            r = {"north": (0, 0, 1, LIPW), "south": (0, 1 - LIPW, 1, 1),
                 "west": (0, 0, LIPW, 1), "east": (1 - LIPW, 0, 1, 1)}[side]
            edge = {"north": (0, LIPW, 1, LIPW + 0.01), "south": (0, 1 - LIPW - 0.01, 1, 1 - LIPW),
                    "west": (LIPW, 0, LIPW + 0.01, 1), "east": (1 - LIPW - 0.01, 0, 1 - LIPW, 1)}[side]
            cv.rect(r, LIP, tint=False)
        # The drop: a dark edge where the rim falls away, and the soft shadow it
        # casts onto the seat below. The rim itself is the room floor, so it gets
        # no outline - the outline would fence the pit off like a raised object.
        from draw_pit import drop_edge
        drop_edge(cv, rims)
    # An L's inside corner: a corner seat whose other side carries on as a run.
    # The run's front and the perpendicular seat's front both end at this cell's
    # corner. Cut this seat back to where those two fronts cross, and outline it
    # against the two real neighbours, so the ring turns here and meets theirs.
    context, diagonals = {}, set()
    for state, other, side in ((cw, ccw, CCW[facing]), (ccw, cw, CW[facing])):
        if state == "c" and other == "j":
            run, across = run_alpha(facing, pit), run_alpha(side, pit)   # beyond `side`; in front
            context = {side: run, facing: across}
            spans = {facing: open_front(run, facing), side: open_front(across, side)}
            xs = spans["east"] if "east" in spans else spans["west"]
            ys = spans["south"] if "south" in spans else spans["north"]
            if xs[1] > xs[0] and ys[1] > ys[0]:
                box = [xs[0], ys[0], xs[1] - 1, ys[1] - 1]
                cv.d.rectangle(box, fill=(0, 0, 0, 0))
                cv.md.rectangle(box, fill=(0, 0, 0))
            diagonals.add(("south" if "south" in spans else "north", "east" if "east" in spans else "west"))
    cv.silhouette(open_sides - set(rims) if pit else open_sides, context=context, empty_diagonals=diagonals)
    return cv


def rocker_path(kind, facing, mask=False):
    return f"{ROCKER_DIR}/Slopkea_RockingChair{kind}_{facing}{'m' if mask else ''}.png"


def draw_rocking_chair(kind, facing):
    """A view per facing, in three-quarter elevation like vanilla furniture rather
    than as a floor plan: from straight above a rocking chair is just a box.

    Wood: a classic spindle-back rocker on curved runners, all stuff.
    Cloth: a nursery glider (see draw_glider).
    """
    if facing == "west":
        return  # mirrored from east in main(): both chairs are symmetric side to side
    if kind == "Cloth":
        return draw_glider(facing)
    F_LIT, F, F_MID, F_WALL = TOP_LIT, TOP, (204, 204, 204), WALL
    cv = Canvas()
    ln = lambda pts, w, c: cv.line(pts, w, c)
    poly = lambda pts, c: cv.poly(pts, c)
    knob = lambda x, y, r, c: cv.ellipse((x - r, y - r, x + r, y + r), c)
    cv.soft_shadow((0.14, 0.84, 0.86, 0.93), off=(0.0, 0.0))

    if facing == "east":
        # Side profile, facing right. The runner is a smile: low in the middle, both
        # ends lifting off the floor. Everything else stands on it.
        ry = lambda x: 0.86 - 0.45 * (x - 0.5) ** 2
        xs = [0.06 + k * 0.02 for k in range(45)]
        ln([(x, ry(x)) for x in xs], 0.07, F_WALL)
        ln([(x, ry(x) - 0.018) for x in xs[2:-2]], 0.022, F)             # lit top of the runner
        for x in (0.36, 0.70):                                              # legs
            ln([(x, ry(x)), (x, 0.56)], 0.065, F_MID)
        ln([(0.34, 0.54), (0.19, 0.07)], 0.075, F)                          # back post, leaning back
        knob(0.19, 0.07, 0.045, F_LIT)                                      # crest
        poly([(0.28, 0.50), (0.78, 0.50), (0.78, 0.53), (0.28, 0.53)], F_LIT)  # seat top
        poly([(0.28, 0.53), (0.78, 0.53), (0.78, 0.59), (0.28, 0.59)], F_MID)  # seat edge
        ln([(0.71, 0.52), (0.73, 0.37)], 0.055, F_MID)                      # arm support
        ln([(0.29, 0.33), (0.75, 0.36)], 0.06, F)                           # arm rail
        knob(0.76, 0.36, 0.04, F_LIT)                                       # arm scroll
    else:
        # Front (south) and back (north). The tell is the runners: two long skids
        # running past the chair at BOTH ends, widening towards the viewer, each end
        # rolled up off the floor. The chair stands on them: legs down to the
        # runners, arms tied into the back posts, a back tall enough to rise over
        # the seat.
        front = facing == "south"

        def runner(x, y_far, y_near):
            w_far, w_near = 0.04, 0.066                                     # perspective
            cv.soft_shadow((x - w_near / 2, y_far, x + w_near / 2, y_near), off=(0.012, 0.012))
            poly([(x - w_far / 2, y_far), (x + w_far / 2, y_far),
                  (x + w_near / 2, y_near), (x - w_near / 2, y_near)], F_WALL)
            poly([(x - w_far / 2, y_far), (x - w_far / 2 + 0.012, y_far),
                  (x - w_near / 2 + 0.016, y_near), (x - w_near / 2, y_near)], F)  # lit edge
            knob(x, y_near + 0.012, w_near * 0.62, F_WALL)                 # near end rolls up
            knob(x, y_near - 0.004, w_near * 0.55, F_LIT)
            knob(x, y_far - 0.006, w_far * 0.6, F)                         # far end lifts away

        RX = (0.29, 0.71)
        if front:
            for x in RX:
                runner(x, 0.24, 0.90)
            for x0, x1 in ((0.27, 0.25), (0.73, 0.75)):
                ln([(x0, 0.50), (x1, 0.06)], 0.07, F)                        # back posts
                knob(x1, 0.05, 0.043, F_LIT)                                  # finials
            # The shade behind the spindles runs up under the crest rail, so there
            # is no enclosed gap for the silhouette to fill black.
            poly([(0.29, 0.10), (0.71, 0.10), (0.71, 0.46), (0.29, 0.46)], F_WALL)
            for x in (0.35, 0.425, 0.5, 0.575, 0.65):                          # spindles
                ln([(x, 0.15), (x, 0.45)], 0.034, F_MID)
            ln([(0.25, 0.14), (0.5, 0.085), (0.75, 0.14)], 0.08, F)            # arched crest rail
            ln([(0.26, 0.135), (0.5, 0.08), (0.74, 0.135)], 0.022, F_LIT)
            poly([(0.26, 0.45), (0.74, 0.45), (0.79, 0.69), (0.21, 0.69)], F)  # seat top
            poly([(0.26, 0.45), (0.74, 0.45), (0.745, 0.475), (0.255, 0.475)], F_MID)
            poly([(0.21, 0.69), (0.79, 0.69), (0.79, 0.745), (0.21, 0.745)], F_WALL)  # apron
            for y in (0.53, 0.59, 0.65):                                       # slats
                f = (y - 0.45) / 0.24
                cv.rect((0.26 - 0.05 * f, y - 0.003, 0.74 + 0.05 * f, y + 0.003), SEAM)
            for x in RX:
                ln([(x - 0.04 if x < 0.5 else x + 0.04, 0.74), (x, 0.83)], 0.058, F_MID)  # front legs
            for (xb, xf) in ((0.26, 0.19), (0.74, 0.81)):
                ln([(xf, 0.66), (xf, 0.73)], 0.05, F_MID)                     # arm support
                ln([(xb, 0.30), (xf, 0.64)], 0.065, F)                        # arm rail
                knob(xf, 0.655, 0.045, F_LIT)                                  # scroll
        else:
            # The far ends only just clear the seat: long enough to read as runners
            # running on past the chair, short enough not to read as posts.
            for x in RX:
                runner(x, 0.22, 0.93)
            poly([(0.27, 0.27), (0.73, 0.27), (0.76, 0.50), (0.24, 0.50)], F)  # seat beyond the back
            poly([(0.27, 0.27), (0.73, 0.27), (0.73, 0.295), (0.27, 0.295)], F_LIT)
            for (xf, xb) in ((0.20, 0.26), (0.80, 0.74)):
                ln([(xf, 0.20), (xf, 0.28)], 0.045, F_MID)                    # arm support
                ln([(xf, 0.18), (xb, 0.56)], 0.065, F)                        # arm rail
                knob(xf, 0.18, 0.042, F_LIT)
            for x0, x1 in ((0.27, 0.25), (0.73, 0.75)):
                ln([(x0, 0.86), (x1, 0.30)], 0.072, F)                        # back posts
                knob(x1, 0.29, 0.043, F_LIT)
            poly([(0.29, 0.34), (0.71, 0.34), (0.71, 0.72), (0.29, 0.72)], F_WALL)
            for x in (0.35, 0.425, 0.5, 0.575, 0.65):
                ln([(x, 0.38), (x, 0.71)], 0.034, F_MID)
            ln([(0.25, 0.37), (0.5, 0.315), (0.75, 0.37)], 0.08, F)            # crest rail
            ln([(0.26, 0.365), (0.5, 0.31), (0.74, 0.365)], 0.022, F_LIT)
            ln([(0.27, 0.73), (0.73, 0.73)], 0.05, F_MID)                     # lower back rail
            for x in RX:
                ln([(x - 0.02 if x < 0.5 else x + 0.02, 0.76), (x, 0.86)], 0.058, F_MID)  # rear legs

    cv.silhouette({"north", "east", "south", "west"}, ring=5 * SS)
    cv.save(rocker_path(kind, facing))


# The glider's frame is painted white and never takes the stuff colour.
PAINT_LIT, PAINT, PAINT_MID, PAINT_WALL = (252, 251, 248), (238, 237, 233), (216, 215, 210), (182, 181, 176)


def draw_glider(facing):
    """The cloth chair: a nursery glider rocker.

    Overstuffed and upholstered in the stuff: a tall back cushion in three
    channel-tufted pillows, pillow arm pads and a thick seat cushion. The frame is
    white paint (black in the mask) and stands on a FLAT base: a glider swings
    on links rather than rocking on curved runners, so there are no runners here.
    """
    cv = Canvas()
    fr = lambda pts, c: cv.poly(pts, c, False)                              # frame (untinted)
    fl = lambda pts, w, c: cv.line(pts, w, c, False)
    cu = lambda pts, c: cv.poly(pts, c)                                     # cushion (stuff)
    blob = lambda r, c: cv.ellipse(r, c)
    cv.soft_shadow((0.12, 0.84, 0.88, 0.95), off=(0.0, 0.0))

    def pillow(x0, y0, x1, y1):
        """One overstuffed channel: a rounded pad, lit on top, shaded underneath."""
        rad = min(x1 - x0, y1 - y0) * 0.45
        blob((x0, y0, x0 + 2 * rad, y1), WALL)
        blob((x1 - 2 * rad, y0, x1, y1), WALL)
        cu([(x0 + rad, y0), (x1 - rad, y0), (x1 - rad, y1), (x0 + rad, y1)], WALL)
        blob((x0, y0, x0 + 2 * rad, y1 - 0.02), TOP)
        blob((x1 - 2 * rad, y0, x1, y1 - 0.02), TOP)
        cu([(x0 + rad, y0), (x1 - rad, y0), (x1 - rad, y1 - 0.02), (x0 + rad, y1 - 0.02)], TOP)
        cu([(x0 + rad, y0 + 0.012), (x1 - rad, y0 + 0.012), (x1 - rad, y0 + 0.03), (x0 + rad, y0 + 0.03)], TOP_LIT)

    if facing == "south":
        # Glider base: two flat skids on the floor and a front stretcher.
        for x0, x1 in ((0.17, 0.29), (0.71, 0.83)):
            fr([(x0 + 0.02, 0.74), (x1 - 0.02, 0.74), (x1, 0.93), (x0, 0.93)], PAINT_WALL)
            fr([(x0 + 0.02, 0.74), (x1 - 0.02, 0.74), (x1 - 0.015, 0.78), (x0 + 0.015, 0.78)], PAINT)
        fr([(0.24, 0.86), (0.76, 0.86), (0.76, 0.90), (0.24, 0.90)], PAINT_MID)
        # Glide links: short angled arms between base and chair, the mechanism's tell.
        for x in (0.23, 0.77):
            fl([(x, 0.84), (x + (0.03 if x < 0.5 else -0.03), 0.74)], 0.04, PAINT_MID)
        # Back frame behind the cushion: solid, so no gap between cushion and arm
        # is left enclosed for the silhouette to fill black.
        fr([(0.17, 0.05), (0.83, 0.05), (0.83, 0.66), (0.17, 0.66)], PAINT)
        fl([(0.19, 0.05), (0.5, 0.025), (0.81, 0.05)], 0.06, PAINT)
        # Back cushion: three stacked channels, biggest at the top where it rolls over.
        pillow(0.22, 0.03, 0.78, 0.20)
        pillow(0.23, 0.18, 0.77, 0.33)
        pillow(0.24, 0.31, 0.76, 0.46)
        # Seat box and a thick seat cushion.
        fr([(0.19, 0.64), (0.81, 0.64), (0.81, 0.75), (0.19, 0.75)], PAINT_MID)
        fr([(0.19, 0.64), (0.81, 0.64), (0.81, 0.66), (0.19, 0.66)], PAINT_LIT)
        cu([(0.26, 0.45), (0.74, 0.45), (0.77, 0.60), (0.23, 0.60)], TOP)
        cu([(0.26, 0.45), (0.74, 0.45), (0.745, 0.47), (0.255, 0.47)], TOP_LIT)
        cu([(0.23, 0.60), (0.77, 0.60), (0.77, 0.665), (0.23, 0.665)], WALL)  # cushion front
        # Arms: wide flat white side panels with a pillow pad on top.
        for x0, x1 in ((0.12, 0.24), (0.76, 0.88)):
            fr([(x0, 0.40), (x1, 0.40), (x1, 0.76), (x0, 0.76)], PAINT)
            fr([(x0, 0.70), (x1, 0.70), (x1, 0.76), (x0, 0.76)], PAINT_WALL)
            fr([(x0, 0.40), (x0 + 0.02, 0.40), (x0 + 0.02, 0.76), (x0, 0.76)], PAINT_LIT)
            pillow(x0 - 0.005, 0.30, x1 + 0.005, 0.45)

    elif facing == "north":
        # From behind: the back of the frame is nearest us; arms and base run away.
        for x0, x1 in ((0.17, 0.29), (0.71, 0.83)):
            fr([(x0 + 0.03, 0.18), (x1 - 0.03, 0.18), (x1, 0.94), (x0, 0.94)], PAINT_WALL)
            fr([(x0 + 0.03, 0.18), (x1 - 0.03, 0.18), (x1 - 0.028, 0.22), (x0 + 0.028, 0.22)], PAINT)
        fr([(0.14, 0.24), (0.86, 0.24), (0.86, 0.60), (0.14, 0.60)], PAINT_MID)  # seat box, beyond
        # Arm panels and pads, beyond the back so higher up the screen.
        for x0, x1 in ((0.12, 0.24), (0.76, 0.88)):
            fr([(x0, 0.22), (x1, 0.22), (x1, 0.60), (x0, 0.60)], PAINT)
            pillow(x0 - 0.005, 0.15, x1 + 0.005, 0.28)
        cu([(0.24, 0.26), (0.76, 0.26), (0.76, 0.40), (0.24, 0.40)], TOP)      # seat, glimpsed
        # The back: white frame round the back of the cushion.
        fr([(0.20, 0.30), (0.80, 0.30), (0.80, 0.86), (0.20, 0.86)], PAINT)
        fr([(0.20, 0.30), (0.80, 0.30), (0.80, 0.33), (0.20, 0.33)], PAINT_LIT)
        fr([(0.20, 0.80), (0.80, 0.80), (0.80, 0.86), (0.20, 0.86)], PAINT_WALL)
        pillow(0.20, 0.22, 0.80, 0.36)                                          # cushion rolling over the top
        cu([(0.26, 0.38), (0.74, 0.38), (0.74, 0.78), (0.26, 0.78)], WALL)     # back of the cushion
        for y in (0.51, 0.64):                                                  # channel seams through
            cv.rect((0.26, y - 0.004, 0.74, y + 0.004), SEAM)
        fr([(0.24, 0.87), (0.76, 0.87), (0.76, 0.91), (0.24, 0.91)], PAINT_MID)  # rear stretcher

    elif facing == "east":
        # Side profile, facing right: flat base, glide links, reclined overstuffed back.
        fr([(0.10, 0.87), (0.90, 0.87), (0.88, 0.93), (0.12, 0.93)], PAINT_WALL)  # base skid
        fr([(0.10, 0.87), (0.90, 0.87), (0.90, 0.885), (0.10, 0.885)], PAINT)
        for xb, xt in ((0.26, 0.31), (0.70, 0.65)):                               # glide links
            fl([(xb, 0.87), (xt, 0.73)], 0.045, PAINT_MID)
        fr([(0.18, 0.66), (0.84, 0.66), (0.84, 0.74), (0.18, 0.74)], PAINT_MID)   # seat rail
        fl([(0.22, 0.68), (0.10, 0.05)], 0.07, PAINT)                            # reclined back post
        # Back cushion: one thick pad up the reclined back, a darker underside, the
        # rolled top, and the channel seams across it as tone steps.
        cv.line([(0.285, 0.62), (0.19, 0.11)], 0.17, WALL)
        cv.line([(0.27, 0.60), (0.18, 0.10)], 0.15, TOP)
        cv.line([(0.24, 0.58), (0.15, 0.10)], 0.035, TOP_LIT)
        for (ax, ay), (bx, by) in (((0.17, 0.27), (0.30, 0.245)), ((0.20, 0.43), (0.33, 0.405))):
            cv.line([(ax, ay), (bx, by)], 0.012, SEAM)
        # Thick seat cushion.
        cu([(0.26, 0.54), (0.80, 0.54), (0.80, 0.66), (0.26, 0.66)], TOP)
        cu([(0.26, 0.54), (0.80, 0.54), (0.80, 0.56), (0.26, 0.56)], TOP_LIT)
        cu([(0.26, 0.62), (0.80, 0.62), (0.80, 0.66), (0.26, 0.66)], WALL)
        # Arm: a flat white panel from the back to a curved front, pad on top.
        fr([(0.28, 0.44), (0.80, 0.44), (0.84, 0.50), (0.84, 0.74), (0.28, 0.74)], PAINT)
        fr([(0.28, 0.60), (0.76, 0.60), (0.76, 0.74), (0.28, 0.74)], PAINT_MID)
        fr([(0.28, 0.44), (0.80, 0.44), (0.81, 0.455), (0.28, 0.455)], PAINT_LIT)
        pillow(0.28, 0.36, 0.72, 0.47)

    cv.silhouette({"north", "east", "south", "west"}, ring=5 * SS)
    cv.save(rocker_path("Cloth", facing), rocker_path("Cloth", facing, mask=True))


def mirror_east_to_west(kind):
    """Graphic_Multi would mirror east for west anyway; write it so every view exists."""
    for mask in ((False, True) if kind == "Cloth" else (False,)):
        Image.open(rocker_path(kind, "east", mask)).transpose(Image.FLIP_LEFT_RIGHT).save(
            rocker_path(kind, "west", mask))


def main():
    for d in (TABLE_DIR, SECT_DIR, ROCKER_DIR):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    for i in range(16):
        draw_table(i)
    for i, c in corner_variants():
        draw_table(i, c)
    for facing in FACINGS:
        for cw in SIDE_STATES:
            for ccw in SIDE_STATES:
                for back in ("", "b", "p"):
                    draw_sectional(facing, cw, ccw, back)
        # The def's own Graphic_Multi (blueprint, minified, placing ghost) is the
        # free-standing seat. Graphic_Multi masks append "m" with NO underscore.
        shutil.copy(sect_path(facing, "a", "a"), f"{SECT_DIR}/Slopkea_Sectional_{facing}.png")
        shutil.copy(sect_path(facing, "a", "a", True), f"{SECT_DIR}/Slopkea_Sectional_{facing}m.png")
    for kind in ROCKER_KINDS:
        for facing in FACINGS:
            draw_rocking_chair(kind, facing)
        mirror_east_to_west(kind)
    import draw_modular
    rugs = draw_modular.draw_all()
    import draw_kitchen
    draw_kitchen.draw_all()
    import draw_kitchen_tall
    draw_kitchen_tall.draw_all()
    import draw_more
    draw_more.draw_all()
    import draw_pit
    draw_pit.draw_all()
    import draw_swing
    draw_swing.draw_all()
    print(f"drew 16 table and 36 sectional variants, 2 rocking chairs, "
          f"16 desk, {rugs} rug and 16 shelf variants, 48 kitchen and 16 bookcase variants, "
          f"16 each of bench, wardrobe, divider and planter")


# Pieces modelled in 3D (Source/Art3D). Their committed renders replace the 2D
# drawing: render name -> texture path (no extension). Masks follow the
# Graphic_Multi rule ("<rot>m", no underscore); the table and the wooden rocker are
# all stuff (plain Cutout), so they have none.
ART3D = "Source/Art3D/out"


def art3d_targets():
    for f in FACINGS:
        yield f"RockerWood_{f}", f"{ROCKER_DIR}/Slopkea_RockingChairWood_{f}", None   # all wood: Cutout
        yield f"Glider_{f}", f"{ROCKER_DIR}/Slopkea_RockingChairCloth_{f}", f"{ROCKER_DIR}/Slopkea_RockingChairCloth_{f}m"
        yield f"Papasan_{f}", f"{ROOT}/Papasan/Slopkea_Papasan_{f}", f"{ROOT}/Papasan/Slopkea_Papasan_{f}m"
        for k in ("Daybed", "Rattan", "Platform"):
            yield f"Swing{k}_{f}", f"{ROOT}/Swing/Slopkea_Swing{k}_{f}", f"{ROOT}/Swing/Slopkea_Swing{k}_{f}m"
        for cw in "oj":
            for ccw in "oj":
                b = f"{ROOT}/Bench/Slopkea_Bench_{f}_{cw}{ccw}"
                yield f"Bench_{f}_{cw}{ccw}", b, b + "_m"
        # The def's own Graphic_Multi (blueprint, minified, ghost) is the lone bench.
        yield f"Bench_{f}_oo", f"{ROOT}/Bench/Slopkea_Bench_{f}", f"{ROOT}/Bench/Slopkea_Bench_{f}m"
        for cw in "ajc":
            for ccw in "ajc":
                for back in ("", "b", "p"):
                    v = f"{f}_{cw}{ccw}{back}"
                    yield f"Sectional_{v}", f"{SECT_DIR}/Slopkea_Sectional_{v}", f"{SECT_DIR}/Slopkea_Sectional_{v}_m"
        # The def's own Graphic_Multi (blueprint, minified, ghost) is the free-standing seat.
        yield f"Sectional_{f}_aa", f"{SECT_DIR}/Slopkea_Sectional_{f}", f"{SECT_DIR}/Slopkea_Sectional_{f}m"
    for f in FACINGS:
        for kind in ("Shelf", "Wardrobe"):
            for cw in "oj":
                for ccw in "oj":
                    b = f"{ROOT}/{kind}/Slopkea_{kind}_{f}_{cw}{ccw}"
                    yield f"{kind}_{f}_{cw}{ccw}", b, b + "_m"
            yield f"{kind}_{f}_oo", f"{ROOT}/{kind}/Slopkea_{kind}_{f}", f"{ROOT}/{kind}/Slopkea_{kind}_{f}m"
    K = f"{ROOT}/Kitchen"
    for f in FACINGS:
        for m in ("Cabinet", "Sink", "Hob", "Hutch", "Oven", "Fridge", "WallCab"):
            for cw in "oj":
                for ccw in "oj":
                    for b in ("", "b"):
                        v = f"{m}_{f}_{cw}{ccw}{b}"
                        yield v, f"{K}/Slopkea_{v}", f"{K}/Slopkea_{v}_m"
            if m != "WallCab":                     # the def graphics: the free-standing unit
                yield f"{m}_{f}_oo", f"{K}/Slopkea_{m}_{f}", f"{K}/Slopkea_{m}_{f}m"
    from draw_modular import rug_variants as _rv
    for i, c in _rv():
        yield f"Rug_{i}_{c}", f"{ROOT}/Rug/Slopkea_Rug_{i}_{c}", None         # all stuff: Cutout, no mask
    PIT = f"{ROOT}/Pit"                     # the 3D lounge pit (0.9.42), placed over draw_pit's 2D one
    for f in FACINGS:
        for cw in "ajc":
            for ccw in "ajc":
                for back in ("", "b", "p"):
                    v = f"{f}_{cw}{ccw}{back}"
                    yield f"PitSeat_{v}", f"{PIT}/Slopkea_PitSeat_{v}", f"{PIT}/Slopkea_PitSeat_{v}_m"
        yield f"PitSeat_{f}_aa", f"{PIT}/Slopkea_PitSeat_{f}", f"{PIT}/Slopkea_PitSeat_{f}m"
    from draw_modular import rug_variants
    for i, c in rug_variants():
        yield f"Pit_{i}_{c}", f"{PIT}/Slopkea_Pit_{i}_{c}", f"{PIT}/Slopkea_Pit_{i}_{c}_m"
    from slopkea_units import corner_variants, variant_name
    for i, c in [(i, 0) for i in range(16)] + list(corner_variants()):
        v = variant_name(i, c)
        yield f"Table_{v}", f"{TABLE_DIR}/Slopkea_Table_{v}", None
        yield f"Desk_{v}", f"{ROOT}/Desk/Slopkea_Desk_{v}", f"{ROOT}/Desk/Slopkea_Desk_{v}_m"
        yield f"Planter_{v}", f"{ROOT}/Planter/Slopkea_Planter_{v}", f"{ROOT}/Planter/Slopkea_Planter_{v}_m"
    for i in range(16):
        yield f"Divider_{i}", f"{ROOT}/Divider/Slopkea_Divider_{i}", f"{ROOT}/Divider/Slopkea_Divider_{i}_m"


def place_3d():
    n = 0
    for name, tex, mask in art3d_targets():
        shutil.copy(f"{ART3D}/{name}.png", tex + ".png")
        if mask:
            shutil.copy(f"{ART3D}/{name}_m.png", mask + ".png")
        n += 1
    print(f"placed {n} 3D-rendered textures")


if __name__ == "__main__":
    main()
    place_3d()
