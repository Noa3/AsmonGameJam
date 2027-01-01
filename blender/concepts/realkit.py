"""Construction language of the rebuilt player mechs (study `realmech.py`): plates, castings, bearings, rams, doors, steps.

Rules behind the parts: a joint is a pin in a bearing with a thrust washer and a grease nipple, a drive is a ram between two
bolted clevises, a plate is a slab of real thickness that hangs on hinges or studs. Hardware that people touch (rungs .30 m
apart, rails 32 mm thick, three sizes of bolts, doors) keeps ONE size on all machines; only limbs and castings grow.
Blender axes: z up, the figure faces -Y, its left hand is +X.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from altkit import *  # noqa: E402,F403
from altkit import BR, DK, G, GN, IV, M, MIRROR, RED, RIG, RV, Build, Matrix, R, S, T, V, aim, bezier, body_surf, bpy, lerp, linspace, math, net, pl, wrap  # noqa: E402

ST, OX, RB, IR, OAK, LT, CP, OC, CR = "steel", "saddle", "rubber", "black_iron", "oak", "harness", "copper", "ochre", "crimson"
B1, B2, B3 = .011, .018, .030                 # bolt heads, half width over the flats: cover, structure, bearing cap
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


# ------------------------------------------------------------------ frames
def cols(x, n, o=(0, 0, 0)):
    """Matrix with local x along `x` and local z along `n`."""
    n = V(n).normalized()
    x = (V(x) - n * V(x).dot(n)).normalized()
    m = Matrix((x, n.cross(x), n)).transposed().to_4x4()
    m.translation = V(o)
    return m


def seg(p, q, side=X):
    """Limb space: origin in the upper joint, limb along -z, local x sideways, local y to the back."""
    p, q = V(p), V(q)
    z = (p - q).normalized()
    x = (V(side) - z * V(side).dot(z)).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = p
    return m


# ------------------------------------------------------------------ fasteners
def heads(b, ms, r=B1, mat=ST, dome=False):
    """Bolt heads (six-sided) or rivets (domes) at many matrices as one piece."""
    vs, fs = [], []
    n = 6
    rows = ((1, 0), (.78, .48)) if dome else ((1, -.2), (1, .62), (.84, .78))
    for m in ms:
        o = len(vs)
        for k, h in rows:
            vs += [m @ V((r * k * math.cos(math.tau * i / n), r * k * math.sin(math.tau * i / n), r * h)) for i in range(n)]
        for q in range(len(rows) - 1):
            fs += [[o + q * n + i, o + q * n + (i + 1) % n, o + (q + 1) * n + (i + 1) % n, o + (q + 1) * n + i] for i in range(n)]
        fs.append([o + (len(rows) - 1) * n + i for i in range(n)])
    if vs:
        b.add(vs, fs, mat, smooth=50 if dome else 20)


def circle_heads(b, m, rad, n, r=B2, mat=ST, a0=0.0):
    heads(b, [m @ R("Z", 360 * i / n + a0) @ T(rad, 0, 0) for i in range(n)], r, mat)


def nipple(b, m):
    """Grease nipple with its red dab: one on every pin."""
    with b.at(m):
        b.lathe([(.013, -.004), (.013, .010), (.006, .014), (.009, .024), (0, .030)], segs=6, mat=BR, caps=(False, False))


class Slab:
    """Armour plate of real thickness with its sampler; rows of rivets or bolts along the borders."""

    def __init__(s, b, P, us=5, vs=3, t=.02, mat=IV, out=None, back=GN, bevel=.003, smooth=40):
        p, e = P(.5, .5), .02
        n = (P(.5, .5 + e) - P(.5, .5 - e)).cross(P(.5 + e, .5) - P(.5 - e, .5))
        s.b, s.t = b, t
        s.place = b.plate(P, us=us, vs=vs, t=t, trim=0, mat=mat, back_mat=back, bevel=bevel, flip=n.dot(V(out)) < 0, back=True, inlay=False, smooth=smooth)
        s.w, s.h = b.pieces[-1]["plate_size"]

    def row(s, sides="TB", pitch=.10, r=.009, inset=.028, dome=True, mat=GN, ends=.03):
        ms = []
        for q in sides:
            L, W = (s.w, s.h) if q in "TB" else (s.h, s.w)
            n = max(2, int(round((L - 2 * ends) / pitch)) + 1)
            k = inset / W
            for c in linspace(ends / L, 1 - ends / L, n):
                u, v = {"T": (c, k), "B": (c, 1 - k), "L": (k, c), "R": (1 - k, c)}[q]
                ms.append(s.place(u, v))
        heads(s.b, ms, r, mat, dome)
        return s

    def wear(s, side="B", w=.022, t=.006, mat=BR, n=None):
        """Brass strip on a border that another plate or a limb rubs against."""
        L, W = (s.w, s.h) if side in "TB" else (s.h, s.w)
        k = w / W
        rings = []
        for c in linspace(0, 1, n or max(4, int(L / .05))):
            (u0, v0), (u1, v1) = {"T": ((c, k), (c, 0)), "B": ((c, 1 - k), (c, 1)), "L": ((k, c), (0, c)), "R": ((1 - k, c), (1, c))}[side]
            a, e = s.place(u0, v0), s.place(u1, v1)
            o = (e.translation - a.translation).normalized() * .004
            rings.append([a @ V((0, 0, .0005)), a @ V((0, 0, t)), e @ V((0, 0, t)) + o, e @ V((0, 0, -s.t)) + o])
        s.b.loft(rings, mat=mat, smooth=30)
        return s


# ------------------------------------------------------------------ plates, castings
def extrude(b, pts, o, x, n, z0, z1, mat=GN, bevel=.003):
    with b.at(cols(x, n, o) @ T(0, 0, z0)):
        b.prism(pts, z1 - z0, mat=mat, bevel=bevel)


def octa(b, rows, mat=GN, cut=.3, smooth=25, mats=None, bevel=0):
    """Casting along local z: rows (z, half width x, front y, back y[, x])."""
    rings = []
    for z, w, f, k, *o in rows:
        x, d = o[0] if o else 0, (k - f) * cut
        c = w * cut * 1.15
        rings.append([V(p) for p in ((x - w, f + d, z), (x - w + c, f, z), (x + w - c, f, z), (x + w, f + d, z), (x + w, k - d, z), (x + w - c, k, z), (x - w + c, k, z), (x - w, k - d, z))])
    b.loft(rings, mat=mat, smooth=smooth, mats=mats, bevel=bevel)


def cheek(b, p, q, rp, rq, w, t, n=X, mat=GN, slot=.55, bevel=.003):
    """Forged side plate between two pins, wide at the eyes, with a long lightening slot: the load path one can see."""
    p, q, n = V(p), V(q), V(n)
    L = (q - p).length
    arc = lambda c, r, a0, a1, k=7: [(c + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in linspace(a0, a1, k)]
    o = arc(0, rp, 90, 270) + [(L * .36, -w), (L * .64, -w * .96)] + arc(L, rq, -90, 90) + [(L * .64, w * .96), (L * .36, w)]
    h, a, c = w * slot, rp * 1.4, L - rq * 1.45
    i = arc(a, h, 90, 270) + [(lerp(a, c, .36), -h), (lerp(a, c, .64), -h)] + arc(c, h, -90, 90) + [(lerp(a, c, .64), h), (lerp(a, c, .36), h)]
    N = len(o)
    with b.at(cols(q - p, n, p)):
        if slot <= 0:
            b.prism(o, t, mat=mat, bevel=bevel)
            return
        vs = [V((x, y, z)) for z in (0, t) for ring in (o, i) for x, y in ring]
        fs = []
        for k in range(N):
            j = (k + 1) % N
            fs += [[2 * N + k, 2 * N + j, 3 * N + j, 3 * N + k], [j, k, N + k, N + j], [k, j, 2 * N + j, 2 * N + k], [N + j, N + k, 3 * N + k, 3 * N + j]]
        b.add(vs, fs, mat, bevel=bevel, smooth=30)


def bearing(b, c, axis, r, w, mat=GN, bolts=6, nip=True, cap=True):
    """Pin with bearing: machined end faces, brass thrust washers, keeper plates with bolts, grease nipple."""
    m = aim(c, V(c) + V(axis))
    e = w / 2
    half = [(0, .10), (.40, .10), (.40, 0), (.80, 0), (.86, -.05), (.86, -.11), (1.06, -.11), (1.06, -.17), (1, -.17)]
    prof = [(k * r, -e - h * r) for k, h in half] + [(k * r, e + h * r) for k, h in half[::-1]]
    half_m = [ST, ST, GN, ST, GN, BR, BR, BR]
    with b.at(m):
        b.lathe(prof, segs=20, mats=half_m + [mat] + half_m[::-1], caps=(False, False), smooth=35)
    for s in (1, -1):
        f = m @ (Matrix.Identity(4) if s > 0 else R("X", 180)) @ T(0, 0, e)
        if cap:
            circle_heads(b, f, r * .60, bolts, max(B1, min(B3, r * .085)))
    if nip:
        nipple(b, m @ T(0, 0, e + .10 * r))


def pillow(b, c, axis, up, r, w, mat=GN):
    """Split bearing housing on a structure: foot, body, cap with four bolts. `up` points from the foot to the cap."""
    u = V(up).normalized()
    a = V(axis).normalized()
    o = [(-1.25 * r, -1.1 * r), (1.25 * r, -1.1 * r), (1.25 * r, -.1 * r)] + [(1.25 * r * math.cos(t), 1.25 * r * math.sin(t)) for t in (.35, .8, 1.2, 1.57, 1.94, 2.34, 2.79)] + [(-1.25 * r, -.1 * r)]
    extrude(b, o, V(c), u.cross(a), a, -w / 2, w / 2, mat, bevel=.004)
    x = u.cross(a).normalized()
    for s in (-1, 1):
        p = V(c) + x * s * 1.42 * r - u * .1 * r
        b.cyl(p - u * .35 * r, p + u * .22 * r, .26 * r, segs=8, mat=mat, bevel=0)
        heads(b, [aim(p + u * .22 * r, p + u)], max(B2, .17 * r))


def clevis(b, c, axis, base, r, gap, t=None, mat=GN):
    """Bolted bracket: two ears that hold a pin at c, the foot plate at `base`."""
    c, base, a = V(c), V(base), V(axis).normalized()
    d = base - c
    d = d - a * d.dot(a)
    h, t = d.length, t or r * .45
    o = [(r * math.cos(q), r * math.sin(q)) for q in linspace(math.pi * .5, math.pi * 1.5, 7)] + [(h, -r * 1.35), (h, r * 1.35)]
    for s in (-1, 1):
        z = s * (gap / 2 + t / 2)
        extrude(b, o, c, d, a, z - t / 2, z + t / 2, mat)
    W = gap / 2 + t * 2.0
    extrude(b, [(h - r * .25, -r * 1.7), (h + r * .12, -r * 1.7), (h + r * .12, r * 1.7), (h - r * .25, r * 1.7)], c, d, a, -W, W, mat)
    b.cyl(c - a * (gap / 2 + t * 1.25), c + a * (gap / 2 + t * 1.25), r * .46, segs=10, mat=ST, bevel=0)
    nipple(b, aim(c + a * (gap / 2 + t * 1.25), c + a * 9))


def ram(b, a, c, r, axis, lmin):
    """Double-acting ram from the eye a (barrel) to the eye c (rod). Barrel length follows the shortest stroke."""
    a, c, ax = V(a), V(c), V(axis).normalized()
    L = (c - a).length
    B = max(min(lmin - 2.3 * r, L - 1.9 * r), .30 * L)
    for p in (a, c):
        b.cyl(p - ax * r * .62, p + ax * r * .62, r * .86, segs=12, mat=ST, bevel=0)
    with b.at(aim(a, c)):
        b.lathe([(0, .35 * r), (.72 * r, .35 * r), (r, .95 * r), (r, B - .7 * r), (1.24 * r, B - .66 * r), (1.24 * r, B), (0, B)], segs=14, mat=GN, caps=(False, False))
        b.lathe([(0, B), (.95 * r, B), (.95 * r, B + .30 * r), (.62 * r, B + .36 * r), (0, B + .36 * r)], segs=14, mat=BR, caps=(False, False))
        b.lathe([(0, B), (.50 * r, B), (.50 * r, L - 1.15 * r), (.78 * r, L - 1.1 * r), (.78 * r, L - .5 * r), (0, L - .5 * r)], segs=12, mats=[ST, ST, ST, GN, GN], caps=(False, False))
        circle_heads(b, T(0, 0, B - .66 * r) @ R("X", 180), 1.1 * r, 6, r * .11)
        for z in (.9 * r + .04, B - 1.3 * r):
            b.cyl((0, r * .8, z), (0, r * 1.5, z), r * .26, segs=6, mat=BR, bevel=0)
    m = aim(a, c)
    return m @ V((0, r * 1.5, .9 * r + .04)), m @ V((0, r * 1.5, B - 1.3 * r))


def hose(b, p, q, r=.014, sag=.06, side=(0, 0, 0), clips=True):
    """Armoured hose with slack between two unions, a clamp at both ends."""
    p, q = V(p), V(q)
    m = (p + q) / 2 + V(side) - Z * sag
    pts = bezier([p, p.lerp(m, .55) - Z * sag * .25, m, q.lerp(m, .55) - Z * sag * .25, q], 4)
    b.tube(pts, r, segs=7, mat=RB)
    b.pieces[-1]["smooth"] = 80
    if clips:
        for i, j in ((0, 1), (-1, -2)):
            b.cyl(pts[i], pts[i].lerp(pts[j], .8), r * 1.5, segs=6, mat=ST, bevel=0)


def spring(b, p, q, r, turns=6, wire=.16):
    """Coil spring round a strut: takes the shock of a landing before the ram does."""
    m = aim(p, q)
    L = (V(q) - V(p)).length
    n = turns * 9
    b.tube([m @ V((r * math.cos(math.tau * i / 9), r * math.sin(math.tau * i / 9), L * i / n)) for i in range(n + 1)], r * wire, segs=5, mat=ST)
    b.pieces[-1]["smooth"] = 80
    for z in (-.02, 1.0):
        with b.at(m @ T(0, 0, L * z)):
            b.lathe([(0, 0), (r * 1.25, 0), (r * 1.25, r * .3), (0, r * .3)], segs=12, mat=GN, caps=(False, False))


def drum(b, c, axis, r, w, bolts=10, mat=GN, cover=True):
    """Large drum bearing: ribbed housing, machined ring, bolted cover with a boss."""
    m = aim(V(c) - V(axis).normalized() * w / 2, c)
    with b.at(m):
        b.lathe([(0, 0), (r * .94, 0), (r, w * .08), (r, w * .22), (r * .95, w * .28), (r * .95, w * .55), (r, w * .61), (r, w * .80), (r * .90, w * .88), (r * .86, w * .88), (r * .84, w * .80), (r * .80, w * .80), (r * .80, w), (r * .40, w), (r * .36, w * 1.10), (0, w * 1.10)],
                segs=32, mats=[mat, mat, mat, mat, mat, mat, mat, ST, ST, BR, BR, mat, mat, mat, mat], caps=(False, False), smooth=30)
        if cover:
            circle_heads(b, T(0, 0, w), r * .66, bolts, max(B1, min(B3, r * .07)))
        circle_heads(b, T(0, 0, w * .88) @ T(0, 0, 0), r * .88, bolts * 2, max(.007, r * .030))


def facet_surf(sections, cut=.5):
    """Like body_surf, but a chamfered box with straight rows: flat plates that a smith can roll and rivet."""
    rows = sorted(tuple(r) + (0,) * (7 - len(r)) for r in sections)
    xs = [r[0] for r in rows]
    fn = [pl(list(zip(xs, c))) for c in list(zip(*rows))[1:]]

    def f(a, s, off=0.0):
        z, rx, rf, rb, cx, cy = (g(s) for g in fn[:6])
        t = math.radians(a)
        u, v = math.sin(t), math.cos(t)
        k = min(1 / max(abs(u), 1e-6), 1 / max(abs(v), 1e-6), (2 - cut) / (abs(u) + abs(v)))
        ry = rf if v >= 0 else rb
        return V(((rx + off) * u * k + cx, -(ry + off) * v * k + cy, z))
    return f


def corner(b, f, a, zs, off, w=.06, t=.012, pitch=.13, r=.011, mat=GN):
    """Angle iron over the edge of two plates, with a rivet row in each leg: the seam of an early armoured hull."""
    rings, ms = [], []
    for z in zs:
        p = f(a, z, off)
        d0, d1 = (f(a - 3, z, off) - p).normalized(), (f(a + 3, z, off) - p).normalized()
        n = -(d0 + d1).normalized()
        rings.append([p + d0 * w, p + d0 * w + n * t * .9, p + n * t * 1.4, p + d1 * w + n * t * .9, p + d1 * w, p])
    b.loft(rings, mat=mat, smooth=25)
    L = sum((rings[i + 1][5] - rings[i][5]).length for i in range(len(rings) - 1))
    for k in linspace(.03, .97, max(2, int(L / pitch))):
        i = min(int(k * (len(rings) - 1)), len(rings) - 2)
        g = k * (len(rings) - 1) - i
        for j, e in ((1, 2), (3, 2)):
            p = rings[i][j].lerp(rings[i + 1][j], g).lerp(rings[i][e].lerp(rings[i + 1][e], g), .45)
            q = rings[i][5].lerp(rings[i + 1][5], g)
            n = (p - q)
            e2 = (rings[i][j].lerp(rings[i + 1][j], g) - rings[i][e].lerp(rings[i + 1][e], g)).normalized()
            nn = (n - e2 * n.dot(e2)).normalized()
            ms.append(aim(p, p + nn))
    heads(b, ms, r, ST if mat == GN else GN, True)


def bullseye(b, c, d, r=.07, arm=(0, .10, 0)):
    """Oil lamp with a bull's-eye lens on a bracket."""
    c, d = V(c), V(d).normalized()
    with b.at(aim(c, c + d)):
        b.lathe([(0, -r * 1.1), (r * .55, -r), (r * .95, -r * .2), (r * 1.08, 0), (r * 1.08, r * .25), (r * .92, r * .25), (r * .92, r * .05)], segs=16, mats=[GN, GN, GN, BR, BR, BR], caps=(False, False))
        b.lathe([(r * .92, r * .08), (r * .6, r * .24), (0, r * .32)], segs=16, mat="glass", caps=(False, False), smooth=70)
    b.cyl(c - d * r * .5, c + V(arm), r * .20, segs=7, mat=GN, bevel=0)


