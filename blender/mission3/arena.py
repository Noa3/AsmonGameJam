"""M3-ARENA: ornamental duel court for the Blue Rapier fight (Mission 3).

Metres, Z up, origin of the court at its centre on the walking surface (z = 0); the backdrop stands on
the +Y side. The court is the 60 m inlay of the round finale platform (finale_floor, r = 30 m, top at
z = 0): the floor rests on it (bedding at z = -0.03, marble top at z = 0 +- 1.5 mm).

PLAN. The clock tower stands behind the circle, an arcade bends around the court on both sides of it. One bay
covers 2 * BAY_A = 14.67 degrees of a circle with R = 23.5 m; its ends are cut on the radius, so bays close without a wedge.
Everything within 20 m of the centre stays free (40 m circle). game/scenes/test/ArenaReview.gd holds the placement.
  tower            0, 24.85        bay k (0, 1, ..)   angle +-(8.2 + 7.33 + 14.67 k) degrees, radius 23.308, front to the centre
  columns          at the bay ends, angle +-(8.2 + 14.67 k), radius 23.5; the first one is engaged in the tower wall
  balustrade       43 pieces on r = 28.85 from one flank of the tower to the other, a pedestal at both ends

Assets (front = -Y)
  arena_floor        60 m marble floor, compass star, brass fillets, crystal boss   (stone + metal nodes)
  arena_tower        38.6 m clock tower, origin at ground under its centre, dial facing -Y
  arena_column       fluted column 9.0 m, origin at the foot centre (stands on the terrace, z = 1.1)
  arena_arch         arcade bay, 6.0 m between the column axes, wall 1.2 m deep, walk with two balustrades on top.
                     Origin on the terrace (z = 1.1) under the bay centre; walk at 13.05. Same front and back.
  arena_arch_end     closes the last bay over its column, origin = column axis, body towards +X; turn 180 degrees for the other wing
  arena_balcony      terrace bay under the arcade, 3.0 m deep, 1.1 m high, origin at ground under the bay centre
  arena_stairs       landing and six steps at the end of the terrace, origin = column axis, descending towards +X
  arena_balustrade   railing 4.0 m long, rail 0.96 m high, post with a ball (1.4 m) on the +X end
  arena_pedestal     end pier of a railing, 1.8 m
  arena_lamp         lamp post 3.4 m, origin at the foot
  arena_banner       banner on its rod, origin at the rod centre, wall 0.30 m behind it, cloth hangs 3.1 m
  arena_brazier      bronze brazier, 1.3 m

MOVING NODES of arena_tower (pivot = node origin, axis = engine Z, clockwise for the viewer is negative):
  hand_hour, hand_minute   0 = twelve o'clock
  gear_1 .. gear_4         18, 12, 21, 9 teeth; 1 drives 2, 2 drives 3, 1 drives 4. Speed = -18 / teeth * speed of gear_1
                           for 2 and 4, +18 / 21 for 3. In mesh at rotation 0.

COLLISION (local Blender axes, metres; engine X = x, Y = z, Z = -y). Table COLLISION below, written to
game/assets/models/mission3/arena_collision.json:
  boxes      [centre x, y, z, size x, y, z]        cylinders  [x, y, foot z, radius, height]
  floor: cylinder r 29.8 below z = 0. Tower: plinth, portal, shaft, clock stage, belfry. Column: pedestal box and shaft cylinder.
  Arch: two piers, lintel over the crown, both parapets of the walk; the opening of the arch stays free.
  Terrace, stairs (ramp as three boxes), balustrade and pedestal: boxes. Lamp, brazier: cylinders. Banner: none.
Run: blender/run.sh blender/build_assets.py -- mission3/arena [asset ...]
"""
import json
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector as V

from aegis.assets import Asset, Node
from aegis.geo import R, S, T, lerp, linspace

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("env", "enemies"):
    sys.path.insert(0, os.path.join(HERE, "..", _p))
from envlib import block  # noqa: E402
from lowpoly import RUNE  # noqa: E402  emblem of the enemy army, changed there for all models

TAU = math.tau
RNG = np.random.default_rng

RIM = 29.80
R_MED = 1.05
R_STAR = 2.24
STAR_LONG, STAR_SHORT = 18.9, 12.2
GAP = .009

BAY_R = 23.5                                   # column axes stand on this radius
BAY_A = math.asin(3.0 / BAY_R)                 # half the angle of one 6 m bay
MITRE = math.tan(BAY_A) / 3.0                  # a bay widens by this share per metre away from the court


# ---------------------------------------------------------------- masonry helpers
def face(b, ang, fn):
    """Run fn on a square body's face: ang 0 = front (-Y), 90 = +X, 180 = +Y, 270 = -X."""
    with b.at(R("Z", ang)):
        fn()


def around(b, fn):
    for ang in (0, 90, 180, 270):
        face(b, ang, fn)


def sheet(b, vs, fs, mat, uv, smooth=20):
    """Flat faces with env UV in metres."""
    return b.add(vs, fs, mat, smooth=smooth, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))


def quad(b, x0, x1, y0, y1, z, mat="limestone", up=True, nx=1, ny=1):
    """Horizontal face, UV = plan position."""
    xs, ys = linspace(x0, x1, nx + 1), linspace(y0, y1, ny + 1)
    vs = [(x, y, z) for x in xs for y in ys]
    fs = [[i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1] for i in range(nx) for j in range(ny)]
    sheet(b, vs, fs if up else [f[::-1] for f in fs], mat, [(x, y) for x, y, _ in vs])


def course(b, path, prof, mat="limestone", rng=None, stone=0.0, closed=False, gap=0.0, caps=False, smooth=22):
    """Dressed stones along a plan line: the profile [(out, z), ..] (bottom to top) swept with mitred corners.

    Outwards is on the right-hand side of the path. stone = length of one stone (0 = one piece), corner stones
    go around the corner. gap needs a wall behind it. caps closes the free ends of an open path.
    """
    P = [V((x, y)) for x, y in path]
    n = len(P)
    m = n if closed else n - 1
    seg = [(P[(i + 1) % n] - P[i]) for i in range(m)]
    L = [d.length for d in seg]
    N = [V((d.y, -d.x)).normalized() for d in seg]
    off = []
    for i in range(n):
        if not closed and i in (0, n - 1):
            off.append(N[0] if i == 0 else N[-1])
        else:
            a, c = N[i - 1], N[i % m]
            off.append((a + c) / (1 + a.dot(c)))
    at = [0.0]
    for x in L:
        at.append(at[-1] + x)
    total = at[-1]
    cuts = []
    if stone:
        for i in range(m):
            c0, c1 = closed or i > 0, closed or i < m - 1          # corner at this end of the side?
            k = max(1, round(L[i] / stone))
            units = k if c0 == c1 else k + .5
            w = L[i] / units
            first = .5 if c0 else 1.0
            for j in range(k if (c0 or c1) else k - 1):
                d = w * (first + j)
                if rng is not None:
                    d += w * rng.uniform(-.10, .10)
                if L[i] - d > .05:
                    cuts.append(at[i] + d)

    def station(s):
        """Plan point, mitre direction and run length."""
        if closed:
            s0 = s % total
        else:
            s0 = min(max(s, 0), total)
        i = next(k for k in range(m) if s0 <= at[k + 1] + 1e-9)
        t = (s0 - at[i]) / L[i]
        if t < 1e-6:
            return P[i], off[i], s
        if t > 1 - 1e-6:
            return P[(i + 1) % n], off[(i + 1) % n], s
        return P[i].lerp(P[(i + 1) % n], t), N[i], s
    if not cuts:
        spans = [(0.0, total)]
    elif closed:
        spans = [(a, c) for a, c in zip(cuts, cuts[1:] + [cuts[0] + total])]
    else:
        spans = list(zip([0.0] + cuts, cuts + [total]))
    corners = [x + k * total for k in range(2 if closed else 1) for x in at]
    nq = len(prof)
    for a, c in spans:
        g0 = gap / 2 if cuts and (closed or a > 0) else 0.0
        g1 = gap / 2 if cuts and (closed or c < total) else 0.0
        ss = [a + g0] + [x for x in corners if a + g0 + 1e-4 < x < c - g1 - 1e-4] + [c - g1]
        ss = [x for k, x in enumerate(ss) if k == 0 or x - ss[k - 1] > 1e-5]
        vs, uv, fs, ed = [], [], [], []
        for s in ss:
            p, o, u = station(s)
            run = prof[0][1]
            for k, (out, z) in enumerate(prof):
                if k:
                    run += math.hypot(out - prof[k - 1][0], z - prof[k - 1][1])
                q = p + o * out
                vs.append((q.x, q.y, z))
                uv.append((u, run))
        for i in range(len(ss) - 1):
            for k in range(nq - 1):
                fs.append([i * nq + k, (i + 1) * nq + k, (i + 1) * nq + k + 1, i * nq + k + 1])
                ed.append(1 if math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]) < .045 else 0)
        if caps and not closed:
            if a == 0:
                fs.append(list(range(nq)))
                ed.append(0)
            if c == total:
                fs.append([(len(ss) - 1) * nq + k for k in range(nq)][::-1])
                ed.append(0)
        pc = sheet(b, vs, fs, mat, uv, smooth)
        if len(pc["edge"]) == len(ed):
            pc["edge"] = ed


def square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def cut(op, band, sill=.17):
    """Hole in the wall behind a surround of this width and a sill block. Corners of the wall must not hide far
    below the stones: their occlusion is black and would smear over the whole field."""
    k = band - .03
    return op[0], op[1] + 2 * k, op[2] - sill, op[3], op[4] + k


