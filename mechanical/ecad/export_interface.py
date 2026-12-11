"""MCAD -> ECAD handoff, generated from an Onshape version (never edited by hand).

Usage:  python3 mechanical/ecad/export_interface.py <onshape version id>
Writes, next to this script:
  board_outline.dxf      Edge.Cuts for KiCad: outline, screw clearance holes, pin hole + slot, FPC slot (mm, tag centre = 0,0)
  board_interface.json   everything the board must respect: holes, pins, clamp pads/posts, dome centres, FPC/ZIF,
                         display window, coin cell, top/bottom height keep-outs; tagged with the version id
  board_interface.png    quick picture of the same data
Coordinates: mm, viewed from the FRONT (display side), +y = up when the tag hangs in its reference orientation.
z values are tag-stack heights in the Assembled layout (wall = 0).
Needs the cloud environment's Onshape network secret (cad.onshape.com).
"""
import json, math, subprocess, sys, urllib.parse
from pathlib import Path

B = "https://cad.onshape.com/api/v10"
D, E = "d04091a63351f1b3ff3ee3be", "15bdec0e9a38072be9418483"
V = sys.argv[1]
HERE = Path(__file__).parent


def get(u):
    return json.loads(subprocess.run(["curl", "-sf", u], capture_output=True, check=True).stdout)


parts = {p["name"]: p["partId"] for p in get(f"{B}/parts/d/{D}/v/{V}/e/{E}")}


def pid(prefix):
    return [parts[n] for n in sorted(parts) if n.startswith(prefix)]


def q(p):
    return urllib.parse.quote(p, safe="")


def details(p):
    return get(f"{B}/parts/d/{D}/v/{V}/e/{E}/partid/{q(p)}/bodydetails")["bodies"][0]


def bbox(p):
    r = get(f"{B}/parts/d/{D}/v/{V}/e/{E}/partid/{q(p)}/boundingboxes")
    return {k: round(r[k] * 1000, 3) for k in ("lowX", "highX", "lowY", "highY", "lowZ", "highZ")}


mm = lambda v: round(v * 1000, 3)
P = lambda pt: (pt["x"] * 1000, pt["y"] * 1000, pt["z"] * 1000)


def planar_faces(body, nz, z):
    """Planar faces with normal (0,0,nz) at height z (mm), each as a list of its edges."""
    edges = {e["id"]: e for e in body["edges"]}
    out = []
    for f in body["faces"]:
        s = f.get("surface", {})
        if s.get("type") != "PLANE" or abs(abs(s["normal"]["z"]) - abs(nz)) > 1e-6 or abs(s["origin"]["z"] * 1000 - z) > 1e-3:
            continue
        out.append([[edges[c["edgeId"]] for c in lp["coedges"]] for lp in f["loops"]])
    return out


def circle_of(geom):
    """Centre and radius (mm) of an arc or circle edge geometry."""
    if "center" in geom:
        return P(geom["center"])[:2], geom["radius"] * 1000
    a, m, b = (P(geom[k])[:2] for k in ("startPoint", "quarterPoint", "midPoint"))
    ax, ay = a; bx, by = m; cx, cy = b
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def round_circles(loops):
    """Loops that are a single full circle (or two half arcs) -> (x, y, r)."""
    res = []
    for lp in loops:
        cs = [circle_of(e["geometry"]) for e in lp if "Arc" in e["geometry"]["btType"]]
        if cs and len(cs) == len(lp):
            (x, y), r = cs[0]
            if all(math.hypot(c[0][0] - x, c[0][1] - y) < 1e-3 and abs(c[1] - r) < 1e-3 for c in cs):
                res.append((round(x, 3), round(y, 3), round(r, 3)))
    return res


