FeatureScript 3132;
import(path : "onshape/std/common.fs", version : "3132.0");

// Smart Climb Tag: parametric prototype parts (mirrors mechanical/tag_parts.py).
// One feature builds every printable part, either laid out for printing or assembled.
// Detent bumps and the button domes are cones here (spheres failed in this context);
// start chips have no raised letter yet.
// All defaults are first guesses from docs/mechanical.md.

export enum SctLayout
{
    annotation { "Name" : "Print layout" }
    PRINT,
    annotation { "Name" : "Assembled" }
    ASSEMBLED
}

const TAG_D_BOUNDS = { (millimeter) : [40, 70, 150] } as LengthBoundSpec;
const BASE_D_BOUNDS = { (millimeter) : [40, 76, 160] } as LengthBoundSpec;
// V31 (Aaron 12/15): defaults are the K&J D62-N52 as bought, 3/8 x 1/8 in = 9.525 x 3.175 (base: 2 stacked 3/8 x 1/16 in
// steel discs, same size). Before V31 the model used 10 x 3, so the pockets were Ø10.2 and the real magnets sat loose.
const MAG_D_BOUNDS = { (millimeter) : [2, 9.525, 30] } as LengthBoundSpec;
const MAG_T_BOUNDS = { (millimeter) : [0.5, 3.175, 10] } as LengthBoundSpec;
const MAG_R_BOUNDS = { (millimeter) : [5, 20.5, 60] } as LengthBoundSpec;
// magnet pocket diametral clearance. Only the magnet/disc pockets use it. 0.1 on Ø9.525 is a snug press on an FDM print
// (printed holes come out about 0.1 mm small); still glue the magnets. Was 0.2 on a Ø10 magnet before V31.
const FIT_BOUNDS = { (millimeter) : [0, 0.1, 2] } as LengthBoundSpec;
// V32 (Aaron 12/17, v14 print): the base pockets at 0.1 were a perfect press, the back-shell pockets needed a hair more.
// So the back shell has its own clearance: 0.2 on diameter (Ø9.725).
const FIT_TAG_BOUNDS = { (millimeter) : [0, 0.2, 2] } as LengthBoundSpec;

// fixed dimensions (mm)
const BACK_H = 6.5;
const FRONT_H = 6.5;
const WALL = 1.6;
const BACK_FLOOR = 4.0;
const TOP = 2.0;
const CELL_D = 24.5;
// V20 battery contacts (Keystone catalog p.38, CR2450 pair): 112 negative spring centred on the PCB bottom, 122 positive
// finger whose pad centre is 13.88 mm out (11.4 mm between the inner pad edges); it stands 5.4 mm below the board and
// springs onto the can wall, so the back shell has a pocket for it. 135 deg is clear of the lug grooves and entry notches.
const BATT_POS_ANG = 135;
const BATT_POS_R = 13.88;
const DOOR_R = 13.0;         // battery door (V14): quarter-turn bayonet, outer face flush with the tag back
// V26 (Aaron 12/11): the cell sits on a PORON pad on the door (same 1/32 in sheet as the panel pad), not on bare plastic.
// The pad takes up the print stack-up (+-0.2 mm) so the Keystone 112 never loses the cell, and soaks up knocks. The cell
// stays where V20 put it (0.6 mm under the PCB, 0.4 mm on the 112); the door gets thinner by the pad's drawn height.
// Pad and 112 are in series, so they share one force: the 0.39 mm of extra squeeze goes mostly into whichever is softer
// (guess: the 112, so it ends up near 0.7 of its 1.0 travel and the pad only bottoms it out under a knock). Bench test.
// Stick the pad to the door with a scrap of the 3M 468MP left from the lens frame so it stays put when the cell comes out.
const CELL_PAD_T = 0.79;     // PORON microcellular urethane, 1/32 in, free
const CELL_PAD_C = 0.4;      // as drawn in the assembly (nominal; the real split with the 112 is a guess, see above)
const CELL_PAD_R = 11.5;     // pad Ø23: inside the door's lugs and the cell bore, cut from the sheet with scissors or a punch
const DOOR_T = 2.0;          // door thickness (V20 2.4, less CELL_PAD_C; V17 was 2.0 too); the pad sits on its inner face
const DOOR_CLR = 0.15;       // radial clearance door-to-bore
const LUG_R = 14.05;         // lug outer radius (groove 14.2: 1.2 mm of wall left to the magnet pockets)
const LUG_W = 30;            // lug width, degrees (2 lugs at 180)
const LUG_T = 0.75;          // lug height, flush with the door's inner face (so the inner face can print flat on the bed)
const LUG_LOCK = [90, 270];  // lug centres when locked; they go in at 0 / 180 and turn 90 deg
const DOOR_LIP = DOOR_T - LUG_T - 0.05;   // shell between the back face and the lug groove (retains the door): 1.2 since V26
                             // (= MIN_FEAT, which is why the door can't get thinner); the pad + spring push the lugs onto it
const DOOR_PLAY = 0.3;       // axial play of the lug in its groove (V17: 0.15 needed scraping on the print, Aaron 12/10)
// colour bezel (V16, Aaron 12/10): twist-lock. A stiff ring (BZ_T thick) sits OUTSIDE the front shell's top edge; 3 lugs on
// its inside drop down 3 entry slots in the shell wall and turn BZ_TWIST into L-grooves, past a detent bump, to a stop.
const BZ_T = 2.0;            // ring wall outside the shell
const BZ_CLR = 0.1;          // ring bore to shell
const BZ_LOCK = [30, 150, 270];   // lug centres when locked (entry slots at BZ_LOCK + BZ_TWIST)
const BZ_TWIST = 30;
const BZ_LUG_W = 25;         // lug width, degrees
const BZ_LUG_D = 1.0;        // lug depth into the shell wall (groove root 0.15 deeper)
const BZ_LUG_H = 1.2;        // lug height at the root, plus a 45 deg underside
const BZ_GTOP = 5.1;         // groove top (retention face), front-shell local z
const BZ_TOPCH = 0.6;        // 45 deg chamfer on the shell's top outer edge; the ring's top flange sits over it
const BZ_PROUD = 0.6;        // ring top above the shell face
const ZC = 2.55;             // front shell: inner wall turns 45 deg inward above here (PCB top is 2.5)
const WIN = 30.5;
const LENS = 34.0;           // lens pocket; lens is 0.2 smaller, 1.65 mm glue land each side of the 30.5 window
const LENS_T = 0.8;
const LENS_R = 1.6;          // pocket corner radius (lens corners 1.5)
const GLUE_T = 0.15;         // double-sided adhesive frame between lens and shell (3M 468MP is 0.13 mm)
const BTN_RECESS = 0.3;      // button top sits this far below the shell top face
const BTN_R = 25.5;         // buttons at N/E/S/W, clear of the e-paper module corners
const BTN_ANG = [0, 90, 180, 270];
const SCREW_ANG = [45, 165, 285];   // 3 shell screws (Aaron 12/09): 15 deg off the nearest button
const SCREW_R = 28.5;       // PCB is sandwiched at each screw: front boss above, back post below; only an M2 clearance hole in the board
// M2 x 10 shell screw as bought (V29). SCREW_SEAT: head bearing face above the tag back face; with M2_L the tip
// stops 0.5 mm short of the front-shell pilot bottom (was 0.2 mm with the 1.8 seat), so the screw can't bottom out
const SCREW_SEAT = 1.5;
const M2_HEAD_D = 3.5;
const M2_HEAD_H = 1.3;
const M2_L = 10.0;
const M2_CORE = 1.15;
const M2_LEAD = 0.9;
const BOSS_R = 2.5;          // 1.3 mm wall around the Ø2.4 screw hole (1.2 mm print minimum, 12/10)
const CLAMP_ANG = [105, 225, 345]; // PCB clamp pads (front) and posts (back), between the screws
const CLAMP_R = 30.0;
const PIN_R = 27.0;          // PCB locating pins: round hole at 135 deg, slot at 315 deg
const PIN_ANG = [135, 315];
const PIN_RAD = 1.0;         // Ø2 pins (were Ø1.5, too thin to print reliably, Aaron 12/10)
const PIN_HOLE = 1.1;        // PCB hole / slot radius: 0.1 mm radial clearance on the pin
const MIN_FEAT = 1.2;        // minimum printed feature: 3 perimeters of a 0.4 mm nozzle (Aaron 12/10)
const EPD_W = 31.8;         // e-paper module outline (1.54" class), guess
const EPD_L = 37.3;
const EPD_T = 1.0;
const EPD_CLR = 0.15;        // glass-to-rib clearance
const RIB_W = MIN_FEAT;      // locating rib wall (was 0.8)
const FOAM_T = 0.6;          // foam pad between PCB and panel, as compressed (1.0 mm PORON, 40 %)
const FPC_Y = -19.5;         // FPC slot centre in the PCB, just past the panel's FPC edge (guess: tail exits at -y)
const PCB_T = 1.0;
const PCB_TOP = 2.5;        // PCB top face, front-shell local z
const DOME_H = 0.35;        // 5 mm metal snap dome on the PCB under each button
const PLUNGER_GAP = 0.1;
const MARK_R = 1.4;         // button tip inlay
const MARK_T = 0.6;           // bezel snap bead / groove depth
const BTN_D = 8.0;
// button cap (V34, Aaron 12/18: V21 caps bound in the shell and their flat Ø10 flange printed badly top-down).
// Stem BTN_CLR under the Ø8 hole on diameter, no wiper band. The flange top is a 45 deg cone that seats on the hole's
// inner edge at rest (closes the chalk path like the V21 band did) and prints top-down with no flat overhang.
const BTN_CLR = 0.4;         // stem-to-hole clearance on diameter (printed hole ~0.1 small, TPU ~0.1 over: ~0.2 left)
const BTN_FL_R = 4.6;        // flange (cone base) radius: 0.6 retention lip past the hole; was 5.0, 0.15 off the 165/285 deg screw bosses
const BTN_FL_T = 0.2;        // straight rim under the cone
const BASE_FLOOR = 4.0;
const LIP_H = 2.0;
const LIP_W = 2.5;
const DETENT_R = 22.5;       // moved in from 24 so the 45 deg screw counterbore keeps a 2.3 mm wall
const DETENT_RAD = 2.0;      // detent bump base radius: wide rounded bump, was a Ø2.4 spike (Aaron 12/10)
const DETENT_H = 0.8;        // bump height above the base floor
const LIP_T = 0.8;           // shell alignment lip: height of the back-shell spigot into the front shell
const LIP_CLR = 0.15;        // radial clearance between the lip and the front-shell wall
// shell clocking key (V18, Aaron 12/10: the halves only lined up with the screws by guesswork). One tab inside the
// front-shell rim drops into one notch in the back-shell lip, at +y ("up", same side as the base's up notch).
const KEY_ANG = 90;
const KEY_W = 7;             // tab width, degrees (4.0 mm at the wall); the notch is 0.5 deg wider each side (~0.3 mm)
const KEY_R0 = 32.5;         // tab inner radius; 45 deg underside from LIP_T up to the wall clears the PCB edge (r 33)
const MARK_D = 0.4;          // outside tick across the joint at KEY_ANG, so the halves can be lined up by eye first
const SCREW_HOLE = 5.2;
const CSK_D = 10.5;

