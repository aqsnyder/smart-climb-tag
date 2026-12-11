#!/usr/bin/env python3
"""Hand-drawn parts that have no vendor CAD zip: footprint + 3D model (STEP and VRML).

    python3 hw/lib/custom/make_parts.py        # needs cadquery for the models

Parts with a vendor zip go through kicad-part-importer instead (CLAUDE.md, ECAD tools).
Every dimension marked GUESS must be checked against the vendor drawing before the board is ordered.
"""
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.dirname(HERE)
FP = os.path.join(LIB, "lib_fp")
MODELS = os.path.join(LIB, "3d_models")
MOUNT = "${KIPRJMOD}/../lib/3d_models"


def u():
    return str(uuid.uuid4())


def text(kind, s, x, y, layer, hide=False, size=1.0):
    h = "\n\t\t(hide yes)" if hide else ""
    return f'''	(property "{kind}" "{s}"
		(at {x} {y} 0)
		(layer "{layer}"){h}
		(uuid "{u()}")
		(effects (font (size {size} {size}) (thickness {size*0.15:.3f})))
	)
'''


def circle(cx, cy, r, layer, w=0.1, fill="no"):
    return f'\t(fp_circle (center {cx} {cy}) (end {cx + r} {cy}) (stroke (width {w}) (type solid)) (fill {fill}) (layer "{layer}") (uuid "{u()}"))\n'


def footprint(name, lib, descr, body, model, attr="smd", tags=""):
    path = os.path.join(FP, lib + ".pretty", name + ".kicad_mod")
    s = f'''(footprint "{name}"
	(version 20260206)
	(generator "make_parts.py")
	(layer "F.Cu")
	(descr "{descr}")
	(tags "{tags}")
''' + text("Reference", "REF**", 0, -4, "F.SilkS") + text("Value", name, 0, 4, "F.Fab") + \
        text("Datasheet", "", 0, 0, "F.Fab", True) + text("Description", descr, 0, 0, "F.Fab", True) + \
        f"\t(attr {attr})\n" + body + f'''	(model "{MOUNT}/{model}.step"
		(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))
	)
)
'''
    open(path, "w").write(s)
    print("wrote", os.path.relpath(path, LIB))


# ---------------------------------------------------------------- snap dome
# Snaptron GX05300: 5 mm four-leg metal dome, 300 gf. The dome sits loose on the board under a
# polyester dome-retainer tape; the legs land on the outer ring, the dome centre snaps onto the centre pad.
# Pads (GUESS until checked against Snaptron's GX drawing): centre pad d2.0, outer ring 1.7..3.0 mm radius,
# so the legs land anywhere on the ring whatever the dome's rotation. The ring closes the centre pad in, so a
# via in pad 1 takes the button net to the bottom layer. Height 0.35 mm (board_interface.json:
# dome_top_z 13.35 - board top 13.0).
DOME_D, DOME_H = 5.0, 0.35
RING_R, RING_W = 2.35, 1.3


def dome_footprint():
    # pad 1 is closed in by the ring, so it carries its own via to the bottom: 0.5/0.2, 0.55 off centre so the
    # dome's dimple lands on flat copper; tented on the bottom, open inside the centre pad on top
    body = f'''	(pad "1" smd circle (at 0 0) (size 2.0 2.0) (layers "F.Cu" "F.Mask") (uuid "{u()}"))
	(pad "1" thru_hole circle (at 0 0.55) (size 0.5 0.5) (drill 0.2) (layers "*.Cu") (uuid "{u()}"))
	(pad "2" smd custom (at {RING_R} 0) (size 1.0 1.0) (layers "F.Cu" "F.Mask")
		(options (clearance outline) (anchor circle))
		(primitives (gr_circle (center {-RING_R} 0) (end 0 0) (width {RING_W}) (fill no)))
		(uuid "{u()}")
	)
''' + circle(0, 0, DOME_D / 2, "F.Fab") + circle(0, 0, 3.25, "F.CrtYd", 0.05) + \
        circle(0, 0, 3.15, "F.SilkS", 0.12)
    footprint("SnapDome_Snaptron_GX05300_5mm_4Leg", "sct_electromechanical",
              "Snaptron GX05300 5 mm four-leg metal snap dome, 300 gf; pad 1 centre, pad 2 outer ring (legs). Hand-drawn, pads GUESS: check the Snaptron drawing",
              body, "SnapDome_Snaptron_GX05300_5mm_4Leg", tags="snap dome tactile metal dome")


