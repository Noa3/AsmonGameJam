"""M3-DOCKPROPS: the enemy airship (hull only, 60 m) and the loose gear of the docks of Mission 3.

Run: blender/run.sh blender/build_assets.py -- mission3/dockprops [asset ...]
Look: ArenaReview.tscn with dock=1 (both airships, crane with the net on its hook, all props).

Metres, Z up, front to -Y. Origins: on the ground under the middle of the piece, except
  enemy_airship      under the middle of the keel, z = 0 is its lowest line; bow to -Y. It floats: place it, it has no legs.
  dock_gangway       hinge at the foot; the walk climbs towards -Y, the tip reaches 1.77 m, 10.1 m in front of the origin
  dock_cargo_net     eye of the ring (it hangs: put it at `hook_seat` of the crane, rotation 0)

Moving nodes (pivots are the node origins, axes in engine space, rotation 0 = as delivered):
  enemy_airship(_far)  propeller_1 (port), propeller_2 (starboard): rotation.z, opposite directions; rudder: rotation.y, +-30 degrees
                       empties: gangway (step of the boarding door, starboard), moor_bow, moor_stern
  dock_crane           jib: rotation.y, full circle; rope: scale.y; hook: position.y (child of jib). Lower the hook by d metres:
                       hook.position.y -= d and rope.scale.y = (6.55 + d) / 6.55. Empty hook_seat: where a load hangs
  dock_gangway         bridge: rotation.x, +-2.5 degrees while the ship bobs, negative = up; apron (child of bridge): rotation.x, the
                       opposite angle keeps it level; jack: position.y += 0.11 m per degree, so that it stays under the bridge
  dock_signal_lamp     lamp: rotation.y, full circle; empty light: place of a SpotLight3D

Collision, as boxes (COLLISION below): centre x, y, z and size x, y, z in the axes of this file; engine X = x, Y = z, Z = -y.
The third entry names the moving node that carries the box, the fourth a pitch about X in degrees.
Loose crates, barrels, rope and gas bottles of the dock are the props of models/ship (prop_crate_*, prop_barrel, ...).
"""
import math
import os
import random
import sys

import numpy as np
from mathutils import Matrix
from mathutils import Vector as V

COLLISION = {
    "enemy_airship": [((0, -3.7, 9.8), (8.8, 31.6, 9.4)), ((0, -23.7, 8.2), (4.6, 8.6, 6.4)), ((0, -29.1, 6.6), (1.1, 2.6, 2.6)), ((0, 18.5, 10.0), (5.4, 13.0, 5.6)),
                      ((0, 21.5, 16.0), (.5, 8.0, 9.5)), ((0, 21.8, 7.0), (.5, 7.0, 4.6)), ((0, 27.4, 12.3), (.4, 4.2, 17.6), "rudder"), ((0, 22.0, 10.2), (18.6, 8.8, .5)),
                      ((0, -2.5, 1.85), (5.0, 32.6, 3.7)), ((8.5, 9.3, 7.9), (2.3, 8.9, 2.9)), ((-8.5, 9.3, 7.9), (2.3, 8.9, 2.9))],
    "dock_crane": [((0, 0, .33), (3.9, 3.9, .66)), ((0, 2.2, 1.75), (2.3, 3.4, 2.2), "jib"), ((0, -.05, 3.6), (1.1, 1.9, 6.0), "jib"), ((0, -1.9, 8.6), (.9, 3.4, 4.2), "jib"),
                   ((0, -6.4, 11.3), (.7, 6.6, 1.8), "jib"), ((0, -9.45, 4.6), (.5, .7, 2.0), "hook")],
    "dock_gangway": [((0, -4.7, 1.03), (1.6, 9.5, .22), "bridge", -8.7), ((.80, -4.6, 1.60), (.16, 9.4, 1.1), "bridge", -8.7), ((-.80, -4.6, 1.60), (.10, 9.4, 1.1), "bridge", -8.7),
                     ((0, -6.3, .55), (2.4, 1.3, 1.1))],
    "dock_mooring_post": [((0, 0, 1.09), (1.1, 1.1, 2.18))],
    "dock_signal_lamp": [((0, 0, 2.35), (.40, .40, 4.7)), ((0, 0, .05), (1.1, 1.1, .10)), ((0, -.05, 5.3), (1.1, 1.1, 1.2), "lamp")],
    "dock_cargo_net": [((0, 0, -2.25), (2.1, 1.66, 1.66))],
    "dock_chain_coil": [((0, 0, .30), (1.64, 1.64, .60))],
    "dock_ammo_rack": [((0, 0, .68), (2.32, 1.16, 1.36))],
    "dock_aether_rack": [((0, 0, .84), (1.72, 1.0, 1.68))],
    "dock_crate_stack": [((0, 0, .97), (2.6, 1.95, 1.94))],
}

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ("mission2", "ship", "enemies"):
    _p = os.path.abspath(os.path.join(HERE, "..", _d))
    if _p not in sys.path:
        sys.path.append(_p)

from aegis.assets import Asset, Node  # noqa: E402
from aegis.geo import R, S, T, aim, bezier, lerp, linspace, smooth_fn  # noqa: E402
import kit as K  # noqa: E402
from lowpoly import rune  # noqa: E402
from parts import TAU, X, Y, Z, bar, box, facing, studs, torus, wheel  # noqa: E402



def flat(fn):
    """Runs a builder and splits its twisted quads. The occlusion bake starts its rays 4 mm above a face; on a twisted
    quad they begin below the face and the whole cell turns black. The exported triangle count stays the same."""
    def g(b):
        fn(b)
        for p in b.pieces:
            v = p["v"]
            new = {k: [] for k in ("f", "mats", "hidden", "has_uv", "edge", "plate")}
            at = 0
            for i, f in enumerate(p["f"]):
                loops = p["plate"][at:at + len(f)]
                at += len(f)
                cuts = [range(len(f))]
                if len(f) == 4:
                    a, c, d, e = (v[k] for k in f)
                    n = np.cross(d - a, e - c)
                    if abs(np.dot(c - a, n)) > .002 * max(np.linalg.norm(n), 1e-9):
                        cuts = [(0, 1, 2), (0, 2, 3)] if np.linalg.norm(d - a) <= np.linalg.norm(e - c) else [(1, 2, 3), (1, 3, 0)]
                for q in cuts:
                    new["f"].append([f[k] for k in q])
                    new["plate"] += [loops[k] for k in q]
                    for k in ("mats", "hidden", "has_uv", "edge"):
                        new[k].append(p[k][i])
            p.update(new)
    return g


def tube(b, path, r, segs=4, mat="gun", caps=(False, False), **k):
    """b.tube that shades round although it has few sides."""
    pc = b.tube(path, r, segs=segs, mat=mat, caps=caps, **k)
    pc["smooth"] = max(40, 360 / segs + 8) if not any(caps) else 80
    return pc


# ================================================================ enemy airship
# Charcoal is the tarred canvas of the palette ("fur": warm grey black cloth), crimson the red one.
TAR, RED, SEAM, SEAM_R = "fur", "cloth_red", "cloth_dark", "cloth_wine"
HALF = smooth_fn([(-28, .42), (-26, 1.15), (-23, 2.15), (-19.5, 3.05), (-15.5, 3.85), (-10, 4.55), (-3, 4.9), (4, 4.8), (10, 4.35), (16, 3.35), (21, 2.1), (25, 1.0)])
TOP = smooth_fn([(-28, 8.0), (-26, 9.3), (-23, 11.2), (-19.5, 12.7), (-15.5, 13.75), (-10, 14.6), (-3, 14.95), (4, 14.85), (10, 14.3), (16, 13.3), (21, 12.2), (25, 11.35)])
LOW = smooth_fn([(-28, 5.7), (-26, 5.35), (-23, 5.05), (-19.5, 4.85), (-10, 4.75), (0, 4.8), (6, 5.1), (12, 5.95), (18, 7.3), (25, 9.25)])
MID = smooth_fn([(-28, 6.8), (-23, 7.7), (-15, 9.0), (-5, 9.7), (5, 9.8), (15, 9.9), (25, 10.3)])
LONG = [20, 52, 78, 102, 128, 160, 200, 232, 258, 282, 308, 340]      # longerons in degrees: 0 port (+X), 90 top
RIBS = [-19.5, -15.6, -11.6, -7.6, -3.6, .4, 4.4, 8.4, 12.4, 16.2, 19.8, 23.0, 25.0]
RED_BAYS = {11: 7, 5: 7, 0: 4, 4: 4, 10: 3, 6: 3, 1: 2, 3: 2, 9: 1, 7: 1, 2: 1}      # red bays from the bow, a spearhead on each side
HINGE = 25.35                                                          # axis of the rudder
PROPS = {"propeller_1": (8.5, 14.0, 7.6), "propeller_2": (-8.5, 14.0, 7.6)}
PROP_R = 3.5
PLAQUE = 3                                                             # bay with the army badge


def hp(y, a, off=0.0):
    """Point on the frame of the hull, a in degrees."""
    t = math.radians(a)
    c, s = math.cos(t), math.sin(t)
    h = TOP(y) - MID(y) if s > 0 else MID(y) - LOW(y)
    return V(((HALF(y) + off) * c, y, MID(y) + (h + off) * s))


def facet(i):
    return LONG[i], LONG[(i + 1) % 12] + (360 if i == 11 else 0)


def tone(n, i):
    """Cloth of bay n, facet i; some panels are replaced or sun-bleached. Near and far version agree."""
    worn = random.Random(n * 31 + i + 7).random() < .24
    return (SEAM_R if worn else RED) if n < RED_BAYS.get(i, 0) else (SEAM if worn else TAR)


def hoop(b, y, prof, mat="gun", mats=None, smooth=20):
    """Polygonal rib. prof: [(dy, height above the frame), ...] from bow to stern."""
    return b.loft([[hp(y, a, h) + V((0, dy, 0)) for a in LONG][::-1] for dy, h in prof], mat=mat, mats=mats, caps=(False, False), smooth=smooth)


