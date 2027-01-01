"""SHP-EXT: heavy-lift airship, 90 m long, 30 m high (art/concept/scale-reference-airship.png).

Landed, origin on the ground under the middle of the ship, bow to -Y, gate on the port side (+X).
lvl 0 = airship.glb, 1 = airship_lod1.glb, 2 = airship_far.glb: same nodes, same silhouette.
Measures were taken from the reference (15.8 px per metre), hull axis at z = 21 m.
"""
import math
import random

import numpy as np
from mathutils import Vector as V

import gate as G
from aegis import emblems as E
from aegis.assets import Asset, Node
from aegis.geo import R, S, T, aim, bezier, lerp, linspace, pl, smooth_fn
from kit import (TAU, arch, barrel, beam, board, border, ccw, chimney, circle, crate, dome, face, framed, gear, ladder,
                 lantern, offset, pendant, pipe, rail, rect, rod, scroll, sheet, studs, window)

AX = 21.0                                       # height of the hull axis
RAD = smooth_fn([(-45, .4), (-43.5, 1.9), (-40.6, 3.25), (-35.3, 4.75), (-28.2, 6.15), (-20.3, 6.9), (-12, 7.12),
                 (-4.6, 7.2), (5.25, 7.2), (12.2, 7.0), (20.1, 6.4), (27.1, 5.25), (32.5, 3.95), (36.6, 2.85), (39.9, 1.75), (41.5, 1.5)])
RIBS = [-40.6, -35.3, -28.2, -20.3, -12.0, -4.6, 5.25, 12.2, 20.1, 27.1, 32.5, 36.6, 39.9]
LONG = [15 + 30 * i for i in range(12)]         # longitudinals, degrees: 0 port, 90 top
BANNER = (-4.6, 5.25)
GATE = (6.8, 6.5, G.SILL)                       # threshold of the hangar gate
HINGE_Y = 36.45                                 # axis of rudder and elevator
PROPS = {                                       # hub, direction of the spinner, radius
    "propeller_1": ((10.2, -23.9, 14.1), (0, -1, 0), 5.3),     # port, forward
    "propeller_2": ((-9.4, 32.6, 11.8), (0, 1, 0), 5.1),       # starboard, aft: same side view, balanced from the front
    "propeller_3": ((0, 43.0, AX), (0, 1, 0), 5.4),            # tail
}


def hull_p(y, a, off=0.0):
    r = RAD(y) + off
    a = math.radians(a)
    return V((math.cos(a) * r, y, AX + math.sin(a) * r))


def hull_m(y, a, off=0.0):
    """Frame on the hull: +Z outwards, +X towards the stern."""
    p = hull_p(y, a, off)
    e = .05
    dy = (hull_p(y + e, a, off) - hull_p(y - e, a, off)).normalized()
    t = math.radians(a)
    da = V((-math.sin(t), 0, math.cos(t)))
    from mathutils import Matrix
    n = dy.cross(da).normalized()
    m = Matrix((dy, da, n)).transposed().to_4x4()
    m.translation = p
    return m


# ---------------------------------------------------------------- balloon
def ring_band(b, y, prof, edge=(), n=72, mat="gold", a0=0):
    """Hoop around the hull. prof: [(dy, height above the skin), ...] from bow to stern."""
    rings = [[V((math.cos(TAU * k / n + a0) * (RAD(y + dy) + h), y + dy, AX + math.sin(TAU * k / n + a0) * (RAD(y + dy) + h)))
              for k in range(n)] for dy, h in prof]
    pc = b.loft([r[::-1] for r in rings], mat=mat, caps=(False, False), smooth=35)
    for q in edge:
        for k in range(n):
            pc["edge"][q * n + k] = 1
    return pc


def envelope(b, lvl):
    if lvl == 2:
        n = 14
        ys = [-45, -42.5, -40.6, -35.3, -28.2, -16, 0, 12, 22, 30, 36.6, 41.8]
        b.loft([[V((math.cos(TAU * k / n) * RAD(y), y, AX + math.sin(TAU * k / n) * RAD(y))) for k in range(n)][::-1] for y in ys],
               mats=["gold", "green"] + ["envelope"] * 8 + ["brass"], smooth=60)
        for y in RIBS[:-1]:
            ring_band(b, y, [(-.45, .02), (0, .30), (.45, .02)], n=n)
        return
    us = [0, .10, .24, .5, .76, .90, 1] if not lvl else [0, .2, .5, .8, 1]
    nv = 9 if not lvl else 3
    for y0, y1 in zip(RIBS, RIBS[1:]):
        for a0 in LONG:
            rng = random.Random(f"{y0}/{a0}")           # every panel hangs a little differently
            sag = .20 * min(1, RAD((y0 + y1) / 2) / 6) * rng.uniform(.75, 1.25)
            # lacing at the ribs pulls the canvas into folds that run out towards the middle of the panel
            fold = [0] + [(-1) ** j * rng.uniform(.25, 1) for j in range(nv - 2)] + [0] if not lvl else [0, 0]
            grid = linspace(0, 1, len(fold))
            amp = .050 * min(1, RAD((y0 + y1) / 2) / 5)

            def P(u, v, off=0.0):
                y = lerp(y0, y1, u)
                near = math.exp(-min(u, 1 - u) * (y1 - y0) / .95)
                off = off + amp * near * float(np.interp(v, grid, fold))
                d = sag * math.sin(math.pi * u) ** .7 * (.30 + .70 * math.sin(math.pi * v) ** .8)
                return hull_p(y, lerp(a0, a0 + 30, v), off - d)
            sheet(b, P, us, nv, "envelope", smooth=70)
            if lvl or BANNER[0] <= y0 < BANNER[1] and (a0 < 135 or a0 > 345):
                continue
            w = .055 / max(1, y1 - y0)
            for u in (.36, .64):                    # seams of the canvas lanes
                sheet(b, lambda s, v, u=u: P(u + (s - .5) * 2 * w, v, .022), 2, 5 if not lvl else nv, "canvas", smooth=70)
            sheet(b, lambda u, s: P(u, 1 / 2 + (s - .5) * .11 / (RAD(y0) * .52), .018), us, 2, "canvas", smooth=70)
    prof = [(-.43, -.06), (-.43, .13), (-.31, .22), (-.15, .22), (-.09, .33), (.09, .33), (.15, .22), (.31, .22), (.43, .13), (.43, -.06)]
    for i, y in enumerate(RIBS):
        k = .7 if abs(y) > 36 else .85 if RAD(y) < 5 else 1.0
        if lvl:
            ring_band(b, y, [(-.43 * k, -.05), (-.30 * k, .26), (.30 * k, .26), (.43 * k, -.05)], n=36 if RAD(y) > 5 else 24)
            continue
        ring_band(b, y, [(dy * k, h * k) for dy, h in prof], edge=(1, 3, 5, 7), n=42 if RAD(y) > 5 else 30)
        m = 26 if RAD(y) > 4 else 20
        studs(b, [(hull_p(y + s * .23 * k, 360 / m * (j + .5), .22 * k), hull_p(y, 360 / m * (j + .5), 1) - hull_p(y, 360 / m * (j + .5)))
                  for j in range(m) for s in (-1, 1)], .055 * k)
    for a in LONG:
        spans = [(RIBS[0], BANNER[0]), (BANNER[1], RIBS[-1])] if (a < 130 or a > 340 or a in (135, 165, 195)) else [(RIBS[0], RIBS[-1])]
        for s0, s1 in spans:
            ys = linspace(s0, s1, max(4, int((s1 - s0) / (1.5 if not lvl else 4.5))))
            w = .19

            def L(u, v):
                y = lerp(s0, s1, u)
                x, h = ((-w * 1.25, -.02), (-w * .7, .19), (w * .7, .19), (w * 1.25, -.02))[round(v * 3)]
                return hull_p(y, a + math.degrees(x / max(RAD(y), .5)), h)
            pc = sheet(b, L, len(ys), 4 if not lvl else [0, 1 / 3, 1], "gold", smooth=30)
        for y in RIBS:
            if BANNER[0] < y < BANNER[1]:
                continue
            k = .62 if RAD(y) < 3.4 else 1.0
            with b.at(hull_m(y, a, .12 * k), S(k)):
                if lvl:
                    b.lathe([(.60, .1), (.50, .34), (0, .44)], segs=5, mat="gold", caps=(False, False))
                    continue
                b.lathe([(.60, .0), (.60, .24), (.36, .28), (.30, .44), (0, .50)], segs=8,
                        mats=["gold", "brass", "gold", "gold"], caps=(False, False), smooth=30)
                for s in (-1, 1):                  # clamps on the longitudinal
                    board(b, T(s * .80, 0, .06), .24, .56, .22, "brass", faces="xXyYZ")