def wall(b, x0, x1, z0, z1, h, ops=(), mat="ashlar", dz=2.2, dx=2.4, n=8, inward=False, lines=()):
    """Wall face at y = -h looking to -Y with arched openings (centre x, width, sill, spring, rise), one row of them.

    lines: further heights with corners, just above and below a moulding in front of the wall.
    """
    zs = {z0, z1} | set(lines)
    for cx, w, sill, spring, rise in ops:
        zs |= {max(z0, sill), spring, min(spring + rise + .30, z1)}
    zs = sorted(zs)
    zz = [zs[0]]
    for z in zs[1:]:
        if z - zz[-1] < 1e-4:
            continue
        k = math.ceil((z - zz[-1]) / dz)
        a = zz[-1]
        zz += [lerp(a, z, (i + 1) / k) for i in range(k)]
    xs, cols = sorted({x0, x1} | {o[0] + s * o[1] / 2 for o in ops for s in (-1, 1)}), []
    for a, c in zip(xs, xs[1:]):
        op = next((o for o in ops if abs((a + c) / 2 - o[0]) < o[1] / 2), None)
        k = 1 if op else max(1, math.ceil((c - a) / dx))
        cols += [(lerp(a, c, i / k), lerp(a, c, (i + 1) / k), op) for i in range(k)]
    polys, late = [], []               # the strips above an arch come last: their narrow shape would darken the shared corners
    for a, c, op in cols:
        for u, v in zip(zz, zz[1:]):
            if op:
                cx, w, sill, spring, rise = op
                zt = min(spring + rise + .30, z1)
                if u >= sill - 1e-5 and v <= zt + 1e-5:
                    continue
            polys.append([(a, u), (c, u), (c, v), (a, v)])
        if op:
            pts = [(cx - w / 2 * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
            late += [[p, q, (q[0], zt), (p[0], zt)] for p, q in zip(pts, pts[1:])]
    vs, fs = [], []
    for p in polys + late:
        k = len(vs)
        vs += [(x, -h, z) for x, z in p]
        f = list(range(k, k + len(p)))
        fs.append(f[::-1] if inward else f)
    sheet(b, vs, fs, mat, [(x, z) for x, _, z in vs])


def surround(b, op, h, band=.24, proj=.05, deep=.42, n=8, rng=None, mat="limestone", stone=.55, key=True, jambs=True, ch=.016, long=1.5):
    """Dressed stones around an arched opening: face, chamfers and the reveal behind it, every stone with its own tone."""
    cx, w, sill, spring, rise = op
    a = w / 2
    rows = []                          # (inner, outer) pairs of the stones, clockwise from the left foot
    nj = max(1, round((spring - sill) / stone)) | 1 if jambs else 0        # odd: short stones at both ends
    zj = linspace(sill, spring, nj + 1) if nj else []

    def jamb(s, i):
        d = band * (long if i % 2 else 1.0)
        return [((cx + s * a, z), (cx + s * (a + d), z)) for z in (zj[i], zj[i + 1])]
    for i in range(nj):
        rows.append(jamb(-1, i))

    def arc(t):
        c, q = -math.cos(t), math.sin(t)
        return (cx + a * c, spring + rise * q), (cx + (a + band) * c, spring + (rise + band) * q)
    for i in range(n):
        rows.append([arc(math.pi * i / n), arc(math.pi * (i + 1) / n)])
    for i in range(nj)[::-1]:
        rows.append(jamb(1, i)[::-1])
    y = -h
    for st in rows:
        vs, fs = [], []
        for p, q in st:
            d = V((q[0] - p[0], q[1] - p[1])).normalized()
            p, q = V(p), V(q)
            for r, yy in ((p, y + deep), (p, y - proj + ch), (p + d * ch, y - proj), (q - d * ch, y - proj), (q, y - proj + ch), (q, y + .01)):
                vs.append((r.x, yy, r.y))
        fs = [[k, 6 + k, 7 + k, k + 1] for k in range(5)]
        pc = b.add(vs, fs, mat, smooth=20)
        pc["edge"] = [0, 1, 0, 1, 0]
    if key:
        r0, r1 = spring + rise - .01, spring + rise + band * 1.35
        k0, k1 = band * .36, band * .50
        block(b, [(cx - k0, r0), (cx + k0, r0), (cx + k1, r1), (cx - k1, r1)], y - proj - .05, y + .10, mat=mat, rng=rng, ch=.018, jitter=0)


def leaf(b, op, y, mat, n=7):
    """Flat filling of an arched opening: glass or boards, looking to -Y."""
    cx, w, sill, spring, rise = op
    a = w / 2 + .01
    vs = [(cx - a, y, sill), (cx + a, y, sill)] + [(cx + a * math.cos(math.pi * i / n), y, spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    sheet(b, vs, [list(range(len(vs)))], mat, [(x, z) for x, _, z in vs])


def corbel(b, x, h, prof, w, mat="limestone"):
    """Bracket stone on a wall face at y = -h: [(out, z), ..] is its curved front from the foot to the bed it carries."""
    n = len(prof)
    vs = [(x + s * w / 2, -h - o, z) for s in (-1, 1) for o, z in prof] + [(x + s * w / 2, -h + .02, prof[-1][1]) for s in (-1, 1)]
    fs = [[k, n + k, n + k + 1, k + 1] for k in range(n - 1)]
    fs += [list(range(n)) + [2 * n], [2 * n + 1] + list(range(2 * n - 1, n - 1, -1))]
    b.add(vs, fs, mat, smooth=40)


def warp(b):
    """Cut the ends of a bay on the radius of the court: it widens away from the centre."""
    for p in b.pieces:
        p["v"][:, 0] *= 1 + p["v"][:, 1] * MITRE


def rail(b, x0, x1, y, z0, z1, w, ch=.022, mat="limestone"):
    """Chamfered stone bar along X."""
    o = [(-w / 2, z0), (-w / 2, z1 - ch), (-w / 2 + ch, z1), (w / 2 - ch, z1), (w / 2, z1 - ch), (w / 2, z0)]
    pc = b.loft([[(x, y + q, z) for q, z in o] for x in (x0, x1)], mat=mat, smooth=20)
    for k in (1, 3):
        pc["edge"][k] = 1


FINE = [(.084, 0), (.084, .05), (.054, .10), (.093, .27), (.083, .37), (.046, .50), (.084, .57), (.084, .62)]
PLAINER = [(.084, 0), (.056, .09), (.093, .28), (.082, .38), (.046, .50), (.084, .62)]
PLAIN = [(.082, 0), (.050, .11), (.092, .29), (.046, .50), (.082, .62)]


def baluster(b, x, y, z0, h=.62, prof=FINE, segs=8):
    with b.at(T(x, y, z0)):
        b.lathe([(r, z * h / .62) for r, z in prof], segs=segs, mat="limestone", caps=(False, False), smooth=45)


def pier(b, x, y, z0, w, h, d=None, ball=0.0, cap=.14, over=.05):
    """Pedestal: foot, die and a weathered cap; optionally a stone ball."""
    d = d or w
    path = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    course(b, path, [(.03, z0), (.03, z0 + .13), (0, z0 + .16), (0, z0 + h - cap - .03), (over * .6, z0 + h - cap), (over, z0 + h - cap + .03),
                     (over, z0 + h - .04), (over - .025, z0 + h - .015), (-min(w, d) * .48, z0 + h)], closed=True, smooth=18)
    i = min(w, d) * .48
    quad(b, x - w / 2 + i, x + w / 2 - i, y - d / 2 + i, y + d / 2 - i, z0 + h)
    if ball:
        with b.at(T(x, y, z0 + h - .02), S(ball)):
            b.lathe([(.62, 0), (.44, .18), (.50, .30), (.86, .55), (1.0, .98), (.84, 1.45), (.42, 1.76), (0, 1.84)], segs=10, mat="limestone", caps=(False, False), smooth=50)


def strip(b, p, q, w, z0, z1, mat="brass", ch=None):
    """Chamfered brass fillet on the floor from p to q (2D points), width w, top z1; no underside."""
    ch = min(w * .28, (z1 - z0) * .6) if ch is None else ch
    p, q = V((p[0], p[1], 0)), V((q[0], q[1], 0))
    d = (q - p).normalized()
    s = V((-d.y, d.x, 0))
    prof = [(-w / 2, z1 - ch), (-w / 2 + ch, z1), (w / 2 - ch, z1), (w / 2, z1 - ch)]
    vs = [e + s * a + V((0, 0, z)) for e in (p, q) for a, z in prof]
    pc = b.add(vs, [[k + 1, k, 4 + k, 5 + k] for k in range(3)], mat, smooth=20)
    pc["edge"] = [1, 0, 1]


def brass_ring(b, r0, r1, z1, n, ch=.008, mat="brass"):
    """Brass fillet as a full circle; as fine as the slabs beside it, or the joint opens between two chords."""
    b.lathe([(r1, z1 - ch), (r1 - ch, z1), (r0 + ch, z1), (r0, z1 - ch)], segs=n, mat=mat, caps=(False, False), smooth=20)


def sector(r0, r1, a0, a1, gap=GAP, n=1):
    """Slab outline of an annular sector with real joints, counter-clockwise."""
    ri, ro = r0 + gap / 2, r1 - gap / 2

    def arc(r, a, c, m):
        return [(r * math.cos(a + (c - a) * k / m), r * math.sin(a + (c - a) * k / m)) for k in range(m + 1)]
    di = (gap / 2) / max(ri, .08)
    do = (gap / 2) / max(ro, .08)
    return arc(ri, a0 + di, a1 - di, n) + arc(ro, a1 - do, a0 + do, n)


def slab(b, outline, z, thick, mat="marble", rng=None, jitter=0.0, smooth=4, worn=0.0):
    """Flat stone on the floor: top face at z (+-jitter), walls down by thick. 10 triangles per 4-gon.

    worn > 0 (sectors): the arrises along the two radial joints are rounded off and hold dirt. The walls along
    the arcs are left out, they stand in a 9 mm joint that nobody can look into.
    """
    area = sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(outline, outline[1:] + outline[:1]))
    if area < 0:
        outline = outline[::-1]        # counter-clockwise, so the top faces up
    n = len(outline)
    zt = z + (rng.uniform(-jitter, jitter) if rng is not None and jitter else 0.0)
    radial = [i for i in range(n) if abs(math.hypot(*outline[i]) - math.hypot(*outline[(i + 1) % n])) > .02]
    top = [V(p) for p in outline]
    if worn:
        for i in radial:
            j = (i + 1) % n
            d = (V(outline[j]) - V(outline[i])).normalized()
            for k in (i, j):
                top[k] = top[k] + V((-d.y, d.x)) * worn
        thick = worn * .9
    vs = [(p.x, p.y, zt) for p in top] + [(x, y, zt - thick) for x, y in outline]
    puv = [(p.x, p.y) for p in top] + list(outline)
    sides = radial if worn else range(n)
    fs = [list(range(n))] + [[n + i, n + (i + 1) % n, (i + 1) % n, i] for i in sides]
    b.add(vs, fs, [mat] + ["mortar" if worn else mat] * (len(fs) - 1), smooth=smooth, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))


# ---------------------------------------------------------------- floor
def ray(b, ang, r0, shoulder, tip, w0, w1, rng):
    """One point of the compass star: two marble slabs either side of the axis, raised 6 mm."""
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)

    def P(x, y):
        return (c * x - s * y, s * x + c * y)
    j = .005
    for sg in (1, -1):
        o = [P(r0, sg * j), P(r0, sg * (w0 - j)), P(shoulder, sg * (w1 - j)), P(tip, sg * j * 2)]
        if sg < 0:
            o = o[::-1]
        slab(b, o, .006, .045, "marble", rng, .0008)


def floor_stone(b):
    rng = np.random.default_rng(3)
    # dark bedding under the joints (only seen through the 9 mm joints)
    k = 48
    vs = [(0, 0, -.030)] + [(RIM * math.cos(TAU * i / k), RIM * math.sin(TAU * i / k), -.030) for i in range(k)]
    b.add(vs, [[0, 1 + i, 1 + (i + 1) % k] for i in range(k)], "char", smooth=10)
    rings = [(R_MED, R_STAR, 8, 0), (2.24, 6.0, 8, 0), (6.0, 11.6, 16, 11.25), (11.6, 19.25, 24, 7.5),
             (19.25, 20.55, 32, 0), (20.65, 23.05, 24, 3.0), (23.05, 25.45, 24, 10.5), (25.45, 27.65, 24, 3.0),
             (27.72, RIM, 48, 0)]
    for r0, r1, n, rot in rings:
        for i in range(n):
            a0, a1 = math.radians(rot + 360.0 * i / n), math.radians(rot + 360.0 * (i + 1) / n)
            # fine arcs: straight chords of rings with different stone counts left gaps of up to 45 cm
            slab(b, sector(r0, r1, a0, a1, n=max(1, round(360.0 / n / 3.75))), 0.0, .032, "marble", rng, .0012, worn=.015)
    for k in range(8):
        ray(b, 45.0 * k, R_STAR, 5.2, STAR_LONG, 0.55, 1.95, rng)
        ray(b, 45.0 * k + 22.5, R_STAR, 3.6, STAR_SHORT, 0.42, 1.28, rng)


def star_edges(b, ang, r0, shoulder, tip, w0, w1):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)

    def P(x, y):
        return (c * x - s * y, s * x + c * y)
    for sg in (1, -1):
        strip(b, P(r0, sg * w0), P(shoulder, sg * w1), .075, 0.0, .013, "brass", .009)
        strip(b, P(shoulder, sg * w1), P(tip, sg * .02), .075, 0.0, .013, "brass", .009)