def canvas(b, lvl):
    """Panels of tarred canvas, laced to ribs and longerons: they sag inwards and pull folds at the lacing."""
    for n, (y0, y1) in enumerate(zip(RIBS, RIBS[1:])):
        for i in range(12):
            a0, a1 = facet(i)
            red = n < RED_BAYS.get(i, 0)
            p00, p01, p10, p11 = hp(y0, a0), hp(y0, a1), hp(y1, a0), hp(y1, a1)
            nrm = ((p10 - p00) + (p11 - p01)).cross((p01 - p00) + (p11 - p10)).normalized()
            wide = (p01 - p00).length
            rng = random.Random(n * 31 + i)
            sag = .30 * min(1, wide / 2.6) * rng.uniform(.8, 1.2)
            nv = 2 if i in (7, 8, 9) else 4 if wide > 2.1 else 3        # the underside stays simpler
            us = [0, .14, .5, .86, 1]
            fold = [0] + [(-1) ** j * rng.uniform(.4, 1) for j in range(nv - 2)] + [0]
            grid = linspace(0, 1, nv)

            def P(u, v, off=0.0):
                e = min(u, 1 - u)
                near = math.exp(-e * 7) * min(1, e * 8)                 # strongest just beside the rib
                d = sag * math.sin(math.pi * u) ** .8 * (.22 + .78 * math.sin(math.pi * v) ** .8) - .34 * near * float(np.interp(v, grid, fold))
                return p00.lerp(p01, v).lerp(p10.lerp(p11, v), u) + nrm * (off - d)
            K.sheet(b, P, us, nv, tone(n, i), smooth=75)
            if wide > 1.1 and nv > 2 and not (n == PLAQUE and i in (5, 11)):       # sewn lane across the panel
                w = .05 / (y1 - y0)
                K.sheet(b, lambda u, v: P(.5 + (u - .5) * 2 * w, v, .02), 2, nv, SEAM_R if red else SEAM, smooth=75)


def hull(b, lvl=0):
    far = lvl > 0
    if far:
        ys = [-27.6, -23.5, -19.5, -11.6, -3.6, 4.4, 12.4, 19.8, 25.0]
        for i in range(12):
            a0, a1 = facet(i)
            for n, (p, q) in enumerate(zip(RIBS, RIBS[1:])):
                K.sheet(b, lambda u, v: hp(lerp(p, q, u), a0 if v < .5 else a1, -.10), 2, 2, tone(n, i), smooth=35)
        b.loft([[hp(y, a, .1) for a in LONG][::-1] for y in ys[:3]], mat="gun", caps=(False, False), smooth=20)
        for y in (-19.5, -11.6, -3.6, 4.4, 12.4, 19.8):
            hoop(b, y, [(-.36, -.1), (0, .34), (.36, -.1)], mat="dark")
        b.loft([[hp(25, a) for a in LONG][::-1], [V((0, 25.2, 10.3)) + (hp(25, a) - V((0, 25, 10.3))) * .2 for a in LONG][::-1]], mat="gun", caps=(False, True))
    else:
        canvas(b, lvl)
        for k, y in enumerate(RIBS[1:-1]):
            s = .72 if k > 7 else 1.0
            hoop(b, y, [(-.31 * s, -.06), (-.27 * s, .12), (-.12 * s, .32 * s), (.12 * s, .32 * s), (.27 * s, .12), (.31 * s, -.06)], mats=["gun", "dark", "gun", "dark", "gun"])
            pts = []
            for i in range(12):
                a0, a1 = facet(i)
                p, q = hp(y, a0, .32 * s), hp(y, a1, .32 * s)
                n = (q - p).cross(Y).normalized() * -1
                m = max(1, round((q - p).length / .85))
                pts += [(p.lerp(q, (j + .5) / m) + Y * (j % 2 - .5) * .13 * s, n) for j in range(m)]
            studs(b, pts, .05, "steel", 3, .8)
        for a in LONG:                                                  # longerons, straight from rib to rib
            t = V((-math.sin(math.radians(a)), 0, math.cos(math.radians(a))))

            def L(u, v):
                j = round(u * (len(RIBS) - 1))
                x, h = prof[round(v * (len(prof) - 1))]
                return hp(RIBS[j], a, h) + t * x
            prof = ((-.15, -.04), (-.09, .15), (.09, .15), (.15, -.04)) if a not in (232, 258, 282, 308) else ((-.15, -.04), (0, .17), (.15, -.04))
            K.sheet(b, L, len(RIBS), len(prof), "dark", smooth=25)
        b.loft([[hp(25, a, .10) + V((0, d, 0)) for a in LONG][::-1] for d in (-.35, .08)] + [[V((0, 25.13, 10.3)) + (hp(25, a) - V((0, 25, 10.3))) * .3 for a in LONG][::-1]],
               mats=["gun", "gun"], caps=(False, True), smooth=20)
    bow(b, lvl)
    spine(b, lvl)
    fins(b, lvl)
    if not far:
        for s in (1, -1):                                               # army badge: steel plate bolted over the canvas
            p0, p1 = (hp(y, 0) for y in (RIBS[PLAQUE], RIBS[PLAQUE + 1]))
            c = (p0 + p1) / 2
            x = HALF(c.y) * math.cos(math.radians(20)) + .10
            m = facing((s * x, c.y, c.z + .1), (s, 0, 0))
            o = [(-1.15, 1.45), (-1.45, 1.15), (-1.45, -.35), (0, -1.60), (1.45, -.35), (1.45, 1.15), (1.15, 1.45)]
            with b.at(m):
                b.prism(o, .09, mat="dark", bevel=0)
                K.border(b, o, .13, .17, "gun", z=0, seat=True)
                studs(b, [((x_ * .93, y_ * .93, .17), (0, 0, 1)) for x_, y_ in o], .05, "brass", 4, .8)
            rune(b, 2.25, .09, place=m @ T(0, .06, .08), mat="brass")


def bow(b, lvl):
    """Armoured bow: overlapping courses of plate that run out into the ram of an ironclad."""
    ys = [-28.0, -26.2, -24.2, -22.0, -19.3]
    if not lvl:
        for k, (y0, y1) in enumerate(zip(ys, ys[1:])):
            b.loft([[hp(y, a, h) for a in LONG][::-1] for y, h in ((y0, .07), (y1 + .10, .15), (y1 + .10, .0))], mats=["gun", "dark"], caps=(False, False), smooth=18)
            pts = []
            for i in range(12):
                a0, a1 = facet(i)
                p, q = hp(y1 - .08, a0, .15), hp(y1 - .08, a1, .15)
                n = (q - p).cross(Y).normalized() * -1
                m = max(1, round((q - p).length / .62))
                pts += [(p.lerp(q, (j + .5) / m), n) for j in range(m)]
            studs(b, pts, .05, "steel", 3, .8)
        hoop(b, -19.5, [(-.42, .0), (-.42, .34), (-.28, .48), (.28, .48), (.42, .34), (.42, -.05)], mats=["dark", "gun", "gun", "gun", "dark"])
    # the ram: cast steel, a vertical wedge that reaches below the axis, its edge ground bright
    rows = [(-26.4, 9.20, 5.05, 1.10), (-27.9, 8.05, 5.20, .80), (-29.2, 7.25, 5.55, .48), (-30.4, 6.62, 6.14, .07)]
    rings = []
    for y, zt, zb, w in rows:
        c, h = (zt + zb) / 2, (zt - zb) / 2
        rings.append([V(p) for p in ((.06, y, zt), (w, y, c + h * .42), (w, y, c - h * .42), (.06, y, zb), (-.06, y, zb), (-w, y, c - h * .42), (-w, y, c + h * .42), (-.06, y, zt))])
    b.loft(rings, mat="dark", smooth=15)
    if lvl:
        b.add([(0, -28.2, 8.15), (.3, -20, 12.6), (-.3, -20, 12.6), (0, -20, 13.5), (0, -27.9, 8.6)], [[0, 1, 3, 4], [2, 0, 4, 3], [1, 2, 3]], "gun", smooth=5)
        return
    for sgn, line in ((1, [(-19.8, TOP(-19.8) + .16), (-22.3, TOP(-22.3) + .18), (-24.6, TOP(-24.6) + .18), (-26.6, 9.05), (-28.2, 7.85), (-29.4, 7.13), (-30.45, 6.60)]),
                      (-1, [(-24.0, 4.90), (-26.5, 5.0), (-28.0, 5.20), (-29.2, 5.52), (-30.45, 6.16)])):
        ring = []                                                       # cutwater: a bar that carries the edge
        for j, (y, z) in enumerate(line):
            a, c = line[max(j - 1, 0)], line[min(j + 1, len(line) - 1)]
            d = V((0, c[0] - a[0], c[1] - a[1])).normalized()
            up = V((0, d.z, -d.y)) * (1 if d.cross(X).dot(Z) * sgn < 0 else -1)
            up = up if up.z * sgn > 0 else -up
            q = V((0, y, z))
            w = .17 - .10 * j / (len(line) - 1)
            ring.append([q - up * .25 + X * w, q + up * .10 + X * w * .8, q + up * .27, q + up * .10 - X * w * .8, q - up * .25 - X * w])
        b.loft(ring, mat="steel", smooth=12)
    for y, k in ((-27.1, 1.0), (-28.6, .62)):                           # shrunk-on bands
        f = [lerp(rings[0 if y < -26.4 and y > -27.9 else 1][j], rings[1 if y > -27.9 else 2][j], .47 if k == 1 else .54) for j in range(8)]
        c = sum(f, V()) / 8
        b.loft([[c + (p - c) * q + Y * d for p in f] for d, q in ((-.16, 1.0), (-.13, 1.10), (.13, 1.10), (.16, 1.0))], mat="dark", caps=(False, False), smooth=15)
    torus(b, T(0, -25.2, 4.72) @ R("X", 90) @ R("Y", 0), .34, .07, 10, 4, "gun")      # mooring eye
    box(b, (-.10, -25.45, 4.85), (.10, -24.95, 5.25), "gun")


