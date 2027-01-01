"""Bastion, the 9 m siege machine: default parts, shoulder boilers, cape, war hammer, tower shield.

Reference: art/mechs/mech-comparison-chart.png. Left-hand parts are authored, the right side is
mirrored. Detail sizes are those of a real 9 m machine: 40 mm plates, 30 mm borders, hex bolts.
"""
import math

from mathutils import Matrix, Vector as V

from aegis import emblems as E
from aegis import hull as HL
from aegis import mech as MK
from aegis.geo import (MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn,
                       wrap)
from aegis.hull import pad, pad_frame
from aegis.mech import ball_joint, cape_mesh, feather, hand, nozzle, pipe, tank
from aegis.rig import BASTION as SP, connector

G, IV, DK, GN, BR = "gold", "ivory", "dark", "gun", "brass"
TR, TH, BV, RV = .040, .052, .0045, .018     # trim, thickness, chamfer, bolt head
INNER = .1                                   # exposure of the inner hull: never torn, lit as an interior


# ------------------------------------------------------------------ trophy seats (model list 4.7c)
# Every seat is the applied plate of its armour shell: flat field of 0.45 x 0.45 m inside a slim border,
# its points follow the points of the plate below. Patches are in the hanging pose of the limb.
def level(P, k=.7, lift=0.0):
    """The patch P pressed towards the plane through its corners, so a trophy with a flat back sits on it."""
    a, b_, c, d = P(0, 0), P(1, 0), P(0, 1), P(1, 1)
    n = (c - a).cross(b_ - a).normalized()
    hi = max((P(u, v) - a.lerp(b_, u).lerp(c.lerp(d, u), v)).dot(n) for u in (.3, .5, .7) for v in (.3, .5, .7))

    def Q(u, v):
        p = P(u, v)
        h = (p - a.lerp(b_, u).lerp(c.lerp(d, u), v)).dot(n)
        return p + n * ((hi - h) * k + lift)
    return Q


def seat_torso():
    """Plackart between crystal and belt: a flat middle facet, two wings that turn back to the flanks."""
    rows = [((6.285, 6.285, 6.285), -.700, .240, -.560, .470), ((6.150, 6.150, 6.150), -.811, .278, -.655, .505),
            ((5.600, 5.600, 5.610), -.833, .272, -.680, .415), ((5.455, 5.515, 5.555), -.795, .170, -.665, .300)]
    return net([[(-xo, yo, c), (-xi, y, b_), (0, y, a), (xi, y, b_), (xo, yo, c)] for (a, b_, c), y, xi, yo, xo in rows])


def torso_field():
    """The seat itself: the flat middle facet of the plackart."""
    return net([[(s * w, y, z) for s in (-1, 0, 1)] for w, y, z in ((.262, -.826, 6.135), (.272, -.838, 5.870), (.262, -.848, 5.605))])


def shoulder_xf():
    x, y, z = SP.shoulder
    return T(x, y, z) @ R("Y", -5) @ T(-x, -y, -z)


def seat_shoulder():
    return level(wrap(pauldron_surf(), (-5, 41), [(0, .27), (.5, .235), (1, .27)], [(0, .715), (.5, .765), (1, .715)], .040), .6)


def upper_surf(x, y, box=False):
    if box:        # the left one is squarer and longer: it carries the seat
        return body_surf([(6.46, 6.46, .31, .33, .33, x, y), (6.08, 6.08, .355, .375, .385, x, y), (5.62, 5.62, .345, .34, .35, x, y), (5.40, 5.40, .335, .33, .33, x, y)], n=4.0)
    return body_surf([(6.46, 6.46, .31, .33, .33, x, y), (6.08, 6.08, .36, .375, .385, x, y), (5.62, 5.62, .31, .32, .34, x, y)], n=2.9)


def seat_upper():
    x, y, _ = SP.shoulder
    return level(wrap(upper_surf(x, y, True), (55, 125), [(0, 6.045), (.5, 6.13), (1, 6.045)], [(0, 5.555), (.5, 5.47), (1, 5.555)], .046), .5)


def seat_forearm():
    x, y, _ = SP.shoulder
    return level(wrap(forearm_surf(x, y), (62, 118), [(0, 5.175), (.5, 5.225), (1, 5.175)], [(0, 4.675), (.5, 4.605), (1, 4.675)], .044), .6)


def shin_surf(hx, hy):
    return body_surf([(2.55, 2.55, .41, .42, .46, hx, hy), (2.05, 2.05, .445, .445, .52, hx, hy), (1.60, 1.60, .415, .39, .44, hx, hy), (1.25, 1.25, .36, .37, .39, hx, hy),
                      (.90, .90, .43, .45, .42, hx, hy), (.70, .70, .47, .50, .46, hx, hy)], n=3.2)


def seat_shin():
    hx, hy, _ = SP.hip
    return level(wrap(shin_surf(hx, hy), (58, 122), [(0, 2.025), (.5, 2.095), (1, 2.045)], [(0, 1.515), (.5, 1.425), (1, 1.515)], .040), .6)


def mounts():
    """The six trophy mounting points: {slot: (point, outward normal, up)} on the model surface."""
    A, L, Sx = SP.arm_matrix(), SP.leg_matrix(), shoulder_xf()

    def fr(P, M):
        return pad_frame(lambda u, v: M @ P(u, v), .004)

    def mirror_mount(m):         # all three vectors: the up axis of a slanted arm turns over as well
        return tuple(V((-a.x, a.y, a.z)) for a in m)
    return {"torso": fr(torso_field(), T(0, 0, 0)), "l_shoulder": fr(seat_shoulder(), Sx), "l_arm": fr(seat_upper(), A),
            "r_arm": mirror_mount(fr(seat_forearm(), A)), "l_leg": fr(seat_shin(), L), "r_leg": mirror_mount(fr(seat_shin(), L))}


# ------------------------------------------------------------------ inner hull (model list 4.7b)
def ram(b, p, q, r, segs=7, rod=BR):
    """Plain hydraulic cylinder of the inner hull."""
    p, q = V(p), V(q)
    L = (q - p).length
    with b.expose(INNER), b.at(aim(p, q)):
        b.lathe([(r * .7, 0), (r, .01), (r, L * .58), (r * .55, L * .60), (r * .55, L)], segs=segs, mats=[GN, GN, GN, rod], smooth=30)


def rib(b, surf, z, a0, a1, off, w=.075, h=.024, n=7, mat=GN):
    HL.rib(b, surf, z, max(a0, a1), min(a0, a1), off, w=w, h=h, n=n, mat=mat)      # falling angles: faces outwards


def duct(b, surf, pts, r, off, mat="rubber", segs=6, n=2):
    """Pipe or cable of the inner hull along (angle, z) points of a body surface."""
    with b.expose(INNER):
        b.tube(bezier([surf(a, z, off) for a, z in pts], n), r, segs=segs, mat=mat)


def tear(b, surf, a, z, rx, ry, rot=0.0, late=None):
    """Places one large tear of the damage shader where the inner hull below is worth seeing."""
    p, q = surf(a, z, .02), surf(a, z, .06)
    b.wound(aim(p, q, up=(0, 0, 1)), rx, ry, rot=rot, late=late)


def shield_zone(b, p, n, r, d):
    """No tears within r of the axis p + n: round the crystal, the joints and the seats."""
    b.guard.append((b.matrix @ aim(p, V(p) + V(n)), r, d))


# ------------------------------------------------------------------ helpers
def twice(b, fn, x=0.0):
    """Run fn as written and mirrored at the plane X = x."""
    fn()
    with b.at(T(x, 0, 0), MIRROR, T(-x, 0, 0)):
        fn()


def bolt(b, m, r=.017, mat=G):
    """Hexagon bolt head; +Z of m is the outward normal."""
    with b.at(m):
        return b.lathe([(r, 0), (r * .92, r * .72)], segs=6, mat=mat, caps=(False, True), smooth=15)


def armour(b, P, us, vs, t=TH, trim=TR, rivets=(), rivet_r=RV, rivet_mat=G, rows="", **kw):
    """Armour plate with the sizes of a 9 m machine: 40 mm steel, narrow border, tight chamfer, hex bolts.

    rows: bolt rows along the edges, e.g. "B7 L3" = seven bolts along the bottom, three on the left.
    """
    trim, t = trim * .74, t * .80
    kw["bevel"] = min(kw.get("bevel", BV), BV)
    kw.setdefault("smooth", 22)
    pl_ = b.plate(P, us=us, vs=vs, t=t, trim=trim, **kw)
    torn = b.pieces[-1].get("armour", False)          # the bolts go with their plate when it tears
    first = len(b.pieces)
    for u, v in rivets or ():
        bolt(b, pl_(u, v), rivet_r, rivet_mat)
    gap = trim + .036

    def length(fn):
        q = [fn(i / 12) for i in range(13)]
        return sum((p - o).length for o, p in zip(q, q[1:]))
    for row in rows.split():
        side, n = row[0], int(row[1:])
        for i in range(n):
            w = lerp(.09, .91, i / (n - 1)) if n > 1 else .5
            if side in "TB":
                k = gap / length(lambda x: P(w, x))
                bolt(b, pl_(w, k if side == "T" else 1 - k), rivet_r * .82, rivet_mat)
            else:
                k = gap / length(lambda x: P(x, w))
                bolt(b, pl_(k if side == "L" else 1 - k, w), rivet_r * .82, rivet_mat)
    for p in b.pieces[first:]:
        p["armour"] = torn
    return pl_


def seam(b, pts, half, side=(1, 0, 0), h=.022, mat=G):
    """Raised weld strip along pts that lies on a surface; side points across the strip."""
    side = V(side)
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        sd = (side - d * side.dot(d)).normalized()
        n = d.cross(sd).normalized()                       # away from the surface
        rings.append([p + sd * half, p + n * h, p - sd * half, p - n * .03])
    b.loft(rings, mat=mat, smooth=20)


def strut(b, p, q, r, segs=10, barrel=BR):
    """Big hydraulic strut: dark ends, thick brass barrel with two collars."""
    p, q = V(p), V(q)
    L = (q - p).length
    with b.at(aim(p, q)):
        b.lathe([(r * .80, 0), (r * .95, r * .2), (r * .95, L * .13), (r * 1.18, L * .14), (r * 1.18, L * .21),
                 (r, L * .22), (r, L * .72), (r * 1.18, L * .73), (r * 1.18, L * .80), (r * .62, L * .81), (r * .62, L)],
                segs=segs, mats=[DK, DK, GN, barrel, barrel, barrel, barrel, barrel, GN, DK], smooth=30)


def clasp(b, m, w=.17, h=.085, d=.05, mat=G):
    """Hinge latch across a joint: two bolted leaves and the barrel with its pin. Long side = pin axis."""
    with b.at(m, R("Z", 90) if h > w else T()):
        L, B = max(w, h), max(min(w, h), .10)
        with b.at(T(0, 0, .012)):
            b.box((L * .92, B * 1.5, .022), mat=mat, bevel=0)
        for i, q in enumerate((-1, 0, 1)):
            b.cyl((q * L * .32 - L * .145, 0, .034), (q * L * .32 + L * .145, 0, .034), .026, segs=6, mat=BR if i % 2 else GN, bevel=0)
        for q in (-1, 1):
            for r in (-1, 1):
                bolt(b, T(q * L * .30, r * B * .52, .022), .013, BR)


def vent(b, m, w, h, n=4, mat=GN):
    """Dark slot field: n slats in a frame, +Z outwards."""
    with b.at(m):
        b.box((w, h, .03), mat="rubber", bevel=0)
        for i in range(n):
            with b.at(T(0, lerp(-h * .36, h * .36, i / (n - 1)), .018) @ R("X", 32)):
                b.box((w * .88, h / n * .62, .020), mat=mat, bevel=.004)


def front(w, top, bot, y, ridge):
    """Patch in front of the body with a centre crease. w(z) half width, y(z) depth, top/bot over u."""
    ft, fb = pl(top), pl(bot)
    fw, fy = pl(sorted(w)), pl(sorted(y))

    def P(u, v):
        z = lerp(ft(u), fb(u), v)
        return V(((2 * u - 1) * fw(z), fy(z) - ridge * (1 - abs(2 * u - 1)), z))
    return P


def front_project(w, y, ridge, z0, slope=.05):
    """Projector (x, y) -> point, normal for reliefs on a `front` patch."""
    fw, fy = pl(sorted(w)), pl(sorted(y))

    def pr(px, py):
        z = z0 + py
        hw = fw(z)
        n = V((ridge / hw * (1 if px > 1e-4 else -1 if px < -1e-4 else 0), -1, -slope)).normalized()
        return V((px, fy(z) - ridge * (1 - min(1, abs(px) / hw)), z)), n
    return pr


