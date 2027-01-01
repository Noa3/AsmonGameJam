"""SHP-DOORS and SHP-HANGAR: gate leaves, ramp, hangar kit on a 2 m grid and the assembled interior.

Assembled hangar: origin = threshold of the gate (see gate.py), +X leads out of the ship, room x -20.6 .. -0.6,
y -20 .. 20, z 0 .. 14. It is closed on all sides except the 12 x 8 m gate opening.

Kit modules stand on z = 0. Walls: the inner face lies on y = 0 and looks to -Y, the module is centred on x.
Floors, ceilings and skylights are centred; their visible side lies on z = 0. Lengths are multiples of 2 m.
"""
import math
import random

from mathutils import Vector as V

import gate as G
from aegis.assets import Asset, Node
from aegis.geo import R, S, T, aim, bezier, lerp, linspace
from kit import (TAU, arch, beam, board, border, ccw, circle, face, framed, gear, lantern, offset, panel, pendant, pipe, rail, rect,
                 scroll, sheet, studs, window)

H = 14.0
WALL = face((0, 0, 0), (0, -1, 0))               # local x = +X, local y = up, +Z into the room


# ---------------------------------------------------------------- floors
def floor(b, seed=0, n=8):
    """4 m x n / 2 m timber deck, boards along X."""
    sheet(b, lambda u, v: V((lerp(-2, 2, u), lerp(-n / 4, n / 4, v), -.05)), 2, 2, "dark")
    rng = random.Random(seed)
    for i in range(2 * n):
        y = -n / 4 + .125 + .25 * i
        if i % 3 == seed % 3:
            board(b, T(0, y, -.03), 3.992, .243, .06, "wood", faces="yYZ")
        else:
            k = rng.uniform(-1.3, 1.3)
            board(b, T((-2 + k) / 2, y, -.03), 2 + k - .008, .243, .06, "wood", faces="yYXZ")
            board(b, T((2 + k) / 2, y, -.03), 2 - k - .008, .243, .06, "wood", faces="yYxZ")


def floor_half(b, seed=0):
    floor(b, seed, 4)


def floor_plate(b):
    """4 x 4 m riveted steel deck for the lane behind the gate."""
    sheet(b, lambda u, v: V((lerp(-2, 2, u), lerp(-2, 2, v), -.05)), 2, 2, "dark")
    for x in (-1, 1):
        for y in (-1, 1):
            with b.at(T(x, y, -.05)):
                b.prism(rect(1.97, 1.97, .05), .045, mat="iron", bevel=0, back=False)
                studs(b, [((sx * .88, t, .045), (0, 0, 1)) for sx in (-1, 1) for t in (-.88, 0, .88)]
                      + [((0, sy * .88, .045), (0, 0, 1)) for sy in (-1, 1)], .045, "iron", segs=4)


def floor_rails(b):
    """4 x 4 m timber deck with two sunk rails along X, gauge 2 m, for cradles and trolleys."""
    sheet(b, lambda u, v: V((lerp(-2, 2, u), lerp(-2, 2, v), -.14)), 2, 2, "dark")
    for y, w in ((-1.66, .66), (-.40, .78), (.40, .78), (1.66, .66)):
        board(b, T(0, y, -.03), 3.985, w, .06, "wood", faces="yYZ")
    for s in (-1, 1):
        for d in (-.21, .33 - .06):
            board(b, T(0, s * 1.0 + (d if s > 0 else -d), -.02), 4, .07, .05, "brass", faces="yYZ")
        y = s * 1.03
        board(b, T(0, y, -.13), 4, .17, .03, "gun", faces="yYZ")
        board(b, T(0, y, -.08), 4, .035, .08, "gun", faces="yY")
        board(b, T(0, y, -.025), 4, .09, .05, "steel", faces="yYZ")
        studs(b, [((x, y + d, -.115), (0, 0, 1)) for x in linspace(-1.75, 1.75, 6) for d in (-.065, .065)], .02, "brass")


