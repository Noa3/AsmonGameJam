"""Sheets with free outlines: pierced plates, torn armour, pre-cut fragments, ragged cloth.

`geo.Build.plate` lays a quad grid on a rectangular patch. Everything here starts from a 2D outline in
metres (x to the viewer's right, y up) instead and puts the triangulated region on any surface:

    pos = on(P, width, height)                    # the same patch P(u, v) a plate uses
    sheet(b, pos, outline, holes=[slot, ...])     # plate with real holes
    sheet(b, torn(pos, jagged_line, .08), ...)    # its rim curls outwards along the jagged line
    solid(b, pos, pts, tris, keep, top, base)     # one relief layer of a fragment, fracture walls included
"""
import math
import random

from mathutils import Vector as V
from mathutils.geometry import delaunay_2d_cdt


# ------------------------------------------------------------------ 2D helpers
def inside(p, poly):
    x, y = p[0], p[1]
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-12)
    t = min(1, max(0, t))
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


def dist(p, line, closed=True):
    q = list(line) + ([line[0]] if closed else [])
    return min(seg_dist(p, a, b) for a, b in zip(q, q[1:]))


def area(poly):
    return .5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def ccw(poly):
    poly = [tuple(p[:2]) for p in poly]
    return poly if area(poly) > 0 else poly[::-1]


def inset(poly, d):
    """Mitred inset of a counter-clockwise outline; vertex i stays the partner of vertex i."""
    out = []
    n = len(poly)
    for i in range(n):
        a, p, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        u, w = V((p[0] - a[0], p[1] - a[1])), V((c[0] - p[0], c[1] - p[1]))
        u, w = u.normalized(), w.normalized()
        n1, n2 = V((-u.y, u.x)), V((-w.y, w.x))
        m = n1 + n2
        k = d / max(.35, m.dot(n1)) if m.length > 1e-6 else d
        out.append((p[0] + m.x * k, p[1] + m.y * k))
    return out


def jag(a, b, step=.09, amp=.028, seed=1):
    """Irregular crack from a to b, both ends included."""
    r = random.Random(seed)
    d = V((b[0] - a[0], b[1] - a[1]))
    n = max(2, round(d.length / step))
    q = V((-d.y, d.x)).normalized()
    out = [tuple(a)]
    walk = 0
    for i in range(1, n):
        t = (i + r.uniform(-.28, .28)) / n
        walk = walk * .45 + r.uniform(-1, 1)
        w = walk * amp * min(1, 2.2 * min(t, 1 - t) + .35) * (1 if i % 2 else -1 if r.random() < .6 else 1)
        out.append((a[0] + d.x * t + q.x * w, a[1] + d.y * t + q.y * w))
    return out + [tuple(b)]


def grid(poly, dx, dy=None, gap=.5, holes=()):
    """Grid points inside an outline that keep a distance to its border."""
    dy = dy or dx
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    out = []
    ny = max(1, round((max(ys) - min(ys)) / dy))
    nx = max(1, round((max(xs) - min(xs)) / dx))
    g = gap * min(dx, dy)
    for j in range(1, ny):
        for i in range(1, nx):
            p = (min(xs) + (max(xs) - min(xs)) * i / nx, min(ys) + (max(ys) - min(ys)) * j / ny)
            if inside(p, poly) and dist(p, poly) > g and all(not inside(p, h) and dist(p, h) > g for h in holes):
                out.append(p)
    return out


def cdt(loops, lines=(), pts=()):
    """Constrained Delaunay triangulation: (points, counter-clockwise triangles)."""
    vs, es = [], []
    for closed, group in ((True, loops), (False, lines)):
        for q in group:
            k = len(vs)
            vs += [V((p[0], p[1])) for p in q]
            es += [(k + i, k + i + 1) for i in range(len(q) - 1)] + ([(k + len(q) - 1, k)] if closed else [])
    vs += [V((p[0], p[1])) for p in pts]
    r = delaunay_2d_cdt(vs, es, [], 0, 1e-5)
    P = [(v.x, v.y) for v in r[0]]
    F = []
    for f in r[2]:
        a = area([P[i] for i in f])
        if abs(a) > 1e-9:
            F.append(tuple(f) if a > 0 else tuple(f)[::-1])
    return P, F


def centre(P, f):
    return sum(P[i][0] for i in f) / len(f), sum(P[i][1] for i in f) / len(f)