# ------------------------------------------------------------------ helm
def head_surf():
    return body_surf([
        (7.40, 7.40, .165, .330, .17, 0, -.01, .03), (7.52, 7.52, .250, .385, .27, 0, -.01, .05),
        (7.68, 7.68, .318, .405, .35, 0, -.01, .06), (7.84, 7.84, .340, .395, .39, 0, -.01, .05),
        (8.00, 8.00, .322, .350, .39, 0, -.01, .03), (8.12, 8.12, .250, .262, .31, 0, 0, .02),
        (8.20, 8.20, .145, .145, .18, 0, 0, 0), (8.235, 8.235, .02, .02, .02, 0, .01, 0)], n=2.7)


def helm(b):
    H = head_surf()
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .036, 0)):
            b.lathe([(.266, 7.15), (.225, 7.21), (.210, 7.58)], segs=20, mat=DK, caps=(False, False))
            for i in range(4):
                z = 7.225 + i * .066
                b.lathe([(.216, z), (.250, z + .014), (.250, z + .034), (.216, z + .048)], segs=20, mat="rubber", caps=(False, False))

        def side():
            b.hose([(.235, -.05, 7.17), (.272, -.10, 7.32), (.215, -.19, 7.48)], .028, segs=7, mat=BR, n=5)
            b.piston((.17, .25, 7.16), (.185, .22, 7.52), r=.032, segs=10)
        twice(b, side)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.055) for a in range(0, 360, 20)] for s in (7.45, 7.58, 7.76, 7.92, 8.06, 8.16)], mat=DK)
            b.plate(wrap(H, (-74, 74), 7.92, 7.68, -.030), us=9, vs=2, t=.012, mat="rubber", bevel=0, back=False)
        # inner hull: two hoops, coolant pipes and cable looms round the skull
        rib(b, H, 7.74, 62, 298, -.056, w=.06, h=.018, n=8)
        rib(b, H, 8.02, 64, 296, -.056, w=.05, h=.018, n=8)
        for a in (118, 242):
            duct(b, H, [(a, 7.60), (a + 8, 7.84), (a - 4, 8.10)], .016, -.050, mat=BR, segs=5)
        for a in (152, 166, 200):
            duct(b, H, [(a, 7.58), (a + 6, 7.84), (a, 8.12)], .014, -.048, segs=5)
        tear(b, H, -116, 7.90, .20, .13, 35, 1)
        tear(b, H, 142, 8.04, .22, .13, -25, 3)
        # skull
        armour(b, wrap(H, (54, 306), 8.222, [(0, 7.93), (.12, 7.90), (.18, 7.66), (.34, 7.58), (.5, 7.53), (.66, 7.58), (.82, 7.66), (.88, 7.90), (1, 7.93)]),
               us=[0, .12, .18, .28, .39, .5, .61, .72, .82, .88, 1], vs=[0, .16, .38, .68, 1], t=.040, trim=.028, sides="B", bevel=.006,
               rivets=[(.23, .86), (.77, .86), (.40, .90), (.60, .90)], rivet_r=.015, smooth=26, back=False)
        # brow visor: three facets that meet in a beak above the nose

        def brow_off(u, v):
            return .028 + .044 * max(0, 1 - abs(u - .5) * 3.0) + .026 * v
        armour(b, wrap(H, (-82, 82), [(0, 8.09), (.3, 8.17), (.5, 8.20), (.7, 8.17), (1, 8.09)],
                       [(0, 7.90), (.17, 7.840), (.41, 7.838), (.5, 7.745), (.59, 7.838), (.83, 7.840), (1, 7.90)], brow_off),
               us=[0, .17, .29, .41, .5, .59, .71, .83, 1], vs=[0, .33, .68, 1], t=.044, trim=.026, sides="LRB", bevel=.006, smooth=17,
               rivets=[(.09, .55), (.91, .55), (.235, .76), (.765, .76)], rivet_r=.015)
        # brow ridge: gold seams that run from the beak to the crest socket
        line = [H(0, s, .074 - .05 * max(0, s - 8.0)) for s in (7.83, 7.92, 8.02, 8.12, 8.19)]
        b.loft([[p + V((-.020, .006, 0)), p + V((0, -.020, .010)), p + V((.020, .006, 0)), p + V((0, .03, -.01))] for p in line], mat=G, smooth=20)

        line = [H(180, s, .012) for s in (8.19, 8.10, 7.98, 7.84, 7.70, 7.60)]
        seam(b, line, .020, side=(-1, 0, 0), h=.016)

        def side():
            # eye slit
            b.plate(wrap(H, (8, 47), [(0, 7.792), (1, 7.842)], [(0, 7.745), (.25, 7.750), (1, 7.812)], -.002), us=5, vs=2, t=.02, mat="glow", bevel=0, back=False)
            # recessed vent at the temple
            armour(b, wrap(H, (60, 96), [(0, 8.03), (1, 8.01)], [(0, 7.925), (1, 7.895)], .060), us=[0, .5, 1], vs=2, t=.05, trim=.018, mat="rubber", bevel=.004, inlay=False)
            for i in range(3):
                with b.at(aim(H(68 + i * 10, 7.965, .066), H(68 + i * 10, 7.965, .2), up=(0, .35, 1))):
                    b.box((.012, .075, .02), mat=GN, bevel=.003)
            # cheek guard with its hinge
            armour(b, wrap(H, ((49, 30), (112, 94)), [(0, 7.865), (.5, 7.895), (1, 7.860)], [(0, 7.56), (.34, 7.475), (1, 7.650)], lambda u, v: .058 + .012 * v),
                   us=[0, .34, .68, 1], vs=[0, .45, 1], t=.036, trim=.026, bevel=.006, rivets=[(.80, .30), (.28, .76), (.80, .74)], rivet_r=.015)
            b.hub(T(.375, .085, 7.79) @ R("Y", 90), .088, .10, mat=GN, bolts=6, segs=16)
            # breathing slots
            for i in range(3):
                a = 20 + i * 7
                p, q = H(a, 7.66 - .01 * i, .060 - .010 * i), H(a, 7.555 + .004 * i, .050 - .008 * i)
                with b.at(aim(p, q, up=p - V((0, 0, p.z)))):
                    b.box((.016, .022, (q - p).length), mat="rubber", bevel=.003, center=False)
        twice(b, side)
        # face guard: a steep wedge

        def face_off(u, v):
            k = max(0, 1 - abs(u - .5) * 2.6)
            return .016 + .072 * k * (1 - .40 * v)
        armour(b, wrap(H, (-54, 54), [(0, 7.800), (.20, 7.755), (.41, 7.740), (.5, 7.700), (.59, 7.740), (.80, 7.755), (1, 7.800)],
                       [(0, 7.62), (.22, 7.500), (.40, 7.428), (.5, 7.395), (.60, 7.428), (.78, 7.500), (1, 7.62)], face_off),
               us=[0, .20, .32, .41, .5, .59, .68, .80, 1], vs=[0, .3, .65, 1], t=.036, trim=.024, bevel=.006, sides="TB", smooth=17)
        # crest: socket and swept plumes
        with b.at(T(0, -.115, 8.225) @ R("X", 14)):
            b.box((.125, .30, .095), mat=G, bevel=.007, taper=(.60, .76))
            b.lathe([(.058, .02), (.068, .055), (.068, .10), (.050, .12)], segs=12, mat=BR)
        root = V((0, -.145, 8.285))
        plumes = [
            (.03, [(.030, -.150, 8.50), (.075, -.01, 8.78), (.100, .36, 8.996)], .125, (.55, .85, 0)),
            (-.03, [(-.030, -.150, 8.50), (-.085, .02, 8.74), (-.125, .46, 8.900)], .120, (-.55, .85, 0)),
            (.05, [(.065, -.075, 8.45), (.170, .14, 8.63), (.235, .66, 8.760)], .112, (.85, .6, 0)),
            (-.05, [(-.065, -.075, 8.45), (-.175, .12, 8.60), (-.250, .62, 8.700)], .112, (-.85, .6, 0)),
            (.06, [(.085, -.02, 8.39), (.190, .20, 8.46), (.250, .68, 8.500)], .085, (.9, .3, .3)),
            (-.06, [(-.085, -.02, 8.39), (-.190, .20, 8.46), (-.250, .68, 8.500)], .085, (-.9, .3, .3))]
        for x, pts, w, sd in plumes:
            feather(b, [root + V((x * .5, 0, 0))] + pts, w, thick=.026, notches=4, n=6, side=sd, bite=.15)


# ------------------------------------------------------------------ torso
def chest_surf():
    return body_surf([
        (5.90, 5.90, .60, .50, .46), (6.10, 6.10, .79, .65, .56), (6.35, 6.35, .94, .77, .64), (6.60, 6.60, 1.01, .81, .68),
        (6.85, 6.85, 1.02, .76, .68), (7.05, 7.05, .90, .60, .61), (7.20, 7.20, .64, .43, .48)], n=3.5)


def waist_surf():
    return body_surf([
        (5.20, 5.20, .70, .54, .48), (5.45, 5.45, .645, .50, .45), (5.70, 5.70, .630, .50, .45), (5.95, 5.95, .680, .55, .50),
        (6.15, 6.15, .760, .62, .56)], n=2.7)


def hip_surf():
    return body_surf([
        (4.20, 4.20, .16, .26, .26), (4.45, 4.45, .34, .44, .44), (4.75, 4.75, .62, .58, .56), (5.05, 5.05, .80, .66, .62),
        (5.35, 5.35, .86, .68, .63), (5.66, 5.66, .82, .64, .59)], n=2.8)


def kite(b, inner, outer, crest, d, mat=G):
    """Bent diamond frame; each argument: four points top, right-hand side, bottom, left-hand side."""
    out = V((0, -1, 0))
    b.loft([[p - out * d for p in outer], [p + out * d * .4 for p in outer], [p + out * d for p in crest],
            [p + out * d * .3 for p in inner], [p - out * d * .6 for p in inner]],
           mat=mat, caps=(False, False), bevel=.006, angle=12, smooth=20)