def floor_metal(b):
    # centre medallion with the Aether boss (low, flush with the floor)
    b.lathe([(1.05, -.03), (1.05, -.002), (1.03, .010), (.47, .010), (.45, .018), (.35, .018)], segs=32,
            mat="brass", caps=(False, False), smooth=30)
    b.lathe([(.35, .010), (.335, .034), (.25, .056), (.12, .068), (0, .074)], segs=16, mat="crystal",
            caps=(False, False), smooth=45)
    for r0, r1, n in ((2.12, 2.24, 48), (19.13, 19.26, 96), (20.54, 20.67, 96), (27.58, 27.73, 96)):
        brass_ring(b, r0, r1, .011, n)
    for k in range(8):
        star_edges(b, 45.0 * k, R_STAR, 5.2, STAR_LONG, 0.55, 1.95)
        star_edges(b, 45.0 * k + 22.5, R_STAR, 3.6, STAR_SHORT, 0.42, 1.28)


# ---------------------------------------------------------------- clock tower
# half widths: shaft, buttresses below and above the string course, clock stage, its corner strips, belfry, portal front, plinth
HS, B1, B2, HC, BC, HL, PY, HP = 3.60, 4.05, 3.85, 4.35, 4.47, 2.15, 4.60, 4.35
BI, CI = 2.80, 3.74                            # inner edges of the buttresses and of the corner strips
ZP, ZM, ZB, ZK, ZC, ZT = 1.30, 8.50, 16.30, 17.35, 17.95, 26.50       # plinth, string course, bed mould, corbel bed, clock stage, cornice
ZR, ZL, ZS = 27.50, 29.45, 33.12               # eaves of the skirt roof, belfry floor, eaves of the spire
DIAL_Z, DIAL_R, DIAL_Y = 22.20, 3.30, -4.20
WALK = 1.1 + 13.05                             # walk of the arcade above the court
WALK_Y = 24.85 - BAY_R * math.cos(math.radians(8.2))      # its axis on the flank of the tower, metres towards the court

# openings (centre x, width, sill, spring, rise) per side of the shaft; the walk meets the two flanks at a door
DOOR = (0, 2.5, .0, 3.05, 1.25)
LOW = {0: [(0, .85, 6.25, 7.40, .42)], 90: [(1.35, .80, 4.3, 5.9, .40)], 180: [(-1.0, .80, 3.0, 4.6, .40)], 270: [(-1.35, .80, 5.2, 6.8, .40)]}
MID = {0: [(-.95, .84, 10.6, 13.5, .42), (.95, .84, 10.6, 13.5, .42)], 90: [(-WALK_Y, .90, WALK, 15.45, .45), (1.45, .80, 10.4, 12.2, .40)],
       180: [(-1.0, .80, 12.2, 14.0, .40), (1.2, .80, 9.9, 11.6, .40)], 270: [(WALK_Y, .90, WALK, 15.45, .45), (-1.45, .80, 11.2, 13.0, .40)]}
LANCETS = [(-1.45, 1.30, 19.3, 23.4, .65), (1.45, 1.30, 19.3, 23.4, .65)]
BELL = (0, 2.0, 30.25, 31.20, .95)


def corner_path(h, out, inner):
    """Buttress on the corner (-, -): from the left flank around the corner to the front."""
    return [(-h, -inner), (-out, -inner), (-out, -out), (-inner, -out), (-inner, -h)]


def plan(h, out, inner):
    """Whole outline of the shaft with its four corner buttresses, counter-clockwise."""
    one = [(-out, -out), (-inner, -out), (-inner, -h), (inner, -h), (inner, -out)]
    rot = [lambda x, y: (x, y), lambda x, y: (-y, x), lambda x, y: (-x, -y), lambda x, y: (y, -x)]
    return [f(*p) for f in rot for p in one]


def buttress(b, h, out, inner, z0, z1, rng, long=.98, short=.56, step=.66, t=.03):
    """Corner buttress (-, -): corner stones, long and short in turn on both faces, and ashlar fields beside them.

    The fields begin below the short stones and have their corners at the height of short stones only.
    """
    n = round((z1 - z0) / step)
    zz = [lerp(z0, z1, i / n) for i in range(n + 1)]
    for i in range(n):
        a, c = zz[i], zz[i + 1]
        lx, ly = (long, short) if i % 2 else (short, long)
        tt = t + rng.uniform(-.006, .006)
        course(b, [(-out, -out + ly), (-out, -out), (-out + lx, -out)], [(-.01, a - .006), (tt, a + .020), (tt, c - .020), (-.01, c + .006)], caps=True)        # ends overlap: no slit
    e = -out + short - .03
    for first, path in ((1, [(-h, -inner), (-out, -inner), (-out, e)]), (0, [(e, -out), (-inner, -out), (-inner, -h)])):
        rows = [i for i in range(first, n, 2)]
        rows = rows[::2] + ([rows[-1]] if len(rows) % 2 == 0 else [])
        course(b, path, [(0, z0 - .05)] + [(0, (zz[i] + zz[i + 1]) / 2) for i in rows] + [(0, z1 + .05)], "ashlar")


def hip_roof(b, secs, nx=4, hip=.10, sides=4):
    """Four tiled slopes through (half width, z) sections, hips covered with ridge tiles."""
    def f():
        vs, uv, run = [], [], 0.0
        for j, (h, z) in enumerate(secs):
            if j:
                run += math.hypot(h - secs[j - 1][0], z - secs[j - 1][1])
            for i in range(nx + 1):
                x = lerp(-h, h, i / nx)
                vs.append((x, -h, z))
                uv.append((x, run))
        fs = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(len(secs) - 1) for i in range(nx)]
        sheet(b, vs, fs, "roof", uv, 30)
        b.tube([(-h, -h, z + .02) for h, z in secs], hip, segs=6, mat="terracotta", caps=(True, True))
        b.pieces[-1]["smooth"] = 60
    around(b, f)
    h, z = secs[0]                     # eaves: edge of the tiles and boarded soffit
    course(b, square(h), [(-.62, z - .07), (-.03, z - .07)], "timber", closed=True)
    course(b, square(h), [(-.03, z - .07), (0, z)], "terracotta", closed=True)


def tower_shaft(b, rng):
    # plinth, interrupted by the portal
    way = [(2.25, -HP), (HP, -HP), (HP, HP), (-HP, HP), (-HP, -HP), (-2.25, -HP)]
    course(b, way, [(.06, 0), (.06, .56), (.04, .58)], rng=rng, stone=1.5)
    course(b, way, [(.04, .58), (.06, .60), (.06, 1.06), (.03, 1.10), (-.30, ZP + .02)], rng=rng, stone=1.35)
    for ang in (0, 90, 180, 270):
        face(b, ang, lambda: wall(b, -BI, BI, ZP - .02, ZM + .1, HS, [cut(o, .20) for o in LOW[ang]], lines=(ZM - .09,)))
        face(b, ang, lambda: wall(b, -BI, BI, ZM + .1, ZK + .02, HS, [cut(o, .20, 0 if o[2] == WALK else .17) for o in MID[ang]], lines=(ZM + .42, ZB - .07, ZB + .22)))

        def f():
            for x0, x1 in ((-BI, -2.25), (2.25, BI)) if ang == 0 else ((-BI, BI),):       # the portal stands between
                quad(b, x0, x1, -B1 - .01, -HS + .02, ZP + .015)
            buttress(b, HS, B1, BI, ZP, ZM, rng)
            buttress(b, HS, B2, BI, ZM + .46, ZB, rng, .86, .50)
            course(b, corner_path(HS, B2, BI), [(0, ZB - .02), (0, ZK + .02)], "ashlar")
            for op in LOW[ang] + MID[ang]:
                door = op[2] == WALK
                surround(b, op, HS, .20, .05, .40, 7, rng, stone=.60)
                if not door:
                    block(b, [(op[0] - op[1] / 2 - .23, op[2] - .20), (op[0] + op[1] / 2 + .23, op[2] - .20), (op[0] + op[1] / 2 + .23, op[2]), (op[0] - op[1] / 2 - .23, op[2])],
                          -HS - .12, -HS + .41, rng=rng, ch=.02, jitter=0)
                else:
                    quad(b, op[0] - .46, op[0] + .46, -HS - .1, -HS + .42, WALK + .01)
                    leaf(b, op, -HS + .38, "planks")
        face(b, ang, f)
    # string course: the buttresses step back above it
    course(b, plan(HS, B1, BI), [(.0, ZM - .06), (.07, ZM), (.12, ZM + .05), (.12, ZM + .19), (.09, ZM + .22), (-.21, ZM + .50)], rng=rng, stone=1.5, closed=True)


