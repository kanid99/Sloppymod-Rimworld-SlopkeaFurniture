"""SÄNKA conversation pit, drawn in 2D from measurements of the owner's reference picture.

Everything is measured in reference pixels, U = 138 to a cell. Two layers:

* The wood and carpet, `Slopkea_PitF_*` (floor cells) and `Slopkea_PitB_*` (the frame and platform round a seat),
  are quarter cells: each quarter depends only on the two sides it touches, so a few dozen pieces make any shape.
  Name: <NW|NE|SE|SW>_<state of the N or S side><state of the E or W side>, or <quarter>_d<the same two states of the
  neighbours> where both sides join but the cell diagonally between them turns a corner.
    floor states  J joined   L a seat's wooden ledge   T thin frame   S two steps down
    seat states   O open (raised frame, outlined)   J another seat   F pit floor
* The cushions, `Slopkea_PitSeat_<facing>_<cw><ccw>[b|p]`, one cell each, standing on that wood. They take the stuff;
  the wood never does; the carpet takes the floor's.

ConversationPit.cs picks the pieces; pit_layout.py picks them the same way to draw whole pits.
Needs Pillow, numpy and scipy.   python3 Source/Art/draw_pit.py   (from the repo root)
"""
import glob
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

PIT_DIR = "Textures/Things/Building/Furniture/Slopkea/Pit"
CELL, U, SS = 192, 138.0, 3
K = CELL * SS / U                       # canvas pixels to a reference pixel
MARGIN, LAP = 48, 2                     # a quarter's overhang outside the cell, its overlap inside (final pixels)
PAD = MARGIN * SS
N_ = CELL * SS + 2 * PAD
Y, X = np.mgrid[0:N_, 0:N_].astype(np.float32)
X, Y = (X + 0.5 - PAD) / K, (Y + 0.5 - PAD) / K       # reference pixels from the cell's top left corner

WOOD, WOOD_LIT, WOOD_LINE = (150, 104, 62), (170, 126, 82), (92, 59, 31)
RISER, PLATFORM = (105, 70, 39), (92, 64, 36)
QUARTERS = {"NW": ("N", "W"), "NE": ("N", "E"), "SE": ("S", "E"), "SW": ("S", "W")}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


def _noise(seed, sx, sy):
    """Noise that repeats every cell, so pieces meet without a seam."""
    n = CELL * SS
    a = np.random.default_rng(seed).standard_normal((n, n))
    a = nd.gaussian_filter(a, (sy, sx), mode="wrap")
    a = np.clip(a / a.std(), -2.5, 2.5)
    return np.pad(a, PAD, mode="wrap").astype(np.float32)


GRAIN_H = _noise(1, 90, 3.2) * 0.6 + _noise(2, 160, 14) * 0.6
GRAIN_V = _noise(3, 3.2, 90) * 0.6 + _noise(4, 14, 160) * 0.6
PILE = _noise(5, 2.2, 2.2) * 0.7 + _noise(6, 6, 6) * 0.5


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def outside(m):
    """Distance outside a mask, in reference pixels."""
    return nd.distance_transform_edt(~m) / K if m.any() else np.full(m.shape, 1e3)


def inside(m):
    return nd.distance_transform_edt(m) / K


def strip(side, depth, start=-1e3):
    """Along `side`, from `start` (negative: outside the cell) in to `depth`."""
    d = {"N": Y, "S": U - Y, "W": X, "E": U - X}[side]
    return (d >= start) & (d < depth)