def spine(b, lvl):
    """Dorsal keel with cable cutters: the saw line of the silhouette."""
    ys = [y for y in RIBS[1:9]]
    tips = []
    for k, y in enumerate(ys):
        s = (.75, .95, 1.1, 1.15, 1.1, 1.0, .9, .75)[k]
        z = TOP(y) + .05
        o = [(y - .9 * s, z), (y + .75 * s, z), (y + 1.0 * s, z + .55 * s), (y + 2.0 * s, z + 1.75 * s), (y + .2 * s, z + .95 * s)]
        tips.append(V((0, y + 1.9 * s, z + 1.68 * s)))
        with b.at(PLANE_V, T(0, 0, -.07)):
            b.prism(o if not lvl else [o[0], o[1], o[3]], .14, mat="gun", bevel=0)
    if lvl:
        return
    for a, c in zip(ys, ys[1:]):
        bar(b, (0, a, TOP(a) + .12), (0, c, TOP(c) + .12), .46, .40, "dark", caps=False)
    for p, q in zip(tips, tips[1:]):
        tube(b, [p, (p + q) / 2 - Z * .18, q], .028, segs=3, mat="dark", caps=(False, False))
    tube(b, [tips[0], hp(-19.6, 90, .45)], .028, segs=3, mat="dark", caps=(False, False))
    with b.at(T(0, -9.5, TOP(-9.5) - .1)):                              # lookout cupola
        b.lathe([(1.0, 0), (1.0, .55), (.92, .60), (.92, .82), (1.02, .86), (.86, 1.15), (.45, 1.38), (0, 1.44)], segs=10,
                mats=["gun", "gun", "pane", "gun", "gun", "gun", "gun"], caps=(False, False), smooth=40)
        for i in range(10):
            a = TAU * i / 10
            bar(b, (.95 * math.cos(a), .95 * math.sin(a), .58), (.95 * math.cos(a), .95 * math.sin(a), .88), .09, .07, "gun", up=(math.cos(a), math.sin(a), 0), caps=False)
    for y in (-1.6, 6.4):                                               # gas valves
        with b.at(T(0, y, TOP(y) + .1)):
            b.lathe([(.55, 0), (.55, .30), (.72, .34), (.60, .52), (0, .66)], segs=8, mats=["gun", "gun", "gun", "gun"], caps=(False, False), smooth=49)


PLANE_V = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # local x = ship y, local y = z, normal = port


def plane_h(s, z):
    return Matrix(((0, s, 0, 0), (1, 0, 0, 0), (0, 0, -s, z), (0, 0, 0, 1)))


def scallop(p, q, depth, n=4):
    """Cloth edge between two battens, pulled in by its tension."""
    p, q = V((*p, 0)), V((*q, 0))
    d = (q - p).normalized()
    w = V((-d.y, d.x, 0))
    return [(p.lerp(q, t) + w * depth * math.sin(math.pi * t)).xy.to_tuple() for t in linspace(0, 1, n + 1)][1:-1]


def fin(b, m, panels, bars, cables, th, lvl):
    """Control surface: canvas panels [(outline, colour)] on steel bars [(p, q, width)], bolt ropes [points]."""
    with b.at(m):
        for o, mat in panels:
            with b.at(T(0, 0, -th / 2)):
                b.prism(o, th, mat=mat, bevel=0)
        for p, q, w in bars:
            bar(b, (*p, 0), (*q, 0), w, th + (.16 if not lvl else .1), "gun", caps=not lvl)
            if not lvl:
                P, Q = V((*p, 0)), V((*q, 0))
                n = max(2, round((Q - P).length / 2.4))
                studs(b, [(P.lerp(Q, (j + .5) / n) + Z * s * (th / 2 + .08), (0, 0, s)) for j in range(n) for s in (-1, 1)], .05, "gun", 3, .8)
        for line in cables if not lvl else ():
            tube(b, [(*p, 0) for p in line], .05, segs=3, mat="dark", caps=(False, False))


def fins(b, lvl):
    A, B_, C, D = (13.6, 13.45), (22.6, 19.7), (25.0, 20.5), (25.0, 11.2)
    e = (18.9, 12.45)
    f = (V((*A, 0)).lerp(V((*B_, 0)), .60)).xy.to_tuple()
    fin(b, PLANE_V, [([A, e, f], TAR), ([f, e, D, C, B_], RED)], [(A, B_, .30), (B_, C, .26), ((25.0, 11.0), C, .24), (e, f, .20), ((21.9, 11.9), (22.6, 19.6), .18)], (), .22, lvl)
    lo = [(17.0, 7.2), (25.0, 9.3), (25.0, 4.7), (23.0, 5.0)]
    fin(b, PLANE_V, [(lo, TAR)], [(lo[0], lo[3], .28), (lo[3], lo[2], .24), (lo[1], lo[2], .22)], (), .22, lvl)
    for s in (1, -1):
        root, tip, aft, in_ = (14.6, 3.2), (23.2, 8.9), (26.8, 9.7), (25.2, 1.0)
        mid = (26.0, 5.2)
        g = (V((*root, 0)).lerp(V((*tip, 0)), .52)).xy.to_tuple()
        s1, s2 = scallop(mid, aft, .55, 4 if not lvl else 2), scallop(in_, mid, .42, 4 if not lvl else 2)
        fin(b, plane_h(s, MID(20)), [([root, (23.6, 1.0), in_, *s2, mid, g], TAR), ([g, mid, *s1, aft, tip], RED)],
            [(root, tip, .30), (tip, aft, .24), (g, mid, .20), ((18.6, 2.5), in_, .22)], ([in_, *s2, mid], [mid, *s1, aft]), .22, lvl)
        if not lvl:                                                     # stays to the upper and lower fin
            tube(b, [(s * 8.7, 23.1, MID(20) + .1), (0, 22.7, 19.3)], .03, segs=3, mat="dark", caps=(False, False))
            tube(b, [(s * 8.7, 23.1, MID(20) - .1), (0, 23.1, 5.3)], .03, segs=3, mat="dark", caps=(False, False))
    if not lvl:
        torus(b, T(0, 23.0, 4.72) @ R("X", 90), .20, .045, 6, 3, "gun")      # stern mooring ring
    for s in (1, -1):                                                   # badge on the tail, bolted to the battens
        rune(b, 3.9, .08, place=facing((s * .17, 21.9, 15.55), (s, 0, 0)), mat="brass")


def rudder(b, lvl=0):
    h = HINGE + .05
    n = 4 if not lvl else 2
    pts = [(h, 4.5), (28.6, 3.5), (28.3, 9.2), (29.35, 14.7), (29.6, 21.1), (h, 20.4)]
    c = [scallop(p, q, d, n) for p, q, d in ((pts[1], pts[2], .75), (pts[2], pts[3], .75), (pts[3], pts[4], .8))]
    b1, b2 = (h, 9.9), (h, 14.2)
    fin(b, PLANE_V, [([pts[0], pts[1], *c[0], pts[2], b1], TAR), ([b1, pts[2], *c[1], pts[3], b2], RED), ([b2, pts[3], *c[2], pts[4], pts[5]], TAR)],
        [(pts[0], pts[5], .26), (pts[0], pts[1], .22), (b1, pts[2], .20), (b2, pts[3], .20), (pts[5], pts[4], .24)],
        ([pts[1], *c[0], pts[2]], [pts[2], *c[1], pts[3]], [pts[3], *c[2], pts[4]]), .20, lvl)
    if not lvl:
        for z in (5.4, 8.0, 12.6, 16.4, 19.6):                          # hinge barrels
            b.cyl((0, HINGE, z - .28), (0, HINGE, z + .28), .20, segs=6, mat="dark", bevel=0)
        with b.at(T(0, 28.35, 9.2)):                                    # small stern lamp
            b.lathe([(.10, -.16), (.13, -.12), (.13, .12), (.08, .18)], segs=6, mats=["gun", "glow_gold", "gun"], smooth=64)


# ---------------------------------------------------------------- engines
def propeller(b, name="propeller_1", lvl=0):
    """Pusher screw of three sabre blades; axis along Y, the two screws turn against each other."""
    p = V(PROPS[name])
    m = aim(p, p + Y, up=Z)
    with b.at(m, S(1, -1 if name == "propeller_2" else 1, 1)):
        if lvl:
            b.lathe([(.46, -.35), (.46, .35), (0, 1.3)], segs=5, mat="dark", caps=(False, False))
        else:
            b.lathe([(.50, -.42), (.58, -.30), (.58, .30), (.46, .40), (.40, .80), (.20, 1.25), (0, 1.4)], segs=9, mats=["gun", "dark", "gun", "dark", "gun", "gun"], caps=(True, False), smooth=44)
        for i in range(3):
            with b.at(R("Z", 30 + 120 * i)):
                if not lvl:
                    b.cyl((.45, 0, 0), (.95, 0, 0), .24, .17, segs=7, mat="gun", bevel=0)
                rings = []
                for t in (0, .22, .48, .72, .90, 1) if not lvl else (0, .45, 1):
                    c = np.interp(t, (0, .22, .48, .72, .90, 1), (.30, .78, 1.02, .92, .58, .10))
                    sweep = .62 * t ** 2.2 - .28 * math.sin(math.pi * t)
                    tw = math.radians(lerp(54, 20, t ** .7))
                    th = .085 * (1 - .7 * t)
                    sec = [(-.5, 0), (-.1, -1), (.5, 0), (-.1, 1)] if lvl or t in (0, 1) else [(-.5, 0), (-.1, -1), (.5, 0), (-.1, 1)]
                    x = lerp(.75, PROP_R, t)
                    rings.append([V((x, sweep + q * c * math.cos(tw) - h * th * math.sin(tw), q * c * math.sin(tw) + h * th * math.cos(tw))) for q, h in sec])
                b.loft(rings, mats=["dark", "dark", "dark", "dark", "brass"] if not lvl else "dark" and ["dark", "dark"], smooth=40)


def engines(b, lvl=0):
    """Two boiler cars on outriggers at the ribs y 8.4 and 12.4."""
    for s in (1, -1):
        x, y, z = PROPS["propeller_1"]
        x *= s
        with b.at(aim((x, y, z), (x, y + 1, z), up=Z)):
            if lvl:
                b.lathe([(.3, -8.6), (1.05, -7.4), (1.05, -2.4), (.5, -.4)], segs=6, mat="gun")
            else:
                b.lathe([(.16, -8.8), (.30, -8.7), (.62, -8.25), (.98, -7.3), (1.02, -7.2), (1.02, -2.7), (.88, -2.3), (.88, -1.7), (.62, -1.1), (.52, -.47)], segs=12,
                        mats=["dark", "gun", "gun", "dark", "gun", "dark", "gun", "dark", "gun"], smooth=34)
                for q in (-7.0, -5.6, -4.3, -2.95):
                    b.lathe([(1.0, q - .13), (1.10, q), (1.0, q + .13)], segs=12, mat="dark", caps=(False, False), smooth=34)
                    studs(b, [((1.10 * math.cos(a), 1.10 * math.sin(a), q), (math.cos(a), math.sin(a), 0)) for a in (TAU * (j + .5) / 8 for j in range(8))], .045, "steel", 3, .8)
                for a in ((.5, 3.5, 1.5) if s > 0 else (1.5, 2.5, .5)):    # steam cylinders, left out on the blind side
                    c, q = math.cos(a * math.pi / 2) * .95, math.sin(a * math.pi / 2) * .95
                    K.rod(b, (c, q, -2.6), (c * .72, q * .72, -.8), .15, "copper", "steel", segs=5)
        for dy, h in (((-6.3, 2.5), (-5.1, 2.0)) if not lvl else ((-5.7, 2.4),)):       # raked stacks, rusted at the head
            p = V((x, y + dy, z + .85))
            with b.at(aim(p, p + V((0, .62, 1)))):
                if lvl:
                    b.lathe([(.34, 0), (.34, h)], segs=4, mat="old_iron")
                else:
                    b.lathe([(.42, 0), (.27, .30), (.27, h - .5), (.36, h - .42), (.36, h), (.27, h), (.23, h - .4)], segs=8,
                            mats=["gun", "gun", "old_iron", "old_iron", "old_iron", "dark"], caps=(False, True), smooth=49)
        for yy in (8.4, 12.4):                                          # outriggers
            q = V((x - s * .85, yy, z))
            for a, r in ((340, .15), (308, .13)):
                h = hp(yy, a if s > 0 else 180 - a, .1)
                tube(b, [q + Z * (.35 if a == 340 else -.35), h], r, segs=5 if not lvl else 3, mat="gun", caps=(False, False))
            if not lvl:
                tube(b, [q + Z * .9, hp(yy, 20 if s > 0 else 160, .2)], .035, segs=3, mat="dark", caps=(False, False))
                tube(b, [q - Z * .9, V((s * GB(yy) * TUMBLE, yy, GT))], .09, segs=4, mat="gun", caps=(False, False))
        if not lvl:
            tube(b, [V((x - s * .85, 8.4, z)), hp(12.4, 340 if s > 0 else 200, .1)], .05, segs=3, mat="dark", caps=(False, False))
            K.pipe(b, [(x - s * .7, 9.6, z + .8), (x - s * 1.8, 9.9, z + 1.1), (x - s * 3.2, 10.2, z + 1.5), (s * HALF(10.4) * .9, 10.4, z + 1.9)], .13, "copper", segs=5, n=2, collars=False)