def portal(b, rng):
    """Porch of two recessed orders in front of the shaft; the door stands 0.9 m deep."""
    course(b, [(-2.25, -HS), (-2.25, -PY)], [(0, 0), (0, 2.5), (0, 5.0)], "ashlar")
    course(b, [(2.25, -PY), (2.25, -HS)], [(0, 0), (0, 2.5), (0, 5.0)], "ashlar")
    wall(b, -2.25, 2.25, 0, 4.95, PY, [cut((0, 3.1, 0, 3.05, 1.55), .36, 0)], n=12)
    surround(b, (0, 3.1, 0, 3.05, 1.55), PY, .36, .05, .36, 13, rng, stone=.61, long=1.35)
    surround(b, DOOR, PY - .34, .32, 0, .56, 11, rng, stone=.61, key=False, long=1.0)
    u = [(-2.25, -HS), (-2.25, -PY), (2.25, -PY), (2.25, -HS)]
    course(b, u, [(0, 4.86), (.05, 4.92), (.05, 5.04), (.14, 5.12), (.14, 5.26), (.11, 5.30), (-.10, 5.38)], rng=rng, stone=1.2)
    vs = [(-2.15, -PY + .1, 5.38), (2.15, -PY + .1, 5.38), (2.15, -HS, 5.86), (-2.15, -HS, 5.86), (-2.15, -HS, 5.38), (2.15, -HS, 5.38)]
    sheet(b, vs, [[0, 1, 2, 3], [0, 3, 4], [1, 5, 2]], "slate", [(p[0], p[1] + p[2]) for p in vs])
    block(b, [(-1.3, 0), (1.3, 0), (1.3, .16), (-1.3, .16)], -PY - .06, -PY + .95, rng=rng, ch=.025, jitter=0)
    for s in (-1, 1):                  # two leaves of boards
        pts = [(s * .015, .16), (s * 1.27, .16)] + [(s * 1.27 * math.cos(math.pi / 2 * i / 5), 3.05 + 1.27 * math.sin(math.pi / 2 * i / 5)) for i in range(5)] + [(s * .015, 4.32)]
        vs = [(x, -PY + .88, z) for x, z in pts]
        sheet(b, vs, [list(range(len(vs)))[::s]], "planks", [(x + 3, z) for x, _, z in vs])
    quad(b, -1.2, 1.2, -PY + .9, -HS, .16)


def corbel_table(b, rng):
    """The clock stage is 0.75 m wider than the shaft: eight brackets on every side carry its bed course."""
    course(b, plan(HS, B2, BI), [(0, ZB - .04), (.07, ZB + .02), (.07, ZB + .14), (0, ZB + .20)], rng=rng, stone=1.8, closed=True)
    q = [(0, ZB + .22), (.20, ZB + .28), (.34, ZB + .42), (.40, ZB + .58), (.58, ZB + .66), (.71, ZB + .82), (.75, ZK)]

    def f():
        for i in range(8):
            corbel(b, -3.5 + i * 1.0, HS, q, .36)
    around(b, f)
    course(b, square(HC), [(-.78, ZK), (.12, ZK), (.18, ZK + .05), (.18, ZK + .24), (.14, ZK + .30), (.14, ZK + .44), (.0, ZC)], rng=rng, stone=1.5, closed=True)


HOLE, HOLE_R = (0.0, -1.20), .86               # opening in the dial that shows the wheelwork (dial-local)


def dial_plate(b):
    """Dial of pale honed marble: dull enough to stay readable against the sun."""
    hx, hy = HOLE
    vs, fs = [], []
    n = 48
    for i in range(n):
        a = TAU * i / n
        c, s = math.cos(a), math.sin(a)
        k = hx * c + hy * s            # distance from the middle of the opening to the rim of the dial
        r = -k + math.sqrt(k * k - (hx * hx + hy * hy) + 3.32 ** 2)
        for q in (HOLE_R, lerp(HOLE_R, r, .5), r):
            vs.append((hx + q * c, DIAL_Y, DIAL_Z + hy + q * s))
    for i in range(n):
        j = (i + 1) % n
        fs += [[3 * i + k, 3 * i + k + 1, 3 * j + k + 1, 3 * j + k] for k in range(2)]
    sheet(b, vs, fs, "marble", [(x * .8, z * .8) for x, _, z in vs])


def clock_stage(b, rng):
    for ang in (90, 180, 270):
        def f():
            wall(b, -CI, CI, ZC - .02, ZT, HC, [cut(o, .24, 0) for o in LANCETS], lines=(19.0, ZT - .2))
            for op in LANCETS:
                surround(b, op, HC, .24, .05, .45, 8, rng, stone=.82, long=1.35)
            course(b, [(-2.5, -HC), (2.5, -HC)], [(0, 19.02), (.10, 19.08), (.10, 19.22), (-.46, 19.32)], rng=rng, stone=1.3, caps=True)
        face(b, ang, f)
    # front: wall around the round opening of the dial
    hw, hh = CI, (ZT - ZC) / 2 + .01
    cz = (ZT + ZC) / 2
    ang = sorted({TAU * i / 48 for i in range(48)} | {math.atan2(sz * hh + cz - DIAL_Z, sx * hw) % TAU for sx in (-1, 1) for sz in (-1, 1)})
    vs, fs = [], []
    for t in ang:
        c, q = math.cos(t), math.sin(t)
        up = (cz + hh - DIAL_Z) if q > 0 else (DIAL_Z - cz + hh)
        rt = min(hw / max(abs(c), 1e-6), up / max(abs(q), 1e-6))
        vs += [((DIAL_R + .36) * c, -HC, DIAL_Z + (DIAL_R + .36) * q), (max(rt, DIAL_R + .37) * c, -HC, DIAL_Z + max(rt, DIAL_R + .37) * q)]
    n = len(ang)
    fs = [[2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)] for i in range(n)]
    sheet(b, vs, fs, "ashlar", [(x, z) for x, _, z in vs])
    dial_plate(b)
    # ring of 24 dressed stones around it
    for i in range(24):
        vs = []
        for k in range(3):
            t = -TAU * (i + k / 2) / 24
            c, q = math.cos(t), math.sin(t)
            vs += [(r * c, y, DIAL_Z + r * q) for r, y in ((DIAL_R, -HC + .30), (DIAL_R, -HC - .09), (DIAL_R + .02, -HC - .11), (DIAL_R + .35, -HC - .11), (DIAL_R + .37, -HC - .09), (DIAL_R + .37, -HC + .01))]
        pc = b.add(vs, [[6 * k + j, 6 * k + 6 + j, 6 * k + 7 + j, 6 * k + j + 1] for k in range(2) for j in range(5)], "limestone", smooth=20)
        pc["edge"] = [0, 1, 0, 1, 0] * 2
    block(b, [(-.20, DIAL_Z + 3.22), (.20, DIAL_Z + 3.22), (.30, DIAL_Z + 3.95), (-.30, DIAL_Z + 3.95)], -HC - .22, -HC + .2, rng=rng, ch=.022, jitter=0)

    def strips():                      # rusticated corner strips
        m = 9
        for i in range(m):
            a, c = lerp(ZC - .18, ZT - .1, i / m), lerp(ZC - .18, ZT - .1, (i + 1) / m)
            course(b, corner_path(HC, BC, CI), [(-.03, a - .004), (0, a + .024), (0, c - .024), (-.03, c + .004)])
    around(b, strips)
    # cornice on brackets
    course(b, square(BC), [(-.15, ZT - .18), (.05, ZT - .10), (.05, ZT + .10), (.12, ZT + .18), (.12, ZT + .46), (.50, ZT + .46), (.55, ZT + .51), (.55, ZT + .66), (.63, ZT + .78),
                           (.63, ZT + .86), (.60, ZT + .89), (-.30, ZT + 1.0)], rng=rng, stone=1.7, closed=True)

    def f():
        for i in range(11):
            corbel(b, -4.3 + i * .86, BC + .12, [(0, ZT + .20), (.20, ZT + .26), (.32, ZT + .36), (.34, ZT + .46)], .24)
    around(b, f)


def belfry(b, rng):
    hip_roof(b, [(4.74, ZR), (4.02, ZR + .42), (3.30, ZR + .98), (2.72, ZR + 1.60), (2.28, ZR + 2.15)])
    for sx in (-1, 1):                 # stone balls on the corners of the cornice
        for sy in (-1, 1):
            pier(b, sx * 4.72, sy * 4.72, ZT + .84, .46, .70, ball=.20)
    course(b, square(HL + .10), [(.0, ZL - .25), (.06, ZL - .1), (.06, ZL + .22), (.0, ZL + .28), (-.10, ZL + .34)], rng=rng, stone=1.4, closed=True)
    t = .46

    def f():
        wall(b, -HL, HL, ZL + .3, ZS - .61, HL, [cut(BELL, .26, 0)], n=10, dx=9)
        wall(b, -HL + t, HL - t, ZL + .3, ZS - .1, HL - t, [BELL], n=10, dx=9, inward=True)
        surround(b, BELL, HL, .26, .05, t + .01, 10, rng, stone=.65, long=1.0)
        block(b, [(-1.16, BELL[2] - .14), (1.16, BELL[2] - .14), (1.16, BELL[2] + .02), (-1.16, BELL[2] + .02)], -HL - .11, -HL + t + .03, rng=rng, ch=.02, jitter=0)
        for i in range(3):
            a, c = lerp(ZL + .32, ZS - .55, i / 3), lerp(ZL + .32, ZS - .55, (i + 1) / 3)
            course(b, [(-HL, -1.62), (-HL - .07, -1.62), (-HL - .07, -HL - .07), (-1.62, -HL - .07), (-1.62, -HL)], [(-.03, a - .004), (0, a + .02), (0, c - .02), (-.03, c + .004)])
    around(b, f)
    i = HL - t
    quad(b, -i, i, -i, i, ZL + .55, "slate")
    quad(b, -i, i, -i, i, ZS - .12, "timber", up=False)
    course(b, square(HL + .07), [(-.06, ZS - .62), (.05, ZS - .54), (.05, ZS - .42), (.14, ZS - .34), (.30, ZS - .30), (.34, ZS - .25), (.34, ZS - .12), (.38, ZS - .06), (.0, ZS)],
           rng=rng, stone=1.5, closed=True)
    hip_roof(b, [(2.72, ZS + .04), (2.24, ZS + .36), (1.72, ZS + .96), (1.18, ZS + 1.86), (.64, ZS + 3.0), (.17, ZS + 4.15)], nx=3, hip=.08)