class Sheet:
    def __init__(self):
        self.rgb = np.zeros((N_, N_, 3), np.float32)
        self.a = np.zeros((N_, N_), bool)
        self.m = np.zeros((N_, N_), np.float32)     # 1 where the stuff's colour shows

    def fill(self, mask, colour, tint=False, f=None):
        c = np.asarray(colour, np.float32)
        self.rgb[mask] = c if f is None else c * f[mask][:, None]
        self.a |= mask
        self.m[mask] = 1.0 if tint else 0.0

    def shade(self, mask, f):
        self.rgb[mask] *= f

    def wood(self, mask, vertical, colour=WOOD):
        g = np.where(vertical, GRAIN_V, GRAIN_H)
        self.fill(mask, colour, f=1 + 0.035 * g)

    def image(self, clip, box, mask=False):
        """The canvas inside `clip`, cut to `box` (final pixels from the cell's corner), scaled down."""
        a = (self.a & clip).astype(np.float32)
        x0, y0, x1, y1 = [(v * SS + PAD) for v in box]
        w, h = (x1 - x0) // SS, (y1 - y0) // SS
        cut = lambda v: v[y0:y1, x0:x1].reshape(h, SS, w, SS, *v.shape[2:]).mean((1, 3))
        al = cut(a)
        src = np.repeat(self.m[..., None] * 255, 3, 2) if mask else self.rgb
        rgb = cut(src * a[..., None]) / np.maximum(al, 1e-4)[..., None]
        # Colour runs on under the transparent edge, so filtering never picks up black.
        if (al == 0).any() and (al > 0).any():
            i = nd.distance_transform_edt(al == 0, return_distances=False, return_indices=True)
            rgb = rgb[i[0], i[1]]
        if mask:
            return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255]).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ the floor

# Low to high: how far in from the side each level's top reaches, and the face it shows to the south.
LEVELS = (
    ("tread", {"S": {"N": 57, "E": 57, "S": 55, "W": 57}}, 11),
    ("ledge", {"L": {"N": 24, "E": 29, "S": 9, "W": 29}}, 14),
    ("outer", {"T": {s: 16 for s in "NESW"}, "S": {"N": 26, "E": 29, "S": 28, "W": 29}}, 13),
)


def floor(ns, ew, sn, se, diagonal):
    sh = Sheet()
    everywhere = np.ones((N_, N_), bool)
    sh.fill(everywhere, (232, 232, 232), tint=True, f=1 + 0.028 * PILE)
    for name, depths, face in LEVELS:
        dn, de = depths.get(sn, {}).get(ns, 0), depths.get(se, {}).get(ew, 0)
        a, b = strip(ns, dn), strip(ew, de)
        if diagonal:
            m = a & b if dn and de else np.zeros_like(a)
        else:
            m = (a if dn else np.zeros_like(a)) | (b if de else np.zeros_like(a))
        if not m.any():
            continue
        # Its shadow on whatever is below, its face towards us, and a dark line where it ends.
        px_ = lambda v: int(round(v * K))
        down = m.copy()
        for k in range(1, px_(face) + 1):
            down[k:] |= m[:-k]
        d = outside(down)
        lit_from = nd.shift(down, (px_(2), 0), order=0)
        sh.shade((outside(lit_from) < 10) & ~m, 0.80)
        sh.fill((d < 2.8) & ~m, WOOD_LINE)
        sh.fill(down & ~m, RISER, f=1 + 0.05 * GRAIN_H)
        # Mitred corners: each plank's grain follows its own side.
        dist_ns, dist_ew = (Y if ns == "N" else U - Y), (X if ew == "W" else U - X)
        if diagonal:
            vertical = dist_ew / max(de, 1) >= dist_ns / max(dn, 1) if dn and de else np.zeros_like(m)
        elif dn and de:
            vertical = dist_ew * dn < dist_ns * de
        else:
            vertical = np.full(m.shape, bool(de))
        sh.wood(m, vertical)
        edge = inside(m)
        sh.fill(m & (edge < 2.4), WOOD_LIT)
        if name == "ledge":                                   # the cushions' shadow
            near = np.minimum(dist_ns if dn else 1e3, dist_ew if de else 1e3) if not diagonal else np.maximum(dist_ns, dist_ew)
            sh.shade(m & (near < 6), 0.82)
        if name == "outer":                                   # the pit's edge: a thin line, no black
            near = np.minimum(dist_ns if dn else 1e3, dist_ew if de else 1e3) if not diagonal else np.maximum(dist_ns, dist_ew)
            sh.fill(m & (near < 2.6), WOOD_LINE)
    return sh


# ------------------------------------------------------------------ the frame and platform round a seat

FRAME = {"N": 13, "E": 15, "S": 21, "W": 15}   # how far in the raised frame's top reaches
FACE = 17                                       # its south face
RING = 6.5


