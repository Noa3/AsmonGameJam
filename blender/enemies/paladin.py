"""Iron Paladin, 6 m, boss of Mission 1 (ENM-PALADIN), its shield shards (ITM-SHARDS) and the armour
debris for every boss (CIN-SHATTER).

Design: docs/concepts/paladin.png, variant A (tower knight), chosen by Noa on 2027-01-01.

Parts (one skinned mesh each, so each can light up alone): torso, head, arm_l, arm_r, leg_l, leg_r,
cloak, mace, shield_1 .. shield_7. Damaged: torso_broken (chest plate torn open, core exposed),
head_broken (half the crown and one cheek gone).

A part whose name is also a bone is exported as <part>_part (head_part, shield_1_part ..), because Godot would
rename the bone otherwise.

Bones: the names of the player mechs, plus thumb/index/middle/ring _1 _2 .L .R, cape_1..5,
socket_weapon_R (grip, bone Y = towards the mace head), socket_shield_L (centre of the shield,
bone Y = outwards, bone Z = up) and its children shield_1..shield_7, one per fragment with the same axes.

shield_shard_<i>.glb: origin and axes of the bone shield_<i>, so a shard under a BoneAttachment3D on that
bone covers the fragment exactly. Lying at identity its front faces up.
"""
import math
import random
import sys
import os

from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fracture as FR
from aegis import emblems as E
from aegis.assets import Asset
from aegis.geo import (MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn, wrap)

IR, BR, DK, GN = "iron", "brass", "dark", "gun"
ID = Matrix.Identity(4)
TAU = 2 * math.pi


# ------------------------------------------------------------------ landmarks and frames
def down(a, b, x=(1, 0, 0)):
    """Frame at a whose -Z points to b and whose X stays close to x."""
    a, b = V(a), V(b)
    z = (a - b).normalized()
    y = z.cross(V(x)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = a
    return m


SHO = V((1.00, .02, 4.20))
ARM_ANGLE, BEND = 19, 26
UL, FL = .96, .80
UA = T(*SHO) @ R("Y", -ARM_ANGLE)
FA = UA @ T(0, 0, -UL) @ R("X", -BEND)
# hands as if both were on the left: one holds the shield, the other carries the mace up and outwards
HAND = {"L": FA @ T(0, 0, -FL) @ R("Z", -62), "R": FA @ T(0, 0, -FL) @ R("Z", 48) @ R("X", -20)}
HK = 1.16                       # size of the gauntlets
GRIP = V((-.010, 0, -.335)) * HK
HIP, KNEE, ANK = V((.44, 0, 2.78)), V((.57, -.09, 1.62)), V((.64, .04, .46))
TH, SN = down(HIP, KNEE), down(KNEE, ANK)
TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
FT = T(ANK.x, ANK.y, 0) @ R("Z", 9)
TOE = (0, -.44, .10)
CAPE = [(0, .60, 4.48), (0, .70, 3.80), (0, .80, 3.05), (0, .90, 2.30), (0, .98, 1.55), (0, 1.04, .85)]

# shield frame: X to the viewer's right, Y up, Z outwards
SH_YAW, SH_T = 26, .11
_g = HAND["L"] @ GRIP
_n = V((math.sin(math.radians(SH_YAW)), -math.cos(math.radians(SH_YAW)), 0))
_x = V((-_n.y, _n.x, 0))
SHC = _g + _n * (.235 + SH_T) + _x * .03 + V((0, 0, .27))
SF = Matrix((_x, V((0, 0, 1)), _n)).transposed().to_4x4()
SF.translation = SHC

FINGERS = {"index": -.098 * HK, "middle": 0.0, "ring": .098 * HK}
FPTS = [(x * HK, z * HK) for x, z in ((.072, -.205), (.096, -.318), (.034, -.428), (-.088, -.392))]
THUMB = [(x * HK, y * HK, z * HK) for x, y, z in ((.000, -.128, -.100), (-.066, -.158, -.185), (-.112, -.112, -.270), (-.112, -.040, -.345))]


def two(b):
    """Left side, then the same thing mirrored."""
    for s in (1, -1):
        with b.at(S(s, 1, 1)):
            yield s


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .6)), None, fwd),
        "pelvis": (V((0, 0, 2.84)), V((0, 0, 3.08)), "root", fwd),
        "spine_lower": (V((0, 0, 3.08)), V((0, 0, 3.42)), "pelvis", fwd),
        "spine_upper": (V((0, 0, 3.42)), V((0, 0, 4.56)), "spine_lower", fwd),
        "neck": (V((0, 0, 4.56)), V((0, 0, 4.76)), "spine_upper", fwd),
        "head": (V((0, 0, 4.76)), V((0, 0, 5.60)), "neck", fwd)}
    for i in range(5):
        b[f"cape_{i + 1}"] = (V(CAPE[i]), V(CAPE[i + 1]), "spine_upper" if i == 0 else f"cape_{i}", fwd)
    for s, m in (("L", ID), ("R", MIRROR)):
        H = HAND[s]
        left = {
            "shoulder": (V((.34, .02, 4.20)), SHO, "spine_upper", fwd),
            "upper_arm": (SHO, FA @ V(), "shoulder", fwd),
            "forearm": (FA @ V(), FA @ V((0, 0, -FL)), "upper_arm", fwd),
            "hand": (H @ V(), H @ V((0, 0, -.42)), "forearm", fwd),
            "thigh": (HIP, KNEE, "pelvis", fwd),
            "shin": (KNEE, ANK, "thigh", fwd),
            "foot": (ANK, FT @ V(TOE), "shin", up),
            "toe": (FT @ V(TOE), FT @ V((0, TOE[1] - .30, .06)), "foot", up)}
        for n, y in FINGERS.items():
            p = [H @ V((a, y, c)) for a, c in FPTS]
            left[n + "_1"] = (p[0], p[1], "hand", fwd)
            left[n + "_2"] = (p[1], p[2], n + "_1", fwd)
        p = [H @ V(q) for q in THUMB]
        left["thumb_1"] = (p[0], p[1], "hand", fwd)
        left["thumb_2"] = (p[1], p[2], "thumb_1", fwd)
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    M = MIRROR @ HAND["R"]
    b["socket_weapon_R"] = (M @ GRIP, M @ (GRIP + V((0, -.3, 0))), "hand.R", up)
    b["socket_shield_L"] = (SHC, SHC + _n * .3, "hand.L", up)
    for i in range(7):
        c = SF @ frag_centre(i)
        b[f"shield_{i + 1}"] = (c, c + _n * .2, "socket_shield_L", up)
    return b


# ------------------------------------------------------------------ small building blocks
def rivet(b, m, r=.017, mat=BR):
    """Low dome, 18 triangles."""
    with b.at(m):
        b.lathe([(r, -.002), (r * .78, r * .5), (0, r * .74)], segs=6, mat=mat, caps=(False, False), smooth=60)


def dented(P, dents):
    """Blows on a plate: (u, v, radius in u, depth in metres); negative depth bends the metal outwards."""
    def Q(u, v):
        k = sum(d * math.exp(-((u - a) ** 2 + (v - c) ** 2) / r ** 2) for a, c, r, d in dents)
        e = .02
        n = (P(u, min(v + e, 1)) - P(u, max(v - e, 0))).cross(P(min(u + e, 1), v) - P(max(u - e, 0), v))
        return P(u, v) - (n.normalized() * k if n.length > 1e-9 else V())
    return Q


def plate(b, P, us, vs, rivets=(), r=.017, dents=(), **kw):
    """Iron armour plate with rolled brass border in the sizes of this 6 m machine."""
    k = dict(mat=IR, tmat=BR, t=.036, trim=.030, rise=.011, bevel=.004, smooth=24)
    k.update(kw)
    k["smooth"] = max(k["smooth"], 48)      # beaten plate is round: the coarse grid must not show as facets
    place = b.plate(dented(P, dents) if dents else P, us, vs, **k)
    for u, v in rivets:
        rivet(b, place(u, v), r)
    return place


def strap(b, pts, nrm, w=.034, buckle=None, t=.012, mat="leather", ends=True):
    """Leather strap along pts with an iron buckle at point number `buckle` and riveted ends."""
    P, N = [V(p) for p in pts], [V(n).normalized() for n in nrm]
    rings, fr = [], []
    for i, (p, n) in enumerate(zip(P, N)):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        s = n.cross(d).normalized()
        rings.append([p - s * w, p + s * w, p + s * w + n * t, p - s * w + n * t])
        m = Matrix((d.cross(n), d, n)).transposed().to_4x4()
        m.translation = p + n * t
        fr.append(m)
    b.loft(rings, mat=mat, smooth=40)
    if buckle is not None:
        with b.at(fr[buckle]):
            for x, y, sx, sy in ((-w * 1.25, 0, .5, 2.1), (w * 1.25, 0, .5, 2.1), (0, -w * .85, 2.2, .42), (0, w * .85, 2.2, .42), (0, w * .1, .28, 2.0)):
                with b.at(T(x, y, .008)):
                    b.box((w * sx, w * sy, .018), mat=GN, bevel=0)
    for m in (fr[0], fr[-1]) if ends else ():
        rivet(b, m, .013, GN)


def strap_around(b, surf, z, a0, a1, off, n=7, **kw):
    """Strap around a limb at height z between two angles."""
    A = linspace(a0, a1, n)
    P = [surf(a, z, off) for a in A]
    strap(b, P, [surf(a, z, off + .1) - q for a, q in zip(A, P)], **kw)


def cut(b, f, w=.0078, n=6, seed=1):
    """Sword cut: dark groove with a thin burr thrown up along one side. f(t, side, h) is a point on the plate."""
    r = random.Random(seed)
    rows = []
    for i in range(n):
        t = i / (n - 1)
        k = w * (math.sin(math.pi * (.06 + .88 * t)) * r.uniform(.8, 1.2))
        rows.append([f(t, k, .002), f(t, -k * .2, .003), f(t, -k, .004 + k * .55), f(t, -k * 1.7, .001)])
    for c, m in (((0, 1), DK), ((1, 2, 3), GN)):
        b.loft([[q[i] for i in c] for q in rows], mat=m, closed=False, caps=(False, False), smooth=20)


def scar(b, pos, p, q, **kw):
    """Cut from p to q on a surface pos(x, y, h); side 1 is to the left of the blow."""
    d = V((q[0] - p[0], q[1] - p[1]))
    s = V((-d.y, d.x)).normalized()
    cut(b, lambda t, k, h: pos(p[0] + d.x * t + s.x * k, p[1] + d.y * t + s.y * k, h), **kw)


def facets(surf, rows):
    """Control net on a body surface: rows top to bottom of (angle, s, offset)."""
    return net([[surf(a, s, o) for a, s, o in r] for r in rows], smooth=True)


def mail(b, f, nu, nv, mat=GN, lift=.007):
    """Rows of small overlapping scales on f(u, v, off): reads as chain mail, 3 triangles each."""
    vs, fs = [], []
    for j in range(nv):
        v0, dv = j / nv, 1 / nv
        for i in range(nu + j % 2):
            c = (i + .5 - .5 * (j % 2)) / nu
            w = .5 / nu
            a, z = max(0, c - w), min(1, c + w)
            k = len(vs)
            o = lift
            vs += [f(a, v0, 0), f(z, v0, 0), f(z, min(1, v0 + dv * .72), o * .7), f(c, min(1.03, v0 + dv * 1.30), o * 1.2),
                   f(a, min(1, v0 + dv * .72), o * .7)]
            fs.append([k, k + 4, k + 3, k + 2, k + 1])
    b.add(vs, fs, mat, smooth=10)


def hose(b, pts, r, ribs=.055, mat="rubber", segs=7, n=6):
    b.hose(pts, r, segs=segs, mat=mat, ribs=ribs, n=n)


def bolt(b, m, r=.03, h=.02, mat=GN):
    """Hexagonal bolt head."""
    with b.at(m):
        b.lathe([(r, 0), (r, h), (r * .8, h * 1.25)], segs=6, mat=mat, caps=(False, True), smooth=10)


def leaf(b, m, prof, th, bend=0.0, mat=BR):
    """Two-sided blade with a ridge. prof: (half width, y) from the foot to the tip."""
    vs, fs = [], []
    L = max(y for _, y in prof)
    for w, y in prof:
        z = bend * (y / L) ** 2
        q = th * min(1, w / .03 + .15)
        vs += [(-w, y, z), (0, y, z + q), (w, y, z), (0, y, z - q)]
    for i in range(len(prof) - 1):
        k = 4 * i
        for j in range(4):
            fs.append([k + j, k + 4 + j, k + 4 + (j + 1) % 4, k + (j + 1) % 4][::-1])
    fs.append([0, 1, 2, 3][::-1])
    with b.at(m):
        b.add(vs, fs, mat, smooth=14)


def band(b, surf, s0, s1, off, mat=BR, n=18, angles=(0, 360), lip=.010, bevel=.003):
    """Closed metal band around a limb with two raised lips."""
    s0, s1 = min(s0, s1), max(s0, s1)
    h = s1 - s0
    a = linspace(angles[0], angles[1], n + 1)
    full = angles[1] - angles[0] >= 360
    a = a[:-1] if full else a
    prof = [(0, -.02), (0, off + lip), (.22, off + lip), (.28, off), (.72, off), (.78, off + lip), (1, off + lip), (1, -.02)]
    b.loft([[surf(x, s0 + h * q, o) for x in a] for q, o in prof], mat=mat, caps=(False, False), closed=full, smooth=28, bevel=bevel)


def petal(b, pts, widths, th, mat):
    """Curved ridged blade in the XY plane along pts."""
    line = [V((x, y, 0)) for x, y in pts]
    vs, fs = [], []
    n = len(line)
    for i, (q, w) in enumerate(zip(line, widths)):
        d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        s = V((-d.y, d.x, 0))
        h = V((0, 0, th * min(1, w / .02 + .1)))
        vs += [q - s * w, q - h, q + s * w, q + h]
    for i in range(n - 1):
        k = 4 * i
        for j in range(4):
            fs.append([k + j, k + 4 + j, k + 4 + (j + 1) % 4, k + (j + 1) % 4][::-1])
    b.add(vs, fs + [[3, 2, 1, 0][::-1]], mat, smooth=14)


