"""M3-FORTRESS built structures: anchor tower, walls, gate, lift engine, dock with mooring arm.

Run: blender/run.sh blender/build_assets.py -- mission3/structures [asset ...]

  tower_anchor        painted steel lattice tower on a stone plinth, 44 m high; brass grip rings at anchor_1..anchor_6
                      (empty nodes in the middle of the rings, like the crane of Mission 2, for Falke's chain)
  tower_anchor_lod1   far version
  wall_battlement_10  10 m curtain wall, 2.6 m thick, walk at 3.0 m, merlons to 5.0 m; along X, battlements towards -Y
  wall_low_10         10 m parapet wall, 2.0 m high with hand rail
  wall_turret         6 x 6 m corner turret, 12 m high with corbelled gallery, slate roof and flag
  fortress_gate       gatehouse 26 m wide, 27 m high: round arch 10.4 x 10.8 m, portcullis and its winding gear, two towers
  lift_engine         huge lift machinery hanging under a platform (origin at the deck, 14 m deep), Aether crystal core
  lift_engine_lod1    far version
  dock_mooring        stone dock 14 m across with a winch house and a 24 m riveted mooring arm and brass ring (anchor_1)
  dock_mooring_lod1   far version
"""
import math
import os
import random
import sys

from mathutils import Vector as V

from aegis.assets import Asset, Node
from common import (TAU, X, Y, Z, R, T, SLATE, PAVE, KERB, aim, ang, band, bar, block8, box, cells, chain, crystal_core, facing, flange, gear, hatch, ibeam, kerb_arc,
                    line, linspace, plate, rail, sheet, small_lamp, studs, tee, torus, wheel, inset, quadgrid, ashlar_face, ashlar_box, slabs, pave)

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "enemies"))
from lowpoly import rune  # noqa: E402  (army emblem, one source for the whole game)


# ================================================================ tower
def ring(m, c, n, small=False):
    """Grip ring for Falke's hook: forged bronze ring in a shackle. c = middle, n = outward."""
    c, n = V(c), V(n).normalized()
    side = n.cross(Z).normalized()
    with m.at(aim(c, c + side, up=n)):
        torus(m, T(0, 0, 0), .58, .075, 8 if small else 16, 3 if small else 6, "brass")
    root = c - n * .58
    if small:
        bar(m, root + n * .1, root - n * .5, .62, .62, "iron", 0.0, up=V(Z))
        return
    for s in (-1, 1):
        p = root + side * s * .13
        bar(m, p + n * .16, p - n * .55, .05, .34, "iron", .012, up=V(Z))
    m.cyl(root - side * .24, root + side * .24, .06, segs=8, mat="steel", bevel=0)
    bar(m, root - n * .55, root - n * .47, .62, .62, "iron", up=V(Z))


TOWER_BASE, TOWER_TOP, TOWER_H = 6.0, 34.0, 44.0
T_BASE, T_TOP = 4.6, 2.3


def hw(z):
    return T_BASE + (T_TOP - T_BASE) * max(0.0, min(1.0, (z - TOWER_BASE) / (TOWER_TOP - TOWER_BASE)))


def anchor_spots():
    return [((hw(11) + .62, 0, 11.0), (1, 0, 0)), ((-(hw(17) + .62), 0, 17.0), (-1, 0, 0)),
            ((0, hw(23) + .62, 23.0), (0, 1, 0)), ((0, -(hw(29) + .62), 29.0), (0, -1, 0)),
            ((hw(32) + .62, hw(32) + .62, 32.0), (1, 1, 0)), ((0, 0, 39.6), (0, 0, 1))]


def tower(lod=False):
    def metal(m):
        # four corner legs with batten plates every panel
        zs = [TOWER_BASE, 10.5, 15.0, 19.5, 24.0, 28.5, 32.0, TOWER_TOP] if not lod else [TOWER_BASE, 13.0, 19.5, 26.0, TOWER_TOP]
        def corner(i, z):
            sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
            w = hw(z)
            return V((sx * w, sy * w, z))
        for i in range(4):
            for z0, z1 in zip(zs, zs[1:]):
                a, c = corner(i, z0), corner(i, z1)
                bar(m, a, c, .42, .42, "iron", 0.0 if lod else .022, up=(1, 0, 0), caps=True)
                if not lod:
                    sx = 1 if a.x > 0 else -1
                    studs(m, line(a + V((sx * .21, 0, .15)), c + V((sx * .21, 0, -.15)), (sx, 0, 0), 1.4), .036, "steel", 3)
            # foot casting
        for f in range(4):
            for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
                a0, c0, a1, c1 = corner(f, z0), corner(f + 1, z0), corner(f, z1), corner(f + 1, z1)
                n = (a0 + c0) / 2
                n.z = 0
                n.normalize()
                bar(m, a1.lerp(c1, .04), c1.lerp(a1, .04), .22, .18, "iron", 0.0 if lod else .018, up=n, caps=False)
                if not lod:
                    bar(m, a0.lerp(c0, .03), c1.lerp(a1, .06), .14, .10, "iron", up=n, caps=False)
                    bar(m, c0.lerp(a0, .03), a1.lerp(c1, .06), .14, .10, "iron", up=n, caps=False)
                else:
                    bar(m, a0.lerp(c0, .05), c1.lerp(a1, .08), .16, .12, "iron", up=n, caps=False)
        # gallery at 19.5 m with guard rail (human scale)
        gz = 19.5
        gw = hw(gz) + 1.5
        sheet(m, T(0, 0, gz + .04), cells([-gw, 0, gw], [-gw, 0, gw]), "gun")
        for s in range(4):
            with m.at(R("Z", 90 * s)):
                box(m, (-gw, -gw, gz - .18), (gw, -gw + .16, gz + .04), "iron", .014, axis=0)
                if not lod:
                    for x in (-gw + .6, 0, gw - .6):
                        ang(m, (x, -gw + .1, gz - .2), (x, -hw(gz), gz - 1.5), .12, (0, 1, 0), (0, 1, -1), "iron", .014)
                    rail(m, (-gw + .06, -gw + .14, gz + .04), (gw - .06, -gw + .14, gz + .04), 1.15, 2.6, (True, False), True, "iron", "steel", "iron", w=.09)
                else:
                    bar(m, (-gw + .1, -gw + .12, gz + 1.0), (gw - .1, -gw + .12, gz + 1.0), .12, .1, "iron", caps=False)
        # top deck and brass cupola with signal lantern
        box(m, (-T_TOP - .45, -T_TOP - .45, TOWER_TOP - .1), (T_TOP + .45, T_TOP + .45, TOWER_TOP + .32), "iron", .03, axis=0)
        box(m, (-T_TOP - .25, -T_TOP - .25, TOWER_TOP + .32), (T_TOP + .25, T_TOP + .25, TOWER_TOP + .48), "brass", .02, axis=0)
        with m.at(T(0, 0, TOWER_TOP + .48)):
            n = 10 if not lod else 6
            prof = [(2.5, 0), (2.5, .5), (2.36, .62), (2.36, 1.9), (2.5, 2.0), (2.5, 2.3), (1.9, 3.3), (.9, 3.9), (.3, 4.1), (.16, 4.9), (.3, 5.0), (.06, 5.5), (0, 6.2)]
            mats = ["iron", "iron", "glow_gold", "brass", "brass", "brass", "brass", "brass", "brass", "brass", "brass", "brass"]
            if lod:
                prof = [(2.5, 0), (2.36, .62), (2.36, 1.9), (1.9, 3.3), (.3, 4.1), (0, 6.2)]
                mats = ["iron", "glow_gold", "brass", "brass", "brass"]
            m.lathe(prof, segs=n, mats=mats, caps=(False, False), smooth=35)
            # lantern cage bars over the glowing drum
            if not lod:
                for i in range(10):
                    a = TAU * i / 10
                    bar(m, (2.42 * math.cos(a), 2.42 * math.sin(a), .62), (2.42 * math.cos(a), 2.42 * math.sin(a), 2.0), .07, .07, "iron", up=(math.cos(a), math.sin(a), 0), caps=False)
        # ring anchors
        for (p, n) in anchor_spots():
            ring(m, p, n, small=lod)
        # ladder with safety hoops from the plinth up to the gallery, lamp over the door
        if not lod:
            a, c = V((1.2, -hw(6.4) + .55, 6.3)), V((1.2, -hw(gz) + .55, gz + 1.1))
            for x in (-.30, .30):
                bar(m, a + X * x, c + X * x, .07, .10, "steel", 0.0, up=(0, 1, 0), caps=False)
            for i in range(20):
                p = a.lerp(c, (i + .5) / 20)
                bar(m, p - X * .28, p + X * .28, .05, .05, "steel", 0.0, caps=False)
            for i in range(5):
                p = a.lerp(c, .26 + .155 * i)
                for (x0, y0), (x1, y1) in (((-.3, 0), (-.42, .5)), ((-.42, .5), (0, .85)), ((0, .85), (.42, .5)), ((.42, .5), (.3, 0))):
                    bar(m, p + V((x0, y0, 0)), p + V((x1, y1, 0)), .03, .09, "iron", 0.0, up=(0, 0, 1), caps=False)
            m.tube([(0, -5.35, 3.35), (0, -5.9, 3.75), (0, -6.25, 3.65)], .04, segs=5, mat="iron", caps=(False, False))
            under(m, (0, -6.25, 3.62), .24)
        # two warm lanterns on the gallery corners
        if not lod:
            for sx in (-1, 1):
                p = (sx * (gw - .3), -gw + .3, gz + 1.25)
                with m.at(T(*p)):
                    m.lathe([(.05, 0), (.08, .10), (.16, .18), (.22, .22), (.18, .26)], segs=6, mat="iron", caps=(True, False), smooth=30)
                small_lamp(m, (p[0], p[1], p[2] + .26), .22, down=True)

    def stone(s):
        # battered plinth in courses on a stepped footing; string course, coping, corner stones, door on the -Y side
        b0, b1 = 5.7, 4.75
        k = (b0 - b1) / (TOWER_BASE + 1.5)                    # batter per metre
        w = lambda z: b0 - k * (z + 1.5)  # noqa: E731
        for z0, z1 in ((-1.5, 4.0), (4.0, TOWER_BASE)):         # separate storeys: level courses and clean occlusion
            e0, e1 = w(z0), w(z1)
            lo, hi = [(-e0, -e0), (e0, -e0), (e0, e0), (-e0, e0)], [(-e1, -e1), (e1, -e1), (e1, e1), (-e1, e1)]
            for i in range(4):
                j = (i + 1) % 4
                ashlar_face(s, (*lo[i], z0), (*lo[j], z0), (*hi[j], z1), (*hi[i], z1), u0=i * 1.7, pad=0.0 if lod else .55)
        P = lambda d: [(-d, -d), (d, -d), (d, d), (-d, d)]  # noqa: E731
        course(s, P(w(.3)), -.1, .55, .22)
        course(s, P(w(3.9)), 3.85, 4.15, .12)
        course(s, P(b1), TOWER_BASE - .06, TOWER_BASE + .36, .20)
        sheet(s, T(0, 0, TOWER_BASE + .35), [P(b1 + .1)], KERB)
        if not lod:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for j in range(5):                        # long and short corner stones, in the batter of the wall
                        z = .6 + j * 1.0 + (.3 if j > 2 else 0)
                        e = w(z + .45)
                        la, lb = (1.5, .8) if j % 2 == 0 else (.8, 1.5)
                        for n_, l, c_ in (((sx, 0, 0), la, (sx * e, sy * (e - la / 2), z + .45)), ((0, sy, 0), lb, (sx * (e - lb / 2), sy * e, z + .45))):
                            block_face(s, facing(c_, n_), l, .9, .07)
            box(s, (-1.45, -w(1.3) - .32, -.1), (-.92, -w(1.3) + .5, 2.9), KERB, .03, axis=2)          # door surround, lintel, steps
            box(s, (.92, -w(1.3) - .32, -.1), (1.45, -w(1.3) + .5, 2.9), KERB, .03, axis=2)
            box(s, (-1.7, -w(1.3) - .42, 2.9), (1.7, -w(1.3) + .5, 3.35), KERB, .03, axis=0)
            box(s, (-1.5, -w(0) - 1.0, -.1), (1.5, -w(0), .22), KERB, .02, axis=0)
        sheet(s, facing((0, -w(1.2) - .14, 1.35), (0, -1, 0)), [[(-.95, -1.3), (.95, -1.3), (.95, 1.55), (-.95, 1.55)]], "planks")

    return {"base": Node(stone, material="env", near=("tower",)), "tower": Node(metal, near=("base",))}