# ---- PCB envelope: outline and cut-outs from its top face
pcb = details(pid("HW PCB")[0])
pbb = bbox(pid("HW PCB")[0])
pcb_top, pcb_bot = pbb["highZ"], pbb["lowZ"]
top = planar_faces(pcb, 1, pcb_top)[0]
dxf, outline_r, cutouts = [], None, []
for lp in top:
    for e in lp:
        g = e["geometry"]
        if "Arc" not in g["btType"]:
            a, b = P(g["startPoint"]), P(g["endPoint"])
            dxf.append(("LINE", a[:2], b[:2]))
        else:
            (cx, cy), r = circle_of(g)
            if abs(g.get("arcSweep", 0) - 2 * math.pi) < 1e-6:
                dxf.append(("CIRCLE", (cx, cy), r))
            else:
                a, b = P(g["startPoint"]), P(g["endPoint"])
                a0 = math.degrees(math.atan2(a[1] - cy, a[0] - cx)); a1 = math.degrees(math.atan2(b[1] - cy, b[0] - cx))
                if g.get("arcIsClockwise"):
                    a0, a1 = a1, a0
                dxf.append(("ARC", (cx, cy), r, a0, a1))
    rc = round_circles([lp])
    if rc and abs(rc[0][0]) < 1e-3 and abs(rc[0][1]) < 1e-3 and rc[0][2] > 20:
        outline_r = rc[0][2]
holes = [c for c in round_circles(top) if c[2] < 5]
pin_hole = [c for c in holes if c[2] < 1.2]  # pin hole r1.1, screw holes r1.25
screw_holes = [c for c in holes if c[2] >= 1.2]


def loop_bbox(lp):
    pts = [P(e["geometry"][k])[:2] for e in lp for k in ("startPoint", "endPoint") if k in e["geometry"]]
    pts += [P(e["geometry"]["midPoint"])[:2] for e in lp if "midPoint" in e["geometry"]]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]


other = [loop_bbox(lp) for lp in top if not round_circles([lp])]
slots = [b for b in other if (b[2] - b[0]) < 30]  # pin slot (small) and FPC slot (wide)
pin_slot = [b for b in slots if (b[2] - b[0]) < 5]
fpc_slot = [b for b in slots if (b[2] - b[0]) >= 5]

# ---- shells: clamp pads (front, at PCB top), posts (back, at PCB bottom), pins (front)
front = details(pid("Tag front shell")[0])
back = details(pid("Tag back shell")[0])
_top = round_circles([lp for f in planar_faces(front, -1, pcb_top) for lp in f])
pads = sorted(c for c in _top if abs(c[2] - 1.8) < 0.05)
bosses = sorted(c for c in _top if c[2] > 2.2)  # pin collars are r2.0
posts = sorted(c for c in round_circles([lp for f in planar_faces(back, 1, pcb_bot) for lp in f]) if c[2] > 1.5)
# shell alignment lip (V13+): annular +z face on the back shell, below the board, centred on the tag
lip = None
for f in back["faces"]:
    sf = f.get("surface", {})
    if sf.get("type") != "PLANE" or sf["normal"]["z"] < 0.999:
        continue
    z = sf["origin"]["z"] * 1000
    if not (pcb_bot - 3 < z < pcb_bot - 0.01):
        continue
    edges = {e["id"]: e for e in back["edges"]}
    # arcs centred on the tag; V18+ the lip has a clocking notch, so its loop is arcs + 2 radial lines
    arcs = [circle_of(edges[c["edgeId"]]["geometry"]) for lp in f["loops"] for c in lp["coedges"]
            if "Arc" in edges[c["edgeId"]]["geometry"]["btType"]]
    rs = sorted({round(r, 3) for (x, y), r in arcs if abs(x) < 1e-3 and abs(y) < 1e-3})
    if len(arcs) >= 2 and len(rs) == 2 and max(rs) - min(rs) < 2:
        lip = {"r_inner": min(rs), "z_top": round(z, 3)}
pin_tips = sorted(round_circles([lp for f in planar_faces(front, -1, pcb_bot - 0.4) for lp in f]))

# ---- hardware around the board
def bboxes(prefix):
    return [bbox(p) for p in pid(prefix)]