def dome_model():
    import cadquery as cq
    # spherical cap, outer surface only matters for the interference check
    r = (DOME_D / 2) ** 2 / (2 * DOME_H) + DOME_H / 2      # sphere radius through the rim and the apex
    cap = (cq.Workplane("XY").sphere(r).translate((0, 0, DOME_H - r))
           .intersect(cq.Workplane("XY").circle(DOME_D / 2).extrude(DOME_H)))
    shell = cap.cut(cap.translate((0, 0, -0.08)))
    export(shell, "SnapDome_Snaptron_GX05300_5mm_4Leg", (0.82, 0.82, 0.85))


def export(wp, name, rgb):
    import cadquery as cq
    os.makedirs(MODELS, exist_ok=True)
    step = os.path.join(MODELS, name + ".step")
    a = cq.Assembly().add(wp, name=name, color=cq.Color(*rgb))
    a.export(step)
    wrl = os.path.join(MODELS, name + ".wrl")
    cq.exporters.export(wp, os.path.join(MODELS, name + ".stl"), tolerance=0.01, angularTolerance=0.2, opt={"ascii": True})
    stl_to_wrl(os.path.join(MODELS, name + ".stl"), wrl, rgb)
    os.remove(os.path.join(MODELS, name + ".stl"))
    print("wrote", os.path.relpath(step, LIB), "and .wrl")


def stl_to_wrl(stl, wrl, rgb):
    """ASCII STL -> VRML 2 (KiCad's 3D viewer and renders use the .wrl; STEP export uses the .step)."""
    pts, idx, tri = {}, [], []
    for line in open(stl):
        line = line.split()
        if line and line[0] == "vertex":
            p = tuple(round(float(v), 5) for v in line[1:4])
            tri.append(pts.setdefault(p, len(pts)))
            if len(tri) == 3:
                idx.append(tri)
                tri = []
    order = sorted(pts, key=pts.get)
    s = 1 / 2.54  # KiCad VRML units are 0.1 inch
    with open(wrl, "w") as f:
        f.write("#VRML V2.0 utf8\nShape {\n appearance Appearance { material Material { diffuseColor %g %g %g } }\n"
                " geometry IndexedFaceSet {\n  coord Coordinate { point [\n" % rgb)
        f.write(",\n".join("   %g %g %g" % (x * s, y * s, z * s) for x, y, z in order))
        f.write("\n  ] }\n  coordIndex [\n")
        f.write(",\n".join("   %d, %d, %d, -1" % tuple(t) for t in idx))
        f.write("\n  ]\n }\n}\n")


# ---------------------------------------------------------------- Raytac AN54LV-15
# From "[nRF54L15] AN54LV-15 Ver.1.2_spec.pdf" (Raytac, 2026): pin assignment (2.5), recommended pad layout
# (2.2, page 8, top view, origin bottom left), no-ground-pad area 5.0 x 2.9 mm under the antenna (2.3).
# Module 6.4 x 8.4 x 1.5 mm; the antenna end is the top (y 5.5..8.4).
AN_PINS = {1: "GND", 2: "P0.04", 3: "P0.03", 4: "P0.01", 5: "P0.00", 6: "P2.10", 7: "P0.02", 8: "P2.08",
           9: "SWDIO", 10: "P2.05", 11: "SWDCLK", 12: "P2.00", 13: "P2.09", 14: "P2.04", 15: "GND",
           16: "P2.06", 17: "P2.01", 18: "P2.07", 19: "P1.08", 20: "VDD_NRF", 21: "P1.07", 22: "P1.06",
           23: "P1.05", 24: "P2.02", 25: "P1.04", 26: "P2.03", 27: "P1.03/NFC2", 28: "DCC", 29: "P1.02/NFC1",
           30: "DECD", 31: "GND", 32: "P1.01/XL2", 33: "P1.00/XL1", 34: "P1.15", 35: "P1.13", 36: "P1.14",
           37: "P1.12", 38: "P1.09", 39: "P1.11", 40: "GND", 41: "P1.10", 42: "GND", 43: "NRESET", 44: "GND",
           45: "GND", **{n: "GND" for n in range(46, 56)}}


