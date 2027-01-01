"""M2-STACKS: ten background pieces of the works, 5-40 m. Budget 15000 triangles together.

Run: blender/run.sh blender/build_assets.py -- mission2/stacks [name ...]
Origin: middle of the footprint on the ground. The pipe bridge runs along X and chains every 16 m.
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, arch, around, band, bar, box, cells, channel, facing, flange, glazing, ibeam, keep, ladder, line,
                   linspace, sheet, soft_rock, studs, works)


def lathe(b, prof, mat, n=16, mats=None, smooth=35, caps=(False, False)):
    b.lathe(prof, segs=n, mat=mat, mats=mats, caps=caps, smooth=smooth)


# ---------------------------------------------------------------- brick chimneys
def chimney(H, r0, r1, sq=None):
    """Tapered brick shaft on a square pedestal, corbelled head with a stone lip."""
    sq = sq or r0 * 2.5
    hp = H * .16

    def brick(b):
        h = sq / 2
        for k, z0, z1, m in ((h + .25, 0, .7, "limestone"), (h, .7, hp, "brick"), (h + .15, hp, hp + .35, "limestone")):
            box(b, (-k, -k, z0), (k, k, z1), m, axis=2)
        zs = linspace(hp + .35, H - 2.2, 6)
        prof = [(r0 + (r1 - r0) * i / 5, z) for i, z in enumerate(zs)]
        prof += [(r1 + .10, H - 2.1), (r1 + .10, H - 1.8), (r1 + .24, H - 1.6), (r1 + .24, H - .9), (r1 + .36, H - .75), (r1 + .36, H - .35), (r1 + .30, H), (r1 - .30, H), (r1 - .32, H - 1.6), (0, H - 1.6)]
        lathe(b, prof, "brick", 16, ["brick"] * 11 + ["limestone"] * 2 + ["brick", "core"])
        for s in (-1, 1):        # blind arch in the pedestal
            sheet(b, facing((0, s * (h + .004), 0), (0, s, 0)), [arch(sq * .42, 1.0, hp * .55, n=6)], "terracotta")

    def iron(b):
        for i in range(1, 6):
            z = hp + 1.2 + (H - hp - 4.2) * i / 6
            r = r0 + (r1 - r0) * (z - hp - .35) / (H - 2.55 - hp)
            band(b, r + .005, z, .12, .02, 16, "iron")
        n = 6
        for i in range(n):       # climbing irons as a ladder that leans with the shaft
            z0, z1 = hp + .4 + (H - 2.6 - hp) * i / n, hp + .4 + (H - 2.6 - hp) * (i + 1) / n
            a, c = (r0 + (r1 - r0) * (z - hp - .35) / (H - 2.55 - hp) + .18 for z in (z0, z1))
            ladder(b, (0, -a, z0), (0, -c, z1), .42, 1.0)
        b.cyl((r1 - .1, 0, H - .2), (r1 - .1, 0, H + 2.0), .03, segs=4, mat="steel", bevel=0)
    return {"brick": Node(brick, material="env.works_brick"), "iron": Node(iron)}


def iron_stack(b):
    """Guyed stack of riveted plate, 18 m."""
    H, r = 18.0, .62
    box(b, (-1.1, -1.1, 0), (1.1, 1.1, .5), "gun", axis=0)
    lathe(b, [(1.0, .5), (.95, .62), (r + .05, 1.7), (r, 1.9), (r, H - .5), (r + .12, H - .35), (r + .12, H), (r - .05, H), (r - .05, H - 2), (0, H - 2)], "iron", 14, ["iron"] * 7 + ["dark"] * 2)
    for i in range(1, 6):
        z = 1.9 + (H - 2.6) * i / 6
        band(b, r, z, .12, .014, 14)
        studs(b, around(r + .014, z + .06, 14), .03)
    for i in range(3):
        a = TAU * i / 3 + .5
        d = V((math.cos(a), math.sin(a), 0))
        b.tube([d * r + Z * 12.9, d * 8.2 + Z * .15], .02, segs=3, mat="steel", caps=(False, False))
        box(b, d * 8.2 - V((.3, .3, 0)), d * 8.2 + V((.3, .3, .35)), "gun")


# ---------------------------------------------------------------- vessels
def hot_stove():
    """Cowper stove, 20 m: domed, lagged with riveted plate, gallery below the dome."""
    def iron(b):
        r = 2.7
        prof = [(r, .8), (r, 16.2)] + [(r * math.cos(t), 16.2 + 3.1 * math.sin(t)) for t in linspace(.3, 1.35, 4)] + [(.45, 19.3), (.45, 19.9), (.6, 19.92), (.6, 20.05), (0, 20.1)]
        lathe(b, prof, "iron", 20)
        for i in range(1, 7):
            z = .8 + 15.4 * i / 7
            band(b, r, z, .14, .014, 20)
            if i % 2:
                studs(b, around(r + .014, z + .07, 24), .03)
        for a in (.3, 2.4, 4.5):
            studs(b, line((r * math.cos(a), r * math.sin(a), 1.1), (r * math.cos(a), r * math.sin(a), 16), (math.cos(a), math.sin(a), 0), .9), .03)
        for i in range(16):
            p, c = TAU * i / 16, TAU * (i + 1) / 16
            vs = [V((q * math.cos(a), q * math.sin(a), 15.6)) for a in (p, c) for q in (r, r + .95)]
            b.add(vs + [v - Z * .05 for v in vs], [[0, 1, 3, 2], [6, 7, 5, 4], [5, 7, 3, 1]], "gun")
            b.tube([vs[1] + Z * 1.05, vs[3] + Z * 1.05], .022, segs=3, mat="steel", caps=(False, False))
            b.tube([vs[1], vs[1] + Z * 1.05], .022, segs=3, mat="iron", caps=(False, False))
            if i % 4 == 1:
                bar(b, vs[1] - Z * .05, V((r * math.cos(p), r * math.sin(p), 14.7)), .07, .07, caps=False)
        ladder(b, (0, -r - .2, .8), (0, -r - .2, 15.6), .5, .8)
        for z, y in ((2.6, 1), (4.95, 1)):
            b.tube([(-r + .1, 0, z), (-r - 1.4, 0, z)], .42, segs=12, mat="iron", caps=(False, False))
            flange(b, (-r - 1.4, 0, z), (1, 0, 0), .42, "iron", 12, .1, 10)

    def base(b):
        lathe(b, [(3.2, 0), (3.2, .5), (3.0, .6), (3.0, .8), (0, .8)], "limestone", 16, ["limestone"] * 3 + ["ashlar"])
    return {"base": Node(base, material="env.works_brick"), "iron": Node(iron)}


def bunker(b):
    """Ore bunker on a braced frame, 14 m: wagons pass below its hopper."""
    w, z0, z1, H = 2.6, 6.2, 8.6, 13.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            ibeam(b, (sx * w, sy * w, 0), (sx * w, sy * w, z1), .3, .3, "iron", .024, up=(0, 1, 0), caps=False)
            box(b, (sx * w - .4, sy * w - .4, 0), (sx * w + .4, sy * w + .4, .25), "gun", axis=0)
    for s in range(4):
        with b.at(R("Z", 90 * s)):
            channel(b, (-w, -w, 5.7), (w, -w, 5.7), .1, .3, "iron", .018, out=(0, -1, 0), caps=False)
            if s % 2:
                for p, q_ in (((-w, .4), (w, 5.5)), ((w, .4), (-w, 5.5))):
                    ang(b, (p[0], -w, p[1]), (q_[0], -w, q_[1]), .12, Z, (0, 1, 0), "iron", .014)
            e = w + .15
            b.add([(-.5, -.5, z0), (.5, -.5, z0), (e, -e, z1), (-e, -e, z1), (e, -e, H), (-e, -e, H)], [[0, 1, 2, 3], [3, 2, 4, 5]], "iron", smooth=10)
            b.add([(-e + .05, -e + .05, H), (e - .05, -e + .05, H), (e - .05, -e + .05, H - 1.2), (-e + .05, -e + .05, H - 1.2)], [[0, 1, 2, 3]], "rust")
            for z in (z1, (z1 + H) / 2, H):
                ang(b, (-e, -e, z), (e, -e, z), .14, (0, -1, 0), (0, 0, -1), "iron", .016, caps=True)
            for i in range(5):
                x = -e + .2 + i * (2 * e - .4) / 4
                bar(b, (x, -e - .05, z1), (x, -e - .05, H), .10, .10, caps=False)
                if i < 4:
                    studs(b, line((x + .2, -e, z1 + .25), (x + 1.1, -e, z1 + .25), (0, -1, 0), .3) + line((x + .2, -e, H - .3), (x + 1.1, -e, H - .3), (0, -1, 0), .3), .03)
    b.cyl((0, 0, z0 - .9), (0, 0, z0), .45, .5, segs=10, mat="iron", bevel=0)
    bar(b, (.4, 0, z0 - .6), (1.5, 0, z0 - .9), .06, .06, "steel")
    sheet(b, T(0, 0, H - .6), cells(linspace(-e, e, 4), linspace(-e, e, 4)), "rust")
    soft_rock(b, [(x * 1.1 - 1.6, y * 1.1 - 1.6, H - .5) for x in range(4) for y in range(4)], .6, 3, "rust")
    ladder(b, (-w - .5, 1.2, 0), (-w - .5, 1.2, H), .5, .6, out=(-1, 0, 0))


def water_tower(b):
    """Cast-iron tank on a lattice tower, 12 m."""
    zt, h = 8.2, 3.0
    for i in range(4):
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i]
        tx, ty = ((-1, -1), (1, -1), (1, 1), (-1, 1))[(i + 1) % 4]
        p, c = V((sx * 2.3, sy * 2.3, 0)), V((sx * 1.7, sy * 1.7, zt))
        u, v = V((tx * 2.3, ty * 2.3, 0)), V((tx * 1.7, ty * 1.7, zt))
        ang(b, p, c, .22, (-sx, 0, 0), (0, -sy, 0), "iron", .024)
        box(b, p - V((.35, .35, 0)), p + V((.35, .35, .3)), "gun")
        for t0, t1 in ((.03, .36), (.36, .68), (.68, 1)):
            n = (p + u).normalized()
            ang(b, p.lerp(c, t0), u.lerp(v, t1), .11, Z, -n, "iron", .012)
            ang(b, u.lerp(v, t0) - n * .03, p.lerp(c, t1) - n * .03, .11, Z, -n, "iron", .012)
            ang(b, p.lerp(c, t1), u.lerp(v, t1), .13, -Z, -n, "iron", .014)
    for y in (-1.5, -.5, .5, 1.5):
        ibeam(b, (-2.3, y, zt + .12), (2.3, y, zt + .12), .14, .24, "iron", .016)
    r = 2.25
    lathe(b, [(0, zt + .24), (r, zt + .24), (r, zt + h), (r + .09, zt + h), (r + .09, zt + h + .05), (r - .03, zt + h + .05)], "iron", 20)
    lathe(b, [(r + .25, zt + h + .02), (r + .25, zt + h + .07), (.25, 12.1), (.2, 12.5), (0, 12.6)], "iron", 20, caps=(True, False))
    for z in (zt + .3, zt + 1.55, zt + h - .2):
        band(b, r, z, .11, .016, 20)
        studs(b, around(r + .016, z + .05, 20), .03)
    b.tube([(0, 0, zt + .3), (0, 0, 0)], .16, segs=8, mat="iron", caps=(False, False))
    ladder(b, (r + .2, 0, 0), (r + .2, 0, zt + h), .45, .6, out=(1, 0, 0))


# ---------------------------------------------------------------- pipes and sheds
def pipe_bridge(b):
    """16 m of pipe bridge with three mains, clear height 7 m; the trestle stands in the middle of each half."""
    z = 7.4
    for x in (-4, 4):
        for s in (-1, 1):
            ibeam(b, (x, s * 1.9, 0), (x, s * 1.3, z - .2), .2, .22, "iron", .018, up=(1, 0, 0), caps=False)
            box(b, (x - .3, s * 1.9 - .3, 0), (x + .3, s * 1.9 + .3, .25), "gun")
            ang(b, (x, -s * 1.85, .7), (x + s * .03, s * 1.35, z - .6), .1, Z, (s, 0, 0), "iron", .012)
        ibeam(b, (x, -1.7, z - .1), (x, 1.7, z - .1), .16, .22, "iron", .016)
    for s in (-1, 1):            # light lattice girders
        y = s * 1.3
        for zz, c in ((z + .07, Z), (z + 1.3, -Z)):
            ang(b, (-8, y, zz), (8, y, zz), .12, (0, -s, 0), c, "iron", .014)
        for i in range(8):
            x = -8 + 2 * i
            p, c = ((x, z + .1), (x + 2, z + 1.28)) if i % 2 == 0 else ((x, z + 1.28), (x + 2, z + .1))
            bar(b, (p[0], y, p[1]), (c[0], y, c[1]), .07, .07, caps=False)
            bar(b, (x + 1, y, z + .1), (x + 1, y, z + 1.28), .06, .06, caps=False)
    for i in range(8):
        bar(b, (-7 + 2 * i, -1.3, z + .1), (-7 + 2 * i, 1.3, z + .1), .1, .1, caps=False)
    for y, r, m in ((-.72, .42, "iron"), (.22, .30, "iron"), (.85, .16, "copper")):
        zz = z + .16 + r
        b.tube([(-8, y, zz), (8, y, zz)], r, segs=12 if r > .2 else 8, mat=m, caps=(False, False))
        for x in (-7.95, 0, 7.95):
            flange(b, (x, y, zz), (1, 0, 0), r, "iron", 12 if r > .2 else 8, .1, 8 if r > .2 else 0)


def shed_walls(b):
    """Brick store, 12 x 8 m, 7 m to the ridge."""
    a, d, h, t = 6.0, 4.0, 4.6, .36
    for s in (-1, 1):
        ops = [(x, 1.3, 1.3, 2.7, .5, 6) for x in (-4, 0, 4)]
        from foundry import face_polys, on_face, reveal, voussoirs
        if s < 0:
            ops[1] = (0, 3.0, 0, 3.0, .7, 8)
        for k, y in ((s, s * d), (-s, s * (d - t))):
            for (x0, x1), op in zip(((-a, -2), (-2, 2), (2, a)), ops):
                on_face(b, y, k, face_polys(x0, x1, 0, h, [op]), "brick")
        for op in ops:
            reveal(b, arch(*op[1:5], op[5], op[0]), *sorted((s * d, s * (d - t))))
            voussoirs(b, op, s * d, s, .25)
        for k, x in ((s, s * a), (-s, s * (a - t))):
            sheet(b, facing((x, 0, 0), (k, 0, 0)), [[(-d, 0), (d, 0), (d, h), (0, h + 2.2), (-d, h)]], "brick")
        box(b, (-a - .06, s * d - .12, 0), (-1.6 if s < 0 else a + .06, s * d + .06, .5), "limestone", axis=0)
        if s < 0:
            box(b, (1.6, s * d - .12, 0), (a + .06, s * d + .06, .5), "limestone", axis=0)


def shed_iron(b):
    a, d, h = 6.0, 4.0, 4.6
    for s in (-1, 1):
        p, q_ = V((0, s * (d + .5), h - .2)), V((0, 0, h + 2.28))
        up = V((0, s * (q_.z - p.z), d + .5)).normalized()
        for i in range(8):
            x = -5.6 + 1.6 * i
            bar(b, p + X * x, q_ + X * x, 1.6, .05, "iron", up=up)
        for i in range(9):
            x = -6.38 + 1.595 * i
            bar(b, p + X * x + up * .05, q_ + X * x + up * .05, .04, .05, "iron", up=up, caps=False)
        for x in (-4, 0, 4):
            if s > 0 or x:
                with b.at(T(0, s * (d - .18), 0)):
                    glazing(b, linspace(x - .65, x + .65, 4), linspace(1.3, 2.7, 4), 0, "glass", seed=int(x) + 9)
                    sheet(b, facing((0, 0, 0), (0, -1, 0)), [arch(1.3, 2.7, 2.7, .5, 6, x)], "glass")
    b.tube([(-6.4, 0, h + 2.3), (6.4, 0, h + 2.3)], .07, segs=6, mat="iron")
    for s in (-1, 1):            # plank doors, one ajar
        with b.at(T(s * 1.5, -4.02, 0), R("Z", 62 if s > 0 else 0)):
            for i in range(6):
                lo, hi = sorted((-s * (.03 + .245 * i), -s * (.265 + .245 * i)))
                box(b, (lo, -.04, .05), (hi, .02, 2.95 + .12 * i), "wood", axis=2)
            for z in (.6, 2.3):
                lo, hi = sorted((0, -s * 1.3))
                box(b, (lo, -.06, z), (hi, -.035, z + .1), "iron", axis=0)


def coal_shed(b):
    """Open shed, 16 x 8 m, iron posts, sheet roof, oak bays with coal."""
    L, d, h = 8.0, 3.6, 5.2
    for x in linspace(-L + .3, L - .3, 5):
        for s in (-1, 1):
            ibeam(b, (x, s * d, 0), (x, s * d, h), .18, .2, "iron", .016, up=(0, 1, 0), caps=False)
            bar(b, (x, s * d, h - 1.1), (x, s * (d - 1.1), h), .08, .08, caps=False)
            bar(b, (x, s * (d + .8), h + .02), (x, 0, h + 1.72), .10, .14, caps=True)
            bar(b, (x, s * 1.8, h), (x, 0, h + 1.6), .05, .05, caps=False)
        bar(b, (x, -d, h), (x, d, h), .09, .14, caps=False)
    for s in (-1, 1):
        p, q_ = V((0, s * (d + .9), h + .1)), V((0, 0, h + 1.86))
        up = V((0, s * (q_.z - p.z), d + .9)).normalized()
        for i in range(10):
            x = -7.38 + 1.64 * i
            bar(b, p + X * x, q_ + X * x, 1.64, .04, "rust" if i in (3, 8) and s > 0 else "iron", up=up)
            bar(b, p + X * (x + .8) + up * .04, q_ + X * (x + .8) + up * .04, .04, .05, up=up, caps=False)
    for i in range(5):           # bay walls of old sleepers
        z = .14 + .27 * i
        box(b, (-L + .2, d - .28, z - .13), (L - .2, d - .12, z + .13), "wood", axis=0)
        for x in (-3.85, 3.85):
            box(b, (x - .08, -d + .8, z - .13), (x + .08, d - .2, z + .13), "wood", axis=1)
    import random
    rng = random.Random(2)
    pts = []
    for cx in (-5.8, 0, 5.8):
        w = 1.7 if cx else 3.5
        g = [[(cx + u * w, v * 2.9 + .3, max(.02, 1.9 * (1 - abs(u) ** 2) * (.35 + .65 * (v + 1) / 2) * (1 if abs(u) < 1 and v > -1 else 0) + rng.uniform(-.08, .08))) for v in linspace(-1, 1, 6)]
             for u in linspace(-1, 1, 7)]
        vs = [p for r in g for p in r]
        b.add(vs, [[i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1] for i in range(6) for j in range(5)], [rng.choice(("dark", "gun")) for _ in range(30)], smooth=5)
        pts += [rng.choice(vs) for _ in range(12)]
    soft_rock(b, pts, .22, 7, "dark")


ASSETS = {
    "stack_40": Asset(nodes=chimney(40, 2.1, 1.25), size=(None, None, 42), ao=1.0),
    "stack_26": Asset(nodes=chimney(26, 1.6, 1.0), ao=1.0),
    "stack_iron_18": Asset(build=iron_stack, size=(None, None, 18), ao=.5),
    "stove_20": Asset(nodes=hot_stove(), size=(None, None, 20.1), ao=.8),
    "bunker_14": Asset(build=bunker, ao=.8),
    "water_tower_12": Asset(build=water_tower, size=(None, None, 12.6), ao=.6),
    "pipe_bridge_16": Asset(build=pipe_bridge, size=(16, None, None), ao=.5),
    "shed_brick_12": Asset(nodes={"walls": Node(shed_walls, material="env.works_brick", near=("iron",)), "iron": Node(keep(shed_iron, False)),
                                  "glass": Node(keep(shed_iron, True), material="window_glass")}, ao=.8),
    "shed_coal_16": Asset(build=coal_shed, size=(None, None, None), ao=.8),
}


def stove_row(b):
    """Two iron stacks on a brick flue, 12 m."""
    for x in (-1.6, 1.6):
        with b.at(T(x, 0, 2.4)):
            lathe(b, [(.62, 0), (.62, .2), (.46, .35), (.46, 9.1), (.56, 9.2), (.56, 9.6), (.40, 9.6), (.40, 8.0), (0, 8.0)], "iron", 12, ["iron"] * 6 + ["dark"] * 2)
            for z in (2.4, 4.6, 6.8):
                band(b, .46, z, .1, .014, 12)
                studs(b, around(.474, z + .05, 12), .026)
    for z in (6.0, 10.2):
        bar(b, (-1.6, .5, z), (1.6, .5, z), .08, .08, caps=False)
        bar(b, (-1.6, -.5, z), (1.6, -.5, z), .08, .08, caps=False)


def flue(b):
    box(b, (-3.2, -1.5, 0), (3.2, 1.5, .4), "limestone", axis=2)
    box(b, (-3.0, -1.3, .4), (3.0, 1.3, 2.2), "brick", axis=2)
    box(b, (-3.1, -1.4, 2.2), (3.1, 1.4, 2.4), "limestone", axis=2)


ASSETS["stack_twin_12"] = Asset(nodes={"flue": Node(flue, material="env.works_brick", near=("iron",)), "iron": Node(stove_row)}, size=(None, None, 12), ao=.6)
works(ASSETS)