# ---------------------------------------------------------------- walls
def dado(b, w, m=WALL):
    """Lower wall: brass skirting, green enamel panels, riveted brass belt."""
    with b.at(m):
        board(b, T(0, .2, .08), w, .4, .16, "brass", faces="yYZ")
        n = max(1, round(w / 2))
        for i in range(n):
            x = -w / 2 + w / n * (i + .5)
            with b.at(T(x, 2.55, 0)):
                panel(b, rect(w / n - .06, 4.2), .02)
                border(b, rect(w / n - .12, 4.1), .13, .07, "green", z=.01)          # angle irons, painted over, riveted
                board(b, T(0, 0, .03), w / n - .36, .16, .03, "green", faces="yYZ")
                a, c = w / n / 2 - .125, 1.985
                studs(b, [((x, y, .08), (0, 0, 1)) for x in (-a, a) for y in linspace(-c + .1, c - .1, 7)]
                      + [((x, y, .08 if abs(y) > 1 else .045), (0, 0, 1)) for y in (-c, 0, c) for x in (-a * .6, 0, a * .6)], .028, "iron")
        belt(b, w, 4.85)


def belt(b, w, z, h=.36, mat="brass"):
    board(b, T(0, z, .10), w, h, .20, mat, faces="yYZ")
    board(b, T(0, z + h / 2 - .02, .15), w, .09, .30, mat, faces="yYZ")
    studs(b, [((x, z - .05, .20), (0, 0, 1)) for x in linspace(-w / 2 + .25, w / 2 - .25, max(2, round(w / .5)))], .035, mat)


def plank(b, x, z0, z1, w, d=.005):
    """Front of one upright board; vertices near both ends keep the occlusion there."""
    sheet(b, lambda u, v: V((x + (.5 - v) * w, lerp(z0, z1, u), d)), [0, .08, .5, .92, 1], 2, "wood")


def planks(b, w, z0, z1, d=0.0, step=.25, skip=None):
    """Upright boards between two heights on the wall plane."""
    n = round(w / step)
    for i in range(n):
        x = -w / 2 + step * (i + .5)
        if skip and skip[0] < x < skip[1]:
            continue
        plank(b, x, z0, z1, step - .012, d + .005)


def crown(b, w):
    """Upper wall: belt, green frieze with arches, cornice."""
    belt(b, w, 10.95, mat="iron")
    n = max(1, round(w / 2))
    for i in range(n):
        x = -w / 2 + w / n * (i + .5)
        with b.at(T(x, 12.45, 0)):
            panel(b, rect(w / n - .06, 2.6), .02)
            border(b, rect(w / n - .14, 2.5), .11, .07, "green", z=.01)
            a, c = w / n / 2 - .125, 1.195
            studs(b, [((x2, y, .08), (0, 0, 1)) for x2 in (-a, a) for y in linspace(-c, c, 5)] + [((0, y, .08), (0, 0, 1)) for y in (-c, c)], .028, "iron")
    board(b, T(0, 13.85, .14), w, .3, .28, "wood", faces="yYZ")


def shell(b, w, h=H):
    """Dark plane behind the boards so that no gap shows the outside."""
    sheet(b, lambda u, v: V((lerp(-w / 2, w / 2, u), lerp(0, h, v), -.06)), 2, 2, "dark")


def wall(b, w=4.0, pipes=True):
    with b.at(WALL):
        shell(b, w)
        planks(b, w, 5.0, 10.8)
        crown(b, w)
        if pipes:
            for z, r, mat in ((9.9, .13, "copper"), (9.5, .10, "brass")):
                b.cyl((-w / 2, z, .26), (w / 2, z, .26), r, segs=8, mat=mat, bevel=0, caps=(False, False))
                for x in (linspace(-w / 2 + .6, w / 2 - .6, round(w / 2)) if w > 2 else (0,)):
                    with b.at(aim((x - .07, z, .26), (x + 1, z, .26))):
                        b.lathe([(r, 0), (r + .05, 0), (r + .05, .14), (r, .14)], segs=8, mat="gold", caps=(False, False), smooth=20)
                    board(b, T(x, z, .09), .1, .1, .2, "dark", faces="xXyY")
    dado(b, w)


def wall_half(b):
    wall(b, 2.0)


