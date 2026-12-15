"""Render the exploded view and the button section straight from the Onshape model, so the renders show
exactly the CAD (parts, hardware and positions). Materials and the scene come from render_tag.py.

Usage:  python3 renders/fetch_cad.py <onshape version id> <cad_dir>
        python3 renders/render_cad.py <cad_dir> <out_dir> <tex_dir> [exploded] [buttons]
Needs:  pip install bpy pillow, and the screen PNGs from renders/make_screens.py in <tex_dir>.
"""
import json
import math
import sys
from pathlib import Path

CAD, OUT, TEX = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
VIEWS = sys.argv[4:] or ["hero", "wide", "profile", "base", "studio_front", "studio_back", "lineup", "front", "exploded", "buttons", "screen"]
sys.argv = [sys.argv[0], str(OUT), str(TEX)]
sys.path.insert(0, str(Path(__file__).parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
import render_tag as rt  # noqa: E402

MM = 0.001
# explode step per group, in multiples of EXP (assembled CAD positions + k * EXP in z)
EXP = 0.085
GROUPS = [  # (name prefix, material key, explode factor)
    ("Base", "base", 0.0),
    ("HW Wood screw", "zinc", 0.0),
    ("HW Steel disc", "steel", 0.07),
    ("HW Magnet 3/8", "nickel", 0.17),
    ("HW M2x10", "blackox", 0.17),  # black-oxide, so they don't read as magnets from the back
    ("Tag back shell", "shell", 0.30),
    ("Battery door", "shell", 0.30),
    ("HW CR2450", "coin", 0.48),
    ("HW PCB", "pcb", 0.70),
    ("HW Metal snap dome", "dome", 0.80),
    ("HW Foam pad", "dark", 0.83),
    ("HW FPC connector", "chip", 0.70),
    ("HW E-paper FPC", "fpc", 0.95),
    ("HW E-paper", "panel", 0.95),
    ("Lens", "glass", 1.07),
    ("Button cap", "rubber", 1.18),
    ("Button mark", "dot", 1.18),
    ("Tag front shell", "shell", 1.35),
    ("Bezel ring", "bezel", 1.62),
]


def group(name):
    for g in GROUPS:
        if name.startswith(g[0]):
            return g
    return None


def mats():
    M = rt.mats()
    M["blackox"] = rt.mat("blackox", rt.srgb("#2a2c30"), rough=0.45, metal=1.0)
    M["dot"] = rt.mat("dot", rt.srgb("#e9e6df"), rough=0.6)
    M["dome"] = rt.mat("dome", rt.srgb("#e3e5e8"), rough=0.15, metal=1.0)
    M["bezel"] = rt.mat("bezel", rt.srgb(rt.BEZEL["orange"]), rough=0.35, coat=0.2)
    return M


def load(M, explode, lift, tex="v4", bezel=None, skip=()):
    """Import every CAD part (metres, model coordinates) and move it up by its group's explode step."""
    man = json.loads((CAD / "parts.json").read_text())
    objs = {}
    for p in man["parts"]:
        g = group(p["name"])
        if not g or p["name"].startswith(skip):
            continue  # start chips, or parts this view leaves out
        bpy.ops.wm.stl_import(filepath=str(CAD / p["file"]))
        o = rt.active()
        o.name = p["name"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        except Exception:
            pass
        rt.setmat(o, rt.mat("bezel_" + bezel, rt.srgb(rt.BEZEL[bezel]), rough=0.35, coat=0.2) if bezel and g[1] == "bezel" else M[g[1]])
        o.location.z += explode * g[2] + lift
        objs[p["name"]] = o
    # e-paper image on the module's top face (1.54 in active area, 27.6 mm square)
    epd = objs.get("HW E-paper 1.54in module (envelope)")
    if epd is None:
        return objs
    top = max((epd.matrix_world @ v.co).z for v in epd.data.vertices)
    bpy.ops.mesh.primitive_plane_add(size=0.0276, location=(0, 0, top + 0.00002))
    scr = rt.active()
    scr.name = "screen"
    rt.setmat(scr, rt.screen_mat(TEX / f"{tex}.png"))
    objs["screen"] = scr
    return objs


def group_under(objs, name, loc=(0, 0, 0), rot=(0, 0, 0)):
    return rt.parent_all(list(objs.values()), name, loc=loc, rot=rot)


def start_chip(at_xy=(0.095, 0.095)):
    """CAD start chip S, moved from its spot in the Assembled layout to beside the first hold."""
    man = json.loads((CAD / "parts.json").read_text())
    p = next(q for q in man["parts"] if q["name"] == "Start chip S")
    bpy.ops.wm.stl_import(filepath=str(CAD / p["file"]))
    o = rt.active()
    lo = [min((o.matrix_world @ v.co)[i] for v in o.data.vertices) for i in range(3)]
    hi = [max((o.matrix_world @ v.co)[i] for v in o.data.vertices) for i in range(3)]
    o.location = (at_xy[0] - (lo[0] + hi[0]) / 2, at_xy[1] - (lo[1] + hi[1]) / 2, -lo[2])
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception:
        pass
    rt.setmat(o, rt.mat("chip_or", rt.srgb("#f07c1e"), rough=0.4))
    return o


def wall(version):
    rt.reset(); M = mats(); rt.wall_scene(chip=False)
    start_chip()
    return M


def v_hero(version):
    M = wall(version)
    load(M, 0, 0)
    rt.camera((0.07, -0.19, 0.24), (0.025, 0.012, 0.008), lens=70, fstop=4.0, focus=0.32)
    rt.render("hero-wall-v3")


def v_wide(version):
    M = wall(version)
    load(M, 0, 0)
    rt.camera((0.05, -0.38, 0.55), (0.08, 0.06, 0.0), lens=40, fstop=4.0,
              focus=(Vector((0, 0, 0.01)) - Vector((0.05, -0.38, 0.55))).length)
    rt.render("wall-context-v3")


def v_profile(version):
    M = wall(version)
    load(M, 0, 0)
    rt.camera((0.06, -0.24, 0.05), (0.0, 0.0, 0.008), lens=80, fstop=8.0)
    rt.render("profile-v3")


def v_base(version):
    M = wall(version)
    load(M, 0, 0, skip=TAG_PARTS)
    rt.camera((0.09, -0.11, 0.15), (0.0, 0.0, 0.002), lens=90, fstop=2.8)
    rt.render("base-on-wall-v3")


TAG_PARTS = ("HW Magnet 3/8", "HW M2x10", "Tag back shell", "Battery door", "HW CR2450", "HW PCB", "HW Metal snap dome", "HW Foam pad", "HW FPC connector",
             "HW E-paper", "Lens", "Button cap", "Button mark", "Tag front shell", "Bezel ring")
BASE_PARTS = ("Base", "HW Wood screw", "HW Steel disc")


def v_studio_front(version):
    rt.reset(); M = mats(); rt.studio_scene()
    group_under(load(M, 0, 0, skip=BASE_PARTS), "tag", loc=(0, 0, -0.004))
    rt.camera((0.0, -0.12, 0.30), (0.0, 0.0, 0.0), lens=85, fstop=6.0, focus=0.32)
    rt.render("studio-front-v3")


def v_studio_back(version):
    rt.reset(); M = mats(); rt.studio_scene()
    objs = load(M, 0, 0, skip=BASE_PARTS)
    top = max((o.matrix_world @ v.co).z for o in objs.values() for v in o.data.vertices)
    group_under(objs, "tag", loc=(0, 0, top), rot=(math.pi, 0, math.radians(20)))
    rt.camera((0.10, -0.18, 0.22), (0.0, 0.0, 0.004), lens=85, fstop=3.0)
    rt.render("studio-back-v3")


def v_lineup(version):
    rt.reset(); M = mats(); rt.studio_scene()
    specs = [("yellow", "v0"), ("green", "v2"), ("orange", "v4"), ("blue", "v6"), ("purple", "v8")]
    for i, (col, tex) in enumerate(specs):
        x = (i - 2) * 0.085
        group_under(load(M, 0, 0, tex=tex, bezel=col, skip=BASE_PARTS), f"tag{i}",
                    loc=(x, 0.012 * abs(i - 2), -0.004 - 0.003), rot=(0, 0, math.radians((i - 2) * -6)))
    rt.camera((0.0, -0.50, 0.40), (0.0, 0.01, 0.0), lens=50, fstop=5.6)
    rt.render("lineup-v3")


def at(x, y, z, name, explode, lift):
    """Model point (mm) moved with its part's group."""
    return (x * MM, y * MM, z * MM + explode * group(name)[2] + lift)


def annotate(path, cam, pts):
    """Callout labels: project each anchor with the camera; text in left/right columns."""
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw, ImageFont
    sc = bpy.context.scene
    im = Image.open(path).convert("RGB")
    W, H = im.size
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(H * 0.021))
    items = []
    for text, p, side in pts:
        v = world_to_camera_view(sc, cam, Vector(p))
        items.append((text, v.x * W, (1 - v.y) * H, side))
    gap = H * 0.045
    for side in ("L", "R"):
        col = sorted([it for it in items if it[3] == side], key=lambda t: t[2])
        ys, last = [], -1e9
        for it in col:
            last = max(it[2], last + gap)
            ys.append(last)
        over = (ys[-1] - (H - gap)) if ys else 0
        ys = [y - max(over, 0) for y in ys]
        for (text, px, py, _), ty in zip(col, ys):
            tw = d.textlength(text, font=f)
            tx = W * 0.025 if side == "L" else W * 0.975 - tw
            ex = tx + tw + 12 if side == "L" else tx - 12
            d.line([(ex, ty), (px, py)], fill=(230, 230, 230), width=2)
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(255, 255, 255))
            bb = d.textbbox((tx, ty), text, font=f, anchor="lm")
            d.rounded_rectangle([bb[0] - 6, bb[1] - 4, bb[2] + 6, bb[3] + 4], radius=6, fill=(28, 30, 35))
            d.text((tx, ty), text, font=f, fill=(242, 242, 242), anchor="lm")
    im.save(path, quality=92)


def caption(path, text):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(im.size[1] * 0.017))
    d.text((im.size[0] * 0.025, im.size[1] * 0.035), text, font=f, fill=(170, 170, 170), anchor="lm")
    im.save(path, quality=92)