def torso(b):
    C, W_, Hp = chest_surf(), waist_surf(), hip_surf()
    # ---- chest
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        with b.hidden():
            b.loft([[C(a, s, -.08) if not (-40 < ((a + 180) % 360 - 180) < 40 and s > 6.1) else C(a, s, -.34)
                     for a in range(0, 360, 15)] for s in (5.95, 6.12, 6.35, 6.6, 6.85, 7.05, 7.17)], mat=DK)
        # inner hull of the chest: frames, feed pipes, rams and cable looms between shell and armour
        for z_, a0, a1 in ((6.20, 26, 86), (6.48, 24, 90), (6.72, 24, 88), (6.95, 22, 80)):
            for s in (-1, 1):
                rib(b, C, z_, s * a0, s * a1, -.072, w=.085, h=.030, n=5)
        for s in (-1, 1):
            duct(b, C, [(s * 33, 6.46), (s * 35, 6.70), (s * 31, 7.02)], .030, -.058, mat=BR)
            duct(b, C, [(s * 47, 6.10), (s * 52, 6.50), (s * 45, 7.00)], .024, -.052)
            duct(b, C, [(s * 53, 6.10), (s * 58, 6.50), (s * 51, 7.00)], .018, -.050)
            ram(b, C(s * 68, 6.14, -.060), C(s * 66, 6.66, -.056), .034)
            duct(b, C, [(s * 78, 6.24), (s * 76, 6.55), (s * 79, 6.92)], .026, -.056, mat="copper")
            duct(b, C, [(s * 100, 6.22), (s * 104, 6.50), (s * 100, 6.80)], .028, -.058, mat=BR)
            duct(b, C, [(s * 114, 6.24), (s * 118, 6.50), (s * 112, 6.80)], .024, -.056)
            for z_ in (6.42, 6.72):
                rib(b, C, z_, s * 94, s * 174, -.072, w=.080, h=.028, n=6)
            duct(b, C, [(s * 140, 6.30), (s * 144, 6.60), (s * 138, 6.96)], .030, -.060, mat=BR)
            duct(b, C, [(s * 154, 6.28), (s * 158, 6.60), (s * 152, 7.00)], .022, -.054)
            b.plate(wrap(C, (-34, 34), 6.98, 6.14, -.30), us=5, vs=[0, .33, .36, .66, .69, 1], t=.04, mat="leather", bevel=.008, back=False)
        with b.at(T(0, .036, 0)):
            b.lathe([(.370, 7.12), (.440, 7.14), (.470, 7.30), (.455, 7.31), (.400, 7.20)], segs=24, mat=DK, caps=(False, False))

        tear(b, C, -50, 6.52, .36, .22, 50, 0)
        tear(b, C, -152, 6.66, .28, .17, -35, 1)
        tear(b, C, 62, 6.36, .24, .13, -60, 2)

        def side():
            # shoulder yoke: drum, ribbed seat and two struts
            b.cyl((.62, .04, 6.70), (1.25, .04, 6.70), .285, segs=22, mat=DK)
            with b.at(T(0, .04, 6.70) @ R("Y", 90)):
                b.lathe([(.30, .88), (.43, .90), (.46, .93), (.46, .99), (.37, 1.00), (.37, 1.04), (.45, 1.05), (.45, 1.11), (.36, 1.13)], segs=18,
                        mats=[DK, DK, GN, DK, DK, GN, GN, DK], caps=(False, False))
            for k in range(6):
                a = math.radians(k * 60 + 15)
                b.rivet(T(1.112, .04 + .405 * math.cos(a), 6.70 + .405 * math.sin(a)) @ R("Y", 90), .022, BR, segs=5)
            b.piston((.60, -.38, 6.36), (1.20, -.20, 6.56), r=.048)
            b.cyl((1.10, .04, 6.98), (1.10, .04, 7.14), .135, segs=12, mat=GN, bevel=0)
            # upper chest plate
            armour(b, wrap(C, (13, 80), [(0, 7.125), (.45, 7.165), (1, 7.060)], [(0, 6.745), (.36, 6.815), (1, 6.925)],
                           lambda u, v: .030 + .016 * v), us=[0, .18, .36, .6, .8, 1], vs=[0, .5, 1],
                   rivets=[(.16, .74)], rows="T6", back=False)
            # great breastplate, its outer corner hangs over the ribs
            pec = armour(b, wrap(C, (17, 88), [(0, 6.715), (.36, 6.785), (1, 6.900)], [(0, 6.40), (.28, 6.42), (.42, 6.29), (.84, 5.96), (1, 6.12)],
                                 lambda u, v: .022 + .034 * max(0, 1 - abs(v - .36) * 2.4) + .050 * v * v),
                         us=[0, .14, .28, .42, .55, .70, .84, 1], vs=[0, .36, .78, 1], trim=.046, smooth=12,
                         rivets=[(.20, .20), (.90, .22)], rows="B8 L2", back=False)
            clasp(b, pec(.60, .06, .03), w=.20, h=.10, d=.07)
            # flank
            armour(b, wrap(C, (92, 127), [(0, 6.82), (1, 6.84)], [(0, 6.24), (.5, 6.14), (1, 6.26)], .0), us=[0, .5, 1], vs=[0, .5, 1],
                   rivets=[(.5, .22), (.5, .80)], back=False)
            # trapezius plate between collar and shoulder
            P = net([[(.46, -.22, 7.19), (.50, .04, 7.25), (.46, .28, 7.22)], [(.70, -.28, 7.13), (.74, .04, 7.18), (.70, .30, 7.15)],
                     [(.93, -.26, 7.03), (.97, .04, 7.07), (.93, .28, 7.05)]])
            armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.044, trim=.032, rivets=[(.5, .24), (.5, .78)], back=False)
            # collar wing
            K = body_surf([(7.10, 7.10, .47, .42, .43, 0, .04), (7.56, 7.56, .53, .47, .50, 0, .05)], n=2.6)
            armour(b, wrap(K, (31, 174), [(0, 7.34), (.16, 7.43), (.50, 7.56), (.8, 7.57), (1, 7.50)], [(0, 7.16), (1, 7.13)]),
                   us=[0, .16, .33, .5, .66, .82, 1], vs=3, t=.046, trim=.034, sides="TLR", rivets=[(.09, .55), (.42, .55), (.90, .55)], smooth=28)
            # shoulder blades
            armour(b, wrap(C, (129, 176.5), [(0, 7.00), (1, 7.12)], [(0, 6.38), (.5, 6.24), (1, 6.12)], .012), us=[0, .25, .5, .75, 1],
                   vs=[0, .33, .66, 1], rows="T4 B4", back=False)
            # chest exhaust below the breastplate, pointing down
            p, d = V(SP.thrusters["thruster_chest_L"][0]), V(SP.thrusters["thruster_chest_L"][1]).normalized()
            with b.at(T(*p), S(1.35)):
                nozzle(b, aim(d * -.155, (0, 0, 0)), .098, .155, segs=12)
            b.cyl(p - d * .24, p - d * .42, .105, .15, segs=14, mat=GN, bevel=.008)
            # main thruster on the back: housing that grows out of the shoulder blade
            p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
            with b.at(T(*p), S(2.15)):
                o = V((0, 0, 0))
                nozzle(b, aim(d * -.13, o), .112, .235, segs=16)
                with b.at(aim(d * -.13, o)):
                    b.lathe([(.080, -.050), (.092, -.045), (.092, -.022), (.080, -.017)], segs=16, mat=BR, caps=(False, False), smooth=20)
                    for q in (-1, 1):
                        b.piston((q * .108, .01, -.17), (q * .116, .01, .085), r=.0135, segs=6)
                housing = net([[(-.190, -.205, .345), (-.060, -.165, .375), (.085, -.255, .335)], [(-.185, -.040, .235), (-.045, .020, .255), (.095, -.085, .225)],
                               [(-.140, .030, .125), (-.022, .066, .105), (.100, -.020, .115)]])
                b.plate(housing, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.019, bevel=.004, flip=True, smooth=24,
                        rivets=[(.16, .14), (.84, .14)], rivet_r=.010)
        twice(b, side)
        # throat plate
        K = body_surf([(7.00, 7.00, .56, .56, .3), (7.16, 7.16, .50, .46, .3), (7.45, 7.45, .47, .42, .3)], n=2.4)
        armour(b, wrap(K, (-34, 34), [(0, 7.36), (.5, 7.30), (1, 7.36)], [(0, 7.12), (.5, 6.98), (1, 7.12)], .030), us=[0, .25, .5, .75, 1],
               vs=[0, .5, 1], t=.044, trim=.034, rivets=[(.14, .5), (.86, .5)])
        # spine ridge and cape yoke; the back stays free of tanks and pipes
        spine = net([[(.11, .630, 7.15), (0, .705, 7.17), (-.11, .630, 7.15)], [(.17, .735, 6.80), (0, .830, 6.80), (-.17, .735, 6.80)],
                     [(.12, .705, 6.40), (0, .805, 6.38), (-.12, .705, 6.40)], [(.06, .600, 6.08), (0, .665, 5.97), (-.06, .600, 6.08)]])
        armour(b, spine, us=[0, .5, 1], vs=[0, .17, .3333, .5, .6667, .85, 1], trim=.032, rivets=[(.5, .12)], back=False)
        yoke = net([[(.50, .60, 7.125), (.24, .735, 7.135), (0, .785, 7.14), (-.24, .735, 7.135), (-.50, .60, 7.125)],
                    [(.48, .665, 6.975), (.24, .800, 6.965), (0, .850, 6.935), (-.24, .800, 6.965), (-.48, .665, 6.975)]])
        armour(b, yoke, us=[0, .25, .5, .75, 1], vs=2, trim=0, mat=G, rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_mat=BR)
        # cape clasp on the left collarbone
        with b.at(aim((.735, -.590, 7.050), (.79, -.94, 7.22)), S(2.25)):
            b.lathe([(.070, -.05), (.078, 0), (.078, .012), (.066, .022), (.058, .012), (.030, .012), (.022, .024), (0, .027)], segs=22, mat=G)
            E.stamp(b, E.star4(.090), T(0, 0, .011), 1, .009, mat=BR, bevel=.0015)
            for i in range(8):
                a = math.radians(45 * i + 22)
                b.rivet(T(.044 * math.cos(a), .044 * math.sin(a), .012), .006, "filigree", segs=5)
    # ---- hatch with the Aether crystal
    with b.bone("hatch"):
        armour(b, wrap(C, (-21, 21), [(0, 7.08), (.5, 7.02), (1, 7.08)], [(0, 6.44), (.25, 6.33), (.5, 6.215), (.75, 6.33), (1, 6.44)],
                       lambda u, v: .082 + .040 * max(0, 1 - abs(u - .5) * 2)), us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.06, trim=.038,
               rivets=[(.12, .10), (.88, .10), (.15, .88), (.85, .88)], back=False)
        pts = lambda x, zt, zb, ys, yt, yb: [V((0, yt, zt)), V((-x, ys, 6.64)), V((0, yb, zb)), V((x, ys, 6.64))]
        kite(b, pts(.200, 6.970, 6.350, -.915, -.850, -.880), pts(.325, 7.270, 6.225, -.870, -.540, -.745),
             pts(.255, 7.090, 6.285, -.910, -.745, -.840), .060)
        with b.at(T(0, -.880, 6.66) @ R("X", 87)):
            b.gem(.39, .615, .115)
        for x, z, y in ((0, 7.10, -.752),):
            with b.at(aim((0, y - .015, z), (0, y - 1, z))):
                E.stamp(b, E.star4(.052), T(), 1, .016, mat=BR, bevel=.002)

        def side():
            b.cyl((.10, -.545, 7.105), (.27, -.520, 7.105), .042, segs=12, mat=G, bevel=.008)
            b.rivet(aim((.290, -.915, 6.64), (.32, -1.3, 6.64)), .024, BR)
        twice(b, side)
    # ---- plackart: the free seat on the belly, carried by the chest (bone of trophy_mount_torso)
    with b.bone("spine_upper"):
        shield_zone(b, (0, -.80, 5.86), (0, -1, 0), .36, .30)
        shield_zone(b, (0, -.90, 6.62), (0, -1, 0), .34, .40)
        belly = armour(b, seat_torso(), us=[0, .25, .5, .75, 1], vs=[0, .3333, .6667, 1], t=.056, trim=.036, smooth=16, inlay=False, back=False)
        for s in (.10, .90):
            for v in (.30, .68):
                bolt(b, belly(s, v), .016)["armour"] = True
        pad(b, torso_field(), t=.040, trim=.026, back=False)
        for s in (-1, 1):        # brackets to the ribs
            b.cyl((s * .30, -.50, 6.16), (s * .33, -.66, 6.06), .040, segs=8, mat=GN, bevel=0)
    # ---- abdomen
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, s, -.045) for a in range(0, 360, 18)] for s in (5.24, 5.45, 5.70, 5.95, 6.13)], mat="rubber")

        def side():
            rows = [(6.125, 5.945), (5.930, 5.720), (5.705, 5.500)]
            for i, (z0, z1) in enumerate(rows):
                b.plate(wrap(W_, (22, 33), z0, z1, .012), us=2, vs=[0, .5, 1], t=.045, mat=GN, bevel=.006, back=False)
                b.plate(wrap(W_, (36, 66), [(0, z0 - .01), (1, z0 + .03)], [(0, z1 - .01), (.5, z1 - .02), (1, z1 + .03)], .006), us=[0, .5, 1], vs=[0, .5, 1],
                        t=.045, mat=DK, bevel=.006, back=False)
                b.plate(wrap(W_, (70, 108), [(0, z0 + .03), (1, z0 + .05)], [(0, z1 + .03), (1, z1 + .05)], -.002), us=[0, .5, 1], vs=[0, .5, 1],
                        t=.045, mat=GN if i == 1 else DK, bevel=.006, back=False)
                b.rivet(aim(W_(51, (z0 + z1) / 2, .006), W_(51, (z0 + z1) / 2, .5)), .020, BR)
            b.piston((.435, -.470, 5.50), (.545, -.520, 6.05), r=.040)
            b.tube([W_(34, s, .010) for s in (5.50, 5.66, 5.82, 5.98, 6.12)], .020, segs=6, mat=BR)
            b.tube([W_(68, s, .004) for s in (5.52, 5.72, 5.92, 6.12)], .016, segs=5, mat=BR)
            b.hose([(.50, .36, 5.40), (.64, .42, 5.72), (.56, .46, 6.06)], .046, segs=7, mat="rubber", ribs=.115, n=5)
            # kidney plate
            armour(b, wrap(W_, (112, 152), [(0, 5.94), (1, 5.98)], [(0, 5.66), (.5, 5.60), (1, 5.66)], .018), us=[0, .5, 1], vs=[0, .5, 1], t=.044, trim=.032,
                   rivets=[(.5, .5)], back=False)
            duct(b, W_, [(120, 5.64), (126, 5.80), (121, 5.94)], .026, -.040, mat=BR)
            duct(b, W_, [(136, 5.64), (142, 5.80), (138, 5.94)], .022, -.038)
        twice(b, side)
        b.loft([[Hp(a, 5.565, .005) for a in range(0, 360, 18)], [W_(a, 5.66, .050) for a in range(0, 360, 18)], [W_(a, 5.72, -.01) for a in range(0, 360, 18)]],
               mat="rubber", caps=(False, False))
        for i in range(4):
            with b.at(T(0, .455 + .022 * abs(i - 1.2), 5.46 + i * .172)):
                b.box((.22, .15, .135), mat=GN, bevel=.008, taper=(.8, .7))
    # ---- hips
    with b.bone("pelvis"):
        connector(b, SP, "hip", "torso")
        with b.mirrored():
            connector(b, SP, "hip", "torso")
        with b.hidden():
            b.loft([[Hp(a, s, -.04) for a in range(0, 360, 18)] for s in (4.24, 4.45, 4.75, 5.05, 5.35, 5.62)], mat=DK)

        # inner hull of the hips: one frame, pipes behind the belt and the joint plates
        for s in (-1, 1):
            rib(b, Hp, 5.44, s * 28, s * 174, -.034, w=.11, h=.026, n=9)
            for a, r, m in ((36, .028, BR), (47, .022, "rubber"), (57, .022, "rubber"), (126, .028, BR), (139, .022, "rubber")):
                duct(b, Hp, [(s * a, 4.96), (s * (a + 2), 5.12), (s * a, 5.27)], r, -.030, mat=m, n=1)

        tear(b, Hp, 44, 5.14, .20, .12, 20, 3)

        def side():
            # belt: bolted blocks with clasps
            for j, (a0, a1, o) in enumerate(((25, 56, .055), (59, 101, .040), (104, 139, .040), (142, 177, .050))):
                pt = armour(b, wrap(Hp, (a0, a1), 5.655, [(0, 5.295), (.5, 5.255), (1, 5.295)], o), us=[0, .5, 1], vs=[0, .5, 1], t=.060, trim=.034,
                            rows="T2 B2", back=False)
                clasp(b, pt(.5, .42, .035), w=.15, h=.19, d=.085, mat=BR if j % 2 else G)
            # plates in front of the hip joint
            armour(b, wrap(Hp, (29, 62), 5.24, [(0, 4.78), (1, 4.98)], .018), us=[0, .5, 1], vs=[0, .5, 1], t=.046, trim=.034, rivets=[(.5, .25)], back=False)
            armour(b, wrap(Hp, (118, 150), 5.24, [(0, 4.94), (1, 4.84)], .018), us=[0, .5, 1], vs=[0, .5, 1], t=.046, trim=.034, rivets=[(.5, .5)], back=False)
        twice(b, side)
        # buckle, chevron and tabard
        w, y = [(5.70, .235), (5.44, .290), (5.30, .290)], [(5.70, -.680), (5.30, -.735)]
        armour(b, front(w, [(0, 5.655), (.5, 5.620), (1, 5.655)], [(0, 5.45), (.5, 5.345), (1, 5.45)], y, .034), us=[0, .25, .5, .75, 1], vs=[0, .5, 1],
               trim=.034, rivets=[(.16, .50), (.84, .50)], back=False)
        w, y = [(5.55, .49), (5.20, .47), (4.6, .47)], [(5.55, -.640), (5.20, -.740), (4.60, -.800)]
        armour(b, front(w, [(0, 5.52), (.5, 5.40), (1, 5.52)], [(0, 5.20), (.25, 4.945), (.5, 4.66), (.75, 4.945), (1, 5.20)], y, .088),
               us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .33, .66, 1], trim=.048, rivets=[(.10, .24), (.90, .24), (.10, .74), (.90, .74), (.33, .80), (.67, .80)], back=False)
        w, y = [(5.2, .36), (4.70, .440), (4.25, .415), (3.7, .36)], [(5.2, -.655), (4.70, -.735), (4.25, -.790), (3.70, -.810)]
        armour(b, front(w, 2 * [(0, 5.15)] + [(1, 5.15)], [(0, 4.26), (.5, 3.74), (1, 4.26)], y, .075), us=[0, .2, .35, .5, .65, .8, 1],
               vs=[0, .25, .47, .7, .87, 1], trim=.046, rows="L6 R6")
        E.stamp(b, E.fleur_de_lis(), None, .50, .017, project=front_project(w, y, .075, 4.245), bevel=.003)
        # rear skirt: centre plate over two side plates

        def side():
            armour(b, wrap(body_surf([(5.25, 5.25, .86, .6, .66), (4.5, 4.5, .96, .6, .86), (4.0, 4.0, .98, .6, .94)], n=2.7), (136, 170), 5.22,
                           [(0, 4.44), (.5, 4.22), (1, 4.34)]), us=[0, .5, 1], vs=[0, .33, .66, 1], t=.048, trim=.040, rivets=[(.5, .14), (.16, .80), (.84, .80)])
        twice(b, side)
        rear = net([[(.34, .665, 5.24), (0, .735, 5.24), (-.34, .665, 5.24)], [(.40, .845, 4.60), (0, .935, 4.60), (-.40, .845, 4.60)],
                    [(.27, .930, 4.18), (0, 1.010, 3.96), (-.27, .930, 4.18)]])
        armour(b, rear, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], trim=.044, rivets=[(.12, .12), (.88, .12), (.14, .84), (.86, .84)])