def wall_window(b):
    """4 m wall with a 3 m x 5.6 m arched window above the belt."""
    w = 4.0
    with b.at(WALL):
        shell(b, w)
        o = arch(3.0, 5.55, 12)
        # timber around the arch: boards end at the curve
        for i in range(16):
            x = -w / 2 + .25 * (i + .5)
            q = min(max(abs(x) - .125, 0), 1.5)
            z0 = 5.0 if abs(x) > 1.5 else 5.1 + 5.55 - 1.5 + math.sqrt(max(0, 1.5 ** 2 - q ** 2)) - .02
            plank(b, x, z0, 10.8, .238)
        with b.at(T(0, 5.1, -.05)):
            b.prism(o, .01, mat="daylight", bevel=0, back=False)
            border(b, o, .20, .26, "wood", z=.0)
            for x in (-.5, .5):
                top = 5.55 - 1.5 + math.sqrt(1.5 ** 2 - x * x)
                board(b, T(x, top / 2, .07) @ R("Z", 90), top - .1, .06, .11, "iron", faces="yYZ")
            for z in (1.0, 2.0, 3.0, 4.05):
                board(b, T(0, z, .06), 2.8, .05, .10, "iron", faces="yYZ")
        board(b, T(0, 5.08, .22), 3.5, .12, .44, "wood", faces="xXyYZ")
        crown(b, w)
    dado(b, w)


def pillar(b, h=H):
    """Riveted iron pier on a wall joint, with a lantern and a bracket for the ceiling beam."""
    with b.at(WALL):
        board(b, T(0, .35, .30), .95, .7, .60, "iron", faces="xXyYZ")
        board(b, T(0, h / 2, .22) @ R("Z", 90), h, .52, .44, "iron", faces="yYZ")
        for s in (-1, 1):
            board(b, T(s * .25, h / 2 + .3, .44) @ R("Z", 90), h - .7, .14, .05, "iron", faces="yYZ")
        for z in (4.85, 10.95):
            board(b, T(0, z, .30), .76, .42, .54, "iron", faces="xXyYZ")
        studs(b, [((s * .25, z, .49), (0, 0, 1)) for s in (-1, 1) for z in linspace(1.1, 13.3, 17)], .034, "iron")
    with b.at(T(0, -1.05, 7.3)):
        lantern(b, (0, 0, 0), .85, 0, hang=True, arm=(0, .62, .12))


def corner(b, h=H):
    """Inner corner pier, 1 x 1 m; the corner lies on the origin, the room at -X, -Y."""
    for x, y, w, d, mat, z0, z1 in ((-.45, -.45, .9, .9, "iron", 0, h), (-.52, -.52, 1.04, 1.04, "iron", 0, .7),
                                    (-.52, -.52, 1.04, 1.04, "iron", 4.6, 5.1), (-.52, -.52, 1.04, 1.04, "iron", 10.7, 11.2),
                                    (-.55, -.55, 1.1, 1.1, "wood", 13.6, h)):
        with b.at(T(x, y, (z0 + z1) / 2)):
            b.box((w, d, z1 - z0), mat=mat, bevel=.02)
    for p in ((-.90, -.90), (-.90, -.06), (-.06, -.90)):
        beam(b, (*p, .7), (*p, 13.6), .12, .12, "iron")


