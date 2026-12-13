"""Ground pours and the Freerouting round trip for the tag board.

    kipy hw/tag-board/scripts/route_board.py prep /tmp/tag-board.dsn     # rip up, pre-route, pours, DSN
    xvfb-run -a java -jar freerouting-1.9.0.jar -de /tmp/tag-board.dsn -do /tmp/tag-board.ses -mp 100 -mt 1
    kipy hw/tag-board/scripts/route_board.py import /tmp/tag-board.ses   # import the routes, stitch, refill the pours
    kicad-cli pcb drc --format json --severity-all -o /tmp/drc.json hw/tag-board/tag-board.kicad_pcb
    kipy hw/tag-board/scripts/route_board.py prune /tmp/drc.json         # only if DRC lists dangling tracks; repeat

prep removes every track and via, then draws the tracks that matter by fixed geometry and locks them: the e-paper
booster's hot loops (PRE_TRACKS), U1's supply loop with the two signal pins inside it (PRE_FRONT) and the reset
line under the module (PRE_BACK). KiCad writes locked tracks to the DSN as fixed wires, so Freerouting routes the
rest around them. prep also narrows Power to 0.2 and GND to 0.25 mm in the DSN only (U1 and J1 pads are 0.3 mm
wide on a 0.5-0.55 mm pitch, so a 0.4 mm track can't leave them; the cell's own 10-30 ohm swamps a 0.2 mm track's
few tens of milliohms), drops rule areas that only keep parts out (KiCad exports them as full keepouts), gives
signals 0.5/0.2 vias, moves the outline and cut-outs in by 0.06 mm for the 0.25 mm edge clearance, and writes the
nets in reverse order (see reverse_nets).
The project's net classes are not changed. Freerouting 1.9.0 is the version that honours -mp headless (run it under
xvfb-run); 2.1.0 ignored the pass limit and never wrote the SES. It can end with a net left out and says so
nowhere useful: after import, DRC must show 0 unconnected items.
import adds GND stitching vias on a grid wherever both pours have copper and nothing else is near, then one more
into each pour island still without a via, then refills.
Run with KiCad's Python (pcbnew); in a cloud session that is the kicad/kicad:10.0-full image (see CLAUDE.md).
"""
import math
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(os.path.dirname(HERE), "tag-board.kicad_pcb")
CX, CY = 125.0, 125.0
R_BOARD = 33.0
POURS = (("GND_TOP", pcbnew.F_Cu), ("GND_BOTTOM", pcbnew.B_Cu))
DSN_WIDTHS = {"Power": 0.2, "GND": 0.25}
STITCH_PITCH = 3.0     # mm grid for stitching vias
STITCH_VIA = (0.5, 0.2)


def mm(v):
    return pcbnew.FromMM(v)


def add_pours(board):
    gnd = board.FindNet("GND")
    have = {z.GetZoneName() for z in board.Zones()}
    for name, layer in POURS:
        if name in have:  # already there (a second routing pass): keep it
            continue
        z = pcbnew.ZONE(board)
        z.SetZoneName(name)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetAssignedPriority(0)
        z.SetLocalClearance(mm(0.2))
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)  # SMD pads solid: thermals starve between fine-pitch pads
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ol = z.Outline()
        ol.NewOutline()
        for k in range(72):  # a little outside the edge: the fill stops at the edge clearance
            a = 2 * math.pi * k / 72
            ol.Append(mm(CX + (R_BOARD + 0.5) * math.cos(a)), mm(CY + (R_BOARD + 0.5) * math.sin(a)))
        board.Add(z)


# parts that get a locked GND via before autorouting (none since GND is routed as tracks; kept for hand use)
GND_FANOUT = ()
FANOUT_TRACK = 0.25


def pad_clear(board, p, r, layers, own=None):
    """No pad (any net, except own) and no non-GND track within 0.2 mm of a disc of radius r at p."""
    gap = mm(0.2)
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad is own or not any(pad.IsOnLayer(l) for l in layers):
                continue
            bb = pad.GetBoundingBox()
            bb.Inflate(int(r + gap))
            if bb.Contains(p):
                return False
    return all(clear_of_others(board, p, l, r) for l in layers)


