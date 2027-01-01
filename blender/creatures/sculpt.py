"""Organic modelling for the creature: muscles as a distance field, a clean quad skin on top of it.

`Field` collects ellipsoids and tapered capsules that melt into each other, `skin` walks the surface on a fine
grid, lets QuadriFlow lay symmetric quads over it and pulls every vertex back onto the field. All numbers
live in the species file (boar.py); nothing here knows what animal it is.
"""
import math

import bmesh
import bpy
import numpy as np


# ------------------------------------------------------------------ distance field
def rot(ax, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def ellipsoid(p, c, r, m=None):
    q = p - np.asarray(c)
    if m is not None:
        q = q @ m                                   # inverse rotation of the axes
    r = np.asarray(r)
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def capsule(p, a, b, ra, rb, squash=None):
    """Tapered capsule; squash = (sx, sy, sz) scales the distance space (1 = round)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    q = p - (a + t[:, None] * d)
    k = 1.0
    if squash is not None:
        q = q / np.asarray(squash)
        k = min(squash)
    return (np.linalg.norm(q, axis=1) - (ra + (rb - ra) * t)) * k


class Field:
    """Paired shapes are written for the left side only and mirrored through |x|."""

    def __init__(self):
        self.add_, self.cut_, self.warp = [], [], []

    def ell(self, c, r, k=.08, m=None):
        self.add_.append((lambda p: ellipsoid(p, c, r, m), k))

    def cap(self, a, b, ra, rb, k=.06, squash=None):
        self.add_.append((lambda p: capsule(p, a, b, ra, rb, squash), k))

    def cut(self, fn, k=.02):
        self.cut_.append((fn, k))

    def __call__(self, p, detail=True):
        p = np.asarray(p, float).reshape(-1, 3).copy()
        p[:, 0] = np.abs(p[:, 0])
        d = None
        for fn, k in self.add_:
            e = fn(p)
            d = e if d is None else smin(d, e, k)
        if detail:
            for fn, k in self.cut_:
                d = -smin(-d, fn(p), k)
            for fn in self.warp:
                d = d - fn(p)
        return d

    def grad(self, p, detail=True, e=.004):
        g = np.stack([self(p + np.eye(3)[i] * e, detail) - self(p - np.eye(3)[i] * e, detail) for i in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ surface
def surface_nets(f, lo, hi, h):
    """Quads on the zero surface of f inside the box, one vertex per cell that the surface crosses."""
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    n = G.shape[:3]
    D = np.concatenate([f(c) for c in np.array_split(G.reshape(-1, 3), 24)]).reshape(n)
    s = D < 0
    cell = np.zeros([x - 1 for x in n] + [3])
    cnt = np.zeros([x - 1 for x in n])
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for ob in (0, 1):
            for oc in (0, 1):
                i0, i1 = [None] * 3, [None] * 3
                i0[a], i1[a] = slice(0, -1), slice(1, None)
                for x, o in ((b, ob), (c, oc)):
                    i0[x] = i1[x] = slice(o, n[x] - 1 + o)
                d0, d1 = D[tuple(i0)], D[tuple(i1)]
                hit = (d0 < 0) != (d1 < 0)
                t = np.where(hit, d0 / np.where(hit, d0 - d1, 1), 0)
                q = G[tuple(i0)] * (1 - t[..., None]) + G[tuple(i1)] * t[..., None]
                cell += q * hit[..., None]
                cnt += hit
    act = cnt > 0
    idx = -np.ones(act.shape, int)
    idx[act] = np.arange(act.sum())
    V = cell[act] / cnt[act][:, None]
    F = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        lo_, hi_ = [slice(None)] * 3, [slice(None)] * 3
        lo_[a], hi_[a] = slice(0, -1), slice(1, None)
        s0, s1 = s[tuple(lo_)], s[tuple(hi_)]
        e = np.argwhere(s0 != s1)
        e = e[(e[:, b] > 0) & (e[:, c] > 0) & (e[:, b] < n[b] - 1) & (e[:, c] < n[c] - 1)]
        out = s0[tuple(e.T)]
        q = []
        for ob, oc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            j = e.copy()
            j[:, b] += ob
            j[:, c] += oc
            q.append(idx[tuple(j.T)])
        q = np.stack(q, 1)
        F.append(np.where(out[:, None], q, q[:, ::-1]))
    return V, np.concatenate(F)


def to_mesh(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], [list(map(int, f)) for f in F])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def whole(ob):
    """Mirror the half and weld it along the border."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                v.co.x = 0
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.mirror(bm, geom=geom, merge_dist=1e-5, axis="X")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    P, Q = np.array([v.co[:] for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]
    open_ = sum(not e.is_manifold for e in bm.edges)
    print("QUADS open edges", open_, "volume", round(bm.calc_volume(signed=True), 3))
    bm.free()
    return P, Q


def tidy(ob, near):
    """Merge vertices closer than `near`, keep the largest part. Returns the number of edges QuadriFlow would refuse."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=near)
    left, parts = set(bm.verts), []
    while left:
        todo = [left.pop()]
        part = list(todo)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v in left:
                        left.discard(v)
                        todo.append(v)
                        part.append(v)
        parts.append(part)
    for part in sorted(parts, key=len)[:-1]:
        bmesh.ops.delete(bm, geom=part, context="VERTS")
    bad = sum(len(e.link_faces) not in (1, 2) or (len(e.link_faces) == 1 and max(abs(v.co.x) for v in e.verts) > 1e-6) or (len(e.link_faces) == 2 and not e.is_contiguous) for e in bm.edges)
    bm.to_mesh(ob.data)
    bm.free()
    return bad


def skin(f, lo, hi, h, faces, dense=None, relax=6, must=()):
    """Symmetric quad skin of about `faces` quads. dense(y) -> factor: finer quads where it is above 1.

    must: points that need a vertex within 6 cm. QuadriFlow now and then loses a thin limb; then the next seed is tried."""
    ys = np.linspace(lo[1] - .2, hi[1] + .2, 800)
    k = np.array([dense(y) if dense else 1.0 for y in ys])
    Y = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(ys))])
    z0 = .7

    def warp(p):
        s = np.interp(p[:, 1], ys, k)
        return np.stack([p[:, 0] * s, np.interp(p[:, 1], ys, Y), (p[:, 2] - z0) * s], 1)

    def back(p):
        y = np.interp(p[:, 1], Y, ys)
        s = np.interp(y, ys, k)
        return np.stack([p[:, 0] / s, y, p[:, 2] / s + z0], 1)
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in ys for z in (lo[2], hi[2])])
    c = warp(c[(c[:, 1] >= lo[1]) & (c[:, 1] <= hi[1])])
    # left half only: the first layer of cells lies across x = 0, so its vertices fall on the plane by symmetry
    a, e = c.min(0), c.max(0)
    a[0] = -h / 2
    ob = to_mesh("sculpt", np.zeros((3, 3)), [(0, 1, 2)])
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for iso in (0, .0003, -.0003, .0006, -.0006, .0010, -.0010):      # a hair thicker or thinner until no cell is ambiguous
        V, F = surface_nets(lambda q: f(back(q)) - iso, a, e, h)
        V[np.abs(V[:, 0]) < 1e-6, 0] = 0
        net = to_mesh("net", V, F).data
        ob.data = net.copy()
        bad = tidy(ob, .0009)
        print("QUADS net", len(F), "level", iso, "bad edges", bad)
        if bad:
            continue
        for seed in range(5):
            ob.data = net.copy()
            tidy(ob, .0009)
            r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=True, smooth_normals=False, mode="FACES", target_faces=faces // 2, seed=seed)
            if r != {"FINISHED"}:
                print("QUADS refused")
                break
            P, Q = whole(ob)
            P = back(P)
            lost = [m for m in must if np.linalg.norm(P - np.array(m), axis=1).min() > .06]
            print("QUADS seed", seed, len(Q), "lost a limb" if lost else "complete")
            if not lost:
                break
        else:
            continue
        if r == {"FINISHED"} and not lost:
            break
    else:
        raise RuntimeError("QuadriFlow found no complete skin")
    bpy.data.objects.remove(ob)
    E = np.array(sorted({(min(f[i], f[i - 1]), max(f[i], f[i - 1])) for f in Q for i in range(len(f))}))
    mid = np.abs(P[:, 0]) < 1e-4
    for it in range(relax + 1):                        # even spacing along the surface, then back onto it
        if it:
            s, c = np.zeros_like(P), np.zeros(len(P))
            np.add.at(s, E[:, 0], P[E[:, 1]])
            np.add.at(s, E[:, 1], P[E[:, 0]])
            np.add.at(c, E[:, 0], 1)
            np.add.at(c, E[:, 1], 1)
            d = s / c[:, None] - P
            g = f.grad(P)
            P = P + .5 * (d - g * (d * g).sum(1)[:, None])
        for _ in range(3):
            P = P - f.grad(P) * np.clip(f(P), -.02, .02)[:, None]
        P[mid, 0] = 0
    return P, Q