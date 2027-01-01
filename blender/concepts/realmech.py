"""Study: the three player mechs as machines that people would build, with Kite inside (docs/concepts/REAL_MECHS.md).

Two blockouts per class. A keeps the outline of today's mech, B starts from the machine. Nothing here is exported to the game.
Every mech is built on the bone names, sockets and trophy mounts of `aegis.rig`; only bone positions differ (`Mech.table`).

usage: blender/run.sh blender/concepts/realmech.py -- out_dir [check] [look:<id>] [klinge|falke|bastion] [silhouettes] [joints]
ids: klinge_A klinge_B falke_A falke_B bastion_A bastion_B
"""
import os
import sys
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import altkit as AK  # noqa: E402
import numpy as np  # noqa: E402
import realpilot as RP  # noqa: E402
from aegis.mech import feather  # noqa: E402
from realkit import *  # noqa: E402,F403
from realkit import (B1, B2, B3, BR, CP, CR, DK, G, GN, IR, IV, LT, MIRROR, OAK, OC, OX, RB, RED, RIG, RV, ST, Build, Hull, M, Matrix, R, S, Slab, T, V, X, Y, Z,  # noqa: E402
                     aim, bearing, bezier, body_surf, bpy, cheek, circle_heads, clevis, cloak, cols, dog, extrude, eye, heads, hinge, hose, lantern, lerp, linspace,
                     louvre, math, bullseye, corner, drum, facet_surf, spring, net, nipple, nozzle, octa, pillow, pl, rail, ram, rung, section, seg, stencil, stripe, wrap)

K_, F_, B_ = RIG.KLINGE, RIG.FALKE, RIG.BASTION


class Mech:
    """Numbers of one blockout."""

    def __init__(self, id, **kw):
        s = self
        s.id, (s.cls, s.key) = id, id.split("_")
        s.bare, s.moved, s.pitch, s.wing = False, {}, 0, None
        s.open, s.facet, s.slabs, s.claws, s.claw_len, s.thick, s.bilge, s.low_core, s.seat_a, s.hose_x, s.arm_seat, s.seat_out = 0, False, False, None, 1.0, 1.0, 0, None, 0, .4, .55, 0
        s.__dict__.update(kw)
        s.k = s.sp.height / 5
        s.mnt = mounts(s)
        t = RIG.bone_table(s.sp, s.mnt)
        for n, (h, e) in s.moved.items():
            for m, f in ((n, 1), (n.replace(".L", ".R").replace("_L", "_R"), -1)):
                if m == n and f < 0:
                    continue
                t[m] = (V((h[0] * f, h[1], h[2])), V((e[0] * f, e[1], e[2])), *t[m][2:])
        d = s.hinge_at
        t["hatch"] = (V(d), V(d) + V((0, -.25, 0)), "spine_upper", V((0, 0, 1)))
        if getattr(s, "canopy", None):
            c = s.canopy_at
            t["canopy"] = (V(c), V(c) + V((0, .25, 0)), "spine_upper", V((0, 0, 1)))
        s.table = t

    def p(s, bone, end=0):
        return V(s.table[bone][end])


def surf_of(q, rows, n):
    """Armour surface of a limb: rolled plates or, for Bastion B, flat ones."""
    return facet_surf([r[:7] for r in rows], .55) if q.facet else body_surf(rows, n=n)


def tube_frame(b, f, zs, a, root, r, off=0.0):
    """Tube frame that holds a plate clear of the limb: a hoop per height, both ends welded to lugs on the side plates."""
    for z in zs:
        pts = [V((-root, 0, z)), f(-a, z, off - r)] + [f(x, z, off - r) for x in linspace(-a * .55, a * .55, 5)] + [f(a, z, off - r), V((root, 0, z))]
        b.tube(pts, r, segs=7, mat=GN)
        b.pieces[-1]["smooth"] = 60
        for sx in (-1, 1):
            b.cyl((sx * root * .96, 0, z), (sx * root * 1.06, 0, z), r * 2.0, segs=8, mat=GN, bevel=0)


def block_plate(b, q, f, a, top, bot, off, keel=0.0, seams=()):
    """Thick plate with chamfered rim on the exposed side only. Rivet row inside the rim, brass only on the lower edge."""
    t = .022 * q.h * q.thick
    o = lambda u, v: off + keel * max(0, 1 - abs(2 * u - 1) * 1.4)
    us = [0, .08, .22, .36, .5, .64, .78, .92, 1]
    sl = Slab(b, wrap(f, a, top, bot, o), us=us, vs=5, t=t, out=f(.5 * (a[0] + a[1]), .5 * (pl(top)(.5) + pl(bot)(.5)), 1) - f(.5 * (a[0] + a[1]), .5 * (pl(top)(.5) + pl(bot)(.5)), 0), bevel=t * .34, smooth=28)
    sl.row("TBLR", r=.011 * q.h ** .5, pitch=.13, inset=t * .34 + .030 * q.h ** .5)
    return sl


# ------------------------------------------------------------------ armour surfaces of the limbs (limb space, z downwards negative)
def thigh_surf(q, L):
    s, n = q.s, q.boxy
    w, d = q.fat
    return surf_of(q, [(-z * L, -z * L, rx * s * w, rf * s * d, rb * s * d, 0, 0, 0) for z, rx, rf, rb in
                       ((1, .175, .19, .17), (.8, .185, .205, .18), (.45, .205, .225, .20), (.15, .21, .22, .20), (-.02, .19, .19, .18))], n)


def shin_surf(q, L):
    s, n = q.s, q.boxy
    w, d = q.fat
    f = q.flare
    return surf_of(q, [(-z * L, -z * L, rx * s * w, rf * s * d, rb * s * d, 0, 0, 0) for z, rx, rf, rb in
                       ((1, .18 * f, .20 * f, .18 * f), (.88, .165 * f, .175 * f, .17), (.66, .158, .165, .175), (.35, .188, .20, .205), (.12, .195, .215, .20), (-.02, .18, .20, .18))], n)


def upper_surf(q, L):
    s = q.sa
    return surf_of(q, [(-z * L, -z * L, rx * s, r * s, r * s) for z, rx, r in ((1, .125, .135), (.7, .15, .155), (.35, .165, .17), (.05, .15, .155))], q.boxy)


def fore_surf(q, L):
    s = q.sa
    return surf_of(q, [(-z * L, -z * L, rx * s, r * s, r * s) for z, rx, r in ((1, .135, .14), (.8, .125, .13), (.45, .155, .16), (.15, .165, .175), (-.08, .145, .155))], q.boxy)


def pauldron_surf(q):
    x, y, z = q.sp.shoulder
    s, (w, d, h) = q.sa, q.pauldron
    x += .05 * s
    return body_surf([(0, z + h * s, .08 * s, .09 * s, .09 * s, x - .06 * s, y), (.20, z + h * .90 * s, .22 * w * s, .25 * d * s, .25 * d * s, x - .03 * s, y), (.50, z + h * .60 * s, .33 * w * s, .36 * d * s, .36 * d * s, x, y),
                      (1, z - .01 * s, .385 * w * s, .40 * d * s, .40 * d * s, x + .02 * s, y), (1.4, z - .24 * s, .375 * w * s, .37 * d * s, .37 * d * s, x + .05 * s, y)], n=max(2.2, q.boxy - .5))


def mounts(q):
    """Trophy seats on the new plates: slot -> (point, normal, up), same bones and parents as today."""
    sp, H = q.sp, q.hull
    A, L = sp.arm_matrix(), sp.leg_matrix()

    def on(f, a, z, M_, off, up=Z):
        e = .5
        n = (f(a + e, z) - f(a - e, z)).cross(f(a, z + .01) - f(a, z - .01))
        c = (f(0, z) + f(180, z)) / 2
        n = (n if n.dot(f(a, z) - c) > 0 else -n).normalized()
        return M_ @ f(a, z, off), (M_.to_3x3() @ n).normalized(), (M_.to_3x3() @ (up - n * up.dot(n))).normalized()
    t = RIG.bone_table(sp)
    U, F, N = (seg(t[n][0], t[n][1]) for n in ("upper_arm.L", "forearm.L", "shin.L"))
    if "shin.L" in q.moved:
        N = seg(*q.moved["shin.L"])
    lu, lf, ln = ((t[n][0] - t[n][1]).length for n in ("upper_arm.L", "forearm.L", "shin.L"))
    if "shin.L" in q.moved:
        ln = (V(q.moved["shin.L"][0]) - V(q.moved["shin.L"][1])).length
    HM = H.frame
    o = .034 * q.k
    mir = lambda m: tuple(V((-a.x, a.y, a.z)) for a in m)
    zt = q.seat_z
    pf = pauldron_surf(q)
    leg_ = on(shin_surf(q, ln), 97 if q.open else 90, (-.42 if not q.open else -.40) * ln, N, o + q.open * .035 * q.s)
    sh = on(pf, 20, .80, Matrix.Identity(4), o + .02 * q.sa)
    if q.slabs:
        x, y, z = sp.shoulder
        n = V((.10, -1, .12)).normalized()
        sh = (V((x + .07 * q.sa, y - .47 * q.sa, z + .05 * q.sa)) + n * (.030 * q.h * q.thick + .030 * q.k), n, (Z - n * n.z).normalized())
    return {"torso": on(H.f, q.seat_a, zt, HM, o + H.t + q.seat_out), "l_shoulder": sh,
            "l_arm": on(upper_surf(q, lu), 90, -q.arm_seat * lu, U, o + q.open * .055 * q.sa), "r_arm": mir(on(fore_surf(q, lf), 90, -.45 * lf, F, o + q.open * .030 * q.sa)), "l_leg": leg_, "r_leg": mir(leg_)}