# ------------------------------------------------------------------ hardware of human size
def rail(b, p, q, out, stand=.07, r=.016, mat=ST):
    """Grab rail, 32 mm thick, hand's width off the plate."""
    p, q, o = V(p), V(q), V(out).normalized()
    d = (q - p).normalized()
    first = len(b.pieces)
    b.tube([p, p + o * stand * .75, p + o * stand + d * .03, q + o * stand - d * .03, q + o * stand * .75, q], r, segs=8, mat=mat)
    b.pieces[-1]["smooth"] = 70
    for x in (p, q):
        b.cyl(x - o * .004, x + o * .012, r * 2.1, segs=8, mat=GN, bevel=0)
    for x in b.pieces[first:]:
        x["touch"] = True


def rung(b, c, out, across=X, w=.28, deep=.13):
    """Stirrup step: bent bar and a tread plate rubbed bright."""
    c, o, a = V(c), V(out).normalized(), V(across).normalized()
    first = len(b.pieces)
    a = (a - o * a.dot(o)).normalized()
    b.tube([c - a * w / 2 + Z * .07, c - a * w / 2 + o * deep * .9 + Z * .03, c - a * w / 2 + o * deep, c + a * w / 2 + o * deep, c + a * w / 2 + o * deep * .9 + Z * .03, c + a * w / 2 + Z * .07], .012, segs=6, mat=GN)
    with b.at(cols(a, Z, c + o * deep * .68)):
        b.box((w - .02, deep * .62, .012), mat=ST, bevel=.002)
    heads(b, [aim(c + a * s * w / 2 + Z * .07, c + a * s * w / 2 + Z * .07 + o) for s in (-1, 1)], B2)
    for x in b.pieces[first:]:
        x["touch"] = True