def an_pads():
    """(pad, x, y, w, h) in the datasheet frame: mm, top view, origin bottom left, y up."""
    pads = []
    ys_outer = [5.15, 4.6, 4.05, 3.5, 2.95, 2.4, 1.85, 1.3]
    ys_inner = [4.875, 4.325, 3.775, 3.225, 2.675, 2.125]
    for n, y in zip([1, 3, 5, 7, 9, 11, 13, 14], ys_outer):
        pads.append((n, 0.48, y, 0.5, 0.3))
    for n, y in zip([2, 4, 6, 8, 10, 12], ys_inner):
        pads.append((n, 1.25, y, 0.5, 0.3))
    for n, y in zip([45, 43, 41, 39, 37, 35, 33, 32], ys_outer):
        pads.append((n, 6.4 - 0.48, y, 0.5, 0.3))
    for n, y in zip([44, 42, 40, 38, 36, 34], ys_inner):
        pads.append((n, 5.15, y, 0.5, 0.3))
    for n, x in zip([17, 19, 21, 23, 25, 27, 29], [1.55, 2.1, 2.65, 3.2, 3.75, 4.3, 4.85]):
        pads.append((n, x, 1.3, 0.3, 0.5))
    for n, x in zip([15, 16, 18, 20, 22, 24, 26, 28, 30, 31],
                    [0.725, 1.275, 1.825, 2.375, 2.925, 3.475, 4.025, 4.575, 5.125, 5.675]):
        pads.append((n, x, 0.48, 0.3, 0.5))
    for n, y in zip([51, 52, 53, 54, 55], [8.05, 7.5, 6.95, 6.4, 5.85]):
        pads.append((n, 0.48, y, 0.46, 0.3))
    for n, y in zip([50, 49, 48, 47, 46], [8.05, 7.5, 6.95, 6.4, 5.85]):
        pads.append((n, 6.4 - 0.48, y, 0.46, 0.3))
    assert sorted(p[0] for p in pads) == list(range(1, 56))
    return pads


def rect(x0, y0, x1, y1, layer, w):
    return f'\t(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))\n'


def an_footprint():
    def k(x, y):  # datasheet frame -> KiCad (module centre, y down)
        return round(x - 3.2, 4), round(4.2 - y, 4)
    body = ""
    for n, x, y, w, h in an_pads():
        kx, ky = k(x, y)
        body += (f'\t(pad "{n}" smd roundrect (at {kx} {ky}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask")'
                 f' (roundrect_rratio 0.15) (uuid "{u()}"))\n')
    # no ground pad under the antenna, on every copper layer (datasheet 2.3), 0.02 mm clear of the side pads
    x0, y0 = k(0.75, 8.4)
    x1, y1 = k(5.65, 5.5)
    body += ('\t(zone (net 0) (net_name "") (layers "F&B.Cu") (uuid "%s") (name "AN54LV antenna: no copper")\n'
             '\t\t(hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)\n'
             '\t\t(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))\n'
             '\t\t(placement (enabled no) (sheetname ""))\n'
             '\t\t(fill (thermal_gap 0.5) (thermal_bridge_width 0.5))\n'
             '\t\t(polygon (pts (xy %s %s) (xy %s %s) (xy %s %s) (xy %s %s)))\n\t)\n'
             % (u(), x0, y0, x1, y0, x1, y1, x0, y1))
    body += rect(-3.2, -4.2, 3.2, 4.2, "F.Fab", 0.1)
    body += rect(-3.45, -4.45, 3.45, 4.45, "F.CrtYd", 0.05)
    body += f'\t(fp_line (start -3.32 -4.32) (end 3.32 -4.32) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "{u()}"))\n'
    body += f'\t(fp_circle (center -3.65 -0.95) (end -3.55 -0.95) (stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS") (uuid "{u()}"))\n'
    body += f'\t(fp_text user "ANT" (at 0 -2.75 0) (layer "F.Fab") (uuid "{u()}") (effects (font (size 0.6 0.6) (thickness 0.09))))\n'
    footprint("Raytac_AN54LV-15", "sct_rf_communication",
              "Raytac AN54LV-15 nRF54L15 module, chip antenna, 6.4 x 8.4 x 1.5 mm, 55 LGA pads; pads from the Ver.1.2 spec section 2.2, antenna no-copper area from section 2.3",
              body, "Raytac_AN54LV-15", tags="nRF54L15 BLE module Raytac")