def gnd_fanout(board):
    """A locked via and a short track at the GND pads of GND_FANOUT, before autorouting: the autorouter then routes
    round them, and those GND pads don't end up on pour islands walled in by signal tracks."""
    gnd = board.FindNet("GND")
    r = mm(STITCH_VIA[0] / 2)
    placed = [v.GetPosition() for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
    added = 0
    for f in board.GetFootprints():
        if f.GetReference() not in GND_FANOUT:
            continue
        for pad in f.Pads():
            if pad.GetNetname() != "GND" or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            layer = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu   # pad.GetLayer() says F.Cu on flipped parts
            c = pad.GetPosition()
            reach = max(pad.GetSize().x, pad.GetSize().y) / 2
            best = None
            for dist in (reach + mm(0.55), reach + mm(0.8), reach + mm(1.1)):
                for k in range(16):
                    a = 2 * math.pi * k / 16
                    q = pcbnew.VECTOR2I(int(c.x + dist * math.cos(a)), int(c.y + dist * math.sin(a)))
                    if math.hypot(q.x - CX * 1e6, q.y - CY * 1e6) > mm(R_BOARD - 1.0):
                        continue
                    if any(math.hypot(q.x - v.x, q.y - v.y) < mm(0.75) for v in placed):
                        continue
                    if not pad_clear(board, q, r, (pcbnew.F_Cu, pcbnew.B_Cu), own=pad):
                        continue
                    # the track from the pad edge to the via must clear other pads too
                    mid = [pcbnew.VECTOR2I(int(c.x + (q.x - c.x) * t), int(c.y + (q.y - c.y) * t))
                           for t in (0.5, 0.7, 0.85)]
                    if all(pad.HitTest(m) or pad_clear(board, m, mm(FANOUT_TRACK / 2), (layer,), own=pad)
                           for m in mid):
                        best = q
                        break
                if best:
                    break
            if best is None:
                print("no room for a GND via at %s pad %s" % (f.GetReference(), pad.GetNumber()))
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(best)
            v.SetWidth(mm(STITCH_VIA[0]))
            v.SetDrill(mm(STITCH_VIA[1]))
            v.SetNet(gnd)
            v.SetLocked(True)
            board.Add(v)
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(c)
            t.SetEnd(best)
            t.SetWidth(mm(FANOUT_TRACK))
            t.SetLayer(layer)
            t.SetNet(gnd)
            t.SetLocked(True)
            board.Add(t)
            placed.append(best)
            added += 1
    return added


# ---- booster hot loops, routed by hand-written geometry before the autorouter runs (12/11)
# kicad-loop-inductance measures these loops (tag-board.loops.toml); the autorouter doesn't know they matter. The
# tracks are locked and go to the DSN as protected wires, so Freerouting routes everything else around them.
# Coordinates are (u, v) mm in the bottom view, origin at Q2's centre, u to the right, v up: front-frame
# x = BOOST[0] - u, y = BOOST[1] + v. Keep BOOST and the part positions in place_parts.py in step.
BOOST = (17.3, -13.2)
SW, PN = "Net-(D1-A)", "Net-(D2-A)"
PRE_TRACKS = (
    # net, width, points
    (SW, 0.4, ((0, 0.89), (0, 2.6))),                       # Q2 drain up to the switch node
    (SW, 0.5, ((-0.95, 2.6), (0.5, 2.6))),                  # C18.1 - D1 anode
    (SW, 0.4, ((0, 2.6), (0, 4.4))),                        # up to L2
    ("/Display/VGH", 0.5, ((3.8, 2.6), (3.8, 0.75))),       # D1 cathode - C14
    ("GND", 0.5, ((3.8, -0.85), (2.09, -0.85))),            # C14 - R2: the boost ring's ground
    ("/Display/RESE", 0.3, ((0.65, -0.89), (0.65, -0.2), (1.4, 0.55), (2.09, 0.75))),   # Q2 source - R2
    ("/Display/GDR", 0.25, ((-0.65, -0.89), (-0.68, -2.0))),    # Q2 gate - R5
    (PN, 0.5, ((-2.85, 2.6), (-2.85, 0.9), (-5.15, 0.9))),  # C18.2 - D2 anode - D3 cathode
    ("GND", 0.5, ((2.09, -0.85), (2.09, -2.3), (1.5, -2.9), (-2.3, -2.9), (-2.85, -2.4))),   # R2 - D2 cathode
    ("GND", 0.3, ((0.28, -2.0), (0.28, -2.9))),             # R5
    ("GND", 0.5, ((-3.1, -3.85), (-3.1, -2.4))),            # C15 - D2 cathode
    ("/Display/VGL", 0.5, ((-4.9, -3.85), (-4.9, -2.4))),   # C15 - D3 anode
    ("+EPD", 0.4, ((0, 6.2), (1.32, 6.2))),                 # L2 - C17
    ("GND", 0.4, ((2.95, -0.85), (2.95, -1.95))),           # to the via under the boost ring
    ("GND", 0.4, ((-1.2, -2.9), (-1.2, -3.75))),            # to the via under the pump
    ("GND", 0.3, ((2.28, 6.2), (3.2, 6.2))),                # C17 to its via
)
# U1's supply loop, in front-frame mm on the top side: +BATT pad 20 and GND pad 15 to C5, GND along the
# corner's bisector, clear of both pad rows; C4 joins C5 pad to pad, and each rail gets its via behind C4.
# Left to the autorouter, pad 15 was once walled in by EPD_PWR_N and never connected, and a +BATT via dropped
# in front of pin 24 once stranded EPD_MOSI. Pins 16 and 18 sit between the supply pins, so they leave through
# vias inside this loop: keep the pocket (x 18.3..20.3) wide enough for two.
PRE_FRONT = (
    ("GND", 0.25, ((20.32, 12.21), (18.27, 13.08), (17.4, 13.08), (16.2, 13.08), (15.3, 13.08))),
    ("+BATT", 0.2, ((21.02, 10.71), (20.86, 10.55), (18.6, 10.55), (18.2, 10.95), (18.2, 11.5), (17.58, 12.12),
                    (17.4, 12.12), (16.2, 12.12), (15.3, 12.12))),
    # the two signal pins inside the loop, each to its own via (the autorouter spent the room on one and
    # stranded the other, twice)
    ("/MCU/SWO", 0.2, ((20.79, 11.21), (20.5, 11.1), (18.85, 11.1))),                          # pin 18
    ("EPD_PWR_N", 0.2, ((20.56, 11.71), (20.3, 11.6), (19.6, 11.6), (19.45, 11.75), (19.3, 11.75))),   # pin 16
    ("/MCU/NRESET", 0.2, ((26.25, 9.24), (26.4, 8.2))),                                        # pin 43
)
PRE_FRONT_VIAS = (("/MCU/SWO", (18.85, 11.1)), ("EPD_PWR_N", (19.3, 11.75)),
                  ("+BATT", (15.3, 12.12)), ("GND", (15.3, 13.08)), ("/MCU/NRESET", (26.4, 8.2)))
# Reset runs from pin 43 on U1's far row to the SWD pads J5, on the bottom under the module. Routed first: the
# autorouter otherwise fences pin 43 in with the long button and display runs and can't reach J5.
PRE_BACK = (
    ("/MCU/NRESET", 0.2, ((26.4, 8.2), (16.6, 18.0), (16.6, 23.35), (16.2, 23.75), (13.0, 23.75), (12.5, 23.25),
                          (12.5, 22.14))),
)
PRE_VIAS = (("GND", (2.95, -1.95)), ("GND", (-1.2, -3.75)), ("GND", (3.2, 6.2)))    # down to the top-side pour


def clear_routing(board):
    """Remove every track and via: prep always starts the routing from nothing."""
    n = 0
    for t in list(board.GetTracks()):
        board.Remove(t)
        n += 1
    return n


def preroute(board):
    xy = lambda u, v: pcbnew.VECTOR2I(mm(CX + BOOST[0] - u), mm(CY - (BOOST[1] + v)))
    front = lambda x, y: pcbnew.VECTOR2I(mm(CX + x), mm(CY - y))
    jobs = [(net, w, pts, xy, pcbnew.B_Cu) for net, w, pts in PRE_TRACKS] + \
           [(net, w, pts, front, pcbnew.F_Cu) for net, w, pts in PRE_FRONT] + \
           [(net, w, pts, front, pcbnew.B_Cu) for net, w, pts in PRE_BACK]
    for net, w, pts, at, layer in jobs:
        code = board.FindNet(net)
        if code is None:
            raise SystemExit("preroute: no net %s" % net)
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(at(*a))
            t.SetEnd(at(*b))
            t.SetWidth(mm(w))
            t.SetLayer(layer)
            t.SetNet(code)
            t.SetLocked(True)
            board.Add(t)
    for net, at, frame in [(n, a, xy) for n, a in PRE_VIAS] + [(n, a, front) for n, a in PRE_FRONT_VIAS]:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(frame(*at))
        v.SetWidth(mm(STITCH_VIA[0]))
        v.SetDrill(mm(STITCH_VIA[1]))
        v.SetNet(board.FindNet(net))
        v.SetLocked(True)
        board.Add(v)
    return sum(len(j[2]) - 1 for j in jobs), len(PRE_VIAS) + len(PRE_FRONT_VIAS)


def has_preroute(board):
    return any(t.IsLocked() for t in board.GetTracks())


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def prep(dsn):
    board = pcbnew.LoadBoard(BOARD)
    if board.GetTracks():
        print("removed %d old tracks and vias" % clear_routing(board))
        board.Save(BOARD)
        sys.stdout.flush()
        # start over in a fresh process: pcbnew crashes when it fills zones in the session that removed the
        # tracks, and a second LoadBoard in one process hands back an unusable object
        os.execv(sys.executable, [sys.executable] + sys.argv)
    print("pre-routed the booster and U1's supply pins: %d tracks, %d vias" % preroute(board))
    add_pours(board)
    if not any(t.IsLocked() and t.GetNetname() == "GND" for t in board.GetTracks()):
        print("%d GND fan-out vias" % gnd_fanout(board))
    fill(board)
    board.Save(BOARD)
    # rule areas that only keep parts out (the foam pad, the clocking key) would go to the DSN as full keepouts;
    # the pours stay out too, so the autorouter routes GND as tracks like any net and no GND pad can end up on a
    # pour island (with the pours as planes it left several walled in)
    for z in list(board.Zones()):
        if (z.GetIsRuleArea() and not (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias())) or \
                z.GetZoneName() in dict(POURS):
            board.Remove(z)
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise SystemExit("DSN export failed")
    text = open(dsn).read()
    for cls, w in DSN_WIDTHS.items():
        # (class Power net1 net2 ... (circuit (use_via ...)) (rule (width 400) (clearance 200)))
        text = re.sub(r'(\(class "?%s"?\s.*?\(rule\s*\(width )[\d.]+' % cls,
                      lambda m: m.group(1) + "%g" % (w * 1000), text, flags=re.S)
    text = dsn_tweaks(text)
    open(dsn, "w").write(text)
    print("pours added; DSN written to %s" % dsn)


SMALL_VIA = '"Via[0-1]_500:200_um"'
EDGE_SHRINK = 0.06   # mm: Freerouting keeps the class clearance (0.2) from the edge, the board wants 0.25


def grow(coords, d):
    """Mitre-offset a closed convex polygon (DSN coordinate string) outward by d."""
    v = [float(c) for c in coords.split()]
    pts = [(v[k], v[k + 1]) for k in range(0, len(v), 2)]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    n = len(pts)
    area = sum(pts[k][0] * pts[(k + 1) % n][1] - pts[(k + 1) % n][0] * pts[k][1] for k in range(n))
    sgn = -1 if area < 0 else 1      # outward normal side for this winding

    def normal(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        return (sgn * dy / ln, -sgn * dx / ln)
    out = []
    for k in range(n):
        n1, n2 = normal(pts[k - 1], pts[k]), normal(pts[k], pts[(k + 1) % n])
        dot = n1[0] * n2[0] + n1[1] * n2[1]
        f = d / (1 + dot) if dot > -0.9 else d
        out.append((pts[k][0] + (n1[0] + n2[0]) * f, pts[k][1] + (n1[1] + n2[1]) * f))
    out.append(out[0])
    return "  ".join("%.1f %.1f" % p for p in out)


def reverse_nets(text):
    """Write the nets in reverse order. Freerouting 1.9.0 routes in the order it reads them, and with KiCad's
    order (and two others tried) it gave up with one net near U1 unrouted; reversed, it finishes."""
    first = text.index("(net ", text.index("(network"))
    blocks, pos = [], first
    while text.startswith("(net ", pos):
        depth, q = 0, pos
        while True:
            depth += {"(": 1, ")": -1}.get(text[q], 0)
            q += 1
            if depth == 0:
                break
        blocks.append(text[pos:q])
        end = q
        pos = q + len(text[q:]) - len(text[q:].lstrip())
    return text[:first] + "\n    ".join(reversed(blocks)) + text[end:]


def dsn_tweaks(text):
    """Small vias (0.5/0.2, in the board's via list) for signals; power and GND keep 0.6/0.3. Pull the outline in
    and push the cut-outs out by EDGE_SHRINK so the copper-to-edge clearance holds."""
    text = text.replace('    (padstack "Via[0-1]_600:300_um"',
                        '    (padstack %s\n      (shape (circle F.Cu 500))\n      (shape (circle B.Cu 500))\n'
                        '      (attach off)\n    )\n    (padstack "Via[0-1]_600:300_um"' % SMALL_VIA, 1)
    text = text.replace('(via "Via[0-1]_600:300_um")', '(via %s "Via[0-1]_600:300_um")' % SMALL_VIA, 1)

    def cls(m):
        block = m.group(0)
        name = block.split()[1]
        if not (name.startswith("Power ") or name == "Power" or name.startswith("GND")):
            block = block.replace('(use_via "Via[0-1]_600:300_um")', "(use_via %s)" % SMALL_VIA)
        return block
    text = re.sub(r'\(class .*?\(use_via [^)]*\)', cls, text, flags=re.S)

    # board cut-outs (holes, slots) come through as 'signal' keepouts: grow them so copper stays EDGE_GROW + the
    # class clearance (0.2) = the board's 0.25 mm copper-to-edge rule
    text = re.sub(r'\(keepout "" \(polygon signal 0([^)]*)\)', lambda m: '(keepout "" (polygon signal 0  %s)'
                  % grow(m.group(1), EDGE_SHRINK * 1000), text)

    text = reverse_nets(text)

    i = text.index("(boundary")
    j = text.index(")", text.index("(path pcb 0", i))
    head, body = text[i:j].split("(path pcb 0", 1)
    nums = [float(v) for v in body.split()]
    k = (R_BOARD - EDGE_SHRINK) / R_BOARD
    cx, cy = CX * 1000, -CY * 1000
    pts = ["%.1f %.1f" % (cx + (nums[n] - cx) * k, cy + (nums[n + 1] - cy) * k) for n in range(0, len(nums), 2)]
    return text[:i] + head + "(path pcb 0  " + "  ".join(pts) + text[j:]


def stitch(board):
    """GND vias on a grid where both pours have copper with room to spare."""
    gnd = board.FindNet("GND")
    zones = {z.GetLayer(): z for z in board.Zones() if z.GetZoneName() in dict(POURS)}
    need = mm(STITCH_VIA[0] / 2 + 0.35)  # via radius + clearance margin, all round inside both fills
    added = 0
    have = {(v.GetPosition().x, v.GetPosition().y) for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T}
    n = int(R_BOARD // STITCH_PITCH)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * STITCH_PITCH, j * STITCH_PITCH
            if math.hypot(x, y) > R_BOARD - 2.0:
                continue
            p = pcbnew.VECTOR2I(mm(CX + x), mm(CY - y))
            if (p.x, p.y) in have:   # kept from an earlier pass
                continue
            # not on top of a routed via: the fill flows round a GND via, so the disc test alone passes next to one
            # (v0.2: a stitch landed 0.28 mm from a routed GND via, a hole_to_hole warning)
            if any(math.hypot(p.x - q[0], p.y - q[1]) < mm(1.0) for q in have):
                continue
            ok = True
            for layer, z in zones.items():
                fp = z.GetFilledPolysList(layer)
                # the whole via disc (plus margin) must sit in copper: test points round it
                for k in range(8):
                    a = math.pi * k / 4
                    q = pcbnew.VECTOR2I(int(p.x + need * math.cos(a)), int(p.y + need * math.sin(a)))
                    if not fp.Contains(q):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(p)
            v.SetWidth(mm(STITCH_VIA[0]))
            v.SetDrill(mm(STITCH_VIA[1]))
            v.SetNet(gnd)
            board.Add(v)
            added += 1
    return added


def via_fits(fills, p, need):
    for fp in fills:
        for k in range(8):
            a = math.pi * k / 4
            q = pcbnew.VECTOR2I(int(p.x + need * math.cos(a)), int(p.y + need * math.sin(a)))
            if not fp.Contains(q):
                return False
        if not fp.Contains(p):
            return False
    return True


def seg_dist(p, a, b):
    ax, ay, bx, by, px, py = a.x, a.y, b.x, b.y, p.x, p.y
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / float(dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def clear_of_others(board, p, layer, r):
    """True if a via of radius r at p keeps 0.2 mm from every non-GND track and pad on the layer."""
    gap = mm(0.2)
    for t in board.GetTracks():
        if t.GetNetname() == "GND" or not t.IsOnLayer(layer):
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if math.hypot(p.x - t.GetPosition().x, p.y - t.GetPosition().y) < r + gap + t.GetWidth(layer) / 2:
                return False
        elif seg_dist(p, t.GetStart(), t.GetEnd()) < r + gap + t.GetWidth() / 2:
            return False
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetname() == "GND" or not pad.IsOnLayer(layer):
                continue
            bb = pad.GetBoundingBox()
            bb.Inflate(int(r + gap))
            if bb.Contains(p):
                return False
    for z in board.Zones():  # rule areas that forbid vias
        if z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Contains(p):
            return False
    return True


def stitch_islands(board):
    """One via into each pour island that has no GND via in it yet: inside the island, clear of other nets on the
    other layer (it joins whatever GND copper is there)."""
    gnd = board.FindNet("GND")
    zones = {z.GetLayer(): z for z in board.Zones() if z.GetZoneName() in dict(POURS)}
    need = mm(STITCH_VIA[0] / 2 + 0.25)
    r = mm(STITCH_VIA[0] / 2)
    vias = [v.GetPosition() for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == "GND"]
    added = 0
    for layer, z in zones.items():
        fp = z.GetFilledPolysList(layer)
        for i in range(fp.OutlineCount()):
            island = pcbnew.SHAPE_POLY_SET()
            island.AddOutline(fp.Outline(i))
            if any(island.Contains(v) for v in vias):
                continue
            bb = fp.Outline(i).BBox()
            step = mm(0.25)
            done = False
            y = bb.GetY()
            while y < bb.GetBottom() and not done:
                x = bb.GetX()
                while x < bb.GetRight():
                    p = pcbnew.VECTOR2I(x, y)
                    other = pcbnew.B_Cu if layer == pcbnew.F_Cu else pcbnew.F_Cu
                    if island.Contains(p) and via_fits([fp], p, need) and clear_of_others(board, p, other, r) \
                            and clear_of_others(board, p, layer, r):
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(p)
                        v.SetWidth(mm(STITCH_VIA[0]))
                        v.SetDrill(mm(STITCH_VIA[1]))
                        v.SetNet(gnd)
                        board.Add(v)
                        vias.append(p)
                        added += 1
                        done = True
                        break
                    x += step
                y += step
    return added


def do_import(ses):
    board = pcbnew.LoadBoard(BOARD)
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise SystemExit("SES import failed")
    if not has_preroute(board):                     # the session came back without the protected wires
        print("pre-routes put back: %d tracks, %d vias" % preroute(board))
    board.Save(BOARD)
    print("routes imported")
    finish(None, board)


def prune(report):
    """Remove the tracks a DRC report (kicad-cli pcb drc --format json --severity-all) lists as dangling, then
    refill. Freerouting cannot split a fixed wire; now and then it joins one mid-way with a short stub that
    doubles a connection the fixed wire already makes, and KiCad flags the stub. Run DRC and this again until
    DRC reports none (a stub of two segments takes two rounds)."""
    import json
    board = pcbnew.LoadBoard(BOARD)
    tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and not t.IsLocked()]
    n = 0
    for v in json.load(open(report)).get("violations", []):
        if v["type"] != "track_dangling":
            continue
        at = v["items"][0]["pos"]
        q = pcbnew.VECTOR2I(mm(at["x"]), mm(at["y"]))
        for t in tracks:
            c = t.GetCenter()
            if min(math.hypot(q.x - e.x, q.y - e.y) for e in (t.GetStart(), t.GetEnd(), c)) < mm(0.002) and \
                    "[%s]" % t.GetNetname() in v["items"][0]["description"]:
                board.Remove(t)
                tracks.remove(t)
                n += 1
                break
    board.Save(BOARD)
    print("%d dangling tracks removed" % n)
    sys.stdout.flush()
    if n:   # the pours are refilled in a fresh process, for the same reason as in prep
        os.execv(sys.executable, [sys.executable, sys.argv[0], "finish", report])


def finish(_, board=None):
    board = board or pcbnew.LoadBoard(BOARD)
    fill(board)
    added = stitch(board)
    fill(board)
    islands = stitch_islands(board)
    fill(board)
    board.Save(BOARD)
    print("%d stitching vias + %d into pour islands, pours refilled" % (added, islands))


if __name__ == "__main__":
    {"prep": prep, "import": do_import, "prune": prune, "finish": finish}[sys.argv[1]](sys.argv[2])
