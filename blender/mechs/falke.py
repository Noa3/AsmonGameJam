"""Falke, the 7 m runner: default parts, cloth panels, spear, winch, anchor and chain link.

Reference: art/mechs/mech-comparison-chart.png. Shape language: long pointed leaves that overlap like
the feathers of a falcon, one sharp ridge per plate, a dark corset waist, steep heeled feet.
Every function fills a Build with one slot; right-hand parts are mirrored from the left.
"""
import math

import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

from aegis import emblems as E
from aegis import hull as HL
from aegis.geo import (R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn, wrap)
from aegis.mech import ball_joint, nozzle
from aegis.rig import FALKE as SP, connector

G, IV, DK, GUN, BR, FIL = "gold", "ivory", "dark", "gun", "brass", "filigree"


# ------------------------------------------------------------------ small helpers
def stud(b, m, r=.009, mat=G):
    """Small domed rivet, 15 triangles."""
    with b.at(m):
        b.lathe([(r, 0), (r * .74, r * .55), (0, r * .74)], segs=5, mat=mat, caps=(False, False), smooth=60)


def bolt(b, m, r=.012, mat=GUN):
    """Hexagon bolt head on a washer."""
    with b.at(m):
        b.lathe([(r * 1.5, 0), (r * 1.5, r * .25), (r, r * .3), (r, r * .95)], segs=6, mat=mat, caps=(False, True), smooth=20)


def plate(b, P, us=5, vs=4, rivets=None, rivet_r=.010, row="", pitch=.15, **kw):
    """Build.plate with the edge treatment of this machine: 3 mm chamfers, flat narrow border, small studs.

    row: sides (L, R, T, B) that carry an evenly spaced row of studs inside the border.
    """
    trim = kw.get("trim", 0) * .86
    kw["trim"] = trim
    kw["bevel"] = min(kw.get("bevel", .005), .0032)
    kw["rise"] = min(kw.get("rise") or trim * .30, .0055)
    place = b.plate(P, us=us, vs=vs, **kw)
    pts = list(rivets or ())
    d = trim + .020

    def length(f):
        q = [f(x) for x in linspace(0, 1, 13)]
        return max(sum((a - c).length for a, c in zip(q, q[1:])), 1e-3)
    for side in row:
        along_u = side in "TB"
        L = length((lambda x: P(x, .5)) if along_u else (lambda x: P(.5, x)))
        n = max(2, round((L - 2 * d) / pitch) + 1)
        for k in range(n):
            x = lerp(d / L, 1 - d / L, k / (n - 1))
            w = length((lambda y: P(x, y)) if along_u else (lambda y: P(y, x)))
            if w < 2.8 * d:             # both rows would meet in the tip of a leaf
                continue
            y = d / w
            y = 1 - y if side in "BR" else y
            pts.append((x, y) if along_u else (y, x))
    for u, v in pts:
        stud(b, place(u, v), min(rivet_r, .0095), kw.get("rivet_mat", G))
    return place


def frame_at(P, u, v, flip=False):
    """Point and outward normal of a plate domain."""
    e = 1e-3
    n = (P(u, v + e) - P(u, v - e)).cross(P(u + e, v) - P(u - e, v)).normalized()
    return P(u, v), n * (-1 if flip else 1)


def seam(b, P, uv, w=.007, flip=False, off=.0016, mat="rubber"):
    """Dark joint line between two sheets along the points uv (put them on the creases of the plate)."""
    pn = [frame_at(P, u, v, flip) for u, v in uv]
    verts, faces = [], []
    for i, (p, n) in enumerate(pn):
        t = (pn[min(i + 1, len(pn) - 1)][0] - pn[max(i - 1, 0)][0]).normalized()
        c = n.cross(t).normalized() * w / 2
        verts += [p + c + n * off, p - c + n * off]
    for i in range(len(pn) - 1):
        faces.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])
    b.add(verts, faces, mat, bevel=0)


def strap(b, P, uv, w=.045, flip=False, off=.003, buckle=None, t=.009):
    """Leather strap that lies on P along uv; buckle: index of the span that carries the brass buckle."""
    pn = [frame_at(P, u, v, flip) for u, v in uv]
    rings, mid = [], None
    for i, (p, n) in enumerate(pn):
        d = (pn[min(i + 1, len(pn) - 1)][0] - pn[max(i - 1, 0)][0]).normalized()
        c = n.cross(d).normalized() * w / 2
        rings.append([p + c + n * off, p - c + n * off, p - c + n * (off + t), p + c + n * (off + t)][::-1])
    b.loft(rings, mat="leather", smooth=30)
    for i in (0, -1):
        p, n = pn[i]
        q = p.lerp(pn[1 if i == 0 else -2][0], .12)
        stud(b, aim(q + n * (off + t), q + n), .008)
    if buckle is not None:
        (p, n), (q, m) = pn[buckle], pn[buckle + 1]
        c, nn = (p + q) / 2, (n + m).normalized()
        with b.at(aim(c + nn * (off + t * .4), c + nn, up=q - p) @ S(w / .045, w / .045, 1) @ R("Z", 45)):
            b.lathe([(.044, 0), (.044, .012), (.030, .012), (.030, 0)], segs=4, mat=BR, caps=(False, False), smooth=10)
        with b.at(aim(c + nn * (off + t), c + nn, up=q - p)):
            b.box((.006, .050, .012), mat=BR, bevel=0)


def latch(b, P, u, v, flip=False, k=1.0, turn=0.0):
    """Toggle latch that pulls two shells together: base, lever, pin and two bolts."""
    p, n = frame_at(P, u, v, flip)
    with b.at(aim(p, p + n, up=(0, 0, 1)) @ R("Z", turn) @ S(k)):
        with b.at(T(0, 0, .006)):
            b.box((.078, .044, .014), mat=GUN, bevel=0, taper=(.95, .9))
        with b.at(T(.004, 0, .019)):
            b.box((.060, .022, .012), mat=BR, bevel=0, taper=(.8, .7))
        b.cyl((-.024, -.026, .016), (-.024, .026, .016), .008, segs=6, mat=BR, bevel=0)
        for x in (-.032, .032):
            stud(b, T(x, .0145 if x < 0 else -.0145, .013), .0055, BR)


def cover(b, P, u, v, w, h, flip=False, mat=IV):
    """Small bolted service cover in the plate P: dark joint, inset sheet, four bolts."""
    e = 1e-3
    lu = (P(u + e, v) - P(u - e, v)).length / (2 * e)
    lv = (P(u, v + e) - P(u, v - e)).length / (2 * e)
    sg = -1 if flip else 1

    def dom(m, off):
        def Q(a, c):
            p, n = frame_at(P, u + sg * (a - .5) * (w + m) / lu, v + (c - .5) * (h + m) / lv, flip)
            return p + n * off
        return Q
    b.plate(dom(.014, .0024), us=2, vs=2, t=.004, mat="rubber", bevel=0, back=False, inlay=False)
    b.plate(dom(0, .0062), us=2, vs=2, t=.006, mat=mat, bevel=.0015, back=False, inlay=False)
    for a in (.12, .88):
        for c in (.12, .88):
            p, n = frame_at(P, u + sg * (a - .5) * w / lu, v + (c - .5) * h / lv, flip)
            stud(b, aim(p + n * .006, p + n), .0065, GUN)


def hinge(b, p, q, r=.014, mats=(BR, GUN, BR)):
    """Pin hinge from p to q with three knuckles."""
    p, q = V(p), V(q)
    L = (q - p).length
    with b.at(aim(p, q)):
        b.lathe([(r, 0), (r, L * .33), (r * .82, L * .33), (r * .82, L * .67), (r, L * .67), (r, L)], segs=8,
                mats=[mats[0], mats[0], mats[1], mats[2], mats[2]], smooth=50)


def embroider(b, P, u, v, outlines, size, off, flip=False, turn=0.0):
    """Flat gold embroidery on cloth."""
    e = 1e-3
    lu = (P(u + e, v) - P(u - e, v)).length / (2 * e)
    lv = (P(u, v + e) - P(u, v - e)).length / (2 * e)
    sg = -1 if flip else 1
    ct, st = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for o in outlines:
        pts = []
        for x, y in o:
            x, y = (x * ct - y * st) * size, (x * st + y * ct) * size
            p, n = frame_at(P, u + sg * x / lu, v - y / lv, flip)
            pts.append(p + n * off)
        k = len(pts) // 2
        quads = [[i, i + 1, len(pts) - 2 - i, len(pts) - 1 - i] for i in range(k - 1)]
        n0 = (pts[1] - pts[0]).cross(pts[-1] - pts[0])
        b.add(pts, [q if n0.dot(frame_at(P, u, v, flip)[1]) > 0 else q[::-1] for q in quads], FIL, bevel=0, smooth=60)


def tent(u, c=.5, w=.5):
    """1 at c, falling linearly to 0 at distance w: the sharp ridge of a leaf plate."""
    return max(0.0, 1 - abs(u - c) / w)


def ridge(h, c=.5, w=.5, base=0.0, flare=0.0):
    return lambda u, v: base + h * tent(u, c, w) + flare * v


def stroke(pts, w, n=3):
    """Outline of a curved stroke that is thickest in the middle and ends in two points."""
    line = [V((p.x, p.y, 0)) for p in bezier([(x, y, 0) for x, y in pts], n)]
    a, c = [], []
    for i, p in enumerate(line):
        t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        q = V((-t.y, t.x, 0)) * w * .5 * (math.sin(math.pi * lerp(.06, .97, i / (len(line) - 1))) ** .8)
        a.append(p + q)
        c.append(p - q)
    return [(p.x, p.y) for p in a + c[::-1]]


def mirrored_outlines(o):
    return o + [[(-x, y) for x, y in q] for q in o]


# falcon wings: the ornament of the class, unit width per side about .5
WINGS = mirrored_outlines([stroke([(.045, -.10), (.20, .10), (.44, .50)], .085, 2),
                           stroke([(.045, -.24), (.24, -.06), (.50, .24)], .080, 2),
                           stroke([(.045, -.38), (.22, -.24), (.42, -.02)], .075, 2)])
LAUREL = [stroke([(0, -.52), (.02, 0), (0, .50)], .060, 2)]
LAUREL += mirrored_outlines([stroke([(.035, y), (.15 * k, y + .06), (.23 * k, y + .25)], .115, 2) for y, k in ((-.34, .75), (-.10, 1.0), (.14, .75))])


def relief(b, P, u, v, outlines, size, depth=.008, flip=False, mat=FIL, turn=0.0):
    """Bend a flat ornament onto the plate P around (u, v); its +Y points to the top of the plate."""
    e = 1e-3
    lu = (P(u + e, v) - P(u - e, v)).length / (2 * e)
    lv = (P(u, v + e) - P(u, v - e)).length / (2 * e)
    sg = -1 if flip else 1
    ct, st = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def project(x, y):
        x, y = x * ct - y * st, x * st + y * ct
        uu, vv = u + sg * x / lu, v - y / lv
        n = (P(uu, vv + e) - P(uu, vv - e)).cross(P(uu + e, vv) - P(uu - e, vv)).normalized() * sg
        return P(uu, vv), n
    E.stamp(b, outlines, None, size, depth, mat=mat, bevel=0, project=project)


def plume(b, pts, w, thick, side, n=6, mat=G):
    """Smooth metal plume: thin at the quill, full in the middle, long sharp tip, with a raised rib."""
    line = bezier(pts, n)
    L = len(line) - 1
    kw = pl([(0, .34), (.15, .60), (.45, 1), (.72, .80), (.90, .38), (1, .015)])
    sd = V(side)
    rings = []
    for i, p in enumerate(line):
        t = (line[min(i + 1, L)] - line[max(i - 1, 0)]).normalized()
        f = (sd - t * sd.dot(t)).normalized()
        r = t.cross(f)
        a, h = w * kw(i / L), thick * kw(i / L) ** .6
        rings.append([p + f * a * q + r * h * k for q, k in
                      ((1, 0), (.45, .55), (.12, 1), (-.10, .45), (-1, 0), (-.10, -.45), (.12, -1), (.45, -.55))])
    b.loft(rings, mat=mat, smooth=24)


def diamond_mount(b, c, w, h, d, fw, fd, normal=(0, -1, 0)):
    """Aether crystal in a gold frame; `normal` is the direction it faces."""
    with b.at(aim(c, V(c) + V(normal), up=(0, 0, 1))):
        b.gem(w, h, d, frame=G, fw=fw, fd=fd)


def strut(b, p, q, w, d, mat=GUN, up=(0, -1, 0), taper=(1, 1), bevel=.005):
    p, q = V(p), V(q)
    with b.at(aim(p, q, up=up)):
        b.box((w, d, (q - p).length), mat=mat, bevel=bevel, taper=taper, center=False)


def joint(b, m, r, w, bolts=5, segs=16, mat=DK):
    """Joint disc with one detailed face: local Z is the axle and points to the visible side."""
    h = w / 2
    with b.at(m):
        b.lathe([(r * .8, -h), (r, -h * .8), (r, h * .78), (r * .88, h * .88), (r * .70, h * .88), (r * .68, h * .74),
                 (r * .42, h * .74), (r * .36, h * 1.04)], segs=segs, mats=[mat, mat, G, G, G, mat, G], caps=(True, True))
        for k in range(bolts):
            a = 2 * math.pi * k / bolts
            b.rivet(T(r * .55 * math.cos(a), r * .55 * math.sin(a), h * .74), r * .08, G, segs=5)


# ------------------------------------------------------------------ trophy seats (model list 4.7c)
def seat_frame(c, n, up=(0, 0, 1)):
    """Frame of a seat: origin in its centre, +Z out of the plate, +Y up the limb (bone axes of the mount)."""
    z = V(n).normalized()
    y = (V(up) - z * z.dot(V(up))).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = V(c)
    return m


def seat_torso():
    return seat_frame((0, -.338, 4.765), (0, -1, -.03))


def seat_shoulder():
    x, y, _ = SP.shoulder
    return seat_frame((x + .068, y - .272, 5.593), (.16, -.80, .58))


def seat_upper_arm():
    x, y, _ = SP.shoulder
    # outer side, turned 28 degrees to the back and leaning out at the top: here the wide fan of TRO-KLINGENTANZ
    # misses fin, pauldron, back thruster and the winch on the bent forearm
    a, w = math.radians(8), math.radians(28)
    return seat_frame((x + .151, y + .046, 4.82), (math.cos(a) * math.cos(w), math.cos(a) * math.sin(w), -math.sin(a)), (0, .07, .998))


def seat_forearm():
    x, y, _ = SP.shoulder
    return seat_frame((x + .174, y + .005, 4.175), (1, 0, -.05))


def seat_leg():
    hx, hy, _ = SP.hip
    return seat_frame((hx + .180, hy + .028, 1.84), (1, 0, -.10))


def shoulder_tilt():
    x, y, z = SP.shoulder
    return T(x, y, z) @ R("Y", 5) @ T(-x, -y, -z)


def mirrored_mount(m):
    """The same seat on the right side. The up axis is mirrored as well, the arms hang at an angle."""
    return tuple(V((-q.x, q.y, q.z)) for q in m)


def mounts():
    """The six trophy mounting points: {slot: (point, outward normal, up)} on the model surface."""
    def at(m, off=.005):
        return m @ V((0, 0, off)), m.to_3x3() @ V((0, 0, 1)), m.to_3x3() @ V((0, 1, 0))
    A, L = SP.arm_matrix(), SP.leg_matrix()
    leg_ = at(L @ seat_leg())
    return {"torso": at(seat_torso()), "l_shoulder": at(shoulder_tilt() @ seat_shoulder()),
            "l_arm": at(A @ seat_upper_arm()), "r_arm": mirrored_mount(at(A @ seat_forearm())),
            "l_leg": leg_, "r_leg": mirrored_mount(leg_)}