function mm(v) { return v * millimeter; }

function ov(a is array) returns Vector { return vector(a[0], a[1], a[2]) * millimeter; }

function p3(x, y, z) { return vector(mm(x), mm(y), mm(z)); }

function cyl(context is Context, o is Vector, id is Id, x is number, y is number, r is number, z0 is number, z1 is number)
{
    fCylinder(context, id, { "bottomCenter" : o + p3(x, y, z0), "topCenter" : o + p3(x, y, z1), "radius" : mm(r) });
}

function cuboid(context is Context, o is Vector, id is Id, x0 is number, y0 is number, z0 is number, x1 is number, y1 is number, z1 is number)
{
    fCuboid(context, id, { "corner1" : o + p3(x0, y0, z0), "corner2" : o + p3(x1, y1, z1) });
}

// annular sector prism: radii r0..r1, angles a0..a1 (deg, CCW from +x), z0..z1
function sector(context is Context, o is Vector, id is Id, r0 is number, r1 is number, a0 is number, a1 is number, z0 is number, z1 is number)
{
    const sk = newSketchOnPlane(context, id + "sk", { "sketchPlane" : plane(o + p3(0, 0, z0), vector(0, 0, 1), vector(1, 0, 0)) });
    const am = (a0 + a1) / 2;
    const pt = function(r, a) { return vector(r * cos(a * degree), r * sin(a * degree)) * millimeter; };
    skArc(sk, "ao", { "start" : pt(r1, a0), "mid" : pt(r1, am), "end" : pt(r1, a1) });
    skLineSegment(sk, "l1", { "start" : pt(r1, a1), "end" : pt(r0, a1) });
    skArc(sk, "ai", { "start" : pt(r0, a1), "mid" : pt(r0, am), "end" : pt(r0, a0) });
    skLineSegment(sk, "l0", { "start" : pt(r0, a0), "end" : pt(r1, a0) });
    skSolve(sk);
    opExtrude(context, id + "ex", { "entities" : qSketchRegion(id + "sk", false), "direction" : vector(0, 0, 1),
                "endBound" : BoundingType.BLIND, "endDepth" : mm(z1 - z0) });
    opDeleteBodies(context, id + "del", { "entities" : qCreatedBy(id + "sk", EntityType.BODY) });
}

// twist-lock bezel geometry (front-shell local z)
function bezelGeom(tagR is number) returns map
{
    const bodyH = FRONT_H - 0.4;
    const root = tagR - BZ_LUG_D - 0.15;                // groove root radius
    const zgb = BZ_GTOP - BZ_LUG_H - 0.2;               // groove root bottom; 45 deg floor below it: r + z = kg
    const kg = root + zgb;
    const lugTop = BZ_GTOP - 0.1;
    const kl = (tagR - BZ_LUG_D) + (lugTop - BZ_LUG_H);    // lug underside: r + z = kl
    const rb = tagR + BZ_CLR;                           // ring bore
    return { "root" : root, "zgb" : zgb, "kg" : kg, "lugTop" : lugTop, "kl" : kl, "rb" : rb,
             "ringZ" : kl - rb, "ringTop" : bodyH + BZ_PROUD, "ko" : tagR - BZ_TOPCH + bodyH };   // ko: top chamfer r + z = ko
}

function polar(r is number, angles is array) returns array
{
    var pts = [];
    for (var a in angles)
        pts = append(pts, [r * cos(a * degree), r * sin(a * degree)]);
    return pts;
}

// subtract every body created under `tools` namespace from the rest of the part
function cutNs(context is Context, pid is Id, ns is string)
{
    const tools = qCreatedBy(pid + ns, EntityType.BODY);
    opBoolean(context, pid + (ns ~ "Bool"), {
                "tools" : tools,
                "targets" : qSubtraction(qCreatedBy(pid, EntityType.BODY), tools),
                "operationType" : BooleanOperationType.SUBTRACTION });
}

function joinAll(context is Context, pid is Id, tag is string)
{
    opBoolean(context, pid + ("join" ~ tag), {
                "tools" : qCreatedBy(pid, EntityType.BODY),
                "operationType" : BooleanOperationType.UNION });
}

function finish(context is Context, pid is Id, name is string, col is Color, mat is Material)
{
    const bodies = qCreatedBy(pid, EntityType.BODY);
    try { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.NAME, "value" : name }); } catch (e) { throw regenError(name ~ " name: " ~ toString(e)); }
    try { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.APPEARANCE, "value" : col }); } catch (e) { throw regenError(name ~ " colour: " ~ toString(e)); }
    setProperty(context, { "entities" : qCreatedBy(pid, EntityType.BODY), "propertyType" : PropertyType.MATERIAL, "value" : mat });
}

// BOM info: shows in Properties and the assembly BOM. Part numbers follow mechanical/ONSHAPE.md (SCT-1xx made here,
// SCT-2xx on the PCB assembly, SCT-3xx bought hardware). The vendor's own part number goes in Title 1.
function info(context is Context, pid is Id, partNo is string, vendor is string, mpn is string, desc is string)
{
    const bodies = qCreatedBy(pid, EntityType.BODY);
    try silent { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.PART_NUMBER, "value" : partNo }); }
    try silent { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.VENDOR, "value" : vendor }); }
    try silent { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.TITLE_1, "value" : mpn }); }
    try silent { setProperty(context, { "entities" : bodies, "propertyType" : PropertyType.DESCRIPTION, "value" : desc }); }
}

// round the edges that pass through the given points (part-local mm); tangent chains follow
function filletAt(context is Context, o is Vector, pid is Id, tag is string, pts is array, r is number)
{
    var q = qNothing();
    for (var p in pts)
        q = qUnion([q, qContainsPoint(qCreatedBy(pid, EntityType.EDGE), o + p3(p[0], p[1], p[2]))]);
    opFillet(context, pid + ("fil" ~ tag), { "entities" : q, "radius" : mm(r), "tangentPropagation" : true });
}

