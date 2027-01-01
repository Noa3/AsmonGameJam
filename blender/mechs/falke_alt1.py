"""Falke, armour set ALT1 "Storm rigger": weather armour of an airship rigger around 1700.

The one idea: no wings. A brimmed storm hat, a steel shoulder cape and a long open coat of hinged plates make the outline.
Built like a ship: clinker strakes with copper nails, porthole, rope, leather, brass. Design: docs/concepts/alt_falke.jpg, B.

Skeleton, connector loops, trophy seats, cape, spear and winch are those of the standard set; seats, hand and small fittings
come from falke.py. Bones: the lower row of the shoulder cape hangs on the upper arm and lifts with it, coat panels hang on
the thigh, the porthole with the crystal on the hatch. Build: blender/run.sh blender/mechs/build_class.py -- falke:alt1 [slot]
"""
import math

import numpy as np
from mathutils import Matrix, Vector as V

import falke as F
from aegis import hull as HL
from aegis.geo import R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn, wrap
from aegis.mech import ball_joint, feather, nozzle
from aegis.rig import FALKE as SP, connector
from falke import (BR, DK, G, GUN, IV, bolt, frame_at, gauntlet, hinge, hit, host, joint, keep, latch, liner, near_seat, plate, seam,
                   seat, strap, strut, stud, tent, ridge, thruster)

IV2, LE, ROPE, RED, CU, ST, TAR = "ivory2", "leather", "canvas", "cloth_red", "copper", "steel", "rubber"


# ------------------------------------------------------------------ small helpers of this set
def sheet(b, P, us=5, vs=4, mat=LE, t=.009, back=True, flip=False, armour=False, smooth=60, bevel=0.0):
    """Leather, cloth or tar cloth without a metal border. armour: tears together with the plate it lies on."""
    b.plate(P, us=us, vs=vs, t=t, mat=mat, back_mat=mat, trim=0, bevel=bevel, back=back, flip=flip, inlay=False, smooth=smooth)
    b.pieces[-1]["armour"] = armour
    return b.pieces[-1]


def bleach(piece, fn):
    """Salt and wear: fn(point in the space of the piece) 0..1 goes into COLOR.g, which pales leather and chips paint."""
    g = [min(max(fn(V(p)), 0.0), 1.0) for p in piece["v"]]
    piece["edge_loop"] = np.array([max(g[i], float(e)) for f, e in zip(piece["f"], piece["edge"]) for i in f], "f")


def rope(b, path, r, mat=ROPE, lay=17.0):
    """Three-strand rope along a dense path: a twisted cross-section with three lobes."""
    P = [V(p) for p in path]
    rings, nrm, turn = [], None, 0.0
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = t.orthogonal().normalized() if nrm is None else (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        if i:
            turn += (p - P[i - 1]).length / (r * lay) * 2 * math.pi
        rings.append([p + (nrm * math.cos(turn + math.pi * k / 3) + bi * math.sin(turn + math.pi * k / 3)) * r * (1.08 if k % 2 == 0 else .74)
                      for k in range(6)])
    b.loft(rings, mat=mat, smooth=65)


def loop(b, pts, r, mat=BR, segs=5):
    """Closed bent wire: rings, shackles, carabiners."""
    P = [V(p) for p in pts]
    b.tube(P + [P[0], P[1]], r, segs=segs, mat=mat, caps=(False, False))
    b.pieces[-1]["smooth"] = 70


def eye(b, m, rad, r, mat=BR, n=10):
    """Ring in the local XY plane."""
    with b.at(m):
        loop(b, [(rad * math.cos(2 * math.pi * k / n), rad * math.sin(2 * math.pi * k / n), 0) for k in range(n)], r, mat)


def carabiner(b, m, h=.115, mat=ST):
    """Pear-shaped hook with a screwed gate; hangs along local -Y from the origin, lies in the XY plane."""
    w = h * .27
    with b.at(m):
        loop(b, [(0, .004, 0), (w * .75, -h * .06, 0), (w, -h * .28, 0), (w * .78, -h * .78, 0), (w * .3, -h * .98, 0), (-w * .3, -h * .98, 0),
                 (-w * .78, -h * .78, 0), (-w, -h * .28, 0), (-w * .75, -h * .06, 0)], h * .062, mat)
        with b.at(aim((w * .90, -h * .62, 0), (w * .99, -h * .30, 0))):
            b.lathe([(h * .06, 0), (h * .105, h * .03), (h * .105, h * .27), (h * .06, h * .30)], segs=6, mat=BR, caps=(False, False), smooth=40)


def scallop(b, surf, a, s0, s1, drop, off, flare=.030, lap=.014, bulge=.012, t=.016, back=True, **kw):
    """Rounded shingle of beaten steel; u = 1 lies on the neighbour."""
    bot = [(0, s1 - drop), (.16, s1 - drop * .42), (.5, s1), (.84, s1 - drop * .42), (1, s1 - drop)]
    kw = {**dict(us=[0, .16, .5, .84, 1], vs=[0, .55, 1], trim=.018, sides="LRB", smooth=42, bevel=.0032), **kw}
    return plate(b, wrap(surf, a, s0, bot, lambda u, v: off + flare * v + lap * u + bulge * math.sin(math.pi * u) + .003 * math.sin(9 * u + a[0]) * math.sin(7 * v)),
                 t=t, back=back, **kw)


def around(table):
    """Periodic smooth function of an angle from rows (degrees 0..360, values...)."""
    rows = [(r[0] - 360, *r[1:]) for r in table if r[0] >= 180] + list(table) + [(r[0] + 360, *r[1:]) for r in table if r[0] <= 180]
    f = smooth_fn(sorted(rows))
    return lambda a: f(a % 360)


def burns(b, P, lines, flip=False):
    """Line burns: thin dark grooves where a running rope has cut through the paint."""
    for uv in lines:
        seam(b, P, uv, w=.0065, flip=flip, off=.0012, mat=TAR)


# ------------------------------------------------------------------ helm
HAT_Y = .012


def hat_surf():
    """Crown of the storm hat, beaten by hand: a little flatter on its right side."""
    return body_surf([(6.325, 6.325, .236, .262, .262, 0, HAT_Y), (6.41, 6.41, .238, .264, .264, 0, HAT_Y), (6.50, 6.50, .226, .250, .253, .002, HAT_Y),
                      (6.59, 6.59, .196, .216, .224, .006, HAT_Y + .006), (6.655, 6.655, .145, .160, .170, .009, HAT_Y + .014),
                      (6.692, 6.692, .076, .086, .094, .010, HAT_Y + .022), (6.706, 6.706, .004, .004, .004, .010, HAT_Y + .026)], n=2.05)


# angle, width of the brim, height of its rim above the root: low over the eyes, long behind, turned up on the right above the spyglass
BRIM = around([(0, .208, -.098), (36, .222, -.142), (66, .222, -.136), (100, .228, -.172), (140, .272, -.205), (180, .305, -.215), (222, .285, -.170),
               (256, .236, -.040), (284, .222, .018), (318, .224, -.046)])


def brim(u, v):
    a = -180 + 360 * u
    w, dz = BRIM(a)
    t = math.radians(a)
    groove = -.011 * math.exp(-((v - .80) / .09) ** 2) + .010 * max(0.0, (v - .84) / .16)      # rain groove inside the rolled lip
    x, y = (.233 + w * v) * math.sin(t), HAT_Y - (.259 + w * v) * math.cos(t)
    z = 6.340 + dz * (.45 * v + .55 * v ** 1.8) + groove + .0035 * math.sin(5 * t + 1) * math.sin(6 * v)
    return V((x, y, z))


def ribbon(b, root, pts, w, torn):
    """One tail of the torn hat ribbon: pts along the wind, w half width, torn: length over the width."""
    line = bezier([root] + pts, 8)
    L = len(line) - 1

    def P(u, v):
        x = v * L * pl(torn)(u)
        i = min(int(x), L - 1)
        p, d = line[i].lerp(line[i + 1], x - i), (line[i + 1] - line[i]).normalized()
        roll = .50 * math.sin(4.2 * v + root.x * 9) * min(1, v * 3)
        side = (V((0, 0, 1)) - d * d.z).normalized() * math.cos(roll) + d.cross(V((0, 0, 1))).normalized() * math.sin(roll)
        return p + side * (2 * u - 1) * w * lerp(.38, 1, smooth_fn([(0, 0), (.35, 1), (1, 1)])(v)) + V((.010 * math.sin(11 * v + 2 * u), 0, 0))
    sheet(b, P, us=[0, .3, .5, .72, 1], vs=17, mat=RED, t=.005, smooth=80)


def helm(b):
    H, D = F.head_surf(), hat_surf()
    hit(b, D, -48, 6.52, .125, .072, 20, 0, dep=.09)
    hit(b, H, 138, 6.10, .130, .085, 65, 2, dep=.08)
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .028, 0)):
            b.lathe([(.153, 5.685), (.116, 5.725), (.108, 5.98)], segs=20, mat=DK, caps=(False, False))
            for i in range(5):
                z = 5.728 + i * .038
                b.lathe([(.112, z), (.131, z + .008), (.131, z + .019), (.112, z + .027)], segs=13, mat="rubber", caps=(False, False))
        for s in (-1, 1):
            b.piston((s * .100, .130, 5.69), (s * .105, .125, 5.96), r=.018, segs=8)
            b.hose([(s * .128, -.02, 5.69), (s * .146, -.05, 5.78), (s * .112, -.09, 5.90)], .016, segs=6, mat=BR, n=4)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.032) for a in range(0, 360, 20)] for s in (5.84, 5.92, 6.02, 6.14, 6.26, 6.36, 6.42)], mat=DK)
        HL.rib(b, H, 6.06, 88, 272, -.030, w=.050, h=.012, n=7, mat=ST)
        for z_ in (6.44, 6.56):
            HL.rib(b, D, z_, -100, 30, -.036, w=.040, h=.012, n=6, mat=ST)
        HL.pipe(b, D, [(-66, 6.40), (-60, 6.50), (-40, 6.60)], .010, -.030, mat=BR)
        HL.cable(b, H, [(118, 5.98), (134, 6.10), (128, 6.26)], .012, -.024, mat=LE)
        liner(b, D, (-120, 40), 6.60, 6.38, -.040, us=7)
        # ---- crown: two beaten halves under a comb
        for s in (-1, 1):
            plate(b, wrap(D, (s * 2, s * 178), 6.700, 6.392, lambda u, v: .004 + .0045 * math.sin(13 * u + 2 * s) * math.sin(8 * v + s)),
                  us=[0, .14, .32, .5, .68, .86, 1], vs=[0, .14, .32, .55, .8, 1], t=.014, trim=.014, sides="LRB", flip=s < 0, smooth=50, back=False,
                  rivets=[(.10, .60), (.90, .60), (.05, .36), (.95, .36)], rivet_mat=ST)
        line = bezier([D(0, 6.45, .004), D(0, 6.53, .006), D(0, 6.63, .010), V((.009, .004, 6.716)), D(180, 6.64, .012), D(180, 6.53, .008), D(180, 6.43, .004)], 4)
        rings = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            o, q = t.cross(V((-1, 0, 0))).normalized(), i / (len(line) - 1)
            h = .008 + .034 * math.sin(math.pi * min(1.0, q * 1.02)) ** .9 if 0 < q < 1 else .004
            rings.append([p + V((-.017, 0, 0)), p + o * h * .45 + V((-.008, 0, 0)), p + o * h, p + o * h * .45 + V((.008, 0, 0)), p + V((.017, 0, 0)), p - o * .012])
        b.loft(rings, mat=G, smooth=35)
        # ---- brim with rolled lip and rain groove
        place = plate(b, brim, us=33, vs=[0, .34, .66, .84, 1], t=.011, trim=.019, sides="B", walls="TB", smooth=50, bevel=.003)
        for k in range(14):
            u = (k + .5) / 14
            stud(b, place(u, .17), .0085, ST)
        # sweat band of leather with a buckle, ribbon above it, its two torn tails blow back
        HB = wrap(D, (-180, 180), 6.402, 6.338, .004)
        strap(b, HB, [(x, .5) for x in linspace(0, 1, 23)], .050, buckle=8, t=.010)
        RB = wrap(D, (-180, 180), 6.440, 6.398, .012)
        sheet(b, RB, us=25, vs=2, mat=RED, t=.006, back=False)
        knot = D(152, 6.415, .018)
        for m, k in ((T(*knot) @ R("Z", 25) @ R("X", 20), 1.0), (T(*(knot + V((.022, .016, .010)))) @ R("Z", 60) @ R("Y", 35), .72)):
            with b.at(m):
                b.lathe([(0, -.034 * k), (.024 * k, -.028 * k), (.037 * k, -.006 * k), (.030 * k, .004 * k), (.036 * k, .016 * k), (.022 * k, .034 * k), (0, .038 * k)], segs=9, mat=RED, caps=(False, False), smooth=80)
        ribbon(b, knot, [V((.165, .410, 6.465)), V((.130, .580, 6.400)), V((.185, .780, 6.480)), V((.150, 1.000, 6.425))], .050, [(0, .94), (.3, 1), (.5, .82), (.72, .97), (1, .86)])
        ribbon(b, knot + V((.01, 0, -.01)), [V((.215, .390, 6.390)), V((.262, .530, 6.300)), V((.240, .720, 6.335))], .042, [(0, .80), (.3, .96), (.5, .90), (.72, 1), (1, .78)])
        # one weathered falcon feather in the ribbon, a broken one beside it
        feather(b, [(.226, .030, 6.37), (.272, .085, 6.57), (.290, .195, 6.79), (.272, .345, 6.985)], .062, .009, notches=7, n=5, side=(.8, -.5, .3), bite=.30)
        F.plume(b, [(.222, .060, 6.37), (.290, .140, 6.53), (.335, .260, 6.66)], .038, .011, (.2, .8, -.5), n=4)
        # ---- narrow face in the shade: brow plate, slit, two burning lenses, plain guard
        with b.hidden():
            plate(b, wrap(H, (-82, 82), 6.26, 6.06, -.016), us=9, vs=3, t=.008, mat="rubber", bevel=0, back=False)
        plate(b, wrap(H, (-86, 86), 6.350, [(0, 6.215), (.22, 6.192), (.5, 6.196), (.78, 6.192), (1, 6.215)], lambda u, v: .012 + .006 * v), us=[0, .12, .25, .38, .5, .62, .75, .88, 1],
              vs=[0, .5, 1], t=.020, trim=.012, sides="B", back=False, smooth=45)
        for s in (-1, 1):
            plate(b, wrap(H, (s * 9, s * 52), [(0, 6.170), (1, 6.186)], [(0, 6.114), (.2, 6.110), (1, 6.130)], .000), us=6, vs=2, t=.010, mat="glow", bevel=0, back=False, flip=s < 0)
            strut(b, H(s * 30, 6.196, .010), H(s * 30, 6.100, .010), .006, .010, mat=GUN, bevel=0)
        guard = wrap(H, (-82, 82), [(0, 6.130), (.25, 6.112), (.5, 6.098), (.75, 6.112), (1, 6.130)],
                     [(0, 5.965), (.20, 5.905), (.38, 5.825), (.5, 5.782), (.62, 5.825), (.80, 5.905), (1, 5.965)], lambda u, v: .012 + .034 * tent(u, .5, .30) * (1 - .30 * v))
        plate(b, guard, us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .33, .68, 1], t=.022, trim=.013, sides="TB", smooth=34, rivets=[(.06, .5), (.94, .5), (.16, .2), (.84, .2)], rivet_r=.008)
        for a, n in ((-34, 4), (26, 3)):       # breathing slits, one fewer on the left
            for i in range(n):
                q = a + i * 7 * (1 if a < 0 else 1)
                p, e = H(q, 6.050, .034 - .0003 * abs(q)), H(q, 5.965, .030 - .0003 * abs(q))
                with b.at(aim(p, e, up=p - V((0, 0, p.z)))):
                    b.box((.010, .012, (e - p).length), mat="rubber", bevel=0, center=False)
        # neck flap of lapped lames
        for i, (z0, z1) in enumerate(((6.335, 6.160), (6.190, 6.015), (6.045, 5.870))):
            plate(b, wrap(H, (80 + 3 * i, 280 - 3 * i), z0, [(0, z1 + .015), (.5, z1 - .012), (1, z1 + .015)], lambda u, v: .004 + .026 * v), us=[0, .13, .27, .5, .73, .87, 1],
                  vs=[0, .5, 1], t=.016, trim=.012, sides="B", back=i == 2, smooth=45, rivets=[(.06, .5), (.94, .5)], rivet_r=.008, rivet_mat=CU)
        # chin strap under the guard
        CS = wrap(H, (-180, 180), 6.50, 5.70, .030)
        chin = [(-80, 6.30), (-74, 6.14), (-66, 6.00), (-50, 5.895), (-26, 5.825), (0, 5.800), (26, 5.825), (50, 5.895), (66, 6.00), (74, 6.14), (80, 6.30)]
        strap(b, wrap(H, (-180, 180), 6.50, 5.70, lambda u, v: .020 + .028 * tent(u, .5, .16)), [((a + 180) / 360, (6.50 - z) / .80) for a, z in chin], .026, buckle=2, t=.007)
        # folded brass spyglass at the right temple, below the turned-up brim
        joint(b, T(-.222, .070, 6.222) @ R("Y", -90), .044, .050, bolts=4, segs=12, mat=GUN)
        p, q = V((-.262, .125, 6.205)), V((-.300, -.255, 6.228))
        strut(b, (-.236, .070, 6.222), p.lerp(q, .18), .030, .022, mat=BR, bevel=0)
        with b.at(aim(p, q)):
            b.lathe([(.012, -.012), (.026, -.010), (.026, .012), (.020, .018), (.022, .022), (.022, .120), (.027, .123), (.027, .140), (.0265, .143), (.0265, .245), (.033, .250), (.033, .268),
                     (.032, .272), (.032, .345), (.039, .350), (.039, .380), (.030, .380), (.028, .368)], segs=12, caps=(True, False), smooth=45,
                    mats=[GUN, GUN, GUN, BR, BR, BR, GUN, GUN, LE, LE, BR, BR, LE, BR, BR, BR, GUN])
            b.lathe([(.029, .366), (.016, .372), (0, .374)], segs=10, mat="crystal", caps=(False, False))
        # left temple: plain rivet disc of the chin strap
        joint(b, T(.226, .030, 6.240) @ R("Y", 90), .034, .034, bolts=0, segs=10, mat=GUN)


