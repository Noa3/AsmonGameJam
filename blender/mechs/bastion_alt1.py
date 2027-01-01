"""Bastion, armour set "Glacis" (alt1): a star fortress of the 17th century that walks.

The one idea: the Aether crystal is the citadel, and the plan of the fortress is engraved around it on the breast plates.
Flat sloped plates that deflect shot, arrowhead outlines, a cordon and a parapet on every shoulder, greaves like the foot
of a rampart. History: a merlon shot away, cannonball dents with cracked enamel, one lame replaced by plain riveted iron,
rust below the drain holes, earth on the soles. Skeleton, connector loops and the six trophy seats are those of
`bastion.py`; the boilers are left out by the game. Left-hand parts are authored, the right side is mirrored.
"""
import math
import random
from contextlib import contextmanager

import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

import bastion as BA
from aegis.geo import MIRROR, R, S, T, aim, body_surf, lerp, linspace, net, pl, wrap
from aegis.mech import ball_joint, nozzle
from aegis.rig import BASTION as SP, connector
from bastion import (BR, DK, G, GN, INNER, IV, TH, TR, armour, bolt, clasp, duct, gauntlet, pad, ram, rib, shield_zone, strut,
                     tear, twice)

FL, LE, ML, RED, IRON, ST = "filigree", "leather", "mail", "cloth_red", "iron", "steel"


# ------------------------------------------------------------------ polygonal works
def sym(half, cx=0.0, cy=0.0):
    """Closed plan from its left half, front to back; points on the axis are not doubled."""
    pts = [V((x + cx, y + cy)) for x, y in half]
    return pts + [V((2 * cx - p.x, p.y)) for p in reversed(pts) if abs(p.x - cx) > 1e-5]


def work(sections, closed=True):
    """Surface over a polygonal plan: sections [(z, [(x, y), ...])], corners counter-clockwise seen from above.

    f(t, z, off): t counts the corners (2.5 = middle of the side from corner 2 to corner 3), off moves the walls out.
    """
    secs = sorted(((z, [V((p[0], p[1])) for p in pts]) for z, pts in sections), key=lambda s: s[0])
    zs = [z for z, _ in secs]
    n = len(secs[0][1])
    table = []
    for _, P in secs:
        m = []
        for i in range(n):
            e0 = P[i] - P[i - 1] if closed or i else P[1] - P[0]
            e1 = P[(i + 1) % n] - P[i] if closed or i < n - 1 else P[i] - P[i - 1]
            n0, n1 = V((e0.y, -e0.x)).normalized(), V((e1.y, -e1.x)).normalized()
            m.append((n0 + n1) / (1 + n0.dot(n1)))
        table.append((P, m))

    def at(k, t, off):
        P, m = table[k]
        i = math.floor(t) if closed else min(max(math.floor(t), 0), n - 2)
        a, b_, w = i % n, (i + 1) % n, t - i
        return (P[a] + m[a] * off).lerp(P[b_] + m[b_] * off, w)

    def f(t, z, off=0.0):
        k = min(max(int(np.searchsorted(zs, z, "right")) - 1, 0), max(len(zs) - 2, 0))
        if len(zs) == 1:
            p = at(0, t, off)
        else:
            w = min(max((z - zs[k]) / (zs[k + 1] - zs[k]), 0), 1)
            p = at(k, t, off).lerp(at(k + 1, t, off), w)
        return V((p.x, p.y, z))
    return f


def _tidy(vals, eps=.012):
    out = []
    for x in sorted(vals):
        if not out or x - out[-1] > eps:
            out.append(x)
    out[-1] = 1.0
    return out


def face(b, surf, t0, t1, top, bot, zs=(), off=0.0, cols=(), more=(), make=armour, **kw):
    """Armour plate on a `work` between t0 and t1. Columns fall on the corners of the plan and on the points of the
    outline, rows on the breaks of slope `zs` (falling). Returns the sampler, with .P and .piece."""
    ft = pl(top) if isinstance(top, (list, tuple)) else (lambda u: top)
    fb = pl(bot) if isinstance(bot, (list, tuple)) else (lambda u: bot)
    mid = lambda f: sum(f(i / 8) for i in range(9)) / 9
    a, c = mid(ft), mid(fb)
    kv = [0.0] + [(a - z) / (a - c) for z in zs] + [1.0]

    def P(u, v):
        z = float(np.interp(v, kv, [ft(u), *zs, fb(u)]))
        return surf(lerp(t0, t1, u), z, off(u, v) if callable(off) else off)
    us = {0.0, 1.0, *cols} | {(i - t0) / (t1 - t0) for i in range(math.ceil(t0 + 1e-6), math.ceil(t1 - 1e-6))}
    for o in (top, bot):
        if isinstance(o, (list, tuple)):
            us |= {u for u, _ in o}
    vs = sorted({*kv, *more}) if len(kv) > 2 or more else [0, .5, 1]
    kw.setdefault("smooth", 12)
    return keep(b, make, P, _tidy(us), vs, **kw)


def keep(b, make, P, us, vs, **kw):
    k = len(b.pieces)
    place = make(b, P, us=us, vs=vs, **kw)
    place.P, place.us, place.piece = P, us, b.pieces[k]
    return place


def sheet(b, grid, cols=(), more=(), **kw):
    """Folded plate from a control net; creases on every row and column of the net."""
    nu, nv = len(grid[0]), len(grid)
    kw.setdefault("smooth", 12)
    return keep(b, armour, net(grid), _tidy({i / (nu - 1) for i in range(nu)} | set(cols)), _tidy({i / (nv - 1) for i in range(nv)} | set(more)), **kw)


def step(b, pl_, u0, u1, top, bot, off=.015, trim=0, t=.030, **kw):
    """Shallow raised field on a plate: top and bot are v values or lists over the own u."""
    ft = pl(top) if isinstance(top, (list, tuple)) else (lambda u: top)
    fb = pl(bot) if isinstance(bot, (list, tuple)) else (lambda u: bot)

    def P(u, v):
        m = pl_(lerp(u0, u1, u), lerp(ft(u), fb(u), v))
        return m.translation + m.col[2].xyz * off
    us = {0.0, 1.0} | {(x - u0) / (u1 - u0) for x in pl_.us if u0 + .01 < x < u1 - .01}
    for o in (top, bot):
        if isinstance(o, (list, tuple)):
            us |= {u for u, _ in o}
    kw.setdefault("smooth", 12)
    kw.setdefault("back", False)
    vs = kw.pop("vs", [0, .5, 1])
    return keep(b, armour, P, _tidy(us), vs, trim=trim, t=t, **kw)


def mould(b, surf, t0, t1, prof, mat=G, smooth=20):
    """Moulding along a work: prof [(z, off), ...] from the inside over the top down to the outside."""
    n = len(prof) - 1
    P = lambda u, v: surf(lerp(t0, t1, u), float(np.interp(v * n, range(n + 1), [p[0] for p in prof])),
                          float(np.interp(v * n, range(n + 1), [p[1] for p in prof])))
    us = {0.0, 1.0} | {(i - t0) / (t1 - t0) for i in range(math.ceil(t0 + 1e-6), math.ceil(t1 - 1e-6))}
    b.plate(P, us=_tidy(us), vs=[i / n for i in range(n + 1)], t=.012, mat=mat, bevel=0, back=False, walls="LR", smooth=smooth)
    b.pieces[-1]["armour"] = True


# ------------------------------------------------------------------ lines, dents, small parts
@contextmanager
def world(b):
    b._m.append(Matrix.Identity(4))
    yield
    b._m.pop()


def strip(b, pts, nrm, half, h=.005, mat=FL, ridge=True, closed=False, lift=.0016, armour_=True):
    """Inlaid line along pts on a surface: a low roof (ridge) or a flat band. half: one width or one per point."""
    n = len(pts)
    w = [half] * n if isinstance(half, (int, float)) else half
    k = 3 if ridge else 2
    verts, faces = [], []
    for i, p in enumerate(pts):
        a = pts[i - 1] if i or closed else p
        c = pts[(i + 1) % n] if i < n - 1 or closed else p
        d0, d1 = (p - a), (c - p)
        d0 = d0.normalized() if d0.length > 1e-6 else d1.normalized()
        d1 = d1.normalized() if d1.length > 1e-6 else d0
        nn = nrm[i].normalized()
        s0, s1 = nn.cross(d0).normalized(), nn.cross(d1).normalized()
        s = (s0 + s1) / max(1 + s0.dot(s1), .35)
        verts += [p - s * w[i] + nn * lift, p + s * w[i] + nn * lift] + ([p + nn * h] if ridge else [])
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        if ridge:
            faces += [[i * k, j * k, j * k + 2, i * k + 2], [i * k + 2, j * k + 2, j * k + 1, i * k + 1]]
        else:
            faces.append([i * k, j * k, j * k + 1, i * k + 1])
    b.add(verts, faces, mat, smooth=10)["armour"] = armour_


def on(pl_, uvs):
    ms = [pl_(u, v) for u, v in uvs]
    return [m.translation.copy() for m in ms], [m.col[2].xyz.copy() for m in ms]


def tree_of(b, pieces, mats=(IV, IRON)):
    """Ray target of the painted faces, split like the export splits them (quads along their first corner)."""
    vs, fs = [], []
    for p in pieces:
        o = len(vs)
        vs += [tuple(v) for v in p["v"]]
        for f, m, h in zip(p["f"], p["mats"], p["hidden"]):
            if b.mats[m] in mats and not h:
                fs += [[f[0] + o, f[i] + o, f[i + 1] + o] for i in range(1, len(f) - 1)]
    return BVHTree.FromPolygons(vs, fs)


def thin(run, tol=.0011):
    """Douglas-Peucker on [(point, normal)]: a line needs points only where the plate folds."""
    if len(run) < 3:
        return run
    a, c = run[0][0], run[-1][0]
    d = c - a
    far = lambda p: (p - a).cross(d).length / max(d.length, 1e-9) if d.length > 1e-6 else (p - a).length
    k = max(range(1, len(run) - 1), key=lambda i: far(run[i][0]))
    if far(run[k][0]) < tol:
        return [run[0], run[-1]]
    return thin(run[:k + 1], tol)[:-1] + thin(run[k:], tol)


def lay(b, tree, rays, half, closed=False, **kw):
    """Lines on plates: rays = one list per straight stretch of (origin, direction) in world space. A line ends where it
    leaves the plate and is flush with every fold."""
    runs, run = [], []
    for part in rays:
        seg = []
        for o, d in part:
            h = tree.ray_cast(o, d, 4.0)
            if h[0] is None:
                if len(seg) > 1:
                    run += thin(seg)[1 if run else 0:]
                if len(run) > 1:
                    runs.append(run)
                run, seg = [], []
            else:
                seg.append((h[0], h[1]))
        if len(seg) > 1:
            run += thin(seg)[1 if run else 0:]
    whole = closed and not runs
    if len(run) > 1:
        runs.append(run[:-1] if whole else run)
    with world(b):
        for r in runs:
            strip(b, [q[0] for q in r], [q[1] for q in r], half, closed=whole, **kw)


def etch(b, pl_, uvs, half=.006, **kw):
    """Engraved line on one plate through (u, v) points."""
    tree = tree_of(b, [pl_.piece])
    rays = []
    for (u0, v0), (u1, v1) in zip(uvs, uvs[1:]):
        A, B = b.matrix @ pl_(u0, v0), b.matrix @ pl_(u1, v1)
        n = max(3, int((A.translation - B.translation).length / .035))
        part = []
        for i in range(n + 1):
            m = b.matrix @ pl_(lerp(u0, u1, i / n), lerp(v0, v1, i / n))
            d = m.col[2].xyz.normalized()
            part.append((m.translation + d * .06, -d))
        rays.append(part)
    lay(b, tree, rays, half, **kw)


def joint(b, pl_, uvs, half=.006, mat=DK):
    """Panel joint: a narrow dark line across a plate."""
    etch(b, pl_, uvs, half, mat=mat, ridge=False)


def draw(b, tree, M, pts, half=.008, closed=False, far=2.0, **kw):
    """Engrave a flat drawing (x, y in the frame M, looking along -Z) into the plates of `tree`."""
    M = b.matrix @ M
    d = -M.col[2].xyz.normalized()
    P = [V(p) for p in pts] + ([V(pts[0])] if closed else [])
    rays = []
    for a, c in zip(P, P[1:]):
        n = max(3, int((c - a).length / .02))
        rays.append([(M @ V((*a.lerp(c, i / n), far)), d) for i in range(n + 1)])
    lay(b, tree, rays, half, closed=closed, **kw)


def flatten(grid, mid, col, axis=1):
    """Moves the outer rows of a control net along one axis until every cell is a plane. Row `mid` and column `col` stay."""
    g = [[V(p) for p in r] for r in grid]
    for rows in (range(mid - 1, -1, -1), range(mid + 1, len(g))):
        prev = mid
        for r in rows:
            for cols in (range(col + 1, len(g[0])), range(col - 1, -1, -1)):
                j = col
                for c in cols:
                    a, e, f = g[r][j], g[prev][j], g[prev][c]
                    n = (e - a).cross(f - a)
                    p = g[r][c]
                    p[axis] += -n.dot(p - a) / n[axis]
                    j = c
            prev = r
    return g