function buildBase(context is Context, o is Vector, pid is Id, baseR is number, magPts is array, magR is number, magT is number)
{
    cyl(context, o, pid + "main", 0, 0, baseR, 0, BASE_FLOOR + LIP_H);
    cyl(context, o, pid + "c1" + "cup", 0, 0, baseR - LIP_W, BASE_FLOOR, BASE_FLOOR + LIP_H + 1);
    // no thumb notch (Aaron 12/09): the tag side wall stands 10 mm proud of the lip, enough to grip
    cyl(context, o, pid + "c1" + "hole", 0, 0, SCREW_HOLE / 2, -1, BASE_FLOOR + 1);
    const cskH = (CSK_D - SCREW_HOLE) / 2;
    fCone(context, pid + "c1" + "csk", { "bottomCenter" : o + p3(0, 0, BASE_FLOOR - cskH), "topCenter" : o + p3(0, 0, BASE_FLOOR + 0.01),
                "bottomRadius" : mm(SCREW_HOLE / 2), "topRadius" : mm(CSK_D / 2 + 0.01) });
    for (var i = 0; i < size(magPts); i += 1)
        cyl(context, o, pid + "c1" + ("mag" ~ i), magPts[i][0], magPts[i][1], magR, BASE_FLOOR - magT - 0.1, BASE_FLOOR + 1);
    cutNs(context, pid, "c1");
    const det = polar(DETENT_R, [45, 135, 225, 315]);
    for (var i = 0; i < 4; i += 1)
        fCone(context, pid + ("det" ~ i), { "bottomCenter" : o + p3(det[i][0], det[i][1], BASE_FLOOR - 0.1), "topCenter" : o + p3(det[i][0], det[i][1], BASE_FLOOR + DETENT_H), "bottomRadius" : mm(DETENT_RAD), "topRadius" : mm(DETENT_RAD - DETENT_H) });
    joinAll(context, pid, "a");
    // round the bump crowns so they click instead of catching
    var dt = [];
    for (var d in det)
        dt = append(dt, [d[0] + DETENT_RAD - DETENT_H, d[1], BASE_FLOOR + DETENT_H]);
    filletAt(context, o, pid, "Det", dt, 0.5);
    // soft lip: less of a ledge to step on (Aaron 12/09); 1.5 + 0.7 fits the 2.5 mm lip
    const zt = BASE_FLOOR + LIP_H;
    filletAt(context, o, pid, "Out", [[baseR, 0, zt]], 1.5);
    filletAt(context, o, pid, "In", [[baseR - LIP_W, 0, zt]], 0.7);
    // up mark (V14): a notch across the lip at +y (tag reference "up"). Rough-align it before tightening the screw;
    // the tag's install mode then shows the live tilt for the final level (docs/tag-ui.md)
    cuboid(context, o, pid + "c9" + "up", -0.6, baseR - LIP_W - 0.5, zt - 0.5, 0.6, baseR + 1, zt + 1);
    cutNs(context, pid, "c9");
}

function buildBack(context is Context, o is Vector, pid is Id, tagR is number, magPts is array, magR is number, magT is number, fit is number)
{
    cyl(context, o, pid + "main", 0, 0, tagR, 0, BACK_H);
    // inner wall face sits under the alignment lip (below), so the back wall is WALL + LIP_CLR + MIN_FEAT thick
    cyl(context, o, pid + "c1" + "hollow", 0, 0, tagR - WALL - LIP_CLR - MIN_FEAT, BACK_FLOOR, BACK_H + 1);
    cyl(context, o, pid + "c1" + "cell", 0, 0, (CELL_D + 0.6) / 2, -1, BACK_H + 1);
    // bayonet door: bore, 2 entry notches through the lip, 2 lug grooves (90 deg of travel + the lug width) behind it
    // V22: the bore runs up to the groove roof (z0 below), not just past the door, so no thin ring is left between the
    // bore top and the 45 deg roof (Aaron 12/10 spotted a 0.15 mm shelf there)
    cyl(context, o, pid + "c1" + "door", 0, 0, DOOR_R + DOOR_CLR, -1, DOOR_LIP + LUG_T + DOOR_PLAY + 0.01);
    for (var a in LUG_LOCK)
    {
        sector(context, o, pid + "c1" + ("notch" ~ a), DOOR_R, LUG_R + DOOR_CLR, a - 90 - LUG_W / 2 - 2, a - 90 + LUG_W / 2 + 2, -1, DOOR_LIP + 0.01);
        sector(context, o, pid + "c1" + ("gv" ~ a), DOOR_R, LUG_R + DOOR_CLR, a - 90 - LUG_W / 2 - 2, a + LUG_W / 2 + 1, DOOR_LIP, DOOR_LIP + LUG_T + DOOR_PLAY);
    }
    // V19 (Aaron 12/10: the flat groove roof strung as a bridge): the roof over the door bore and the lug grooves is
    // a 45 deg cone from the groove's outer edge up to the cell pocket, so it prints as a wall, not a bridge.
    // Nothing bears on it: the cell's spring loads the lugs against the lip below.
    const gr = LUG_R + DOOR_CLR;
    const z0 = DOOR_LIP + LUG_T + DOOR_PLAY;
    const zr = z0 + gr - (CELL_D + 0.6) / 2 + 0.05;
    fCone(context, pid + "c1" + "roof", { "bottomCenter" : o + p3(0, 0, z0 - 0.01), "topCenter" : o + p3(0, 0, zr),
                "bottomRadius" : mm(gr + 0.01), "topRadius" : mm(gr - (zr - z0)) });
    for (var i = 0; i < size(magPts); i += 1)
        cyl(context, o, pid + "c1" + ("mag" ~ i), magPts[i][0], magPts[i][1], magR, -1, magT + 0.1);
    // V20: pocket for the Keystone 122 finger (post at r 13.18, 5.4 mm below the PCB; 0.3 mm clearance each side).
    // Open upward with vertical walls, floor on solid shell outside the door bore, so it prints without support.
    sector(context, o, pid + "c1" + "bpos", (CELL_D + 0.6) / 2 - 0.3, BATT_POS_R + 0.7, BATT_POS_ANG - 9.5, BATT_POS_ANG + 9.5,
           DOOR_T + CELL_PAD_C + 0.05, BACK_H + 1);
    const det = polar(DETENT_R, [45, 135, 225, 315]);
    for (var i = 0; i < 4; i += 1)
        fCone(context, pid + "c1" + ("det" ~ i), { "bottomCenter" : o + p3(det[i][0], det[i][1], -0.5), "topCenter" : o + p3(det[i][0], det[i][1], DETENT_H + 0.2),
                    "bottomRadius" : mm(DETENT_RAD + 0.3 + 0.5), "topRadius" : mm(DETENT_RAD + 0.3 - DETENT_H - 0.2) });   // 45 deg walls print without support
    const scr = polar(SCREW_R, SCREW_ANG);
    for (var i = 0; i < size(SCREW_ANG); i += 1)
    {
        cyl(context, o, pid + "c1" + ("scr" ~ i), scr[i][0], scr[i][1], 1.2, -1, BACK_H + 1);
        cyl(context, o, pid + "c1" + ("cb" ~ i), scr[i][0], scr[i][1], 2.2, -1, SCREW_SEAT);   // head seat (V29: was 1.8)
    }
    cutNs(context, pid, "c1");
    // door detent: a rounded ridge on the groove floor just before the locked position; the lug rides over it
    // (the cell's spring contact pushes the door outward, so it clicks and stays shut)
    for (var a in LUG_LOCK)
    {
        const ad = a - LUG_W / 2 - 4;
        fCylinder(context, pid + ("dd" ~ a), { "bottomCenter" : o + p3((DOOR_R + 0.2) * cos(ad * degree), (DOOR_R + 0.2) * sin(ad * degree), DOOR_LIP),
                    "topCenter" : o + p3(LUG_R * cos(ad * degree), LUG_R * sin(ad * degree), DOOR_LIP), "radius" : mm(0.45) });   // 0.15 mm over the play
    }
    // screw posts: hold the PCB from below at each screw, so the board is clamped boss-to-post by the screw
    for (var i = 0; i < size(SCREW_ANG); i += 1)
        cyl(context, o, pid + ("spost" ~ i), scr[i][0], scr[i][1], BOSS_R, BACK_FLOOR - 0.1, BACK_H + PCB_TOP - PCB_T);
    joinAll(context, pid, "s");
    for (var i = 0; i < size(SCREW_ANG); i += 1)
        cyl(context, o, pid + "c4" + ("sh" ~ i), scr[i][0], scr[i][1], 1.2, 1.7, BACK_H + PCB_TOP + 1);
    cutNs(context, pid, "c4");
    // PCB support posts: the PCB is clamped between these and the front-shell pads, no screws through it
    const cl = polar(CLAMP_R, CLAMP_ANG);
    for (var i = 0; i < size(CLAMP_ANG); i += 1)
        cyl(context, o, pid + ("post" ~ i), cl[i][0], cl[i][1], 1.8, BACK_FLOOR - 0.1, BACK_H + PCB_TOP - PCB_T);
    // alignment lip (Aaron 12/10): the inner MIN_FEAT of the back wall stands LIP_T proud of the rim, just inside the
    // front-shell wall, so the halves self-centre and the screws only clamp. The 1.6 mm front wall is too thin to
    // split into a lip and a groove, so the back wall is thickened inward instead (interior is empty out there).
    const lo = tagR - WALL - LIP_CLR;
    cyl(context, o, pid + "lipO", 0, 0, lo, BACK_H - 0.1, BACK_H + LIP_T);
    cyl(context, o, pid + "lipI" + "c", 0, 0, lo - MIN_FEAT, BACK_H - 0.2, BACK_H + LIP_T + 1);
    opBoolean(context, pid + "lipSub", { "tools" : qCreatedBy(pid + "lipI", EntityType.BODY), "targets" : qCreatedBy(pid + "lipO", EntityType.BODY),
                "operationType" : BooleanOperationType.SUBTRACTION });
    joinAll(context, pid, "p");
    filletAt(context, o, pid, "Back", [[tagR, 0, 0]], 1.0);
    filletAt(context, o, pid, "Lip", [[lo, 0, BACK_H + LIP_T]], 0.4);   // lead-in
    // clocking notch through the lip for the front shell's key tab, plus the outside tick mark
    sector(context, o, pid + "c5" + "key", lo - MIN_FEAT - 0.2, lo + 0.2, KEY_ANG - KEY_W / 2 - 0.5, KEY_ANG + KEY_W / 2 + 0.5, BACK_H, BACK_H + LIP_T + 1);
    cuboid(context, o, pid + "c5" + "tick", -0.6, tagR - MARK_D, BACK_H - 1.5, 0.6, tagR + 1, BACK_H + 1);   // at +y (KEY_ANG 90)
    cutNs(context, pid, "c5");
}