def bow(b, lvl):
    with b.at(T(0, 0, AX) @ aim((0, 0, 0), (0, -1, 0), up=(0, 0, 1))):
        n = (36, 16, 8)[min(lvl, 2)]
        cap = [(3.42, 40.5), (3.50, 40.7), (3.50, 41.0), (3.30, 41.1), (2.98, 41.9), (2.55, 42.8), (2.05, 43.6)]
        b.lathe(cap, segs=n, mats=["gold", "gold", "gold", "green", "green", "green"], caps=(False, False))
        b.lathe([(2.05, 43.55), (2.16, 43.6), (2.16, 43.82), (1.72, 43.9), (1.60, 44.05), (1.16, 44.15), (1.02, 44.40), (.62, 44.5),
                 (.50, 44.72), (.30, 44.80), (.24, 44.95), (0, 45.0)], segs=min(n, 24), mat="gold", caps=(False, False), smooth=35)
    if lvl == 2:
        return
    rc = pl([(-43.6, 2.05), (-42.8, 2.55), (-41.9, 2.98), (-41.1, 3.30), (-40.5, 3.45)])

    def C(y, a, off=0.0):
        t, r = math.radians(a), rc(y) + off
        return V((math.cos(t) * r, y, AX + math.sin(t) * r))
    for a in LONG:
        b.tube([C(y, a, .03) for y in (-43.6, -42.8, -41.9, -41.1, -40.7)], .11, segs=6 if not lvl else 3, mat="gold", caps=(False, False))
        L = 3.4 if a % 60 == 15 else 2.0
        base = [hull_p(-40.55, a + s * 5.2, .30) for s in (-1, 1)]
        r0, mid, tip = hull_p(-40.55, a, .46), hull_p(-40.55 + L * .35, a, .36), hull_p(-40.55 + L, a, .18)
        side = [hull_p(-40.55 + L * .35, a + s * 2.6, .16) for s in (-1, 1)]
        b.add([base[0], r0, base[1], side[0], mid, side[1], tip],
              [[0, 3, 4, 1], [1, 4, 5, 2], [3, 6, 4], [4, 6, 5]], "gold", smooth=10)
        if not lvl:
            def proj(x, y, a=a):
                return C(-42.1 + x, a + 15 + math.degrees(y / 2.8), .03)
            scroll(b, T(), [(-.55, .05), (.0, -.10), (.55, .08)], [(0, 1, .20), (1, 1, .28)], r=.05, project=proj)
            studs(b, [(C(-40.85, a + d, .06), C(-40.85, a + d, 1) - C(-40.85, a + d)) for d in (5, 15, 25)], .07)


def banner(b, lvl):
    """Green flag over the hull with the squad's gear; swallow tail on both sides."""
    ym = sum(BANNER) / 2
    y0, y1 = BANNER[0] + .30, BANNER[1] - .30
    off = (.38, .62, .75)[lvl]                    # coarse LODs: flat facets must stay above the canvas

    def low(u):
        """Lower edge in degrees on the port side: tips at the corners, notch in the middle."""
        return lerp(-43, -17, 1 - abs(2 * u - 1))
    cols = [0, .125, .25, .375, .5, .625, .75, .875, 1] if not lvl else [0, .5, 1]
    nv = (30, 20, 14)[lvl]

    def P(u, v, d=0.0):
        a0 = low(u)
        return hull_p(lerp(y0, y1, u), lerp(a0, 180 - a0, v), off + d)
    sheet(b, P, cols, nv, "green", smooth=60, swap=True)
    if lvl == 2:
        return
    # side edges (sheet thickness), gold hems and an inner line
    for u, s in ((0, -1), (1, 1)):
        sheet(b, lambda q, v: P(u, v, -q * .40), 2, nv, "gold", flip=s > 0)
    hem = .034
    for u0, u1, h in ((0, hem, .07), (1 - hem, 1, .07)) + (((.075, .088, .03), (.912, .925, .03)) if not lvl else ()):
        sheet(b, lambda q, v: P(lerp(u0, u1, q), v, h), 2, nv, "gold", smooth=60)
    for end in (0, 1):
        def H(u, q, h=.07, w0=0.0, w1=.011):
            return P(u, lerp(w0, w1, q) if end == 0 else 1 - lerp(w0, w1, q), h)
        sheet(b, lambda u, q: H(u, q), cols, 2, "gold", flip=end == 1, smooth=60)
        sheet(b, lambda u, q: P(u, end, .07 - .48 * q), cols, 2, "gold", flip=end == 0, smooth=60)
        if not lvl:
            sheet(b, lambda u, q: H(.08 + .84 * u, q, .03, .030, .034), cols, 2, "gold", flip=end == 1, smooth=60)
    for side in (0, 1):
        def on(x, y, z=0.0, a0=22.0):
            a = a0 + math.degrees(y / 7.5)
            yy = ym + x * (1 if side == 0 else -1)
            return hull_p(yy, a if side == 0 else 180 - a, off + z)

        def pn(x, y):
            p = on(x, y - 3.9)
            return p, V((p.x, 0, p.z - AX)).normalized()
        gear(b, T(), 2.35, teeth=12, t=.16, spokes=6, project=lambda x, y, z: on(x, y, z + .02))
        if not lvl:
            E.relief(b, E.laurel(5), pn, 2.6 * 1.45, depth=.10, mat="filigree", bevel=0)


def top_fittings(b, lvl):
    for y, r, h in ((-24.1, 1.9, 1.35), (-9.9, 2.35, 1.45), (7.1, 2.45, 1.45), (24.9, 2.1, 1.5)):
        z = AX + RAD(y) - .22
        with b.at(T(0, y, z)):
            b.lathe([(r * 1.3, -.35), (r * 1.3, .12), (r * 1.18, .2), (r * 1.05, .24)], segs=(24, 12, 6)[lvl], mat="brass", caps=(False, False), smooth=25)
        dome(b, (0, y, z + .2), r, h, lvl)
    if lvl == 2:
        return
    for y, r, h in ((-17.9, .34, 1.75), (-16.6, .28, 1.5), (12.7, .36, 1.7), (15.3, .24, 1.35), (16.7, .30, 1.65)):
        chimney(b, (0, y, AX + RAD(y) - .25), r, h, lvl, mat="gold")


def hull(b, lvl=0):
    envelope(b, lvl)
    bow(b, lvl)
    banner(b, lvl)
    top_fittings(b, lvl)
    if lvl == 2:
        return
    # tail cone that carries the propeller shaft
    with b.at(T(0, 0, AX) @ aim((0, 0, 0), (0, 1, 0), up=(0, 0, 1))):
        b.lathe([(1.95, 39.8), (1.95, 40.2), (1.72, 40.3), (1.62, 41.0), (1.78, 41.1), (1.78, 41.35), (1.45, 41.45), (1.30, 41.9), (.9, 42.0)],
                segs=(30, 14)[lvl], mats=["gold", "gold", "green", "gold", "gold", "gold", "brass", "gun"], caps=(False, True), smooth=25)
        if not lvl:
            studs(b, [((1.95 * math.cos(a), 1.95 * math.sin(a), 40.0), (math.cos(a), math.sin(a), 0)) for a in linspace(0, TAU * 23 / 24, 24)], .06)