def an_model():
    import cadquery as cq
    sub = cq.Workplane("XY").box(6.4, 8.4, 0.5, centered=(True, True, False))
    can = cq.Workplane("XY").box(5.6, 5.4, 1.0, centered=(True, True, False)).translate((0, -1.15, 0.5))
    ant = cq.Workplane("XY").box(2.0, 1.2, 0.8, centered=(True, True, False)).translate((-1.6, 3.2, 0.5))
    export(sub.union(can).union(ant), "Raytac_AN54LV-15", (0.6, 0.62, 0.65))


def sym_pin(kind, x, y, ang, name, num, hide=False, length=2.54):
    h = "\n\t\t\t\t(hide yes)" if hide else ""
    return (f'\t\t\t(pin {kind} line (at {x} {y} {ang}) (length {length}){h}\n'
            f'\t\t\t\t(name "{name}" (effects (font (size 1.27 1.27))))\n'
            f'\t\t\t\t(number "{num}" (effects (font (size 1.27 1.27))))\n\t\t\t)\n')


def prop(name, value, x=0, y=0, hide=True, just=None):
    j = f" (justify {just})" if just else ""
    h = " (hide yes)" if hide else ""
    return f'\t\t(property "{name}" "{value}" (at {x} {y} 0) (effects (font (size 1.27 1.27)){j}{h}))\n'


def an_symbol():
    left = ["P0.00", "P0.01", "P0.02", "P0.03", "P0.04", None, "P1.00/XL1", "P1.01/XL2", "P1.02/NFC1",
            "P1.03/NFC2"] + ["P1.%02d" % i for i in range(4, 16)]
    right = ["P2.%02d" % i for i in range(0, 11)] + [None, "SWDIO", "SWDCLK", "NRESET"]
    num = {}
    for n, nm in AN_PINS.items():
        num.setdefault(nm, []).append(n)
    W = 15.24
    top = 2.54 * len(left) / 2 + 2.54
    top = round(top / 2.54) * 2.54
    bottom = top - 2.54 * (len(left) + 1)
    out = []
    for i, nm in enumerate(left):
        if nm:
            out.append(sym_pin("bidirectional", -W - 2.54, round(top - 2.54 * (i + 1), 2), 0, nm, num[nm][0]))
    for i, nm in enumerate(right):
        if nm:
            kind = "input" if nm == "SWDCLK" else "bidirectional"
            out.append(sym_pin(kind, W + 2.54, round(top - 2.54 * (i + 1), 2), 180, nm, num[nm][0]))
    for i, nm in enumerate(["VDD_NRF", "DCC", "DECD"]):
        kind = {"VDD_NRF": "power_in", "DCC": "power_out", "DECD": "passive"}[nm]
        out.append(sym_pin(kind, round(-5.08 + 5.08 * i, 2), round(top + 2.54, 2), 270, nm, num[nm][0]))
    for j, n in enumerate(sorted(num["GND"])):
        out.append(sym_pin("power_in" if j == 0 else "passive", 0, round(bottom - 2.54, 2), 90, "GND", n, hide=j > 0))
    s = ('(kicad_symbol_lib\n\t(version 20241209)\n\t(generator "make_parts.py")\n\t(generator_version "10.0")\n'
         '\t(symbol "AN54LV-15"\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
         + prop("Reference", "U", -W, top + 5.08, False, "left")
         + prop("Value", "AN54LV-15", W, top + 5.08, False, "right")
         + prop("Footprint", "sct_rf_communication:Raytac_AN54LV-15")
         + prop("Datasheet", "https://www.raytac.com/product/ins.php?index_id=187")
         + prop("Description", "Raytac nRF54L15 BLE 6.0 module, chip antenna, 6.4 x 8.4 x 1.5 mm")
         + prop("MPN", "AN54LV-15") + prop("Manufacturer", "Raytac")
         + f'\t\t(symbol "AN54LV-15_0_1"\n\t\t\t(rectangle (start {-W} {top}) (end {W} {round(bottom, 2)})'
           ' (stroke (width 0.254) (type default)) (fill (type background)))\n\t\t)\n'
         + '\t\t(symbol "AN54LV-15_1_1"\n' + "".join(out) + "\t\t)\n\t)\n)\n")
    path = os.path.join(LIB, "lib_sym", "sct_rf_communication.kicad_sym")
    open(path, "w").write(s)
    print("wrote", os.path.relpath(path, LIB))