def host(surf, angles, ss, off):
    """Body surface below a seat as a search tree, in the same frame as the seat."""
    nu, nv = 48, 14
    vs = [surf(lerp(*angles, i / nu), lerp(*ss, j / nv), off) for i in range(nu + 1) for j in range(nv + 1)]
    k = nv + 1
    return BVHTree.FromPolygons(vs, [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(nu) for j in range(nv)])


def seat(b, M, W, top, bot, fl=.026, dep=.045, tree=None, sag=.003, e=.13, trim=.018, back=True, t=.022):
    """Leaf plate with a clean flat field for a boss trophy, its border folded back onto the plate below.

    W: half width of the field as a function of the height, top/bot: height of the field (middle, side).
    dep: depth of the fold, or tree: the surface on which the fold ends. Never tears.
    """
    Mi = M.inverted().to_3x3()
    down = M.to_3x3() @ V((0, 0, -1))

    def fold(x, y):
        if tree:
            hit = tree.ray_cast(M @ V((x, y, .10)), down)[0]
            if hit is not None:
                return max(-dep, min(-.004, (Mi @ (hit - M.translation)).z))
        return -dep

    def P(u, v):
        q, qi = 2 * u - 1, 1 - 2 * e
        fu, ou = min(abs(q) / qi, 1), max(0.0, (abs(q) - qi) / (1 - qi))
        ov = max(0.0, (e - v) / e, (v - 1 + e) / e)
        y = lerp(lerp(*top, fu), lerp(*bot, fu), min(max((v - e) / (1 - 2 * e), 0), 1))
        x = (fu * W(y) + fl * ou) * (1 if q > 0 else -1)
        y += fl * ov * (1 if v < .5 else -1)
        o = max(ou, ov)
        z = -sag * fu * fu
        return M @ V((x, y, lerp(z, fold(x, y), o) if o > 0 else z))
    with b.expose(0):
        b.plate(P, us=[0, e, .5, 1 - e, 1], vs=[0, e, 1 - e, 1], t=t, trim=trim, rise=.005, bevel=.0032, inlay=False, back=back, smooth=18)
    return P


# ------------------------------------------------------------------ inner hull (model list 4.7b)
def liner(b, surf, angles, top, bot, off, us=8, vs=2, mat=GUN):
    """Dark inner sheet: closes the view through a hole in the armour above it."""
    with b.expose(.1), b.hidden():
        b.plate(wrap(surf, angles, top, bot, off), us=us, vs=vs, t=.004, mat=mat, bevel=0, back=False, walls="", inlay=False, smooth=75)


def stringer(b, P, uvs, off=.036, w=.026, h=.020, flip=False, mat="steel"):
    """Stiffening rib on the inner side of the plate P along the points uvs."""
    pn = [frame_at(P, u, v, flip) for u, v in uvs]
    rings = []
    for i, (p, n) in enumerate(pn):
        t = (pn[min(i + 1, len(pn) - 1)][0] - pn[max(i - 1, 0)][0]).normalized()
        c = n.cross(t).normalized() * w / 2
        rings.append([p - n * off + c, p - n * off - c, p - n * (off + h) - c * .6, p - n * (off + h) + c * .6])
    with b.expose(.1):
        b.loft(rings, mat=mat, smooth=30)


def hit(b, surf, a, z, rx, ry, rot=0, late=0, off=0.0, dep=.13):
    """Large tear at (angle, height) of a body surface, where the inner hull has frames and lines; rot 90 = upright."""
    p = surf(a, z, off)
    b.wound(aim(p, surf(a, z, off + .05), up=(0, 0, 1)), rx, ry, rot=rot, late=late, depth=dep)


def near_seat(b):
    """The seat protects itself; its guard only has to cover what lies right behind it, not the far side of the limb."""
    b.guard[:] = [(m, r, .11 if d > 5 else d) for m, r, d in b.guard]


def keep(b, c, axis, r, dep):
    """No tears within r of the axis through c (joints, crystal)."""
    c = V(c)
    b.guard.append((b.matrix @ aim(c, c + V(axis), up=(0, 0, 1)), r, dep))


# ------------------------------------------------------------------ helm
def head_surf():
    return body_surf([
        (5.795, 5.795, .040, .150, .050, 0, -.045), (5.87, 5.87, .102, .212, .115, 0, -.025),
        (5.97, 5.97, .158, .250, .185, 0, -.01), (6.10, 6.10, .197, .262, .238), (6.22, 6.22, .211, .256, .266),
        (6.32, 6.32, .197, .224, .264), (6.40, 6.40, .150, .160, .212), (6.445, 6.445, .086, .086, .124),
        (6.466, 6.466, .012, .012, .012, 0, .02)], n=2.15)


def helm(b):
    H = head_surf()
    hit(b, H, -60, 6.30, .125, .075, 25, 0, dep=.08)
    hit(b, H, 142, 6.14, .150, .090, 65, 2, dep=.08)
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .028, 0)):
            b.lathe([(.153, 5.685), (.116, 5.725), (.108, 5.98)], segs=20, mat=DK, caps=(False, False))
            for i in range(5):
                z = 5.728 + i * .038
                b.lathe([(.112, z), (.131, z + .008), (.131, z + .019), (.112, z + .027)], segs=13,
                        mat="rubber", caps=(False, False))
        for s in (-1, 1):
            b.piston((s * .100, .130, 5.69), (s * .105, .125, 5.96), r=.018, segs=8)
            b.hose([(s * .128, -.02, 5.69), (s * .146, -.05, 5.78), (s * .112, -.09, 5.90)], .016, segs=6, mat=BR, n=4)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.032) for a in range(0, 360, 20)] for s in (5.84, 5.92, 6.02, 6.14, 6.26, 6.36, 6.42)], mat=DK)
        # inner hull: frames, hoses and a brass line under skull and cheeks
        HL.rib(b, H, 6.06, 58, 302, -.036, w=.050, h=.012, n=8, mat="steel")
        HL.rib(b, H, 6.28, 46, 314, -.036, w=.044, h=.012, n=8, mat="steel")
        for s in (-1, 1):
            HL.cable(b, H, [(180 - s * 38, 6.00), (180 - s * 50, 6.12), (180 - s * 40, 6.30)], .012, -.028, mat="leather")
            HL.pipe(b, H, [(s * 78, 5.96), (s * 84, 6.10), (s * 76, 6.24)], .011, -.026, mat=BR)
        # skull shell, drawn out into a neck guard at the back
        plate(b, wrap(H, ((10, 54), (350, 306)), 6.455, [(0, 6.22), (.10, 6.205), (.17, 6.08), (.5, 5.90), (.83, 6.08), (.90, 6.205), (1, 6.22)],
                     lambda u, v: .004 + .040 * max(0, v - .55) * math.sin(math.pi * u) + .012 * tent(u, .5, .09)),
                us=[0, .10, .17, .27, .38, .5, .62, .73, .83, .90, 1], vs=[0, .16, .36, .58, .8, 1], t=.024, trim=.018,
                sides="B", bevel=.0035, rise=.006, smooth=30, back=False, rivets=[(.24, .86), (.76, .86), (.40, .90), (.60, .90)], rivet_r=.009)
        # beaked visor: one sharp ridge from the crest down between the eyes
        brow = wrap(H, (-90, 90), [(0, 6.35), (.5, 6.445), (1, 6.35)],
                    [(0, 6.235), (.14, 6.215), (.38, 6.150), (.5, 6.040), (.62, 6.150), (.86, 6.215), (1, 6.235)],
                    lambda u, v: .016 + .016 * v + (.014 + .038 * v) * tent(u, .5, .17))
        plate(b, brow, us=[0, .14, .26, .38, .5, .62, .74, .86, 1], vs=[0, .33, .68, 1], t=.026, trim=.016, bevel=.0035,
                rise=.006, sides="LRB", smooth=26, back=False, rivets=[(.08, .5), (.92, .5), (.20, .72), (.80, .72)], rivet_r=.009)
        line = [V((0, H(0, z).y - o, z)) for z, o in ((6.06, .082), (6.16, .066), (6.27, .048), (6.37, .034), (6.43, .030))]
        b.loft([[p + V((-w, .012, 0)), p + V((0, -.016, 0)), p + V((w, .012, 0)), p + V((0, .03, 0))]
                for p, w in zip(line, (.004, .011, .016, .022, .030))], mat=G, smooth=20)
        # eyes: narrow slits that rise outwards
        for s in (-1, 1):
            plate(b, wrap(H, (s * 8, s * 56), [(0, 6.150), (1, 6.222)], [(0, 6.098), (.25, 6.104), (1, 6.192)], -.002),
                    us=6, vs=2, t=.01, mat="glow", bevel=0, back=False, flip=s < 0)
        with b.hidden():
            plate(b, wrap(H, (-72, 72), 6.25, 6.04, -.018), us=9, vs=3, t=.008, mat="rubber", bevel=0, back=False)
        # face guard, pointed at the chin
        face = wrap(H, (-64, 64), [(0, 6.170), (.18, 6.140), (.42, 6.070), (.5, 6.010), (.58, 6.070), (.82, 6.140), (1, 6.170)],
                    [(0, 6.010), (.20, 5.915), (.38, 5.840), (.5, 5.765), (.62, 5.840), (.80, 5.915), (1, 6.010)],
                    lambda u, v: .012 + .046 * tent(u, .5, .30) * (1 - .25 * v))
        plate(b, face, us=[0, .18, .32, .42, .5, .58, .68, .82, 1], vs=[0, .3, .65, 1], t=.022, trim=.014, bevel=.003,
                rise=.005, sides="TB", smooth=24)
        for s in (-1, 1):
            for i in range(3):
                a = s * (25 + i * 8)
                p, q = H(a, 6.045 + .010 * i, .034 - .007 * i), H(a, 5.955 + .020 * i, .028 - .005 * i)
                with b.at(aim(p, q, up=p - V((0, 0, p.z)))):
                    b.box((.011, .012, (q - p).length), mat="rubber", bevel=.002, center=False)
        for s in (-1, 1):
            # cheek guard
            plate(b, wrap(H, ((s * 54, s * 42), (s * 122, s * 92)), [(0, 6.205), (.5, 6.215), (1, 6.185)],
                         [(0, 5.935), (.35, 5.880), (1, 6.010)], .036),
                    us=[0, .35, .7, 1], vs=[0, .5, 1], t=.020, trim=.015, flip=s < 0, row="B", pitch=.07, rivet_r=.007)
            # ear hub and the small swept wing of the falcon
            joint(b, T(s * .222, .040, 6.222) @ R("Y", 90 * s), .050, .060, bolts=0, segs=12, mat=GUN)
            W = net([[(s * .238, -.040, 6.246), (s * .246, .050, 6.276)], [(s * .254, .095, 6.258), (s * .252, .140, 6.326)],
                     [(s * .238, .270, 6.288), (s * .228, .300, 6.352)], [(s * .186, .455, 6.378), (s * .184, .460, 6.384)]])
            plate(b, W, us=[0, .5, 1], vs=[0, .33, .67, 1], t=.018, trim=.014, bevel=.003, rise=.005, flip=s < 0, smooth=30)
            W2 = net([[(s * .240, .000, 6.186), (s * .246, .050, 6.232)], [(s * .246, .135, 6.188), (s * .247, .155, 6.236)],
                      [(s * .224, .350, 6.262), (s * .224, .354, 6.268)]])
            plate(b, W2, us=2, vs=[0, .5, 1], t=.016, mat=G, tmat=G, trim=0, bevel=.003, flip=s < 0)
        # comb over the skull
        line = bezier([(0, -.150, 6.458), (0, .020, 6.474), (0, .140, 6.446), (0, .215, 6.380), (0, .262, 6.270)], 2)
        rings = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            o, w = V((1, 0, 0)).cross(t), lerp(.030, .005, i / (len(line) - 1))
            rings.append([p - V((w, 0, 0)), p + o * w * .9, p + V((w, 0, 0)), p - o * .035])
        b.loft(rings, mat=G, smooth=20)
        # crest: diadem on the brow, plumes sweep back in an S
        root = V((0, -.190, 6.435))
        with b.at(aim(root + V((0, .03, -.05)), root + V((0, .0, .10)))):
            b.lathe([(.052, 0), (.050, .030), (.040, .050), (.044, .060), (.044, .082), (.030, .098)], segs=12, mat=G, mats=[G, G, BR, BR, G])
        plumes = [  # control points relative to the root, width, side vector of the flat
            ([(0, .035, .17), (0, .215, .33), (0, .455, .425), (0, .640, .565)], .066, (0, .5, -.9)),
            ([(.014, -.015, .17), (.030, .100, .33), (.045, .235, .445), (.055, .335, .530)], .056, (.45, .6, -.6)),
            ([(-.014, -.010, .16), (-.030, .110, .31), (-.045, .260, .415), (-.055, .385, .480)], .056, (-.45, .6, -.6)),
            ([(.034, .050, .135), (.075, .230, .235), (.115, .450, .275), (.145, .640, .365)], .056, (.55, .4, -.75)),
            ([(-.034, .050, .135), (-.075, .230, .235), (-.115, .450, .275), (-.145, .640, .365)], .056, (-.55, .4, -.75)),
            ([(.045, .060, .085), (.110, .215, .135), (.165, .395, .130), (.205, .535, .175)], .046, (.7, .3, -.6)),
            ([(-.045, .060, .085), (-.110, .215, .135), (-.165, .395, .130), (-.205, .535, .175)], .046, (-.7, .3, -.6))]
        for pts, w, sd in plumes:
            plume(b, [root] + [root + V(p) for p in pts], w * 1.14, .020, sd, n=4)


# ------------------------------------------------------------------ torso
def chest_surf():
    return body_surf([
        (4.72, 4.72, .202, .168, .155), (4.86, 4.86, .226, .196, .178), (5.00, 5.00, .278, .256, .206),
        (5.14, 5.14, .326, .296, .236), (5.28, 5.28, .366, .316, .258), (5.42, 5.42, .366, .306, .264),
        (5.54, 5.54, .318, .240, .246), (5.64, 5.64, .225, .175, .200)], n=2.5)


def waist_surf():
    return body_surf([
        (4.38, 4.38, .240, .188, .178), (4.54, 4.54, .206, .166, .152), (4.67, 4.67, .194, .160, .145),
        (4.80, 4.80, .196, .164, .152), (4.94, 4.94, .206, .176, .164)], n=2.4)


def hip_surf():
    return body_surf([
        (3.74, 3.74, .060, .090, .090), (3.88, 3.88, .140, .165, .170), (4.04, 4.04, .235, .205, .210),
        (4.22, 4.22, .290, .228, .225), (4.38, 4.38, .282, .218, .210), (4.52, 4.52, .245, .190, .180)], n=2.5)


def thruster(name, s):
    p, d = SP.thrusters[name]
    return V((p[0] * s, p[1], p[2])), V((d[0] * s, d[1], d[2])).normalized()