function buildFront(context is Context, o is Vector, pid is Id, tagR is number, bezelId is number)
{
    const bodyH = FRONT_H - 0.4;
    const ceil0 = bodyH - TOP;
    const bg = bezelGeom(tagR);
    cyl(context, o, pid + "main", 0, 0, tagR, 0, bodyH);
    // hollow: straight wall past the PCB, then 45 deg inward to the ceiling, parallel to the outer cone (~1.2 mm wall)
    cyl(context, o, pid + "c1" + "hollow", 0, 0, tagR - WALL, -1, ZC);
    fCone(context, pid + "c1" + "hollowC", { "bottomCenter" : o + p3(0, 0, ZC - 0.01), "topCenter" : o + p3(0, 0, ceil0),
                "bottomRadius" : mm(tagR - WALL + 0.01), "topRadius" : mm(tagR - WALL - (ceil0 - ZC)) });
    cuboid(context, o, pid + "c1" + "win", -WIN / 2, -WIN / 2, -1, WIN / 2, WIN / 2, bodyH + 1);
    cuboid(context, o, pid + "c1" + "lens", -LENS / 2, -LENS / 2, ceil0 - 0.01, LENS / 2, LENS / 2, ceil0 + LENS_T + GLUE_T);
    const btn = polar(BTN_R, BTN_ANG);
    for (var k = 0; k < 4; k += 1)
        cyl(context, o, pid + "c1" + ("btn" ~ k), btn[k][0], btn[k][1], BTN_D / 2, -1, bodyH + 1);
    cutNs(context, pid, "c1");
    // 45 deg chamfer on the top outer edge (prints face down; the ring's flange covers it)
    cyl(context, o, pid + "ch" + "o", 0, 0, tagR + 1, bodyH - BZ_TOPCH - 0.01, bodyH + 1);
    fCone(context, pid + "ch" + "i", { "bottomCenter" : o + p3(0, 0, bodyH - BZ_TOPCH - 0.02), "topCenter" : o + p3(0, 0, bodyH + 0.01),
                "bottomRadius" : mm(tagR + 0.02), "topRadius" : mm(tagR - BZ_TOPCH - 0.01) });
    opBoolean(context, pid + "ch" + "sub", { "tools" : qCreatedBy(pid + "ch" + "i", EntityType.BODY),
                "targets" : qCreatedBy(pid + "ch" + "o", EntityType.BODY), "operationType" : BooleanOperationType.SUBTRACTION });
    cutNs(context, pid, "ch");
    // bezel entry slots (open to the face) and L-grooves: flat top (holds the lug), 45 deg floor (prints face down)
    for (var a in BZ_LOCK)
    {
        const e = a + BZ_TWIST;   // entry is 30 deg CCW of the lock, so it locks turning clockwise seen from the front
        sector(context, o, pid + "bz" + ("s" ~ a), bg.root, tagR + 1, e - BZ_LUG_W / 2 - 1, e + BZ_LUG_W / 2 + 1, bg.kg - tagR - 1.1, bodyH + 1);
        sector(context, o, pid + "bz" + ("g" ~ a), bg.root, tagR + 1, a - BZ_LUG_W / 2 - 1, e + BZ_LUG_W / 2 + 1, bg.kg - tagR - 1.1, BZ_GTOP);
    }
    fCone(context, pid + "bzc", { "bottomCenter" : o + p3(0, 0, bg.kg - tagR - 1.2), "topCenter" : o + p3(0, 0, bg.zgb),
                "bottomRadius" : mm(tagR + 1.2), "topRadius" : mm(bg.root) });
    opBoolean(context, pid + "bzSub", { "tools" : qCreatedBy(pid + "bzc", EntityType.BODY), "targets" : qCreatedBy(pid + "bz", EntityType.BODY),
                "operationType" : BooleanOperationType.SUBTRACTION });
    cutNs(context, pid, "bz");
    // detent bumps on the groove root, just ahead of each locked lug: the stiff ring ovalises 0.3 mm to pass
    for (var a in BZ_LOCK)
    {
        const ad = a + BZ_LUG_W / 2 + 2.5;
        cyl(context, o, pid + ("bzd" ~ a), bg.root * cos(ad * degree), bg.root * sin(ad * degree), 0.45, bg.zgb - 0.3, BZ_GTOP + 0.01);
    }
    joinAll(context, pid, "bzd");
    const scr = polar(SCREW_R, SCREW_ANG);
    for (var i = 0; i < size(SCREW_ANG); i += 1)
        cyl(context, o, pid + ("boss" ~ i), scr[i][0], scr[i][1], BOSS_R, PCB_TOP, ceil0 + 0.1);   // stops on the PCB top
    joinAll(context, pid, "b");
    for (var i = 0; i < size(SCREW_ANG); i += 1)
        cyl(context, o, pid + "c2" + ("pilot" ~ i), scr[i][0], scr[i][1], 0.85, PCB_TOP - 1, ceil0 + 1.4);   // 0.6 mm skin left under the face
    cutNs(context, pid, "c2");
    // e-paper locating ribs: four L corners hanging from the ceiling, EPD_CLR around the glass.
    // The x legs stop at the lens pocket edge (|y| = LENS/2): under the pocket they had nothing above them and
    // printed as a floating overhang (Aaron 12/10). Each still grips 1.65 mm of the glass edge near its corner.
    const ex = EPD_W / 2;
    const ey = EPD_L / 2;
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            const tg = (sx > 0 ? "p" : "m") ~ (sy > 0 ? "p" : "m");
            cuboid(context, o, pid + ("ribA" ~ tg), sx * (ex + EPD_CLR), sy * (LENS / 2), ceil0 - EPD_T, sx * (ex + EPD_CLR + RIB_W), sy * (ey + EPD_CLR + RIB_W), ceil0 + 0.3);
            cuboid(context, o, pid + ("ribB" ~ tg), sx * (ex - 4), sy * (ey + EPD_CLR), ceil0 - EPD_T, sx * (ex + EPD_CLR + RIB_W), sy * (ey + EPD_CLR + RIB_W), ceil0 + 0.3);
        }
    const cl = polar(CLAMP_R, CLAMP_ANG);
    for (var i = 0; i < size(CLAMP_ANG); i += 1)
        cyl(context, o, pid + ("pad" ~ i), cl[i][0], cl[i][1], 1.8, PCB_TOP, ceil0 + 0.3);
    const pn = polar(PIN_R, PIN_ANG);
    for (var i = 0; i < size(PIN_ANG); i += 1)
    {
        cyl(context, o, pid + ("pin" ~ i), pn[i][0], pn[i][1], PIN_RAD, PCB_TOP - PCB_T - 0.4, ceil0 + 0.3);
        cyl(context, o, pid + ("pinCol" ~ i), pn[i][0], pn[i][1], 2.0, PCB_TOP, ceil0 + 0.3);
    }
    joinAll(context, pid, "r");
    // keep the lens pocket clear of the rib tops
    cuboid(context, o, pid + "c3" + "pk", -LENS / 2, -LENS / 2, ceil0, LENS / 2, LENS / 2, ceil0 + LENS_T + GLUE_T);
    cutNs(context, pid, "c3");
    // rounded screen window (vertical corners, then the top edge loop) and button-hole edges
    const w = WIN / 2;
    const k = LENS / 2;
    filletAt(context, o, pid, "Pk", [[k, k, ceil0 + 0.4], [-k, k, ceil0 + 0.4], [k, -k, ceil0 + 0.4], [-k, -k, ceil0 + 0.4]], LENS_R);
    filletAt(context, o, pid, "WinC", [[w, w, bodyH - 0.6], [-w, w, bodyH - 0.6], [w, -w, bodyH - 0.6], [-w, -w, bodyH - 0.6]], 2.0);
    filletAt(context, o, pid, "WinT", [[w, 0, bodyH], [-w, 0, bodyH], [0, w, bodyH], [0, -w, bodyH]], 0.8);
    var bh = [];
    for (var b in polar(BTN_R + BTN_D / 2, BTN_ANG))
        bh = append(bh, [b[0], b[1], bodyH]);
    filletAt(context, o, pid, "Btn", bh, 0.5);   // finger lead-in to the recessed cap (0.5 since V21)
    filletAt(context, o, pid, "LipIn", [[tagR - WALL, 0, 0]], 0.3);   // lead-in for the back-shell alignment lip
    // clocking key tab: fills the lip gap at KEY_ANG for LIP_T, then a 45 deg underside up to the wall (prints face
    // down, so that face would otherwise overhang); r - z = KEY_R0 - LIP_T on the underside
    const kt = tagR - WALL + 0.3;
    sector(context, o, pid + "key", KEY_R0, kt, KEY_ANG - KEY_W / 2, KEY_ANG + KEY_W / 2, 0, LIP_T + kt - KEY_R0);
    fCone(context, pid + "keyc", { "bottomCenter" : o + p3(0, 0, LIP_T - 0.01), "topCenter" : o + p3(0, 0, LIP_T + 2),
                "bottomRadius" : mm(KEY_R0 - 0.01), "topRadius" : mm(KEY_R0 + 2) });
    opBoolean(context, pid + "keySub", { "tools" : qCreatedBy(pid + "keyc", EntityType.BODY), "targets" : qCreatedBy(pid + "key", EntityType.BODY),
                "operationType" : BooleanOperationType.SUBTRACTION });
    joinAll(context, pid, "k");
    cuboid(context, o, pid + "c6" + "tick", -0.6, tagR - MARK_D, -1, 0.6, tagR + 1, 1.5);   // outside tick at +y (KEY_ANG 90)
    cutNs(context, pid, "c6");
}