# ------------------------------------------------------------------ torso
def chest_hull(b, C):
    """Dark inner shell, frames and lines below the strakes, yoke of the shoulders (as in the standard set)."""
    with b.hidden():
        b.loft([[C(a, s, -.050) if not (-32 < ((a + 180) % 360 - 180) < 32 and s > 4.9) else C(a, s, -.15)
                 for a in range(0, 360, 15)] for s in (4.76, 4.88, 5.02, 5.16, 5.30, 5.44, 5.55, 5.62)], mat=DK)
        plate(b, wrap(C, (-28, 28), 5.54, 4.98, -.135), us=5, vs=[0, .33, .36, .66, .69, 1], t=.02, mat=LE, bevel=.004, back=False)
    for s in (-1, 1):
        for z_, a_ in ((4.96, 90), (5.11, 92), (5.27, 92), (5.42, 90)):
            HL.rib(b, C, z_, *sorted((s * 36, s * a_)), -.046, w=.054, h=.020, n=4, mat=ST)
        for z_ in (5.16, 5.36):
            HL.rib(b, C, z_, *sorted((s * 128, s * 176)), -.046, w=.054, h=.020, n=4, mat=ST)
        HL.pipe(b, C, [(s * 41, 4.92), (s * 46, 5.16), (s * 41, 5.47)], .015, -.032, mat=BR)
        HL.cable(b, C, [(s * 63, 4.96), (s * 71, 5.20), (s * 62, 5.47)], .014, -.032, n=2, mat=LE)
        HL.cable(b, C, [(s * 146, 5.06), (s * 154, 5.26), (s * 148, 5.48)], .013, -.034, n=2, mat=LE)
        with b.expose(.1):
            b.piston(C(s * 54, 5.13, -.012), C(s * 51, 5.43, -.014), r=.021, segs=7)
        b.cyl((s * .18, .02, 5.40), (s * .45, .02, 5.40), .100, segs=14, mat=DK, bevel=0)
        b.cyl((s * .345, .02, 5.40), (s * .385, .02, 5.40), .128, segs=16, mat=GUN, bevel=0)
        b.piston((s * .17, -.16, 5.50), (s * .41, -.11, 5.44), r=.024, segs=7)
        b.piston((s * .17, .19, 5.50), (s * .41, .13, 5.44), r=.024, segs=6)
        b.cyl((s * .41, .02, 5.48), (s * .41, .02, 5.565), .062, segs=12, mat=GUN, bevel=0)
    with b.at(T(0, .028, 0)):
        b.lathe([(.250, 5.585), (.222, 5.625), (.206, 5.655)], segs=24, mat=GUN, caps=(False, False))


SEAMS = [5.600, 5.428, 5.280, 5.138, 5.002, 4.868]       # upper edges of the strakes at the stem
SHEER = [-.105, .020, .040, .052, .060, .066]            # how far each seam rises towards the side


def strake_z(i, lap=0.0):
    return [(u, SEAMS[i] - lap + (SHEER[i] * u ** 1.6 if i else pl([(0, 0), (.4, .004), (.72, -.035), (1, -.105)])(u))) for u in (0, .2, .4, .6, .8, 1)]