domes = bboxes("HW Metal snap dome")
caps = bboxes("Button cap")
foam = bboxes("HW Foam pad")[0]
epd = bboxes("HW E-paper 1.54in")[0]
fpc = bboxes("HW E-paper FPC")[0]
zif = bboxes("HW FPC connector")[0]
cell = bboxes("HW CR2450")[0]
bneg = bboxes("HW Battery contact negative")
bpos = bboxes("HW Battery contact positive")
# 122 pad centre: direction from the part's bbox (symmetric about its angle), radius from the feature source
_fs = (HERE.parent / "onshape" / "sct_features.fs").read_text()
BATT_R = float(__import__("re").search(r"const BATT_POS_R = ([\d.]+);", _fs).group(1))
BATT_ANG = round(math.degrees(math.atan2((bpos[0]["lowY"] + bpos[0]["highY"]) / 2, (bpos[0]["lowX"] + bpos[0]["highX"]) / 2)) % 360, 2) if bpos else None
lens = bboxes("Lens")[0]
m2 = bboxes("HW M2x10")
ceiling = epd["highZ"]  # the panel sits against the lens, at the shell ceiling
# front shell inner wall turns 45 deg inward above the PCB (V14+): cone whose top circle is on the ceiling
chamfer = None
for f in front["faces"]:
    sf = f.get("surface", {})
    if sf.get("type") == "CONE" and abs(sf["origin"]["z"] * 1000 - ceiling) < 0.01:
        chamfer = (round(sf["radius"] * 1000, 3), round(sf["origin"]["z"] * 1000, 3))   # (r at the ceiling, ceiling z)

_bz = sorted({round(f["surface"]["origin"]["z"] * 1000, 3) for f in back["faces"]
              if f.get("surface", {}).get("type") == "PLANE" and abs(f["surface"]["normal"]["z"]) > 0.99})
_rim = max(z for z in _bz if z < pcb_bot - 1)        # back shell top rim
# inside floor: the +z face pierced by the cell bore (a centred circle well inside the wall); this skips small
# outside faces such as the V18 joint tick mark
_be = {e["id"]: e for e in back["edges"]}
def _has_centre_hole(f):
    for lp in f["loops"]:
        for c in lp["coedges"]:
            g = _be[c["edgeId"]]["geometry"]
            if "Arc" in g["btType"]:
                (x, y), r = circle_of(g)
                if abs(x) < 1e-3 and abs(y) < 1e-3 and r < 20:
                    return True
    return False
back_floor = max(round(f["surface"]["origin"]["z"] * 1000, 3) for f in back["faces"]
                 if f.get("surface", {}).get("type") == "PLANE" and f["surface"]["normal"]["z"] > 0.99
                 and round(f["surface"]["origin"]["z"] * 1000, 3) < _rim - 0.1 and _has_centre_hole(f))
ctr = lambda b: [round((b["lowX"] + b["highX"]) / 2, 3), round((b["lowY"] + b["highY"]) / 2, 3)]
rect = lambda b: [b["lowX"], b["lowY"], b["highX"], b["highY"]]

