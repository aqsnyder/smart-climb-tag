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
const MAG_D_BOUNDS = { (millimeter) : [2, 10, 30] } as LengthBoundSpec;
const MAG_T_BOUNDS = { (millimeter) : [0.5, 3, 10] } as LengthBoundSpec;
const MAG_R_BOUNDS = { (millimeter) : [5, 19, 60] } as LengthBoundSpec;
const FIT_BOUNDS = { (millimeter) : [0, 0.2, 2] } as LengthBoundSpec;

// fixed dimensions (mm)
const BACK_H = 6.5;
const FRONT_H = 6.5;
const WALL = 1.6;
const BACK_FLOOR = 4.0;
const TOP = 2.0;
const STEP = 1.0;
const CELL_D = 24.5;
const DOOR_D = 27.0;
const DOOR_T = 1.2;
const WIN = 30.5;
const LENS = 33.0;
const LENS_T = 0.8;
const BTN_R = 19.5;
const BTN_D = 8.0;
const BASE_FLOOR = 4.0;
const LIP_H = 2.0;
const LIP_W = 2.5;
const DETENT_R = 26.0;
const DETENT_RAD = 1.2;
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

function buildBase(context is Context, o is Vector, pid is Id, baseR is number, magPts is array, magR is number, magT is number)
{
    cyl(context, o, pid + "main", 0, 0, baseR, 0, BASE_FLOOR + LIP_H);
    cyl(context, o, pid + "c1" + "cup", 0, 0, baseR - LIP_W, BASE_FLOOR, BASE_FLOOR + LIP_H + 1);
    cyl(context, o, pid + "c1" + "notch", 0, -baseR, 7, BASE_FLOOR, BASE_FLOOR + LIP_H + 1);
    cyl(context, o, pid + "c1" + "hole", 0, 0, SCREW_HOLE / 2, -1, BASE_FLOOR + 1);
    const cskH = (CSK_D - SCREW_HOLE) / 2;
    fCone(context, pid + "c1" + "csk", { "bottomCenter" : o + p3(0, 0, BASE_FLOOR - cskH), "topCenter" : o + p3(0, 0, BASE_FLOOR + 0.01),
                "bottomRadius" : mm(SCREW_HOLE / 2), "topRadius" : mm(CSK_D / 2 + 0.01) });
    for (var i = 0; i < size(magPts); i += 1)
        cyl(context, o, pid + "c1" + ("mag" ~ i), magPts[i][0], magPts[i][1], magR, BASE_FLOOR - magT - 0.1, BASE_FLOOR + 1);
    cutNs(context, pid, "c1");
    const det = polar(DETENT_R, [45, 135, 225, 315]);
    for (var i = 0; i < 4; i += 1)
        fCone(context, pid + ("det" ~ i), { "bottomCenter" : o + p3(det[i][0], det[i][1], BASE_FLOOR - 0.1), "topCenter" : o + p3(det[i][0], det[i][1], BASE_FLOOR + DETENT_RAD * 0.7), "bottomRadius" : mm(DETENT_RAD), "topRadius" : mm(DETENT_RAD * 0.45) });
    joinAll(context, pid, "a");
}

function buildBack(context is Context, o is Vector, pid is Id, tagR is number, magPts is array, magR is number, magT is number, fit is number)
{
    cyl(context, o, pid + "main", 0, 0, tagR, 0, BACK_H);
    cyl(context, o, pid + "c1" + "hollow", 0, 0, tagR - WALL, BACK_FLOOR, BACK_H + 1);
    cyl(context, o, pid + "c1" + "cell", 0, 0, (CELL_D + 0.6) / 2, -1, BACK_H + 1);
    cyl(context, o, pid + "c1" + "door", 0, 0, (DOOR_D + fit) / 2, -1, DOOR_T);
    for (var i = 0; i < size(magPts); i += 1)
        cyl(context, o, pid + "c1" + ("mag" ~ i), magPts[i][0], magPts[i][1], magR, -1, magT + 0.1);
    const det = polar(DETENT_R, [45, 135, 225, 315]);
    for (var i = 0; i < 4; i += 1)
        cyl(context, o, pid + "c1" + ("det" ~ i), det[i][0], det[i][1], DETENT_RAD + 0.25, -1, DETENT_RAD);
    const scr = polar(tagR - 4.8, [90, 210, 330]);
    for (var i = 0; i < 3; i += 1)
    {
        cyl(context, o, pid + "c1" + ("scr" ~ i), scr[i][0], scr[i][1], 1.2, -1, BACK_H + 1);
        cyl(context, o, pid + "c1" + ("cb" ~ i), scr[i][0], scr[i][1], 2.2, -1, 2.0);
    }
    cutNs(context, pid, "c1");
}