def torso(b):
    C, W_, Hp = F.chest_surf(), F.waist_surf(), F.hip_surf()
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        keep(b, SP.core, (0, -1, 0), .25, .30)
        near_seat(b)
        hit(b, C, -66, 5.43, .175, .095, 25, 0)
        hit(b, Hp, 152, 4.37, .165, .080, 8, 1, off=.10)
        hit(b, C, 62, 5.06, .165, .085, 12, 2)
        chest_hull(b, C)
        for s in (1, -1):
            f = s < 0
            # clinker strakes: every plank laps over the one below, copper nails along the laps, seams rise to the side
            for i in range(5):
                P = wrap(C, (s * 21, s * 112), strake_z(i), strake_z(i + 1, .030), lambda u, v, i=i: .004 + .033 * v + .0025 * math.sin(7 * u + 3 * i + s))
                old = f and i == 2
                plate(b, P, us=[0, .2, .4, .6, .8, 1], vs=[0, .45, 1], t=.018, trim=.014, sides="B" if i else "TB", flip=f, back=False, smooth=45,
                      row="B", pitch=.095, rivet_mat=CU, rivet_r=.0085, mat=IV2 if old else IV)
                if old:             # the mended plank: a butt strap of new steel over the break, nailed with copper, one nail lost
                    N = wrap(C, (s * 47, s * 74), [(0, 5.305), (1, 5.318)], [(0, 5.118), (1, 5.136)], lambda u, v: .020 + .033 * v)
                    nails = [(u, v) for u in (.10, .30, .70, .90) for v in (.12, .37, .63, .88)]
                    plate(b, N, us=3, vs=2, t=.016, trim=.009, tmat=CU, flip=True, back=False, inlay=False, rivets=nails[:9] + nails[10:], rivet_mat=CU, rivet_r=.0095)
                    seam(b, N, [(.5, .06), (.47, .3), (.54, .55), (.49, .94)], w=.006, flip=True)
            # back: four broad strakes that run into the spine plank
            zs = (5.618, 5.440, 5.262, 5.084, 4.900)
            for i in range(4):
                plate(b, wrap(C, (s * 108, s * 174), [(0, zs[i] + (.012 if i else -.105)), (.45, zs[i] + (.004 if i else -.02)), (1, zs[i])],
                              [(0, zs[i + 1] - .018), (1, zs[i + 1] - .030)], lambda u, v: .004 + .030 * v), us=[0, .22, .45, .72, 1], vs=[0, .5, 1], t=.018,
                      trim=.014, sides="B", flip=f, back=False, smooth=45, row="B", pitch=.10, rivet_mat=CU, rivet_r=.0085)
            # trapezius below the cape
            plate(b, net([[(s * .215, .115, 5.655), (s * .232, -.01, 5.655), (s * .200, -.120, 5.635)], [(s * .305, .130, 5.600), (s * .325, -.01, 5.605), (s * .295, -.160, 5.580)],
                          [(s * .375, .125, 5.535), (s * .395, -.01, 5.540), (s * .365, -.165, 5.515)]]), us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, flip=not f, mat=LE, tmat=LE, inlay=False)
        # spine plank
        plate(b, wrap(C, ((164, 170), (196, 190)), [(0, 5.600), (.5, 5.625), (1, 5.600)], [(0, 4.900), (.5, 4.790), (1, 4.900)], lambda u, v: .040 + .012 * tent(u)), us=[0, .25, .5, .75, 1],
              vs=[0, .25, .5, .75, 1], t=.022, trim=.016, sides="LRB", smooth=30, back=False, row="LR", pitch=.15, rivet_mat=CU)
        # stem below the porthole, behind the trophy plate
        plate(b, wrap(C, (-23, 23), 5.10, 4.84, .026), us=3, vs=2, t=.020, mat=GUN, back=False)
        # high collar: steel outside, leather inside, open at the throat
        K = body_surf([(5.56, 5.56, .270, .234, .245, 0, .03), (5.72, 5.72, .262, .232, .250, 0, .03), (5.94, 5.94, .326, .290, .326, 0, .035)], n=2.2)
        for s in (-1, 1):
            f = s < 0
            plate(b, wrap(K, (s * 29, s * 179), [(0, 5.755), (.10, 5.835), (.30, 5.890), (.62, 5.915), (1, 5.910)], 5.590), us=[0, .10, .2, .32, .46, .62, .8, 1], vs=[0, .33, .66, 1],
                  t=.020, trim=.017, sides="TL", flip=f, smooth=55, back_mat=LE, rivets=[(x, .84) for x in (.12, .34, .56, .78, .96)], rivet_mat=CU)
            if s > 0:           # strap that closes the collar behind
                strap(b, wrap(K, (116, 244), 5.79, 5.7, .008), [(x, 0) for x in linspace(0, 1, 11)], .040, buckle=6)
            # patch in the cloth colour on the collar, one brass button
            TB = wrap(K, (s * 36, s * 70), [(0, 5.795), (1, 5.845)], [(0, 5.715), (.78, 5.755), (1, 5.795)], .004)
            sheet(b, TB, us=[0, .4, .78, 1], vs=2, mat=RED, t=.004, back=False, flip=f, armour=True)
            p, n = frame_at(TB, .78, .5, f)
            stud(b, aim(p, p + n), .014, BR)
        K2 = body_surf([(5.52, 5.52, .275, .268, .2), (5.63, 5.63, .250, .232, .2), (5.76, 5.76, .240, .206, .2)], n=2.3)
        plate(b, wrap(K, (173, 187), 5.915, 5.60, .006), us=3, vs=[0, .33, .66, 1], t=.014, trim=.010, tmat=CU, inlay=False, back=False, smooth=55, rivets=[(.5, .08), (.5, .62), (.5, .90)], rivet_mat=CU)
        plate(b, wrap(K2, (-34, 34), [(0, 5.715), (.5, 5.670), (1, 5.715)], [(0, 5.600), (.5, 5.540), (1, 5.600)], ridge(.008, base=.010)), us=[0, .25, .5, .75, 1], vs=[0, .5, 1],
              t=.020, trim=.014, smooth=30, back=False)
        strap(b, wrap(K, (-60, 60), 5.72, 5.62, .020), [(x, .4) for x in (.04, .2, .35, .5, .65, .8, .96)], .034, buckle=3)
        # two visible nozzles under smooth cowls; the rim of the cowl is blue from the heat
        for s in (-1, 1):
            p, d = thruster("thruster_back_L", s)
            nozzle(b, aim(p - d * .17, p), .134, .31, k=1.3, segs=16)
            b.cyl(p - d * .48, p - d * .27, .070, .096, segs=14, mat=GUN, bevel=0)
            cowl = net([[(s * .060, .232, 5.455), (s * .122, .270, 5.500), (s * .262, .258, 5.500), (s * .332, .185, 5.420)],
                        [(s * .054, .335, 5.290), (s * .118, .432, 5.290), (s * .282, .412, 5.285), (s * .366, .262, 5.250)],
                        [(s * .060, .425, 5.100), (s * .124, .566, 5.090), (s * .306, .536, 5.088), (s * .394, .345, 5.085)],
                        [(s * .082, .462, 5.000), (s * .132, .602, 4.962), (s * .314, .570, 4.962), (s * .392, .385, 4.985)]])
            lap = lambda v0, v1, o0, o1: (lambda u, v: (lambda q: q[0] + q[1] * lerp(o0, o1, v))(frame_at(cowl, min(max(u, .002), .998), min(max(lerp(v0, v1, v), .002), .998), s > 0)))
            us = [0, .17, 1 / 3, .5, 2 / 3, .83, 1]
            plate(b, lap(.0, .36, .0, .016), us=us, vs=[0, .5, 1], t=.018, trim=.014, sides="LRB", flip=s > 0, smooth=22, rivets=[(.26, .80), (.50, .80), (.74, .80)], rivet_mat=CU, back=False)
            low = lap(.30, 1.0, .0, .006)
            plate(b, low, us=us, vs=[0, .5, 1], t=.018, trim=.018, sides="LRB", flip=s > 0, smooth=22, tmat="temper")
            for v in (.24, .42, .60):        # louvres
                a0, a1 = frame_at(low, .385, v, s > 0), frame_at(low, .615, v, s > 0)
                n = (a0[1] + a1[1]).normalized()
                with b.at(aim(a0[0], a1[0], up=n)):
                    L = (a1[0] - a0[0]).length
                    with b.at(T(0, .002, L / 2)):
                        b.box((.034, .006, L), mat=TAR, bevel=0)
                    with b.at(T(.014 if s > 0 else -.014, .010, L / 2) @ R("Z", 28 if s > 0 else -28)):
                        b.box((.036, .007, L * 1.06), mat=GUN, bevel=.002)
            x_ = V((d.y, -d.x, 0)).normalized()
            for k in (-1, 1):
                q = p - d * .40 + x_ * .10 * k
                b.piston(q - V((0, .06, 0)), p + d * .045 + x_ * .116 * k, r=.0165, segs=7)
        # safety harness: two straps over breast and side, D-rings, carabiners, a short end of line
        HS = wrap(C, (-180, 180), 5.64, 4.84, .044)
        uv = lambda a, z: ((a + 180) / 360, (5.64 - z) / .80)
        for s in (-1, 1):
            strap(b, HS, [uv(s * a, z) for a, z in ((60, 5.575), (53, 5.50), (48, 5.38), (46, 5.24), (46, 5.10), (49, 4.98), (55, 4.875))], .044, flip=False, buckle=1 if s < 0 else 4, t=.010)
            strap(b, HS, [uv(s * a, 5.062 + .0004 * (a - 46)) for a in (48, 66, 84, 102, 122)], .034, flip=False, t=.008)
            strap(b, HS, [uv(s * a, z) for a, z in ((122, 5.09), (138, 5.16), (152, 5.26), (162, 5.38), (166, 5.52))], .034, flip=False, t=.008)
            p, n = frame_at(HS, *uv(s * 46, 5.072))
            m = aim(p + n * .020, p + n, up=(0, 0, 1))
            eye(b, m, .034, .0075, BR)
            b.rivet(aim(p + n * .010, p + n), .016, BR, segs=6)
            carabiner(b, m @ T(0, -.034, .012) @ R("Z", 7 * s) @ R("X", -6), .125 if s < 0 else .105)
        # leaf below the crystal: free field for a trophy
        seat(b, F.seat_torso(), pl([(-.25, .105), (-.12, .172), (.06, .186), (.21, .196)]), (.190, .212), (-.225, -.165), fl=.018, dep=.046, sag=.030)
        M = F.seat_torso()
        for s in (-1, 1):
            strut(b, W_(s * 30, 4.90, -.02), M @ V((s * .110, .090, -.034)), .050, .034, mat=GUN, up=(0, 0, 1), bevel=0)
            b.piston(W_(s * 42, 4.88, -.01), M @ V((s * .085, -.060, -.042)), r=.016, segs=7)
    # ---- porthole with the crystal: the whole window swings up with the hatch
    with b.bone("hatch"):
        plate(b, wrap(C, ((-24, -27), (24, 27)), [(0, 5.535), (.5, 5.560), (1, 5.535)], [(0, 5.085), (.25, 5.045), (.5, 5.030), (.75, 5.045), (1, 5.085)], .042), us=[0, .25, .5, .75, 1],
              vs=[0, .5, 1], t=.030, trim=.016, smooth=30, rivets=[(.10, .05), (.90, .05), (.12, .95), (.88, .95)], rivet_mat=BR)
        with b.at(aim((0, -.412, 5.290), (0, -1, 5.290), up=(0, 0, 1))):
            b.lathe([(.196, -.165), (.196, -.046), (.204, -.044), (.204, -.030), (.222, -.028), (.227, -.018), (.227, -.004), (.220, .006), (.186, .010), (.180, .018), (.166, .018), (.156, .006),
                     (.152, -.030), (.100, -.046), (0, -.050)], segs=32, caps=(False, False), smooth=32,
                    mats=[GUN, BR, BR, BR, G, G, G, G, G, G, G, BR, GUN, DK])
            with b.expose(0):
                with b.at(T(0, 0, -.022)):
                    b.gem(.172, .262, .072, frame=G, fw=.015, fd=.026)
                for k in range(4):           # claws that hold the stone
                    with b.at(R("Z", 45 + 90 * k), T(.116, 0, -.020)):
                        b.box((.085, .022, .026), mat=BR, bevel=.003, taper=(.9, .6))
            for k in range(8):               # dogs of the window: four wing nuts, four bolts
                with b.at(R("Z", 22.5 + 45 * k), T(.204, 0, .007)):
                    if k % 2:
                        bolt(b, T(0, 0, 0), .0095, GUN)
                    else:
                        b.lathe([(.013, 0), (.013, .010), (.008, .012), (.008, .026)], segs=6, mat=GUN, caps=(False, True))
                        with b.at(T(0, 0, .020) @ R("Z", 20 * (k - 3))):
                            b.box((.044, .008, .014), mat=BR, bevel=0, taper=(1.15, 1))
        for s in (-1, 1):
            hinge(b, (s * .045, -.272, 5.572), (s * .145, -.262, 5.572), .016)
    # ---- narrow waist: leather bellows between two steel side strakes
    with b.bone("spine_lower"):
        prof = ((4.41, -.020), (4.445, .004), (4.48, -.016), (4.52, .002), (4.56, -.018), (4.60, .002), (4.64, -.018), (4.68, .002), (4.72, -.018), (4.76, .002), (4.80, -.018), (4.85, .002), (4.93, -.012))
        b.loft([[W_(a, s, o) for a in range(0, 360, 20)] for s, o in prof], mat=LE, smooth=45)
        for s in (-1, 1):
            f = s < 0
            for z0, z1, a0, a1 in ((4.925, 4.755, 62, 134), (4.785, 4.615, 58, 130), (4.645, 4.470, 62, 136)):
                plate(b, wrap(W_, (s * a0, s * a1), [(0, z0 - .02), (1, z0 + .02)], [(0, z1 - .02), (1, z1 + .02)], lambda u, v: .006 + .020 * v), us=[0, .33, .67, 1], vs=2, t=.014, trim=.011,
                      sides="LRB", flip=f, back=False, smooth=40, rivets=[(.12, .5), (.88, .5)], rivet_mat=CU)
            b.piston((s * .150, -.120, 4.44), (s * .172, -.112, 4.93), r=.018, segs=8)
            b.hose([(s * .125, .135, 4.44), (s * .150, .150, 4.66), (s * .125, .150, 4.95)], .018, segs=6, mat="rubber", ribs=.115, n=3)
        for i in range(5):
            with b.at(T(0, .165 + .012 * abs(i - 2), 4.475 + i * .092)):
                b.box((.094, .070, .070), mat=GUN, bevel=.005, taper=(.8, .7))
    hips(b, Hp)


