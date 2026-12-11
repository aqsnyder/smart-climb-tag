"""Load the schematic's parts and nets into tag-board.kicad_pcb (what "Update PCB from Schematic" does in the GUI).

    kicad-cli sch export netlist --format kicadsexpr -o /tmp/tag.net hw/tag-board/tag-board.kicad_sch
    kipy hw/tag-board/scripts/import_netlist.py /tmp/tag.net [--refresh SW1,SW2]   # --refresh: reload from the library
    kipy mechanical/ecad/apply_to_kicad.py hw/tag-board/tag-board.kicad_pcb --place

New footprints get their schematic path, so the GUI's Update PCB from Schematic keeps them linked afterwards.
Footprints already on the board keep their position; their nets, value, fields and DNP/BOM flags are refreshed, and a
footprint the schematic changed is swapped for the new one in the same place. Parts that the interface doesn't fix
(and U1, placed here) go in a staging area left of the board, one row per schematic sheet.

Run with KiCad's Python (pcbnew); in a cloud session that is the kicad/kicad:10.0-full image (see CLAUDE.md).
"""
import math
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(os.path.dirname(HERE), "tag-board.kicad_pcb")
LIB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "lib", "lib_fp")
STOCK = os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
CX, CY = 125.0, 125.0

# U1: Raytac AN54LV-15 on the top side at the board edge between the E button (0 deg) and the screw at 45 deg, antenna
# end pointing out (r 31.5, under the 1.95 mm limit of the front shell's 45 deg wall there). Front-view mm/deg.
U1_ANG, U1_R = 25.0, 27.3


def sexpr(text):
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return stack[0][0]


def kids(node, name):
    return [n for n in node[1:] if isinstance(n, list) and n and n[0] == name]


def val(node, name, default=None):
    k = kids(node, name)
    return k[0][1] if k and len(k[0]) > 1 else default


def mm(v):
    return pcbnew.FromMM(v)


def load_fp(libref):
    lib, name = libref.split(":", 1)
    path = os.path.join(LIB, lib + ".pretty") if lib.startswith("sct_") else os.path.join(STOCK, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        sys.exit("footprint not found: %s (%s)" % (libref, path))
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


SKIP_FIELDS = {"Reference", "Value", "Footprint", "Sheetname", "Sheetfile"}


def sync_fields(f, c):
    """Copy the symbol's user fields (MPN, Manufacturer, Notes, Datasheet, Description) and its DNP and BOM flags,
    as Update PCB from Schematic does, so DRC's schematic parity check stays clean."""
    flds = kids(c, "fields")
    for fl in kids(flds[0], "field") if flds else []:
        name = val(fl, "name")
        text = fl[2] if len(fl) > 2 and isinstance(fl[2], str) else ""
        if name in SKIP_FIELDS:
            continue
        if name in ("Datasheet", "Description") or text or f.HasField(name):
            f.SetField(name, text)
            # SetField makes a new field visible on silk: keep every user field hidden on the side's Fab layer
            fld = f.GetField(name)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
            fld.SetMirrored(f.IsFlipped())
    names = {val(p, "name") for p in kids(c, "property")}
    f.SetDNP("dnp" in names)
    f.SetExcludedFromBOM("exclude_from_bom" in names)


def main():
    net = sexpr(open(sys.argv[1], encoding="utf-8").read())
    refresh = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[2] == "--refresh" else set()
    board = pcbnew.LoadBoard(BOARD)
    comps = kids(kids(net, "components")[0], "comp")
    sheets = {}
    for c in comps:
        sp = kids(c, "sheetpath")[0]
        sheets.setdefault(val(sp, "names"), []).append(c)
    existing = {f.GetReference(): f for f in list(board.GetFootprints())}
    added, swapped = [], []
    for row, (sheet, cs) in enumerate(sorted(sheets.items())):
        col = 0
        for c in sorted(cs, key=lambda c: (re.sub(r"\d", "", val(c, "ref")), int(re.sub(r"\D", "", val(c, "ref")) or 0))):
            ref, fpref = val(c, "ref"), val(c, "footprint")
            if not fpref:
                print("skip %s: no footprint" % ref)
                continue
            f = existing.get(ref)
            if f is not None and (str(f.GetFPID().GetUniStringLibId()) != fpref or ref in refresh):
                # the schematic changed this part's footprint (or --refresh): swap it in where the old one was
                g = load_fp(fpref)
                g.SetReference(ref)
                g.SetPath(f.GetPath())
                for name in ("MPN", "Manufacturer"):
                    if f.HasField(name):
                        g.SetField(name, f.GetFieldText(name))
                g.SetDNP(f.IsDNP())
                g.SetExcludedFromBOM(f.IsExcludedFromBOM())
                g.SetPosition(f.GetPosition())
                g.SetOrientation(f.GetOrientation())
                if f.IsFlipped():
                    g.Flip(g.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
                g.SetLocked(f.IsLocked())
                board.Remove(f)
                board.Add(g)
                f = g
                swapped.append(ref)
            if f is not None:
                f.SetValue(val(c, "value"))
                sync_fields(f, c)
            if f is None:
                f = load_fp(fpref)
                f.SetReference(ref)
                f.SetValue(val(c, "value"))
                path = val(kids(c, "sheetpath")[0], "tstamps") + val(c, "tstamps")
                f.SetPath(pcbnew.KIID_PATH(path))
                sync_fields(f, c)
                board.Add(f)
                # staging area: rows by sheet, left of the board
                f.SetPosition(pcbnew.VECTOR2I(mm(20 + col * 7), mm(77 + row * 14)))  # under the first run's row
                added.append(ref)
                col += 1
    # nets
    nets = kids(kids(net, "nets")[0], "net")
    pads = {}
    for f in list(board.GetFootprints()):
        for p in list(f.Pads()):
            pads.setdefault((f.GetReference(), p.GetNumber()), []).append(p)
    for n in nets:
        name = val(n, "name")
        ni = board.FindNet(name)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            ni = board.FindNet(name)
        for node in kids(n, "node"):
            for p in pads.get((val(node, "ref"), val(node, "pin")), []):
                p.SetNet(ni)
    # U1 at the edge, antenna out (footprint antenna end is +y in KiCad = up on screen at orientation 0)
    u = board.FindFootprintByReference("U1")
    if u and not u.IsLocked():
        a = math.radians(U1_ANG)
        u.SetPosition(pcbnew.VECTOR2I(mm(CX + U1_R * math.cos(a)), mm(CY - U1_R * math.sin(a))))
        u.SetOrientationDegrees(U1_ANG - 90)
    board.Save(BOARD)
    print("added %d footprints: %s" % (len(added), " ".join(added)))
    print("swapped %d footprints: %s" % (len(swapped), " ".join(swapped)))


if __name__ == "__main__":
    main()
