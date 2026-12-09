"""Blender (bpy) script that models the Smart Climb Tag concept and renders the
product shots in docs/assets/renders/. Concept geometry only: dimensions follow
docs/mechanical.md (first guesses), not a released CAD model.

Usage:  python3 renders/render_tag.py <out_dir> <tex_dir> [view ...]
Needs:  pip install bpy (Blender as a Python module) and the screen PNGs made by
        renders/make_screens.py in <tex_dir>.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(sys.argv[1])
TEX = Path(sys.argv[2])
VIEWS = sys.argv[3:]
import os
SAMPLES = int(os.environ.get("SAMPLES", 96))
RES = tuple(int(v) for v in os.environ.get("RES", "1600x1000").split("x"))

# ---------------------------------------------------------------- helpers

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return sc


def active():
    return bpy.context.view_layer.objects.active


def bake(obj):
    """Apply all modifiers by replacing mesh data with the evaluated mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.clear()
    obj.data = me
    return obj


def smooth(obj, thresh=0.985):
    for p in obj.data.polygons:
        p.use_smooth = abs(p.normal.z) < thresh
    return obj


def cyl(r, z0, z1, x=0, y=0, verts=160, name="cyl"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1 - z0,
                                        location=(x, y, (z0 + z1) / 2))
    o = active()
    o.name = name
    return o


def box(sx, sy, z0, z1, x=0, y=0, name="box"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, (z0 + z1) / 2))
    o = active()
    o.scale = (sx, sy, z1 - z0)
    bpy.ops.object.transform_apply(scale=True)
    o.name = name
    return o


def cut(obj, *cutters):
    for c in cutters:
        m = obj.modifiers.new("b", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        m.object = c
    bake(obj)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    return obj


def bevel(obj, w, seg=4):
    m = obj.modifiers.new("bev", "BEVEL")
    m.width = w
    m.segments = seg
    m.limit_method = "ANGLE"
    bake(obj)
    return smooth(obj)


def tube(r0, r1, z0, z1, name="tube"):
    o = cyl(r1, z0, z1, name=name)
    return cut(o, cyl(r0, z0 - 0.001, z1 + 0.001))


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, bump=0.0, bump_scale=1500.0,
        transmission=0.0, ior=1.45, sheen=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["IOR"].default_value = ior
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Transmission Weight"].default_value = transmission
    p.inputs["Sheen Weight"].default_value = sheen
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def ramp_mat(name, tex_node, stops, rough=0.6, bump=0.0, tex_settings=None, coord="Object", scale=(1, 1, 1)):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs[coord], mp.inputs["Vector"])
    t = nt.nodes.new(tex_node)
    for k, v in (tex_settings or {}).items():
        if k in t.inputs:
            t.inputs[k].default_value = v
        else:
            setattr(t, k, v)
    nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = (*col, 1)
    nt.links.new(t.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    if bump:
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        nt.links.new(t.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def screen_mat(png):
    m = bpy.data.materials.new("screen_" + Path(png).stem)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = 0.75
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(png))
    t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    return m


def setmat(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)
    return obj


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


# ---------------------------------------------------------------- materials (lazy, per scene)

def mats():
    return {
        "shell": mat("shell", srgb("#2b2f36"), rough=0.6, bump=0.04, bump_scale=2500),
        "base": mat("base", srgb("#3a3f47"), rough=0.6, bump=0.06, bump_scale=1800),
        "rubber": mat("rubber", srgb("#45494f"), rough=0.75, sheen=0.3),
        "steel": mat("steel", srgb("#5f656c"), rough=0.6, metal=1.0),
        "zinc": mat("zinc", srgb("#c9c3b0"), rough=0.35, metal=1.0),
        "nickel": mat("nickel", srgb("#d5d7da"), rough=0.12, metal=1.0),
        "coin": mat("coin", srgb("#cfd2d6"), rough=0.18, metal=1.0),
        "pcb": mat("pcb", srgb("#1f6b3a"), rough=0.35, coat=0.4),
        "chip": mat("chip", srgb("#16181b"), rough=0.4),
        "panel": mat("panel", srgb("#d9d6cf"), rough=0.6),
        "fpc": mat("fpc", srgb("#c47a1f"), rough=0.35, coat=0.6),
        "glass": mat("glass", (1, 1, 1), rough=0.03, transmission=1.0, ior=1.12),
        "dark": mat("dark", srgb("#0c0d0f"), rough=0.8),
    }


BEZEL = {
    "orange": "#f07c1e", "yellow": "#f2c418", "green": "#2fae5a",
    "blue": "#2d7fd8", "purple": "#7d4cc9", "red": "#d83a3a",
}

# ---------------------------------------------------------------- parts

def parent_all(objs, name, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    for o in objs:
        o.parent = e
    e.location = loc
    e.rotation_euler = rot
    return e


def make_base(M, explode=0.0):
    """Cup base: Ø76, 3 mm floor + 2 mm lip, 4 steel discs, screw, detents, thumb notch."""
    b = cyl(0.038, 0.0, 0.005, name="base")
    cutters = [cyl(0.0355, 0.003, 0.007), cyl(0.0074, 0.003, 0.0075, y=-0.0385)]
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=0.0022, radius2=0.0048, depth=0.0027,
                                    location=(0, 0, 0.0017))
    cutters.append(active())
    cutters.append(cyl(0.0023, -0.001, 0.002))
    cut(b, *cutters)
    bevel(b, 0.0005, 3)
    setmat(b, M["base"])
    parts = [b]
    # detents
    for a in range(4):
        x, y = 0.026 * math.cos(a * math.pi / 2), 0.026 * math.sin(a * math.pi / 2)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0012, location=(x, y, 0.003), segments=32, ring_count=16)
        d = active()
        smooth(d, 2)
        setmat(d, M["base"])
        parts.append(d)
    # 4 steel discs (or magnets) pressed into the floor, flush, matching the tag's 4 magnets
    for a in range(4):
        x, y = 0.019 * math.cos(a * math.pi / 2), 0.019 * math.sin(a * math.pi / 2)
        r = cyl(0.005, 0.0000, 0.0031, x=x, y=y, name="steel_disc")
        bevel(r, 0.0003, 2)
        setmat(r, M["steel"])
        r.location.z += explode * 0.35
        parts.append(r)
    # screw head with cross recess
    bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=0.0021, radius2=0.0046, depth=0.0026,
                                    location=(0, 0, 0.0017))
    s = active()
    s.name = "screw"
    cut(s, box(0.0052, 0.0011, 0.0022, 0.004), box(0.0011, 0.0052, 0.0022, 0.004))
    smooth(s, 0.99)
    setmat(s, M["zinc"])
    parts.append(s)
    return parts