def v_exploded(version):
    rt.reset(); M = mats(); rt.studio_scene()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rt.RES[0], int(rt.RES[0] * 0.9)
    E, L = EXP, 0.035
    load(M, E, L)
    cam = rt.camera((0.30, -0.255, 0.245), (0.0, 0.0, 0.112), lens=60, fstop=11.0)
    rt.render("exploded-v3")
    c45 = math.cos(math.radians(45))
    pts = [
        ("Detent bump (4): tag clicks in at 90° steps", at(22.5 * c45, -22.5 * c45, 4.8, "Base", E, L), "L"),
        ("Wood screw, countersunk", at(0, -4.4, 3.3, "HW Wood screw", E, L), "L"),
        ("Steel disc (4) in the base", at(20.5, 0, 3.9, "HW Steel disc", E, L), "R"),
        ("Disc magnet (4), 3/8 × 1/8 in N52", at(20.5, 0, 7.0, "HW Magnet 3/8", E, L), "R"),
        ("M2 screw (3), black oxide, from the back", at(-27.53, 7.38, 6.0, "HW M2x10", E, L), "L"),
        ("Back shell", at(35, 0, 9.0, "Tag back shell", E, L), "R"),
        ("CR2450 coin cell", at(-12.25, 0, 9.0, "HW CR2450", E, L), "L"),
        ("PCB (envelope)", at(-31, -8, 12.5, "HW PCB", E, L), "L"),
        ("Metal snap dome, 5 mm (4)", at(25.5, 0, 13.0, "HW Metal snap dome", E, L), "R"),
        ("E-paper module (FPC folds down to the PCB)", at(-15.9, 4, 14.6, "HW E-paper", E, L), "L"),
        ("Foam pad: holds the panel against the lens", at(-13, -6, 13.6, "HW Foam pad", E, L), "L"),
        ("Clear lens", at(-16.4, -8, 15.4, "Lens", E, L), "L"),
        ("TPU button cap + plunger nub", at(25.5 + 3.8, 0, 14.9, "Button cap", E, L), "R"),
        ("Contrast dot (second filament)", at(0, -25.5, 16.3, "Button mark", E, L), "R"),
        ("Front shell: bezel slots + grooves, panel ribs", at(-32.3, 4, 16.0, "Tag front shell", E, L), "L"),
        ("Twist-lock colour bezel (PETG)", at(33.5, -20, 16.0, "Bezel ring", E, L), "R"),
    ]
    annotate(OUT / "exploded-v3.jpg", cam, pts)
    caption(OUT / "exploded-v3.jpg", f"Rendered from Onshape version {version[:8]}")