# ================================================================ masonry helpers
def poly_wall(s, lo, hi, z0, z1, nv=1, mat="ashlar", skip=()):
    """Upright masonry over a closed plan (counter-clockwise points); lo and hi may differ for a batter."""
    n, u = len(lo), 0.0
    for i in range(n):
        j = (i + 1) % n
        if i not in skip:
            ashlar_face(s, (*lo[i], z0), (*lo[j], z0), (*hi[j], z1), (*hi[i], z1), 1, nv, mat, u)
        u += math.dist(hi[i], hi[j]) + .37


def course(s, pts, z0, z1, d, mat=KERB, drip=.0):
    """String course or coping around a plan: stands out by d, its lower edge by `drip`; weathered upper edge."""
    rows = [(inset(pts, .05), z0), (inset(pts, -d + drip), z0), (inset(pts, -d), z0 + (z1 - z0) * .30), (inset(pts, -d), z1 - .07), (inset(pts, .05), z1)]
    s.loft([[V((x, y, z)) for x, y in p] for p, z in rows], mat=mat, caps=(False, False), smooth=20)


def octagon(cx, cy, hx, hy, c):
    return [(cx + x, cy + y) for x, y in ((-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c))]


def block_face(s, m, w, h, d, mat=KERB, ch=.03):
    """Dressed stone standing out of a face by d: front and four chamfered sides, 10 triangles. +Z of m looks outwards."""
    a, e = w / 2, h / 2
    with s.at(m):
        v = [(-a, -e, -.02), (a, -e, -.02), (a, e, -.02), (-a, e, -.02), (-a + ch, -e + ch, d), (a - ch, -e + ch, d), (a - ch, e - ch, d), (-a + ch, e - ch, d)]
        s.add([V(p) for p in v], [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat, smooth=15)


def merlons(s, p, q, z, n, h=1.55, w=.58, t=.62, loops=False):
    """Breast wall and merlons from p to q, outside on the right of p -> q; z = foot. Merlons carry a weathered cap."""
    p, q = V((*p, z)), V((*q, z))
    d = (q - p).normalized()
    out = V((d.y, -d.x, 0))
    L = (q - p).length
    with s.at(facing(p + d * L / 2, out)):                    # X along the wall, Y up, Z outwards
        box(s, (-L / 2, 0, -t), (L / 2, .55, 0), "ashlar", 0.0, axis=0)
        box(s, (-L / 2, .55, -t - .05), (L / 2, .66, .05), KERB, 0.0, axis=0)
        for i in range(n):
            x, a = -L / 2 + (i + .5) * L / n, L / n * w / 2
            box(s, (x - a, .66, -t), (x + a, h, 0), "ashlar", 0.0, axis=1, caps=False)
            v = [(x - a - .07, h, -t - .07), (x + a + .07, h, -t - .07), (x + a + .07, h, .07), (x - a - .07, h, .07),
                 (x - a - .07, h + .12, -t - .07), (x + a + .07, h + .12, -t - .07), (x + a + .07, h + .12, .07), (x - a - .07, h + .12, .07),
                 (x - a + .1, h + .30, -t / 2), (x + a - .1, h + .30, -t / 2)]
            s.add([V(k) for k in v], [[1, 2, 3, 0], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2], [7, 4, 0, 3], [8, 9, 5, 4], [9, 8, 7, 6], [9, 6, 5], [8, 4, 7]], KERB, smooth=15)
            if loops and i % 2:
                sheet(s, T(x, 1.12, .012), [[(-.07, -.35), (.07, -.35), (.07, .35), (-.07, .35)]], "char")


def corbels(s, p, q, z, n, d=.62, h=1.0, w=.42):
    """Row of stepped corbel stones under a parapet; p -> q as in merlons, z = their top."""
    p, q = V((*p, z)), V((*q, z))
    e = (q - p).normalized()
    out = V((e.y, -e.x, 0))
    L = (q - p).length
    for i in range(n):
        with s.at(facing(p + e * (L * (i + .5) / n), out)):
            v = [(x, y, k) for x in (-w / 2, w / 2) for y, k in ((-h, 0), (-h * .55, d * .55), (-h * .45, d * .55), (-.12, d), (0, d), (0, 0))]
            s.add([V(k) for k in v], [[0, 1, 2, 3, 4, 5], [11, 10, 9, 8, 7, 6]] + [[k, k + 6, k + 7, k + 1] for k in range(4)], KERB, smooth=15)