def hinge(b, p, q, out, r=.016, n=5, strap=0.0, side=None):
    """Knuckle hinge with pin between p and q; strap: length of the leaves that carry the plate."""
    p, q = V(p), V(q)
    for i in range(n):
        b.cyl(p.lerp(q, (i + .04) / n), p.lerp(q, (i + .96) / n), r, segs=8, mat=GN if i % 2 else ST, bevel=0)
    if strap and side is not None:
        d = V(side).normalized()
        for k in (.2, .8):
            c = p.lerp(q, k)
            with b.at(cols(d, out, c + d * strap / 2)):
                b.box((strap, (q - p).length * .14 + .02, r * .7), mat=GN, bevel=.002)
            heads(b, [aim(c + d * strap * f + V(out).normalized() * r * .3, c + d * strap * f + V(out)) for f in (.45, .85)], B1)


def dog(b, p, out, inward, L=.11):
    """Swing-bolt clamp of a door: stud, washer, lever."""
    p, o, d = V(p), V(out).normalized(), V(inward).normalized()
    b.cyl(p, p + o * .035, .020, segs=8, mat=GN, bevel=0)
    with b.at(cols(d, o, p + o * .030 + d * L * .32)):
        b.box((L, .030, .018), mat=ST, bevel=.003, taper=(1, 1))
    heads(b, [aim(p + o * .040, p + o)], B2)