def tower_env(b):
    rng = RNG(21)
    tower_shaft(b, rng)
    portal(b, rng)
    corbel_table(b, rng)
    clock_stage(b, rng)
    belfry(b, rng)


# ---------------------------------------------------------------- clock: dial, hands, wheels
NUMERAL = "rubber"                             # dull black, mirrors nothing


def flat_ring(b, r0, r1, z, mat, segs=48, c=(0, 0)):
    with b.at(T(c[0], c[1], 0)):
        b.lathe([(r1, z), (r0, z)], segs=segs, mat=mat, caps=(False, False))


def bead_ring(b, r0, r1, d, mat, segs=48, c=(0, 0), ch=.02):
    """Raised ring: outer wall, top with two chamfers, inner wall."""
    with b.at(T(c[0], c[1], 0)):
        b.lathe([(r1, 0), (r1, d - ch), (r1 - ch, d), (r0 + ch, d), (r0, d - ch), (r0, 0)], segs=segs, mat=mat, caps=(False, False), smooth=50)


def bar2(b, p, q, w, z, mat, d=0.0):
    """Painted stroke from p to q on the dial; d > 0 gives it raised sides."""
    p, q = V(p), V(q)
    u = (q - p).normalized()
    s = V((-u.y, u.x)) * w / 2
    o = [p - s, q - s, q + s, p + s]
    vs = [(v.x, v.y, z + d) for v in o]
    fs = [[0, 1, 2, 3]]
    if d:
        vs += [(v.x, v.y, z) for v in o]
        fs += [[4 + k, 4 + (k + 1) % 4, (k + 1) % 4, k] for k in range(4)]
    b.add(vs, fs, mat, smooth=20)


def dial(b):
    """Metal of the dial: black hour figures and minute track, brass bezel and rim of the opening for the wheels."""
    hx, hy = HOLE
    bead_ring(b, 3.06, 3.34, .11, "brass")
    flat_ring(b, 3.00, 3.07, .010, NUMERAL)
    bead_ring(b, HOLE_R - .02, HOLE_R + .11, .05, "brass", 40, HOLE)        # the hour hand passes 5 mm above it
    for r in (2.94, 2.77):
        flat_ring(b, r - .014, r + .014, .012, NUMERAL)
    flat_ring(b, 1.98, 2.03, .012, NUMERAL)
    for i in range(60):
        a = TAU * i / 60
        c, s = math.cos(a), math.sin(a)
        five = i % 5 == 0
        bar2(b, (2.77 * c, 2.77 * s), (2.94 * c, 2.94 * s), .085 if five else .030, .013, NUMERAL)
    for i in range(24):                # fine rays of the inner field
        a = TAU * (i + .5) / 24
        c, s = math.cos(a), math.sin(a)
        r0 = .62
        while math.hypot(r0 * c - hx, r0 * s - hy) < HOLE_R + .16 and r0 < 1.98:
            r0 += .04
        if r0 < 1.7:
            bar2(b, (r0 * c, r0 * s), (1.98 * c, 1.98 * s), .022, .011, "brass")
    flat_ring(b, .56, .62, .012, NUMERAL, 32)
    # hour figures, upright towards the rim: (thick strokes, thin strokes) in a cell of height 1, half width
    I = ([((0, -.5), (0, .5))], [], .125)
    F = ([((-.27, .5), (0, -.5))], [((.27, .5), (.02, -.5))], .33)
    X10 = ([((-.25, .5), (.25, -.5))], [((.25, .5), (-.25, -.5))], .31)
    table = [[X10, I, I], [I], [I, I], [I, I, I], [I, I, I, I], [F], [F, I], [F, I, I], [F, I, I, I], [I, X10], [X10], [X10, I]]
    H, R0 = .64, 2.40
    for k, glyphs in enumerate(table):
        a = math.radians(90 - 30 * k)
        width = sum(g[2] * 2 for g in glyphs) * H
        sq = min(1.0, .98 / width)     # VIII is set narrower
        x = -width * sq / 2
        with b.at(T(R0 * math.cos(a), R0 * math.sin(a), .012) @ R("Z", -30 * k)):
            for thick, thin, half in glyphs:
                ox = x + half * H * sq
                for strokes, w in ((thick, .115), (thin, .045)):
                    for p, q in strokes:
                        bar2(b, (ox + p[0] * H * sq, p[1] * H), (ox + q[0] * H * sq, q[1] * H), w * (.5 + .5 * sq), 0, NUMERAL, .022)
                x += half * 2 * H * sq
            for s in (-1, 1):
                bar2(b, (-width * sq / 2 - .01, s * H / 2), (width * sq / 2 + .01, s * H / 2), .034, .001, NUMERAL, .022)


def spade(b, r0, r1, r2, tip, w, t, mat):
    """Clock hand with a leaf between r1 and r2; a raised ridge down the middle catches the light."""
    o = [(-w * .42, r0), (-w * .42, r1), (-w, lerp(r1, r2, .35)), (-w * .30, r2), (-.012, tip)]
    vs = [(x, y, 0) for x, y in o] + [(0, y, t) for _, y in o] + [(-x, y, 0) for x, y in o]
    fs = []
    for k in range(4):
        fs += [[k, 5 + k, 6 + k, k + 1], [5 + k, 10 + k, 11 + k, 6 + k]]
    vs += [(x, y, -.03) for x, y in o] + [(-x, y, -.03) for x, y in o]
    for k in range(4):
        fs += [[15 + k, k, k + 1, 16 + k], [10 + k, 20 + k, 21 + k, 11 + k]]
    fs += [[0, 15, 20, 10, 5]]
    b.add(vs, fs, mat, smooth=10)


def on_dial(off):
    return T(0, DIAL_Y - off, DIAL_Z) @ R("X", 90)


def hand_hour(b):
    """Points to twelve at rotation 0; pivot at the dial centre, axis = engine Z."""
    with b.at(on_dial(.085)):
        spade(b, -.50, .95, 1.62, 2.00, .30, .035, "navy")
        b.lathe([(.25, -.03), (.25, .03), (.20, .055), (0, .06)], segs=16, mat="navy", caps=(False, False), smooth=30)


def hand_minute(b):
    with b.at(on_dial(.175)):
        spade(b, -.85, 1.75, 2.35, 2.90, .20, .035, "navy")
        bar2(b, (0, -.95), (0, -.55), .30, -.02, "navy", .05)
        b.lathe([(.18, -.03), (.18, .03), (.14, .06), (.09, .07), (.07, .11), (0, .12)], segs=14, mat="brass", caps=(False, False), smooth=30)


MODULE = .05                                   # pitch diameter per tooth
GEARS = {  # centre (x, y) in the dial plane, teeth, spokes, front and thickness behind the dial, metal
    "gear_1": ((-.30, -.98), 18, 5, .13, .06, "brass"),
    "gear_2": ((.420, -.771), 12, 4, .13, .16, "gold"),
    "gear_3": ((.250, -1.578), 21, 6, .23, .06, "brass"),
    "gear_4": ((-.620, -1.574), 9, 3, .13, .06, "copper"),
}


def mesh_phase():
    """Turn of every wheel in degrees so that teeth stand in gaps at rotation 0."""
    ph = {"gear_1": 0.0}
    for a, c in (("gear_1", "gear_2"), ("gear_2", "gear_3"), ("gear_1", "gear_4")):
        (ax, ay), na = GEARS[a][0], GEARS[a][1]
        (cx, cy), nc = GEARS[c][0], GEARS[c][1]
        th = math.degrees(math.atan2(cy - ay, cx - ax))
        da = (ph[a] - th) / (360 / na)
        ph[c] = (.5 - da) * 360 / nc + th + 180
    return ph