def gate_wall(b, w=28.0):
    """28 m wall with the gate opening 12 x 8 m; both flanks stay flat for the open leaves. Wall is 0.6 m thick."""
    hw, hh, t = G.WIDTH / 2, G.HEIGHT, G.WALL
    with b.at(WALL):
        for s in (-1, 1):                            # flat flanks behind the leaves
            x0, x1 = s * hw, s * w / 2
            sheet(b, lambda u, v: V((lerp(min(x0, x1), max(x0, x1), u), lerp(0, hh + .6, v), -.06)), 2, 2, "dark")
            for i in range(32):
                x = s * (hw + .125 + .25 * i)
                plank(b, x, 0, hh + .6, .238, -.005)
            sheet(b, lambda u, v: V((s * hw, lerp(0, hh, v), lerp(-t, 0, u))), 2, 2, "iron", flip=s < 0)   # reveal
            # gold door post, thinner than the gap to the leaf
            board(b, T(s * (hw + .05), hh / 2, -.02) @ R("Z", 90), hh, .10, .06, "brass", faces="yYZ")
        sheet(b, lambda u, v: V((lerp(-hw, hw, u), hh, lerp(-t, 0, v))), 2, 2, "iron")
        sheet(b, lambda u, v: V((lerp(-w / 2, w / 2, u), lerp(hh + .6, H, v), -.06)), 2, 2, "dark")
        sheet(b, lambda u, v: V((lerp(-hw, hw, u), lerp(hh, hh + .6, v), -.02)), 2, 2, "gun")
        # guide beam above the leaves
        board(b, T(0, hh + .75, .30), w, .42, .60, "brass", faces="yYZ")
        board(b, T(0, hh + .96, .36), w, .08, .70, "brass", faces="yYZ")
        studs(b, [((x, hh + .72, .60), (0, 0, 1)) for x in linspace(-w / 2 + .4, w / 2 - .4, 36)], .05)
        # windows, panels and the gear above
        zb = hh + 1.15
        for x in (-10, -6, -2, 2, 6, 10):            # one window per bay, between the roof trusses
            window(b, T(x, zb + .25, -.03), 2.9, 3.9, 0, fw=.18, depth=.22, bars=(2, 3), glass="daylight")
        for x in (-12, -8, -4, 0, 4, 8, 12):         # posts that carry the truss braces down to the guide beam
            board(b, T(x, (zb + 13.7) / 2, .21) @ R("Z", 90), 13.7 - zb, .44, .42, "iron", faces="yYZ")
            board(b, T(x, zb + .12, .30), .66, .30, .56, "iron", faces="xXyYZ")
            studs(b, [((x + d, y, .42), (0, 0, 1)) for d in (-.15, .15) for y in linspace(zb + .6, 13.2, 6)], .034, "iron")
        planks(b, w, zb, 13.7, -.045)
        board(b, T(0, 13.85, .14), w, .3, .28, "brass", faces="yYZ")


# ---------------------------------------------------------------- ceiling
def ceiling(b):
    """4 x 4 m timber ceiling between two beams."""
    sheet(b, lambda u, v: V((lerp(-2, 2, u), lerp(-2, 2, v), .05)), 2, 2, "dark", flip=True)
    for i in range(6):
        y = -2 + 4 / 6 * (i + .5)
        board(b, T(0, y, .03), 3.99, 4 / 6 - .03, .06, "wood", faces="yYz")
    for x in (-1, 1):
        board(b, T(x, 0, -.08) @ R("Z", 90), 4, .18, .18, "copper", faces="yYz")


def skylight(b):
    """4 x 4 m roof light: glowing panes between brass bars."""
    sheet(b, lambda u, v: V((lerp(-2, 2, u), lerp(-2, 2, v), .42)), 2, 2, "daylight", flip=True)
    o = rect(4, 4)
    inner = offset(o, .34)
    deep = offset(o, .42)
    b.loft([[V((*p, 0)) for p in o], [V((*p, 0)) for p in inner], [V((*p, .45)) for p in deep]][::-1], mats=["brass", "green"], caps=(False, False), smooth=10)
    with b.at(R("X", 180)):
        border(b, rect(3.4, 3.4), .12, .09, "gold")
    for k in (-.8, 0, .8):
        board(b, T(k, 0, .30), .09, 3.2, .16, "brass", faces="xXz")
        board(b, T(0, k, .33), 3.2, .07, .14, "brass", faces="yYz")


def ceiling_beam(b, L=20.0):
    """Roof truss across the hangar, along X, centred; top at z = 0, with curved braces at both ends."""
    zt, zb = -.15, -1.35
    for z, h in ((zt, .30), (zb, .26)):
        beam(b, (-L / 2, 0, z), (L / 2, 0, z), .42, h, "iron", faces="yYzZ")
        for s in (-1, 1):
            beam(b, (-L / 2, s * .20, z - h / 2), (L / 2, s * .20, z - h / 2), .14, .05, "iron", faces="yYz")
    n = 10
    for i in range(n):
        x0, x1 = -L / 2 + L / n * i, -L / 2 + L / n * (i + 1)
        p, q = ((x0, 0, zb), (x1, 0, zt)) if (i % 2) else ((x0, 0, zt), (x1, 0, zb))
        beam(b, p, q, .14, .14, "iron", up=(0, 1, 0), faces="yYzZ")
    for i in range(1, n):
        x = -L / 2 + L / n * i
        beam(b, (x, 0, zb), (x, 0, zt), .24, .12, "iron", up=(1, 0, 0), faces="yYzZ")
        for s in (-1, 1):
            with b.at(aim((x, s * .21, zb), (x, s * 2, zb), up=(0, 0, 1))):
                b.lathe([(.20, 0), (.20, .05), (.12, .08), (0, .09)], segs=8, mat="brass", caps=(False, False), smooth=25)
    for s in (-1, 1):                                # curved braces down to the piers
        pts = [V((s * (L / 2 - 3.6 + 3.3 * math.sin(a)), 0, zb - 3.0 + 3.0 * math.cos(a))) for a in linspace(0, math.pi / 2, 7)]
        for p, q in zip(pts, pts[1:]):
            beam(b, p, q + (q - p) * .06, .30, .22, "iron", up=(s, 0, 1), faces="yYzZ")
        for k in (2, 4):
            p = pts[k]
            beam(b, p, (p.x + s * 1.0 * (1 if k == 2 else .45), 0, zb), .12, .14, "gun", up=(0, 1, 0), faces="yYzZ")