def hips(b, Hp):
    with b.bone("pelvis"):
        connector(b, SP, "hip", "torso")
        with b.mirrored():
            connector(b, SP, "hip", "torso")
        with b.hidden():
            b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (3.76, 3.88, 4.04, 4.22, 4.38, 4.50)], mat=DK)
        # broad belt with a brass buckle
        BL = wrap(Hp, (-180, 180), 4.545, 4.415, lambda u, v: .032 + .010 * v)
        sheet(b, BL, us=29, vs=2, t=.016, back=False, bevel=.003)
        with b.at(aim((0, -.246, 4.478), (0, -1, 4.50), up=(0, 0, 1)) @ S(1.0, .82, 1) @ R("Z", 45)):
            b.lathe([(.108, 0), (.108, .014), (.098, .022), (.082, .022), (.076, .014), (.076, .002)], segs=4, mat=BR, caps=(False, False), smooth=10)
        with b.at(aim((.004, -.262, 4.478), (.004, -1, 4.50), up=(0, 0, 1))):
            b.box((.014, .096, .012), mat=GUN, bevel=0)
        for s in (-1, 1):
            f = s < 0
            for a in (30, 62, 94, 126, 158):
                p, n = frame_at(BL, (s * a + 180) / 360, .5)
                stud(b, aim(p, p + n), .012, BR)
            # two lapped hip lames
            for a0, a1, o in ((66, 128, .020), (16, 74, .034)):
                plate(b, wrap(Hp, (s * a0, s * a1), 4.425, [(0, 4.285), (.5, 4.268), (1, 4.285)], lambda u, v, o=o: o + .034 * v), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.018, trim=.015,
                      sides="LRB", flip=f, back=False, smooth=45, row="B", pitch=.095, rivet_mat=CU)
            # leather breech and mechanics between apron and coat
            sheet(b, wrap(Hp, (s * 12, s * 74), 4.34, [(0, 3.96), (.5, 4.00), (1, 4.12)], .008), us=5, vs=4, t=.016, back=False, flip=f)
            b.piston((s * .205, -.240, 4.33), (s * .135, -.215, 3.98), r=.022, segs=8)
            HL.rib(b, Hp, 4.36, *sorted((s * 26, s * 124)), .000, w=.050, h=.022, n=6, mat=ST)
            HL.rib(b, Hp, 4.40, *sorted((s * 130, s * 176)), .050, w=.046, h=.020, n=3, mat=ST)
            HL.pipe(b, Hp, [(s * 132, 4.31), (s * 154, 4.33), (s * 174, 4.31)], .014, .056, mat=CU)
            # rear: two lapped plates per side above the cloth, split in the middle for the flight
            x0 = -.012 if s > 0 else .004
            o = 0 if s > 0 else .012
            for z0, z1, d0, d1 in ((4.262, 4.030, .004, .030), (4.480, 4.235, .018, .036)):
                def rear(u, v, z0=z0, z1=z1, d0=d0, d1=d1):
                    z = lerp(z0, z1, v) - .030 * math.sin(math.pi * min(1, u * 1.15)) * v
                    k = (4.50 - z) / .50
                    x = lerp(x0, lerp(.335, .415, k), u)
                    y = lerp(.262, .380, k ** .85) - lerp(.085, .118, k) * abs(x / lerp(.335, .415, k)) ** 2.4
                    return V((s * x, y + lerp(d0, d1, v) + o, z))
                plate(b, rear, us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.018, trim=.016, sides="LRB", flip=s > 0, back=z0 < 4.3, smooth=45, row="B", pitch=.10, rivet_mat=CU)
        # apron: a leather tongue with three hinged plates, signal bars in the cloth colour on the middle one
        tongue = net([[(-.105, -.262, 4.420), (0, -.278, 4.420), (.105, -.262, 4.420)], [(-.122, -.306, 4.180), (0, -.326, 4.180), (.122, -.306, 4.180)],
                      [(-.112, -.332, 3.920), (0, -.352, 3.915), (.112, -.332, 3.920)], [(-.082, -.340, 3.660), (0, -.358, 3.630), (.082, -.340, 3.660)]], smooth=True)
        bleach(sheet(b, tongue, us=5, vs=7, t=.012), lambda p: (3.86 - p.z) / .24)
        for i, (v0, v1) in enumerate(((.05, .36), (.33, .62), (.59, .88))):
            P = lambda u, v, v0=v0, v1=v1: (lambda q: q[0] + q[1] * (.006 + .016 * v))(frame_at(tongue, lerp(.07, .93, u), lerp(v0, v1, v) + .020 * math.sin(math.pi * u) * v))
            plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.014, trim=.013, sides="LRB", back=False, smooth=35, rivets=[(.14, .16), (.86, .16)], rivet_mat=CU)
            if i == 1:
                for v in (.30, .56):
                    sheet(b, lambda u, w, v=v, P=P: (lambda q: q[0] + q[1] * .003)(frame_at(P, lerp(.11, .89, u), v + .15 * w)), us=4, vs=2, mat=RED, t=.003, back=False, armour=True)
        # tackle block on the left of the belt
        with b.at(T(.205, -.292, 4.372) @ R("Z", 32) @ R("X", 8)):
            eye(b, T(0, 0, .010) @ R("Y", 90), .020, .006, ST, n=8)
            with b.at(T(0, .016, -.075) @ R("X", 90)):
                b.prism([(.020, .060), (-.020, .060), (-.040, .022), (-.040, -.030), (-.022, -.060), (.022, -.060), (.040, -.030), (.040, .022)], .040, mat="oak", bevel=.006)
                with b.at(T(0, -.004, .041)):
                    b.lathe([(.024, 0), (.024, .006), (.010, .008), (.010, .014)], segs=10, mats=[BR, BR, GUN], caps=(False, True))


# ------------------------------------------------------------------ shoulder (left): cape of scallops in two rows
def cape_surf():
    x, y, _ = SP.shoulder
    return body_surf([(0, 5.835, .095, .135, .135, x - .135, y), (.25, 5.740, .200, .185, .200, x - .080, y), (.5, 5.610, .280, .235, .262, x - .030, y),
                      (.75, 5.460, .330, .283, .305, x + .002, y), (1, 5.300, .366, .318, .338, x + .022, y)], n=2.15)


def arm_cape_surf():
    """Lower row, drawn for the hanging arm of the stand."""
    x, y, _ = SP.shoulder
    return body_surf([(0, 5.530, .270, .240, .262, x + .000, y), (.35, 5.370, .318, .280, .298, x + .018, y), (.7, 5.170, .362, .318, .336, x + .034, y),
                      (1, 4.975, .392, .346, .366, x + .046, y)], n=2.15)


def stand_to_rest():
    x, y, z = SP.shoulder
    return T(x, y, z) @ R("Y", -26) @ T(-x, -y, -z)


def shoulder_l(b):
    shoulder(b, True)


def shoulder_r(b):
    shoulder(b, False)