function buildDoor(context is Context, o is Vector, pid is Id)
{
    // quarter-turn bayonet (Aaron 12/10): flat disc, outer face flush with the tag back, 2 lugs on its inner edge.
    // Insert with the lugs at 0/180 deg, push in, turn 90 deg with a coin until it clicks past the detent.
    // Prints inner face down (lugs on the plate), so nothing overhangs.
    cyl(context, o, pid + "main", 0, 0, DOOR_R, 0, DOOR_T);
    for (var a in LUG_LOCK)
        sector(context, o, pid + ("lug" ~ a), DOOR_R - 0.1, LUG_R, a - LUG_W / 2, a + LUG_W / 2, DOOR_T - LUG_T, DOOR_T);
    joinAll(context, pid, "a");
    // coin / screwdriver slot (V17, Aaron 12/10: 0.6 deep was too shallow): 1.9 wide takes a quarter's edge, 1.2 deep.
    // Leaves a 0.8 mm floor (same as V17's printed door), backed by the pad and the cell. The door can't grow inward.
    cuboid(context, o, pid + "c1" + "slot", -6.5, -0.95, -1, 6.5, 0.95, 1.2);
    cutNs(context, pid, "c1");
    filletAt(context, o, pid, "Edge", [[DOOR_R * cos(45 * degree), DOOR_R * sin(45 * degree), 0]], 0.4);   // soft outer edge
}

function buildLens(context is Context, o is Vector, pid is Id)
{
    const l = LENS - 0.2;
    cuboid(context, o, pid + "main", -l / 2, -l / 2, 0, l / 2, l / 2, LENS_T);
    const k = l / 2;
    filletAt(context, o, pid, "C", [[k, k, LENS_T / 2], [-k, k, LENS_T / 2], [k, -k, LENS_T / 2], [-k, -k, LENS_T / 2]], LENS_R - 0.1);
}

function buildBezel(context is Context, o is Vector, pid is Id, tagR is number)
{
    // V16 twist-lock (Aaron 12/10): stiff ring around the shell's top edge, flange over the top chamfer, 3 lugs at its
    // bottom. Drop it on with the lugs in the slots, turn 30 deg clockwise (seen from the front) past the click.
    // Prints bottom down: lug undersides and the flange underside are 45 deg.
    const bg = bezelGeom(tagR);
    const z0 = bg.ringZ;
    const h = bg.ringTop - z0;
    const bodyH = FRONT_H - 0.4;
    cyl(context, o, pid + "main", 0, 0, bg.rb + BZ_T, 0, h);
    cyl(context, o, pid + "c1" + "bore", 0, 0, bg.rb, -1, bodyH - BZ_TOPCH - z0);
    const kf = bg.ko + 0.1 - z0;                  // flange underside r + z = kf (ring local), parallel to the shell chamfer
    fCone(context, pid + "c1" + "fl", { "bottomCenter" : o + p3(0, 0, kf - bg.rb - 0.01), "topCenter" : o + p3(0, 0, bodyH + 0.1 - z0),
                "bottomRadius" : mm(bg.rb + 0.01), "topRadius" : mm(kf - (bodyH + 0.1 - z0)) });
    cyl(context, o, pid + "c1" + "in", 0, 0, tagR - BZ_TOPCH - 0.6, -1, h + 1);
    cutNs(context, pid, "c1");
    for (var a in BZ_LOCK)
        sector(context, o, pid + ("lug" ~ a), tagR - BZ_LUG_D, bg.rb + 0.05, a - BZ_LUG_W / 2, a + BZ_LUG_W / 2, -0.01, bg.lugTop - z0);
    fCone(context, pid + "c2" + "lugU", { "bottomCenter" : o + p3(0, 0, -1), "topCenter" : o + p3(0, 0, bg.lugTop - z0 + 0.01),
                "bottomRadius" : mm(bg.kl - z0 + 1), "topRadius" : mm(bg.kl - bg.lugTop - 0.01) });
    var lugs = qNothing();
    for (var a in BZ_LOCK)
        lugs = qUnion([lugs, qCreatedBy(pid + ("lug" ~ a), EntityType.BODY)]);
    opBoolean(context, pid + "c2" + "bool", { "tools" : qCreatedBy(pid + "c2" + "lugU", EntityType.BODY),
                "targets" : lugs, "operationType" : BooleanOperationType.SUBTRACTION });
    joinAll(context, pid, "b");
    filletAt(context, o, pid, "Top", [[bg.rb + BZ_T, 0, h]], 1.5);   // rounded crown
    filletAt(context, o, pid, "Bot", [[bg.rb + BZ_T, 0, 0]], 0.4);   // soft lower edge
}

function buildButton(context is Context, o is Vector, pid is Id)
{
    const r = (BTN_D - BTN_CLR) / 2;
    // low profile (Aaron 12/09): flat top BTN_RECESS below the shell face, so a foot can't snag or shear it
    const stemTop = 0.8 + TOP - BTN_RECESS;
    // local z 0.8 is the shell ceiling underside. Rim to BTN_FL_T, then 45 deg up to the stem; the cone passes the
    // hole radius (BTN_D / 2) at z 0.8, so it rests on the hole's inner edge. Half-angle 45 deg > TPU friction angle,
    // so it can't wedge.
    const coneTop = 0.8 + (BTN_D / 2 - r);
    const coneBot = 0.8 - (BTN_FL_R - BTN_D / 2);
    cyl(context, o, pid + "flange", 0, 0, BTN_FL_R, 0, coneBot + 0.01);
    fCone(context, pid + "flangeC", { "bottomCenter" : o + p3(0, 0, coneBot), "topCenter" : o + p3(0, 0, coneTop + 0.01),
                "bottomRadius" : mm(BTN_FL_R), "topRadius" : mm(r - 0.01) });
    cyl(context, o, pid + "stem", 0, 0, r, coneTop, stemTop);
    const ceil0 = FRONT_H - 0.4 - TOP;
    const plungerLen = (ceil0 - 0.8) - (PCB_TOP + DOME_H + PLUNGER_GAP);
    cyl(context, o, pid + "plunger", 0, 0, 1.5, -plungerLen, 0.01);
    joinAll(context, pid, "a");
    filletAt(context, o, pid, "Top", [[r, 0, stemTop]], 0.3);
}

// contrast-colour inlay in the cap tip: a separate part so a multicolour printer can give it its own filament
function buildMark(context is Context, o is Vector, mid is Id, capId is Id)
{
    const tip = 0.8 + TOP - BTN_RECESS;
    cyl(context, o, mid + "dot", 0, 0, MARK_R, tip - MARK_T, tip);
    opBoolean(context, mid + "cut", { "tools" : qCreatedBy(mid + "dot", EntityType.BODY), "targets" : qCreatedBy(capId, EntityType.BODY),
                "operationType" : BooleanOperationType.SUBTRACTION, "keepTools" : true });
}

