#!/usr/bin/env python3
"""Apply the Onshape board interface to the KiCad board (MCAD -> ECAD, step 3).

Runs in KiCad's Python (needs pcbnew). Close the board in KiCad first.

    python3 mechanical/ecad/apply_to_kicad.py hw/tag-board/tag-board.kicad_pcb
    python3 mechanical/ecad/apply_to_kicad.py hw/tag-board/tag-board.kicad_pcb --place

What it does, every run (it replaces only what it drew before, found by the
group name "MCAD interface"):

- Edge.Cuts from board_outline.dxf (outline, screw holes, pin hole + slot, FPC slot)
- board thickness from board_interface.json
- rule areas: bare board under the clamp pads, bosses and posts (both sides,
  radius + 0.5 mm, no copper, no parts); no top parts under the foam pad;
  no bottom copper or parts in the shell clocking key sector
- height map on User.1 (top) and User.2 (bottom): each keep-out region outlined
  with its limit in mm; DRC cannot check heights, the STEP check does
- the Onshape version on User.Comments, and the grid + drill origin at the tag
  centre, so STEP and position exports come out in the Onshape frame

With --place it also moves the footprints that the interface fixes to their
positions and locks them: SW1..SW4 (domes E, N, W, S), J1 (e-paper FPC
connector, bottom side) and J2/J3 (Keystone 122/112 battery contacts, bottom). Everything else is ECAD's to place.

KiCad's y axis points down; the interface is a front view with y up, so
y_kicad = CY - y.
"""
import argparse
import json
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
GROUP = "MCAD interface"
CX, CY = 125.0, 125.0          # tag centre on the KiCad page, mm
SEG = 48                       # polygon segments for circles in rule areas

# refs whose position the interface fixes: ref -> (x, y, side, rotation deg)
# rotation is KiCad's, chosen so the connector's FPC opening faces the slot (-y)
PLACED = {
    "SW1": ("buttons", 0, "F"),   # E
    "SW2": ("buttons", 1, "F"),   # N
    "SW3": ("buttons", 2, "F"),   # W
    "SW4": ("buttons", 3, "F"),   # S
}


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(CX + x), mm(CY - y))


def read_dxf(path):
    """Tiny DXF reader for the entities export_interface.py writes."""
    lines = [l.strip() for l in open(path)]
    pairs = list(zip(lines[0::2], lines[1::2]))
    ents, cur = [], None
    for code, val in pairs:
        if code == "0":
            if cur:
                ents.append(cur)
            cur = {"type": val} if val in ("LINE", "CIRCLE", "ARC") else None
        elif cur is not None:
            cur[code] = val
    if cur:
        ents.append(cur)
    return ents


def shape(board, layer, width=0.05):
    s = pcbnew.PCB_SHAPE(board)
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    return s


def add_edge_cuts(board, dxf, group):
    for e in read_dxf(dxf):
        s = shape(board, pcbnew.Edge_Cuts)
        x, y = float(e["10"]), float(e["20"])
        if e["type"] == "LINE":
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pt(x, y))
            s.SetEnd(pt(float(e["11"]), float(e["21"])))
        elif e["type"] == "CIRCLE":
            r = float(e["40"])
            s.SetShape(pcbnew.SHAPE_T_CIRCLE)
            s.SetCenter(pt(x, y))
            s.SetEnd(pt(x + r, y))
        else:  # ARC, DXF: counter-clockwise from angle 50 to 51 (y up)
            r = float(e["40"])
            a0, a1 = math.radians(float(e["50"])), math.radians(float(e["51"]))
            if a1 < a0:
                a1 += 2 * math.pi
            am = (a0 + a1) / 2
            p = lambda a: pt(x + r * math.cos(a), y + r * math.sin(a))
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetArcGeometry(p(a0), p(am), p(a1))
        board.Add(s)
        group.AddItem(s)


def circle_poly(x, y, r, n=SEG):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect_poly(b):
    x0, y0, x1, y1 = b
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def sector_poly(r0, r1, d0, d1, n=12):
    a = [math.radians(d0 + (d1 - d0) * i / n) for i in range(n + 1)]
    return [(r1 * math.cos(t), r1 * math.sin(t)) for t in a] + [(r0 * math.cos(t), r0 * math.sin(t)) for t in reversed(a)]


def rule_area(board, group, name, layers, poly, tracks=True, vias=True, pads=True, pour=True, fps=True):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(pads)
    z.SetDoNotAllowZoneFills(pour)
    z.SetDoNotAllowFootprints(fps)
    o = pcbnew.SHAPE_POLY_SET()
    o.NewOutline()
    for x, y in poly:
        o.Append(mm(CX + x), mm(CY - y))
    o.thisown = 0  # ZONE::SetOutline takes the pointer; without this Python frees it twice
    z.SetOutline(o)
    board.Add(z)
    group.AddItem(z)