# ---------------------------------------------------------------- gallery
def catwalk(b, w=4.0, d=2.0, rails=True, brackets=True):
    """4 m of gallery along a wall (wall face on y = 0, room at -Y); floor at z = 0."""
    for i in range(5):
        y = -d + .2 + (d - .2) / 5 * (i + .5)
        board(b, T(0, y, -.03), w, (d - .2) / 5 - .02, .06, "wood", faces="yYZz")
    for y in (-d + .10, -.06):
        board(b, T(0, y, -.10), w, .12, .24, "iron", faces="yYZz")
    for x in (-w / 2 + .5, w / 2 - .5) if brackets else ():
        beam(b, (x, 0, -.16), (x, -d + .1, -.16), .10, .16, "iron", faces="yYzX")
        pts = [V((x, -d + .25 + (d - .35) * (1 - math.cos(a)), -.25 - 1.45 * math.sin(a))) for a in linspace(0, math.pi / 2, 5)]
        for p, q in zip(pts, pts[1:]):
            beam(b, p, q, .09, .11, "iron", up=(1, 0, 0), faces="yYzZ")
        gear(b, T(x - .05, -.55, -.62) @ R("Y", 90), .30, 8, .10, 4, hub=True)
    if rails:
        rail(b, [(-w / 2 + .03, -d + .10, .03), (w / 2 - .03, -d + .10, .03)], 1.05, 0, step=1.3, kick=True)


STAIR_H, STAIR_L = 5.0, 6.0


def stairs(b, w=1.5):
    """Flight of 20 steps up to the gallery (5 m), climbing to +X; origin at the foot, in the middle of the width."""
    n = 20
    for i in range(1, n):
        x, z = STAIR_L / n * (i + .0), STAIR_H / n * i
        board(b, T(x, 0, z - .03) @ R("Z", 90), w - .1, .34, .05, "wood", faces="yYZz")
    for s in (-1, 1):
        y = s * w / 2
        beam(b, (-.1, y, .02), (STAIR_L, y, STAIR_H - .08), .07, .30, "iron", faces="xXyYzZ")
        P = [V((STAIR_L * t, y, STAIR_H * t + .1)) for t in linspace(.02, .99, 6)]
        for p in P:
            with b.at(T(*p)):
                b.lathe([(.07, 0), (.045, .06), (.045, 1.0), (.075, 1.03), (.075, 1.08), (.03, 1.14)], segs=6, mat="brass", caps=(False, True))
        for h, r in ((1.0, .045), (.52, .03)):
            b.tube([P[0] + V((0, 0, h)), P[-1] + V((0, 0, h))], r, segs=5, mat="brass", caps=(True, True))
    for k in (.45, .9):                              # supports
        x, z = STAIR_L * k, STAIR_H * k - .2
        for s in (-1, 1):
            beam(b, (x, s * (w / 2 - .1), 0), (x, s * (w / 2 - .1), z), .12, .12, "gun", faces="yYzZ")
        beam(b, (x, -w / 2 + .1, z * .25), (x, w / 2 - .1, z * .85), .07, .09, "brass", up=(1, 0, 0), faces="yYzZ")


def lamp(b, drop=3.0):
    """Hanging lamp, origin at the ceiling."""
    pendant(b, (0, 0, 0), drop, .95)