def v_buttons(version):
    """Section through the south button at x = 0, lightly exploded: dome, cap, shell step, bezel."""
    rt.reset(); M = mats(); rt.studio_scene()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rt.RES[0], int(rt.RES[0] * 0.75)
    E, L = 0.025, 0.0
    objs = load(M, E, L)
    keep = ("HW PCB", "HW Metal snap dome", "Button cap", "Button mark", "Tag front shell", "Bezel ring")
    for n, o in objs.items():
        if not n.startswith(keep):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        c = rt.box(0.1, 0.2, -0.1, 0.4, x=0.05)
        m = o.modifiers.new("sec", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        m.object = c
        rt.bake(o)
        bpy.data.objects.remove(c, do_unlink=True)
    y = -25.5
    zc = 0.044
    rt.area("cut", (0.25, -0.12, zc + 0.12), (0.0, -0.03, zc), 0.25, 2.5)
    cam = rt.camera((0.15, -0.050, zc + 0.032), (0.0, -0.0275, zc + 0.002), lens=85, fstop=22.0)
    rt.render("button-stack-v3")
    pts = [
        ("Metal snap dome on the PCB pad", at(0, y, 13.35, "HW Metal snap dome", E, L), "L"),
        ("PCB", at(0, y + 8, 12.5, "HW PCB", E, L), "R"),
        ("Plunger nub rests on the dome", at(0, y, 13.6, "Button cap", E, L), "L"),
        ("Flange stops under the shell ceiling", at(0, y - 5.0, 14.2, "Button cap", E, L), "L"),
        ("TPU cap: chalk wiper band seals the hole", at(0, y + 3.6, 15.6, "Button cap", E, L), "R"),
        ("Contrast dot", at(0, y, 16.25, "Button mark", E, L), "R"),
        ("Front shell, Ø8 hole", at(0, y + 4.2, 15.5, "Tag front shell", E, L), "R"),
        ("Bezel lug groove (twist-lock)", at(0, -32.2, 16.1, "Tag front shell", E, L), "L"),
        ("Bezel lug, 45° underside", at(0, -32.35, 15.9, "Bezel ring", E, L), "L"),
        ("Twist-lock colour bezel (PETG)", at(0, -34.0, 17.0, "Bezel ring", E, L), "R"),
    ]
    annotate(OUT / "button-stack-v3.jpg", cam, pts)
    caption(OUT / "button-stack-v3.jpg", f"Section through one button, from Onshape version {version[:8]}")


def v_screen(version):
    """Section at x = 0 through the screen stack, slightly exploded: lens, panel, foam, PCB, FPC and connector."""
    rt.reset(); M = mats(); rt.studio_scene()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rt.RES[0], int(rt.RES[0] * 0.62)
    E, L = 0.012, 0.0
    objs = load(M, E, L)
    keep = ("HW PCB", "Tag front shell", "HW Foam pad", "HW FPC connector", "HW E-paper", "Lens", "screen")
    for n, o in objs.items():
        if not n.startswith(keep):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        c = rt.box(0.1, 0.2, -0.1, 0.4, x=0.05)
        m = o.modifiers.new("sec", "BOOLEAN")
        m.operation = "DIFFERENCE"
        m.solver = "EXACT"
        m.object = c
        rt.bake(o)
        bpy.data.objects.remove(c, do_unlink=True)
    zc = 0.025
    cam = rt.camera((0.085, -0.020, zc + 0.014), (0.0, -0.013, zc + 0.001), lens=55, fstop=22.0)
    rt.render("screen-stack-v3")
    pts = [
        ("Front shell", at(0, -27, 16.6, "Tag front shell", E, L), "L"),
        ("Lens on a 0.13 mm adhesive frame", at(0, -10, 15.4, "Lens", E, L), "R"),
        ("E-paper panel, pressed up to the lens", at(0, -7, 14.6, "HW E-paper", E, L), "R"),
        ("Foam pad, 0.6 mm compressed", at(0, -4, 13.6, "HW Foam pad", E, L), "R"),
        ("PCB", at(0, -2, 12.0, "HW PCB", E, L), "R"),
        ("FPC tail folds down through a PCB slot", at(0, -19.5, 12.5, "HW E-paper FPC", E, L), "L"),
        ("FPC connector on the PCB back", at(0, -16, 10.8, "HW FPC connector", E, L), "L"),
    ]
    annotate(OUT / "screen-stack-v3.jpg", cam, pts)
    caption(OUT / "screen-stack-v3.jpg", f"Section through the screen stack, from Onshape version {version[:8]}")


def v_front(version):
    """Assembled tag on its base, from the CAD."""
    rt.reset(); M = mats(); rt.studio_scene()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = rt.RES
    objs = load(M, 0.0, 0.0)
    for n, o in objs.items():
        if n.startswith("HW Wood"):
            bpy.data.objects.remove(o, do_unlink=True)
    rt.camera((0.10, -0.12, 0.10), (0, 0, 0.008), lens=60, fstop=5.6)
    rt.render("cad-front-v3")
    caption(OUT / "cad-front-v3.jpg", f"Rendered from Onshape version {version[:8]}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    ver = json.loads((CAD / "parts.json").read_text())["version"]
    for v in VIEWS:
        {"front": v_front, "screen": v_screen, "exploded": v_exploded, "buttons": v_buttons, "hero": v_hero, "wide": v_wide, "profile": v_profile,
         "base": v_base, "studio_front": v_studio_front, "studio_back": v_studio_back, "lineup": v_lineup}[v](ver)
