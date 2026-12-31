"""Shared Blender scene for the Slopkea 3D sprites. Run under Blender's Python
module (`python3.13 -m pip install bpy`; see README.md).

Units: 1 Blender unit = 1 RimWorld cell. +X is east, +Y is north, +Z is up.

The camera never moves. Like the hand-drawn art, a view is made by turning the
MODEL, never the camera or the light, so the light always comes from the top of
the screen:

* Camera: orthographic, tilted TILT degrees from straight down, looking north.
  The render is then stretched vertically by 1/cos(TILT) so a cell's footprint
  is square again. A point of height h then rises h*tan(TILT) up the screen -
  0.58 per cell, the same lift (0.55) the 2D art used.
* Light: a soft sun from the north-west and above, so shadows fall down and to
  the right, plus a grey sky for ambient fill.
* No floor shadow is baked in: RimWorld casts building shadows itself. Parts
  still shade each other (a seat under its arms), softly.
* A second, flat pass (emission only) renders the stuff mask: red where the
  part takes the stuff colour, black where it keeps its own.
"""
import math
import os

import bpy
import bmesh
from mathutils import Vector

TILT = 30.0                      # degrees from straight down
LIFT = math.tan(math.radians(TILT))
CELL_PX = 192
SS = 2                           # render at 2x, then reduce

# Stuff-tinted surfaces are a light neutral grey: RimWorld multiplies the stuff
# colour into them.
TINT = (0.84, 0.84, 0.84)      # sRGB 236, the 2D art's TOP grey


def srgb(c):
    """0-255 sRGB triple to linear 0-1, for Blender colours."""
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(ch(v) for v in c)


# --- scene -------------------------------------------------------------------------

def reset():
    _mats.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = True
    sc.render.filter_size = 1.2
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.57, 0.60, 1)
    bg.inputs[1].default_value = 1.45
    sc.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 1.0
    sun.angle = math.radians(25)      # soft, painterly shadow edges
    so = bpy.data.objects.new("sun", sun)
    sc.collection.objects.link(so)
    # Pointing down, east and south: light from the top-left of the screen.
    d = Vector((0.45, -0.55, -0.85)).normalized()
    so.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return sc


_mats = {}


