"""M2-FURNACE: blast furnace of the works, 20 m, type of about 1870: riveted stack on eight cast columns, open hearth below.

Run: blender/run.sh blender/build_assets.py -- mission2/furnace
Origin: axis of the furnace on the ground. The tap hole and the iron runner point to -Y (front), the slag notch to +X,
the dust catcher stands at +Y, the blast main leaves towards -X.
Nodes: masonry (works_brick), iron, runner (glowing bed, hide it when the furnace is cold), door_1..door_3 (cleaning doors,
turn about Z to open). Slag and iron that flow are a shader of the game: the bed is the place for it.
Runner: bed from (0, -3.2, 1.45) down to the lip at (0, -9.0, 0.75); a channel field of M2-FOUNDRY fits below the lip.
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, arch, around, band, bar, bezier, box, cells, channel, facing, flange, ibeam, lantern, line, linspace,
                   plate, sheet, studs, tee, torus, wheel, works)

FRONT = -math.pi / 2
MANTLE, TOP = 6.8, 16.4          # gallery on the columns, charging platform
N = 32


def P(a, r, z):
    return V((r * math.cos(a), r * math.sin(a), z))


def radial(a):
    return V((math.cos(a), math.sin(a), 0))


def shell(z):
    """Radius of the stack."""
    return 3.70 + (2.55 - 3.70) * (z - MANTLE) / (TOP - MANTLE)


def ring_deck(b, r0, r1, z, n=32, gap=None, mat="gun", t=.03, a0=0.0, a1=TAU):
    """Floor ring of plates with an edge, seen from above and below."""
    full = a1 - a0 >= TAU - 1e-6
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        m = (p + q) / 2
        if gap and gap(m):
            continue
        vs = [P(p, r0, z), P(p, r1, z), P(q, r1, z), P(q, r0, z)]
        b.add(vs, [[0, 1, 2, 3]], mat)
        b.add([v - Z * t for v in vs], [[3, 2, 1, 0]], "iron")
        b.add([P(p, r1, z - .16), P(q, r1, z - .16), P(q, r1, z), P(p, r1, z)], [[0, 1, 2, 3]], "iron")


def ring_rail(b, r, z, a0, a1, n, h=1.05):
    ps = [P(a, r, z) for a in linspace(a0, a1, n + 1)]
    for k, rr, m in ((h, .022, "steel"), (h * .52, .017, "iron")):
        b.tube([p + Z * k for p in ps], rr, segs=4, mat=m, caps=(False, False))
    for p in ps[::2] if n > 6 else ps:
        b.tube([p, p + Z * (h + .03)], .022, segs=4, mat="iron", caps=(False, True))


def spiral(b, r0, r1, z0, z1, a0, a1, posts=()):
    """Stair round the furnace with plate strings, grating treads and a tube rail on the free sides."""
    n = round((z1 - z0) / .24)
    m = 2 * round(abs(a1 - a0) / .30)
    s = 1 if a1 > a0 else -1
    for r, k in ((r0, -1), (r1, 1)):                 # strings
        vs = []
        for i in range(m + 1):
            t = i / m
            a, z = a0 + (a1 - a0) * t, z0 + (z1 - z0) * t
            vs += [P(a, r, z - .22), P(a, r, z + .10)]
        f = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(m)]
        b.add(vs, f, "iron", smooth=60)
        b.add([v - radial(math.atan2(v.y, v.x)) * .012 for v in vs], [q[::-1] for q in f], "iron", smooth=60)
    for i in range(n):
        a, z = a0 + (a1 - a0) * (i + .5) / n, z0 + (z1 - z0) * (i + 1) / n
        w = abs(a1 - a0) / n
        for j in (-1, 1):
            q = a + s * w * j * .24
            bar(b, P(q, r0 + .01, z - .02), P(q, r1 - .01, z - .02), .105, .035, "gun", caps=False)
    for r in (r1,):
        for h, rr, mt in ((1.0, .022, "steel"), (.52, .017, "iron")):
            b.tube([P(a0 + (a1 - a0) * i / m, r, z0 + (z1 - z0) * i / m + h) for i in range(m + 1)], rr, segs=4, mat=mt, caps=(False, False))
        for i in range(0, m + 1, 2):
            p = P(a0 + (a1 - a0) * i / m, r, z0 + (z1 - z0) * i / m)
            b.tube([p - Z * .2, p + Z * 1.02], .022, segs=4, mat="iron", caps=(False, True))
    for t, foot in posts:
        a, z = a0 + (a1 - a0) * t, z0 + (z1 - z0) * t
        for r in (r0 + .05, r1 - .05):
            ibeam(b, P(a, r, foot), P(a, r, z - .05), .12, .12, "iron", .012, caps=False)
        bar(b, P(a, r0, z - .12), P(a, r1, z - .12), .08, .14, "iron", caps=False)


COLS = [FRONT + TAU * (i + .5) / 8 for i in range(8)]
TUY = [FRONT + TAU * i / 8 for i in range(1, 8) if i != 2]     # between the columns, not above tap hole and slag notch


def masonry(b):
    # octagonal stone base, brick hearth, brick jacket of the bosh
    b.lathe([(6.0, 0), (6.0, .22), (5.7, .24), (5.7, .78), (5.78, .80), (5.78, 1.0), (0, 1.0)], segs=8, mats=["limestone"] * 5 + ["ashlar"], caps=(False, False), smooth=10)
    b.lathe([(2.95, 1.0), (2.95, 1.35), (2.75, 1.38), (2.70, 4.1), (3.35, 6.25)], segs=N, mats=["limestone", "limestone", "brick", "brick"], caps=(False, False), smooth=30)
    # walls of the runner
    for s in (-1, 1):
        lo, hi = sorted((s * .42, s * 1.0))
        for y0, y1, h in ((-5.9, -2.7, 1.72), (-9.0, -5.9, 1.36)):
            box(b, (lo, y0, 0 if y0 < -5.8 else .9), (hi, y1, h), "brick", axis=1)
    box(b, (-.45, -9.0, 0), (.45, -2.7, .62), "brick", axis=1)
    box(b, (2.6, -.95, .9), (4.9, -.35, 2.28), "brick", axis=0)
    box(b, (2.6, .35, .9), (4.9, .95, 2.28), "brick", axis=0)
    box(b, (2.6, -.36, .9), (4.9, .36, 1.85), "brick", axis=0)
    # foundation of the dust catcher
    with b.at(T(0, 8.2, 0)):
        b.lathe([(2.1, 0), (2.1, .35), (1.95, .4), (0, .4)], segs=8, mats=["limestone"] * 3, caps=(False, False), smooth=10)


def iron(b):
    # eight cast columns on shoes
    for a in COLS:
        c = P(a, 4.35, 0)
        with b.at(T(c.x, c.y, 1.0)):
            b.lathe([(.48, 0), (.48, .08), (.34, .12), (.32, .32), (.235, .9), (.20, MANTLE - 2.1), (.26, MANTLE - 2.05), (.26, MANTLE - 1.95), (.21, MANTLE - 1.9),
                     (.40, MANTLE - 1.50), (.40, MANTLE - 1.40)], segs=10, mat="iron", caps=(False, False), smooth=35)
    # mantle ring: box girder that carries the stack
    b.lathe([(3.35, 6.22), (4.72, 6.22), (4.72, 6.26), (4.58, 6.27), (4.58, 6.74), (4.72, 6.75), (4.72, MANTLE), (3.6, MANTLE)], segs=N, mat="iron", caps=(False, False), smooth=25)
    studs(b, around(4.58, 6.33, 44) + around(4.58, 6.68, 44), .026)
    for i in range(16):
        a = TAU * (i + .5) / 16
        n = radial(a)
        tee(b, P(a, 4.66, 6.27), P(a, 4.66, 6.74), .12, .08, "iron", .014, up=n, caps=False)
    # hoops round hearth and bosh with lugs and bolts
    for z, r in ((1.75, 2.745), (2.35, 2.735), (3.75, 2.71), (4.15, 2.72), (4.95, 2.97), (5.6, 3.16)):
        band(b, r + .008, z, .16, .03, 24, "iron", r + .008 + (.045 if z > 4.1 else 0))
        for k in range(2):
            a = FRONT + .55 + math.pi * k
            for q in (-.05, .05):
                p = P(a + q, r + .06, z + .08)
                box_at(b, p, a, (.14, .05, .16))
            b.cyl(P(a - .09, r + .09, z + .08), P(a + .09, r + .09, z + .08), .018, segs=5, mat="steel", bevel=0)
    # stack: seven courses of boiler plate, every second one laps over its neighbours
    zs = linspace(MANTLE, TOP, 8)
    pts, prof = [], []
    for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
        o = .014 if i % 2 else 0
        prof += [(shell(z0) + o, z0 - (.06 if o else -.06) * (i > 0)), (shell(z1) + o, z1 + (.06 if o else -.06) * (i < 6))]
        for z in ((z0 + .07, z1 - .07) if o or i in (0, 6) else ()):
            k = round(TAU * shell(z) / .36)
            pts += [(P(TAU * j / k, shell(z) + o, z), radial(TAU * j / k) + Z * .12) for j in range(k)]
        for j in range(5):       # vertical seams, staggered
            a = TAU * (j + (.5 if i % 2 else 0)) / 5 + .2
            pts += [(P(a + d, shell(z) + o, z), radial(a) + Z * .12) for d in (0,) for z in linspace(z0 + .2, z1 - .2, 6)]
    b.lathe(prof, segs=N, mat="iron", caps=(False, False), smooth=35)
    studs(b, pts, .030)
    for z in zs[1:-1:2]:         # shrunk-on hoops
        band(b, shell(z) + .014, z - .34, .13, .028, N, "iron", shell(z - .13) + .0)
    # charging platform with brackets
    ring_deck(b, 1.5, 4.3, TOP + .05, 32)
    channel_ring(b, 4.3, TOP - .07)
    for i in range(16):
        a = TAU * (i + .5) / 16
        r = shell(TOP - 1.3)
        bar(b, P(a, 2.5, TOP - .09), P(a, 4.28, TOP - .09), .10, .18, "iron", caps=False)
        bar(b, P(a, r, TOP - 1.35), P(a, 4.1, TOP - .2), .09, .09, "iron", caps=False)
    hole = STAIR2[5]
    ring_rail(b, 4.22, TOP + .05, hole + .12, hole + TAU - .30, 32)
    # throat with bell hopper, gas uptake
    b.lathe([(2.55, TOP), (1.75, TOP + .55), (1.75, TOP + 1.55), (1.90, TOP + 1.56), (1.90, TOP + 1.64), (2.0, TOP + 2.35), (2.06, TOP + 2.36), (2.06, TOP + 2.44), (1.92, TOP + 2.44),
             (1.0, TOP + 1.75)], segs=24, mats=["iron"] * 8 + ["rust"], caps=(False, False), smooth=30)
    b.lathe([(1.1, TOP + 1.70), (.12, TOP + 2.55), (.06, TOP + 2.6), (.06, TOP + 3.9)], segs=16, mats=["rust", "iron", "steel"], caps=(False, True), smooth=30)
    studs(b, around(1.75, TOP + .68, 36) + around(1.75, TOP + 1.43, 36) + around(2.06, TOP + 2.4, 30), .024)
    # head frame with the bell beam and a charging barrow track
    for s in (-1, 1):
        for y, e in ((-1.9, 1), (1.9, -1)):
            ibeam(b, (s * 2.35, y * 1.15, TOP + .05), (s * 1.5, y * .25, TOP + 3.9), .14, .16, "iron", .014, up=Y, caps=False)
        bar(b, (s * 1.85, -1.15, TOP + 2.1), (s * 1.85, 1.15, TOP + 2.1), .09, .09, "iron", caps=False)
    for y in (-.5, .5):
        channel(b, (-1.75, y, TOP + 3.95), (1.75, y, TOP + 3.95), .08, .22, "iron", .014, out=(0, 1 if y > 0 else -1, 0))
    b.cyl((-.12, 0, TOP + 3.95), (.12, 0, TOP + 3.95), .30, segs=12, mat="iron", bevel=0)
    bar(b, (-.9, 0, TOP + 4.1), (2.6, 0, TOP + 3.72), .09, .20, "iron")
    b.cyl((-.9, 0, TOP + 3.9), (-.9, 0, TOP + 3.9 + .5), .3, segs=10, mat="gun", bevel=0)
    # downcomer to the dust catcher
    path = [(0, 1.6, TOP + 1.05), (0, 3.0, TOP + 1.35), (0, 4.9, TOP + .7), (0, 7.3, 11.6), (0, 8.2, 9.6), (0, 8.2, 8.3)]
    line_ = bezier(path, 4)
    b.tube(line_, .55, segs=14, mat="iron", caps=(False, False))
    for i in (1, 7, 13, len(line_) - 1):
        d = line_[min(i + 1, len(line_) - 1)] - line_[i - 1]
        flange(b, line_[i], d, .55, "iron", 14, .08, 12)
    with b.at(T(0, 8.2, .4)):    # dust catcher on a skirt
        b.lathe([(1.35, 0), (1.35, .1), (1.2, .12), (1.2, 2.2), (.35, 2.2)], segs=18, mat="iron", caps=(False, False), smooth=30)
        b.lathe([(1.2, 2.2), (1.62, 3.0), (1.62, 5.9), (1.5, 6.5), (.95, 7.35), (.58, 7.75), (.58, 8.0)], segs=20, mat="iron", caps=(False, False), smooth=40)
        for z in (3.05, 4.45, 5.8):
            band(b, 1.62, z, .12, .014, 20, "iron")
            studs(b, around(1.634, z + .06, 36), .024)
        studs(b, [q for a in (.4, 2.5, 4.6) for q in line(P(a, 1.62, 3.3), P(a, 1.62, 5.7), radial(a), .22)], .024)
        with b.at(facing((1.2, 0, 1.1), (1, 0, 0))):
            b.lathe([(.38, -.03), (.38, .05), (.34, .07), (0, .07)], segs=14, mat="iron", caps=(False, False), smooth=30)
            bar(b, (-.45, 0, .09), (.45, 0, .09), .07, .03, "iron")
    # bustle pipe hung from the mantle, with a goose neck to every tuyere
    torus(b, T(0, 0, 4.95), 5.25, .40, 36, 8, "iron")
    for i in range(8):
        a = TAU * (i + .25) / 8
        with b.at(T(*P(a, 5.25, 4.95)) @ R("Z", math.degrees(a)) @ R("X", 90) @ T(0, 0, -.05)):
            b.lathe([(.40, 0), (.455, 0), (.455, .10), (.40, .10)], segs=8, mat="iron", caps=(False, False), smooth=30)
        b.tube([P(a, 5.25, 5.35), P(a, 4.66, 6.25)], .022, segs=4, mat="steel", caps=(False, False))
    for a in TUY:
        pts_ = [P(a, 5.05, 4.62), P(a, 4.55, 4.15), P(a, 4.15, 3.45), P(a, 3.75, 3.02), P(a, 3.25, 2.95), P(a, 2.72, 2.95)]
        ln = bezier(pts_, 2)
        b.tube(ln, [.20] * 3 + [.19] * 3 + [.17] * 3 + [.13] * (len(ln) - 9), segs=8, mat="iron", caps=(False, False))
        for i in (3, 6):
            flange(b, ln[i], ln[i + 1] - ln[i - 1], .19, "iron", 8, .07)
        with b.at(aim(P(a, 2.70, 2.95), P(a, 6, 2.95))):     # copper cooler and the peep hole behind it
            b.lathe([(.36, 0), (.36, .07), (.30, .09), (.17, .10)], segs=14, mats=["iron", "iron", "copper"], caps=(False, False), smooth=30)
            studs(b, [((.33 * math.cos(q), .33 * math.sin(q), .075), (0, 0, 1)) for q in (TAU * i / 8 for i in range(8))], .02, "steel", 5)
        with b.at(aim(P(a, 3.82, 3.03), P(a, 5, 3.10))):
            b.lathe([(.09, 0), (.09, .22), (.06, .23), (.045, .20), (0, .20)], segs=8, mats=["brass"] * 3 + ["heat"], caps=(False, False), smooth=30)
    # blast main to the stoves (-X)
    m = [(-5.25, 0, 4.95), (-6.3, 0, 4.95), (-8.0, 0, 4.95), (-9.6, 0, 4.95)]
    b.tube(m, .42, segs=14, mat="iron", caps=(False, False))
    for x in (-5.75, -7.6, -9.55):
        flange(b, (x, 0, 4.95), (1, 0, 0), .42, "iron", 14, .10, 12)
    for x in (-6.8,):            # stop valve with hand wheel
        with b.at(T(x, 0, 4.95)):
            b.lathe([(0, -.62), (.34, -.58), (.52, -.3), (.52, .3), (.40, .52), (.48, .53), (.48, .60), (.14, .62), (.10, 1.2)], segs=14, mat="iron", caps=(False, True), smooth=35)
            wheel(b, T(0, 0, 1.25), .42, .022)
    for y in (-.5, .5):          # trestle under the main
        ibeam(b, (-9.0, y * 2, 0), (-9.0, y, 4.45), .14, .16, "iron", .014, up=X, caps=False)
    channel(b, (-9.0, -.75, 4.45), (-9.0, .75, 4.45), .08, .16, "iron", .014, out=X)
    bar(b, (-9.0, -.85, 1.2), (-9.0, .68, 3.2), .012, .09, "iron", up=X, caps=False)
    bar(b, (-9.0, .85, 1.2), (-9.0, -.68, 3.2), .012, .09, "iron", up=X, caps=False)
    # tap hole: cast frame, platform for the crew, iron trough
    with b.at(facing(P(FRONT, 2.72, 1.0), (0, -1, 0))):
        o = arch(1.3, .25, 1.15, .65, 8)
        i_ = arch(.7, .25, 1.0, .35, 8)
        vs = [(x, z, d) for d in (-.15, .16) for pts2 in (o, i_) for x, z in pts2]
        k = len(o)
        f = [[2 * k + j, 2 * k + (j + 1) % k, 3 * k + (j + 1) % k, 3 * k + j] for j in range(k)] + [[j, (j + 1) % k, 2 * k + (j + 1) % k, 2 * k + j] for j in range(k)] \
            + [[3 * k + j, 3 * k + (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)]
        b.add(vs, f, "iron", smooth=30)
        studs(b, [((x * .78, .25 + (z - .25) * .83 + .05, .16), (0, 0, 1)) for x, z in o[1:]], .035, "iron", 5, .9)
    for s in (-1, 1):            # iron edge of the runner
        for y0, y1, h in ((-5.9, -2.9, 1.72), (-9.0, -5.9, 1.36)):
            lo, hi = sorted((s * .38, s * .62))
            box(b, (lo, y0, h), (hi, y1, h + .05), "iron", .01, axis=1)
        b.add([(s * .44, -2.8, 1.72), (s * .44, -9.05, 1.36 - .0), (s * .30, -9.05, .66), (s * .30, -2.8, 1.32)], [[0, 1, 2, 3][::-s]], "dark")
    b.add([(-.44, -9.0, 1.36), (-.30, -9.0, .62), (.30, -9.0, .62), (.44, -9.0, 1.36), (-.36, -9.45, 1.2), (-.24, -9.45, .58), (.24, -9.45, .58), (.36, -9.45, 1.2)],
          [[0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [4, 0, 1, 5], [5, 1, 2, 6], [6, 2, 3, 7]], "iron", smooth=10)
    # slag notch: water-cooled bronze ring and a short spout
    with b.at(facing((2.72, 0, 2.15), (1, 0, 0))):
        b.lathe([(.42, -.05), (.42, .10), (.34, .14), (.20, .12), (.17, .02)], segs=14, mats=["iron", "iron", "brass", "brass"], caps=(False, False), smooth=30)
    b.add([(2.85, -.34, 2.3), (2.85, -.22, 1.9), (2.85, .22, 1.9), (2.85, .34, 2.3), (5.3, -.34, 2.0), (5.3, -.22, 1.6), (5.3, .22, 1.6), (5.3, .34, 2.0)],
          [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2]], "iron", smooth=10)
    # gallery on the mantle, stairs
    a0, a1, a2, a3 = STAIR1[4], STAIR1[5], STAIR2[4], STAIR2[5]
    ring_deck(b, 3.6, 5.55, MANTLE + .05, 40)
    channel_ring(b, 5.55, MANTLE - .07)
    for i in range(16):
        a = TAU * (i + .5) / 16
        bar(b, P(a, 4.5, MANTLE - .08), P(a, 5.53, MANTLE - .08), .10, .18, "iron", caps=False)
        bar(b, P(a, 4.60, 6.32), P(a, 5.45, MANTLE - .16), .08, .08, "iron", caps=False)
    ring_rail(b, 5.48, MANTLE + .05, a1 + .02, a1 + TAU - .24, 40)
    ring_deck(b, 5.55, 6.60, MANTLE + .05, 2, a0=min(a1, a1 + .22), a1=max(a1, a1 + .22))
    ring_rail(b, 6.55, MANTLE + .05, a1, a1 + .22, 2)
    spiral(b, *STAIR1, posts=((.33, .0), (.66, .0), (.98, .0)))
    spiral(b, *STAIR2)
    n = 7                        # brackets that carry the upper stair on the shell
    for i in range(1, n):
        a, z = STAIR2[4] + (STAIR2[5] - STAIR2[4]) * i / n, STAIR2[2] + (STAIR2[3] - STAIR2[2]) * i / n
        bar(b, P(a, shell(z) - .05, z - .16), P(a, STAIR2[1], z - .16), .08, .10, "iron", caps=True)
        bar(b, P(a, shell(z - 1.0) - .02, z - 1.0), P(a, STAIR2[1] - .15, z - .2), .07, .07, "iron", caps=False)
    for a, r, z in ((FRONT + .55, 5.48, MANTLE + .05), (FRONT - .55, 5.48, MANTLE + .05), (FRONT + .4, 4.22, TOP + .05)):
        p = P(a, r, z)
        b.tube([p, p + Z * 2.3, p + Z * 2.45 - radial(a) * .2], .022, segs=5, mat="iron", caps=(False, True))
        lantern(b, p + Z * 2.45 - radial(a) * .2, .6)


STAIR1 = (5.62, 6.55, .0, MANTLE + .05, math.radians(35), math.radians(118))
STAIR2 = (3.78, 4.62, MANTLE + .05, TOP + .05, math.radians(160), math.radians(160 + 185))


def channel_ring(b, r, z):
    b.lathe([(r - .07, z - .12), (r + .012, z - .12), (r + .012, z + .125), (r, z + .125)], segs=40, mat="iron", caps=(False, False), smooth=25)


def box_at(b, p, a, size):
    """Small casting on the shell: size = (radial, along the circle, height)."""
    with b.at(T(*p) @ R("Z", math.degrees(a))):
        b.box(size, mat="iron", bevel=0)


def runner(b):
    """Glowing bed of the iron runner and the slag spout, white-hot metal in the tap hole."""
    b.add([(-.34, -2.55, 1.47), (-.34, -5.9, 1.12), (-.33, -9.05, .80), (-.27, -9.45, .76), (.27, -9.45, .76), (.33, -9.05, .80), (.34, -5.9, 1.12), (.34, -2.55, 1.47)],
          [[0, 1, 6, 7], [1, 2, 5, 6], [2, 3, 4, 5]], "heat", smooth=60)
    with b.at(facing(P(FRONT, 2.72, 1.0), (0, -1, 0))):
        sheet(b, T(0, 0, .0), [[(x, z) for x, z in arch(.72, .3, 1.0, .36, 8)]], "heat")
    with b.at(facing((2.72, 0, 2.15), (1, 0, 0))):
        b.lathe([(.19, .04), (0, .04)], segs=12, mat="heat", caps=(False, False))
    b.add([(2.75, -.26, 2.03), (5.3, -.26, 1.73), (5.3, .26, 1.73), (2.75, .26, 2.03)], [[0, 1, 2, 3]], "heat")
    for a in DOORS:              # embers behind the cleaning doors
        with b.at(facing(P(a, 2.70, 1.95), radial(a))):
            sheet(b, T(0, 0, .035), [[(-.36, -.34), (.36, -.34), (.36, .34), (-.36, .34)]], "heat")


DOORS = [math.radians(a) for a in (-135, -45, 135)]


def door(a):
    """Cast cleaning door with slots, hinge at its left side."""
    def fn(b):
        with b.at(facing(P(a, 2.76, 1.95), radial(a))):
            for i in range(6):   # bars with narrow slots between them
                y = -.30 + .12 * i
                box(b, (-.40, y - .05, .03), (.40, y + .05, .07), "iron", .008, axis=0)
            for x in (-.37, .37):
                box(b, (x - .05, -.40, .02), (x + .05, .40, .085), "iron", .008, axis=1)
            for y in (-.39, .39):
                box(b, (-.42, y - .04, .02), (.42, y + .04, .085), "iron", .008, axis=0)
            for y in (-.24, .24):
                box(b, (-.50, y - .03, .07), (.20, y + .03, .10), "iron", axis=0)
                b.cyl((-.50, y - .07, .06), (-.50, y + .07, .06), .035, segs=8, mat="steel", bevel=0)
            b.tube([(.34, -.1, .09), (.34, -.1, .16), (.34, .1, .16), (.34, .1, .09)], .014, segs=5, mat="steel")
    return fn


def frames(b):
    iron(b)
    for a in DOORS:
        with b.at(facing(P(a, 2.68, 1.95), radial(a))):
            for lo, hi in (((-.56, -.52, 0), (-.42, .52, .10)), ((.42, -.52, 0), (.56, .52, .10)), ((-.56, .42, 0), (.56, .56, .10)), ((-.56, -.56, 0), (.56, -.42, .10))):
                box(b, lo, hi, "iron", .008)
            studs(b, [((x, y, .10), (0, 0, 1)) for x in (-.49, .49) for y in (-.49, 0, .49)], .028, "iron", 5)


def hinge(a):
    m = facing(P(a, 2.76, 1.95), radial(a))
    return tuple(m @ V((-.50, 0, .06)))


ASSETS = {
    "furnace": Asset(nodes={"masonry": Node(masonry, material="env.works_brick", near=("iron",)), "iron": Node(frames, near=("masonry",)), "runner": Node(runner),
                            **{f"door_{i + 1}": Node(door(a), pivot=hinge(a)) for i, a in enumerate(DOORS)}},
                     budget=25000, size=(None, None, 20.5), ao=.8),
}
works(ASSETS, ("door",))
