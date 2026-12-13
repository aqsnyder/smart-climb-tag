"""Place the tag board's free parts (the ones import_netlist.py staged left of the board).

    kipy hw/tag-board/scripts/place_parts.py

Coordinates are the interface frame (mechanical/ecad/board_interface.json): mm from the tag centre, front view,
y up. Fixed parts (U1, J1, J2, J3, SW1-SW4) are not touched. Height rules that KiCad DRC can't see:
  top:    nothing under the foam pad (|x| < 13, |y| < 15); 0.6 mm max over the rest of the panel (|x| < 15.9,
          |y| < 18.65); 1.6 mm elsewhere; button-cap circles r 5 at the domes.
  bottom: 0.6 mm max over the cell (r < 12.75); 4.0 mm elsewhere; FPC slot y -20.2..-18.8, |x| < 6.5.
So: U1's decoupling, L1 and Y1 sit on top just inside U1; everything else goes on the bottom, outside the cell.
Run with KiCad's Python (pcbnew); see CLAUDE.md for the cloud image.
"""
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(os.path.dirname(HERE), "tag-board.kicad_pcb")
CX, CY = 125.0, 125.0

# ref: (x, y, rotation deg, side)  side T = top, B = bottom (seen from the front: KiCad mirrors it)
PLACE = {
    # MCU, top, inside U1 (U1 pins 20 +BATT, 28 DCC, 30 DECD, 32/33 XL2/XL1 face the centre)
    # C5 (100n) stands 2.9 mm off U1's pad row: pins 16 and 18 between the supply pins need room for two vias
    # there. C4 (4.7u) sits behind C5, out of the lane that pins 22-30 leave through (between +BATT and L1).
    "C4": (16.2, 12.6, 90, "T"), "C5": (17.4, 12.6, 90, "T"),
    "L1": (19.0, 8.0, 90, "T"),
    # Y1 and its (DNP) load caps stay out of U1's corner and the E button cap (r 5 at 25.5, 0)
    "Y1": (20.2, 4.9, 0, "T"), "C6": (18.4, 2.8, 90, "T"), "C7": (19.9, 2.8, 90, "T"),
    # SWD pads, bottom, near U1's SWD pins
    "J5": (12.5, 21.5, 0, "B"),
    # accelerometer, bottom, beside the E dome (domes are top only)
    "U2": (17.5, 3.0, 0, "B"), "C20": (15.6, 4.6, 90, "B"), "C21": (19.4, 4.6, 90, "B"),
    "R3": (15.6, 1.2, 90, "B"), "R4": (19.4, 1.2, 90, "B"),
    # cell: J2 (+) at 135 deg -> JP1 -> +BATT; bulk caps and test points beside it
    "JP1": (-15.6, 10.4, 90, "B"), "TP6": (-15.6, 13.6, 0, "B"), "TP1": (-15.6, 7.0, 0, "B"),
    "C1": (-19.0, 12.0, 90, "B"), "C2": (-19.0, 8.2, 90, "B"), "TP2": (-19.0, 4.6, 0, "B"),
    # e-paper supply switch, bottom, between the cell contacts and J1's +EPD pins
    "Q1": (-13.6, -9.0, 0, "B"), "R1": (-16.4, -9.0, 90, "B"), "C3": (-8.8, -10.6, 90, "B"),
    "TP3": (-16.4, -11.6, 0, "B"),
    # panel rail caps, bottom, right of J1: panel pins 18-24 (VDD .. VCOM) sit on J1 pins 7-1, its right end, since the
    # tail folds back (J1 pin j = panel pin 25 - j). C12 (VSH2, panel pin 5 = J1 pin 20) goes left of J1.
    "C10": (9.6, -13.4, 0, "B"), "C11": (10.6, -15.0, 0, "B"),       # C11 clear of J1's pin-1 mark
    "C13": (9.6, -18.2, 0, "B"), "C16": (12.6, -16.6, 0, "B"),
    "C12": (-9.6, -15.0, 0, "B"),
    # booster, bottom, right of J1 (GDR and RESE come from J1's left end, panel pins 2 and 3). One tight cluster around Q2, laid out for
    # loop inductance (kicad-loop-inductance, tag-board.loops.toml): the reservoir caps C14 (VGH), C15 (VGL) and the
    # input cap C17 sit AT the booster, not at the connector (12/11: 30 mm away they made 52 nH and 39 nH loops).
    #   boost ring:  Q2 drain -> D1 -> C14 -> GND -> R2 -> Q2 source, on Q2's connector side
    #   pump:        Q2 drain -> C18 -> D2 (to GND) and D3 (to VGL) antiparallel, C15 across their far ends
    #   L2 above the switch node with C17 at its supply end; R5 under the gate
    "Q2": (17.3, -13.2, 90, "B"),
    "D1": (15.15, -10.6, 0, "B"), "C14": (13.5, -13.25, 270, "B"), "R2": (15.21, -13.25, 270, "B"),
    "C18": (19.2, -10.6, 0, "B"), "D2": (20.15, -13.95, 90, "B"), "D3": (22.45, -13.95, 270, "B"),
    "C15": (21.3, -17.05, 180, "B"),
    "L2": (17.3, -7.9, 270, "B"), "C17": (15.5, -7.0, 180, "B"), "R5": (17.5, -15.2, 180, "B"),
    "TP4": (11.3, -12.0, 0, "B"), "TP5": (25.0, -14.0, 0, "B"),
}