# ---------------------------------------------------------------- propellers and nacelles
def propeller(b, name, lvl=0):
    p, d, r = PROPS[name]
    with b.at(aim(p, V(p) + V(d), up=(0, 0, 1))):
        n = (20, 10, 5)[lvl]
        if lvl == 2:
            b.lathe([(.62, -.4), (.62, .5), (0, 2.1)], segs=n, mat="gold", caps=(False, False))
        else:
            b.lathe([(.80, -.62), (.80, -.48), (.62, -.44), (.62, .42), (.82, .48), (.82, .66), (.60, .74), (.52, 1.0), (.58, 1.04), (.58, 1.2),
                     (.44, 1.26), (.30, 1.75), (.36, 1.79), (.36, 1.90), (.16, 1.96), (.08, 2.2), (0, 2.22)], segs=n,
                    mats=["brass", "gold", "gun", "gold", "gold", "gold", "gold", "brass", "brass", "gold", "gold", "brass", "brass", "gold", "gold", "gold"],
                    caps=(True, False), smooth=28)
        for i in range(4):
            with b.at(R("Z", 18 + 90 * i)):
                if lvl < 2:
                    with b.at(aim((.50, 0, 0), (1, 0, 0), up=(0, 0, 1))):
                        b.lathe([(.30, 0), (.30, .26), (.24, .32), (.20, .50)], segs=(10, 6)[lvl], mat="brass", caps=(False, False), smooth=25)
                fc = pl([(0, .30), (.10, .42), (.28, .85), (.50, 1.0), (.72, .95), (.88, .70), (.96, .42), (1, .10)])
                ts = [0, .10, .25, .42, .58, .74, .86, .94, .985, 1] if not lvl else ([0, .25, .55, .85, 1] if lvl == 1 else [0, .5, 1])
                rings = []
                for t in ts:
                    c = r * .195 * fc(t) if lvl < 2 else r * .195 * (.35, 1, .3)[ts.index(t)]
                    tw = math.radians(lerp(52, 20, t ** .7))
                    th = .13 * (1 - .75 * t)
                    sec = [(-.5, 0), (-.15, -1), (.25, -.7), (.5, 0), (.25, .9), (-.15, 1)] if lvl < 2 else [(-.5, 0), (0, -1), (.5, 0), (0, 1)]
                    x = lerp(.62, r, t)
                    rings.append([V((x, (q * math.cos(tw)) * c - h * th * math.sin(tw), q * math.sin(tw) * c + h * th * math.cos(tw))) for q, h in sec])
                b.loft(rings, mat="gold", smooth=50)


def nacelle(b, name, lvl, L):
    """Engine behind the propeller: shaft housing, gold gear drum, steam engine with cylinders."""
    p, d, _ = PROPS[name]
    n = (22, 12, 6)[lvl]
    with b.at(aim(p, V(p) + V(d), up=(0, 0, 1))):
        if lvl == 2:
            b.lathe([(.5, -L), (1.15, -L + .8), (1.15, -5), (1.8, -4.8), (1.8, -2.2), (.6, -.6)], segs=n, mat="gun")
            return
        b.lathe([(.16, -L), (.34, -L + .1), (.42, -L + .7), (.60, -L + .75), (.60, -L + 1.0), (.98, -L + 1.1), (1.16, -L + 1.3), (1.16, -6.0),
                 (1.34, -5.9), (1.34, -5.4), (1.50, -5.3), (1.84, -5.1), (1.92, -5.0), (1.92, -4.6), (1.80, -4.5), (1.80, -2.9), (1.92, -2.8),
                 (1.92, -2.4), (1.70, -2.2), (1.25, -2.05), (1.05, -1.6), (1.05, -1.1), (.80, -.95), (.80, -.66)], segs=n,
                mats=["gold", "gold", "brass", "brass", "gun", "gun", "gun", "brass", "brass", "gun", "gold", "gold", "gold", "gold", "gold",
                      "gold", "gold", "gold", "gold", "brass", "gun", "gun", "gun"], smooth=28)
        zs = [-L + 2.0 + i * 1.25 for i in range(int((L - 7.2) / 1.25) + 1)]
        for z in zs:                                # clamping rings of the engine casing
            b.lathe([(1.15, z - .09), (1.30, z - .09), (1.30, z + .09), (1.15, z + .09)], segs=n, mat="copper", caps=(False, False), smooth=20)
        if lvl:
            return
        for r, z, k in ((1.92, -4.8, 16), (1.92, -2.6, 16), (1.34, -5.65, 12)):
            studs(b, [((r * math.cos(a), r * math.sin(a), z), (math.cos(a), math.sin(a), 0)) for a in (TAU * i / k for i in range(k))], .07)
        for i in range(6):                          # cylinder rods along the casing
            a = TAU * (i + .5) / 6
            c, s = math.cos(a) * 1.36, math.sin(a) * 1.36
            rod(b, (c, s, -L + 1.5), (c, s, -5.9), .18, "copper", "brass", segs=7)
        for i in range(4):                          # gear ring in front of the drum
            a = TAU * i / 4 + .4
            pipe(b, [(1.5 * math.cos(a), 1.5 * math.sin(a), -5.2), (1.95 * math.cos(a), 1.95 * math.sin(a), -5.9),
                     (1.9 * math.cos(a + .3), 1.9 * math.sin(a + .3), -7.0), (1.2 * math.cos(a + .3), 1.2 * math.sin(a + .3), -7.6)], .11, "copper", segs=5, n=3)


def engines(b, lvl=0):
    nacelle(b, "propeller_1", lvl, 10.4)
    nacelle(b, "propeller_2", lvl, 9.4)
    (x, y, z), _, _ = PROPS["propeller_1"]
    for dy, r, h in ((6.6, .40, 2.6), (7.8, .46, 3.7), (9.0, .40, 2.9)):
        chimney(b, (x, y + dy, z + .95), r, h, lvl, mat="iron", cap="copper")
    # port outrigger: two trusses and a gangway from the cabin roof
    st = 6 if not lvl else 3
    for yy in (-17.9, -14.9):
        b.cyl((6.0, yy, 10.2), (x - .5, yy, z - 1.0), .20, segs=st, mat="brass", bevel=0)
        b.cyl((6.0, yy, 7.4), (x, yy, z - 1.1), .17, segs=st, mat="gun", bevel=0)
        b.cyl((x - .3, yy, z + 1.1), hull_p(yy, -28, .1), .13, segs=st, mat="brass", bevel=0)
        if not lvl:
            b.cyl((7.4, yy, 8.6), (7.5, yy, 11.4), .10, segs=6, mat="brass", bevel=0)
            with b.at(aim((x, yy - .2, z), (x, yy + 1, z))):
                b.lathe([(1.16, 0), (1.46, 0), (1.46, .4), (1.16, .4)], segs=22, mat="gold", caps=(False, False), smooth=20)
    if lvl < 2:
        for k in range(5 if not lvl else 1):
            w = 1.3 / (5 if not lvl else 1)
            board(b, T(7.55, -16.4 + w * (k - (2 if not lvl else 0)), 13.0), 3.3, w - .03, .12, "wood")
        if not lvl:
            for s in (-1, 1):
                rail(b, [(6.1, -16.4 + s * .68, 13.05), (9.0, -16.4 + s * .68, 13.05)], .95, lvl, step=1.0)
    # starboard aft outrigger
    x, y, z = PROPS["propeller_2"][0]
    for yy in (y - 8.3, y - 6.2):
        b.cyl((-4.6, yy, 10.1), (x + .9, yy, z - .6), .18, segs=st, mat="brass", bevel=0)
        b.cyl((-4.3, yy, 7.2), (x + .3, yy, z - 1.0), .15, segs=st, mat="gun", bevel=0)
        b.cyl((x + .3, yy, z + 1.1), hull_p(yy, 200, .1), .13, segs=st, mat="brass", bevel=0)
        if not lvl:
            with b.at(aim((x, yy - .2, z), (x, yy + 1, z))):
                b.lathe([(1.16, 0), (1.46, 0), (1.46, .4), (1.16, .4)], segs=22, mat="gold", caps=(False, False), smooth=20)
    for dy, r, h in ((-7.9, .36, 2.2), (-6.9, .36, 2.8)):
        chimney(b, (x, y + dy, z + .95), r, h, lvl, mat="iron", cap="copper")