def base(ns, ew, sn, se, diagonal):
    sh = Sheet()
    cell = np.ones((N_, N_), bool)
    if sn == "O":
        cell &= strip(ns, 1e3, 0)
    if se == "O":
        cell &= strip(ew, 1e3, 0)
    top = np.zeros((N_, N_), bool)
    if diagonal:
        top = strip(ns, FRAME[ns]) & strip(ew, FRAME[ew])
    lo_n = {"N": -1.5, "S": 3}[ns]
    if sn == "O":
        top |= strip(ns, FRAME[ns], lo_n)
        if se == "O":
            top &= strip(ew, 1e3, -1.5)
        if se == "F":                                         # the frame stops where the pit's floor begins
            top &= strip(ew, 1e3, RING)
    if se == "O":
        v = strip(ew, FRAME[ew], -1.5)
        if sn == "O":
            v &= strip(ns, 1e3, lo_n)
        if sn == "F":
            v &= strip(ns, 1e3, RING if ns == "N" else RING + FACE + 6)
        top |= v
    face = np.zeros_like(top)
    if ns == "S" and (sn == "O" or (se == "O" and sn == "F")):
        n = int(FACE * K)
        for k in range(1, n + 1):
            face[k:] |= top[:-k]
        face &= ~top
        face &= Y > (U - 40)
        if sn == "O":
            face &= Y > U - 3.5
    sh.fill(cell, PLATFORM, f=1 + 0.05 * GRAIN_H)
    solid = top | face
    # Black round everything raised that faces outwards, not along its cushions.
    ring = (outside(solid) < RING) & ~solid
    keep = np.zeros_like(ring)
    if sn == "O":
        keep |= strip(ns, 0 if ns == "N" else 3.5) & ~strip(ns, -1e3)
    if se == "O":
        keep |= strip(ew, 0)
    if sn == "F" and se == "O":
        keep |= strip(ns, RING + 0.5) & strip(ew, FRAME[ew] + RING)
    if se == "F" and sn == "O":
        keep |= strip(ew, RING + 0.5) & strip(ns, FRAME[ns] + RING)
    sh.fill(ring & keep, (0, 0, 0))
    sh.fill(face, RISER, f=1 + 0.05 * GRAIN_V)
    dist_ns, dist_ew = (Y if ns == "N" else U - Y), (X if ew == "W" else U - X)
    vertical = np.full(top.shape, se == "O")
    if sn == "O" and se == "O":
        vertical = dist_ew * FRAME[ns] < dist_ns * FRAME[ew]
    sh.wood(top, vertical)
    if face.any():
        sh.fill(top & nd.shift(face, (-int(2.4 * K), 0), order=0), WOOD_LIT)
    return sh


# ------------------------------------------------------------------ the cushions

LIT, DARK, SEAM, EDGE = 1.0, 0.77, 0.60, 0.42
BACK = {"N": 43, "E": 38, "S": 27, "W": 38}         # how much of each back shows
INSET = {"N": 17, "E": 18, "S": 24, "W": 18}        # cushions start inside the frame
FRONT = {"N": 2.5, "E": 4, "S": 2.5, "W": 4}
ARM = 17
SIDES = {"north": "N", "east": "E", "south": "S", "west": "W"}
CW = {"N": "E", "E": "S", "S": "W", "W": "N"}


def rounded(x0, y0, x1, y1, r):
    """r: radii for the NW, NE, SE, SW corners."""
    m = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    for (cx, cy, sx, sy), q in zip(((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)), r):
        ox, oy = cx + sx * q, cy + sy * q
        m &= ~(((X - ox) * sx < 0) & ((Y - oy) * sy < 0) & (np.hypot(X - ox, Y - oy) > q))
    return m