def mat(name, color=None, rough=0.6, tint=False, metal=0.0, wave=None, noise=None):
    """A material. `tint` ones are the stuff-coloured grey; others take `color`
    (0-255 sRGB). `wave` = (scale, color2) adds woven/banded variation, used for
    rattan and rope."""
    key = (name, color, rough, tint, metal, wave, noise)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    # A tinted material may still be a shade darker than the default grey (seams).
    base = (srgb(color) if color else TINT) if tint else srgb(color)
    p.inputs["Base Color"].default_value = (*base, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if wave:
        scale, c2 = wave
        w = nt.nodes.new("ShaderNodeTexWave")
        w.inputs["Scale"].default_value = scale
        w.inputs["Distortion"].default_value = 1.5
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (*srgb(c2), 1)
        r.color_ramp.elements[1].color = (*base, 1)
        nt.links.new(w.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    if noise:
        # A fine, even grain (felt, carpet pile): noise between the colour and a
        # slightly darker one.
        scale, c2 = noise
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 4.0
        r2 = nt.nodes.new("ShaderNodeValToRGB")
        r2.color_ramp.elements[0].position = 0.35
        r2.color_ramp.elements[1].position = 0.65
        r2.color_ramp.elements[0].color = (*srgb(c2), 1)
        r2.color_ramp.elements[1].color = (*base, 1)
        nt.links.new(nz.outputs["Fac"], r2.inputs["Fac"])
        nt.links.new(r2.outputs["Color"], p.inputs["Base Color"])
    m["slopkea_tint"] = bool(tint)
    _mats[key] = m
    return m


def tinted(name="stuff", rough=0.55):
    return mat(name, tint=True, rough=rough)


# --- geometry helpers --------------------------------------------------------------

def _link(obj, collection=None):
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def box(name, x0, y0, z0, x1, y1, z1, material, bevel=0.02, bevel_sides="all", segments=3):
    """An axis-aligned box from (x0,y0,z0) to (x1,y1,z1). `bevel_sides` limits
    the rounding to the edges on those sides ("all", or a set of "north",
    "south", "east", "west", "top", "bottom"), so a box that continues into the
    next tile can stay square where it is cut."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    me = bpy.data.meshes.new(name)
    if bevel <= 0:
        for e in bm.edges:
            e.smooth = False
    if bevel > 0:
        sides = {"north", "south", "east", "west", "top", "bottom"} if bevel_sides == "all" else set(bevel_sides)
        layer = bm.edges.layers.float.new("bevel_weight_edge")
        eps = 1e-6
        def on(v, side):
            return {"north": abs(v.co.y - y1) < eps, "south": abs(v.co.y - y0) < eps,
                    "east": abs(v.co.x - x1) < eps, "west": abs(v.co.x - x0) < eps,
                    "top": abs(v.co.z - z1) < eps, "bottom": abs(v.co.z - z0) < eps}[side]
        for e in bm.edges:
            a, b = e.verts
            # An edge is rounded only if every face it borders is an allowed side.
            touching = {s for s in ("north", "south", "east", "west", "top", "bottom") if on(a, s) and on(b, s)}
            if touching and touching <= sides:
                e[layer] = 1.0
            else:
                e.smooth = False       # a square edge stays crisp (no shading smear)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    if bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "WEIGHT"
    # A square box is flat-shaded: smooth normals would bend towards its sides and
    # shade a flat top darker towards its edges (a carpet showed every cell).
    for f in ob.data.polygons:
        f.use_smooth = bevel > 0
    return _link(ob)


def cushion(name, x0, y0, z0, x1, y1, z1, material, puff=0.35, cut=()):
    """A soft, rounded cushion: a box, rounded hard and subdivided so it puffs.
    `cut` lists sides where it continues into the next tile (kept square)."""
    sides = {"north", "south", "east", "west", "top", "bottom"} - set(cut)
    r = min(x1 - x0, y1 - y0, z1 - z0) * puff
    ob = box(name, x0, y0, z0, x1, y1, z1, material, bevel=r, bevel_sides=sides, segments=5)
    return ob


def cylinder(name, a, b, radius, material, verts=24):
    """A round rod from point a to point b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=d.length, location=(a + b) / 2)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    ob.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return ob


def ellipsoid(name, center, radii, material, segments=32, rings=16, cut_z=None):
    """A UV sphere scaled to `radii`; `cut_z` keeps only the part below that
    local height (for bowls)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    if cut_z is not None:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > cut_z], context="VERTS")
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    ob.data.materials.append(material)
    for f in ob.data.polygons:
        f.use_smooth = True
    if cut_z is not None:
        sol = ob.modifiers.new("solid", "SOLIDIFY")
        sol.thickness = 0.03
    return _link(ob)


def torus(name, center, major, minor, material, rot=(0, 0, 0)):
    """A rolled rim (a ring)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48,
                                     minor_segments=12, location=center, rotation=rot)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return ob


def curve_path(name, points, radius, material):
    """A round rod along a smooth path through `points` (runners, arms, ropes)."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))
    ob = bpy.data.objects.new(name, cd)
    ob.data.materials.append(material)
    return _link(ob)


def group(objs, name="piece"):
    """Parent `objs` to an empty at the origin, so the whole piece turns as one."""
    root = bpy.data.objects.new(name, None)
    _link(root)
    for o in objs:
        o.parent = root
    return root


def face(root, facing):
    """Turn a piece built facing south (front towards the camera) to `facing`."""
    root.rotation_euler = (0, 0, math.radians({"south": 0, "west": -90, "north": 180, "east": 90}[facing]))


def mark_part(objs, channel="G"):
    """Flag parts for post3d's 2D pass: they show in the mask pass's green (or
    blue) channel, and finish(paint2d=...) gets that region to draw on (weave,
    creases). Tinted parts stay red as well, so the stuff mask is unchanged."""
    for o in objs:
        o["slopkea_part"] = channel


def shadow_only(objs):
    """Neighbouring pieces: they cast shadows and block light, but the camera
    doesn't see them - each tile renders only its own part."""
    for o in objs:
        o.visible_camera = False
        o["slopkea_neighbour"] = True


