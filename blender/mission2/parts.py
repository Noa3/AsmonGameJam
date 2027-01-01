"""Building blocks of Mission 2, the Brass Foundry: rolled iron, rivets, glazing, railings, pipes, lattice.

Metres, Z up. Long members are one extruded outline each, so a lattice stays cheap (an angle bar has 12
triangles). Chamfer faces carry the `edge` flag and get polished by the machine material.
"""
import math
import random

import bpy
from mathutils import Matrix
from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, lerp, linspace  # noqa: F401  (re-exported for the modules)

TAU = math.tau
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def axes(d, up=(0, 0, 1)):
    """Cross section axes of a member that runs along d: y to its left, z close to `up`."""
    d = V(d).normalized()
    u = V(up)
    if abs(d.dot(u.normalized())) > .995:
        u = Y if abs(d.y) < .9 else X
    y = u.cross(d).normalized()
    return y, d.cross(y)


def place(p, x, up=(0, 0, 1)):
    """Matrix at p with local X along x and local Z close to `up`."""
    y, z = axes(x, up)
    m = Matrix((V(x).normalized(), y, z)).transposed().to_4x4()
    m.translation = V(p)
    return m


def facing(p, n, up=(0, 0, 1)):
    """Matrix at p with +Z along the normal n and +Y close to `up`."""
    z = V(n).normalized()
    u = V(up)
    if abs(z.dot(u)) > .995:
        u = Y
    x = u.cross(z).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = V(p)
    return m


# ---------------------------------------------------------------- members
def section(b, outline, p, q, up=(0, 0, 1), mat="iron", caps=True, edge=(), mats=None, smooth=30, yz=None, close=True):
    """Extrude an outline [(y, z)] (counter-clockwise seen from q) from p to q. Grain runs along the member."""
    p, q = V(p), V(q)
    L = (q - p).length
    y, z = yz or axes(q - p, up)
    n = len(outline)
    off = [y * a + z * c for a, c in outline]
    vs = [p + o for o in off] + [q + o for o in off]
    fs = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n if close else n - 1)]
    fm = [mats[k] if mats else mat for k in range(len(fs))]
    if caps:
        fs += [list(range(n))[::-1], list(range(n, 2 * n))]
        fm += [mat, mat]
    puv = [(s, a + c) for s in (0, L) for a, c in outline]
    flat = [True] * len(fs) if "wood" in (mat, *(mats or ())) else None
    pc = b.add(vs, fs, fm, smooth=smooth, puv=puv if flat else None, psize=[None] * len(fs), flat=flat)
    for k in edge:
        pc["edge"][k] = 1
    return pc


def rect(w, h, c=0.0, y=0.0, z=0.0):
    a, e = w / 2, h / 2
    if not c:
        o = [(-a, -e), (a, -e), (a, e), (-a, e)]
    else:
        o = [(-a + c, -e), (a - c, -e), (a, -e + c), (a, e - c), (a - c, e), (-a + c, e), (-a, e - c), (-a, -e + c)]
    return [(u + y, v + z) for u, v in o]


def bar(b, p, q, w, h, mat="iron", c=0.0, up=(0, 0, 1), caps=True):
    """Square bar, w across and h along `up`, long edges chamfered by c. 12 triangles, 28 with chamfers."""
    c = min(c, .012, w * .2, h * .2)       # rolled and cast iron has tight edges
    return section(b, rect(w, h, c), p, q, up, mat, caps, edge=(1, 3, 5, 7) if c else ())


def box(b, lo, hi, mat="iron", c=0.0, axis=None, caps=True):
    """Box between two corners; runs along its longest side (or `axis`), long edges chamfered."""
    lo, hi = V(lo), V(hi)
    d = hi - lo
    i = axis if axis is not None else max(range(3), key=lambda k: d[k])
    m = (lo + hi) / 2
    p, q = m.copy(), m.copy()
    p[i], q[i] = lo[i], hi[i]
    up = Z if i != 2 else Y
    w, h = [(d.y, d.z), (d.x, d.z), (d.x, d.y)][i]
    return bar(b, p, q, w, h, mat, c, up, caps)