def dent(b, pl_, u, v, r, depth=.030, seed=0, cracks=6, reach=2.6):
    """Cannonball dent: cuts a round hole into the flat field of the plate, sets a dished steel bowl into it and lets
    cracks run through the enamel."""
    rng = random.Random(seed + 77)
    p = pl_.piece
    c = (b.matrix @ pl_(u, v)).translation
    best, first = None, 0
    for k, (f, mi, hd) in enumerate(zip(p["f"], p["mats"], p["hidden"])):
        if not hd and b.mats[mi] in (IV, IRON):
            q = [V(p["v"][i]) for i in f]
            n = sum(((q[i] - q[0]).cross(q[i + 1] - q[0]) for i in range(1, len(q) - 1)), V()).normalized()
            mid = sum(q, V()) / len(q)
            if (mid - c).length < 1.0 and abs((c - q[0]).dot(n)) < .10:
                flat = c - n * (c - q[0]).dot(n)
                for i in range(11):           # slide towards the middle of the field until the whole bowl fits
                    o = flat.lerp(mid, i / 10)
                    gap = min((e - a).cross(o - a).dot(n) / max((e - a).length, 1e-6) for a, e in zip(q, q[1:] + q[:1]))
                    if gap > r * 1.08:
                        if best is None or (o - c).length < best[5]:
                            best = (k, q, n, gap, first, (o - c).length, o)
                        break
        first += len(f)
    if best is None or best[5] > .30:
        print("DENT MISS", b.name, (round(u, 2), round(v, 2)), best and round(best[5], 3))
        return
    k, q, n, gap, first, _, c = best
    x = (q[1] - q[0]).normalized()
    y = n.cross(x)
    N = 12
    loc = lambda p_: ((p_ - c).dot(x), (p_ - c).dot(y))
    hole = []
    for i in range(N):
        a, e = 2 * math.pi * (i + rng.uniform(-.2, .2)) / N, r * rng.uniform(.90, 1.06)
        hole.append((e * math.cos(a), e * math.sin(a)))
    # the field of the plate becomes a ring of triangles round the hole
    f, mi = p["f"][k], p["mats"][k]
    L = len(f)
    uv = np.array(p["plate"][first:first + L], float)
    A = np.array([(*loc(p_), 1) for p_ in q])
    fit = np.linalg.lstsq(A, uv[:, :2], rcond=None)[0]
    base = len(p["v"])
    p["v"] = np.vstack([p["v"], [tuple(c + x * a + y * e) for a, e in hole]])
    ang = lambda a: math.atan2(a[1], a[0]) % (2 * math.pi)
    outer = sorted(((ang(loc(p_)), f[i], i) for i, p_ in enumerate(q)))
    inner = sorted((ang(h), base + i, i) for i, h in enumerate(hole))
    seq = sorted([(a, 0, i, j) for a, i, j in outer] + [(a, 1, i, j) for a, i, j in inner])
    co, ci = outer[-1], inner[-1]
    tris = []
    for a, kind, i, j in seq:
        if kind == 0:
            tris.append([("o", co[2]), ("o", j), ("i", ci[2])])
            co = (a, i, j)
        else:
            tris.append([("i", ci[2]), ("o", co[2]), ("i", j)])
            ci = (a, i, j)
    for key in ("f", "mats", "hidden", "has_uv", "edge"):
        p[key] = [e for i, e in enumerate(p[key]) if i != k]
    p["plate"] = p["plate"][:first] + p["plate"][first + L:]
    for tr in tris:
        p["f"].append([f[j] if s == "o" else base + j for s, j in tr])
        p["mats"].append(mi)
        p["hidden"].append(False)
        p["has_uv"].append(1)
        p["edge"].append(0)
        for s, j in tr:
            a = loc(q[j]) if s == "o" else hole[j]
            w = np.array((a[0], a[1], 1)) @ fit
            p["plate"].append((w[0], w[1], uv[0, 2], uv[0, 3]))
    ring = lambda s, z, jit=0.0: [c + (x * a + y * e) * (s * (1 + rng.uniform(-jit, jit))) + n * z for a, e in hole]
    rings = [ring(1, 0), ring(.90, .009, .03), ring(.72, -depth * .35, .10), ring(.40, -depth * .9, .05)]
    vs = [w for g in rings for w in g] + [c - n * depth]
    fs, ms = [], []
    for g in range(3):
        for i in range(N):
            j = (i + 1) % N
            fs.append([g * N + i, g * N + j, (g + 1) * N + j, (g + 1) * N + i])
            ms.append(b.mats[mi] if g < 1 else ST if g == 1 else GN)
    fs += [[3 * N + i, 3 * N + (i + 1) % N, 4 * N] for i in range(N)]
    ms += [GN] * N
    with world(b):
        b.add(vs, fs, ms, smooth=38)["armour"] = True
        for i in range(cracks):
            a = 2 * math.pi * (i + rng.uniform(-.3, .3)) / cracks
            d = x * math.cos(a) + y * math.sin(a)
            edge = min((((p1 - c).cross(p2 - p1)).dot(n) / max(d.cross(p2 - p1).dot(n), 1e-9) for p1, p2 in zip(q, q[1:] + q[:1])
                        if d.cross(p2 - p1).dot(n) > 1e-6), default=r)
            far = min(edge * .94, r * rng.uniform(1.5, reach))
            if far < r * 1.15:
                continue
            sd = n.cross(d) * rng.choice((-1, 1)) * r * .14
            line = [c + d * (r * .86) + n * .004, c + d * lerp(r, far, .45) + sd, c + d * far]
            strip(b, line, [n] * 3, [.0085, .0050, .0008], mat=GN, ridge=False, lift=.0020)


def rust(b, pl_, u, v0, v1, w=.013, seed=0):
    """Stain that water drew below a drain or a bolt: three thin runs of unequal length."""
    rng = random.Random(seed)
    for k, (du, e, q) in enumerate(((0, 1, 1), (-.010, .55, .6), (.011, .74, .5))):
        uv = [(u + du + rng.uniform(-.003, .003), lerp(v0, lerp(v0, v1, e), i / 4)) for i in range(5)]
        pts, nrm = on(pl_, uv)
        strip(b, pts, nrm, [w * q * (.5 + .5 * rng.random()) * (1 - .9 * (i / 4) ** 1.5) for i in range(5)], mat="old_iron", ridge=False, lift=.0014)


def drain(b, pl_, u, v0, v1, seed=0, r=.026):
    """Weep hole with a lead lip and the rust streak below it, down the plate from v0 to v1."""
    rng = random.Random(seed + 5)
    m = pl_(u, v0)
    with b.at(m):
        b.lathe([(r * 1.5, -.004), (r * 1.35, .016), (r, .020), (r * .9, .004), (0, .003)], segs=8, mats=[GN, BR, BR, DK], caps=(False, False), smooth=25)
        b.pieces[-1]["armour"] = True
    rust(b, pl_, u, v0 + .03, lerp(v0, v1, 1.25), r * .62, seed)


def embrasure(b, m, w, h, seed=0):
    """Gun port in a bolted frame with splayed cheeks; its two iron shutters are closed and barred. +Z of m outwards."""
    def ring(a, c, z, d=0):
        return [V((-a, -c + d, z)), V((a, -c + d, z)), V((a, c, z)), V((-a, c, z))]
    w, h = w / 2, h / 2
    with b.at(m):
        b.loft([ring(w + .060, h + .050, -.02), ring(w + .052, h + .042, .050), ring(w + .012, h + .010, .054), ring(w - .018, h - .014, .008)], mat=G, caps=(False, False), bevel=.005, smooth=15)
        for s in (-1, 1):
            with b.at(T(s * w * .49, 0, .014)):
                b.box((w * .93, h * 1.90, .020), mat=IRON, bevel=.004)
                for q in (-1, 1):                       # strap hinges
                    with b.at(T(s * w * .10, q * h * .52, .013)):
                        b.box((w * .72, .034, .010), mat=GN, bevel=0)
                        bolt(b, T(s * w * .20, 0, .005), .010, BR)
        with b.at(T(0, 0, .034)):
            b.box((w * 1.72, .040, .018), mat=BR, bevel=.004)
        for s in (-1, 1):
            for q in (-1, 1):
                bolt(b, T(s * (w + .032), q * (h + .026), .051), .013, BR)


def merlon(b, m, w, h, t=.050, shot=0, cap=G):
    """Merlon as an armour plate that stands behind the parapet. Origin at the foot, +Y up, +Z outwards."""
    a = w / 2
    o = [(-a, 0), (a, 0), (a * .90, h), (-a * .90, h)]
    if shot:                                       # shot away: a torn stump of raw steel
        o = [(-a, 0), (a, 0), (a * .96, h * .30), (a * .55, h * .22), (a * .30, h * .44), (a * .02, h * .34), (-a * .30, h * .66), (-a * .55, h * .58), (-a * .93, h * .80)]
    with b.at(m):
        b.prism(o, t, mat=IV, side_mat=ST if shot else IV, bevel=.006)
        b.pieces[-1]["armour"] = True
        if not shot:
            with b.at(T(0, h + .010, t / 2)):
                b.box((w * .96, .030, t + .026), mat=cap, bevel=.005)
        with b.at(T(0, h * .26, -.008)):
            b.box((w * .30, h * .50, .030), mat=GN, bevel=0)
        for s in (-1, 1):
            bolt(b, T(s * a * .62, h * .22, t), .013, BR)


def strap(b, pts, nrm, half=.045, t=.016, mat=LE, buckle=None):
    """Leather strap along pts with real thickness; buckle = place of a brass buckle, 0..1 along the strap."""
    pts, nrm = [V(p) for p in pts], [V(n).normalized() for n in nrm]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = nrm[i].cross(d).normalized()
        rings.append([p - s * half - nrm[i] * .004, p - s * half + nrm[i] * t, p + s * half + nrm[i] * t, p + s * half - nrm[i] * .004])
    b.loft(rings, mat=mat, smooth=25)
    if buckle is not None:
        k = buckle * (len(pts) - 1)
        i = min(int(k), len(pts) - 2)
        p, n = pts[i].lerp(pts[i + 1], k - i), nrm[i].lerp(nrm[i + 1], k - i).normalized()
        with b.at(aim(p + n * t, p + n * (t + 1), up=pts[i + 1] - pts[i])):
            a, c, r = half * 1.35, half * 1.05, .012
            rg = lambda e, z: [V((-a - e, -c - e, z)), V((a + e, -c - e, z)), V((a + e, c + e, z)), V((-a - e, c + e, z))]
            b.loft([rg(r, -.004), rg(r, .014), rg(-r * .4, .016), rg(-r * .6, -.004)], mat=BR, caps=(False, False), smooth=20)
            with b.at(T(0, c * .1, .016)):
                b.box((.012, c * 2.1, .010), mat=GN, bevel=0)


def quoin(b, surf, t, z0, z1, w, off=.012, mat=G, nb=2, trim_=.0, zs=()):
    """Corner iron over a salient edge, bolted on both faces."""
    zz = [z1, *zs, z0]
    n = len(zz) - 1
    P = lambda u, v: surf(t + (2 * u - 1) * w, float(np.interp(v * n, range(n + 1), zz)), off)
    place = b.plate(P, us=[0, .5, 1], vs=[i / n for i in range(n + 1)], t=.022, mat=mat, bevel=.004, back=False, smooth=12)
    b.pieces[-1]["armour"] = True
    for i in range(nb):
        for u in (.20, .80):
            bolt(b, place(u, lerp(.14, .86, i / max(nb - 1, 1))), .013, BR)
            b.pieces[-1]["armour"] = True


def chip(b, pl_, side, pos, size=.10, seed=0, t=.040):
    """Notch in the border of a plate where the gilt and a piece of the edge broke away: bare steel, the thickness shows.
    side: T, B (pos = u) or L, R (pos = v)."""
    rng = random.Random(seed * 7 + 3)
    at_ = {"T": lambda x, d: (x, d), "B": lambda x, d: (x, 1 - d), "L": lambda x, d: (d, x), "R": lambda x, d: (1 - d, x)}[side]
    e = .01
    along = (pl_.P(*at_(min(pos + e, 1), 0)) - pl_.P(*at_(pos - e, 0))).length / (2 * e)
    deep = (pl_.P(*at_(pos, .04)) - pl_.P(*at_(pos, 0))).length / .04
    n = 5
    xs = [pos + size / along * (i / (n - 1) - .5 + (rng.uniform(-.06, .06) if 0 < i < n - 1 else 0)) for i in range(n)]
    ds = [size / deep * (0.03 if i in (0, n - 1) else rng.uniform(.28, .62)) for i in range(n)]
    vs = []
    for x, d in zip(xs, ds):
        m, q = pl_(*at_(x, 0)), pl_(*at_(x, d))
        nn, o = m.col[2].xyz, (m.translation - q.translation).normalized()
        vs += [q.translation + nn * .0165, m.translation + nn * .0120 + o * .0022, m.translation - nn * t + o * .0022]
    fs = [f for i in range(n - 1) for f in ([3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3], [3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4])]
    a, c, d_ = (vs[fs[2][k]] for k in (0, 1, 2))
    if (c - a).cross(d_ - a).dot(pl_(*at_(pos, .02)).col[2].xyz) < 0:
        fs = [f[::-1] for f in fs]
    b.add(vs, fs, GN, smooth=12)["armour"] = True


def mudline(b, pl_, a, c, inward, h=.055, n=16, seed=0):
    """Dried earth along the lower edge of a plate, from (u, v) a to c; inward = direction in (u, v) away from the edge."""
    rng = random.Random(seed)
    d, vs = V(inward), []
    for i in range(n + 1):
        q = V(a).lerp(V(c), i / n)
        m = pl_(*q)
        L = (pl_(*(q + d * .05)).translation - m.translation).length / .05
        e = h * rng.uniform(.22, 1.0) * min(1, 4 * i / n + .15, 4 * (1 - i / n) + .15) / L
        m1 = pl_(*(q + d * e))
        vs += [m.translation + m.col[2].xyz * .007, m1.translation + m1.col[2].xyz * .0016]
    fs = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(n)]
    if (vs[2] - vs[0]).cross(vs[1] - vs[0]).dot(pl_(*a).col[2].xyz) < 0:
        fs = [f[::-1] for f in fs]
    b.add(vs, fs, "mud", smooth=60)["armour"] = True


def hem(b, surf, t0, t1, top, bot, off, n, drop=.11):
    """Dagged edge of the red arming cloth that shows below an armour plate; bot is the lower edge of that plate."""
    f = pl(bot)
    us = [i / (2 * n) for i in range(2 * n + 1)]
    low = pl([(u, f(u) - (drop if i % 2 else drop * .25)) for i, u in enumerate(us)])
    b.plate(lambda u, v: surf(lerp(t0, t1, u), lerp(top, low(u), v), off + .012 * math.sin(u * 37) * v), us=us, vs=[0, .5, 1], t=.014, trim=.024, sides="B",
            mat=RED, back_mat=RED, bevel=0, smooth=50, inlay=False)


def bastion_trace(r, n, shoulder=.62, half=18, flank=.50, gorge=10, phase=0.0, sx=1.0, sy=1.0):
    """Trace of a star fort with n bastions, r to the salients: salient, shoulder, flank, curtain."""
    o = []
    for i in range(n):
        a = phase + 360 * i / n
        for d, q in ((-gorge, flank), (-half, shoulder), (0, 1.0), (half, shoulder), (gorge, flank)):
            w = math.radians(a + d)
            o.append((r * q * math.sin(w) * sx, r * q * math.cos(w) * sy))
    return o


# ------------------------------------------------------------------ helm
def head_plan(F, x1, y1, W, y2, x3, y3, x4, y4):
    """Nine corners: salient over the nose, cheek, temple, back of the head."""
    return sym([(0, -F), (x1, -y1), (W, y2), (x3, y3), (x4, y4)])