function buildFront(context is Context, o is Vector, pid is Id, tagR is number, bezelId is number)
{
    const bodyH = FRONT_H - 0.4;
    const ceil0 = bodyH - TOP;
    cyl(context, o, pid + "main", 0, 0, tagR, 0, bodyH - STEP);
    cyl(context, o, pid + "step", 0, 0, (bezelId - 0.2) / 2, bodyH - STEP - 0.01, bodyH);
    joinAll(context, pid, "a");
    cyl(context, o, pid + "c1" + "hollow", 0, 0, tagR - WALL, -1, ceil0);
    cuboid(context, o, pid + "c1" + "win", -WIN / 2, -WIN / 2, -1, WIN / 2, WIN / 2, bodyH + 1);
    cuboid(context, o, pid + "c1" + "lens", -LENS / 2, -LENS / 2, ceil0 - 0.01, LENS / 2, LENS / 2, ceil0 + LENS_T);
    var k = 0;
    for (var sx in [-1, 1])
        for (var sy in [-1, 1])
        {
            cyl(context, o, pid + "c1" + ("btn" ~ k), sx * BTN_R, sy * BTN_R, BTN_D / 2, -1, bodyH + 1);
            k += 1;
        }
    cutNs(context, pid, "c1");
    const reach = BACK_H - BACK_FLOOR;
    const scr = polar(tagR - 4.8, [90, 210, 330]);
    for (var i = 0; i < 3; i += 1)
        cyl(context, o, pid + ("boss" ~ i), scr[i][0], scr[i][1], 2.5, -reach, ceil0 + 0.1);
    joinAll(context, pid, "b");
    for (var i = 0; i < 3; i += 1)
        cyl(context, o, pid + "c2" + ("pilot" ~ i), scr[i][0], scr[i][1], 0.85, -reach - 1, ceil0 - 0.1);
    cutNs(context, pid, "c2");
}

function buildDoor(context is Context, o is Vector, pid is Id)
{
    cyl(context, o, pid + "main", 0, 0, DOOR_D / 2, 0, DOOR_T);
    cyl(context, o, pid + "ring", 0, 0, (CELL_D + 0.2) / 2, DOOR_T - 0.01, DOOR_T + 0.8);
    joinAll(context, pid, "a");
    cyl(context, o, pid + "c1" + "in", 0, 0, (CELL_D - 1.6) / 2, DOOR_T, DOOR_T + 1);
    cuboid(context, o, pid + "c1" + "slot", -6, -0.7, -1, 6, 0.7, 0.6);
    cutNs(context, pid, "c1");
}

function buildLens(context is Context, o is Vector, pid is Id)
{
    const l = LENS - 0.2;
    cuboid(context, o, pid + "main", -l / 2, -l / 2, 0, l / 2, l / 2, LENS_T);
}

function buildBezel(context is Context, o is Vector, pid is Id, tagR is number, bezelId is number)
{
    cyl(context, o, pid + "main", 0, 0, tagR, 0, STEP + 0.4);
    cyl(context, o, pid + "c1" + "in", 0, 0, bezelId / 2, -1, STEP + 1.4);
    cutNs(context, pid, "c1");
}