def torso(b):
    C, W_, Hp = chest_surf(), waist_surf(), hip_surf()
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        with b.hidden():
            b.loft([[C(a, s, -.050) if not (-32 < ((a + 180) % 360 - 180) < 32 and s > 4.9) else C(a, s, -.15)
                     for a in range(0, 360, 15)] for s in (4.76, 4.88, 5.02, 5.16, 5.30, 5.44, 5.55, 5.62)], mat=DK)
            # cockpit pad behind the hatch
            plate(b, wrap(C, (-28, 28), 5.54, 4.98, -.135), us=5, vs=[0, .33, .36, .66, .69, 1], t=.02, mat="leather",
                    bevel=.004, back=False)
        keep(b, SP.core, (0, -1, 0), .28, .30)
        near_seat(b)
        hit(b, C, -62, 5.34, .190, .120, 50, 0)
        hit(b, C, 152, 5.30, .180, .110, 65, 1)
        hit(b, Hp, 52, 4.42, .150, .085, 10, 2, off=.05)
        # inner hull below breast, flank and shoulder blade: frames, lines and the breast servo
        for s in (-1, 1):
            for z_, a_ in ((4.96, 56), (5.11, 78), (5.27, 88), (5.42, 88)):
                HL.rib(b, C, z_, *sorted((s * 36, s * a_)), -.046, w=.054, h=.020, n=4, mat="steel")
            for z_ in (5.16, 5.36):
                HL.rib(b, C, z_, *sorted((s * 128, s * 176)), -.046, w=.054, h=.020, n=4, mat="steel")
            HL.pipe(b, C, [(s * 41, 4.92), (s * 46, 5.16), (s * 41, 5.47)], .015, -.032, mat=BR)
            HL.cable(b, C, [(s * 63, 4.96), (s * 71, 5.20), (s * 62, 5.47)], .014, -.032, n=2, mat="leather")
            HL.pipe(b, C, [(s * 102, 5.06), (s * 106, 5.24), (s * 102, 5.42)], .018, -.032, mat=GUN)
            HL.cable(b, C, [(s * 146, 5.06), (s * 154, 5.26), (s * 148, 5.48)], .013, -.034, n=2, mat="leather")
            with b.expose(.1):
                b.piston(C(s * 54, 5.13, -.012), C(s * 51, 5.43, -.014), r=.021, segs=7)
        for s in (-1, 1):
            # shoulder yoke
            b.cyl((s * .18, .02, 5.40), (s * .45, .02, 5.40), .100, segs=14, mat=DK, bevel=0)
            b.cyl((s * .345, .02, 5.40), (s * .385, .02, 5.40), .128, segs=16, mat=GUN, bevel=0)
            b.piston((s * .17, -.16, 5.50), (s * .41, -.11, 5.44), r=.024, segs=7)
            b.piston((s * .17, .19, 5.50), (s * .41, .13, 5.44), r=.024, segs=6)
            b.cyl((s * .41, .02, 5.48), (s * .41, .02, 5.565), .062, segs=12, mat=GUN, bevel=0)
        with b.at(T(0, .028, 0)):
            b.lathe([(.250, 5.585), (.222, 5.625), (.206, 5.655)], segs=24, mat=GUN, caps=(False, False))
        K = body_surf([(5.58, 5.58, .262, .222, .232, 0, .03), (5.90, 5.90, .226, .204, .218, 0, .03)], n=2.2)

        def breast(u, v):
            return .006 + .060 * bu(u) * bv(v)
        bu, bv = pl([(0, .10), (.42, 1), (.74, .40), (1, 0)]), smooth_fn([(0, 0), (.42, 1), (.75, .62), (1, .16)])
        for s in (1, -1):
            f = s < 0
            # pointed breastplate
            plate(b, wrap(C, (s * 12, s * 85), [(0, 5.575), (.40, 5.590), (.75, 5.555), (1, 5.470)],
                         [(0, 4.975), (.42, 5.065), (.72, 5.165), (1, 5.290)], breast),
                    us=[0, .21, .42, .57, .72, .86, 1], vs=[0, .20, .40, .60, .80, 1], t=.030, trim=.022, bevel=.0045, flip=f, smooth=25, back=False, row="RB", pitch=.13)
            # swept leaf under it, runs down to the point of the hatch
            plate(b, wrap(C, (s * 13, s * 100), [(0, 4.970), (.42, 5.060), (.72, 5.160), (1, 5.285)],
                         [(0, 4.845), (.42, 4.920), (.72, 5.030), (1, 5.165)], ridge(.010, .0, 1.0, -.002)),
                    us=[0, .42, .72, 1], vs=[0, .5, 1], t=.026, trim=.020, bevel=.004, flip=f, back=False, row="B", pitch=.13)
            # flank, two straps with buckles pull breast and back plate together
            FL = wrap(C, (s * 90, s * 130), [(0, 5.43), (1, 5.47)], [(0, 5.16), (.5, 5.03), (1, 5.09)], -.004)
            plate(b, FL, us=4, vs=3, t=.024, trim=.018, flip=f, back=False)
            for v in (.24, .62):
                strap(b, wrap(C, (s * 72, s * 140), 5.45, 5.10, .020), [(0, v), (.22, v), (.42, v), (.62, v), (.82, v), (1, v)], .040, f, buckle=2)
            # shoulder blade, cut like a folded wing
            plate(b, wrap(C, (s * 126, s * 176), [(0, 5.470), (.5, 5.580), (1, 5.625)], [(0, 5.140), (.40, 4.955), (.72, 5.100), (1, 5.190)],
                         ridge(.030, .45, .5, .010)),
                    us=[0, .22, .45, .72, 1], vs=[0, .3, .62, 1], t=.030, trim=.022, bevel=.0045, flip=f, smooth=24, back=False, row="L", pitch=.14)
            # trapezius
            plate(b, net([[(s * .215, .115, 5.655), (s * .232, -.01, 5.655), (s * .200, -.120, 5.635)],
                         [(s * .305, .130, 5.600), (s * .325, -.01, 5.605), (s * .295, -.160, 5.580)],
                         [(s * .375, .125, 5.535), (s * .395, -.01, 5.540), (s * .365, -.165, 5.515)]]),
                    us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, bevel=.004, flip=not f)
            # high collar, open at the throat
            plate(b, wrap(K, (s * 27, s * 178), [(0, 5.735), (.16, 5.800), (.50, 5.880), (1, 5.862)], 5.605),
                    us=[0, .16, .33, .5, .75, 1], vs=3, t=.024, trim=.020, bevel=.004, sides="TLR", flip=f, smooth=30,
                    rivets=[(.10, .62), (.50, .62), (.88, .62)], rivet_r=.010)
        # gorget with a small gold clasp
        K2 = body_surf([(5.52, 5.52, .275, .268, .2), (5.63, 5.63, .250, .232, .2), (5.76, 5.76, .236, .200, .2)], n=2.3)
        plate(b, wrap(K2, (-31, 31), [(0, 5.738), (.5, 5.690), (1, 5.738)], [(0, 5.610), (.5, 5.530), (1, 5.610)], ridge(.012, base=.014)),
                us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.024, trim=.018, bevel=.004, smooth=22)
        # spine: overlapping scales, the upper one lies on the next
        for i in range(5):
            z, a = 5.630 - i * .158, (25, 25, 24, 22, 20)[i]
            plate(b, wrap(C, (180 - a, 180 + a), [(0, z - .030), (.5, z), (1, z - .030)], [(0, z - .150), (.5, z - .245), (1, z - .150)],
                         lambda u, v, i=i: .034 - .002 * i + .030 * v + .030 * tent(u)),
                    us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.024, trim=.016, bevel=.004, smooth=20, sides="LRB", back=False, rivets=[(.13, .40), (.87, .40)])
        # main thrusters, each under a pointed leaf that grows out of the shoulder blade
        for s in (-1, 1):
            p, d = thruster("thruster_back_L", s)
            nozzle(b, aim(p - d * .17, p), .134, .31, k=1.3, segs=16)
            b.cyl(p - d * .48, p - d * .27, .070, .096, segs=14, mat=GUN, bevel=0)
            plate(b, net([[(s * .060, .240, 5.420), (s * .195, .305, 5.480), (s * .325, .195, 5.390)],
                         [(s * .062, .410, 5.215), (s * .215, .525, 5.225), (s * .372, .345, 5.190)],
                         [(s * .190, .592, 4.965), (s * .242, .622, 4.925), (s * .292, .575, 4.965)]]),
                    us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.022, bevel=.0045, flip=s > 0, smooth=20, row="T", pitch=.11)
            # gimbal actuators of the nozzle
            x_ = V((d.y, -d.x, 0)).normalized()
            for k in (-1, 1):
                q = p - d * .40 + x_ * .10 * k
                b.piston(q - V((0, .06, 0)), p + d * .045 + x_ * .116 * k, r=.0165, segs=7)
        # belly leaf below the crystal: hangs on two arms from the chest, free field for a trophy
        seat(b, seat_torso(), pl([(-.27, .060), (-.13, .140), (.06, .178), (.21, .204)]), (.165, .212), (-.240, -.135),
             fl=.020, dep=.046, sag=.030)
        M = seat_torso()
        for s in (-1, 1):
            strut(b, W_(s * 30, 4.90, -.02), M @ V((s * .110, .090, -.034)), .050, .034, mat=GUN, up=(0, 0, 1), bevel=0)
            b.piston(W_(s * 42, 4.88, -.01), M @ V((s * .085, -.060, -.042)), r=.016, segs=7)
    # ---- hatch with the crystal
    with b.bone("hatch"):
        P = wrap(C, ((-15, -25), (15, 25)), [(0, 5.560), (.5, 5.540), (1, 5.560)], [(0, 5.110), (.25, 5.040), (.5, 4.945), (.75, 5.040), (1, 5.110)],
                 ridge(.034, base=.036))
        plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.034, trim=.020, bevel=.0045, smooth=22,
                row="LR", pitch=.13)
        # long gold diamond that carries the crystal
        with b.at(aim((0, -.405, 5.290), (0, -1, 5.290), up=(0, 0, 1))):
            o = [(0, .335), (-.060, .165), (-.158, 0), (-.062, -.150), (0, -.262), (.062, -.150), (.158, 0), (.060, .165)]
            b.prism(o, .040, mat=G, bevel=.005, taper=.90)
        diamond_mount(b, (0, -.445, 5.290), .170, .330, .070, .040, .040)
        for s in (-1, 1):
            hinge(b, (s * .045, -.268, 5.572), (s * .150, -.254, 5.572), .017)
    # ---- corset waist
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, s, -.022) for a in range(0, 360, 18)] for s in (4.42, 4.54, 4.67, 4.80, 4.93)], mat="rubber")
        for s in (-1, 1):
            f = s < 0
            rows = [(4.915, 4.800), (4.792, 4.685), (4.677, 4.570), (4.562, 4.450)]
            for z0, z1 in rows:
                plate(b, wrap(W_, (s * 2, s * 38), [(0, z0 - .055), (1, z0)], [(0, z1 - .055), (1, z1)], ridge(.008, 0, 1, .002)),
                        us=[0, .5, 1], vs=[0, .5, 1], t=.022, mat=GUN, bevel=.004, flip=f, back=False)
                plate(b, wrap(W_, (s * 52, s * 108), [(0, z0), (1, z0 + .045)], [(0, z1), (1, z1 + .045)], .0),
                        us=[0, .5, 1], vs=[0, .5, 1], t=.022, mat=DK, bevel=.004, flip=f, back=False)
            # gold stays of the corset
            line = [W_(s * a, z, .010) for a, z in ((50, 4.93), (45, 4.80), (43, 4.67), (45, 4.55), (52, 4.44))]
            b.tube(bezier(line, 2), .0125, segs=6, mat=G)
            b.piston((s * .172, -.085, 4.44), (s * .205, -.075, 4.94), r=.020, segs=8)
            b.hose([(s * .145, .115, 4.44), (s * .188, .118, 4.66), (s * .150, .125, 4.95)], .020, segs=6, mat="rubber", ribs=.115, n=3)
        for i in range(5):
            with b.at(T(0, .165 + .012 * abs(i - 2), 4.475 + i * .092)):
                b.box((.094, .070, .070), mat=GUN, bevel=.005, taper=(.8, .7))
    # ---- hips
    with b.bone("pelvis"):
        connector(b, SP, "hip", "torso")
        with b.mirrored():
            connector(b, SP, "hip", "torso")
        with b.hidden():
            b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (3.76, 3.88, 4.04, 4.22, 4.38, 4.50)], mat=DK)
        for s in (-1, 1):
            f = s < 0
            # belt: three wings that rise outwards
            plate(b, wrap(Hp, (s * 22, s * 74), [(0, 4.475), (.45, 4.560), (1, 4.650)], [(0, 4.290), (.5, 4.270), (1, 4.350)],
                         lambda u, v: .040 + .060 * u * abs(v - .35) + .035 * v), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.030, trim=.022, bevel=.0045,
                    flip=f, back=False, row="B", pitch=.10)
            plate(b, wrap(Hp, (s * 70, s * 128), [(0, 4.610), (.5, 4.565), (1, 4.520)], [(0, 4.330), (.5, 4.270), (1, 4.300)],
                         lambda u, v: .026 + .060 * (1 - u) * abs(v - .35) + .040 * v), us=[0, .33, .66, 1], vs=[0, .5, 1], t=.028, trim=.020, bevel=.004,
                    flip=f, back=False, rivets=[(.5, .5)], rivet_r=.013)
            plate(b, wrap(Hp, (s * 130, s * 174), [(0, 4.525), (1, 4.560)], [(0, 4.290), (1, 4.290)], lambda u, v: .024 + .040 * v), us=[0, .5, 1], vs=[0, .5, 1],
                    t=.028, trim=.020, bevel=.004, flip=f, back=False, rivets=[(.5, .5)], rivet_r=.013)
            # dark mechanics between tasset and skirt
            plate(b, wrap(Hp, (s * 26, s * 66), 4.33, [(0, 4.02), (.5, 4.04), (1, 4.14)], .004), us=3, vs=4, t=.022, mat=GUN, bevel=.004, flip=f)
            b.piston((s * .215, -.235, 4.34), (s * .125, -.215, 3.98), r=.024, segs=8)
            HL.rib(b, Hp, 4.42, *sorted((s * 26, s * 124)), -.014, w=.050, h=.022, n=6, mat="steel")
            HL.pipe(b, Hp, [(s * 30, 4.36), (s * 78, 4.36), (s * 124, 4.34)], .016, .004, mat=BR)
            HL.cable(b, Hp, [(s * 134, 4.44), (s * 152, 4.34), (s * 170, 4.42)], .014, -.002, n=2, mat="leather")
        # front tasset: a long leaf with the wings of the class
        tas = net([[(-.165, -.258, 4.550), (0, -.292, 4.472), (.165, -.258, 4.550)],
                   [(-.198, -.292, 4.340), (0, -.352, 4.310), (.198, -.292, 4.340)],
                   [(-.158, -.335, 4.040), (0, -.398, 4.030), (.158, -.335, 4.040)],
                   [(-.088, -.362, 3.790), (0, -.408, 3.780), (.088, -.362, 3.790)],
                   [(-.006, -.388, 3.585), (0, -.392, 3.575), (.006, -.388, 3.585)]])
        plate(b, tas, row="LR", pitch=.16, us=[0, .25, .5, .75, 1], vs=[0, .12, .25, .5, .75, .9, 1], t=.028, trim=.024, bevel=.005, smooth=20)
        for s in (-1, 1):
            hinge(b, (s * .070, -.312, 4.504), (s * .140, -.288, 4.534), .014)
            stringer(b, tas, [(.5 - s * .26, .10), (.5 - s * .25, .40), (.5 - s * .18, .74)])
        for v in (.16, .50):
            stringer(b, tas, [(.20, v), (.5, v), (.80, v)], off=.032, h=.014)
        relief(b, tas, .5, .33, WINGS, .215, .009)
        with b.at(aim((0, -.350, 4.400), (0, -1.0, 4.46), up=(0, 0, 1))):
            b.prism([(0, .085), (-.036, 0), (0, -.135), (.036, 0)], .030, mat=G, bevel=.004, taper=.55)
        # rear tassets: two leaves, the cloth hangs below them
        rear2 = net([[(.190, .262, 4.240), (0, .300, 4.240), (-.190, .262, 4.240)], [(.165, .335, 3.960), (0, .385, 3.950), (-.165, .335, 3.960)],
                     [(.008, .400, 3.640), (0, .405, 3.630), (-.008, .400, 3.640)]])
        plate(b, rear2, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.024, trim=.022, bevel=.004, smooth=20)
        rear = net([[(.165, .225, 4.545), (0, .262, 4.545), (-.165, .225, 4.545)], [(.225, .292, 4.270), (0, .352, 4.260), (-.225, .292, 4.270)],
                    [(.010, .400, 3.935), (0, .405, 3.925), (-.010, .400, 3.935)]])
        plate(b, rear, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.022, bevel=.0045, smooth=20, row="LR", pitch=.16)


