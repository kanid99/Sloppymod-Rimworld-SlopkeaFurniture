"""Finishing a 3D render into a RimWorld sprite (Pillow only), the same way the
hand-drawn art is finished (Source/Art/slopkea_draw.py, Canvas.silhouette), so
the 3D pieces sit beside vanilla and VFE furniture:

* Squeeze the render into the footprint (scene3d frames floor-south to
  top-north), CELL_PX per cell.
* Edge light: a soft lift towards white just inside up-left-facing edges and a
  sink towards black inside down-right ones - VFE's airbrushed rim, as tone.
* The black ring, inside the silhouette (the sprite never grows past its
  footprint). Black is the silhouette and nothing else.
* Every effect follows open edges only. The silhouette is taken from the mask
  pass, where neighbouring pieces show, and is carried on past joined sides, so a
  seam between two pieces never gets a rim or an outline.
* The mask's red channel says "tint with the stuff colour".
"""
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

CELL_PX = 192
RING_PX = 7               # the 2D art's ring: VFE's outline is ~2.7% of a cell
SIDES = ("north", "east", "south", "west")


def _padded(a, joined, pad, notch=()):
    """`a` padded by `pad` px: carried on past joined sides, empty past open ones.
    A corner between two joined sides is solid unless it is in `notch` (an inside
    corner: the diagonal cell is empty, so the ring turns the corner)."""
    W, H = a.size
    P = Image.new("L", (W + 2 * pad, H + 2 * pad), 0)
    P.paste(a, (pad, pad))
    full_w, full_h = W + 2 * pad - 1, H + 2 * pad - 1
    boxes = {"north": [pad, 0, pad + W - 1, pad - 1], "south": [pad, pad + H, pad + W - 1, full_h],
             "west": [0, pad, pad - 1, pad + H - 1], "east": [pad + W, pad, full_w, pad + H - 1]}
    edges = {"north": (0, 0, W, 1), "south": (0, H - 1, W, H), "west": (0, 0, 1, H), "east": (W - 1, 0, W, H)}
    for side in joined:
        b = boxes[side]
        P.paste(a.crop(edges[side]).resize((b[2] - b[0] + 1, b[3] - b[1] + 1)), (b[0], b[1]))
    d = ImageDraw.Draw(P)
    for v, hz, box in (("north", "west", [0, 0, pad - 1, pad - 1]),
                       ("north", "east", [pad + W, 0, full_w, pad - 1]),
                       ("south", "west", [0, pad + H, pad - 1, full_h]),
                       ("south", "east", [pad + W, pad + H, full_w, full_h])):
        if v in joined and hz in joined and (v, hz) not in notch:
            d.rectangle(box, fill=255)
    return P