# ---------------------------------------------------------------- gondola
GB = smooth_fn([(-18.8, .06), (-17.2, .80), (-14.5, 1.62), (-11, 2.22), (-5, 2.5), (4, 2.5), (9, 2.1), (12, 1.45), (13.8, .85)])
GK = smooth_fn([(-18.8, 2.15), (-17.2, 1.35), (-14.5, .62), (-11, .16), (-6, 0), (5, 0), (9, .35), (12, 1.05), (13.8, 1.7)])
GW = smooth_fn([(-18.8, 2.5), (-14, 1.85), (-8, 1.6), (8, 1.6), (13.8, 2.1)])         # height of the widest line
GT, TUMBLE = 3.55, .76


def flank(y, v, off=0.0):
    """Port wall of the gondola between its widest line (v 0) and the roof edge (v 1)."""
    p, q = V((GB(y), y, GW(y))), V((GB(y) * TUMBLE, y, GT))
    n = V((q.z - p.z, 0, p.x - q.x)).normalized()
    return p.lerp(q, v) + n * off


def flank_m(y, v, off=0.0):
    e = .2
    n = (flank(y + e, v) - flank(y - e, v)).cross(flank(y, 1) - flank(y, 0)).normalized()
    return facing(flank(y, v, off), n)


PORTS = [-8.4, -4.9, -1.4, 2.1, 5.6]           # gun deck
HATCH = 9.3


def gondola(b, lvl=0):
    """Closed, armoured and hung close below the hull; the walls lean inwards like those of an ironclad."""
    ys = [-18.8, -17.2, -15.6, -13.2, -10.2, -6.6, -3.1, .4, 3.9, 7.4, 10.2, 12.2, 13.8] if not lvl else [-18.8, -16.5, -11, -5, 4, 10, 13.8]

    def grid(f):
        return lambda u, v: f(ys[round(u * (len(ys) - 1))], v)
    n = len(ys)

    def bilge(y):
        return V((GB(y) * .70, y, lerp(GK(y), GW(y), .40)))

    def under(y, v):
        w = min(.16, GB(y) * .5)
        return [V((w, y, GK(y))), bilge(y), V((GB(y), y, GW(y)))][round(v * 2)]
    for side in (1, -1):
        with b.at(S(side, 1, 1)):
            K.sheet(b, grid(under), n, 3, "old_iron", smooth=20)
            K.sheet(b, grid(lambda y, v: flank(y, v)), n, 2, "gun", smooth=20)
            K.sheet(b, grid(lambda y, v: V((GB(y) * TUMBLE * (1 - v), y, GT + .12 * v))), n, 2, "gun", smooth=20)
            K.sheet(b, grid(lambda y, v: V((min(.16, GB(y) * .5) * v, y, GK(y)))), n, 2, "gun", smooth=20)
            K.sheet(b, lambda u, v: [[V((0, 13.8, GK(13.8))), V((0, 13.8, GT + .1))], [V((GB(13.8), 13.8, GW(13.8))), flank(13.8, 1)]][round(u)][round(v)], 2, 2, "gun", flip=True)
            if lvl:
                for y in PORTS:
                    m = flank_m(y, .5)
                    with b.at(m):
                        bar(b, (0, 0, 0), (0, 0, 1.3), .3, .3, "dark", up=Y)
                for y in (-15.6, -7.6, .4, 8.4):
                    tube(b, [flank(y, 1), hp(y, 308, .1)], .13, segs=3, mat="gun", caps=(False, False))
                continue
            prof = [(-.16, -.02), (-.10, .13), (.10, .13), (.16, -.02)]                   # armour shelf on the widest line, coaming on the roof edge

            def shelf(y, v):
                z, o = prof[round(v * 3)]
                return V((GB(y) + o, y, GW(y) + z))
            K.sheet(b, grid(shelf), n, 4, "gun", smooth=25)

            def coam(y, v):
                z, o = ((-.20, .0), (-.17, .09), (.14, .09), (.16, -.06), (.02, -.06))[round(v * 4)]
                p = flank(y, 1)
                return V((p.x + o, y, p.z + z))
            K.sheet(b, grid(coam), n, 5, "gun", smooth=25)
            for k, y in enumerate((-12.3, -10.2, -6.65, -3.15, .35, 3.85, 7.4, 11.0)):    # butt straps and their rivets
                m = flank_m(y, .5)
                h = (flank(y, 1) - flank(y, 0)).length
                with b.at(m):
                    bar(b, (0, -h / 2 + .1, .02), (0, h / 2 - .15, .02), .30, .05, "dark", up=Z, caps=False)
                    studs(b, [((e * .10, (j + .5) * h / 6 - h / 2, .045), (0, 0, 1)) for j, e in enumerate((-1, 1, -1, 1, -1, 1))], .034, "steel", 3, .8)
                w0, w1, w2 = V((min(.16, GB(y) * .5), y, GK(y))), bilge(y), V((GB(y), y, GW(y)))
                for p, q in ((w0, w1), (w1, w2)) if k % 2 == 0 else ():
                    bar(b, p, q, .16, .10, "gun", up=Y.cross(q - p), caps=False)
            for y in PORTS:
                gunport(b, flank_m(y, .50, .0))
            for y, w in ((-16.3, .78), (-15.2, .78), (-14.1, .78)):                       # bridge: slits behind a steel visor
                with b.at(flank_m(y, .62)):
                    K.sheet(b, lambda u, v: V((lerp(-w / 2, w / 2, u), lerp(-.17, .17, v), .03)), 2, 2, "pane")
                    K.border(b, K.rect(w + .16, .50), .09, .08, "dark", seat=True)
                    for e in (-.14, .14):
                        bar(b, (e, -.18, .05), (e, .18, .05), .035, .04, "dark", up=Z, caps=False)
                    with b.at(T(0, .29, .15) @ R("X", -40)):
                        b.box((w + .24, .30, .04), mat="gun", bevel=0)
            suspension(b)
    # prow bar and keel shoe
    pts = [V((0, y, z)) for y, z in ((-18.80, GT + .18), (-18.86, 2.9), (-18.82, 2.12), (-17.3, 1.36), (-14.6, .58), (-11, .10))]
    tube(b, pts, [.12, .15, .15, .15, .17, .18], segs=4 if not lvl else 3, mat="gun")
    if lvl:
        return
    bar(b, (0, -11, -.02), (0, 5, -.02), .36, .12, "old_iron")
    for y, r in ((-6.0, .70), (4.6, .62)):                              # access trunks into the hull
        with b.at(T(0, y, GT)):
            h = LOW(y) - GT + .3
            b.lathe([(r * 1.25, .05), (r * 1.25, .20), (r, .26), (r, h)], segs=10, mats=["gun", "gun", "gun"], caps=(False, False), smooth=40)
    with b.at(S(-1, 1, 1)):
        hatch(b)
    searchlight(b)


def gunport(b, m):
    """Port 1.30 x .95 m with its lid hauled up by two chains; the inside of the lid is red lead."""
    w, h = 1.30, .95
    with b.at(m):
        K.sheet(b, lambda u, v: V((lerp(-w / 2, w / 2, u), lerp(-h / 2, h / 2, v), .012)), 2, 2, "dark")
        K.border(b, K.rect(w + .26, h + .26), .13, .15, "gun", seat=True)
        with b.at(T(0, h / 2 + .10, .16) @ R("X", 68)):
            b.add([(-w / 2, 0, -.03), (w / 2, 0, -.03), (w / 2, h, -.03), (-w / 2, h, -.03), (-w / 2, 0, .03), (w / 2, 0, .03), (w / 2, h, .03), (-w / 2, h, .03)],
                  [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], ["gun"] * 2 + ["gun"] * 4)
            K.sheet(b, lambda u, v: V((lerp(-w * .44, w * .44, u), lerp(h * .08, h * .92, v), .036)), 2, 2, "crimson")
        for e in (-1, 1):                                               # the chains that hold the lid
            tube(b, [(e * w * .42, h / 2 + .44, .92), (e * w * .42, h / 2 + .98, .04)], .018, segs=3)
        with b.at(R("X", 21)):                                          # the gun lies level although the wall leans
            b.lathe([(.27, -.15), (.25, .45), (.19, .52), (.15, 1.55), (.22, 1.66), (.21, 1.86), (.11, 1.86)], segs=7,
                    mats=["gun", "gun", "gun", "gun", "steel", "dark"], caps=(False, False), smooth=55)
            K.sheet(b, lambda u, v: V((lerp(-.1, .1, u), lerp(-.1, .1, v), 1.80)), 2, 2, "dark")