def helm(b):
    H = work([(7.36, head_plan(.40, .17, .30, .26, -.05, .25, .20, .12, .30)), (7.58, head_plan(.550, .265, .375, .385, -.04, .365, .24, .17, .385)),
              (7.76, head_plan(.540, .270, .385, .400, -.04, .378, .25, .175, .40)), (7.92, head_plan(.52, .265, .375, .395, -.04, .375, .25, .175, .40))])
    Q = work([(7.845, head_plan(.640, .315, .455, .480, -.05, .445, .28, .205, .455)), (8.07, head_plan(.505, .255, .375, .400, -.04, .372, .25, .175, .39)),
              (8.28, head_plan(.470, .240, .350, .372, -.03, .348, .235, .168, .365))])
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .036, 0)):
            b.lathe([(.266, 7.15), (.225, 7.21), (.210, 7.58)], segs=18, mat=DK, caps=(False, False))
            for i in range(4):
                z = 7.225 + i * .066
                b.lathe([(.216, z), (.250, z + .014), (.250, z + .034), (.216, z + .048)], segs=18, mat="rubber", caps=(False, False))

        def side():
            b.hose([(.235, -.05, 7.17), (.272, -.10, 7.32), (.215, -.19, 7.48)], .028, segs=7, mat=BR, n=5)
            b.piston((.17, .25, 7.16), (.185, .22, 7.52), r=.032, segs=10)
        twice(b, side)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(t, z, -.055) for t in range(9)] for z in (7.44, 7.58, 7.76, 7.90)] + [[Q(t, z, -.055) for t in range(9)] for z in (8.07, 8.25)], mat=DK)
        # inner hull: hoops, feed pipes and looms round the skull
        rib(b, lambda a, z, o: H(a, z, o), 7.66, 2.1, 6.9, -.054, w=.06, h=.018, n=10)
        rib(b, lambda a, z, o: Q(a, z, o), 8.14, .2, 8.8, -.052, w=.05, h=.018, n=14)
        for a in (1.4, 2.5, 6.5, 7.6):
            duct(b, Q, [(a, 8.00), (a + .15, 8.13), (a, 8.25)], .015, -.044, mat=BR, segs=5)
        for a in (.55, 2.9, 6.1, 8.3):
            duct(b, Q, [(a, 8.00), (a + .12, 8.13), (a, 8.25)], .013, -.042, segs=5)
        tear(b, Q, 7.35, 8.16, .21, .13, 35, 1)
        tear(b, Q, 3.3, 8.10, .20, .12, -25, 3)
        # eyes: a narrow embrasure in the shade of the brow, light inside, a mullion and two jambs
        for s in (-1, 1):
            ts = (.10, 1.34)
            b.plate(lambda u, v, s=s: H(s * lerp(ts[0], ts[1], u if s > 0 else 1 - u), lerp(7.836, lerp(7.772, 7.790, u if s > 0 else 1 - u), v), -.040),
                    us=[0, (1 - ts[0]) / (ts[1] - ts[0]) if s > 0 else 1 - (1 - ts[0]) / (ts[1] - ts[0]), 1], vs=2, t=.01, mat="glow", bevel=0, back=False)
            for t, w in ((.72, .020), (1.40, .05)):
                p, q = H(s * t, 7.80, -.030), H(s * t, 7.80, .3)
                with b.at(aim(p, q, up=(0, 0, 1))):
                    b.box((w, .11, .045), mat=GN, bevel=.004)
        with b.at(T(0, -.505, 7.80)):
            b.box((.034, .07, .12), mat=GN, bevel=.005)
        # bevor: a prow of two planes, loopholes for the breath
        bv = face(b, H, -1.75, 1.75, [(0, 7.762), (.214, 7.757), (.5, 7.738), (.786, 7.757), (1, 7.762)], [(0, 7.545), (.214, 7.455), (.5, 7.362), (.786, 7.455), (1, 7.545)],
                  zs=(7.58,), off=.016, t=.040, trim=.028, rivets=[(.07, .30), (.93, .30), (.07, .78), (.93, .78)], rivet_r=.014, bevel=.006)
        for s in (-1, 1):
            for i, t in enumerate((.30, .50, .70)):
                u = .5 + s * t / 3.5
                m = bv(u, .36 + .03 * i)
                with b.at(m):
                    b.box((.036, .118 - .014 * i, .012), mat=ST, bevel=.004)
                    with b.at(T(0, 0, .005)):
                        b.box((.014, .092 - .014 * i, .008), mat="rubber", bevel=0)
            joint(b, bv, [(.5 + s * .262, .12), (.5 + s * .262, .90)], .004)
        # talus and wall of the turret: front with the salient, rear half
        fr = face(b, Q, -1.97, 1.97, 8.275, [(0, 7.850), (.25, 7.846), (.5, 7.826), (.75, 7.846), (1, 7.850)], zs=(8.07,), t=.046, trim=.028, bevel=.006, rows="B10", rivet_r=.014)
        for x_, w_ in ((.34, .07), (.83, .06)):
            chip(b, fr, "B", x_, w_, int(x_ * 100), t=.03)
        bk = face(b, Q, 2.03, 6.97, 8.275, 7.850, zs=(8.07,), t=.046, trim=.028, bevel=.006, rivets=[(.10, .78), (.30, .80), (.70, .80), (.90, .78)], rivet_r=.014, back=False)
        for s in (-1, 1):
            step(b, fr, .5 + s * .262, .5 + s * .478, .10, .42, off=.010, t=.02) if s > 0 else step(b, fr, .5 - .478, .5 - .262, .10, .42, off=.010, t=.02)
            joint(b, fr, [(.5 + s * .245, .06), (.5 + s * .245, .46), (.5 + s * .245, .92)], .004)
        for i in range(4):                       # slots of the breather behind
            with b.at(bk(.5, .15 + .085 * i)):
                b.box((.20, .018, .014), mat="rubber", bevel=.003)
        # cordon and parapet, the platform with its hatch
        mould(b, Q, 0, 9, [(8.262, -.040), (8.360, -.040), (8.364, .010), (8.326, .004)], mat=IV)
        mould(b, Q, 0, 9, [(8.326, .004), (8.320, .032), (8.290, .034), (8.270, .004)])
        with b.at(T(0, 0, 8.258)):
            b.prism([tuple(Q(t, 8.28, -.036).xy) for t in range(9)], .018, mat=GN, bevel=0, back=False)
        rf = sheet(b, [[(-.185, .335, 8.305), (0, .345, 8.330), (.185, .335, 8.305)], [(-.310, .100, 8.305), (0, .070, 8.465), (.310, .100, 8.305)], [(-.225, -.235, 8.305), (0, -.330, 8.560), (.225, -.235, 8.305)]],
                   t=.034, trim=.024, back=False, rivets=[(.14, .20), (.86, .20), (.14, .80), (.86, .80)], rivet_r=.012)
        etch(b, rf, [(.5, .06), (.5, .5), (.5, .95)], .014, h=.012, mat=G)
        for s in (-1, 1):
            joint(b, rf, [(.5 + s * .25, .10), (.5 + s * .25, .5), (.5 + s * .25, .90)], .0045)
            with b.at(rf(.5 + s * .21, .66)):
                b.box((.085, .060, .016), mat=BR, bevel=.004)
                b.box((.060, .036, .022), mat="rubber", bevel=0)
        # merlons: plates, not battlements of stone; the right one beside the salient was shot away
        for t, w, h, lean, shot in ((.68, .185, .185, 14, 0), (1.50, .270, .145, 14, 0), (-.68, .190, .185, 14, 1), (-1.50, .270, .145, 14, 0)):
            p, q = Q(t, 8.325, -.030), Q(t, 8.325, .5)
            merlon(b, aim(p, q, up=(0, 0, 1)) @ R("X", lean), w, h, t=.040, shot=shot)
        # frontlet: an arrowhead that climbs from the brow over the parapet
        fl = face(b, Q, -.50, .50, [(0, 8.430), (.5, 8.690), (1, 8.430)], [(0, 8.085), (.5, 7.905), (1, 8.085)], zs=(8.28, 8.095), off=lambda u, v: .048 - .070 * max(0, 1 - v / .49), t=.040, trim=.026, bevel=.006, rivets=[(.17, .30), (.83, .30)], rivet_r=.013)
        b.cyl((0, -.300, 8.500), (0, -.435, 8.565), .016, segs=6, mat=BR, bevel=0)
        for k in (0, 1):
            e = .11 * k
            etch(b, fl, [(.20 + .05 * k, .50 - .02 + e), (.5, .66 + e), (.80 - .05 * k, .50 - .02 + e)], .0075)
        for s in (-1, 1):
            etch(b, fl, [(.5 + s * .17, .40), (.5 + s * .17, .20), (.5 + s * .005, .085)], .006)
        # cheek plates with the hinge behind

        def cheek():
            ck = face(b, H, 1.30, 2.80, [(0, 7.775), (.47, 7.815), (1, 7.800)], [(0, 7.575), (.47, 7.475), (1, 7.600)], off=.056, t=.036, trim=.026, bevel=.006,
                      rivets=[(.14, .28), (.14, .74), (.42, .78), (.60, .78)], rivet_r=.013)
            clasp(b, ck(.90, .48, .002), w=.07, h=.15, mat=BR)
            etch(b, ck, [(.22, .30), (.47, .58), (.74, .30)], .005)
        twice(b, cheek)
        # neck guard: two flared lames
        nk = face(b, H, 2.32, 6.68, 7.875, [(0, 7.66), (.5, 7.60), (1, 7.66)], off=lambda u, v: .018 + .046 * v, t=.036, trim=.028, sides="B", bevel=.006, rows="B6", rivet_r=.014, back=False)
        face(b, H, 2.50, 6.50, 7.67, [(0, 7.52), (.5, 7.43), (1, 7.52)], off=lambda u, v: .024 + .062 * v, t=.036, trim=.028, sides="LRB", bevel=.006, rivets=[(.10, .5), (.90, .5)], rivet_r=.014)
        # signal lamp on its bracket at the right temple
        with b.at(MIRROR):
            a = Q(1.62, 8.16, .0)
            o = V((.560, .035, 8.245))
            b.cyl(a + V((-.03, 0, 0)), a + V((.035, 0, 0)), .046, segs=8, mat=GN, bevel=0)
            b.tube([a, a.lerp(o, .5) + V((0, 0, .050)), o + V((0, 0, .012))], .013, segs=6, mat=BR)
            with b.at(T(o.x, o.y, 8.030)):
                b.lathe([(.060, 0), (.066, .008), (.066, .022), (.050, .026)], segs=6, mat=BR, smooth=15)
                b.lathe([(.043, .026), (.046, .130)], segs=6, mat="glass", caps=(False, False), smooth=15)
                for i in range(6):
                    w = math.radians(60 * i)
                    b.cyl((.052 * math.cos(w), .052 * math.sin(w), .024), (.052 * math.cos(w), .052 * math.sin(w), .132), .006, segs=4, mat=GN, bevel=0)
                b.lathe([(.070, .130), (.072, .140), (.030, .182), (.022, .200), (.014, .214), (0, .216)], segs=6, mats=[BR, BR, GN, BR, BR], caps=(True, False), smooth=15)
        # staff and pennant behind the left temple
        f0, f1 = V((.452, .120, 7.99)), V((.478, .150, 8.84))
        for s_ in (.10, .34):
            with b.at(aim(f0.lerp(f1, s_ - .03), f1)):
                b.lathe([(.030, 0), (.034, .01), (.034, .045), (.030, .055)], segs=8, mat=GN)
            q = f0.lerp(f1, s_)
            with b.at(T(q.x - .050, q.y, q.z)):
                b.box((.090, .050, .030), mat=GN, bevel=.004)
        b.tube([f0, f1], [.015, .010], segs=7, mat=BR)
        with b.at(aim(f1, f1 + (f1 - f0))):
            b.lathe([(.010, -.004), (.022, .006), (.022, .018), (.010, .030), (.026, .066), (0, .140)], segs=4, mat=G, caps=(True, False), smooth=10)
        fly = lambda u: V((.54 * u, .27 * u, -.10 * u * u)) + V((.30, -.62, 0)) * (.085 * math.sin(u * 6.2) * u ** .6)

        def flag(u, v):
            p = f0.lerp(f1, .96 - .27 * v * (1 - .30 * u)) - V((0, 0, .0))
            return p + fly(u) + V((0, 0, .020 * math.sin(u * 5 + 1) - .03 * u))
        cut = lambda u, v: flag(u * (1 - .26 * max(0, 1 - abs(v - .5) * 2)), v)      # swallow tail
        b.plate(cut, us=[0, .14, .28, .42, .56, .70, .85, 1], vs=[0, .25, .5, .75, 1], t=.009, trim=.020, mat=RED, tmat=G, back_mat=RED, bevel=0, smooth=50, inlay=False)