def shoulder(b, left=False):
    x, y, z = SP.shoulder
    D, L = cape_surf(), arm_cape_surf()
    with b.bone("shoulder.L"), b.at(F.shoulder_tilt()):
        b.cyl((.41, y, 5.555), (.41, y, 5.625), .052, segs=14, mat=GUN, bevel=.004)
        with b.at(T(.47, y, 5.615)):
            b.box((.18, .10, .045), mat=DK, bevel=.005)
        near_seat(b)
        if left:
            hit(b, D, 92, .58, .170, .100, 15, 1, off=.03)
        else:
            hit(b, D, 40, .66, .190, .110, 20, 0, off=.03)
            hit(b, D, 150, .70, .160, .090, 70, 2, off=.03)
        # inner hull: dark liner, frames, lines
        with b.hidden():
            plate(b, wrap(D, (-24, 204), .10, .86, -.040), us=9, vs=3, t=.012, mat=DK, bevel=0)
        for s_ in (.40, .66):
            HL.rib(b, D, s_, 0, 180, -.036, w=.056, h=.018, n=7, mat=ST)
        for a in (26, 138):
            HL.cable(b, D, [(a - 10, .30), (a + 6, .52), (a, .82)], .013, -.030, n=2, mat=LE)
        HL.pipe(b, D, [(84, .30), (80, .56), (84, .82)], .013, -.030, mat=BR)
        # upper row: six scallops, every one lies on the next towards the back
        n, a0, a1, over = 6, -74, 246, 12
        w = (a1 - a0 + (n - 1) * over) / n
        side = pl([(-74, .84), (0, .96), (60, .76), (100, .72), (150, .78), (200, .94), (246, .84)]) if left else pl([(-74, .86), (0, 1.0), (90, 1.02), (190, 1.0), (246, .86)])
        for i in range(n):
            p0 = a0 + i * (w - over)
            tip, p1 = side(p0 + w / 2), p0 + w
            if left and i == 1:         # lies under the trophy plate
                continue
            if left and i in (0, 2):    # the neighbours end at its folded border
                p0, p1 = (p0, -30) if i == 0 else (56, p1)
            scallop(b, D, (p0, p1), .17, tip, .13, .016, flare=.036, back=False, rivets=[(.5, .80)], rivet_mat=BR, rivet_r=.0095)
            if not left and i == 2:     # faded signal bars
                for v in (.50, .67):
                    SP_ = wrap(D, (p0 + 5, p0 + w - 5), .17 + (tip - .17) * v, .17 + (tip - .17) * (v + .10), lambda u, c, v=v: .0205 + .036 * (v + .1 * c) + .014 * (.08 + .84 * u) + .012 * math.sin(math.pi * (.08 + .84 * u)))
                    sheet(b, SP_, us=[0, .25, .5, .75, 1], vs=2, mat=RED, t=.004, back=False, armour=True)
        if left:
            seat(b, F.seat_shoulder(), pl([(-.24, .100), (-.09, .172), (.10, .176), (.19, .128)]), (.205, .150), (-.248, -.150), dep=.085, tree=host(D, (-90, 90), (.0, 1.0), .034), sag=.010, back=True)
        # yoke that holds the scallops, scalloped border, lifting eye
        nb = 7
        us = sorted({0, 1} | {(k + q) / nb for k in range(nb) for q in (0, .5)})
        plate(b, wrap(D, (-78, 250), .02, [(u, (.31 if round(u * nb * 2) % 2 == 0 else .375) * (.36 if left and .12 < u < .42 else 1)) for u in us], lambda u, v: .040 + .012 * v), us=us, vs=[0, .5, 1], t=.020, trim=.016, sides="LRB",
              smooth=42, back=False, rivets=[((k + .5) / nb, .74) for k in range(nb)], rivet_mat=CU)
        top = V((x - .135, y, 5.868))
        with b.at(T(*top) @ S(1.0, 1.36, 1)):
            b.lathe([(.136, -.040), (.140, -.022), (.128, -.012), (.060, .006), (.030, .016), (.024, .034), (0, .036)], segs=16, mats=[BR, BR, IV, BR, BR, BR], caps=(False, False), smooth=40)
        with b.at(T(*top)):
            eye(b, T(0, 0, .058) @ R("Z", 20) @ R("X", 90), .030, .0085, ST)
    # ---- lower row: hangs on the upper arm and lifts with it
    with b.bone("upper_arm.L"), b.at(stand_to_rest()):
        n, a0, a1, over = 5, -24, 206, 12
        w = (a1 - a0 + (n - 1) * over) / n
        tips = (.56, .42, .36, .42, .56) if left else (.94, 1.0, 1.02, 1.0, .95)
        ends = pl([(0, .42), (.3, .34), (.5, .28), (.7, .34), (1, .42)]) if left else (lambda u: .90)
        lin = sheet(b, wrap(L, (-22, 204), .04, [(u, ends(u)) for u in linspace(0, 1, 9)], -.016), us=9, vs=4, t=.010)
        bleach(lin, lambda p: (5.10 - p.z) / .25)
        for i in range(n):
            p0 = a0 + i * (w - over)
            scallop(b, L, (p0, p0 + w), .0, tips[i], .11, .004, flare=.022, back=False, rivets=[(.5, .82)], rivet_mat=BR, rivet_r=.0095)
        if not left:
            hit(b, L, 74, .86, .150, .085, 30, 3)
    # ---- small manoeuvring nozzle on a davit behind the shoulder
    with b.bone("shoulder.L"):
        p, d = thruster("thruster_shoulder_L", 1)
        beam = bezier([(.470, .150, 5.735), (.510, .270, 5.795), (.555, .360, 5.870), (.588, .430, 5.935)], 3)
        rings = []
        for i, q in enumerate(beam):
            t = (beam[min(i + 1, len(beam) - 1)] - beam[max(i - 1, 0)]).normalized()
            sd = V((1, 0, 0)) - t * t.x
            sd.normalize()
            o, h = sd.cross(t), lerp(.036, .024, i / (len(beam) - 1))
            rings.append([q + sd * .019 + o * h, q - sd * .019 + o * h, q - sd * .019 - o * h, q + sd * .019 - o * h])
        b.loft(rings, mat=GUN, smooth=40, bevel=.003)
        joint(b, T(.492, .215, 5.770) @ R("Y", 90), .044, .070, bolts=0, segs=10)
        b.piston((.492, .190, 5.835), (.562, .385, 5.955), r=.014, segs=6)
        nozzle(b, aim(p - d * .12, p), .084, .20, segs=14)
        with b.at(aim(p - d * .31, p)):
            b.lathe([(.020, -.055), (.056, -.030), (.078, .010), (.086, .040), (.086, .125), (.066, .150)], segs=14, mats=[IV, IV, G, IV, G], smooth=40)


# ------------------------------------------------------------------ arms
def sleeve(b, left=False):
    """Upper arm: two lapped lames over a leather sleeve."""
    x, y, z = SP.shoulder
    ez = SP.elbow_z
    keep(b, SP.arm_matrix() @ V((x, y, ez)), (0, 1, 0), .13, .5)
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()), b.bone("upper_arm.L"):
        b.cyl((x, y, z - .08), (x, y, ez + .05), .078, .064, segs=16, mat=DK)
        for zz in (5.205, 5.160):
            with b.at(T(x, y, zz)):
                b.lathe([(.076, -.016), (.090, -.008), (.090, .008), (.076, .016)], segs=12, mat="rubber", caps=(False, False))
        U = body_surf([(5.22, 5.22, .108, .114, .118, x, y), (5.02, 5.02, .120, .126, .130, x, y), (4.74, 4.74, .104, .108, .114, x, y)], n=2.25)
        hit(b, U, *((20, 4.97, .120, .065, 20, 2) if left else (70, 4.94, .150, .080, 35, 2)), dep=.09)
        for z0, z1 in ((4.905, 4.690), (5.120, 4.880)):
            plate(b, wrap(U, (-34, 214), [(0, z0 - .02), (.5, z0 + .012), (1, z0 - .02)], [(0, z1 + .03), (.5, z1 - .012), (1, z1 + .03)], lambda u, v: .004 + .016 * v), us=linspace(0, 1, 9), vs=[0, .5, 1],
                  t=.016, trim=.014, sides="LRB", back=z0 < 5, smooth=45, rivets=[(.06, .5), (.94, .5)], rivet_mat=CU)
        liner(b, U, (-30, 210), 5.11, 4.72, -.036, us=9, vs=3)
        for z_ in (5.02, 4.85):
            HL.rib(b, U, z_, 0, 176, -.038, w=.040, h=.014, n=5, mat=ST)
        HL.pipe(b, U, [(62, 5.10), (66, 4.94), (74, 4.76)], .011, -.030, mat=BR)
        HL.cable(b, U, [(24, 5.10), (32, 4.94), (22, 4.78)], .011, -.030, n=2, mat=LE)
        if left:
            seat(b, F.seat_upper_arm(), pl([(-.22, .100), (-.09, .168), (.09, .176), (.20, .122)]), (.212, .150), (-.215, -.145), dep=.055, sag=.014)
            M = F.seat_upper_arm()
            for u in (-.075, .075):
                strut(b, M @ V((u * .8, .090, -.100)), M @ V((u, .110, -.016)), .040, .055, mat=GUN, up=(0, 0, 1), bevel=0)
        # open inner side: leather sleeve with two straps
        sheet(b, wrap(U, (208, 332), 5.07, [(0, 4.78), (.5, 4.74), (1, 4.78)], -.012), us=5, vs=3, t=.014, back=False)
        for z_ in (5.02, 4.83):
            strap(b, wrap(U, (196, 344), z_, z_ - .1, .006), [(q, 0) for q in (0, .2, .4, .6, .8, 1)], .032, buckle=2)
        for s in (-1, 1):
            b.piston((x + s * .050, y - .094, 4.90), (x + s * .050, y - .088, ez + .03), r=.020, segs=8)
            with b.at(T(x + s * .084, y, ez + .060)):
                b.box((.026, .100, .21), mat=GUN, bevel=.005, taper=(1, .8))
        b.hose([(x - .04, y + .10, 4.96), (x - .07, y + .130, 4.80), (x - .03, y + .115, 4.56)], .017, segs=6, ribs=.13, n=3)


def elbow(b, E, x, y):
    ez, wz = SP.elbow_z, SP.wrist_z
    for s in (-1, 1):
        joint(b, T(x + s * .060, y, ez) @ R("Y", 90 * s), .082, .118, bolts=0, segs=14)
    b.cyl((x, y, ez), (x, y, wz + .03), .070, .054, segs=14, mat=DK)
    # round cop behind the joint with a lame above it
    cop = lambda u, v: .030 + .042 * math.sin(math.pi * u) * math.sin(math.pi * lerp(.18, .95, v))
    plate(b, wrap(E, (122, 256), [(0, 4.60), (.2, 4.665), (.5, 4.715), (.8, 4.665), (1, 4.60)], [(0, 4.47), (.2, 4.425), (.5, 4.390), (.8, 4.425), (1, 4.47)], cop), us=[0, .14, .32, .5, .68, .86, 1],
          vs=[0, .25, .5, .75, 1], t=.018, trim=.015, smooth=50, rivets=[(.10, .5), (.90, .5)], rivet_mat=CU)
    plate(b, wrap(E, (134, 244), [(0, 4.70), (.5, 4.80), (1, 4.70)], [(0, 4.62), (.5, 4.68), (1, 4.62)], lambda u, v: .016 + .022 * v), us=[0, .25, .5, .75, 1], vs=2, t=.014, trim=.011, sides="LRT", smooth=45)


def rope_guard(b, x, y, z0=4.010, z1=3.842, turns=4, seed=0.0):
    """Wrist as a bollard: leather wraps, two brass flanges and a few turns of line between them."""
    with b.at(T(x, y, 0)):
        b.lathe([(.100, z1 - .004), (.112, z1), (.112, z0), (.100, z0 + .004)], segs=14, mat=LE, caps=(False, False), smooth=60)
        for z, r in ((z0, .150), (z1, .146)):
            b.lathe([(.104, z - .014), (r - .006, z - .009), (r, z - .002), (r - .006, z + .006), (.104, z + .012)], segs=18, mat=BR, caps=(False, False), smooth=35)
        r, n = .0195, 22
        pts = []
        for i in range(turns * n + 1):
            a = 2 * math.pi * i / n + seed
            q = i / (turns * n)
            pts.append((.1285 * math.cos(a), .1285 * math.sin(a), lerp(z0 - .030, z1 + .030, q) + .004 * math.sin(3.1 * a * .33)))
        rope(b, pts, r)


def wraps(b, E, zs, a0=0):
    """Crossed leather bandage round the forearm."""
    for i, z in enumerate(zs):
        tilt = .018 * (1 if i % 2 else -1)
        P = wrap(E, (-180 + a0, 180 + a0), z, z - .058, lambda u, v, i=i: .003 + .004 * (i % 2) + .003 * math.sin(math.pi * v))
        sheet(b, lambda u, v, P=P, tilt=tilt: P(u, v) + V((0, 0, tilt * math.sin(2 * math.pi * u))), us=13, vs=2, t=.007, back=False, bevel=.002)