def outline(board, group, layer, poly, label=None, at=None, size=0.8):
    n = len(poly)
    for i in range(n):
        s = shape(board, layer, 0.1)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*poly[i]))
        s.SetEnd(pt(*poly[(i + 1) % n]))
        board.Add(s)
        group.AddItem(s)
    if label:
        text(board, group, layer, label, at or poly[0], size)


def text(board, group, layer, s, at, size=0.8):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(pt(*at))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.12))
    board.Add(t)
    group.AddItem(t)


def user_layer(board, idx, name):
    lid = getattr(pcbnew, "User_%d" % idx)
    ls = pcbnew.LSET()
    for l in range(pcbnew.PCB_LAYER_ID_COUNT):
        if board.IsLayerEnabled(l):
            ls.AddLayer(l)
    ls.AddLayer(lid)
    board.SetEnabledLayers(ls)
    board.SetLayerName(lid, name)
    return lid


def apply(board, iface, dxf):
    ds = board.GetDesignSettings()
    # the template's 50 x 50 starter outline and what an earlier run drew; the silk title moves
    # (KiCad 10's SWIG loses wrapper types later in a run, so collect items first)
    drawings = list(board.GetDrawings())
    silk = [d for d in drawings if d.GetClass() == "PCB_TEXT" and "${BOARD_NAME}" in d.GetText()
            and d.GetLayer() == pcbnew.F_SilkS]
    zones = list(board.Zones())
    groups = [g for g in board.Groups() if g.GetName().startswith(GROUP)]
    names = set(g.GetName() for g in groups)
    for it in drawings + zones:
        pg = it.GetParentGroup()
        mine = pg is not None and pg.GetName() in names
        if mine:
            pg.RemoveItem(it)
        if mine or it.GetLayer() == pcbnew.Edge_Cuts:
            board.Remove(it)
    for g in groups:
        board.Remove(g)

    vid = iface["source"]["version"]
    g = pcbnew.PCB_GROUP(board)
    g.SetName("%s %s" % (GROUP, vid[:8]))
    board.Add(g)

    ds.SetBoardThickness(mm(iface["board"]["thickness"]))
    ds.SetAuxOrigin(pt(0, 0))
    ds.SetGridOrigin(pt(0, 0))

    add_edge_cuts(board, dxf, g)

    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    c = iface["clamp"]
    for i, p in enumerate(c["front_pads_on_top"]):
        rule_area(board, g, "BARE_PAD_T%d" % (i + 1), [F], circle_poly(p["x"], p["y"], p["r"] + 0.5))
    for i, p in enumerate(c["screw_bosses_on_top"]):
        rule_area(board, g, "BARE_BOSS_T%d" % (i + 1), [F], circle_poly(p["x"], p["y"], p["r"] + 0.5))
    for i, p in enumerate(c["back_posts_on_bottom"]):
        rule_area(board, g, "BARE_POST_B%d" % (i + 1), [B], circle_poly(p["x"], p["y"], p["r"] + 0.5))
    fp = iface["foam_pad_top"]
    rule_area(board, g, "FOAM_NO_TOP_PARTS", [F], rect_poly(fp["bbox"]),
              tracks=False, vias=False, pads=False, pour=False, fps=True)

    U1 = user_layer(board, 1, "Height.Top")
    U2 = user_layer(board, 2, "Height.Bottom")
    for k in iface["height_keepouts"]["bottom"]:
        if "sector" in k:
            s = k["sector"]
            r1 = iface["board"]["outline"]["radius"] + 0.5
            rule_area(board, g, "KEY_NO_BOTTOM", [B], sector_poly(s["r_inner"], r1, *s["deg"]),
                      tracks=False, vias=False, pads=True, pour=False, fps=True)

    def draw_keepouts(layer, items, key):
        for k in items:
            lim = k.get(key)
            lab = "%s <=%s" % (k["region"], lim if isinstance(lim, str) else "%.2f" % lim)
            if "bbox" in k:
                outline(board, g, layer, rect_poly(k["bbox"]), lab, (k["bbox"][0] + 0.5, k["bbox"][3] - 1))
            for cc in k.get("circles", []):
                outline(board, g, layer, circle_poly(cc["x"], cc["y"], cc["r"]), "%.2f" % lim, (cc["x"] - 1, cc["y"]))
            if "circle" in k:
                cc = k["circle"]
                outline(board, g, layer, circle_poly(cc["x"], cc["y"], cc["r"]), lab, (cc["x"] - 6, cc["y"] + 2))
            if "annulus" in k:
                a = k["annulus"]
                outline(board, g, layer, circle_poly(a["x"], a["y"], a["r_inner"], 96))
            if "sector" in k:
                s = k["sector"]
                outline(board, g, layer, sector_poly(s["r_inner"], 33.0, *s["deg"]))
            if k["region"] == "general":
                text(board, g, layer, "%s: general limit %.2f mm" % (
                    "TOP height" if key == "max_height" else "BOTTOM depth", lim), (-31, -36))

    draw_keepouts(U1, iface["height_keepouts"]["top"], "max_height")
    draw_keepouts(U2, iface["height_keepouts"]["bottom"], "max_depth")

    text(board, g, pcbnew.Cmts_User, "MCAD: Onshape %s %s (board_interface.json)" % (
        iface["source"]["onshape_document"][:8], vid), (-33, -38), 1.0)
    for d in silk:  # the top side is hidden under the front shell; the title goes on the back
        d.SetLayer(pcbnew.B_SilkS)
        d.SetMirrored(True)
        d.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        d.SetPosition(pt(0, -9))
    return vid