def eye(b, c, up, across=X, r=.045):
    """Lifting eye: forged ring on a collar."""
    c, u, a = V(c), V(up).normalized(), V(across).normalized()
    b.cyl(c - u * .01, c + u * .02, r * .75, segs=10, mat=GN, bevel=0)
    o = c + u * (r * 1.1 + .01)
    b.tube([o + (a * math.cos(t) + u * math.sin(t)) * r for t in linspace(-math.pi / 2, math.pi * 1.5, 13)], r * .30, segs=6, mat=ST)
    b.pieces[-1]["smooth"] = 80


def louvre(b, m, w, h, n=4):
    """Air slots: bent sheet lips over a dark opening; +z of m points out."""
    with b.at(m):
        with b.at(T(0, 0, .002)):
            b.box((w, h, .006), mat=DK, bevel=0)
        for i in range(n):
            y = lerp(-h / 2, h / 2, (i + .5) / n)
            with b.at(T(0, y, .016) @ R("X", -32)):
                b.box((w * .94, h / n * .95, .006), mat=GN, bevel=0)


def stencil(b, txt, P, size, mat=IR, t=.0015):
    """Painted number on a surface: P(x, y) -> point on the plate, its normal; x to the right of the reader, y up."""
    cu = bpy.data.curves.new("st", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = txt, size, "CENTER", "CENTER"
    ob = bpy.data.objects.new("st", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    vs = []
    for v in me.vertices:
        p, n = P(v.co.x, v.co.y)
        vs.append(p + n.normalized() * t)
    fs = [list(p.vertices) for p in me.polygons]
    if fs:
        f = fs[0]
        n = (vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])
        if n.dot(P(0, 0)[1]) < 0:
            fs = [f[::-1] for f in fs]
        b.add(vs, fs, mat, smooth=20)
    bpy.data.objects.remove(ob)


def stripe(b, P, w, h, mat=OC, n=6):
    """Painted band on a surface (no-step line, warning edge)."""
    vs = []
    for i in range(n + 1):
        for y in (-h / 2, h / 2):
            p, nn = P(lerp(-w / 2, w / 2, i / n), y)
            vs.append(p + nn.normalized() * .0016)
    fs = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(n)]
    a = (vs[2] - vs[0]).cross(vs[3] - vs[0])
    if a.dot(P(0, 0)[1]) < 0:
        fs = [f[::-1] for f in fs]
    b.add(vs, fs, mat, smooth=40)