def lily_shapes(K=1.22, oy=.20, thin=2):
    """Lily outlines with their ridge lines: [(name, outline, ridge, height)], band."""
    c, s, sm, bar, tail, curl, curlm = E.fleur_de_lis()

    def put(o):
        return [(x * K, y * K + oy) for x, y in o]

    def mid(o, n0, k):
        a, z = o[:n0], o[n0:][::-1]
        return [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in ((a[round((n0 - 1) * t)], z[round((len(z) - 1) * t)]) for t in linspace(.07, .93, k))]
    return [("centre", put(c[::thin]), put([(0, .46), (0, .34), (0, .20), (0, .04), (0, -.06)]), 1.0),
            ("side", put(s), put(mid(s, 19, 9)), .75), ("sidem", put(sm), put(mid(sm, 19, 9)), .75),
            ("tail", put(tail[::thin]), put([(0, -.17), (0, -.27), (0, -.42)]), .72),
            ("curl", put(curl), put(mid(curl, 10, 5)), .58), ("curlm", put(curlm), put(mid(curlm, 10, 5)), .58)], put(bar)


def ridge_top(o, ridge, h0, h):
    """Height function of a carved leaf: h0 at its outline, h0 + h on the ridge line."""
    dr = [max(1e-6, FR.dist(p, o)) for p in ridge]

    def top(x, y):
        k = min(range(len(ridge)), key=lambda q: math.hypot(x - ridge[q][0], y - ridge[q][1]))
        return h0 + h * min(1, FR.dist((x, y), o) / dr[k])
    return top


def lily(b, pos, size, depth, mat="filigree"):
    """Carved lily on any surface pos(x, y, h); its centre is at 0, 0."""
    shapes, bar = lily_shapes(size, 0)
    for _, o, ridge, h in shapes:
        o = FR.ccw(o)
        P, F = FR.cdt([o], [ridge])
        F = [f for f in F if FR.inside(FR.centre(P, f), o)]
        FR.solid(b, pos, P, F, lambda i, c: True, ridge_top(o, ridge, depth * .30, depth * h), -.004, mat, rim=mat, smooth=22)
    x1, y1, y0 = max(x for x, _ in bar), max(y for _, y in bar), min(y for _, y in bar)
    b.loft([[pos(x, y0, -.004), pos(x, y0 * .92 + y1 * .08, depth * 1.35), pos(x, y1 * .92 + y0 * .08, depth * 1.35), pos(x, y1, -.004)] for x in (-x1, -x1 * .5, 0, x1 * .5, x1)][::-1],
           mat=mat, closed=True, caps=(True, True), smooth=20)


# ------------------------------------------------------------------ head
def helm_surf():
    return body_surf([
        (4.50, 4.50, .235, .235, .235, 0, -.01, .105), (4.72, 4.72, .272, .275, .262, 0, -.01, .110), (5.00, 5.00, .294, .300, .290, 0, -.01, .100),
        (5.22, 5.22, .298, .302, .296, 0, -.01, .080), (5.40, 5.40, .288, .286, .288, 0, -.01, .050), (5.52, 5.52, .258, .252, .262, 0, -.01, .020),
        (5.60, 5.60, .170, .165, .175, 0, -.01, 0), (5.625, 5.625, .01, .01, .01, 0, -.01, 0)], n=2.7)


def fleuron(b, m, h, k=1.0, mat=BR):
    """Crown point: a lance leaf between two leaves that roll outwards, tied by a band."""
    leaf(b, m, [(.034 * k, -.03), (.026 * k, .05), (.022 * k, h * .24), (.040 * k, h * .36), (.056 * k, h * .52), (.050 * k, h * .66), (.030 * k, h * .84), (.001, h)], .020, bend=.03, mat=mat)
    with b.at(m):
        for s in two(b):
            petal(b, [(.018 * k, h * .20), (.046 * k, h * .33), (.088 * k, h * .43), (.120 * k, h * .41), (.124 * k, h * .31), (.104 * k, h * .27)],
                  [.012 * k, .020 * k, .020 * k, .017 * k, .012 * k, .004], .013, mat)
        with b.at(T(0, h * .235, .004)):
            b.box((.074 * k, .032 * k, .050), mat=BR, bevel=.005)


def crown(b, broken=False):
    C = body_surf([(5.40, 5.40, .322, .352, .326, 0, -.012), (5.60, 5.60, .345, .372, .352, 0, -.012)], n=2.2, smooth=False)
    # the broken crown has lost the part from 20 to 170 degrees (its left side)
    a0, a1 = (172, 378) if broken else (0, 360)
    n = 18 if broken else 32
    angles = linspace(a0, a1, n + 1)
    prof = [(5.425, .0), (5.420, .020), (5.440, .024), (5.446, .010), (5.538, .010), (5.544, .024), (5.566, .022), (5.566, -.008), (5.425, -.008)]
    r = random.Random(4)
    rings = []
    for i, a in enumerate(angles if broken else angles[:-1]):
        tear = broken and i in (0, n)
        rings.append([C(a + (r.uniform(-5, 5) if tear else 0), z, o + (.02 * r.random() if tear else 0)) for z, o in prof])
    rings = [[g[k] for g in rings] for k in range(len(prof))]
    b.loft(rings, mat="gold", caps=(False, False), closed=not broken, smooth=30, bevel=0)
    for i in range(8):
        a = 45 * i
        if broken and 20 < a < 172:
            continue
        p, q = C(a, 5.53, .004), C(a, 5.53, .2)
        out = (q - p).normalized()
        m = Matrix((V((0, 0, 1)).cross(out), V((0, 0, 1)), out)).transposed().to_4x4()
        m.translation = p
        h = (.47, .38)[i % 2]
        lean = -7
        if broken and i in (0, 4):       # the two next to the break are bent
            lean, h = (-34, h * .9) if i == 4 else (-20, .24)
        fleuron(b, m @ R("X", lean), h, 1.05 if i % 2 == 0 else .88, "gold")
        with b.at(aim(C(a, 5.492, .010), C(a, 5.492, .1), up=(0, 0, 1))):
            if i % 2 == 0:
                b.gem(.052, .070, .020, mat="crystal_red", frame=BR, fw=.012, fd=.012)
            else:
                rivet(b, ID, .020)
        a += 22.5
        if broken and 20 < a < 172:
            continue
        p = C(a, 5.55, .008)
        with b.at(T(*p)):
            b.lathe([(.017, 0), (.010, .05), (.020, .075), (.024, .095), (.014, .115), (0, .150)], segs=6, mat="gold", caps=(False, False), smooth=50)
        rivet(b, aim(C(a, 5.492, .010), C(a, 5.492, .1)), .014)


def head(b, broken=False):
    H = helm_surf()
    with b.bone("neck"):
        b.lathe([(.19, 4.46), (.17, 4.60), (.165, 4.84)], segs=16, mat=DK, caps=(False, False))
        for i in range(5):
            z = 4.50 + i * .055
            b.lathe([(.176, z), (.205, z + .010), (.205, z + .030), (.176, z + .042)], segs=16, mat=GN if i % 2 else "rubber", caps=(False, False))
        for s in (-1, 1):
            hose(b, [(s * .20, -.06, 4.44), (s * .245, -.07, 4.58), (s * .18, -.10, 4.74)], .026, ribs=.06, n=3)
            b.piston((s * .15, .19, 4.46), (s * .16, .17, 4.78), r=.026, segs=8)
    with b.bone("head"):
        # inner head: dark skull with jaw block, seen through the slits
        with b.hidden():
            rows = [[H(a, z, -.062) for a in range(0, 360, 20)] for z in (4.56, 4.72, 4.95, 5.10, 5.22, 5.40, 5.53)]
            b.loft(rows, mat=DK, smooth=50)
        # skull: two halves over the brow, joined by the comb
        for s in two(b):
            P = wrap(H, (0, 176), [(0, 5.575), (1, 5.575)], [(0, 5.172), (.12, 5.190), (.35, 5.228), (.50, 5.232), (.56, 5.170), (1, 5.150)],
                     lambda u, v: .004 - .006 * (v > .5) * (u < .52))
            plate(b, P, us=[0, .06, .12, .22, .35, .50, .56, .70, .85, 1], vs=[0, .12, .32, .58, .80, 1], t=.030, trim=.026, sides="B", back=False,
                  rivets=[(.60, .88), (.78, .88), (.94, .88)], r=.013)
        b.loft([[H(a, z, o) for a in linspace(0, 360, 21)[:-1]] for z, o in ((5.57, .004), (5.60, .004), (5.622, .006))], mat=IR, caps=(False, True), smooth=30)
        line = [H(180 if y > 0 else 0, z, .0) for y, z in ((-1, 5.34), (-1, 5.46), (-1, 5.54), (-1, 5.60), (1, 5.60), (1, 5.53), (1, 5.42), (1, 5.25), (1, 5.05))]
        b.loft([[p + V((-.026, 0, 0)), p + V((-.010, o.x, o.y)), p + V((.010, o.x, o.y)), p + V((.026, 0, 0))] for p, o in
                zip(line, [V(q) for q in ((-.03, .005), (-.03, .012), (-.022, .022), (-.005, .03), (.005, .03), (.022, .022), (.03, .012), (.03, 0), (.03, 0))])],
               mat=BR, smooth=24, caps=(False, False), closed=False)
        # lower face: one pierced and riveted plate per side, folded along the keel
        W, Z0, HH = 1.02, 4.44, .76
        PF = wrap(H, (-98, 98), Z0 + HH, Z0, .004)
        face = FR.on(PF, W, HH)

        def A(a, z):
            return (a + 98) / 196 * W, z - Z0
        for s in (1, -1):
            o = [A(s * a, z) for a, z in ((0, 4.455), (16, 4.50), (36, 4.560), (62, 4.650), (97, 4.700), (97, 5.165), (62, 5.148), (30, 5.120), (0, 5.100))]
            holes = []
            for i in range(5):
                a, z0, z1, w = 21 + i * 8.2, 4.715 + .012 * i, 4.965 - .008 * i, .0125
                x0, y0 = A(s * (a - 1.5), z0)
                x1, y1 = A(s * a, z1)
                holes.append([(x0 - w, y0 + w), (x0, y0), (x0 + w, y0 + w), (x1 + w, y1 - w), (x1, y1), (x1 - w, y1 - w)])
            for i in range(3):
                x0, y0 = A(s * (22 + 10 * i), 4.640 + .016 * i)
                holes.append([(x0 + .015 * math.cos(TAU * k / 6), y0 + .015 * math.sin(TAU * k / 6)) for k in range(6)])
            if broken and s > 0:
                tear = FR.jag(A(30, 5.118), A(23, 4.86), .045, .020, 5)[:-1] + FR.jag(A(23, 4.86), A(37, 4.70), .045, .018, 6)[:-1] + FR.jag(A(37, 4.70), A(27, 4.535), .045, .014, 7)
                oo = [A(0, 4.455), A(12, 4.49)] + tear[::-1] + [A(0, 5.100)]
                FR.sheet(b, FR.torn(face, tear, .13, .085, 2), oo, step=.045, t=.022, wall=GN, bevel=.002, smooth=40)
                tear = FR.jag(A(74, 4.68), A(69, 5.15), .05, .022, 8)
                oo = [A(97, 4.70), A(97, 5.165)] + tear[::-1]
                FR.sheet(b, FR.torn(face, tear, .11, .07, 4), oo, step=.05, t=.022, wall=GN, bevel=.002, smooth=40)
                continue
            FR.sheet(b, face, o, holes, step=.085, t=.030, wall=DK, bevel=.0035)
            FR.border(b, face, o, .026, .011)
        for s in (1, -1):
            if broken and s > 0:
                continue
            for a, z in ((70, 4.73), (88, 4.76), (88, 5.06), (70, 4.95)):
                rivet(b, aim(H(s * a, z, .004), H(s * a, z, .2)), .014)
        # riveted cross: the eye slit is cut through its arms
        cz = FR.on(wrap(H, (-90, 90), 5.40, 4.96, .037), .94, .44)

        def B(a, z):
            return (a + 90) / 180 * .94, z - 4.96
        for s in (1, -1):
            if broken and s > 0:
                o = [B(4, 5.245), B(4, 5.185), B(30, 5.215), B(44, 5.235), B(50, 5.275), B(40, 5.285)]
                FR.sheet(b, cz, o, step=.09, t=.022, mat=BR, wall=GN, bevel=.003)
                continue
            o = [B(s * a, z) for a, z in ((4, 5.036), (56, 5.090), (74, 5.035), (82, 5.060), (82, 5.285), (74, 5.315), (56, 5.262), (4, 5.245))]
            slot = [B(s * a, z) for a, z in ((9, 5.098), (34, 5.116), (60, 5.142), (63, 5.182), (56, 5.206), (34, 5.186), (9, 5.158))]
            FR.sheet(b, cz, o, [slot], step=.09, t=.030, mat=BR, wall=BR, bevel=.004)
            for a, z in ((16, 5.215), (38, 5.235), (18, 5.066), (40, 5.085), (69, 5.235), (69, 5.085), (77, 5.16)):
                rivet(b, aim(H(s * a, z, .037), H(s * a, z, .2)), .012, "gold")
        rows = [(5.395, 15), (5.33, 8), (5.25, 7), (5.05, 7), (4.80, 8), (4.66, 9), (4.58, 17)]
        P = net([[H(-a, z, .041), H(0, z, .045), H(a, z, .041)] for z, a in rows])
        b.plate(P, us=[0, .5, 1], vs=linspace(0, 1, 7), t=.03, mat=BR, tmat=BR, bevel=.005, smooth=20)
        for z in (5.33, 5.13, 4.93, 4.76, 4.62):
            rivet(b, aim(H(0, z, .043), H(0, z, .2)), .013, "gold")
        # eyes: two angry slits in a dark recess
        for s in (-1,) if broken else (1, -1):
            P = wrap(H, (s * 14, s * 44), [(0, 5.137), (1, 5.166)], [(0, 5.121), (1, 5.152)], -.030)
            b.plate(P, us=5, vs=2, t=.01, mat="glow_red", bevel=0, back=False, flip=s < 0)
        # back of the head: shell, neck lames
        plate(b, wrap(H, (100, 260), 5.19, [(0, 4.72), (.5, 4.66), (1, 4.72)], .004), us=[0, .18, .36, .5, .64, .82, 1], vs=[0, .35, .7, 1], t=.030, trim=.026,
              rivets=[(.06, .15), (.06, .85), (.94, .15), (.94, .85), (.28, .9), (.72, .9)], r=.013)
        N_ = body_surf([(4.40, 4.40, .345, .30, .335, 0, .0), (4.72, 4.72, .276, .26, .272, 0, .0)], n=2.6)
        for i, (z0, z1) in enumerate(((4.740, 4.610), (4.640, 4.500))):
            plate(b, wrap(N_, (104 - 4 * i, 256 + 4 * i), z0, [(0, z1 + .03), (.5, z1), (1, z1 + .03)], .004 - .004 * i), us=[0, .25, .5, .75, 1], vs=2, t=.022,
                  trim=.022, sides="BLR", rivets=[(.05, .5), (.95, .5)], r=.012)
        # hinge discs carry the face plate
        for s in (1, -1):
            b.hub(T(s * .318, .012, 5.165) @ R("Y", 90), .062, .06, mat=GN, ring=BR, bolts=5, segs=14)
        if broken:      # machinery behind the missing cheek
            for z0, z1, o in ((4.60, 4.66, -.046), (5.02, 5.085, -.040)):
                band(b, H, z0, z1, o, mat=GN, n=8, angles=(4, 96), lip=.006, bevel=0)
            b.plate(wrap(H, (70, 98), 5.02, 4.66, -.040), us=3, vs=2, t=.02, mat=GN, bevel=.004, smooth=30)
            for i in range(4):
                z = 4.70 + i * .085
                b.tube([H(a, z, -.045) for a in (18, 34, 50, 66)], .016, segs=5, mat=(BR, "copper")[i % 2])
            b.piston(H(70, 4.62, -.04), H(60, 5.06, -.03), r=.020, segs=8)
            with b.at(aim(H(40, 5.14, -.05), H(40, 5.14, .2))):
                b.lathe([(.064, 0), (.064, .05), (.052, .058), (.046, .030), (.020, .022), (0, .026)], segs=14, mats=[GN, BR, DK, DK, "glow_red"], caps=(False, False), smooth=30)
        crown(b, broken)