def torso_arm_rings(b):
    with b.bone("spine_upper"):
        connector(b, SP, "arm", "torso")
        with b.mirrored():
            connector(b, SP, "arm", "torso")


# ------------------------------------------------------------------ shoulder (left)
def pauldron_surf():
    x, y, z = SP.shoulder
    c = x + .10
    return body_surf([(0, 7.50, .04, .04, .04, c, y), (.08, 7.47, .27, .32, .32, c, y), (.2, 7.385, .47, .52, .52, c, y), (.45, 7.16, .68, .67, .66, c, y),
                      (.75, 6.87, .83, .75, .73, c, y), (1, 6.62, .92, .78, .76, c, y), (1.3, 6.31, .93, .77, .75, c, y), (1.6, 6.00, .88, .72, .70, c, y),
                      (1.8, 5.80, .84, .68, .66, c, y)], n=2.6)


def shoulder(b, left=False):
    """Right: crown and two lames. Left: crown with the free seat in front, open towards the arm; the mantle hangs below."""
    x, y, z = SP.shoulder
    D = pauldron_surf()
    with b.bone("shoulder.L"), b.at(shoulder_xf()):
        # carrier on the torso bracket
        b.cyl((1.10, y, 7.12), (1.10, y, 7.24), .112, segs=10, mat=GN, bevel=0)
        with b.at(T(1.24, y, 7.235)):
            b.box((.46, .22, .09), mat=DK, bevel=.007)
        with b.hidden():
            b.plate(wrap(D, (-30, 210), .10, .80 if left else 1.05, -.085), us=9, vs=4, t=.02, mat=DK, bevel=0)
        # inner hull: two bows, a feed pipe and a cable over the liner
        rib(b, D, .62, -12, 192, -.082, w=.085, h=.030, n=8)
        duct(b, D, [(-6, .30), (14, .48), (20, .76)], .026, -.066, mat=BR, segs=5)
        duct(b, D, [(40, .34), (62, .52), (76, .78)], .020, -.062, segs=5)
        duct(b, D, [(140, .34), (118, .52), (104, .78)], .020, -.062, segs=5)
        if not left:
            duct(b, D, [(186, .30), (168, .48), (160, .76)], .026, -.066, mat=BR, segs=5)
            rib(b, D, 1.08, 2, 178, -.150, w=.075, h=.026, n=7)
        # crown: a heavy dome whose rim flares out

        def flare(u, v):
            if left:
                return .026 + (.030 + .090 * math.exp(-((u - .5) / .20) ** 2)) * v * v
            return .030 + (.050 + .170 * math.exp(-((u - .5) / .17) ** 2)) * v * v
        rim = [(0, .62), (.18, .85), (.27, .93), (.43, .860), (.5, .850), (.57, .860), (.73, .93), (.82, .85), (1, .62)] if left else \
            [(0, .62), (.18, .84), (.36, .95), (.5, 1.10), (.64, .95), (.82, .84), (1, .62)]
        crown = wrap(D, ((-64, -28), (244, 208)), .09, rim, flare)
        armour(b, crown,
               us=[0, .09, .18, .27, .36, .43, .5, .57, .64, .73, .82, .91, 1], vs=[0, .2, .42, .68, 1], t=.060, trim=.050, bevel=.005, smooth=26,
               rows="B14")
        # applied centre plate that runs from the neck to the tip
        tip = pl([(0, .66), (.5, .84), (1, .66)])

        def applied(u, v):
            cu, cv = lerp(.415, .585, u), lerp(.10, tip(u), v)
            p = crown(cu, cv)
            return p + V((p.x - (x + .1), p.y - y, .55)).normalized() * .030
        armour(b, applied, us=[0, .09, .5, .91, 1], vs=[0, .25, .5, .75, 1], t=.05,
                     trim=.034, rivets=[(.16, .16), (.84, .16), (.5, .80)], back=False)
        if left:
            pad(b, seat_shoulder(), t=.050, trim=.026, back=False)
        # raised plate towards the neck
        N_ = body_surf([(0, 7.03, .66, .64, .62, x + .07, y), (1, 7.66, .58, .50, .48, x + .07, y)], n=2.5)
        armour(b, wrap(N_, (326, 214), [(0, .36), (.25, .82), (.5, 1.0), (.75, .82), (1, .36)], .0), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                      vs=[0, .5, 1], t=.050, trim=.042, sides="TLR", flip=True, rivets=[(.25, .55), (.75, .55), (.5, .5)])
        # gold seams on the dome
        for u in (.36, .64):
            ridge = [crown(u, v) for v in (.05, .2, .42, .68, .93)]
            p = ridge[2]
            seam(b, ridge, .024, side=(-(p.y - y), p.x - (x + .1), 0), h=.020)
        if left:
            return
        # two lames
        for i, (s0, s1, o) in enumerate(((.90, 1.36, -.060), (1.24, 1.72, -.120))):
            lame = armour(b, wrap(D, (-6 + 10 * i, 186 - 10 * i), s0, [(0, s1 - .18), (.25, s1 - .03), (.5, s1 + .07), (.75, s1 - .03), (1, s1 - .18)],
                           lambda u, v, o=o: o + .070 * v),
                   us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .4, .75, 1], t=.048, trim=.044, sides="BLR",
                   rows="B10 L2 R2", smooth=26)
            if i == 0:                       # latches that tie the two lames together
                for u in (.085, .915):
                    clasp(b, lame(u, .86, .01), w=.08, h=.17)


def shoulder_l(b):
    shoulder(b, left=True)


def boiler(b):
    """Two copper boilers with a brass pipe bridge on the rear of the left pauldron (removable)."""
    x, y, z = SP.shoulder
    with b.bone("shoulder.L"):
        a, c = V((1.19, .46, 7.44)), V((1.85, .44, 7.40))
        # saddle
        with b.at(aim((1.17, .45, 7.205), (1.87, .43, 7.10), up=(0, 0, 1))):
            b.box((.30, .10, .72), mat=GN, bevel=.006, center=False)
        for p, h in ((a, .47), (c, .51)):
            b.cyl(p - V((0, 0, .36)), p + V((0, 0, .01)), .215, .235, segs=14, mat=GN, bevel=.005)
            tank(b, p, .265, h, k=1.7, segs=14, rivets=6)
            # band with a buckle
            with b.at(T(p.x, p.y - .285, p.z + h * .50)):
                b.box((.10, .05, .12), mat=BR, bevel=.005)
        ta, tc = a.z + .47 + .10, c.z + .51 + .10
        pipe(b, [(c.x, c.y, tc), (c.x - .01, c.y, tc + .15), (c.x - .15, c.y, tc + .19), (c.x - .28, c.y, tc + .27), (c.x - .40, c.y, tc + .385),
                 (c.x - .53, c.y + .01, tc + .33), (a.x + .03, a.y, ta + .17), (a.x, a.y, ta)], .056, collars=(0, 2, 5, -1), n=3, segs=8)
        # down pipe on the outer boiler and a pressure gauge
        pipe(b, [(a.x - .10, a.y - .02, ta - .03), (a.x - .24, a.y - .06, ta - .02), (a.x - .305, a.y - .08, ta - .14), (a.x - .305, a.y - .08, a.z + .16), (a.x - .22, a.y - .05, a.z + .06)],
             .030, collars=(1, 3), n=3, segs=6)
        with b.at(aim((c.x + .05, c.y - .25, c.z + .36), (c.x + .12, c.y - .70, c.z + .42))):
            b.lathe([(.05, -.04), (.082, .0), (.082, .045), (.066, .050), (.064, .030), (0, .030)], segs=14, mats=[BR, BR, BR, BR, IV], caps=(False, False))
            b.box((.010, .050, .012), mat=DK, bevel=0)


# ------------------------------------------------------------------ arm (left)
def forearm_surf(x, y):
    return body_surf([(5.60, 5.60, .34, .37, .41, x, y), (5.28, 5.28, .455, .49, .52, x, y), (4.98, 4.98, .495, .53, .55, x, y), (4.68, 4.68, .462, .465, .475, x, y),
                      (4.44, 4.44, .400, .415, .415, x, y), (4.22, 4.22, .425, .445, .445, x, y), (4.02, 4.02, .435, .455, .455, x, y)], n=3.3)


