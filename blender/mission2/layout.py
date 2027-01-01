#!/usr/bin/env python3
"""Puts the modules of Mission 2 together and writes the scenes:

  game/scenes/test/FoundryReview.tscn                 foundry hall with its casting shop
  game/assets/models/mission2/smelter.tscn            M2-SMELTER, ready to place
  game/assets/models/mission2/works_example.tscn      gorge with bridge, train, crane, furnace, stacks and cliffs

usage: python3 blender/mission2/layout.py
Coordinates below are Blender ones (x, y, z up); the writer turns them into engine axes. The scene holds only
instances, so a level designer can copy groups of it. Roof, floor and walls meet on the grid without gaps.
"""
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCRIPT = "res://scenes/test/FoundryReview.gd"
items = []                       # (group, file, name, position, 3x3 rotation in Blender axes)


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rot(axis, deg):
    c, s = round(math.cos(math.radians(deg)), 9), round(math.sin(math.radians(deg)), 9)
    return {"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]


def put(group, name, x, y, z=0, r=0, *more, cat="mission2", scale=1.0):
    """r turns about Z; `more` are turns that happen before it: ("X", -90)."""
    m = rot("Z", r)
    for axis, deg in more:
        m = mul(m, rot(axis, deg))
    m = [[v * scale for v in row] for row in m]
    full = f"res://assets/models/{cat}/{name}.glb"
    items.append((group, full, name, (x, y, z), m))


def f(name):
    return "foundry_" + name


def hall():
    bays = [-36 + 8 * i for i in range(10)]
    for i, x in enumerate(bays):
        kind = f("wall_base") if i in (0, 3, 6, 9) else f("wall_window")
        for y, r in ((-20, 0), (20, 180)):
            put("Walls", kind, x, y, 0, r)
            put("Walls", f("upper_8"), x, y, 12, r)
            put("Roof", f("roof_gutter"), x, y, 20, r)
            put("Roof", f("roof_panel"), x, y, 20, r)
            put("Roof", f("roof_skylight") if i % 3 == 1 else f("roof_panel"), x, y / 2, 24, r)
        put("Roof", f("roof_vent"), x, 0, 28)
    for s, r in ((1, 90), (-1, -90)):
        put("Walls", f("gable"), 40 * s, 0, 20, r)
        for y in (-20, 20):
            put("Walls", f("wall_corner"), 40 * s, y)
            put("Walls", f("upper_corner"), 40 * s, y, 12)
    put("Walls", f("wall_gate"), 40, 0, 0, 90)
    for s in (-1, 1):
        put("Walls", f("wall_narrow"), 40, 10 * s, 0, 90)
        put("Walls", f("wall_window"), 40, 16 * s, 0, 90)
        put("Walls", f("upper_8"), 40, 4 * s, 12, 90)
        put("Walls", f("upper_4"), 40, 10 * s, 12, 90)
        put("Walls", f("upper_8"), 40, 16 * s, 12, 90)
    for i, y in enumerate((-16, -8, 0, 8, 16)):
        put("Walls", f("wall_window") if i % 2 else f("wall_base"), -40, y, 0, -90)
        put("Walls", f("upper_8"), -40, y, 12, -90)
        if i % 2 == 0:
            put("Fittings", f("fan"), -39.7, y, 7.2, 90)
    for x in range(-32, 33, 8):
        put("Roof", f("truss"), x, 0, 20)
    for x in range(-32, 33, 16):
        put("Columns", f("column_20"), x, -10)
        put("Columns", f("column_20"), x, 10, 0, 180)
    for x in range(-24, 25, 16):
        for y in (-8, 8):
            put("Crane", f("crane_runway"), x, y, 12.8)
    put("Crane", f("crane"), 6, 0, 14)
    for x in bays:
        for y in range(-16, 17, 8):
            put("Floor", f("floor_channel") if y == 8 and x < 5 else f("floor"), x, y)


def annex():
    """Casting shop with a saw-tooth roof, 40 x 20 m, on the north side."""
    for i, x in enumerate(range(-16, 17, 8)):
        put("Annex", f("wall_window") if i % 2 == 0 else f("wall_base"), x, 40, 0, 180)
        for y in (20, 30):
            put("Annex", f("roof_sawtooth"), x, y, 12)
        put("Annex", f("floor"), x, 24)
        put("Annex", f("floor"), x, 32)
        put("Annex", f("floor_half"), x, 38)
    for s, r in ((1, 90), (-1, -90)):
        for name, y in (("wall_window", 24), ("wall_narrow", 30), ("wall_base", 36)):
            put("Annex", f(name), 20 * s, y, 0, r)
        for y in (20, 30):
            put("Annex", f("roof_sawtooth_side"), 20 * s, y, 12)
        put("Annex", f("wall_corner"), 20 * s, 40)
    for x in (-12, -4, 4, 12):
        put("Annex", f("column_12"), x, 30)


def catwalks():
    z = 6
    for k in range(16):
        put("Catwalk", f("catwalk_straight"), -35 + 4 * k, -18, z)
    put("Catwalk", f("catwalk_corner"), -38, -18, z, -90)
    for k in range(8):
        put("Catwalk", f("catwalk_straight"), -38, -15 + 4 * k, z, 90)
    put("Catwalk", f("catwalk_mount"), -38, 16, z, 90)
    put("Catwalk", f("catwalk_corner"), -38, 18, z, 180)
    for k in range(5):
        put("Catwalk", f("catwalk_straight"), -35 + 4 * k, 18, z)
    put("Catwalk", f("catwalk_end"), -16, 18, z)
    put("Catwalk", f("catwalk_tee"), 28, -18, z)
    put("Catwalk", f("catwalk_mount"), 30, -18, z)
    put("Catwalk", f("catwalk_end"), 32, -18, z)
    put("Turrets", "catwalk_turret", 30, -18, z + .06, 180, cat="enemies")
    put("Turrets", "catwalk_turret", -38, 16, z + .06, 90, cat="enemies")
    for x in range(-32, 33, 8):
        put("Catwalk", f("catwalk_bracket"), x, -18, z, 180)
    for x in (-32, -24, -16):
        put("Catwalk", f("catwalk_bracket"), x, 18, z)
    for y in (-12, -4, 4, 12):
        put("Catwalk", f("catwalk_bracket"), -38, y, z, 90)
    put("Catwalk", f("stairs"), 28, -15, 3, -90)
    put("Catwalk", f("stairs"), 28, -11, 0, -90)
    put("Catwalk", f("catwalk_trestle"), 28, -13.2, 0, 90)
    for k in range(7):
        put("Catwalk", f("ladder"), -32, -21.1, 3 * k)


def pipes():
    z = 9.5
    x = -36
    for name, n in (("pipe_straight", 4), ("pipe_valve", 2), ("pipe_straight", 4), ("pipe_straight", 4), ("pipe_tee", 2), ("pipe_straight", 4),
                    ("pipe_straight", 4), ("pipe_straight", 4), ("pipe_straight", 4), ("pipe_valve", 2), ("pipe_straight", 4)):
        if name == "pipe_tee":
            tx = x + 1
            put("Pipes", f(name), tx, 19, z, 0, ("X", -90))
        else:
            put("Pipes", f(name), x + n / 2, 19, z)
        x += n
    put("Pipes", f("pipe_bend"), x + 1, 19, z, 0, ("X", 90))      # ends in a riser to the roof
    for k in range(2):
        put("Pipes", f("pipe_straight"), x + 1, 19, z + 3 + 4 * k, 0, ("Y", 90))
    for k in range(2):
        put("Pipes", f("pipe_straight"), tx, 19, z - 3 - 4 * k, 0, ("Y", 90))
    for hx in range(-32, 1, 8):
        put("Pipes", f("pipe_hanger"), hx, 19, z)


def lamps():
    for x in range(-24, 25, 16):
        put("Lamps", f("lamp_wall"), x, -19.53, 9.6, 180)
        put("Lamps", f("lamp_wall"), x, 19.53, 4.5)
    for x in range(-32, 33, 16):
        for y in (-15, 15):
            put("Lamps", f("lamp_hall"), x, y, 20)


def smelter(group="Smelter", ox=0, oy=0, turn=0):
    c, n = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))

    def at(name, x, y, z=0, r=0):
        put(group, name, ox + c * x - n * y, oy + n * x + c * y, z, r + turn)
    at(f("wall_portal"), 0, -8)
    for s in (-1, 1):
        at(f("wall_narrow"), 6 * s, -8)
        at(f("wall_base"), 4 * s, 8, 0, 180)
        for y in (-4, 4):
            at(f("wall_window"), 8 * s, y, 0, 90 * s)
            at(f("floor"), 4 * s, y)
        for y in (-8, 8):
            at(f("wall_corner"), 8 * s, y)
    at("smelter_roof", 0, 0, 12)
    at("smelter_furnaces", 0, 6.6)