# ---------------------------------------------------------------- Hirose FH34SRJ-24S-0.5SH(50)
# Symbol and footprint come from the Ultra Librarian zip (kicad-part-importer). Hirose's TraceParts model is an
# STL mesh (6.6 MB as STEP), so this is a light envelope instead, fitted to that STL: body 14.0 x 3.8 x 1.0 mm
# centred on the footprint origin, contact tails at y +0.7..+1.3 (3D frame, y up) under the footprint's pads.
def fh34_model():
    import cadquery as cq
    body = cq.Workplane("XY").box(14.0, 3.0, 1.0, centered=(True, False, False)).translate((0, -1.9, 0))
    tails = cq.Workplane("XY").box(12.2, 0.6, 0.15, centered=(True, False, False)).translate((0, 0.7, 0))
    tabs = [cq.Workplane("XY").box(0.4, 0.8, 0.4, centered=(True, False, False)).translate((sx * 6.75, -1.85, 0))
            for sx in (-1, 1)]
    m = body.union(tails)
    for t in tabs:
        m = m.union(t)
    export(m, "FH34SRJ-24S-0.5SH50", (0.85, 0.82, 0.7))


# ---------------------------------------------------------------- Keystone 122 (+) and 112 (-) CR2450 contacts
# Pads from Keystone's catalog p.38 ("Coin cell enclosure contact layouts", 122 & 112): 122 pad 1.4 x 4.0,
# 112 pad 3.56 x 4.0, L = 11.4 mm between the inner pad edges for a CR2450, the 112 centred under the cell.
# The vendor STEPs are SnapMagic-licensed (no redistribution, and this repo is public), so these models are
# light envelopes fitted to them: 122 foot x -2.8..0.62, post at x 0.55..0.7 up to 5.4 mm, sprung arm (free: out
# to x 2.47 at z 2.9, cell towards +x); 112 flat foot +-1.78, arms rising to 1.0 mm free height at x +-4.9.
# The 122's arm is drawn AS FITTED on a CR2450 (Aaron 12/11): free, its tip stands 0.8 mm inside the can's radius,
# which showed up as a false hit in the Onshape interference check. The pad centre is 13.88 mm from the cell
# centre (catalog layout), the can wall is at 12.25, so the arm is swung back about its top bend until its face
# is 0.03 mm off the can. The 112 stays at free height: its overlap with the cell IS the preload being checked.
# Drawn top side; both go on the board bottom.
def keystone_parts():
    import cadquery as cq
    import math
    box = lambda x0, x1, y0, y1, z0, z1: cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False) \
        .translate((x0, y0, z0))
    t, w = 0.15, 3.5
    def beam(p0, p1, width, z_axis=True):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(dx, dz)
        b = cq.Workplane("XY").box(ln, width, t).rotate((0, 0, 0), (0, 1, 0), -math.degrees(math.atan2(dz, dx)))
        return b.translate(((p0[0] + p1[0]) / 2, 0, (p0[1] + p1[1]) / 2))
    # 122: foot, post, top bend, arm
    m = box(-2.8, 0.7, -w / 2, w / 2, 0, t).union(box(0.55, 0.7, -w / 2, w / 2, 0, 5.25)) \
        .union(box(0.55, 1.3, -w / 2, w / 2, 5.25, 5.4))
    free = (2.4, 2.95)                                   # arm tip with no cell, from the vendor model
    ln = math.hypot(free[0] - 1.25, free[1] - 5.25)
    tip_x = (13.88 - 24.5 / 2) - 0.03 - t / 2            # arm face 0.03 mm off a Ø24.5 can
    m = m.union(beam((1.25, 5.25), (tip_x, 5.25 - math.sqrt(ln ** 2 - (tip_x - 1.25) ** 2)), w))
    export(m, "Keystone_122_CR2450_Pos", (0.85, 0.72, 0.3))
    body = f'''	(pad "1" smd rect (at 0 0) (size 1.4 4.0) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))
''' + rect(-2.9, -1.85, 2.55, 1.85, "F.Fab", 0.1) + rect(-3.15, -2.25, 2.8, 2.25, "F.CrtYd", 0.05) + \
        f'''	(fp_line (start 0.7 -2.4) (end 2.6 -2.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS") (uuid "{u()}"))
'''
    footprint("Keystone_122_CR2450_Pos", "sct_electromechanical",
              "Keystone 122 coin cell positive contact (tall, 3.5-7.7 mm cells), SMT; pad per catalog p.38. Cell is on the +x side",
              body, "Keystone_122_CR2450_Pos", tags="coin cell battery contact CR2450 Keystone 122")
    # 112: flat foot, two arms
    m = box(-1.78, 1.78, -2.0, 2.0, 0, t)
    for sx in (-1, 1):
        m = m.union(beam((sx * 1.7, 0.07), (sx * 4.9, 0.9), 4.0))
    export(m, "Keystone_112_CR2450_Neg", (0.85, 0.72, 0.3))
    body = f'''	(pad "1" smd rect (at 0 0) (size 3.56 4.0) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "{u()}"))
''' + rect(-4.95, -2.0, 4.95, 2.0, "F.Fab", 0.1) + rect(-5.2, -2.25, 5.2, 2.25, "F.CrtYd", 0.05)
    footprint("Keystone_112_CR2450_Neg", "sct_electromechanical",
              "Keystone 112 coin cell negative contact (20-30 mm cells), SMT; pad per catalog p.38, centred under the cell. Free height 1.0 mm",
              body, "Keystone_112_CR2450_Neg", tags="coin cell battery contact CR2450 Keystone 112")


# ---------------------------------------------------------------- 32 kHz crystal envelope
# KiCad 10 ships the Crystal_SMD_2012-2Pin_2.0x1.2mm footprint without its 3D model. Envelope of the Epson FC-12M
# (2.05 x 1.2 x 0.6 mm max per its datasheet), so the board STEP has the crystal in it for the interference check.
def crystal_model():
    import cadquery as cq
    body = cq.Workplane("XY").box(2.05, 1.2, 0.6, centered=(True, True, False)).edges("|Z").fillet(0.1)
    export(body, "Crystal_SMD_2012-2Pin_2.0x1.2mm", (0.75, 0.75, 0.78))


if __name__ == "__main__":
    dome_footprint()
    dome_model()
    an_footprint()
    an_model()
    an_symbol()
    fh34_model()
    keystone_parts()
    crystal_model()