def seat(b, q, slot):
    """Free trophy pad: a plain machined plate on four studs."""
    p, n, up = q.mnt[slot]
    if slot[0] == "r":
        p, n, up = (V((-a.x, a.y, a.z)) for a in (p, n, up))
    h = .135 * q.k
    m = aim(p, p + n, up=up) @ T(0, 0, -.002)
    with b.at(m @ T(0, 0, -.010 * q.k)):
        b.box((2 * h, 2 * h, .018 * q.k), mat=IV, bevel=.003)
    with b.at(m @ T(0, 0, -.022 * q.k)):
        b.box((2.12 * h, 2.12 * h, .010 * q.k), mat=GN, bevel=.002)
    heads(b, [m @ T(sx * h * .86, sy * h * .86, 0) for sx in (-1, 1) for sy in (-1, 1)], .014 * q.k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.cyl(m @ V((sx * h * .78, sy * h * .78, -.055 * q.k)), m @ V((sx * h * .78, sy * h * .78, -.015 * q.k)), .020 * q.k, segs=8, mat=GN, bevel=0)


# ------------------------------------------------------------------ legs
def leg(b, q, left):
    s = q.s
    H, K, A = q.p("thigh.L"), q.p("shin.L"), q.p("foot.L")
    W, t = .078 * s * q.fat[0], .028 * s
    L1, L2 = (H - K).length, (K - A).length
    M1, M2 = seg(H, K), seg(K, A)
    f1, f2 = thigh_surf(q, L1), shin_surf(q, L2)
    with b.bone("thigh.L"), b.at(M1):
        for sx in (-1, 1):
            x = W if sx > 0 else -W - t
            cheek(b, (x, 0, 0), (x, 0, -L1), .155 * s, .130 * s, .088 * s, t, slot=q.slot)
        for z, y in ((-.36 * L1, .045), (-.36 * L1, -.045), (-.62 * L1, .04), (-.62 * L1, -.04)):
            b.cyl((-W, y * s * 1.45, z), (W, y * s * 1.45, z), .018 * s, segs=8, mat=ST, bevel=0)
            heads(b, [aim((sx * (W + t), y * s * 1.45, z), (sx * 9, y * s * 1.45, z)) for sx in (-1, 1)], max(B2, .018 * s))
        bearing(b, (0, 0, 0), X, .112 * s, 2 * (W + t) + .10 * s)
        clevis(b, (0, .118 * s, -.098 * s), X, (0, .02 * s, -.165 * s), .036 * s, .062 * s)
        b.cyl((-W, .05 * s, -.20 * L1), (W, .05 * s, -.20 * L1), .030 * s, segs=10, mat=ST, bevel=0)
        if q.open:                                                             # B: drum covers outside, plates only in front and outside, on tube frames
            drum(b, (W + t + .075 * s, 0, 0), X, .200 * s, .15 * s)
            drum(b, (W + t + .045 * s, 0, -L1), X, .150 * s, .09 * s, bolts=8)
            if not q.bare:
                off = .045 * s
                tube_frame(b, f1, (-.34 * L1, -.64 * L1), 56, W + t, .017 * s, off - .020 * q.h * q.thick)
                block_plate(b, q, f1, (-60, 60), [(0, -.30 * L1), (.25, -.20 * L1), (.75, -.20 * L1), (1, -.30 * L1)], [(0, -.66 * L1), (.5, -.80 * L1), (1, -.66 * L1)], off, .020 * s)
                block_plate(b, q, f1, (74, 112), [(0, -.38 * L1), (1, -.38 * L1)], [(0, -.72 * L1), (1, -.66 * L1)], off)
                for zz in (-.44, -.60):
                    b.cyl((W + t, .01 * s, zz * L1), f1(92, zz * L1, off - .03), .016 * s, segs=7, mat=GN, bevel=0)
                kp = surf_of(q, [(-z, -z, rx * s, rf * s, .1 * s, 0, 0, 0) for z, rx, rf in ((L1 + .17 * s, .120, .215), (L1, .135, .255), (L1 - .17 * s, .125, .235))], 2.4)
                block_plate(b, q, kp, (-58, 58), [(0, -L1 + .09 * s), (.5, -L1 + .16 * s), (1, -L1 + .09 * s)], [(0, -L1 - .08 * s), (.5, -L1 - .15 * s), (1, -L1 - .08 * s)], 0, .015 * s).wear("B", w=.02 * q.h)
                for sx in (-1, 1):
                    b.cyl((sx * (W + t * .5), 0, -L1), (sx * .115 * s, -.15 * s, -L1), .022 * s, segs=8, mat=GN, bevel=0)
        elif not q.bare:
            top = [(0, -.16 * L1), (.5, -.10 * L1), (1, -.16 * L1)]
            bot = [(0, -.74 * L1), (.5, -.80 * L1), (1, -.74 * L1)]
            sl = Slab(b, wrap(f1, (-98, 82), top, bot), us=17, vs=5, t=.022 * q.h, out=(0, -1, 0), smooth=35)
            sl.row("TB", r=.010, pitch=.12)
            for a, z in ((-70, -.28), (-70, -.60), (55, -.28), (55, -.60)):       # standoffs carry the plate on the cheeks
                p = f1(a, z * L1, -.02 * q.h)
                b.cyl((math.copysign(W + t, p.x), p.y * .55, z * L1), p, .016 * s, segs=6, mat=GN, bevel=0)
            p0, p1 = f1(-99, -.24 * L1), f1(-99, -.66 * L1)                         # hinge inside, latches outside
            hinge(b, p0, p1, (-1, .2, 0), r=.013 * q.h)
            for z in (-.30, -.62):
                m = aim(f1(76, z * L1, 0), f1(76, z * L1, 1))
                with b.at(m @ T(0, 0, .010)):
                    b.box((.085, .040, .016), mat=ST, bevel=.002)
            # knee guard on the pin, over the pinch point of the joint
            kg = body_surf([(-z, -z, rx * s * q.fat[0], rf * s, .1 * s) for z, rx, rf in ((L1 + .17 * s, .145, .200), (L1, .165, .245), (L1 - .17 * s, .155, .225))], n=max(2.4, q.boxy - .4))
            sl = Slab(b, wrap(kg, (-78, 78), [(0, -L1 + .11 * s), (.5, -L1 + .17 * s), (1, -L1 + .11 * s)], [(0, -L1 - .10 * s), (.5, -L1 - .165 * s), (1, -L1 - .10 * s)]), us=13, vs=5, t=.022 * q.h, out=(0, -1, 0), smooth=40)
            sl.row("T", r=.010, pitch=.10)
            sl.wear("B", w=.022 * q.h)
            for sx in (-1, 1):
                b.cyl((sx * (W + t + .03 * s), 0, -L1), (sx * .155 * s * q.fat[0], -.06 * s, -L1), .030 * s, segs=8, mat=GN, bevel=0)
    with b.bone("shin.L"), b.at(M2):
        w = W - .006 * s
        extrude(b, [(.118 * s * math.cos(a), .118 * s * math.sin(a)) for a in linspace(0, math.tau, 19)[:-1]], (0, 0, 0), Y, X, -w, w, GN)
        octa(b, [(-.02 * s, w, -.105 * s, .105 * s), (-.20 * s, w, -.100 * s, .125 * s), (-.38 * L2, w * 1.1, -.088 * s, .105 * s), (-.66 * L2, w * .9, -.070 * s, .080 * s), (-.80 * L2, w * 1.25, -.085 * s, .09 * s), (-.86 * L2, w * 1.25, -.085 * s, .09 * s)])
        bearing(b, (0, 0, 0), X, .098 * s, 2 * (W + t) + .12 * s)
        clevis(b, (0, .205 * s, -.03 * s), X, (0, .09 * s, -.15 * s), .042 * s, .062 * s)
        for sx in (-1, 1):                                                         # ankle fork
            x = .080 * s if sx > 0 else -.080 * s - t
            cheek(b, (x, 0, -.80 * L2), (x, 0, -L2), .075 * s, .085 * s, .07 * s, t, slot=0)
        clevis(b, (0, .150 * s, -.50 * L2), X, (0, .07 * s, -.44 * L2), .032 * s, .048 * s)
        if q.open:
            if not q.bare:
                off = .035 * s
                tube_frame(b, f2, (-.30 * L2, -.72 * L2), 58, W, .016 * s, off - .020 * q.h * q.thick)
                sl = block_plate(b, q, f2, (-62, 62), [(0, -.24 * L2), (.5, -.15 * L2), (1, -.24 * L2)], [(0, -.80 * L2), (.25, -.88 * L2), (.75, -.88 * L2), (1, -.80 * L2)], off, .030 * s)
                sl.wear("B", w=.022 * q.h)
                block_plate(b, q, f2, (78, 118), [(0, -.24 * L2), (1, -.28 * L2)], [(0, -.60 * L2), (1, -.54 * L2)], off)
                for zz in (-.32, -.50):
                    b.cyl((W * .9, .01 * s, zz * L2), f2(96, zz * L2, off - .03), .016 * s, segs=7, mat=GN, bevel=0)
        elif not q.bare:
            top = [(0, -.20 * L2), (.5, -.14 * L2), (1, -.20 * L2)]
            bot = [(0, -.84 * L2), (.5, -.90 * L2), (1, -.84 * L2)]
            for a0, a1 in ((-108, -2), (2, 108)):                                  # two half shells, split in front, hinged behind
                u = lambda c: pl([(x * 2 - (a0 > 0), z) for x, z in c])
                T_, B__ = pl([(-108, top[0][1]), (0, top[1][1]), (108, top[2][1])]), pl([(-108, bot[0][1]), (0, bot[1][1]), (108, bot[2][1])])
                sl = Slab(b, wrap(f2, (a0, a1), [(0, T_(a0)), (1, T_(a1))], [(0, B__(a0)), (1, B__(a1))]), us=11, vs=7, t=.022 * q.h, out=((a0 + a1) / 2, -40, 0), smooth=35)
                sl.row("TB", r=.010, pitch=.11, inset=.038)
                sl.wear("B", w=.024 * q.h)
                e = 110 if a0 > 0 else -110
                hinge(b, f2(e, -.26 * L2), f2(e, -.78 * L2), (e, 60, 0), r=.013 * q.h)
            for z in (-.24, -.50, -.76):
                m = aim(f2(0, z * L2), f2(0, z * L2, 1))
                with b.at(m @ T(0, 0, .012)):
                    b.box((.11, .036, .018), mat=ST, bevel=.002)
            for a, z in ((-60, -.34), (60, -.34), (-60, -.70), (60, -.70)):
                p = f2(a, z * L2, -.02)
                b.cyl((math.copysign(w * .9, p.x), p.y * .4, z * L2), p, .016 * s, segs=6, mat=GN, bevel=0)
    (claw_foot if q.claws else foot)(b, q, A, left)
    if left and not q.bare and q.ladder:
        (rear_ladder if q.canopy else ladder)(b, q, M1, M2, f1, f2, L1, L2)
    q.links += [(f"{n}", a, m @ V(p), c, k @ V(r), rr * s) for n, a, m, p, c, k, r, rr in (
        ("knee", "thigh.L", M1, (0, .05 * s, -.20 * L1), "shin.L", M2, (0, .205 * s, -.03 * s), .036),
        ("hip", "pelvis", Matrix.Identity(4), q.hipram, "thigh.L", M1, (0, .118 * s, -.098 * s), .034),
        ("ankle", "shin.L", M2, (0, .150 * s, -.50 * L2), "foot.L", T(A.x, A.y, 0), (0, .20 * s, A.z - .03 * s), .024))]
    q.hoses += [("pelvis", V(q.hipram) + V((.05 * s, .02, .10 * s)), "thigh.L", M1 @ V((.05 * s, .15 * s, -.34 * L1)), .012 * q.h, .10 * s),
                ("thigh.L", M1 @ V((-.04 * s, .13 * s, -.60 * L1)), "shin.L", M2 @ V((-.045 * s, .13 * s, -.26 * L2)), .012 * q.h, .05 * s)]


def rear_ladder(b, q, M1, M2, f1, f2, L1, L2, more=()):
    """Falke boards from behind: rungs on posts at the outer rear of the left leg, beside the rams and behind the trophy seat."""
    o = V((.80, .60, 0)).normalized()
    a = V((-o.y, o.x, 0))
    top = (M1 @ V((0, 0, 0))).z
    z = q.rung0
    while z < top - .25:
        for bone, M_, f, L in (("shin.L", M2, f2, L2), ("thigh.L", M1, f1, L1), *more):
            A, E = M_ @ V((0, 0, 0)), M_ @ V((0, 0, -L))
            if min(A.z, E.z) + .10 < z < max(A.z, E.z) - .08:
                c = A.lerp(E, (A.z - z) / (A.z - E.z))
                with b.bone(bone), b.at(Matrix.Identity(4)):
                    p = c + o * .255 * q.s
                    rung(b, p, o, across=a, w=.25)
                    for e in (-.10, .10):
                        b.cyl(c + a * e * .4 + o * .05, p + a * e + Z * .065, .014, segs=6, mat=GN, bevel=0)
                        b.pieces[-1]["touch"] = True
                q.steps.append((o, p))
                break
        z += .30


def ladder(b, q, M1, M2, f1, f2, L1, L2):
    """Rungs .30 m apart up the front of the left leg, bright from boots; the knee guard is the landing."""
    Zk, Za = M1 @ V((0, 0, -L1)), M2 @ V((0, 0, -L2))
    z = q.rung0
    while z < min(q.sill - .18, q.p("thigh.L").z + q.beam - q.skirt * q.s - .14):      # above that the hip plate hangs in front
        for bone, M_, f, L in (("shin.L", M2, f2, L2), ("thigh.L", M1, f1, L1)):
            lz = (M_.inverted() @ V((M_ @ V((0, 0, 0))).xy.to_3d() + Z * z)).z
            if -L * .88 < lz < (-.16 if bone == "shin.L" else -.12) * L and not (bone == "thigh.L" and lz < -.80 * L):
                with b.bone(bone):
                    p = M_ @ f(8, lz, .035 * q.s + .012 if q.open else 0)
                    rung(b, p, -Y, w=.27)
                q.steps.append((-Y, p))
                break
        else:                                                              # across the joint the rung sits on the knee guard
            lz = (M1.inverted() @ V((Zk.x, Zk.y, z))).z
            if abs(z - Zk.z) < .24 * q.s:
                with b.bone("thigh.L"):
                    p = M1 @ V((0, -.262 * q.s, lz))
                    rung(b, p, -Y, w=.27)
                q.steps.append((-Y, p))
        z += .30


def claw_foot(b, q, A, left):
    """Foot of variant B: a hub under the ankle and separate claws, each on its own pin with a small ram; they find their own ground."""
    s, az = q.s, A.z
    hoof = q.claws == "hoof"
    F = T(A.x, A.y, 0)
    with b.bone("foot.L"), b.at(F):
        extrude(b, [(.082 * s * math.cos(a), .082 * s * math.sin(a)) for a in linspace(0, math.tau, 17)[:-1]], (0, 0, az), Y, X, -.072 * s, .072 * s, GN)
        drum(b, (.13 * s, 0, az), X, .095 * s, .06 * s, bolts=6)
        drum(b, (-.13 * s, 0, az), -X, .095 * s, .06 * s, bolts=6)
        octa(b, [(.07 * s, .12 * s, -.14 * s, .14 * s), (.11 * s, .145 * s, -.16 * s, .17 * s), (.19 * s, .13 * s, -.14 * s, .15 * s), (az - .04 * s, .070 * s, -.070 * s, .075 * s), (az, .070 * s, -.070 * s, .070 * s)], GN)
        clevis(b, (0, .20 * s, az - .03 * s), X, (0, .10 * s, az - .14 * s), .030 * s, .046 * s)
    rows = ((-24, .60, .105, "toe.L"), (24, .60, .105, "toe.L"), (104, .36, .085, "foot.L"), (-104, .32, .080, "foot.L"), (180, .44, .100, "foot.L")) if hoof else \
           ((-15, .62, .070, "toe.L"), (15, .62, .070, "toe.L"), (128, .36, .065, "foot.L"), (-128, .36, .065, "foot.L"))
    for yaw, ln, wd, bone in rows:
        ln, wd = ln * s * q.claw_len, wd * s
        with b.bone(bone), b.at(F @ R("Z", yaw)):
            r0 = .155 * s
            b.cyl((-wd * .9, -r0, .125 * s), (wd * .9, -r0, .125 * s), .030 * s, segs=10, mat=ST, bevel=0)
            hi = .25 if hoof else .18
            rr = []
            for f_, w, z0, z1 in ((0, .55, .085, .165), (.28, .92, .025, hi * .95), (.55, 1.0, .0, hi), (.88, .95, .0, hi * .62), (1, .70, .0, .05)):
                y = -lerp(r0, ln, f_)
                w, z0, z1 = w * wd, z0 * s, z1 * s
                rr.append([V((-w, y, z0)), V((w, y, z0)), V((w, y, lerp(z0, z1, .62))), V((w * .55, y, z1)), V((-w * .55, y, z1)), V((-w, y, lerp(z0, z1, .62)))])
            b.loft(rr, mat=GN, smooth=20, bevel=.004 * s)
            if not q.bare:                                                      # cover plate on the back of the claw, steel shoe below
                g = []
                for f_, w, z1 in ((.22, .60, hi * .93), (.55, .66, hi + .004), (.86, .62, hi * .66), (.97, .48, .085)):
                    y = -lerp(r0, ln, f_)
                    g.append([V((-w * wd * 1.45, y, z1 * s * .62 + .006 * s)), V((-w * wd * .80, y, z1 * s + .012 * s)), V((w * wd * .80, y, z1 * s + .012 * s)), V((w * wd * 1.45, y, z1 * s * .62 + .006 * s))])
                Slab(b, net(g), us=4, vs=4, t=.016 * q.h * q.thick ** .5, out=(0, -.2, 1), smooth=20, bevel=.004 * q.h).row("T", r=.010, pitch=.10)
            with b.at(T(0, -lerp(r0, ln, .74), .012 * s)):
                b.box((wd * 2.04, (ln - r0) * .56, .030 * s), mat=ST, bevel=.003)
            p0, p1 = V((0, -.10 * s, .30 * s if hoof else .24 * s)), V((0, -lerp(r0, ln, .42), hi * s + .02 * s))
            ram(b, p0, p1, .018 * s, X, (p1 - p0).length * .8)


def foot(b, q, A, left):
    """Foot as a built-up frame: cast ankle post, sole frame on replaceable blocks, hinged toe, heel spur."""
    s, az = q.s, A.z
    w, heel, toe = q.sole
    w, heel, toe = w * s, heel * s, toe * s
    ty = -(toe - .24 * s)
    F = T(A.x, A.y, 0)
    c = .035 * s
    with b.bone("foot.L"), b.at(F):
        extrude(b, [(.082 * s * math.cos(a), .082 * s * math.sin(a)) for a in linspace(0, math.tau, 17)[:-1]], (0, 0, az), Y, X, -.072 * s, .072 * s, GN)
        bearing(b, (0, 0, az), X, .070 * s, .30 * s)
        octa(b, [(.085 * s, w * .78, -.26 * s, .24 * s), (.16 * s, w * .66, -.17 * s, .19 * s), (az - .05 * s, .070 * s, -.070 * s, .075 * s), (az, .070 * s, -.070 * s, .070 * s)], GN)
        o = [(-w, ty), (-w, heel * .55), (-w * .62, heel), (w * .62, heel), (w, heel * .55), (w, ty)]
        extrude(b, o, (0, 0, 0), X, Z, c, .095 * s, GN)
        for y0, y1 in ((heel * .92, heel * .36), (heel * .28, -.14 * s), (-.20 * s, ty + .02 * s)):       # wooden blocks between steel bars: grip, spare part, quiet on stone
            with b.at(T(0, (y0 + y1) / 2, c / 2 + .001)):
                b.box((w * 1.86, abs(y0 - y1), c), mat=OAK, bevel=.004)
        for sx in (-1, 1):
            heads(b, [aim((sx * w, y, .065 * s), (sx * 9, y, .065 * s)) for y in linspace(ty + .05 * s, heel * .5, 6)], max(B2, .012 * s))
        clevis(b, (0, .20 * s, az - .03 * s), X, (0, .10 * s, az - .14 * s), .030 * s, .046 * s)
        for sx in (-1, 1):                                                     # jacking point with its arrow
            with b.at(T(sx * w * 1.12, .02 * s, .105 * s)):
                b.box((w * .34, .12 * s, .05 * s), mat=ST, bevel=.004)
        eye(b, (0, heel * .97, .11 * s), (0, 1, .5), r=.040 * q.h)
        if not q.bare:
            rows = [[(-w * .50, -.075 * s, az * .88), (0, -.115 * s, az * .93), (w * .50, -.075 * s, az * .88)],
                    [(-w * .86, -.19 * s, az * .58), (0, -.25 * s, az * .66), (w * .86, -.19 * s, az * .58)],
                    [(-w * 1.02, ty + .05 * s, .13 * s), (0, ty + .02 * s, .22 * s), (w * 1.02, ty + .05 * s, .13 * s)]]
            for sx in (1,):
                sl = Slab(b, net([[V(p) for p in r] for r in rows], True), us=9, vs=7, t=.020 * q.h, out=(0, -1, 1), smooth=50)
                sl.row("TB", r=.010, pitch=.10)
            for sx in (-1, 1):
                rr = [[(sx * w * .55, .02 * s, az * .80), (sx * w * .50, .14 * s, az * .70)], [(sx * w * .98, -.10 * s, .24 * s), (sx * w * .92, .20 * s, .24 * s)], [(sx * w * 1.04, -.16 * s, .115 * s), (sx * w * 1.02, .24 * s, .115 * s)]]
                Slab(b, net([[V(p) for p in r] for r in rr]), us=4, vs=5, t=.018 * q.h, out=(sx, 0, .3), smooth=40).row("TB", r=.010, pitch=.10)
    with b.bone("toe.L"), b.at(F):
        b.cyl((-w * 1.0, ty - .012 * s, .070 * s), (w * 1.0, ty - .012 * s, .070 * s), .030 * s, segs=10, mat=ST, bevel=0)
        o = [(-w * .98, ty - .03 * s), (w * .98, ty - .03 * s), (w * .80, -toe * .93), (w * .45, -toe), (-w * .45, -toe), (-w * .80, -toe * .93)]
        extrude(b, o, (0, 0, 0), X, Z, c, .080 * s, GN)
        extrude(b, [(x * .96, y) for x, y in o], (0, 0, 0), X, Z, 0, c, OAK)
        rows = [[(-w * .96, ty - .03 * s, .095 * s), (0, ty - .03 * s, .19 * s), (w * .96, ty - .03 * s, .095 * s)], [(-w * .74, -toe * .95, .085 * s), (0, -toe * 1.0, .105 * s), (w * .74, -toe * .95, .085 * s)]]
        Slab(b, net([[V(p) for p in r] for r in rows], True), us=7, vs=3, t=.018 * q.h, mat=IV, out=(0, -.3, 1), smooth=50).row("TB", r=.010, pitch=.10)
        for x in (-.55, 0, .55):                                               # steel spurs under the toe: the only part that may dig in
            with b.at(T(x * w, -toe * .97, .03 * s) @ R("X", 20)):
                b.box((w * .24, .07 * s, .055 * s), mat=ST, bevel=.004, taper=(.8, .5))


def claw_leg(b, q, left):
    """Falke B: bird leg. Thigh and shank as with the others, a long instep (bone foot) and a flat three-toed foot (bone toe)."""
    s = q.s
    bare, q.bare = q.bare, q.bare
    H, K, A, E = q.p("thigh.L"), q.p("shin.L"), q.p("foot.L"), q.p("toe.L")
    fo, globals()["foot"] = globals()["foot"], lambda *a: None
    lad, q.ladder = q.ladder, False
    try:
        leg(b, q, left)
    finally:
        globals()["foot"] = fo
        q.ladder = lad
    q.links.pop()                                                              # the ankle ram of the flat foot
    M3 = seg(A, E)
    L3 = (A - E).length
    W = .070 * s
    with b.bone("foot.L"), b.at(M3):
        extrude(b, [(.082 * s * math.cos(a), .082 * s * math.sin(a)) for a in linspace(0, math.tau, 17)[:-1]], (0, 0, 0), Y, X, -W, W, GN)
        bearing(b, (0, 0, 0), X, .072 * s, .30 * s)
        octa(b, [(-.02 * s, W, -.075 * s, .075 * s), (-.30 * L3, W * .95, -.075 * s, .085 * s), (-.80 * L3, W * .8, -.06 * s, .06 * s), (-L3, W * 1.05, -.07 * s, .07 * s)])
        clevis(b, (0, .165 * s, .02 * s), X, (0, .07 * s, -.08 * s), .032 * s, .048 * s)
        fs = body_surf([(-z * L3, -z * L3, rx * s, rf * s, rb * s) for z, rx, rf, rb in ((1, .125, .125, .12), (.6, .115, .12, .12), (.1, .135, .15, .13))], n=q.boxy)
        if not q.bare:
            Slab(b, wrap(fs, (-95, 95), [(0, -.16 * L3), (.5, -.08 * L3), (1, -.16 * L3)], [(0, -.80 * L3), (.5, -.88 * L3), (1, -.80 * L3)]), us=13, vs=5, t=.02, out=(0, -1, 0)).row("TBLR", r=.010, pitch=.11)
            for a in (-60, 60):
                p = fs(a, -.45 * L3)
                b.cyl((math.copysign(W * .8, p.x), 0, -.45 * L3), p, .016, segs=6, mat=GN, bevel=0)
    with b.bone("toe.L"), b.at(T(E.x, E.y, 0)):
        bearing(b, (0, 0, E.z), X, .070 * s, .32 * s)
        octa(b, [(.05 * s, .20 * s, -.17 * s, .17 * s), (.10 * s, .18 * s, -.15 * s, .15 * s), (E.z * .8, .10 * s, -.075 * s, .075 * s), (E.z + .03 * s, .095 * s, -.06 * s, .06 * s)])
        for yaw, ln, wd in ((0, .62, .075), (-32, .54, .07), (32, .54, .07), (180, .46, .075)):       # three toes and a heel: footprint without weight
            with b.at(R("Z", yaw)):
                octa(b, [(0, 0, 0, 0)] and [(.0, wd * s, -ln * s, -.02 * s), (.05 * s, wd * s, -ln * s, -.02 * s), (.115 * s, wd * .7 * s, -ln * .72 * s, -.02 * s)], GN)
                with b.at(T(0, -ln * .52 * s, .0)):
                    b.box((wd * 2.15 * s, ln * .8 * s, .05 * s), mat=OAK, bevel=.004)
                Slab(b, net([[V((-wd * s, -.10 * s, .10 * s)), V((0, -.10 * s, .165 * s)), V((wd * s, -.10 * s, .10 * s))], [V((-wd * .8 * s, -ln * .93 * s, .062 * s)), V((0, -ln * .95 * s, .095 * s)), V((wd * .8 * s, -ln * .93 * s, .062 * s))]], True),
                     us=5, vs=3, t=.016, out=(0, 0, 1), smooth=50)
                with b.at(T(0, -ln * s, .035 * s) @ R("X", 25)):
                    b.box((wd * 1.1 * s, .10 * s, .05 * s), mat=ST, bevel=.004, taper=(.6, .4))
    M2 = seg(K, A)
    L2 = (K - A).length
    q.links.append(("hock", "shin.L", M2 @ V((0, .150 * s, -.50 * L2)), "foot.L", M3 @ V((0, .165 * s, .02 * s)), .028 * s))
    if left and q.ladder and not q.bare:
        M1, L1 = seg(H, K), (H - K).length
        rear_ladder(b, q, M1, M2, None, None, L1, L2, more=(("foot.L", M3, None, L3),))


# ------------------------------------------------------------------ arms
def shoulder(b, q, left):
    x, y, z = q.sp.shoulder
    s = q.sa
    H = q.hull
    zi = (H.frame.inverted() @ V((x, y, z))).z
    x0 = min(H.f(a, zi).x for a in (88, 92)) if H.frame == Matrix.Identity(4) else q.side_x
    with b.at(aim((x0 - .03 * s, y, z), (x, y, z))):
        d = x - x0 + .03 * s
        b.lathe([(0, 0), (.235 * s, 0), (.235 * s, .050 * s), (.185 * s, .060 * s), (.165 * s, max(.08 * s, d - .20 * s)), (.175 * s, max(.09 * s, d - .17 * s)), (.175 * s, max(.10 * s, d - .13 * s)), (0, max(.10 * s, d - .13 * s))], segs=24,
                mats=[GN, GN, ST, GN, GN, BR, ST], caps=(False, False), smooth=35)
        circle_heads(b, T(0, 0, .050 * s), .210 * s, 12, max(B2, .016 * s))
    # worm box with the square for the hand crank: the arm can be parked without power
    c = V((x0 + .11 * s, y + .05 * s, z + .195 * s))
    b.cyl(c - Y * .17 * s, c + Y * .17 * s, .058 * s, segs=12, mat=GN, bevel=0)
    for e in (-1, 1):
        b.cyl(c + Y * e * .17 * s, c + Y * e * .185 * s, .070 * s, segs=12, mat=GN, bevel=0)
    with b.at(T(*(c - Y * .215 * s))):
        b.box((.030 * s, .05 * s, .030 * s), mat=ST, bevel=.002)
    if q.open:                                                                 # wide slewing ring, toothed, with its bolts in sight; hoses hang free
        rr = .315 * s
        xr = x0 + .05 * s
        Fi = H.frame.inverted()
        foot_, ring_ = [], []
        for a in linspace(0, 360, 41)[:-1]:                                    # riveted collar from the hull plates to the ring
            c, d_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            w0 = Fi @ V((0, y + rr * 1.16 * c, z + rr * 1.16 * d_))
            foot_.append(V((H.side_x(w0.y, w0.z) + H.t * .2, y + rr * 1.16 * c, z + rr * 1.16 * d_)))
            ring_.append(V((xr, y + rr * 1.04 * c, z + rr * 1.04 * d_)))
        b.loft([foot_, [p + X * .03 * s for p in foot_], [p - X * .02 * s for p in ring_], ring_, [V((xr, y, z)) + (p - V((xr, y, z))) * .5 for p in ring_]], mats=[GN, IV, GN, GN], caps=(False, False), smooth=30)
        with b.at(aim((xr - .005, y, z), (x + 9, y, z))):
            b.lathe([(rr * .60, 0), (rr * 1.05, 0), (rr * 1.05, .035 * s), (rr, .045 * s), (rr, .085 * s), (rr * .84, .095 * s), (rr * .80, .085 * s), (rr * .60, .085 * s)], segs=40, mats=[GN, GN, GN, ST, ST, BR, GN], caps=(False, False), smooth=30)
            circle_heads(b, T(0, 0, .092 * s), rr * .92, 20, max(B1, .012 * s))
            for i in range(40):
                with b.at(R("Z", 9 * i) @ T(rr * 1.01, 0, .065 * s)):
                    b.box((.022 * s, rr * .085, .036 * s), mat=ST, bevel=0)
    if q.bare:
        return
    if q.slabs:
        slab_shoulder(b, q, left, x0)
        return
    P = pauldron_surf(q)
    th = .022 * q.h
    a0, a1 = q.pauldron_arc
    rows = ((.12, .64, .034), (.58, 1.04, .014), (.98, 1.42, -.006))[:q.lames]
    if q.lames == 1:                                                           # B: one large shell, thick rim, open below and towards the body
        rows = ()
        sl = Slab(b, wrap(P, (a0, a1), .10, [(0, .92), (.16, 1.12), (.5, 1.34), (.84, 1.12), (1, .92)]), us=23, vs=8, t=th * q.thick, out=P(90, .9) - V((x, y, z - .3 * s)), smooth=40, bevel=th * q.thick * .34)
        sl.row("TBLR", r=.011, pitch=.14, inset=.045)
        sl.wear("B", w=.024 * q.h)
        band = Slab(b, wrap(P, (a0 + 1, a1 - 1), .60, .72, .010), us=23, vs=2, t=.009, out=P(90, .9) - V((x, y, z - .3 * s)), smooth=40, back=IV)
        for k_ in (.20, .80):                                                  # butt strap over the seam of the two rolled plates
            heads(b, [band.place(u, k_) for u in linspace(.02, .98, 22)], .009, GN, True)
        for v_ in (.62, 1.0):
            b.tube([P(a, v_, -th * q.thick - .018 * s) for a in linspace(a0 + 8, a1 - 8, 11)], .017 * s, segs=7, mat=GN)
            b.pieces[-1]["smooth"] = 60
        for a in (a0 + 12, 90, a1 - 12):
            b.tube([P(a, .30, -th * q.thick - .018 * s), P(a, .62, -th * q.thick - .018 * s), P(a, 1.0, -th * q.thick - .018 * s)], .017 * s, segs=7, mat=GN)
    for i, (v0, v1, off) in enumerate(rows):
        e = .05 * (i == len(rows) - 1)
        sl = Slab(b, wrap(P, (a0, a1), v0, [(0, v1 - e), (.5, v1 + e), (1, v1 - e)], off * s), us=19, vs=5, t=th, out=P(90, .9) - V((x, y, z - .3 * s)), smooth=40)
        sl.row("T", r=.011, pitch=.13)
        sl.row("B", r=.011, pitch=.13, inset=.045 * q.h)
        sl.wear("B", w=.026 * q.h)
    for a in (20, 90, 160):                                                   # struts from the bearing housing to the plate
        p = P(a, .50, -.02 * s)
        b.cyl((lerp(x0, x, .55), y + (p.y - y) * .35, z + .12 * s), p, .020 * s, segs=8, mat=GN, bevel=0)
    hinge(b, P(35, .20, .05 * s), P(145, .20, .05 * s), (0, 0, 1), r=.014 * q.h, n=7)   # the lames fold up for greasing
    for a in (52, 128):
        p = P(a, .55, .04 * s)
        b.cyl(p, P(a, .55, .065 * s), .020 * q.h, segs=8, mat=ST, bevel=0)
    eye(b, P(90, .16, .045 * s), (.15, 0, 1), across=Y, r=.050 * q.h)
    if left:
        seat(b, q, "l_shoulder")
        if q.wing is None:
            num = {"klinge": "5", "falke": "7", "bastion": "9"}[q.cls]
            pa = lambda px, py: (P(96 + px / (.36 * s) * 57, .78 - py / (.62 * s), .012 * s + .004), (P(96 + px / (.36 * s) * 57, .78, 1) - P(96 + px / (.36 * s) * 57, .78, 0)))
            stencil(b, num, lambda px, py: pa(px, py), .22 * s, IR, t=.008 * s)


def slab_shoulder(b, q, left, x0):
    """Bastion B: flat armour slabs on a tube frame, a hand's breadth off the shoulder. Each comes off with four pins."""
    x, y, z = q.sp.shoulder
    s, h = q.sa, q.h
    th = .030 * h * q.thick
    hw, hh = .46 * s, .33 * s
    c = .12 * s
    oct_ = lambda w, k: [(-w + c, -k), (w - c, -k), (w, -k + c), (w, k - c), (w - c, k), (-w + c, k), (-w, k - c), (-w, -k + c)]
    nb = V((x + .02 * s, y, z + .05 * s))
    for o, n, w, k, up in ((V((x + .40 * s, y, z + .11 * s)), V((1, 0, .22)), hw, hh, Y), (V((x + .09 * s, y, z + .43 * s)), V((.18, 0, 1)), hw * .92, .29 * s, Y), (V((x + .07 * s, y - .47 * s, z + .05 * s)), V((.10, -1, .12)), .27 * s, .33 * s, X)):
        extrude(b, oct_(w, k), o, up if up == Y else X, n, 0, th, IV, bevel=th * .30)
        m = cols(up if up == Y else X, n, o)
        nn = m.to_3x3() @ Z
        heads(b, [m @ T(u * (w - .07 * s), v * (k - .07 * s), th) for u, v in ((-1, .45), (-1, -.45), (1, .45), (1, -.45), (-.45, 1), (.45, 1), (-.45, -1), (.45, -1))], B3)
        for u, v in ((-.62, .55), (-.62, -.55), (.62, .55), (.62, -.55)):       # tube frame behind the slab, its corners run back to the ring
            p = m @ V((u * w, v * k, -.05 * s))
            b.cyl(p, p + nn * .05 * s, .026 * s, segs=8, mat=GN, bevel=0)
            b.cyl(p, V((lerp(x0 + .10 * s, p.x, .25), lerp(y, p.y, .55), lerp(z, p.z, .45))), .020 * s, segs=8, mat=GN, bevel=0)
        for a, e in (((-.62, .55), (.62, .55)), ((-.62, -.55), (.62, -.55)), ((-.62, .55), (-.62, -.55)), ((.62, .55), (.62, -.55)), ((-.62, .55), (.62, -.55))):
            b.cyl(m @ V((a[0] * w, a[1] * k, -.05 * s)), m @ V((e[0] * w, e[1] * k, -.05 * s)), .019 * s, segs=8, mat=GN, bevel=0)
    eye(b, V((x + .10 * s, y, z + .43 * s + th)), (.18, 0, 1), across=Y, r=.050 * h)
    if left:
        seat(b, q, "l_shoulder")


def arm(b, q, left):
    s = q.sa
    S_, E, W_ = q.p("upper_arm.L"), q.p("forearm.L"), q.p("hand.L")
    L1, L2 = (S_ - E).length, (E - W_).length
    M1, M2 = seg(S_, E), seg(E, W_)
    f1, f2 = upper_surf(q, L1), fore_surf(q, L2)
    W, t = .058 * s, .024 * s
    x, y, z = q.sp.shoulder
    with b.bone("upper_arm.L"):
        bearing(b, S_, Y, .105 * s, .32 * s)                                   # cross pin: arm away from the body
        b.cyl(S_ - X * .125 * s, S_ - X * .02 * s, .150 * s, .12 * s, segs=20, mat=GN, bevel=0)
        with b.at(M1):
            octa(b, [(.02 * s, .085 * s, -.085 * s, .085 * s), (-.14 * s, .090 * s, -.09 * s, .095 * s), (-.55 * L1, .072 * s, -.075 * s, .080 * s), (-.74 * L1, .078 * s, -.080 * s, .085 * s), (-.78 * L1, .078 * s, -.080 * s, .085 * s)])
            for sx in (-1, 1):
                cheek(b, ((W if sx > 0 else -W - t), 0, -.70 * L1), ((W if sx > 0 else -W - t), 0, -L1), .085 * s, .100 * s, .078 * s, t, slot=0)
            clevis(b, (0, .145 * s, -.26 * L1), X, (0, .07 * s, -.20 * L1), .034 * s, .05 * s)
            bearing(b, (0, 0, -L1), X, .080 * s, 2 * (W + t) + .09 * s)
            if q.open:
                drum(b, (W + t + .035 * s, 0, -L1), X, .115 * s, .07 * s, bolts=8)
                for y_ in (-.085, 0, .085):                                     # bundle of lifting rams from the shoulder disc to the arm
                    p, r_ = (.105 * s, y_ * 1.3 * s, .02 * s), (.088 * s, y_ * s, -.46 * L1)
                    clevis(b, r_, Y, (.03 * s, y_ * s, -.50 * L1), .024 * s, .034 * s)
                    ram(b, p, r_, .024 * s, Y, .30 * L1)
                if not q.bare:
                    off = .055 * s
                    block_plate(b, q, f1, (28, 152), [(0, -.46 * L1), (.5, -.40 * L1), (1, -.46 * L1)], [(0, -.76 * L1), (.5, -.84 * L1), (1, -.76 * L1)], off)
                    for a, zz in ((45, -.54), (135, -.54), (90, -.72)):
                        p = f1(a, zz * L1, off - .03)
                        b.cyl((.05 * s, p.y * .5, zz * L1), p, .014 * s, segs=6, mat=GN, bevel=0)
            elif not q.bare:
                sl = Slab(b, wrap(f1, (8, 172), [(0, -.22 * L1), (.5, -.16 * L1), (1, -.22 * L1)], [(0, -.72 * L1), (.5, -.80 * L1), (1, -.72 * L1)]), us=13, vs=4, t=.020 * q.h, out=(1, 0, 0))
                sl.row("TB", r=.010, pitch=.10)
                for a, zz in ((40, -.34), (140, -.34), (90, -.62)):
                    p = f1(a, zz * L1, -.02)
                    b.cyl((.05 * s, p.y * .5, zz * L1), p, .014 * s, segs=6, mat=GN, bevel=0)
    with b.bone("forearm.L"), b.at(M2):
        w = W - .005 * s
        extrude(b, [(.095 * s * math.cos(a), .095 * s * math.sin(a)) for a in linspace(0, math.tau, 17)[:-1]], (0, 0, 0), Y, X, -w, w, GN)
        octa(b, [(-.02 * s, w, -.085 * s, .09 * s), (-.20 * s, w * 1.2, -.085 * s, .10 * s), (-.60 * L2, w * 1.2, -.075 * s, .08 * s), (-.92 * L2, w * 1.3, -.08 * s, .08 * s)])
        clevis(b, (0, .165 * s, .03 * s), X, (0, .08 * s, -.08 * s), .034 * s, .05 * s)
        with b.at(T(0, 0, -.97 * L2)):                                         # slewing ring of the wrist
            b.lathe([(0, -.05 * s), (.105 * s, -.05 * s), (.105 * s, -.015 * s), (.118 * s, -.015 * s), (.118 * s, .02 * s), (.10 * s, .05 * s), (0, .05 * s)], segs=20, mats=[GN, ST, BR, GN, GN, GN], caps=(False, False))
            circle_heads(b, R("X", 180) @ T(0, 0, .05 * s), .085 * s, 8, B1)
        if q.open:
            if not q.bare:
                off = .030 * s
                f3 = lambda a, z, o=0: f2(a + 60, z, o)
                for zz in (-.30, -.74):
                    b.tube([V((-.02 * s, -w, zz * L2))] + [f2(a, zz * L2, off - .02 * q.h * q.thick - .016 * s) for a in linspace(-20, 140, 7)] + [V((-.02 * s, w, zz * L2))], .014 * s, segs=7, mat=GN)
                    b.pieces[-1]["smooth"] = 60
                sl = block_plate(b, q, f2, (-28, 148), [(0, -.16 * L2), (.5, -.03 * L2), (1, -.16 * L2)], [(0, -.84 * L2), (.5, -.94 * L2), (1, -.84 * L2)], off, .012 * s)
                sl.wear("B", w=.022 * q.h)
        elif not q.bare:
            for a0, a1 in ((-88, 88), (92, 268)):                              # gauntlet in two half shells, hinge outside, latches inside
                T_ = [(0, -.10 * L2), (.5, (-.02 if a0 < 0 else -.16) * L2), (1, -.10 * L2)]
                sl = Slab(b, wrap(f2, (a0, a1), T_, -.90 * L2), us=15, vs=6, t=.020 * q.h, out=(0, -1 if a0 < 0 else 1, 0))
                sl.row("TB", r=.010, pitch=.10, inset=.036)
                sl.wear("B", w=.022 * q.h)
            hinge(b, f2(90, -.20 * L2, .004), f2(90, -.84 * L2, .004), X, r=.012 * q.h)
            for a, zz in ((45, -.3), (-45, -.3), (135, -.3), (-135, -.3), (45, -.8), (-45, -.8), (135, -.8), (-135, -.8)):
                p = f2(a, zz * L2, -.02)
                b.cyl((math.copysign(w, p.x), p.y * .5, zz * L2), p, .014 * s, segs=6, mat=GN, bevel=0)
    hand(b, q, W_, left)
    if not q.bare:
        with b.bone("upper_arm.L" if left else "forearm.L"):
            seat(b, q, "l_arm" if left else "r_arm")
    q.links.append(("elbow", "upper_arm.L", M1 @ V((0, .145 * s, -.26 * L1)), "forearm.L", M2 @ V((0, .165 * s, .03 * s)), .030 * s))
    if q.open:                                                                 # hose bundle over the shoulder, long enough for a raised arm
        x0 = q.hose_x
        for i, y_ in enumerate((-.16, -.08, .10, .18)):
            q.hoses.append(("spine_upper", V((x0, y + y_ * s, z + (.24 - .03 * (i % 2)) * s)), "upper_arm.L", M1 @ V((.03 * s, y_ * .7 * s, -.40 * L1)), .014 * q.h ** .6, .05 * s))
        q.hoses.append(("upper_arm.L", M1 @ V((-.06 * s, .08 * s, -.50 * L1)), "forearm.L", M2 @ V((-.06 * s, .08 * s, -.26 * L2)), .013 * q.h ** .6, .06 * s))
    q.hoses.append(("upper_arm.L", M1 @ V((.05 * s, .10 * s, -.55 * L1)), "forearm.L", M2 @ V((.05 * s, .10 * s, -.22 * L2)), .011 * q.h, .03 * s))


def hand(b, q, W_, left):
    """Gripper: cast palm, two broad fingers and a thumb of two links each with leather linings; closes on a shaft of fixed size."""
    s = q.sa
    g = -q.sp.weapon[2] if q.sp.weapon[2] else .25
    M3 = seg(W_, q.p("hand.L", 1))
    rg = q.grip
    with b.bone("hand.L"), b.at(M3):
        octa(b, [(-g + rg * .9, .060 * s, -.105 * s, .105 * s), (-.05 * s - .02, .085 * s, -.10 * s, .10 * s), (-.05 * s, .085 * s, -.085 * s, .085 * s)], GN, cut=.25)
        for y, a_end, side in ((-.060 * s, -150, 1), (.060 * s, -150, 1), (0, 20, -1)):
            wd = (.095 if side > 0 else .085) * s
            a0, a1 = (62, -a_end - 300) if side > 0 else (118, 262)
            a = [(75, -20), (-24, -118)] if side > 0 else [(105, 185), (189, 245)]
            for i, (p, e) in enumerate(a):
                r0, r1 = rg + .012 * s + (0 if side > 0 else .002), rg + (.060 - .010 * i) * s
                pts = [(r1 * math.cos(math.radians(c)), r1 * math.sin(math.radians(c))) for c in linspace(p, e, 7)] + [(r0 * math.cos(math.radians(c)), r0 * math.sin(math.radians(c))) for c in linspace(e, p, 7)]
                extrude(b, pts, (0, y, -g), X, -Y, -wd / 2, wd / 2, GN)
                pts = [(r0 * math.cos(math.radians(c)), r0 * math.sin(math.radians(c))) for c in linspace(p, e, 6)] + [((r0 - .011 * s) * math.cos(math.radians(c)), (r0 - .011 * s) * math.sin(math.radians(c))) for c in linspace(e, p, 6)]
                extrude(b, pts, (0, y, -g), X, -Y, -wd * .42, wd * .42, LT)
                c = math.radians(p)
                pin = V((math.cos(c) * (r0 + r1) / 2, y, -g + math.sin(c) * (r0 + r1) / 2))
                b.cyl(pin - Y * wd * .58, pin + Y * wd * .58, .020 * s, segs=8, mat=ST, bevel=0)
        if not q.bare:                                                         # back plate over the links
            Slab(b, lambda u, v: V((.100 * s + .02 * s * math.sin(math.pi * v), lerp(-.11, .11, u) * s, lerp(-.03 * s, -g + .01 * s, v))), us=3, vs=5, t=.016 * q.h, out=X).row("TB", r=.009, pitch=.08)


# ------------------------------------------------------------------ pelvis, waist, skirt
def pelvis(b, q):
    s, sp = q.s, q.sp
    H = q.p("thigh.L")
    W = .078 * s * q.fat[0]
    zb = H.z + q.beam
    with b.bone("pelvis"):
        rows = [(-H.x - W, .075 * s, -.11 * s, .11 * s), (-H.x + W * .8, .095 * s, -.14 * s, .15 * s), (-H.x * .3, .105 * s, -.17 * s, .19 * s), (H.x * .3, .105 * s, -.17 * s, .19 * s), (H.x - W * .8, .095 * s, -.14 * s, .15 * s), (H.x + W, .075 * s, -.11 * s, .11 * s)]
        if not q.yoke:
            with b.at(Matrix(((0, 0, 1, 0), (0, 1, 0, H.y), (-1, 0, 0, zb), (0, 0, 0, 1)))):
                octa(b, rows, GN, cut=.25)
        for sx in (-1, 1):
            h = V((sx * H.x, H.y, H.z))
            pillow(b, h, X, -Z, .118 * s, 2 * W - .012 * s)
            if q.open:
                drum(b, h - X * sx * (W + .028 * s + .065 * s), -X * sx, .185 * s, .13 * s, cover=False)
            p = V((sx * q.hipram[0], q.hipram[1], q.hipram[2]))
            clevis(b, p, X, (p.x, H.y + .10 * s, zb - .02 * s), .050 * s, .062 * s, t=.024 * s)
            if not q.yoke:                                                     # lifting trunnion for the transport cradle
                b.cyl((sx * H.x * .55, H.y - .15 * s, zb), (sx * H.x * .55, H.y - .25 * s, zb), .040 * s, segs=12, mat=ST, bevel=0)
                b.cyl((sx * H.x * .55, H.y - .25 * s, zb), (sx * H.x * .55, H.y - .265 * s, zb), .055 * s, segs=12, mat=GN, bevel=0)
    q.waist(b, q, zb)
    if not q.bare:
        skirt(b, q, zb)


def ring_waist(b, q, zb):
    """Slewing ring as on a crane: fixed race with teeth on the pelvis, moving race under the hull, worm box behind."""
    s, r = q.s, q.ring_r
    z1 = q.hull.z0
    cy = q.ring_y
    F = q.hull.frame
    zl = zb + .02 * s
    if F != Matrix.Identity(4):
        zl = z1 - .20
        with b.bone("pelvis"):
            b.cyl((0, q.p("thigh.L").y, zb), F @ V((0, cy, zl + .03)), .16 * s, r * .60, segs=20, mat=GN, bevel=0)
    with b.bone("pelvis"), b.at(F @ T(0, cy, 0)):
        b.lathe([(r * .55, zl), (r * .95, z1 - .115 * q.h), (r * 1.10, z1 - .10 * q.h), (r * 1.10, z1 - .055 * q.h), (r * .80, z1 - .055 * q.h)], segs=36, mats=[GN, GN, ST, ST], caps=(True, True), smooth=30)
        n = 44
        for i in range(n):
            with b.at(R("Z", 360 * i / n) @ T(r * 1.115, 0, z1 - .078 * q.h)):
                b.box((.030 * q.h, math.tau * r * 1.1 / n * .5, .044 * q.h), mat=ST, bevel=0)
        b.cyl((-.11 * s, r * 1.10 + .05 * s, z1 - .078 * q.h), (.11 * s, r * 1.10 + .05 * s, z1 - .078 * q.h), .050 * s, segs=12, mat=GN, bevel=0)
        b.cyl((-.16 * s, r * 1.10 + .05 * s, z1 - .078 * q.h), (.16 * s, r * 1.10 + .05 * s, z1 - .078 * q.h), .018 * s, segs=6, mat=ST, bevel=0)
    with b.bone("spine_lower"), b.at(F @ T(0, cy, 0)):
        b.lathe([(r * .70, z1 - .050 * q.h), (r * 1.06, z1 - .050 * q.h), (r * 1.06, z1 - .020 * q.h), (r * .98, z1 - .012 * q.h), (r * .98, z1 + .02 * q.h), (r * .70, z1 + .02 * q.h)], segs=36, mats=[BR, GN, ST, GN, GN], caps=(True, True), smooth=30)
        circle_heads(b, T(0, 0, z1 - .020 * q.h), r * 1.02, 24, B1)


def gimbal(b, q, zb):
    """Klinge B: the hull hangs in a ring, the ring in two trunnions on the hip frame, as a ship's compass does. Lean without a waist."""
    s, r, z, y = q.s, q.ring_r, q.p("spine_lower").z, q.ring_y
    x = r + .065 * s
    with b.bone("pelvis"):
        for sx in (-1, 1):
            o = [(-.20 * s, 0), (.20 * s, 0), (.085 * s, z - zb), (-.085 * s, z - zb)]
            extrude(b, o, (sx * (x + .05 * s), y, zb), -Y, V((1, 0, 0)), -.028 * s, .028 * s, GN)
            pillow(b, (sx * (x + .05 * s), y, z), X, Z, .068 * s, .075 * s)
            bearing(b, (sx * (x + .05 * s), y, z), X, .060 * s, .15 * s)
            clevis(b, (sx * (x + .05 * s), y + .30 * s, zb + .08 * s), X, (sx * (x + .05 * s), y + .15 * s, zb), .034 * s, .05 * s)
            q.links.append(("lean" + ("L" if sx > 0 else "R"), "pelvis", V((sx * (x + .05 * s), y + .30 * s, zb + .08 * s)), "spine_lower", V((sx * (x - .035 * s), y + .30 * s, z + .05 * s)), .024 * s))
        b.tube(bezier([(-x - .04 * s, y + .10 * s, zb + .02 * s), (-x * .7, y + r * .85, zb), (0, y + r * 1.12, zb - .01 * s), (x * .7, y + r * .85, zb), (x + .04 * s, y + .10 * s, zb + .02 * s)], 5), .060 * s, segs=10, mat=GN)
    with b.bone("spine_lower"), b.at(T(0, y, z)):
        b.lathe([(r * .98, -.05 * s), (r * 1.09, -.05 * s), (r * 1.09, .05 * s), (r * .98, .05 * s), (r * .98, -.05 * s)], segs=40, mats=[GN, GN, ST, GN], caps=(False, False), smooth=30)
        b.lathe([(r * .96, .052 * s), (r * 1.07, .052 * s), (r * 1.07, .066 * s), (r * .96, .066 * s), (r * .96, .052 * s)], segs=40, mat=BR, caps=(False, False), smooth=30)
        circle_heads(b, T(0, 0, .05 * s), r * 1.03, 20, B1)
        for sx in (-1, 1):
            clevis(b, (sx * (x - .035 * s), .30 * s, .05 * s), X, (sx * (x - .055 * s), .16 * s, .02 * s), .030 * s, .045 * s)
    with b.bone("spine_upper"), b.at(T(0, y, z)):
        b.lathe([(r * .90, .070 * s), (r * 1.10, .070 * s), (r * 1.10, .105 * s), (r * .90, .13 * s)], segs=40, mats=[GN, GN, GN], caps=(False, False), smooth=30)


def skirt(b, q, zb):
    """Hip plates on piano hinges: they lift for access to the hip bearings and swing out of the way of the thigh."""
    sp, s, h = q.sp, q.s, q.h
    H = q.p("thigh.L")
    bone = "pelvis"
    with b.bone(bone):
        for sx in (-1, 1):
            x0 = H.x - .02 * s
            xo = H.x + .25 * s * q.fat[0]
            y = H.y
            zt, zl = zb + .12 * s, zb - q.skirt * s
            xi = .11 * s if q.skirt_front else H.x - .17 * s
            rows = [[(sx * xi, y - .30 * s, zt), (sx * x0, y - .29 * s, zt), (sx * (xo - .04 * s), y - .17 * s, zt)],
                    [(sx * (xi + .01 * s), y - .35 * s, lerp(zt, zl, .5)), (sx * x0, y - .35 * s, lerp(zt, zl, .5)), (sx * xo, y - .20 * s, lerp(zt, zl, .5))],
                    [(sx * (xi + .04 * s), y - .33 * s, zl + .06 * s), (sx * x0, y - .35 * s, zl), (sx * (xo + .01 * s), y - .20 * s, zl + .08 * s)]]
            Slab(b, net([[V(p) for p in r] for r in rows], True), us=9, vs=5, t=.020 * h, out=(sx * .3, -1, 0)).row("TBLR", r=.010, pitch=.11)
            hinge(b, V(rows[0][0]) + V((0, -.01, .012)), V(rows[0][1]) + V((0, -.01, .012)), (0, -1, 0), r=.013 * h, n=7)
            b.cyl((sx * H.x * .75, y - .12 * s, zb + .05 * s), (sx * H.x * .75, y - .30 * s, zt - .02), .020 * s, segs=8, mat=GN, bevel=0)
            rows = [[(sx * (xo + .01 * s), y - .14 * s, zt), (sx * (xo + .035 * s), y + .02 * s, zt + .01 * s), (sx * (xo + .01 * s), y + .18 * s, zt)],
                    [(sx * (xo + .05 * s), y - .17 * s, zl + .12 * s), (sx * (xo + .085 * s), y + .02 * s, zl + .07 * s), (sx * (xo + .05 * s), y + .20 * s, zl + .12 * s)]]
            Slab(b, net([[V(p) for p in r] for r in rows], True), us=7, vs=4, t=.020 * h, out=(sx, 0, 0)).row("TBLR", r=.010, pitch=.11)
            hinge(b, V(rows[0][0]) + V((0, 0, .012)), V(rows[0][2]) + V((0, 0, .012)), (sx, 0, 0), r=.013 * h, n=7)
            b.cyl((sx * H.x, y + .02 * s, zb + .06 * s), (sx * (xo + .02 * s), y + .02 * s, zt - .01), .020 * s, segs=8, mat=GN, bevel=0)
        if not q.tabard:
            return
        # middle plate with the badge of the yard: the one place for ornament
        w, zl2 = .17 * s, zb - (q.skirt + .16) * s
        rows = [[(-w, H.y - .325 * s, zb + .10 * s), (0, H.y - .345 * s, zb + .10 * s), (w, H.y - .325 * s, zb + .10 * s)], [(-w * 1.02, H.y - .37 * s, lerp(zb, zl2, .55)), (0, H.y - .395 * s, lerp(zb, zl2, .55)), (w * 1.02, H.y - .37 * s, lerp(zb, zl2, .55))],
                [(-w * .30, H.y - .36 * s, zl2 + .03 * s), (0, H.y - .38 * s, zl2), (w * .30, H.y - .36 * s, zl2 + .03 * s)]]
        sl = Slab(b, net([[V(p) for p in r] for r in rows], True), us=7, vs=7, t=.022 * h, out=(0, -1, 0))
        sl.row("T", r=.010, pitch=.10)
        hinge(b, V(rows[0][0]) + V((0, -.008, .014)), V(rows[0][2]) + V((0, -.008, .014)), (0, -1, 0), r=.014 * h, n=7)
        from aegis import emblems as E
        m = sl.place(.5, .42)
        try:
            E.stamp(b, E.fleur_de_lis(), m @ T(0, 0, .002), .24 * s, .010 * s, mat="filigree", bevel=.001)
        except Exception as ex:  # noqa: BLE001
            print("badge", ex)


# ------------------------------------------------------------------ hull
def torso(b, q):
    H, D, s = q.hull, q.door, q.s
    with b.bone("spine_upper"), b.at(H.frame):
        H.plates(b, q.courses, q.breaks, D, pitch=q.pitch_r, skip=q.skip, mat=lambda j: IV if j >= q.bilge else IR) if q.canopy is None else two_doors(b, q)
        for z in q.courses[1:-1]:
            H.rib(b, z, door=q.canopy or D)
        if H.cut:
            c0, c1 = math.degrees(math.atan(1 - H.cut)), math.degrees(math.atan(1 / (1 - H.cut)))
            for a in (c0, c1, 180 - c1, 180 - c0):
                for sg in (1, -1):
                    corner(b, H.f, a * sg, [z for z in q.courses], H.t * .1, w=.075, t=.016, pitch=.15, r=.013)
        for a in (55, 125, -55, -125):                                          # stringers: with the ribs the frame that carries the arms
            zz = linspace(q.courses[0] + .03, q.courses[-1] - .03, 12)
            r = [[H.f(a - 2.2, z, -H.t), H.f(a + 2.2, z, -H.t), H.f(a + 2.2, z, -H.t - .045), H.f(a - 2.2, z, -H.t - .045)] for z in zz]
            b.loft(r, mat=GN, smooth=30)
        H.deck(b, q.courses[0] + .012, .004, t=.030)
        if q.roof:
            H.deck(b, q.courses[-1] + .002, .0, t=.05, mat=IV)
        small = q.canopy is not None                                            # Falke's core door is a service door: lighter frame, two clamps
        H.door_frame(b, D, mat=IV if small else GN, w=.034 if small else .062)
        z_d, hw, hh, side = D
        for sx in (-1, 1):                                                      # rails beside the door, hinge bearings above it
            z0, z1 = z_d - hh * .55, z_d + hh * .62
            p, e = H.skin(sx * (hw + .105), z0, H.t * 2), H.skin(sx * (hw + .105), z1, H.t * 2)
            if not q.canopy:
                rail(b, p, e, H.normal(H.ang(sx * hw, z_d), z_d))
            a = H.ang(sx * (hw + .02), z_d - hh * .5)
            for zz in (z_d - hh * .72, z_d + hh * .30)[:1 if small else 2]:
                pp = H.skin(sx * (hw + .040), zz, H.t * 2 + .008)
                dog(b, pp, H.normal(H.ang(sx * hw, zz), zz), V((-sx, 0, 0)))
        h = H.frame.inverted() @ V(q.hinge_at)
        for sx in (-1, 1):
            b.cyl((sx * hw * .30, h.y, h.z), (sx * hw * .95, h.y, h.z), .026 * q.h, segs=12, mat=ST, bevel=0)
            for k in (.38, .88):
                e = H.skin(sx * hw * k, h.z - .02, .0)
                with b.at(T(sx * hw * k, (h.y + e.y) / 2, h.z)):
                    b.box((.045 * q.h, abs(h.y - e.y) + .07 * q.h, .070 * q.h), mat=GN, bevel=.004)
        if not q.bare:
            seat_in = q.mnt["torso"]
    with b.bone("spine_upper"):
        seat(b, q, "torso")
        gorget(b, q)
    with b.bone("hatch"), b.at(H.frame):
        H.leaf(b, D)
        h = H.frame.inverted() @ V(q.hinge_at)
        for sx in (-1, 1):                                                      # strap hinges like those of a smokebox door
            pts = [V((sx * hw * .62, h.y - .012, h.z))] + [H.skin(sx * hw * .62, z, H.t * 1.5 + .016) for z in linspace(z_d + hh * .88, z_d - hh * .55, 6)]
            r = []
            for i, p in enumerate(pts):
                w = (.018 if q.canopy else .034) * q.h * (1 - .45 * i / len(pts))
                r.append([p + V((-w, -.007, 0)), p + V((w, -.007, 0)), p + V((w, .007, 0)), p + V((-w, .007, 0))])
            b.loft(r, mat=GN, smooth=30)
            b.cyl((sx * hw * .50, h.y, h.z), (sx * hw * .74, h.y, h.z), .040 * q.h, segs=12, mat=GN, bevel=0)
            heads(b, [aim(p + V((0, -.007, 0)), p - Y) for p in pts[2:]], B1)
        c = V(q.core_at)
        zc = c.z
        p = H.skin(0, zc, H.t * 1.5 + .012)
        n = H.normal(0, zc)
        m = aim(p, p + n, up=(0, 0, 1))
        w, hg = q.gem
        if not q.low_core:
            lantern(b, m, w, hg, d=.06 * q.k ** .5, body=q.lamp_deep)
        for sx in (-1, 1):                                                      # contact shoes: door open = machine dead
            with b.at(T(*H.skin(sx * (hw - .035), z_d - hh * .1, -.03))):
                b.box((.030, .05, .16), mat=CP, bevel=.003)
        if not q.canopy:
            rail(b, H.skin(-.10, z_d - hh + .12, H.t * 1.5), H.skin(.10, z_d - hh + .12, H.t * 1.5), (0, -1, 0))
        if q.slit:
            slit(b, H, q.slit, q.slit_w)
    if q.low_core:                                                             # the core has a door of its own, under her floor line
        with b.bone("spine_upper"), b.at(H.frame):
            p = H.skin(0, q.low_core, H.t + .012)
            lantern(b, aim(p, p + H.normal(0, q.low_core), up=(0, 0, 1)), *q.gem, d=.06 * q.k ** .5, body=q.lamp_deep)
    q.extra(b, q)


def gorget(b, q):
    """Splash guard round the ball race of the helm: low in front of the slit, high at the sides."""
    N, r, h = q.p("neck"), q.neck_r, q.h
    lo, hi = N.z - .035 * h, N.z + .15 * h * q.collar
    g = body_surf([(0, lo, r * 1.30, r * 1.30, r * 1.30, N.x, N.y), (1, hi, r * 1.62, r * 1.70, r * 1.55, N.x, N.y)], n=2.4)
    for a0, a1 in ((-178, -2), (2, 178)):
        f = lambda a: pl([(0, .30), (35, .42), (80, 1), (180, .75)])(abs(a))
        sl = Slab(b, wrap(g, (a0, a1), [(i / 8, f(lerp(a0, a1, i / 8))) for i in range(9)], 0), us=17, vs=3, t=.014 * h, out=((a0 + a1), 0, 0), smooth=45)
        sl.row("B", r=.009, pitch=.10, inset=.022)
        sl.wear("T", w=.018 * h)


def two_doors(b, q):
    """Falke: plates around the keel door in front and the canopy behind."""
    H, D, C_ = q.hull, q.door, q.canopy
    t = H.t
    for j, (z0, z1) in enumerate(zip(q.courses, q.courses[1:])):
        mat = IV if j >= q.bilge else IR
        f = z0 < D[0] + D[2] - .03 and z1 > D[0] - D[2] + .03
        r = z0 < C_[0] + C_[2] - .03 and z1 > C_[0] - C_[2] + .03
        e = lambda d, z: H.ang(d[1], z, d[3])
        a0 = (e(D, z1), e(D, z0)) if f else 0
        a1 = (e(C_, z1), e(C_, z0)) if r else 180
        neg = lambda a: tuple(-x for x in a) if isinstance(a, tuple) else -a
        for p, c in ((a0, 90), (90, a1), (neg(a1), -90), (-90, neg(a0))):
            P = wrap(H.f, (p, c), z1, z0, t * (j % 2) * .9)
            m = P(.5, .5)
            Slab(b, P, us=9, vs=3, t=t, mat=mat, back="ivory2", out=m - (H.f(0, m.z) + H.f(180, m.z)) / 2, smooth=35).row("TB", pitch=q.pitch_r).row("LR", pitch=q.pitch_r * 1.2)


def slit(b, H, z, w, h=.050, glass="daylight"):
    """Sight slit: cast frame, glass block behind it, brow against rain and splinters."""
    for d0, mat, o0, o1 in ((.038, GN, .0, .060), (0, glass, .045, .062)):
        top = [H.skin(x, z + h / 2 + d0, H.t + o1) for x in linspace(-w - d0, w + d0, 9)]
        bot = [H.skin(x, z - h / 2 - d0, H.t + o1) for x in linspace(-w - d0, w + d0, 9)]
        Slab(b, net([top, bot]), us=9, vs=2, t=o1 - o0, mat=mat, out=(0, -1, 0), back=mat)
    br = [[H.skin(x, z + h / 2 + .040, H.t + o) + Z * dz for x in linspace(-w - .06, w + .06, 9)] for o, dz in ((.02, .012), (.13, -.004))]
    Slab(b, net(br), us=9, vs=2, t=.012, out=(0, 0, 1))


def pack(b, q):
    """Drive casing on the back: a smooth armoured box, louvres, two nozzles in gimbals. No tanks."""
    H, s = q.hull, q.s
    (x1, z0, z1, d) = q.pack
    with b.bone("spine_upper"):
        yb = max(H.f(180, z).y for z in linspace(z0, z1, 5))
        rows = [[(-x1 * .80, yb - .06, z1), (0, yb - .02, z1 + .02), (x1 * .80, yb - .06, z1)], [(-x1 * .92, yb + d * .75, z1 - .10 * s), (0, yb + d * .85, z1 - .08 * s), (x1 * .92, yb + d * .75, z1 - .10 * s)],
                [(-x1, yb + d * .95, lerp(z0, z1, .5)), (0, yb + d, lerp(z0, z1, .5)), (x1, yb + d * .95, lerp(z0, z1, .5))], [(-x1 * .85, yb + d * .55, z0 + .06 * s), (0, yb + d * .62, z0 + .05 * s), (x1 * .85, yb + d * .55, z0 + .06 * s)], [(-x1 * .7, yb - .08, z0), (0, yb - .04, z0), (x1 * .7, yb - .08, z0)]]
        Slab(b, net([[V(p) for p in r] for r in rows]), us=5, vs=9, t=.02 * q.h, out=(0, 1, 0), smooth=25).row("LR", r=.011, pitch=.12)
        for sx in (-1, 1):
            rr = [[(sx * abs(r[0][0]), H.f(180 - 40, r[0][2] if z0 < r[0][2] < z1 else lerp(z0, z1, .5)).y - .03, r[0][2]), (sx * abs(r[0][0]), r[0][1], r[0][2])] for r in rows]
            Slab(b, net([[V(p) for p in r] for r in rr]), us=3, vs=9, t=.02 * q.h, out=(sx, 0, 0), smooth=25)
            m = aim((sx * x1 * .45, yb + d * .98 + .012, lerp(z0, z1, .62)), (sx * x1 * .45, yb + 9, lerp(z0, z1, .62)), up=(0, 0, 1))
            louvre(b, m, x1 * .62, (z1 - z0) * .30, 5)
    for n, r, ln in q.nozzles:
        p, d_ = q.sp.thrusters[n + "_L"]
        with b.bone("pelvis" if "hip" in n else "spine_upper"):
            for sx in (-1, 1):
                nozzle(b, (p[0] * sx, p[1], p[2]), (d_[0] * sx, d_[1], d_[2]), r, ln)


def plume(b, c, k, n=3, lean=1.0, h=.34):
    """Owner's pride: the plume screws into the lifting eye of the crown."""
    c = V(c)
    b.cyl(c - Z * .03 * k, c + Z * .05 * k, .022 * k, .030 * k, segs=8, mat=BR, bevel=0)
    for i in range(n):
        f = (i - (n - 1) / 2)
        pts = [c + Z * .04 * k, c + V((f * .05, -.01 + .05 * lean, h * .45)) * k, c + V((f * .12, .10 * lean + .04 * abs(f), h * .82)) * k, c + V((f * .19, .30 * lean + .05 * abs(f), h * (1.0 - .12 * abs(f)))) * k]
        feather(b, pts, .060 * k, .010 * k, mat=G, side=(0, 1, 0), notches=5)


def helm(b, q):
    """Three helms on one construction: shell in courses on a ball race, slit with glass, hinged lower face, ear bearings."""
    sp, H, h = q.sp, q.head, q.h
    N = q.p("neck")
    zc = linspace(0, 1, 3)
    with b.bone("neck"):
        r = q.neck_r
        with b.at(T(N.x, N.y, 0)):                                              # ball race: collar and two brass seal rings
            b.lathe([(r * .86, N.z - .03 * h), (r * 1.22, N.z - .03 * h), (r * 1.22, N.z + .012 * h), (r * 1.08, N.z + .026 * h), (r * 1.08, H.z0 - .012), (r * .86, H.z0 - .012), (r * .86, N.z - .03 * h)], segs=36, mats=[GN, GN, ST, GN, BR, GN], caps=(False, False), smooth=30)
            circle_heads(b, T(0, 0, N.z + .012 * h), r * 1.15, 18, B1)
    with b.bone("head"):
        zs, ze = q.visor                                                        # lower and upper edge of the sight slit
        top = H.z1
        for z0, z1, br, off in ((H.z0, zs, ((-62, 62), (62, 180), (180, 298)), 0), (zs, ze, ((70, 180), (180, 290)), 0), (ze, lerp(ze, top, .55), ((-62, 62), (62, 180), (180, 298)), .006), (lerp(ze, top, .50), top - .004, ((-90, 90), (90, 270)), .0)):
            for a, c in br:
                P = wrap(H.f, (a, c), z1, z0, off)
                m = P(.5, .5)
                o = m - V((N.x, (H.f(0, m.z).y + H.f(180, m.z).y) / 2, m.z - (.12 if z1 > ze + .1 else 0)))
                Slab(b, P, us=max(5, int((c - a) / 11)), vs=4, t=.014 * h ** .5, out=o, smooth=50, back="ivory2").row("TB", r=.007 * h ** .5, pitch=.07 * h ** .5, inset=.016)
        a = linspace(-66, 66, 13)
        g = [[H.f(x, zs - .004, -.012) for x in a], [H.f(x, ze + .004, -.012) for x in a]]
        Slab(b, net([g[1], g[0]]), us=13, vs=2, t=.030, mat=q.glass, out=(0, -1, 0), back=q.glass)
        for zz, o in ((zs, .020), (ze, .020)):                                 # lips of the slit: brass, the glass is changed here
            b.loft([[H.f(x, zz - .008 * h, 0), H.f(x, zz + .008 * h, 0), H.f(x, zz + .008 * h, o * h ** .5), H.f(x, zz - .008 * h, o * h ** .5)] for x in linspace(-74, 74, 17)], mat=BR, smooth=40)
        # lower face: hinged guard with breathing holes on the right side only
        kl = q.muzzle
        lo = H.z0 + .01
        rows = [[H.f(x, z, .018 * h ** .5) + V((0, -k * (1 - abs(x) / 62), 0)) for x in (-60, -32, 0, 32, 60)] for z, k in ((zs - .012, kl * .6), (lerp(zs, lo, .45), kl), (lo + .01, kl * .35))]
        sl = Slab(b, net(rows), us=5, vs=5, t=.014 * h ** .5, out=(0, -1, 0), smooth=20)
        hb = h ** .5                                                            # brow plate: pointed in front, ends on the ear bearings
        br = []
        for zz, o, pk in ((ze + .012, .030, q.brow), (ze + .050 * hb, .024, q.brow * .55), (ze + .115 * hb, .010, 0)):
            br.append([H.f(x, min(zz + (.02 * hb * (1 - abs(x) / 80) if o < .02 else 0), top - .02), o * hb) + V((0, -pk * (1 - abs(x) / 80) ** 1.3, 0)) for x in (-80, -60, -40, -20, 0, 20, 40, 60, 80)])
        sl2 = Slab(b, net(br[::-1]), us=9, vs=5, t=.012 * hb, out=(0, -1, .4), smooth=22)
        sl2.row("T", r=.007 * hb, pitch=.07 * hb, inset=.014)
        for i in range(4):
            for j in range(2):
                heads(b, [sl.place(.62 + .07 * i, .38 + .24 * j)], .011 * h ** .5, mat=DK)
        for sx in (-1, 1):
            bearing(b, H.f(sx * 78, lerp(zs, ze, .6), .006), (sx, 0, 0), .050 * h ** .6, .035 * h ** .6, bolts=5, nip=False)
        # comb: lifting rib that runs front to back over the shell
        zz = [(t_, H.f(0 if t_ < .5 else 180, 1)) for t_ in (0, 1)]
        pts = [H.f(0, z, 0) for z in linspace(ze + .05 * h ** .5, top - .006, 6)] + [H.f(180, z, 0) for z in linspace(top - .006, lerp(ze, top, .15), 6)]
        b.loft([[p + V((-.012 * h, 0, 0)), p + V((.012 * h, 0, 0)), p + (V((0, 0, 1)) + (p - V((0, N.y, zs))).normalized()).normalized() * .034 * h + V((.007 * h, 0, 0)), p + (V((0, 0, 1)) + (p - V((0, N.y, zs))).normalized()).normalized() * .034 * h - V((.007 * h, 0, 0))] for p in pts], mat=IV, smooth=30)
        plume(b, (0, lerp(H.f(0, top - .03).y, H.f(180, top - .03).y, .5), top + .03 * h), q.plume, h=(sp.height - top - .05 * h) / q.plume, lean=q.sweep)


# ------------------------------------------------------------------ the pilot's place
def grips(b, mk, roots, q):
    """Follower arms: what her hand does, the arm of the machine does. Trigger guard, thumb wheel for the throttle."""
    for s, sx in (("Left", 1), ("Right", -1)):
        g, ax = mk[s + "Grip"], mk[s + "GripAxis"]
        b.tube([g - ax * .075, g + ax * .075], .016, segs=8, mat=LT)
        b.cyl(g + ax * .075, g + ax * .095, .021, segs=10, mat=BR, bevel=0)
        e = g - ax * .10
        rt = V(roots)
        rt.x *= sx
        mid = (e + rt) / 2 + V((sx * .03, .02, -.07))
        for p, c in ((e, mid), (mid, rt)):
            b.cyl(p, c, .011, segs=6, mat=ST, bevel=0)
        for p in (e, mid, rt):
            b.cyl(p - X * .020, p + X * .020, .022, segs=10, mat=GN, bevel=0)


def pedals(b, mk, base):
    for s, sx in (("Left", 1), ("Right", -1)):
        p, u, f = mk[s + "Sole"], mk[s + "SoleUp"], mk[s + "SoleFwd"]
        with b.at(cols(f.cross(u), u, p - u * .012)):
            b.box((.115, .27, .014), mat=ST, bevel=.002)
            for i in range(4):
                with b.at(T(0, -.09 + .06 * i, .010)):
                    b.box((.105, .010, .006), mat=ST, bevel=0)
        c = p - u * .03 - f * .02
        b.cyl(c - X * .07, c + X * .07, .013, segs=8, mat=GN, bevel=0)
        b.cyl(c, (c.x, c.y + .03, base), .014, segs=8, mat=GN, bevel=0)


def board(b, rows, mat=OX, t=.030, frame=True):
    """Padding on a steel sheet: rows of (centre, half width) from top to bottom, facing `out`."""
    (rows, out) = rows
    o = V(out).normalized()
    pts = []
    for c, w in rows:
        c = V(c)
        pts.append([c + X * (-w) - o * .012, c + X * (-w * .6), c, c + X * (w * .6), c + X * w - o * .012])
    Slab(b, net(pts, True), us=9, vs=len(rows) * 3, t=t, mat=mat, out=o, back=GN, smooth=60)


def fit_half(b, q, mk):
    """Klinge: back board, saddle post, chest straps, footplates."""
    h, sh, hd = mk["Hips"], mk["UpperChest"], mk["Head"]
    yb = h.y + .165
    board(b, ([((0, sh.y + .165, sh.z + .06), .13), ((0, sh.y + .165, sh.z - .05), .16), ((0, yb + .005, h.z + .12), .13), ((0, yb, h.z - .03), .15)], (0, -1, 0)))
    for z in (h.z + .02, sh.z - .02):
        b.cyl((0, yb + .03, z), (0, yb + .11, z), .022, segs=8, mat=GN, bevel=0)
    s0 = V((0, h.y + .045, h.z - .145))
    with b.at(T(*s0)):
        b.lathe([(0, -.035), (.055, -.03), (.085, .0), (.075, .018), (0, .022)], segs=14, mat=OX, caps=(False, False), smooth=60)
    b.cyl(s0 - Z * .03, (0, h.y + .09, q.floor), .022, segs=10, mat=ST, bevel=0)
    grips(b, mk, q.root, q)
    pedals(b, mk, q.floor)
    console(b, mk, V((0, mk["eye"].y - .285, mk["UpperChest"].z - .13)), .17)


def fit_ride(b, q, mk):
    """Falke: belly pad on a steel spine, knee cups, foot pegs: the seat of a racing machine."""
    h, c, u = mk["Hips"], mk["Chest"], mk["UpperChest"]
    d = (u - h).normalized()
    n = V((0, -d.z, d.y)).normalized()
    if n.y > 0:
        n = -n
    a, e = h + n * .150 - d * .01, u + n * .185 - d * .03
    board(b, ([(e, .10), (lerp(a, e, .6) + n * .02, .125), (lerp(a, e, .3) + n * .01, .12), (a, .10)], -n))
    for f in (.2, .8):
        p = lerp(a, e, f) + n * .05
        b.cyl(p, (0, p.y - .02, p.z - .22), .024, segs=8, mat=GN, bevel=0)
    b.cyl(lerp(a, e, -.05) + n * .05, lerp(a, e, 1.05) + n * .05, .026, segs=10, mat=GN, bevel=0)
    grips(b, mk, q.root, q)
    pedals(b, mk, min(mk["LeftSole"].z - .09, 99))
    console(b, mk, V((0, mk["LeftGrip"].y + .03, mk["LeftGrip"].z - .02)), .11)


def fit_seat(b, q, mk):
    """Bastion A: saddle and grips of the finished cockpit in a smaller cabin."""
    h, sh = mk["Hips"], mk["UpperChest"]
    with b.at(T(0, h.y + .02, h.z - .075)):
        rows = [[V((-.16, .15, -.06)), V((-.09, .16, .02)), V((.09, .16, .02)), V((.16, .15, -.06))], [V((-.15, .0, -.09)), V((-.07, 0, -.01)), V((.07, 0, -.01)), V((.15, 0, -.09))], [V((-.10, -.18, -.12)), V((-.04, -.19, -.02)), V((.04, -.19, -.02)), V((.10, -.18, -.12))]]
        Slab(b, net(rows, True), us=9, vs=7, t=.035, mat=OX, out=(0, 0, 1), back=GN, smooth=60)
        b.cyl((0, .03, -.06), (0, .05, q.floor - h.z + .075), .034, segs=12, mat=ST, bevel=0)
        b.lathe([(.16, q.floor - h.z + .075), (.15, q.floor - h.z + .10), (.05, q.floor - h.z + .13)], segs=16, mat=GN, caps=(True, True))
    board(b, ([((0, sh.y + .175, sh.z + .04), .14), ((0, sh.y + .175, sh.z - .10), .17), ((0, h.y + .165, h.z + .10), .14)], (0, -1, 0)))
    b.cyl((0, h.y + .20, h.z - .06), (0, sh.y + .215, sh.z + .02), .020, segs=8, mat=GN, bevel=0)
    grips(b, mk, q.root, q)
    pedals(b, mk, q.floor)
    console(b, mk, V((0, mk["LeftGrip"].y - .17, mk["LeftGrip"].z - .05)), .22)


def console(b, mk, c, w):
    """Small gauge board: pressure, charge, lean; lamp above it."""
    with b.at(T(*c) @ R("X", 62)):
        b.box((w * 2, .15, .03), mat=OAK, bevel=.004)
        for x, r in ((-w * .58, .036), (0, .046), (w * .58, .036)):
            with b.at(T(x, 0, .015)):
                b.lathe([(r * 1.15, 0), (r * 1.15, .014), (r, .016), (r, .008), (0, .008)], segs=16, mats=[BR, BR, BR, "bone"], caps=(False, False))
                with b.at(R("Z", 50 * x / w + 30) @ T(0, r * .35, .010)):
                    b.box((.005, r * .8, .003), mat=IR, bevel=0)


def periscope(b, eye_, head_, bend_z, r=.030):
    """Tube from the sight head in the helm down to her eyes: two prisms, eyepiece with leather cup."""
    p, h = V(eye_), V(head_)
    first = len(b.pieces)
    f = V((p.x, p.y - .245, p.z))
    k = V((f.x, f.y, bend_z))
    b.cyl(f - Z * .05, k, r, segs=12, mat=BR, bevel=0)
    b.cyl(k - Z * r * 1.2, k + Z * r * 1.2, r * 1.25, segs=12, mat=GN, bevel=0)
    b.cyl(k, V((h.x, h.y, k.z)), r, segs=12, mat=BR, bevel=0)
    b.cyl(V((h.x, h.y, k.z - r * 1.2)), h, r, segs=12, mat=BR, bevel=0)
    b.cyl(f, f + V((0, .085, 0)), r * .8, segs=12, mat=GN, bevel=0)
    b.cyl(f + V((0, .075, 0)), f + V((0, .105, 0)), r * 1.15, segs=12, mat=LT, bevel=0)
    for q in b.pieces[first:]:
        q["scope"] = True                                                      # she looks into it: measured apart from the walls


def lamp(b, c, mat="glass"):
    with b.at(T(*c)):
        b.lathe([(0, -.05), (.026, -.045), (.030, 0), (.022, .03)], segs=10, mat=mat, caps=(False, False))
        b.lathe([(.034, .028), (.034, .045), (0, .060)], segs=10, mat=BR, caps=(False, False))


def drive(b, q, c, w, h, d):
    """Pump set behind a fire wall: two barrels, a flywheel, copper bus bars. Warm side away from her."""
    c = V(c)
    with b.bone("spine_upper"):
        for sx in (-1, 1):
            b.cyl(c + V((sx * w * .28, 0, -h * .5)), c + V((sx * w * .28, 0, h * .34)), min(w * .20, d * .42), segs=16, mat=GN, bevel=0)
            b.cyl(c + V((sx * w * .28, 0, h * .34)), c + V((sx * w * .28, 0, h * .42)), min(w * .23, d * .48), segs=16, mat=ST, bevel=0)
            b.tube(bezier([c + V((sx * w * .28, 0, h * .42)), c + V((sx * w * .22, 0, h * .55)), c + V((0, 0, h * .55))], 4), .022 * q.h, segs=7, mat=CP)
        with b.at(aim(c + V((-w * .08, 0, -h * .12)), c + V((9, 0, -h * .12)))):
            b.lathe([(d * .46, 0), (d * .46, w * .16), (d * .36, w * .13), (d * .36, w * .03), (d * .46, 0)], segs=24, mat=ST, caps=(False, False))
            b.lathe([(0, .0), (d * .36, .04), (d * .36, .06), (0, .10)], segs=24, mat=GN, caps=(False, False))


def wall(b, rows, out, t=.014, mat=DK, us=7):
    """Fire wall or bulkhead through a net of points."""
    Slab(b, net([[V(p) for p in r] for r in rows]), us=us, vs=max(2, 3 * len(rows) - 2), t=t, mat=mat, out=out, back=GN)


if __name__ == "__main__":
    import realsheets
    realsheets.main(sys.argv[sys.argv.index("--") + 1:])