def gorge():
    """Track along Y over a gorge of 60 m; ground at z = 0, bottom at -17.6."""
    put("Bridge", "railbridge_end", 0, -25)
    put("Bridge", "railbridge_end", 0, 25, 0, 180)
    for y in (-15, -5, 5, 15):
        put("Bridge", "railbridge_span", 0, y)
    for s, r in ((-1, 0), (1, 180)):
        put("Bridge", "railbridge_pier", 0, 10 * s)
        put("Bridge", "railbridge_abutment", 0, 29.6 * s, 0, r)
        for k in range(5):
            put("Track", "rail_straight", 0, (34 + 8 * k) * s)
    for k in range(3):           # quarter circle towards -X at the far end
        a = 30 * k
        t = math.radians(a)
        put("Track", "rail_curve", 24 - 24 * math.cos(t), 70 + 24 * math.sin(t), 0, -a)
    for k in range(3):
        put("Track", "rail_straight", 28 + 8 * k, 94, 0, 90)
    put("Track", "rail_buffer", 48, 94, 0, -90)
    put("Track", "rail_switch_stand", -2.6, 62)
    y = -14.0
    for name, step in (("locomotive", 0), ("tender", 7.1), ("wagon_flat", 8.7), ("wagon_flat", 12.5), ("wagon_ore", 9.6), ("wagon_ore", 6.8)):
        y += step
        put("Train", name, 0, y, .55)
    put("Works", "crane", -15, 46, 0, 35)
    put("Works", "furnace", 23, 58, 0, 0)
    put("Works", "stove_20", 8.5, 57, 0, 180)
    smelter("Works", -30, 76)
    for name, x, y, r in (("stack_40", 46, 74, 0), ("stack_26", -48, 64, 0), ("stack_iron_18", -52, 44, 0), ("stack_twin_12", 40, 50, 90), ("bunker_14", 46, 84, 0),
                          ("water_tower_12", 9, 44, 0), ("shed_brick_12", -44, 88, 0), ("shed_coal_16", 30, 108, 0), ("pipe_bridge_16", 39, 64, 0), ("pipe_bridge_16", 55, 64, 0)):
        put("Works", name, x, y, 0, r)
    # M2-ROCKS: four own gorge cliffs (nominal widths 18 + 18 + 12 + 12 m with 1.5 m overlap at each end)
    # close both 60 m banks from x = -30 to +30; the origin sits 18 m below the bank, the foot 2.5 m lower still.
    # both banks, x = -60 .. +60, nominal widths d 12, a 18, b 18, c 12, a 18, d 12, b 18, c 12
    for s, r in ((1, 0), (-1, 180)):
        for n, x in (("d", -54), ("a", -39), ("b", -21), ("c", -6), ("a", 9), ("d", 24), ("b", 39), ("c", 54)):
            put("Gorge", "gorge_cliff_" + n, x * s, 30.4 * s, -18.0, r, cat="env")     # back edge ends under the bank at 38.5
    # rough blasted rock floor between the banks; its surface stands just above the flat gorge bottom (-17.6)
    put("Gorge", "gorge_floor", 0, 0, -16.5, 0, cat="env")