function buildButton(context is Context, o is Vector, pid is Id)
{
    const r = (BTN_D - 0.4) / 2;
    const stemTop = 0.8 + TOP + 0.4;
    const domeH = 1.8;
    cyl(context, o, pid + "flange", 0, 0, 5.4, 0, 0.8);
    cyl(context, o, pid + "stem", 0, 0, r, 0.79, stemTop + 0.01);
    cyl(context, o, pid + "plunger", 0, 0, 1.5, -1.5, 0.01);
    fCone(context, pid + "dome", { "bottomCenter" : o + p3(0, 0, stemTop - 0.01), "topCenter" : o + p3(0, 0, stemTop + domeH),
                "bottomRadius" : mm(r), "topRadius" : mm(r * 0.6) });
    joinAll(context, pid, "a");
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

        annotation { "Name" : "Press-fit clearance" }
        isLength(definition.fit, FIT_BOUNDS);
    }
    {
        const tagD = definition.tagD / millimeter;
        const baseD = definition.baseD / millimeter;
        const fit = definition.fit / millimeter;
        const magR = (definition.magD / millimeter + fit) / 2;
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
                    "bezel" : [0, 0, zf + bodyH - STEP], "lens" : [0, 0, zf + bodyH - TOP], "chipS" : [baseD / 2 + 25, 20, 0], "chipTop" : [baseD / 2 + 25, -20, 0] };
            var k = 0;
            for (var sx in [-1, 1])
                for (var sy in [-1, 1])
                {
                    off["button" ~ k] = [sx * BTN_R, sy * BTN_R, zf + bodyH - TOP - 0.8];
                    k += 1;
                }
        }
        else
        {
            off = { "base" : [0, 0, 0], "back" : [baseD / 2 + g / 2 + 5, 0, 0], "front" : [baseD / 2 + 1.5 * g + 5, 0, BACK_H - BACK_FLOOR],
                    "bezel" : [baseD / 2 + 2.5 * g + 5, 0, 0], "door" : [0, -g, 0], "lens" : [185, -g, 0], "chipS" : [110, -g, 0], "chipTop" : [145, -g, 0] };
            for (var i = 0; i < 4; i += 1)
                off["button" ~ i] = [30 + i * 15, -g, 1.5];
        }
        try { buildBase(context, ov(off["base"]), id + "base", baseD / 2, magPts, magR, magT); } catch (e) { throw regenError("base: " ~ toString(e)); }
        try { buildBack(context, ov(off["back"]), id + "back", tagR, magPts, magR, magT, fit); } catch (e) { throw regenError("back: " ~ toString(e)); }
        try { buildFront(context, ov(off["front"]), id + "front", tagR, bezelId); } catch (e) { throw regenError("front: " ~ toString(e)); }
        try { buildDoor(context, ov(off["door"]), id + "door"); } catch (e) { throw regenError("door: " ~ toString(e)); }
        try { buildBezel(context, ov(off["bezel"]), id + "bezel", tagR, bezelId); } catch (e) { throw regenError("bezel: " ~ toString(e)); }
        for (var i = 0; i < 4; i += 1)
            try { buildButton(context, ov(off["button" ~ i]), id + ("button" ~ i)); } catch (e) { throw regenError("button: " ~ toString(e)); }
        try { buildLens(context, ov(off["lens"]), id + "lens"); } catch (e) { throw regenError("lens: " ~ toString(e)); }
        try { buildChip(context, ov(off["chipS"]), id + "chipS", "S"); } catch (e) { throw regenError("chipS: " ~ toString(e)); }
        try { buildChip(context, ov(off["chipTop"]), id + "chipTop", "TOP"); } catch (e) { throw regenError("chipTop: " ~ toString(e)); }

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
            finish(context, id + ("button" ~ i), "Button cap (TPU) " ~ (i + 1), rubber, tpu);
        finish(context, id + "lens", "Lens (0.8 mm clear PC, cut from sheet)", color(0.75, 0.85, 0.95, 0.35), pc);
        finish(context, id + "chipS", "Start chip S", orange, pla);
        finish(context, id + "chipTop", "Start chip TOP", orange, pla);
    }, { "layout" : SctLayout.PRINT });