def place(board, iface):
    moved = []
    for ref, (key, idx, side) in PLACED.items():
        f = board.FindFootprintByReference(ref)
        if not f:
            continue
        b = iface[key][idx]
        if side == "B" and not f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(pt(b["x"], b["y"]))
        f.SetLocked(True)
        moved.append(ref)
    j = board.FindFootprintByReference("J1")
    if j:
        x0, y0, x1, y1 = iface["display"]["connector_bbox_bottom"]
        if not j.IsFlipped():
            j.Flip(j.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        j.SetPosition(pt((x0 + x1) / 2, (y0 + y1) / 2))
        j.SetLocked(True)
        moved.append("J1")
    # battery contacts (bottom): J3 Keystone 112 on the cell centre with its arms along the radius to J2,
    # J2 Keystone 122 with its finger (footprint +x) towards the cell: on the flipped footprint that takes
    # orientation = the 122's angle + 180 (checked: the cell-side silk mark ends up nearer the tag centre).
    bc = iface.get("battery_contacts")
    for ref, key in (("J3", "negative"), ("J2", "positive")):
        f = board.FindFootprintByReference(ref)
        if not (f and bc and bc.get(key)):
            continue
        c = bc[key][0]
        if not f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetPosition(pt(c["x"], c["y"]))
        f.SetOrientationDegrees((bc["positive"][0]["angle_deg"] + 180) % 360)
        f.SetLocked(True)
        moved.append(ref)
    return moved


def fit_stackup(path, total):
    """Make the physical stackup add up to the board thickness: the core takes the difference.
    (SetBoardThickness leaves the stackup's dielectric at the template's 1.51 mm.)"""
    import re
    txt = open(path).read()
    m = re.search(r"\(stackup(.*?)\n\t\t\)", txt, re.S)
    body = m.group(1)
    layers = re.findall(r'\(layer "([^"]+)"\s*\(type "([^"]+)"\)(?:\s*\(color "[^"]*"\))?\s*\(thickness ([0-9.]+)\)', body)
    other = sum(float(t) for n, ty, t in layers if not n.startswith("dielectric"))
    diel = [n for n, ty, t in layers if n.startswith("dielectric")]
    core = round((total - other) / len(diel), 4)
    for n in diel:
        body = re.sub(r'(\(layer "%s"\s*\(type "[^"]+"\)\s*\(thickness )[0-9.]+' % n, r"\g<1>%g" % core, body)
    open(path, "w").write(txt[:m.start(1)] + body + txt[m.end(1):])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--interface", default=os.path.join(HERE, "board_interface.json"))
    ap.add_argument("--dxf", default=os.path.join(HERE, "board_outline.dxf"))
    ap.add_argument("--place", action="store_true", help="also place and lock SW1..SW4, J1 and the battery contacts J2/J3")
    a = ap.parse_args()
    iface = json.load(open(a.interface))
    board = pcbnew.LoadBoard(a.board)
    vid = apply(board, iface, a.dxf)
    msg = "applied Onshape %s" % vid
    if a.place:
        msg += "; placed %s" % (", ".join(place(board, iface)) or "nothing (no SW1..4/J1 on the board yet)")
    board.Save(a.board)
    fit_stackup(a.board, iface["board"]["thickness"])
    print(msg)


if __name__ == "__main__":
    sys.exit(main())
