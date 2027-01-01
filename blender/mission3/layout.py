#!/usr/bin/env python3
"""Puts the Mission 3 sky fortress together and writes game/scenes/test/FortressReview.tscn.

usage: python3 blender/mission3/layout.py
Coordinates below are Blender ones (x across, y along the flight direction, z up); the writer turns them into
engine axes (X = x, Y = z, Z = -y). The deck grid is 20 m and 10 m. Also writes the collision boxes to
game/assets/models/mission3/m3_collision.json.
Layout follows docs/levels/mission-3.svg:
  landing deck 90 x 90 at 0 m (y -45..45; raised 5 cm onto the docks)
  docks 220 x 200 at y 45..245  (+-110 across), six anchor towers at x = +-82
  resupply platform 64 x 58 at y 259..317 (z 0)
  step A 50 x 47 at y 338.5..385.5 (z +6), step B 50 x 36 at y 405..441 (z 0): gaps 21.5 / 19.5 / 19 m
  courtyard 200 x 200 at y 460..660, gatehouse at y 655 (on the deck), low wall along its sides, curtain wall behind
  bridge_end at y 660..680 and approach ramp y 680..735 rising to +8
  finale platform: round, 130 m across (r 65), at y 800, z +8; plain floor disk r 30 at z +8
  cloud sea with its mean top at z -50 (follows the camera), near clouds and veils around the chain; towers in the sky
"""
import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
items = []            # (group, file, name, position, 3x3 rotation in Blender axes, scale)
COLLISION = {}        # asset -> [[cx, cy, cz, sx, sy, sz], ...] in the asset's own Blender axes


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rot(axis, deg):
    c, s = round(math.cos(math.radians(deg)), 9), round(math.sin(math.radians(deg)), 9)
    return {"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]


def put(group, name, x, y, z=0.0, r=0.0, *more, scale=1.0):
    """r turns about Z; `more` are turns that happen before it: ("X", -90)."""
    m = rot("Z", r)
    for axis, deg in more:
        m = mul(m, rot(axis, deg))
    if scale != 1.0:
        m = [[v * scale for v in row] for row in m]
    items.append((group, f"res://assets/models/mission3/{name}.glb", name, (x, y, z), m))


# ---------------------------------------------------------------- deck grid (20 m and 10 m cells)
def split_axis(L):
    L = int(round(L))
    if L == 10:
        return [10]
    n20, rem = L // 20, L % 20
    segs = [20] * n20
    if rem == 10:
        segs.insert(n20 // 2, 10)
    assert rem in (0, 10), f"{L} m is not a multiple of 10"
    return segs


EDGE_ROT = {"-Y": 0, "+X": 90, "+Y": 180, "-X": -90}
CORNER_ROT = {frozenset(("-Y", "+X")): 0, frozenset(("+X", "+Y")): 90, frozenset(("+Y", "-X")): 180, frozenset(("-X", "-Y")): 270}


def deck_rect(group, x0, x1, y0, y1, z=0.0, opens=None, under=True, field=None, road=None, flush=None, gangway=()):
    """Tiles a rectangle on the deck grid. opens: {side: predicate(coordinate along the edge) or None for all}.
    field(x, y) -> (module, turn) for the inner 20 m cells; road: x of the main road (deck_lane modules);
    flush: {side: predicate} edge cells that butt against another deck and are laid as inner field;
    gangway: x of the cells whose underside carries the inspection gangway."""
    opens, flush = opens or {}, flush or {}
    xs, ys = split_axis(x1 - x0), split_axis(y1 - y0)

    def open_here(side, c):
        return side in opens and (opens[side] is None or opens[side](c))

    xb = [x0]
    for w in xs:
        xb.append(xb[-1] + w)
    yb = [y0]
    for h in ys:
        yb.append(yb[-1] + h)

    def cell(i, j, a, b, c, d, w, h):
        xc, yc = (a + c) / 2, (b + d) / 2
        sides = []
        if i == 0:
            sides.append("-X")
        if i == len(xs) - 1:
            sides.append("+X")
        if j == 0:
            sides.append("-Y")
        if j == len(ys) - 1:
            sides.append("+Y")
        sides = frozenset(s for s in sides if not (s in flush and flush[s](xc if s in ("-Y", "+Y") else yc)))
        if w != h:
            # split the longer side in two 10 m halves
            if w > h:
                cell(i, j, a, b, a + w / 2, d, w / 2, h)
                cell(i, j, a + w / 2, b, c, d, w / 2, h)
            else:
                cell(i, j, a, b, c, b + h / 2, w, h / 2)
                cell(i, j, a, b + h / 2, c, d, w, h / 2)
            return
        if under:                                             # never turned: joists along X, girders along Y
            put("Underside", ("under_bay_20_b" if xc in gangway else "under_bay_20") if w == 20 else "under_bay_10", xc, yc, z)
        if not sides:
            turn = 90 * ((int(xc) * 7 + int(yc) * 13 + int(xc * yc) // 11) % 4)
            name, r = ("deck_20", turn) if w == 20 else ("deck_10", turn)
            if w == 20 and road == xc:
                name, r = "deck_lane_20", 0
            elif w == 20 and field and field(xc, yc):
                name, r = field(xc, yc)
            put(group, name, xc, yc, z, r)
        elif len(sides) == 1:
            side = next(iter(sides))
            along = xc if side in ("-Y", "+Y") else yc
            if open_here(side, along):
                put(group, ("deck_lane_open_20" if road == xc else "deck_edge_open_20") if w == 20 else "deck_edge_open_10", xc, yc, z, EDGE_ROT[side])
            else:
                put(group, "deck_edge_20" if w == 20 else "deck_edge_10", xc, yc, z, EDGE_ROT[side])
                if under and w == 20:
                    put("Underside", "under_edge_20", xc, yc, z, EDGE_ROT[side])
        else:
            put(group, "deck_corner_20" if w == 20 else "deck_corner_10", xc, yc, z, CORNER_ROT[sides])
            if under and w == 20:
                for side in sides:
                    put("Underside", "under_edge_20", xc, yc, z, EDGE_ROT[side])

    for i in range(len(xs)):
        for j in range(len(ys)):
            cell(i, j, xb[i], yb[j], xb[i + 1], yb[j + 1], xs[i], ys[j])


# ---------------------------------------------------------------- layout
def docks_field(x, y):
    """Zones of the docks: plating under the towers, two crane tracks, hatches, a pipe trench across the road sides."""
    if abs(x) == 80:
        return ("deck_steel_20", 90 if y % 40 else 0) if y in (75, 135, 195, 215) else None
    if abs(x) == 60:
        return ("deck_rail_20", 0)
    if y == 115:
        return ("deck_trench_20", 0 if x < 0 else 180)
    if (x, y) in ((-40, 75), (40, 155), (-40, 195), (20, 195)):
        return ("deck_hatch_20", 90 if x > 0 else 0)
    return None


def court_field(x, y):
    """Courtyard: pale court in the middle, slate walk around it, plating where the wagons stop."""
    if abs(x) <= 50 and 490 <= y <= 630:
        return ("deck_yard_20", 90 * ((int(x) * 3 + int(y) * 7 + int(x * y) // 90) // 10 % 4))
    if abs(x) == 70 and y in (510, 610):
        return ("deck_steel_20", 0)
    return None


def build():
    # --- landing deck 90 x 90, raised 5 cm onto the docks, open towards the docks (+Y), rail everywhere else
    deck_rect("Landing", -45, 45, -45, 45, 0.05, opens={"+Y": None}, field=lambda x, y: ("deck_steel_20", 0 if x * y > 0 else 90))
    put("Underside", "keel_c", 0, 2, 0.05 - 1.1, 18, scale=1.05)
    put("Underside", "lift_engine", 28, -26, 0.05)

    # --- docks 220 x 200 at y 45..245: join to the landing (-Y) open inside +-45, bridge landing at +Y centre
    deck_rect("Docks", -110, 110, 45, 245, 0.0,
              opens={"+Y": lambda c: abs(c) <= 10}, flush={"-Y": lambda c: abs(c) < 45}, road=0, field=docks_field, gangway=(-20, 60))
    # anchor towers, six as in the layout sketch
    for i, (x, y) in enumerate([(-82, 70), (82, 70), (-82, 135), (82, 135), (-82, 205), (82, 205)]):
        put("Towers", "tower_anchor", x, y, 0, 20 * i)
    # mooring docks at the outer edges, arms reaching out over the drop
    put("Docks", "dock_mooring", -113, 95, 0, -90)
    put("Docks", "dock_mooring", 113, 170, 0, 90)
    # rock keels and lift engines below the docks
    put("Underside", "keel_b", 0, 150, -1.1, 12, scale=1.0)
    put("Underside", "keel_a", 0, 208, -1.1, -8, scale=1.0)
    put("Underside", "keel_a", -66, 190, -1.1, 24)
    put("Underside", "keel_a", 66, 190, -1.1, -18)
    put("Underside", "keel_c", -60, 82, -1.1, 0, scale=.9)
    put("Underside", "keel_c", 72, 86, -1.1, 200, scale=.9)
    put("Underside", "lift_engine", 0, 86, 0.0)
    # gas lamps along the docks edges
    for y in (75, 115, 160, 200):
        put("Lamps", "lamp_post", -96, y, 0, 0)
        put("Lamps", "lamp_post", 96, y, 0, 0)

    # --- resupply platform 64 x 58 at y 259..317
    put("BridgeChain", "platform_resupply", 0, 288, 0)
    put("Underside", "keel_c", 4, 300, -1.1, 12, scale=1.0)
    put("Underside", "lift_engine", 0, 280, 0)
    for sx in (-1, 1):
        put("Lamps", "lamp_post", sx * 27, 273, 0, 0)

    # --- bridge chain: flat span, ramp up to +6, ramp down, flat span to the courtyard
    put("BridgeChain", "bridge_span", 0, 250.5, 0)                   # docks (245) -> resupply (259)
    put("Underside", "bridge_pylon", 0, 250.5, 0)
    put("BridgeChain", "bridge_ramp", 0, 327.75, 0)                  # resupply (317) -> step A (338.5), +6
    put("Underside", "bridge_pylon", 0, 327.75, 3.0)
    put("BridgeChain", "platform_step_a", 0, 362, 6)
    put("Underside", "keel_c", 0, 362, 6 - 1.1, 190, scale=0.92)
    put("BridgeChain", "bridge_ramp", 0, 395.25, 6, 180)             # step A -> step B (405), down to 0
    put("Underside", "bridge_pylon", 0, 395.25, 3.0)
    put("BridgeChain", "platform_step_b", 0, 423, 0)
    put("Underside", "keel_c", 2, 423, -1.1, -4, scale=0.84)
    put("BridgeChain", "bridge_span", 0, 450.5, 0)                   # step B (441) -> courtyard (460)
    put("Underside", "bridge_pylon", 0, 450.5, 0)

    # --- courtyard 200 x 200 at y 460..660
    deck_rect("Courtyard", -100, 100, 460, 660, 0.0,
              opens={"-Y": lambda c: abs(c) <= 10, "+Y": lambda c: abs(c) <= 10}, field=court_field, gangway=(-30, 70))
    put("Courtyard", "paving_medallion", 0, 556, 0)
    put("Underside", "keel_b", 0, 530, -1.1, 5, scale=1.1)
    put("Underside", "keel_b", 0, 625, -1.1, 190, scale=1.0)
    put("Underside", "lift_engine", 0, 578, 0)
    put("Underside", "keel_a", -62, 590, -1.1, 80)
    put("Underside", "keel_a", 64, 486, -1.1, 170)
    # lamps around the medallion and along the sides
    for x, y in [(-12, 543), (12, 543), (-12, 569), (12, 569), (-62, 480), (62, 480), (-62, 530), (62, 530), (-62, 590), (62, 590), (-62, 640), (62, 640)]:
        put("Lamps", "lamp_post", x, y, 0, 0)
    # guard rails beside the bridge openings
    for x in (-10.2, 10.2):
        put("Lamps", "railing_10", x, 460.6, 0, 0)
        put("Lamps", "railing_10", x, 659.4, 0, 0)
    # curtain wall with battlements along the back, its walk reached by two wide stairs
    for x in (-85, -75, -65, -55, -45, -35, -25, -15, 15, 25, 35, 45, 55, 65, 75, 85):
        put("Walls", "wall_battlement_10", x, 656.0, 0, 180)          # battlements look over the drop
    for sx in (-1, 1):
        put("Walls", "stairs_wide", sx * 20.0, 652.1, 0, 0)
    for x, y in [(-96, 466), (96, 466), (-96, 655), (96, 655)]:
        put("Walls", "wall_turret", x, y, 0, 0 if y < 500 else 180)
    # low parapet walls along both sides of the courtyard
    for k in range(17):
        y = 472 + k * 10.0
        put("Walls", "wall_low_10", -97.0, y, 0, 90)
        put("Walls", "wall_low_10", 97.0, y, 0, -90)

    # --- gate, bridge end and the approach ramp to the finale
    put("Courtyard", "fortress_gate", 0, 655.2, 0, 0)                  # stands on the deck, its back flush with the edge
    put("BridgeChain", "bridge_end", 0, 670.0, 0, 0)
    put("BridgeChain", "bridge_approach", 0, 707.5, 0, 0)
    put("Underside", "keel_c", 3.5, 708, -13.2, 0, scale=.62)          # rock islet that carries the pier of the causeway

    # --- finale platform: round, 130 m across, top at z = +8; plain 60 m floor in the middle
    FZ = 8.0
    put("Finale", "finale_floor", 0, 800, FZ, 0)
    for k in range(20):
        put("Finale", "deck_round_edge_open" if k == 15 else "deck_round_edge", 0, 800, FZ, k * 18.0)
    put("Underside", "keel_b", 0, 806, FZ - 1.1, 30, scale=1.12)
    put("Underside", "keel_c", -42, 792, FZ - 1.0, 10, scale=.85)
    put("Underside", "keel_c", 42, 792, FZ - 1.0, 150, scale=.85)
    put("Underside", "lift_engine", 0, 800, FZ - 0.3)

    # --- clouds (M3-CLOUDS): the sea follows the camera (height: sea_level in the shader), the far storm is in the sky.
    # Pieces drift 85 m to both sides of their place (StormSky.gd). Scale only evenly.
    put("Clouds", "cloud_sea", 0, 470, -35, 0)
    for name, x, y, z, r, s in [
        # heaps that stand in the sea on both sides, clear of the flight line; below y -20 they melt into it
        ("cloud_04", 265, 60, -14, 20, 1.3), ("cloud_04", -290, 400, -12, -35, 1.5), ("cloud_04", 310, 800, -8, 160, 1.4),
        ("cloud_03", 225, 330, -12, 30, 1.4), ("cloud_03", -240, 120, -10, 140, 1.5), ("cloud_03", -225, 700, -8, 200, 1.4),
        ("cloud_05", 255, 560, 0, 0, 1.3), ("cloud_05", -270, 900, 4, 90, 1.5), ("cloud_04", 60, 1060, -10, 75, 1.5),
        # puffs at the rock keels and lift engines
        ("cloud_02", 104, 196, -16, 10, 1.2), ("cloud_02", -106, 186, -18, 60, 1.2), ("cloud_02", 100, 500, -17, 200, 1.3),
        ("cloud_02", -98, 600, -16, 70, 1.3), ("cloud_01", -26, 365, -14, 40, 1.4), ("cloud_01", 24, 425, -18, 120, 1.4),
        ("cloud_02", 62, 790, -14, 130, 1.3),
        # thin veils in the gaps of the chain and along the edges
        ("cloud_07", 20, 252, -9, 8, 1.0), ("cloud_07", -25, 330, -5, -6, 1.0), ("cloud_07", 25, 396, -6, 4, 1.1),
        ("cloud_07", -10, 450, -9, -4, 1.1), ("cloud_08", -40, 706, -8, 12, 1.0), ("cloud_08", 150, 130, 10, 80, 1.0),
        ("cloud_08", -155, 560, 12, 95, 1.0), ("cloud_08", 130, 860, 6, 60, 1.0), ("cloud_06", -62, 40, 5, 20, 1.3),
        ("cloud_06", 75, 745, 8, -30, 1.4), ("cloud_08", -150, 20, 20, 70, 1.2),
    ]:
        put("Clouds", name, x, y, z, r, scale=s)


# ---------------------------------------------------------------- collision boxes (asset local, Blender axes)
def collision():
    c = {}
    for n in ("deck_20", "deck_lane_20", "deck_rail_20", "deck_steel_20", "deck_yard_20"):
        c[n] = [[0, 0, -0.18, 20, 20, 0.36]]
    c["deck_hatch_20"] = [[0, 0, -0.18, 20, 20, 0.36], [0, 0, 0.1, 9.2, 9.2, 0.4]]
    c["deck_trench_20"] = [[0, 0, -0.18, 20, 20, 0.36], [7.2, 6.6, 0.95, 1.3, 1.3, 1.9], [-2.5, 1.9, 0.5, 0.5, 0.5, 1.0]]
    c["deck_10"] = [[0, 0, -0.18, 10, 10, 0.36]]
    for n, L in (("deck_edge_20", 20), ("deck_edge_10", 10), ("deck_corner_20", 20), ("deck_corner_10", 10)):
        c[n] = [[0, 0, -0.18, L, L, 0.36], [0, -L / 2 + 0.6, 0.23, L, 1.25, 0.46]]                     # slab, kerb
        if "corner" in n:
            c[n] += [[L / 2 - 0.6, 0, 0.23, 1.25, L, 0.46], [L / 2 - 0.62, -L / 2 + 0.62, 1.5, 1.9, 1.9, 3.0]]
    for n, L in (("deck_edge_open_20", 20), ("deck_lane_open_20", 20), ("deck_edge_open_10", 10)):
        c[n] = [[0, 0, -0.18, L, L, 0.36]]
    c["finale_floor"] = [[0, 0, -0.235, 60, 60, 0.4]]         # top at -0.035: seat of the 32 mm marble of arena.py
    ring = [[35.9, 0, -0.2, 11.8, 13.1, 0.4], [47.5, 0, -0.2, 11.8, 16.7, 0.4], [59.1, 0, -0.2, 11.6, 20.0, 0.4]]   # three steps of the sector
    c["deck_round_edge_open"] = ring
    c["deck_round_edge"] = ring + [[64.3, 0, 0.23, 1.3, 20.2, 0.46]]
    c["platform_resupply"] = [[0, 0, -0.2, 64, 58, 0.4]]
    c["platform_step_a"] = [[0, 0, -0.2, 50, 47, 0.4]]
    c["platform_step_b"] = [[0, 0, -0.2, 50, 36, 0.4]]
    c["bridge_span"] = [[0, 0, -0.2, 10, 21, 0.4]]
    c["bridge_end"] = [[0, 0, -0.2, 10, 20, 0.4], [0, -7.5, -8.5, 9.8, 6.0, 17.0]]
    c["bridge_pylon"] = [[0, 0, -9.0, 7.0, 5.0, 16.0]]
    c["bridge_approach"] = [[0, 0, 3.8, 18, 55, 0.5], [0, 0, -6.0, 18.0, 6.0, 15.0]]         # sloped: rotate about X by atan(8/55) = 8.28 deg
    c["bridge_ramp"] = [[0, 0, 2.8, 10, 22, 0.4]]             # sloped: rotate about X by -atan(6/22) = -15.26 deg
    c["tower_anchor"] = [[0, 0, 22.0, 11.4, 11.4, 44.0]]
    c["wall_battlement_10"] = [[0, 0.3, 1.5, 10, 2.6, 3.0], [0, -1.1, 4.0, 10, 0.7, 2.0]]        # body with the walk, battlements
    c["wall_low_10"] = [[0, 0, 1.0, 10, 1.3, 2.0]]
    c["wall_turret"] = [[0, 0, 4.2, 6.6, 6.6, 9.6], [0, 0, 10.4, 3.6, 3.6, 3.2]]
    c["fortress_gate"] = [[-9.3, 0, 7.5, 8.2, 9.4, 18.0], [9.3, 0, 7.5, 8.2, 9.4, 18.0], [0, 0, 14.4, 10.4, 7.8, 7.2],       # towers, gate house above the crown
                          [-4.6, 0, 9.4, 1.4, 7.2, 3.4], [4.6, 0, 9.4, 1.4, 7.2, 3.4],                                     # haunches of the arch
                          [-9.45, 0, 20.5, 5.0, 6.0, 8.0], [9.45, 0, 20.5, 5.0, 6.0, 8.0]]                                 # roofs
    c["lift_engine"] = [[0, 0, -7.5, 11.8, 11.8, 14.0]]
    c["dock_mooring"] = [[0, 0, -1.3, 14.0, 14.0, 2.6], [0, -10.0, 5.2, 2.4, 26.0, 2.6]]
    c["stairs_wide"] = [[0, 0, 1.4, 6.0, 4.6, 2.8]]           # sloped: rotate about X by atan(3/4.5) = 33.7 deg
    c["keel_a"] = []
    c["keel_b"] = []
    c["keel_c"] = []
    return c


# ---------------------------------------------------------------- lights that belong to the kit
WARM = (1.0, 0.74, 0.45)


def lights():
    """Lamps below the decks plus the light that the cloud sea throws back up. The mission scene copies this group."""
    o = ['[node name="Lights" type="Node3D" parent="Fortress"]', "",
         '[node name="CloudBounce" type="DirectionalLight3D" parent="Fortress/Lights"]',
         "transform = Transform3D(1, 0, 0, 0, 0.139173, -0.990268, 0, 0.990268, 0.139173, 0, 0, 0)",      # shines upwards
         "light_color = Color(0.90, 0.93, 1, 1)", "light_energy = 0.42", "light_specular = 0.2", "sky_mode = 1", ""]
    spots = []
    for g, _, name, (x, y, z), m in items:
        if name in ("under_bay_20", "under_bay_20_b") and (int(x) // 20 + int(y) // 20) % 2 == 0:
            spots.append((x, y - 5, z - 3.4, 15, 4.0))
        elif name.startswith("platform_"):
            spots.append((x, y, z - 4.0, 24, 5.0))
        elif name == "deck_round_edge" and len(spots) % 2 == 0:
            a = math.atan2(m[1][0], m[0][0])
            spots.append((x + 54 * math.cos(a), y + 54 * math.sin(a), z - 4.0, 17, 4.0))
    for k, (x, y, z, r, e) in enumerate(spots, 1):
        o += [f'[node name="Lamp_{k:02d}" type="OmniLight3D" parent="Fortress/Lights"]',
              f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x:g}, {z:g}, {-y:g})", "light_color = Color(%g, %g, %g, 1)" % WARM,
              f"light_energy = {e:g}", "light_specular = 0.3", f"omni_range = {r:g}", "omni_attenuation = 1.3",
              "distance_fade_enabled = true", "distance_fade_begin = 130.0", "distance_fade_length = 40.0", ""]
    return o


def write_scene(out, root, script, props, holder):
    files = sorted({i[1] for i in items})
    ids = {p: f"m{k}" for k, p in enumerate(files)}
    groups = list(dict.fromkeys(i[0] for i in items))
    o = [f"[gd_scene load_steps={len(files) + 1 + bool(script)} format=3]", ""]
    if script:
        o += [f'[ext_resource type="Script" path="{script}" id="script"]']
    o += [f'[ext_resource type="PackedScene" path="{p}" id="{ids[p]}"]' for p in files]
    o += ["", f'[node name="{root}" type="Node3D"]'] + ([f'script = ExtResource("script")'] if script else []) + list(props) + [""]
    o += [f'[node name="{holder}" type="Node3D" parent="."]', ""]
    base = holder
    for g in groups:
        o += [f'[node name="{g}" type="Node3D" parent="{base}"]', ""]
    count = {}
    C = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    for g, path, name, (x, y, z), m in items:
        k = count[(g, name)] = count.get((g, name), 0) + 1
        b = mul(mul(C, m), [list(r) for r in zip(*C)])
        t = ", ".join(f"{round(q, 6) + 0.0:g}" for q in [*b[0], *b[1], *b[2], x, z, -y])
        o += [f'[node name="{name}_{k:02d}" parent="{base}/{g}" instance=ExtResource("{ids[path]}")]', f"transform = Transform3D({t})", ""]
    o += lights()
    path = os.path.join(ROOT, "game", out)
    open(path, "w").write("\n".join(o))
    print(path, len(items), "instances of", len(files), "files")


if __name__ == "__main__":
    build()
    write_scene("scenes/test/FortressReview.tscn", "FortressReview", "res://scenes/test/FortressReview.gd", (), "Fortress")
    f = os.path.join(ROOT, "game", "assets", "models", "mission3", "m3_collision.json")
    with open(f, "w") as fh:
        json.dump({
            "note": "Collision boxes per module, local Blender axes (x across, y along flight, z up). Each box = [centre_x, centre_y, centre_z, size_x, size_y, size_z] in metres. Engine axes: X = x, Y = z, Z = -y. Empty list = no collision (rock keels and clouds are decoration below the walkable decks).",
            "assets": collision(),
        }, fh, indent=1)
    print(f)
