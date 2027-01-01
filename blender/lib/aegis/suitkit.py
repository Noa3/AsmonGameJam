"""Construction language of mechs that are worn as suits: bearings, rams with two ends, hinges, latches, steps, plates.

A joint is a pin in a bearing with a brass thrust washer and a grease nipple. A ram runs between two bolted brackets and has
one bone per end (`ram_*` barrel, `rod_*` rod, aimed at each other by MechModel.aim_rams). Ivory plates have a turned edge of
the same sheet; brass is a wear strip, a seal or a badge. Steps, rails and bolts keep the size of a person's hand and foot
on every mech. Blender axes: z up, the figure faces -Y, its left hand is +X.
"""
import math

from mathutils import Matrix, Vector as V

from .geo import R, T, aim, bezier, lerp, linspace

ST, GN, BR, DK, IV, G, RB, LT, SD = "steel", "gun", "brass", "dark", "ivory", "gold", "rubber", "harness", "saddle"
B1, B2, B3 = .0085, .013, .019                # the three bolt heads: cover, structure, bearing cap (half width)
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def cols(x, n, o=(0, 0, 0)):
    """Matrix with local x along `x` and local z along `n`."""
    n = V(n).normalized()
    x = (V(x) - n * V(x).dot(n)).normalized()
    m = Matrix((x, n.cross(x), n)).transposed().to_4x4()
    m.translation = V(o)
    return m


# ------------------------------------------------------------------ fasteners
def heads(b, ms, r=B1, mat=ST, dome=False):
    """Bolt heads (six-sided) or rivets (domes) as one piece."""
    vs, fs = [], []
    n = 5 if dome else 6
    rows = ((1, 0), (.72, .50)) if dome else ((1, -.2), (1, .60), (.84, .76))
    for m in ms:
        o = len(vs)
        for k, h in rows:
            vs += [m @ V((r * k * math.cos(math.tau * i / n), r * k * math.sin(math.tau * i / n), r * h)) for i in range(n)]
        for q in range(len(rows) - 1):
            fs += [[o + q * n + i, o + q * n + (i + 1) % n, o + (q + 1) * n + (i + 1) % n, o + (q + 1) * n + i] for i in range(n)]
        fs.append([o + (len(rows) - 1) * n + i for i in range(n)])
    if vs:
        return b.add(vs, fs, mat, smooth=50 if dome else 20)


def circle(b, m, rad, n, r=B2, mat=ST, a0=0.0, arc=360):
    heads(b, [m @ R("Z", arc * i / n + a0) @ T(rad, 0, 0) for i in range(n)], r, mat)


def nipple(b, m, k=1.0):
    with b.at(m):
        b.lathe([(.011 * k, -.004), (.011 * k, .009 * k), (.006 * k, .013 * k), (.008 * k, .021 * k), (0, .026 * k)], segs=5, mat=BR, caps=(False, False))


# ------------------------------------------------------------------ plates
def sheet(b, P, us=5, vs=3, t=.024, hem=.014, rim=IV, mat=IV, pitch=0, rows="", r=.0085, inset=None, flip=False, strip="", bevel=.003, smooth=34,
          back=True, inlay=False, sides="LRTB", rmat=GN, back_mat=DK):
    """Rolled armour plate. hem: turned edge in the plate's own paint; strip: sides with a brass wear strip instead (T, B, L, R);
    rows: sides with a rivet row at `pitch`. Returns place(u, v, off)."""
    armour0 = len(b.pieces)
    if strip:
        pl_ = b.plate(P, us=us, vs=vs, t=t, trim=hem or .016, rise=.0035, sides=strip, mat=mat, tmat=BR, back_mat=back_mat, bevel=bevel, flip=flip, back=back, inlay=False, smooth=smooth)
    elif hem:
        pl_ = b.plate(P, us=us, vs=vs, t=t, trim=hem, rise=.0045, sides=sides, mat=mat, tmat=rim, back_mat=back_mat, bevel=bevel, flip=flip, back=back, inlay=inlay, smooth=smooth)
    else:
        pl_ = b.plate(P, us=us, vs=vs, t=t, trim=0, mat=mat, back_mat=back_mat, bevel=bevel, flip=flip, back=back, inlay=False, smooth=smooth)
    w, h = b.pieces[-1]["plate_size"]
    ms = []
    inset = (hem or 0) + .016 if inset is None else inset
    for q in rows:
        L, W = (w, h) if q in "TB" else (h, w)
        e = (inset + .012) / L
        n = max(2, int(round(L * (1 - 2 * e) / (pitch or .09))) + 1)
        k = inset / W
        for c in linspace(e, 1 - e, n):
            u, v = {"T": (c, k), "B": (c, 1 - k), "L": (k, c), "R": (1 - k, c)}[q]
            ms.append(pl_(u, v))
    if ms:
        heads(b, ms, r, rmat, True)
        b.pieces[-1]["armour"] = b.pieces[armour0]["armour"]
    return pl_


