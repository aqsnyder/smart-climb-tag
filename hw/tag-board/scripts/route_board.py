"""Ground pours and the Freerouting round trip for the tag board.

    kipy hw/tag-board/scripts/route_board.py prep /tmp/tag-board.dsn     # GND pours + GND fan-out vias, export DSN
    xvfb-run -a java -jar freerouting-1.9.0.jar -de /tmp/tag-board.dsn -do /tmp/tag-board.ses -mp 100 -mt 1
    kipy hw/tag-board/scripts/route_board.py import /tmp/tag-board.ses   # import the routes, stitch, refill the pours

prep also narrows Power to 0.2 and GND to 0.25 mm in the DSN only (U1 and J1 pads are 0.3 mm wide on a 0.5-0.55 mm
pitch, so a 0.4 mm track can't leave them; the cell's own 10-30 ohm swamps a 0.2 mm track's few tens of milliohms),
drops rule areas that only keep parts out (KiCad exports them as full keepouts), gives signals 0.5/0.2 vias and
moves the outline and cut-outs in by 0.06 mm for the 0.25 mm edge clearance.
The project's net classes are not changed. Freerouting 1.9.0 is the version that honours -mp headless (run it under
xvfb-run); 2.1.0 ignored the pass limit and never wrote the SES.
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


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def prep(dsn):
    board = pcbnew.LoadBoard(BOARD)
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
    fill(board)
    added = stitch(board)
    fill(board)
    islands = stitch_islands(board)
    fill(board)
    board.Save(BOARD)
    print("routes imported, %d stitching vias + %d into pour islands, pours refilled" % (added, islands))


if __name__ == "__main__":
    {"prep": prep, "import": do_import}[sys.argv[1]](sys.argv[2])