def make_tag(M, png, bezel="orange", explode=0.0):
    """Tag: back shell + battery door, internals, front shell, bezel ring, 4 buttons, lens, e-paper."""
    E = explode
    parts = []
    # back shell 3..9 mm, hollow, battery door groove + coin slot on the back
    bk = cyl(0.035, 0.003, 0.0095, name="back_shell")
    cut(bk, cyl(0.0335, 0.0045, 0.010), tube(0.0136, 0.0142, 0.0025, 0.0036),
        *[cyl(0.0051, 0.0025, 0.0062, x=0.019 * math.cos(a * math.pi / 2), y=0.019 * math.sin(a * math.pi / 2)) for a in range(4)])  # magnet pockets, open to the back
    bevel(bk, 0.0012, 5)
    setmat(bk, M["shell"])
    bk.location.z += E * 0.30
    parts.append(bk)
    door = cyl(0.0134, 0.0028, 0.0036, name="door")
    cut(door, box(0.012, 0.0014, 0.0026, 0.0031))
    bevel(door, 0.0003, 2)
    setmat(door, M["shell"])
    door.location.z += E * 0.30
    parts.append(door)
    for body, size, y in (("CR2450", 0.0028, -0.0075), ("SMART CLIMB TAG", 0.0022, -0.0295), ("PROTO A", 0.0018, 0.0285)):
        bpy.ops.object.text_add(location=(0, y, 0.00295), rotation=(math.pi, 0, 0))
        t = active()
        t.data.body = body
        t.data.size = size
        t.data.align_x = "CENTER"
        t.data.extrude = 0.00008
        setmat(t, M["rubber"])
        t.location.z += E * 0.30
        parts.append(t)
    # internals
    for a in range(4):
        mag = cyl(0.005, 0.00302, 0.0060, x=0.019 * math.cos(a * math.pi / 2), y=0.019 * math.sin(a * math.pi / 2), name="disc_magnet")
        bevel(mag, 0.0002, 2)
        setmat(mag, M["nickel"])
        mag.location.z += E * 0.48
        parts.append(mag)
    coin = cyl(0.01225, 0.0040, 0.0094, name="cr2450")
    bevel(coin, 0.0005, 3)
    setmat(coin, M["coin"])
    coin.location.z += E * 0.62
    parts.append(coin)
    pcb = cyl(0.0285, 0.0108, 0.0118, name="pcb")
    setmat(pcb, M["pcb"])
    mod = box(0.010, 0.0155, 0.0094, 0.0108, y=0.0195, name="ble_module")
    setmat(mod, M["nickel"])
    acc = box(0.002, 0.002, 0.0100, 0.0108, x=-0.013, y=-0.019, name="accel")
    setmat(acc, M["chip"])
    chips = [box(0.003, 0.003, 0.0118, 0.0124, x=0.016, y=-0.012), box(0.0016, 0.0008, 0.0118, 0.0123, x=-0.016, y=0.012),
             box(0.0016, 0.0008, 0.0118, 0.0123, x=-0.016, y=0.009)]
    for c in chips:
        setmat(c, M["chip"])
    for o in [pcb, mod, acc, *chips]:
        o.location.z += E * 0.80
        parts.append(o)
    # e-paper panel + FPC tail + active area texture
    pan = box(0.0318, 0.0373, 0.0132, 0.0142, y=-0.0025, name="epaper")
    setmat(pan, M["panel"])
    fpc = box(0.012, 0.010, 0.0132, 0.0134, y=-0.024, name="fpc")
    setmat(fpc, M["fpc"])
    bpy.ops.mesh.primitive_plane_add(size=0.0292, location=(0, 0, 0.01422))
    scr = active()
    scr.name = "screen"
    setmat(scr, screen_mat(png))
    for o in [pan, fpc, scr]:
        o.location.z += E * 1.0
        parts.append(o)
    # lens (thin clear PC)
    lens = box(0.0302, 0.0302, 0.0144, 0.0150, name="lens")
    bevel(lens, 0.0002, 2)
    setmat(lens, M["glass"])
    lens.location.z += E * 1.15
    parts.append(lens)
    # front shell 9.5..15.5 mm with window
    fr = cyl(0.035, 0.0095, 0.0155, name="front_shell")
    btn_xy = [(0, 0.0255), (0.0255, 0), (0, -0.0255), (-0.0255, 0)]  # edge midpoints (D-16)
    holes = [cyl(0.0046, 0.014, 0.017, x=x, y=y) for x, y in btn_xy]
    cut(fr, cyl(0.0335, 0.009, 0.0125), box(0.0302, 0.0302, 0.0125, 0.017), *holes)
    bevel(fr, 0.0006, 3)
    setmat(fr, M["shell"])
    # bezel ring
    bz = tube(0.0322, 0.0352, 0.0150, 0.0166, name="bezel")
    bevel(bz, 0.0006, 4)
    setmat(bz, mat("bezel_" + bezel, srgb(BEZEL[bezel]), rough=0.35, coat=0.2))
    # buttons (domed silicone)
    btns = []
    for x, y in btn_xy:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0042, location=(x, y, 0.0150), segments=64, ring_count=32)
        bt = active()
        bt.scale.z = 0.52
        bpy.ops.object.transform_apply(scale=True)
        for p in bt.data.polygons:
            p.use_smooth = True
        setmat(bt, M["rubber"])
        btns.append(bt)
    for o in [fr, bz, *btns]:
        o.location.z += E * 1.35
        parts.append(o)
    return parts