def liner(b, P, us=5, vs=4, mat=DK, flip=False, smooth=50):
    """Single sheet without back and walls: the wall behind the armour, seen only through tears."""
    with b.expose(.1):
        b.plate(P, us=us, vs=vs, t=.004, mat=mat, bevel=0, back=False, walls="", flip=flip, smooth=smooth, inlay=False)


# ------------------------------------------------------------------ joints and drives
def bearing(b, c, axis, r, w, mat=GN, bolts=6, nip=True, segs=18, ends=(1, 1)):
    """Pin with bearing: machined end faces, brass thrust washers, keeper plates with bolts, grease nipple."""
    m = aim(c, V(c) + V(axis))
    e = w / 2
    half = [(0, .10), (.40, .10), (.40, 0), (.82, 0), (.86, -.05), (.86, -.11), (1.07, -.11), (1.07, -.18), (1, -.18)]
    full = [ST, ST, GN, ST, GN, BR, BR, BR]
    lo = [(k * r, -e - h * r) for k, h in half] if ends[0] else [(r, -e)]
    hi = [(k * r, e + h * r) for k, h in half[::-1]] if ends[1] else [(r, e)]
    with b.at(m):
        b.lathe(lo + hi, segs=segs, mats=(full if ends[0] else []) + [mat] + (full[::-1] if ends[1] else []), caps=(False, False), smooth=35)
    for s, on in ((-1, ends[0]), (1, ends[1])):
        if on:
            circle(b, m @ (Matrix.Identity(4) if s > 0 else R("X", 180)) @ T(0, 0, e), r * .60, bolts, max(B1, min(B3, r * .105)))
    if nip and ends[1]:
        nipple(b, m @ T(0, 0, e + .10 * r))


def clevis(b, c, axis, base, r, gap, t=None, mat=GN):
    """Bolted bracket: two ears that hold a pin at c, the foot plate at `base`."""
    c, base, a = V(c), V(base), V(axis).normalized()
    d = base - c
    d = d - a * d.dot(a)
    h, t = d.length, t or r * .45
    o = [(r * math.cos(q), r * math.sin(q)) for q in linspace(math.pi * .5, math.pi * 1.5, 5)] + [(h, -r * 1.3), (h, r * 1.3)]
    for s in (-1, 1):
        z = s * (gap / 2 + t / 2)
        with b.at(cols(d, a, c) @ T(0, 0, z - t / 2)):
            b.prism(o, t, mat=mat, bevel=0)
    W = gap / 2 + t * 1.8
    with b.at(cols(d, a, c) @ T(0, 0, -W)):
        b.prism([(h - r * .25, -r * 1.6), (h + r * .2, -r * 1.6), (h + r * .2, r * 1.6), (h - r * .25, r * 1.6)], 2 * W, mat=mat, bevel=0)
    b.cyl(c - a * (gap / 2 + t * 1.3), c + a * (gap / 2 + t * 1.3), r * .5, segs=8, mat=ST, bevel=0)


def ram_barrel(b, p, q, r, axis=X, share=.62):
    """Barrel side of a ram: eye at p, tube towards q, brass gland."""
    p, q = V(p), V(q)
    L = (q - p).length
    B = L * share
    b.cyl(p - V(axis) * r * .62, p + V(axis) * r * .62, r * .84, segs=10, mat=ST, bevel=0)
    with b.at(aim(p, q)):
        b.lathe([(0, .35 * r), (.72 * r, .35 * r), (r, .95 * r), (r, B - .8 * r), (1.22 * r, B - .75 * r), (1.22 * r, B), (.60 * r, B + .25 * r), (.5 * r, B - .2 * r)], segs=12,
                mats=[GN, GN, GN, GN, GN, BR, BR], caps=(False, False))
        b.cyl((0, r * .8, r * 1.5), (0, r * 1.5, r * 1.5), r * .28, segs=6, mat=BR, bevel=0)


def ram_rod(b, q, p, r, axis=X, share=.80):
    """Rod side: eye at q, polished rod towards p that stays inside the barrel."""
    q, p = V(q), V(p)
    L = (q - p).length
    b.cyl(q - V(axis) * r * .62, q + V(axis) * r * .62, r * .84, segs=10, mat=ST, bevel=0)
    with b.at(aim(q, p)):
        b.lathe([(0, .4 * r), (.78 * r, .4 * r), (.78 * r, 1.1 * r), (.47 * r, 1.15 * r), (.47 * r, L * share)], segs=10, mats=[GN, GN, GN, ST], caps=(False, True))


# ------------------------------------------------------------------ doors
def hinge(b, p, q, out, side=None, strap=0.0, r=.012, n=3, both=True):
    """Knuckle hinge with a pin from p to q; straps along `side` carry the plates."""
    p, q, o = V(p), V(q), V(out).normalized()
    for i in range(n):
        b.cyl(p.lerp(q, (i + .03) / n), p.lerp(q, (i + .97) / n), r, segs=7, mat=GN if i % 2 else ST, bevel=0)
    if strap and side is not None:
        d = V(side).normalized()
        c = (p + q) / 2
        with b.at(cols(d, o, c + d * strap / 2 - o * r * .35)):
            b.box((strap, (q - p).length * .62, r * .8), mat=GN, bevel=.002)
        heads(b, [aim(c + d * strap * f, c + d * strap * f + o) for f in (.42, .82)], B1)