data = {
    "source": {"onshape_document": D, "element": E, "version": V,
               "generated_by": "mechanical/ecad/export_interface.py", "units": "mm",
               "frame": "front view (display side), tag centre = 0,0; z = height above the wall in the Assembled layout"},
    "board": {"outline": {"shape": "circle", "radius": outline_r}, "thickness": round(pcb_top - pcb_bot, 3),
              "z_bottom": pcb_bot, "z_top": pcb_top, "edge_cuts_dxf": "board_outline.dxf"},
    "mechanical_holes": {
        "shell_screw_clearance": [{"x": x, "y": y, "r": r, "note": "M2 clearance; board is clamped here between the front-shell boss (top) and a back-shell post (bottom), keep both sides bare to the boss radius + 0.5 mm"} for x, y, r in screw_holes],
        "locating_pin_hole": [{"x": x, "y": y, "r": r, "note": "round datum hole for the front-shell pin"} for x, y, r in pin_hole],
        "locating_pin_slot": [{"bbox": b, "note": "slot along the radius, second pin"} for b in pin_slot],
        "fpc_slot": [{"bbox": b, "note": "e-paper FPC passes down through here"} for b in fpc_slot],
    },
    "clamp": {"front_pads_on_top": [{"x": x, "y": y, "r": r} for x, y, r in pads],
              "back_posts_on_bottom": [{"x": x, "y": y, "r": r} for x, y, r in posts],
              "screw_bosses_on_top": [{"x": x, "y": y, "r": r} for x, y, r in bosses],
              "pins": [{"x": x, "y": y, "r": r} for x, y, r in pin_tips],
              "rule": "bare board (no copper, no parts) under each pad, boss and post, radius + 0.5 mm"},
    "buttons": [{"x": c[0], "y": c[1], "dome_d": round(d["highX"] - d["lowX"], 3), "dome_top_z": d["highZ"],
                 "note": "4-leg metal snap dome pad, centre contact + ring; cap plunger lands here"}
                for d in domes for c in [ctr(d)]],
    "display": {"panel_bbox": rect(epd), "panel_z": [epd["lowZ"], epd["highZ"]], "lens_bbox": rect(lens),
                "fpc_bbox": rect(fpc), "connector_bbox_bottom": rect(zif), "connector_z": [zif["lowZ"], zif["highZ"]],
                "connector_note": "24-pin 0.5 mm FPC connector on the BOTTOM side; part not chosen (Q-11)"},
    "foam_pad_top": {"bbox": rect(foam), "z": [foam["lowZ"], foam["highZ"]],
                     "rule": "no top-side parts under the foam pad"},
    "coin_cell": {"centre": ctr(cell), "d": round(cell["highX"] - cell["lowX"], 3), "z": [cell["lowZ"], cell["highZ"]],
                  "note": "CR2450 sits on the battery door below the board, negative face up. Contacts on the PCB bottom: a centre spring on the negative face and a side finger on the can wall (positive); a reversed cell touches neither terminal pair, so it cannot short."},
    "battery_contacts": {
        "negative": [{"x": ctr(b)[0], "y": ctr(b)[1], "part": "Keystone 112", "pad": [3.56, 4.0],
                      "note": "centred on the cell, arms along the radius to the 122; free height 1.0, compressed into the cell gap"} for b in bneg],
        "positive": [{"x": round(BATT_R * math.cos(math.radians(BATT_ANG)), 3), "y": round(BATT_R * math.sin(math.radians(BATT_ANG)), 3),
                      "angle_deg": BATT_ANG, "part": "Keystone 122", "pad": [1.4, 4.0],
                      "note": "pad centre; the finger leans in toward the cell centre and stands 5.4 mm below the board in a back-shell pocket"} for b in bpos],
        "rule": "Keystone catalog p.38: 11.4 mm between the inner pad edges for a CR2450"},
    "height_keepouts": {
        "top": [{"region": "general", "max_height": round(ceiling - pcb_top, 3)},
                {"region": "foam pad", "bbox": rect(foam), "max_height": 0.0},
                {"region": "e-paper panel outside the foam", "bbox": rect(epd), "max_height": round(epd["lowZ"] - pcb_top, 3)},
                {"region": "button caps (plunger + flange)", "circles": [{"x": ctr(c)[0], "y": ctr(c)[1], "r": round((c["highX"] - c["lowX"]) / 2, 3)} for c in caps],
                 "max_height": round(min(c["lowZ"] for c in caps) - pcb_top, 3), "note": "only the dome itself inside the cap radius"},
                *([{"region": "board edge under the front shell's 45 deg inner wall", "annulus": {"x": 0.0, "y": 0.0, "r_inner": chamfer[0]},
                    "max_height": f"{round(chamfer[1] + chamfer[0] - pcb_top, 3)} - r (mm, r = distance from the tag centre)",
                    "at_board_edge": round(chamfer[1] + chamfer[0] - pcb_top - outline_r, 3)}] if chamfer else [])],
        "bottom": [{"region": "general", "max_depth": round(pcb_bot - back_floor, 3)},
                   {"region": "over the coin cell", "circle": {"x": ctr(cell)[0], "y": ctr(cell)[1], "r": round((cell["highX"] - cell["lowX"]) / 2 + 0.5, 3)},
                    "max_depth": round(pcb_bot - cell["highZ"], 3)},
                   *([{"region": "shell alignment lip (back shell, under the board edge)", "annulus": {"x": 0.0, "y": 0.0, "r_inner": lip["r_inner"]},
                       "max_depth": round(pcb_bot - lip["z_top"], 3)}] if lip else []),
                   {"region": "shell clocking key (front shell tab with a 45 deg underside, at +y)",
                    "sector": {"x": 0.0, "y": 0.0, "r_inner": 32.4, "deg": [85.5, 94.5]}, "max_depth": 0.0,
                    "note": "V18+: tab from KEY_R0 32.5 out to the wall, 0.2 mm under the board edge at r 33; keep the board bottom clear here"},
                   {"region": "M2 screw shanks", "circles": [{"x": ctr(b)[0], "y": ctr(b)[1], "r": 1.5} for b in m2], "max_depth": 0.0}],
    },
}
(HERE / "board_interface.json").write_text(json.dumps(data, indent=1))