def finish(raw, rawm, size_cells, out_png, out_mask, joined=(), ring=RING_PX, paint2d=None, notch=(),
           context=None, ringless=None, ring_only=None):
    """`paint2d(rgb, parts, k)`, if given, is the hand-drawn step: it gets the
    shaded render (RGB, at k times the final size) and `parts`, the regions of
    the parts flagged with scene3d.mark_part ({"G": L image, "B": L image}), and
    returns the RGB with its strokes. It runs
    before the edge light and the ring, so those still finish the sprite.

    `context` maps joined sides to the neighbour's FINISHED sprite (a png path).
    Its real silhouette is then carried on past that side instead of this
    tile's edge, so at an inside corner - where a neighbour with an open front
    squeezes its apron into its cell - the ring turns the corner where the
    neighbour actually ends."""
    w_cells, h_cells = size_cells
    final = (int(round(w_cells * CELL_PX)), int(round(h_cells * CELL_PX)))
    # Work at the render's supersampled scale, reduce at the end (anti-aliased).
    k = max(1, round(Image.open(raw).size[0] / final[0]))
    size = (final[0] * k, final[1] * k)
    ring *= k
    img = Image.open(raw).convert("RGBA").resize(size, Image.LANCZOS)
    m = Image.open(rawm).convert("RGBA").resize(size, Image.LANCZOS)
    thr = lambda im: im.point(lambda v: 255 if v > 127 else 0)
    own = thr(img.getchannel("A"))
    union = ImageChops.lighter(own, thr(m.getchannel("A")))     # with the neighbours
    if notch and context:
        # An inside corner whose neighbours are framed differently (an open front
        # squeezes its cell) can leave them empty further from the corner than
        # this tile's own geometry steps back. Cut this tile back to exactly where
        # both real neighbours are empty, so the ring turns the corner on their
        # line and never runs down a joined edge.
        W, H = size
        for ns, ew in notch:
            nbv, nbh = context.get(ns), context.get(ew)
            if not (nbv and nbh):
                continue
            av = thr(Image.open(nbv).convert("RGBA").getchannel("A").resize(size, Image.LANCZOS))
            ah = thr(Image.open(nbh).convert("RGBA").getchannel("A").resize(size, Image.LANCZOS))
            # Along the vertical neighbour's edge next to us, from the corner inwards.
            row = H - 1 if ns == "north" else 0
            xs = range(W - 1, -1, -1) if ew == "east" else range(W)
            cols = next((n for n, x in enumerate(xs) if av.getpixel((x, row)) > 127), W)
            col = 0 if ew == "east" else W - 1
            ys = range(H) if ns == "north" else range(H - 1, -1, -1)
            rows = next((n for n, y in enumerate(ys) if ah.getpixel((col, y)) > 127), H)
            if cols and rows:
                x0, x1 = (W - cols, W) if ew == "east" else (0, cols)
                y0, y1 = (0, rows) if ns == "north" else (H - rows, H)
                ImageDraw.Draw(own).rectangle([x0, y0, x1 - 1, y1 - 1], fill=0)
                ImageDraw.Draw(union).rectangle([x0, y0, x1 - 1, y1 - 1], fill=0)
    img.putalpha(own)

    pad = CELL_PX * k // 4
    P = _padded(union, set(joined), pad, set(notch))
    for side, path in (context or {}).items():
        nb = thr(Image.open(path).convert("RGBA").getchannel("A").resize(size, Image.LANCZOS))
        W, H = size
        if side == "east":
            P.paste(nb.crop((0, 0, pad, H)), (pad + W, pad))
        elif side == "west":
            P.paste(nb.crop((W - pad, 0, W, H)), (0, pad))
        elif side == "south":
            P.paste(nb.crop((0, 0, W, pad)), (pad, pad + H))
        elif side == "north":
            P.paste(nb.crop((0, H - pad, W, H)), (pad, 0))
    crop = lambda im: im.crop((pad, pad, pad + size[0], pad + size[1]))

    if paint2d:
        parts = {ch: ImageChops.multiply(thr(m.getchannel(ch)), own) for ch in ("G", "B")}
        img = paint2d(img.convert("RGB"), parts, k)
        img.putalpha(own)

    # Edge light and shade, a tenth of a cell deep.
    dd = int(0.10 * CELL_PX * k)
    blur = ImageFilter.GaussianBlur(int(0.05 * CELL_PX * k))
    up_left = P.transform(P.size, Image.AFFINE, (1, 0, -dd, 0, 1, -dd))
    down_right = P.transform(P.size, Image.AFFINE, (1, 0, dd, 0, 1, dd))
    inv = lambda im: im.point(lambda v: 255 - v)
    light = crop(ImageChops.multiply(P, inv(up_left)).filter(blur))
    shade = crop(ImageChops.multiply(P, inv(down_right)).filter(blur))
    light = ImageChops.multiply(light, own).point(lambda v: int(v * 0.30))
    shade = ImageChops.multiply(shade, own).point(lambda v: int(v * 0.22))
    rgb = img.convert("RGB")
    rgb = Image.composite(Image.new("RGB", size, (255, 255, 255)), rgb, light)
    rgb = Image.composite(Image.new("RGB", size, (0, 0, 0)), rgb, shade)

    # The black ring, inside the silhouette.
    er = P
    for _ in range(ring):
        er = er.filter(ImageFilter.MinFilter(3))
    ring_px = ImageChops.subtract(own, crop(er))
    if ringless:
        ring_px = ImageChops.subtract(ring_px, ImageChops.multiply(thr(m.getchannel(ringless)), own))
    if ring_only is not None:
        # Keep the ring only along these cell edges (a pit seat: the outside of the
        # pit), not round edges inside the cell.
        keep = Image.new("L", size, 0)
        kd = ImageDraw.Draw(keep)
        W, H = size
        b = ring + 2
        for side in ring_only:
            kd.rectangle({"north": [0, 0, W, b], "south": [0, H - b, W, H],
                          "west": [0, 0, b, H], "east": [W - b, 0, W, H]}[side], fill=255)
        ring_px = ImageChops.multiply(ring_px, keep)
    rgb.paste((0, 0, 0), (0, 0), ring_px)
    rgb.putalpha(own)
    rgb.resize(final, Image.LANCZOS).save(out_png)

    # Mask: red where the stuff colour goes. Neighbours are black in the mask pass,
    # so the red channel is this tile's only.
    # The ring stays in the mask where it lies over tinted parts: tinting black
    # leaves it black, and the stuff mask then covers the whole piece.
    red = ImageChops.multiply(thr(m.getchannel("R")), own)
    if out_mask:
        Image.merge("RGB", (red, Image.new("L", size, 0), Image.new("L", size, 0))).resize(
            final, Image.LANCZOS).save(out_mask)
    for p in (raw, rawm):
        try:
            os.remove(p)
        except OSError:
            pass