FAB_REFS = ("C", "R", "L", "D", "Q", "Y", "JP")
FAB_ALSO = ("U1", "U2", "J1")        # designators that sit on their own pads or the module outline
REF_AT = {"TP6": (-15.6, 15.3), "TP4": (11.3, -10.55)}
# stock footprints whose stock 3D model KiCad 10 doesn't ship: point them at our envelope (hw/lib/custom/make_parts.py)
MODEL_AT = {"Y1": "${KIPRJMOD}/../lib/3d_models/Crystal_SMD_2012-2Pin_2.0x1.2mm.step"}      # silk designators moved clear of a neighbour (front-view mm)


def mm(v):
    return pcbnew.FromMM(v)


def main():
    board = pcbnew.LoadBoard(BOARD)
    for ref, (x, y, rot, side) in PLACE.items():
        f = board.FindFootprintByReference(ref)
        if f is None:
            raise SystemExit("no %s on the board" % ref)
        if f.IsLocked():
            raise SystemExit("%s is locked: placed by the interface, not here" % ref)
        pos = pcbnew.VECTOR2I(mm(CX + x), mm(CY - y))
        f.SetPosition(pos)
        if (side == "B") != f.IsFlipped():
            f.Flip(pos, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot)
    # the board is too dense for silk designators on the passives: those move to the Fab layers (the assembly
    # drawings come from Fab); connectors, test points, modules and switches keep theirs on silk
    for f in board.GetFootprints():
        ref = f.Reference()
        if f.GetReference() in MODEL_AT:
            if [m.m_Filename for m in f.Models()] != [MODEL_AT[f.GetReference()]]:
                f.Models().clear()
                m = pcbnew.FP_3DMODEL()
                m.m_Filename = MODEL_AT[f.GetReference()]
                f.Add3DModel(m)
        if f.IsDNP():   # no solder paste where nothing is placed (kicad-fab-export checks this)
            for pad in f.Pads():
                pad.SetLayerSet(pad.GetLayerSet().RemoveLayer(pcbnew.F_Paste).RemoveLayer(pcbnew.B_Paste))
        if f.GetReference() in REF_AT:
            x, y = REF_AT[f.GetReference()]
            ref.SetPosition(pcbnew.VECTOR2I(mm(CX + x), mm(CY - y)))
        if f.GetReference().rstrip("0123456789") in FAB_REFS or f.GetReference() in FAB_ALSO:
            for t in f.GraphicalItems():   # e.g. U2's pin-1 star
                if t.GetClass() == "PCB_TEXT" and t.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                    t.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
            ref.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
            ref.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
            ref.SetTextThickness(mm(0.08))
            ref.SetPosition(f.GetPosition())
    board.Save(BOARD)
    print("placed %d parts; now run check_heights.py and DRC" % len(PLACE))


if __name__ == "__main__":
    main()