def ang(b, p, q, s, a, c, mat="iron", t=None, caps=False):
    """Angle bar: corner on the line p-q, legs of width s along the directions a and c."""
    p, q = V(p), V(q)
    d = (q - p).normalized()
    a = (V(a) - d * V(a).dot(d)).normalized()
    c = V(c)
    c = (c - d * c.dot(d) - a * c.dot(a)).normalized()
    t = t or s * .14
    o = [(0, 0), (s, 0), (s, t), (t, t), (t, s), (0, s)]
    if a.cross(c).dot(d) < 0:
        o = o[::-1]
    return section(b, o, p, q, mat=mat, caps=caps, yz=(a, c))


def tee(b, p, q, w, h, mat="iron", t=.02, up=(0, 0, 1), caps=True):
    """Two angle bars back to back: flange w at the top (`up`), web h below it. The line p-q is the top face."""
    a, f = w / 2, t
    o = [(-f, -h), (f, -h), (f, -t), (a, -t), (a, 0), (-a, 0), (-a, -t), (-f, -t)]
    return section(b, o, p, q, up, mat, caps, smooth=20)


def channel(b, p, q, w, h, mat="iron", t=.02, out=(0, 1, 0), caps=True):
    """Rolled channel: web of height h (along Z or the nearest axis), flanges of width w towards `out`."""
    d = (V(q) - V(p)).normalized()
    a = (V(out) - d * V(out).dot(d)).normalized()
    c = d.cross(a)
    e = h / 2
    o = [(0, -e), (w, -e), (w, -e + t), (t, -e + t), (t, e - t), (w, e - t), (w, e), (0, e)]
    return section(b, o, p, q, mat=mat, caps=caps, yz=(a, c), smooth=20)


def ibeam(b, p, q, w, h, mat="iron", t=None, up=(0, 0, 1), caps=True):
    """Rolled joist, flange width w, height h along `up`."""
    t = t or min(w, h) * .14
    a, e, f = w / 2, h / 2, t / 2
    o = [(-a, -e), (a, -e), (a, -e + t), (f, -e + t), (f, e - t), (a, e - t), (a, e), (-a, e), (-a, e - t), (-f, e - t),
         (-f, -e + t), (-a, -e + t)]
    return section(b, o, p, q, up, mat, caps, smooth=20)


# ---------------------------------------------------------------- rivets
def studs(b, pts, r=.024, mat="iron", segs=4, h=.62):
    """Many rivet or bolt heads as one piece, `segs` triangles each. pts: [(position, normal), ...]"""
    vs, fs = [], []
    for p, n in pts:
        p, n = V(p), V(n).normalized()
        t = n.orthogonal().normalized()
        s = n.cross(t)
        k = len(vs)
        vs += [p + (t * math.cos(TAU * i / segs) + s * math.sin(TAU * i / segs)) * r for i in range(segs)] + [p + n * r * h]
        fs += [[k + i, k + (i + 1) % segs, k + segs] for i in range(segs)]
    if vs:
        b.add(vs, fs, mat, smooth=85)


def row(p, q, n, nrm, ends=True):
    """n rivet places on the line p-q."""
    p, q = V(p), V(q)
    return [(p.lerp(q, (i / (n - 1)) if ends else (i + .5) / n), nrm) for i in range(n)]


def line(p, q, nrm, pitch=.2, end=.5):
    """Rivet row with a given pitch; the first one sits end * pitch from p, so that rows run on in the next module."""
    p, q = V(p), V(q)
    L = (q - p).length
    n = max(1, round(L / pitch))
    return [(p.lerp(q, (i + end) / n), nrm) for i in range(n + (1 if end == 0 else 0))]


def around(r, z, n, a0=0.0, c=(0, 0)):
    """n places on a vertical cylinder."""
    return [((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z), (math.cos(a), math.sin(a), 0))
            for a in (a0 + TAU * i / n for i in range(n))]