def suspension(b):
    """Port half: struts at every rib, crossed wire between them, long ropes to bow and stern."""
    at = [y for y in RIBS if -16 < y < 12.5]
    for y in at:
        foot = flank(y, 1) + Z * .1
        if y > 12:
            foot = flank(12.3, 1) + Z * .1
        for a, r in ((308, .12), (282, .09)):
            tube(b, [foot, hp(y, a, .1)], r, segs=4, mat="gun", caps=(False, False))
    for y0, y1 in zip(at, at[1:]):
        for p, q in ((y0, y1), (y1, y0)):
            tube(b, [flank(min(p, 12.3), 1) + Z * .1, hp(q, 308, .1)], .028, segs=3, mat="steel", caps=(False, False))
    for p, y, a in (((.45, -18.2, GT), -23.9, 308), ((.9, -17.0, GT), -19.5, 308), ((1.0, -16.6, GT), -19.5, 340), ((.8, 13.4, GT), 19.8, 308), ((.9, 13.0, GT), 16.2, 308), ((.95, 12.7, GT), 16.2, 340)):
        q = hp(y, a, .2)
        tube(b, [p, q], .036, segs=3, mat="dark", caps=(False, False))
        with b.at(aim(p, q)):                                           # bottle screw
            b.lathe([(.04, .50), (.075, .70), (.04, .90)], segs=4, mat="gun", caps=(False, False), smooth=60)


def hatch(b):
    """Boarding door on the starboard side (authored to port, mirrored by the caller); empty `gangway` lies on its step."""
    m = flank_m(HATCH, .46)
    with b.at(m):
        K.border(b, K.rect(1.25, 1.85, .2), .13, .12, "gun", seat=True)
        b.prism(K.rect(1.05, 1.65, .16), .06, mat="crimson", bevel=0, back=False)
        wheel(b, T(0, .05, .13), .19, .022, 3, "brass", 8)
        for y in (-.55, .55):
            bar(b, (-.62, y, .09), (-.25, y, .09), .09, .05, "gun", up=Z)
    p = flank(HATCH, 0)
    box(b, (p.x - .1, HATCH - .8, p.z - .02), (p.x + .75, HATCH + .8, p.z + .05), "gun", axis=1)
    for s in (-1, 1):
        bar(b, (p.x - .15, HATCH + s * .7, p.z - .75), (p.x + .68, HATCH + s * .7, p.z - .02), .07, .09, "gun", up=Y)
        tube(b, [(p.x + .70, HATCH + s * .76, p.z), (p.x + .70, HATCH + s * .76, p.z + 1.05), (p.x - .18, HATCH + s * .76, p.z + 1.2)], .025, segs=4, mat="steel", caps=(False, False))


def searchlight(b):
    p = V((0, -16.9, .62))
    b.cyl(p + Z * .85, p + Z * .25, .10, segs=6, mat="gun", bevel=0)
    for s in (-1, 1):
        bar(b, p + V((s * .44, 0, 0)), p + V((s * .44, 0, .40)), .05, .12, "gun", up=Y)
    bar(b, p + V((-.46, 0, .38)), p + V((.46, 0, .38)), .12, .06, "gun")
    d = V((0, -1, -.35)).normalized()
    with b.at(aim(p - d * .30, p + d)):
        b.lathe([(.20, -.10), (.34, .02), (.38, .12), (.38, .52), (.44, .54), (.44, .64), (.35, .64), (.33, .56)], segs=10, mats=["gun", "gun", "gun", "brass", "brass", "brass", "dark"], caps=(True, False), smooth=40)
        b.lathe([(.33, .56), (.20, .60), (0, .62)], segs=10, mats=["pane", "glass"], caps=(False, False), smooth=60)


def ship_nodes(lvl):
    f = lambda fn, *a: flat(lambda b: fn(b, *a, lvl))  # noqa: E731
    t = {"hull": Node(f(hull), pivot=(0, 0, 9.7), near=() if lvl else ("gondola",)), "gondola": Node(f(gondola), pivot=(0, 0, 3.5), near=() if lvl else ("hull",)),
         "engines": Node(f(engines), pivot=(0, 10.4, 7.6)), "rudder": Node(f(rudder), pivot=(0, HINGE, 10.3))}
    for n in PROPS:
        t[n] = Node(f(propeller, n), pivot=PROPS[n])
    p = flank(HATCH, 0)
    t["gangway"] = Node(None, pivot=(-p.x - .75, HATCH, p.z + .05))
    t["moor_bow"] = Node(None, pivot=(0, -25.2, 4.4))
    t["moor_stern"] = Node(None, pivot=(0, 23.0, 4.55))
    return t


# ================================================================ small parts of the dock gear
def small_lamp(b, p, r=.2, mat="gun"):
    """Warm caged bulb that hangs at p."""
    with b.at(T(*p)):
        b.lathe([(0, -r * 1.25), (r * .6, -r * .9), (r * .6, -r * .2)], segs=6, mat="glow_gold", caps=(False, False), smooth=64)
        b.lathe([(r * 1.25, -r * .35), (r * 1.1, -r * .1), (r * .35, r * .3), (r * .2, r * .8)], segs=6, mat=mat, caps=(True, True), smooth=64)


def cog(b, m, r, teeth, t, mat="brass"):
    """Cast gear with a solid web."""
    o = [(q * r * math.cos(a), q * r * math.sin(a)) for i in range(teeth)
         for q, a in ((k, TAU * (i + f) / teeth) for f, k in ((.08, 1), (.42, 1), (.56, .86), (.94, .86)))]
    with b.at(m):
        b.prism(o, t, mat=mat, bevel=0)
        b.lathe([(r * .70, t), (r * .66, t * 1.3), (r * .30, t * 1.3), (r * .26, t * 1.9), (0, t * 1.9)], segs=10, mats=[mat, "dark", mat, mat], caps=(False, False), smooth=40)


ROPE = "mud"                                                            # weathered hemp


def rope(b, pts, r=.03, mat=ROPE, segs=4):
    tube(b, pts, r, segs=segs, mat=mat, caps=(False, False))


def hook(b, p, r, k=1.0, n=11, segs=6):
    """Forged hook below p; returns the seat where a load hangs."""
    p = V(p)
    c = p - Z * (r * 2.3)
    pts = [p, p - Z * r * 1.0] + [c + V((0, r * math.cos(a), r * math.sin(a))) for a in linspace(math.radians(72), math.radians(-205), n)]
    m = len(pts)
    tube(b, pts, [r * .30] * 2 + [r * (.28 + .18 * math.sin(math.pi * i / (m - 3))) * k for i in range(m - 3)] + [r * .12], segs=segs, mat="gun", squash=.85)
    return c - Z * r * .58


# ---------------------------------------------------------------- dock crane
JIB = [(0, .75), (.02, 3.0), (-.32, 5.6), (-1.55, 8.2), (-3.85, 10.3), (-6.5, 11.45), (-8.9, 11.8)]       # centre line (y, z) of the curved box girder
SHEAVE, HOOK = V((0, -9.35, 11.85)), V((0, -9.45, 5.3))


def jib_line():
    c = bezier([(0, y, z) for y, z in JIB], 3)
    out = []
    for i, p in enumerate(c):
        d = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)]).normalized()
        t = i / (len(c) - 1)
        out.append((p, d, V((0, d.z, -d.y)), float(np.interp(t, (0, .3, .65, 1), (1.75, 1.65, 1.1, .52))), float(np.interp(t, (0, 1), (1.10, .44)))))
    return out


def crane_base(b):
    b.lathe([(1.95, 0), (1.95, .16), (1.65, .22), (1.60, .48), (0, .48)], segs=18, mats=["gun", "gun", "dark", "gun"], caps=(False, False), smooth=25)
    for i in range(9):
        a = TAU * (i + .5) / 9
        b.cyl((1.79 * math.cos(a), 1.79 * math.sin(a), .16), (1.79 * math.cos(a), 1.79 * math.sin(a), .30), .07, segs=5, mat="steel", bevel=0, caps=(False, True))