# ------------------------------------------------------------------ surfaces
def on(P, W, H):
    """pos(x, y, h) on the patch P(u, v) of `Build.plate`: x 0..W to the character's left, y 0..H up."""
    def pos(x, y, h=0.0):
        u, v = min(1, max(0, x / W)), min(1, max(0, 1 - y / H))
        e = 4e-3
        du = P(min(u + e, 1), v) - P(max(u - e, 0), v)
        dv = P(u, min(v + e, 1)) - P(u, max(v - e, 0))
        n = dv.cross(du)
        return P(u, v) + (n.normalized() * h if n.length > 1e-12 else V((0, 0, h)))
    return pos


def torn(pos, line, reach=.10, amp=.07, seed=3, closed=False):
    """The same surface, bent outwards near a torn line."""
    r = random.Random(seed)
    k = [(r.uniform(9, 17), r.uniform(0, 6)) for _ in range(2)]

    def f(x, y, h=0.0):
        d = dist((x, y), line, closed)
        w = max(0, 1 - d / reach) ** 1.7
        n = .55 + .45 * math.sin(k[0][0] * x + k[0][1]) * math.cos(k[1][0] * y + k[1][1])
        return pos(x, y, h + amp * w * n)
    return f


def petals(pos, c, n=7, r1=.28, r0=.13, seed=1, rho=.075):
    """Sheet steel torn open around c: cracks run outwards, the tongues between them roll up and out.

    Returns (hole outline, extra points, bent surface). r1: end of the cracks, r0: tips of the tongues,
    rho: bending radius. The metal keeps its length, it is rolled around rho, not stretched.
    """
    r = random.Random(seed)
    th = [2 * math.pi * (i + r.uniform(-.24, .24)) / n for i in range(n)]
    R = [r1 * r.uniform(.86, 1.16) for _ in range(n)]
    soft = [r.uniform(.55, 1.15) for _ in range(n)]
    hole, pts = [], []
    for i in range(n):
        a, z = th[i], th[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
        q, w = R[i], R[(i + 1) % n]
        tip = r0 * r.uniform(.75, 1.5)
        for t, k in ((0, 1), (.07, .55 + .1 * r.random()), (.22, .16 * r.random()), (.45, -.04 + .2 * r.random()), (.68, .22 * r.random()), (.90, .5 + .15 * r.random())):
            base = q + (w - q) * t
            k = tip + (base - tip) * k
            hole.append((c[0] + k * math.cos(a + (z - a) * t), c[1] + k * math.sin(a + (z - a) * t)))
        for t in (.25, .5, .75):
            for k in (.40, .68, .94):
                k = tip + (q + (w - q) * t - tip) * k
                pts.append((c[0] + k * math.cos(a + (z - a) * t), c[1] + k * math.sin(a + (z - a) * t)))

    def bent(x, y, h=0.0):
        dx, dy = x - c[0], y - c[1]
        d = math.hypot(dx, dy)
        a = (math.atan2(dy, dx) - th[0]) % (2 * math.pi) + th[0]
        i = max(k for k in range(n) if th[k] <= a + 1e-6)
        z = th[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
        t = (a - th[i]) / (z - th[i])
        edge = R[i] + (R[(i + 1) % n] - R[i]) * t
        if d >= edge or d < 1e-6:
            # the plate around the hole bulges a little as well
            return pos(x, y, h + .022 * math.exp(-((d - edge) / .05) ** 2) if d > edge else h)
        g = min(2.3, (edge - d) / rho * soft[i])
        k = rho / soft[i]
        rr = edge - k * math.sin(g) + h * math.sin(g)
        up = .022 + k * (1 - math.cos(g)) + h * math.cos(g)
        return pos(c[0] + dx / d * rr, c[1] + dy / d * rr, up)
    return hole, pts, bent


def sheet(b, pos, outer, holes=(), lines=(), step=.12, pts=None, t=.03, mat="iron", wall="gun", back_mat="dark",
          bevel=.004, smooth=26, band=None, band_mat="brass", back=True):
    """Plate of thickness t over the outline, pierced by the holes. band: width of a flush metal border."""
    outer = ccw(outer)
    holes = [ccw(h) for h in holes]
    loops = [outer] + holes
    if band:
        lines = list(lines) + [inset(outer, band) + [inset(outer, band)[0]]]
    P, F = cdt(loops, lines, grid(outer, step, holes=holes) if pts is None else pts)
    F = [f for f in F if inside(centre(P, f), outer) and not any(inside(centre(P, f), h) for h in holes)]
    n = len(P)
    vs = [pos(x, y, 0) for x, y in P] + [pos(x, y, -t) for x, y in P]
    inner = inset(outer, band) if band else None
    fs, ms, hid, flat = [], [], [], []
    count = {}
    for f in F:
        fs.append(list(f))
        ms.append(band_mat if band and not inside(centre(P, f), inner) else mat)
        hid.append(False)
        flat.append(True)
        for a, c in zip(f, f[1:] + f[:1]):
            count[(a, c)] = count.get((a, c), 0) + 1
        if back:
            fs.append([i + n for i in reversed(f)])
            ms.append(back_mat)
            hid.append(True)
            flat.append(False)
    for a, c in count:
        if (c, a) not in count:
            fs.append([a + n, c + n, c, a])
            ms.append(wall)
            hid.append(False)
            flat.append(False)
    return b.add(vs, fs, ms, bevel=bevel, hidden=hid, smooth=smooth, angle=50, puv=[*P, *P], psize=[None] * len(fs), flat=flat)


def border(b, pos, outer, w=.03, h=.012, mat="brass", closed=True, base=-.004, bevel=.002):
    """Raised metal border along the inside of an outline (or along an open line)."""
    if closed:
        outer = ccw(outer)
        inn = inset(outer, w)
    else:
        inn = []
        for i, p in enumerate(outer):
            a, c = outer[max(i - 1, 0)], outer[min(i + 1, len(outer) - 1)]
            d = V((c[0] - a[0], c[1] - a[1])).normalized()
            inn.append((p[0] - d.y * w, p[1] + d.x * w))
    rings = [[pos(*q, base), pos(*q, h), pos(*p, h), pos(*p, base)] for p, q in zip(outer, inn)]
    if closed:
        rings.append(rings[0])
    return b.loft(rings, mat=mat, closed=False, caps=(False, False), bevel=bevel, smooth=24)


def hash2(x, y, k=0):
    """Repeatable pseudo random pair in -1..1 for a point."""
    r = random.Random(f"{x:.3f},{y:.3f},{k}")
    return r.uniform(-1, 1), r.uniform(-1, 1)


def solid(b, pos, P, F, keep, top, base, mat="iron", rim=None, cut=None, bands=(), band_mats=(), back=None,
          edge=None, smooth=28, side=1, cover=None, tone=None):
    """One layer of a fragment: top faces, outer rim, fracture walls down to `base`, optional back.

    P, F: triangulation of the whole layer. keep(i, c): face belongs to this fragment. top(x, y): height.
    mat: name or fn(centre). rim: surface of walls on the outline of the layer, cut: of fracture walls
    (an edge that another fragment shares). bands: heights between top and base of cut walls.
    side=-1 builds the layer on the back (heights count backwards from `base`). cover(centre): top face is
    hidden under another layer and left out. tone: 0..1, equal for fragments that must look like one plate.
    """
    layer = {}
    for i, f in enumerate(F):
        for a, c in zip(f, f[1:] + f[:1]):
            layer[(a, c)] = i
    mine = [i for i, f in enumerate(F) if keep(i, centre(P, f))]
    own = set(mine)
    vs, ix, uv = [], {}, []

    def vid(i, h):
        key = (i, round(h, 5))
        if key not in ix:
            ix[key] = len(vs)
            vs.append(pos(*P[i], h))
            uv.append(P[i])
        return ix[key]
    H = [top(*p) for p in P]
    fs, ms, ed, hid, flat = [], [], [], [], []

    def face(ids, m, e=0, h=False, fl=True):
        ids = list(dict.fromkeys(ids))
        if len(ids) < 3:
            return
        fs.append(ids if side > 0 else ids[::-1])
        ms.append(m)
        ed.append(e)
        hid.append(h)
        flat.append(fl)
    for i in mine:
        f = F[i]
        c = centre(P, f)
        if not (cover and cover(c)):
            face([vid(k, H[k]) for k in f], mat(c) if callable(mat) else mat, int(bool(edge and edge(c))))
        if back:
            face([vid(k, base) for k in reversed(f)], back, 0, False)
        for a, q in zip(f, f[1:] + f[:1]):
            j = layer.get((q, a))
            if j in own:
                continue
            if j is None:
                if rim:
                    face([vid(a, base), vid(q, base), vid(q, H[q]), vid(a, H[a])], rim, 0, False, False)
            elif cut:
                hs = [None, *bands, base]
                mm = list(band_mats) or [cut] * (len(hs) - 1)
                for h0, h1, m in zip(hs, hs[1:], mm):
                    face([vid(a, h1), vid(q, h1), vid(q, H[q] if h0 is None else h0), vid(a, H[a] if h0 is None else h0)],
                         m, 0, False, False)
    if not fs:
        return None
    piece = b.add(vs, fs, ms, hidden=hid, smooth=smooth, puv=uv, psize=[None] * len(fs), flat=flat)
    if len(piece["f"]) == len(ed):
        piece["edge"] = ed
    if tone is not None:
        piece["rnd"] = tone
    return piece