def cushions(facing, cw, ccw, back):
    f = SIDES[facing]
    states = {CW[f]: cw, OPP[CW[f]]: ccw}
    backs = ([] if back == "p" else [OPP[f]]) + [s for s, v in states.items() if v == "c"]
    arms = [s for s, v in states.items() if v == "a"]
    if back == "p" and "c" in (cw, ccw):
        backs = []
    joined = [s for s, v in states.items() if v == "j"]
    # In a corner the seat in front carries on from this one.
    if any(v == "c" for v in states.values()):
        joined.append(f)
    front = [f] if f not in joined else []
    ins = {}
    for s in "NESW":
        ins[s] = 0.0 if s in joined else FRONT[s] if s in front else INSET[s]
    x0, y0, x1, y1 = ins["W"], ins["N"], U - ins["E"], U - ins["S"]
    rad = [17 if a in backs and b in backs else 11 for a, b in (("N", "W"), ("N", "E"), ("S", "E"), ("S", "W"))]
    body = rounded(x0, y0, x1, y1, rad)
    v = np.full((N_, N_), LIT, np.float32)
    to = {"N": Y - y0, "S": y1 - Y, "W": X - x0, "E": x1 - X}
    if front:
        if f == "S":
            v *= 1 - (1 - DARK) * smooth(19, 13, to["S"])
        elif f in "EW":
            v *= 1 - (1 - DARK) * smooth(17, 9, to[f])
        else:
            v *= 1 + 0.03 * smooth(12, 4, to["N"])
    # Backs: lit along the top, darker down the side that faces the sitter. An L where two meet.
    bm = np.zeros_like(body)
    for s in backs:                                            # each back is a cushion of its own, round at its ends
        r = [x0, y0, x1, y1]
        r[{"N": 3, "S": 1, "W": 2, "E": 0}[s]] = {"N": y0, "S": y1, "W": x0, "E": x1}[s] + BACK[s] * (1 if s in "NW" else -1)
        ends = [o for o in joined if o not in backs and o not in (s, OPP[s])]
        q = [10 if {a, b} & set(ends) and OPP[s] in (a, b) else 0
             for a, b in (("N", "W"), ("N", "E"), ("S", "E"), ("S", "W"))]
        bm |= rounded(*r, q)
    if len(backs) > 1:                                         # the fold is soft
        bm = nd.gaussian_filter(bm.astype(np.float32), 5 * K) > 0.5
        for s in backs:
            bm |= to[s] < BACK[s] * 0.6
        # Where the seats of both runs meet, the corner cushion rolls over.
        ex, ey = (x1 if "W" in backs else x0), (y1 if "N" in backs else y0)
        if len(backs) == 2 and len(joined) == 2:
            v *= 1 - (1 - DARK) * 0.9 * smooth(24, 13, np.hypot(X - ex, Y - ey))
    bm &= body
    out_b = outside(bm)
    if backs:
        v *= 1 - 0.17 * smooth(13, 0, out_b) * ~bm
        t = {s: to[s] / BACK[s] for s in backs}
        near = np.min(np.stack([t[s] for s in backs]), 0)
        bv = LIT - (LIT - DARK) * smooth(0.42, 0.62, near)
        if "S" in backs:
            low = LIT - (LIT - DARK) * smooth(0.60, 0.30, t["S"])
            bv = np.where(t["S"] <= near + 1e-6, low, bv)
        v = np.where(bm, bv, v)
    lines = np.zeros_like(body)
    lines |= bm & (inside(bm) < 1.0) & (inside(body) > 1.6)
    lines |= ~bm & (out_b < 1.6) & bool(backs)
    # Arms: a roll at each open end, over the back's lower half (behind it when the back is nearest us).
    am = np.zeros_like(body)
    for s in arms:
        r = {"N": [x0, y0, x1, y0 + ARM], "S": [x0, y1 - ARM, x1, y1], "W": [x0, y0, x0 + ARM, y1], "E": [x1 - ARM, y0, x1, y1]}[s]
        for b in backs:
            if b != OPP[s] and b in "NEW":
                cut = BACK[b] * (0.62 if b == "N" else 0.86)
                if b == "N": r[1] = y0 + cut
                if b == "W": r[0] = x0 + cut
                if b == "E": r[2] = x1 - cut
        roll = rounded(*r, [8] * 4) & body
        if "S" in backs:
            roll &= ~bm
        roll_t = to[s] / ARM
        rv = 1.05 - 0.22 * smooth(0.45, 1.0, roll_t)
        if s != "S" and f == "S":
            rv = rv * (1 - 0.18 * smooth(17, 9, to["S"]))
        v = np.where(roll, rv, v)
        lines &= ~roll
        lines |= roll & (inside(roll) < 1.0) & (inside(body) > 1.6)
        lines |= ~roll & ~(bm if "S" in backs else np.zeros_like(bm)) & (outside(roll) < 1.6) & body
        am |= roll
    # Buttons: four in the seat, each pulling the cloth into a little cross; a row of studs along each back.
    sx0 = x0 + (BACK["W"] if "W" in backs else ARM if "W" in arms else 0)
    sx1 = x1 - (BACK["E"] if "E" in backs else ARM if "E" in arms else 0)
    sy0 = y0 + (BACK["N"] if "N" in backs else ARM if "N" in arms else 0)
    sy1 = y1 - (BACK["S"] if "S" in backs else ARM if "S" in arms else 0)
    if front and f == "S": sy1 -= 14
    if front and f == "E": sx1 -= 12
    if front and f == "W": sx0 += 12
    for fx in (0.27, 0.73):
        for fy in (0.27, 0.73):
            cx, cy = sx0 + (sx1 - sx0) * fx, sy0 + (sy1 - sy0) * fy
            dx, dy = X - cx, Y - cy
            d = np.hypot(dx, dy)
            crease = (np.minimum(abs(dx * 0.7 - dy), abs(dx * 0.7 + dy)) < 1.7 * np.clip(1 - d / 13, 0, 1)) & (d < 13)
            here = v[int((cy * K) + PAD), int((cx * K) + PAD)]
            v[crease] = here * 0.80
            v[d < 4.3] = here * 0.60
            v[d < 2.3] = here * 0.90
    corner = len(backs) > 1
    for s in backs:
        along0, along1 = (x0, x1) if s in "NS" else (y0, y1)
        for b in backs:
            if b == s: continue
            if b in "WN": along0 += BACK[b]
            else: along1 -= BACK[b]
        for a in arms:
            if a in "WN" and s != "S": along0 += ARM * 0.6
            elif a in "ES" and s != "S": along1 -= ARM * 0.6
        dist = {"N": 0.68, "S": 0.40, "E": 0.44, "W": 0.44}[s] * BACK[s]
        for k in ((0.27, 0.77) if corner else (0.18, 0.5, 0.82)):
            p = along0 + (along1 - along0) * k
            cx, cy = {"N": (p, y0 + dist), "S": (p, y1 - dist), "W": (x0 + dist, p), "E": (x1 - dist, p)}[s]
            dot = np.hypot(X - cx, Y - cy)
            v[dot < 3.0] = np.minimum(v[dot < 3.0], 0.60)
    v[lines & body] = SEAM
    # Dark all round, thinner and softer where the next cushion joins.
    e = inside(body)
    rim = body & (e < 3.4)
    soft = np.zeros_like(rim)
    for s in joined:
        soft |= (to[s] < 1.9)
    hard = np.zeros_like(rim)
    for s in "NESW":
        if s not in joined:
            hard |= to[s] < 9.5
    v[rim & hard] = EDGE
    v[body & soft & ~(rim & hard)] = SEAM
    sh = Sheet()
    sh.fill(body, (240, 240, 240), tint=True, f=v)
    return sh