def crane_jib(b):
    """Curved riveted box girder after Fairbairn, with its steam winch on the turntable behind it."""
    L = jib_line()
    b.loft([[p + o * h / 2 * u + X * w / 2 * v for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))] for p, d, o, h, w in L], mat="old_iron", smooth=35)
    pc, dark = b.pieces[-1], b._mat("gun")                              # flanges painted dark, webs rusted
    pc["mats"] = [dark if k % 4 in (0, 2) or k >= 4 * (len(L) - 1) else m for k, m in enumerate(pc["mats"])]
    for v in (-1, 1):
        for u in (-1, 1):                                               # corner angles of the box, with their rivets
            K.sheet(b, lambda a, c: (lambda p, d, o, h, w: p + o * u * (h / 2 + .012 - .15 * c) + X * v * (w / 2 + .022))(*L[round(a * (len(L) - 1))]), len(L), 2, "gun", flip=u * v > 0, smooth=40)
            line = [p + o * u * (h / 2 - .065) + X * v * (w / 2 + .022) for p, d, o, h, w in L]
            pts = []
            for a, c in zip(line, line[1:]):
                n = max(1, round((c - a).length / .52))
                pts += [(a.lerp(c, (j + .5) / n), X * v) for j in range(n)]
            studs(b, pts, .030, "steel", 3, .8)
        for i in (3, 6, 9, 12, 15):                                     # butt straps
            p, d, o, h, w = L[i]
            bar(b, p - o * (h / 2 - .14) + X * v * (w / 2 + .012), p + o * (h / 2 - .14) + X * v * (w / 2 + .012), .26, .035, "gun", up=X * v, caps=False)
    # head: cheeks, sheave, pin
    p, d, o, h, w = L[-1]
    for v in (-1, 1):
        with b.at(facing(p + X * v * .15, X * v)):
            s = 1 if v > 0 else -1                                      # local x = +y on the port side
            b.prism([(s * a, c) for a, c in ((.55, -.30), (.55, .28), (-.30, .34), (-.70, .20), (-.70, -.12), (-.35, -.32))], .07, mat="gun", bevel=0)
    with b.at(aim(SHEAVE - X * .10, SHEAVE + X)):
        b.lathe([(.42, 0), (.34, .06), (.34, .14), (.42, .20)], segs=13, mats=["gun", "steel", "gun"], caps=(True, True), smooth=31)
    b.cyl(SHEAVE - X * .30, SHEAVE + X * .30, .07, segs=8, mat="steel", bevel=0)
    for i in (5, 10, 15):                                               # rollers carry the rope over the back
        p, d, o, h, w = L[i]
        q = p + o * (h / 2 + .13)
        b.cyl(q - X * .20, q + X * .20, .09, segs=7, mat="steel", bevel=0)
        for v in (-1, 1):
            bar(b, q + X * v * .23 - o * .16, q + X * v * .23 + o * .08, .12, .03, "gun", up=X, caps=True)
    drum = V((0, 1.85, 1.55))
    path = [drum + V((0, .28, .1))] + [p + o * (h / 2 + .235) for p, d, o, h, w in (L[5], L[7], L[9], L[10], L[12], L[14], L[15], L[17])] + [SHEAVE + V((0, .05, .36)), SHEAVE + V((0, -.24, .27)), SHEAVE + V((0, -.36, 0))]
    rope(b, path, .024, "steel", 4)
    rope(b, [SHEAVE + V((0, .33, -.2)), SHEAVE + V((0, .20, -.45))], .05, "gun", 5)
    small_lamp(b, L[8][0] - L[8][2] * (L[8][3] / 2 + .12) - Z * .12, .20)
    # turntable with winch and boiler; the boiler is the counterweight
    b.lathe([(1.45, .50), (1.45, .66), (0, .66)], segs=18, mat="gun", caps=(False, False), smooth=25)
    box(b, (-1.15, .4, .62), (1.15, 3.9, .76), "gun", .01, axis=1)
    for v in (-1, 1):
        box(b, (v * .7 - .09, .2, .51), (v * .7 + .09, 3.75, .63), "gun", axis=1)
    for v in (-1, 1):
        with b.at(facing((v * .66, 1.85, .76), X * v)):
            b.prism([(-.75, 0), (.75, 0), (.22, 1.05), (-.22, 1.05)], .07, mat="oxide", bevel=0)
            studs(b, [((x_, .09, .07), (0, 0, 1)) for x_ in (-.55, -.2, .2, .55)], .04, "steel", 4, .8)
    with b.at(aim(drum - X * .62, drum + X)):
        b.lathe([(.44, 0), (.44, .06), (.30, .07), (.30, 1.17), (.44, 1.18), (.44, 1.24)], segs=10, mats=["gun", "gun", "steel", "gun", "gun"], smooth=40)
    cog(b, aim(drum + X * .76, drum + X * 2), .62, 16, .09)
    q = drum + V((0, .74, -.18))
    cog(b, aim(q + X * .76, q + X * 2), .20, 7, .09, "gun")
    K.rod(b, q + V((.95, 0, 0)), V((.95, 2.95, .95)), .09, "copper", "steel", segs=7)
    for dx in (-.25, -.05):                                             # clutch and brake levers
        rope(b, [(dx - .75, 1.05, .76), (dx - .75, .92, 1.75)], .022, "steel", 5)
    with b.at(T(0, 3.15, .76)):
        b.lathe([(.66, 0), (.66, .12), (.58, .16), (.58, 1.72), (.50, 1.90), (.20, 2.02), (.17, 2.06), (.17, 3.15), (.25, 3.22), (.25, 3.42), (.16, 3.42)], segs=10,
                mats=["gun", "gun", "oxide", "gun", "gun", "gun", "old_iron", "old_iron", "old_iron", "old_iron"], caps=(False, True), smooth=40)
        for z in (.55, 1.25):
            b.lathe([(.57, z - .05), (.62, z), (.57, z + .05)], segs=10, mat="brass", caps=(False, False), smooth=40)
        with b.at(facing((.57, .0, .36), X)):                           # fire door, a gleam below it
            b.prism(K.rect(.42, .30, .05), .05, mat="gun", bevel=0, back=False)
            K.sheet(b, lambda u, v: V((lerp(-.13, .13, u), lerp(-.11, -.075, v), .053)), 2, 2, "heat")
        with b.at(facing((-.34, -.46, 1.45), (-.6, -.8, 0))):
            b.lathe([(.11, 0), (.11, .06), (.09, .07)], segs=10, mats=["brass", "brass"], caps=(False, False), smooth=40)
            K.sheet(b, lambda u, v: V((lerp(-.065, .065, u), lerp(-.065, .065, v), .05)), 2, 2, "ivory2")
    K.pipe(b, [(.25, 2.72, 2.35), (.6, 2.55, 2.3), (.85, 2.65, 1.6), (.9, 2.85, 1.15)], .045, "copper", segs=5, n=3, collars=False)


def crane_rope(b):
    top = SHEAVE.z
    for y in (SHEAVE.y - .36, SHEAVE.y + .16):
        rope(b, [(0, y, HOOK.z), (0, y, top if y < SHEAVE.y else top - .45)], .024, "steel", 4)


def crane_hook(b):
    h = HOOK
    b.cyl(h - X * .07, h + X * .07, .26, segs=12, mat="steel", bevel=0)
    for v in (-1, 1):
        box(b, (v * .11 - .025, h.y - .24, h.z - .62), (v * .11 + .025, h.y + .24, h.z + .30), "oxide", axis=2)
    b.cyl(h - X * .17, h + X * .17, .06, segs=6, mat="steel", bevel=0)
    box(b, (-.17, h.y - .19, h.z - .80), (.17, h.y + .19, h.z - .52), "gun", .012)
    hook(b, h - Z * .78, .26, n=10, segs=5)


SEAT = HOOK - Z * (.78 + .26 * 2.3 + .26 * .58)


# ---------------------------------------------------------------- gangway
GW_L, GW_W, GW_A = 9.4, 1.5, -math.degrees(math.asin(1.42 / 9.4))      # length, width, slope: its tip reaches 1.77 m
GW_HINGE = (0, 0, .35)


def gw():
    return T(*GW_HINGE) @ R("X", GW_A)


def gangway_bridge(b):
    """Timber walk between two light trusses; weather cloth on one side."""
    with b.at(gw()):
        n = 26
        rng = random.Random(3)
        for i in range(n):
            y = -GW_L * (i + .5) / n
            K.board(b, T(0, y, rng.uniform(-.006, .006)) @ R("Z", rng.uniform(-.5, .5)), GW_W, GW_L / n - .022, .05, "wood")
        for i in range(0, n, 3):                                        # treads
            K.board(b, T(0, -GW_L * (i + .5) / n, .045), GW_W - .3, .05, .04, "wood", faces="yYZ")
        m = 6
        ys = [-.12 - (GW_L - .24) * i / m for i in range(m + 1)]
        for s in (-1, 1):
            x = s * (GW_W / 2 + .04)
            box(b, (x - .035, -GW_L, -.20), (x + .035, 0, .05), "gun", .01, axis=1)
            rope(b, [(x, ys[0], 1.10), (x, ys[-1], 1.10)], .030, "steel", 6)
            for i, y in enumerate(ys):
                bar(b, (x, y, .05), (x, y, 1.08), .05, .05, "gun", up=Y, caps=False)
                if i < m:
                    a, c = (.06, 1.06) if i < m / 2 else (1.06, .06)
                    bar(b, (x, y, a), (x, ys[i + 1], c), .012, .045, "gun", up=X, caps=False)
            studs(b, [((x + s * .035, y + e, -.07), (s, 0, 0)) for y in ys for e in (-.07, .07)], .022, "steel", 3, .8)
        for i in range(m):                                              # laced weather cloth, slack between the posts
            y0, y1 = ys[i], ys[i + 1]
            for k in (-1, 1):
                K.sheet(b, lambda u, v: V((GW_W / 2 + .075 + .07 * math.sin(math.pi * u) * math.sin(math.pi * v) + k * .006, lerp(y0 - .05, y1 + .05, u), .20 + .80 * v - .07 * math.sin(math.pi * u) * (v - .2))),
                        4, 3, TAR if i % 3 else SEAM_R, flip=k > 0, smooth=70)
        for y in ys[1:-1:2]:
            box(b, (-GW_W / 2, y - .04, -.16), (GW_W / 2, y + .04, -.03), "gun")
        b.cyl((-GW_W / 2 - .12, 0, -.05), (GW_W / 2 + .12, 0, -.05), .05, segs=7, mat="steel", bevel=0)


def gangway_apron(b):
    with b.at(gw(), T(0, -GW_L, .0), R("X", 14)):
        box(b, (-GW_W / 2, -.85, -.02), (GW_W / 2, 0, .02), "gun", .006, axis=0)
        for y in (-.25, -.5, -.75):
            K.board(b, T(0, y, .03), GW_W - .1, .03, .02, "steel", faces="yYZ")
        for s in (-1, 1):
            with b.at(facing((s * .55, -.85, -.02), X)):
                b.prism([(.0, .03), (.12, .03), (-.10, .03), (-.16, -.10), (-.10, -.10), (-.05, -.02), (.0, -.02)][2:] + [(.12, -.02), (.12, .03)], .05, mat="steel", bevel=0)
        b.cyl((-GW_W / 2, 0, 0), (GW_W / 2, 0, 0), .035, segs=6, mat="steel", bevel=0)


def cart_wheel(b, c, r, w, mat="old_iron"):
    c = V(c)
    with b.at(aim(c - X * w / 2, c + X)):
        b.lathe([(r * .80, 0), (r, 0), (r, w), (r * .80, w)], segs=13, mats=[mat, "steel", mat], caps=(True, True), smooth=31)
        b.lathe([(r * .24, -.04), (r * .24, w + .04)], segs=6, mat="gun", smooth=64)


def gangway_frame(b):
    """Shoe with rollers at the foot, wheeled trestle with screw jacks under the bridge."""
    box(b, (-.95, -.35, .0), (.95, .45, .06), "gun", .01, axis=0)
    for s in (-1, 1):
        with b.at(facing((s * .88, 0, .06), X)):
            b.prism([(-.25, 0), (.25, 0), (.09, .36), (-.09, .36)], .05, mat="gun", bevel=0)
    y = -6.4
    z = (gw() @ V((0, y, -.20))).z
    yy = (gw() @ V((0, y, -.20))).y
    for s in (-1, 1):
        cart_wheel(b, (s * 1.12, yy, .42), .42, .12)
        for e in (-.5, .5):
            bar(b, (s * .78, yy + e, .36), (s * .70, yy + e * .2, z - .42), .09, .09, "gun", up=Y, caps=False)
        bar(b, (s * .78, yy - .62, .42), (s * .78, yy + .62, .42), .10, .12, "gun")
        b.cyl((s * .70, yy, z - .60), (s * .70, yy, z - .36), .10, segs=8, mat="brass", bevel=0)
    b.cyl((-1.22, yy, .42), (1.22, yy, .42), .05, segs=7, mat="steel", bevel=0)
    bar(b, (-.72, yy, z - .46), (.72, yy, z - .46), .12, .12, "gun")
    bar(b, (-.78, yy + .1, .48), (.70, yy + .1, z - .5), .05, .05, "gun", caps=False)
    bar(b, (.78, yy - .1, .48), (-.70, yy - .1, z - .5), .05, .05, "gun", caps=False)