# ---------------------------------------------------------------- environments

def world(color, strength):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength


def look_at(loc, target, up):
    f = (Vector(target) - Vector(loc)).normalized()
    r = f.cross(Vector(up)).normalized()
    u = r.cross(f)
    return Matrix((r, u, -f)).transposed().to_euler()


UP = (0, 1, 0)  # wall shots: +Y is up the wall; studio shots switch to +Z


def area(name, loc, target, size, power, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.size = size
    d.energy = power
    d.color = color
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = look_at(loc, target, (0, 0, 1) if abs((Vector(target) - Vector(loc)).normalized().z) < 0.99 else (0, 1, 0))
    return o


def camera(loc, target, lens=85, fstop=None, focus=None, up=None):
    d = bpy.data.cameras.new("cam")
    d.lens = lens
    d.clip_start = 0.005
    if fstop:
        d.dof.use_dof = True
        d.dof.aperture_fstop = fstop
        d.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    o = bpy.data.objects.new("cam", d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = look_at(loc, target, up or UP)
    bpy.context.scene.camera = o
    return o


def wall_scene(chip=True):
    global UP
    UP = (0, 1, 0)
    """Plywood wall in the XY plane (surface at z=0), T-nut grid, chalky holds, start chip."""
    world(srgb("#2a2622"), 0.15)
    w = box(1.6, 1.2, -0.018, 0.0, name="wall")
    setmat(w, ramp_mat("plywood", "ShaderNodeTexNoise",
                       [(0.30, srgb("#c99a62")), (0.5, srgb("#dcbb88")), (0.72, srgb("#e3c595"))],
                       rough=0.7, bump=0.05,
                       tex_settings={"Scale": 1.0, "Detail": 10.0, "Distortion": 1.5},
                       scale=(1.5, 40.0, 1.0)))
    tn = mat("tnut", srgb("#1a1714"), rough=0.6, metal=0.4)
    for i in range(-4, 5):
        for j in range(-3, 4):
            x, y = i * 0.18 + (0.09 if j % 2 else 0), j * 0.18
            if abs(x) < 0.07 and abs(y) < 0.07:
                continue
            h = cyl(0.0055, -0.002, 0.0002, x=x, y=y, verts=32)
            setmat(h, tn)
    hold_mat = lambda col: ramp_mat("hold_" + col, "ShaderNodeTexNoise",
                                    [(0.5, srgb(col)), (0.8, srgb("#efe9e0"))], rough=0.85, bump=0.15,
                                    tex_settings={"Scale": 60.0, "Detail": 6.0})
    holds = [((0.15, 0.06), (0.075, 0.055, 0.032), 0.4, "#f07c1e"),
             ((0.27, -0.05), (0.065, 0.05, 0.03), -0.3, "#f07c1e"),
             ((0.05, 0.27), (0.09, 0.06, 0.035), 1.2, "#f07c1e"),
             ((-0.22, 0.14), (0.06, 0.05, 0.03), 0.2, "#2d7fd8"),
             ((-0.17, -0.18), (0.08, 0.055, 0.03), -0.8, "#2d7fd8"),
             ((0.38, 0.24), (0.07, 0.06, 0.03), 0.6, "#7d4cc9")]
    for k, ((x, y), sc, rot, col) in enumerate(holds):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, y, 0), segments=64, ring_count=32)
        h = active()
        h.scale = sc
        h.rotation_euler = (0, 0, rot)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        tx = bpy.data.textures.new(f"cl{k}", "CLOUDS")
        tx.noise_scale = 0.03
        dm = h.modifiers.new("d", "DISPLACE")
        dm.texture = tx
        dm.strength = 0.012
        h.modifiers.new("s", "SUBSURF").levels = 1
        bake(h)
        for p in h.data.polygons:
            p.use_smooth = True
        setmat(h, hold_mat(col))
        bolt = cyl(0.007, sc[2] * 0.75, sc[2] * 0.75 + 0.004, x=x, y=y, verts=6)
        setmat(bolt, mat(f"bolt{k}", srgb("#222222"), rough=0.4, metal=1))
    if chip:
        # start chip by the first hold
        chip = cyl(0.0125, 0.0, 0.003, x=0.095, y=0.095, verts=96)
        bevel(chip, 0.0008, 3)
        setmat(chip, mat("chip_or", srgb("#f07c1e"), rough=0.4))
        bpy.ops.object.text_add(location=(0.095, 0.0905, 0.0031))
        t = active()
        t.data.body = "S"
        t.data.size = 0.013
        t.data.align_x = "CENTER"
        t.data.extrude = 0.0002
        setmat(t, mat("ink", srgb("#14161a"), rough=0.5))
    area("key", (-0.5, 0.9, 0.9), (0, 0, 0), 0.8, 30, srgb("#fff3e2"))
    area("fill", (0.8, -0.3, 0.6), (0, 0, 0), 1.0, 8, srgb("#dfe8ff"))