# --- rendering ---------------------------------------------------------------------

def render(out_png, out_mask, w=1.0, d=1.0, top=0.5, bottom=0.0, x0=None, y0=None):
    """Render the footprint [x0, x0+w] x [y0, y0+d] (cells; default centred on
    the origin) to exactly w x d cells of sprite, like the hand-drawn art: the
    frame runs from the footprint's south edge at height `bottom` up to its
    north edge at height `top`, and is squeezed into the footprint. So height
    pushes down into the cell (a front face eats into the top face) and nothing
    spills past the sprite. Anything above `top` is cut off.

    A joined tile frames its south edge at the tabletop height (bottom = top) so
    the top surface tiles exactly with the next cell's."""
    sc = bpy.context.scene
    x0 = -w / 2 if x0 is None else x0
    y0 = -d / 2 if y0 is None else y0
    t = math.radians(TILT)
    up = Vector((0, math.cos(t), math.sin(t)))
    view = Vector((0, math.sin(t), -math.cos(t)))
    v_bottom = y0 * math.cos(t) + bottom * math.sin(t)
    v_top = (y0 + d) * math.cos(t) + top * math.sin(t)
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    cam.ortho_scale = w
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    co.location = Vector((x0 + w / 2, 0, 0)) + up * ((v_top + v_bottom) / 2) - view * 30
    co.rotation_euler = (t, 0, 0)
    sc.camera = co
    cam.clip_end = 100
    # Render at the true aspect, so the pixels are square; post3d squeezes it.
    sc.render.resolution_x = int(round(w * CELL_PX * SS))
    sc.render.resolution_y = int(round((v_top - v_bottom) / w * w * CELL_PX * SS))
    sc.render.resolution_percentage = 100

    raw = out_png + ".raw.png"
    sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)

    # Mask pass: flat emission, red for stuff-tinted parts, black for the rest.
    saved = {}
    flat = {}

    def flat_mat(c):
        """A flat emission material of colour c (r = tint, g/b = 2D-pass parts)."""
        if c not in flat:
            m = bpy.data.materials.new(f"mask_{c}")
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            e = nt.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = (*c, 1)
            o = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(e.outputs[0], o.inputs[0])
            flat[c] = m
        return flat[c]

    for ob in sc.objects:
        if ob.get("slopkea_neighbour"):
            # In the mask pass the neighbours show (black, alpha only): the outline
            # then runs round the joined shape, not across the seam.
            ob.visible_camera = True
        if ob.type in ("MESH", "CURVE") and ob.data.materials:
            saved[ob.name] = list(ob.data.materials)
            part = ob.get("slopkea_part")
            part = "G" if part is True else part
            for i, m in enumerate(ob.data.materials):
                if ob.get("slopkea_neighbour"):
                    ob.data.materials[i] = flat_mat((0, 0, 0))
                else:
                    ob.data.materials[i] = flat_mat((1 if m.get("slopkea_tint") else 0,
                                                     1 if part == "G" else 0, 1 if part == "B" else 0))
    samples, denoise = sc.cycles.samples, sc.cycles.use_denoising
    sc.cycles.samples, sc.cycles.use_denoising = 8, False
    rawm = out_mask + ".raw.png"
    sc.render.filepath = rawm
    bpy.ops.render.render(write_still=True)
    sc.cycles.samples, sc.cycles.use_denoising = samples, denoise
    for ob in sc.objects:
        if ob.get("slopkea_neighbour"):
            ob.visible_camera = False
    for name, mats in saved.items():
        ob = sc.objects[name]
        for i, m in enumerate(mats):
            ob.data.materials[i] = m
    return raw, rawm, (w, d)