def gangway_jack(b):
    """Screws and head beam that carry the bridge; they rise and sink with it."""
    p = gw() @ V((0, -6.4, -.20))
    for s in (-1, 1):
        b.cyl((s * .70, p.y, p.z - .82), (s * .70, p.y, p.z - .03), .045, segs=7, mat="steel", bevel=0)
    bar(b, (-.9, p.y, p.z - .05), (.9, p.y, p.z - .05), .12, .06, "steel")


# ---------------------------------------------------------------- mooring post
def mooring_post(b):
    """Cast bollard of 2.3 m with cross horn; three turns of a hawser and its tail on the deck."""
    box(b, (-.80, -.80, 0), (.80, .80, .10), "gun", .012, axis=0)
    b.lathe([(.55, .10), (.52, .22), (.36, .40), (.32, .60), (.30, 1.45), (.34, 1.58), (.50, 1.72), (.52, 1.92), (.40, 2.08), (0, 2.17)], segs=13, mats=["old_iron"] * 3 + ["gun"] * 6, caps=(False, False), smooth=35)
    b.lathe([(.30, 1.38), (.36, 1.44), (.31, 1.50)], segs=13, mat="brass", caps=(False, False), smooth=31)
    for i in range(4):
        with b.at(R("Z", 45 + 90 * i), T(.28, .025, .10), R("X", 90)):
            b.prism([(0, 0), (.52, 0), (.46, .10), (.10, .55), (0, .60)], .05, mat="old_iron", bevel=0)
        with b.at(R("Z", 90 * i), T(.62, .62, .10)):
            b.lathe([(.075, 0), (.075, .07), (.03, .12)], segs=5, mat="steel", caps=(False, True), smooth=20)
    with b.at(aim((-.72, 0, 1.18), (1, 0, 1.18))):
        b.lathe([(.10, 0), (.10, .09), (.07, .12), (.07, 1.32), (.10, 1.35), (.10, 1.44)], segs=7, mat="steel", smooth=55)
    n, turns = 10, 3
    line = [V(((.375 + .012 * (i % 2)) * math.cos(a), (.375 + .012 * (i % 2)) * math.sin(a), .66 + .125 * i / n)) for i in range(n * turns + 1) for a in (TAU * i / n,)]
    tail = [V((.46, -.25, .60)), V((.66, -.50, .30)), V((.84, -.78, .10)), V((1.10, -1.00, .055)), V((1.50, -.92, .05)), V((1.62, -.55, .05)), V((1.32, -.34, .05)), V((1.10, -.62, .09)), V((1.36, -.92, .15)), V((1.78, -1.12, .05))]
    rope(b, bezier([line[0]] + tail, 2)[::-1] + line[1:], .058, ROPE, 4)


# ---------------------------------------------------------------- signal lamp
LAMP = (0, 0, 4.70)


def lamp_mast(b):
    box(b, (-.55, -.55, 0), (.55, .55, .08), "gun", .01, axis=0)
    b.lathe([(.34, .08), (.30, .20), (.15, .42), (.13, .70), (.085, 4.30), (.17, 4.38), (.17, 4.46), (.07, 4.50), (.07, 4.62)], segs=9, mats=["gun"] * 4 + ["brass"] * 3 + ["steel"], caps=(False, True), smooth=44)
    for i in range(4):
        x, y = (.42 if i in (0, 3) else -.42), (.42 if i < 2 else -.42)
        b.cyl((x, y, .08), (x, y, .17), .045, segs=6, mat="steel", bevel=0, caps=(False, True))
    for i in range(9):                                                  # climbing pegs
        z, s = .95 + .36 * i, 1 if i % 2 else -1
        rope(b, [(s * .06, 0, z), (s * .30, 0, z), (s * .30, 0, z + .05)], .018, "steel", 3)
    for a in (.5, 2.6, 4.7):                                            # stays with their eyes
        q = V((1.35 * math.cos(a), 1.35 * math.sin(a), .03))
        rope(b, [q + Z * .08, V((.1 * math.cos(a), .1 * math.sin(a), 3.9))], .012, "steel", 3)
        with b.at(T(*q)):
            b.lathe([(.12, -.03), (.11, .02), (.03, .12)], segs=5, mat="gun", caps=(False, True), smooth=30)
    rope(b, [(.02, .16, 1.15), (.02, .13, 4.45)], .012, "steel", 4)      # pull rod of the shutter and its hand lever
    bar(b, (.02, .10, 1.15), (.02, .52, 1.02), .03, .04, "gun")
    b.cyl((.02, .46, 1.04), (.02, .66, .98), .026, segs=6, mat="wood", bevel=0)
    box(b, (-.09, .10, 1.38), (.13, .24, 1.66), "brass", .008, axis=2)   # code plate
    small_lamp(b, (0, -.36, 2.72), .13)
    rope(b, [(0, -.10, 2.82), (0, -.24, 2.92), (0, -.36, 2.80)], .014, "gun", 4)


def lamp_head(b):
    """Signal lamp with slats in front of its lens; turns about the mast."""
    x, y, z = LAMP
    c = V((0, -.02, z + .52))
    for s in (-1, 1):                                                   # yoke
        bar(b, (s * .50, 0, z + .02), (s * .50, 0, z + .60), .03, .10, "gun", up=Y)
        b.cyl((s * .40, c.y, c.z), (s * .58, c.y, c.z), .05, segs=7, mat="brass", bevel=0)
    bar(b, (-.515, 0, z), (.515, 0, z), .10, .05, "gun")
    b.cyl((0, 0, z - .08), (0, 0, z), .12, segs=8, mat="gun", bevel=0)
    with b.at(aim(c + Y * .42, c - Y, up=Z)):
        b.lathe([(.16, -.06), (.22, 0), (.36, .12), (.40, .22), (.40, .78), (.45, .80), (.45, .90), (.38, .90), (.36, .78)], segs=12,
                mats=["gun", "gun", "gun", "gun", "brass", "brass", "brass", "dark"], caps=(True, False), smooth=34)
        b.lathe([(.36, .79), (.20, .84), (0, .855)], segs=14, mats=["pane", "glass"], caps=(False, False), smooth=60)
        for i in range(5):
            yy = -.28 + .14 * i
            w = math.sqrt(.40 ** 2 - yy ** 2)
            with b.at(T(0, yy, .93) @ R("X", 62)):
                K.board(b, T(), 2 * w, .13, .012, "gun")
    for s in (-1, 1):
        bar(b, c + V((s * .41, -.51, -.20)), c + V((s * .41, -.51, .20)), .03, .03, "gun", up=Y)
    with b.at(T(0, c.y + .02, c.z + .36)):                              # chimney of the lamp house
        b.lathe([(.13, 0), (.13, .16), (.22, .18), (.17, .28), (.06, .33), (0, .34)], segs=8, mats=["gun", "brass", "brass", "brass", "brass"], caps=(False, False), smooth=49)


# ---------------------------------------------------------------- cargo net
NET_H = 3.06                                                            # from the eye down to the lowest rope


def cargo_net(b):
    """Three crates slung in a rope net. Hangs: origin at the eye of the ring."""
    torus(b, T(0, 0, -.10) @ R("X", 90), .13, .028, 9, 4, "steel")
    with b.at(T(0, 0, -.42)):
        b.lathe([(.10, 0), (.075, .06), (.065, .18), (.03, .24)], segs=7, mat="leather", caps=(False, False), smooth=55)
    hx, hy = .98, .76
    prof = [(.05, -.40), (.50, -.92), (.99, -1.50), (1.06, -2.00), (1.07, -2.50), (.98, -2.99), (.45, -NET_H)]
    n = 12
    rng = random.Random(5)

    def node(i, j):
        a = TAU * (i + (.5 if j % 2 else 0)) / n
        k, z = prof[j]
        c, s = math.cos(a), math.sin(a)
        e = 2 + 2.4 * min(1, j / 2)
        r = (abs(c / hx) ** e + abs(s / hy) ** e) ** (-1 / e)
        w = .03 if 2 < j < 5 else 0
        return V((r * c * k, r * s * k, z + rng.uniform(-w, w)))
    N = [[node(i, j) for i in range(n)] for j in range(len(prof))]
    for j in range(len(prof) - 1):
        for i in range(n):
            for k in (0, 1):
                q = N[j + 1][(i - 1 + k) % n] if j % 2 == 0 else N[j + 1][(i + k) % n]
                rope(b, [N[j][i], q], .022 if j else .026, ROPE, 3)
    rope(b, N[2] + N[2][:1], .030, ROPE, 4)
    z = -NET_H + .07
    for k in (-.45, 0, .45):
        K.board(b, T(0, k, z + .03), 1.84, .16, .05, "wood")
    K.crate(b, T(-.455, 0, z + .06) @ R("Z", .8), (.88, 1.34, .74), 1)
    K.crate(b, T(.455, .01, z + .06) @ R("Z", -1.0), (.86, 1.30, .70), 1)
    K.crate(b, T(.04, -.02, z + .81) @ R("Z", 5), (1.22, .92, .58), 1)


# ---------------------------------------------------------------- chain coil
def chain_coil(b):
    """Mooring chain of .46 m links, laid down in two and a half turns."""
    def link(p, d, roll):
        m = aim(p, p + d, up=Z) @ R("Z", roll)
        a, c, r = .105, .125, .042
        with b.at(m):
            pts = [V(q) for q in ((a, 0, -c), (a, 0, c), (0, 0, c + .085), (-a, 0, c), (-a, 0, -c), (0, 0, -c - .085))]
            rings = []
            for i, q in enumerate(pts):
                t = (pts[(i + 1) % 6] - pts[i - 1]).normalized()
                o = Y.cross(t)
                rings.append([q + (o * math.cos(TAU * (k + .5) / 4) + Y * math.sin(TAU * (k + .5) / 4)) * r * 1.25 for k in range(4)])
            vs = [v for ring in rings for v in ring]
            fs = [[i * 4 + k, i * 4 + (k + 1) % 4, (i + 1) % 6 * 4 + (k + 1) % 4, (i + 1) % 6 * 4 + k] for i in range(6) for k in range(4)]
            vol = sum(vs[f[0]].dot(vs[f[1]].cross(vs[f[2]])) + vs[f[0]].dot(vs[f[2]].cross(vs[f[3]])) for f in fs)
            b.add(vs, fs if vol > 0 else [f[::-1] for f in fs], "gun", smooth=100)
    way = [V((1.72, -.62, .18)), V((1.42, -.80, .18)), V((1.06, -.78, .15))]
    for r, z, a0, a1 in ((.72, .15, -50, 292), (.62, .32, 300, 628), (.55, .48, 640, 745)):
        m = max(3, round(r * math.radians(a1 - a0) / .17))
        way += [V((r * math.cos(t), r * math.sin(t), z)) for t in (math.radians(lerp(a0, a1, i / m)) for i in range(m + 1))]
    acc, want, last = 0.0, 0.0, way[0]
    k = 0
    for p, q in zip(way, way[1:]):
        L = (q - p).length
        while want <= acc + L:
            c = p.lerp(q, (want - acc) / L)
            link(c, (q - p).normalized(), 90 + (38 if k % 2 else -42))
            k += 1
            want += .378
        acc += L