# ------------------------------------------------------------------ torso
def chest_surf():
    return body_surf([
        (3.20, 3.20, .50, .40, .38), (3.42, 3.42, .62, .50, .44), (3.72, 3.72, .78, .60, .50), (4.02, 4.02, .88, .66, .54),
        (4.26, 4.26, .88, .62, .54), (4.46, 4.46, .74, .48, .48), (4.62, 4.62, .46, .32, .36)], n=2.9)


def waist_surf():
    return body_surf([(2.94, 2.94, .465, .380, .34), (3.10, 3.10, .455, .385, .33), (3.28, 3.28, .495, .415, .35), (3.46, 3.46, .580, .470, .39)], n=2.7)


def hip_surf():
    return body_surf([(2.40, 2.40, .14, .18, .18), (2.60, 2.60, .34, .30, .30), (2.80, 2.80, .46, .36, .35), (3.00, 3.00, .50, .40, .38),
                      (3.12, 3.12, .46, .37, .35)], n=2.8)


def breast_net(C):
    """Left breastplate: beaten round, highest beside the crystal."""
    return facets(C, [[(3, 4.50, .030), (22, 4.535, .040), (48, 4.52, .030), (82, 4.38, .016)],
                      [(3, 4.28, .075), (22, 4.30, .075), (48, 4.30, .070), (86, 4.20, .030)],
                      [(3, 3.98, .125), (22, 3.97, .105), (50, 3.97, .085), (89, 3.97, .030)],
                      [(3, 3.60, .070), (22, 3.68, .060), (52, 3.79, .045), (89, 3.84, .020)]])


def breast_layers(b, C, dents=()):
    """Second layer on the breastplate: reinforcing plate with its dents."""
    pos = FR.on(breast_net(C), 1, 1)

    def over(u, v):
        x = .40 + .575 * u
        y = lerp(.055, .3333, v * 2) if v < .5 else lerp(.3333, .60 - .13 * u + .10 * max(0, 1 - u * 3), v * 2 - 1)
        return pos(x, 1 - y, .040)
    plate(b, over, us=[0, .11, .22, .34, .464, .60, .73, .87, 1], vs=[0, .12, .25, .37, .5, .62, .75, .87, 1], t=.040, trim=.030, smooth=30, back=False, dents=dents,
          rivets=[(.10, .12), (.464, .10), (.90, .12), (.10, .86), (.90, .84), (.464, .88)], r=.017)



def crystal(b, c, w, h, broken=False):
    """Red core crystal in a heavy brass diamond, clamped by four claws."""
    with b.at(T(*c) @ R("X", 90)):
        b.gem(w, h, .10, mat="crystal_red", frame=BR, fw=.075, fd=.070)
        q = math.hypot(w, h)
        for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            p = V((sx * (w / 2 + .055), sy * (h / 2 + .075), .045))
            a = math.degrees(math.atan2(-sx, sy))
            with b.at(T(*p) @ R("Z", a)):
                b.box((.075, .13, .05), mat="gold", bevel=.010, taper=(.55, .7))
                with b.at(T(0, -.07, .020) @ R("X", -24)):
                    b.box((.034, .10, .030), mat="gold", bevel=.006, taper=(.7, .7))
        for sx in (-1, 1):       # engraved nicks along the frame
            for sy in (-1, 1):
                for t in (.30, .5, .70):
                    p = V((sx * (w / 2 + .045) * t, sy * (h / 2 + .062) * (1 - t), .058))
                    rivet(b, T(*p), .011, "gold")


def torso(b, broken=False):
    C, W_, Hp = chest_surf(), waist_surf(), hip_surf()
    with b.bone("spine_upper"):
        # dark core body; open in front for the furnace when the plate is torn
        def inner(a, z):
            aa = (a + 180) % 360 - 180
            o = -.055
            if broken and -80 < aa < 15 and 3.5 < z < 4.5:
                o = -.40
            return C(a, z, o)
        with b.hidden():
            b.loft([[inner(a, z) for a in range(0, 360, 15)] for z in (3.24, 3.42, 3.60, 3.78, 4.02, 4.26, 4.42, 4.56)], mat=DK)
        for s in two(b):
            # shoulder yoke, its pistons and the collar bone
            b.cyl((.50, .02, 4.20), (.90, .02, 4.20), .19, segs=16, mat=DK, bevel=.01)
            b.cyl((.80, .02, 4.20), (.86, .02, 4.20), .225, segs=18, mat=GN, bevel=.012)
            b.piston((.48, -.30, 3.98), (.86, -.17, 4.12), r=.042, segs=10)
            b.piston((.48, .34, 3.98), (.86, .18, 4.12), r=.042, segs=10)
            # mail in the arm hole
            mail(b, lambda u, v, o: C(lerp(76, 134, u), lerp(4.22, 3.36, v), -.022 + o), 9, 11)
            if not (broken and s < 0):
                plate(b, breast_net(C), us=[0, .17, .3333, .5, .6667, .84, 1], vs=[0, .17, .3333, .5, .6667, .84, 1], t=.045, trim=.040, smooth=18, back=False,
                      rivets=[(.16, .10), (.50, .09), (.86, .12), (.90, .40), (.90, .66), (.62, .90), (.86, .90)], r=.020)
                bp = FR.on(breast_net(C), .86, .78)
                for q0, q1, k in (((.10, .68), (.27, .50), 1),) if s > 0 else (((.20, .21), (.56, .13), 2), ((.12, .62), (.24, .72), 3)):
                    scar(b, bp, q0, q1, seed=k)
                breast_layers(b, C, [(.60, .34, .19, .050), (.95, 1.0, .20, -.030)] if s > 0 else [(.30, .66, .17, .045), (.78, .20, .14, .034)])
            # back plate
            P = facets(C, [[(118, 4.42, .012), (145, 4.52, .020), (176, 4.56, .022)], [(122, 4.10, .016), (147, 4.16, .040), (176, 4.20, .050)],
                           [(118, 3.78, .012), (147, 3.74, .030), (176, 3.72, .040)], [(122, 3.52, .006), (150, 3.42, .014), (176, 3.36, .016)]])
            plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .17, .3333, .5, .6667, .84, 1], t=.040, trim=.034, smooth=20, back=False,
                  rivets=[(.10, .1), (.5, .08), (.10, .5), (.10, .9), (.5, .92)], r=.018)
            # shoulder slope between collar and pauldron
            P = net([[(.34, -.30, 4.66), (.37, .02, 4.72), (.33, .30, 4.68)], [(.54, -.36, 4.60), (.58, .02, 4.66), (.53, .36, 4.61)],
                     [(.72, -.34, 4.46), (.78, .02, 4.50), (.72, .34, 4.46)]], smooth=True)
            plate(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.030, smooth=20, rivets=[(.1, .5), (.9, .5)])
        # the breast and back plates are buckled together over the mail, exhausts of the furnace behind the collar
        for s in two(b):
            for z in (3.60, 3.86):
                if broken and s < 0 and z > 3.7:
                    continue
                strap_around(b, C, z, 80, 127, .046, n=6, w=.034, buckle=2)
            m = aim((.25, .44, 4.52), (.31, .66, 5.02))
            with b.at(m):
                b.lathe([(.085, -.06), (.085, .05), (.098, .06), (.098, .10), (.074, .12), (.074, .33), (.090, .345), (.094, .40), (.078, .405), (.062, .36), (.050, .20)], segs=12,
                        mats=[GN, BR, BR, BR, "copper", GN, GN, GN, DK, DK], caps=(False, True), smooth=36)
        # keel strap and plackart: fluted belly plate, pointed up between the breast halves
        keel = net([[C(-4, z, o), C(0, z, o + .030), C(4, z, o)] for z, o in ((4.53, .03), (4.30, .078), (3.98, .128), (3.76, .098), (3.585, .078))])
        if not broken:
            b.plate(keel, us=[0, .5, 1], vs=linspace(0, 1, 5), t=.03, mat=IR, tmat=IR, bevel=.004, smooth=16)
        flute = [-78, -58, -47, -36, -25, -13, 0, 13, 25, 36, 47, 58, 78]
        offs = [-.01, .014, -.012, .026, -.008, .034, .010, .034, -.008, .026, -.012, .014, -.01]
        P = net([[C(a, 3.74 - .0016 * abs(a) + .10 * max(0, 1 - abs(a) / 26), o * .5 - .014) for a, o in zip(flute, offs)],
                 [C(a, 3.52, o + .004) for a, o in zip(flute, offs)],
                 [C(a, 3.30 + .0010 * abs(a), o + .016) for a, o in zip(flute, offs)]])
        plate(b, P, us=linspace(0, 1, 13), vs=[0, .5, 1], t=.034, smooth=14, back=False, rivets=[(.04, .30), (.04, .80), (.96, .30), (.96, .80)])
        # gorget: two lames and a high collar, open in front of the chin
        K = body_surf([(4.40, 4.40, .60, .53, .47, 0, .0), (4.56, 4.56, .455, .44, .40, 0, .0), (4.70, 4.70, .395, .405, .375, 0, .01), (4.94, 4.94, .385, .40, .385, 0, .02)], n=2.4)
        plate(b, wrap(K, (-62, 62), [(0, 4.60), (.5, 4.55), (1, 4.60)], [(0, 4.47), (.3, 4.42), (.5, 4.33), (.7, 4.42), (1, 4.47)], .034), us=[0, .15, .3, .5, .7, .85, 1],
              vs=[0, .5, 1], smooth=20, rivets=[(.08, .5), (.3, .55), (.7, .55), (.92, .5)])
        plate(b, wrap(K, (-58, 58), [(0, 4.70), (.5, 4.60), (1, 4.70)], [(0, 4.55), (.5, 4.49), (1, 4.55)], .006), us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.03, smooth=20)
        plate(b, wrap(K, (46, 314), [(0, 4.74), (.12, 4.80), (.30, 4.90), (.5, 4.93), (.70, 4.90), (.88, 4.80), (1, 4.74)], 4.53, .012),
              us=[0, .12, .21, .30, .40, .5, .60, .70, .79, .88, 1], vs=[0, .5, 1], t=.034, sides="TLR", smooth=20,
              rivets=[(.06, .5), (.21, .5), (.40, .45), (.60, .45), (.79, .5), (.94, .5)])
        # cloak rail with rings, and two exhaust stacks between the shoulder blades
        b.tube(bezier([(-.66, .50, 4.50), (-.30, .615, 4.545), (.30, .615, 4.545), (.66, .50, 4.50)], 4), .030, segs=8, mat=BR)
        for i in range(7):
            x = lerp(-.56, .56, i / 6)
            y = .612 - .20 * max(0, abs(x) - .25) ** 1.4
            with b.at(T(x, y, 4.535) @ R("Y", 90)):
                b.lathe([(.034, -.026), (.050, -.020), (.050, .020), (.034, .026)], segs=8, mat=GN, caps=(False, False))
        for s in two(b):
            with b.at(aim((.60, .46, 4.50), (.66, .62, 4.54))):
                b.lathe([(.085, 0), (.095, .03), (.095, .05), (.070, .065), (.050, .05), (.030, .07), (0, .08)], segs=14, mat=BR, caps=(False, False))
        if broken:
            chest_wound(b, C)
        else:
            crystal(b, C(0, 4.01, .135), .27, .46)
    # ---- abdomen
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, z, -.03) for a in range(0, 360, 20)] for z in (2.96, 3.10, 3.28, 3.44)], mat="rubber")
        for i, (z0, z1) in enumerate(((3.42, 3.28), (3.31, 3.19), (3.21, 3.11))):
            plate(b, wrap(W_, (-58, 58), [(0, z0), (.5, z0 - .03), (1, z0)], [(0, z1), (.5, z1 - .045), (1, z1)], lambda u, v, i=i: .012 + .026 * v + .020 * max(0, 1 - abs(u - .5) * 5)),
                  us=[0, .2, .4, .5, .6, .8, 1], vs=2, t=.026, trim=.022, sides="B", mat=IR if i % 2 == 0 else GN, smooth=16, back=False, rivets=[(.05, .45), (.95, .45)], r=.014)
        for s in two(b):
            mail(b, lambda u, v, o: W_(lerp(56, 128, u), lerp(3.44, 3.00, v), -.012 + o), 9, 7)
            b.piston((.43, -.235, 3.06), (.56, -.27, 3.44), r=.040, segs=10)
            b.piston((.43, .24, 3.06), (.54, .27, 3.44), r=.036, segs=10)
            hose(b, [(.24, .30, 2.98), (.34, .38, 3.18), (.30, .38, 3.42)], .034, ribs=.10, n=4)
        for i in range(4):
            with b.at(T(0, .35 + .02 * abs(i - 1.3), 3.02 + i * .125)):
                b.box((.17, .11, .095), mat=GN, bevel=.014, taper=(.8, .7))
    # ---- hips
    with b.bone("pelvis"):
        with b.hidden():
            b.loft([[Hp(a, z, -.03) for a in range(0, 360, 18)] for z in (2.42, 2.60, 2.80, 3.00, 3.10)], mat=DK)
        for s in two(b):
            b.cyl((.26, 0, 2.77), (.42, 0, 2.77), .175, segs=14, mat=GN, bevel=.010)
        # leather belt with plaques, a chain of office below it
        band(b, Hp, 2.985, 3.125, .040, mat="leather", n=24, lip=.007)
        for s in two(b):
            for a in (26, 50, 74, 100, 128, 156):
                m = aim(Hp(a, 3.055, .044), Hp(a, 3.055, .2), up=(0, 0, 1))
                with b.at(m):
                    b.box((.105, .125, .022), mat=BR, bevel=.006, taper=(.86, .86))
                    with b.at(T(0, 0, .012)):
                        b.box((.056, .074, .020), mat=IR, bevel=.005, taper=(.7, .7))
        # buckle
        with b.at(aim(Hp(0, 3.05, .042), Hp(0, 3.05, .3), up=(0, 0, 1))):
            o = [(.15 * math.cos(TAU * i / 8 + TAU / 16), .125 * math.sin(TAU * i / 8 + TAU / 16)) for i in range(8)]
            b.prism(o, .045, mat=BR, bevel=.010, taper=.90)
            with b.at(T(0, 0, .045)):
                b.prism([(x * .66, y * .66) for x, y in o], .012, mat=IR, bevel=.004, taper=.9)
                E.stamp(b, E.fleur_de_lis(), T(0, .004, .012), .125, .010, mat="gold", bevel=.0016)
        # fauld: two flared hoops
        F = body_surf([(3.02, 3.02, .515, .420, .400), (2.80, 2.80, .665, .545, .490), (2.58, 2.58, .800, .630, .560)], n=2.8)
        for i, (z0, z1) in enumerate(((3.00, 2.82), (2.86, 2.66))):
            for s in two(b):
                plate(b, wrap(F, (1.2, 90), z0, [(0, z1 - .03), (.5, z1 + .01), (1, z1 + .02)], -.012 * i + .006), us=[0, .25, .5, .75, 1], vs=2, t=.030, sides="B", smooth=18,
                      rivets=[(.10, .55), (.5, .6), (.9, .55)])
                plate(b, wrap(F, (93, 178), z0, [(0, z1 + .02), (1, z1 - .02)], -.012 * i + .006), us=[0, .25, .5, .75, 1], vs=2, t=.030, sides="B", smooth=18,
                      rivets=[(.1, .55), (.9, .55)])
        # tabard plate with a cross, mail behind it
        mail(b, lambda u, v, o: V((lerp(-.30, .30, u) * (1 + .15 * v), -.30 - .10 * v - o, lerp(2.70, 1.98, v))), 11, 10)
        tab = net([[(-.150, -.520, 2.76), (0, -.565, 2.76), (.150, -.520, 2.76)], [(-.190, -.610, 2.30), (0, -.665, 2.30), (.190, -.610, 2.30)],
                   [(-.215, -.620, 1.96), (0, -.680, 1.96), (.215, -.620, 1.96)], [(-.085, -.610, 1.79), (0, -.650, 1.72), (.085, -.610, 1.79)]])
        plate(b, tab, us=[0, .25, .5, .75, 1], vs=[0, .17, .3333, .5, .6667, .85, 1], t=.034, smooth=18, sides="LRB", dents=[(.0, .62, .18, -.02), (.75, .25, .2, .018)])
        tp = FR.on(tab, .40, 1.0)

        lily(b, lambda x, y, h: tp(.20 + x * .92, .47 + y, h), .44, .026)
        # rear skirt under the cloak
        rear = net([[(.24, .47, 2.76), (0, .52, 2.76), (-.24, .47, 2.76)], [(.31, .52, 2.38), (0, .58, 2.38), (-.31, .52, 2.38)], [(.20, .54, 2.06), (0, .59, 1.96), (-.20, .54, 2.06)]])
        plate(b, rear, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], smooth=18, rivets=[(.1, .1), (.9, .1), (.5, .5)])