def knuckle_finger(b, pts, w, t, mat=DK, guard=None):
    """Finger of round-nosed links that lap over each joint; a pin head only where the side is open."""
    out = {-.072: (-1,), .072: (1,)}.get(round(V(pts[0]).y, 3), () if guard else (-1, 1))
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        p, q = V(p), V(q)
        L, s, h = (q - p).length, 1 - .07 * i, t * .5
        hw = w * s * (.50 if i != 1 else .44)
        o = [(-h * .90, -h * .30), (-h * .40, -h * .90), (h * .40, -h * .90), (h * .86, -h * .30), (h * .80, L * .80), (-h * .92, L * .80)]
        with b.at(aim(p, q, up=(0, 1, 0))):
            with b.at(T(0, hw, 0) @ R("X", 90)):
                b.prism(o, hw * 2, mat=mat, bevel=w * .07 if i < 2 and guard else 0)
            for sd in out:
                with b.at(T(0, sd * hw, 0) @ R("X", -90 * sd)):
                    b.lathe([(h * .54, -.001), (h * .46, h * .20)], segs=6, mat=BR, caps=(False, True), smooth=20)
            if guard and i < 2:
                with b.at(T(-h * 1.02, 0, L * .44)):      # on the back of the hand
                    b.box((t * .26, w * .84 * s, L * .62), mat=guard, bevel=w * .07, taper=(1, .85))


def gauntlet(b, k, grip):
    """The shared hand with Bastion's own finger links."""
    shared, MK.finger = MK.finger, knuckle_finger
    try:
        hand(b, k, grip=grip)
    finally:
        MK.finger = shared


def arm(b, left=True):
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        with b.bone("upper_arm.L"):
            b.cyl((x, y, z - .18), (x, y, ez + .12), .195, .165, segs=18, mat=DK)
            for zz in (6.30, 6.19, 6.08):
                with b.at(T(x, y, zz)):
                    b.lathe([(.19, -.036), (.225, -.018), (.225, .018), (.19, .036)], segs=18, mat="rubber", caps=(False, False))
            U = upper_surf(x, y, left)
            if left:       # cap on the shoulder ball: this side has no lames that hide it
                with b.at(T(x + .345, y, z) @ R("Y", 90)):
                    b.lathe([(.255, -.10), (.255, .010), (.235, .030), (.190, .030), (.180, .012), (.085, .012), (.075, .040), (0, .046)], segs=16,
                            mats=[GN, GN, G, G, DK, DK, BR], caps=(False, False), smooth=25)
                    for i in range(6):
                        a = math.radians(60 * i)
                        bolt(b, T(.132 * math.cos(a), .132 * math.sin(a), .012), .016, BR)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            # inner hull: two frames, feed pipe, cables
            for z_ in (5.98, 5.80):
                rib(b, U, z_, 24, 336, -.088, w=.055, h=.022, n=9)
            duct(b, U, [(44, 6.24), (40, 6.08), (46, 5.92)], .028, -.078, mat=BR)
            duct(b, U, [(78, 6.28), (84, 6.06), (78, 5.80)], .024, -.078)
            duct(b, U, [(132, 6.24), (128, 6.08), (134, 5.92)], .028, -.078, mat="copper")
            duct(b, U, [(250, 6.10), (256, 5.94), (250, 5.78)], .024, -.084)
            armour(b, wrap(U, (16, 172), [(0, 6.28), (.5, 6.44), (1, 6.28)], [(0, 5.92), (.25, 5.84), (.5, 5.66), (.75, 5.84), (1, 5.92)]),
                        us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .5, 1], t=.048, trim=.038, rivets=[(.10, .5), (.90, .5), (.30, .76), (.70, .76)])
            if left:
                pad(b, seat_upper(), t=.046, trim=.026, back=False)
            else:
                armour(b, wrap(U, (62, 118), [(0, 6.16), (.5, 6.24), (1, 6.16)], [(0, 5.98), (.5, 5.86), (1, 5.98)], .050), us=[0, .5, 1], vs=[0, .5, 1], t=.05, trim=.028,
                       rivets=[(.5, .5)], back=False)
            armour(b, wrap(U, (192, 344), [(0, 6.14), (.5, 6.18), (1, 6.14)], [(0, 5.80), (.5, 5.70), (1, 5.80)], -.020), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.044,
                   trim=.034, rivets=[(.14, .5), (.86, .5)])

            def side():
                strut(b, (x + .100, y - .275, 6.02), (x + .100, y - .245, ez + .06), .056)
                with b.at(T(x + .215, y, ez + .10)):
                    b.box((.062, .26, .44), mat=GN, bevel=.006, taper=(1, .8))
            twice(b, side, x)
            b.hose([(x - .10, y + .24, 6.02), (x - .15, y + .34, 5.72), (x - .08, y + .30, 5.34)], .040, segs=7, mat="rubber", ribs=.10, n=5)
        with b.bone("forearm.L"):
            b.hub(T(x, y, ez) @ R("Y", 90), .205, .60, mat=DK, bolts=6, segs=14)
            b.cyl((x, y, ez), (x, y, wz + .05), .185, .150, segs=16, mat=DK)
            F = forearm_surf(x, y)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            # inner hull: frames under the vambrace, two rams, pipes and the cable loom to the hand
            for z_, o in ((5.10, -.070), (4.88, -.070)):
                rib(b, F, z_, 0, 360, o, w=.075, h=.026, n=12)
            ram(b, F(66, 5.16, -.110), F(62, 4.82, -.105), .040)
            ram(b, F(118, 5.16, -.110), F(122, 4.82, -.105), .040)
            duct(b, F, [(86, 5.17), (92, 4.98), (88, 4.82)], .030, -.080, mat="copper")
            duct(b, F, [(24, 5.17), (30, 4.98), (26, 4.80)], .028, -.078, mat=BR)
            duct(b, F, [(158, 5.17), (152, 4.98), (158, 4.80)], .026, -.078)
            duct(b, F, [(232, 5.14), (238, 4.98), (232, 4.80)], .028, -.078, mat=BR)
            duct(b, F, [(300, 5.14), (306, 4.98), (300, 4.80)], .026, -.078)
            # elbow wing: rises behind and outside the joint; the left one stays behind it, free of the seat on the upper arm
            if left:
                armour(b, wrap(F, (122, 240), [(0, 5.44), (.30, 5.72), (.5, 5.86), (.70, 5.72), (1, 5.44)], [(0, 5.20), (.5, 5.10), (1, 5.20)],
                               lambda u, v: .040 + .060 * (1 - v) * math.sin(math.pi * u)), us=[0, .15, .30, .5, .70, .85, 1], vs=[0, .33, .66, 1], t=.050, trim=.042,
                       rivets=[(.16, .66), (.5, .78), (.84, .66)], smooth=24)
            else:
                armour(b, wrap(F, (36, 206), [(0, 5.50), (.25, 5.66), (.48, 6.00), (.72, 5.70), (1, 5.50)], [(0, 5.26), (.16, 5.28), (.48, 5.28), (1, 5.22)],
                               lambda u, v: .046 + (.030 + .070 * u) * (1 - v) * math.sin(math.pi * u)), us=[0, .12, .25, .36, .48, .60, .72, .86, 1], vs=[0, .33, .66, 1], t=.050, trim=.042,
                       rivets=[(.14, .62), (.48, .70), (.86, .66)], smooth=24)
            # vambrace: outer and inner shell, pointed towards the hand
            v1 = armour(b, wrap(F, (2, 190), [(0, 5.30), (.3, 5.24), (.5, 5.18), (.7, 5.24), (1, 5.30)] if left else [(0, 5.30), (.3, 5.29), (.7, 5.29), (1, 5.30)],
                                [(0, 4.76), (.25, 4.70), (.5, 4.58), (.75, 4.70), (1, 4.76)], .018),
                        us=[0, .12, .25, .37, .5, .63, .75, .88, 1], vs=[0, .25, .5, .75, 1], trim=.042, rows="L3 R3")
            armour(b, wrap(F, (196, 356), [(0, 5.28), (.5, 5.16), (1, 5.28)], [(0, 4.76), (.5, 4.70), (1, 4.76)], -.006), us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1],
                   t=.046, trim=.036, rivets=[(.14, .16), (.86, .16), (.5, .82)])
            if left:       # applied outer plate
                P = net([[F(62, 5.14, .050), F(92, 5.20, .100), F(122, 5.14, .050)], [F(56, 4.94, .050), F(92, 4.93, .110), F(128, 4.94, .050)], [F(74, 4.72, .045), F(92, 4.64, .070), F(110, 4.72, .045)]])
                armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.05, trim=.030, rivets=[(.5, .22)], back=False)
            else:          # the free seat takes its place
                pad(b, seat_forearm(), t=.046, trim=.026, back=False)
            clasp(b, v1(.16, .5, .02), w=.10, h=.20, d=.06)
            # cuff ring and the flared guard over the back of the hand
            armour(b, wrap(F, (-6, 350), 4.665, [(0, 4.42), (.27, 4.37), (.5, 4.42), (.77, 4.40), (1, 4.42)], lambda u, v: -.012 + .056 * v), us=linspace(0, 1, 13), vs=3, t=.046,
                   trim=.036, sides="TB", rivets=[(.02, .5), (.14, .5), (.40, .5), (.52, .5), (.66, .5), (.90, .5)], smooth=34)
            armour(b, wrap(F, (28, 156), 4.46, [(0, 4.24), (.25, 4.10), (.5, 4.02), (.75, 4.10), (1, 4.24)], lambda u, v: .066 + .040 * v), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                   vs=[0, .5, 1], t=.044, trim=.038, rivets=[(.14, .34), (.86, .34), (.5, .40)], smooth=30)

            def side():
                b.piston((x + .25, y - .30, 5.34), (x + .22, y - .36, 5.02), r=.038, segs=10)
            twice(b, side, x)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            gauntlet(b, 3.20, .100)
            b.lathe([(.205, -.150), (.245, -.120), (.245, -.075), (.215, -.060), (.215, -.035), (.250, -.020), (.250, .030), (.215, .050), (.150, .085)], segs=16,
                    mats=[DK, GN, DK, "rubber", DK, G, DK, DK], caps=(False, False))


def arm_r(b):
    arm(b, left=False)