# ---------------------------------------------------------------- fins
TOP_FIX = [(28.3, 25.7), (30.5, 25.1), (33, 24.5), (36.25, 23.6), (36.25, 29.55), (34.8, 28.95), (33.1, 27.95), (31, 27.1)]
TOP_RUD = [(36.65, 24.2), (38.7, 23.6), (38.85, 24.6), (39.4, 25.9), (40.4, 27.3), (42.0, 28.75), (43.6, 29.75), (41, 29.97), (38.3, 29.92), (36.65, 29.65)]
LOW_FIX = [(28.9, 16.0), (32.3, 14.75), (35, 14.1), (36.25, 13.8), (36.25, 18.3), (33, 17.6), (30.5, 16.8)]
LOW_RUD = [(36.65, 13.7), (39.4, 13.05), (42.5, 12.85), (41.6, 13.9), (40.6, 15.0), (39.4, 16.6), (38.5, 18.3), (36.65, 17.8)]
SIDE_FIX = [(30.3, 4.3), (33.3, 3.5), (36.25, 2.7), (36.25, 7.95), (34.7, 7.1), (32.5, 5.7)]
SIDE_ELE = [(36.65, 3.0), (38.5, 2.6), (38.9, 4.3), (39.6, 5.9), (40.6, 7.5), (41.6, 8.75), (39.2, 8.65), (36.65, 8.1)]


def fin(b, m, pts, lvl, bars=(), curls=(), th=.13):
    """Plate in the local X/Y plane with gold frame on both faces."""
    pts = ccw(pts)
    if lvl == 2:
        with b.at(m, T(0, 0, -.2)):
            b.prism(pts, .4, mat="green", side_mat="gold", bevel=0)
        return
    for s in (1, -1):
        with b.at(m, S(1, 1, s)):
            b.prism(pts, th, mat="green", bevel=0, back=False)
            border(b, pts, .36, .30, "gold", seat=bool(lvl))
            for p, q in bars:
                beam(b, (*p, th), (*q, th), .26, .22, "gold", faces="yYZ")
            if not lvl:
                n = len(pts)
                o = offset(pts, .18)
                studs(b, [((*V((*o[i], 0)).lerp(V((*o[(i + 1) % n], 0)), (k + .5) / c).xy, .30), (0, 0, 1))
                          for i in range(n) for c in [max(1, round(math.dist(o[i], o[(i + 1) % n]) / 1.1))] for k in range(c)], .055)
                for line, ends in curls:
                    scroll(b, T(0, 0, th), line, ends, r=.075)


SIDE = V((1, 0, 0))


def _plane(vertical=True, s=1):
    """Local x = ship y, local y = z (or x for the side fins)."""
    from mathutils import Matrix
    if vertical:
        return Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return Matrix(((0, s, 0, 0), (1, 0, 0, 0), (0, 0, 1, AX), (0, 0, 0, 1)))


def fins(b, lvl=0):
    m = _plane()
    fin(b, m, TOP_FIX, lvl, [((31.0, 26.6), (36.2, 26.6))], [([(32.2, 25.6), (33.6, 25.9), (35.2, 25.3)], [(0, 1, .24), (1, 1, .34)]),
                                                         ([(33.3, 27.2), (34.4, 27.5), (35.3, 28.3)], [(0, 1, .22), (1, 1, .32)])])
    fin(b, m, LOW_FIX, lvl, [((31.6, 16.3), (36.2, 16.3))], [([(32.0, 15.5), (33.5, 15.3), (35.1, 15.6)], [(0, -1, .22), (1, -1, .34)]),
                                                       ([(33.0, 16.9), (34.2, 17.1), (35.3, 17.3)], [(0, -1, .16), (1, -1, .26)])])
    for s in (1, -1):
        fin(b, _plane(False, s), SIDE_FIX, lvl, [], [([(32.6, 4.8), (34.0, 4.8), (35.1, 5.9)], [(0, 1, .22), (1, 1, .36)])])
    if lvl < 2:                                     # hinges on the rudder posts
        for z in (24.4, 26.6, 28.9, 14.3, 16.3, 17.6):
            b.cyl((0, HINGE_Y, z - .28), (0, HINGE_Y, z + .28), .26, segs=(10, 5)[lvl], mat="brass", bevel=0)
        for x in (3.4, 5.4, 7.4):
            for s in (1, -1):
                b.cyl((s * (x - .28), HINGE_Y, AX), (s * (x + .28), HINGE_Y, AX), .26, segs=(10, 5)[lvl], mat="brass", bevel=0)


def rudder(b, lvl=0):
    m = _plane()
    fin(b, m, TOP_RUD, lvl, [((36.7, 26.6), (39.7, 26.6))], [([(37.6, 27.7), (39.0, 28.2), (40.6, 28.8)], [(0, 1, .34), (1, -1, .28)]),
                                                       ([(37.3, 25.4), (37.9, 25.6), (38.4, 25.9)], [(0, 1, .22), (1, -1, .16)])])
    fin(b, m, LOW_RUD, lvl, [((36.7, 16.3), (39.4, 16.3))], [([(37.5, 14.9), (38.8, 14.5), (40.2, 14.1)], [(0, -1, .34), (1, 1, .26)])])


def elevator(b, lvl=0):
    for s in (1, -1):
        fin(b, _plane(False, s), SIDE_ELE, lvl, [], [([(37.5, 5.0), (38.4, 6.1), (39.4, 7.3)], [(0, 1, .34), (1, -1, .28)])])


# ---------------------------------------------------------------- gondola
def plan(y0, y1, w, r0=0.0, r1=0.0, n=8):
    """Deck outline, counter-clockwise from above. r0/r1: length of the round bow/stern end (0 = square)."""
    o = []
    if r0:
        o += [(-w * math.cos(t), y0 + r0 - r0 * math.sin(t)) for t in linspace(0, math.pi, n + 1)]
    else:
        o += [(-w, y0), (w, y0)]
    if r1:
        o += [(w * math.cos(t), y1 - r1 + r1 * math.sin(t)) for t in linspace(0, math.pi, n + 1)]
    else:
        o += [(w, y1), (-w, y1)]
    return o


def platform(b, pts, z0, z1, lvl, side="green", lip=.16, top="wood"):
    """Deck slab with brass lips above and below."""
    with b.at(T(0, 0, z0)):
        b.prism(pts, z1 - z0, mat=top, side_mat=side, bevel=0)
        if lvl == 2:
            return
        big = offset(pts, -lip)
        for z in (0, z1 - z0 - lip * 1.1):
            border(b, big, lip + .10, lip * 1.15, "gold", z=z, seat=bool(lvl))


def walk(pts, step, a=None, skip=.0):
    """Evenly spread (point, outward normal) along an outline (closed), optionally only where a(p) holds."""
    n = len(pts)
    seg = [(V((*pts[i], 0)), V((*pts[(i + 1) % n], 0))) for i in range(n)]
    total = sum((q - p).length for p, q in seg)
    k = max(1, round(total / step))
    out = []
    want = [(i + .5) * total / k for i in range(k)]
    acc = 0
    for p, q in seg:
        L = (q - p).length
        for w in want:
            if acc <= w < acc + L:
                d = (q - p) / L
                out.append((p + d * (w - acc), V((d.y, -d.x, 0))))
        acc += L
    return [o for o in out if a is None or a(o[0])]