function buildHardware(context is Context, id is Id, tagR is number, magPts is array, magD is number, magT is number, fit is number)
{
    const zb = BASE_FLOOR;                 // tag back face (abs)
    const zf = BASE_FLOOR + BACK_H;        // front shell mating plane (abs)
    const ceil0 = FRONT_H - 0.4 - TOP;
    const o0 = vector(0, 0, 0) * millimeter;
    for (var i = 0; i < size(magPts); i += 1)
    {
        cyl(context, o0, id + ("magTag" ~ i), magPts[i][0], magPts[i][1], magD / 2, zb, zb + magT);
        cyl(context, o0, id + ("magBase" ~ i), magPts[i][0], magPts[i][1], magD / 2, BASE_FLOOR - magT - 0.1, BASE_FLOOR - 0.1);
    }
    // wood screw #10 x 1-1/4 in: countersunk head flush with the floor, smooth neck, threads, gimlet point
    const cskH = (CSK_D - SCREW_HOLE) / 2;
    const wTip = BASE_FLOOR - 31.75;
    const wNeck = BASE_FLOOR - cskH - 6;
    fCone(context, id + "wood" + "head", { "bottomCenter" : p3(0, 0, BASE_FLOOR - cskH), "topCenter" : p3(0, 0, BASE_FLOOR),
                "bottomRadius" : mm(SCREW_HOLE / 2 - 0.1), "topRadius" : mm(CSK_D / 2 - 0.1) });
    cyl(context, o0, id + "wood" + "neck", 0, 0, 2.4, wNeck, BASE_FLOOR - cskH + 0.01);
    cyl(context, o0, id + "wood" + "core", 0, 0, 1.7, wTip + 3.2, wNeck + 0.01);
    fCone(context, id + "wood" + "tip", { "bottomCenter" : p3(0, 0, wTip), "topCenter" : p3(0, 0, wTip + 3.21),
                "bottomRadius" : mm(0.3), "topRadius" : mm(1.7) });
    var k = 0;
    for (var z = wNeck - 2.1; z > wTip + 1.0; z -= 2.1)
    {
        const rb = z < wTip + 3.2 ? 0.6 + (z - wTip) * 0.35 : 1.7;
        fCone(context, id + "wood" + ("tl" ~ k), { "bottomCenter" : p3(0, 0, z), "topCenter" : p3(0, 0, z + 1.05), "bottomRadius" : mm(rb), "topRadius" : mm(rb + 0.7) });
        fCone(context, id + "wood" + ("tu" ~ k), { "bottomCenter" : p3(0, 0, z + 1.04), "topCenter" : p3(0, 0, z + 2.1), "bottomRadius" : mm(rb + 0.7), "topRadius" : mm(rb) });
        k += 1;
    }
    joinAll(context, id + "wood", "j");
    // Phillips recess
    cuboid(context, o0, id + "wood" + "c1" + "x", -2.6, -0.55, BASE_FLOOR - 2.0, 2.6, 0.55, BASE_FLOOR + 0.1);
    cuboid(context, o0, id + "wood" + "c1" + "y", -0.55, -2.6, BASE_FLOOR - 2.0, 0.55, 2.6, BASE_FLOOR + 0.1);
    cutNs(context, id + "wood", "c1");
    // M2 x 10 shell screws from the back
    const scr = polar(SCREW_R, SCREW_ANG);
    for (var i = 0; i < size(SCREW_ANG); i += 1)
    {
        // V29: as bought (Zoro 1PU89, PT-style M2 x 0.89 thread-forming, ASME B18.6.3): pan head Ø3.5 x 1.3,
        // thread major Ø2.0 (2.00-2.14), core Ø1.15, blunt point with a ~1 pitch tapered lead (guess: not on the listing)
        cyl(context, o0, id + ("m2_" ~ i) + "head", scr[i][0], scr[i][1], M2_HEAD_D / 2, zb + SCREW_SEAT - M2_HEAD_H, zb + SCREW_SEAT);
        cyl(context, o0, id + ("m2_" ~ i) + "shank", scr[i][0], scr[i][1], 1.0, zb + SCREW_SEAT - 0.01, zb + SCREW_SEAT + M2_L - M2_LEAD);
        fCone(context, id + ("m2_" ~ i) + "tip", { "bottomCenter" : o0 + p3(scr[i][0], scr[i][1], zb + SCREW_SEAT + M2_L - M2_LEAD - 0.01),
                    "topCenter" : o0 + p3(scr[i][0], scr[i][1], zb + SCREW_SEAT + M2_L), "bottomRadius" : mm(1.0), "topRadius" : mm(M2_CORE / 2) });
        joinAll(context, id + ("m2_" ~ i), "j");
    }
    // V26: PORON pad on the door (as fitted), CR2450 on the pad
    cyl(context, o0, id + "cpad", 0, 0, CELL_PAD_R, zb + DOOR_T, zb + DOOR_T + CELL_PAD_C);
    cyl(context, o0, id + "cell", 0, 0, CELL_D / 2, zb + DOOR_T + CELL_PAD_C, zb + DOOR_T + CELL_PAD_C + 5.0);
    // Keystone 112 (negative, centre) and 122 (positive, can wall) on the PCB bottom, as fitted: 112 compressed into the
    // 0.6 mm gap, 122 finger deflected onto the can (envelopes; the board's KiCad models are the detailed ones)
    const zpb0 = zf + PCB_TOP - PCB_T;
    cuboid(context, o0, id + "bneg", -4.9, -2.0, zpb0 - 0.55, 4.9, 2.0, zpb0);
    sector(context, o0, id + "bpos" + "post", BATT_POS_R - 0.7, BATT_POS_R - 0.55, BATT_POS_ANG - 7.6, BATT_POS_ANG + 7.6, zpb0 - 5.4, zpb0);
    sector(context, o0, id + "bpos" + "foot", BATT_POS_R - 0.7, BATT_POS_R + 2.8, BATT_POS_ANG - 7.6, BATT_POS_ANG + 7.6, zpb0 - 0.15, zpb0);
    sector(context, o0, id + "bpos" + "arm", CELL_D / 2 + 0.02, BATT_POS_R - 0.7, BATT_POS_ANG - 7.6, BATT_POS_ANG + 7.6, zpb0 - 5.4, zpb0 - 2.9);
    joinAll(context, id + "bpos", "j");
    // PCB (M2 clearance holes, clamped boss-to-post) + 4 snap domes
    cyl(context, o0, id + "pcb" + "main", 0, 0, tagR - WALL - 0.4, zf + PCB_TOP - PCB_T, zf + PCB_TOP);
    for (var i = 0; i < size(SCREW_ANG); i += 1)
        cyl(context, o0, id + "pcb" + "c1" + ("n" ~ i), scr[i][0], scr[i][1], 1.25, zf, zf + PCB_TOP + 1);
    const pn = polar(PIN_R, PIN_ANG);
    cyl(context, o0, id + "pcb" + "c1" + "pinHole", pn[0][0], pn[0][1], PIN_HOLE, zf, zf + PCB_TOP + 1);
    const u = [cos(PIN_ANG[1] * degree), sin(PIN_ANG[1] * degree)];
    for (var t in [-0.5, 0, 0.5])
        cyl(context, o0, id + "pcb" + "c1" + ("pinSlot" ~ (t + 1) * 2), pn[1][0] + t * u[0], pn[1][1] + t * u[1], PIN_HOLE, zf, zf + PCB_TOP + 1);
    cuboid(context, o0, id + "pcb" + "c1" + "slot", -6.5, FPC_Y - 0.7, zf, 6.5, FPC_Y + 0.7, zf + PCB_TOP + 1);
    cutNs(context, id + "pcb", "c1");
    // foam pad: PCB presses the panel up against the lens, so screw torque never loads the glass
    cuboid(context, o0, id + "foam", -13, -15, zf + PCB_TOP, 13, 15, zf + PCB_TOP + FOAM_T);
    // FPC tail (envelope): down the panel edge, through the slot, under the PCB into a ZIF on its back
    const zpb = zf + PCB_TOP - PCB_T;
    cuboid(context, o0, id + "fpc" + "v", -6, FPC_Y - 0.08, zpb - 0.15, 6, FPC_Y + 0.08, zf + PCB_TOP + FOAM_T);
    cuboid(context, o0, id + "fpc" + "h", -6, FPC_Y - 0.08, zpb - 0.15, 6, -16.5, zpb);
    joinAll(context, id + "fpc", "j");
    cuboid(context, o0, id + "zif", -8.5, -18.3, zpb - 1.2, 8.5, -13.8, zpb);
    const btn = polar(BTN_R, BTN_ANG);
    for (var k = 0; k < 4; k += 1)
        cyl(context, o0, id + ("dome" ~ k), btn[k][0], btn[k][1], 2.5, zf + PCB_TOP, zf + PCB_TOP + DOME_H);
    // e-paper module directly under the lens
    cuboid(context, o0, id + "epd", -EPD_W / 2, -EPD_L / 2, zf + ceil0 - EPD_T, EPD_W / 2, EPD_L / 2, zf + ceil0);
}