def grapnel(b, E):
    """Small folding grapnel strapped to the front of the forearm."""
    a = -24
    p, q = E(a, 4.050, .046), E(a, 4.470, .040)
    up = (E(a, 4.2, .2) - E(a, 4.2, 0)).normalized()
    with b.at(aim(p, q, up=up)):
        L = (q - p).length
        b.lathe([(.006, -.016), (.018, -.008), (.020, .012), (.011, .024), (.0105, L - .03), (.015, L - .024), (.015, L - .006), (.006, L)], segs=8, mats=[GUN, GUN, BR, ST, BR, BR, BR], smooth=40)
        for k in (20, 90, 160):              # the fourth fluke lies against the arm
            with b.at(R("Z", k)):
                pts = bezier([(.012, 0, .004), (.040, 0, .016), (.050, 0, .080), (.040, 0, .165)], 2)
                b.tube(pts, [.0095, .0095, .009, .0085, .008, .006, .003], segs=5, mat=ST)
                b.add([(.047, 0, .172), (.049, -.017, .116), (.055, 0, .126), (.049, .017, .116)], [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]], ST, bevel=0, smooth=10)
        eye(b, T(0, 0, L + .016) @ R("X", 90), .018, .0055, BR, n=8)
    for z in (4.400, 4.235):
        strap(b, wrap(E, (-62, 14), z, z - .1, lambda u, v: .006 + .058 * math.sin(math.pi * u) ** .6), [(0, 0), (.2, 0), (.38, 0), (.62, 0), (.8, 0), (1, 0)], .030)


def arm_r(b):
    """Right arm (authored left): slim gauntlet, folded grapnel in front, rope turns at the wrist, closed fist."""
    x, y, _ = SP.shoulder
    near_seat(b)
    sleeve(b)
    E = F.forearm_surf(x, y)
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, E, x, y)
            hit(b, E, 158, 4.20, .145, .080, 72, 0, dep=.09)
            hit(b, E, 30, 4.30, .110, .060, 80, 1, dep=.09)
            gau = wrap(E, (14, 190), [(0, 4.46), (.5, 4.43), (1, 4.46)], [(0, 4.05), (.5, 4.03), (1, 4.05)], lambda u, v: .004 + .012 * v)
            plate(b, gau, us=linspace(0, 1, 9), vs=[0, .33, .66, 1], t=.020, trim=.016, smooth=45, rivets=[(.07, .12), (.07, .88), (.93, .12), (.93, .88)], rivet_mat=CU, back=False)
            burns(b, gau, [[(.80, .08), (.86, .22), (.90, .36)], [(.77, .10), (.84, .27), (.89, .44)], [(.08, .55), (.14, .68), (.20, .78)]])
            liner(b, E, (-2, 358), 4.43, 4.00, -.040, us=13, vs=3)
            for z_ in (4.34, 4.21, 4.08):
                HL.rib(b, E, z_, 14, 190, -.036, w=.044, h=.015, n=5, mat=ST)
            HL.pipe(b, E, [(34, 4.42), (40, 4.22), (34, 4.04)], .011, -.030, mat=BR)
            HL.cable(b, E, [(150, 4.42), (160, 4.22), (148, 4.04)], .011, -.030, n=2, mat=LE)
            # inner side: leather, buckled
            sheet(b, wrap(E, (186, 378), 4.44, 4.03, -.006), us=8, vs=3, t=.014, back=False)
            for v in (4.38, 4.11):
                strap(b, wrap(E, (182, 330), v, v - .1, .008), [(q, 0) for q in (0, .2, .4, .6, .8, 1)], .030, buckle=2)
            grapnel(b, E)
            seat(b, F.seat_forearm(), pl([(-.24, .100), (-.10, .172), (.10, .176), (.19, .136)]), (.200, .165), (-.225, -.165), dep=.060, tree=host(E, (-20, 200), (3.84, 4.46), .020), sag=.006)
            wraps(b, E, (4.075, 4.045))
            rope_guard(b, x, y)
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.058)


def arm_l(b):
    """Left arm: room for the clamps of the winch, rope turns at the wrist, relaxed open hand."""
    x, y, _ = SP.shoulder
    sleeve(b, left=True)
    E = F.forearm_surf(x, y)
    mid = (SP.elbow_z + SP.wrist_z) / 2 + .04
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, E, x, y)
            with b.at(T(x, y, 0)):           # dark carrier sleeve, the clamps of the winch close around it
                b.lathe([(.082, mid - .30), (.100, mid - .28), (.104, mid - .10), (.096, mid - .08), (.096, mid + .08), (.104, mid + .10), (.108, mid + .26), (.092, mid + .28)], segs=18, mat=GUN, bevel=.004)
            sl = body_surf([(mid - .2, mid - .2, .118, .118, .118, x, y), (mid + .2, mid + .2, .118, .118, .118, x, y)], n=2.0)
            back = wrap(sl, (80, 280), mid + .150, mid - .140, lambda u, v: .002 + .010 * math.sin(math.pi * u))
            plate(b, back, us=linspace(0, 1, 9), vs=3, t=.018, trim=.015, smooth=45, rivets=[(.06, .2), (.06, .8), (.94, .2), (.94, .8)], rivet_mat=CU)
            burns(b, back, [[(.30, .10), (.36, .5), (.44, .9)], [(.35, .08), (.42, .5), (.49, .88)]])
            # guard over the winch: two lapped lames below the elbow
            grd = lambda u: .028 + .070 * max(0.0, math.sin(math.pi * min(1, u * 1.1))) ** .5
            plate(b, wrap(E, (-58, 146), 4.500, [(0, 4.420), (.45, 4.400), (1, 4.405)], lambda u, v: .6 * grd(u) + .4 * grd(u) * v), us=[0, .12, .25, .4, .55, .7, .85, 1], vs=[0, .5, 1], t=.018, trim=.015,
                  sides="LRB", smooth=45, row="B", pitch=.10, rivet_mat=CU)
            plate(b, wrap(E, (-50, 140), 4.575, [(0, 4.490), (.45, 4.478), (1, 4.480)], lambda u, v: .35 * grd(u) + .42 * grd(u) * v), us=[0, .12, .25, .4, .55, .7, .85, 1], vs=2, t=.016, trim=.013, sides="LRB", smooth=45, back=False)
            hit(b, E, 22, 4.47, .130, .060, 8, 0, off=.05, dep=.09)
            HL.rib(b, E, 4.50, -46, 100, -.016, w=.036, h=.020, n=5, mat=ST)
            HL.pipe(b, E, [(0, 4.56), (30, 4.50), (60, 4.42)], .010, .002, mat=BR)
            rope_guard(b, x, y, z0=3.972, turns=3, seed=1.9)       # below the lower clamp of the winch
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.045, open_=1.0)


# ------------------------------------------------------------------ leg (left)
def coat_surf():
    hx, hy, _ = SP.hip
    return body_surf([(4.45, 4.45, .118, .222, .210, hx - .085, hy), (4.36, 4.36, .168, .240, .228, hx - .060, hy), (4.24, 4.24, .228, .262, .248, hx - .028, hy), (4.00, 4.00, .280, .296, .282, hx, hy), (3.40, 3.40, .340, .358, .346, hx + .012, hy),
                      (2.60, 2.60, .425, .448, .440, hx + .020, hy)], n=2.25)


# column: angles at the top, at the bottom, seams of the hinged lames, offset
COAT = {"front": ((2, 52), (-8, 50), (4.395, 4.040, 3.660, 3.270, 2.895), .000),
        "rear": ((98, 136), (100, 138), (4.380, 4.050, 3.740, 3.440, 3.150), .000),
        "side": ((44, 104), (43, 108), (4.410, 4.010, 3.580, 3.130, 2.680), .034)}


def column(b, K, name, right):
    """One coat panel: a leather strip that carries four hinged steel lames, each upper one lapped over the lower."""
    (t0, t1), (b0, b1), zs, off = COAT[name]
    z0, z1 = zs[0], zs[-1]

    def dom(za, zb, o0, o1, inset, drop=0.0):
        def P(u, v):
            z = lerp(za, zb, v) - drop * math.sin(math.pi * u) * v
            k = (z0 - z) / (z0 - z1)
            lo, hi = lerp(t0, b0, k) + inset, lerp(t1, b1, k) - inset
            wave = .010 * math.sin(4.5 * u + 5 * k) * k              # the panel has been bent and hangs a little uneven
            return K(lerp(lo, hi, u), z, off + lerp(o0, o1, v) + wave)
        return P
    lea = sheet(b, dom(z0 + .010, z1 - .040, -.010, -.006, 0, .030), us=6, vs=9, t=.010)   # stays when the steel above it tears
    bleach(lea, lambda p: (z1 + .30 - p.z) / .34)
    for i in range(4):
        last = i == 3
        P = dom(zs[i], zs[i + 1] - (0 if last else .034), .004, .022, 2.6, .030 if last else .008)
        place = plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.015, trim=.015, sides="LRB", back=False, smooth=42, rivets=[(.12, .12), (.88, .12)], rivet_mat=CU)
        if i:                       # hinge barrels on the seam
            for u in ((.25, .75) if name == "side" else (.5,)):
                q, r = P(u - .07, -.02), P(u + .07, -.02)
                n = frame_at(P, u, .02)[1]
                b.cyl(q + n * .020, r + n * .020, .0105, segs=6, mat=BR, bevel=0)
        if name == "side" and i == 2:           # faded signal bars in the cloth colour
            for v in ((.28, .50) if not right else (.36,)):
                h = .14 if not right else .24
                sheet(b, lambda u, w, v=v, h=h, P=P: (lambda q: q[0] + q[1] * .0032)(frame_at(P, lerp(.085, .915, u), v + h * w + .012 * math.sin(9 * u + v * 20))), us=6, vs=2, mat=RED, t=.003, back=False, armour=True)
        if name == "front" and i == 1 and not right:     # tarred patch, nailed on in a hurry
            TP = lambda u, w, P=P: (lambda q: q[0] + q[1] * .0045)(frame_at(P, lerp(.26, .78, u) + .03 * math.sin(7 * w), lerp(.26, .70, w) + .05 * math.sin(5 * u + .5)))
            sheet(b, TP, us=4, vs=3, mat=TAR, t=.005, back=False, armour=True, smooth=30)
            for u in (.1, .5, .9):
                for w in (.1, .9):
                    q, n = frame_at(TP, u, w)
                    stud(b, aim(q, q + n), .008, CU)
    if name == "front":             # turned-back edge that shows the lining
        def facing(u, v):
            k = lerp(.02, 1.0, v)
            z = lerp(z0, z1, k)
            a = lerp(t0, b0, k) - 1.0
            return K(a + u * lerp(3.5, 15, k ** 2.2), z - .020 * u * v, off + .020 + .016 * math.sin(math.pi * u) + .012 * v)
        sheet(b, facing, us=[0, .5, 1], vs=9, mat=RED, t=.006, back=False, armour=True)
        for v in (.30, .62, .93):
            q, n = frame_at(facing, .55, v)
            stud(b, aim(q, q + n), .012, BR)