# ------------------------------------------------------------------ leg (left)
def leg(b):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .24), (hx, hy, kz + .12), .270, .215, segs=18, mat=DK)
            Q = body_surf([(4.50, 4.50, .40, .43, .42, hx, hy), (4.15, 4.15, .485, .515, .48, hx, hy), (3.75, 3.75, .500, .530, .49, hx, hy), (3.35, 3.35, .470, .490, .46, hx, hy),
                           (3.15, 3.15, .470, .490, .45, hx, hy)], n=3.3)
            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)
            # inner hull: three frames and the lines along the thigh
            right = b.matrix.determinant() < 0
            tear(b, Q, 30 if right else 44, 3.74 if right else 3.84, .34, .21, 60 if right else -40, 1 if right else 0)
            for z_ in (3.98, 3.72, 3.52):
                rib(b, Q, z_, 8, 352, -.076, w=.085, h=.030, n=10)
            for a, r, m in ((28, .034, BR), (48, .026, "rubber"), (70, .034, "copper"), (128, .034, BR), (152, .026, "rubber"), (212, .030, "rubber"), (236, .034, BR), (292, .034, BR), (322, .026, "rubber")):
                duct(b, Q, [(a, 4.04), (a + 5, 3.78), (a, 3.52)], r, -.074, mat=m, segs=5)
            # front cuisse: arched below, so the knee strut shows
            cu = wrap(Q, (-80, 84), [(0, 4.14), (.28, 4.34), (.5, 4.40), (.72, 4.34), (1, 4.14)],
                           [(0, 3.44), (.20, 3.26), (.36, 3.50), (.5, 3.63), (.64, 3.50), (.80, 3.26), (1, 3.44)],
                      lambda u, v: .020 + .032 * max(0, 1 - abs(u - .5) * 2.6) + .018 * v)
            armour(b, cu, us=[0, .10, .20, .28, .36, .5, .64, .72, .80, .90, 1], vs=[0, .25, .5, .75, 1], t=.058, trim=.046, bevel=.009, smooth=20,
                   rows="L4 R4 T5")
            # gold centre seam with a diamond
            seam(b, [cu(.5, v) for v in (.08, .35, .62, .86)], .018, h=.016)
            with b.at(T(*(cu(.5, .76) + V((0, -.012, 0)))) @ R("X", 90)):
                b.gem(.13, .20, .034, mat="filigree", frame=None)

            def side():
                # applied side plate on the cuisse
                P = lambda u, v: cu(lerp(.13, .30, u), lerp(.24, pl([(0, .66), (.5, .74), (1, .62)])(u), v)) + V((-.012, -.030, 0))
                armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.045, trim=.030, rivets=[(.22, .16), (.78, .16), (.22, .58), (.78, .58)], rivet_r=.014, back=False)
            twice(b, side, hx)
            # rear cuisse
            armour(b, wrap(Q, (92, 268), [(0, 4.12), (.5, 4.02), (1, 4.12)], [(0, 3.46), (.25, 3.34), (.5, 3.42), (.75, 3.34), (1, 3.46)], -.010), us=[0, .125, .25, .5, .75, .875, 1],
                   vs=[0, .33, .66, 1], t=.050, trim=.040, rivets=[(.10, .5), (.90, .5), (.5, .2), (.5, .8)])
            strut(b, (hx, hy - .330, 3.86), (hx, hy - .320, kz + .02), .098)
            strut(b, (hx - .02, hy - .40, 4.94), (hx - .01, hy - .43, 4.24), .085, segs=10)
            # housing around the hip ball
            J = body_surf([(4.95, 4.95, .40, .41, .40, hx, hy), (4.62, 4.62, .455, .46, .45, hx, hy), (4.35, 4.35, .43, .44, .43, hx, hy)], n=2.6)
            for a0, a1 in ((-86, -46), (-40, -12), (12, 52), (125, 176), (184, 235)):
                b.plate(wrap(J, (a0, a1), 4.84, 4.38), us=3, vs=[0, .5, 1], t=.05, mat=GN, bevel=.006, back=False)

            def side():
                b.piston((hx + .225, hy - .25, 3.70), (hx + .235, hy - .235, kz + .12), r=.046, segs=8)
                with b.at(T(hx + .290, hy, kz + .16)):
                    b.box((.075, .34, .58), mat=GN, bevel=.007, taper=(1, .8))
            twice(b, side, hx)
            b.hose([(hx, hy + .27, 3.66), (hx + .02, hy + .38, 3.34), (hx, hy + .32, 2.98)], .050, segs=7, mat="rubber", ribs=.12, n=5)
            # hip skirts: three layers that swing out to the side and the back
            TS = body_surf([(5.40, 5.40, .43, .47, .46, hx, hy), (4.95, 4.95, .64, .62, .60, hx + .06, hy), (4.45, 4.45, .80, .74, .72, hx + .10, hy), (3.95, 3.95, .90, .80, .78, hx + .12, hy),
                            (3.45, 3.45, .91, .80, .80, hx + .12, hy)], n=2.6)
            armour(b, wrap(TS, ((56, 76), (142, 138)), [(0, 4.74), (1, 4.70)], [(0, 4.06), (.35, 3.74), (.62, 3.50), (1, 3.86)], lambda u, v: -.055 + .05 * v), us=[0, .18, .35, .5, .62, .8, 1],
                   vs=[0, .25, .5, .75, 1], trim=.046, rivets=[(.16, .84), (.84, .84), (.14, .5), (.86, .5)], smooth=28)
            armour(b, wrap(TS, ((14, 30), (132, 136)), [(0, 4.98), (1, 5.00)], [(0, 4.30), (.30, 4.16), (.62, 3.98), (1, 4.22)], lambda u, v: -.005 + .05 * v), us=[0, .15, .30, .46, .62, .8, 1],
                   vs=[0, .3, .65, 1], trim=.046, rivets=[(.10, .84), (.90, .84), (.38, .84)], smooth=28)
            armour(b, wrap(TS, ((10, 2), (152, 146)), [(0, 5.27), (.5, 5.40), (1, 5.27)], [(0, 4.78), (.25, 4.62), (.5, 4.70), (.75, 4.58), (1, 4.74)], lambda u, v: .050 + .045 * v),
                   us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .33, .66, 1], t=.058, trim=.046, rows="T7 B7", smooth=28)
            for dy in (-.14, .14):
                b.cyl((hx + .22, hy + dy, 5.02), (hx + .66, hy + dy * 1.3, 5.02), .055, segs=10, mat=GN)
        with b.bone("shin.L"):
            b.hub(T(hx, hy, kz) @ R("Y", 90), .275, .78, mat=DK, bolts=6, segs=16)
            b.cyl((hx, hy, kz), (hx, hy, az + .06), .215, .170, segs=16, mat=DK)
            K = body_surf([(3.25, 3.25, .50, .50, .34, hx, hy), (2.90, 2.90, .560, .570, .38, hx, hy), (2.50, 2.50, .545, .560, .40, hx, hy), (2.00, 2.00, .43, .47, .40, hx, hy)], n=3.3)

            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)

            def wing(low):
                # wing beside the knee; the outer one ends higher, above the seat
                armour(b, wrap(K, (58, 118), [(0, 2.86), (.45, 3.02), (1, 2.84)], [(0, 2.34), (.45, 2.10), (1, 2.34)] if low else [(0, 2.52), (.45, 2.42), (1, 2.54)],
                               lambda u, v: .012 + .030 * v), us=[0, .22, .45, .72, 1], vs=[0, .5, 1],
                       t=.050, trim=.042, rivets=[(.45, .18), (.45, .80)])
            wing(False)
            with b.at(T(hx, 0, 0), MIRROR, T(-hx, 0, 0)):
                wing(True)
            # knee plate: two horns, long point
            kp = wrap(K, ((-66, -56), (66, 56)), [(0, 3.02), (.13, 3.22), (.36, 2.94), (.5, 2.89), (.64, 2.94), (.87, 3.22), (1, 3.02)],
                                [(0, 2.40), (.16, 2.33), (.36, 2.08), (.5, 1.96), (.64, 2.08), (.84, 2.33), (1, 2.40)],
                      lambda u, v: .050 + .090 * max(0, 1 - abs(u - .5) * 2.3) + .030 * (1 - v))
            kn = armour(b, kp, us=[0, .065, .13, .24, .36, .5, .64, .76, .87, .935, 1], vs=[0, .25, .5, .75, 1], t=.062, trim=.048, bevel=.009, smooth=18,
                        rivets=[(.13, .22), (.87, .22)], rows="B8")
            # applied chevron on the knee
            P = lambda u, v: kp(lerp(.34, .66, u), lerp(pl([(0, .20), (.5, .14), (1, .20)])(u), pl([(0, .50), (.5, .74), (1, .50)])(u), v)) + V((0, -.034, 0))
            armour(b, P, us=[0, .0625, .5, .9375, 1], vs=[0, .5, 1], t=.05, trim=.036, smooth=18, rivets=[(.16, .22), (.84, .22), (.5, .78)], rivet_r=.015, back=False)
            for s in (.055, .945):
                clasp(b, kn(s, .5, .01), w=.09, h=.20, d=.07)
            # shin: two side shells leave the brass strut free
            N_ = shin_surf(hx, hy)
            # inner hull: frames, rams and lines round the shin core
            tear(b, N_, -62 if right else 40, 1.96, .27 if right else .20, .16, 70, 0 if right else 2)
            tear(b, N_, 170 if right else 205, 2.02, .28, .17, -50, 2 if right else 1)
            for z_ in (2.12, 1.84, 1.58):
                rib(b, N_, z_, 24, 336, -.066, w=.080, h=.028, n=10)
            for s in (1, -1):
                ram(b, N_(s * 62, 2.20, -.090), N_(s * 62, 1.58, -.085), .044)
                duct(b, N_, [(s * 40, 2.10), (s * 44, 1.86), (s * 40, 1.66)], .030, -.072, mat=BR)
                duct(b, N_, [(s * 84, 2.24), (s * 90, 1.92), (s * 84, 1.62)], .034, -.074, mat="copper")
                duct(b, N_, [(s * 104, 2.28), (s * 108, 1.94), (s * 102, 1.66)], .026, -.070, n=1)
                duct(b, N_, [(s * 138, 2.30), (s * 142, 1.96), (s * 136, 1.68)], .030, -.060, mat=BR, n=1)
                duct(b, N_, [(s * 160, 2.32), (s * 164, 1.96), (s * 160, 1.62)], .026, -.056, n=1)
            # inner side shell
            with b.at(T(hx, 0, 0), MIRROR, T(-hx, 0, 0)):
                armour(b, wrap(N_, (21, 112), [(0, 2.16), (.5, 2.36), (1, 2.44)], [(0, 1.70), (.42, 1.40), (1, 1.62)], .016), us=[0, .2, .42, .7, 1], vs=[0, .33, .66, 1], t=.050, trim=.038,
                       rivets=[(.16, .78), (.84, .80), (.84, .25)])
            # outer side shell with the free seat for a trophy
            armour(b, wrap(N_, (21, 136), [(0, 2.16), (.30, 2.28), (.62, 2.36), (1, 2.40)], [(0, 1.70), (.28, 1.44), (.60, 1.34), (.90, 1.46), (1, 1.60)], .016),
                   us=[0, .16, .31, .60, .89, 1], vs=[0, .33, .66, 1], t=.050, trim=.038, rivets=[(.12, .26), (.12, .74), (.60, .085)])
            pad(b, seat_shin(), t=.046, trim=.026, back=False)

            def side():
                b.piston((hx + .30, hy + .06, 1.52), (hx + .30, hy + .06, 1.04), r=.046, segs=7)
            twice(b, side, hx)
            armour(b, wrap(N_, (142, 242), [(0, 2.40), (.38, 2.50), (1, 2.38)], [(0, 1.60), (.38, 1.40), (1, 1.62)], .030), us=[0, .19, .38, .69, 1], vs=[0, .33, .66, 1], trim=.040,
                   rivets=[(.14, .2), (.86, .2), (.14, .78), (.86, .78)])
            strut(b, (hx, hy - .325, 2.20), (hx, hy - .290, 1.20), .088)
            # ankle: broad faceted greave foot and its rear half
            armour(b, wrap(N_, (-74, 74), [(0, 1.24), (.28, 1.44), (.72, 1.44), (1, 1.24)], [(0, .86), (.17, .78), (.34, .965), (.66, .965), (.83, .78), (1, .86)],
                           lambda u, v: .020 + .085 * v), us=[0, .09, .17, .28, .34, .5, .66, .72, .83, .91, 1], vs=[0, .5, 1], t=.054, trim=.044, smooth=18,
                   rows="T5 B6")
            armour(b, wrap(N_, (80, 280), [(0, 1.22), (.5, 1.36), (1, 1.22)], [(0, .90), (.25, .84), (.5, .92), (.75, .84), (1, .90)], lambda u, v: .006 + .060 * v),
                   us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .5, 1], t=.048, trim=.040, rivets=[(.10, .5), (.90, .5), (.5, .5)], smooth=28)
    with b.at(SP.foot_matrix()):
        foot(b)


def foot(b):
    """Broad armoured foot, origin under the ankle on the ground, toes towards -Y."""
    W, heel, toe, hinge, sh = .50, .46, -1.20, SP.toe_y, .085

    def arch(y0, y1, w0, w1, h0, h1, zb, dip=0.0, n=3.6):
        def P(u, v):
            a = math.radians(lerp(-90, 90, u))
            s, c = math.sin(a), math.cos(a)
            q = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
            return V((lerp(w0, w1, v) * s * q, lerp(y0, y1, v) - dip * (abs(c) ** 1.5) * v, zb + (lerp(h0, h1, v) - zb) * c * q))
        return P
    U = [0, .16, .30, .42, .58, .70, .84, 1]
    with b.bone("foot.L"):
        o = [(-W * .66, heel), (W * .66, heel), (W * .98, heel * .45), (W, hinge), (-W, hinge), (-W * .98, heel * .45)]
        b.prism(o, sh, mat=DK, bevel=.006, side_mat="rubber")
        with b.at(T(0, 0, sh)):
            b.prism([(x * .92, y * .95) for x, y in o], .055, mat=GN, bevel=.005)
        z = SP.ankle_z
        b.cyl((-.37, 0, z), (.37, 0, z), .130, segs=18, mat=GN, bevel=.005)
        b.cyl((-.41, 0, z), (.41, 0, z), .070, segs=14, mat=G, bevel=.005)
        with b.at(T(0, 0, .42)):
            b.box((.84, .46, .62), mat=DK, bevel=.013, taper=(.66, .62))

        def side():
            # side block
            P = net([[(.52, -.56, .40), (.60, -.20, .50), (.52, .16, .44)], [(.545, -.56, .13), (.655, -.20, .13), (.545, .16, .13)]])
            armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.05, trim=.036, rivets=[(.22, .5), (.78, .5)])
        twice(b, side)
        # instep lames
        for y0, y1, w0, h0, h1, o_ in ((.02, -.30, .44, .80, .67, .030), (-.24, -.585, .475, .655, .52, .0)):
            armour(b, arch(y0, y1, w0 + o_, w0 + .025 + o_, h0 + o_, h1 + o_, .13, dip=.05), us=U, vs=[0, .5, 1], t=.046, trim=.042, sides="B", smooth=20,
                   rivets=[(.13, .45), (.87, .45), (.36, .45), (.64, .45)], back=y0 > 0)
        # heel cup
        hs = body_surf([(0, .11, .50, .2, .48), (1, .46, .46, .2, .45), (2, .78, .36, .2, .36)], n=3.0)
        armour(b, wrap(hs, (98, 262), [(0, 1.15), (.3, 1.9), (.5, 2.1), (.7, 1.9), (1, 1.15)], 0), us=[0, .15, .3, .5, .7, .85, 1], vs=[0, .5, 1], t=.046, trim=.040, sides="TLR",
               rivets=[(.14, .5), (.86, .5), (.5, .30)])
    with b.bone("toe.L"):
        o = [(W, hinge - .012), (W * .98, lerp(hinge, toe, .55)), (W * .74, toe), (-W * .74, toe), (-W * .98, lerp(hinge, toe, .55)), (-W, hinge - .012)]
        b.prism(o, sh, mat=DK, bevel=.006, side_mat="rubber")
        with b.hidden():
            b.prism([(x * .9, lerp(hinge, y, .9)) for x, y in o], .26, mat=DK, bevel=0, taper=.9)
        # toe cap with a steep faceted front
        fh = pl([(0, .505), (.60, .400), (.78, .330), (1, .085)])
        fy = pl([(0, hinge + .03), (.60, lerp(hinge, toe, .66)), (.78, lerp(hinge, toe, .90)), (1, toe - .012)])
        fw = pl([(0, .515), (.60, .500), (.78, .440), (1, .400)])

        def cap(u, v):
            a = math.radians(lerp(-90, 90, u))
            s, c = math.sin(a), math.cos(a)
            q = (abs(s) ** 4 + abs(c) ** 4) ** -.25
            return V((fw(v) * s * q, fy(v), .080 + (fh(v) - .080) * c * q))
        armour(b, cap, us=U, vs=[0, .30, .60, .78, 1], t=.046, trim=.040, sides="TB", smooth=18, rivets=[(.12, .28), (.88, .28), (.36, .50), (.64, .50)], back=False)
        seam(b, [V((0, fy(v), fh(v))) for v in (.12, .3, .6, .77)], .018, h=.016)