# ---- DXF (R12, Edge.Cuts)
def dxf_text():
    o = ["0", "SECTION", "2", "ENTITIES"]
    for ent in dxf:
        if ent[0] == "LINE":
            (x1, y1), (x2, y2) = ent[1], ent[2]
            o += ["0", "LINE", "8", "Edge.Cuts", "10", f"{x1:.4f}", "20", f"{y1:.4f}", "11", f"{x2:.4f}", "21", f"{y2:.4f}"]
        elif ent[0] == "CIRCLE":
            (x, y), r = ent[1], ent[2]
            o += ["0", "CIRCLE", "8", "Edge.Cuts", "10", f"{x:.4f}", "20", f"{y:.4f}", "40", f"{r:.4f}"]
        else:
            (x, y), r, a0, a1 = ent[1:]
            o += ["0", "ARC", "8", "Edge.Cuts", "10", f"{x:.4f}", "20", f"{y:.4f}", "40", f"{r:.4f}", "50", f"{a0:.4f}", "51", f"{a1:.4f}"]
    return "\n".join(o + ["0", "ENDSEC", "0", "EOF"]) + "\n"


(HERE / "board_outline.dxf").write_text(f"999\nOnshape {V} board outline (Edge.Cuts), mm\n" + dxf_text())

# ---- preview
from PIL import Image, ImageDraw, ImageFont
S, C = 12, 450
im = Image.new("RGB", (900, 900), "white"); d = ImageDraw.Draw(im)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
T = lambda x, y: (C + x * S, C - y * S)
def box(b, **k): d.rectangle([T(b[0], b[3]), T(b[2], b[1])], **k)
def circ(x, y, r, **k): d.ellipse([T(x - r, y + r), T(x + r, y - r)], **k)
circ(0, 0, outline_r, fill="#2f7a46")
box(rect(epd), outline="#cccccc", width=2)
box(rect(foam), fill="#1f2a24")
box(rect(zif), outline="#ffcc33", width=3)
for b in fpc_slot + pin_slot: box(b, fill="white")
for x, y, r in holes: circ(x, y, r, fill="white")
for x, y, r in pads + bosses: circ(x, y, r + 0.5, outline="#ff6b6b", width=3)
for dm in domes: c = ctr(dm); circ(c[0], c[1], (dm["highX"] - dm["lowX"]) / 2, fill="#d9dde3")
for cp in caps: c = ctr(cp); circ(c[0], c[1], (cp["highX"] - cp["lowX"]) / 2, outline="#9ad0ff", width=2)
c = ctr(cell); circ(c[0], c[1], (cell["highX"] - cell["lowX"]) / 2, outline="#ffffff", width=2)
d.text((20, 20), f"Board interface from Onshape {V[:8]} (front view, mm grid 12 px)", font=f, fill="black")
legend = [("#1f2a24", "foam pad: no top parts"), ("#cccccc", "e-paper outline"), ("#ffcc33", "FPC connector (bottom)"),
          ("#ff6b6b", "clamp pad, boss, post: bare board"), ("#9ad0ff", "button cap"), ("#d9dde3", "snap dome pad"), ("#ffffff", "coin cell (below)")]
for i, (col, t) in enumerate(legend):
    d.rectangle([20, 830 - i * 22, 34, 844 - i * 22], fill=col, outline="black"); d.text((42, 830 - i * 22), t, font=f, fill="black")
im.save(HERE / "board_interface.png")
print(json.dumps({"outline_r": outline_r, "screw_holes": screw_holes, "pin_hole": pin_hole, "pin_slot": pin_slot,
                  "fpc_slot": fpc_slot, "pads": pads, "posts": posts, "pins": pin_tips, "back_floor": back_floor,
                  "ceiling": ceiling}, indent=0))