def coil(b, m, rad=.142):
    """Flat coil of line, hung up and lashed; local +Z away from the coat, +Y up."""
    with b.at(m):
        r, n = .0175, 22
        for i, (q, dz, dx, dy) in enumerate(((1.0, .016, 0, 0), (.90, .020, .004, -.006), (1.03, .046, -.005, -.010), (.84, .050, .003, .004))):
            rope(b, [((rad * q + .004 * math.sin(3 * a + i)) * math.cos(a) * .86 + dx, (rad * q) * math.sin(a) * 1.10 + dy, dz + .006 * math.sin(2 * a + i))
                     for a in (2 * math.pi * k / n + i for k in range(n + 1))], r)
        for k in (-1, 0, 1):                 # lashing at the top
            p = V((k * .024, rad * 1.05, .033))
            rope(b, [p + V((0, .048 * math.cos(a), .038 * math.sin(a))) for a in (2 * math.pi * j / 9 for j in range(10))], .0105)
        rope(b, bezier([(.030, rad * .95, .060), (.070, rad * .30, .074), (.058, -rad * .55, .074), (.074, -rad * 1.60, .050)], 6), .0135)
        with b.at(aim((.0735, -rad * 1.55, .051), (.076, -rad * 1.85, .046))):
            b.lathe([(.015, 0), (.0165, .004), (.0165, .030), (.010, .036)], segs=7, mat=LE, smooth=40)


def boot_surf():
    """Arch over the flat boot: f(angle -90..90, t 0 ankle .. 1 ball of the foot, offset)."""
    g = smooth_fn([(0, .030, .100, -.122, .640, .130), (.30, -.060, .092, -.214, .470, .156), (.55, -.160, .090, -.308, .345, .174), (.80, -.262, .088, -.380, .276, .182), (1, -.330, .088, -.416, .258, .183)])

    def f(a, t, off=0.0):
        yb, zb, yt, zt, w = g(t)
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        q = (abs(s) ** 2.3 + abs(c) ** 2.3) ** (-1 / 2.3)
        U = V((0, yt - yb, zt - zb))
        return V((0, yb, zb)) + V((1, 0, 0)) * (w + off) * s * q + U * (1 + off / U.length) * c * q
    return f


def boot(b):
    """Sea boot: thick sole with cleats, round steel toe cap, lapped vamp; origin under the ankle on the ground."""
    A = boot_surf()
    az, ty = SP.ankle_z, SP.toe_y
    heel = [(-.095, .208), (.095, .208), (.130, .150), (.140, .040), (.150, -.100), (.180, -.230), (.186, ty), (-.186, ty), (-.180, -.230), (-.150, -.100), (-.140, .040), (-.130, .150)]
    toe = [(.186, ty - .004), (.186, -.400), (.168, -.510), (.124, -.595), (.055, -.636), (-.055, -.636), (-.124, -.595), (-.168, -.510), (-.186, -.400), (-.186, ty - .004)]
    with b.bone("foot.L"):
        with b.at(T(0, 0, .034)):
            b.prism([(p * .985, q) for p, q in heel], .048, mat="rubber", bevel=.005)
        with b.at(T(0, 0, .080)):
            b.prism([(p * 1.035, q * 1.02 if q > 0 else q) for p, q in heel], .015, mat=BR, bevel=.003)
        b.prism([(-.090, .200), (.090, .200), (.118, .145), (.118, .050), (-.118, .050), (-.118, .145)], .040, mat="rubber", bevel=.004, taper=1.04)
        for cx, cy in ((-.115, -.060), (0, -.060), (.115, -.060), (-.128, -.170), (.128, -.170), (0, -.190)):
            with b.at(T(cx, cy, 0)):
                b.box((.052, .046, .036), mat=GUN, bevel=0, taper=(1.35, 1.35), center=False)
        b.cyl((-.118, 0, az), (.118, 0, az), .080, segs=16, mat=GUN, bevel=0)
        b.cyl((-.128, 0, az), (.128, 0, az), .044, segs=12, mat=BR, bevel=.004)
        with b.at(T(0, .030, .36)):
            b.box((.190, .200, .36), mat=DK, bevel=.005, taper=(.85, .75))
        b.loft([[V((w * math.cos(t), .012 + d * math.sin(t), z)) for t in (2 * math.pi * k / 14 for k in range(14))]
                for z, w, d in ((.38, .106, .130), (.47, .110, .138), (.53, .106, .132), (.58, .116, .142), (.64, .106, .130), (.69, .112, .138), (.75, .098, .120))], mat=LE, smooth=50, caps=(False, False))
        for i, (t0, t1, o) in enumerate(((.52, .97, .004), (.26, .60, .012), (.0, .34, .020))):     # upper ones lie on the lower ones
            plate(b, wrap(A, (-92, 92), [(0, t0 + .12), (.5, t0), (1, t0 + .12)], [(0, t1 + .03), (.5, t1), (1, t1 + .03)], lambda u, v, o=o: o + .010 * v), us=linspace(0, 1, 9), vs=[0, .5, 1], t=.016,
                  trim=.014, sides="LRB", smooth=45, rivets=[(.08, .5), (.92, .5)], rivet_mat=CU, back=i == 2)
        strap(b, wrap(A, (-94, 94), [(0, .40), (.5, .22), (1, .40)], 1.0, .030), [(u, 0) for u in linspace(0, 1, 9)], .040, buckle=5)
        hs = body_surf([(0, .094, .138, .1, .196, 0, .004), (1, .300, .130, .1, .184, 0, .004), (2, .560, .118, .1, .158, 0, .004)], n=2.4)
        plate(b, wrap(hs, (82, 278), [(0, 1.15), (.3, 1.55), (.5, 1.72), (.7, 1.55), (1, 1.15)], 0), us=linspace(0, 1, 9), vs=[0, .5, 1], t=.016, trim=.015, sides="TLR", smooth=45, back=False,
              rivets=[(.12, .8), (.88, .8), (.35, .88), (.65, .88)], rivet_mat=CU)
    with b.bone("toe.L"):
        with b.at(T(0, 0, .034)):
            b.prism([(p * .985, q) for p, q in toe], .048, mat="rubber", bevel=.005)
        with b.at(T(0, 0, .080)):
            b.prism([(p * 1.035, q if q > -.35 else q * 1.012) for p, q in toe], .015, mat=BR, bevel=.003)
        for cx, cy in ((-.118, -.350), (.118, -.350), (0, -.375), (-.088, -.480), (.088, -.480), (0, -.560)):
            with b.at(T(cx, cy, 0)):
                b.box((.052, .046, .036), mat=GUN, bevel=0, taper=(1.35, 1.35), center=False)
        b.cyl((-.140, ty, .125), (.140, ty, .125), .034, segs=8, mat=GUN)

        def cap(u, v, off=0.0):
            s, c = math.sin(math.radians(lerp(-90, 90, u))), math.cos(math.radians(lerp(-90, 90, u)))
            q = (abs(s) ** 2.4 + abs(c) ** 2.4) ** (-1 / 2.4)
            w = .185 * (math.sqrt(max(0, 1 - (v * .996) ** 2.9)) * 1.01 + .01) + off
            return V((w * s * q, lerp(ty - .010, -.628, v) - off * v, .090 + (.180 * math.sqrt(max(0, 1 - (v * .994) ** 3.0)) + off) * c * q))
        plate(b, cap, us=linspace(0, 1, 9), vs=[0, .25, .5, .75, .9, .97, 1], t=.016, trim=.015, sides="T", smooth=50, back=False, rivets=[(.10, .16), (.90, .16), (.32, .12), (.68, .12)], rivet_mat=CU)
        plate(b, lambda u, v: cap(lerp(.03, .97, u), lerp(.52, 1, v), .006), us=linspace(0, 1, 9), vs=[0, .33, .6, .8, .94, 1], t=.010, trim=.011, sides="T", mat=ST, tmat=BR, smooth=50, back=False, inlay=False,
              rivets=[(.14, .22), (.38, .20), (.62, .20), (.86, .22)], rivet_mat=BR)


def shaft_surf():
    """Shaft of the sea boot: the shin of the standard set above, a wider tube round the ankle."""
    hx, hy, _ = SP.hip
    up = F.shin_surf()
    low = body_surf([(1.60, 1.60, .158, .166, .196, hx, hy), (1.25, 1.25, .136, .150, .168, hx, hy), (1.00, 1.00, .130, .150, .158, hx, hy), (.84, .84, .138, .162, .158, hx, hy),
                     (.66, .66, .150, .182, .166, hx, hy)], n=2.3)
    w = pl([(1.30, 1), (1.56, 0)])
    return lambda a, z, off=0.0: up(a, z, off).lerp(low(a, z, off), w(z)) if z < 1.56 else up(a, z, off)


def leg_l(b):
    leg(b, False)


def leg_r(b):
    leg(b, True)


def leg(b, right):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    LM = SP.leg_matrix()
    near_seat(b)
    keep(b, LM @ V((hx, hy, kz)), (1, 0, 0), .15, .5)
    keep(b, (SP.stance, hy, az), (1, 0, 0), .14, .5)
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(LM):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .10), (hx, hy, kz + .06), .115, .088, segs=16, mat=DK)
            Q = body_surf([(3.98, 3.98, .180, .192, .185, hx, hy), (3.72, 3.72, .206, .218, .205, hx, hy), (3.40, 3.40, .194, .206, .194, hx, hy), (3.08, 3.08, .164, .176, .165, hx, hy),
                           (2.88, 2.88, .160, .174, .160, hx, hy)], n=2.3)
            # leather breeches, a plain front plate buckled over them; the coat is open here
            sheet(b, wrap(Q, (-180, 180), 3.88, 2.94, -.004), us=19, vs=6, t=.014, back=False)
            cui = wrap(Q, (-88, 92), [(0, 3.47), (.25, 3.54), (.5, 3.60), (.75, 3.54), (1, 3.47)], [(0, 3.03), (.25, 2.985), (.5, 2.965), (.75, 2.985), (1, 3.03)], ridge(.012, .5, .30, .006))
            plate(b, cui, us=linspace(0, 1, 9), vs=[0, .33, .67, 1], t=.024, trim=.017, smooth=45, back=False, row="TB", pitch=.13, rivet_mat=CU)
            seam(b, cui, [(u, .67) for u in (.05, .25, .5, .75, .95)])
            hit(b, Q, -32, 3.30 if right else 3.24, .170, .095, 68 if right else 40, 0)
            liner(b, Q, (-100, 104), 3.56, 2.98, -.034, us=9, vs=3)
            for z_ in (3.44, 3.28, 3.12):
                HL.rib(b, Q, z_, -86, 60, -.038, w=.054, h=.016, n=6, mat=ST)
            for a, mat, r in ((-40, BR, .013), (-14, GUN, .016)):
                HL.pipe(b, Q, [(a, 3.56), (a * 1.15, 3.30), (a, 3.00)], r, -.022, mat=mat)
            HL.cable(b, Q, [(-66, 3.56), (-58, 3.30), (-68, 3.02)], .014, -.028, n=2, mat=LE)
            strap(b, wrap(Q, (-180, 180), 3.72, 3.6, .012), [(u, 0) for u in linspace(0, 1, 17)], .050, buckle=6)
            QS = wrap(Q, (82, 278), 3.42, 3.12, .012)
            for v in (0, 1):
                strap(b, QS, [(u, v) for u in linspace(0, 1, 9)], .044, buckle=6)
            for s in (-1, 1):
                b.piston((hx + s * .070, hy - .118, 3.06), (hx + s * .070, hy - .108, kz + .06), r=.026, segs=8)
                with b.at(T(hx + s * .100, hy, kz + .10)):
                    b.box((.032, .140, .32), mat=GUN, bevel=.005, taper=(1, .8))
            b.hose([(hx, hy + .115, 3.02), (hx + .01, hy + .170, 2.84), (hx, hy + .140, 2.56)], .023, segs=6, ribs=.14, n=3)
            K2 = body_surf([(3.06, 3.06, .150, .166, .150, hx, hy), (2.66, 2.66, .160, .194, .150, hx, hy)], n=2.3)
            plate(b, wrap(K2, (-88, 88), [(0, 3.02), (.5, 3.06), (1, 3.02)], [(0, 2.84), (.5, 2.86), (1, 2.84)]), us=linspace(0, 1, 7), vs=2, t=.018, mat=GUN, rivets=[(.10, .5), (.90, .5)], rivet_mat=BR, smooth=45)
            # ---- coat: three hinged panels, open in front, split behind the hip
            K = coat_surf()
            hit(b, K, 78, *((2.93, .190, .110, 50, 1) if right else (3.36, .180, .095, 65, 1)), off=.04)
            for name in COAT:
                column(b, K, name, right)
            for a in (24, 76, 118):
                p = K(a, 4.20, -.004)
                strut(b, V((hx + (.06 if a < 100 else .04), hy + (-.06 if a < 60 else .05 if a > 100 else 0), 4.06)), p, .050, .030, mat=GUN, bevel=0)
            if right:                       # coiled line on the front panel, hangs from a carabiner
                p, n = K(33, 4.075, .046), (K(33, 4.075, .2) - K(33, 4.075, 0)).normalized()
                m = aim(p, p + n, up=(0, 0, 1))
                coil(b, m)
                carabiner(b, m @ T(0, .275, .020) @ R("Z", 4), .125)
                q = K(33, 4.345, .060)
                eye(b, aim(q, q + n, up=(0, 0, 1)), .026, .0075, BR, n=8)
                with b.at(aim(K(33, 4.375, .026), K(33, 4.375, .2), up=(0, 0, 1))):
                    b.box((.060, .050, .022), mat=LE, bevel=.004)
        with b.bone("shin.L"):
            shin(b, right)
    with b.at(SP.foot_matrix()):
        boot(b)