def torso_arm_rings(b):
    with b.bone("spine_upper"):
        connector(b, SP, "arm", "torso")
        with b.mirrored():
            connector(b, SP, "arm", "torso")


# ------------------------------------------------------------------ shoulder (left): pauldron and fin
def fin_blade(b, L, k, front, back, cap=True):
    """One blade of the shoulder fin in its own frame: +Z to the tip, +Y leading edge, -X front face.

    L length, k width factor; front/back: list of (top edge, bottom edge, offset) of the plates.
    """
    yr = smooth_fn([(0, .060), (.08, .112), (.35, .128), (.60, .104), (.82, .058), (1, .003)])
    yl = smooth_fn([(0, -.060), (.10, -.130), (.34, -.180), (.55, -.168), (.80, -.092), (1, -.003)])
    th = smooth_fn([(0, .050), (.20, .070), (.55, .052), (1, .005)])
    UR = .60

    def P0(u, s, side, off):
        y = lerp(yl(s), yr(s), u) * k - .11 * k * s ** 1.9
        return V((-side * (th(s) * k * min(u / UR, (1 - u) / (1 - UR)) + off), y, s * L))

    def dom(top, bot, side, off):
        ft, fb = pl(top), pl(bot)
        return lambda u, v: P0(u, lerp(ft(u), fb(u), v), side, off)
    def local(u, s):
        return th(s) * k * min(u / UR, (1 - u) / (1 - UR))      # half thickness of the blade
    # dark spar with frames and a hose on both sides, right below the sheets
    b.loft([[P0(u, s, side, -(min(.026, .45 * local(u, s)) if u == UR else .010)) for side, u in ((1, .08), (1, UR), (1, .95), (-1, .95), (-1, UR), (-1, .08))]
            for s in (.0, .12, .3, .5, .7, .86, .95)], mat=DK, smooth=20)
    with b.expose(.1):
        for side in (1, -1):
            for s in ((.24, .34, .48, .60, .72) if cap else (.35, .6)):
                b.loft([[P0(u, s + ds, side, -f * local(u, s)) for ds, f in ((-.016, .62), (0, .24), (.016, .62))] for u in (.22, UR, .84)], mat="steel", smooth=20)
            if cap:
                b.tube([P0(u, s, side, -.30 * local(u, s)) for u, s in ((.44, .20), (.40, .38), (.46, .56), (.52, .72))], .0095, segs=5, mat="copper")
    for side, rows in ((1, front), (-1, back)):
        for top, bot, off in rows:
            plate(b, dom(top, bot, side, off), us=[0, .3, UR, .82, 1], vs=[0, .3, .62, 1], t=.014, trim=.020 * k ** .5, rise=.006,
                    bevel=.0035, flip=side < 0, smooth=18, back=False)
    if cap:
        for side in (1, -1):
            plate(b, dom([(0, .050), (.6, .0), (1, .0)], [(0, .085), (.6, .150), (1, .075)], side, .034), us=[0, .3, UR, 1], vs=2,
                  t=.024, trim=.018, flip=side < 0, smooth=18)
    return P0


FIN_ROOT, FIN_TIP = V((.600, .330, 6.135)), V((1.880, .520, 5.020))


def shoulder_surf():
    x, y, _ = SP.shoulder
    cx = x + .025
    return body_surf([(0, 5.715, .020, .020, .020, cx, y), (.08, 5.700, .110, .130, .130, cx, y), (.25, 5.645, .200, .205, .200, cx, y),
                   (.5, 5.535, .268, .262, .252, cx, y), (.8, 5.375, .312, .292, .282, cx, y), (1, 5.245, .326, .298, .288, cx, y),
                   (1.3, 5.060, .305, .280, .272, cx, y), (1.6, 4.890, .262, .245, .240, cx, y)], n=2.2)


def shoulder_l(b):
    """Left shoulder: two feathers, short at the side, so that a trophy on the upper arm stays free; seat on the front."""
    shoulder(b, left=True)


def shoulder(b, left=False):
    x, y, z = SP.shoulder
    cx = x + .025
    D = shoulder_surf()
    with b.bone("shoulder.L"):
        with b.at(T(x, y, z), R("Y", 5), T(-x, -y, -z)):
            b.cyl((.41, y, 5.555), (.41, y, 5.625), .052, segs=14, mat=GUN, bevel=.004)
            with b.at(T(.47, y, 5.615)):
                b.box((.18, .10, .045), mat=DK, bevel=.005)
            with b.hidden():
                plate(b, wrap(D, (-20, 200), .10, [(0, .92), (.62, .92), (.72, .62), (1, .50)] if left else .92, -.046), us=[0, .17, .34, .5, .62, .72, .86, 1] if left else 7,
                      vs=3, t=.012, mat=DK, bevel=0)
            near_seat(b)
            if left:
                hit(b, D, 84, .64, .190, .115, 20, 1)
            else:
                hit(b, D, 58, .70, .220, .135, 20, 0)
                hit(b, D, 112, 1.24, .150, .090, 70, 3)
            # inner hull: frames, two carriers and lines
            HL.rib(b, D, .74, 4, 116 if left else 176, -.046, w=.060, h=.016, n=7, mat="steel")
            if not left:
                HL.rib(b, D, 1.12, 34, 146, -.078, w=.056, h=.018, n=5, mat="steel")
                HL.rib(b, D, 1.36, 54, 126, -.078, w=.050, h=.018, n=4, mat="steel")
                for a in (64, 116):
                    HL.pipe(b, D, [(a, .84), (a, 1.12), (a, 1.42)], .012, -.080, mat=GUN)
            for a in (40, 140):
                HL.cable(b, D, [(a - 12, .34), (a + 6, .56), (a, .62 if left and a > 90 else .88)], .013, -.040, n=2, mat="leather")
            HL.pipe(b, D, [(84, .36), (84, .60), (84, .86)], .013, -.040, mat=BR)
            # three feathers, the upper one on top
            rows = (((24, 156), 1.00, 1.66, 1.20, -.026), ((-4, 184), .55, 1.32, .80, .000), ((-34, 214), .0, .96, .42, .026))
            if left:
                rows = (((2, 126), .50, 1.14, .84, -.004), ((-34, 214), .0, .90, .44, .020))
                M = seat_shoulder()
                seat(b, M, pl([(-.24, .095), (-.09, .170), (.10, .172), (.19, .120)]), (.200, .150), (-.250, -.145),
                     dep=.075, tree=host(D, (-90, 90), (.0, 1.2), .032), sag=.022, back=False)
            for (a0, a1), top, tip, side, o in rows:
                plate(b, wrap(D, ((a0, a0 + 6), (a1, a1 - 6)), top, [(0, side), (.17, lerp(side, tip, .42)), (.33, lerp(side, tip, .58)), (.5, tip), (.67, lerp(side, tip, .58)),
                                                                    (.83, lerp(side, tip, .42)), (1, side)],
                             lambda u, v, o=o: o + .022 * v + .026 * tent(u, .5, .17)),
                        us=[0, .17, .33, .5, .67, .83, 1], vs=[0, .33, .68, 1], t=.026, trim=.024, sides="LRB", bevel=.0045, smooth=26,
                        row="" if left and o > .01 else "B", pitch=.16, back=o < .01,
                        rivets=[(u, pl([(.5, .92), (1, .82)])(u)) for u in (.50, .62, .74, .86, .96)] if left and o > .01 else None)
            bolt(b, T(cx, y + (.03 if left else 0), 5.738), .030, BR)
            # leaf that stands up beside the neck
            N_ = body_surf([(0, 5.50, .255, .262, .262, cx, y), (1, 5.845, .262, .170, .170, cx, y)], n=2.1)
            plate(b, wrap(N_, (318, 222), [(0, .34), (.25, .70), (.5, 1.0), (.75, .70), (1, .34)], .012), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                    vs=[0, .5, 1], t=.024, trim=.020, bevel=.004, sides="TLR", flip=True, rivets=None)
        # ---- fin on its jointed arm
        m0, m1 = V((.455, .215, 5.560)), V((.475, .335, 5.860))
        joint(b, T(*m0) @ R("Y", 90), .072, .150, bolts=0, segs=12)
        b.cyl((.44, .06, 5.56), m0, .046, segs=12, mat=GUN)
        for dx in (-.050, .050):
            strut(b, m0 + V((dx, 0, 0)), m1 + V((dx, 0, 0)), .026, .088, mat=GUN, taper=(1, .8))
        b.piston(m0 + V((0, -.020, .04)), m1 + V((0, -.05, .04)), r=.024, segs=8)
        joint(b, T(*m1) @ R("Y", 90), .066, .165, bolts=0, segs=12)
        strut(b, m1, FIN_ROOT + V((-.03, .01, -.02)), .095, .105, mat=DK, taper=(.9, .9), bevel=.007)
        b.piston(m1 + V((.07, .02, .02)), V((.700, .375, 5.960)), r=.022, segs=8)
        b.hose([m0 + V((-.03, .07, .05)), m1 + V((-.06, .09, .02)), FIN_ROOT + V((-.06, .07, .0))], .018, segs=6, n=4)
        M = aim(FIN_ROOT, FIN_TIP, up=(.62, .30, .72))
        L = (FIN_TIP - FIN_ROOT).length
        with b.at(M):
            joint(b, T(0, 0, .03) @ R("Y", -90), .070, .175, bolts=5)
            up_ = ([(0, .105), (.3, .060), (1, .040)], [(0, .420), (.3, .500), (.60, .625), (1, .440)], .020)
            lo_ = ([(0, .375), (1, .395)], [(0, .985), (.60, 1.0), (1, .985)], .002)
            F_ = fin_blade(b, L, 1.10, [lo_, up_], [lo_, up_])
            relief(b, lambda u, v: F_(u, v, 1, .030), .36, .315, [stroke([(-.12, -.20), (-.02, .0), (-.05, .26)], .07), stroke([(.02, -.26), (.10, -.02), (.08, .22)], .07),
                                                              stroke([(.16, -.28), (.21, -.08), (.20, .14)], .06)], .23, .008, turn=180)
            q, n = frame_at(lambda a, c: F_(a, c, 1, .010), .50, .60)
            b.wound(aim(q, q + n, up=(0, 0, 1)), .230, .110, rot=80, late=2 if left else 1, depth=.10)
            # actuator of the blade, bolts of the lap joint, service cover
            for side in (1, -1):
                for u in (.16, .34, .74, .88):
                    q, n = frame_at(lambda a, c: F_(a, c, side, .030), u, pl([(0, .385), (.3, .465), (.6, .585), (1, .405)])(u), side < 0)
                    bolt(b, aim(q, q + n), .008, GUN)
                seam(b, lambda a, c: F_(a, c, side, .022), [(.06, .235), (.3, .235), (.6, .235), (.82, .235), (.95, .235)], flip=side < 0)
            cover(b, lambda a, c: F_(a, c, 1, .022), .80, .30, .060, .150)
            cover(b, lambda a, c: F_(a, c, -1, .022), .34, .33, .090, .150, flip=True)
            # short second feather behind the trailing edge
            # (left: closer to the blade and shorter, it passes above the trophy of the upper arm)
            with b.at(T(.062, -.090 if left else -.105, .17), R("X", 7 if left else 15)):
                one = ([(0, .10), (1, .06)], [(0, .985), (.60, 1.0), (1, .985)], .004)
                fin_blade(b, .84 if left else .98, .66 if left else .70, [one], [one], cap=False)
        p, d = thruster("thruster_shoulder_L", 1)
        nozzle(b, aim(p - d * .12, p), .084, .20, segs=14)
        with b.at(aim(p - d * .31, p)):
            b.lathe([(.044, -.03), (.074, .01), (.084, .04), (.084, .12), (.066, .15)], segs=14, mat=IV, mats=[G, G, IV, G], bevel=.004)
        b.cyl(m1 + V((.02, .0, .02)), p - d * .22, .046, segs=10, mat=GUN, bevel=0)


# ------------------------------------------------------------------ arms
def forearm_surf(x, y):
    return body_surf([(4.70, 4.70, .100, .110, .130, x, y), (4.56, 4.56, .128, .136, .156, x, y), (4.42, 4.42, .140, .148, .158, x, y),
                      (4.20, 4.20, .120, .126, .130, x, y), (3.98, 3.98, .098, .102, .104, x, y), (3.80, 3.80, .108, .112, .112, x, y)], n=2.3)


def upper_arm(b, left=False):
    x, y, z = SP.shoulder
    ez = SP.elbow_z
    keep(b, SP.arm_matrix() @ V((x, y, ez)), (0, 1, 0), .13, .5)
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()), b.bone("upper_arm.L"):
        b.cyl((x, y, z - .08), (x, y, ez + .05), .078, .064, segs=16, mat=DK)
        for zz in (5.205, 5.160, 5.115):
            with b.at(T(x, y, zz)):
                b.lathe([(.076, -.016), (.090, -.008), (.090, .008), (.076, .016)], segs=12, mat="rubber", caps=(False, False))
        U = body_surf([(5.22, 5.22, .112, .118, .122, x, y), (5.02, 5.02, .124, .130, .134, x, y), (4.78, 4.78, .104, .108, .114, x, y)], n=2.3)
        plate(b, wrap(U, (12, 172), [(0, 5.10), (.5, 5.20), (1, 5.10)], [(0, 4.86), (.25, 4.82), (.5, 4.70), (.75, 4.82), (1, 4.86)], ridge(.016, .5, .3)),
                us=[0, .17, .33, .5, .67, .83, 1], vs=[0, .5, 1], t=.022, trim=.018, bevel=.004, rivets=[(.10, .5), (.90, .5)], rivet_r=.010, back=False)
        # inner hull: sheet, two frames, a brass line and a hose below the outer leaf
        liner(b, U, (14, 170), 5.13, 4.76, -.038, us=7, vs=3)
        for z_ in (5.02, 4.87):
            HL.rib(b, U, z_, 16, 168, -.040, w=.040, h=.014, n=5, mat="steel")
        HL.pipe(b, U, [(62, 5.11), (66, 4.96), (74, 4.79)], .011, -.030, mat=BR)
        HL.cable(b, U, [(118, 5.11), (126, 4.96), (108, 4.79)], .011, -.030, n=2, mat="leather")
        if left:
            # broad leaf that stands off the arm and carries a trophy clear of the shoulder
            seat(b, seat_upper_arm(), pl([(-.22, .085), (-.09, .166), (.09, .176), (.20, .112)]), (.212, .140), (-.215, -.130), dep=.055, sag=.014)
            M = seat_upper_arm()
            for u in (-.075, .075):
                q = M @ V((u, .110, -.016))
                strut(b, M @ V((u * .8, .090, -.100)), q, .040, .055, mat=GUN, up=(0, 0, 1), bevel=0)
        strap(b, wrap(U, (176, 364), 5.0, 4.9, .002), [(0, 0), (.2, 0), (.4, 0), (.6, 0), (.8, 0), (1, 0)], .036, buckle=2)
        plate(b, wrap(U, (194, 346), 5.06, [(0, 4.88), (.5, 4.82), (1, 4.88)], -.012), us=[0, .33, .66, 1], vs=3, t=.018, mat=GUN, bevel=.005)
        for s in (-1, 1):
            b.piston((x + s * .050, y - .098, 5.06), (x + s * .050, y - .090, ez + .03), r=.022, segs=8)
            with b.at(T(x + s * .084, y, ez + .060)):
                b.box((.026, .100, .21), mat=GUN, bevel=.005, taper=(1, .8))
        b.hose([(x - .04, y + .10, 5.06), (x - .08, y + .135, 4.84), (x - .03, y + .115, 4.56)], .017, segs=6, ribs=.13, n=3)