# ---------------------------------------------------------------- ammunition rack
def shell(b, m):
    """Gun shell of .26 m calibre: drawn brass case, steel body with a red ring. Lies along local +Z."""
    with b.at(m):
        b.lathe([(.145, 0), (.131, .045), (.131, .63), (.119, .67), (.119, .77), (.112, .92), (0, 1.10)], segs=8,
                mats=["brass", "brass", "brass", "crimson", "gun", "steel"], caps=(True, False), smooth=49)


def ammo_rack(b):
    """Two tiers of shells in timber saddles between iron ends; the case heads face the front (-Y)."""
    w = 1.05
    for s in (-1, 1):
        for y in (-.36, .36):
            bar(b, (s * w, y, 0), (s * w, y, 1.32), .08, .08, "gun", up=Y)
            box(b, (s * w - .11, y - .11, 0), (s * w + .11, y + .11, .03), "gun", axis=0)
        for z in (.14, .70, 1.28):
            bar(b, (s * w, -.36, z), (s * w, .36, z), .05, .07, "gun", caps=False)
        bar(b, (s * (w + .02), -.34, .16), (s * (w + .02), .34, .68), .02, .05, "gun", up=X, caps=False)
    for z in (.20, .76):
        for y in (-.30, .30):
            K.board(b, T(0, y, z), 2 * w, .11, .10, "wood")
            K.beam(b, (-w, y, z - .075), (w, y, z - .075), .07, .05, "gun", faces="yYz")
    for y in (-.36, .36):
        bar(b, (-w, y, 1.28), (w, y, 1.28), .04, .05, "gun", caps=False)
    rng = random.Random(8)
    for z, xs in ((.20, (-.78, -.47, -.16, .15, .46, .77)), (.76, (-.78, -.47, -.16, .46, .77))):
        for x in xs:
            shell(b, T(x, -.52 + rng.uniform(-.03, .03), z + .18) @ R("X", -90))
    for z in (.20,):                                                    # chocks between the shells
        for x in (-.625, -.315, -.005, .305, .615):
            K.board(b, T(x, -.30, z + .075), .07, .10, .06, "wood", faces="xXyYZ")
    with b.at(facing((0, -.395, 1.28), (0, -1, 0))):
        b.prism(K.rect(.62, .15, .03), .015, mat="crimson", bevel=0, back=False)


# ---------------------------------------------------------------- Aether bottles
def aether_rack(b):
    """Six pressure bottles on a sledge; a narrow gauge glass shows the Aether."""
    for s in (-1, 1):
        K.board(b, T(0, s * .36, .07), 1.72, .14, .14, "wood")
    for i in range(6):
        K.board(b, T(-.70 + .28 * i, 0, .165), .26, .92, .05, "wood")
    mats = (["copper", "copper", "copper"], ["copper", "old_iron", "copper"])
    for j, y in enumerate((-.22, .22)):
        for i, x in enumerate((-.50, 0, .50)):
            m = mats[j][i]
            with b.at(T(x, y, .19)):
                b.lathe([(.185, 0), (.195, .05), (.195, 1.02), (.15, 1.17), (.07, 1.25), (.055, 1.36)], segs=9, mats=["gun", m, m, "brass", "brass"], caps=(False, True), smooth=45)
                b.cyl((0, 0, 1.36), (0, 0, 1.43), .085, segs=6, mat="brass", bevel=0)
                if j == 0:
                    b.lathe([(.190, .29), (.209, .33), (.190, .37)], segs=10, mat="brass", caps=(False, False), smooth=40)
                    with b.at(facing((0, -.19, .68), (0, -1, 0))):
                        K.border(b, K.rect(.085, .40, .02), .018, .022, "brass", seat=True)
                        K.sheet(b, lambda u, v: V((lerp(-.022, .022, u), lerp(-.17, .17, v), .012)), 2, 2, "crystal")
        rope(b, bezier([(-.50, y, 1.55), (-.25, y, 1.66), (0, y, 1.55), (.25, y, 1.66), (.50, y, 1.55)], 2), .020, "copper", 4)
    for s in (-1, 1):
        for y in (-.47, .47):
            bar(b, (s * .78, y, .10), (s * .78, y, 1.25), .06, .06, "gun", up=Y)
        for z in (.55, 1.0):
            bar(b, (s * .78, -.47, z), (s * .78, .47, z), .02, .06, "gun", caps=False)
    for y in (-.47, .47):
        for z in (.44, 1.08):
            bar(b, (-.80, y, z), (.80, y, z), .02, .06, "gun")


# ---------------------------------------------------------------- crate stack under a tarpaulin
def crate_stack(b):
    """Pallet with crates under a lashed tarpaulin. Loose crates and barrels come from models/ship."""
    for y in (-.75, 0, .75):
        K.board(b, T(0, y, .06), 2.5, .14, .12, "wood")
    for i in range(6):
        K.board(b, T(-1.05 + .42 * i, 0, .145), .34, 1.84, .05, "wood")
    z = .17
    for x, y, s, h in ((-.58, -.02, (1.10, 1.56, .86), 0), (.58, .02, (1.08, 1.50, .82), 0)):
        K.crate(b, T(x, y, z) @ R("Z", 1.2 * (1 if x < 0 else -1)), s, 1)
    hx, hy, top, n = 1.20, .86, 1.86, 28
    rng = random.Random(12)
    wob = [rng.uniform(-1, 1) for _ in range(n)]
    hem = [rng.uniform(-.06, .06) for _ in range(n)]

    def P(i, row):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        e = 7.0 if row < 4 else 4.5
        r = (abs(c / hx) ** e + abs(s / hy) ** e) ** (-1 / e)
        corner = max(0, abs(math.sin(2 * math.atan2(s * hx, c * hy))) - .55) / .45      # spare cloth gathers at the corners
        k = [0, .55, .94, 1.0, 1.035, 1.10][row]
        zz = [top + .03, top + .05 * math.cos(2.5 * c * 2) - .01, top - .035, top - .16, 1.28, .74][row]
        pull = [0, 0, 0, .01, .05, .10][row]
        o = pull * (wob[i % n] * .55 + (.9 if i % 2 else -.9) * corner)
        zz += hem[i % n] * (row == 5) + (.10 * corner if row == 5 else 0)
        if row == 5 and -1.0 < a - TAU * .78 < .50:                     # thrown back at the front corner
            zz += .34 * (1 - abs(a - TAU * .78 + .25) / .75) if abs(a - TAU * .78 + .25) < .75 else 0
        return V(((r * k + o) * c, (r * k + o) * s, zz))
    for side in (1, -1):
        rows = range(6) if side > 0 else range(4, 6)
        grid = [[P(i, r) * 1.0 + (V() if side > 0 else V((-.012 * math.cos(TAU * i / n), -.012 * math.sin(TAU * i / n), 0))) for r in rows] for i in range(n + 1)]
        K.sheet(b, lambda u, v: grid[round(u * n)][round(v * (len(rows) - 1))], n + 1, len(rows), TAR, flip=side > 0, smooth=70, swap=True)
    for i in (4, 10, 18, 24):                                           # lashings down to the pallet
        q = [P(i, r) * 1.0 + V((math.cos(TAU * i / n), math.sin(TAU * i / n), .5)).normalized() * .025 for r in (1, 2, 3, 4, 5)]
        rope(b, [V((0, 0, top + .06))] + q + [V((q[-1].x * .97, q[-1].y * .97, .12))], .018, ROPE, 4)
    torus(b, T(0, 0, top + .07), .07, .018, 6, 3, "gun")
    pts = [P(i, 4) + V((math.cos(TAU * i / n), math.sin(TAU * i / n), 0)) * .03 + Z * .12 for i in range(n)]
    rope(b, pts + pts[:1], .020, ROPE, 3)


ASSETS = {
    "enemy_airship": Asset(nodes=ship_nodes(0), budget=18000, size=(None, 60, None), tol=.02, ao=1.3),
    "enemy_airship_far": Asset(nodes=ship_nodes(1), budget=2000, size=(None, 60, None), tol=.02, ao=2.0),
    "dock_crane": Asset(nodes={"base": Node(flat(crane_base), near=("jib",)), "jib": Node(flat(crane_jib), pivot=(0, 0, .48), near=("base",)),
                               "rope": Node(flat(crane_rope), pivot=(0, HOOK.y, SHEAVE.z), parent="jib"), "hook": Node(flat(crane_hook), pivot=tuple(HOOK), parent="jib"),
                               "hook_seat": Node(None, pivot=tuple(SEAT), parent="hook")}, budget=3050, ao=.6),
    "dock_gangway": Asset(nodes={"frame": Node(flat(gangway_frame), near=("bridge",)), "bridge": Node(flat(gangway_bridge), pivot=GW_HINGE, near=("frame",)),
                                 "jack": Node(flat(gangway_jack), pivot=tuple(gw() @ V((0, -6.4, -.20))), near=("frame", "bridge")),
                                 "apron": Node(flat(gangway_apron), pivot=tuple(gw() @ V((0, -GW_L, 0))), parent="bridge")}, budget=1600, ao=.4),
    "dock_mooring_post": Asset(build=flat(mooring_post), budget=950, ao=.4),
    "dock_signal_lamp": Asset(nodes={"mast": Node(flat(lamp_mast)), "lamp": Node(flat(lamp_head), pivot=LAMP), "light": Node(None, pivot=(0, -.60, LAMP[2] + .52), parent="lamp")}, budget=1100, ao=.35),
    "dock_cargo_net": Asset(build=flat(cargo_net), budget=1750, ao=.35),
    "dock_chain_coil": Asset(build=flat(chain_coil), budget=1400, ao=.25),
    "dock_ammo_rack": Asset(build=flat(ammo_rack), budget=1350, ao=.35),
    "dock_aether_rack": Asset(build=flat(aether_rack), budget=1300, ao=.35),
    "dock_crate_stack": Asset(build=flat(crate_stack), budget=1200, ao=.45),
}