# ------------------------------------------------------------------ pressure hull
class Hull:
    """Hull of a cabin: sections (z, half width, front y, back y) in the space of `frame`; plates, ribs, doors on it."""

    def __init__(s, secs, n=3.0, t=.02, frame=None, cut=None):
        s.secs, s.t, s.frame, s.cut = secs, t, frame or Matrix.Identity(4), cut
        s.f = facet_surf([(z, z, rx, (yb - yf) / 2, (yb - yf) / 2, 0, (yf + yb) / 2) for z, rx, yf, yb in secs], cut) if cut else body_surf([(z, z, rx, (yb - yf) / 2, (yb - yf) / 2, 0, (yf + yb) / 2) for z, rx, yf, yb in secs], n=n)
        s.z0, s.z1 = secs[0][0], secs[-1][0]
        s.ring = {}

    def ang(s, x, z, side="front"):
        lo, hi = 0.0, 90.0
        for _ in range(30):
            m = (lo + hi) / 2
            if s.f(m, z).x < abs(x):
                lo = m
            else:
                hi = m
        a = lo if x >= 0 else -lo
        return a if side == "front" else 180 - a

    def skin(s, x, z, off=0.0, side="front"):
        return s.f(s.ang(x, z, side), z, off)

    def side_x(s, y, z):
        """Half width of the plates at a place (y, z) of the flank."""
        lo, hi = 20.0, 160.0
        for _ in range(26):
            m = (lo + hi) / 2
            if s.f(m, z).y < y:
                lo = m
            else:
                hi = m
        return s.f(lo, z).x

    def lap(s, zs, z):
        """Height of the outer face above the surface at z: every second course lies on its neighbours."""
        j = sum(z > q for q in zs) - 1
        return 0 if s.cut else s.t * (j % 2) * .9

    def normal(s, a, z):
        e = .5
        n = (s.f(a + e, z) - s.f(a - e, z)).cross(s.f(a, z + .01) - s.f(a, z - .01))
        c = (s.f(0, z) + s.f(180, z)) / 2
        return (n if n.dot(s.f(a, z) - c) > 0 else -n).normalized()

    def at(s, a, z, off=0.0):
        """Matrix on the plate: +z out, +y up."""
        p, n = s.f(a, z, off), s.normal(a, z)
        return aim(p, p + n, up=(0, 0, 1))

    def plates(s, b, zs, breaks, door=None, mat=IV, pitch=.10, skip=(), t=None, rivet=.009):
        """Courses of plates with lap joints. door: (zc, hw, hh, side) leaves the opening free."""
        t = t or s.t
        for j, (z0, z1) in enumerate(zip(zs, zs[1:])):
            off = t * (j % 2) * .9 if not s.cut else 0
            pm = mat(j) if callable(mat) else mat
            segs = [(a, c) for a, c in zip(breaks, breaks[1:])]
            if door and z0 < door[0] + door[2] - .03 and z1 > door[0] - door[2] + .03:
                zc, hw, hh, side = door
                e1, e0 = s.ang(hw, z1, side), s.ang(hw, z0, side)
                if side == "front":
                    segs = [((e1, e0), 90), (90, 180), (180, 270), (270, (360 - e1, 360 - e0))]
                    if s.cut:
                        c0, c1 = math.degrees(math.atan(1 - s.cut)), math.degrees(math.atan(1 / (1 - s.cut)))
                        segs = [((e1, e0), c0), (c0, c1), (c1, 180 - c1), (180 - c1, 180 - c0), (180 - c0, 180 + c0), (180 + c0, 180 + c1), (180 + c1, 360 - c1), (360 - c1, 360 - c0), (360 - c0, (360 - e1, 360 - e0))]
                else:
                    segs = [(0, 90), (90, (e1, e0)), ((-e1, -e0), -90), (-90, 0)]
            for i, (a, c) in enumerate(segs):
                if (j, i) in skip:
                    continue
                wd = abs((c[0] if isinstance(c, tuple) else c) - (a[0] if isinstance(a, tuple) else a))
                P = wrap(s.f, (a, c), z1, z0, off)
                mid = P(.5, .5)
                cc = (s.f(0, mid.z) + s.f(180, mid.z)) / 2
                sl = Slab(b, P, us=max(4, int(wd / 9) + 1) if not s.cut else 3, vs=3 if not s.cut else 2, t=t, mat=pm, out=mid - cc, smooth=35, back="ivory2")
                sl.row("TB", pitch=pitch, r=rivet)
                sl.row("LR", pitch=pitch * 1.15, r=rivet)

    def rib(s, b, z, off=None, w=.045, d=.05, mat=GN, door=None, n=40):
        """Ring frame inside the plates, interrupted by a door."""
        off = -s.t if off is None else off
        arc = (0, 360)
        if door and abs(z - door[0]) < door[2]:
            e = s.ang(door[1] + .05, z, door[3])
            arc = (e, 360 - e) if door[3] == "front" else (-e, e)
        aa = linspace(*arc, n + 1)
        rings = [[s.f(a, z - w / 2, off), s.f(a, z + w / 2, off), s.f(a, z + w / 2, off - d), s.f(a, z - w / 2, off - d)] for a in aa]
        b.loft(rings, mat=mat, caps=(arc[1] - arc[0] < 359,) * 2, smooth=30)

    def deck(s, b, z, off, t=.03, mat=GN, up=True):
        """Solid floor or roof across the hull."""
        a = [s.f(x, z, off) for x in linspace(0, 360, 33)[:-1]]
        b.loft([[p - Z * t for p in a], a], mat=mat, smooth=20)

    # ---- doors
    def oval(s, door, a, grow, off):
        zc, hw, hh, side = door
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        k = (abs(c) ** 5 + abs(q) ** 5) ** (-1 / 5)
        x, z = (hw + grow) * c * k, zc + (hh + grow) * q * k
        return s.skin(x, z, off, side)

    def door_frame(s, b, door, mat=GN, w=.062):
        aa = linspace(0, 360, 41)
        prof = [(0, -.075), (w, -.075), (w, s.t * 2 + .008), (0, s.t * 2 + .008)]
        b.loft([[s.oval(door, a, g, o) for g, o in prof] for a in aa], mat=mat, caps=(False, False), smooth=30)
        seal = [(.004, s.t * 2 + .006), (.016, s.t * 2 + .006), (.016, s.t * 2 + .016), (.004, s.t * 2 + .016)]
        b.loft([[s.oval(door, a, g, o) for g, o in seal] for a in aa], mat=BR, caps=(False, False), smooth=50)
        ms = []
        for a in linspace(0, 360, 29)[:-1]:
            p, q = s.oval(door, a, w * .68, s.t * 2 + .008), s.oval(door, a, w * .68, s.t * 2 + .1)
            ms.append(aim(p, q))
        heads(b, ms, B1)

    def leaf(s, b, door, mat=IV, rim=.055):
        """Door leaf: outer plate, stiffening rim with bolts, inner skin (the firewall behind the core)."""
        def dish(o0, o1, grow, m, mi):
            rs = (1, .82, .55, .28)
            aa = linspace(0, 360, 41)[:-1]
            zc, hw, hh, side = door

            def pt(a, k, o):
                c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                e = (abs(c) ** 5 + abs(q) ** 5) ** (-1 / 5)
                return s.skin((hw + grow) * c * e * k, zc + (hh + grow) * q * e * k, o, side)
            n = len(aa)
            vs = [pt(a, k, o) for o in (o1, o0) for k in rs for a in aa]
            vs += [s.skin(0, zc, o1, side), s.skin(0, zc, o0, side)]
            fs, ms = [], []
            fl = 1 if side == "front" else -1
            R_ = len(rs)
            for f in (0, 1):
                for i in range(R_ - 1):
                    for k in range(n):
                        j = (k + 1) % n
                        q = [f * R_ * n + i * n + k, f * R_ * n + i * n + j, f * R_ * n + (i + 1) * n + j, f * R_ * n + (i + 1) * n + k]
                        fs.append(q if (f == 0) == (fl > 0) else q[::-1])
                        ms.append(m if f == 0 else mi)
                for k in range(n):
                    j = (k + 1) % n
                    q = [f * R_ * n + (R_ - 1) * n + k, f * R_ * n + (R_ - 1) * n + j, 2 * R_ * n + f]
                    fs.append(q if (f == 0) == (fl > 0) else q[::-1])
                    ms.append(m if f == 0 else mi)
            for k in range(n):
                j = (k + 1) % n
                q = [j, k, R_ * n + k, R_ * n + j]
                fs.append(q if fl > 0 else q[::-1])
                ms.append(m)
            b.add(vs, fs, ms, smooth=35)
        t = s.t
        dish(t * .4, t * 1.5, -.008, mat, GN)
        dish(-.070, -.056, -.045, DK, OX)
        aa = linspace(0, 360, 41)
        prof = [(-.012, t * 1.5), (-.012, t * 1.5 + .014), (-rim, t * 1.5 + .014), (-rim, t * 1.5)]
        b.loft([[s.oval(door, a, g, o) for g, o in prof] for a in aa], mat=mat, caps=(False, False), smooth=30)
        ms = []
        for a in linspace(0, 360, 25)[:-1]:
            p = s.oval(door, a, -rim * .6, t * 1.5 + .014)
            ms.append(aim(p, s.oval(door, a, -rim * .6, t + .1)))
        heads(b, ms, B1)
        zc, hw, hh, side = door                              # web ring between both skins
        b.loft([[s.oval(door, a, g, o) for g, o in ((-.05, t * .4), (-.065, t * .4), (-.065, -.058), (-.05, -.058))] for a in aa], mat=GN, caps=(False, False), smooth=30)