# ------------------------------------------------------------------ cape
def cape(b):
    """Mantle over the left shoulder, closed by the clasp, and the half-cape between the thrusters."""
    top = smooth_fn([(0, -.33, .745, 6.99), (.25, -.15, .855, 6.99), (.50, .03, .890, 6.98), (.75, .20, .860, 6.99), (1, .36, .770, 7.00)])
    gath = smooth_fn([(0, -.30, 1.02, 6.18), (.25, -.15, 1.08, 6.17), (.50, .01, 1.10, 6.16), (.75, .17, 1.08, 6.17), (1, .32, 1.03, 6.18)])
    loose = smooth_fn([(0, -.50, 1.20, 5.30), (.25, -.24, 1.32, 5.28), (.50, .03, 1.35, 5.27), (.75, .32, 1.33, 5.28), (1, .62, 1.24, 5.32)])
    mid = smooth_fn([(0, -.84, 1.24, 3.90), (.25, -.40, 1.46, 3.86), (.50, .06, 1.52, 3.84), (.75, .54, 1.47, 3.87), (1, 1.06, 1.28, 3.96)])
    low = smooth_fn([(0, -1.02, 1.28, 2.10), (.25, -.50, 1.60, 1.74), (.50, .08, 1.70, 1.42), (.75, .68, 1.62, 1.72), (1, 1.32, 1.34, 2.22)])

    def P(u, v):
        q = smooth_fn([(0, *top(u)), (.16, *gath(u)), (.36, *loose(u)), (.66, *mid(u)), (1, *low(u))])
        p = V(q(v))
        w = u * 6.5 + .22 * math.sin(v * 3 + u * 5)
        ridge = abs(math.sin(math.pi * w)) ** .7
        amp = .035 + .185 * v ** .9 * (.75 + .25 * math.sin(u * 23))
        e = .01
        t = V(mid(min(u + e, 1))) - V(mid(max(u - e, 0)))
        out = V((-t.y, t.x, 0)).normalized()
        return p + out * (ridge - .6) * amp + V((0, 0, -.04 * ridge * v))
    cape_mesh(b, SP, P, nu=linspace(0, 1, 34), nv=[0, .06, .14, .24, .36, .50, .64, .78, .9, 1], t=.018, hem_w=.070, flip=True)

    # mantle in two panels: in front from the clasp to the edge of the shoulder, behind from there to the yoke.
    # The outer side stays open, so the arm with its trophy can rise.
    def panel(top, hem, bulge, quiet, sd):
        mt, mh = smooth_fn(top), smooth_fn(hem)

        def M(u, v):
            p = V(mt(u)).lerp(V(mh(u)), v)
            e = .01
            t = V(mh(min(u + e, 1))) - V(mh(max(u - e, 0)))
            out = V((t.y, -t.x, 0)).normalized()
            edge = math.sin(math.pi * min(1, max(0, u))) ** .5
            fold = math.sin(u * 17 + 1.2 * math.sin(u * 5) + sd) * .055 * v ** 1.1
            return p + out * (bulge * math.sin(math.pi * v) * edge + fold * edge * quiet(u))
        return M
    fr = panel([(0, .80, -.66, 7.06), (.35, 1.16, -.69, 7.02), (.72, 1.60, -.67, 6.98), (1, 1.95, -.52, 6.97)],
               [(0, .84, -.84, 6.86), (.28, 1.12, -.95, 6.42), (.64, 1.58, -.93, 5.90), (.84, 1.86, -.84, 6.02), (1, 2.06, -.62, 6.34)],
               .030, lambda u: .30 if .38 < u < .84 else 1.0, 0)          # calm field for the embroidery
    cape_mesh(b, SP, fr, nu=linspace(0, 1, 18), nv=[0, .25, .5, .75, 1], t=.018, hem_w=.10)
    bk = panel([(0, 2.05, .62, 6.94), (.30, 1.76, .84, 6.99), (.66, .98, .80, 7.09), (1, .26, .665, 7.085)],
               [(0, 2.16, .74, 6.42), (.28, 1.88, 1.00, 6.10), (.66, 1.02, .96, 6.62), (1, .26, .715, 6.955)], .09, lambda u: 1.0, 2)
    cape_mesh(b, SP, bk, nu=linspace(0, 1, 16), nv=[0, .25, .5, .75, 1], t=.018, hem_w=.10)

    def sprig(px, py):
        u, v = .60 + px * .36, .56 - py * .95
        e = .004
        p = fr(u, v)
        n = (fr(u, v + e) - fr(u, v - e)).cross(fr(u + e, v) - fr(u - e, v)).normalized()
        return p + n * .004, n
    E.relief(b, E.sprig(), sprig, .66, .007)


# ------------------------------------------------------------------ weapons
def hammer(b):
    """War hammer: grip centre at the origin, head along +Z, 4.7 m over all; the head is wide in X."""
    with b.bone("root"):
        # pommel, grip and shaft
        b.lathe([(0, -.40), (.07, -.395), (.135, -.35), (.150, -.29), (.135, -.245), (.095, -.225)], segs=16, mat=G, caps=(False, False))
        b.lathe([(.100, -.235), (.096, -.10), (.100, 0), (.096, .10), (.100, .30)], segs=14, mat="leather", caps=(False, False))
        for i in range(3):
            b.lathe([(.098, -.14 + i * .15), (.114, -.120 + i * .15), (.098, -.100 + i * .15)], segs=12, mat="leather", caps=(False, False))
        b.lathe([(.100, .30), (.150, .31), (.165, .35), (.165, .42), (.140, .44), (.140, .50), (.175, .52), (.175, .60), (.150, .63), (.150, .68), (.112, .70)], segs=16, mat=G, caps=(False, False))
        b.lathe([(.112, .69), (.112, 1.37)], segs=12, mat=DK, caps=(False, False))
        b.lathe([(.112, 1.35), (.165, 1.37), (.175, 1.41), (.175, 1.49), (.145, 1.51), (.145, 1.59), (.205, 1.62), (.215, 1.66), (.205, 1.71), (.165, 1.73), (.165, 1.79), (.150, 1.81)],
                segs=16, mat=G, caps=(False, False))
        b.lathe([(.150, 1.79), (.150, 2.39)], segs=12, mat=GN, caps=(False, False))
        for i in range(6):
            a = math.radians(60 * i + 30)
            b.cyl((.160 * math.cos(a), .160 * math.sin(a), 1.8), (.160 * math.cos(a), .160 * math.sin(a), 2.39), .030, segs=6, mat=DK, bevel=0)
        b.lathe([(.16, 2.37), (.20, 2.38), (.20, 2.44), (.245, 2.47), (.30, 2.49), (.30, 2.56), (.22, 2.58), (.22, 2.67)], segs=18, mats=[BR, BR, G, G, G, G, BR], caps=(False, False))
        for i in range(8):
            a = math.radians(45 * i)
            b.rivet(Matrix.Rotation(a, 4, "Z") @ T(.300, 0, 2.525) @ R("Y", 90), .020, BR, segs=6)
        # head: core and two heavy end blocks
        zc, hz_ = 3.45, .80

        def octo(x, sy, sz, c):
            return [V((x, yy, zc + zz)) for yy, zz in ((-sy, -sz + c), (-sy + c, -sz), (sy - c, -sz), (sy, -sz + c), (sy, sz - c), (sy - c, sz), (-sy + c, sz), (-sy, sz - c))]
        with b.at(T(0, 0, zc - .01)):
            b.box((1.02, 1.00, 1.34), mat=DK, bevel=.013)
        with b.at(T(0, 0, 2.67)):
            b.box((.40, .52, .16), mat=G, bevel=.009, taper=(.9, .9))

        def side():
            b.loft([octo(.34, .54, hz_ - .04, .13), octo(.40, .60, hz_, .15), octo(.64, .60, hz_, .15), octo(.79, .44, hz_ - .18, .12)], mat="iron", bevel=.009, smooth=20)
            b.loft([octo(.77, .36, hz_ - .28, .09), octo(.815, .33, hz_ - .31, .08)], mat=GN, bevel=.005, smooth=20)
            E.stamp(b, E.fleur_de_lis(), T(.812, 0, zc) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ R("Z", 180), .58, .022, bevel=0)
        twice(b, side)

        def face():
            # framed panel with the lily, bars, corner clamps
            with b.at(T(0, -.50, zc) @ R("X", 90)):
                b.box((.66, .92, .08), mat="iron", bevel=.006)
                E.stamp(b, E.fleur_de_lis(), T(0, 0, .04) @ R("Z", 180), .62, .026, bevel=0)
                for s in (-1, 1):
                    with b.at(T(0, s * .565, .045)):
                        b.box((.74, .15, .11), mat=BR if s > 0 else GN, bevel=.006)
                        for q in (-1, 0, 1):
                            b.rivet(T(q * .22, 0, .055), .024, G, segs=5)
                    for q in (-1, 1):
                        with b.at(T(q * .415, s * .555, .075)):
                            b.box((.17, .30, .15), mat=BR, bevel=.008, taper=(.9, .92))
                            for r in (-1, 1):
                                b.rivet(T(0, r * .085, .075), .028, G, segs=5)
                    with b.at(T(s * .365, 0, .05)):
                        b.box((.07, .84, .09), mat=GN, bevel=.005)
        face()
        with b.at(R("Z", 180)):
            face()
        # feet under the head, so that it can stand on the ground
        for s in (-1, 1):
            with b.at(T(s * .46, 0, zc + hz_ + .005)):
                b.box((.20, .86, .09), mat=GN, bevel=.007)


def shield(b):
    """Tower shield, 6.2 m tall. Authored upright facing -Y, origin at the socket on the forearm.

    The socket's +Y (glTF) is the face direction, its +Z the upper end, hence the final turn.
    """
    with b.bone("root"), b.at(Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))):
        shield_upright(b)