# ---------------------------------------------------------------- assembled interior
X0, X1, Y0, Y1 = -G.WALL - 20, -G.WALL, -20.0, 20.0
BACK = lambda y: T(X0, y, 0) @ R("Z", 90)            # wall modules: room side is local -Y
GATE_SIDE = lambda y: T(X1, y, 0) @ R("Z", -90)
FORE = lambda x: T(x, Y0, 0) @ R("Z", 180)
AFT = lambda x: T(x, Y1, 0)
BAYS_Y = [-18 + 4 * i for i in range(10)]
BAYS_X = [X0 + 2 + 4 * i for i in range(5)]
JOINTS = [-16 + 4 * i for i in range(9)]
GALLERY = 5.03


CRADLES = {"klinge": -12.0, "falke": 0.0, "bastion": 12.0}        # y of the three stands; they stand on rails
CRADLE_X = X0 + 5.0
LANES = [(-18, 4), (-15, 2), (-12, 0), (-8, 4), (-4, 4), (0, 0), (4, 4), (8, 4), (12, 0), (15, 2), (18, 4)]   # y, width (0 = rails)


def h_floor(b):
    for i, (y, w) in enumerate(LANES):
        for j, x in enumerate(BAYS_X):
            with b.at(T(x, y, 0)):
                if j >= 3 and abs(y) <= 4:
                    floor_plate(b)
                elif w == 0 and j < 3:
                    floor_rails(b)
                elif w == 2:
                    floor_half(b, i * 3 + j)
                else:
                    floor(b, i * 3 + j)
    # threshold between room and ramp
    board(b, T(-G.WALL / 2, 0, -.03) @ R("Z", 90), G.WIDTH, G.WALL, .06, "brass", faces="yYZ")
    studs(b, [((-G.WALL / 2 + s * .2, y, 0), (0, 0, 1)) for s in (-1, 1) for y in linspace(-5.7, 5.7, 20)], .035)


def h_walls(b):
    for i, y in enumerate(BAYS_Y):
        with b.at(BACK(y)):
            wall_window(b) if i in (1, 3, 6, 8) else wall(b)
    with b.at(GATE_SIDE(0)):
        gate_wall(b)
    for s in (-1, 1):
        with b.at(GATE_SIDE(s * 17)):
            wall(b, 6.0)
        for j, x in enumerate(BAYS_X):
            with b.at(AFT(x) if s > 0 else FORE(x)):
                wall_window(b) if j in (1, 3) else wall(b)
    for x, y, a in ((X1, Y1, 0), (X0, Y1, 90), (X0, Y0, 180), (X1, Y0, 270)):
        with b.at(T(x, y, 0), R("Z", a)):
            corner(b)


def h_frame(b):
    """Piers and roof trusses."""
    for y in JOINTS:
        with b.at(BACK(y)):
            pillar(b)
        if abs(y) > 13:
            with b.at(GATE_SIDE(y)):
                pillar(b)
        with b.at(T((X0 + X1) / 2, y, H)):
            ceiling_beam(b)
    for x in [X0 + 4 * i for i in (1, 2, 3, 4)]:
        for m in (AFT(x), FORE(x)):
            with b.at(m):
                pillar(b)


def h_ceiling(b):
    for i, y in enumerate(BAYS_Y):
        for j, x in enumerate(BAYS_X):
            with b.at(T(x, y, H)):
                skylight(b) if j == 2 and 0 < i < 9 else ceiling(b)


def h_gallery(b):
    """Galleries along both short walls, each with a flight of stairs towards the gate."""
    for s in (-1, 1):
        for x in BAYS_X[:3]:
            with b.at(AFT(x) if s > 0 else FORE(x), T(0, 0, GALLERY)):
                catwalk(b)
        x = BAYS_X[2] + 2
        rail(b, [(x - .05, s * (Y1 - 1.95), GALLERY + .03), (x - .05, s * (Y1 - 1.88), GALLERY + .03)], 1.05)
        with b.at(T(x + STAIR_L, s * (Y1 - 1.0), 0), R("Z", 180)):
            stairs(b)


def h_lamps(b):
    for y in JOINTS:
        for x in (-5.6, -15.6) if JOINTS.index(y) % 2 == 0 else (-10.6,):
            pendant(b, (x, y, H - 1.45), 1.2, .95)            # shades stay above the travelling crane


RUNWAY = (-1.35, -13.45, 8.75)                       # x of both crane rails, height of the rail top