def dog(b, p, out, inward, L=.075):
    """Swing-bolt clamp of a door: stud, washer, lever."""
    p, o, d = V(p), V(out).normalized(), V(inward).normalized()
    b.cyl(p - o * .006, p + o * .022, .014, segs=8, mat=GN, bevel=0)
    with b.at(cols(d, o, p + o * .022 + d * L * .30)):
        b.box((L, .022, .012), mat=ST, bevel=.002)
    heads(b, [aim(p + o * .028, p + o)], B2)


def rail(b, p, q, out, stand=.060, r=.014, mat=ST):
    """Grab rail, 28 mm thick, hand's width off the plate."""
    p, q, o = V(p), V(q), V(out).normalized()
    d = (q - p).normalized()
    b.tube([p, p + o * stand * .7, p + o * stand + d * .028, q + o * stand - d * .028, q + o * stand * .7, q], r, segs=7, mat=mat)
    b.pieces[-1]["smooth"] = 75
    for x in (p, q):
        b.cyl(x - o * .006, x + o * .010, r * 2.0, segs=8, mat=GN, bevel=0)


def step(b, p, out, across=X, w=.15, deep=.105):
    """Mast step for one foot: bolted back plate, two gussets, tread rubbed bright; the back plate keeps boots off the paint."""
    p, o, a = V(p), V(out).normalized(), V(across).normalized()
    a = (a - o * a.dot(o)).normalized()
    u = o.cross(a) if o.cross(a).z > 0 else a.cross(o)
    with b.at(cols(a, o, p + u * (.028 if u.dot(o.cross(a)) > 0 else .028))):
        b.box((w, .085, .008), mat=IV, bevel=.002)
    for s in (-1, 1):                            # gusset: triangle from the foot of the plate to the nose of the tread
        q = p + a * s * (w / 2 - .007)
        with b.at(cols(o, a, q - a * .0035)):
            b.prism([(0, -.050), (deep, -.004), (deep, .012), (0, .012)] if (a.cross(o)).dot(u) > 0 else [(0, .050), (deep, .004), (deep, -.012), (0, -.012)], .007, mat=GN, bevel=0)
    with b.at(cols(a, u, p + o * deep * .52)):
        b.box((w - .004, deep * .98, .014), mat=ST, bevel=.003)
        for y in (-.25, 0, .25):
            with b.at(T(0, y * deep, .0085)):
                b.box((w - .020, .008, .005), mat=GN, bevel=0)
    heads(b, [aim(p + a * s * (w / 2 - .016) + u * .052, p + a * s * (w / 2 - .016) + u * .052 + o) for s in (-1, 1)], B1, GN)


def eye(b, c, up, across=X, r=.028):
    """Lifting eye: forged ring on a collar."""
    c, u, a = V(c), V(up).normalized(), V(across).normalized()
    a = (a - u * a.dot(u)).normalized()
    b.cyl(c - u * .008, c + u * .014, r * .8, segs=8, mat=GN, bevel=0)
    o = c + u * (r * 1.1 + .006)
    b.tube([o + (a * math.cos(t) + u * math.sin(t)) * r for t in linspace(-math.pi / 2, math.pi * 1.5, 11)], r * .30, segs=5, mat=ST)
    b.pieces[-1]["smooth"] = 80


def ribbon(b, pts, nrm, w=.022, t=.005, mat=LT, smooth=50):
    """Flat band along pts; nrm(p, i) is its outer side."""
    P = [V(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = V(nrm(p, i)).normalized()
        n = (n - d * n.dot(d)).normalized()
        s = d.cross(n)
        rings.append([p - s * w, p + s * w, p + s * w + n * t, p - s * w + n * t])
    b.loft(rings, mat=mat, smooth=smooth)


def cuff(b, p, d, r, open_to, w=.050, gap=100, pad=.010):
    """Open clasp around a limb: steel band, leather pad, strap over the gap. p centre, d along the limb, open_to the side it opens to."""
    d, o = V(d).normalized(), V(open_to)
    m = cols(o, d, p)
    a = [math.radians(x) for x in linspace(gap / 2, 360 - gap / 2, 11)]
    for r0, r1, h, mat in ((r, r + pad, w * .46, SD), (r + pad, r + pad + .006, w * .36, ST)):
        b.loft([[m @ V((q * math.cos(x), q * math.sin(x), z)) for q, z in ((r0, -h), (r1, -h), (r1, h), (r0, h))] for x in a], mat=mat, smooth=50)
    a = [math.radians(x) for x in linspace(-gap / 2 - 8, gap / 2 + 8, 6)]
    q = r + pad + .007
    b.loft([[m @ V((c * math.cos(x), c * math.sin(x), z)) for c, z in ((q - .004, -w * .17), (q, -w * .17), (q, w * .17), (q - .004, w * .17))] for x in a], mat=LT, smooth=50)
    return m