def chest_wound(b, C):
    """Right breastplate burst open from inside: rolled tongues of sheet steel, firebox, cut pipes."""
    with b.at(MIRROR):
        W, H = .86, .78
        pos = FR.on(breast_net(C), W, H)
        o = [(0, 0), (W * .52, 0), (W, 0), (W, H * .5), (W, H), (W * .52, H), (0, H), (0, H * .5)]
        c = (.345, .415)
        hole, near, bent = FR.petals(pos, c, n=8, r1=.272, r0=.11, seed=12, rho=.080)
        far = [q for q in FR.grid(o, .11, .11, .4, holes=[hole]) if all(math.hypot(q[0] - s[0], q[1] - s[1]) > .045 for s in near)]
        FR.sheet(b, bent, o, [hole], pts=near + far, t=.032, wall=GN, bevel=.003, smooth=40)
        FR.border(b, bent, o, .034, .012)
        for x, y in ((.14, .71), (.43, .72), (.77, .70), (.79, .40), (.78, .10), (.50, .06)):
            rivet(b, aim(bent(x, y, 0), bent(x, y, .2)), .020)
    # firebox: dark ribbed drum with a cracked wall, the fire only shows through narrow gaps
    with b.at(T(-.30, -.33, 3.98)):
        b.lathe([(.06, -.34), (.15, -.30), (.185, -.25), (.170, -.235), (.170, .215), (.185, .23), (.150, .28), (.06, .33)], segs=16, mat=GN, caps=(True, True), smooth=36)
        b.lathe([(.172, -.03), (.190, -.022), (.190, .022), (.172, .03)], segs=16, mat=BR, caps=(False, False))
        for i in range(10):
            with b.at(R("Z", 36 * i + 8), T(.171, 0, 0)):
                with b.at(T(.008, 0, .0)):
                    b.box((.020, .022, .43), mat=DK, bevel=0)
                for z, h in ((-.13, .15), (.125, .13)):
                    with b.at(R("X", 0), T(0, .054, z)):
                        b.box((.006, .016, h), mat="heat", bevel=0)
    for i, (z, m) in enumerate(((3.66, GN), (4.30, "copper"), (4.37, DK))):
        b.tube(bezier([(-.02, -.40, z), (-.30, -.50, z + .02), (-.60, -.30, z + .05)], 5), .026, segs=7, mat=m)
    b.piston((-.56, -.36, 3.66), (-.52, -.40, 4.24), r=.036, segs=8)
    for q in ([(-.12, -.32, 3.64), (-.20, -.52, 3.70), (-.22, -.70, 3.60)], [(-.48, -.30, 4.32), (-.44, -.54, 4.24), (-.47, -.68, 4.08)]):
        hose(b, q, .026, ribs=.05)
        e = V(q[-1])
        with b.at(aim(e, e + (e - V(q[-2])))):
            b.lathe([(.028, -.01), (.036, .0), (.026, .012), (.012, .002), (0, .0)], segs=8, mats=[BR, BR, DK, DK], caps=(False, False))
    # the crystal is cracked and hangs in half of its frame
    with b.at(T(*C(0, 4.01, .135)) @ R("X", 90) @ R("Z", -9)):
        w, h = .27, .46
        zig = [(0, h / 2), (.03, .13), (-.02, .05), (.04, -.04), (-.005, -.12), (0, -h / 2)]
        rt = [(w / 2, 0)]
        for poly, m in (([*zig[::-1], ], ID),):
            o = FR.ccw(rt + poly)
            n = len(o)
            b.add([(x, y, 0) for x, y in o] + [(x * .42 + .01, y * .42, .10) for x, y in o],
                  [list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], "crystal_red", smooth=5)
        fr = [(0, h / 2 + .13), (w / 2 + .075, 0), (0, -h / 2 - .12)]
        inn = [(0, h / 2), (w / 2, 0), (0, -h / 2)]
        rings = [[V((*p, -.06)), V((*p, .03)), V((*(V(p).lerp(V(q), .5)), .07)), V((*q, .02)), V((*q, -.02))] for p, q in zip(fr, inn)]
        b.loft(rings, mat=BR, closed=False, caps=(False, False), smooth=18, bevel=.006)


# ------------------------------------------------------------------ arms
def pauldron_surf():
    x, y = SHO.x + .05, SHO.y
    return body_surf([(0, 4.90, .03, .03, .03, x - .06, y), (.10, 4.885, .20, .23, .23, x - .05, y), (.30, 4.79, .40, .42, .42, x - .02, y), (.60, 4.58, .545, .55, .55, x, y),
                      (1.0, 4.30, .600, .59, .59, x, y), (1.4, 4.00, .600, .585, .585, x, y), (1.8, 3.74, .560, .55, .55, x, y)], n=2.35)


def pauldron(b, side):
    D = pauldron_surf()
    x, y = SHO.x, SHO.y
    b.cyl((x - .16, y, 4.50), (x - .16, y, 4.74), .10, segs=12, mat=GN, bevel=.010)
    with b.at(T(x - .05, y, 4.72)):
        b.box((.40, .22, .08), mat=DK, bevel=.015)
    with b.hidden():
        b.plate(wrap(D, (-20, 200), .12, 1.3, -.060), us=9, vs=4, t=.012, mat=DK, bevel=0)
    # dome in two halves, parted by a riveted ridge
    blows = {"L": [(.25, .62, .13, .070), (.66, .40, .12, .050), (.95, 1.0, .09, -.040)], "R": [(.45, .62, .13, .075), (.74, .50, .11, .050), (.06, 1.0, .08, -.045)]}
    bot = [(0, .78), (.14, .92), (.32, 1.04), (.5, 1.14), (.68, 1.04), (.86, .92), (1, .78)]
    plate(b, wrap(D, ((-70, -32), (250, 212)), .05, bot), us=linspace(0, 1, 17), vs=[0, .14, .28, .42, .56, .70, .84, 1], t=.046,
          trim=.040, rise=.014, bevel=.005, smooth=65, back=False, dents=blows[side], sides="LRB", rivets=[(u, .87) for u in (.07, .19, .32, .42, .58, .68, .81, .93)] + [(.05, .6), (.95, .6)], r=.021)
    rings = []
    for s, w in ((.06, .5), (.14, .8), (.24, 1), (.40, 1), (.58, 1), (.76, 1), (.94, .9), (1.10, .25)):
        p, o = D(90, s, .008), D(90, s, .040)
        rings.append([p + V((0, .048 * w, 0)), p.lerp(o, .8) + V((0, .030 * w, 0)), o, p.lerp(o, .8) + V((0, -.030 * w, 0)), p + V((0, -.048 * w, 0))])
    b.loft(rings, mat=BR, closed=False, caps=(False, False), smooth=16)
    for s in (.24, .50, .76):
        rivet(b, aim(D(90, s, .036), D(90, s, .3)), .018, "gold")
    with b.at(T(*D(0, 0)) @ T(0, 0, -.035)):
        b.lathe([(.175, 0), (.190, .025), (.175, .045), (.120, .052), (.110, .075), (.075, .105), (.035, .125), (.030, .150), (0, .235)], segs=14, smooth=36, caps=(False, False),
                mats=[BR, BR, BR, IR, IR, IR, BR, "steel"])
        for k in range(7):
            a = TAU * k / 7
            rivet(b, T(.148 * math.cos(a), .148 * math.sin(a), .048), .014, "gold")
    # lily on the front face
    Q = wrap(D, (0, 70), .30, .96)
    q = FR.on(Q, .66, .46)

    lily(b, lambda x_, y_, h: q(.25 + x_, .235 + y_, h), .34, .026)
    if side == "R":
        dome = FR.on(wrap(D, (100, 200), .30, .96), .95, .46)
        scar(b, dome, (.12, .40), (.50, .16), seed=4, w=.009)
    scar(b, lambda x_, y_, h: q(x_, y_, h), (.50, .40) if side == "L" else (.06, .42), (.62, .12) if side == "L" else (.02, .16), seed=5)
    # standing neck guard
    N_ = body_surf([(0, 4.52, .46, .46, .46, x + .05, y), (1, 5.02, .47, .40, .40, x + .05, y)], n=2.3)
    plate(b, wrap(N_, (322, 218), [(0, .46), (.2, .78), (.5, 1.0), (.8, .78), (1, .46)], .06), us=[0, .1, .2, .35, .5, .65, .8, .9, 1], vs=[0, .5, 1], t=.036, flip=True,
          sides="TLR", smooth=20, rivets=[(.2, .5), (.5, .4), (.8, .5)], r=.018)
    # three lames
    for i, (s0, s1, o) in enumerate(((.98, 1.34, -.022), (1.24, 1.60, -.040), (1.50, 1.84, -.058))):
        a = -12 + 9 * i
        plate(b, wrap(D, (a, 180 - a), s0, [(0, s1 - .12), (.25, s1 - .02), (.5, s1 + .08), (.75, s1 - .02), (1, s1 - .12)], lambda u, v, o=o: o + .038 * v),
              us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .5, 1], t=.034, sides="BLR", smooth=36,
              rivets=[(.07, .60), (.30, .70), (.70, .70), (.93, .60)], r=.018)