function buildChip(context is Context, o is Vector, pid is Id, label is string)
{
    cyl(context, o, pid + "main", 0, 0, 14, 0, 3);
    cyl(context, o, pid + "c1" + "hole", 0, 7, 2.2, -1, 4);
    fCone(context, pid + "c1" + "csk", { "bottomCenter" : o + p3(0, 7, 0.8), "topCenter" : o + p3(0, 7, 3.01),
                "bottomRadius" : mm(2.2), "topRadius" : mm(4.41) });
    cutNs(context, pid, "c1");
    // raised letter(s); skipped quietly if text is unavailable
    try silent
    {
        const sk = newSketchOnPlane(context, pid + "sk", { "sketchPlane" : plane(o + p3(0, 0, 3), vector(0, 0, 1), vector(1, 0, 0)) });
        const w = length(label) == 1 ? 8 : 17;
        const h = length(label) == 1 ? 11 : 6.5;
        skText(sk, "t", { "text" : label, "fontName" : "OpenSans-Bold.ttf",
                    "firstCorner" : vector(-w / 2, -3.5 - h / 2) * millimeter, "secondCorner" : vector(w / 2, -3.5 + h / 2) * millimeter });
        skSolve(sk);
        opExtrude(context, pid + "txt", { "entities" : qSketchRegion(pid + "sk", true), "direction" : vector(0, 0, 1),
                    "endBound" : BoundingType.BLIND, "endDepth" : 0.6 * millimeter });
        opDeleteBodies(context, pid + "delsk", { "entities" : qCreatedBy(pid + "sk", EntityType.BODY) });
        joinAll(context, pid, "t");
    }
}

annotation { "Feature Type Name" : "Smart Climb Tag parts",
        "Feature Type Description" : "Builds the printable prototype parts: base, tag shells, battery door, bezel ring, TPU buttons, start chips." }