def studio_scene(dark=True):
    global UP
    UP = (0, 0, 1)
    world(srgb("#1b1e23") if dark else srgb("#d9dce1"), 0.25)
    f = box(3, 3, -0.01, 0.0, name="floor")
    setmat(f, ramp_mat("slate", "ShaderNodeTexNoise",
                       [(0.3, srgb("#24272d")), (0.7, srgb("#30343b"))], rough=0.55, bump=0.03,
                       tex_settings={"Scale": 30.0, "Detail": 8.0}))
    area("key", (-0.35, 0.25, 0.55), (0, 0, 0), 0.5, 14, srgb("#fff5ea"))
    area("rim", (0.45, 0.45, 0.25), (0, 0, 0.01), 0.3, 9, srgb("#dfe9ff"))
    area("fill", (0.3, -0.5, 0.35), (0, 0, 0), 0.8, 4)


def render(name):
    p = OUT / f"{name}.jpg"
    bpy.context.scene.render.filepath = str(p)
    bpy.ops.render.render(write_still=True)
    print("wrote", p, flush=True)


# ---------------------------------------------------------------- views

def v_hero():
    reset(); M = mats(); wall_scene()
    make_base(M); make_tag(M, TEX / "v4.png")
    camera((0.07, -0.19, 0.24), (0.025, 0.012, 0.008), lens=70, fstop=4.0, focus=0.32)
    render("hero-wall-v2")