def finger(b, pts, w, t, side, name):
    """Three links over two bones: dark core, pin at every joint, curved iron shell on the back of the finger."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        p, q = V(p), V(q)
        L = (q - p).length
        k = 1 - .08 * i
        last = i == len(pts) - 2
        with b.bone(f"{name}_{min(i + 1, 2)}.{side}"), b.at(aim(p, q, up=(0, 1, 0))):
            with b.at(T(t * .06, 0, L * .50)):
                b.box((t * .80 * k, w * .80 * k, L * (.84 if not last else 1.0)), mat=DK, bevel=.007, taper=(.86, .90))
            b.cyl((0, -w * k * .53, 0), (0, w * k * .53, 0), t * .46 * k, segs=10, mat=GN, bevel=0)
            # shell: half tube over the back, flared where it covers the joint
            A = linspace(82, -82, 6)
            rows = [(-.16 * L, 1.12), (.10 * L, 1.10), (.16 * L, 1.0), (.78 * L, .92)] + ([(1.02 * L, .74), (1.16 * L, .26)] if last else [])
            rings = [[V((-math.cos(math.radians(a)) * t * .60 * k * s, math.sin(math.radians(a)) * w * .58 * k * s, z)) for a in A] for z, s in rows]
            b.loft(rings, mat=IR, closed=False, caps=(False, False), smooth=40)
            inn = [[V((x.x + .012 * (x.x < -.01), x.y * .86, x.z)) for x in r] for r in rings]
            b.loft(inn[::-1], mat=DK, closed=False, caps=(False, False), smooth=40)
            for r0, r1, o in ((rings[0], inn[0], 1), (rings[-1], inn[-1], -1)):
                b.loft([r1, r0][::o], mat=GN, closed=False, caps=(False, False), smooth=20)


def hand(b, side):
    """Gauntlet closed around a handle along Y at GRIP; drawn as a left hand."""
    with b.bone(f"hand.{side}"), b.at(S(HK)):
        for i in range(3):       # bellows that close the cuff
            z = .050 - .032 * i
            b.lathe([(.120, z - .032), (.168 - .010 * i, z - .018), (.168 - .010 * i, z - .010), (.120, z)], segs=14, mat="rubber", caps=(False, i == 0))
        with b.at(T(.030, 0, -.135)):
            b.box((.115, .300, .170), mat=DK, bevel=.018, taper=(.9, .84))
        with b.at(T(-.040, .005, -.145)):
            b.box((.070, .240, .165), mat="leather", bevel=.018, taper=(1, .85))
        for i, (z0, z1, w, x0) in enumerate(((-.025, -.120, .150, .096), (-.105, -.212, .168, .104))):
            P = net([[(x0 - .030, -w * .96, z0), (x0 + .006, -w * .58, z0), (x0 + .012, 0, z0 - .004), (x0 + .006, w * .58, z0), (x0 - .030, w * .96, z0)],
                     [(x0 - .032, -w * 1.06, z1), (x0 + .010, -w * .62, z1 - .008), (x0 + .016, 0, z1 - .016), (x0 + .010, w * .62, z1 - .008), (x0 - .032, w * 1.06, z1)]])
            plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, trim=.015, rise=.006, bevel=.003, sides="BLR", rivets=[(.16, .4), (.84, .4)], r=.010)
        for y in FINGERS.values():     # knuckle studs
            with b.at(aim((.096, y / HK, -.222), (.175, y / HK, -.236))):
                b.lathe([(.038, -.01), (.038, .010), (.026, .024), (0, .040)], segs=8, mat=GN, caps=(False, False), smooth=40)
    for n, y in FINGERS.items():
        finger(b, [(a, y, c) for a, c in FPTS], .092, .068, side, n)
    finger(b, THUMB, .090, .074, side, "thumb")


def arm(side):
    def fn(b):
        with b.at(ID if side == "L" else MIRROR):
            with b.bone(f"shoulder.{side}"):
                pauldron(b, side)
            with b.bone(f"upper_arm.{side}"), b.at(UA):
                b.lathe([(0, -.25), (.13, -.21), (.215, -.11), (.235, 0), (.215, .11), (.12, .21), (0, .24)], segs=16, mat=DK, caps=(False, False))
                b.cyl((0, 0, -.10), (0, 0, -UL + .06), .125, .110, segs=14, mat=DK)
                for z in (-.24, -.30, -.36):
                    with b.at(T(0, 0, z)):
                        b.lathe([(.128, -.020), (.155, -.010), (.155, .010), (.128, .020)], segs=14, mat="rubber", caps=(False, False))
                U = body_surf([(-.26, -.26, .185, .195, .200), (-.50, -.50, .208, .220, .222), (-.80, -.80, .182, .188, .194)], n=3.0)
                plate(b, wrap(U, (14, 178), [(0, -.34), (1, -.34)], [(0, -.70), (.35, -.76), (.6, -.82), (1, -.70)]), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], smooth=18, back=False,
                      rivets=[(.10, .3), (.10, .84), (.90, .3), (.90, .84), (.5, .86)])
                plate(b, wrap(U, (194, 346), [(0, -.44), (1, -.44)], [(0, -.68), (.5, -.72), (1, -.68)], -.018), us=[0, .33, .66, 1], vs=[0, .5, 1], t=.028, mat=GN, smooth=18, back=False)
                for s in (-1, 1):
                    b.piston((s * .085, -.155, -.56), (s * .085, -.150, -UL + .03), r=.038, segs=10)
                    with b.at(T(s * .138, 0, -UL + .09)):
                        b.box((.042, .17, .30), mat=GN, bevel=.012, taper=(1, .8))
                hose(b, [(-.07, .16, -.52), (-.13, .235, -.76), (-.05, .20, -1.02)], .030, ribs=.05)
                hose(b, [(.05, .17, -.50), (.08, .245, -.78), (.05, .20, -1.04)], .024, ribs=0, mat="copper")
            with b.bone(f"forearm.{side}"), b.at(FA):
                forearm(b)
            with b.at(HAND[side]):
                hand(b, side)
    return fn


def forearm(b):
    b.hub(R("Y", 90), .150, .40, mat=DK, ring=BR, bolts=6, segs=18)
    b.cyl((0, 0, 0), (0, 0, -FL + .04), .120, .100, segs=14, mat=DK)
    F = body_surf([(.06, .06, .180, .190, .210), (-.12, -.12, .220, .225, .240), (-.40, -.40, .245, .250, .255), (-.62, -.62, .275, .280, .280), (-.80, -.80, .245, .250, .248)], n=3.2)
    # elbow cop with fan
    cop = net([[(.215, .02, .16), (.16, .17, .22), (0, .235, .25), (-.16, .17, .22), (-.215, .02, .16)],
               [(.262, -.06, .02), (.215, .235, .03), (0, .355, .05), (-.215, .235, .03), (-.262, -.06, .02)],
               [(.235, .0, -.16), (.18, .225, -.17), (0, .290, -.20), (-.18, .225, -.17), (-.235, .0, -.16)]], smooth=True)
    plate(b, cop, us=linspace(0, 1, 9), vs=[0, .25, .5, .75, 1], smooth=16, rivets=[(.10, .5), (.90, .5), (.5, .22)])
    fan = net([[(.285, .20, .21), (.330, .02, .25), (.285, -.15, .17)], [(.300, .25, .02), (.372, .02, .02), (.300, -.21, .01)], [(.280, .17, -.16), (.330, .01, -.24), (.280, -.14, -.15)]], smooth=True)
    plate(b, fan, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.032, flip=True, smooth=14, rivets=[(.5, .5)], r=.030)
    # vambrace: outer shell with a keel, inner shell, lames at the wrist
    plate(b, wrap(F, (4, 184), [(0, -.16), (.5, -.22), (1, -.16)], [(0, -.585), (.5, -.60), (1, -.585)], lambda u, v: .006 + .026 * max(0, 1 - abs(u - .48) * 4)),
          us=[0, .14, .3, .48, .66, .84, 1], vs=[0, .33, .66, 1], t=.038, smooth=18, back=False, rivets=[(.07, .14), (.07, .86), (.93, .14), (.93, .86), (.30, .86), (.68, .86)])
    plate(b, wrap(F, (190, 358), [(0, -.20), (.5, -.25), (1, -.20)], -.585, -.006), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.032, smooth=18, back=False,
          rivets=[(.08, .15), (.08, .85), (.92, .15), (.92, .85)])
    for z in (-.33, -.51):
        strap_around(b, F, z, 178, 366, .016, n=9, w=.030, buckle=6)
    band(b, F, -.605, -.685, .012, n=20)
    for k in range(8):
        rivet(b, aim(F(45 * k + 22, -.645, .012), F(45 * k + 22, -.645, .2)), .015, "gold")
    plate(b, wrap(F, (-6, 350), -.680, [(0, -.80), (.27, -.845), (.5, -.80), (.77, -.825), (1, -.80)], lambda u, v: -.012 + .040 * v), us=linspace(0, 1, 15), vs=2, t=.032,
          sides="B", smooth=18)
    for s in (-1, 1):
        b.piston((s * .09, -.20, -.10), (s * .09, -.19, -.30), r=.030, segs=8)


# ------------------------------------------------------------------ legs
def leg(side):
    def fn(b):
        with b.at(ID if side == "L" else MIRROR):
            with b.bone(f"thigh.{side}"):
                tassets(b, side)
                with b.at(TH):
                    thigh(b)
            with b.bone(f"shin.{side}"), b.at(SN):
                shin(b, side)
            with b.at(FT):
                foot(b, side)
    return fn


def tassets(b, side):
    """Hip plates; each hangs on two buckled straps that come out from under the fauld."""
    Q = body_surf([(2.92, 2.92, .25, .30, .30, .33, 0), (2.68, 2.68, .330, .430, .38, .345, 0), (2.44, 2.44, .490, .550, .49, .37, 0), (1.94, 1.94, .575, .60, .54, .41, 0)], n=2.8)
    L = side == "L"
    plate(b, wrap(Q, (-16, 50), 2.80, [(0, 2.12), (.22, 2.02), (.5, 1.93), (.78, 2.02), (1, 2.16)], lambda u, v: .004 + .020 * max(0, 1 - abs(u - .5) * 3) - .075 * max(0, 1 - v * 4.5)),
          us=[0, .17, .33, .5, .67, .83, 1], vs=[0, .20, .36, .52, .68, .84, 1], t=.040, trim=.036, smooth=30, sides="LRB", rivets=[(.15, .82), (.85, .82)], r=.020,
          dents=[(.70, .55, .16, .034), (.02, .95, .16, -.030)] if L else [(.30, .62, .17, .038), (.72, .36, .12, .022), (1.0, .98, .18, -.045)])
    plate(b, wrap(Q, (44, 112), 2.80, [(0, 2.20), (.5, 2.02), (1, 2.20)], lambda u, v: .034 - .085 * max(0, 1 - v * 4.2)), us=[0, .25, .5, .75, 1], vs=[0, .25, .45, .65, .83, 1], t=.040, trim=.036, smooth=30, sides="LRB",
          rivets=[(.15, .80), (.85, .80)], r=.020, dents=[(.55, .62, .17, .032)] if L else [(.35, .75, .16, .030), (.95, .95, .2, -.03)])
    plate(b, wrap(Q, (108, 160), 2.80, [(0, 2.26), (.5, 2.14), (1, 2.24)], lambda u, v: .010 - .060 * max(0, 1 - v * 4.5)), us=[0, .33, .66, 1], vs=[0, .22, .6, 1], t=.036, trim=.034, smooth=18, sides="LRB", rivets=[(.15, .8), (.85, .8)])
    tq = FR.on(wrap(Q, (-16, 50), 2.50, 2.10, .024), .70, .40)
    scar(b, tq, (.20, .30) if L else (.52, .33), (.44, .12) if L else (.30, .08), seed=6, w=.0085)
    for a, o in ((-4, .012), (37, .012), (62, .040), (94, .040)):
        zs = (2.72, 2.64, 2.56, 2.48, 2.41)
        P = [Q(a, z, o + .010 * max(0, 1 - abs(i - 1))) for i, z in enumerate(zs)]
        strap(b, P, [Q(a, z, o + .1) - Q(a, z, o) for z in zs], w=.040, buckle=2)


def thigh(b):
    b.lathe([(0, -.20), (.13, -.16), (.185, -.07), (.190, .01), (.14, .12), (0, .17)], segs=14, mat=DK, caps=(False, False))
    b.cyl((0, 0, -.10), (0, 0, -TL + .08), .165, .140, segs=14, mat=DK)
    Q = body_surf([(-.20, -.20, .265, .270, .265), (-.50, -.50, .300, .310, .290), (-.85, -.85, .268, .285, .265), (-1.02, -1.02, .262, .280, .260)], n=3.1)
    plate(b, wrap(Q, (-82, 100), -.36, [(0, -.90), (.25, -.96), (.45, -1.00), (.72, -.96), (1, -.92)], lambda u, v: .008 + .026 * max(0, 1 - abs(u - .45) * 3.2)),
          us=[0, .14, .30, .45, .60, .80, 1], vs=[0, .33, .66, 1], t=.042, smooth=18, back=False, rivets=[(.09, .86), (.91, .86), (.25, .88), (.66, .88)], r=.019)
    plate(b, wrap(Q, (106, 272), -.44, [(0, -.90), (.5, -.94), (1, -.90)], -.012), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.036, smooth=18, rivets=[(.1, .85), (.9, .85)])
    mail(b, lambda u, v, o: Q(lerp(70, 290, u), lerp(-.90, -1.08, v), -.045 + o), 16, 3)
    strap_around(b, Q, -.80, 92, 282, .016, n=9, w=.034, buckle=1)
    for s in (-1, 1):
        b.piston((s * .125, -.190, -.86), (s * .125, -.170, -TL + .05), r=.044, segs=10)
        with b.at(T(s * .172, 0, -TL + .10)):
            b.box((.052, .22, .36), mat=GN, bevel=.014, taper=(1, .8))
    hose(b, [(.03, .20, -.84), (.05, .29, -1.06), (.02, .24, -1.34)], .038, ribs=.06)


def shin(b, side):
    b.hub(R("Y", 90), .185, .50, mat=DK, ring=BR, bolts=8, segs=20)
    b.cyl((0, 0, 0), (0, 0, -SL + .04), .145, .110, segs=14, mat=DK)
    # poleyn: pointed knee with a diamond boss and a fan on the outside
    kn = net([[(-.175, -.165, .25), (-.10, -.235, .285), (0, -.285, .235), (.10, -.235, .285), (.175, -.165, .25)],
              [(-.265, -.110, .06), (-.150, -.310, .08), (0, -.385, .07), (.150, -.310, .08), (.265, -.110, .06)],
              [(-.258, -.120, -.10), (-.145, -.305, -.13), (0, -.400, -.14), (.145, -.305, -.13), (.258, -.120, -.10)],
              [(-.170, -.200, -.26), (-.085, -.270, -.37), (0, -.315, -.47), (.085, -.270, -.37), (.170, -.200, -.26)]], smooth=True)
    plate(b, kn, us=linspace(0, 1, 9), vs=[0, .17, .3333, .5, .6667, .84, 1], t=.042, trim=.034, smooth=22, bevel=.005, rivets=[(.10, .18), (.90, .18), (.14, .80), (.86, .80)], r=.019)
    with b.at(aim((0, -.392, -.03), (0, -.60, -.02), up=(0, 0, 1))):
        b.gem(.11, .18, .040, mat=IR, frame=BR, fw=.024, fd=.024)
    fan = net([[(.290, .18, .19), (.345, -.01, .27), (.290, -.17, .18)], [(.305, .25, .0), (.400, .0, .0), (.305, -.22, .0)], [(.290, .16, -.19), (.345, -.02, -.28), (.290, -.16, -.18)]], smooth=True)
    plate(b, fan, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.034, flip=True, smooth=14, rivets=[(.5, .5)], r=.034)
    N_ = body_surf([(-.08, -.08, .215, .215, .235), (-.40, -.40, .240, .240, .300), (-.75, -.75, .205, .210, .235), (-.95, -.95, .190, .200, .195), (-1.14, -1.14, .225, .250, .225)], n=3.1)
    plate(b, wrap(N_, (-84, 84), [(0, -.20), (.5, -.28), (1, -.20)], -.855, lambda u, v: .010 + .050 * max(0, 1 - abs(u - .5) * 3) * (1 - .4 * v)),
          us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .17, .34, .5, .66, .83, 1], t=.040, smooth=20, back=False, dents=[(.66, .45, .12, .030)] if side == "L" else [(.38, .70, .12, .034)], rivets=[(.08, .30), (.92, .30), (.08, .88), (.92, .88)], r=.018)
    for z in (-.34, -.70):                # straps close the greave around the calf, hinges sit on the inside
        strap_around(b, N_, z, 78, 250, .024, n=8, w=.032, buckle=1)
        c = N_(271, z, .020)
        b.cyl(c + V((0, 0, -.060)), c + V((0, 0, .060)), .026, segs=8, mat=GN, bevel=0)
    plate(b, wrap(N_, (90, 270), [(0, -.20), (.25, -.15), (.5, -.13), (.75, -.15), (1, -.20)], -.855, .004), us=[0, .14, .32, .5, .68, .86, 1], vs=[0, .33, .66, 1], t=.036, smooth=18, back=False,
          rivets=[(.07, .15), (.07, .85), (.93, .15), (.93, .85), (.5, .85)])
    band(b, N_, -.850, -.945, .020, n=20)
    for k in range(8):
        rivet(b, aim(N_(45 * k + 22, -.897, .020), N_(45 * k + 22, -.897, .2)), .017, "gold")
    for i, (z0, z1, o) in enumerate(((-.935, -1.05, .0), (-1.03, -1.17, .006))):
        plate(b, wrap(N_, (-132, 132), z0, [(0, z1 + .04), (.5, z1 - .02), (1, z1 + .04)], lambda u, v, o=o: o + .026 * v), us=linspace(0, 1, 9), vs=2, t=.030, sides="BLR", smooth=18,
              rivets=[(.06, .5), (.94, .5)], r=.015)


def foot(b, side):
    """Angular sabaton with a long point, origin under the ankle on the ground."""
    fb, tb = f"foot.{side}", f"toe.{side}"
    W, yh, yt, yb = .245, TOE[1], -.86, .30
    with b.bone(fb):
        sole = [(-W * .78, yb), (W * .78, yb), (W, yb * .3), (W * 1.04, yh), (-W * 1.04, yh), (-W, yb * .3)]
        b.prism(sole, .075, mat=DK, bevel=.012, side_mat="rubber")
        with b.at(T(0, 0, .075)):
            b.prism([(x * .93, y * .95) for x, y in sole], .035, mat=GN, bevel=.008)
        b.cyl((-W * .86, 0, .46), (W * .86, 0, .46), .095, segs=14, mat=GN, bevel=.010)
        b.cyl((-W * .96, 0, .46), (W * .96, 0, .46), .050, segs=10, mat=BR, bevel=.008)
        with b.at(T(0, .01, .27)):
            b.box((W * 1.3, .30, .36), mat=DK, bevel=.025, taper=(.72, .62))
        for s in (-1, 1):
            b.piston((s * W * .66, .20, .13), (s * W * .52, .09, .46), r=.030, segs=8)

        def arch(y0, y1, w0, w1, h0, h1, dip=.06, ridge=.035, zb=.085):
            def P(u, v):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** 2.6 + abs(c) ** 2.6) ** (-1 / 2.6)
                w, h = lerp(w0, w1, v), lerp(h0, h1, v)
                k = max(0, 1 - abs(u - .5) * 4)
                return V((w * s * q, lerp(y0, y1, v) - dip * abs(c) ** 1.5 * v, zb + (h - zb) * c * q + ridge * k))
            return P
        us = [0, .12, .30, .5, .70, .88, 1]
        for y0, y1, h0, h1, o in ((.06, -.16, .47, .40, .026), (-.13, -.31, .42, .33, .014), (-.28, -.44, .345, .270, .003)):
            plate(b, arch(y0, y1, W * 1.02 + o, W * 1.05 + o, h0 + o, h1 + o), us=us, vs=2, t=.030, sides="B", trim=.030, smooth=18, rivets=[(.10, .5), (.90, .5)], r=.015)
        hs = body_surf([(0, .09, W * 1.02, .1, yb * 1.08), (1, .30, W * .96, .1, yb * .98), (2, .50, W * .80, .1, yb * .76)], n=3.0)
        plate(b, wrap(hs, (94, 266), [(0, 1.3), (.5, 2), (1, 1.3)], 0), us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.032, trim=.030, sides="TLR", smooth=18, rivets=[(.10, .6), (.90, .6)], r=.015)
    with b.bone(tb):
        o = [(W * 1.04, yh), (W * 1.0, lerp(yh, yt, .42)), (W * .50, lerp(yh, yt, .86)), (0, yt - .03), (-W * .50, lerp(yh, yt, .86)), (-W * 1.0, lerp(yh, yt, .42)), (-W * 1.04, yh)]
        b.prism(o, .075, mat=DK, bevel=.012, side_mat="rubber")
        b.cyl((-W * .95, yh, .115), (W * .95, yh, .115), .045, segs=8, mat=GN)

        def cap(u, v):
            a = math.radians(lerp(-90, 90, u))
            s, c = math.sin(a), math.cos(a)
            q = (abs(s) ** 2.4 + abs(c) ** 2.4) ** (-1 / 2.4)
            w = W * (1.07 * max(0, 1 - v ** 2.2) ** .72 + .015)
            h = lerp(.275, .125, v ** 1.35)
            return V((w * s * q, lerp(yh + .02, yt, v) - .02 * abs(c) * v, .07 + (h - .07) * c * q + .035 * max(0, 1 - abs(u - .5) * 4) * (1 - v * .8)))
        plate(b, cap, us=us, vs=[0, .25, .5, .75, .92, 1], t=.030, trim=.030, sides="TB", smooth=18, rivets=[(.12, .28), (.88, .28)], r=.015)


# ------------------------------------------------------------------ cloak
def cloak(b):
    """Dark ragged cloak on the rail, torn hem with slits and holes."""
    NU, NV = 44, 12
    r = random.Random(11)
    path = smooth_fn([(0, .585, 4.545, .60), (.10, .71, 4.16, .66), (.30, .80, 3.40, .84), (.60, .93, 2.25, 1.06), (.85, 1.00, 1.35, 1.20), (1, 1.05, .80, 1.26)])

    def pos(x, y, h=0.0):
        u, v = x / NU, max(0, min(1, -y / NV))
        yy, z, w = path(v)
        c = (u - .5) * 2
        fold = math.sin(u * 8.5 * math.pi + .8 * math.sin(v * 2.5)) + .35 * math.sin(u * 19 * math.pi + 1.3)
        amp = .020 + .095 * v ** .8
        hem = -.10 * math.sin(u * 5.1 + .6) * v ** 3
        return V((-c * w, yy - .17 * c * c * (1 - .45 * v) + fold * amp + h, z + hem + .04 * c * c * (1 - v)))
    top = [(NU * i / 22, 0) for i in range(23)]
    left = [(NU + .5 * r.uniform(-1, .2), -NV * i / 10) for i in range(1, 9)]
    rite = [(.5 * r.uniform(-.2, 1), -NV * i / 10) for i in range(8, 0, -1)]
    hem = []
    x = NU - .2
    deep = {5: 4.6, 11: 2.4, 16: 5.4, 23: 3.0, 28: 4.2}
    i = 0
    while x > .8:
        d = r.uniform(.0, .9)
        hem.append((x, -NV + d))
        w = r.uniform(.5, 1.3)
        if i in deep:
            hem += [(x - .45, -NV + deep[i] * .55), (x - .60, -NV + deep[i]), (x - .85, -NV + deep[i] * .5)]
            x -= 1.0
        x -= w
        i += 1
    hem.append((.3, -NV + .9))
    o = top + left + hem + rite
    holes = []
    for cx, cy, w, h in ((11.5, -8.4, 1.5, .55), (30.5, -9.2, 2.2, .40), (35.5, -6.7, .9, .50)):
        holes.append([(cx + x * w * r.uniform(.7, 1.3), cy + y * h * r.uniform(.7, 1.3)) for x, y in
                      ((-1, .1), (-.55, -.5), (-.1, -.35), (.2, -1), (.6, -.5), (1, -.2), (.7, .4), (.25, .3), (-.1, .9), (-.5, .45))])
    pts = [p for p in ((i * 1.0, -j * 1.0) for i in range(1, NU) for j in range(1, NV)) if FR.inside(p, FR.ccw(o)) and FR.dist(p, o) > .42
           and all(not FR.inside(p, h) and FR.dist(p, h) > .35 for h in holes)]
    with b.bone("cape_1"):
        FR.sheet(b, pos, o, holes, pts=pts, t=.016, mat="cloth_dark", wall="cloth_dark", back_mat="cloth_dark", bevel=0, smooth=80)


# ------------------------------------------------------------------ mace
def mace(b):
    """Flanged mace: grip centre at the origin of the socket, head along the bone."""
    with b.at(MIRROR @ HAND["R"] @ T(*GRIP) @ R("X", 90)), b.bone("socket_weapon_R"):
        b.lathe([(0, -.86), (.05, -.84), (.085, -.77), (.085, -.72), (.052, -.66), (.060, -.63), (.060, -.60), (.044, -.58)], segs=12, mat=BR, caps=(False, False))
        b.lathe([(.046, -.58), (.046, -.34)], segs=10, mat=DK, caps=(False, False))
        b.lathe([(.052, -.34), (.060, -.10), (.060, .10), (.052, .34)], segs=12, mat="leather", caps=(False, False))
        for i in range(8):
            with b.at(T(0, 0, -.29 + i * .083) @ R("X", 9)):
                b.lathe([(.056, -.012), (.0655, 0), (.056, .012)], segs=10, mat="leather", caps=(False, False))
        for z in (-.36, .36, 1.02, 1.56):
            b.lathe([(.046, z - .05), (.074, z - .032), (.074, z - .014), (.062, z), (.074, z + .014), (.074, z + .032), (.046, z + .05)], segs=12, mat=BR, caps=(False, False))
        b.lathe([(.047, .38), (.047, 1.60), (.075, 1.72)], segs=10, mat=DK, caps=(False, False))
        for z0 in (.44, 1.08):            # spiral inlay on the shaft
            for q in (0, math.pi):
                L = .50 if z0 < 1 else .42
                b.tube([(.047 * math.cos(q + 7 * t), .047 * math.sin(q + 7 * t), z0 + L * t) for t in linspace(0, 1, 15)], .0095, segs=4, mat=BR, caps=(False, False))
        # head: core with glowing slots, eight winged flanges between two collars
        b.lathe([(.075, 1.70), (.150, 1.76), (.165, 1.80), (.165, 1.84), (.120, 1.87)], segs=16, mat=BR, caps=(False, False))
        b.lathe([(.120, 1.86), (.150, 1.92), (.150, 2.34), (.120, 2.40)], segs=16, mat=DK, caps=(False, False))
        b.lathe([(.120, 2.39), (.170, 2.42), (.170, 2.46), (.130, 2.51), (.075, 2.54), (.082, 2.57), (.060, 2.60), (.040, 2.72), (0, 2.90)], segs=12, caps=(False, False),
                mats=[BR, BR, BR, BR, BR, BR, "steel", "steel"])
        for i in range(8):
            with b.at(R("Z", 45 * i)):
                with b.at(R("X", 90)):
                    prof = [(.11, 1.83), (.20, 1.83), (.215, 1.90), (.285, 1.985), (.365, 2.05), (.455, 2.15), (.365, 2.205), (.300, 2.275), (.225, 2.35), (.205, 2.42), (.11, 2.42)]
                    mid = [(x * .90 + .005, lerp(y, 2.13, .09)) for x, y in prof]
                    n = len(prof)
                    vs = [(x, y, 0) for x, y in prof] + [(x, y, z) for z in (.020, -.020) for x, y in mid]
                    fs = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n - 1)] + [[(k + 1) % n, k, 2 * n + k, 2 * n + (k + 1) % n] for k in range(n - 1)]
                    mats = [GN] * len(fs) + [GN, GN]
                    fs += [list(range(n, 2 * n)), list(range(2 * n, 3 * n))[::-1]]
                    b.add(vs, fs, mats, smooth=12)
                    for z in (.020, -.020):
                        rivet(b, T(.235, 2.13, z) @ R("X", 0 if z > 0 else 180), .024)
            with b.at(R("Z", 45 * i + 22.5), T(.148, 0, 2.13)):
                for y in (-.034, .034):
                    with b.at(T(.002, y, 0)):
                        b.box((.022, .044, .30), mat=GN, bevel=.004)
                with b.at(T(-.001, 0, 0)):
                    b.box((.006, .016, .22), mat="heat", bevel=0)


# ------------------------------------------------------------------ shield
SW = .82
_o = FR.ccw([(-.52, -1.74), (.52, -1.74), (SW, -1.34), (SW, 1.26), (.66, 1.58), (.24, 1.60), (0, 1.68), (-.24, 1.60), (-.66, 1.58), (-SW, 1.26), (-SW, -1.34)])
OUT = [(lerp(p[0], q[0], k / n), lerp(p[1], q[1], k / n)) for p, q in zip(_o, _o[1:] + _o[:1]) for n in [max(1, round(math.hypot(q[0] - p[0], q[1] - p[1]) / .29))] for k in range(n)]
# blows that bend the whole shield: x, y, radius, depth
BLOWS = [(.78, 1.52, .30, .085), (-.84, .30, .17, .040), (-.27, 1.00, .15, .030), (.40, -.42, .17, .034), (-.42, -1.12, .16, .028), (.30, -1.78, .26, .050), (.84, -.55, .14, .030)]
NODE = dict(T=(-.12, 1.64), L1=(-SW, .62), L2=(-SW, -.66), R1=(SW, .26), R2=(SW, -1.02), B=(.10, -1.74),
            J1=(-.13, .46), J2=(.27, .10), J3=(-.33, -.52), J4=(.38, -.74), J5=(.06, -.86))
CRACKS = {k: FR.jag(NODE[k[0]], NODE[k[1]], .105, .024, 31 + i) for i, k in enumerate(
    (("J1", "T"), ("J1", "L1"), ("J1", "J2"), ("J2", "R1"), ("J1", "J3"), ("J3", "L2"), ("J3", "J5"), ("J5", "J4"), ("J4", "J2"), ("J4", "R2"), ("J5", "B")))}


def _arc(p, q):
    """Outline points from node p counter-clockwise to node q, p included, q not."""
    def at(n):
        x = NODE[n]
        i = min(range(len(OUT)), key=lambda k: FR.seg_dist(x, OUT[k], OUT[(k + 1) % len(OUT)]))
        return i
    i, j = at(p), at(q)
    out = [NODE[p]]
    k = i
    while k != j:
        k = (k + 1) % len(OUT)
        out.append(OUT[k])
    return out


def _way(*nodes):
    """Crack points along the nodes, first included, last not."""
    out = []
    for p, q in zip(nodes, nodes[1:]):
        out += CRACKS[(p, q)][:-1] if (p, q) in CRACKS else CRACKS[(q, p)][::-1][:-1]
    return out


FRAG = [_arc("T", "L1") + _way("L1", "J1", "T"), _arc("R1", "T") + _way("T", "J1", "J2", "R1"), _arc("L1", "L2") + _way("L2", "J3", "J1", "L1"),
        _way("J1", "J3", "J5", "J4", "J2", "J1"), _arc("R2", "R1") + _way("R1", "J2", "J4", "R2"), _arc("L2", "B") + _way("B", "J5", "J3", "L2"),
        _arc("B", "R2") + _way("R2", "J4", "J5", "B")]


def shield_pos(x, y, h=0.0):
    """Shield frame: curved like a tower shield; cracks run crooked through the thickness."""
    k = min(1, max(0, -h / SH_T))
    if k > 0:
        m = min(1, FR.dist((x, y), OUT) / .14)
        dx, dy = FR.hash2(x, y, "back" if k >= 1 else round(h, 3))
        x, y = x + dx * .026 * k * m, y + dy * .026 * k * m
    n = V((.44 * x, .06 * y, 1)).normalized()
    z = sum(d * math.exp(-((x - a) ** 2 + (y - c) ** 2) / r ** 2) for a, c, r, d in BLOWS)
    return V((x, y, -.22 * x * x - .03 * y * y - z)) + n * h


def frag_centre(i):
    f = FRAG[i]
    a = FR.area(f)
    cx = cy = 0
    for p, q in zip(f, f[1:] + f[:1]):
        k = p[0] * q[1] - q[0] * p[1]
        cx, cy = cx + (p[0] + q[0]) * k, cy + (p[1] + q[1]) * k
    cx, cy = cx / (6 * a), cy / (6 * a)
    return V((cx, cy, -.22 * cx * cx - .03 * cy * cy - SH_T * .5))


_layers = {}


def layer(name, loops, region, lines=(), pts=()):
    """Triangulation of one relief layer, cut by the cracks and shared by all fragments."""
    if name not in _layers:
        P, F = FR.cdt(loops, list(CRACKS.values()) + list(lines), pts)
        F = [f for f in F if region(FR.centre(P, f))]
        own = [next((i for i, g in enumerate(FRAG) if FR.inside(FR.centre(P, f), g)), -1) for f in F]
        _layers[name] = P, F, own
    return _layers[name]


def ring_region(a, z):
    return lambda c: FR.inside(c, a) and not FR.inside(c, z)


GOUGES = [((-.44, 1.20), (-.02, .86), .0085), ((.35, .96), (.50, .58), .007), ((.20, -.27), (.54, -.14), .0075), ((-.52, -.30), (-.22, -.52), .008), ((-.50, .72), (-.37, .50), .006)]


PATCH = [(-.07, -1.36), (.30, -1.30), (.335, -1.07), (.31, -1.045), (-.085, -1.11)]


def shield(i):
    def fn(b):
        with b.bone(f"shield_{i + 1}"), b.at(SF):
            shield_fragment(b, i)
    return fn


def owner(x, y):
    return next((k for k, f in enumerate(FRAG) if FR.inside((x, y), f)), -1)


def shield_fragment(b, i):
    TT = SH_T

    def put(name, loops, region, top, base, mat, lines=(), pts=(), **kw):
        P, F, own = layer(name, loops, region, lines, pts)
        return FR.solid(b, shield_pos, P, F, lambda k, c: own[k] == i, top, base, mat, tone=random.Random(name).random(), **kw)
    # 1. slab: iron skin on oak boards, like a real pavise; sword cuts go through the paint into the skin
    gl, gm = [], {}
    for (p, q, w) in GOUGES:
        d = V((q[0] - p[0], q[1] - p[1])).normalized()
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        g = [p, (m[0] + d.y * w, m[1] - d.x * w), q, (m[0] - d.y * w, m[1] + d.x * w)]
        gl.append(g)
        for t in (.3, .5, .7):
            c = (lerp(p[0], q[0], t), lerp(p[1], q[1], t))
            gm[(round(c[0], 4), round(c[1], 4))] = .016
    A, CORE = FR.inset(OUT, .078), FR.inset(OUT, .250)
    put("slab", [OUT, CORE], lambda c: True, lambda x, y: 0, -TT, IR, rim=BR, cut=GN, bands=(-.022,), band_mats=(GN, "wood"), back="wood", cover=lambda c: FR.inside(c, CORE))
    # 2. heavy brass rim with chamfers
    a1, a2 = FR.inset(OUT, .010), FR.inset(OUT, .068)

    def rim_h(x, y):
        d = FR.dist((x, y), OUT)
        return .012 + .020 * min(1, d / .010) if d < .039 else .032 * min(1, max(0, .078 - d) / .010)
    put("rim", [OUT, a1, a2, A], ring_region(OUT, A), rim_h, 0, BR, rim=BR, cut="steel", edge=lambda c: not .012 < FR.dist(c, OUT) < .066, smooth=34)
    # 3. raised inner panel with a thin brass line around it
    o1, o2, o3 = FR.inset(OUT, .185), FR.inset(OUT, .197), FR.inset(OUT, .215)
    p1, p2 = o3, FR.inset(OUT, .240)
    put("line", [o1, o2, o3], ring_region(o1, o3), lambda x, y: .040 if FR.dist((x, y), o2) < .002 else .004, 0, BR, rim=BR, cut=BR, smooth=14)
    put("panel", [p1, p2] + gl, lambda c: FR.inside(c, p1),
        lambda x, y: gm.get((round(x, 4), round(y, 4)), .030 * min(1, FR.dist((x, y), p1) / .025) if FR.inside((x, y), p1) else 0), 0,
        lambda c: GN if any(FR.inside(c, g) for g in gl) else IR, cut=GN, pts=list(gm) + FR.grid(p2, .135, .18, .45, holes=gl), smooth=34)
    # 4. lily with carved ridges
    shapes, bar = lily_shapes()
    for name, o, ridge, h in shapes:
        o = FR.ccw(o)
        put(name, [o], lambda c, o=o: FR.inside(c, o), ridge_top(o, ridge, .044, .072 * h), .026, "filigree", lines=[ridge], rim="filigree", cut="brass", smooth=22)
    bar = FR.ccw(bar)
    bi = FR.inset(bar, .014)
    put("bar", [bar, bi], lambda c: FR.inside(c, bar), lambda x, y: .128 if FR.dist((x, y), bar) > .010 else .112, .026, "filigree", rim="filigree", cut="brass",
        edge=lambda c: FR.dist(c, bar) < .012, smooth=20)
    # 5. riveted iron strap across the lower half and an old repair patch
    for name, q, h in (("strap", [(-.545, -.875), (.545, -.875), (.545, -.775), (-.545, -.775)], .054), ("patch", PATCH, .056)):
        q = FR.ccw(q)
        qi = FR.inset(q, .008)
        put(name, [q, qi], lambda c, q=q: FR.inside(c, q), lambda x, y, q=q, h=h: h if FR.dist((x, y), q) > .005 else h - .007, .024, GN,
            pts=FR.grid(qi, .13, .10, .3), rim=GN, cut=GN, smooth=34)
    # 6. rivets and bolts, each on the fragment that carries it
    def stud(x, y, h, r, mat=BR):
        if owner(x, y) == i:
            p = shield_pos(x, y, h)
            rivet(b, aim(p, shield_pos(x, y, h + .2)), r, mat)
    mid = FR.inset(_o, .039)
    for p, q in zip(mid, mid[1:] + mid[:1]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, round(L / .29))
        for k in range(n):
            t = (k + .5) / n
            stud(lerp(p[0], q[0], t), lerp(p[1], q[1], t), .031, .021, "gold")
    for x, y in ((-.47, 1.20), (.47, 1.20), (-.50, .88), (.50, .88), (-.50, -.45), (.50, -.45), (-.40, -1.36), (.44, -1.38), (0, 1.30)):
        stud(x, y, .029, .022)
    for x in (-.49, -.25, 0, .25, .49):
        stud(x, -.825, .053, .020, GN)
    for x, y in FR.inset(FR.ccw(PATCH), .040):
        stud(x, y, .055, .016, BR)
    # 7. back: frame of iron bars, riveted
    for k, (x0, y0, x1, y1, h) in enumerate(((-.50, -1.40, -.40, 1.38, .035), (.40, -1.40, .50, 1.38, .035), (-.70, .84, .70, .94, .050), (-.70, -1.10, .70, -1.00, .050))):
        bx = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        put(f"bar{k}", [bx], lambda c, bx=bx: FR.inside(c, bx), lambda x, y, h=h: -TT - h, -TT, GN, rim=GN, cut="steel", side=-1)
    for x in (-.45, .45):
        for y in (-1.05, .89, -.3, .3):
            if owner(x, y) == i:
                p = shield_pos(x, y, -TT - (.05 if abs(y) > .5 else .035))
                rivet(b, aim(p, p + (p - shield_pos(x, y, 0)).normalized()), .026)
    straps(b, i)


def straps(b, i):
    """Handle bar and forearm loop on the back, placed where the left arm is."""
    inv = SF.inverted()
    g = inv @ HAND["L"] @ GRIP
    if owner(g.x, g.y) == i:
        b.cyl((g.x - .20, g.y, g.z), (g.x + .20, g.y, g.z), .046, segs=12, mat="leather")
        for s in (-1, 1):
            x = g.x + s * .21
            e = shield_pos(x, g.y, -SH_T + .01)
            b.cyl((x - .018, g.y, g.z), (x + .018, g.y, g.z), .062, segs=10, mat=BR, bevel=.006)
            b.loft([[V((x + dx * .022, g.y + dy * w, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((g.z - .05, .045), (e.z - .05, .060), (e.z, .11))], mat=GN, bevel=.006)
    M = inv @ FA
    c = M @ V((0, 0, -.36))
    if owner(c.x, c.y) == i:
        # strap around the vambrace, riveted to two arms
        ring = []
        for k in range(17):
            a = TAU * k / 16
            s, co = math.sin(a), math.cos(a)
            q = (abs(s) ** 3 + abs(co) ** 3) ** (-1 / 3)
            ring.append([M @ V((rr * s * q, -rr * co * q, -.36 + dz)) for rr, dz in ((.300, .055), (.322, .055), (.322, -.055), (.300, -.055))])
        b.loft(ring, mat="leather", closed=True, caps=(False, False), smooth=30)
        for s in (-1, 1):
            p = V((c.x + s * .31, c.y, c.z))
            e = shield_pos(p.x, c.y, -SH_T + .01)
            b.loft([[V((p.x + dx * .020, c.y + dy * w, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((p.z - .04, .05), (e.z - .05, .055), (e.z, .11))], mat=GN, bevel=.006)
            bolt(b, T(p.x + s * .020, p.y, p.z) @ R("Y", 90 * s), .034, .022, BR)


# ------------------------------------------------------------------ shards (ITM-SHARDS)
def shard(i):
    """Light version of a fragment in the axes of its bone: Blender (x, y, z) = (-right, -up, out)."""
    def fn(b):
        M = T(*frag_centre(i)) @ Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        with b.at(M.inverted()):
            A = FR.inset(_o, .078)
            shapes, _ = lily_shapes()
            small = [FR.ccw(o[::4]) for n, o, _, _ in shapes if n in ("centre", "side", "sidem")]
            crack = list(CRACKS.values())
            P, F = FR.cdt([_o, FR.inset(_o, .078)] + small, crack, [q for q in FR.grid(_o, .36, .36, .3) if all(not FR.inside(q, s) and FR.dist(q, s) > .08 for s in small)])
            own = [next((k for k, g in enumerate(FRAG) if FR.inside(FR.centre(P, f), g)), -1) for f in F]

            def mat(c):
                if not FR.inside(c, A):
                    return BR
                return "filigree" if any(FR.inside(c, o) for o in small) else IR
            FR.solid(b, shield_pos, P, F, lambda k, c: own[k] == i, lambda x, y: .030, -SH_T, mat, rim=BR, cut=GN, bands=(-.004,), band_mats=(GN, "wood"), back="wood")
    return fn


# ------------------------------------------------------------------ armour debris (CIN-SHATTER)
def ripped(w, h, seed, n, straight, cracks):
    """Outline of a torn-off piece of plate: [(point, tongue number or None on a factory edge)].

    Sides listed in `straight` (B, R, T, L) keep their factory edge. Cracks run in from the torn sides; the
    metal between two cracks is one tongue that bends as a whole.
    """
    r = random.Random(seed)
    lim = {"B": (1, -1), "T": (1, 1), "L": (0, -1), "R": (0, 1)}
    o = []
    for k in range(n):
        a = TAU * (k + r.uniform(-.3, .3)) / n
        s, c = math.sin(a), math.cos(a)
        q = (abs(s) ** 4 + abs(c) ** 4) ** -.25 * (1 - .24 * r.random())
        pt = [c * q * w / 2, s * q * h / 2]
        for side in straight:
            i, g = lim[side]
            e = (w, h)[i] / 2 * .86
            if pt[i] * g > e * .70:
                pt[i] = g * e
        o.append(tuple(pt))
    o = FR.ccw(o)

    def factory(p_, q_):
        return any(abs(p_[lim[s][0]] - q_[lim[s][0]]) < 1e-6 and abs(abs(p_[lim[s][0]]) - (w, h)[lim[s][0]] / 2 * .86) < 1e-6 for s in straight)
    out, tongue = [], 0
    torn_sides = [k for k in range(len(o)) if not factory(o[k], o[(k + 1) % len(o)])]
    split = set(r.sample(torn_sides, min(cracks, len(torn_sides))))
    for k in range(len(o)):
        p_, q_ = o[k], o[(k + 1) % len(o)]
        if k not in torn_sides:
            out.append((p_, None))
            continue
        L = math.hypot(q_[0] - p_[0], q_[1] - p_[1])
        way = FR.jag(p_, q_, max(.05, min(w, h) / 6), .05 * min(w, h) * min(1, L), seed * 31 + k)[:-1]
        if k in split:
            i = max(1, len(way) // 2)
            m = way[i] if i < len(way) else ((p_[0] + q_[0]) / 2, (p_[1] + q_[1]) / 2)
            dp = r.uniform(.45, .68)
            tip = (m[0] * (1 - dp) + r.uniform(-.06, .06) * w, m[1] * (1 - dp) + r.uniform(-.06, .06) * h)
            gx, gy = (q_[0] - p_[0]) / L * .018 * (1 + w), (q_[1] - p_[1]) / L * .018 * (1 + w)
            out += [(x, tongue) for x in way[:i]] + [((m[0] - gx, m[1] - gy), tongue), (tip, -1)]
            tongue += 1
            out += [((m[0] + gx, m[1] + gy), tongue)] + [(x, tongue) for x in way[i + 1:]]
        else:
            out += [(x, tongue) for x in way]
    return out


def debris(w, h, seed, radius, t=.035, mat=IR, straight=(), rivets=2, n=9, cracks=2, roll=1.0):
    """Torn armour piece: curved plate, tongues of sheet steel rolled out along the tears, rest of the trim."""
    def fn(b):
        r = random.Random(seed * 7)
        rows = ripped(w, h, seed, n, straight, cracks)
        o = [q for q, _ in rows]
        N = len(o)
        tear = [(o[k], o[(k + 1) % N], rows[k][1] if rows[k][1] not in (None, -1) else rows[(k + 1) % N][1]) for k in range(N) if rows[k][1] is not None and rows[k][1] != -1
                and rows[(k + 1) % N][1] != -1]
        bow = [r.choice((-1, 1, 1, 1)) * r.uniform(.45, 1.25) * roll for _ in range(cracks + 2)]
        tw, reach, rho = r.uniform(-.30, .30), min(w, h) * .24, min(w, h) * .15

        def pos(x, y, z=0.0):
            a = x / radius
            q = V((math.sin(a) * (radius + z), y, math.cos(a) * (radius + z) - radius))
            return R("Y", math.degrees(tw * y / max(h, .3))) @ q

        def bent(x, y, z=0.0):
            best = min(tear, key=lambda s: FR.seg_dist((x, y), s[0], s[1]))
            d = FR.seg_dist((x, y), best[0], best[1])
            k = bow[best[2] % len(bow)] if best[2] is not None and best[2] >= 0 else 0
            if d >= reach or abs(k) < 1e-3:
                return pos(x, y, z)
            e = V((best[1][0] - best[0][0], best[1][1] - best[0][1])).normalized()
            out = V((e.y, -e.x))
            g = min(1.9, (reach - d) / rho * abs(k))
            rr = rho / abs(k)
            s = reach - d
            x0, y0 = x - out.x * s, y - out.y * s
            sgn = 1 if k > 0 else -1
            m = rr * math.sin(g) - sgn * z * math.sin(g)
            return pos(x0 + out.x * m, y0 + out.y * m, sgn * rr * (1 - math.cos(g)) + z * math.cos(g))
        FR.sheet(b, bent, o, step=max(w, h) / 5.5, t=t, mat=mat, wall=GN, back_mat=DK, bevel=0, smooth=42)
        for k in range(N):
            if rows[k][1] is not None:
                continue
            p_, q_ = o[k], o[(k + 1) % N]
            nx, ny = -(q_[1] - p_[1]), q_[0] - p_[0]
            L = math.hypot(nx, ny)
            nx, ny = nx / L, ny / L
            b_ = min(.045, .15 * min(w, h))
            rings = [[bent(lerp(p_[0], q_[0], c) + nx * d, lerp(p_[1], q_[1], c) + ny * d, z) for d, z in ((b_, -.002), (b_ * .8, .012), (b_ * .2, .012), (0, -.004))] for c in (0, .25, .5, .75, 1)]
            b.loft(rings, mat=BR, closed=False, caps=(False, False), smooth=40)
            if L > .16:
                x, y = (p_[0] + q_[0]) / 2 + nx * b_ * 1.9, (p_[1] + q_[1]) / 2 + ny * b_ * 1.9
                rivet(b, aim(bent(x, y), bent(x, y, .2)), .018)
        for _ in range(rivets):
            x, y = r.uniform(-.22, .22) * w, r.uniform(-.22, .22) * h
            rivet(b, aim(bent(x, y), bent(x, y, .2)), .020)
    return fn


def rivet_strip(L, w, seed, bend=1.0, mat=BR):
    """Trim strip ripped off, twisted, with its rivets."""
    def fn(b):
        r = random.Random(seed)
        pts = bezier([(0, 0, 0), (L * .3, r.uniform(-.1, .1) * L * bend, .10 * L * bend), (L * .62, r.uniform(-.12, .12) * L * bend, -.04 * L * bend), (L * .95, r.uniform(-.1, .1) * L, .16 * L * bend)], 4)
        N = len(pts) - 1
        rings = []
        fr = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, N)] - pts[max(i - 1, 0)]).normalized()
            a = math.radians(r.uniform(-4, 4) + 70 * bend * math.sin(2.2 * i / N))
            s = V((-d.y, d.x, 0)).normalized()
            u = d.cross(s)
            s, u = s * math.cos(a) + u * math.sin(a), u * math.cos(a) - s * math.sin(a)
            k = w * (1 if 0 < i < N else .35 + .4 * r.random())
            rings.append([p - s * k - u * .012, p + s * k - u * .012, p + s * k + u * .012, p - s * k + u * .012])
            fr.append((p, u))
        b.loft(rings, mat=mat, bevel=.004, smooth=24)
        for i in range(2, N, 3):
            p, u = fr[i]
            rivet(b, aim(p + u * .012, p + u), w * .42, "gold")
    return fn


def gear_piece(r0, teeth, arc, w, seed):
    """Broken section of a gear wheel with one spoke left."""
    def fn(b):
        rr = random.Random(seed)
        o = []
        n = teeth * 4
        for k in range(n + 1):
            a = math.radians(arc) * k / n
            q = r0 * (1.0 if k % 4 in (1, 2) else .84)
            o.append((q * math.cos(a), q * math.sin(a)))
        inn = [(r0 * (.66 + .04 * rr.uniform(-1, 1)) * math.cos(a), r0 * .66 * math.sin(a)) for a in linspace(math.radians(arc), 0, 7)]
        end = [(r0 * .78 * math.cos(math.radians(arc + 5)), r0 * .78 * math.sin(math.radians(arc + 5)))]
        b.prism(o + end + inn + [(r0 * .76 * math.cos(-.07), r0 * .76 * math.sin(-.07))], w, mat=GN, side_mat="steel", bevel=.005)
        a = math.radians(arc * .5)
        d = V((math.cos(a), math.sin(a), 0))
        s = V((-d.y, d.x, 0))
        b.loft([[d * q + s * k + V((0, 0, w * .2)), d * q - s * k + V((0, 0, w * .2)), d * q - s * k + V((0, 0, w * .8)), d * q + s * k + V((0, 0, w * .8))]
                for q, k in ((r0 * .72, .075 * r0), (r0 * .40, .060 * r0), (r0 * (.20 + .1 * rr.random()), .03 * r0))], mat=BR, bevel=.005)
    return fn


def crown_point(k, seed):
    def fn(b):
        fleuron(b, R("Z", 8 * seed), .47 * k, k, "gold")
        o = FR.jag((-.16 * k, -.02), (-.13 * k, -.15 * k), .05, .012, seed)[:-1] + FR.jag((-.13 * k, -.15 * k), (.15 * k, -.13 * k), .05, .014, seed + 1)[:-1] + [(.17 * k, -.02)]
        FR.sheet(b, lambda x, y, z=0: V((x, y, z - 1.4 * x * x + .012)), o, step=.08, t=.026, mat="gold", wall=GN, back_mat=BR, bevel=.003)
        rivet(b, T(0, -.075 * k, .012), .020, BR)
    return fn


def torn_hose(L, r, seed):
    def fn(b):
        q = random.Random(seed)
        pts = [(0, 0, 0), (L * .3, .16 * L, .10 * L), (L * .65, -.08 * L, .05 * L), (L, .10 * L * q.uniform(-1, 1), .20 * L)]
        b.hose(pts, r, segs=5, mat="rubber", ribs=L / 4, n=3)
        for p, d in ((V(pts[0]), V(pts[0]) - V(pts[1])), (V(pts[-1]), V(pts[-1]) - V(pts[-2]))):
            with b.at(aim(p, p + d)):
                b.lathe([(r * 1.1, -r), (r * 1.5, -r * .6), (r * 1.5, r * .6), (r * 1.1, r), (r * .5, r * .3)], segs=8, mat=BR, caps=(False, True))
    return fn


SHATTER = [
    debris(1.95, 1.25, 1, 1.05, .050, straight="B", n=10, cracks=3), debris(1.55, 1.00, 2, .80, .046, straight="L", n=10, cracks=3), debris(1.30, .90, 3, .70, .046, straight="BR", n=10),
    debris(1.05, .95, 4, .60, .042, straight="T", n=9, cracks=3), debris(.95, .62, 5, .55, .040, n=9, cracks=3), debris(.80, .70, 6, .48, .040, straight="R"),
    debris(.72, .40, 7, .50, .034, mat=GN), debris(.58, .48, 8, .42, .034, straight="B"), debris(.46, .32, 9, .40, .030, n=8),
    debris(.34, .26, 10, .35, .028, n=7, rivets=1, cracks=1), debris(.24, .18, 11, .30, .024, n=7, rivets=1, cracks=1),
    rivet_strip(1.70, .050, 1, .9), rivet_strip(1.05, .042, 2, 1.1), rivet_strip(.60, .036, 3, 1.3, GN),
    gear_piece(.55, 5, 105, .11, 1), gear_piece(.30, 4, 130, .07, 2),
    crown_point(1.0, 1), crown_point(1.5, 2), torn_hose(.85, .045, 1),
    debris(.60, 1.35, 12, .26, .038, straight="L", n=10, cracks=3),
]

# ------------------------------------------------------------------ assets
BONES = bone_table()
PARTS = {"torso": torso, "head": head, "arm_l": arm("L"), "arm_r": arm("R"), "leg_l": leg("L"), "leg_r": leg("R"), "cloak": cloak, "mace": mace}
PARTS.update({f"shield_{i + 1}": shield(i) for i in range(7)})
PARTS.update({"torso_broken": lambda b: torso(b, True), "head_broken": lambda b: head(b, True)})
SHIELD = {f"shield_{i + 1}" for i in range(7)}

ASSETS = {"iron_paladin": Asset(parts=PARTS, bones=BONES, soft={"cape": [f"cape_{i + 1}" for i in range(5)]}, budget=90000, size=(None, None, 6.0), tol=.02, ao=.55,
                                extra={"ao_apart": [SHIELD], "part_suffix": "_part"})}
ASSETS.update({f"shield_shard_{i + 1}": Asset(build=shard(i), budget=300) for i in range(7)})
ASSETS.update({f"shatter_{i + 1:02d}": Asset(build=f, budget=400, ao=.25) for i, f in enumerate(SHATTER)})

if os.environ.get("PALADIN_SHEET"):     # contact sheet of all loose pieces, only for looking at them
    def sheet_of(rows):
        def fn(b):
            for j, row in enumerate(rows):
                x = 0
                for w, f in row:
                    with b.at(T(x + w / 2, 0, 5.0 - 1.75 * j) @ R("X", 62) @ R("Z", 12 if w > .5 else 0)):
                        f(b)
                    x += w + .22
        return fn
    _w = [1.95, 1.55, 1.3, 1.05, .95, .8, .72, .58, .46, .34, .24, 1.7, 1.05, .6, .6, .35, .5, .7, .9, .6]
    _s = list(zip(_w, SHATTER))
    ASSETS = {"_sheet_shatter": Asset(build=sheet_of([_s[:6], _s[6:14], _s[14:]])), "_sheet_shards": Asset(build=sheet_of([[(1.0, shard(i)) for i in range(4)], [(1.0, shard(i)) for i in range(4, 7)]]))}