export const smartClimbTagParts = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Layout" }
        definition.layout is SctLayout;

        annotation { "Name" : "Tag diameter" }
        isLength(definition.tagD, TAG_D_BOUNDS);

        annotation { "Name" : "Base diameter" }
        isLength(definition.baseD, BASE_D_BOUNDS);

        annotation { "Name" : "Magnet diameter" }
        isLength(definition.magD, MAG_D_BOUNDS);

        annotation { "Name" : "Magnet thickness" }
        isLength(definition.magT, MAG_T_BOUNDS);

        annotation { "Name" : "Magnet pitch radius" }
        isLength(definition.magR, MAG_R_BOUNDS);

        annotation { "Name" : "Base pocket clearance (on diameter)" }
        isLength(definition.fit, FIT_BOUNDS);

        annotation { "Name" : "Back-shell pocket clearance (on diameter)" }
        isLength(definition.fitTag, FIT_TAG_BOUNDS);
    }
    {
        const tagD = definition.tagD / millimeter;
        const baseD = definition.baseD / millimeter;
        const fit = definition.fit / millimeter;
        const magR = (definition.magD / millimeter + fit) / 2;                              // base pockets
        const magRTag = (definition.magD / millimeter + definition.fitTag / millimeter) / 2;  // back-shell pockets
        const magT = definition.magT / millimeter;
        if (baseD - 2 * LIP_W < tagD + 0.5)
            throw regenError("Base diameter must be at least tag diameter + 5.5 mm so the tag fits inside the lip.", ["baseD"]);
        const tagR = tagD / 2;
        const bezelId = tagD - 5.2;
        const magPts = polar(definition.magR / millimeter, [0, 90, 180, 270]);

        const g = tagD + 15;
        const bodyH = FRONT_H - 0.4;
        var off = {};
        if (definition.layout == SctLayout.ASSEMBLED)
        {
            const zf = BASE_FLOOR + BACK_H;
            off = { "base" : [0, 0, 0], "back" : [0, 0, BASE_FLOOR], "door" : [0, 0, BASE_FLOOR], "front" : [0, 0, zf],
                    "bezel" : [0, 0, zf + bezelGeom(tagR).ringZ], "lens" : [0, 0, zf + bodyH - TOP], "chipS" : [baseD / 2 + 25, 20, 0], "chipTop" : [baseD / 2 + 25, -20, 0] };
            const btn = polar(BTN_R, BTN_ANG);
            for (var k = 0; k < 4; k += 1)
                off["button" ~ k] = [btn[k][0], btn[k][1], zf + bodyH - TOP - 0.8];
        }
        else
        {
            off = { "base" : [0, 0, 0], "back" : [baseD / 2 + g / 2 + 5, 0, 0], "front" : [baseD / 2 + 1.5 * g + 5, 0, BACK_H - BACK_FLOOR],
                    "bezel" : [baseD / 2 + 2.5 * g + 5, 0, 0], "door" : [0, -g, 0], "lens" : [185, -g, 0], "chipS" : [110, -g, 0], "chipTop" : [145, -g, 0] };
            for (var i = 0; i < 4; i += 1)
                off["button" ~ i] = [30 + i * 15, -g, 3];
        }
        try { buildBase(context, ov(off["base"]), id + "base", baseD / 2, magPts, magR, magT); } catch (e) { throw regenError("base: " ~ toString(e)); }
        try { buildBack(context, ov(off["back"]), id + "back", tagR, magPts, magRTag, magT, fit); } catch (e) { throw regenError("back: " ~ toString(e)); }
        try { buildFront(context, ov(off["front"]), id + "front", tagR, bezelId); } catch (e) { throw regenError("front: " ~ toString(e)); }
        try { buildDoor(context, ov(off["door"]), id + "door"); } catch (e) { throw regenError("door: " ~ toString(e)); }
        try { buildBezel(context, ov(off["bezel"]), id + "bezel", tagR); } catch (e) { throw regenError("bezel: " ~ toString(e)); }
        for (var i = 0; i < 4; i += 1)
        {
            try { buildButton(context, ov(off["button" ~ i]), id + ("button" ~ i)); } catch (e) { throw regenError("button: " ~ toString(e)); }
            try { buildMark(context, ov(off["button" ~ i]), id + ("mark" ~ i), id + ("button" ~ i)); } catch (e) { throw regenError("mark: " ~ toString(e)); }
        }
        try { buildLens(context, ov(off["lens"]), id + "lens"); } catch (e) { throw regenError("lens: " ~ toString(e)); }
        try { buildChip(context, ov(off["chipS"]), id + "chipS", "S"); } catch (e) { throw regenError("chipS: " ~ toString(e)); }
        try { buildChip(context, ov(off["chipTop"]), id + "chipTop", "TOP"); } catch (e) { throw regenError("chipTop: " ~ toString(e)); }

        if (definition.layout == SctLayout.ASSEMBLED)
            try { buildHardware(context, id + "hw", tagR, magPts, definition.magD / millimeter, magT, fit); } catch (e) { throw regenError("hardware: " ~ toString(e)); }

        const petg = material("PETG", 1270 * kilogram / meter ^ 3);
        const pla = material("PLA", 1240 * kilogram / meter ^ 3);
        const tpu = material("TPU 95A", 1210 * kilogram / meter ^ 3);
        const pc = material("Polycarbonate (clear)", 1200 * kilogram / meter ^ 3);
        const shell = color(0.17, 0.18, 0.21);
        const orange = color(0.94, 0.49, 0.12);
        const rubber = color(0.3, 0.31, 0.33);
        finish(context, id + "base", "Base", color(0.23, 0.25, 0.28), petg);
        finish(context, id + "back", "Tag back shell", shell, petg);
        finish(context, id + "front", "Tag front shell", shell, petg);
        finish(context, id + "bezel", "Bezel ring", orange, pla);
        finish(context, id + "door", "Battery door", shell, petg);
        for (var i = 0; i < 4; i += 1)
        {
            finish(context, id + ("button" ~ i), "Button cap (TPU) " ~ (i + 1), rubber, tpu);
            finish(context, id + ("mark" ~ i), "Button mark (TPU, contrast colour) " ~ (i + 1), color(0.95, 0.95, 0.92), tpu);
        }
        finish(context, id + "lens", "Lens (0.8 mm clear PC, cut from sheet)", color(0.75, 0.85, 0.95, 0.35), pc);
        info(context, id + "lens", "SCT-108", "McMaster-Carr", "Clear polycarbonate sheet, 0.030 in (0.76 mm)", "Cut 33.8 x 33.8 mm squares with R1.5 corners; fix with a 0.13 mm 3M 468MP adhesive frame on the 1.65 mm land. https://www.mcmaster.com/products/polycarbonate-sheets/");
        finish(context, id + "chipS", "Start chip S", orange, pla);
        finish(context, id + "chipTop", "Start chip TOP", orange, pla);
        info(context, id + "base", "SCT-101", "Printed in house", "", "Wall base, PETG (production: PC/ABS moulding). Screwed to the wall; holds 4 steel discs");
        info(context, id + "back", "SCT-102", "Printed in house", "", "Tag back shell, PETG. Magnet pockets, battery door bayonet, PCB posts");
        info(context, id + "front", "SCT-103", "Printed in house", "", "Tag front shell, PETG, printed face down. Window, button holes, bezel L-grooves");
        info(context, id + "door", "SCT-104", "Printed in house", "", "Battery door, PETG. Quarter-turn bayonet, coin slot");
        info(context, id + "bezel", "SCT-105", "Printed in house", "", "Grade colour bezel ring, PETG in the circuit colour. Twist-lock, 30 deg clockwise");
        for (var i = 0; i < 4; i += 1)
        {
            info(context, id + ("button" ~ i), "SCT-106", "Printed in house", "", "Button cap, TPU 95A, printed top down");
            info(context, id + ("mark" ~ i), "SCT-107", "Printed in house", "", "Button mark dot, TPU in a contrast colour (2-colour print with SCT-106)");
        }
        info(context, id + "chipS", "SCT-109", "Printed in house", "", "Start chip S (paired start-hold marker), PETG");
        info(context, id + "chipTop", "SCT-110", "Printed in house", "", "Start chip TOP (finish marker), PETG");
        if (definition.layout == SctLayout.ASSEMBLED)
        {
            const ndfeb = material("NdFeB N52", 7500 * kilogram / meter ^ 3);
            const steel = material("Steel, zinc plated", 7850 * kilogram / meter ^ 3);
            const metal = color(0.72, 0.74, 0.77);
            for (var i = 0; i < size(magPts); i += 1)
            {
                finish(context, id + "hw" + ("magTag" ~ i), "HW Magnet 3/8 x 1/8 in N52 (tag) " ~ (i + 1), color(0.8, 0.8, 0.82), ndfeb);
                finish(context, id + "hw" + ("magBase" ~ i), "HW Steel discs 2 x 3/8 x 1/16 in (base) " ~ (i + 1), color(0.55, 0.57, 0.6), steel);
            }
            finish(context, id + "hw" + "wood", "HW Wood screw #10 / 5 mm countersunk", metal, steel);
            for (var i = 0; i < size(SCREW_ANG); i += 1)
            {
                finish(context, id + "hw" + ("m2_" ~ i), "HW M2x10 self-tapping screw " ~ (i + 1), metal, steel);
            }
            finish(context, id + "hw" + "bneg", "HW Battery contact negative (Keystone 112)", color(0.85, 0.72, 0.3), material("Stainless steel, gold flash", 7900 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "bpos", "HW Battery contact positive (Keystone 122)", color(0.85, 0.72, 0.3), material("Stainless steel, gold flash", 7900 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "cpad", "HW Cell pad 23 mm (PORON)", color(0.15, 0.15, 0.17), material("PU foam", 300 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "cell", "HW CR2450 coin cell", color(0.85, 0.86, 0.88), material("Lithium cell", 2900 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "pcb", "HW PCB envelope (1.0 mm FR4)", color(0.12, 0.42, 0.23), material("FR4", 1850 * kilogram / meter ^ 3));
            for (var k = 0; k < 4; k += 1)
                finish(context, id + "hw" + ("dome" ~ k), "HW Metal snap dome 5 mm " ~ (k + 1), metal, steel);
            finish(context, id + "hw" + "epd", "HW E-paper 1.54in module (envelope)", color(0.9, 0.89, 0.85), material("Glass", 2500 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "foam", "HW Foam pad 26x30 (PORON)", color(0.15, 0.15, 0.17), material("PU foam", 300 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "fpc", "HW E-paper FPC tail (envelope)", color(0.77, 0.48, 0.12), material("Polyimide", 1420 * kilogram / meter ^ 3));
            finish(context, id + "hw" + "zif", "HW FPC connector 24p 0.5 mm (envelope)", color(0.2, 0.2, 0.22), material("LCP", 1600 * kilogram / meter ^ 3));
            for (var i = 0; i < size(magPts); i += 1)
            {
                info(context, id + "hw" + ("magTag" ~ i), "SCT-303", "K&J Magnetics", "D62-N52", "3/8 x 1/8 in (9.525 x 3.175 mm) N52 disc, glued into a Ø9.725 back-shell pocket. https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet");
                info(context, id + "hw" + ("magBase" ~ i), "SCT-304", "Amazing Magnets", "ZNSD063C (x2 per pocket)", "Two 3/8 x 1/16 in zinc-plated steel discs stacked (9.525 x 3.175 mm), pressed in 0.1 below the floor. https://amazingmagnets.com/ZNSD063C-Zinc-plated-steel-disc . Fallback if the pull test is weak: K&J D62-N52 magnet, polarity attracting the tag's. https://www.kjmagnetics.com/d62-n52-neodymium-disc-magnet");
            }
            info(context, id + "hw" + "wood", "SCT-306", "Any hardware store", "#10 x 1-1/4 in flat head wood screw", "Countersunk, 82 deg head; setters already carry these");
            for (var i = 0; i < size(SCREW_ANG); i += 1)
                info(context, id + "hw" + ("m2_" ~ i), "SCT-305", "Zoro Select", "1PU89", "M2 x 10 PT-style thread-forming screw for plastic (M2 x 0.89), pan head 3.5 x 1.3, Torx T5, zinc; pilot 1.65. https://www.zoro.com/i/G0593013/");
            info(context, id + "hw" + "bneg", "SCT-203", "Keystone Electronics", "112", "SMT coin cell negative contact, 20-30 mm cells, 1.0 mm free height; pad 3.56 x 4.0 per catalog p.38. https://www.keyelco.com/product.cfm/product_id/762");
            info(context, id + "hw" + "bpos", "SCT-204", "Keystone Electronics", "122", "SMT coin cell positive contact, tall (3.5-7.7 mm cells); pad 1.4 x 4.0, 11.4 mm from the 112 pad per catalog p.38. https://www.keyelco.com/");
            info(context, id + "hw" + "cpad", "SCT-308", "Zoro Select", "ZUSA-MCP-93 (PORON 1/32 in sheet)", "Ø23 disc under the CR2450 on the battery door, 0.79 mm free, drawn at 0.4. Stuck to the door with a scrap of 3M 468MP. Same sheet as SCT-302. https://www.zoro.com/zoro-select-foam-sheet-microcellular-12-in-w-12-in-l-132-in-thick-black-zusa-mcp-93/i/G4034484/");
            info(context, id + "hw" + "cell", "SCT-307", "Panasonic / Renata / Energizer", "CR2450", "3 V lithium coin cell, 620 mAh class");
            for (var k = 0; k < 4; k += 1)
                info(context, id + "hw" + ("dome" ~ k), "SCT-205", "Snaptron (Digi-Key)", "GX05300", "5 mm 4-leg metal snap dome, guess at force; check the datasheet. https://www.digikey.com/en/products/detail/snaptron/GX05300/20376493");
            info(context, id + "hw" + "epd", "SCT-301", "Waveshare", "1.54inch e-Paper (raw panel)", "200x200 B/W, SSD1681. Candidate only, Q-11 is open. https://www.waveshare.com/1.54inch-e-paper.htm");
            info(context, id + "hw" + "pcb", "SCT-201", "PCB fab (TBD)", "hw/tag-board", "Tag PCB, 1.0 mm FR4. Envelope only: 1.0 mm FR4, notched for the shell bosses, 13 x 1.4 mm FPC slot");
            info(context, id + "hw" + "foam", "SCT-302", "Rogers (die-cut)", "PORON 4701-30, 1.0 mm (guess)", "26 x 30 mm, compressed to 0.6 mm between PCB and panel back; keep PCB top side clear under it");
            info(context, id + "hw" + "fpc", "-", "-", "Part of SCT-301", "Not a separate BOM line (excluded). Envelope: 12 mm wide tail, exits the -y edge (guess until Q-11 picks the panel)");
            try silent { setProperty(context, { "entities" : qCreatedBy(id + "hw" + "fpc", EntityType.BODY), "propertyType" : PropertyType.EXCLUDE_FROM_BOM, "value" : true }); }
            info(context, id + "hw" + "zif", "SCT-202", "Hirose", "FH34SRJ-24S-0.5SH(50)", "24-pin 0.5 mm FPC connector, bottom contact, <= 1.2 mm tall (guess). On the PCB back, outside the coin cell; envelope only");
        }
    }, { "layout" : SctLayout.PRINT });