def belly(b, lvl):
    """Clinker-built keel of timber with brass frames."""
    W = smooth_fn([(-32.9, .3), (-30.2, 2.6), (-26.4, 4.4), (-20, 5.6), (-12, 6.2), (0, 6.5), (14, 6.5), (20, 5.7), (23.5, 4.0), (26.2, .6)])
    Z = smooth_fn([(-32.9, 5.8), (-30.2, 4.6), (-26.4, 3.6), (-20, 2.75), (-12, 2.35), (0, 2.1), (14, 2.2), (19, 2.9), (23, 4.3), (26.2, 5.9)])

    def P(y, f, off=0.0):
        a = math.pi * f
        w, z = W(y) + off, Z(y)
        c, s = math.cos(a), math.sin(a)
        return V((w * math.copysign(abs(c) ** .75, c), y, 6.1 - (6.1 - z + off) * s ** .8))
    y0, y1 = -32.9, 26.2
    if lvl:
        k = (9, 6)[lvl - 1]
        sheet(b, lambda u, v: P(lerp(y0, y1, u), 1 - v), k, 8 - lvl, "wood")
    else:
        n = 18
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            port = i < n / 2
            fa, fb = (f0, f1) if port else (f1, f0)          # fb = the edge towards the keel

            def Q(u, v, d=None):
                o = lerp(.0, .09, v) if d is None else d
                return P(lerp(y0, y1, u), lerp(fa, fb, v), o)
            us = [0, .03, .07, .12, .18, .25, .33, .42, .52, .62, .70, .77, .83, .88, .92, .96, 1]
            sheet(b, lambda u, v: Q(u, v), us, 2, "wood", flip=port, smooth=35)
            sheet(b, lambda u, v: Q(u, 1, .09 * (1 - v) - .01), us, 2, "wood", flip=port, smooth=35)
    for y in (-30.0, -26.5, -22.8, -19.1, -15.4, -11.7, -8.0, -4.3, 16.5, 20.0, 23.4) if lvl < 2 else ():
        k = 15 if not lvl else 7
        prof = [(-.22, .02), (-.15, .22), (.15, .22), (.22, .02)]
        if lvl:
            prof = [(-.22, .02), (0, .22), (.22, .02)]
        pc = b.loft([[P(y + dy, f, h) for f in linspace(.0, 1, k)] for dy, h in prof], mat="brass" if lvl else "gold", closed=False, caps=(False, False), smooth=30)
        if not lvl:
            studs(b, [(P(y, f, .22), P(y, f, 1.2) - P(y, f, .2)) for f in linspace(.06, .94, 12)], .05)


def cabin_windows(b, pts, z, w, h, step, lvl, a=None, pil=True):
    for p, n in walk(pts, step, a):
        window(b, face((p.x, p.y, z), n), w, h, lvl)
        if pil and lvl < 1:
            t = V((-n.y, n.x, 0))
            q = p + t * step / 2
            with b.at(face((q.x, q.y, z + h / 2 - .2), n)):
                board(b, T(0, 0, .04) @ R("Z", 90), h + 1.1, .20, .16, "copper", faces="yYZ")


def gondola(b, lvl=0):
    far = lvl == 2
    belly(b, lvl)
    # --- main deck and forward cabin
    deck = plan(-38.3, -18.6, 6.5, 7.6, n=12 if not lvl else 6)
    platform(b, deck, 5.95, 6.6, lvl)
    cab = plan(-35.9, -18.4, 5.0, 5.6, n=10 if not lvl else 5)
    with b.at(T(0, 0, 6.6)):
        b.prism(cab, 3.6, mat="dark", side_mat="wood", bevel=0)
        if not lvl:
            border(b, offset(cab, -.10), .2, .9, "copper", z=0, c=.05)
            for z in (1.35, 2.2, 3.05):              # lap boards
                border(b, offset(cab, -.045), .1, .10, "wood", z=z, seat=True)
    platform(b, plan(-36.4, -18.4, 5.5, 5.9, n=12 if not lvl else 6), 10.2, 10.6, lvl, side="brass", lip=.14)
    if not far:
        fore = lambda p: p.y < -19.6
        cabin_windows(b, cab, 7.65, 1.25, 2.15, 2.02, lvl, fore)
        edge = [p for p in offset(deck, .12)]
        rail(b, [(*p, 6.6) for p in edge[:len(edge) - 2]], 1.05, lvl, step=2.1)
        edge = offset(plan(-36.4, -18.4, 5.5, 5.9, n=12 if not lvl else 6), .12)
        rail(b, [(*p, 10.6) for p in edge[:len(edge) - 2]], 1.0, lvl, step=2.1)
        for s in (-1, 1):                           # side rails of both decks up to the mid block
            rail(b, [(s * 6.38, -30.7, 6.6), (s * 6.38, -18.8, 6.6)], 1.05, lvl, step=2.1)
            rail(b, [(s * 5.38, -30.5, 10.6), (s * 5.38, -18.8, 10.6)], 1.0, lvl, step=2.1)
        if not lvl:
            for p, n in walk(deck, 2.1, lambda p: p.y < -19):      # corbels below the deck
                with b.at(face((p.x - n.x * .5, p.y - n.y * .5, 5.96), n)):
                    b.prism([(-.10, -.75), (.10, -.75), (.10, 0), (-.10, 0)], .42, mat="brass", bevel=0, taper=1.0)
        lantern(b, (0, -37.9, 6.6), 1.5, lvl)
        for s in (-1, 1):
            lantern(b, (s * 6.2, -19.3, 9.2), 1.1, lvl, hang=True, arm=(s * 5.1, -19.3, 9.5))
    # --- green mid block with the gear
    with b.at(T(0, 0, 5.3)):
        b.prism(plan(-18.8, -6.1, 6.45), 5.0, mat="wood", side_mat="green", bevel=0)
    platform(b, plan(-18.9, -6.3, 6.5), 10.1, 10.5, lvl, side="brass", lip=.16)
    if not far:
        platform(b, plan(-18.9, -6.3, 6.5), 5.1, 5.5, lvl, side="brass", lip=.16)
        for s in (-1, 1):
            m = face((s * 6.45, -12.55, 7.8), (s, 0, 0))
            framed(b, m, rect(11.9, 3.9), .10, .24, .20, "green", "brass")
            with b.at(m):
                if not lvl:
                    border(b, rect(10.9, 3.0, .35), .07, .15, "gold", z=.02)
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            scroll(b, T(0, 0, .12), [(sx * 5.1, sy * .75), (sx * 4.92, sy * 1.18), (sx * 4.4, sy * 1.28)], [(0, sx * sy, .13), (1, -sx * sy, .13)], r=.045)
                    studs(b, [((x, y * 1.83, .22), (0, 0, 1)) for y in (-1, 1) for x in linspace(-5.7, 5.7, 15)], .05)
                gear(b, T(0, 0, .10), 1.45, 12, .20, 6 if not lvl else 3)
            rail(b, [(s * 6.4, -18.6, 10.5), (s * 6.4, -16.2, 10.5)], 1.0, lvl, step=2.1)
    # --- upper cabin, domes and the roof deck
    with b.at(T(0, 0, 10.5)):
        b.prism(plan(-16.0, -6.2, 5.6), 2.4, mat="dark", side_mat="wood", bevel=0)
    platform(b, plan(-16.4, -6.2, 6.1), 12.85, 13.15, lvl, side="brass", lip=.12)
    if not far:
        for s in (-1, 1):
            for y in (-14.4, -12.3, -10.2, -8.1):
                window(b, face((s * 5.6, y, 10.95), (s, 0, 0)), 1.3, 1.65, lvl)
            if not lvl:
                for y in (-15.6, -13.35, -11.25, -9.15, -6.9):
                    board(b, face((s * 5.62, y, 11.7), (s, 0, 0)) @ R("Z", 90), 2.3, .2, .14, "copper", faces="yYZ")
            rail(b, [(s * 5.95, -15.7 if s < 0 else -15.6, 13.15), (s * 5.95, -11.0, 13.15)], .95, lvl, step=2.1)
            dome(b, (s * 4.75, -8.3, 13.1), 1.55, 1.75, lvl)
        for x in (-3.4, 0, 3.4):
            window(b, face((x, -16.0, 10.95), (0, -1, 0)), 1.3, 1.65, lvl)
        rail(b, [(-5.95, -16.25, 13.15), (5.95, -16.25, 13.15)], .95, lvl, step=2.1)
    gate_block(b, lvl)
    stern(b, lvl)
    suspension(b, lvl)