# ------------------------------------------------------------------ torso
def link(b, m, w, h, d=.050):
    """One thick cast link of the belt and the pin to its neighbour."""
    c = min(w, h) * .30
    o = [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
    rg = lambda s, z: [V((x - math.copysign(s, x), y - math.copysign(s, y), z)) for x, y in o]
    with b.at(m):
        b.loft([rg(0, -.01), rg(-.004, d * .55), rg(.016, d), rg(.046, d * .92), rg(.058, -.01)], mat=G, caps=(False, False), smooth=22)
        with b.at(T(w * .5 + .012, 0, d * .30)):
            b.box((.060, h * .44, d * .9), mat=GN, bevel=.006)


def key(b, top, L, tilt=0.0, k=1.0):
    """Key of a fortress on its ring, hanging from `top` in front of the apron."""
    with b.at(T(*top), R("Y", tilt), R("X", 79), S(k)):
        b.lathe([(.060, -.010), (.078, -.010), (.078, .010), (.060, .010), (.060, -.010)], segs=12, mat=BR, caps=(False, False), smooth=20)
        with b.at(T(0, -.145, .004)):
            b.lathe([(.046, -.014), (.050, .014), (.082, .014), (.086, -.014), (.046, -.014)][::-1], segs=10, mat=ST, caps=(False, False), smooth=20)
        b.cyl((0, -.225, .004), (0, -L, .004), .019, .016, segs=7, mat=ST, bevel=0)
        for y in (-.25, -.285):
            with b.at(T(0, y, .004) @ R("X", 90)):
                b.lathe([(.018, -.010), (.030, -.006), (.030, .006), (.018, .010)], segs=7, mat=BR, caps=(False, False))
        o = [(.010, -L + .01), (.112, -L + .01), (.112, -L + .042), (.075, -L + .042), (.075, -L + .066), (.112, -L + .066), (.112, -L + .120), (.010, -L + .120)]
        with b.at(T(0, 0, -.010)):
            b.prism(o, .028, mat=ST, bevel=.003)


def torso(b):
    C, W_, Hp = BA.chest_surf(), BA.waist_surf(), BA.hip_surf()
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
            ram(b, C(s * 68, 6.14, -.060), C(s * 66, 6.66, -.056), .034)
            duct(b, C, [(s * 78, 6.24), (s * 76, 6.55), (s * 79, 6.92)], .026, -.056, mat="copper")
            duct(b, C, [(s * 100, 6.22), (s * 104, 6.50), (s * 100, 6.80)], .028, -.058, mat=BR)
            for z_ in (6.42, 6.72):
                rib(b, C, z_, s * 94, s * 174, -.072, w=.080, h=.028, n=6)
            duct(b, C, [(s * 140, 6.30), (s * 144, 6.60), (s * 138, 6.96)], .030, -.060, mat=BR)
            duct(b, C, [(s * 154, 6.28), (s * 158, 6.60), (s * 152, 7.00)], .022, -.054)
            b.plate(wrap(C, (-34, 34), 6.98, 6.14, -.30), us=5, vs=[0, .33, .36, .66, .69, 1], t=.04, mat=LE, bevel=.008, back=False)
        # arming collar: a quilted roll between the steel ring and the breast walls
        with b.at(T(0, .036, 0)):
            b.lathe([(.370, 7.12), (.440, 7.14), (.470, 7.24), (.400, 7.20)], segs=20, mat=DK, caps=(False, False))
            for z_, r_ in ((7.235, .452), (7.315, .440)):
                b.lathe([(r_ - .060, z_ - .030), (r_ - .010, z_ - .042), (r_ + .028, z_ - .018), (r_ + .030, z_ + .018), (r_ - .010, z_ + .042), (r_ - .060, z_ + .030)], segs=20, mat=RED, caps=(False, False), smooth=60)
        b.wound(aim((-.66, -.84, 6.46), (-.86, -1.5, 6.40), up=(0, 0, 1)), .30, .17, rot=48, late=0)
        tear(b, C, -152, 6.66, .28, .17, -35, 1)
        b.wound(aim((.80, -.80, 6.36), (1.1, -1.3, 6.3), up=(0, 0, 1)), .22, .13, rot=-55, late=2)
        plates = []

        def side():
            # shoulder yoke: drum, ribbed seat and a strut
            b.cyl((.62, .04, 6.70), (1.25, .04, 6.70), .285, segs=20, mat=DK)
            with b.at(T(0, .04, 6.70) @ R("Y", 90)):
                b.lathe([(.30, .88), (.43, .90), (.46, .93), (.46, .99), (.37, 1.00), (.37, 1.04), (.45, 1.05), (.45, 1.11), (.36, 1.13)], segs=18,
                        mats=[DK, DK, GN, DK, DK, GN, GN, DK], caps=(False, False))
            b.piston((.60, -.38, 6.36), (1.20, -.20, 6.56), r=.048)
            b.cyl((1.10, .04, 6.98), (1.10, .04, 7.14), .135, segs=10, mat=GN, bevel=0)
            # breast plate: half of a prow, its inner edge keeps clear of the crystal like the gorge of a bastion
            br = sheet(b, flatten([[(.255, -.735, 7.085), (.50, -.690, 7.070), (.77, -.580, 7.005), (.965, -.410, 6.905)],
                           [(.405, -.985, 6.655), (.62, -.895, 6.650), (.90, -.745, 6.630), (1.085, -.500, 6.600)],
                           [(.225, -.905, 6.300), (.44, -.850, 6.185), (.75, -.720, 6.055), (.965, -.480, 6.175)]], 1, 1),
                       t=.060, trim=.046, rows="B6", rivets=[(.90, .16), (.90, .84)], back=False, bevel=.005)
            plates.append(br)
            chip(b, br, "B", .30 if len(plates) == 1 else .55, .11, len(plates))
            chip(b, br, "T", .72 if len(plates) == 1 else .30, .09, 4 + len(plates))
            quoin_row = [(.02, .5), (.33333, .5), (.66667, .5), (.985, .5)]
            etch(b, br, quoin_row, .013, h=.011, mat=G)                 # cordon along the ridge of the breast
            # cheek of the gorge: a splayed wall from the breast plate down to the frame of the crystal
            b.plate(net([[(.100, -.640, 7.170), (.255, -.715, 7.095)], [(.315, -.850, 6.680), (.405, -.965, 6.655)], [(.110, -.800, 6.370), (.225, -.885, 6.290)]]),
                    us=2, vs=[0, .25, .5, .75, 1], t=.03, mat=GN, bevel=0, back=False, smooth=12)
            # flank: mail under two straps
            b.plate(wrap(C, (80, 128), 6.84, 6.06, -.035), us=5, vs=3, t=.02, mat=ML, bevel=0, back=False, smooth=60)
            for z_ in (6.58, 6.30):
                A = linspace(84, 130, 5)
                strap(b, [C(a, z_ + .0006 * (a - 84), -.012) for a in A], [C(a, z_, .1) - C(a, z_, 0) for a in A], .046, .020, buckle=.42)
            # shoulder strap plate between the breast wall and the pauldron, falling outwards to shed water
            tz = sheet(b, [[(.46, -.24, 7.200), (.49, .04, 7.255), (.46, .28, 7.230)], [(.70, -.30, 7.130), (.74, .04, 7.180), (.70, .31, 7.150)],
                           [(.93, -.28, 7.035), (.97, .04, 7.070), (.93, .29, 7.050)]], t=.044, trim=.030, back=False)
            joint(b, tz, [(.5, .10), (.5, .90)], .006)
            # breast wall beside the neck: battered, with a cordon, one crenel and a loophole
            K = work([(7.02, [(.33, -.575), (.600, -.455), (.720, .020), (.565, .470), (.16, .625)]), (7.30, [(.33, -.525), (.570, -.420), (.680, .020), (.530, .440), (.15, .580)]),
                      (7.56, [(.33, -.500), (.555, -.405), (.660, .020), (.520, .425), (.15, .562)])], closed=False)
            top = [(0, 7.335), (.16, 7.415), (.25, 7.50), (.38, 7.545), (.45, 7.470), (.56, 7.470), (.63, 7.560), (.80, 7.560), (1, 7.53)]
            kw = face(b, K, .04, 3.96, top, [(0, 7.09), (1, 7.09)], zs=(7.300,), t=.050, trim=.032, sides="TLR", rivets=[(.06, .62), (.94, .70), (.22, .78), (.40, .78), (.60, .78), (.78, .78)], rivet_r=.016)
            mould(b, K, .04, 3.96, [(7.322, .004), (7.316, .026), (7.292, .026), (7.284, .004)])
            for u, v in ((.315, .36), (.71, .36)):
                with b.at(kw(u, v)):
                    b.box((.066, .150, .014), mat=G, bevel=.004)
                    with b.at(T(0, 0, .006)):
                        b.box((.022, .112, .008), mat="rubber", bevel=0)
            # back: two planes that meet at the spine, like the roof of a magazine
            bp = sheet(b, [[(.930, .500, 6.95), (.560, .700, 7.06), (.100, .700, 7.11)], [(1.010, .520, 6.56), (.600, .795, 6.60), (.120, .790, 6.62)],
                           [(.800, .520, 6.24), (.480, .700, 6.14), (.090, .705, 6.06)]], t=.050, trim=.040, rows="T4 B4", back=False)
            step(b, bp, .10, .46, [(0, .20), (.5, .14), (1, .14)], [(0, .78), (1, .84)], off=.014)
            joint(b, bp, [(.55, .08), (.55, .5), (.55, .92)], .006)
            # chest exhaust below the breast plate, pointing down
            p, d = V(SP.thrusters["thruster_chest_L"][0]), V(SP.thrusters["thruster_chest_L"][1]).normalized()
            with b.at(T(*p), S(1.35)):
                nozzle(b, aim(d * -.155, (0, 0, 0)), .098, .155, segs=12)
            b.cyl(p - d * .24, p - d * .42, .105, .15, segs=12, mat=GN, bevel=0)
            # main thruster on the back: a casemate that grows out of the shoulder blade, heat colours round the bell
            p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
            with b.at(T(*p), S(2.15)):
                o = V((0, 0, 0))
                nozzle(b, aim(d * -.13, o), .112, .235, segs=14)
                with b.at(aim(d * -.13, o)):
                    b.lathe([(.080, -.050), (.097, -.045), (.097, -.020), (.080, -.015)], segs=14, mat="temper", caps=(False, False), smooth=20)
                    for q in (-1, 1):
                        b.piston((q * .108, .01, -.17), (q * .116, .01, .085), r=.0135, segs=6)
                hs = net([[(-.190, -.205, .345), (-.060, -.165, .375), (.085, -.255, .335)], [(-.188, -.040, .235), (-.050, .030, .260), (.098, -.085, .225)],
                          [(-.140, .030, .120), (-.022, .070, .095), (.100, -.020, .110)]])
                h_ = b.plate(hs, us=[0, .5, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.019, bevel=.004, flip=True, smooth=12, rivets=[(.16, .14), (.84, .14)], rivet_r=.010)
                for q in (-1, 1):                # heat shield at the mouth, stained by the exhaust
                    for v in (.70, .80):
                        with b.at(h_(.5 + q * .24, v)):
                            b.box((.070, .009, .010), mat="rubber", bevel=0)
                b.plate(lambda u, v: hs(lerp(.10, .90, u), lerp(.885, 1.05, v)) + V((0, .004, 0)), us=[0, .5, 1], vs=2, t=.012, mat=GN, bevel=0, flip=True, back=False, smooth=12)
        twice(b, side)
        # the plan of the fortress round its citadel: trace, covered way and the ravelins, engraved into the breast plates
        tr = tree_of(b, [q.piece for q in plates])
        M = aim((0, -1.5, 6.64), (0, -3, 6.64), up=(0, 0, 1))
        for s in (-1, 1):
            m = lambda o: [(s * x, y) for x, y in o]
            draw(b, tr, M, m([(.30, .320), (.545, .320), (.545, .395), (.640, .375), (.840, .255), (.865, .120), (.770, .090), (.690, .105), (.690, -.170), (.780, -.160), (.890, -.235),
                              (.800, -.400), (.640, -.455), (.590, -.375), (.27, -.300)]), .0135, h=.009)
            draw(b, tr, M, m([(.655, .435), (.895, .285), (.930, .060), (1.005, -.030), (.930, -.130), (.960, -.240)]), .0060, h=.005)
            draw(b, tr, M, m([(.755, .050), (.865, -.030), (.755, -.115), (.755, .050)]), .0070, h=.006)
        with b.mirrored():
            dent(b, plates[1], .50, .74, .115, seed=3, cracks=7)
        dent(b, plates[0], .17, .745, .062, depth=.018, seed=8, cracks=5)
        # throat plate
        th = sheet(b, [[(-.325, -.475, 7.375), (0, -.520, 7.310), (.325, -.475, 7.375)], [(-.335, -.590, 7.115), (0, -.630, 6.985), (.335, -.590, 7.115)]], more=(.5,), t=.044, trim=.032,
                   rivets=[(.10, .5), (.90, .5)])
        joint(b, th, [(.25, .12), (.25, .88)], .005)
        joint(b, th, [(.75, .12), (.75, .88)], .005)
        # spine: a caponier that covers the joint of the two roofs; cape yoke; the back stays free of tanks and pipes
        sp = sheet(b, [[(.120, .690, 7.15), (0, .740, 7.17), (-.120, .690, 7.15)], [(.185, .795, 6.72), (0, .860, 6.72), (-.185, .795, 6.72)],
                       [(.150, .760, 6.36), (0, .825, 6.36), (-.150, .760, 6.36)], [(.030, .665, 5.99), (0, .690, 5.95), (-.030, .665, 5.99)]], t=.050, trim=.032, rows="L5 R5", back=False)
        for v in (.44, .56):
            etch(b, sp, [(.16, v - .03), (.5, v + .04), (.84, v - .03)], .008)
        yoke = net([[(.50, .60, 7.125), (.24, .735, 7.135), (0, .785, 7.14), (-.24, .735, 7.135), (-.50, .60, 7.125)],
                    [(.48, .665, 6.975), (.24, .800, 6.965), (0, .850, 6.935), (-.24, .800, 6.965), (-.48, .665, 6.975)]])
        armour(b, yoke, us=[0, .25, .5, .75, 1], vs=2, trim=0, mat=G, rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_mat=BR)
        # cape clasp on the left collarbone: a small star fort
        with b.at(aim((.735, -.590, 7.050), (.79, -.94, 7.22)), S(2.25)):
            b.lathe([(.070, -.05), (.078, 0), (.078, .012), (.066, .022), (.058, .012), (0, .012)], segs=18, mat=G, caps=(False, False))
            b.prism(bastion_trace(.058, 5), .012, mat=BR, bevel=.0015, back=False)
            b.lathe([(.020, .012), (.018, .021), (0, .023)], segs=5, mat=FL, caps=(False, False), smooth=10)
    # ---- hatch with the Aether crystal
    with b.bone("hatch"):
        sheet(b, [[(-.285, -.650, 7.03), (0, -.720, 7.02), (.285, -.650, 7.03)], [(-.345, -.835, 6.645), (0, -.870, 6.645), (.345, -.835, 6.645)], [(-.16, -.790, 6.30), (0, -.820, 6.22), (.16, -.790, 6.30)]],
              t=.05, trim=.036, back=False)
        pts = lambda x, zt, zb, ys, yt, yb: [V((0, yt, zt)), V((-x, ys, 6.64)), V((0, yb, zb)), V((x, ys, 6.64))]
        BA.kite(b, pts(.200, 6.970, 6.350, -.915, -.850, -.880), pts(.325, 7.270, 6.225, -.870, -.540, -.745),
                pts(.255, 7.090, 6.285, -.910, -.745, -.840), .060)
        with b.at(T(0, -.880, 6.66) @ R("X", 87)):
            b.gem(.39, .615, .115)

        def side():
            b.cyl((.10, -.545, 7.105), (.27, -.520, 7.105), .042, segs=10, mat=G, bevel=.008)
            b.rivet(aim((.290, -.915, 6.64), (.32, -1.3, 6.64)), .024, BR)
            for z_, x_ in ((6.86, .222), (6.45, .205)):       # claws that hold the frame
                with b.at(aim((x_, -.845, z_), (x_ + .12, -1.2, z_), up=(0, 0, 1))):
                    b.box((.055, .050, .075), mat=BR, bevel=.006)
        twice(b, side)
    # ---- plackart: the free seat on the belly, carried by the chest (bone of trophy_mount_torso)
    with b.bone("spine_upper"):
        shield_zone(b, (0, -.80, 5.86), (0, -1, 0), .36, .30)
        shield_zone(b, (0, -.90, 6.62), (0, -1, 0), .34, .40)
        sheet(b, [[(-.440, -.585, 6.275), (-.225, -.715, 6.235), (.225, -.715, 6.235), (.440, -.585, 6.275)], [(-.540, -.655, 6.120), (-.292, -.806, 6.160), (.292, -.806, 6.160), (.540, -.655, 6.120)],
                  [(-.450, -.690, 5.660), (-.292, -.831, 5.580), (.292, -.831, 5.580), (.450, -.690, 5.660)], [(-.30, -.705, 5.580), (-.190, -.800, 5.515), (.190, -.800, 5.515), (.30, -.705, 5.580)]],
              t=.056, trim=.036, inlay=False, back=False, rivets=[(.11, .30), (.89, .30), (.11, .62), (.89, .62)], rivet_r=.016)
        pad(b, BA.torso_field(), t=.040, trim=.026, back=False)
        for s in (-1, 1):        # brackets to the ribs
            b.cyl((s * .30, -.50, 6.16), (s * .33, -.66, 6.06), .040, segs=8, mat=GN, bevel=0)
    # ---- abdomen: mail over the machine, leather and small scarp plates on the flanks
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, s, -.045) for a in range(0, 360, 20)] for s in (5.24, 5.70, 6.13)], mat="rubber")
        b.loft([[W_(a, s, .012 + .010 * math.sin(a * .21 + s * 9)) for a in range(0, 360, 12)] for s in (5.44, 5.58, 5.72, 5.86, 6.00, 6.12)], mat=ML, caps=(False, False), smooth=70)

        def side():
            b.piston((.435, -.470, 5.50), (.545, -.520, 6.05), r=.040)
            b.hose([(.50, .36, 5.40), (.64, .42, 5.72), (.56, .46, 6.06)], .046, segs=7, mat="rubber", ribs=.115, n=5)
            for i, (z0, a0, a1) in enumerate(((6.10, 52, 100), (5.90, 48, 96), (5.70, 52, 100))):
                armour(b, wrap(W_, (a0, a1), [(0, z0), (1, z0 + .03)], [(0, z0 - .20), (.5, z0 - .285), (1, z0 - .17)], .034 + .010 * (i % 2)), us=[0, .5, 1], vs=[0, .5, 1], t=.040, trim=.028,
                       rivets=[(.5, .30)], rivet_r=.015, back=False, smooth=12)
            A = linspace(104, 176, 7)
            for z_ in (5.90, 5.66):
                strap(b, [W_(a, z_, .026) for a in A], [W_(a, z_, .1) - W_(a, z_, 0) for a in A], .042, .018, buckle=.30)
            armour(b, wrap(W_, (116, 150), [(0, 6.02), (1, 6.04)], [(0, 5.66), (.5, 5.56), (1, 5.66)], .050), us=[0, .5, 1], vs=[0, .5, 1], t=.044, trim=.032, rivets=[(.5, .30)], back=False, smooth=12)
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
        for s in (-1, 1):
            rib(b, Hp, 5.10, s * 28, s * 174, -.034, w=.11, h=.026, n=9)
            for a, r, m in ((36, .028, BR), (47, .022, "rubber"), (126, .028, BR), (139, .022, "rubber")):
                duct(b, Hp, [(s * a, 4.90), (s * (a + 2), 5.08), (s * a, 5.25)], r, -.030, mat=m, n=1)
        tear(b, Hp, 44, 5.06, .18, .12, 20, 3)
        # belt: thick cast links on a broad leather
        b.plate(lambda u, v: Hp(lerp(-180, 180, u), lerp(5.655, 5.285, v), .018), us=25, vs=2, t=.02, mat=LE, bevel=0, back=False, smooth=60)
        for e in (5.625, 5.315):                  # stitched edge
            b.tube([Hp(a, e, .028) for a in range(20, 341, 16)], .010, segs=4, mat=LE)

        def side():
            A, acc, out = linspace(22, 180, 80), 0.0, []
            for a, c in zip(A, A[1:]):
                d = (Hp(c, 5.47, .03) - Hp(a, 5.47, .03)).length
                if acc + d >= .155 + .297 * len(out):
                    out.append(c)
                acc += d
            for a in out[:7]:
                p = Hp(a, 5.47, .030)
                n = (Hp(a, 5.47, .13) - p).normalized()
                link(b, aim(p, p + n, up=(0, 0, 1)) @ MIRROR @ R("Y", 0), .262, .235)
            # plates in front of and behind the hip joint
            armour(b, wrap(Hp, (29, 62), 5.25, [(0, 4.78), (1, 4.98)], .018), us=[0, .5, 1], vs=[0, .5, 1], t=.046, trim=.034, rivets=[(.5, .25)], back=False, smooth=12)
            armour(b, wrap(Hp, (118, 150), 5.25, [(0, 4.94), (1, 4.84)], .018), us=[0, .5, 1], vs=[0, .5, 1], t=.046, trim=.034, rivets=[(.5, .5)], back=False, smooth=12)
        twice(b, side)
        # mail and leather below the apron
        w, y = [(5.3, .44), (4.6, .56), (4.1, .58)], [(5.3, -.640), (4.6, -.745), (4.1, -.800)]
        dag = [(i / 12, 4.34 if i % 2 else 4.20 + .05 * abs(i - 6) / 3) for i in range(13)]
        b.plate(BA.front(w, 2 * [(0, 5.30)] + [(1, 5.30)], dag, y, .05), us=[i / 12 for i in range(13)], vs=[0, .35, .7, 1], t=.020, mat=ML, back_mat=ML, bevel=0, smooth=60)
        for i, (x, z1) in enumerate(((-.455, 4.16), (-.265, 3.98), (.265, 3.94), (.455, 4.18))):
            P = [V((x * .82, -.735, 5.18)), V((x * .95, -.800, 4.70)), V((x * 1.03, -.842, lerp(4.70, z1, .5))), V((x * 1.06, -.862, z1))]
            strap(b, P, [V((.10 * x, -1, .05))] * 4, .066, .020, mat=RED if i in (1, 2) else LE)
            for k in (.30, .62, .93):
                p = P[2].lerp(P[3], k)
                bolt(b, aim(p + V((0, -.020, 0)), p + V((0, -1, 0))), .019, G)
        # apron: an arrowhead work in front of the gate
        w, y = [(5.37, .400), (4.86, .525), (3.86, .030)], [(5.37, -.690), (4.86, -.850), (3.86, -.935)]
        ap = keep(b, armour, BA.front(w, [(0, 5.37), (1, 5.37)], [(0, 3.84), (1, 3.84)], y, .100),
                  [0, .25, .5, .75, 1], [0, .333, .52, .76, 1], t=.058, trim=.048, smooth=12, rows="L8 R8")
        st = step(b, ap, .13, .87, [(0, .115), (.5, .075), (1, .115)], [(0, .40), (.5, .735), (1, .40)], off=.018, vs=[0, .45, 1])
        for k in range(3):
            e = .115 * k
            etch(b, st, [(.13 + .06 * k, .36 + e), (.5, .52 + e), (.87 - .06 * k, .36 + e)], .0095 - .0018 * k, h=.006)
        # gate buckle: five bastions, the keys of the city below it
        with b.at(aim((0, -.800, 5.235), (0, -1.9, 4.96), up=(0, 0, 1))):
            b.prism(bastion_trace(.200, 5, shoulder=.72, flank=.62), .046, mat=G, bevel=.005, back=False)
            with b.at(T(0, 0, .046)):
                b.prism(bastion_trace(.165, 5, shoulder=.70, flank=.60), .010, mat=IV, bevel=.003, back=False)
                b.prism(bastion_trace(.112, 5), .022, mat=FL, bevel=.003, back=False)
                b.lathe([(.040, .020), (.034, .038), (0, .042)], segs=5, mat=G, caps=(False, False), smooth=10)
        for s in (-1, 1):                        # the two hooks that carry the apron
            with b.at(T(s * .275, -.735, 5.395)):
                b.box((.060, .050, .170), mat=GN, bevel=.006)
        b.cyl((.245, -.785, 5.190), (.245, -.905, 5.190), .020, segs=6, mat=GN, bevel=0)
        key(b, (.245, -.885, 5.140), .54, tilt=-6, k=1.15)
        # rear skirt: a shorter arrowhead over two side plates

        def side():
            RS = body_surf([(5.25, 5.25, .86, .6, .66), (4.5, 4.5, .96, .6, .86), (4.0, 4.0, .98, .6, .94)], n=2.7)
            armour(b, wrap(RS, (136, 171), 5.22, [(0, 4.52), (.5, 4.20), (1, 4.36)]), us=[0, .5, 1], vs=[0, .33, .66, 1], t=.048, trim=.040, rivets=[(.5, .14), (.16, .78), (.84, .78)], smooth=12)
        twice(b, side)
        sheet(b, [[(.34, .665, 5.24), (0, .755, 5.24), (-.34, .665, 5.24)], [(.42, .860, 4.66), (0, .985, 4.66), (-.42, .860, 4.66)], [(.035, 1.000, 3.98), (0, 1.010, 3.94), (-.035, 1.000, 3.98)]],
              cols=(.25, .75), more=(.25, .75), t=.052, trim=.044, rows="L5 R5")