def h_runway(b):
    """Rails of the overhead crane (prop_crane): on brackets above the gate and hung from the trusses."""
    xa, xb, z = RUNWAY
    for x in (xa, xb):
        beam(b, (x, -17.9, z - .31), (x, 17.9, z - .31), .22, .05, "iron", faces="xXyYzZ")
        beam(b, (x, -17.9, z - .19), (x, 17.9, z - .19), .05, .22, "iron", faces="xXyY")
        beam(b, (x, -17.9, z - .07), (x, 17.9, z - .07), .22, .05, "iron", faces="xXyYzZ")
        beam(b, (x, -17.9, z - .025), (x, 17.9, z - .025), .07, .05, "steel", faces="xXyYZ")
        for y in (-17.95, 17.95):                    # buffers
            board(b, T(x, y, z + .05), .24, .12, .5, "brass", faces="xXyYzZ")
    for y in JOINTS:
        beam(b, (xb, y, z - .06), (xb, y, H - 1.4), .10, .10, "iron", up=(1, 0, 0), faces="yYzZ")
        for s in (-1, 1):
            beam(b, (xb, y + s * .02, H - 2.6), (xb + s * 1.1, y, H - 1.45), .07, .07, "iron", up=(0, 1, 0), faces="yYzZ")
        board(b, T(xb, y, z - .04), .34, .22, .03, "iron", faces="xXyYzZ")
        studs(b, [((xb + sx * .13, y + sy * .07, z - .025), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .02, "iron")
        beam(b, (xa - .1, y, z - .36), (X1 - .05, y, z - .36), .16, .07, "iron", faces="xXyYzZ")


def h_shell(b):
    """Outside of the room: closed dark box with the gate opening, stops light and looks."""
    o = .30
    x0, x1, y0, y1, z0, z1 = X0 - o, 0, Y0 - o, Y1 + o, -.25, H + .6
    hw = G.WIDTH / 2
    def q(P, flip):                                  # both sides: seams between modules must not show the sky
        sheet(b, P, 2, 2, "dark", flip=flip)
        sheet(b, P, 2, 2, "dark", flip=not flip)
    q(lambda u, v: V((x0, lerp(y0, y1, u), lerp(z0, z1, v))), True)
    q(lambda u, v: V((lerp(x0, x1, u), y0, lerp(z0, z1, v))), False)
    q(lambda u, v: V((lerp(x0, x1, u), y1, lerp(z0, z1, v))), True)
    q(lambda u, v: V((lerp(x0, x1, u), lerp(y0, y1, v), z1)), False)
    q(lambda u, v: V((lerp(x0, x1, u), lerp(y0, y1, v), z0)), True)
    for a, c, za, zc in ((y0, -hw, z0, z1), (hw, y1, z0, z1), (-hw, hw, z0, 0), (-hw, hw, G.HEIGHT, z1)):
        q(lambda u, v: V((x1, lerp(a, c, u), lerp(za, zc, v))), False)


ASSETS = {
    "hangar_doors": Asset(nodes=G.nodes(Node), budget=5000, ao=.8),
    "hangar": Asset(nodes={"floor": Node(h_floor), "walls": Node(h_walls), "frame": Node(h_frame), "ceiling": Node(h_ceiling),
                           "gallery": Node(h_gallery), "lamps": Node(h_lamps), "crane_runway": Node(h_runway), "shell": Node(h_shell)},
                    budget=120000, size=(20.9, 40.6, 14.9), ao=1.2),
}
KIT = {"floor": (floor, 200), "floor_half": (floor_half, 120), "floor_plate": (floor_plate, 500), "floor_rails": (floor_rails, 500), "wall": (wall, 1500), "wall_half": (wall_half, 900),
       "wall_window": (wall_window, 1800), "gate_wall": (gate_wall, 8000), "corner": (corner, 800), "ceiling": (ceiling, 200),
       "skylight": (skylight, 400), "ceiling_beam": (ceiling_beam, 1800), "pillar": (pillar, 900), "catwalk": (catwalk, 1800), "stairs": (stairs, 2200),
       "lamp": (lamp, 400)}
for _n, (_f, _b) in KIT.items():
    ASSETS["hgr_" + _n] = Asset(build=_f, budget=_b, ao=.9)