def lantern(b, m, w, h, d=.06, body=.12):
    """Core lantern: the crystal in a cast diamond with a brass seal, two bayonet lugs, a lifting handle."""
    with b.at(m):
        k = 1.42
        o = [(0, h / 2 * k), (-w / 2 * k, 0), (0, -h / 2 * k), (w / 2 * k, 0)]
        o = [V((*lerp(V(o[i]), V(o[(i + s) % 4]), .10), 0)) for i in range(4) for s in (-1, 1)]
        b.loft([[p * .92 - Z * body for p in o], [p - Z * .01 for p in o], [p * .97 + Z * .018 for p in o], [p * .80 + Z * .026 for p in o]], mat=GN, smooth=20)
        with b.at(T(0, 0, .028)):
            b.gem(w, h, d, frame=BR, fw=.018, fd=.022)
        heads(b, [T(*(lerp(o[i], o[(i + 1) % 8], f) * .90)) @ T(0, 0, .024) for i in (1, 3, 5, 7) for f in (.15, .5, .85)], B1)
        for s in (-1, 1):
            with b.at(T(s * w * .5 * k, 0, .0)):
                b.box((.05, .075, .05), mat=ST, bevel=.004)
    rail(b, m @ V((-.075, h / 2 * k + .035, .0)), m @ V((.075, h / 2 * k + .035, .0)), m.to_3x3() @ Z, stand=.055, r=.011)