# ------------------------------------------------------------------ shoulders
def parapet(b, D, t0, t1, z, merlons, low=-.075):
    """Cordon, low wall and the merlons along the crest of a work at height z."""
    mould(b, D, t0, t1, [(z - .070, low), (z + .095, low), (z + .098, -.012), (z + .034, -.004)], mat=IV)
    mould(b, D, t0, t1, [(z + .034, -.004), (z + .026, .028), (z - .008, .030), (z - .022, .002)])
    for t, w, h, shot in merlons:
        p, q = D(t, z + .030, low + .004), D(t, z + .030, .5)
        merlon(b, aim(p, q, up=(0, 0, 1)), w, h + .065, t=.052, shot=shot)


def gorge_wall(b, z0, z1, y0, y1):
    """Plate towards the neck that closes the work behind."""
    gw = sheet(b, [[(.955, y1 * .92, z1 - .13), (.895, y1 * .42, z1), (.895, y0 * .42, z1), (.955, y0 * .92, z1 - .13)], [(.965, y1, z0 + .04), (.925, y1 * .42, z0), (.925, y0 * .42, z0), (.965, y0, z0 + .04)]],
               more=(.5,), t=.048, trim=.040, sides="TLR", rivets=[(.10, .5), (.90, .5), (.30, .5), (.70, .5)])
    joint(b, gw, [(.5, .14), (.5, .94)], .006)


def shoulder_r(b):
    """Arrowhead bastion with a gun port, a rack of shot on its platform, and two lames; one face of the lower lame is a repair."""
    x, y, z = SP.shoulder
    D = work([(7.40, [(.965, -.660), (2.00, -.560), (2.40, .04), (2.00, .640), (.965, .680)]), (7.00, [(.925, -.810), (2.18, -.735), (2.66, .04), (2.18, .815), (.925, .830)]),
              (6.74, [(.905, -.900), (2.31, -.850), (2.95, .04), (2.31, .930), (.905, .920)])], closed=False)
    L1 = work([(6.84, [(1.28, -.700), (2.18, -.700), (2.66, .04), (2.18, .780), (1.28, .780)]), (6.20, [(1.28, -.760), (2.27, -.770), (2.84, .04), (2.27, .850), (1.28, .840)])], closed=False)
    L2 = work([(6.50, [(1.34, -.660), (2.16, -.670), (2.66, .04), (2.16, .750), (1.34, .740)]), (5.84, [(1.34, -.710), (2.24, -.730), (2.76, .04), (2.24, .810), (1.34, .790)])], closed=False)
    with b.bone("shoulder.L"), b.at(BA.shoulder_xf()):
        b.cyl((1.10, y, 7.02), (1.10, y, 7.24), .112, segs=10, mat=GN, bevel=0)
        with b.at(T(1.34, y, 7.235)):
            b.box((.70, .24, .09), mat=DK, bevel=.007)
        with b.hidden():
            b.plate(lambda u, v: D(lerp(0, 4, u), lerp(7.34, 6.80, v), -.085), us=5, vs=3, t=.02, mat=DK, bevel=0)
            b.plate(lambda u, v: L2(lerp(.5, 3.5, u), lerp(6.78, 6.10, v), -.050), us=[0, .1667, .5, .8333, 1], vs=2, t=.02, mat=DK, bevel=0)
        for zz, o in ((7.20, -.080), (6.92, -.080)):
            rib(b, D, zz, .15, 3.85, o, w=.085, h=.030, n=8)
        for t, r_, m in ((.35, .026, BR), (.80, .020, "rubber"), (1.35, .026, "copper"), (1.75, .020, "rubber"), (2.4, .026, BR), (3.2, .020, "rubber")):
            duct(b, D, [(t, 7.30), (t + .05, 7.08), (t, 6.84)], r_, -.062, mat=m, segs=5)
        # the two halves of the glacis, corner irons on the salient and the shoulders of the work
        rim = lambda a, c, d: [(0, a), (.5, c), (1, d)]
        f = face(b, D, .02, 1.985, 7.392, [(0, 6.80), (.4987, 6.735), (1, 6.655)], zs=(7.00,), cols=(.25, .75), t=.062, trim=.052, rows="B9", rivets=[(.10, .14), (.90, .14)])
        r = face(b, D, 2.015, 3.98, 7.392, [(0, 6.655), (.5013, 6.735), (1, 6.80)], zs=(7.00,), cols=(.25, .75), t=.062, trim=.052, rows="B9", rivets=[(.10, .14), (.90, .14)])
        quoin(b, D, 2.0, 6.68, 7.37, .085, zs=(7.00,), nb=4)
        for t in (1.0, 3.0):
            quoin(b, D, t, 7.045, 7.36, .050, nb=2)
        embrasure(b, f(.235, .33, .0), .36, .22)
        for u0, u1 in ((.055, .440),):                                # shallow steps below the gun port and on the rear
            step(b, f, u0, u1, .665, .855, off=.013)
            step(b, r, 1 - u1, 1 - u0, .12, [(0, .52), (.5, .56), (1, .52)], off=.016)
            step(b, r, 1 - u1, 1 - u0, .665, .855, off=.013)
        joint(b, f, [(.555, .10), (.555, .60), (.565, .90)], .007)
        joint(b, r, [(.445, .10), (.445, .60), (.435, .90)], .007)
        joint(b, f, [(.57, .585), (.95, .585)], .006)
        for q, sd, x_, w_ in ((f, "B", .36, .15), (f, "B", .81, .11), (f, "T", .88, .10), (r, "B", .22, .14), (r, "T", .36, .09)):
            chip(b, q, sd, x_, w_, int(x_ * 100))
        drain(b, f, .87, .10, .50, 1)
        drain(b, r, .16, .10, .52, 2)
        drain(b, r, .70, .60, .90, 4)
        dent(b, f, .745, .33, .130, depth=.034, seed=5, cracks=8)
        dent(b, r, .25, .30, .085, depth=.024, seed=6, cracks=5)
        b.wound(f(.62, .78), .27, .16, rot=-28, late=1)
        parapet(b, D, .02, 3.98, 7.40, [(.20, .27, .100, 0), (.58, .25, .100, 0), (1.32, .22, .112, 0), (1.72, .20, .112, 1), (2.30, .20, .112, 0), (2.70, .22, .112, 0), (3.42, .25, .100, 0), (3.80, .27, .100, 0)])
        deck = [tuple(D(t, 7.40, -.072).xy) for t in range(5)]
        with b.at(T(0, 0, 7.318)):
            b.prism(deck, .020, mat=GN, bevel=0, back=False)
        gorge_wall(b, 7.10, 7.575, -.60, .62)
        # rack of shot
        with b.at(T(1.62, .04, 7.338)):
            b.lathe([(.235, 0), (.235, .045), (.205, .045), (.195, .006), (0, .006)], segs=4, mats=[BR, BR, BR, DK], caps=(False, False), smooth=10)
            for i, (px, py, pz) in enumerate(((.085, 0, .085), (-.085, 0, .085), (0, .085, .085), (0, -.085, .085), (0, 0, .172))):
                with b.at(T(px, py, pz) @ R("X", 31 * i)):
                    q = [(.0845 * math.cos(math.radians(a)), .0845 * math.sin(math.radians(a))) for a in (-72, -36, 0, 36, 72)]
                    b.lathe([(0, -.0845)] + q + [(0, .0845)], segs=9, mat="old_iron", caps=(False, False), smooth=70)
        # lames
        la = face(b, L1, .30, 3.70, 6.82, [(0, 6.46), (.206, 6.32), (.5, 6.18), (.794, 6.32), (1, 6.46)], off=lambda u, v: .01 + .03 * v, t=.050, trim=.046, sides="BLR", rows="B10", cols=(.353, .647))
        lb = face(b, L2, .42, 3.58, 6.44, [(0, 6.13), (.1835, 5.98), (.5, 5.84), (.8165, 5.98), (1, 6.13)], off=lambda u, v: .01 + .03 * v, t=.050, trim=.046, sides="BLR", rows="B10", cols=(.342, .658), more=(.55,))
        hem(b, L2, .50, 3.50, 6.16, [(0, 6.11), (.1667, 6.00), (.5, 5.87), (.8333, 6.00), (1, 6.11)], -.035, 11, .125)
        joint(b, la, [(.353, .30), (.353, .86)], .006)
        joint(b, la, [(.647, .30), (.647, .86)], .006)
        for q, sd, x_, w_ in ((la, "B", .30, .13), (la, "B", .72, .10), (lb, "B", .11, .12), (lb, "B", .56, .15)):
            chip(b, q, sd, x_, w_, int(x_ * 100))
        quoin(b, L1, 2.0, 6.24, 6.56, .070, off=.036, nb=2)
        # repair: a sheet of plain iron, riveted over a hole in the front face of the lower lame
        pt = step(b, lb, .205, .475, [(0, .38), (1, .34)], [(0, .84), (.86, .855), (1, .80)], off=.022, mat=IRON, t=.030, inlay=False)
        for u, v in [(i / 5 * .88 + .06, .11) for i in range(6)] + [(i / 5 * .88 + .06, .89) for i in range(6)] + [(.06, .5), (.94, .5)]:
            bolt(b, pt(u, v), .0165, GN)
        for i, u in enumerate((.24, .59, .94)):
            rust(b, lb, lerp(.205, .475, u), .85, .97, .009, i)
        for u in (.07, .93):
            clasp(b, la(u, .80, .01), w=.08, h=.17)
        b.wound(la(.66, .55), .22, .13, rot=20, late=3)