def slit(s, m, p, n, h=1.8, lit=False):
    """Loop window: splayed dressed stones around a deep dark (or lamp-lit) slot."""
    with s.at(facing(p, n)):
        for x in (-.30, .30):
            block_face(s, T(x, 0, 0), .34, h + .5, .09)
        for y in (-h / 2 - .36, h / 2 + .36):
            block_face(s, T(0, y, 0), 1.24, .36, .13)
    with m.at(facing(p, n)):
        sheet(m, T(0, 0, .02), [[(-.14, -h / 2 - .2), (.14, -h / 2 - .2), (.14, h / 2 + .2), (-.14, h / 2 + .2)]], "glow_gold" if lit else "dark")
        for y in (-h * .22, h * .22):
            bar(m, (-.16, y, .05), (.16, y, .05), .05, .05, "iron", 0.0, caps=False)


def banner(m, p, n, w=1.9, h=7.2, size=1.35, seed=1):
    """Army banner on a brass rod: irregular folds, swallowtail, army sign from blender/enemies/lowpoly.py."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.3) for _ in range(3)]
    nx, ny = 8, 7

    def depth(x, y):                                          # y 0 top .. 1 foot
        u = x / w
        return .05 + (.05 + .16 * y) * (math.sin(u * 7.3 + ph[0] + y * .8) * .6 + math.sin(u * 13.1 + ph[1]) * .25) + .10 * y * math.sin(y * 4 + ph[2])

    with m.at(facing(p, n)):
        vs, fs = [], []
        for j in range(ny + 1):
            t = j / ny
            for i in range(nx + 1):
                x = -w / 2 + w * i / nx
                tail = (.9 * (1 - abs(2 * i / nx - 1) * 1.0)) if j == ny else 0.0
                vs.append(V((x * (1 - .05 * math.sin(t * 3)), -h * t + tail, depth(x, t))))
        for j in range(ny):
            for i in range(nx):
                k = j * (nx + 1) + i
                fs.append([k, k + nx + 1, k + nx + 2, k + 1])
        m.add(vs, fs, "cloth_red", smooth=75)
        m.add([v - V((0, 0, .02)) for v in vs], [f[::-1] for f in fs], "cloth_dark", smooth=75)
        rune(m, size, .012, project=lambda x, y: ((x, y - h * .36, depth(x, .36 - y / h) + .012), (0, 0, 1)), mat="brass")
        bar(m, (-w / 2 - .25, .04, .08), (w / 2 + .25, .04, .08), .10, .10, "brass", .012)
        for x in (-w / 2 - .1, w / 2 + .1):
            bar(m, (x, .04, -.35), (x, .04, .1), .07, .07, "iron", 0.0, up=(0, 1, 0), caps=False)


# ================================================================ walls
WALK = 3.0                                                    # height of the wall walk = rise of stairs_wide


def battlement_10():
    """10 m curtain wall along X, battlements towards -Y (the drop), walk 3.0 m up, 2.6 m thick.
    Inner side (+Y): blind arcade between pilasters, coping and hand rail."""
    h = 5.0
    Y0, Y1 = -1.0, 1.6

    def stone(s):
        ashlar_face(s, (-h, Y0 - .28, -.3), (h, Y0 - .28, -.3), (h, Y0, 1.5), (-h, Y0, 1.5), 2, 1)
        ashlar_face(s, (-h, Y0, 1.5), (h, Y0, 1.5), (h, Y0, WALK), (-h, Y0, WALK), 2, 1)
        box(s, (-h, Y0 - .12, 1.42), (h, Y0 + .1, 1.62), KERB, 0.0, axis=0, caps=False)
        corbels(s, (-h, Y0), (h, Y0), WALK, 7, .42, .75, .46)
        box(s, (-h, Y0 - .46, WALK - .02), (h, Y0 + .3, WALK + .16), KERB, 0.0, axis=0, caps=False)
        merlons(s, (-h, Y0 - .40), (h, Y0 - .40), WALK + .16, 4, 1.62, .56, .60, True)
        slabs(s, -h, h, Y0 + .18, Y1 - .55, WALK, SLATE, .78, 0, 3, 1, lambda x, y: .7)
        box(s, (-h, Y1 - .55, WALK - .26), (h, Y1 + .14, WALK + .10), KERB, 0.0, axis=0, caps=False)
        # inner face: two blind arches, back wall 0.45 m deep
        r0 = 1.95
        yb, r = Y1 - .45, 1.85
        for cx in (-2.5, 2.5):
            ashlar_face(s, (cx + r0, yb, 0), (cx - r0, yb, 0), (cx - r0, yb, 2.45), (cx + r0, yb, 2.45), u0=.4, pad=.5)
        for cx in (-2.5, 2.5):
            n, zs, rise = 8, 1.25, 1.10
            pts = [(cx + r * math.cos(math.pi * k / n), zs + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]
            uv = lambda p, a, t: (-p.x, p.z)  # noqa: E731
            for (xa, za), (xc, zc) in zip(pts, pts[1:]):
                quadgrid(s, (xa, Y1, za), (xc, Y1, zc), (xc, Y1, 2.75), (xa, Y1, 2.75), 1, 1, "ashlar", uv)
                s.add([(xa, Y1, za), (xa, yb, za), (xc, yb, zc), (xc, Y1, zc)], [[0, 1, 2, 3]], KERB, smooth=40)
            for k in range(7):                                # arch stones
                t = math.pi * (k + .5) / 7
                nx, nz = math.cos(t) * rise, math.sin(t) * r
                a = math.atan2(nz, nx)
                block_face(s, facing((cx + (r + .24) * math.cos(t), Y1, zs + (rise + .24) * math.sin(t)), (0, 1, 0)) @ R("Z", math.degrees(math.pi / 2 - a)), .80, .46, .07 if k != 3 else .15)
        for x0, x1 in ((-h, -2.5 - r), (-2.5 + r, 2.5 - r), (2.5 + r, h)):
            ashlar_face(s, (x1, Y1, 0), (x0, Y1, 0), (x0, Y1, 2.75), (x1, Y1, 2.75), 1, 1, u0=1.1)
            for x, k in ((x0, -1), (x1, 1)):
                if abs(x) < h:
                    e = [(x, Y1, 0), (x, yb, 0), (x, yb, 1.25), (x, Y1, 1.25)]
                    s.add(e, [[0, 1, 2, 3] if k > 0 else [3, 2, 1, 0]], "ashlar", smooth=10)
        box(s, (-.48, Y1, 0), (.48, Y1 + .32, 2.75), "ashlar", 0.0, axis=2, caps=False)          # pilaster
        box(s, (-.60, Y1, 0), (.60, Y1 + .46, .55), KERB, 0.0, axis=0)
        box(s, (-h, Y1, 0), (h, Y1 + .10, .30), KERB, 0.0, axis=0, caps=False)

    def metal(m):
        rail(m, (-h, Y1 - .16, WALK + .10), (h, Y1 - .16, WALK + .10), 1.1, 2.5, (False, False), False, "iron", "steel", "iron", at=(1.25, 3.75, 6.25, 8.75), w=.09)
        for x in (-2.5, 2.5):                                 # water spouts through the parapet
            bar(m, (x, Y0 - .1, WALK - .22), (x, Y0 - 1.05, WALK - .30), .24, .16, "copper", 0.0)
        with m.at(facing((0, Y1 + .32, 2.05), (0, 1, 0))):    # bracket lamp on the pilaster
            m.tube([(0, 0, 0), (0, .12, .35), (0, -.02, .55)], .035, segs=5, mat="iron", caps=(False, False))
        under(m, (0, Y1 + .87, 2.02), .22)
        for x in (-3.5, 1.5):
            with m.at(facing((x, Y0, 2.15), (0, -1, 0))):
                m.lathe([(.30, 0), (.30, .05), (.13, .10), (.1, .2), (0, .2)], segs=8, mat="iron", caps=(False, False), smooth=30)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


def under(b, p, r):
    """Shaded lamp hanging at p."""
    with b.at(T(*p)):
        b.lathe([(r * 1.9, -r * 1.2), (r, -r * .45), (r * .3, 0), (0, .05)], segs=8, mat="iron", caps=(False, False), smooth=40)
        b.lathe([(0, -r * 1.6), (r * .75, -r * 1.25), (r * .7, -r * .7)], segs=6, mat="glow_gold", caps=(False, False), smooth=60)


def wall_low_10():
    """10 m parapet wall 2.0 m high along X, outside -Y: plinth, courses, pilasters, weathered coping, hand rail."""
    h = 5.0

    def stone(s):
        for y, sg in ((-.50, -1), (.50, 1)):
            a, c = (-h, h) if sg < 0 else (h, -h)
            ashlar_face(s, (a, y, .45), (c, y, .45), (c, y, 1.72), (a, y, 1.72), 2, 1, u0=.3)
        box(s, (-h, -.66, -.1), (h, .66, .45), KERB, 0.0, axis=0, caps=False)
        v = [(x, y, z) for x in (-h, h) for y, z in ((-.68, 1.72), (-.68, 1.90), (-.25, 2.04), (.25, 2.04), (.68, 1.90), (.68, 1.72))]
        s.add(v, [[k, k + 6, k + 7, k + 1] for k in range(5)], KERB, smooth=15)
        s.add([v[0], v[6], v[11], v[5]], [[0, 1, 2, 3][::-1]], KERB, smooth=10)
        for x in (-h + .55, 0.0):
            box(s, (x - .55, -.74, .45), (x + .55, .74, 1.72), "ashlar", 0.0, axis=2, caps=False)
            box(s, (x - .68, -.88, -.1), (x + .68, .88, .45), KERB, 0.0, axis=2)
            box(s, (x - .66, -.86, 1.72), (x + .66, .86, 2.14), KERB, .03, axis=2)

    def metal(m):
        m.tube([(-h, 0, 2.68), (h, 0, 2.68)], .036, segs=5, mat="steel", caps=(False, False))
        for x in (-h + .55, -2.2, 0.0, 2.8):
            bar(m, (x, 0, 2.02), (x, 0, 2.68), .075, .075, "iron", 0.0, up=(0, 1, 0))
        box(m, (-h, -.53, 1.36), (h, -.48, 1.50), "brass", 0.0, axis=0, caps=False)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


def wall_turret():
    """6 x 6 m corner turret, 12.4 m with its slate roof: battered base, corbelled gallery, door on the +Y side, flag."""
    W = 2.75

    def stone(s):
        P = octagon(0, 0, W, W, .7)
        B = octagon(0, 0, W + .42, W + .42, .85)
        poly_wall(s, B, octagon(0, 0, W + .12, W + .12, .75), -.6, 2.0)
        course(s, octagon(0, 0, W + .06, W + .06, .73), 1.9, 2.25, .16)
        poly_wall(s, P, P, 2.2, 7.3, 2)
        for i in (0, 2, 4, 6):
            corbels(s, P[i], P[i + 1], 7.3, 4, .5, .85, .42)
        G = inset(P, -.5)
        course(s, G, 7.28, 7.55, .08)
        poly_wall(s, G, G, 7.5, 8.15)
        for i in range(8):
            if i % 2 == 0:
                merlons(s, G[i], G[(i + 1) % 8], 7.6, 2, 1.65, .6, .5)
        R0 = octagon(0, 0, W - .30, W - .30, .7)
        poly_wall(s, R0, R0, 7.5, 9.0)
        E, top = inset(R0, -.45), 12.0
        for i in range(8):                                    # slate roof in two pitches
            a, c = E[i], E[(i + 1) % 8]
            m0 = [(p[0] * .46, p[1] * .46) for p in (a, c)]
            L = math.dist(a, c)
            quadgrid(s, (*a, 8.85), (*c, 8.85), (*m0[1], 10.3), (*m0[0], 10.3), 1, 1, "slate", lambda p, u, v, L=L, i=i: ((u * L + i * 1.3) * 2, v * 4.4))
            s.add([(*m0[0], 10.3), (*m0[1], 10.3), (0, 0, top)], [[0, 1, 2]], "slate", smooth=10, puv=[(0, 4.4), (L * .92, 4.4), (L * .46, 8.6)], psize=[None], flat=[True])
        s.add([(*p, 8.85) for p in E], [list(range(8))[::-1]], "timber", smooth=10)
        box(s, (-.95, W - .1, 0), (.95, W + .62, 3.0), KERB, .03, axis=2)                          # door surround

    def metal(m):
        sheet(m, facing((0, W + .63, 1.25), (0, 1, 0)), [[(-.6, -1.25), (.6, -1.25), (.6, .8), (.35, 1.2), (-.35, 1.2), (-.6, .8)]], "wood")
        for z in (.5, 1.9):
            bar(m, (-.58, W + .65, z), (.3, W + .65, z), .10, .03, "iron", 0.0, up=(0, 0, 1))
        for k in range(4):
            with m.at(R("Z", 90 * k)):
                sheet(m, facing((0, -W - .012, 5.0), (0, -1, 0)), [[(-.10, -.8), (.10, -.8), (.10, .8), (-.10, .8)]], "glow_gold" if k == 1 else "dark")
        m.tube([(0, 0, 11.8), (0, 0, 15.2)], .05, 5, mat="iron", caps=(False, False))
        with m.at(T(0, 0, 11.75)):
            m.lathe([(.30, 0), (.22, .22), (.10, .36), (.17, .50), (.05, .66)], segs=8, mat="copper", caps=(False, False), smooth=40)
        vs = [V((2.3 * i / 5, .10 * math.sin(i * 1.7), 14.95 - (.06 * i) - j * (1.05 - .19 * i))) for i in range(6) for j in (0, 1)]
        f = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(5)]
        m.add(vs, f, "cloth_red", smooth=75)
        m.add([v + V((0, .01, 0)) for v in vs], [q[::-1] for q in f], "cloth_red", smooth=75)
        with m.at(facing((1.35, W + .1, 2.6), (0, 1, 0))):
            m.tube([(0, 0, 0), (0, .1, .35), (0, -.02, .5)], .03, segs=5, mat="iron", caps=(False, False))
        under(m, (1.35, W + .6, 2.58), .22)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


# ================================================================ gate
GATE_W, GATE_H, GATE_D = 5.2, 10.8, 3.6      # half width of the opening, clear height at the crown, half depth of the passage
SPRING = 5.6


def gate():
    """Gatehouse along X, passage along Y (front = -Y, the courtyard): round arch 10.4 m wide, 10.8 m high at the crown,
    8.9 m at x = +-4; reveal of two orders, portcullis raised in its slot, winding gear in an open loft, slate roofs."""
    TX, HX, HY = 9.45, 3.45, 4.35                             # middle and half extents of the two towers
    R1 = 6.0                                                   # outer order of the arch
    N = 16

    def arc(r, k, n=N):
        t = math.pi * k / n
        return r * math.cos(t), SPRING + r * math.sin(t)

    def stone(s):
        for sx in (-1, 1):
            cx = sx * TX
            P = octagon(cx, 0, HX, HY, .85)
            B0, B1 = inset(P, -.55), inset(P, -.14)
            poly_wall(s, B0, B1, -1.5, 2.6)
            course(s, inset(P, -.06), 2.5, 2.95, .22)
            poly_wall(s, P, P, 2.9, 16.4, 3)
            course(s, P, 8.7, 9.05, .15)
            G = inset(P, -.62)
            for i in range(8):
                if i % 2 == 0:
                    corbels(s, P[i], P[i + 1], 16.4, 5 if i in (0, 4) else 6, .62, 1.15, .46)
                else:
                    corbels(s, P[i], P[(i + 1) % 8], 16.4, 1, .62, 1.15, .46)
            s.add([(*p, 16.4) for p in G] + [(*p, 16.4) for p in P], [[i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8] for i in range(8)], KERB, smooth=10)
            course(s, G, 16.35, 16.7, .10)
            for i in range(8):
                merlons(s, G[i], G[(i + 1) % 8], 16.7, (3, 1, 4, 1)[i % 4], 1.7, .58 if i % 2 == 0 else .5, .55)
            # drum behind the battlements and its slate roof
            D0 = octagon(cx, 0, HX - .55, HY - .55, .95)
            poly_wall(s, D0, D0, 16.6, 19.3)
            course(s, D0, 19.1, 19.4, .18)
            E = inset(D0, -.55)
            rows = [(1.0, 19.15), (.74, 20.7), (.36, 23.6), (0, 26.6)]
            for i in range(8):
                a, c = E[i], E[(i + 1) % 8]
                L = math.dist(a, c)
                v0 = 0.0
                for (k0, z0), (k1, z1) in zip(rows, rows[1:]):
                    q = lambda p, k: (cx + (p[0] - cx) * k, p[1] * k)  # noqa: E731
                    d = math.hypot(z1 - z0, (k0 - k1) * 3.6)
                    uv = lambda p, u, v, L=L, i=i, v0=v0, d=d, k0=k0, k1=k1: (((u - .5) * L * (k0 + (k1 - k0) * v) + i * 2.3) * 2, (v0 + v * d) * 2)  # noqa: E731
                    if k1 > 0:
                        quadgrid(s, (*q(a, k0), z0), (*q(c, k0), z0), (*q(c, k1), z1), (*q(a, k1), z1), 1, 1, "slate", uv)
                    else:
                        v = [V((*q(a, k0), z0)), V((*q(c, k0), z0)), V((cx, 0, z1))]
                        s.add(v, [[0, 1, 2]], "slate", smooth=10, puv=[uv(None, 0, 0), uv(None, 1, 0), uv(None, .5, 1)], psize=[None], flat=[True])
                    v0 += d
            s.add([(*p, 19.15) for p in E], [list(range(8))[::-1]], "timber", smooth=10)
            # long and short corner stones on the four broken corners
            rng = random.Random(7 + sx)
            for i in (1, 3, 5, 7):
                a, c = P[i], P[(i + 1) % 8]
                n = V((c[1] - a[1], -(c[0] - a[0]), 0)).normalized()
                mid = V(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0))
                z = 3.0
                while z < 15.0:
                    block_face(s, facing(mid + V((0, 0, z + .61)), n), 1.18, 1.19, .07 + rng.uniform(0, .06))
                    z += 1.22
        # ---- middle: both faces with the arch, outer order set back into a reveal
        for y, sg in ((-GATE_D, -1), (GATE_D, 1)):
            flip = lambda q: q if sg < 0 else q[::-1]  # noqa: E731
            zt = 14.4
            uv = lambda p, a, t: (p.x * -sg, p.z)  # noqa: E731
            for k in range(N):
                (xa, za), (xc, zc) = arc(R1, k), arc(R1, k + 1)
                q = [(xc, y, zc), (xa, y, za), (xa, y, zt), (xc, y, zt)]
                quadgrid(s, *flip(q), 1, 1, "ashlar", uv)
                (xe, ze), (xf, zf) = arc(GATE_W, k), arc(GATE_W, k + 1)
                yi = y - sg * 1.1
                s.add(flip([(xa, y, za), (xc, y, zc), (xc, yi, zc), (xa, yi, za)]), [[0, 1, 2, 3]], KERB, smooth=30)        # soffit of the outer order
                s.add(flip([(xa, yi, za), (xc, yi, zc), (xf, yi, zf), (xe, yi, ze)]), [[0, 1, 2, 3]], KERB, smooth=10)
            for sx in (-1, 1):                                # jambs of the reveal
                a, c = (sx * R1, y), (sx * R1, y - sg * 1.1)
                e = (sx * GATE_W, y - sg * 1.1)
                for p, q in ((a, c), (c, e)):
                    if sx * sg > 0:
                        p, q = q, p
                    ashlar_face(s, (*p, 0), (*q, 0), (*q, SPRING), (*p, SPRING), 1, 2, u0=.3)
                box(s, (min(sx * 4.95, sx * 6.15), y - sg * .55 - .75, SPRING - .42), (max(sx * 4.95, sx * 6.15), y - sg * .55 + .75, SPRING), KERB, .03, axis=1)   # impost
            n = 17
            for k in range(n):                                # voussoirs, key stone larger
                t0, t1 = math.pi * k / n + .004, math.pi * (k + 1) / n - .004
                key = k == n // 2
                ro = R1 + (1.55 if key else 1.12 if k % 2 else .95)
                d = .34 if key else .17
                ri = R1 - .03
                pt = lambda r, t, yy: V((r * math.cos(t), yy, SPRING + r * math.sin(t)))  # noqa: E731
                f, b_, c_ = y + sg * d, y - sg * .05, .035
                inner = [pt(ri + c_, t0 + c_ / ri, f), pt(ro - c_, t0 + c_ / ro, f), pt(ro - c_, t1 - c_ / ro, f), pt(ri + c_, t1 - c_ / ri, f)]
                outer = [pt(ri, t0, b_), pt(ro, t0, b_), pt(ro, t1, b_), pt(ri, t1, b_)]
                fs = [[3, 2, 1, 0]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
                s.add(inner + outer, [q[::-1] for q in fs] if sg < 0 else fs, KERB, smooth=12)
            box(s, (-6.1, min(y, y + sg * .28), 13.0), (6.1, max(y, y + sg * .28), 13.35), KERB, .02, axis=0, caps=False)
            box(s, (-6.1, min(y - sg * .6, y + sg * .36), zt), (6.1, max(y - sg * .6, y + sg * .36), zt + .38), KERB, .03, axis=0, caps=False)
            # open loft of the winding gear: four stone posts and a beam
            for x in (-5.2, -1.95, 1.95, 5.2):
                ashlar_box(s, x - .42, x + .42, min(y, y - sg * .8), max(y, y - sg * .8), zt + .38, 17.5, top=None)
            box(s, (-6.1, min(y + sg * .08, y - sg * .9), 17.5), (6.1, max(y + sg * .08, y - sg * .9), 18.05), KERB, .03, axis=0, caps=False)
            for i in range(3):                                # breast walls between them
                x = (-3.575, 0.0, 3.575)[i]
                box(s, (x - 1.25 - (.3 if i == 1 else 0), min(y - sg * .15, y - sg * .45), zt + .3), (x + 1.25 + (.3 if i == 1 else 0), max(y - sg * .15, y - sg * .45), zt + 1.0), KERB, 0.0, axis=0, caps=False)
        # passage: barrel vault and walls of the inner order, slot of the portcullis left open at y = -1.3
        for ya, yc in ((-2.5, -1.62), (-.98, 2.5)):
            for k in range(N):
                (xa, za), (xc, zc) = arc(GATE_W, k), arc(GATE_W, k + 1)
                quadgrid(s, (xa, yc, za), (xa, ya, za), (xc, ya, zc), (xc, yc, zc), 1, 1, "ashlar", lambda p, a, t, k=k: (p.y * 2, (k + t) * 1.02 * 2))
            for sx in (-1, 1):
                p, q = ((sx * GATE_W, ya), (sx * GATE_W, yc)) if sx < 0 else ((sx * GATE_W, yc), (sx * GATE_W, ya))
                ashlar_face(s, (*p, 0), (*q, 0), (*q, SPRING), (*p, SPRING), 1, 2)
        for sx in (-1, 1):                                    # back of the slot, guard stones at the foot of the jambs
            a, c = sorted((sx * 5.2, sx * 5.75))
            s.add([(sx * 5.72, -1.62, 0), (sx * 5.72, -.98, 0), (sx * 5.72, -.98, 14.4), (sx * 5.72, -1.62, 14.4)], [[0, 1, 2, 3][::-sx]], "core", smooth=10)
            for y in (-4.1, 4.1):
                with s.at(T(sx * 5.25, y, 0)):
                    s.lathe([(.62, 0), (.55, .55), (.34, 1.15), (0, 1.3)], segs=8, mat=KERB, caps=(False, False), smooth=40)
        s.add([(-6.2, -3.0, 14.42), (6.2, -3.0, 14.42), (6.2, 3.0, 14.42), (-6.2, 3.0, 14.42)], [[0, 1, 2, 3]], "planks", smooth=10)
        slabs(s, -5.72, 5.72, -4.35, 4.35, .015, SLATE, 1.45, 90, 4, 2, lambda x, y: max(0, 1 - (abs(x) / 4.6) ** 2))
        # roof of the loft: slate gable along X
        for sg in (-1, 1):
            q = [(-6.15, sg * 4.45, 17.95), (6.15, sg * 4.45, 17.95), (6.15, 0, 20.6), (-6.15, 0, 20.6)]
            if sg > 0:
                q = [q[1], q[0], q[3], q[2]]
            quadgrid(s, *q, 2, 1, "slate", lambda p, u, v: (u * 24.6, v * 10.4))
            quadgrid(s, *[(a[0], a[1], a[2] - .14) for a in (q[1], q[0], q[3], q[2])], 1, 1, "planks", lambda p, u, v: (v * 5.2, u * 12.3))
        for sg in (-1, 1):                                    # tower slits are cut here so that both builders share the places
            for sx in (-1, 1):
                slit(s, _mute, (sx * (TX + 1.9), sg * HY, 5.6), (0, sg, 0))
                if sg < 0:
                    slit(s, _mute, (sx * TX, sg * HY, 14.2), (0, sg, 0), 1.3)

    def metal(m):
        for sg in (-1, 1):
            for sx in (-1, 1):
                slit(_mute, m, (sx * (TX + 1.9), sg * HY, 5.6), (0, sg, 0))
                if sg < 0:
                    slit(_mute, m, (sx * TX, sg * HY, 14.2), (0, sg, 0), 1.3, lit=True)
        # portcullis in its slot: uprights in front, rails behind, forged points, guide channels
        zb = 7.55
        xs = linspace(-4.9, 4.9, 10)
        for x in xs:
            bar(m, (x, -1.22, zb), (x, -1.22, 13.2), .24, .20, "iron", .012, up=(0, 1, 0), caps=False)
            with m.at(T(x, -1.22, zb)):
                m.lathe([(0, -.62), (.13, -.16), (.12, .02)], segs=4, mat="steel", caps=(False, False), smooth=20)
        for z in linspace(zb + .35, 12.75, 5):
            bar(m, (-5.5, -1.40, z), (5.5, -1.40, z), .16, .26, "iron", .012, caps=False)
        studs(m, [((x, -1.11, z), (0, -1, 0)) for x in xs for z in (zb + .35, zb + 1.56)], .07, "steel", 4)
        studs(m, [((x, -1.50, z), (0, -1, 0)) for x in xs for z in (zb + .35, zb + 1.56)], .07, "steel", 4)
        for sx in (-1, 1):
            for y in (-1.58, -1.02):
                bar(m, (sx * 5.16, y, 0), (sx * 5.16, y, SPRING), .14, .08, "steel", 0.0, up=(0, 1, 0), caps=False)
        # winding gear in the loft: shaft, two chain wheels, drum, spur gears, counterweights
        z = 16.1
        m.cyl((-5.0, -1.3, z), (5.0, -1.3, z), .16, segs=8, mat="steel", bevel=0)
        m.cyl((-1.3, -1.3, z), (1.3, -1.3, z), .62, segs=8, mat="iron", bevel=0)
        for x in (-1.25, -.4, .4, 1.25):
            with m.at(T(x - .05, -1.3, z) @ R("Y", 90)):
                band(m, .62, 0, .10, .09, 8, "brass")
        for sx in (-1, 1):
            with m.at(facing((sx * 3.5 - .15, -1.3, z), (1, 0, 0))):
                wheel_rim(m, .95, .26, 10)
            chain(m, (sx * 3.5, -2.22, z - .1), (sx * 3.5, -1.45, 13.1), .70, .22, .06, "iron")
            chain(m, (sx * 3.5, -.36, z - .1), (sx * 3.5, -.36, 14.3), .70, .22, .06, "iron")
            for y in (-2.6, .1):
                bar(m, (sx * 4.6, y, 14.45), (sx * 4.6, -1.3, z + .2), .22, .22, "iron", 0.0, up=(1, 0, 0), caps=False)
        with m.at(facing((0, -2.55, z - .1), (0, -1, 0))):
            gear(m, T(0, 0, 0), 1.18, 13, .22, 4, "brass", .18, "brass")
        with m.at(facing((1.42, -2.55, z + .35), (0, -1, 0))):
            gear(m, T(0, 0, 0), .42, 7, .22, 0, "iron", .12, "steel")
        m.cyl((0, -2.6, z - .1), (0, -1.9, z - .1), .15, segs=7, mat="steel", bevel=0)
        # copper ridge, finials with lightning rods, gutters
        bar(m, (-6.1, 0, 20.62), (6.1, 0, 20.62), .34, .16, "copper", 0.0, caps=False)
        for sg in (-1, 1):
            m.tube([(-6.0, sg * 4.5, 17.9), (6.0, sg * 4.5, 17.9)], .13, segs=5, mat="copper", caps=(True, True))
        for sx in (-1, 1):
            with m.at(T(sx * TX, 0, 26.0)):
                m.lathe([(.46, 0), (.34, .30), (.14, .62), (.26, .86), (.26, 1.0), (.08, 1.2), (.04, 2.5), (0, 2.6)], segs=8, mats=["copper", "copper", "brass", "brass", "brass", "iron", "iron"], caps=(False, False), smooth=40)
            m.tube([(sx * (TX + 3.52), -2.9, 16.2), (sx * (TX + 3.52), -2.9, 2.9)], .10, segs=5, mat="copper", caps=(False, False))      # down pipe
            # banner on the front of each tower, lantern beside the arch
            banner(m, (sx * TX, -HY - .52, 13.0 - .55), (0, -1, 0), 2.1, 7.4, 1.55, 3 + sx)
            for sg in (-1, 1):
                p = V((sx * 6.9, sg * (HY + .75), 5.2))
                m.tube([(p.x, sg * (HY + .05), 4.9), (p.x, sg * (HY + .45), 5.0), (p.x, p.y, 5.5), (p.x, p.y, 5.25)], .05, segs=5, mat="iron", caps=(False, False))
                under(m, p, .40)
        # cast shield with the army sign over the key stone (rune() is shared with blender/enemies)
        with m.at(facing((0, -GATE_D - .30, 13.05), (0, -1, 0))):
            o = [(0, -1.55), (.95, -.75), (1.15, .25), (1.05, 1.15), (0, 1.38), (-1.05, 1.15), (-1.15, .25), (-.95, -.75)]
            m.prism(o, .14, mat="iron", bevel=0, back=False)
            m.prism([(x * .86, y * .86) for x, y in o], .19, mat="dark", bevel=0, back=False)
            for (xa, ya), (xc, yc) in zip(o, o[1:] + o[:1]):
                bar(m, (xa * .94, ya * .94, .17), (xc * .94, yc * .94, .17), .12, .08, "brass", 0.0, up=(0, 0, 1), caps=False)
            rune(m, 1.9, .07, T(0, -.02, .19), mat="brass")
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


def wheel_rim(m, r, w, n):
    """Chain wheel: grooved rim and four spokes, axis along local Z."""
    m.lathe([(r * .80, 0), (r, 0), (r * .90, w * .5), (r, w), (r * .80, w), (r * .80, 0)], segs=n, mat="brass", caps=(False, False), smooth=25)
    for a in (0, 90):
        with m.at(R("Z", a + 20)):
            bar(m, (-r * .84, 0, w / 2), (r * .84, 0, w / 2), .16, .12, "iron", 0.0, up=(0, 0, 1), caps=False)


class _Mute:
    """Takes drawing calls and forgets them: a fitting of stone and iron is written once and built in two passes."""
    def at(self, *a):
        import contextlib
        return contextlib.nullcontext(self)

    def add(self, *a, **k):
        return {"edge": {}, "f": [], "v": []}

    def __getattr__(self, name):
        return lambda *a, **k: None


_mute = _Mute()


# ================================================================ lift engine
def lift_engine(lod=False):
    """Hangs under a platform: origin on the deck (z = 0), frame from -1.2 down to -15.5, 16 x 16 m."""
    H = 16.0
    def frame_pt(i, z, k=1.0):
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
        return V((sx * 5.4 * k, sy * 5.4 * k, z))

    def metal(m):
        top, mid, bot = -1.3, -8.0, -15.0
        # four corner columns and frames at three levels
        for i in range(4):
            a, c = frame_pt(i, top), frame_pt(i, bot, .82)
            bar(m, a, c, .62, .62, "iron", .03, up=(1, 0, 0), caps=True)
            if not lod:
                sx = 1 if a.x > 0 else -1
                studs(m, line(a + V((sx * .31, 0, -.3)), c + V((sx * .31, 0, .3)), (sx, 0, 0), 1.3), .045, "steel", 3)
        for lv, k in ((top, 1.0), (mid, .91), (bot, .82)):
            for i in range(4):
                a, c = frame_pt(i, lv, k), frame_pt(i + 1, lv, k)
                bar(m, a, c, .5, .42, "iron", .025, up=V(Z), caps=False)
        # X bracing on the four faces (two storeys)
        for f in range(4):
            for z0, z1, k0, k1 in ((top, mid, 1.0, .91), (mid, bot, .91, .82)):
                a0, c0, a1, c1 = frame_pt(f, z0, k0), frame_pt(f + 1, z0, k0), frame_pt(f, z1, k1), frame_pt(f + 1, z1, k1)
                n = (a0 + c0) / 2
                n.z = 0
                n.normalize()
                bar(m, a0.lerp(c0, .03), c1.lerp(a1, .03), .34, .14, "iron", up=n, caps=False)
                if not lod:
                    bar(m, c0.lerp(a0, .03), a1.lerp(c1, .03), .26, .12, "iron", up=n, caps=False)
        for y in (-5.0, 5.0):
            ibeam(m, (-6.4, y, -.75), (6.4, y, -.75), .5, 1.0, "iron", .05, up=Z, caps=True)
        for x in (-6.0, 6.0):
            ibeam(m, (x, -5.4, -.9), (x, 5.4, -.9), .4, .8, "iron", .045, up=Z, caps=False)
        # central lift column: a riveted guide frame and the Aether crystal in a brass cradle
        for sx in (-1, 1):
            for sy in (-1, 1):
                ibeam(m, (sx * 1.5, sy * 1.5, top + .2), (sx * 1.5, sy * 1.5, -12.4), .32, .5, "iron", .04, up=(sx, 0, 0), caps=False)
        for z in (-3.0, -8.9, -12.2):
            for s in range(4):
                with m.at(R("Z", 90 * s)):
                    bar(m, (-1.7, -1.7, z), (1.7, -1.7, z), .3, .3, "iron", .02, caps=False)
        crystal_core(m, (0, 0, -5.9), 1.55, 5.4, "crystal", (0, 0, 1), True, seed=.4)
        # brass cradle rings around the crystal and four brass claws
        if not lod:
            for z in (-4.1, -7.7):
                band(m, 1.85, z - .12, .24, .08, 12, "brass")
        if not lod:
            for i in range(8):
                a = TAU * i / 8 + .39
                bar(m, (1.9 * math.cos(a), 1.9 * math.sin(a), -8.4), (1.55 * math.cos(a), 1.55 * math.sin(a), -12.0), .1, .1, "brass", .014, up=(math.cos(a), math.sin(a), 0), caps=False)
        # glowing collar under the crystal, pointing down
        with m.at(T(0, 0, -8.6)):
            m.lathe([(1.7, 0), (1.7, .35), (1.4, .5), (1.25, .5), (1.25, .2), (0, .2)], segs=12, mats=["iron", "iron", "iron", "brass", "dark"], caps=(False, False), smooth=30)
            m.lathe([(0, 0), (.5, 0), (.9, .05), (1.1, .22)], segs=12, mat="crystal", caps=(False, False), smooth=30)
        # two great spur gears on the -Y face and the winch drum behind (+Y)
        if not lod:
            with m.at(facing((0, -2.3, -6.6), (0, -1, 0))):
                gear(m, T(0, 0, 0), 3.1, 22, .34, 6, "brass", .16, "brass")
            with m.at(facing((-2.2, -1.9, -10.4), (0, -1, 0))):
                gear(m, T(0, 0, 0), 1.7, 14, .26, 5, "iron", .2, "steel")
        else:
            with m.at(facing((0, -2.3, -6.6), (0, -1, 0))):
                m.lathe([(3.1, 0), (3.1, .34), (0, .34)], segs=10, mat="brass", caps=(True, True), smooth=20)
            with m.at(facing((-2.2, -1.9, -10.4), (0, -1, 0))):
                m.lathe([(1.7, 0), (1.7, .26), (0, .26)], segs=8, mat="iron", caps=(True, True), smooth=20)
        m.cyl((-3.0, 2.6, -6.0), (3.0, 2.6, -6.0), 1.25, segs=14 if not lod else 8, mat="iron", bevel=.04)
        if not lod:
            for x in (-2.5, -1.7, -0.8, 0.0, 0.8, 1.7, 2.5):
                with m.at(T(x - .06, 2.6, -6.0) @ R("Y", 90)):
                    band(m, 1.27, 0, .12, .05, 14, "steel")
        if not lod:
            # steel hoist ropes into the deck hatch and a chain hanging from the drum
            for x in (-.5, .5):
                m.tube([(x, 1.9, -4.8), (x, 1.4, -1.0)], .05, segs=5, mat="steel", caps=(False, False))
            chain(m, (1.2, 2.6, -5.2), (1.2, 2.6, -11.2), .46, .12, .034, "iron")
        # pressure vessel on the +X side with pipes and a valve wheel
        with m.at(T(3.2, 0, 0)):
            m.lathe([(.95, -11.9), (1.25, -11.6), (1.25, -4.6), (.95, -4.3), (.35, -4.1), (.35, -3.4), (0, -3.35)], segs=14 if not lod else 8,
                    mats=["iron", "iron", "iron", "iron", "brass", "brass"], caps=(False, False), smooth=35)
            if not lod:
                for z in (-10.8, -8.2, -5.6):
                    band(m, 1.25, z, .16, .035, 14, "iron")
                    studs(m, [((1.31 * math.cos(a), 1.31 * math.sin(a), z + .08), (math.cos(a), math.sin(a), 0)) for a in (TAU * i / 12 for i in range(12))], .04, "steel", 3)
            if not lod:
                m.tube([(0, 0, -4.0), (1.0, -0.4, -3.4), (-2.0, -1.0, -6.4), (-2.4, -1.2, -6.4)], .11, segs=6, mat="copper", caps=(False, False))
                wheel(m, facing((-2.5, -1.2, -6.4), (-1, 0, 0)), .42, .028, 5, "steel")
        # service catwalk around the column at mid height with rail (human scale) and two warm lamps
        cw = 3.4
        if not lod:
            for s in range(4):
                with m.at(R("Z", 90 * s)):
                    for i in range(5):
                        x = -2.6 + i * 1.3
                        bar(m, (x, -cw, mid), (x, -cw + .85, mid), 1.15, .05, "steel", caps=False)
                    rail(m, (-2.7, -cw + .08, mid + .02), (2.7, -cw + .08, mid + .02), 1.1, 2.7, (True, False), True, "iron", "steel", "iron", w=.08)
                    for x in (-2.6, 2.6):
                        bar(m, (x, -cw, mid), (x, -cw, mid + 1.05), .07, .07, "iron", 0.0, caps=False)
            for sx in (-1, 1):
                with m.at(T(sx * 3.0, -3.3, mid - .3)):
                    m.lathe([(.2, -.2), (.28, -.14), (.18, -.06), (.1, 0)], segs=6, mat="iron", caps=(False, True), smooth=30)
                small_lamp(m, (sx * 3.0, -3.3, mid - .48), .3, down=True)
        # bottom: thrust bearing, exhaust cowl and the hanging chain with a brass ring
        with m.at(T(0, 0, bot - .1)):
            m.lathe([(2.4, 0), (2.4, .5), (2.0, .85), (1.4, 1.0), (0, 1.05)], segs=14 if not lod else 8, mats=["iron", "iron", "brass", "brass"], caps=(False, True), smooth=30)
        chain(m, (0, 0, bot - 1.1), (0, 0, bot - 6.0), .48, .13, .036, "iron")
        with m.at(T(0, 0, bot - 6.0)):
            torus(m, T(0, 0, -.4), .5, .1, 14, 5, "brass")
    return {"metal": Node(metal)}


# ================================================================ dock with mooring arm
def dock_mooring(lod=False):
    """Stone dock 14 m across, origin at the centre on the deck; the arm reaches towards -Y, tip ring at anchor_1."""
    AX, AY = 0.0, -23.0          # arm tip ring position

    def stone(s):
        # round quay of cut stone, 14 m across, 2.6 m thick, top at z = 0, kerb ring of coping stones
        s.loft([[V((7.0 * math.cos(TAU * i / 12), 7.0 * math.sin(TAU * i / 12), z)) for i in range(12)] for z in (-2.6, -1.0, -.05)], mat=KERB, caps=(True, True), smooth=25)
        kerb_arc(s, 7.0, 0.0, TAU, w=1.1, h=.44, mat=KERB, z=0.0, n=16)
        # stone plinth under the winch house
        box(s, (-3.6, 1.0, 0.0), (3.6, 6.0, .5), KERB, 0.0, axis=0)
        box(s, (-3.8, .8, .5), (3.8, 6.2, .70), KERB, 0.0, axis=0)

    def metal(m):
        # slate paving inside the kerb (a little below the kerb top), iron hoop and brass bead under it
        k = 16
        vs = [(0, 0, -.02)] + [(5.92 * math.cos(TAU * i / k), 5.92 * math.sin(TAU * i / k), -.02) for i in range(k)]
        m.add(vs, [[0, 1 + i, 1 + (i + 1) % k] for i in range(k)], "gun", smooth=10)
        for z, mat, hh in (((-.30, "brass", .22), (-1.45, "iron", .6)) if not lod else ((-1.0, "iron", 1.2),)):
            for i in range(k if not lod else 8):
                a0, a1 = TAU * i / (k if not lod else 8), TAU * (i + 1) / (k if not lod else 8)
                p = V((7.03 * math.cos(a0), 7.03 * math.sin(a0), z))
                q = V((7.03 * math.cos(a1), 7.03 * math.sin(a1), z))
                bar(m, p, q, .14, hh, mat, .02, up=(math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), caps=False)
        # mooring bollards of brass on the quay
        for a in (math.radians(215), math.radians(250), math.radians(290), math.radians(325)):
            p = (6.0 * math.cos(a), 6.0 * math.sin(a), .44)
            with m.at(T(*p)):
                if lod:
                    m.lathe([(.3, 0), (.28, .7), (.36, .8), (.3, .96), (0, 1.0)], segs=4, mat="brass", caps=(False, True), smooth=30)
                else:
                    m.lathe([(.3, 0), (.3, .12), (.24, .18), (.26, .68), (.36, .76), (.36, .92), (.2, 1.0), (0, 1.02)], segs=8, mat="brass", caps=(False, True), smooth=35)
        # winch house: iron frame, riveted walls, low brass roof with a ridge vent, a window
        x0, x1, y0, y1, z0, z1 = -3.2, 3.2, 1.3, 5.7, .70, 4.6
        for q, n, w in (((0, y0, 0), (0, -1, 0), x1 - x0), ((0, y1, 0), (0, 1, 0), x1 - x0), ((x0, 3.5, 0), (-1, 0, 0), y1 - y0), ((x1, 3.5, 0), (1, 0, 0), y1 - y0)):
            with m.at(facing(q, n)):
                # wall of riveted plates, lower band darker
                sheet(m, T(0, 0, 0), cells([-w / 2, 0, w / 2], [z0, z0 + 1.6, z1]), "iron")
                studs(m, [((sx * (w / 2 - .12), z, .015), (0, 0, 1)) for sx in (-1, 1) for z in linspace(z0 + .16, z1 - .16, 6)], .04, "steel", 3) if not lod else None
                studs(m, [((x, z0 + .14, .015), (0, 0, 1)) for x in linspace(-w / 2 + .14, w / 2 - .14, max(2, int(w / 1.1)))], .04, "steel", 3)
        with m.at(facing((0, y0, 3.0), (0, -1, 0))):
            sheet(m, T(0, 0, .016), [[(-.9, -1.0), (.9, -1.0), (.9, .5), (-.9, .5)]], "dark")
            for k in (-.9, 0, .9):
                bar(m, (k, -1.0, .024), (k, .5, .024), .09, .03, "iron", up=(0, 0, 1), caps=False)
            bar(m, (-.95, .5, .024), (.95, .5, .024), .12, .04, "iron", caps=False)
            bar(m, (-.95, -1.05, .024), (.95, -1.05, .024), .12, .04, "iron", caps=False)
            bar(m, (-.95, -1.05, .024), (-.95, .5, .024), .12, .04, "iron", caps=False)
            bar(m, (.95, -1.05, .024), (.95, .5, .024), .12, .04, "iron", caps=False)
        # roof: two raking sheets of aged brass on iron principals
        r0, r1, rz = z1, z1 + 1.5, .12
        for sx in (-1, 1):
            p = [V((sx * (x1 + .35), y0 - .35, z1 - .08)), V((sx * (x1 + .35), y1 + .35, z1 - .08)), V((0, y1 + .35, rz + z1)), V((0, y0 - .35, rz + z1))]
            m.add(p, [[0, 1, 2, 3] if sx > 0 else [3, 2, 1, 0]], "brass", smooth=20)
        for y in (y0 - .35, 3.5, y1 + .35):
            m.add([V((-x1 - .35, y, z1 - .08)), V((x1 + .35, y, z1 - .08)), V((0, y, rz + z1))], [[0, 1, 2]], "iron", smooth=20)
            m.add([V((-x1 - .35, y, z1 - .08)), V((0, y, rz + z1)), V((x1 + .35, y, z1 - .08))], [[0, 1, 2]], "iron", smooth=20)
        with m.at(T(0, 3.5, z1 + rz)):
            m.tube([(-1.8, 0, 0), (1.8, 0, 0)], .16, segs=6, mat="iron", caps=(True, True))
            m.lathe([(.24, 0), (.24, .5), (.4, .56), (.28, .62), (0, .62)], segs=8, mat="brass", caps=(False, False), smooth=30)
        # --- mooring arm: riveted A-frame from the winch house roof out to the tip ring
        base = V((0, 0.2, 2.4))
        tip = V((AX, AY, 8.4))
        d = (tip - base).normalized()
        side = d.cross(Z).normalized()
        up = side.cross(d).normalized()
        L = (tip - base).length
        # two main chords (boxes) and lacing of flat bars on all faces
        w = 1.1
        for s in (-1, 1):
            bar(m, base + side * s * w + up * -.55, tip + side * s * w * .55 + up * -.35, .5, .7, "iron", .03, up=up, caps=True)
            bar(m, base + side * s * w + up * .55, tip + side * s * w * .55 + up * .35, .34, .34, "iron", .025, up=up, caps=True)
            if not lod:
                studs(m, line(base + side * s * w + up * -.15 + side * s * .26, tip + side * s * w * .55 + up * -.05 + side * s * .26, side * s, 1.5), .042, "steel", 3)
        n = 9 if not lod else 6
        for i in range(n + 1):
            t = i / n
            c0 = base.lerp(tip, t)
            k = w * (1 - .45 * t)
            for s in (-1, 1):
                # vertical posts and diagonal lacing on both sides
                bar(m, c0 + side * s * k + up * -.55, c0 + side * s * k + up * .55, .16 if not lod else .26, .16 if not lod else .26, "iron", 0.0, up=d, caps=False)
                if i < n and not lod:
                    c1 = base.lerp(tip, (i + 1) / n)
                    bar(m, c0 + side * s * k + up * (-.5 if i % 2 else .5), c1 + side * s * k * .97 + up * (.5 if i % 2 else -.5), .1, .12, "iron", up=d, caps=False)
            # top and bottom rungs
            bar(m, c0 - side * k + up * -.55, c0 + side * k + up * -.55, .14 if not lod else .24, .14 if not lod else .24, "iron", 0.0, up=d, caps=False)
            if i % 2 == 0:
                bar(m, c0 - side * k * .96 + up * .55, c0 + side * k * .96 + up * .55, .14, .14, "iron", 0.0, up=d, caps=False)
        # counterweight box at the rear, supported into the winch house
        box(m, (-1.3, 1.4, 1.4), (1.3, 3.0, 3.4), "gun", .02, axis=1)
        # stay rods from the tip back to the gable
        if not lod:
            for s in (-1, 1):
                m.tube([tip + side * s * .5 + up * .3, V((s * 2.6, 5.6, z1 + rz + .2))], .045, segs=5, mat="steel", caps=(False, False))
        # tip: cast head with pulley, hanging chain, sheet-iron mooring grab and the big brass ring at anchor_1
        with m.at(T(*tip)):
            m.lathe([(.55, -.9), (.72, -.6), (.72, .3), (.55, .55), (.28, .7), (.28, 1.1), (0, 1.15)], segs=10, mats=["iron", "iron", "iron", "brass", "brass", "brass"], caps=(False, True), smooth=35)
            m.cyl((-1.15, 0, 0), (-.75, 0, 0), .62, segs=12, mat="iron", bevel=.03)
            m.cyl((-.75, 0, 0), (1.15, 0, 0), .62, segs=12, mat="iron", bevel=.03)
            m.cyl((-1.3, 0, 0), (1.3, 0, 0), .14, segs=8, mat="steel", bevel=0)
        ring_c = V((AX, AY, 4.4))
        chain(m, tip + up * -.9, ring_c + Z * .7, .5, .12, .034, "iron")
        ring(m, ring_c, (0, -1, 0), small=lod)
        # a warm lamp on the arm near the tip and two on the dock kerb
        if not lod:
            p = base.lerp(tip, .82) + up * -.95
            with m.at(T(*p)):
                m.lathe([(.2, -.2), (.28, -.14), (.18, -.06), (.1, 0)], segs=6, mat="iron", caps=(False, True), smooth=30)
            small_lamp(m, tuple(p - Z * .2), .28, down=True)
            for x in (-4.6, 4.6):
                bar(m, (x, -3.4, 0), (x, -3.4, 3.0), .12, .12, "iron", .012, up=(0, 1, 0))
                with m.at(T(x, -3.4, 2.92)):
                    m.lathe([(.08, 0), (.16, .05), (.26, .12), (.2, .2)], segs=6, mat="iron", caps=(True, False), smooth=30)
                small_lamp(m, (x, -3.4, 2.92), .26, down=True)

    return stone, metal


def dock_nodes(lod=False):
    st, me = dock_mooring(lod)
    n = {"stone": Node(st, material="env", near=("metal",)), "metal": Node(me, near=("stone",))}
    n["anchor_1"] = Node(None, pivot=(0.0, -23.0, 4.4))
    return n


def tower_nodes(lod=False):
    d = tower(lod)
    for i, (p, _) in enumerate(anchor_spots(), 1):
        d[f"anchor_{i}"] = Node(None, pivot=tuple(p))
    return d


ASSETS = {
    "tower_anchor": Asset(nodes=tower_nodes(False), ao=.8, budget=6250),
    "tower_anchor_lod1": Asset(nodes=tower_nodes(True), ao=.8, budget=1200),
    "wall_battlement_10": Asset(nodes=battlement_10(), ao=1.4, budget=950),
    "wall_low_10": Asset(nodes=wall_low_10(), ao=1.4, budget=320),
    "wall_turret": Asset(nodes=wall_turret(), ao=1.4, budget=1100),
    "fortress_gate": Asset(nodes=gate(), ao=1.4, budget=8750),
    "lift_engine": Asset(nodes=lift_engine(False), ao=1.0, budget=5750),
    "lift_engine_lod1": Asset(nodes=lift_engine(True), ao=1.0, budget=1800),
    "dock_mooring": Asset(nodes=dock_nodes(False), ao=.8, budget=3850),
    "dock_mooring_lod1": Asset(nodes=dock_nodes(True), ao=.8, budget=2150),
}