def nozzle(b, p, d, r, ln, ring=True):
    """Thruster bell in a gimbal ring; soot and heat colours at the lip only."""
    p, d = V(p), V(d).normalized()
    with b.at(aim(p - d * ln * .5, p)):
        b.lathe([(.0, -.05), (r * .62, -.05), (r * .62, 0), (r * .78, ln * .3), (r, ln * .72), (r * 1.06, ln * .8), (r * 1.06, ln), (r * .88, ln * .98), (r * .5, ln * .25), (0, ln * .25)], segs=18,
                mats=[GN, GN, GN, GN, "temper", "temper", "temper", DK, DK], caps=(False, False), smooth=40)
        if ring:
            b.lathe([(r * .86, ln * .06), (r * 1.12, ln * .06), (r * 1.12, ln * .22), (r * .86, ln * .22), (r * .86, ln * .06)], segs=18, mat=ST, caps=(False, False))
            for a in (0, 180):
                with b.at(R("Z", a) @ T(r * 1.16, 0, ln * .14)):
                    b.box((.05, .05, .05), mat=GN, bevel=.004)


def cloak(b, rows, folds=7, amp=.06, nu=40, nv=12, mat=RED, t=.012):
    """Cloth from a rail: rows of (v, left point, right point[, belly]) from top to hem."""
    def P(u, v):
        for (v0, a0, c0, g0), (v1, a1, c1, g1) in zip(rows, rows[1:]):
            if v <= v1 + 1e-9:
                f = (v - v0) / (v1 - v0)
                f = f * f * (3 - 2 * f) * .35 + f * .65
                a, c, g = V(a0).lerp(V(a1), f), V(c0).lerp(V(c1), f), lerp(g0, g1, f)
                break
        p = a.lerp(c, u)
        d = (c - a).normalized()
        out = V((-d.y, d.x, 0))
        w = u * folds + .22 * math.sin(v * 3 + u * 5)
        r = abs(math.sin(math.pi * w)) ** .75
        return p + out * (g * math.sin(math.pi * u) + (r - .6) * amp * (.25 + v)) - Z * (.05 * r * v)
    b.plate(P, us=nu, vs=nv, t=t, mat=mat, back_mat=mat, bevel=0, smooth=80, inlay=False)