def shoulder_l(b):
    """The lower bastion: its front face is the free seat; it ends above the trophy of the upper arm, the mantle hangs below."""
    x, y, z = SP.shoulder
    I = (-.673, 1.839, 7.113)
    fy = lambda x_, z_: I[0] + (.046 + .182 * (x_ - I[1]) + .358 * (z_ - I[2])) / .916       # plane 46 mm below the seat

    def row(z_, xi, xc, tip, rx, ry, ri):
        return [(xi, fy(xi, z_)), (xc, fy(xc, z_)), (tip, .04), (rx, ry), (xi, ri)]
    D = work([(7.40, row(7.40, .975, 2.13, 2.38, 1.94, .600, .640)), (7.06, row(7.06, .945, 2.28, 2.58, 2.02, .775, .800)), (6.84, row(6.84, .930, 2.36, 2.80, 2.09, .945, .950))], closed=False)
    with b.bone("shoulder.L"), b.at(BA.shoulder_xf()):
        b.cyl((1.10, y, 7.02), (1.10, y, 7.24), .112, segs=10, mat=GN, bevel=0)
        with b.at(T(1.34, y, 7.235)):
            b.box((.70, .24, .09), mat=DK, bevel=.007)
        with b.hidden():
            b.plate(lambda u, v: D(lerp(0, 4, u), lerp(7.34, 6.88, v), -.085), us=5, vs=3, t=.02, mat=DK, bevel=0)
        rib(b, D, 7.05, .15, 3.85, -.080, w=.085, h=.030, n=8)
        for t, r_, m in ((1.3, .024, BR), (1.7, .020, "rubber"), (2.35, .024, BR), (2.8, .020, "rubber"), (3.4, .024, "copper")):
            duct(b, D, [(t, 7.30), (t + .05, 7.10), (t, 6.92)], r_, -.062, mat=m, segs=5)
        f = face(b, D, .02, 1.985, 7.392, [(0, 6.885), (.4987, 6.83), (1, 6.745)], zs=(7.06,), cols=(.25, .75), t=.062, trim=.048, rows="B9")
        r = face(b, D, 2.015, 3.98, 7.392, [(0, 6.745), (.5013, 6.83), (1, 6.885)], zs=(7.06,), cols=(.25, .75), t=.062, trim=.048, rows="B9", rivets=[(.10, .14), (.90, .14)])
        quoin(b, D, 2.0, 6.77, 7.37, .085, zs=(7.06,), nb=3)
        quoin(b, D, 3.0, 7.085, 7.36, .050, nb=2)
        pad(b, BA.seat_shoulder(), t=.050, trim=.026, back=False)
        embrasure(b, f(.765, .30, .0), .26, .17)
        step(b, r, .56, .945, .12, [(0, .52), (.5, .56), (1, .52)], off=.016)
        joint(b, r, [(.445, .10), (.445, .60), (.435, .90)], .007)
        joint(b, f, [(.045, .12), (.045, .86)], .006)
        drain(b, r, .16, .10, .54, 12)
        drain(b, f, .93, .10, .55, 13)
        drain(b, r, .75, .62, .92, 14)
        for q, sd, x_, w_ in ((f, "B", .18, .12), (f, "B", .70, .14), (r, "B", .60, .13), (f, "T", .90, .09)):
            chip(b, q, sd, x_, w_, int(x_ * 100))
        dent(b, r, .29, .32, .090, depth=.026, seed=16, cracks=6)
        b.wound(r(.52, .66), .26, .15, rot=30, late=2)
        parapet(b, D, .02, 3.98, 7.40, [(.17, .24, .060, 0), (1.50, .24, .085, 0), (2.50, .26, .085, 0), (3.30, .24, .085, 1), (3.74, .25, .085, 0)])
        deck = [tuple(D(t, 7.40, -.072).xy) for t in range(5)]
        with b.at(T(0, 0, 7.318)):
            b.prism(deck, .020, mat=GN, bevel=0, back=False)
        # platform: grating of the drain, trap with its ring, dust in the corner
        with b.at(T(1.50, .04, 7.338)):
            b.box((.46, .42, .022), mat=IRON, bevel=.005)
            for s in (-1, 1):
                with b.at(T(s * .13, 0, .016)):
                    b.box((.050, .44, .012), mat=BR, bevel=0)
            with b.at(T(.0, -.10, .018) @ R("Y", 90)):
                b.lathe([(.040, -.008), (.056, -.008), (.056, .008), (.040, .008)], segs=8, mat=BR, caps=(False, False))
        gorge_wall(b, 7.10, 7.555, -.60, .62)