# ------------------------------------------------------------------ names and files

def quarter_box(q):
    x0, x1 = (-MARGIN, CELL // 2 + LAP) if "W" in q else (CELL // 2 - LAP, CELL + MARGIN)
    y0, y1 = (-MARGIN, CELL // 2 + LAP) if "N" in q else (CELL // 2 - LAP, CELL + MARGIN)
    return x0, y0, x1, y1


def quarter_clip(q, open_ns, open_ew):
    """A quarter overhangs its cell only at the pit's own edge."""
    ns, ew = QUARTERS[q]
    lap = LAP * U / CELL
    c = np.ones((N_, N_), bool)
    if not open_ns: c &= strip(ns, 1e3, -lap)
    if not open_ew: c &= strip(ew, 1e3, -lap)
    return c


def floor_pieces():
    for q, (ns, ew) in QUARTERS.items():
        for a in "JLTS":
            for b in "JLTS":
                yield q, a, b, False
        for a, b in ["TT", "TS", "ST", "SS", "LL"]:
            yield q, a, b, True


def base_pieces():
    for q in QUARTERS:
        for a in "OJF":
            for b in "OJF":
                yield q, a, b, False
        yield q, "O", "O", True


def piece_name(kind, q, a, b, diagonal):
    return f"Slopkea_Pit{kind}_{q}_{'d' if diagonal else ''}{a}{b}"


def pitseat_path(facing, cw, ccw, mask=False, back=False):
    suffix = back if isinstance(back, str) else ("b" if back else "")
    return f"{PIT_DIR}/Slopkea_PitSeat_{facing}_{cw}{ccw}{suffix}{'_m' if mask else ''}.png"


def draw_all():
    os.makedirs(PIT_DIR, exist_ok=True)
    for old in glob.glob(PIT_DIR + "/*.png"):
        os.remove(old)
    for q, a, b, d in floor_pieces():
        sh = floor(*QUARTERS[q], a, b, d)
        edge = lambda s: s in "TS" and not d
        args = quarter_clip(q, False, False) & np.ones((N_, N_), bool), quarter_box(q)
        # Floors never overhang: at the pit's edge they stop at the cell.
        if edge(a): args = (args[0] & strip(QUARTERS[q][0], 1e3, 0), args[1])
        if edge(b): args = (args[0] & strip(QUARTERS[q][1], 1e3, 0), args[1])
        n = f"{PIT_DIR}/{piece_name('F', q, a, b, d)}"
        sh.image(*args).save(n + ".png", optimize=True)
        sh.image(*args, mask=True).save(n + "_m.png", optimize=True)
    for q, a, b, d in base_pieces():
        sh = base(*QUARTERS[q], a, b, d)
        sh.image(quarter_clip(q, a == "O" and not d, b == "O" and not d), quarter_box(q)).save(
            f"{PIT_DIR}/{piece_name('B', q, a, b, d)}.png", optimize=True)
    everything = np.ones((N_, N_), bool)
    for facing in SIDES:
        for cw in "ajc":
            for ccw in "ajc":
                for back in ("", "b", "p"):
                    sh = cushions(facing, cw, ccw, back)
                    sh.image(everything, (0, 0, CELL, CELL)).save(pitseat_path(facing, cw, ccw, back=back), optimize=True)
                    sh.image(everything, (0, 0, CELL, CELL), mask=True).save(pitseat_path(facing, cw, ccw, True, back), optimize=True)
    icons()


def icons():
    """What the menu and the placing ghost show: one whole cell, scaled to fit where it overhangs."""
    def whole(kind, states):
        im = Image.new("RGBA", (CELL + 2 * MARGIN,) * 2, (0, 0, 0, 0))
        mk = Image.new("RGB", im.size, (0, 0, 0))
        for q in QUARTERS:
            n = f"{PIT_DIR}/{piece_name(kind, q, states, states, False)}"
            x0, y0, _, _ = quarter_box(q)
            p = Image.open(n + ".png")
            im.alpha_composite(p, (x0 + MARGIN, y0 + MARGIN))
            if os.path.exists(n + "_m.png"):
                mk.paste(Image.open(n + "_m.png"), (x0 + MARGIN, y0 + MARGIN), p.getchannel("A"))
        return im, mk
    im, mk = whole("F", "T")
    box = (MARGIN, MARGIN, MARGIN + CELL, MARGIN + CELL)
    im.crop(box).save(f"{PIT_DIR}/Slopkea_Pit.png", optimize=True)
    mk.crop(box).save(f"{PIT_DIR}/Slopkea_Pit_m.png", optimize=True)
    for facing in SIDES:
        im, mk = whole("B", "O")
        c = Image.open(pitseat_path(facing, "a", "a"))
        im.alpha_composite(c, (MARGIN, MARGIN))
        mk.paste(Image.open(pitseat_path(facing, "a", "a", True)), (MARGIN, MARGIN), c.getchannel("A"))
        r = 24
        box = (MARGIN - 12, MARGIN - 10, MARGIN + CELL + 12, MARGIN + CELL + 14 + r - 24)
        size = (CELL, CELL)
        im.crop(box).resize(size, Image.LANCZOS).save(f"{PIT_DIR}/Slopkea_PitSeat_{facing}.png", optimize=True)
        mk.crop(box).resize(size, Image.LANCZOS).save(f"{PIT_DIR}/Slopkea_PitSeat_{facing}m.png", optimize=True)


if __name__ == "__main__":
    draw_all()