# ------------------------------------------------------------------ cut models
def section(ob, co, no, mat, keep=()):
    """Cuts an object with a plane and closes the cut faces with the red paint of a museum model."""
    import bmesh
    me = ob.data
    me.materials.append(mat)
    k = len(me.materials) - 1
    bm = bmesh.new()
    bm.from_mesh(me)
    Mi = ob.matrix_world.inverted()
    c, n = Mi @ V(co), (Mi.to_3x3() @ V(no)).normalized()
    g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=c, plane_no=n, clear_outer=True)
    es = [e for e in g["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    nb = {}
    for e in es:
        if len(e.link_faces) != 1:
            continue
        for v, w in (e.verts, reversed(e.verts)):
            nb.setdefault(v, []).append(w)
    seen, n_f = set(), 0
    for v in list(nb):
        if v in seen or len(nb[v]) != 2:
            continue
        loop, prev, cur = [v], None, v
        while True:
            nx = [w for w in nb[cur] if w is not prev]
            if len(nb[cur]) != 2 or not nx:
                loop = None
                break
            prev, cur = cur, nx[0]
            if cur is v:
                break
            loop.append(cur)
            if len(loop) > 4000:
                loop = None
                break
        seen.update(loop or [v])
        if loop and len(loop) > 2:
            try:
                f = bm.faces.new(loop)
                f.material_index, f.smooth = k, False
                n_f += 1
            except ValueError:
                pass
    bm.to_mesh(me)
    bm.free()
    return n_f