# ---------------------------------------------------------------- faces
def sheet(b, m, polys, mat, flip=False, smooth=30):
    """Flat polygons [(x, y), ...] in the plane of m, facing its +Z."""
    index, vs, fs = {}, [], []
    for poly in polys:
        f = []
        for p in poly:
            k = (round(p[0], 5), round(p[1], 5))
            if k not in index:
                index[k] = len(vs)
                vs.append((p[0], p[1], 0))
            f.append(index[k])
        fs.append(f[::-1] if flip else f)
    with b.at(m):
        return b.add(vs, fs, mat, smooth=smooth)


def cells(xs, ys, skip=()):
    """Rectangles of a grid as polygons for `sheet`."""
    return [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for i, (x0, x1) in enumerate(zip(xs, xs[1:]))
            for j, (y0, y1) in enumerate(zip(ys, ys[1:])) if (i, j) not in skip]


def plate(b, m, w, h, t=.012, c=.005, mat="iron", back=False):
    """Flat plate of thickness t lying on the plane of m, centred, with chamfered rim. 18 triangles."""
    a, e = w / 2, h / 2
    rings = [[V((sx * (a - k), sy * (e - k), z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
             for k, z in ((0, 0), (0, t - c), (c, t))]
    with b.at(m):
        pc = b.loft(rings, mat=mat, caps=(back, True), smooth=20)
    for k in range(4, 8):
        pc["edge"][k] = 1
    return pc


def ring_frame(b, pts, w, d, mat="iron", outer=False, closed=True):
    """Frame inside an outline in the X/Z plane: width w inwards, depth d across Y, seen from both sides."""
    inner = inset(pts, w)
    rows = [[V((x, -d / 2, z)) for x, z in inner], [V((x, -d / 2, z)) for x, z in pts],
            [V((x, d / 2, z)) for x, z in pts], [V((x, d / 2, z)) for x, z in inner]]
    use = [(0, 1), (2, 3), (3, 0)] + ([(1, 2)] if outer else [])
    n = len(pts)
    vs = [p for r in rows for p in r]
    fs = [[i * n + k, j * n + k, j * n + (k + 1) % n, i * n + (k + 1) % n] for i, j in use for k in range(n if closed else n - 1)]
    return b.add(vs, fs, mat, smooth=30)


def inset(pts, d):
    """Closed counter-clockwise polygon moved inwards by d with mitred corners."""
    n = len(pts)
    out = []
    for i in range(n):
        a, p, c = (V((*pts[k % n][:2], 0)) for k in (i - 1, i, i + 1))
        d0, d1 = (p - a).normalized(), (c - p).normalized()
        k = V((-d0.y, d0.x, 0)) + V((-d1.y, d1.x, 0))
        k = k / max(k.length_squared / 2, .35)
        out.append((p.x + k.x * d, p.y + k.y * d))
    return out


def arch(w, sill, spring, rise=None, n=8, x=0.0):
    """Outline of an opening with a round or segmental top, counter-clockwise from the lower left corner."""
    r = w / 2
    rise = r if rise is None else rise
    return [(x - r, sill), (x + r, sill)] + [(x + r * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n))
                                             for i in range(n + 1)]


def glazing(b, xs, zs, y=0.0, mat="glass", dark=.015, lost=.02, seed=1, bars=(.03, .05), frame="iron", heavy=0):
    """Panes of an iron window in the X/Z plane with glazing bars. Some panes are lost, some replaced by sheet iron.
    heavy = n: every n-th bar is a stouter mullion."""
    rng = random.Random(seed)
    groups, tin = {}, []
    for poly in cells(xs, zs):
        q = rng.random()
        if q < dark:
            tin.append(poly)
        elif q > lost + dark:
            groups.setdefault(rng.randrange(4), []).append(poly)
    m = facing((0, y, 0), (0, -1, 0))
    for polys in groups.values():
        sheet(b, m, polys, mat)
    if tin:
        sheet(b, m, tin, "iron")
        sheet(b, facing((0, y, 0), (0, 1, 0)), [[(-x, z) for x, z in p][::-1] for p in tin], "iron")
    w, h = bars
    for v, lines, lo, hi in ((0, xs, zs[0], zs[-1]), (1, zs, xs[0], xs[-1])):
        for i, a in enumerate(lines[1:-1], 1):
            k = 1.9 if heavy and i % heavy == 0 else 1
            if v == 0:
                bar(b, (a, y, lo), (a, y, hi), w * k, h * k, frame, up=(0, 1, 0), caps=False)
            else:
                bar(b, (lo, y, a), (hi, y, a), h * k * .92, w * k, frame, caps=False)


def keep(fn, glass):
    """Builder with only the panes, or with everything but the panes: glass has its own material."""
    def g(b):
        if glass and "window_glass" not in bpy.data.materials:     # plain glTF glass until the game puts its shader on
            m = bpy.data.materials.new("window_glass")
            m.use_nodes = True
            p = m.node_tree.nodes["Principled BSDF"]
            p.inputs["Base Color"].default_value = (.10, .11, .10, 1)
            p.inputs["Roughness"].default_value = .15
            p.inputs["Alpha"].default_value = .5
        fn(b)
        i = b.mats.index("glass") if "glass" in b.mats else -1
        b.pieces[:] = [p for p in b.pieces if (p["mats"][0] == i) == glass]
    return g


# ---------------------------------------------------------------- round things
def torus(b, m, r, t, n=16, k=6, mat="iron", arc=360.0, squash=1.0):
    """Ring in the local X/Y plane, r to the middle of the bar, t its radius."""
    full = arc >= 360
    nn = n if full else n + 1
    vs, fs = [], []
    for i in range(nn):
        a = math.radians(arc) * i / n
        for j in range(k):
            c = TAU * j / k
            q = r + t * math.cos(c)
            vs.append((q * math.cos(a), q * math.sin(a), t * math.sin(c) * squash))
    for i in range(n):
        for j in range(k):
            i2, j2 = (i + 1) % nn, (j + 1) % k
            fs.append([i * k + j, i2 * k + j, i2 * k + j2, i * k + j2])
    with b.at(m):
        b.add(vs, fs, mat, smooth=60)


def band(b, r, z, h, t=.015, n=16, mat="iron", r1=None):
    """Flat hoop around a vertical shell; r1 = radius at its upper edge."""
    r1 = r if r1 is None else r1
    b.lathe([(r, z), (r + t, z), (r1 + t, z + h), (r1, z + h)], segs=n, mat=mat, caps=(False, False), smooth=40)


def pipe(b, pts, r, mat="iron", segs=10, n=5, collar="iron", straight=False, inner=()):
    """Pipe along points with flanges at both ends and at the given indices of the points."""
    line = [V(p) for p in pts] if straight else bezier(pts, n)
    b.tube(line, r, segs=segs, mat=mat, caps=(False, False))
    if collar:
        k = 1 if straight else n
        for i in [0, len(line) - 1] + [j * k for j in inner]:
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            flange(b, line[i], d, r, collar, segs)


def flange(b, p, d, r, mat="iron", segs=10, w=None, bolts=0):
    w = w or r * .5
    p, d = V(p), V(d).normalized()
    with b.at(aim(p - d * w / 2, p + d)):
        b.lathe([(r * .98, 0), (r * 1.30, 0), (r * 1.30, w), (r * .98, w)], segs=segs, mat=mat, caps=(False, False), smooth=30)
        if bolts:
            studs(b, [((r * 1.16 * math.cos(a), r * 1.16 * math.sin(a), z), (0, 0, s)) for z, s in ((0, -1), (w, 1))
                      for a in (TAU * i / bolts for i in range(bolts))], r * .075, "steel", h=1.0)


def wheel(b, m, r, t=.02, spokes=5, mat="iron", n=14):
    """Hand wheel in the local X/Y plane."""
    torus(b, m, r, t, n, 5, mat)
    with b.at(m):
        b.lathe([(r * .2, -t), (r * .22, t), (r * .1, t * 1.6)], segs=6, mat=mat)
        for i in range(spokes):
            a = TAU * i / spokes
            b.tube([(0, 0, 0), (r * math.cos(a), r * math.sin(a), 0)], t * .6, segs=4, mat=mat, caps=(False, False))


def gear(b, m, r, teeth=12, t=.12, spokes=6, mat="brass", rim=.22, hub="brass"):
    """Cog wheel in the local X/Y plane with its front at z = t."""
    ring = [(q * r, TAU * (i + k) / teeth) for i in range(teeth) for k, q in ((.06, 1), (.44, 1), (.56, .86), (.94, .86))]
    ri = r * (1 - rim)
    n = len(ring)
    rows = [[V((q * math.cos(a), q * math.sin(a), z)) for q, a in rr] for rr, z in
            ((ring, 0), (ring, t), ([(ri, a) for _, a in ring], t), ([(ri, a) for _, a in ring], 0))]
    with b.at(m):
        b.loft(rows, mat=mat, caps=(False, False), smooth=25)
        for i in range(spokes):
            a = TAU * i / spokes
            d = V((math.cos(a), math.sin(a), 0))
            bar(b, d * r * .1 + Z * t * .4, d * ri * 1.03 + Z * t * .4, r * .13, t * .7, mat, caps=False)
        b.lathe([(r * .26, 0), (r * .26, t * 1.2), (r * .2, t * 1.5), (r * .1, t * 1.5), (r * .1, t * 2), (0, t * 2.1)], segs=10, mat=hub,
                caps=(False, False), smooth=30)
    return n


# ---------------------------------------------------------------- railings, ladders, lamps
def railing(b, pts, h=1.1, step=2.0, r=.022, mat="iron", ends=(True, True), kick=True, rail="steel"):
    """Guard rail of ball stanchions with two tubes, hand-worn on top, and a toe board."""
    P = [V(p) for p in pts]
    for a, c in zip(P, P[1:]):
        b.tube([a + Z * h, c + Z * h], r, segs=5, mat=rail, caps=(False, False))
        b.tube([a + Z * h * .52, c + Z * h * .52], r * .8, segs=4, mat=mat, caps=(False, False))
        if kick:
            bar(b, a + Z * .08, c + Z * .08, .008, .15, mat, caps=False)
    spots = []
    for a, c in zip(P, P[1:]):
        n = max(1, round((c - a).length / step))
        spots += [a.lerp(c, i / n) for i in range(n)]
    spots.append(P[-1])
    spots = spots[0 if ends[0] else 1:len(spots) if ends[1] else -1]
    for p in spots:
        with b.at(T(*p)):
            b.lathe([(r * 2.4, 0), (r * 2.2, r * .8), (r * 1.1, r * 1.4), (r, h * .5), (r, h - r * 2), (r * 1.7, h), (r * 1.1, h + r * 1.6), (0, h + r * 2)],
                    segs=5, mat=mat, caps=(False, False), smooth=50)


def ladder(b, p, q, w=.6, step=.33, mat="iron", rung="steel", out=(0, -1, 0)):
    p, q = V(p), V(q)
    d = (q - p).normalized()
    s = d.cross(V(out)).normalized() * (w / 2)
    for k in (-1, 1):
        bar(b, p + s * k, q + s * k, .016, .07, mat, up=out)
    n = round((q - p).length / step)
    for i in range(n):
        c = p + d * ((i + .5) * (q - p).length / n)
        b.tube([c - s, c + s], .012, segs=4, mat=rung, caps=(False, False))


def lantern(b, p, s=1.0, hang=True, mat="iron"):
    """Gas lantern about 1 m high at s = 1 with an open cage and a small flame; origin at its eye (hang) or its foot."""
    with b.at(T(*p), S(s), T(0, 0, -1.12 if hang else 0)):
        b.lathe([(.05, 0), (.13, .05), (.18, .12), (.18, .15), (0, .15)], segs=6, mat=mat, smooth=15, caps=(True, False))
        b.lathe([(.16, .62), (.27, .62), (.27, .65), (.13, .82), (.09, .84), (.09, .93), (.11, .94), (.03, 1.0)], segs=6, mat=mat, smooth=15, caps=(True, True))
        for i in range(6):
            a = TAU * i / 6
            b.tube([(.17 * math.cos(a), .17 * math.sin(a), .14), (.25 * math.cos(a), .25 * math.sin(a), .63)], .010, segs=3, mat=mat, caps=(False, False))
        b.tube([(0, 0, .15), (0, 0, .28)], .018, segs=4, mat="brass", caps=(False, False))
        b.lathe([(0, .27), (.035, .31), (.042, .36), (.02, .45), (0, .50)], segs=6, mat="glow_gold", caps=(False, False))
        if hang:
            b.tube([(0, 0, .98), (0, 0, 1.12)], .012, segs=4, mat=mat, caps=(False, False))


# ---------------------------------------------------------------- lattice
def lattice(b, legs0, legs1, n, chord=.22, web=.14, mat="iron", web_mat=None, cross=False, rungs=True, lvl=0, faces=None,
            ratio=None, skip_ends=(False, False)):
    """Lattice mast or girder between two outlines of chords (lists of points in the same order, counter-clockwise
    seen from the end). Chords are angle bars, each face gets one diagonal (or a cross) and a rung per field."""
    k = len(legs0)
    A, B = [V(p) for p in legs0], [V(p) for p in legs1]
    c0, c1 = sum(A, V()) / k, sum(B, V()) / k
    web_mat = web_mat or mat
    ts = ratio or linspace(0, 1, n + 1)
    for i in range(k):
        p, q = A[i], B[i]
        if lvl:
            bar(b, p, q, chord, chord, mat, up=(p - c0), caps=False)
        else:
            e0, e1 = (A[(i + 1) % k] - p), (A[i - 1] - p)
            ang(b, p, q, chord, e0, e1, mat)
    for f in range(k) if faces is None else faces:
        g = (f + 1) % k
        mid = (A[f] + A[g]) / 2 - c0
        for s in range(n):
            p0, p1 = A[f].lerp(B[f], ts[s]), A[f].lerp(B[f], ts[s + 1])
            q0, q1 = A[g].lerp(B[g], ts[s]), A[g].lerp(B[g], ts[s + 1])
            inw = -(mid - (B[f] - A[f]).normalized() * mid.dot((B[f] - A[f]).normalized())).normalized() * .03
            dia = [(p0, q1)] if s % 2 == 0 else [(q0, p1)]
            if cross:
                dia = [(p0, q1), (q0, p1)]
            if rungs and not (s == 0 and skip_ends[0]):
                dia.append((p0, q0))
            if rungs and s == n - 1 and not skip_ends[1]:
                dia.append((p1, q1))
            for a, c in dia:
                a, c = a + inw, c + inw
                if lvl:
                    bar(b, a, c, web * .8, web * .5, web_mat, up=mid, caps=False)
                else:
                    ang(b, a, c, web, (c - a).cross(mid), -mid, web_mat)


def soft_rock(b, pts, r, seed=1, mat="dark", squash=.75, glow=None, glow_share=.0):
    """Lumps of coal or ore at the given points: rough octahedra, eight triangles each."""
    rng = random.Random(seed)
    groups = {}
    for p in pts:
        s = r * rng.uniform(.7, 1.25)
        rot = Matrix.Rotation(rng.uniform(0, TAU), 3, (rng.random() - .5, rng.random() - .5, 1))
        o = [V(v) * s * rng.uniform(.75, 1.2) for v in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        o = [rot @ V((v.x, v.y, v.z * squash)) + V(p) for v in o]
        key = glow if glow and rng.random() < glow_share else mat
        vs, fs = groups.setdefault(key, ([], []))
        k = len(vs)
        vs += o
        fs += [[k + i, k + (i + 1) % 4, k + 4] for i in range(4)] + [[k + (i + 1) % 4, k + i, k + 5] for i in range(4)]
    for m, (vs, fs) in groups.items():
        b.add(vs, fs, m, smooth=10)


def works(assets, moving=()):
    """Gives the iron of Mission 2 its own weathered material; `moving` names assets or nodes whose stains move along."""
    for name, a in assets.items():
        if a.material == "machine":
            a.material = "machine.works_rolling" if name in moving else "machine.works_iron"
        for n, nd in (a.nodes or {}).items():
            if nd.material is None and n.rstrip("_0123456789") in moving:
                nd.material = "machine.works_rolling"
    return assets