def gate_block(b, lvl):
    """The heavy hangar section y -6.2 .. 19.2 with the gate in the port wall."""
    y0, y1, x, z0, z1 = -6.2, 19.2, 6.8, 2.6, 13.1
    gx, gy, gz = GATE
    o0, o1 = gy - 6.4, gy + 6.4                      # hole in the port wall
    far = lvl == 2

    def wall(ya, yb, za, zb, s=1, mat="green"):
        g = [0, .12, .5, .88, 1] if not lvl else 2
        sheet(b, lambda u, v: V((s * x, lerp(ya, yb, u), lerp(za, zb, v))), g, g, mat, flip=s < 0)
    wall(y0, o0, z0, z1)
    wall(o1, y1, z0, z1)
    wall(o0, o1, gz + 8.3, z1)
    wall(o0, o1, z0, gz)
    wall(y0, y1, z0, z1, -1)
    for y, d in ((y0, -1), (y1, 1)):
        sheet(b, lambda u, v: V((lerp(-x, x, u), y, lerp(z0, z1, v))), 2, 2, "green", flip=d > 0)
    sheet(b, lambda u, v: V((lerp(-x, x, u), lerp(y0, y1, v), z0)), 2, 2, "dark", flip=True)
    platform(b, plan(y0 - .15, y1 + .15, x + .1), z1, z1 + .35, lvl, side="brass", lip=.16, top="gun")
    if far:
        return
    platform(b, plan(y0 - .1, y1 + .1, x), 2.5, 2.95, lvl, side="brass", lip=.14, top="dark")
    roof = z1 + .35
    # steam mains along the roof edge, as above the gate on the reference
    for s in (-1, 1):
        for i, (dx, r) in enumerate(((.55, .26), (1.25, .30), (1.95, .22))):
            xx = s * (x - dx)
            b.cyl((xx, y0 + .6, roof + .42), (xx, y1 - .8, roof + .42), r, segs=(10, 5)[lvl], mat=("copper", "gun", "brass")[i], bevel=0)
            if not lvl:
                for y in linspace(y0 + 1.2, y1 - 1.4, 9):
                    with b.at(aim((xx, y - .14, roof + .42), (xx, y + 1, roof + .42))):
                        b.lathe([(r, 0), (r + .09, 0), (r + .09, .28), (r, .28)], segs=10, mat="gold", caps=(False, False), smooth=20)
        if not lvl:
            for y in linspace(y0 + 1.9, y1 - 2.1, 6):
                board(b, T(s * (x - 1.25), y, roof + .08), 2.2, .25, .16, "dark", faces="xXyYZ")
        rail(b, [(s * (x - .05), y0 + .2, roof), (s * (x - .05), y1 - .2, roof)], .95, lvl, step=2.1)
    # port flanks: framed panels, pipes, balconies with crates, lanterns
    for yc, sg in ((-3.95, -1), (16.95, 1)):
        m = face((x, yc, 8.5), (1, 0, 0))
        framed(b, m, rect(3.7, 7.6, .5), .08, .20, .18)
        px = x + .62
        for dy, r, top in ((-.95, .40, 16.9 if sg > 0 else 14.7), (.35, .46, 18.2 if sg > 0 else 15.6)):
            y = yc + dy * (1 if sg > 0 else 1)
            b.cyl((px, y, 5.2), (px, y, z1 - .2), r * .82, segs=(12, 6)[lvl], mat="gun", bevel=0)
            chimney(b, (px, y, z1 - .2), r, top - z1 + .2, lvl, mat="iron", cap="copper")
            if not lvl:
                for z in (5.4, 7.6, 9.8, 11.9):
                    with b.at(T(px, y, z)):
                        b.lathe([(r * .82, 0), (r * 1.1, 0), (r * 1.1, .26), (r * .82, .26)], segs=12, mat="brass", caps=(False, False), smooth=20)
                with b.at(T(px - .35, y, 12.4)):
                    b.box((.8, r * 2.6, .24), mat="brass", bevel=.03)
        pl_ = [(x - .05, yc - 1.95), (x + 1.75, yc - 1.95), (x + 1.75, yc + 1.95), (x - .05, yc + 1.95)]
        platform(b, pl_, 4.75, 5.1, lvl, side="brass", lip=.10)
        rail(b, [(x + .1, yc - 1.85, 5.1), (x + 1.65, yc - 1.85, 5.1), (x + 1.65, yc + 1.85, 5.1), (x + .1, yc + 1.85, 5.1)], 1.0, lvl, step=1.3)
        if not lvl:
            crate(b, T(x + .95, yc + 1.15, 5.1), (1.1, 1.15, 1.15))
            crate(b, T(x + .95, yc - 1.2, 5.1) @ R("Z", 7), (1.0, 1.0, .95))
            for dy in (-1.5, 1.5):                   # consoles
                beam(b, (x + .05, yc + dy, 3.5), (x + 1.55, yc + dy, 4.75), .16, .2, "brass")
            lantern(b, (x + 1.15, yc + sg * 2.45, 9.4), 1.25, lvl, hang=True, arm=(x + .05, yc + sg * 2.45, 9.7))
        else:
            lantern(b, (x + 1.0, yc + sg * 2.45, 9.4), 1.25, lvl, hang=True)
    # starboard wall: tall hangar windows between brass pilasters, gear in the middle
    for i, yc in enumerate((-3.6, .55, 12.45, 16.6)):
        m = face((-x, yc, 4.9), (-1, 0, 0))
        window(b, m, 2.7, 6.3, lvl, fw=.22, depth=.24, bars=(2, 5))
    mid = face((-x, gy, 8.0), (-1, 0, 0))
    framed(b, mid, rect(6.6, 7.2, .8), .10, .28, .24)
    with b.at(mid):
        gear(b, T(0, 0, .10), 2.1, 14, .24, 6)
        if not lvl:
            border(b, rect(5.6, 6.2, .6), .08, .16, "gold", z=.02)
            for s in (-1, 1):
                for t in (-1, 1):
                    scroll(b, T(0, 0, .12), [(s * 2.45, t * 1.9), (s * 2.1, t * 2.5), (s * 1.3, t * 2.75)], [(0, s * t, .2), (1, -s * t, .24)], r=.06)
    for yc in (-5.7, -1.5, 2.65, 10.35, 14.55, 18.7):
        board(b, face((-x, yc, 7.9), (-1, 0, 0)) @ R("Z", 90), 9.6, .42, .26, "gold", faces="yYZ")
    if not lvl:
        studs(b, [((-x - .13, yc + d, z), (-1, 0, 0)) for yc in (-5.7, -1.5, 2.65, 10.35, 14.55, 18.7) for z in linspace(3.5, 12.3, 12) for d in (-.13, .13)], .045)
        straps = [face((x, y, 7.8), (1, 0, 0)) for y in (-6.0, -2.02, 15.02, 19.0)]
        for yy, d in ((y0, -1), (y1, 1)):
            straps += [face((xx, yy, 7.8), (0, d, 0)) for xx in (-6.6, -4.4, -2.2, 0, 2.2, 4.4, 6.6)]
        for m in straps:
            board(b, m @ T(0, 0, .015) @ R("Z", 90), 10.2, .34, .035, "green", faces="yYZ")
            studs(b, [(m @ V((q, h, .033)), m.to_3x3() @ V((0, 0, 1))) for q in (-.11, .11) for h in linspace(-4.9, 4.9, 8)], .045, "iron")
    for s in (-1, 1):                                # domes on the aft corners
        dome(b, (s * 4.9, 17.5, roof - .05), 1.55, 1.8, lvl)
        for y in (20.9, 22.3):                       # tall stacks behind the gate block
            if not lvl or s > 0:
                chimney(b, (s * 5.9, y, 5.6), .52 if y > 21 else .44, 12.1 if y > 21 else 11.0, lvl, mat="iron", cap="copper")


