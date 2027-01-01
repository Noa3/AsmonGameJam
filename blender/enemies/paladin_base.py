"""Iron Paladin: landmarks, frames and the small shapes that body, shield and debris share."""
import math
import random

from mathutils import Matrix, Vector as V

import fracture as FR
from aegis.geo import MIRROR, R, S, T, aim, bezier, lerp, linspace, net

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


def armour(b, P, us, vs, rivets=(), r=.018, rmat=GN, dents=(), weeps=(), edge=None, **kw):
    """Blackened plate of this 6 m machine: raised border of the same steel, worn bright at its chamfers.

    edge: other metal for the border (brass and steel only where the eye should go). weeps: rust runs (u, v, length)."""
    k = dict(mat=GN, t=.036, trim=.028, rise=.010, bevel=.0045, smooth=48, back=False)
    k.update(kw)
    k["tmat"] = edge or k["mat"]
    place = b.plate(dented(P, dents) if dents else P, us, vs, **k)
    for u, v in rivets:
        rivet(b, place(u, v), r, rmat)
    for u, v, L in weeps:
        weep(b, place, (P(u, 1) - P(u, 0)).length, u, v, L)
    return place


def weep(b, place, H, u, v, L, w=.011):
    """Rust run below a rivet: narrow film on the plate."""
    vs = []
    for t, k in ((0, .8), (.25, 1), (.7, .6), (1, .15)):
        m = place(u, min(.995, v + t * L / H), .0035)
        vs += [m @ V((-w * k, 0, 0)), m @ V((w * k, 0, 0))]
    b.add(vs, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(3)], "rust", smooth=60)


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


def ridge_top(o, ridge, h0, h):
    """Height function of a carved leaf: h0 at its outline, h0 + h on the ridge line."""
    dr = [max(1e-6, FR.dist(p, o)) for p in ridge]

    def top(x, y):
        k = min(range(len(ridge)), key=lambda q: math.hypot(x - ridge[q][0], y - ridge[q][1]))
        return h0 + h * min(1, FR.dist((x, y), o) / dr[k])
    return top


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
            b.loft(rings, mat=GN, closed=False, caps=(False, False), smooth=40)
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
            armour(b, P, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, trim=.015, rise=.006, bevel=.003, sides="BLR", rivets=[(.16, .4), (.84, .4)], r=.010)
        for y in FINGERS.values():     # knuckle studs
            with b.at(aim((.096, y / HK, -.222), (.175, y / HK, -.236))):
                b.lathe([(.038, -.01), (.038, .010), (.026, .024), (0, .040)], segs=8, mat=GN, caps=(False, False), smooth=40)
    for n, y in FINGERS.items():
        finger(b, [(a, y, c) for a, c in FPTS], .092, .068, side, n)
    finger(b, THUMB, .090, .074, side, "thumb")


def fleuron(b, m, h, k=1.0, mat=BR):
    """Crown point: a lance leaf between two leaves that roll outwards, tied by a band."""
    leaf(b, m, [(.034 * k, -.03), (.026 * k, .05), (.022 * k, h * .24), (.040 * k, h * .36), (.056 * k, h * .52), (.050 * k, h * .66), (.030 * k, h * .84), (.001, h)], .020, bend=.03, mat=mat)
    with b.at(m):
        for s in two(b):
            petal(b, [(.018 * k, h * .20), (.046 * k, h * .33), (.088 * k, h * .43), (.120 * k, h * .41), (.124 * k, h * .31), (.104 * k, h * .27)],
                  [.012 * k, .020 * k, .020 * k, .017 * k, .012 * k, .004], .013, mat)
        with b.at(T(0, h * .235, .004)):
            b.box((.074 * k, .032 * k, .050), mat=BR, bevel=.005)