def shin(b, right):
    hx, hy, _ = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    for s in (-1, 1):
        joint(b, T(hx + s * .076, hy, kz) @ R("Y", 90 * s), .112, .150, bolts=5 if s > 0 else 0, segs=14)
    b.cyl((hx, hy, kz), (hx, hy, az + .04), .090, .062, segs=14, mat=DK)
    # round knee cop with a lame above and below
    K = body_surf([(2.86, 2.86, .150, .176, .12, hx, hy), (2.64, 2.64, .174, .210, .14, hx, hy), (2.50, 2.50, .182, .222, .15, hx, hy), (2.34, 2.34, .176, .206, .15, hx, hy), (2.16, 2.16, .168, .186, .15, hx, hy)], n=2.15)
    plate(b, wrap(K, (-74, 74), [(0, 2.70), (.5, 2.86), (1, 2.70)], [(0, 2.60), (.5, 2.70), (1, 2.60)], lambda u, v: .004 + .014 * v), us=linspace(0, 1, 7), vs=2, t=.014, trim=.012, sides="LRT", smooth=45)
    dome = lambda u, v: .012 + .052 * math.sin(math.pi * u) ** .9 * math.sin(math.pi * lerp(.14, .90, v))
    cop = wrap(K, (-84, 84), [(0, 2.605), (.2, 2.690), (.5, 2.745), (.8, 2.690), (1, 2.605)], [(0, 2.440), (.2, 2.365), (.5, 2.325), (.8, 2.365), (1, 2.440)], dome)
    plate(b, cop, us=linspace(0, 1, 9), vs=[0, .2, .42, .65, .85, 1], t=.022, trim=.018, smooth=50, rivets=[(.07, .5), (.93, .5)], rivet_mat=CU, rivet_r=.0095)
    # boot: turned-down leather cuff, notched above the trophy of the shin
    B = body_surf([(2.440, 2.440, .184, .198, .196, hx, hy), (2.405, 2.405, .204, .218, .216, hx, hy), (2.300, 2.300, .234, .252, .250, hx, hy), (2.060, 2.060, .276, .302, .298, hx, hy)], n=2.15)
    ua = lambda a: (a + 180) / 360
    low = [(0, 2.120), (ua(-130), 2.150), (ua(-80), 2.155), (ua(-30), 2.100), (ua(0), 2.075), (ua(18), 2.105), (ua(42), 2.262), (ua(90), 2.285), (ua(128), 2.262), (ua(152), 2.150), (1, 2.120)]
    cuff = wrap(B, (-180, 180), 2.440, low)
    us = sorted({0, 1} | {ua(a) for a in (-155, -130, -105, -80, -55, -30, 0, 18, 42, 66, 90, 109, 128, 152)})
    piece = sheet(b, cuff, us=us, vs=[0, .18, .5, .8, 1], t=.014, bevel=.004)
    bleach(piece, lambda p: (2.19 - p.z) / .09)
    for a in range(-170, 180, 22):
        q, n = frame_at(cuff, ua(a), .90)
        stud(b, aim(q, q + n), .0085, BR)
    for a in (-62, 150):                    # pull straps
        strap(b, wrap(B, (a - 9, a + 9), 2.452, 2.20, .012), [(.5, v) for v in (0, .2, .5, .8, 1)], .040)
    # shaft: three lapped plates in front, buckled leather behind
    N = shaft_surf()
    hit(b, N, *((-30, 1.66, .220, .100, 75, 2) if right else (-34, 1.36, .200, .100, 80, 2)))
    hit(b, N, *((30, 1.16, .170, .085, 20, 3) if right else (24, 1.82, .150, .080, 70, 3)))
    liner(b, N, (-106, 254), 2.20, 1.00, -.040, us=13, vs=3)
    for z_ in (1.93, 1.62, 1.30):
        HL.rib(b, N, z_, -92, 132, -.040, w=.052, h=.015, n=7, mat=ST)
    for a, mat, r in ((-44, BR, .012), (34, GUN, .015)):
        HL.pipe(b, N, [(a, 2.03), (a * 1.1, 1.60), (a, 1.08)], r, -.026, mat=mat)
    HL.cable(b, N, [(-14, 2.05), (-22, 1.66), (-12, 1.14)], .013, -.030, n=2, mat=LE)
    un = lambda a: (a + 102) / 242
    us = [un(a) for a in (-102, -76, -50, -25, 0, 25, 52, 80, 108, 140)]
    for z0, z1, o in ((1.130, .705, .002), (1.560, 1.095, .006), (2.300, 1.525, .006)):
        fl = .026 if z1 < .8 else .016
        P = wrap(N, (-102, 140), z0, [(0, z1 + .030), (un(0), z1 - .025), (un(80), z1 + .010), (1, z1 + .030)], lambda u, v, o=o, fl=fl: o + fl * v ** 2 + .012 * tent(u, un(0), .22))
        plate(b, P, us=us, vs=[0, .33, .67, 1] if z0 < 2 else [0, .25, .5, .75, 1], t=.022, trim=.016, sides="LRB", smooth=42, row="B", pitch=.15, rivet_mat=CU, back=z1 < .8)
        if z0 > 2:
            seat_host = host(N, (10, 170), (1.40, 2.24), .010)
            seat(b, F.seat_leg(), pl([(-.24, .112), (-.13, .160), (.13, .166), (.24, .118)]), (.230, .182), (-.255, -.185), fl=.024, dep=.070, tree=seat_host, sag=.002, back=False, t=.012)
    # calf of oiled leather, pale with salt at the ankle; three buckled straps
    calf = sheet(b, wrap(N, (132, 266), 2.28, .86, lambda u, v: .004 + .008 * math.sin(math.pi * u) - .016 * max(0.0, v - .82) / .18), us=8, vs=10, t=.016, back=False)
    bleach(calf, lambda p: (1.22 - p.z) / .36)
    for z_ in (2.02, 1.52, 1.06):
        strap(b, wrap(N, (126, 272), z_, z_ - .1, .020), [(q, 0) for q in linspace(0, 1, 8)], .044, buckle=3)
    plate(b, wrap(N, (134, 264), 1.00, [(0, .735), (.5, .700), (1, .735)], lambda u, v: .010 + .026 * v ** 2), us=linspace(0, 1, 7), vs=[0, .5, 1], t=.020, trim=.016, sides="LRB", smooth=45, row="B", pitch=.12, rivet_mat=CU)
    # chafing strip of bright steel where the line runs over the boot
    for a, z0, z1 in ((-58, 2.00, 1.64),):
        plate(b, wrap(N, (a - 9, a + 9), z0, z1, .016), us=3, vs=3, t=.008, trim=0, mat=ST, back=False, smooth=45, rivets=[(.5, .06), (.5, .5), (.5, .94)], rivet_mat=CU)
    up = V((0, 0, 1))
    if right:                               # brass cleat with a belayed line
        p = N(-10, 1.84, .030)
        with b.at(aim(p, N(-10, 1.84, .2), up=up)):
            with b.at(T(0, 0, .002)):
                b.box((.056, .104, .012), mat=BR, bevel=.003)
            with b.at(T(0, 0, .018)):
                b.box((.022, .042, .030), mat=BR, bevel=0)
            b.tube([(0, -.092, .050), (0, -.050, .038), (0, 0, .034), (0, .050, .038), (0, .092, .050)], [.007, .011, .013, .011, .007], segs=6, mat=BR)
            b.pieces[-1]["smooth"] = 70
            n = 15
            rope(b, [(.027 * math.sin(2 * t) + .004 * t / 6, .064 * math.cos(t), .024 + .030 * abs(math.sin(t)) + .010 * (math.sin(t) > 0) + .0030 * t)
                     for t in (2 * math.pi * k / n for k in range(2 * n + 4))], .0098)
    else:                                   # rigger's knife in a sheath
        for a0, a1, z_ in ((-62, 30, 1.835), (-66, 24, 1.615)):
            strap(b, wrap(N, (a0, a1), z_, z_ - .1, lambda u, v: .022 + .034 * math.sin(math.pi * u) ** 2), [(q, 0) for q in linspace(0, 1, 8)], .030)
        p, q = N(-26, 1.505, .040), N(-9, 2.01, .036)
        with b.at(aim(p, q, up=N(-19, 1.7, .2) - N(-19, 1.7, 0))):
            b.loft([[V((w, d, z)), V((-w * .9, d, z)), V((-w, -d, z)), V((w, -d, z))] for z, w, d in ((0, .008, .006), (.05, .026, .011), (.18, .039, .013), (.37, .041, .014))],
                   mat=LE, bevel=.003, smooth=30)
            b.loft([[V((w, d, z)), V((-w, d, z)), V((-w, -d, z)), V((w, -d, z))] for z, w, d in ((-.006, .011, .009), (.045, .0275, .0135))], mat=BR, bevel=.002, smooth=30)
            b.lathe([(.016, .372), (.027, .374), (.027, .384), (.015, .388), (.0165, .43), (.0145, .47), (.020, .50), (.014, .512), (0, .514)], segs=9, mats=[BR, BR, BR, "oak", "oak", "oak", BR, BR], caps=(False, False), smooth=45)