def gauntlet(b, k=1.0, grip=.036, open_=0.0):
    """Armoured left hand, hanging pose, origin at the wrist, fingers curled around an axis along Y.

    Lames close the wrist, every finger link that shows carries its own scale.
    """
    with b.at(S(k)):
        g, cz = grip / k, -.205
        with b.expose(0):
            b.lathe([(.055, -.05), (.074, -.02), (.074, .03), (.062, .045)], segs=12, mat="rubber")
            with b.at(T(.030, 0, -.100)):
                b.box((.070, .186, .125), mat=DK, bevel=.010, taper=(.9, .82))
            with b.at(T(-.018, .005, -.100)):
                b.box((.045, .150, .110), mat="rubber", bevel=0, taper=(1, .85))
        # wrist: two lames that slide over each other, the lower one reaches the back of the hand
        WS = body_surf([(-.085, -.085, .088, .114, .070), (-.02, -.02, .090, .104, .084), (.05, .05, .088, .094, .088)], n=2.5)
        for z0, z1, o in ((.045, -.022, .008), (-.014, -.074, .0)):
            b.plate(wrap(WS, (-84, 264), z0, [(0, z1 + .012), (.5, z1 - .008), (1, z1 + .012)], lambda u, v, o=o: o + .010 * v), us=linspace(0, 1, 9), vs=2, t=.009,
                    trim=.011, rise=.003, sides="B", bevel=.002, back=False, smooth=45, inlay=False)
        # back of the hand with a central ridge, knuckle guard across all fingers
        P = net([[(.072, -.088, -.062), (.094, 0, -.056), (.072, .088, -.062)], [(.070, -.100, -.105), (.094, 0, -.105), (.070, .100, -.105)],
                 [(.064, -.098, -.148), (.086, 0, -.158), (.064, .098, -.148)]])
        b.plate(P, us=[0, .5, 1], vs=[0, .5, 1], t=.014, trim=.012, rise=.004, bevel=.0025, back=False, sides="LRB", inlay=False)
        P = net([[(.072, -.106, -.146), (.090, 0, -.154), (.072, .106, -.146)], [(.084, -.110, -.172), (.103, 0, -.180), (.084, .110, -.172)],
                 [(.078, -.102, -.200), (.094, 0, -.210), (.078, .102, -.200)]])
        b.plate(P, us=[0, .5, 1], vs=[0, .5, 1], t=.014, trim=.010, rise=.004, bevel=.0025, back=True, inlay=False, smooth=20)
        # cheeks of the palm
        b.plate(net([[(.012, -.100, -.058), (.064, -.094, -.058)], [(.022, -.107, -.140), (.062, -.107, -.142)]]), us=2, vs=2, t=.012, trim=.008, rise=.003,
                bevel=.002, back=False, inlay=False)
        b.plate(net([[(-.030, .092, -.060), (.064, .096, -.058)], [(-.024, .098, -.142), (.062, .107, -.142)]]), us=2, vs=2, t=.012, trim=.008, rise=.003,
                bevel=.002, back=False, inlay=False, flip=True)

        # heel of the palm: a fist on a shaft turns this side to the front
        b.plate(net([[(-.044, .076, -.058), (-.050, 0, -.054), (-.044, -.072, -.058)], [(-.042, .080, -.112), (-.052, 0, -.122), (-.042, -.076, -.112)]]),
                us=[0, .5, 1], vs=2, t=.012, trim=.010, rise=.003, bevel=.002, back=False, inlay=False)

        def finger(pts, w, t, scales, side=-1):
            for i, (a, c) in enumerate(zip(pts, pts[1:])):
                a, c = V(a), V(c)
                L, q = (c - a).length, 1 - .07 * i
                with b.at(aim(a, c, up=(0, 1, 0))):
                    with b.at(T(0, 0, L * .5)):
                        b.box((t * q, w * q * .86, L * .9), mat=DK, bevel=0, taper=(.9, .94))
                    if i:
                        b.cyl((0, -w * q * .50, 0), (0, w * q * .50, 0), t * .54 * q, segs=6, mat=GUN, bevel=0)
                    if i in scales:
                        with b.at(T(side * t * .50 * q, 0, L * .50)):   # outer side of the curl
                            b.box((t * .44, w * q, L * .82), mat=IV, bevel=w * .08, taper=(.80, .88))
        rr = g + .020
        for i in range(4):
            y = -.072 + i * .048
            a = [95, 30, -42, -118] if i else [95, 35, -35, -108]
            if open_:
                a = [lerp(x, z, open_) for x, z in zip(a, (95, 52, 18, -14))]
            q = rr * (1 + .55 * open_)
            pts = [(.044, y, -.150)] + [(q * math.cos(math.radians(c)) * 1.05, y, cz + q * math.sin(math.radians(c))) for c in a[1:]]
            pts[1] = (max(pts[1][0], .052), y, min(pts[1][2], -.186))
            finger(pts, .044, .036, (1, 2))
        pts = [(.008, -.098, -.080), (-.040, -.112, -.130), (-(rr + .010), -.096, -.176), (-(rr + .004), -.070, -.214)]
        if open_:
            pts = [(.008, -.098, -.080), (-.036, -.128, -.128), (-.052, -.134, -.180), (-.050, -.120, -.226)]
        finger(pts, .044, .040, (0, 1, 2), side=1)


def elbow(b, F, x, y):
    ez, wz = SP.elbow_z, SP.wrist_z
    for s in (-1, 1):
        joint(b, T(x + s * .060, y, ez) @ R("Y", 90 * s), .082, .118, bolts=0, segs=14)
    b.cyl((x, y, ez), (x, y, wz + .03), .070, .054, segs=14, mat=DK)
    # elbow cop: a leaf that points up behind the joint, the outer side stays free for the trophies
    plate(b, wrap(F, (124, 254), [(0, 4.60), (.25, 4.70), (.5, 4.90), (.75, 4.70), (1, 4.60)], [(0, 4.49), (.5, 4.40), (1, 4.49)],
                 lambda u, v: .034 + .046 * (1 - v) * math.sin(math.pi * u) + .018 * tent(u, .5, .25)),
            us=[0, .25, .38, .5, .62, .75, 1], vs=[0, .33, .66, 1], t=.024, trim=.020, bevel=.004, smooth=24,
            rivets=[(.14, .70), (.86, .70)], rivet_r=.011)


def arm(b):
    """Right arm (authored left): slim gauntlet of three overlapping leaves, closed fist."""
    x, y, _ = SP.shoulder
    near_seat(b)
    upper_arm(b)
    F = forearm_surf(x, y)
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, F, x, y)
            plate(b, wrap(F, (2, 186), [(0, 4.47), (.5, 4.42), (1, 4.47)], [(0, 4.06), (.25, 4.02), (.5, 3.90), (.75, 4.02), (1, 4.06)], ridge(.018, .5, .25, .012)),
                    us=[0, .13, .25, .38, .5, .62, .75, .87, 1], vs=[0, .33, .66, 1], t=.026, trim=.020, bevel=.004, smooth=28,
                    rivets=[(.07, .16), (.07, .84), (.93, .16), (.93, .84)], rivet_r=.011, back=False)
            # inner hull of the gauntlet
            hit(b, F, 14, 4.24, .150, .075, 80, 0, dep=.09)
            hit(b, F, 166, 4.18, .140, .080, 70, 2, dep=.09)
            liner(b, F, (-2, 358), 4.43, 4.00, -.040, us=13, vs=3)
            for z_ in (4.34, 4.21, 4.08):
                HL.rib(b, F, z_, 4, 184, -.040, w=.044, h=.015, n=5, mat="steel")
            HL.pipe(b, F, [(34, 4.42), (40, 4.22), (34, 4.02)], .011, -.030, mat=BR)
            HL.cable(b, F, [(140, 4.42), (150, 4.22), (138, 4.02)], .011, -.030, n=2, mat="leather")
            plate(b, wrap(F, (192, 356), [(0, 4.44), (.5, 4.38), (1, 4.44)], [(0, 4.05), (.5, 4.00), (1, 4.05)], -.006), us=[0, .25, .5, .75, 1], vs=[0, .5, 1],
                    t=.022, trim=.018, bevel=.004)
            FS = wrap(F, (176, 366), 4.34, 4.10, .014)
            for v in (0, 1):
                strap(b, FS, [(0, v), (.2, v), (.4, v), (.6, v), (.8, v), (1, v)], .034, buckle=2)
            # broad outer leaf, free field for a trophy
            seat(b, seat_forearm(), pl([(-.24, .086), (-.10, .172), (.10, .176), (.19, .128)]), (.205, .165), (-.250, -.165),
                 dep=.060, tree=host(F, (-20, 200), (3.84, 4.46), .034), sag=.006)
            # wrist cuff, pointed on the back of the hand
            plate(b, wrap(F, (-86, 266), 3.985, [(0, 3.86), (.25, 3.87), (.5, 3.775), (.75, 3.87), (1, 3.86)], lambda u, v: .010 + .040 * v), us=linspace(0, 1, 11), vs=2,
                    t=.022, trim=.018, sides="TB", bevel=.004, rivets=[(.12, .5), (.38, .5), (.62, .5), (.88, .5)], rivet_r=.010)
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.058)


def arm_l(b):
    """Left arm: bracers above and below the saddle of the winch, relaxed open hand."""
    x, y, _ = SP.shoulder
    upper_arm(b, left=True)
    F = forearm_surf(x, y)
    mid = (SP.elbow_z + SP.wrist_z) / 2 + .04
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, F, x, y)
            # dark carrier sleeve, the clamps of the winch close around it
            with b.at(T(x, y, 0)):
                b.lathe([(.082, mid - .30), (.100, mid - .28), (.104, mid - .10), (.096, mid - .08), (.096, mid + .08), (.104, mid + .10), (.108, mid + .26), (.092, mid + .28)],
                        segs=18, mat=GUN, bevel=.004)
            sl = body_surf([(mid - .2, mid - .2, .118, .118, .118, x, y), (mid + .2, mid + .2, .118, .118, .118, x, y)], n=2.0)
            plate(b, wrap(sl, (76, 284), [(0, mid + .13), (.5, mid + .165), (1, mid + .13)], [(0, mid - .11), (.5, mid - .155), (1, mid - .11)], ridge(.016, .5, .25, .004)),
                    us=[0, .2, .38, .5, .62, .8, 1], vs=3, t=.020, trim=.018, bevel=.004)
            # bridge over the winch: broad guard below the elbow
            plate(b, wrap(F, (-62, 150), [(0, 4.545), (.4, 4.560), (1, 4.530)], [(0, 4.415), (.4, 4.400), (1, 4.400)],
                         lambda u, v: .030 + .075 * v * math.sin(math.pi * min(1, u * 1.1)) ** .5),
                    us=[0, .15, .3, .45, .6, .8, 1], vs=[0, .5, 1], t=.026, trim=.020, bevel=.004, rivets=[(.10, .5), (.45, .5), (.88, .5)], rivet_r=.012)
            # inner hull at elbow and wrist
            hit(b, F, 52, 3.93, .130, .070, 20, 0, dep=.09)
            hit(b, F, 20, 4.48, .130, .060, 5, 2, off=.05, dep=.09)
            liner(b, F, (-4, 190), 4.05, 3.80, -.036, us=7)
            HL.rib(b, F, 3.92, 2, 186, -.036, w=.044, h=.014, n=5, mat="steel")
            HL.rib(b, F, 4.50, -46, 100, -.020, w=.036, h=.020, n=5, mat="steel")
            HL.pipe(b, F, [(60, 4.06), (64, 3.94), (60, 3.80)], .011, -.026, mat=BR)
            HL.cable(b, F, [(128, 4.06), (136, 3.94), (126, 3.80)], .011, -.026, n=2, mat="leather")
            # long wrist leaf
            plate(b, wrap(F, (4, 184), [(0, 3.98), (.25, 4.02), (.5, 4.085), (.75, 4.02), (1, 3.98)], [(0, 3.80), (.25, 3.79), (.5, 3.70), (.75, 3.79), (1, 3.80)],
                         lambda u, v: .012 + .030 * v + .016 * tent(u, .5, .25)),
                    us=[0, .17, .33, .5, .67, .83, 1], vs=[0, .33, .66, 1], t=.024, trim=.020, bevel=.004, rivets=[(.09, .5), (.91, .5)], rivet_r=.011, back=False)
            plate(b, wrap(F, (190, 358), 3.97, [(0, 3.83), (.5, 3.80), (1, 3.83)], .004), us=[0, .33, .66, 1], vs=3, t=.022, trim=.016, bevel=.004)
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.045, open_=1.0)


# ------------------------------------------------------------------ leg (left)
def foot_surf():
    """Arch over the steep foot: f(angle -90..90, t 0 ankle .. 1 toe, offset)."""
    g = smooth_fn([(0, .050, .470, -.150, .760, .118), (.30, -.035, .315, -.232, .560, .142), (.55, -.140, .150, -.335, .365, .162),
                   (.78, -.330, .050, -.465, .205, .154), (1, -.690, .034, -.700, .052, .010)])

    def f(a, t, off=0.0):
        yb, zb, yt, zt, w = g(t)
        r = math.radians(a)
        s, c = math.sin(r), math.cos(r)
        q = (abs(s) ** 2.1 + abs(c) ** 2.1) ** (-1 / 2.1)
        U = V((0, yt - yb, zt - zb))
        return V((0, yb, zb)) + V((1, 0, 0)) * (w + off) * s * q + U * (1 + off / U.length) * c * q
    return f