def gate_frame(b, lvl=0):
    """Green octagon with gold borders around the gate (own node)."""
    c, d = 1.15, 1.9
    hy, top = 6.72, 8.52
    oy, oz0, oz1 = 8.35, -1.45, 9.62
    inner = [(-hy, 0), (hy, 0), (hy, top - c), (hy - c, top), (-hy + c, top), (-hy, top - c)]
    outer = [(-oy + d * .7, oz0), (oy - d * .7, oz0), (oy, oz0 + d * .7), (oy, oz1 - d), (oy - d, oz1), (-oy + d, oz1), (-oy, oz1 - d), (-oy, oz0 + d * .7)]
    with b.at(T(*GATE) @ face((0, 0, 0), (1, 0, 0))):
        f = .46
        ring = [(-hy, .0), (hy, .0), (hy, .02), (hy, top - c), (hy - c, top), (-hy + c, top), (-hy, top - c), (-hy, .02)]
        rows = [[V((*p, -.1)) for p in outer], [V((*p, f)) for p in outer], [V((*p, f)) for p in ring], [V((*p, -.62)) for p in ring]]
        b.loft(rows, mats=["brass", "green", "brass"], caps=(False, False), smooth=20)
        if lvl == 2:
            return
        border(b, outer, .26, .20, "gold", z=f - .02, seat=bool(lvl))
        border(b, offset(ccw(inner), -.30), .30, .20, "gold", z=f - .02, seat=bool(lvl))
        if lvl:
            return
        mid = offset(ccw(outer), .80)
        n = len(mid)
        spots = []
        for i in range(n):
            p, q = V((*mid[i], f)), V((*mid[(i + 1) % n], f))
            k = max(1, round((q - p).length / 1.5))
            spots += [p.lerp(q, j / k) for j in range(k)]
        for p in spots:
            with b.at(T(*p)):
                b.lathe([(.17, 0), (.17, .07), (.10, .12), (0, .13)], segs=8, mat="gold", caps=(False, False), smooth=25)
    gx, gy, gz = GATE
    for s in (-1, 1):
        lantern(b, (gx + 1.25, gy + s * 7.5, gz + 6.9), 1.35, lvl, hang=True, arm=(gx + .45, gy + s * 7.5, gz + 7.3))


def bay(b, lvl=0):
    """Plain view into the gate for outside shots.

    hangar.glb is larger than the gondola (20 m deep against 13.6 m), so never show it together with the outside:
    switch between the two at the gate (portal)."""
    x0, x1, y0, y1, z0, z1 = -6.5, 6.2, -5.9, 18.9, G.SILL, 12.9
    if lvl:
        y0, y1, z1 = -.2, 13.2, 12.45
    gy = GATE[1]

    def quad(P, mat="wood", flip=False, n=(2, 2)):
        sheet(b, P, n[0], n[1], mat, flip=flip)
    if lvl:
        quad(lambda u, v: V((lerp(x0, x1 + .7, u), lerp(y0, y1, v), z0)))
    else:
        k = 12
        w = (x1 + .6 - x0) / k
        for i in range(k):
            xx = x0 + w * (i + .5)
            sheet(b, lambda u, v: V((xx + (.5 - v) * (w - .03), lerp(y0, y1, u), z0)), 2, 2, "wood")
    quad(lambda u, v: V((x0, lerp(y0, y1, u), lerp(z0, z1, v))), "wood")
    quad(lambda u, v: V((lerp(x0, x1, u), y0, lerp(z0, z1, v))), "wood", True)
    quad(lambda u, v: V((lerp(x0, x1, u), y1, lerp(z0, z1, v))), "wood")
    quad(lambda u, v: V((lerp(x0, x1, u), lerp(y0, y1, v), z1)), "dark", True)
    if lvl == 2:
        return
    if not lvl:
        # inner side of the port wall, where the open leaves rest
        for a, c in ((y0, gy - 6.4), (gy + 6.4, y1)):
            quad(lambda u, v: V((x1, lerp(a, c, u), lerp(z0, z1, v))), "wood", True)
        quad(lambda u, v: V((x1, lerp(gy - 6.4, gy + 6.4, u), lerp(z0 + 8.4, z1, v))), "wood", True)
        for y in linspace(y0 + .6, y1 - .6, 7):      # frames
            beam(b, (x0 + .2, y, z0), (x0 + .2, y, z1), .34, .4, "gun", up=(1, 0, 0), faces="yYZ")
            beam(b, (x0, y, z1 - .25), (x1, y, z1 - .25), .30, .5, "gun", faces="yYz")
            beam(b, (x0 + .2, y, z1 - 2.2), (x0 + 2.2, y, z1 - .3), .24, .28, "brass", up=(1, 0, 1), faces="yYzZ")
        for z in (z0 + 2.6, z0 + 5.4):
            beam(b, (x0 + .1, y0, z), (x0 + .1, y1, z), .26, .22, "copper", up=(1, 0, 0), faces="yYZ")
        for (dx, dy, dz, s) in ((-4.9, -3.9, 0, 1.5), (-5.0, -2.2, 0, 1.3), (-4.8, -3.2, 1.5, 1.25), (-4.9, 15.9, 0, 1.6), (-3.2, 16.6, 0, 1.3), (-4.6, 16.2, 1.6, 1.2),
                                (-5.0, 12.6, 0, 1.35)):
            crate(b, T(dx, dy, z0 + dz) @ R("Z", 11 * dy % 17 - 8), (s, s, s))
        for x, y in ((-1.6, -4.9), (-.6, -5.0), (-1.2, 17.9)):
            barrel(b, T(x, y, z0), .45, 1.15, lvl=1)
    for y in linspace(gy - 5, gy + 5, 4) if not lvl else ():
        pendant(b, (2.6, y, z1), 1.5, .62, lvl)
    for s in (-1, 1):
        if not lvl:
            lantern(b, (x1 - .6, gy + s * 6.9, z0 + 6.4), 1.1, hang=True, arm=(x1, gy + s * 6.9, z0 + 6.8))


def stern(b, lvl):
    far = lvl == 2
    body = plan(18.8, 27.6, 5.0, 0, 4.6, n=10 if not lvl else 5)
    with b.at(T(0, 0, 5.9)):
        b.prism(body, 4.4, mat="wood", side_mat="wood", bevel=0)
        if not lvl:
            border(b, offset(body, -.10), .2, .8, "copper", z=.6, c=.05)
            for z in (1.9, 2.75, 3.6):
                border(b, offset(body, -.045), .1, .10, "wood", z=z, seat=True)
    deck = plan(18.8, 29.8, 5.9, 0, 5.4, n=12 if not lvl else 6)
    platform(b, deck, 5.95, 6.5, lvl)
    top = plan(18.8, 28.7, 5.6, 0, 5.0, n=12 if not lvl else 6)
    platform(b, top, 10.15, 10.55, lvl, side="brass", lip=.14)
    if far:
        return
    aft = lambda p: p.y > 23.6
    cabin_windows(b, body, 7.45, 1.2, 2.1, 2.0, lvl, aft)
    for o, z, h in ((deck, 6.5, 1.05), (top, 10.55, 1.0)):
        e = offset(o, .12)
        rail(b, [(*e[1], z)] + [(*p, z) for p in e[2:]] + [(*e[0], z)], h, lvl)
    for s in (-1, 1):
        # green quarter panel with the concave lower edge and its scroll
        arc = [(.0 + 3.9 * math.sin(t), 3.75 - 2.9 * math.cos(t)) for t in linspace(.35, math.pi / 2, 6)]
        pts = [(-.2, 0), (1.0, .0)] + arc + [(4.4, 3.75), (-.2, 3.75)]
        m = face((s * 5.02, 19.4, 6.5), (s, 0, 0))
        if s < 0:
            pts = [(-p, q) for p, q in pts]
        framed(b, m, pts, .22, .20, .36, convex=False)
        if not lvl:
            scroll(b, m @ T(0, 0, .22), [(s * 1.0, 1.8), (s * 1.4, 2.9), (s * 2.9, 3.2)], [(0, -s, .28), (1, s, .3)], r=.07)
            studs(b, [(m @ V((s * x, 3.62, .36)), (s, 0, 0)) for x in linspace(.2, 4.0, 7)], .05)
            lantern(b, (s * 6.0, 24.2, 9.5), 1.1, lvl, hang=True, arm=(s * 5.0, 24.2, 9.8))
    if not lvl:
        for p, n in walk(deck, 2.1, lambda p: p.y > 20):
            with b.at(face((p.x - n.x * .5, p.y - n.y * .5, 5.96), n)):
                b.prism([(-.10, -.75), (.10, -.75), (.10, 0), (-.10, 0)], .42, mat="brass", bevel=0)


