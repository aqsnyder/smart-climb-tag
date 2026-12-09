"""LEGACY: superseded by the Onshape model (see mechanical/README.md). Kept for reference.

Printable prototype parts for the Smart Climb Tag (magnet snap mount, D-13).

    pip install cadquery
    python3 mechanical/tag_parts.py          # writes mechanical/stl/*.stl and mechanical/step/*.step

All sizes are in mm and are first guesses (docs/mechanical.md). Measure your
magnets, screws and e-paper module and change the parameters below before
printing a batch.

Prototype changes from the concept renders (on purpose, for off-the-shelf parts):
- Retention uses 4 x Ø10 x 3 mm N52 disc magnets in the tag at 90° spacing, and
  4 matching pockets in the base for either 4 more magnets (strongest, mind the
  polarity) or 4 steel discs. A ring magnet that clears a CR2450 is hard to buy.
  Four magnets at 90° still work at any of the 4 rotations.
- The battery door is a press fit with a coin slot instead of a twist lock.
- The two tag shells join with 3 x M2 self-tapping screws from the back.
- No anti-rotation spurs (they need supports); the base still has one screw.
"""
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).parent

# ------------------------------------------------------------------ parameters
TAG_D = 70.0          # tag outer diameter
BACK_H = 6.5          # back shell height
FRONT_H = 6.5         # front shell height (incl. bezel step)
WALL = 1.6            # side wall
BACK_FLOOR = 4.0      # back floor (holds the magnets)
TOP = 2.0             # front shell top thickness (1.0 full-width + 1.0 bezel step)
STEP = 1.0            # height of the reduced-diameter step the bezel ring sits on

MAG_D, MAG_T, MAG_R = 10.0, 3.0, 19.0   # disc magnet dia, thickness, pitch radius
FIT = 0.2                               # clearance for press-fit pockets (tune for your printer)

CELL_D = 24.5         # CR2450
DOOR_D, DOOR_T = 27.0, 1.2

WIN = 30.5            # e-paper window (square)
LENS = 33.0           # lens pocket (square, from inside)
LENS_T = 0.8          # 0.8 mm clear PC / acrylic sheet
BTN_R = 19.5          # button hole position (x = y = ±BTN_R)
BTN_D = 8.0           # button hole diameter
BEZEL_ID = 64.8       # bezel ring inner diameter (front shell step = BEZEL_ID - 0.2)
BEZEL_H = STEP + 0.4  # sits 0.4 mm proud of the face

SCREW_R = 30.2        # shell screw pitch radius, 3 screws
SCREW_ANG = (90, 210, 330)

BASE_D = 76.0
BASE_FLOOR = 4.0
LIP_H, LIP_W = 2.0, 2.5
DETENT_R, DETENT_RAD = 26.0, 1.2
SCREW_HOLE, CSK_D = 5.2, 10.5           # #10 / 5 mm wood screw, 90° countersink


def polar(r, angles_deg):
    import math
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in angles_deg]


MAG_PTS = polar(MAG_R, (0, 90, 180, 270))
DETENT_PTS = polar(DETENT_R, (45, 135, 225, 315))
SCREW_PTS = polar(SCREW_R, SCREW_ANG)
BTN_PTS = [(sx * BTN_R, sy * BTN_R) for sx in (-1, 1) for sy in (-1, 1)]


# ------------------------------------------------------------------ base (stays on the wall)
def base():
    b = cq.Workplane("XY").circle(BASE_D / 2).extrude(BASE_FLOOR + LIP_H)
    # cup: hollow above the floor, leaving the lip
    b = b.cut(cq.Workplane("XY").workplane(offset=BASE_FLOOR)
              .circle(BASE_D / 2 - LIP_W).extrude(LIP_H + 1))
    # thumb notch in the lip
    b = b.cut(cq.Workplane("XY").workplane(offset=BASE_FLOOR)
              .center(0, -BASE_D / 2).circle(7).extrude(LIP_H + 1))
    # countersunk screw hole (cut from the top face of the floor)
    b = b.cut(cq.Workplane("XY").circle(SCREW_HOLE / 2).extrude(BASE_FLOOR + 1))
    csk_h = (CSK_D - SCREW_HOLE) / 2
    b = b.cut(cq.Solid.makeCone(SCREW_HOLE / 2, CSK_D / 2, csk_h,
                                pnt=cq.Vector(0, 0, BASE_FLOOR - csk_h)))
    # magnet / steel disc pockets, open to the top of the floor
    b = b.cut(cq.Workplane("XY").workplane(offset=BASE_FLOOR - MAG_T - 0.1)
              .pushPoints(MAG_PTS).circle((MAG_D + FIT) / 2).extrude(MAG_T + 1))
    # detent bumps
    for x, y in DETENT_PTS:
        b = b.union(cq.Workplane("XY").sphere(DETENT_RAD).translate((x, y, BASE_FLOOR)))
    return b.edges("<Z").chamfer(0.6)


