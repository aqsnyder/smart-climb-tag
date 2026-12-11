"""Check every part's courtyard against the height keep-outs that KiCad DRC can't see.

    kipy hw/tag-board/scripts/check_heights.py

The limits come from mechanical/ecad/board_interface.json (height_keepouts: top max_height, bottom max_depth, mm
from the board face). Part heights are the body heights below, from the footprint name; anything not listed fails, so
a new part needs its height here. The battery contacts (J2, J3) and the snap domes (SW*) are placed by the interface
itself and are skipped. Exit code 1 on any violation, so it can run in CI after the KiCad image is available there.
"""
import json
import math
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(os.path.dirname(HERE), "tag-board.kicad_pcb")
IFACE = os.path.join(HERE, "..", "..", "..", "mechanical", "ecad", "board_interface.json")
CX, CY = 125.0, 125.0
SKIP = ("J2", "J3", "SW")

# body height in mm, by footprint name (max from the datasheet where we have one, else the KiCad model nominal)
HEIGHT = {
    "C_0402_1005Metric": 0.55, "R_0402_1005Metric": 0.40,
    "C_0603_1608Metric": 0.90, "R_0603_1608Metric": 0.55, "L_0603_1608Metric": 0.90,
    "C_0805_2012Metric": 1.35,                      # GRM21B: 1.25 +-0.1
    "L_TDK_MLZ2012_h1.25mm": 1.35,
    "D_SOD-123": 1.35, "SOT-23": 1.12, "SOT-323_SC-70": 1.10,
    "Crystal_SMD_2012-2Pin_2.0x1.2mm": 0.60,        # Epson FC-12M
    "Raytac_AN54LV-15": 1.50, "LGA-12_2X2X0P86_STM": 0.86,
    "CONN24x1_FH34SRJ-24S-0.5SH50_HIR": 1.00,       # Hirose FH34SRJ: 1.0 mm high
    "TestPoint_Pad_D1.0mm": 0.0, "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical": 0.0,
    "SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm": 0.0,
}


def limit(zones, x, y):
    """The lowest limit of all the zones that contain the point (front-view mm)."""
    r = math.hypot(x, y)
    best, why = None, None
    for z in zones:
        lim = z.get("max_height", z.get("max_depth"))
        hit = False
        if "bbox" in z:
            x0, y0, x1, y1 = z["bbox"]
            hit = x0 <= x <= x1 and y0 <= y <= y1
        elif "circle" in z:
            c = z["circle"]
            hit = math.hypot(x - c["x"], y - c["y"]) <= c["r"]
        elif "circles" in z:
            hit = any(math.hypot(x - c["x"], y - c["y"]) <= c["r"] for c in z["circles"])
        elif "annulus" in z:
            hit = r >= z["annulus"]["r_inner"]
            if hit and isinstance(lim, str):
                lim = 33.45 - r                     # front shell's 45 deg wall (the zone gives the formula)
        elif "sector" in z:
            s = z["sector"]
            a = math.degrees(math.atan2(y, x)) % 360
            hit = r >= s["r_inner"] and s["deg"][0] <= a <= s["deg"][1]
        else:
            hit = True                              # "general"
        if hit and (best is None or lim < best):
            best, why = lim, z["region"]
    return best, why


def outline_points(f, layer, step=0.1):
    f.BuildCourtyardCaches()
    poly = f.GetCourtyard(layer)
    pts = []
    for i in range(poly.OutlineCount()):
        o = poly.Outline(i)
        n = o.PointCount()
        for k in range(n):
            a, b = o.CPoint(k), o.CPoint((k + 1) % n)
            ax, ay, bx, by = (pcbnew.ToMM(v) for v in (a.x, a.y, b.x, b.y))
            m = max(1, int(math.hypot(bx - ax, by - ay) / step))
            pts += [(ax + (bx - ax) * t / m, ay + (by - ay) * t / m) for t in range(m)]
    if not pts:  # no courtyard: use the pads' bounding box
        bb = f.GetBoundingBox(False)
        pts = [(pcbnew.ToMM(bb.GetX() + dx), pcbnew.ToMM(bb.GetY() + dy)) for dx in (0, bb.GetWidth())
               for dy in (0, bb.GetHeight())]
    # the centre too, so a zone smaller than the part still counts
    c = f.GetPosition()
    pts.append((pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)))
    return [(x - CX, CY - y) for x, y in pts]


def main():
    zones = json.load(open(IFACE))["height_keepouts"]
    board = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else BOARD)
    bad = 0
    for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = f.GetReference()
        if ref.startswith(SKIP):
            continue
        name = str(f.GetFPID().GetLibItemName())
        h = HEIGHT.get(name)
        if h is None:
            print("%s: no height for footprint %s (add it to HEIGHT)" % (ref, name))
            bad += 1
            continue
        side = "bottom" if f.IsFlipped() else "top"
        layer = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        worst = None
        for x, y in outline_points(f, layer):
            lim, why = limit(zones[side], x, y)
            if lim is not None and h > lim + 1e-6 and (worst is None or lim < worst[0]):
                worst = (lim, why, x, y)
        if worst:
            bad += 1
            print("%s (%s, %.2f mm) breaks '%s' (max %.2f) at %.1f, %.1f" % (ref, side, h, worst[1], worst[0], worst[2], worst[3]))
    print("height check: %d problem(s)" % bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