def v_wide():
    reset(); M = mats(); wall_scene()
    make_base(M); make_tag(M, TEX / "v4.png")
    camera((0.05, -0.38, 0.55), (0.08, 0.06, 0.0), lens=40, fstop=4.0,
           focus=(Vector((0, 0, 0.01)) - Vector((0.05, -0.38, 0.55))).length)
    render("wall-context-v2")


def v_profile():
    reset(); M = mats(); wall_scene()
    make_base(M); make_tag(M, TEX / "v4.png")
    camera((0.06, -0.24, 0.05), (0.0, 0.0, 0.008), lens=80, fstop=8.0)
    render("profile-v2")


def v_front():
    reset(); M = mats(); studio_scene()
    make_tag(M, TEX / "v4.png")
    camera((0.0, -0.12, 0.30), (0.0, 0.0, 0.0), lens=85, fstop=6.0, focus=0.32)
    render("studio-front-v2")


def v_back():
    reset(); M = mats(); studio_scene()
    parent_all(make_tag(M, TEX / "v4.png"), "tag", loc=(0, 0, 0.0167), rot=(math.pi, 0, math.radians(20)))
    camera((0.10, -0.18, 0.22), (0.0, 0.0, 0.004), lens=85, fstop=3.0)
    render("studio-back-v2")


def v_exploded():
    reset(); M = mats(); studio_scene()
    parts = make_base(M, explode=0.085) + make_tag(M, TEX / "v4.png", explode=0.085)
    parent_all(parts, "asm", loc=(0, 0, 0.02))
    camera((0.34, -0.30, 0.17), (0.0, 0.0, 0.085), lens=70, fstop=8.0)
    render("exploded-v2")


def v_base():
    reset(); M = mats(); wall_scene()
    make_base(M)
    camera((0.09, -0.11, 0.15), (0.0, 0.0, 0.002), lens=90, fstop=2.8)
    render("base-on-wall-v2")


def v_lineup():
    reset(); M = mats(); studio_scene()
    specs = [("yellow", "v0"), ("green", "v2"), ("orange", "v4"), ("blue", "v6"), ("purple", "v8")]
    for i, (col, tex) in enumerate(specs):
        x = (i - 2) * 0.085
        parent_all(make_tag(M, TEX / f"{tex}.png", bezel=col), f"tag{i}",
                   loc=(x, 0.012 * abs(i - 2), -0.003), rot=(0, 0, math.radians((i - 2) * -6)))
    camera((0.0, -0.50, 0.40), (0.0, 0.01, 0.0), lens=50, fstop=5.6)
    render("lineup-v2")


ALL = {"hero": v_hero, "wide": v_wide, "profile": v_profile, "front": v_front, "back": v_back,
       "exploded": v_exploded, "base": v_base, "lineup": v_lineup}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for v in VIEWS or ALL:
        ALL[v]()