def make_gear(name):
    def f(b):
        (px, py), teeth, spokes, back, t, mat = GEARS[name]
        rp = MODULE * teeth / 2
        ro, rf, ri = rp + MODULE * .9, rp - MODULE * 1.05, rp * .70
        n = teeth * 4
        with b.at(T(0, DIAL_Y, DIAL_Z) @ R("X", 90), T(px, py, -back), R("Z", mesh_phase()[name])):
            ring = []
            for i in range(n):         # tooth centred on angle 0: narrow tip, wide foot
                k = i % 4
                a = TAU / teeth * (i // 4 + (-.11, .11, .30, .70)[k])
                ring.append(((ro, ro, rf, rf)[k], a))
            rows = [[(q * math.cos(a), q * math.sin(a), z) for q, a in ring] for z in (-t, 0)]
            rows += [[(ri * math.cos(a), ri * math.sin(a), z) for _, a in ring] for z in (0, -t)]
            b.loft(rows, mat=mat, caps=(False, False), smooth=22)
            for i in range(spokes):
                a = TAU * i / spokes
                c, s = math.cos(a), math.sin(a)
                bar2(b, (c * rp * .15, s * rp * .15), (c * ri * 1.03, s * ri * 1.03), rp * .17, -t * .8, mat, t * .65)
            b.lathe([(rp * .30, -t), (rp * .30, .01), (rp * .22, .03), (rp * .12, .03), (rp * .12, .06), (0, .065)], segs=10, mat=mat, caps=(False, False), smooth=30)
    return f


def wheelwork(b):
    """Room behind the opening of the dial: iron plate of the movement, arbors and posts."""
    with b.at(T(0, DIAL_Y, DIAL_Z) @ R("X", 90), T(HOLE[0], HOLE[1], 0)):
        b.lathe([(HOLE_R + .22, -.42), (HOLE_R + .22, -.001)][::-1], segs=24, mat="iron", caps=(False, False))
        b.lathe([(HOLE_R + .23, -.42), (0, -.42)], segs=24, mat="iron", caps=(False, False))
        for x, y, w in ((-.55, 0, .09), (.60, 0, .09), (0, .55, .08)):
            p, q = ((x, -.85), (x, .85)) if w > .08 else ((-.85, y), (.85, y))
            bar2(b, p, q, w, -.38, "iron", .05)
    with b.at(T(0, DIAL_Y, DIAL_Z) @ R("X", 90)):
        for (px, py), teeth, _, back, t, _ in GEARS.values():
            b.cyl((px, py, -.42), (px, py, -back - t + .01), .035, segs=6, mat="steel", bevel=0, caps=(False, False))


def window_iron(b, op, y, nx, nz):
    """Old glass with iron glazing bars, looking to -Y."""
    cx, w, sill, spring, rise = op
    leaf(b, op, y, "pane", 7)
    with b.at(T(0, y - .03, 0) @ R("X", 90)):
        for i in range(1, nx):
            x = lerp(-w / 2, w / 2, i / nx)
            bar2(b, (cx + x, sill), (cx + x, spring + rise * math.sqrt(1 - (2 * x / w) ** 2)), .05, 0, "iron", .025)
        for j in range(1, nz + 1):
            z = lerp(sill, spring, j / nz)
            bar2(b, (cx - w / 2, z), (cx + w / 2, z), .05 if j == nz else .035, 0, "iron", .02)


def wall_lantern(b, x, y, z):
    """Small bracket lamp, 0.75 m: wall plate, arm, four panes under a cap."""
    b.cyl((x, y + .02, z), (x, y - .05, z), .13, segs=8, mat="iron", bevel=0)
    b.tube([(x, y, z - .05), (x, y - .22, z - .10), (x, y - .40, z + .04), (x, y - .42, z + .12)], .022, segs=5, mat="iron", caps=(False, False))
    with b.at(T(x, y - .42, z - .34), R("Z", 45)):
        b.lathe([(0, -.06), (.05, -.04), (.13, .02), (.19, .40), (.24, .41), (.24, .44), (.09, .56), (.05, .60), (0, .62)], segs=4,
                mats=["iron", "iron", "glass", "iron", "iron", "iron", "iron", "iron"], caps=(False, False), smooth=5)
        for i in range(4):
            a = math.radians(90 * i)
            c, s = math.cos(a), math.sin(a)
            b.tube([(.135 * c, .135 * s, .02), (.195 * c, .195 * s, .40)], .013, segs=3, mat="iron", caps=(False, False))


def door_iron(b):
    y = -PY + .88
    for s in (-1, 1):
        for z in (.75, 2.75):
            with b.at(T(s * .66, y - .018, z)):
                b.box((1.16, .03, .11), "iron", bevel=.01)
        with b.at(T(s * .20, y - .01, 1.75) @ R("X", 90)):
            b.lathe([(.09, 0), (.09, .03), (.04, .05), (0, .06)], segs=8, mat="brass", caps=(False, False), smooth=30)
        b.tube([(s * .20 + .11 * math.cos(a), y - .07, 1.66 + .11 * math.sin(a)) for a in linspace(0, TAU, 11)], .018, segs=5, mat="brass", caps=(False, False))
    with b.at(T(0, y - .02, 2.2)):
        b.box((.07, .04, 4.0), "iron", bevel=.01)


def trim_static(b):
    """All static metal of the tower in one node: dial, glazing, door iron, lanterns, bell and finial."""
    with b.at(on_dial(0)):
        dial(b)
        b.lathe([(.20, 0), (.20, .06), (.10, .10), (.07, .10), (.07, .20)], segs=12, mat="brass", caps=(False, False), smooth=30)
    for sx in (-1, 1):                 # Aether crystals in brass settings in the corners around the dial
        for sz in (-1, 1):
            with b.at(T(sx * 3.02, -HC, DIAL_Z + sz * 3.45) @ R("X", 90)):
                b.lathe([(.38, 0), (.38, .05), (.32, .10), (.22, .07), (.18, .07)], segs=14, mat="brass", caps=(False, False), smooth=30)
                b.lathe([(.19, .06), (.13, .13), (0, .16)], segs=8, mat="crystal", caps=(False, False), smooth=8)
    for ang in (0, 90, 180, 270):
        def f():
            for op in LOW[ang] + MID[ang]:
                if op[2] != WALK:
                    window_iron(b, op, -HS + .37, 2, 4)
            if ang:
                for op in LANCETS:
                    window_iron(b, op, -HC + .42, 3, 6)
        face(b, ang, f)
    door_iron(b)
    for s in (-1, 1):
        wall_lantern(b, s * 3.42, -B1, 3.6)
    # bell on its yoke between the side walls of the belfry
    b.cyl((-1.75, 0, 32.25), (1.75, 0, 32.25), .10, segs=8, mat="wood", bevel=0, caps=(False, False))
    with b.at(T(0, 0, 32.25)):
        b.box((.95, .30, .36), "wood", bevel=.02)
        b.lathe([(.55, -1.62), (.72, -1.62), (.70, -1.52), (.56, -1.30), (.47, -1.00), (.42, -.62), (.34, -.42), (.14, -.34), (.10, -.18)], segs=16, mat="brass",
                caps=(False, False), smooth=40)
        b.lathe([(.66, -1.60), (.50, -1.25), (.36, -.60), (0, -.45)][::-1], segs=12, mat="dark", caps=(False, False), smooth=40)
        b.cyl((0, 0, -.5), (0, 0, -1.70), .035, segs=6, mat="iron", bevel=0)
    with b.at(T(0, 0, ZS + 3.90)):     # finial of the spire
        b.lathe([(.36, 0), (.36, .10), (.20, .26), (.10, .30), (.21, .42), (.27, .58), (.21, .74), (.07, .84), (.045, 1.05), (.10, 1.10), (.035, 1.16), (0, 1.60)],
                segs=12, mat="brass", caps=(False, False), smooth=35)


def column(b):
    rng = np.random.default_rng(5)
    # pedestal: three moulded stone blocks
    with b.at(T(0, 0, .11)):
        b.box((1.66, 1.66, .22), "limestone", bevel=.028)
    with b.at(T(0, 0, .46)):
        b.box((1.44, 1.44, .48), "limestone", bevel=.022)
    with b.at(T(0, 0, .78)):
        b.box((1.60, 1.60, .20), "limestone", bevel=.03)
    # attic base (torus, scotia, torus), limestone
    b.lathe([(.70, .88), (.76, .92), (.76, .98), (.70, 1.02), (.64, 1.04), (.60, 1.08), (.58, 1.14), (.60, 1.20),
             (.66, 1.24), (.66, 1.28), (.60, 1.32), (.50, 1.345)], segs=24, mat="limestone", caps=(False, False), smooth=35)
    # fluted shaft: 18 hollow flutes between sharp arrises, entasis from r .585 to .50
    nf = 18
    rings = []
    for z, r in ((1.34, .585), (3.4, .568), (5.7, .535), (7.72, .500)):
        ring = []
        for i in range(nf):
            for f, d in ((0, 0), (.26, .040), (.74, .040)):
                a = TAU * (i + f) / nf
                ring.append(((r - d) * math.cos(a), (r - d) * math.sin(a), z))
        rings.append(ring)
    b.loft(rings, mat="limestone", caps=(False, False), smooth=34)
    # capital: astragal, necking, echinus, abacus
    b.lathe([(.43, 7.715), (.535, 7.715), (.56, 7.75), (.535, 7.79), (.515, 7.80), (.53, 7.94), (.64, 8.08), (.76, 8.28), (.80, 8.40), (.74, 8.47)],
            segs=24, mat="limestone", caps=(False, False), smooth=35)
    with b.at(T(0, 0, 8.73)):
        b.box((1.52, 1.52, .54), "limestone", bevel=.045)


# ---------------------------------------------------------------- arcade
HALF, WT = 3.0, .60                            # half a bay, half the wall
SPR, AR = 9.22, 2.20                           # springing above the terrace, radius of the arch
ZA = 12.06                                     # architrave
TOP = 13.05                                    # walk
PAR = .80                                      # axis of the balustrades on the walk
ENTABLATURE = [(0, ZA), (.05, ZA + .04), (.05, ZA + .18), (.09, ZA + .22), (.09, ZA + .28), (.02, ZA + .31), (.02, ZA + .66), (.07, ZA + .71), (.07, ZA + .76), (.37, ZA + .76),
               (.41, ZA + .80), (.41, ZA + .90), (.46, TOP - .03), (.44, TOP)]
CONSOLE = [(.02, ZA + .34), (.10, ZA + .38), (.15, ZA + .50), (.27, ZA + .58), (.31, ZA + .68), (.31, ZA + .76)]
IMPOST = [(-.12, 9.0), (.06, 9.0), (.10, 9.03), (.10, 9.13), (.07, 9.19), (.06, SPR - .005), (-.02, SPR)]


def arch(b):
    """Arcade bay: 1.2 m wall with a stone vault ring, entablature on brackets, walk with a balustrade on both sides."""
    rng = RNG(7)
    for ang in (0, 180):
        with b.at(R("Z", ang)):
            wall(b, -HALF, HALF, SPR - .04, ZA, WT, [(0, 2 * AR + .82, SPR - .04, SPR, AR + .41)], n=18, dx=1.5)
            surround(b, (0, 2 * AR, SPR, SPR, AR), WT, .44, .05, WT, 15, rng, jambs=False, key=False, ch=.022)
            course(b, [(-HALF, -WT), (-AR, -WT), (-AR, 0)], IMPOST)
            course(b, [(AR, 0), (AR, -WT), (HALF, -WT)], IMPOST)
            course(b, [(-HALF, -WT), (HALF, -WT)], ENTABLATURE, rng=rng, stone=1.5)
            for i in range(6):
                corbel(b, -2.5 + i, WT, CONSOLE, .22)
            for s in (-1, 1):
                with b.at(T(s * 2.16, -WT, 11.60) @ R("X", 90)):
                    b.lathe([(.27, 0), (.27, .04), (.23, .06), (.17, .02), (.10, .05), (0, .06)], segs=12, mat="limestone", caps=(False, False), smooth=30)
            quad(b, -HALF, HALF, -WT - .45, 0, TOP - .001, "marble", nx=4)
            # the rails stop at the face of the pedestal: an end inside it would be black and darken the whole bar
            x0, x1 = (-HALF, HALF - .175) if ang == 0 else (-HALF + .175, HALF)
            rail(b, x0, x1, -PAR, TOP, TOP + .12, .25)
            rail(b, x0, x1, -PAR, TOP + .74, TOP + .88, .27, .028)
            for i in range(9):
                baluster(b, -2.44 + i * .59, -PAR, TOP + .12, prof=PLAIN, segs=6)
            pier(b, HALF * (1 if ang == 0 else -1), -PAR, TOP, .36, 1.06)
    # keystone through the whole wall
    block(b, [(-.17, SPR + AR - .06), (.17, SPR + AR - .06), (.27, ZA + .03), (-.27, ZA + .03)], -WT - .17, WT + .17, rng=rng, ch=.024, jitter=0)
    warp(b)


def arch_end(b):
    """Return of the arcade over its last column: wall, entablature and parapet run around the end."""
    rng = RNG(8)
    e = .64
    u = [(0, -WT), (e, -WT), (e, WT), (0, WT)]
    course(b, u, IMPOST)
    for i in range(5):
        a, c = lerp(SPR, ZA + .01, i / 5), lerp(SPR, ZA + .01, (i + 1) / 5)
        course(b, u, [(-.01, a - .004), (.012, a + .024), (.012, c - .024), (-.01, c + .004)], rng=rng, stone=.9 if i % 2 else 1.3)
    course(b, u, ENTABLATURE, rng=rng, stone=1.2)
    for ang in (0, 180):
        with b.at(R("Z", ang)):
            corbel(b, .36 if ang == 0 else -.36, WT, CONSOLE, .22)
    with b.at(R("Z", 90)):
        corbel(b, -.34, e, CONSOLE, .22)
        corbel(b, .34, e, CONSOLE, .22)
    quad(b, 0, e + .45, -WT - .45, WT + .45, TOP - .001, "marble", ny=2)
    for s in (-1, 1):                  # corner blocks take up the rails of the bay
        pier(b, .42, s * PAR, TOP, 1.10, 1.14, .42, over=.05)
    with b.at(T(.84, 0, 0) @ R("Z", 90)):
        rail(b, -.585, .585, 0, TOP, TOP + .12, .25)
        rail(b, -.585, .585, 0, TOP + .74, TOP + .88, .27, .028)
        for x in (-.39, 0, .39):
            baluster(b, x, 0, TOP + .12, prof=PLAIN, segs=6)


# ---------------------------------------------------------------- terrace, stairs, railings
TD, TH = 1.42, 1.1                             # half depth of the terrace wall, height
FOOT = [(.07, 0), (.07, .17), (.04, .20), (0, .22)]
NOSE = [(0, TH - .24), (.07, TH - .17), (.09, TH - .14), (.09, TH - .03), (.06, TH), (-.34, TH)]


def terrace_side(b, path, rng):
    course(b, path, FOOT, rng=rng, stone=1.5)
    course(b, path, [(0, .20), (0, TH - .22)], "ashlar")
    course(b, path, NOSE, rng=rng, stone=1.2)


def balcony(b):
    """Terrace bay under the arcade with a balustrade between the pedestals of the columns."""
    rng = RNG(9)
    for ang in (0, 180):
        with b.at(R("Z", ang)):
            terrace_side(b, [(-HALF, -TD), (HALF, -TD)], rng)
    for i in range(4):
        x0, x1 = lerp(-HALF, HALF, i / 4), lerp(-HALF, HALF, (i + 1) / 4)
        quad(b, x0 + (.005 if i else 0), x1 - (.005 if i < 3 else 0), -TD + .34, TD - .34, TH, "marble")
    rail(b, -2.24, 2.24, 0, TH, TH + .14, .28)
    rail(b, -2.24, 2.24, 0, TH + .76, TH + .91, .30, .03)
    for i in range(9):
        baluster(b, -1.96 + i * .49, 0, TH + .14, prof=PLAINER)
    warp(b)


def stairs(b):
    """Landing under the last column and six steps down to the court between two sloping cheeks."""
    rng = RNG(13)
    land, n, tread, rise = 1.45, 6, .32, TH / 6
    foot = land + n * tread
    for ang in (0, 180):
        with b.at(R("Z", ang)):
            terrace_side(b, [(0, -TD), (land, -TD)] if ang == 0 else [(-land, -TD), (0, -TD)], rng)
    quad(b, 0, land - .30, -TD + .34, TD - .34, TH, "marble", ny=2)
    for i in range(n + 1):             # treads with a rounded nose, from the landing down
        z = TH - i * rise
        x0 = land - .32 + i * tread
        if i == n:
            break
        vs = [(x0, -1.12, z), (x0 + tread, -1.12, z), (x0 + tread + .02, -1.12, z - .02), (x0 + tread + .02, -1.12, z - .05), (x0 + tread, -1.12, z - .06), (x0 + tread, -1.12, z - rise)]
        vs += [(x, 1.12, zz) for x, _, zz in vs]
        sheet(b, vs, [[k, k + 1, 7 + k, 6 + k] for k in range(5)], "limestone", [(y, x + zz) for x, y, zz in vs])
    for s in (-1, 1):
        y0, y1 = sorted((s * 1.08, s * (TD + .05)))
        o = [(land - .16, 0), (foot + .02, 0), (foot + .02, .46), (land + .02, TH + .34), (land - .16, TH + .34)]
        with b.at(Matrix(((1, 0, 0, 0), (0, 0, -1, y1), (0, 1, 0, 0), (0, 0, 0, 1)))):
            b.prism(o, y1 - y0, mat="limestone", bevel=.028)
        pier(b, foot + .10, s * 1.25, 0, .46, 1.02, ball=.17)
        pier(b, land - .02, s * 1.25, TH, .42, .98, ball=.15)


def balustrade(b):
    """Railing 4.0 m long, post on the +X end; origin at its centre on the floor."""
    rail(b, -2.0, 1.805, 0, 0, .17, .32, .03)
    rail(b, -2.0, 1.805, 0, .80, .96, .32, .034)
    for i in range(10):
        baluster(b, -1.71 + i * .38, 0, .17, .63)
    pier(b, 2.0, 0, 0, .40, 1.14, ball=.15)


def pedestal(b):
    """End pier of a railing with panelled sides and a ball."""
    pier(b, 0, 0, 0, .66, 1.36, ball=.25, cap=.18, over=.07)

    def f():
        with b.at(T(0, -.33, .66) @ R("X", 90)):
            o = .20
            b.loft([[(x * k, y * k * 1.55, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((o, 0), (o, .025), (o - .03, .025), (o - .05, .004))], "limestone",
                   caps=(False, False), smooth=12)
            b.lathe([(.085, 0), (.085, .025), (.05, .05), (0, .06)], segs=8, mat="limestone", caps=(False, False), smooth=40)
    around(b, f)


# ---------------------------------------------------------------- lamps, banners, brazier
def lamp(b):
    """Cast bronze lamp post, 3.4 m, with a four-sided warm lantern; material machine."""
    with b.at(T(0, 0, 0)):
        b.lathe([(.34, 0), (.34, .08), (.30, .12), (.26, .16), (.24, .34), (.20, .40), (.15, .44)], segs=8, mat="iron",
                caps=(False, False), smooth=25)
        b.lathe([(.13, .44), (.11, .50), (.075, .60), (.065, 1.2), (.085, 1.28), (.065, 1.36), (.06, 2.05), (.10, 2.12),
                 (.10, 2.18), (.055, 2.24), (.055, 2.42), (.14, 2.46), (.18, 2.52), (.18, 2.56)], segs=10, mat="brass",
                caps=(False, False), smooth=35)
        zm = 2.56
        # lantern: base plate, 4 corner bars, glass panes, cap
        with b.at(T(0, 0, zm)):
            b.box((.50, .50, .06), "dark", bevel=.015)
        for i in range(4):
            with b.at(R("Z", 90 * i)):
                with b.at(T(0, -.215, zm + .30)):
                    b.box((.34, .02, .48), "glass", bevel=.0)
                with b.at(T(.225, 0, zm + .30)):
                    pass
                with b.at(T(-.225, 0, zm + .02)):
                    b.box((.035, .035, .56), "brass", bevel=.01)
        # slender guard bars in front of the glass and the brass cap
        for i in range(4):
            with b.at(R("Z", 90 * i + 45)):
                with b.at(T(0, -.30, zm + .30)):
                    b.box((.02, .02, .54), "iron", bevel=0)
        with b.at(T(0, 0, zm + .58)):
            b.box((.56, .56, .05), "brass", bevel=.012)
            b.lathe([(0.0, .36), (.20, .05), (.27, .02), (.27, 0.0)], segs=4, mat="brass", caps=(False, False), smooth=8)
            b.lathe([(.06, .02), (.07, .10), (.03, .18), (0, .22)], segs=8, mat="gold", caps=(False, False))
        b.lathe([(0.0, zm + .06), (.07, zm + .12), (.085, zm + .26), (.05, zm + .38), (.0, zm + .46)], segs=8,
                mat="glow_gold", caps=(False, False), smooth=30)


CLOTH_W, CLOTH_L = 1.24, 2.62


def cloth(u, v):
    """Point of the hanging cloth: gathered at five rings, folds widen downwards, the hem ends in a point."""
    fold = TAU * (3.1 * u + .20 * math.sin(TAU * 1.15 * u + .8)) + .55 * math.sin(2.1 * v + 3 * u)
    amp = .030 + .062 * v ** .75
    crest = math.sin(fold) + .30 * math.sin(2 * fold + 1.1)
    x = (u - .5) * CLOTH_W * (1 - .05 * math.sin(math.pi * v)) - .45 * amp * math.cos(fold) * math.sin(math.pi * u) ** .5
    sag = .045 * abs(math.sin(4 * math.pi * u)) * (1 - v) ** 3
    drop = CLOTH_L + .46 * (1 - abs(2 * u - 1)) + .035 * math.sin(7 * u + .6)
    return V((x, -.05 - amp * crest - .05 * math.sin(math.pi * v), -.07 - sag - v * drop))


def clip(poly, axis, lim, sign):
    """Keep the part of a polygon with sign * (p[axis] - lim) >= 0."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, c = sign * (p[axis] - lim), sign * (q[axis] - lim)
        if a >= 0:
            out.append(p)
        if (a > 0 > c) or (a < 0 < c):
            t = a / (a - c)
            out.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
    return out


def banner(b):
    """Banner of heavy wool: real folds, gold hem, the emblem sewn on and following the folds. Brackets reach the wall 0.30 m behind."""
    W = CLOTH_W
    b.cyl((-W / 2 - .12, 0, 0), (W / 2 + .12, 0, 0), .030, segs=8, mat="brass", bevel=0)
    for s in (-1, 1):
        with b.at(T(s * (W / 2 + .11), 0, 0) @ R("Y", 90 * s)):
            b.lathe([(.05, 0), (.05, .03), (.035, .05), (.065, .10), (.045, .17), (0, .21)], segs=8, mat="gold", caps=(True, False), smooth=40)
        x = s * (W / 2 + .03)
        b.cyl((x, .30, .02), (x, .27, .02), .085, segs=8, mat="iron", bevel=0)
        b.tube([(x, .28, .02), (x, .10, .00), (x, 0, -.055), (x, -.045, -.01)], .020, segs=5, mat="iron", caps=(False, True))
        b.tube([(x, .28, -.05), (x, .13, -.03), (x, .08, .01)], .014, segs=4, mat="iron", caps=(False, False))
    for i in range(5):
        with b.at(T((i / 4 - .5) * (W - .06), 0, -.02) @ R("Y", 90)):
            b.lathe([(.045, -.012), (.058, 0), (.045, .012)], segs=8, mat="brass", caps=(False, False), smooth=60)
    us = [0, .055] + linspace(.055, .945, 16)[1:-1] + [.945, 1]
    vs_ = [0, .035, .12, .24, .36, .48, .60, .72, .83, .925, .965, 1]
    nu, nv = len(us), len(vs_)
    vs = [cloth(u, v) for u in us for v in vs_]
    fs, mats = [], []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a = i * nv + j
            fs.append([a, a + 1, a + nv + 1, a + nv])
            mats.append("brass" if i in (0, nu - 2) or j == nv - 3 else "cloth_red")
    b.add(vs, fs, mats, smooth=80)
    b.add([p + V((0, .004, 0)) for p in vs], [f[::-1] for f in fs], "cloth_red", smooth=80)
    # emblem, cut along the grid of the cloth so that it bends with every fold
    for o in RUNE:
        uv = []
        for x, y in o:
            u = .5 + x * 1.06 / W
            z = 1.33 - y * 1.06
            uv.append((u, z / (CLOTH_L + .46 * (1 - abs(2 * u - 1)))))
        for u0, u1 in zip(us, us[1:]):
            strip_ = clip(clip(uv, 0, u0, 1), 0, u1, -1)
            for v0, v1 in zip(vs_, vs_[1:]):
                q = clip(clip(strip_, 1, v0, 1), 1, v1, -1) if len(strip_) > 2 else []
                if len(q) < 3:
                    continue
                c = [cloth(u, v) for u, v in ((u0, v0), (u0, v1), (u1, v1), (u1, v0))]
                nrm = (c[1] - c[3]).cross(c[2] - c[0]).normalized()
                nrm = nrm if nrm.y < 0 else -nrm
                pts = []
                for u, v in q:
                    s, t = (u - u0) / (u1 - u0), (v - v0) / (v1 - v0)
                    pts.append(c[0].lerp(c[3], s).lerp(c[1].lerp(c[2], s), t) + nrm * .012)
                area = sum((pts[k] - pts[0]).cross(pts[k + 1] - pts[0]).dot(nrm) for k in range(1, len(pts) - 1))
                if abs(area) > 1e-5:
                    b.add(pts, [list(range(len(pts)))[::1 if area > 0 else -1]], "gold", smooth=60)


def brazier(b):
    """Bronze brazier with glowing coals on a stone pedestal, 1.25 m; material machine."""
    with b.at(T(0, 0, 0)):
        b.lathe([(.42, 0), (.42, .10), (.36, .14), (.30, .30), (.34, .36)], segs=8, mat="iron", caps=(False, False), smooth=25)
        b.lathe([(.24, .36), (.20, .46), (.16, .70), (.20, .86), (.30, .96), (.44, 1.02), (.46, 1.06), (.40, 1.08),
                 (.30, 1.02), (.0, .98)], segs=14, mats=["brass", "brass", "brass", "gold", "brass", "brass", "brass", "iron", "iron"],
                caps=(False, False), smooth=30)
        # three scroll feet around the bowl and a ring
        for i in range(3):
            a = TAU * i / 3 + .5
            c, s = math.cos(a), math.sin(a)
            b.tube([(c * .30, s * .30, .60), (c * .40, s * .40, .76), (c * .46, s * .46, .98)], .028, segs=5, mat="brass", caps=(False, False))
        # coals: low faceted lumps with warm faces
        rng = np.random.default_rng(4)
        for i in range(9):
            a, rr = rng.uniform(0, TAU), rng.uniform(0, .24)
            with b.at(T(rr * math.cos(a), rr * math.sin(a), 1.05 + rng.uniform(-.02, .03)) @ R("Z", rng.uniform(0, 360))):
                s = rng.uniform(.06, .11)
                b.box((s, s * rng.uniform(.7, 1.1), s * .8), "glow_gold" if i % 3 == 0 else "crystal_amber", bevel=.012)
        for i in range(5):
            a = TAU * i / 5
            b.tube([(.36 * math.cos(a), .36 * math.sin(a), 1.06), (.30 * math.cos(a), .30 * math.sin(a), 1.30)], .022, segs=4, mat="brass", caps=(True, False))


# ---------------------------------------------------------------- assets
def nodes(stone, metal=None):
    n = {"stone": Node(stone, material="env", near=("metal",) if metal else ())}
    if metal is not None:
        n["metal"] = Node(metal, near=("stone",))
    return n


def tower_nodes():
    mid = (0, DIAL_Y, DIAL_Z)
    n = {
        "tower": Node(tower_env, material="env", near=("trim",)),
        "trim": Node(trim_static, pivot=mid, near=("tower",)),
        "wheelwork": Node(wheelwork, pivot=mid, near=("trim",)),
    }
    for gn, g in GEARS.items():
        n[gn] = Node(make_gear(gn), pivot=(g[0][0], DIAL_Y + g[3], DIAL_Z + g[0][1]), near=("trim",))
    n["hand_hour"] = Node(hand_hour, pivot=mid)
    n["hand_minute"] = Node(hand_minute, pivot=mid)
    return n


ASSETS = {
    "arena_floor": Asset(nodes=nodes(floor_stone, floor_metal), ao=.45, budget=6600),
    "arena_tower": Asset(nodes=tower_nodes(), ao=.9, budget=23000),
    "arena_column": Asset(build=column, material="env", size=(None, None, 9.0), tol=.04, ao=.8, budget=1400),
    "arena_arch": Asset(build=arch, material="env", ao=.8, budget=2600),
    "arena_arch_end": Asset(build=arch_end, material="env", ao=.8, budget=900),
    "arena_balcony": Asset(build=balcony, material="env", ao=.6, budget=1500),
    "arena_stairs": Asset(build=stairs, material="env", ao=.5, budget=1000),
    "arena_balustrade": Asset(build=balustrade, material="env", ao=.5, budget=1500),
    "arena_pedestal": Asset(build=pedestal, material="env", ao=.5, budget=450),
    "arena_lamp": Asset(build=lamp, size=(None, None, 3.4), tol=.05, ao=.3, budget=900),
    "arena_banner": Asset(build=banner, ao=.35, budget=1310),
    "arena_brazier": Asset(build=brazier, size=(None, None, 1.35), tol=.1, ao=.3, budget=850),
}


COLLISION = {
    "arena_floor": dict(cylinders=[[0, 0, -.40, 29.8, .40]]),
    "arena_tower": dict(boxes=[[0, 0, .66, 8.82, 8.82, 1.32], [0, -4.12, 2.70, 4.60, 1.04, 5.40], [0, 0, 8.80, 8.10, 8.10, 15.0], [0, 0, 22.20, 9.00, 9.00, 10.50],
                               [0, 0, 28.50, 6.60, 6.60, 2.10], [0, 0, 31.40, 4.45, 4.45, 3.70], [0, 0, 34.60, 3.60, 3.60, 2.70]]),
    "arena_column": dict(boxes=[[0, 0, .44, 1.66, 1.66, .88], [0, 0, 8.73, 1.52, 1.52, .54]], cylinders=[[0, 0, .88, .62, 7.6]]),
    "arena_arch": dict(boxes=[[-2.60, 0, 10.55, .80, 1.20, 3.10], [2.60, 0, 10.55, .80, 1.20, 3.10], [0, 0, 12.30, 6.0, 2.10, 1.50],
                              [0, -.80, 13.54, 6.0, .30, .98], [0, .80, 13.54, 6.0, .30, .98]]),
    "arena_arch_end": dict(boxes=[[.32, 0, 10.53, .64, 1.20, 3.06], [.54, 0, 12.55, 1.08, 2.10, 1.0], [.54, 0, 13.60, 1.08, 2.10, 1.10]]),
    "arena_balcony": dict(boxes=[[0, 0, .55, 6.0, 3.0, 1.1], [0, 0, 1.56, 4.5, .30, .92]]),
    "arena_stairs": dict(boxes=[[.72, 0, .55, 1.45, 3.0, 1.1], [1.77, 0, .37, .64, 2.2, .74], [2.41, 0, .19, .64, 2.2, .37], [2.47, -1.25, .60, 2.54, .50, 1.20], [2.47, 1.25, .60, 2.54, .50, 1.20]]),
    "arena_balustrade": dict(boxes=[[0, 0, .48, 4.0, .32, .96], [2.0, 0, .68, .50, .50, 1.36]]),
    "arena_pedestal": dict(boxes=[[0, 0, .86, .80, .80, 1.72]]),
    "arena_lamp": dict(cylinders=[[0, 0, 0, .34, 3.4]]),
    "arena_brazier": dict(cylinders=[[0, 0, 0, .46, 1.3]]),
    "arena_banner": {},
}


def write_collision():
    path = os.path.join(HERE, "..", "..", "game", "assets", "models", "mission3", "arena_collision.json")
    note = ("Collision of the duel court, written by blender/mission3/arena.py. Local Blender axes (x across, y away from the front, z up), metres; "
            "engine: X = x, Y = z, Z = -y. boxes = [centre x, y, z, size x, y, z], cylinders = [x, y, foot z, radius, height].")
    rows = ",\n".join(f'  "{k}": ' + json.dumps(dict(boxes=v.get("boxes", []), cylinders=v.get("cylinders", []))) for k, v in COLLISION.items())
    open(path, "w").write('{\n "note": ' + json.dumps(note) + ',\n "assets": {\n' + rows + "\n }\n}\n")


if __name__ == "mod":                          # loaded by build_assets.py
    write_collision()
