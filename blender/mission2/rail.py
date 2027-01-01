"""M2-RAIL: track kit and rolling stock of the works railway. Gauge 1.5 m, loading gauge 3.3 m.

Run: blender/run.sh blender/build_assets.py -- mission2/rail [name ...]
Tracks run along Y, ground at z = 0, top of the rail at RT = 0.55 m.
  rail_straight    8 m, origin in the middle
  rail_curve       radius 24 m, 30 degrees; starts at the origin towards +Y and turns to +X. Node `end` marks the next piece
                   (its +Y axis points along the track). Three pieces make a quarter circle of 24 x 24 m.
  rail_buffer      buffer stop, origin under its buffer beam, the train comes from -Y; place it on a straight
  rail_switch_stand  ground lever, origin at its foot next to the track; node `lever` swings about X (+-35 degrees)
Vehicles face -Y, origin in the middle on TOP OF THE RAIL (place them at z = 0.55). Wheelsets are nodes `axle_n`, turn them
about X: angle = way / radius. Radius: wagons 0.46, drivers 0.90, loco carrying wheels 0.48, tender 0.50 m.
Nodes coupling_front / coupling_rear mark the drawbar eyes.
Locomotive: rod_l, rod_r (coupling rods) keep their direction and move on a circle of 0.33 m round the axle with the crank
pin; main_l, main_r (connecting rods) turn about the crank pin; cross_l, cross_r slide along Y.
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, around, band, bar, bezier, box, cells, channel, facing, glazing, ibeam, keep, lantern, line, linspace,
                   plate, sheet, soft_rock, studs, tee, torus, works)

RT, G = .55, .75                # rail top, half gauge (to the middle of the rail head)
RAIL = [(-.07, 0), (.07, 0), (.07, .012), (.012, .03), (.012, .10), (.036, .115), (.036, .145), (.025, .15), (-.025, .15), (-.036, .145),
        (-.036, .115), (-.012, .10), (-.012, .03), (-.07, .012)]
RAIL_MATS = ["rust"] * 7 + ["steel"] + ["rust"] * 6


def sweep(b, outline, pts, sides, mat="iron", mats=None, caps=True, smooth=25):
    """Outline (across, up) along points; sides: unit vectors across the track."""
    n = len(outline)
    vs = [V(p) + V(s) * a + Z * c for p, s in zip(pts, sides) for a, c in outline]
    fs, fm = [], []
    for i in range(len(pts) - 1):
        for k in range(n):
            j = (k + 1) % n
            fs.append([i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k])
            fm.append(mats[k] if mats else mat)
    if caps:
        fs += [list(range(n))[::-1], [(len(pts) - 1) * n + k for k in range(n)]]
        fm += [mats[0] if mats else mat] * 2
    return b.add(vs, [f[::-1] for f in fs], fm, smooth=smooth)


def line_pts(L, n=1):
    return [V((0, y, 0)) for y in linspace(-L / 2, L / 2, n + 1)], [X] * (n + 1)


CR, CA = 24.0, math.radians(30)


def arc(n):
    """Centre line of the curve with its sideways directions."""
    ts = linspace(0, CA, n + 1)
    return [V((CR - CR * math.cos(t), CR * math.sin(t), 0)) for t in ts], [V((math.cos(t), -math.sin(t), 0)) for t in ts]


def box_up(b, p, a, lo, hi, h, mat="iron"):
    """Tapered casting without underside; a is its long direction, lo and hi are (length, width) of foot and top."""
    c = Z.cross(a)
    vs = [p + a * sx * s[0] / 2 + c * sy * s[1] / 2 + Z * z for s, z in ((lo, 0), (hi, h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b.add(vs, [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], mat, smooth=10)


def permanent_way(pts, sides, length):
    def fn(b):
        for s in (-1, 1):
            sweep(b, [(s * G + a, RT - .15 + c) for a, c in RAIL], pts, sides, mats=RAIL_MATS)
        n = round(length / .6667)
        rng = random.Random(3)
        m = len(pts) - 1
        for i in range(n):
            t = (i + .5) / n * m
            k = min(int(t), m - 1)
            p = pts[k].lerp(pts[k + 1], t - k)
            sd = sides[k].lerp(sides[k + 1], t - k).normalized()
            z = RT - .175
            j = rng.uniform(-.04, .04)
            bar(b, p - sd * (1.28 + j) + Z * (z - .07), p + sd * (1.28 - j) + Z * (z - .07), .25, .14, "wood")
            for s in (-1, 1):    # chair with key
                c = p + sd * s * G
                d = Z.cross(sd)
                box_up(b, c - Z * (c.z - z), sd, (.34, .15), (.15, .11), .09)
    return fn


def ballast(pts, sides):
    def fn(b):
        o = [(-2.15, 0), (-1.55, .33), (-.95, .36), (-.55, .33), (.55, .33), (.95, .36), (1.55, .33), (2.15, 0)]
        rng = random.Random(6)
        n = len(o)
        vs = []
        for i, (p, s) in enumerate(zip(pts, sides)):
            e = i in (0, len(pts) - 1)
            vs += [p + s * (a + (0 if e else rng.uniform(-.07, .07))) + Z * (max(0, c + (0 if e or c == 0 else rng.uniform(-.025, .02)))) for a, c in o]
        b.add(vs, [[i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k] for i in range(len(pts) - 1) for k in range(n - 1)], "core", smooth=60)
        for i, f in ((0, 1), (len(pts) - 1, -1)):
            b.add(vs[i * n:(i + 1) * n], [list(range(n))[::f][::-1]], "core")
    return fn


def track(pts, sides, bed, length, **extra):
    return {"bed": Node(ballast(*bed), material="env.works_brick", near=("track",)), "track": Node(permanent_way(pts, sides, length), near=("bed",)), **extra}


def buffer_stop(b):
    """Built from old rails: two bents with raking struts, a timber beam and two buffers."""
    for s in (-1, 1):
        x = s * G
        for p, q in (((x, .18, RT - .1), (x, .02, RT + 1.15)), ((x, 1.9, RT - .06), (x, .10, RT + 1.0)), ((x, 1.0, RT - .06), (x, .08, RT + .55))):
            ibeam(b, p, q, .12, .14, "rust", .02, up=(0, 1, 0))
        bar(b, (x, -.3, RT - .04), (x, 2.2, RT - .04), .15, .07, "rust")
    box(b, (-1.5, -.22, RT + .78), (1.5, .03, RT + 1.16), "wood", .012, axis=0)
    for x in (-1.2, -G, G, 1.2):
        box(b, (x - .04, -.235, RT + .76), (x + .04, .05, RT + 1.18), "iron", axis=2)
    box(b, (-1.2, .9, RT + .28), (1.2, 1.1, RT + .42), "wood", .01, axis=0)
    for s in (-1, 1):
        buffer(b, (s * .87, -.22, RT + .97), (0, -1, 0))
    b.cyl((0, -.05, RT + 1.16), (0, -.05, RT + 1.36), .03, segs=6, mat="iron", bevel=0)
    box(b, (-.13, -.16, RT + 1.34), (.13, .06, RT + 1.62), "iron", .01)
    with b.at(facing((0, -.16, RT + 1.48), (0, -1, 0))):
        b.lathe([(.085, 0), (.085, .05), (.07, .05), (.06, .02), (0, .03)], segs=10, mats=["iron", "iron", "iron", "crystal_red"], caps=(False, False))


def stand(b):
    for y in (-.33, .33):
        box(b, (-.9, y - .12, 0), (.9, y + .12, .16), "wood", .012, axis=0)
    box(b, (-.36, -.42, .16), (.36, .42, .19), "iron", axis=1)
    for s in (-1, 1):
        b.add([(s * .13 + dx, y, z) for dx in (-.025, .025) for y, z in ((-.36, .19), (.36, .19), (.14, .50), (-.14, .50))],
              [[3, 2, 1, 0], [4, 5, 6, 7], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "iron", smooth=10)
    b.cyl((-.22, 0, .42), (.22, 0, .42), .04, segs=8, mat="steel", bevel=0)
    studs(b, [((sx * .28, sy * .36, .19), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .03, "iron", 6, 1)
    bar(b, (.3, 0, .30), (1.5, 0, .30), .05, .05, "iron")                     # throw rod to the blades
    b.cyl((-.55, 0, .16), (-.55, 0, 1.45), .035, segs=8, mat="iron", bevel=0)  # target with lamp
    with b.at(facing((-.55, -.02, 1.2), (0, -1, 0))):
        b.lathe([(.24, 0), (.24, .012), (0, .012)], segs=18, mats=["iron", "bone"], caps=(True, False))
        sheet(b, T(0, 0, .016), [[(-.235, -.05), (.235, -.05), (.235, .05), (-.235, .05)]], "crimson")
    lantern(b, (-.55, 0, 1.43), .42, False)


def stand_lever(b):
    b.tube([(0, 0, .42), (0, .55, 1.12), (0, .66, 1.26)], [.028, .020, .020], segs=6, mat="iron")
    b.tube([(0, .60, 1.19), (0, .74, 1.36)], .026, segs=6, mat="steel")
    with b.at(aim((0, .34, .855), (0, .55, 1.12))):
        b.lathe([(.10, -.09), (.15, -.06), (.15, .06), (.10, .09)], segs=12, mat="crimson", smooth=30)


# ================================================================ rolling stock
def buffer(b, p, n, s=1.0):
    """Spring buffer: socket on a square plate, ram and round head."""
    with b.at(facing(p, n)):
        box(b, (-.16 * s, -.16 * s, 0), (.16 * s, .16 * s, .025), "iron", axis=0)
        b.lathe([(.12 * s, .02), (.095 * s, .24), (.055 * s, .25), (.055 * s, .41), (.20 * s, .425), (.19 * s, .455), (0, .48)], segs=8,
                mats=["iron"] * 2 + ["steel"] * 2 + ["iron", "iron"], caps=(False, False), smooth=30)
        studs(b, [((sx * .12 * s, sy * .12 * s, .025), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .02, "iron", 5)


def coupling(b, p, d):
    """Draw hook with three links; d = -1 at the front, +1 at the rear."""
    p = V(p)
    with b.at(T(*p)):
        box(b, (-.11, min(0, d * .03), -.11), (.11, max(0, d * .03), .11), "iron", axis=0)
        b.tube([(0, 0, 0), (0, d * .18, 0), (0, d * .30, -.03), (0, d * .36, .04), (0, d * .30, .10)], [.04, .04, .045, .04, .02], segs=6, mat="steel")
        for i, (y, z) in enumerate(((.24, -.10), (.235, -.27), (.23, -.44))):
            turn = R("Y", 90) if i % 2 else R("X", 90)
            pts = [(.05, .09), (.05, -.09), (-.05, -.09), (-.05, .09), (.05, .09)]
            b.tube([(a if i % 2 == 0 else 0, d * y + (a if i % 2 else 0), z + c) for a, c in pts], .018, segs=3, mat="steel", caps=(False, False))


def wheelset(y, r, kind="plate", w=.135, spokes=9, crank=None, pins=None, tyre="steel", centre="iron", segs=16, cw=True):
    """Axle with two wheels, axis along X at height r. crank: radius of the crank pins, pins: their angles (left, right)."""
    def fn(b):
        with b.at(T(0, y, r)):
            b.cyl((-G - .05, 0, 0), (G + .05, 0, 0), .075 if r < .7 else .10, segs=10, mat="steel", bevel=0)
            for s in (-1, 1):
                with b.at(R("Y", 90 * s), T(0, 0, G - .035)):        # local z points outwards
                    f = r + .035
                    ri = r - .085
                    if kind == "plate":
                        b.lathe([(.09, .01), (f, .0), (r, .035), (r - .004, w), (ri, w), (ri - .02, .055), (.15, .09), (.12, .16)], segs=segs,
                                mats=[tyre, tyre, tyre, tyre, centre, centre, centre], caps=(False, True), smooth=35)
                        continue
                    rim = ri - .05
                    b.lathe([(rim, .01), (f, .0), (r, .035), (r - .004, w), (ri, w), (rim, w - .03), (rim, .01)], segs=segs,
                            mats=[tyre] * 4 + [centre] * 2, caps=(False, False), smooth=30)
                    hub = .15 if r < .7 else .19
                    b.lathe([(hub, -.01), (hub, w), (hub * .7, w + .02), (hub * .7, w + .06)], segs=10, mats=[centre] * 2 + ["steel"], caps=(True, True), smooth=30)
                    for i in range(spokes):
                        a = TAU * (i + .5) / spokes
                        d = V((math.cos(a), math.sin(a), 0))
                        bar(b, d * hub * .9 + Z * .06, d * (rim + .01) + Z * .06, .062 if r > .7 else .055, .045, centre, up=Z, caps=False)
                    if crank:    # pin at a given angle; 0 = front (-Y), 90 = up
                        t = math.radians(pins[0 if s > 0 else 1])
                        py, pz = -math.cos(t), math.sin(t)
                        loc = V((-pz * s, py, 0)) if s > 0 else V((-pz * s, py, 0))
                        bar(b, -loc * .06 + Z * .09, loc * (crank + .11) + Z * .09, .24, .09, centre, up=Z)
                        c = loc * crank
                        b.cyl(c + Z * .05, c + Z * .30, .055, segs=8, mat="steel", bevel=0)
                        if cw:   # balance weight opposite the pin
                            base = math.atan2(-loc.y, -loc.x)
                            o = [(math.cos(base + q) * (rim + .01), math.sin(base + q) * (rim + .01)) for q in linspace(-.62, .62, 7)]
                            b.prism(o, .075, mat=centre, bevel=0, back=False, side_mat=centre, project=lambda p: p + Z * .035)
    return fn


def axlebox(b, x, y, r, s):
    """Journal box on the outside of a wheel, s = side."""
    box(b, (min(x, x + s * .20), y - .13, r - .14), (max(x, x + s * .20), y + .13, r + .15), "iron", .012, axis=2)
    box(b, (min(x + s * .2, x + s * .225), y - .09, r - .10), (max(x + s * .2, x + s * .225), y + .09, r + .05), "iron", axis=2)
    studs(b, [((x + s * .225, y + q, r + .03), (s, 0, 0)) for q in (-.06, .06)], .016, "steel", 5)


def leaf_spring(b, x, y, z, L=.95, n=3, sag=.10):
    """Laminated spring with buckle and hangers."""
    for i in range(n):
        h = L / 2 * (1 - i * .24)
        zz = z - i * .022
        pts = [(x, y - h, zz + sag * (h / (L / 2)) ** 2), (x, y, zz), (x, y + h, zz + sag * (h / (L / 2)) ** 2)]
        for p, q in zip(pts, pts[1:]):
            bar(b, p, q, .085, .015, "iron", caps=i == 0)
    box(b, (x - .055, y - .04, z - n * .022 - .03), (x + .055, y + .04, z + .025), "iron", axis=2)


def bogie(y):
    """Diamond-frame bogie: three bent flat bars per side, bolster with coil springs."""
    def fn(b):
        r, w = .46, .88
        for s in (-1, 1):
            x = s * (G + .29)
            for z0, z1 in ((r + .17, r + .36), (r + .15, r - .18)):
                pts = [(x, y - w - .16, z0), (x, y - w + .16, z0), (x, y - .30, z1), (x, y + .30, z1), (x, y + w - .16, z0), (x, y + w + .16, z0)]
                for p, q in zip(pts, pts[1:]):
                    bar(b, p, q, .11, .028, "iron", caps=False)
            for dy in (-w, w):
                axlebox(b, s * (G + .19), y + dy, r, s)
            for q in (-.28, .28):
                box(b, (x - .05, y + q - .035, r - .18), (x + .05, y + q + .035, r + .36), "iron", caps=False)
            for q in (-.12, .12):
                with b.at(T(x, y + q, r - .14)):
                    b.lathe([(.07 + (.014 if k % 2 else 0), .055 * k) for k in range(6)], segs=6, mat="iron", caps=(False, False), smooth=70)
        box(b, (-G - .36, y - .16, r + .14), (G + .36, y + .16, r + .34), "iron", .012, axis=0)
        b.lathe([(.22, r + .34), (.22, r + .42)], segs=12, mat="steel") if y == 0 else b.cyl((0, y, r + .34), (0, y, r + .42), .22, segs=12, mat="steel", bevel=0)
    return fn


DECK = 1.22


def flat_body(b):
    """Flat wagon 12 m, 3.3 m wide: fish-bellied side girders, oak floor, stake pockets, hand brake."""
    L, W = 6.0, 1.65
    for s in (-1, 1):
        x = s * 1.42
        pts = [(-L + .04, DECK - .36), (-3.2, DECK - .36), (-2.2, DECK - .62), (2.2, DECK - .62), (3.2, DECK - .36), (L - .04, DECK - .36)]
        top = [(y, DECK - .07) for y, _ in pts]
        for k in (-1, 1):
            polys = [[pts[i], pts[i + 1], top[i + 1], top[i]] for i in range(5)]
            sheet(b, facing((x + k * .008, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in q][::k] for q in polys], "iron")
        for p, q in zip(pts, pts[1:]):
            bar(b, (x, p[0], p[1] + .009), (x, q[0], q[1] + .009), .15, .018, "iron", caps=False)
        box(b, (x - .075, -L, DECK - .088), (x + .075, L, DECK - .07), "iron", axis=1)
        for i in range(12):
            y = -5.5 + i
            h = DECK - .36 if abs(y) > 3 else (DECK - .62 if abs(y) < 2.3 else DECK - .46)
            ang(b, (x + s * .008, y, h + .02), (x + s * .008, y, DECK - .09), .07, Y, (s, 0, 0), "iron", .01)
            if i % 2:            # stake pocket
                box(b, (min(s * 1.50, s * 1.64), y - .09 + .2, DECK - .30), (max(s * 1.50, s * 1.64), y + .09 + .2, DECK - .08), "iron", axis=2, caps=True)
        studs(b, line((x + s * .008, -L, DECK - .13), (x + s * .008, L, DECK - .13), (s, 0, 0), .8), .02)
    for y in linspace(-5.0, 5.0, 9):
        ibeam(b, (-1.42, y, DECK - .20), (1.42, y, DECK - .20), .11, .2, "iron", .012, caps=False)
    for s in (-1, 1):            # headstocks with buffers
        y = s * L
        channel(b, (-1.62, y, DECK - .24), (1.62, y, DECK - .24), .09, .36, "iron", .018, out=(0, -s, 0))
        for x in (-.87, .87):
            buffer(b, (x, y, DECK - .25), (0, s, 0))
        coupling(b, (0, y, DECK - .25), s)
        for x in (-1.45, 1.45):
            b.tube([(x, y, DECK - .4), (x, y + s * .12, DECK - .42), (x, y + s * .12, DECK - .62), (x, y, DECK - .64)], .014, segs=4, mat="steel", caps=(False, False))
    rng = random.Random(12)
    n = 42
    for i in range(n):           # oak planks, cross-laid, never quite level
        y = -L + .06 + (i + .5) * (2 * L - .12) / n
        h = DECK + rng.uniform(-.005, .004)
        bar(b, (-W + rng.uniform(0, .015), y, h - .035), (W - rng.uniform(0, .015), y, h - .035), (2 * L - .12) / n - .010, .07, "wood")
    for s in (-1, 1):            # worn curb strips that keep loads on the deck
        ang(b, (s * (W + .008), -L + .05, DECK + .012), (s * (W + .008), L - .05, DECK + .012), .09, (-s, 0, 0), (0, 0, -1), "steel", .012, caps=True)
    b.tube([(1.2, L - .3, DECK), (1.2, L - .3, DECK + .95)], .02, segs=6, mat="iron")
    torus(b, T(1.2, L - .3, DECK + .95), .19, .016, 14, 4, "iron")
    for a in range(4):
        d = V((math.cos(a * TAU / 4), math.sin(a * TAU / 4), 0))
        bar(b, V((1.2, L - .3, DECK + .95)), V((1.2, L - .3, DECK + .95)) + d * .19, .025, .012, "iron", caps=False)


def ore_body(b):
    """Two-axle ore tub wagon: riveted sheet hopper on a channel frame, heaped with ore."""
    L, W, z0, z1 = 2.9, 1.5, 1.28, 2.75
    for s in (-1, 1):
        channel(b, (s * 1.05, -L - .2, 1.05), (s * 1.05, L + .2, 1.05), .10, .30, "iron", .018, out=(s, 0, 0))
        y = s * (L + .2)
        channel(b, (-1.45, y, 1.05), (1.45, y, 1.05), .09, .34, "iron", .018, out=(0, -s, 0))
        for x in (-.87, .87):
            buffer(b, (x, y, 1.0), (0, s, 0))
        coupling(b, (0, y, 1.0), s)
        for dy in (-1.55, 1.55):
            x = s * (G + .17)
            axlebox(b, x, dy, .46, s)
            leaf_spring(b, s * (G + .30), dy, .78, 1.0)
            for q in (-.20, .20):                    # axle guards
                sheet(b, facing((s * 1.04, 0, 0), (s, 0, 0)), [[(s * u, v) for u, v in ((dy + q * 2.1, .92), (dy + q * .75, .92), (dy + q * .75, .30), (dy + q * 1.05, .30))][::s if q < 0 else -s]], "iron")
                sheet(b, facing((s * 1.03, 0, 0), (-s, 0, 0)), [[(-s * u, v) for u, v in ((dy + q * 2.1, .92), (dy + q * .75, .92), (dy + q * .75, .30), (dy + q * 1.05, .30))][::-s if q < 0 else s]], "iron")
    box(b, (-1.1, -L, 1.2), (1.1, L, 1.28), "iron", axis=1)
    # hopper: lower part drawn in, two thicknesses of plate
    lo, hi = (1.12, L - .55), (W, L)
    for k, flip in ((0, 1), (-.012, -1)):
        rings = [[V((sx * (x + k), sy * (y + k), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for (x, y), z in ((lo, z0), (hi, 1.85), (hi, z1))]
        vs = [q for r in rings for q in r]
        fs = [[r * 4 + i, r * 4 + (i + 1) % 4, r * 4 + 4 + (i + 1) % 4, r * 4 + 4 + i] for r in range(2) for i in range(4)]
        b.add(vs, [f[::flip] for f in fs], "iron" if flip > 0 else "rust", smooth=10)
    for s in (-1, 1):
        ang(b, (s * W, -L, z1), (s * W, L, z1), .09, (s, 0, 0), (0, 0, -1), "iron", .012, caps=True)
        ang(b, (-W, s * L, z1), (W, s * L, z1), .09, (0, s, 0), (0, 0, -1), "iron", .012, caps=True)
        for i in range(7):
            y = -L + .12 + i * (2 * L - .24) / 6
            tee(b, (s * (W + .07), y, 1.85), (s * (W + .07), y, z1 - .02), .11, .07, "iron", .012, up=(s, 0, 0), caps=False)
            yy = y * (L - .55) / L
            tee(b, (s * (1.12 + .05), yy, z0), (s * (W + .06), y, 1.86), .11, .07, "iron", .012, up=(s, 0, -.6), caps=False)
            if i < 6:
                studs(b, [q for z in (1.93, z1 - .14) for q in line((s * W, y + .1, z), (s * W, y + .86, z), (s, 0, 0), .38)], .02)
        for i in range(4):
            x = -1.2 + .8 * i
            tee(b, (x, s * (L + .07), 1.85), (x, s * (L + .07), z1 - .02), .11, .07, "iron", .012, up=(0, s, 0), caps=False)
            tee(b, (x * .75, s * (L - .50), z0), (x, s * (L + .06), 1.86), .11, .07, "iron", .012, up=(0, s, -.9), caps=False)
    rng = random.Random(4)       # heap of ore
    nx, ny = 7, 11
    vs = []
    for i in range(nx):
        for j in range(ny):
            u, v = i / (nx - 1) * 2 - 1, j / (ny - 1) * 2 - 1
            h = .55 * (1 - abs(u) ** 2.2) * (1 - abs(v) ** 2.6) + (rng.uniform(-.13, .10) if abs(u) < 1 and abs(v) < 1 else 0)
            vs.append((u * (W - .02), v * (L - .02), z1 - .16 + h))
    b.add(vs, [[i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1] for i in range(nx - 1) for j in range(ny - 1)],
          "rust", smooth=60)
    pts = []
    for _ in range(60):
        u, v = rng.uniform(-.9, .9), rng.uniform(-.93, .93)
        pts.append((u * W, v * L, z1 - .17 + .55 * (1 - abs(u) ** 2.2) * (1 - abs(v) ** 2.6)))
    soft_rock(b, pts, .17, 5, "rust", glow="gun", glow_share=.25)
    for x0, x1, y in ((1.2, 1.2, 0),):                # brake lever
        b.tube([(1.22, -1.1, .80), (1.28, .6, .90), (1.30, 1.9, .98)], .018, segs=5, mat="iron")


# ---------------------------------------------------------------- locomotive
DR, DY = .90, (-1.90, .05, 2.0)        # driver radius and axles
CRK, PIN = .33, (20, 110)              # crank radius, crank angles left and right (quartered)
BZ, BR = 2.42, .74                     # boiler axis and radius
CYL = -3.05                            # middle of the cylinders


def pin(y, side):
    t = math.radians(PIN[0 if side > 0 else 1])
    return V((side * (G + .22), y - CRK * math.cos(t), DR + CRK * math.sin(t)))


def boiler_y(b, prof, mats, segs=20, smooth=35):
    """Lathe about the boiler axis; prof: (radius, y) from front to back."""
    with b.at(T(0, 0, BZ) @ R("X", -90)):
        b.lathe([(r, y) for r, y in prof], segs=segs, mats=mats, caps=(False, False), smooth=smooth)


def loco_body(b):
    # frames, running plate
    for s in (-1, 1):
        x = s * .60
        pts = [(-4.75, 1.18), (-4.75, .92), (-3.3, .80), (-2.75, .58), (2.9, .58), (4.35, .70), (4.35, 1.18)]
        for k in (-1, 1):
            sheet(b, facing((x + k * .018, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in pts][::-k]], "iron")
        for p, q in zip(pts, pts[1:] + pts[:1]):
            bar(b, (x, *p), (x, *q), .036, .012, "iron", caps=False)
        # running plate over the wheels with a valance
        for y0, y1, z in ((-4.7, -3.6, 1.24), (-3.6, 2.55, 1.86)):
            lo, hi = sorted((s * .55, s * 1.38))
            box(b, (lo, y0, z), (hi, y1, z + .025), "iron", axis=1)
            box(b, (s * 1.38 - .012, y0, z - .12), (s * 1.38 + .012, y1, z + .03), "green", axis=1)
        bar(b, (s * .97, -3.62, 1.24), (s * .97, -3.55, 1.88), .83, .02, "iron", up=(0, 1, 0))
        for i in range(3):       # steps to the cab
            box(b, (min(s * 1.0, s * 1.36), 4.0, .55 + .42 * i), (max(s * 1.0, s * 1.36), 4.26, .58 + .42 * i), "iron", axis=0)
        bar(b, (s * 1.02, 4.27, .5), (s * 1.02, 4.27, 1.45), .36, .02, "iron", up=(0, 1, 0)) if False else box(b, (min(s * .99, s * 1.02), 4.0, .5), (max(s * .99, s * 1.02), 4.26, 1.45), "iron", axis=2)
    for y in (-2.9, -.95, 1.0, 3.0):
        box(b, (-.6, y - .05, .75), (.6, y + .05, 1.1), "iron", axis=0)
    # front beam
    box(b, (-1.35, -4.80, .88), (1.35, -4.72, 1.26), "crimson", .01, axis=0)
    studs(b, [q for z in (.94, 1.20) for q in line((-1.3, -4.80, z), (1.3, -4.80, z), (0, -1, 0), .2)], .018)
    for x in (-.87, .87):
        buffer(b, (x, -4.80, 1.05), (0, -1, 0), .95)
    coupling(b, (0, -4.80, 1.05), -1)
    for s in (-1, 1):            # rail guards
        bar(b, (s * G, -4.55, .9), (s * G, -4.62, .12), .09, .025, "iron", up=(0, 1, 0))
    # boiler: smokebox, barrel lagged in green sheet with thin brass bands, firebox
    boiler_y(b, [(0, -3.66), (.58, -3.64), (.66, -3.58), (.70, -3.52), (.78, -3.50), (.78, -2.62), (.745, -2.60), (BR, -2.56), (BR, 1.55), (.80, 1.6), (.80, 2.62), (0, 2.62)],
             ["dark"] * 5 + ["iron", "green", "green", "green", "green", "iron"])
    for y, m in ((-3.47, "dark"), (-2.70, "dark"), (-2.58, "brass"), (-1.55, "brass"), (-.5, "brass"), (.55, "brass"), (1.55, "brass")):
        r = .78 if y < -2.6 else BR
        boiler_y(b, [(r - .002, y), (r + .009, y + .03), (r - .002, y + .06)], [m] * 2)
    with b.at(T(0, 0, BZ) @ R("X", 90)):             # smokebox door with dog bolts
        studs(b, [((.64 * math.cos(a), .64 * math.sin(a), 3.60), (0, 0, 1)) for a in (TAU * i / 14 for i in range(14))], .03, "steel", 6, 1)
        b.lathe([(.06, 3.64), (.06, 3.72), (.025, 3.73), (.025, 3.80), (0, 3.80)], segs=8, mat="steel", caps=(False, False))
        for a in (20, 110):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            bar(b, d * -.24 + Z * 3.76, d * .24 + Z * 3.76, .035, .025, "steel")
        for z in (-.33, .33):
            bar(b, (-.68, z, 3.64), (.30, z, 3.67), .07, .02, "dark", up=Z)
    with b.at(T(0, 0, BZ)):
        for y in (-3.44, -2.67):
            studs(b, [((.788 * math.cos(a), y + .0, .788 * math.sin(a)), (math.cos(a), 0, math.sin(a))) for a in (TAU * i / 34 for i in range(24))], .018)
    box(b, (-.50, -3.5, 1.2), (.50, -2.6, BZ - .5), "dark", axis=1)                 # saddle
    # chimney, domes, safety valves, whistle
    with b.at(T(0, -3.06, BZ + .70)):
        b.lathe([(.36, .0), (.27, .10), (.215, .22), (.205, .60), (.225, .92), (.235, .93), (.30, .96), (.315, 1.02), (.29, 1.07), (.22, 1.08), (.18, .9), (0, .6)], segs=13,
                mats=["dark"] * 5 + ["copper"] * 4 + ["dark", "dark"], caps=(False, False), smooth=35)
    with b.at(T(0, -.95, BZ + BR - .06)):
        b.lathe([(.42, .0), (.34, .08), (.32, .18), (.32, .40), (.34, .41), (.34, .45), (.31, .47), (.27, .60), (.17, .70), (0, .74)], segs=14, mats=["green"] * 3 + ["brass"] * 6, caps=(False, False), smooth=35)
    with b.at(T(0, 1.15, BZ + BR - .06)):
        b.lathe([(.30, 0), (.22, .07), (.21, .22), (.22, .24), (.20, .30), (.11, .40), (0, .42)], segs=11, mats=["green"] * 2 + ["brass"] * 4, caps=(False, False), smooth=35)
    for x in (-.09, .09):
        with b.at(T(x, 1.95, BZ + .78)):
            b.lathe([(.07, 0), (.07, .06), (.045, .08), (.045, .34), (.06, .35), (.06, .40), (.02, .42), (.02, .48)], segs=6, mat="brass", caps=(False, True), smooth=30)
    bar(b, (-.16, 1.95, BZ + 1.22), (.16, 1.95, BZ + 1.22), .03, .025, "steel")
    b.tube([(.35, 2.35, BZ + .70), (.35, 2.35, BZ + .98)], .02, segs=6, mat="brass")
    b.cyl((.35, 2.35, BZ + .98), (.35, 2.35, BZ + 1.14), .045, segs=8, mat="brass", bevel=0)
    # pipes and hand rails along the boiler
    for s in (-1, 1):
        x = s * .80
        b.tube([(s * .62, -3.5, BZ + .55), (s * .66, 2.5, BZ + .55)], .020, segs=5, mat="steel", caps=(True, True))
        for y in (-3.3, -1.6, .1, 1.8):
            b.cyl((s * .52, y, BZ + .52), (s * .645, y, BZ + .55), .016, segs=5, mat="steel", bevel=0)
        b.tube([(s * .78, 1.9, BZ - .18), (s * .80, -1.3, BZ - .18), (s * .84, -1.75, BZ - .32), (s * .92, -1.8, 1.9)], .028, segs=6, mat="copper", caps=(False, False))
        b.tube([(s * .80, 2.3, BZ - .32), (s * .82, -.4, BZ - .34), (s * .90, -.6, 1.9)], .022, segs=6, mat="copper", caps=(False, False))
        # cylinders with slide bars and steam chest
        b.cyl((s * 1.12, CYL - .36, DR + .02), (s * 1.12, CYL + .36, DR + .02), .30, segs=14, mat="green", bevel=0)
        for y in (-.38, .33):
            b.cyl((s * 1.12, CYL + y, DR + .02), (s * 1.12, CYL + y + .05, DR + .02), .325, segs=14, mat="iron", bevel=0)
        with b.at(facing((s * 1.12, CYL - .38, DR + .02), (0, -1, 0))):
            b.lathe([(.27, 0), (.25, .04), (.08, .06), (.08, .12), (0, .12)], segs=14, mat="steel", caps=(False, False), smooth=30)
            studs(b, [((.295 * math.cos(a), .295 * math.sin(a), 0), (0, 0, 1)) for a in (TAU * i / 12 for i in range(12))], .018, "steel", 5, 1)
        box(b, (min(s * .62, s * 1.26), CYL - .33, DR + .30), (max(s * .62, s * 1.26), CYL + .33, DR + .62), "iron", .012, axis=1)
        for z in (-.115, .115):
            box(b, (s * 1.12 - .035, CYL + .38, DR + .02 + z - .018), (s * 1.12 + .035, CYL + 1.28, DR + .02 + z + .018), "steel", axis=1)
        box(b, (min(s * .62, s * 1.16), CYL + 1.26, DR - .22), (max(s * .62, s * 1.16), CYL + 1.31, DR + .55), "iron", axis=0)
        # springs over the drivers, sand pipes
        for y in DY:
            leaf_spring(b, s * .68, y, 1.52, .9, 2, .07)
        b.tube([(s * .5, -1.0, 1.9), (s * G, -1.05, 1.2), (s * G, -.98, .2)], .018, segs=5, mat="iron", caps=(False, False))
        # splasher-high lubricator and steps
        box(b, (min(s * 1.0, s * 1.3), -2.55, 1.885), (max(s * 1.0, s * 1.3), -2.25, 2.08), "iron", .01, axis=1)
        for q in ((s * 1.05, 2.35, 0), ):
            box(b, (min(s * .70, s * 1.36), 1.45, 1.885), (max(s * .70, s * 1.36), 2.5, 2.25), "green", .012, axis=1)
    b.tube([(-.28, -3.66, 1.75), (-.28, -4.45, 1.75), (-.28, -4.45, 1.27)], .018, segs=5, mat="steel", caps=(False, False))
    # ash pan and trailing frame
    box(b, (-.55, 2.2, .78), (.55, 3.3, 1.7), "iron", axis=1)
    # cab: sheet walls with window openings, roof on ribs
    y0, y1, w, z0, zr = 2.55, 4.3, 1.42, 1.86, 3.72
    for s in (-1, 1):
        for k in (-1, 1):
            with b.at(facing((s * w + k * s * .010, 0, 0), (k * s, 0, 0))):
                f = k * s
                xs = sorted([f * y0, f * (y0 + .28), f * (y0 + .86), f * (y1 - .55), f * y1])
                skip = {(1, 1)} if f > 0 else {(2, 1)}
                top = {(3, 1)} if f > 0 else {(0, 1)}
                sheet(b, T(0, 0, 0), cells(xs, [z0 - .5, z0 + .92, z0 + 1.55, zr], skip | top), "green")
        with b.at(T(s * w, (y0 + .28 + y0 + .86) / 2, 0) @ R("Z", 90)):
            glazing(b, [-.29, 0, .29], [z0 + .92, z0 + 1.55], 0, "glass", 0, 0, 3)
        b.tube([(s * (w + .03), y1 - .02, z0 - .4), (s * (w + .03), y1 - .02, z0 + .95)], .016, segs=5, mat="steel", caps=(False, False))
        for z in (z0 - .5, z0 + .90):
            box(b, (s * w - .025, y0, z), (s * w + .025, y1, z + .02), "brass", axis=1)
        box(b, (s * w - .02, y1 - .03, z0 - .5), (s * w + .02, y1 + .01, zr), "green", axis=2)
    for k in (-1, 1):            # front wall around the firebox
        with b.at(facing((0, y0 + k * .01, 0), (0, k, 0))):
            sheet(b, T(0, 0, 0), cells([-w, -1.28, -.82, .82, 1.28, w], [z0 - .5, z0 + 1.0, z0 + 1.55, zr], {(1, 1), (3, 1), (2, 0)}), "green")
    for s in (-1, 1):
        with b.at(T(s * 1.05, y0, 0)):
            glazing(b, [-.23, .23], [z0 + 1.0, z0 + 1.55], 0, "glass", 0, 0, 3)
    box(b, (-w, y0, z0 - .52), (w, y1 + .1, z0 - .46), "wood", axis=0)
    # back head of the boiler
    with b.at(facing((0, 2.63, BZ - .1), (0, 1, 0))):
        b.lathe([(.68, 0), (.66, .04), (0, .04)], segs=18, mat="dark", caps=(False, False))
        b.lathe([(.20, .04), (.20, .09), (.17, .10), (0, .10)], segs=10, mat="iron", caps=(False, False))
        for x, y, r0 in ((-.25, .42, .09), (.25, .42, .09), (0, .50, .07)):
            with b.at(T(x, y, .04)):
                b.lathe([(r0, 0), (r0, .05), (r0 * .85, .055), (r0 * .8, .045), (0, .045)], segs=8, mats=["brass"] * 3 + ["bone"], caps=(False, False))
        b.tube([(-.35, .18, .05), (-.35, .18, .16), (.1, .22, .16)], .016, segs=5, mat="steel")
    n = 8
    for k, h in ((1, 0), (-1, -.02)):
        arcp = [(1.62 * math.sin(a), zr + .0 + .30 * (math.cos(a) - math.cos(1.0)) / (1 - math.cos(1.0)) + h) for a in linspace(-1.0, 1.0, n + 1)]
        arcp = [(x / math.sin(1.0), z) for x, z in arcp]
        vs = [(x, y, z) for y in (y0 - .18, y1 + .55) for x, z in arcp]
        b.add(vs, [[i, i + 1, n + 2 + i, n + 1 + i][::k] for i in range(n)], "dark", smooth=60)
        if k > 0:
            for y in (y0 - .18, y1 + .5):
                for i in range(n):
                    bar(b, (arcp[i][0], y, arcp[i][1]), (arcp[i + 1][0], y, arcp[i + 1][1]), .035, .03, "dark", caps=False)
            polys = [[(arcp[i][0], zr - .02), (arcp[i + 1][0], zr - .02), (arcp[i + 1][0], arcp[i + 1][1]), (arcp[i][0], arcp[i][1])] for i in range(n)]
            sheet(b, facing((0, y0 - .02, 0), (0, -1, 0)), polys, "green")
            sheet(b, facing((0, y0 + .02, 0), (0, 1, 0)), [[(-x, z) for x, z in q][::-1] for q in polys], "green")
    b.cyl((0, 3.3, zr + .28), (0, 3.3, zr + .40), .10, segs=10, mat="iron", bevel=0)
    lantern(b, (0, -3.58, BZ + .82), .42, False, "brass")


def rods(side):
    """Coupling rod on the three drivers, as one piece with its bushes."""
    def fn(b):
        x = side * (G + .17)
        ps = [pin(y, side) for y in DY]
        for p, q in zip(ps, ps[1:]):
            bar(b, (x, p.y, p.z), (x, q.y, q.z), .045, .10, "steel", .01)
        for p in ps:
            b.cyl((x - .035, p.y, p.z), (x + .035, p.y, p.z), .095, segs=10, mat="steel", bevel=0)
            b.cyl((x + side * .035, p.y, p.z), (x + side * .05, p.y, p.z), .05, segs=8, mat="brass", bevel=0)
    return fn


def cross_y(side):
    p = pin(DY[1], side)
    return p.y - math.sqrt(2.05 ** 2 - (p.z - DR - .02) ** 2)


def main_rod(side):
    def fn(b):
        p = pin(DY[1], side)
        x = side * (G + .25)
        q = V((x, cross_y(side), DR + .02))
        bar(b, q, (x, p.y, p.z), .05, .11, "steel", .01)
        b.cyl((x - .035, p.y, p.z), (x + .035, p.y, p.z), .12, segs=10, mat="steel", bevel=0)
        b.cyl((x - .035, q.y, q.z), (x + .035, q.y, q.z), .08, segs=10, mat="steel", bevel=0)
        b.cyl((x + side * .03, p.y, p.z), (x + side * .06, p.y, p.z), .055, segs=8, mat="brass", bevel=0)
    return fn


def crosshead(side):
    def fn(b):
        y, x, z = cross_y(side), side * 1.12, DR + .02
        box(b, (x - .06, y - .13, z - .095), (x + .06, y + .13, z + .095), "steel", .01, axis=1)
        b.cyl((x, CYL + .30, z), (x, y, z), .035, segs=8, mat="steel", bevel=0)
        b.cyl((min(x, side * (G + .22)), y, z), (max(x, side * (G + .22)), y, z), .045, segs=8, mat="steel", bevel=0)
    return fn


def loco():
    n = {"body": Node(keep(loco_body, False)), "glass": Node(keep(loco_body, True), material="window_glass")}
    n["axle_1"] = Node(wheelset(-3.95, .48, "spoke", spokes=9, centre="green", segs=12), pivot=(0, -3.95, .48))
    for i, y in enumerate(DY):
        n[f"axle_{i + 2}"] = Node(wheelset(y, DR, "spoke", spokes=12, crank=CRK, pins=PIN, centre="green", segs=18), pivot=(0, y, DR))
    n["axle_5"] = Node(wheelset(3.55, .48, "spoke", spokes=9, centre="green", segs=12), pivot=(0, 3.55, .48))
    for s, k in ((1, "l"), (-1, "r")):
        n["rod_" + k] = Node(rods(s), pivot=tuple(pin(DY[1], s)))
        n["main_" + k] = Node(main_rod(s), pivot=tuple(pin(DY[1], s)))
        n["cross_" + k] = Node(crosshead(s), pivot=(s * 1.12, cross_y(s), DR + .02))
    n["coupling_front"] = Node(None, pivot=(0, -5.1, 1.05))
    n["coupling_rear"] = Node(None, pivot=(0, 4.9, 1.05))
    return n


def tender_body(b):
    L, w, z0, z1 = 2.1, 1.38, 1.22, 2.45
    for s in (-1, 1):
        x = s * 1.02
        pts = [(-L, 1.15), (-L, .80), (-1.55, .62), (1.55, .62), (L, .80), (L, 1.15)]
        for k in (-1, 1):
            sheet(b, facing((x + k * .014, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in pts][::-k]], "iron")
        for p, q in zip(pts, pts[1:]):
            bar(b, (x, *p), (x, *q), .028, .012, "iron", caps=False)
        for y in (-1.15, 1.15):
            axlebox(b, s * 1.03, y, .50, s)
            leaf_spring(b, s * 1.11, y, .88, 1.0)
        box(b, (min(s * 1.3, s * 1.42), -L, z0 - .1), (max(s * 1.3, s * 1.42), L, z0), "iron", axis=1)
        # tank side with a flared top edge
        prof = [(w, z0), (w, z1 - .12), (w + .03, z1 - .04), (w + .11, z1 + .02)]
        for k, d in ((1, 0), (-1, -.012)):
            vs = [(s * (x0 + d), y, z) for y in (-L + .1, L) for x0, z in prof]
            fs = [[i, 4 + i, 5 + i, 1 + i] for i in range(3)]
            b.add(vs, [f[::s * k] for f in fs], "green", smooth=40)
        b.tube([(s * (w + .11), -L + .1, z1 + .02), (s * (w + .11), L, z1 + .02)], .018, segs=5, mat="brass")
        studs(b, [q for z in (z0 + .06, z1 - .16) for q in line((s * w, -L + .1, z), (s * w, L, z), (s, 0, 0), .38)]
              + [q for y in (-L + .16, 0, L - .06) for q in line((s * w, y, z0 + .1), (s * w, y, z1 - .2), (s, 0, 0), .38)], .016)
    box(b, (-1.42, -L, z0 - .12), (1.42, L, z0), "iron", axis=0)
    for y, s in ((L, 1), (-L + .1, -1)):
        sheet(b, facing((0, y, 0), (0, s, 0)), [[(-w, z0), (w, z0), (w, z1 - .05 if s > 0 else 2.0), (-w, z1 - .05 if s > 0 else 2.0)]], "green")
        sheet(b, facing((0, y - s * .012, 0), (0, -s, 0)), [[(-w, z0), (w, z0), (w, z1 - .05 if s > 0 else 2.0), (-w, z1 - .05 if s > 0 else 2.0)]], "iron")
    box(b, (-1.35, L, .88), (1.35, L + .08, 1.24), "crimson", .01, axis=0)
    for x in (-.87, .87):
        buffer(b, (x, L + .08, 1.05), (0, 1, 0), .95)
    coupling(b, (0, L + .08, 1.05), 1)
    for x in (-.5, .5):          # back ladder
        box(b, (x - .02, L + .01, z0), (x + .02, L + .05, z1 + .25), "iron", axis=2)
    for i in range(4):
        b.tube([(-.5, L + .03, z0 + .25 + .3 * i), (.5, L + .03, z0 + .25 + .3 * i)], .012, segs=4, mat="steel", caps=(False, False))
    rng = random.Random(9)       # coal: heightfield with lumps
    nx, ny = 7, 9

    def hgt(u, v):
        return z1 - .22 + .62 * max(0, 1 - abs(u) ** 2.3) * max(0, 1 - abs(v - .08) ** 2.4)
    vs = [(u * (w - .01), v * (L - .1) + .05, hgt(u, v) + (rng.uniform(-.05, .05) if abs(u) < 1 and abs(v) < 1 else 0)) for u in linspace(-1, 1, nx) for v in linspace(-1, 1, ny)]
    b.add(vs, [[i * ny + j, (i + 1) * ny + j, (i + 1) * ny + j + 1, i * ny + j + 1] for i in range(nx - 1) for j in range(ny - 1)], "dark", smooth=10)
    pts = []
    for _ in range(26):
        u, v = rng.uniform(-.93, .93), rng.uniform(-.93, .95)
        pts.append((u * w, v * (L - .1) + .05, hgt(u, v)))
    soft_rock(b, pts, .12, 2, "dark")


def tender():
    n = {"body": Node(tender_body)}
    for i, y in enumerate((-1.15, 1.15)):
        n[f"axle_{i + 1}"] = Node(wheelset(y, .50, "spoke", spokes=10, centre="green", segs=12), pivot=(0, y, .50))
    n["coupling_front"] = Node(None, pivot=(0, -2.3, 1.05))
    n["coupling_rear"] = Node(None, pivot=(0, 2.5, 1.05))
    return n


def flat():
    n = {"body": Node(flat_body)}
    k = 1
    for name, y in (("bogie_1", -4.1), ("bogie_2", 4.1)):
        n[name] = Node(bogie(y), pivot=(0, y, .46))
        for d in (-.88, .88):
            n[f"axle_{k}"] = Node(wheelset(y + d, .46, segs=12), pivot=(0, y + d, .46), parent=name)
            k += 1
    n["coupling_front"] = Node(None, pivot=(0, -6.3, DECK - .25))
    n["coupling_rear"] = Node(None, pivot=(0, 6.3, DECK - .25))
    return n


def ore():
    n = {"body": Node(ore_body)}
    for i, y in enumerate((-1.55, 1.55)):
        n[f"axle_{i + 1}"] = Node(wheelset(y, .46, segs=12), pivot=(0, y, .46))
    n["coupling_front"] = Node(None, pivot=(0, -3.4, 1.0))
    n["coupling_rear"] = Node(None, pivot=(0, 3.4, 1.0))
    return n


CX, CY = CR - CR * math.cos(CA), CR * math.sin(CA)
ASSETS = {
    "rail_straight": Asset(nodes=track(*line_pts(8), line_pts(8, 8), 8), size=(None, 8, None), ao=.3),
    "rail_curve": Asset(nodes=track(*arc(10), arc(8), CR * CA, end=Node(None, pivot=(CX, CY, 0), turn=(0, 0, -30))), ao=.3),
    "rail_buffer": Asset(build=buffer_stop, ao=.3),
    "rail_switch_stand": Asset(nodes={"stand": Node(stand), "lever": Node(stand_lever, pivot=(0, 0, .42))}, ao=.2),
    "wagon_flat": Asset(nodes=flat(), size=(None, 12.9, None), ao=.4),
    "wagon_ore": Asset(nodes=ore(), ao=.4),
    "locomotive": Asset(nodes=loco(), size=(None, None, 4.2), ao=.4),
    "tender": Asset(nodes=tender(), ao=.4),
}
works(ASSETS, ("wagon_flat", "wagon_ore", "locomotive", "tender", "lever"))