# ------------------------------------------------------------------ tag back shell (faces the base)
def back_shell():
    s = cq.Workplane("XY").circle(TAG_D / 2).extrude(BACK_H)
    s = s.edges("<Z").fillet(1.2)
    s = s.cut(cq.Workplane("XY").workplane(offset=BACK_FLOOR)
              .circle(TAG_D / 2 - WALL).extrude(BACK_H))
    # battery opening + door seat
    s = s.cut(cq.Workplane("XY").circle((CELL_D + 0.6) / 2).extrude(BACK_H))
    s = s.cut(cq.Workplane("XY").circle((DOOR_D + FIT) / 2).extrude(DOOR_T))
    # magnet pockets open to the back face (glue the magnets in)
    s = s.cut(cq.Workplane("XY").pushPoints(MAG_PTS)
              .circle((MAG_D + FIT) / 2).extrude(MAG_T + 0.1))
    # detent dimples
    s = s.cut(cq.Workplane("XY").pushPoints(DETENT_PTS)
              .circle(DETENT_RAD + 0.25).extrude(DETENT_RAD))
    # shell screws: clearance + counterbore from the back
    s = s.cut(cq.Workplane("XY").pushPoints(SCREW_PTS).circle(1.2).extrude(BACK_H))
    s = s.cut(cq.Workplane("XY").pushPoints(SCREW_PTS).circle(2.2).extrude(2.0))
    return s


def battery_door():
    d = cq.Workplane("XY").circle(DOOR_D / 2).extrude(DOOR_T)
    d = d.union(cq.Workplane("XY").workplane(offset=DOOR_T)
                .circle((CELL_D + 0.2) / 2).circle((CELL_D - 1.6) / 2).extrude(0.8))
    d = d.cut(cq.Workplane("XY").rect(12, 1.4).extrude(0.6))   # coin slot
    return d.edges("<Z").chamfer(0.3)


# ------------------------------------------------------------------ tag front shell (window, buttons)
def front_shell():
    body_h = FRONT_H - 0.4                   # top of the step; the bezel adds 0.4 mm above it
    s = cq.Workplane("XY").circle(TAG_D / 2).extrude(body_h - STEP)
    s = s.union(cq.Workplane("XY").workplane(offset=body_h - STEP)
                .circle((BEZEL_ID - 0.2) / 2).extrude(STEP))
    # hollow under the top
    s = s.cut(cq.Workplane("XY").circle(TAG_D / 2 - WALL).extrude(body_h - TOP))
    # window, lens pocket (from inside), button holes
    s = s.cut(cq.Workplane("XY").rect(WIN, WIN).extrude(body_h + 1))
    s = s.cut(cq.Workplane("XY").workplane(offset=body_h - TOP - 0.01)
              .rect(LENS, LENS).extrude(LENS_T + 0.01))
    s = s.cut(cq.Workplane("XY").pushPoints(BTN_PTS).circle(BTN_D / 2).extrude(body_h + 1))
    # screw bosses reaching down into the back shell cavity to its floor
    reach = BACK_H - BACK_FLOOR
    boss_len = body_h - TOP + reach
    for x, y in SCREW_PTS:
        boss = (cq.Workplane("XY").workplane(offset=-reach).center(x, y)
                .circle(2.5).extrude(boss_len))
        boss = boss.cut(cq.Workplane("XY").workplane(offset=-reach - 1).center(x, y)
                        .circle(0.85).extrude(boss_len))
        s = s.union(boss)
    return s


def bezel_ring():
    r = (cq.Workplane("XY").circle(TAG_D / 2).circle(BEZEL_ID / 2).extrude(BEZEL_H))
    return r.faces(">Z").edges().chamfer(0.5)


def button_cap():
    """Print in TPU (95A). Dome pokes through the front shell, flange stays inside."""
    flange = cq.Workplane("XY").circle(5.4).extrude(0.8)
    stem = cq.Workplane("XY").workplane(offset=0.8).circle((BTN_D - 0.4) / 2).extrude(TOP + 0.4)
    dome = cq.Workplane("XY").sphere((BTN_D - 0.4) / 2).translate((0, 0, 0.8 + TOP + 0.4))
    dome = dome.intersect(cq.Workplane("XY").workplane(offset=0.8 + TOP + 0.4)
                          .circle(BTN_D).extrude(1.8))
    plunger = cq.Workplane("XY").workplane(offset=-1.5).circle(1.5).extrude(1.5)
    return flange.union(stem).union(dome).union(plunger)


def start_chip(label="S"):
    c = cq.Workplane("XY").circle(14).extrude(3.0).edges(">Z").chamfer(0.6)
    c = c.cut(cq.Workplane("XY").center(0, 7).circle(2.2).extrude(4))
    c = c.cut(cq.Solid.makeCone(2.2, 4.4, 2.2, pnt=cq.Vector(0, 7, 0.8)))
    size = 11 if len(label) == 1 else 6.5
    txt = (cq.Workplane("XY").workplane(offset=3.0).center(0, -3.5)
           .text(label, size, 0.6, kind="bold", halign="center", valign="center"))
    return c.union(txt)


PARTS = {
    "base": base,
    "tag_back_shell": back_shell,
    "tag_front_shell": front_shell,
    "battery_door": battery_door,
    "bezel_ring": bezel_ring,
    "button_cap_tpu": button_cap,
    "start_chip_S": lambda: start_chip("S"),
    "start_chip_TOP": lambda: start_chip("TOP"),
}

if __name__ == "__main__":
    (HERE / "stl").mkdir(exist_ok=True)
    (HERE / "step").mkdir(exist_ok=True)
    for name, fn in PARTS.items():
        part = fn()
        cq.exporters.export(part, str(HERE / "stl" / f"{name}.stl"), tolerance=0.02, angularTolerance=0.15)
        cq.exporters.export(part, str(HERE / "step" / f"{name}.step"))
        bb = part.val().BoundingBox()
        n = len(part.solids().vals())
        ok = part.val().isValid() and n == 1
        print(f"{name:18s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.1f} mm  solids={n} valid={ok}")
        assert ok, f"{name}: not a single valid solid"