def strut(b, p, q, r, lvl, mat="brass", ball=True):
    b.cyl(p, q, r, segs=(7, 4, 3)[lvl], mat=mat, bevel=0, caps=(False, False))
    if lvl or not ball:
        return
    for a, c in ((p, q), (q, p)):
        with b.at(aim(a, c)):
            b.lathe([(r * 1.2, -r * 1.5), (r * 2.0, 0), (r * 1.2, r * 1.6), (r * 1.2, r * 4)], segs=5, mat="gold", caps=(False, False))


def suspension(b, lvl):
    """Struts and ropes between gondola and hull."""
    for s in (-1, 1):
        for y, x, z, da, a in ((-32.2, 3.3, 10.6, 2.4, -66), (-25.4, 4.2, 10.6, 2.6, -62), (23.0, 4.0, 10.55, 2.5, -62), (26.8, 2.9, 10.55, 2.2, -68)):
            for d in (-da, da):
                strut(b, (s * x, y, z), hull_p(y + d, a if s > 0 else 180 - a, .05), .17, lvl, "copper" if d > 0 else "brass")
        if lvl == 2:
            continue
        for y in (-13.6, -10.4, -2.5, 2.0, 6.5, 11.0, 15.0):
            z = 13.45 if y > -6 else 13.15
            strut(b, (s * 3.6, y, z), hull_p(y, (-58 if s > 0 else 238), .05), .15, lvl, "copper")
        # long crossed stays that hold the gate section
        for y, d, a in ((-5.2, -6.0, -33), (-5.2, 5.0, -38), (6.5, -6.6, -40), (6.5, 6.0, -33), (18.4, -6.2, -36), (18.4, 5.0, -38)):
            strut(b, (s * 6.5, y, 13.45), hull_p(y + d, a if s > 0 else 180 - a, .1), .085, lvl, "gold")
        # ropes at bow and stern
        for p, y, a in (((3.2, -35.0, 11.5), -40.2, -45), ((5.0, -31.6, 11.5), -40.2, -15), ((2.0, -36.0, 11.5), -35.3, -75), ((5.3, -28.0, 11.5), -35.3, -45),
                        ((4.9, 24.5, 11.5), 32.5, -45), ((3.0, 28.0, 11.5), 32.5, -75), ((5.5, 21.0, 11.5), 27.1, -45)):
            q = hull_p(y, a if s > 0 else 180 - a, .2)
            p = V((p[0] * s, p[1], p[2]))
            b.tube([p, q], .045, segs=4 if not lvl else 3, mat="leather", caps=(False, False))
            if not lvl:
                with b.at(aim(p, q)):
                    b.lathe([(.05, .5), (.10, .6), (.10, 1.15), (.05, 1.25)], segs=6, mat="brass", caps=(False, False))


# ---------------------------------------------------------------- landing gear
def legs(b, lvl=0):
    for x, y, r, h in ((6.0, -33.2, 3.5, 2.0), (6.0, 28.2, 3.5, 2.0), (4.2, -25.4, 2.6, 1.8), (4.2, 21.9, 2.5, 1.8)):
        for s in (-1, 1):
            n = ((26, 12, 6) if r > 3 else (18, 10, 5))[lvl]
            with b.at(T(s * x, y, 0)):
                if lvl == 2:
                    b.lathe([(r, 0), (r * .9, h * .4), (r * .5, h * .5), (r * .35, h)], segs=n, mat="gold", caps=(False, True))
                else:
                    b.lathe([(r, 0), (r, h * .12), (r * .95, h * .17), (r * .90, h * .17), (r * .84, h * .42), (r * .78, h * .46), (r * .62, h * .48), (r * .58, h * .66),
                             (r * .54, h * .70), (r * .38, h * .72), (r * .36, h * .90), (r * .30, h * .97), (0, h)], segs=n,
                            mats=["gold", "brass", "brass", "gold", "gold", "brass", "gold", "gold", "brass", "gun", "gun", "gun"], caps=(True, False), smooth=18)
                if not lvl:
                    studs(b, [((r * .925 * math.cos(a), r * .925 * math.sin(a), h * .17), (0, 0, 1)) for a in (TAU * i / 20 for i in range(12))], .09)
                    for i in range(10):                  # ribs on the shoe
                        a = TAU * (i + .5) / 10
                        c, q = math.cos(a), math.sin(a)
                        b.tube([(r * .885 * c, r * .885 * q, h * .2), (r * .83 * c, r * .83 * q, h * .44)], .07, segs=4, mat="brass", caps=(False, False))
            k = r / 3.5
            top = 6.0
            ty = y + (2.3 if y < 0 else -2.3) * k           # legs lean towards the middle of the ship
            tx = s * (x - 1.6)
            for dx, dy, mat in ((-.75, -.7, 0), (.75, -.7, 1), (-.75, .7, 1), (.75, .7, 0)):
                p = (s * x + dx * .7 * k, y + dy * .7 * k, h * .9)
                q = (tx + dx * k, ty + dy * 1.6 * k, top)
                if lvl == 2:
                    if mat:
                        b.cyl(p, q, .25 * k, segs=3, mat="gun", bevel=0, caps=(False, False))
                elif lvl == 1:
                    b.cyl(p, q, .22 * k, segs=5, mat="gun", bevel=0, caps=(False, False))
                else:
                    rod(b, p, q, .29 * k, "iron", "brass" if mat else "copper", segs=9)
            if not lvl:
                for z in (.42, .68):
                    a = [V((s * x + dx * .7 * k, y + dy * .7 * k, h * .9)).lerp(V((tx + dx * k, ty + dy * 1.6 * k, top)), z)
                         for dx, dy in ((-.75, -.7), (.75, -.7), (.75, .7), (-.75, .7))]
                    for p, q in zip(a, a[1:] + a[:1]):
                        b.cyl(p, q, .07, segs=5, mat="brass", bevel=0, caps=(False, False))


def table(lvl):
    def f(fn, *a):
        return lambda b: fn(b, *a, lvl) if a else fn(b, lvl)
    t = {
        "hull": Node(f(hull), pivot=(0, 0, AX)),
        "gondola": Node(f(gondola), pivot=(0, 0, 6)),
        "engines": Node(f(engines), pivot=(0, 0, 12)),
        "gate_frame": Node(f(gate_frame), pivot=GATE),
        "bay": Node(f(bay), pivot=GATE),
        "landing_legs": Node(f(legs), pivot=(0, 0, 6)),
        "fins": Node(f(fins), pivot=(0, HINGE_Y, AX)),
        "rudder": Node(f(rudder), pivot=(0, HINGE_Y, AX)),
        "elevator": Node(f(elevator), pivot=(0, HINGE_Y, AX)),
    }
    for n in PROPS:
        t[n] = Node(f(propeller, n), pivot=PROPS[n][0])
    t.update(G.nodes(Node, GATE, lvl, open_=True, leaf_lvl=max(1, lvl)))
    return t


ASSETS = {
    "airship": Asset(nodes=table(0), budget=150000, size=(None, 90, 30), tol=.02, ao=1.6),
    "airship_lod1": Asset(nodes=table(1), budget=30000, size=(None, 90, 30), tol=.02, ao=2.0),
    "airship_far": Asset(nodes=table(2), budget=4000, size=(None, 90, 30), tol=.03, ao=2.5),
}