def shield_upright(b):
    def slab(o, y, d, mat=BR, bevel=.006, taper=1.0):
        """Solid with the front outline o in (x, z), from y - d (front) to y (back)."""
        with b.at(T(0, y, 0) @ R("X", 90)):
            b.prism(o, d, mat=mat, bevel=bevel, taper=taper)

    def bolt(x, z, y, r=.028, mat=G):
        b.rivet(T(x, y, z) @ R("X", 90), r, mat, segs=5)
    Y = -.30
    # ivory face plate
    wz = [(.40, .70), (-.16, .72), (-3.02, .69), (-4.26, .25)]
    ft = pl([(0, -.16), (.30, .28), (.44, .20), (.5, .05), (.56, .20), (.70, .28), (1, -.16)])
    fw = pl(sorted(wz))
    ridge = .060

    def face(u, v):
        z = pl([(0, ft(u)), (.10, -.22), (.72, -3.02), (1, -4.26)])(v)
        return V(((2 * u - 1) * fw(z), Y - ridge * (1 - abs(2 * u - 1)), z))
    armour(b, face, us=[0, .15, .30, .44, .5, .56, .70, .85, 1], vs=[0, .10, .30, .51, .72, .86, 1], t=.09, trim=.060, smooth=14,
           rows="L9 R9 B2", rivet_r=.022, back=False)
    seam(b, [V((0, Y - ridge, z)) for z in (-2.95, -3.5, -4.16)], .012, h=.010)

    def proj(z0):
        def f(px, py):
            z = z0 + py
            hw = fw(z)
            s = 1 if px > 1e-4 else -1 if px < -1e-4 else 0
            return V((px, Y - ridge * (1 - min(1, abs(px) / hw)), z)), V((s * ridge / hw, -1, 0)).normalized()
        return f
    E.stamp(b, E.crown(), None, .34, .026, project=proj(-.36), bevel=.003)
    E.relief(b, E.eagle(), proj(-1.20), 1.16, .034, bevel=.003)
    E.relief(b, E.laurel(5, .40), proj(-2.36), .92, .030, bevel=.003)
    # dark core behind everything
    slab([(-.98, .30), (-1.00, -3.00), (-.50, -4.60), (.50, -4.60), (1.00, -3.00), (.98, .30), (.30, .62), (-.30, .62)], -.06, .17, mat=DK, bevel=.02)

    def side():
        # raised upper wing: gold frame, ivory field
        wing = net([[(.20, Y - .05, 1.26), (.56, Y - .03, 1.14), (.93, Y + .03, .94)], [(.21, Y - .05, .82), (.58, Y - .03, .68), (.99, Y + .03, .62)],
                    [(.21, Y - .05, .44), (.62, Y - .03, .26), (1.04, Y + .03, .46)]])
        armour(b, wing, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.16, trim=.095, rise=.024, smooth=18, rows="T4 B4", rivet_r=.022)
        slab([(.15, .30), (.26, .36), (.26, 1.20), (.15, 1.22)], Y + .16, .24, mat=BR)
        # outer edge blocks, from top to bottom
        slab([(1.00, .30), (1.16, .36), (1.16, .92), (.98, .96)], Y + .22, .30, mat=IV, bevel=.008)
        slab([(.80, -.02), (1.00, .24), (1.18, .22), (1.18, -.82), (1.00, -.92), (.86, -.80)], Y + .20, .26, bevel=.009)
        slab([(.92, -.14), (1.10, .06), (1.10, -.66), (.94, -.74)], Y - .05, .045, mat=G, bevel=.005)
        slab([(.84, -.98), (1.12, -1.04), (1.16, -1.14), (1.14, -2.98), (1.00, -3.08), (.84, -2.94)], Y + .20, .25, bevel=.009)
        slab([(.92, -1.14), (1.07, -1.17), (1.06, -2.84), (.92, -2.82)], Y - .04, .045, mat=G, bevel=.005)
        slab([(.84, -3.10), (1.05, -3.20), (.80, -4.20), (.60, -4.10)], Y + .20, .24, bevel=.009)
        slab([(.56, -4.20), (.79, -4.30), (.66, -4.86), (.30, -4.86), (.30, -4.62)], Y + .20, .25, bevel=.009)
        for x, z, y in ((1.01, -.02, -.095), (1.02, -.60, -.095), (1.00, -1.28, -.085), (1.00, -2.0, -.085), (.99, -2.72, -.085), (.90, -3.30, -.04), (.74, -4.02, -.04), (.60, -4.52, -.05), (.40, -4.74, -.05)):
            bolt(x, z, Y + y)
        # links between the blocks and the face plate
        for z in (-.50, -1.55, -2.62):
            with b.at(T(.80, Y - .02, z)):
                b.box((.20, .12, .17), mat=G, bevel=.006)
            bolt(.80, z, Y - .08, .024, BR)
        # inner side: ribs and edge rail
        b.cyl((.80, .00, .20), (.82, .00, -3.00), .050, segs=8, mat=GN)
        b.cyl((.82, .00, -3.00), (.42, .00, -4.40), .050, segs=8, mat=GN)
    twice(b, side)
    # notch: brass column and the small crystal
    with b.at(T(0, Y + .02, 0)):
        b.lathe([(.085, .25), (.115, .28), (.115, .36), (.095, .38), (.095, .86), (.120, .88), (.120, .96), (.080, .99), (.080, 1.04)], segs=14, mats=[BR, BR, BR, G, BR, BR, BR, DK])
    with b.at(T(0, Y - .105, .17) @ R("X", 90)):
        b.gem(.150, .290, .055, frame=G, fw=.040, fd=.050)
    # foot of the shield
    slab([(-.28, -4.34), (.28, -4.34), (.28, -4.52), (-.28, -4.52)], Y + .18, .24, bevel=.007)
    for s in (-1, 1):
        slab([(s * .06, -4.50), (s * .24, -4.50), (s * .24, -4.80), (s * .06, -4.80)], Y + .14, .18, mat=DK, bevel=.006)
    # inner side: cross ribs, spine, arm bracket, grip
    for z, w in ((.10, .86), (-.95, .88), (-2.00, .88), (-3.00, .84)):
        with b.at(T(0, -.035, z)):
            b.box((w * 2, .11, .12), mat=GN, bevel=.006)
    with b.at(T(0, -.030, -1.75)):
        b.box((.22, .14, 4.6), mat=GN, bevel=.008)
    with b.at(T(0, .04, -.05)):
        b.box((.62, .12, .86), mat=BR, bevel=.009)
    for z in (.20, -.32):
        b.loft([[V((x, yy, z + dz)) for x, yy in ((-.30, .08), (.30, .08), (.24, .19), (-.24, .19))] for dz in (-.07, .07)], mat="leather", bevel=.005)
    # grip: a bar through the fist, along the axis of the fingers
    c, d = V((.25, .33, -1.09)), V((.33, .91, -.24)).normalized()
    b.cyl(c - d * .40, c + d * .36, .085, segs=12, mat="leather", bevel=0)
    b.cyl(c + d * .34, c + d * .42, .115, segs=12, mat=G, bevel=.005)
    with b.at(T(.12, -.01, -1.18)):
        b.box((.34, .16, .30), mat=BR, bevel=.009)


# ------------------------------------------------------------------ loose armour plates (model list 12.6)
def shard(b, edge, bend, t=.050, seed=1, trim=.034, bolts=(), mid=None):
    """Torn piece of 40 mm armour, centred on the origin, its outside towards -Y.

    edge: [(x, z, kind)], convex, counter-clockwise seen from outside; kind of the side that starts there: "t" keeps
    the gold border, "j" is torn (bare, bent lip). bend(x, z) -> depth of the buckled sheet, positive = pushed in.
    """
    import random
    rng = random.Random(seed)
    K = len(edge)
    P = [V((x, z)) for x, z, _ in edge]
    kinds = [k for _, _, k in edge]
    nr = [V(((q - p).y, -(q - p).x)).normalized() for p, q in zip(P, P[1:] + P[:1])]     # outward normal of every side

    def corner(i, d0, d1):
        """Corner i with the side before it moved in by d0 and the side after it by d1."""
        m, n = nr[i - 1], nr[i]
        det = m.x * n.y - m.y * n.x
        return P[i] - V((d0 * n.y - d1 * m.y, d1 * m.x - d0 * n.x)) / det
    wide = {"t": trim, "j": trim * 1.5}
    inner = [corner(i, wide[kinds[i - 1]], wide[kinds[i]]) for i in range(K)]
    out_, in_, torn, side = [], [], [], []
    for i in range(K):
        j, k = (i + 1) % K, kinds[i]
        L = (P[j] - P[i]).length
        n = max(1, round(L / (.060 if k == "j" else .30)))
        for q in range(n):
            f = q / n + (rng.uniform(-.28, .28) / n if q and k == "j" else 0)
            o, c = P[i].lerp(P[j], f), inner[i].lerp(inner[j], f)
            if k == "j" and q:
                o = o + nr[i] * (rng.choice((-1, 1, 1)) * rng.uniform(.004, .046))
                c = c + nr[i] * rng.uniform(-.016, .012)
            out_.append(o)
            in_.append(c)
            torn.append(k == "j" and (q > 0 or kinds[i - 1] == "j"))
            side.append(k)
    N = len(out_)
    c = V(mid) if mid else sum(inner, V((0, 0))) / K
    drift = [.050 * math.sin(i * .9 + seed) + rng.uniform(-.018, .018) if w else 0 for i, w in enumerate(torn)]     # the lip rolls in and out

    def at(p, y=0.0):
        return V((p.x, bend(p.x, p.y) + y, p.y))
    rise = [0 if w else -.013 for w in torn]
    loops = [[at(p, drift[i] + rise[i]) for i, p in enumerate(out_)], [at(p, rise[i]) for i, p in enumerate(in_)],
             [at(p) for p in in_], [at(p.lerp(c, .52)) for p in in_],
             [at(p.lerp(c, .05 if torn[i] else 0), drift[i] + t * (.8 if torn[i] else 1)) for i, p in enumerate(out_)], [at(p.lerp(c, .30), t) for p in in_]]
    verts = [p for r in loops for p in r] + [at(c), at(c, t)]
    faces, mats, flat = [], [], []

    def add(f, m, fl=True):
        faces.append(f)
        mats.append(m)
        flat.append(fl)
    for i in range(N):
        j, gilt = (i + 1) % N, side[i] == "t"
        add([i, j, N + j, N + i], G if gilt else "steel")
        add([N + i, N + j, 2 * N + j, 2 * N + i], G if gilt else "steel")
        add([2 * N + i, 2 * N + j, 3 * N + j, 3 * N + i], IV)
        add([3 * N + i, 3 * N + j, 6 * N], IV)
        add([4 * N + i, 4 * N + j, j, i], G if gilt else "steel", False)
        add([5 * N + i, 5 * N + j, 4 * N + j, 4 * N + i], DK, False)
        add([6 * N + 1, 5 * N + j, 5 * N + i], DK, False)
    mid3 = V([(max(p[a] for p in verts) + min(p[a] for p in verts)) * .5 for a in range(3)])
    verts = [p - mid3 for p in verts]
    with b.expose(0):
        b.add(verts, faces, mats, smooth=38, puv=[(p.x + 1, 1 - p.z) for p in verts], psize=[None] * len(faces), flat=flat)
        for x, z in bolts:
            e = .01
            p = V((x, bend(x, z), z)) - mid3
            n = V((bend(x + e, z) - bend(x - e, z), -2 * e, bend(x, z + e) - bend(x, z - e))).normalized()
            bolt(b, aim(p, p + n, up=(0, 0, 1)), RV)


def plate_cuisse(b):
    """Large corner of a thigh plate, folded across the middle."""
    shard(b, [(-.52, -.30, "t"), (.30, -.44, "t"), (.50, -.05, "j"), (.22, .40, "j"), (-.34, .46, "j"), (-.58, .12, "t")],
          lambda x, z: .42 * x * x + .22 * max(0, z - .02) + .10 * max(0, x - .1), seed=3, bolts=((-.38, -.20), (.18, -.30), (-.44, .06)))


def plate_rim(b):
    """Long strip from the rim of a pauldron, twisted by the blow."""
    shard(b, [(-.56, -.13, "t"), (.02, -.20, "t"), (.52, -.10, "j"), (.46, .14, "j"), (-.02, .11, "j"), (-.50, .17, "j")],
          lambda x, z: .50 * x * x - .55 * x * z + .10 * math.sin(4 * x), seed=8, bolts=((-.36, -.06), (.04, -.10), (.34, -.03)))


def plate_point(b):
    """Point of the knee plate with both borders."""
    shard(b, [(0, -.42, "t"), (.30, -.02, "t"), (.33, .22, "j"), (-.02, .32, "j"), (-.34, .20, "t"), (-.28, -.04, "t")],
          lambda x, z: .55 * abs(x) + .12 * z + .35 * max(0, z) ** 2, seed=5, bolts=((.03, -.27), (.20, .04), (-.20, .04)), mid=(0, -.02))


def plate_corner(b):
    """Small corner with two borders."""
    shard(b, [(-.20, -.18, "t"), (.17, -.20, "j"), (.10, .12, "j"), (-.18, .21, "t")],
          lambda x, z: .9 * x * z + .5 * x * x, seed=11, bolts=((-.10, -.10),))


def plate_middle(b):
    """Piece out of the middle of a breastplate, torn all round and dished by the hit."""
    shard(b, [(-.30, -.26, "j"), (.24, -.30, "j"), (.36, .10, "j"), (.02, .33, "j"), (-.36, .14, "j")],
          lambda x, z: .16 * math.exp(-((x - .05) ** 2 + (z + .02) ** 2) / .035) + .25 * x * x, seed=14)


PLATES = [plate_cuisse, plate_rim, plate_point, plate_corner, plate_middle]
ATTACHMENTS = {"hammer": hammer, "shield": shield}
EXTRAS = {"l_shoulder/default_boiler": (boiler, False), "r_shoulder/default_boiler": (boiler, True)}