def write(out, root, script=None, props=(), holder=None):
    files = sorted({i[1] for i in items})
    ids = {p: f"m{k}" for k, p in enumerate(files)}
    groups = list(dict.fromkeys(i[0] for i in items))
    o = [f"[gd_scene load_steps={len(files) + 1 + bool(script)} format=3]", ""]
    if script:
        o += [f'[ext_resource type="Script" path="{script}" id="script"]']
    o += [f'[ext_resource type="PackedScene" path="{p}" id="{ids[p]}"]' for p in files]
    o += ["", f'[node name="{root}" type="Node3D"]'] + (['script = ExtResource("script")'] if script else []) + list(props) + [""]
    base = "."
    if holder:
        o += [f'[node name="{holder}" type="Node3D" parent="."]', ""]
        base = holder
    for g in groups if len(groups) > 1 else ():
        o += [f'[node name="{g}" type="Node3D" parent="{base}"]', ""]
    count = {}
    for g, path, name, (x, y, z), m in items:
        k = count[(g, name)] = count.get((g, name), 0) + 1
        # engine axes: X = x, Y = z, Z = -y; B' = C B C^T
        C = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
        b = mul(mul(C, m), [list(r) for r in zip(*C)])
        t = ", ".join(f"{round(q, 6) + 0.0:g}" for q in [*b[0], *b[1], *b[2], x, z, -y])
        parent = base if len(groups) < 2 else g if base == "." else f"{base}/{g}"
        o += [f'[node name="{name.removeprefix("foundry_")}_{k:02d}" parent="{parent}" instance=ExtResource("{ids[path]}")]', f"transform = Transform3D({t})", ""]
    path = os.path.join(ROOT, "game", out)
    open(path, "w").write("\n".join(o))
    print(path, len(items), "instances of", len(files), "files")
    items.clear()


if __name__ == "__main__":
    hall()
    annex()
    catwalks()
    pipes()
    lamps()
    write("scenes/test/FoundryReview.tscn", "FoundryReview", SCRIPT, (), "Hall")
    smelter()
    write("assets/models/mission2/smelter.tscn", "Smelter")
    gorge()
    write("assets/models/mission2/works_example.tscn", "WorksExample", SCRIPT, ("outdoor = true",), "Hall")