def sabaton_heeled(b):
    """Foot with a high heel; origin under the ankle on the ground, toes towards -Y."""
    A = foot_surf()
    az = SP.ankle_z
    with b.bone("foot.L"):
        # arched sole from the heel to the ball
        rows = [(.215, .300, .078), (.120, .292, .100), (-.010, .225, .112), (-.140, .120, .132), (-.262, .052, .146)]
        b.loft([[V((-w, y, z)), V((w, y, z)), V((w, y - .010, z - .042)), V((-w, y - .010, z - .042))] for y, z, w in rows], mat="rubber", bevel=.004)
        # heel: tapered column with a gold collar
        b.loft([[V((sx * w, y + sy * d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, y, w, d in
                ((.0, .172, .040, .042), (.030, .172, .040, .042))], mat="rubber", bevel=.004)
        b.loft([[V((sx * w, y + sy * d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, y, w, d in
                ((.030, .172, .036, .038), (.150, .160, .044, .050), (.285, .135, .082, .090))], mat=DK, bevel=.005)
        b.loft([[V((sx * w, y + sy * d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, y, w, d in
                ((.030, .172, .046, .048), (.070, .170, .046, .050))], mat=G, bevel=.005)
        # ankle
        b.cyl((-.118, 0, az), (.118, 0, az), .080, segs=18, mat=GUN, bevel=0)
        b.cyl((-.130, 0, az), (.130, 0, az), .044, segs=14, mat=G, bevel=.004)
        with b.at(T(0, .045, .42)):
            b.box((.190, .190, .28), mat=DK, bevel=.005, taper=(.85, .75))
        for s in (-1, 1):
            b.piston((s * .062, .185, .350), (s * .050, .120, .700), r=.018, segs=8)
        # instep: pointed scales, each lower one lies on the upper one
        for i, (t0, t1, o) in enumerate(((.02, .40, .004), (.24, .56, .016), (.42, .70, .028))):
            plate(b, wrap(A, (-96, 96), [(0, t0 + .20), (.25, t0 + .12), (.5, t0), (.75, t0 + .12), (1, t0 + .20)],
                         [(0, t1 + .02), (.5, t1 + .01), (1, t1 + .02)], ridge(.020, .5, .25, o)),
                    us=[0, .12, .25, .5, .75, .88, 1], vs=[0, .5, 1], t=.020, trim=.018, sides="TLR", bevel=.0035, rise=.007, smooth=24,
                    rivets=[(.10, .55), (.90, .55)], rivet_r=.010, back=i == 0)
        strap(b, wrap(A, (-98, 98), [(0, .30), (.5, .14), (1, .30)], 1.0, lambda u, v: .009 + .020 * tent(u, .5, .25)), [(x, 0) for x in (0, .13, .25, .38, .5, .62, .75, .87, 1)], .040, buckle=6)
        # heel cup
        hs = body_surf([(0, .290, .108, .1, .150, 0, .085), (1, .440, .118, .1, .142, 0, .085), (2, .680, .104, .1, .110, 0, .070)], n=2.3)
        plate(b, wrap(hs, (84, 276), [(0, .95), (.25, 1.25), (.5, 1.95), (.75, 1.25), (1, .95)], 0, ridge(.014, .5, .2)), us=[0, .13, .25, .38, .5, .62, .75, .87, 1],
                vs=[0, .5, 1], t=.018, trim=.018, sides="TLR", bevel=.0035, rise=.006)
    with b.bone("toe.L"):
        o = [(.150, -.285), (.160, -.380), (.124, -.520), (.016, -.705), (-.016, -.705), (-.124, -.520), (-.160, -.380), (-.150, -.285)]
        b.prism(o, .050, mat="rubber", bevel=.007)
        b.cyl((-.130, SP.toe_y, .110), (.130, SP.toe_y, .110), .030, segs=10, mat=GUN)
        plate(b, wrap(A, (-96, 96), [(0, .76), (.25, .70), (.5, .58), (.75, .70), (1, .76)], 1.0, lambda u, v: .040 - .030 * v + .020 * tent(u, .5, .2) * (1 - v)),
                us=[0, .13, .25, .38, .5, .62, .75, .87, 1], vs=[0, .25, .5, .75, 1], t=.020, trim=.020, sides="TLR", bevel=.0035, rise=.007, smooth=24,
                rivets=[(.10, .22), (.90, .22)], rivet_r=.010)
        plate(b, wrap(A, (-92, 92), [(0, .935), (.5, .890), (1, .935)], 1.0, lambda u, v: .034 - .016 * v), us=[0, .25, .5, .75, 1], vs=3, t=.012, mat=GUN, bevel=.003, smooth=30, rivets=[(.16, .22), (.36, .22), (.64, .22), (.84, .22)], rivet_mat=BR)


def shin_surf():
    """Greave: round at the knee and the ankle, with a flat outer flank between 1.5 and 2.1 m."""
    hx, hy, _ = SP.hip
    sec = [(2.46, .196, .196, .190), (2.24, .204, .200, .228), (1.96, .186, .186, .236), (1.60, .150, .158, .194), (1.25, .120, .132, .146),
           (1.00, .114, .128, .130), (.84, .136, .154, .142), (.66, .166, .188, .164)]
    base = body_surf([(z, z, rx, rf, rb, hx, hy) for z, rx, rf, rb in sec], n=2.35)
    box = body_surf([(z, z, rx + .010, rf + .012, rb + .010, hx, hy) for z, rx, rf, rb in sec], n=4.0)
    wz, wa = pl([(1.12, 0), (1.45, 1), (2.10, 1), (2.38, 0)]), pl([(15, 0), (52, 1), (128, 1), (160, 0)])

    def f(a, z, off=0.0):
        w = wz(z) * wa((a + 180) % 360 - 180)
        q = base(a, z, off)
        if w > 0:
            q = q.lerp(box(a, z, off), w)
            q.x = lerp(q.x, min(q.x, hx + .166 + .10 * (z - 1.84) + off), w)
        return q
    return f


def leg(b):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    L_ = SP.leg_matrix()
    right = b.matrix.determinant() < 0
    near_seat(b)
    keep(b, L_ @ V((hx, hy, kz)), (1, 0, 0), .15, .5)
    keep(b, (SP.stance, hy, az), (1, 0, 0), .14, .5)
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .10), (hx, hy, kz + .06), .115, .088, segs=16, mat=DK)
            Q = body_surf([(3.98, 3.98, .190, .205, .195, hx, hy), (3.72, 3.72, .222, .235, .215, hx, hy), (3.40, 3.40, .206, .218, .202, hx, hy),
                           (3.08, 3.08, .168, .180, .168, hx, hy), (2.88, 2.88, .168, .182, .165, hx, hy)], n=2.35)
            cui = wrap(Q, (-100, 104), [(0, 3.72), (.22, 3.82), (.5, 3.99), (.78, 3.82), (1, 3.72)],
                       [(0, 3.02), (.24, 2.94), (.38, 2.98), (.5, 3.08), (.62, 2.98), (.76, 2.94), (1, 3.02)], ridge(.030, .5, .24, .006))
            plate(b, cui, row="LR", pitch=.17, us=[0, .11, .24, .38, .5, .62, .76, .89, 1], vs=[0, .2, .45, .72, .9, 1], t=.030, trim=.024, bevel=.005, smooth=26, back=False)
            # inner hull of the thigh: sheet, frames, lines
            hit(b, Q, *((-34, 3.36, .200, .110, 65, 2) if right else (34, 3.50, .220, .120, 70, 0)))
            liner(b, Q, (-106, 254), 3.84, 2.98, -.040, us=13, vs=3)
            for z_ in (3.70, 3.44, 3.16):
                HL.rib(b, Q, z_, -92, 98, -.040, w=.054, h=.016, n=7, mat="steel")
            for z_ in (3.56, 3.18):
                HL.rib(b, Q, z_, 114, 250, -.050, w=.050, h=.014, n=4, mat="steel")
            for a, mat, r in ((-38, BR, .013), (40, GUN, .016)):
                HL.pipe(b, Q, [(a, 3.84), (a * 1.15, 3.42), (a, 2.98)], r, -.026, mat=mat)
            HL.cable(b, Q, [(70, 3.84), (80, 3.42), (68, 3.00)], .014, -.028, n=2, mat="leather")
            for u0, u1 in ((.055, .5), (.5, .945)):
                seam(b, cui, [(x, .72) for x in sorted({u0, u1, .11 if u0 < .5 else .89, .24 if u0 < .5 else .76, .38 if u0 < .5 else .62})])
            cover(b, cui, .815, .55, .085, .150)
            relief(b, cui, .5, .34, WINGS, .27, .009)
            p = cui(.5, .945)
            with b.at(aim(p + V((0, .010, 0)), p + V((0, -1, 0)), up=(0, 0, 1))):
                b.prism([(0, .070), (-.034, .010), (-.022, -.030), (.022, -.030), (.034, .010)], .034, mat=G, bevel=.004, taper=.7)
            plate(b, wrap(Q, (110, 254), [(0, 3.66), (.5, 3.78), (1, 3.66)], [(0, 3.06), (.5, 2.96), (1, 3.06)], ridge(.012, .5, .3, -.008)),
                    us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1], t=.026, trim=.020, bevel=.0045, back=False)
            # straps that close the cuisse over the rear shell
            QS = wrap(Q, (92, 272), 3.55, 3.20, .020)
            for v in (0, 1):
                strap(b, QS, [(x, v) for x in (0, .12, .24, .38, .5, .62, .76, .88, 1)], .046, buckle=1)
            for s in (-1, 1):
                b.piston((hx + s * .070, hy - .118, 3.10), (hx + s * .070, hy - .108, kz + .06), r=.028, segs=8)
                with b.at(T(hx + s * .100, hy, kz + .10)):
                    b.box((.032, .140, .32), mat=GUN, bevel=.005, taper=(1, .8))
            b.hose([(hx, hy + .115, 3.06), (hx + .01, hy + .175, 2.84), (hx, hy + .140, 2.56)], .023, segs=6, ribs=.14, n=3)
            # ---- skirt: long leaves that fall outwards, the front one lies on top
            K = body_surf([(4.46, 4.46, .205, .215, .205, .13, hy), (4.32, 4.32, .275, .262, .252, .13, hy), (4.14, 4.14, .385, .325, .320, .13, hy), (3.88, 3.88, .495, .385, .392, .13, hy),
                           (3.50, 3.50, .595, .430, .450, .13, hy), (3.00, 3.00, .680, .465, .495, .13, hy)], n=2.3)
            skirt = [  # angles top/bottom, top edge, bottom edge, ridge position, offset
                (((106, 112), (164, 160)), 4.16, [(0, 3.46), (.45, 3.12), (1, 3.58)], .45, -.014),
                (((36, 46), (92, 110)), 4.12, [(0, 3.56), (.30, 3.34), (.68, 2.99), (1, 3.44)], .68, -.002),
                (((78, 92), (142, 146)), 4.39, [(0, 3.80), (.45, 3.50), (1, 3.92)], .45, .014),
                (((17, 30), (80, 98)), 4.37, [(0, 3.98), (.30, 3.80), (.70, 3.52), (1, 3.86)], .70, .030)]
            for (a0, a1), top, bot, c, o in skirt:
                P = wrap(K, (a0, a1), top, bot, lambda u, v, c=c, o=o: o + .030 * tent(u, c, .34) * min(1, v * 2 + .2))
                us = sorted({0, c * .5, c, (1 + c) / 2, 1} | {.30 if c > .5 else .2})
                plate(b, P, us=us, vs=[0, .33, .70, 1], t=.028, trim=.024, bevel=.005, smooth=22,
                        row="R" if c < .5 else "L", pitch=.24, back=o != .014)
                stringer(b, P, [(c, .10), (c, .45), (c, .80)], off=.034)
                stringer(b, P, [(.16, .42), (c, .46), (.84, .42)], off=.032, h=.014)
                if top > 4.3:       # the top leaves hang on buckled straps from the belt
                    for u in (.26, .76):
                        strap(b, P, [(u, -.13), (u, .0), (u, .10), (u, .20)], .046, buckle=1)
                seam(b, P, [(x, .70) for x in [.055] + us[1:-1] + [.945]])
            for a in (45, 80, 120):
                p = K(a, 4.20, -.012)
                strut(b, V((hx + (.06 if a < 100 else .04), hy + (-.05 if a < 60 else .05 if a > 100 else 0), 4.10)), p, .050, .030, mat=GUN, bevel=0)
            LM = body_surf([(3.06, 3.06, .150, .166, .150, hx, hy), (2.66, 2.66, .158, .190, .150, hx, hy)], n=2.3)
            plate(b, wrap(LM, (-88, 88), [(0, 3.02), (.5, 3.10), (1, 3.02)], [(0, 2.84), (.5, 2.90), (1, 2.84)]), us=[0, .25, .5, .75, 1], vs=2, t=.018, mat=GUN, bevel=.003,
                  rivets=[(.10, .5), (.90, .5)], rivet_mat=BR)
        with b.bone("shin.L"):
            for s in (-1, 1):
                joint(b, T(hx + s * .076, hy, kz) @ R("Y", 90 * s), .112, .150, bolts=0, segs=14)
            b.cyl((hx, hy, kz), (hx, hy, az + .04), .090, .062, segs=14, mat=DK)
            # lame under the knee plate, articulated on the joint
            LM = body_surf([(2.52, 2.52, .150, .176, .150, hx, hy), (2.10, 2.10, .156, .190, .150, hx, hy)], n=2.3)
            plate(b, wrap(LM, (-84, 84), [(0, 2.50), (.5, 2.44), (1, 2.50)], [(0, 2.34), (.5, 2.20), (1, 2.34)]), us=[0, .25, .5, .75, 1], vs=2, t=.018, mat=GUN, bevel=.003,
                  rivets=[(.12, .5), (.88, .5)], rivet_mat=BR)
            # diamond knee
            wk = pl([(0, .010), (.46, .176), (1, .010)])
            fy = smooth_fn([(0, -.205), (.25, -.268), (.46, -.296), (.75, -.262), (1, -.222)])

            def knee(u, v):
                q = 2 * u - 1
                return V((hx + q * wk(v), hy + fy(v) + .115 * abs(q) * wk(v) / .176, lerp(3.045, 2.155, v)))
            plate(b, knee, us=[0, .25, .5, .75, 1], vs=[0, .23, .46, .73, 1], t=.030, trim=.022, bevel=.005, smooth=18)
            relief(b, knee, .5, .46, mirrored_outlines([stroke([(.012, .30), (.030, .10), (.075, .0)], .020), stroke([(.012, -.34), (.030, -.12), (.075, -.02)], .020)]), 1.0, .008)
            for s in (-1, 1):
                # bracket of the knee plate and side guard
                strut(b, (hx + s * .070, hy - .08, kz + .01), (hx + s * .080, hy - .205, kz + .09), .034, .07, mat=GUN)
                strut(b, (hx + s * .060, hy - .06, kz - .10), (hx + s * .055, hy - .200, kz - .12), .034, .06, mat=GUN)
                kg = net([[(hx + s * .168, hy - .050, 2.80), (hx + s * .176, hy + .020, 2.80)], [(hx + s * .186, hy - .100, 2.58), (hx + s * .200, hy + .070, 2.58)],
                          [(hx + s * .172, hy - .030, 2.33), (hx + s * .174, hy - .010, 2.33)]])
                plate(b, kg, us=[0, .5, 1], vs=[0, .5, 1], t=.024, trim=.018, bevel=.004, flip=s < 0)
            # greave: one long shell with a deep V under the knee; it wraps the outer flank, which is flat and carries
            # the seat of a trophy. Angles from the inner edge (-98) to the joint with the calf shell (140).
            N_ = shin_surf()

            def ua(a):
                return (a + 98) / 238
            gre = wrap(N_, (-98, 140), [(0, 2.30), (ua(-67), 2.41), (ua(0), 1.98), (ua(67), 2.41), (ua(108), 2.37), (1, 2.22)],
                       [(0, 1.02), (ua(-49), .99), (ua(0), 1.07), (ua(49), .99), (ua(104), 1.00), (1, 1.08)], ridge(.022, ua(0), .206, .008))
            plate(b, gre, us=[ua(a) for a in (-98, -67, -33, 0, 33, 67, 104, 140)], vs=[0, .19, .38, .6, 1], t=.028, trim=.022, bevel=.0045, smooth=24, row="LR", pitch=.24)
            seat(b, seat_leg(), pl([(-.24, .100), (-.13, .158), (.13, .166), (.24, .108)]), (.235, .175), (-.265, -.180),
                 fl=.024, dep=.070, tree=host(N_, (10, 170), (1.40, 2.24), .010), sag=.002, back=False, t=.012)
            for v in (.38, .60):
                seam(b, gre, [(ua(a), v) for a in (-90, -67, -33, 0, 33, 46 if v < .5 else 62)])
            # inner hull of the shin: sheet, frames, lines
            hit(b, N_, *((16, 1.50, .250, .115, 78, 0) if right else (-36, 1.52, .230, .105, 82, 1)))
            hit(b, N_, *((205, 1.72, .200, .100, 75, 1) if right else (190, 1.45, .210, .100, 70, 3)))
            liner(b, N_, (-106, 254), [(0, 2.18), (.108, 2.33), (.294, 1.93), (.48, 2.33), (.60, 2.28), (.78, 2.24), (1, 2.18)], 1.06, -.040,
                  us=[0, .108, .20, .294, .39, .48, .60, .70, .78, .89, 1], vs=3)
            for z_ in (1.93, 1.62, 1.30):
                HL.rib(b, N_, z_, -92, 132, -.040, w=.052, h=.015, n=7, mat="steel")
            for z_ in (1.86, 1.44):
                HL.rib(b, N_, z_, 152, 250, -.044, w=.050, h=.014, n=4, mat="steel")
            for a, mat, r in ((-44, BR, .012), (34, GUN, .015)):
                HL.pipe(b, N_, [(a, 2.03), (a * 1.1, 1.60), (a, 1.08)], r, -.026, mat=mat)
            HL.cable(b, N_, [(200, 2.03), (212, 1.66), (198, 1.14)], .013, -.030, n=2, mat="leather")
            # toggle latches over the joint of the two shells
            GL = wrap(N_, (0, 360), 2.3, 1.1, .030)
            for a, v in ((143, .22), (143, .74), (260, .22)):
                latch(b, GL, a / 360, v)
            relief(b, gre, ua(0), .13, [[(x * .8, y) for x, y in o] for o in WINGS], .22, .009)
            plate(b, wrap(N_, (146, 256), [(0, 2.20), (.31, 2.34), (1, 2.20)], [(0, 1.10), (.31, 1.00), (1, 1.10)], ridge(.014, .31, .2, .002)),
                    us=[0, .15, .31, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, bevel=.0045)
            # ankle skirt: open in front, pointed at the sides
            for z0, lo, o in ((1.060, 0, .014),):
                plate(b, wrap(N_, (-136, 136), [(0, z0), (.5, z0 + .05), (1, z0)], [(0, .80 + lo), (.14, .78 + lo), (.27, .665 + lo * 1.5), (.40, .79 + lo), (.5, .875 + lo), (.60, .79 + lo), (.73, .665 + lo * 1.5), (.86, .78 + lo), (1, .80 + lo)],
                             lambda u, v, o=o: o + .026 * v + .014 * tent(u, .5, .12)),
                        us=[0, .14, .27, .34, .40, .5, .60, .66, .73, .86, 1], vs=[0, .5, 1], t=.022, trim=.018, sides="B", bevel=.004, smooth=26,
                        row="B", pitch=.13)
            # leaf over the tendon
            plate(b, wrap(N_, (142, 218), [(0, 1.06), (.5, 1.10), (1, 1.06)], [(0, .88), (.5, .735), (1, .88)], ridge(.014, .5, .4, -.012, .030)),
                    us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, trim=.018, sides="BLR", bevel=.004, smooth=24)
    with b.at(SP.foot_matrix()):
        sabaton_heeled(b)


# ------------------------------------------------------------------ cloth
def cloth_panel(b, P, us, vs, t=.012, hem=.034, line=(.062, .076)):
    """Double sheet with a gold hem and a fine gold line beside it, both visible from both sides."""
    def length(f):
        q = [f(x) for x in linspace(0, 1, 25)]
        return sum((a - c).length for a, c in zip(q, q[1:]))
    marks = (0, hem) + line
    nu, nv = len(us), len(vs)
    vl = {}

    def uv(i, j):
        """grid index -> (u, v); the marks stay at constant distances from the border."""
        def at(k, n, L, lo):
            m = [x / L for x in marks]
            if lo and k < 4:
                return m[k]
            if k >= n + 4 * lo:
                return 1 - m[3 - (k - n - 4 * lo)]
            a = m[3] if lo else 0
            return lerp(a, 1 - m[3], (us if lo else vs)[k - 4 * lo])
        u0 = i / (nu + 7)
        v = at(j, nv, vl.setdefault(i, length(lambda x: P(u0, x))), 0)
        return at(i, nu, length(lambda x: P(x, v)), 1), v
    NU, NV = nu + 8, nv + 4
    grid = [[uv(i, j) for j in range(NV)] for i in range(NU)]
    verts, puv = [], []
    e = 2e-3
    for side in (-1, 1):
        for i in range(NU):
            for j in range(NV):
                u, v = grid[i][j]
                du = P(min(u + e, 1), v) - P(max(u - e, 0), v)
                dv = P(u, min(v + e, 1)) - P(u, max(v - e, 0))
                verts.append(P(u, v) + dv.cross(du).normalized() * side * t / 2)
                puv.append((u * 1.2, v * 3.0))
    faces, mats, flat = [], [], []
    N = NU * NV
    vid = lambda k, i, j: k * N + i * NV + j

    def add(f, m, fl=True):
        faces.append(f)
        mats.append(m)
        flat.append(fl)
    for i in range(NU - 1):
        for j in range(NV - 1):
            r = min(i, NU - 2 - i, NV - 2 - j)
            m = {0: G, 2: FIL}.get(r, "cloth_red")
            add([vid(1, i, j), vid(1, i, j + 1), vid(1, i + 1, j + 1), vid(1, i + 1, j)], m)
            add([vid(0, i, j), vid(0, i + 1, j), vid(0, i + 1, j + 1), vid(0, i, j + 1)], m)
    for j in range(NV - 1):
        add([vid(1, 0, j), vid(0, 0, j), vid(0, 0, j + 1), vid(1, 0, j + 1)], G, False)
        add([vid(1, NU - 1, j + 1), vid(0, NU - 1, j + 1), vid(0, NU - 1, j), vid(1, NU - 1, j)], G, False)
    for i in range(NU - 1):
        add([vid(1, i, NV - 1), vid(0, i, NV - 1), vid(0, i + 1, NV - 1), vid(1, i + 1, NV - 1)], G, False)
    b.add(verts, faces, mats, bevel=0, smooth=75, puv=puv, psize=[None] * len(faces), flat=flat)


def cape(b):
    """Two cloth panels that hang from the back of the belt and swing out behind the legs."""
    top = smooth_fn([(0, .030, .285, 4.10), (.35, .150, .285, 4.10), (.70, .300, .235, 4.10), (1, .400, .130, 4.10)])
    mid = smooth_fn([(0, .035, .400, 3.20), (.35, .250, .440, 3.20), (.70, .520, .400, 3.20), (1, .740, .230, 3.20)])
    low = smooth_fn([(0, .035, .500, 2.10), (.35, .370, .540, 2.10), (.70, .765, .520, 2.10), (1, 1.050, .390, 2.10)])
    end = smooth_fn([(0, .035, .540, 1.00), (.35, .395, .580, 1.00), (.70, .790, .560, 1.00), (1, 1.030, .450, 1.00)])
    hem = pl([(0, 1.98), (.18, 1.72), (.44, 1.46), (.56, 1.28), (.80, .66), (.92, 1.18), (1, 1.62)])
    chain = lambda u: smooth_fn([(-4.10, *top(u)), (-3.20, *mid(u)), (-2.10, *low(u)), (-1.00, *end(u))])

    # folds of a heavy cloth that is gathered under the belt: each one starts at its own height, grows
    # towards the hem, drifts a little sideways and is rounder on the ridge than in the valley
    folds = [  # u at the belt, u at the hem, half width, start (0 belt .. 1 lowest point), depth
        (.10, .07, .075, .12, .085), (.27, .25, .100, .02, .185), (.44, .47, .080, .22, .125),
        (.60, .645, .105, .00, .215), (.78, .83, .085, .14, .160), (.93, .97, .060, .30, .085)]

    def P(u, v):
        u, v = min(max(u, 0), 1), min(max(v, 0), 1)
        z = lerp(4.10, hem(u), v)
        h = (4.10 - z) / 3.44
        p = V(chain(u)(-max(z, 1.0)))
        p.z = z
        a = V(low(min(u + .02, 1))) - V(low(max(u - .02, 0)))
        a.z = 0
        a.normalize()
        out = V((-a.y, a.x, 0))
        d = side = 0.0
        for u0, u1, w, h0, amp in folds:
            x = (u - lerp(u0, u1, h)) / (w * (1 + .35 * h))
            g = amp * max(0.0, h - h0 * .8) ** .75 * 1.25
            if abs(x) < 1.6:
                c = math.cos(x * math.pi / 1.6)
                d += g * (.5 + .5 * c) ** 1.25
                side -= g * .34 * math.sin(x * math.pi / .8) * (.5 + .5 * c)
        # shallow drag lines from the outer hip, slight sag of the lower third
        d += .010 * math.sin(9 * h + 7 * u) * h * (1 - u * .4)
        p += out * (d - .055 * h) + a * side
        p.z += .020 * math.sin(u * 19 + 1) * h ** 3 - .045 * d * h
        return p
    for m in (False, True):
        with b.at(S(-1, 1, 1) if m else T()):
            cloth_panel(b, P, linspace(0, 1, 23), [0, .14, .28, .42, .55, .67, .78, .88, 1])
            for fl in (False, True):
                embroider(b, P, .735, .815, LAUREL, .52, .0105, flip=fl)
                embroider(b, P, .355, .875, LAUREL, .36, .0105, flip=fl, turn=-20 if fl else 20)


# ------------------------------------------------------------------ spear
def spear(b):
    """Grip centre at the origin, tip along +Z, flats face +-X, edges +-Y. 8.05 m over all.

    The socket points forwards when the arm hangs. Carry pose with the spear upright beside the mech
    (degrees about the model's axes, ModelReview option):
    turns=upper_arm.R:12;0;18,
    forearm.R:-99.0;39.7;-81.1,
    hand.R:-19.5;14.3;-2.5
    """
    with b.bone("root"):
        def ring(z, prof, mat=BR, segs=12, **kw):
            with b.at(T(0, 0, z)):
                b.lathe(prof, segs=segs, mat=mat, caps=(False, False), **kw)
        # shaft
        b.lathe([(.050, -3.30), (.054, -2.0), (.056, 0), (.054, 1.50)], segs=14, mat=DK)
        b.lathe([(.056, -.36), (.064, -.34), (.064, .34), (.056, .36)], segs=14, mat="leather", caps=(False, False))
        for i in range(7):
            ring(-.30 + i * .10, [(.063, -.008), (.071, 0), (.063, .008)], BR if i % 3 == 0 else "leather", 12)
        ferr = [(.050, -.05), (.078, -.04), (.078, -.012), (.066, 0), (.066, .020), (.078, .032), (.078, .060), (.050, .070)]
        for z in (-.50, .50, 1.18):
            ring(z, ferr)
        ring(-1.10, [(.050, -.14), (.082, -.13), (.082, -.095), (.068, -.085), (.068, .085), (.082, .095), (.082, .13), (.050, .14)], mats=[G, G, G, BR, G, G, G])
        ring(-2.20, ferr)
        # socket below the blade
        ring(0, [(.052, 1.38), (.098, 1.40), (.098, 1.44), (.080, 1.46), (.080, 1.52), (.118, 1.55), (.118, 1.60), (.104, 1.615), (.104, 1.79), (.118, 1.805),
                 (.118, 1.86), (.090, 1.90), (.074, 1.97), (.074, 2.05)], mats=[G, G, G, BR, G, G, G, GUN, G, G, G, BR, BR])
        for k in range(4):
            with b.at(R("Z", 90 * k), T(.100, 0, 1.702), R("Y", 90)):
                b.lathe([(.050, 0), (.050, .014), (.034, .018), (.030, .008), (0, .012)], segs=10, mat=G, mats=[G, G, G, "crystal"])
        for s in (-1, 1):
            strut(b, (s * .056, 0, .62), (s * .058, 0, 1.40), .012, .040, mat="steel", up=(0, 1, 0), bevel=.003)
            for z in (.70, .88, 1.06, 1.30):
                stud(b, T(s * .063, 0, z) @ R("Y", 90 * s), .010, BR)
        # blade: steel edge, ivory faces with gold border, centre rib
        wid = smooth_fn([(2.00, .070), (2.28, .150), (2.48, .182), (2.80, .168), (3.20, .118), (3.55, .060), (3.84, .002)])
        thk = pl([(2.00, .040), (2.48, .046), (3.20, .030), (3.84, .001)])
        zs = (2.02, 2.16, 2.30, 2.48, 2.80, 3.20, 3.55, 3.72, 3.84)
        b.loft([[V((0, -wid(z), z)), V((thk(z), 0, z)), V((0, wid(z), z)), V((-thk(z), 0, z))] for z in zs], mat="steel", smooth=12)
        with b.at(aim((-.034, 0, 2.290), (1, 0, 2.290), up=(0, 0, 1))):
            b.prism([(0, .30), (-.066, .186), (-.184, .030), (-.100, -.172), (-.054, -.300), (.054, -.300), (.100, -.172), (.184, .030), (.066, .186)], .068, mat=GUN, bevel=0)
        for s in (-1, 1):
            def face(u, v, s=s):
                z = lerp(2.44, 3.70, v) + .16 * abs(2 * u - 1) * (v - .5) * -1
                w = wid(z) - .016
                q = (2 * u - 1) * s
                return V((s * (thk(z) * (1 - .80 * abs(q)) + .010), q * w, z))
            plate(b, face, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.014, trim=.022, rise=.006, bevel=.003, smooth=14, back=False, flip=True)
            # rib with a slot
            b.loft([[V((s * x_, -w, z)), V((s * (x_ + .014), 0, z)), V((s * x_, w, z)), V((0, 0, z))] for z, w, x_ in
                    ((2.66, .020, .044), (2.95, .016, .042), (3.30, .010, .033), (3.60, .004, .020))], mat=FIL, smooth=14)
            # diamond guard with the crystal
            with b.at(aim((s * .030, 0, 2.290), (s, 0, 2.290), up=(0, 0, 1))):
                b.prism([(0, .385), (-.070, .190), (-.198, .030), (-.110, -.175), (-.058, -.315), (.058, -.315), (.110, -.175), (.198, .030), (.070, .190)], .052, mat=G, bevel=.005, taper=.90)
            diamond_mount(b, (s * .088, 0, 2.325), .125, .275, .045, .026, .022, normal=(s, 0, 0))
        # butt: long ferrule and spike
        ring(0, [(.050, -3.16), (.084, -3.18), (.084, -3.25), (.070, -3.265), (.070, -3.62), (.084, -3.635), (.084, -3.72), (.062, -3.74), (.062, -3.82), (.092, -3.86),
                 (.086, -3.90), (.030, -4.14), (0, -4.21)][::-1], mats=[G, G, G, G, BR, G, G, G, BR, G, G, G])
        for k in range(3):
            with b.at(R("Z", 120 * k), T(.066, 0, -3.44)):
                b.box((.018, .036, .25), mat=GUN, bevel=0)


# ------------------------------------------------------------------ winch, anchor, chain
# attachment axes of socket_winch_L (+Z outwards, -Y up the arm, +X forwards) from arm axes
WINCH_AXES = Matrix(((0, -1, 0, 0), (0, 0, -1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
DRUM = V((.065, -.205, 0))           # drum axle relative to the socket, in arm axes
CHAIN_EYE = V((.475, -.205, -.105))  # where the chain hangs, in arm axes


def gear(r0, r1, n):
    o = []
    for i in range(n):
        for da, r in ((-.27, r0), (-.15, r1), (.15, r1), (.27, r0)):
            a = 2 * math.pi * (i + da) / n
            o.append((r * math.cos(a), r * math.sin(a)))
    return o


def winch(b):
    """Cable winch on the left forearm, origin at socket_winch_L."""
    with b.bone("root"), b.at(WINCH_AXES):
        with b.at(T(*DRUM) @ R("Y", 90)):
            # cable on the drum
            n = 8
            prof = [(.120, -.176)]   # steel cable
            for i in range(n):
                z = -.170 + i * .340 / n
                prof += [(.174, z + .001), (.192, z + .010), (.192, z + .028)]
            b.lathe(prof + [(.120, .176)], segs=14, mat=GUN, smooth=60, caps=(False, False))
            for s in (-1, 1):
                with b.at(R("X", 0 if s > 0 else 180)):
                    b.lathe([(.110, .172), (.236, .174), (.250, .184), (.250, .214), (.236, .224), (.205, .226), (.198, .216), (.120, .216)], segs=18, mats=[BR, G, G, G, G, BR, BR],
                            caps=(False, False))
                    with b.at(T(0, 0, .216)):
                        b.prism(gear(.158, .184, 16), .034, mat=GUN, bevel=0, side_mat=BR, back=False)
                    b.lathe([(.120, .250), (.120, .300), (.108, .312), (.084, .312), (.080, .302), (.052, .302), (.046, .330), (0, .334)], segs=14,
                            mats=[GUN, G, G, G, DK, G, G], caps=(False, False))
                    for k in range(6):
                        a = math.pi / 3 * k
                        b.rivet(T(.221 * math.cos(a), .221 * math.sin(a), .225), .012, BR, segs=5)
        cx, cy = DRUM.x, DRUM.y
        ax, ay = -.05, .13                  # axis of the forearm
        for z in (-.205, .215):             # clamps around the arm
            with b.at(T(ax, ay, z)):
                b.lathe([(.108, -.036), (.140, -.034), (.146, -.020), (.146, .020), (.140, .034), (.108, .036)], segs=20, mats=[G, G, GUN, G, G], caps=(False, False))
        for s in (-1, 1):                   # side frames from the clamps to the axle
            x0 = cx + s * .280
            for z in (-.205, .215):
                strut(b, (ax + s * .125, ay, z), (x0, ay - .06, z), .050, .050, mat=GUN)
                strut(b, (x0, ay - .05, z), (x0, cy + .03, z * .18), .060, .030, mat=GUN, up=(1, 0, 0))
        # cable guide in front of the drum, pawl and brake lever
        for s in (-1, 1):
            strut(b, (cx + s * .262, cy - .02, -.03), (cx + s * .262, cy - .262, -.120), .030, .018, mat=GUN, up=(1, 0, 0))
        for dz in (0, .034):
            b.cyl((cx - .262, cy - .255 - dz * .5, -.135 + dz), (cx + .262, cy - .255 - dz * .5, -.135 + dz), .0095, segs=6, mat="steel", bevel=0)
        with b.at(T(cx + .02, cy - .262, -.118)):
            b.box((.050, .052, .070), mat=BR, bevel=.004)
        strut(b, (cx - .262, cy + .150, .135), (cx - .240, cy + .020, .178), .018, .034, mat="steel", up=(1, 0, 0))
        b.cyl((cx - .290, cy + .150, .135), (cx - .225, cy + .150, .135), .018, segs=8, mat=BR, bevel=0)
        strut(b, (cx + .325, cy, 0), (cx + .345, cy - .075, .235), .016, .030, mat=GUN, up=(1, 0, 0), taper=(1, .7))
        b.cyl((cx + .336, cy - .075, .238), (cx + .392, cy - .077, .240), .012, segs=6, mat=BR, bevel=0)
        for z in (-.205, .215):
            for a in (60, 120):
                q = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
                bolt(b, aim(V((ax, ay, z)) + q * .146, V((ax, ay, z)) + q), .010)
        # cover: ivory hood over the upper rear of the drum
        def hood(u, v):
            a = math.radians(lerp(158, 52, v))
            rr = .282 + .020 * tent(u)
            return V((cx + lerp(-.215, .215, u), cy - rr * math.cos(a), rr * math.sin(a)))
        plate(b, hood, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.022, trim=.022, bevel=.004, smooth=24,
                rivets=[(.10, .16), (.90, .16), (.10, .84), (.90, .84)], rivet_r=.012)
        relief(b, hood, .5, .62, [[(x * 1.2, y * .8) for x, y in o] for o in WINGS], .19, .008)
        # eye for the chain at the outer end
        strut(b, (cx + .290, cy, -.02), CHAIN_EYE + V((-.045, 0, .060)), .060, .050, mat=G, up=(0, -1, 0), taper=(.8, .8))
        with b.at(T(*CHAIN_EYE) @ R("X", 90)):
            ring_path = [V((.052 * math.cos(a), .052 * math.sin(a), 0)) for a in linspace(0, 2 * math.pi, 15)]
            b.tube(ring_path, .016, segs=6, mat=BR)


def chain_link(b):
    """One link, origin at its centre, long axis +Z. Pitch .156 m: put the next link at +Z .156
    (.240 outer length minus two wire diameters) and turn every second one by 90 degrees about Z."""
    with b.bone("root"):
        r, hw, hs = .021, .052, .047
        path = [V((hw * math.cos(a), 0, hs + hw * math.sin(a))) for a in linspace(0, math.pi, 7)]
        path += [V((hw * math.cos(a), 0, -hs + hw * math.sin(a))) for a in linspace(math.pi, 2 * math.pi, 7)]
        rings = []
        for i, p in enumerate(path):
            t = (path[(i + 1) % 14] - path[i - 1]).normalized()
            nrm = V((0, 1, 0))
            bi = t.cross(nrm)
            rings.append([p + (nrm * math.cos(a) + bi * math.sin(a)) * r for a in [math.pi / 3 * k for k in range(6)]])
        b.loft(rings + [rings[0]], mat=BR, caps=(False, False), smooth=60)


def anchor(b):
    """Grapnel anchor, origin in its ring, hangs along -Z, .80 m tall."""
    with b.bone("root"):
        b.tube([V((.050 * math.cos(a), 0, .050 * math.sin(a))) for a in linspace(0, 2 * math.pi, 15)], .015, segs=6, mat=BR)
        with b.at(T(0, 0, -.062)):
            b.box((.052, .070, .070), mat=G, bevel=.005, taper=(.7, .8))
        b.lathe([(.046, -.56), (.040, -.30), (.046, -.17), (.060, -.155), (.060, -.125), (.042, -.110), (.034, -.090)], segs=14,
                mats=[G, G, BR, BR, G, G], mat=G)
        # crown with the point
        rings = [[V((x * k, y_ * k2, z)) for x, y_ in ((-.075, 0), (-.030, -.055), (.030, -.055), (.075, 0), (.030, .055), (-.030, .055))] for z, k, k2 in
                 ((-.800, .02, .02), (-.730, .55, .60), (-.655, 1.0, 1.0), (-.560, .80, .90), (-.500, .62, .80))]
        b.loft(rings, mat=G, bevel=.005, smooth=18)
        for s in (-1, 1):
            arc = bezier([(s * .030, 0, -.655), (s * .150, 0, -.650), (s * .235, 0, -.560), (s * .262, 0, -.440), (s * .250, 0, -.350)], 3)
            n = len(arc) - 1
            rr = []
            for i, p in enumerate(arc):
                t = (arc[min(i + 1, n)] - arc[max(i - 1, 0)]).normalized()
                o = V((t.z, 0, -t.x)) * s
                k = i / n
                w, h = pl([(0, .050), (.6, .034), (.72, .030), (1, .003)])(k), pl([(0, .046), (.6, .030), (1, .003)])(k)
                rr.append([p + o * w, p + V((0, h, 0)), p - o * w, p - V((0, h, 0))])
            b.loft(rr, mat=G, smooth=18, bevel=.004)
            # barb of the fluke
            b.loft([[V((s * .262, -h, -.455 + dz)) for h, dz in ((.085, 0),)][0:1] * 1 + [V((s * .225, 0, -.520)), V((s * .262, .085, -.455)), V((s * .300, 0, -.450))],
                    [V((s * .249, -.006, -.345)), V((s * .246, 0, -.350)), V((s * .249, .006, -.345)), V((s * .252, 0, -.345))]], mat=G, bevel=.004, smooth=18)


# ------------------------------------------------------------------ loose plates (model list 12.6)
def shard(b, P, us, vs, sides, torn, t=.020, rivets=(), curl=.022, seed=1, fine=True):
    """Piece torn out of an armour plate: gold border on `sides`, bent bare lips on the `torn` ones, origin centred.

    Ragged outlines come from P; put the kinks of a torn side on the nodes of us / vs.
    """
    rnd = np.random.default_rng(seed)
    with b.expose(.3):
        place = b.plate(P, us=us, vs=vs, t=t, trim=.021 if sides else 0, rise=.005, sides=sides, walls=sides, bevel=.0025, smooth=32, inlay=False)
        for u, v in rivets:
            stud(b, place(u, v), .010)
        for side in torn:
            nodes = us if side in "TB" else vs
            if fine:
                nodes = sorted(list(nodes) + [lerp(c, d, rnd.uniform(.3, .7)) for c, d in zip(nodes, nodes[1:])])
            edge = 0 if side in "TL" else 1
            rows = []
            for k, x in enumerate(nodes):
                u, v = (x, edge) if side in "TB" else (edge, x)
                p, n = P(u, v), place(u, v).to_3x3() @ V((0, 0, 1))
                inner = P(x, abs(edge - .04)) if side in "TB" else P(abs(edge - .04), x)
                o = (p - inner).normalized()
                r, c = rnd.random(), rnd.random()
                rows.append((p, p + o * curl * (.15 + r) + n * curl * (c * 1.3 - .35), p - n * t, n))
            verts = [q for row in rows for q in row[:3]]
            faces = []
            for i in range(len(rows) - 1):
                for j in (0, 1):
                    f = [3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3]
                    d = (verts[f[1]] - verts[f[0]]).cross(verts[f[3]] - verts[f[0]])
                    faces.append(f if d.dot(rows[i][3]) * (1 if j == 0 else -1) > 0 else f[::-1])
            b.add(verts, faces, "steel", bevel=0, smooth=25)
    lo = np.min([q["v"].min(0) for q in b.pieces], 0)
    hi = np.max([q["v"].max(0) for q in b.pieces], 0)
    for q in b.pieces:
        q["v"] = q["v"] - (lo + hi) / 2


def bend(x, z, r0, kink, at, ang):
    """Sheet curved across x with radius r0; below `at` it is folded back by `ang` degrees with the radius `kink`."""
    a = x / r0
    px, py = r0 * math.sin(a), r0 * (1 - math.cos(a))
    th = math.radians(ang) * min(max((at - z) / kink, 0), 1)
    d = max(at - z, 0)
    return V((px, py + math.sin(th) * d * .8, z + d * (1 - math.cos(th))))


def plate_skirt(b):
    """Tip of a skirt leaf, torn from its strap and folded."""
    us, vs = [0, .13, .20, .5, .58, .80, 1], [0, .30, .65, 1]
    top = pl([(0, .37), (.13, .29), (.20, .34), (.5, .17), (.58, .21), (.80, .02), (1, .06)])
    hw = pl([(-.52, .012), (-.10, .175), (.45, .205)])

    def P(u, v):
        z = lerp(top(u), -.50 + .02 * abs(2 * u - 1), v)
        x = (2 * u - 1) * hw(z)
        return bend(x, z, .55, .22, .06, 38) + V((0, -.030 * tent(u), 0))
    shard(b, P, us, vs, "LR", "T", rivets=[(.10, .30)], seed=3)


def plate_breast(b):
    """Half of a breastplate: two bordered sides, two torn ones."""
    us, vs = [0, .14, .24, .55, .66, 1], [0, .20, .32, .72, 1]
    lf = pl([(0, -.10), (.20, -.21), (.32, -.18), (.72, -.25), (1, -.17)])
    tp = pl([(0, .07), (.14, .13), (.24, .10), (.55, .25), (.66, .21), (1, .29)])

    def P(u, v):
        x, z = lerp(lf(v), .25 - .07 * v, u), lerp(tp(u), -.27 + .12 * u, v)
        return bend(x, z, .30, .30, -.02, 24) + V((0, .5 * z * z, 0))
    shard(b, P, us, vs, "RB", "LT", rivets=[(.90, .30), (.88, .62), (.55, .90)], seed=5, fine=False)


def plate_greave(b):
    """Long strip of a greave, twisted, torn at both ends."""
    us, vs = [0, .20, .32, .64, .78, 1], [0, .25, .5, .75, 1]
    tp, bt = pl([(0, .45), (.20, .37), (.32, .41), (.64, .22), (.78, .27), (1, .12)]), pl([(0, -.27), (.20, -.33), (.32, -.30), (.64, -.45), (.78, -.40), (1, -.44)])

    def P(u, v):
        z = lerp(tp(u), bt(u), v)
        x = (2 * u - 1) * lerp(.105, .150, v)
        return R("Z", 34 * z) @ bend(x, z, .16, .30, -.05, -20)
    shard(b, P, us, vs, "LR", "TB", rivets=[(.14, .5), (.86, .42)], seed=8)


def plate_feather(b):
    """Point of a shoulder feather with its ridge, dented."""
    us, vs = [0, .18, .28, .5, .60, .84, 1], [0, .33, .68, 1]
    top = pl([(0, .04), (.18, .10), (.28, .06), (.5, .19), (.60, .15), (.84, .25), (1, .20)])
    low = pl([(0, -.02), (.36, -.16), (.5, -.25), (.66, -.16), (1, -.02)])

    def P(u, v):
        z = lerp(top(u), low(u), v)
        d = .035 * math.exp(-((u - .68) ** 2 + (v - .45) ** 2) / .03)
        return bend((2 * u - 1) * .25, z, .29, .2, .02, 18) + V((0, -.035 * tent(u, .5, .2) + d, 0))
    shard(b, P, us, vs, "LRB", "T", seed=13, fine=False)


def plate_corner(b):
    """Corner of a tasset."""
    us, vs = [0, .2, .32, .6, .72, 1], [0, .2, .32, .7, 1]
    rt, bt = pl([(0, .22), (.2, .17), (.32, .20), (.7, .02), (1, .04)]), pl([(0, -.21), (.2, -.17), (.32, -.20), (.6, -.06), (.72, -.10), (1, .02)])

    def P(u, v):
        return bend(lerp(-.20, rt(v), u), lerp(.18 + .03 * u, bt(u), v), -.45, .16, .0, -30)
    shard(b, P, us, vs, "LT", "RB", rivets=[(.22, .22)], seed=21)


def plate_splinter(b):
    """Small splinter without any border."""
    us, vs = [0, .3, .55, .8, 1], [0, .35, .7, 1]
    lf, rt = pl([(0, -.06), (.35, -.14), (.7, -.07), (1, -.03)]), pl([(0, .05), (.35, .09), (.7, .13), (1, .01)])
    tp, bt = pl([(0, .03), (.3, .10), (.55, .08), (.8, .18), (1, .15)]), pl([(0, -.06), (.3, -.15), (.55, -.11), (.8, -.18), (1, -.09)])

    def P(u, v):
        return bend(lerp(lf(v), rt(v), u), lerp(tp(u), bt(u), v), .22, .12, .0, 26)
    shard(b, P, us, vs, "", "LRTB", seed=34, curl=.016)


PLATES = [plate_skirt, plate_breast, plate_greave, plate_feather, plate_corner, plate_splinter]

ATTACHMENTS = {"spear": spear, "winch": winch, "anchor": anchor, "chain_link": chain_link}