# ------------------------------------------------------------------ arms (left)
def arm(b, left=True):
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    limb = lambda half, back, zs: work([(zz, [(x + px * k, y + py * k) for px, py in half + back]) for zz, k in zs])
    U = limb([(0, -.405), (.225, -.375), (.355, -.265), (.355, .285)], [(.225, .395), (0, .415), (-.225, .385), (-.330, .250), (-.330, -.230), (-.225, -.365)], ((6.46, .88), (6.10, 1.0), (5.40, .965)))
    F = work([(zz, [(x + px * kx, y + py * ky) for px, py in ((0, -.600), (.270, -.505), (.497, -.290), (.497, .310), (.270, .525), (0, .620), (-.270, .505), (-.455, .290), (-.455, -.270), (-.270, -.485))])
              for zz, kx, ky in ((5.36, .93, .86), (5.20, 1.022, 1.0), (4.62, .965, .93), (4.46, .86, .84))])
    Cf = work([(zz, [(x + px * k, y + py * k) for px, py in ((0, -.520), (.255, -.440), (.440, -.250), (.440, .270), (.255, .460), (0, .540), (-.255, .440), (-.410, .250), (-.410, -.230), (-.255, -.420))])
               for zz, k in ((4.66, .93), (4.44, .96), (4.06, 1.20))])
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        with b.bone("upper_arm.L"):
            b.cyl((x, y, z - .18), (x, y, ez + .12), .195, .165, segs=18, mat=DK)
            for zz in (6.30, 6.19, 6.08):
                with b.at(T(x, y, zz)):
                    b.lathe([(.19, -.036), (.225, -.018), (.225, .018), (.19, .036)], segs=16, mat="rubber", caps=(False, False))
            if left:       # cap on the shoulder ball: this side has no lames that hide it
                with b.at(T(x + .345, y, z) @ R("Y", 90)):
                    b.lathe([(.255, -.10), (.255, .010), (.235, .030), (.190, .030), (.180, .012), (.085, .012), (.075, .040), (0, .046)], segs=10,
                            mats=[GN, GN, G, G, DK, DK, BR], caps=(False, False), smooth=15)
                    for i in range(5):
                        a = math.radians(72 * i)
                        bolt(b, T(.132 * math.cos(a), .132 * math.sin(a), .012), .016, BR)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            for z_ in (5.98, 5.76):
                rib(b, U, z_, .4, 9.6, -.088, w=.055, h=.022, n=10)
            duct(b, U, [(1.1, 6.24), (1.0, 6.04), (1.15, 5.84)], .028, -.078, mat=BR)
            duct(b, U, [(2.3, 6.28), (2.5, 6.06), (2.3, 5.80)], .024, -.078)
            duct(b, U, [(4.0, 6.24), (3.9, 6.04), (4.1, 5.84)], .028, -.078, mat="copper")
            duct(b, U, [(7.4, 6.10), (7.6, 5.94), (7.4, 5.78)], .024, -.084)
            lo = (5.56, 5.44) if left else (5.80, 5.66)
            up = face(b, U, .55, 4.45, [(0, 6.30), (.5, 6.44), (1, 6.30)], [(0, lo[0] + .16), (.372, lo[0]), (.5, lo[1]), (.628, lo[0]), (1, lo[0] + .16)], off=.014, t=.050, trim=.038,
                      rivets=[(.05, .30), (.95, .30), (.05, .72), (.95, .72), (.24, .14), (.76, .14)])
            if left:
                pad(b, BA.seat_upper(), t=.046, trim=.026, back=False)
            else:
                step(b, up, .385, .615, [(0, .30), (.5, .22), (1, .30)], [(0, .70), (.5, .84), (1, .70)], off=.024, t=.04, trim=.026, rivets=[(.5, .5)])
                dent(b, up, .18, .42, .060, depth=.018, seed=21, cracks=5)
            b.wound(up(.20, .60), .17, .11, rot=40, late=1)
            # inner side: quilted cloth under a plate on two straps
            b.plate(lambda u, v: U(lerp(4.6, 9.4, u), lerp(6.24, 5.62, v), -.030), us=linspace(0, 1, 9), vs=[0, .25, .5, .75, 1], t=.02, mat=LE, bevel=0, back=False, smooth=60)
            face(b, U, 6.1, 8.9, [(0, 6.14), (.5, 6.20), (1, 6.14)], [(0, 5.82), (.5, 5.70), (1, 5.82)], off=-.004, t=.044, trim=.034, rivets=[(.10, .5), (.90, .5)], back=False)
            for tt in ((4.5, 6.2), (8.8, 10.5)):
                A = linspace(*tt, 5)
                zz = 5.96
                strap(b, [U(a, zz, .006) for a in A], [U(a, zz, .1) - U(a, zz, 0) for a in A], .040, .018, buckle=.5)

            def side():
                strut(b, (x + .100, y - .275, 6.02), (x + .100, y - .245, ez + .06), .056)
                with b.at(T(x + .215, y, ez + .10)):
                    b.box((.062, .26, .44), mat=GN, bevel=.006, taper=(1, .8))
            twice(b, side, x)
            b.hose([(x - .10, y + .24, 6.02), (x - .15, y + .34, 5.72), (x - .08, y + .30, 5.34)], .040, segs=7, mat="rubber", ribs=.10, n=5)
        with b.bone("forearm.L"):
            b.hub(T(x, y, ez) @ R("Y", 90), .205, .60, mat=DK, bolts=6, segs=14)
            b.cyl((x, y, ez), (x, y, wz + .05), .185, .150, segs=14, mat=DK)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            zt = 5.05 if left else 5.16
            for z_, o in ((zt - .06, -.070), (4.82, -.070)):
                rib(b, F, z_, 0, 10, o, w=.075, h=.026, n=10)
            ram(b, F(1.5, zt, -.100), F(1.4, 4.76, -.095), .038)
            ram(b, F(3.9, zt, -.100), F(4.0, 4.76, -.095), .038)
            for t, r_, m in ((2.3, .030, "copper"), (.5, .028, BR), (4.6, .026, "rubber"), (6.5, .028, BR), (8.6, .026, "rubber")):
                duct(b, F, [(t, zt), (t + .12, 4.94), (t, 4.76)], r_, -.076, mat=m)
            # couter: an arrowhead behind the elbow
            cu = sheet(b, [[(x + .300, y + .300, 5.610), (x, y + .470, 5.850), (x - .300, y + .300, 5.610)], [(x + .400, y + .420, 5.400), (x, y + .810, 5.440), (x - .380, y + .420, 5.400)],
                           [(x + .345, y + .450, 5.140), (x, y + .670, 5.070), (x - .330, y + .450, 5.140)]], more=(.25, .75), t=.052, trim=.042, rivets=[(.12, .5), (.88, .5)], rows="B4")
            etch(b, cu, [(.16, .5), (.5, .5), (.84, .5)], .011, h=.010, mat=G)
            if left:                # fan plate over the hub, low enough for the trophy above it
                top = [(x + .345, y - .215, 5.370), (x + .372, y + .02, 5.440), (x + .345, y + .170, 5.370)]
            else:
                top = [(x + .345, y - .255, 5.500), (x + .372, y + .02, 5.690), (x + .345, y + .305, 5.500)]
            ry = .190 if left else .330
            sheet(b, [top, [(x + .395, y - (.215 if left else .300), 5.240), (x + .440, y + .02, 5.240), (x + .395, y + ry, 5.240)]], more=(.5,), t=.046, trim=.036, rivets=[(.5, .42)], rivet_r=.026, rivet_mat=BR)
            # gauntlet: outer and inner shell of a wedge, pointed towards the hand
            crest = [(0, 5.09), (.19, 5.09), (.283, 5.09), (.428, 5.10), (.52, 5.20), (.603, 5.235), (.81, 5.27), (1, 5.30)] if left else \
                [(0, 5.30), (.19, 5.27), (.397, 5.235), (.603, 5.235), (.81, 5.27), (1, 5.30)]       # left: room for the trophy when the elbow bends
            g1 = face(b, F, .08, 4.92, crest, [(0, 4.72), (.19, 4.67), (.397, 4.62), (.5, 4.56), (.603, 4.62), (.81, 4.67), (1, 4.72)],
                      off=.008, t=.052, trim=.042, rows="T7", rivets=[(.045, .5), (.955, .5)], more=(.5,))
            g2 = face(b, F, 5.08, 9.92, [(0, 5.30), (.5, 5.20), (.80, 5.09), (1, 5.09)] if left else [(0, 5.30), (.5, 5.20), (1, 5.30)], [(0, 4.72), (.5, 4.64), (1, 4.72)], off=-.006, t=.046, trim=.036, rivets=[(.06, .16), (.94, .16), (.06, .84), (.94, .84)], back=False)
            if left:
                sp_ = step(b, g1, .415, .585, [(0, .20), (.5, .11), (1, .20)], [(0, .66), (.5, .84), (1, .66)], off=.030, t=.05, trim=.030)
                for k in (0, 1):
                    etch(b, sp_, [(.24, .34 + .16 * k), (.5, .52 + .16 * k), (.76, .34 + .16 * k)], .008 - .002 * k)
                dent(b, g1, .30, .42, .075, depth=.022, seed=33, cracks=6)
            else:                   # the free seat takes its place
                pad(b, BA.seat_forearm(), t=.046, trim=.026, back=False)
                dent(b, g1, .30, .60, .070, depth=.020, seed=34, cracks=5)
            b.wound(g1(.12, .55), .19, .12, rot=-35, late=0)
            b.wound(g1(.84, .55), .17, .11, rot=25, late=2)
            for t_ in (0.0, 5.0):   # corner irons over the joints of the two shells
                quoin(b, F, t_, 4.76, 5.02 if left and not t_ else 5.20, .11, off=.022, nb=2)
            # cuff: the glacis of the gauntlet, with its cordon
            cf = face(b, Cf, -.02, 4.98, 4.58, [(0, 4.17), (.204, 4.13), (.5, 4.03), (.804, 4.13), (1, 4.17)], zs=(4.44,), t=.048, trim=.038, rows="B9", sides="TBLR")
            face(b, Cf, 5.02, 9.94, 4.58, [(0, 4.21), (.5, 4.24), (1, 4.21)], zs=(4.44,), t=.046, trim=.036, rivets=[(.10, .6), (.90, .6)], sides="TBLR")
            mould(b, Cf, 0, 10, [(4.470, .004), (4.462, .026), (4.430, .026), (4.420, .004)])
            for u in (.13, .87):
                joint(b, cf, [(u, .42), (u, .86)], .005)
            chip(b, cf, "B", .36 if left else .60, .11, 12)
            chip(b, g1, "T", .74 if left else .28, .10, 13)

            def side():
                b.piston((x + .25, y - .30, 5.34), (x + .22, y - .36, 5.02), r=.038, segs=8)
            twice(b, side, x)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            gauntlet(b, 3.20, .100)
            b.lathe([(.205, -.150), (.245, -.120), (.245, -.075), (.215, -.060), (.215, -.035), (.250, -.020), (.250, .030), (.215, .050), (.150, .085)], segs=14,
                    mats=[DK, GN, DK, "rubber", DK, G, DK, DK], caps=(False, False))
            # knuckle guard: a ram of three beaked blocks on a steel bar
            with b.at(T(0, .335, 0) @ R("X", 90)):
                b.prism([(.225, -.330), (.300, -.350), (.335, -.455), (.290, -.590), (.225, -.585)], .67, mat=GN, bevel=.008)
            for q in (-1, 0, 1):
                with b.at(aim((.285, q * .215, -.465), (1.0, q * .24, -.60), up=(0, 0, 1))):
                    b.loft([[V((sx * .092, sy * .105, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [V((sx * .086, sy * .095, .060)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                            [V((sx * .016, sy * .070, .128)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], mat=ST, bevel=.007, smooth=12)
                    for s in (-1, 1):
                        bolt(b, T(s * .066, .088, .030) @ R("X", -90), .012, BR)
            for s in (-1, 1):        # clamps at both ends of the bar
                with b.at(T(.268, s * .320, -.465)):
                    b.box((.130, .045, .290), mat=G, bevel=.007)


def arm_l(b):
    arm(b, left=True)


def arm_r(b):
    arm(b, left=False)


# ------------------------------------------------------------------ leg (left)
def leg(b):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    right = b.matrix.determinant() < 0
    plan = lambda half, back: [(hx + px, hy + py) for px, py in half] + [(hx - px * back, hy + py) for px, py in reversed(half) if abs(px) > 1e-5]
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .24), (hx, hy, kz + .12), .270, .215, segs=16, mat=DK)
            cz = lambda k: plan([(0, -.610 * k), (.345 * k, -.470 * k), (.490 * k, -.130 * k), (.475 * k, .210 * k), (.270 * k, .435 * k), (0, .470 * k)], 1)
            Q = work([(4.44, cz(.87)), (4.06, cz(1.0)), (3.20, cz(.95))])
            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)
            b.wound(aim(Q(.5 if right else 9.45, 3.80 if right else 3.90, .02), Q(.5 if right else 9.45, 3.80, .3), up=(0, 0, 1)), .32, .19, rot=58 if right else -42, late=1 if right else 0)
            for z_ in (3.98, 3.72, 3.50):
                rib(b, Q, z_, .2, 9.8, -.076, w=.085, h=.030, n=10)
            for a, r, m in ((.5, .034, BR), (1.3, .026, "rubber"), (1.8, .034, "copper"), (3.6, .034, BR), (4.5, .026, "rubber"), (6.2, .030, "rubber"), (8.2, .034, BR), (8.8, .026, "rubber"), (9.5, .030, BR)):
                duct(b, Q, [(a, 4.04), (a + .12, 3.78), (a, 3.50)], r, -.074, mat=m, segs=5)
            # cuisse: a salient in front, arched below so that the knee strut shows
            cu = face(b, Q, -1.90, 1.90, [(0, 4.17), (.237, 4.33), (.5, 4.42), (.763, 4.33), (1, 4.17)], [(0, 3.46), (.118, 3.33), (.237, 3.25), (.38, 3.42), (.5, 3.60), (.62, 3.42), (.763, 3.25), (.882, 3.33), (1, 3.46)],
                      off=.014, t=.060, trim=.046, more=(.32, .68), rows="L4 R4", rivets=[(.30, .10), (.70, .10)])
            etch(b, cu, [(.5, v) for v in (.09, .5, .90)], .020, h=.018, mat=G)
            for s in (-1, 1):
                u = lambda a: .5 + s * a
                a0, a1 = sorted((u(.055), u(.225)))
                tp, bt = [(0, .20), (1, .16)], [(0, .66), (.5, .74), (1, .60)]
                st = step(b, cu, a0, a1, tp if s > 0 else [(1 - q, w) for q, w in tp][::-1], bt if s > 0 else [(1 - q, w) for q, w in bt][::-1], off=.018, t=.035, trim=0)
                etch(b, st, [(.16, .22), (.5, .44), (.84, .22)], .007)
                etch(b, st, [(.16, .40), (.5, .62), (.84, .40)], .005)
                joint(b, cu, [(u(.285), .10), (u(.285), .88)], .006)
            chip(b, cu, "B", .17 if right else .84, .11, 5 + right)
            chip(b, cu, "T", .68 if right else .33, .09, 8)
            dent(b, cu, .86 if right else .155, .46, .080, depth=.024, seed=41 + right, cracks=6)
            # rear of the thigh: mail between two straps, a plate on top
            b.plate(lambda u, v: Q(lerp(2.1, 7.9, u), lerp(4.14, 3.42, v), -.030), us=linspace(0, 1, 9), vs=[0, .33, .66, 1], t=.02, mat=ML, bevel=0, back=False, smooth=60)
            face(b, Q, 3.15, 6.85, [(0, 4.06), (.5, 4.00), (1, 4.06)], [(0, 3.50), (.5, 3.36), (1, 3.50)], off=.006, t=.050, trim=.040, rivets=[(.08, .5), (.92, .5), (.40, .2), (.60, .2)], back=False)
            for t0, t1 in ((1.96, 3.2), (6.8, 8.04)):
                for zz in (3.94, 3.60):
                    A = linspace(t0, t1, 4)
                    strap(b, [Q(a, zz, .004) for a in A], [Q(a, zz, .1) - Q(a, zz, 0) for a in A], .044, .018, buckle=.5)
            strut(b, (hx, hy - .330, 3.86), (hx, hy - .320, kz + .02), .098)
            strut(b, (hx - .02, hy - .40, 4.94), (hx - .01, hy - .43, 4.24), .085, segs=10)
            J = body_surf([(4.95, 4.95, .40, .41, .40, hx, hy), (4.62, 4.62, .455, .46, .45, hx, hy), (4.35, 4.35, .43, .44, .43, hx, hy)], n=2.6)
            for a0, a1 in ((-86, -46), (-40, -12), (12, 52), (125, 176), (184, 235)):
                b.plate(wrap(J, (a0, a1), 4.84, 4.38), us=3, vs=[0, .5, 1], t=.05, mat=GN, bevel=.006, back=False)

            def side():
                b.piston((hx + .225, hy - .25, 3.70), (hx + .235, hy - .235, kz + .12), r=.046, segs=8)
                with b.at(T(hx + .290, hy, kz + .16)):
                    b.box((.075, .34, .58), mat=GN, bevel=.007, taper=(1, .8))
            twice(b, side, hx)
            b.hose([(hx, hy + .27, 3.66), (hx + .02, hy + .38, 3.34), (hx, hy + .32, 2.98)], .050, segs=7, mat="rubber", ribs=.12, n=5)
            # counterscarp: pointed hip plates, two layers, hung on straps
            hp = lambda o: [(hx + px, hy + py) for px, py in o]
            TS = work([(5.16, hp([(-.02, -.600), (.420, -.440), (.640, .03), (.420, .480), (.02, .600)])), (4.72, hp([(-.04, -.775), (.520, -.560), (.875, .03), (.520, .600), (.04, .775)])),
                       (3.70, hp([(-.04, -.890), (.600, -.640), (1.060, .03), (.620, .700), (.06, .900)]))], closed=False)
            lo = face(b, TS, .62, 3.50, 4.72, [(0, 4.16), (.132, 3.98), (.479, 3.52), (.826, 4.02), (1, 4.20)], off=lambda u, v: -.060 + .034 * v, t=.050, trim=.044, sides="BLR", rows="B7", cols=(.30, .65))
            hem(b, TS, .78, 3.34, 4.40, [(0, 4.13), (.10, 4.02), (.479, 3.56), (.86, 4.05), (1, 4.17)], -.100, 9)
            tt = lambda t: (t - .16) / 3.54
            hi = face(b, TS, .16, 3.70, [(0, 5.16), (tt(1), 5.24), (tt(2), 5.24), (tt(3), 5.22), (1, 5.10)], [(0, 4.56), (tt(.55), 4.44), (tt(1), 4.28), (tt(2), 3.84), (tt(3), 4.34), (1, 4.56)],
                      zs=(4.72,), off=.012, cols=(tt(1.5), tt(2.5)), t=.060, trim=.048, rows="B9", rivets=[(.05, .25), (.95, .25)])
            quoin(b, TS, 2.0, 4.10, 5.14, .060, off=.026, zs=(4.72,), nb=4)
            for t0, t1, v0 in ((1.10, 1.84, .16), (2.16, 2.90, .16)):
                st = step(b, hi, tt(t0), tt(t1), v0, [(0, .60), (1, .74)] if t0 < 2 else [(0, .74), (1, .60)], off=.016, t=.035)
                if t0 < 2:          # lines of fire over the front face
                    for k in range(3):
                        etch(b, st, [(.14, .88 - .20 * k), (.60 + .12 * k, .18), (.90, .50 - .16 * k)], .0070 - .0015 * k)
            joint(b, hi, [(tt(.62), .08), (tt(.62), .84)], .006)
            for q, sd, x_, w_ in ((hi, "B", .60 if right else .44, .15), (hi, "B", .20, .09), (lo, "B", .36, .12), (hi, "L", .30, .09)):
                chip(b, q, sd, x_, w_, int(x_ * 100))
            dent(b, hi, tt(.80) if not right else tt(1.28), .28 if not right else .84, .085 if not right else .060, depth=.026, seed=51, cracks=6)
            for t in (.78, 2.72):
                n = (TS(t, 5.0, .2) - TS(t, 5.0, 0)).normalized()
                P = [(5.10, -.075, -n), (5.235, -.060, -n), (5.285, -.015, V((0, 0, 1))), (5.250, .040, n), (5.12, .050, n), (4.93, .052, n)]
                strap(b, [TS(t, zz, o) for zz, o, _ in P], [q for _, _, q in P], .056, .020, buckle=.80)
            for dy in (-.14, .14):
                b.cyl((hx + .22, hy + dy, 5.02), (hx + .60, hy + dy * 1.2, 5.02), .055, segs=8, mat=GN, bevel=0)
        with b.bone("shin.L"):
            b.hub(T(hx, hy, kz) @ R("Y", 90), .275, .78, mat=DK, bolts=6, segs=16)
            b.cyl((hx, hy, kz), (hx, hy, az + .06), .215, .170, segs=14, mat=DK)
            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)
            # knee: a ravelin with two horns, a boss on the salient
            K = work([(3.26, hp([(-.52, -.06), (-.350, -.460), (0, -.680), (.350, -.460), (.52, -.06)])), (2.86, hp([(-.56, -.06), (-.390, -.500), (0, -.820), (.390, -.500), (.56, -.06)])),
                      (2.06, hp([(-.47, -.06), (-.300, -.430), (0, -.560), (.300, -.430), (.47, -.06)]))], closed=False)
            kp = face(b, K, .40, 3.60, [(0, 3.02), (.1875, 3.27), (.34, 3.08), (.5, 3.00), (.66, 3.08), (.8125, 3.27), (1, 3.02)], [(0, 2.50), (.1875, 2.40), (.5, 2.06), (.8125, 2.40), (1, 2.50)],
                      zs=(2.86,), more=(.68,), t=.064, trim=.050, rows="B8", rivets=[(.14, .22), (.86, .22)], bevel=.008)
            kn = step(b, kp, .25, .75, [(0, .36), (.5, .30), (1, .36)], [(0, .56), (.5, .84), (1, .56)], off=.022, t=.045, trim=.036, rivets=[(.10, .40), (.90, .40)], rivet_r=.014, vs=[0, .24, 1])
            etch(b, kn, [(.22, .46), (.5, .70), (.78, .46)], .009)
            chip(b, kp, "B", .33 if right else .66, .13, 9 + right)
            chip(b, kp, "T", .84 if right else .15, .09, 3)
            for s in (.05, .95):
                clasp(b, kp(s, .5, .01), w=.09, h=.20, d=.07)
            dent(b, kp, .25 if right else .78, .72, .055, depth=.018, seed=61 + right, cracks=5)
            # wings beside the knee; the outer one ends above the seat
            for s, zlow in ((1, 2.44), (-1, 2.16)):
                rows = [[(.535, -.30, 2.90), (.575, .02, 3.06), (.535, .30, 2.92)], [(.560, -.34, 2.62 if s > 0 else 2.50), (.610, .02, 2.62 if s > 0 else 2.50), (.560, .36, 2.62 if s > 0 else 2.50)],
                        [(.510, -.20, zlow + .05), (.545, .02, zlow), (.510, .22, zlow + .05)]]
                ctx = (T(hx, 0, 0), MIRROR, T(-hx, 0, 0)) if s < 0 else ()
                with b.at(*ctx):
                    sheet(b, [[(hx + px, hy + py, pz) for px, py, pz in r] for r in rows], t=.050, trim=.042, rivets=[(.5, .16), (.5, .80)])
            # greave: four walls round the shin core, the salient in front
            N_ = work([(2.52, plan([(0, -.500), (.265, -.430), (.478, -.270), (.478, .330), (.245, .460), (0, .500)], .90)), (2.10, plan([(0, -.530), (.280, -.455), (.466, -.275), (.466, .335), (.250, .470), (0, .515)], .93)),
                       (1.40, plan([(0, -.480), (.255, -.400), (.411, -.255), (.411, .315), (.235, .440), (0, .480)], .98)), (1.20, plan([(0, -.480), (.255, -.400), (.405, -.250), (.405, .310), (.235, .440), (0, .480)], 1.0))])
            b.wound(aim(N_(1.3 if right else 8.6, 1.96, .02), N_(1.3 if right else 8.6, 1.96, .3), up=(0, 0, 1)), .25 if right else .20, .16, rot=70, late=0 if right else 2)
            b.wound(aim(N_(5.4, 2.00, .02), N_(5.4, 2.00, .3), up=(0, 0, 1)), .26, .16, rot=-50, late=2 if right else 1)
            for z_ in (2.14, 1.84, 1.56):
                rib(b, N_, z_, .2, 9.8, -.070, w=.080, h=.028, n=10)
            for s in (1, -1):
                c = lambda t: t % 10
                ram(b, N_(c(s * 1.6), 2.24, -.090), N_(c(s * 1.6), 1.58, -.085), .042)
                duct(b, N_, [(c(s * .7), 2.16), (c(s * .8), 1.86), (c(s * .7), 1.60)], .030, -.072, mat=BR)
                duct(b, N_, [(c(s * 2.4), 2.24), (c(s * 2.5), 1.92), (c(s * 2.4), 1.60)], .032, -.072, mat="copper")
                duct(b, N_, [(c(s * 3.5), 2.28), (c(s * 3.6), 1.94), (c(s * 3.5), 1.64)], .028, -.066, n=1)
                duct(b, N_, [(c(s * 4.5), 2.30), (c(s * 4.6), 1.96), (c(s * 4.5), 1.64)], .030, -.060, mat=BR, n=1)
            # outer wall with the free seat for a trophy, inner wall
            ow = face(b, N_, 1.06, 4.00, [(0, 2.30), (.32, 2.40), (.66, 2.44), (1, 2.44)], [(0, 1.44), (.32, 1.34), (.66, 1.32), (1, 1.42)], off=.006, t=.050, trim=.038, more=(.5,),
                      rivets=[(.10, .12), (.10, .88), (.88, .12), (.88, .88), (.49, .065)])
            pad(b, BA.seat_shin(), t=.046, trim=.026, back=False)
            iw = face(b, N_, 6.00, 8.94, [(0, 2.44), (.34, 2.44), (.68, 2.34), (1, 2.20)], [(0, 1.42), (.34, 1.32), (.68, 1.34), (1, 1.44)], off=.006, t=.050, trim=.038, more=(.5,),
                      rivets=[(.10, .12), (.10, .88), (.90, .16), (.90, .88)], back=False)
            step(b, iw, .20, .82, [(0, .16), (1, .20)], [(0, .80), (.5, .88), (1, .80)], off=.016)
            # front: salient plate over the joint of the walls
            fw = face(b, N_, -.96, .96, [(0, 2.20), (.5, 2.10), (1, 2.20)], [(0, 1.32), (.5, 1.22), (1, 1.32)], off=.034, t=.052, trim=.042, more=(.5,), rows="L4 R4")
            etch(b, fw, [(.5, .08), (.5, .5), (.5, .93)], .014, h=.014, mat=G)
            for s in (-1, 1):
                for k in range(2):
                    etch(b, fw, [(.5 + s * .10, .34 + .24 * k), (.5 + s * .34, .22 + .24 * k), (.5 + s * .34, .36 + .24 * k), (.5 + s * .10, .48 + .24 * k)], .0055)
            face(b, N_, 4.08, 5.92, [(0, 2.40), (.5, 2.52), (1, 2.40)], [(0, 1.44), (.5, 1.32), (1, 1.44)], off=.020, t=.050, trim=.040, more=(.5,), rivets=[(.16, .16), (.84, .16), (.16, .84), (.84, .84)])
            for zz in (2.22, 1.56):      # straps across the calf
                for t0, t1 in ((3.72, 4.25), (5.75, 6.28)):
                    A = linspace(t0, t1, 4)
                    strap(b, [N_(a, zz, .030) for a in A], [N_(a, zz, .1) - N_(a, zz, 0) for a in A], .040, .020, buckle=.5)

            def side():
                b.piston((hx + .30, hy + .06, 1.52), (hx + .30, hy + .06, 1.04), r=.046, segs=7)
            twice(b, side, hx)
            strut(b, (hx, hy - .300, 2.20), (hx, hy - .270, 1.20), .080, segs=8)
            # talus: the foot of the rampart, wider towards the ground, buttresses on its corners
            tp = lambda k, w, f_, g_, r_, s_: plan([(0, -f_), (.290 * k, -g_), (w, -.270 * k), (w, .310 * k), (.270 * k, r_), (0, s_)], 1)
            E_ = work([(1.235, tp(1.0, .420, .505, .420, .455, .495)), (.90, tp(1.14, .500, .600, .500, .500, .545)), (.56, tp(1.34, .630, .745, .620, .570, .610))])
            ta = face(b, E_, -2.48, 2.48, 1.195, [(0, .600), (.097, .585), (.298, .560), (.5, .625), (.702, .560), (.903, .585), (1, .600)], zs=(.90,), off=.020, t=.058, trim=.048, rows="B11")
            tb = face(b, E_, 2.52, 7.48, 1.195, [(0, .600), (.3, .640), (.5, .690), (.7, .640), (1, .600)], zs=(.90,), off=.014, t=.050, trim=.044, rows="B6", back=False)
            mould(b, E_, 0, 10, [(1.238, .004), (1.230, .040), (1.190, .044), (1.172, .010)])
            for t in (-2.0, -1.0, 1.0, 2.0):
                quoin(b, E_, t, .640, 1.13, .060 if abs(t) > 1.5 else .085, off=.040, zs=(.90,), nb=2, mat=IV)
            for s in (-1, 1):
                drain(b, ta, .5 + s * .10, .44, .86, 70 + s)
            step(b, ta, .320, .470, .50, [(0, .84), (1, .80)], off=.014)
            step(b, ta, .530, .680, .50, [(0, .80), (1, .84)], off=.014)
            mudline(b, ta, (.03, .935), (.97, .935), (0, -1), .060, 30, 81 + right)
            mudline(b, tb, (.04, .925), (.96, .925), (0, -1), .060, 22, 83 + right)
            for x_, w_ in ((.24, .13), (.58, .10), (.80, .15)):
                chip(b, ta, "B", x_ if right else 1 - x_, w_, int(x_ * 50))
    with b.at(SP.foot_matrix()):
        foot(b)


def foot(b):
    """Bastion on the ground: thick cleated sole, folded lames, an arrowhead toe cap. Origin under the ankle, toes to -Y."""
    hinge, sh, lift = SP.toe_y, .075, .050
    US, CS = [0, .16, .34, .5, .66, .84, 1], [(-1, 0), (-1, .46), (-.58, .95), (0, 1.07), (.58, .95), (1, .46), (1, 0)]
    cx, cz = pl([(u, c[0]) for u, c in zip(US, CS)]), pl([(u, c[1]) for u, c in zip(US, CS)])

    def roof(secs, zb, dip=0.0):
        """Folded roof over the foot; secs [(v, y, half width, height)]."""
        fy, fw, fh = (pl([(s[0], s[i]) for s in secs]) for i in (1, 2, 3))

        def P(u, v):
            return V((fw(v) * cx(u), fy(v) - dip * (1 - abs(cx(u))) * v, zb + (fh(v) - zb) * cz(u)))
        return P

    def cleats(rows, w=.13):
        for x_, y_, a in rows:
            with b.at(T(x_, y_, lift * .5) @ R("Z", a)):
                b.box((.100, w, lift), mat=GN, bevel=.006, taper=(1, 1))
    with b.bone("foot.L"):
        o = [(-.34, .47), (.34, .47), (.52, .22), (.535, hinge), (-.535, hinge), (-.52, .22)]
        with b.at(T(0, 0, lift)):
            b.prism(o, sh, mat=DK, bevel=.008, side_mat="rubber")
        with b.at(T(0, 0, lift + sh)):
            b.prism([(x_ * .93, y_ * .96) for x_, y_ in o], .040, mat=BR, bevel=.005)
        cleats([(s * .490, y_, 0) for s in (-1, 1) for y_ in (.10, -.14, -.38)] + [(-.24, .415, 35), (.24, .415, -35), (0, .32, 90), (-.18, -.10, 0), (.18, -.10, 0), (0, -.42, 90)])
        z = SP.ankle_z
        b.cyl((-.37, 0, z), (.37, 0, z), .130, segs=16, mat=GN, bevel=0)
        b.cyl((-.41, 0, z), (.41, 0, z), .070, segs=10, mat=G, bevel=0)
        with b.at(T(0, 0, .42)):
            b.box((.84, .46, .62), mat=DK, bevel=.013, taper=(.66, .62))

        def side():
            sb = sheet(b, [[(.500, -.545, .400), (.585, -.190, .500), (.500, .170, .440)], [(.560, -.560, .150), (.665, -.190, .150), (.560, .190, .150)]], more=(.5,), t=.05, trim=.036, rivets=[(.25, .30), (.75, .30)])
            joint(b, sb, [(.5, .14), (.5, .86)], .005)
            mudline(b, sb, (.08, .905), (.92, .905), (0, -1), .075, 12, 91)
        twice(b, side)
        for y0, y1, w0, w1, h0, h1, dp in ((.05, -.315, .455, .490, .800, .680, .05), (-.255, -.585, .475, .510, .640, .520, .05)):
            armour(b, roof([(0, y0, w0, h0), (1, y1, w1, h1)], .15, dp), us=US, vs=[0, .5, 1], t=.048, trim=.042, sides="B", smooth=12, rivets=[(.10, .48), (.90, .48), (.34, .48), (.66, .48)], back=False)
        # heel: two planes and a spur
        hl = sheet(b, [[(.440, .130, .520), (.270, .450, .640), (0, .530, .660), (-.270, .450, .640), (-.440, .130, .520)], [(.545, .130, .145), (.340, .500, .145), (0, .585, .145), (-.340, .500, .145), (-.545, .130, .145)]],
                   more=(.5,), t=.046, trim=.040, sides="TLR", rivets=[(.10, .5), (.90, .5), (.375, .5), (.625, .5)])
        quoin_ = lambda u, v: hl.P(lerp(.44, .56, u), lerp(.10, .96, v)) + V((0, .016, 0))
        mudline(b, hl, (.06, .985), (.94, .985), (0, -1), .080, 14, 93)
        b.plate(quoin_, us=[0, .5, 1], vs=2, t=.02, mat=G, bevel=.004, back=False, smooth=12)
    with b.bone("toe.L"):
        o = [(.535, hinge - .012), (.480, -.90), (.160, -1.235), (-.160, -1.235), (-.480, -.90), (-.535, hinge - .012)]
        with b.at(T(0, 0, lift)):
            b.prism(o, sh, mat=DK, bevel=.008, side_mat="rubber")
        with b.hidden():
            b.prism([(x_ * .88, lerp(hinge, y_, .88)) for x_, y_ in o], .24, mat=DK, bevel=0, taper=.9)
        cleats([(s * .475, -.72, s * 5) for s in (-1, 1)] + [(-.345, -1.00, -43), (.345, -1.00, 43), (0, -1.165, 90), (0, -.82, 90)])
        cap = keep(b, armour, roof([(0, hinge + .035, .525, .510), (.42, -.84, .490, .415), (.84, -1.145, .225, .285), (1, -1.225, .150, .140)], .110), US, [0, .42, .84, 1], t=.050, trim=.042, sides="TB", smooth=12,
                   rivets=[(.10, .22), (.90, .22)], back=False)
        etch(b, cap, [(.5, .07), (.5, .42), (.5, .82)], .020, h=.018, mat=G)
        for s in (-1, 1):
            joint(b, cap, [(.5 + s * .155, .08), (.5 + s * .155, .42), (.5 + s * .155, .78)], .005)
            mudline(b, cap, (.5 + s * .492, .05), (.5 + s * .492, .93), (-s, 0), .085, 14, 95 + s)
            for v in (.20, .36, .58):
                bolt(b, cap(.5 + s * .08, v), .014, G)
