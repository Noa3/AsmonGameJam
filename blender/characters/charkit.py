"""Kit for anime characters: pieces with colour, weights, ink width and edited normals -> skinned GLB.

Metres, Z up, the figure faces -Y, its left hand is +X. A piece is a dict of arrays; `Kit.add` collects it in
one delivered mesh. What each vertex carries (read by game/assets/shaders/toon_part.gdshader):

    COLOR.rgb  colour, sRGB values (decoded in the shader: 8 bits are too coarse for dark linear colours)
    COLOR.a    width of the ink line, 1 = full
    UV         metres on the surface; hair: (across the lock, place in the highlight ring)
    UV2        (occlusion, response). Face: 2 + octahedral normal in head space, see `face_frame`
    TANGENT    face only: the head's right-hand vector, laid on the surface
"""
import json
import math
import os
import struct

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

from aegis import ship as SH

UP = np.array([0., 0., 1.])


# ------------------------------------------------------------------ small maths
def A(*p):
    return np.array(p, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def gauss(x, w):
    return np.exp(-(np.asarray(x, float) / w) ** 2)


def rgb(h):
    if isinstance(h, str):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.asarray(h, float)


def mix(a, b, t):
    """Colour blend, t may be an array: one row per value."""
    a, b = rgb(a), rgb(b)
    t = np.asarray(t, float)
    return a + (b - a) * t[..., None] if t.ndim else a + (b - a) * t


def curve(points):
    """Monotone cubic through [(x, y...), ...]; takes arrays, returns (..., k) or (...) for one column."""
    P = np.array(points, float)
    xs, ys = P[:, 0], P[:, 1:]
    h = np.diff(xs)
    d = np.diff(ys, axis=0) / h[:, None]
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        same = d[i - 1] * d[i] > 0
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m[i] = np.where(same, (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]), 0)

    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
        t = ((x - xs[i]) / h[i])[..., None]
        hh = h[i][..., None]
        y = ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * hh * m[i]
             + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * hh * m[i + 1])
        return y[..., 0] if y.shape[-1] == 1 else y
    return f


def spline(points, n=8):
    """Catmull-Rom (centripetal enough for our spacing) through points, n samples per span."""
    P = np.array(points, float)
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def resample(path, n):
    """n points at equal arc length."""
    P = np.asarray(path, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, P[:, k]) for k in range(P.shape[1])], 1)


def frames(path, up):
    """Tangent, side and normal along a path; normal leans to `up` (one vector or one per point)."""
    P = np.asarray(path, float)
    t = unit(np.gradient(P, axis=0))
    u = np.broadcast_to(np.asarray(up, float), P.shape)
    s = unit(np.cross(t, u))
    return t, s, np.cross(s, t)


# ------------------------------------------------------------------ rig: bones and the weight field
class Rig:
    def __init__(self, bones):
        self.bones = bones
        self.names = list(bones)
        self.idx = {n: i for i, n in enumerate(self.names)}

    def one(self, name, n=1):
        w = np.zeros((n, len(self.names)), "f")
        w[:, self.idx[name]] = 1
        return w

    def mixw(self, parts):
        """parts: [(bone, weight array), ...]"""
        n = max(np.size(w) for _, w in parts)
        out = np.zeros((n, len(self.names)), "f")
        for b, w in parts:
            out[:, self.idx[b]] += w
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9)

    def chain(self, names, t):
        """Blend along a chain: t = 0 at the head of the first bone, len(names) at the end of the last."""
        t = np.clip(np.asarray(t, float) - .5, 0, len(names) - 1)
        out = np.zeros((len(t), len(self.names)), "f")
        for i, n in enumerate(names):
            out[:, self.idx[n]] += np.clip(1 - np.abs(t - i), 0, 1)
        return out

    def swap(self, w):
        """Weights of the mirrored piece: left <-> right."""
        out = w.copy()
        for n, i in self.idx.items():
            m = other_side(n)
            if m != n and m in self.idx:
                out[:, self.idx[m]] = w[:, i]
        return out


def other_side(n):
    if n.startswith("Left"):
        return "Right" + n[4:]
    if n.startswith("Right"):
        return "Left" + n[5:]
    if "_l" in n or "_r" in n:
        return n.replace("_l", "_#").replace("_r", "_l").replace("_#", "_r")
    return n


# ------------------------------------------------------------------ pieces
def piece(v, f, mat, col, w, ink=1., resp=0., uv=None, smooth=180, ao=None, nrm=None, nk=0., face=None, crease=0.):
    """One connected thing. w: weight array (N, bones) or (1, bones). nrm/nk: wanted normals and their share.

    crease: 0..1 per vertex, drawn folds: takes its share off the occlusion, so the shader puts them into the shade.
    smooth: faces that meet at a smaller angle share their normal. ao: None = ray-traced, number = fixed.
    """
    v = np.asarray(v, float)
    n = len(v)

    def per(x, k=None):
        x = np.asarray(x, float)
        if k is None:
            return np.broadcast_to(x, (n,)).copy()
        return np.broadcast_to(x, (n, k)).copy()
    c = rgb(col) if isinstance(col, str) else np.asarray(col, float)
    return dict(v=v.copy(), f=[tuple(q) for q in f], mat=mat, col=per(c, 3), w=np.broadcast_to(w, (n, w.shape[-1])).copy(), ink=per(ink),
                resp=per(resp), uv=per(0 if uv is None else uv, 2), smooth=smooth, ao=None if ao is None else per(ao),
                nrm=None if nrm is None else per(nrm, 3), nk=per(nk), face=face, crease=per(crease))


def flip(p):
    p["f"] = [q[::-1] for q in p["f"]]
    return p


def mirror(p, rig):
    q = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in p.items()}
    q["v"][:, 0] *= -1
    if q["nrm"] is not None:
        q["nrm"][:, 0] *= -1
    q["f"] = [f[::-1] for f in p["f"]]
    q["w"] = rig.swap(p["w"])
    return q


def join(*ps):
    """Several pieces of one material class as one; keeps vertices apart."""
    out = {k: ps[0][k] for k in ("mat", "smooth", "face")}
    base, f = 0, []
    for p in ps:
        f += [tuple(i + base for i in q) for q in p["f"]]
        base += len(p["v"])
    out["f"] = f
    for k in ("v", "col", "w", "ink", "resp", "uv", "nk", "crease"):
        out[k] = np.concatenate([p[k] for p in ps])
    for k in ("ao", "nrm"):
        out[k] = None if ps[0][k] is None else np.concatenate([p[k] for p in ps])
    return out


def weld(p, eps=1e-5):
    """Merge vertices at the same place (mirror seams, closed rings)."""
    key = np.round(p["v"] / eps).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    new = rank[inv.ravel()]
    keep = first[order]
    f = []
    for q in p["f"]:
        r = list(dict.fromkeys(int(new[i]) for i in q))
        if len(r) > 2:
            f.append(tuple(r))
    p["f"] = f
    w = np.zeros((len(keep), p["w"].shape[1]), "f")
    np.add.at(w, new, p["w"])
    for k in ("v", "col", "ink", "resp", "uv", "nk", "crease"):
        p[k] = p[k][keep]
    p["w"] = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    for k in ("ao", "nrm"):
        if p[k] is not None:
            p[k] = p[k][keep]
    return p


def both(p, rig, seam=False):
    """The piece and its mirror image; seam: they touch on the centre line."""
    q = join(p, mirror(p, rig))
    return weld(q) if seam else q


def grid_faces(nu, nv, closed_u=False, base=0, skip=None):
    """Quads of a grid stored row by row (index = v * nu + u)."""
    out = []
    for j in range(nv - 1):
        for i in range(nu if closed_u else nu - 1):
            if skip and skip(i, j):
                continue
            k = (i + 1) % nu
            out.append((base + j * nu + i, base + j * nu + k, base + (j + 1) * nu + k, base + (j + 1) * nu + i))
    return out


def tube(path, r, segs=6, up=(0, 0, 1), squash=1., caps=True, twist=0.):
    """Vertices and faces of a swept circle. r: number or one per point; squash: height over width."""
    P = np.asarray(path, float)
    rr = np.broadcast_to(np.asarray(r, float), (len(P),))
    _, s, n = frames(P, up)
    a = 2 * np.pi * np.arange(segs) / segs + twist
    v = (P[:, None] + (s[:, None] * np.cos(a)[None, :, None] + n[:, None] * np.sin(a)[None, :, None] * squash) * rr[:, None, None])
    f = grid_faces(segs, len(P), True)
    f = [q[::-1] for q in f]
    if caps:
        f.append(tuple(range(segs)))
        f.append(tuple((len(P) - 1) * segs + k for k in range(segs))[::-1])
    return v.reshape(-1, 3), f


def strip(path, half, up, lift=0., thick=0.):
    """Flat band along a path. half: half width (number or per point). thick > 0 gives it side walls."""
    P = np.asarray(path, float)
    h = np.broadcast_to(np.asarray(half, float), (len(P),))[:, None]
    _, s, n = frames(P, up)
    a, b = P - s * h + n * (lift + thick), P + s * h + n * (lift + thick)
    if thick <= 0:
        v = np.stack([a, b], 1).reshape(-1, 3)
        return v, grid_faces(2, len(P))
    c, d = P - s * h + n * lift, P + s * h + n * lift
    v = np.stack([c, a, b, d], 1).reshape(-1, 3)
    f = grid_faces(4, len(P))
    k = (len(P) - 1) * 4
    return v, f + [(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)]


def lathe(prof, segs=12, m=None):
    """Revolve [(r, z), ...] about Z. m: 4x4 matrix (numpy)."""
    a = 2 * np.pi * np.arange(segs) / segs
    v, f, ring = [], [], []
    for r, z in prof:
        if r < 1e-7:
            ring.append([len(v)])
            v.append((0, 0, z))
        else:
            ring.append(list(range(len(v), len(v) + segs)))
            v += [(r * math.cos(x), r * math.sin(x), z) for x in a]
    for p, q in zip(ring, ring[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            c = list(dict.fromkeys([p[k % len(p)], p[j % len(p)], q[j % len(q)], q[k % len(q)]]))
            if len(c) > 2:
                f.append(tuple(c))
    return place(v, m), f


def box(size, m=None, bevel=0., taper=1.):
    """Box centred at the origin with chamfered vertical and top edges (20 quads) or plain (6)."""
    x, y, z = (s / 2 for s in size)
    b = bevel
    if b <= 0:
        v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z)] + [(a * taper, c * taper, z) for a, c in ((-x, -y), (x, -y), (x, y), (-x, y))]
        f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return place(v, m), f
    o = [(-x + b, -y), (x - b, -y), (x, -y + b), (x, y - b), (x - b, y), (-x + b, y), (-x, y - b), (-x, -y + b)]
    k = [((a - math.copysign(b, a)), (c - math.copysign(b, c))) for a, c in o]
    v = [(a, c, -z) for a, c in o] + [(a * taper, c * taper, z - b) for a, c in o] + [(a * taper, c * taper, z) for a, c in k]
    f = grid_faces(8, 3, True) + [tuple(range(7, -1, -1)), tuple(range(16, 24))]
    return place(v, m), f


def prism(outline, depth, m=None, bevel=0.):
    """Extrude an x/y outline along +Z; bevel chamfers the front rim."""
    o = np.array(outline, float)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, np.roll(o, -1, 0))) < 0:
        o = o[::-1]
    n = len(o)
    rows = [(o, 0.), (o, depth - bevel)]
    if bevel > 0:
        e0 = unit(o - np.roll(o, 1, 0))
        e1 = unit(np.roll(o, -1, 0) - o)
        nn = np.stack([-(e0[:, 1] + e1[:, 1]), e0[:, 0] + e1[:, 0]], 1)
        nn = nn / np.maximum((nn * nn).sum(1, keepdims=True), .5) * 2
        rows.append((o + nn * bevel, depth))
    v = np.concatenate([np.c_[p, np.full(n, z)] for p, z in rows])
    f = grid_faces(n, len(rows), True) + [tuple(range(n - 1, -1, -1)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return place(v, m), f


def place(v, m=None):
    v = np.array(v, float)
    return v if m is None else v @ m[:3, :3].T + m[:3, 3]


def frame(o, z, up=(0, 0, 1), roll=0.):
    """4x4 matrix: local Z along z, local Y towards up, at point o."""
    z = unit(z)
    u = np.asarray(up, float)
    if abs(z @ unit(u)) > .995:
        u = np.array([0, -1., 0])
    x = unit(np.cross(u, z))
    y = np.cross(z, x)
    if roll:
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        x, y = x * c + y * s, y * c - x * s
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, o
    return m


def relax(v, f, fixed, it=10, k=.5):
    """Laplacian smoothing of everything that is not fixed."""
    n = len(v)
    nb = [set() for _ in range(n)]
    for q in f:
        for a, b in zip(q, q[1:] + q[:1]):
            nb[a].add(b)
            nb[b].add(a)
    src = np.concatenate([np.full(len(s), i) for i, s in enumerate(nb)]).astype(int)
    dst = np.concatenate([np.fromiter(s, int, len(s)) for s in nb]).astype(int)
    cnt = np.maximum(np.bincount(src, minlength=n), 1)[:, None]
    free = ~np.asarray(fixed, bool)
    v = np.array(v, float)
    for _ in range(it):
        m = np.zeros_like(v)
        np.add.at(m, src, v[dst])
        v[free] += ((m / cnt - v) * k)[free]
    return v


def smooth_attr(x, f, it=2):
    n = len(x)
    for _ in range(it):
        s, c = np.zeros(n), np.zeros(n)
        for q in f:
            m = np.mean(x[list(q)])
            for i in q:
                s[i] += m
                c[i] += 1
        x = np.where(c > 0, s / np.maximum(c, 1), x)
    return x


def folds(at, lines):
    """Drawn cloth folds. at: (N, 2) place on the cloth in metres; lines: [(start, end, half width, depth), ...].

    Each line is a valley with a ridge beside it, fading out at both ends. Returns displacement and crease (0..1).
    """
    d, c = np.zeros(len(at)), np.zeros(len(at))
    for a, b, w, h in lines:
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        t = (b - a) / L
        q = at - a
        u = q @ t / L
        s = q @ np.array([-t[1], t[0]]) + .10 * L * np.sin(np.pi * np.clip(u, 0, 1))     # slightly bowed
        k = np.sin(np.pi * np.clip(u, 0, 1)) ** .7
        width = w * (.55 + .45 * k)
        v = np.exp(-(s / width) ** 2) * k
        r = np.exp(-((s - 1.7 * width) / (1.1 * width)) ** 2) * k
        d += h * (.8 * r - v)
        c = np.maximum(c, v)
    return d, c


# ------------------------------------------------------------------ normals
def face_normals(v, f):
    n = np.zeros((len(f), 3))
    for k, q in enumerate(f):
        p = v[list(q)]
        a = np.roll(p, -1, 0)
        n[k] = .5 * np.cross(p, a).sum(0)
    return n


def corner_normals(p):
    """Area-weighted normals per face corner, split where faces meet at more than `smooth` degrees."""
    v, f = p["v"], p["f"]
    fn = face_normals(v, f)
    un = unit(fn)
    at = [[] for _ in v]
    for k, q in enumerate(f):
        for i in q:
            at[i].append(k)
    lim = math.cos(math.radians(p["smooth"]))
    out = []
    if p["smooth"] >= 170:
        vn = np.zeros_like(v)
        for k, q in enumerate(f):
            for i in q:
                vn[i] += fn[k]
        vn = unit(vn)
        out = [vn[i] for q in f for i in q]
    else:
        for k, q in enumerate(f):
            for i in q:
                near = [j for j in at[i] if un[j] @ un[k] >= lim]
                out.append(fn[near].sum(0))
        out = unit(np.array(out))
    out = np.array(out)
    if p["nrm"] is not None:
        idx = np.array([i for q in f for i in q])
        k = p["nk"][idx][:, None]
        out = unit(out * (1 - k) + unit(p["nrm"])[idx] * k)
    return out


def octa(n):
    """Octahedral code of unit vectors, 0..1."""
    n = unit(n)
    p = n[:, :2] / np.abs(n).sum(1, keepdims=True)
    neg = n[:, 2] < 0
    s = np.where(p >= 0, 1., -1.)
    q = (1 - np.abs(p[:, ::-1])) * s
    p = np.where(neg[:, None], q, p)
    return p * .5 + .5


# ------------------------------------------------------------------ collecting and delivery
class Kit:
    def __init__(self, rig):
        self.rig = rig
        self.meshes = {}

    def add(self, mesh, p):
        self.meshes.setdefault(mesh, []).append(p)
        return p

    def tris(self, mesh):
        return sum(len(q) - 2 for p in self.meshes[mesh] for q in p["f"])

    def bake_ao(self, reach=.10, rays=48, skip=()):
        """One occlusion value per vertex over everything that is worn together."""
        vs, fs = [], []
        for name, ps in self.meshes.items():
            if name in skip:
                continue
            for p in ps:
                if p["mat"] in ("toon_eye",):
                    continue
                b = len(vs)
                vs += [tuple(x) for x in p["v"]]
                fs += [tuple(i + b for i in q) for q in p["f"]]
        tree = BVHTree.FromPolygons(vs, fs)
        R = SH._rays(rays)
        for ps in self.meshes.values():
            for p in ps:
                if p["ao"] is not None:
                    continue
                vn = np.zeros_like(p["v"])
                cn = corner_normals(p)
                np.add.at(vn, np.array([i for q in p["f"] for i in q]), cn)
                vn = unit(vn)
                ao = np.ones(len(p["v"]))
                for i, (o, n) in enumerate(zip(p["v"], vn)):
                    n = V(n)
                    if n.length < .5:
                        continue
                    o = V(o) + n * .0016
                    t = n.orthogonal().normalized()
                    b = n.cross(t)
                    occ = 0.
                    for x, y, z in R:
                        h = tree.ray_cast(o, t * x + b * y + n * z, reach)
                        if h[0] is not None:
                            occ += 1 - h[3] / reach
                    ao[i] = 1 - occ / rays
                p["ao"] = smooth_attr(ao, p["f"], 1) * (1 - p["crease"])

    def objects(self, arm, morphs=None):
        """Blender objects, one per delivered mesh. morphs: mesh -> {key: [offsets per piece or None]}"""
        out = []
        for name, ps in self.meshes.items():
            v = np.concatenate([p["v"] for p in ps])
            f, mi, mats, base = [], [], [], 0
            for p in ps:
                if p["mat"] not in mats:
                    mats.append(p["mat"])
                f += [tuple(i + base for i in q) for q in p["f"]]
                mi += [mats.index(p["mat"])] * len(p["f"])
                base += len(p["v"])
            me = bpy.data.meshes.new(name)
            me.from_pydata(v.tolist(), [], f)
            assert len(me.polygons) == len(f), name
            for m in mats:
                me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
            me.polygons.foreach_set("material_index", mi)
            me.polygons.foreach_set("use_smooth", [True] * len(f))
            li = np.array([i for q in f for i in q])
            cat = {k: np.concatenate([p[k] for p in ps]) for k in ("col", "ink", "resp", "uv", "w")}
            ao = np.concatenate([p["ao"] if p["ao"] is not None else np.ones(len(p["v"])) for p in ps])
            uv2 = np.stack([ao, cat["resp"]], 1)
            base = 0
            for p in ps:
                if p["face"] is not None:
                    uv2[base:base + len(p["v"])] = 2 + octa(p["face"])
                base += len(p["v"])
            for nm, a in (("UVMap", cat["uv"]), ("UV2", uv2)):
                la = me.uv_layers.new(name=nm, do_init=False)
                la.data.foreach_set("uv", np.stack([a[li, 0], 1 - a[li, 1]], 1).astype("f").ravel())
            ca = me.color_attributes.new("surf", "FLOAT_COLOR", "CORNER")
            ca.data.foreach_set("color", np.c_[cat["col"], cat["ink"]][li].astype("f").ravel())
            me.normals_split_custom_set(np.concatenate([corner_normals(p) for p in ps]).tolist())
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            w = cat["w"]
            top = np.sort(w, 1)[:, -4][:, None]           # at most four bones per vertex
            w = np.where((w >= top) & (w > .004), w, 0)
            w /= w.sum(1, keepdims=True)
            for b in np.nonzero(w.max(0))[0]:
                g = ob.vertex_groups.new(name=self.rig.names[b])
                for i in np.nonzero(w[:, b])[0]:
                    g.add([int(i)], float(w[i, b]), "REPLACE")
            if morphs and name in morphs:
                ob.shape_key_add(name="Basis")
                for key, offs in morphs[name].items():
                    sk = ob.shape_key_add(name=key)
                    d = np.concatenate([np.zeros_like(p["v"]) if o is None else o for p, o in zip(ps, offs)])
                    sk.data.foreach_set("co", (v + d).astype("f").ravel())
            ob.modifiers.new("rig", "ARMATURE").object = arm
            ob.parent = arm
            out.append(ob)
        return out


def export(path, objects, arm, morph=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(objects) + [arm]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_animations=False, export_morph=morph, export_morph_normal=False, export_skins=True,
        export_influence_nb=4, export_all_influences=False, export_def_bones=False, export_rest_position_armature=True,
        export_vertex_color="NAME", export_vertex_color_name="surf", export_image_format="NONE", export_tangents=False,
        export_texcoords=True, export_normals=True, export_materials="EXPORT", export_extras=False, export_cameras=False,
        export_lights=False)


def write_face_frame(path, right=(1., 0., 0.)):
    """Adds TANGENT to primitives that carry a head-space normal in TEXCOORD_1 (values of 2 and more).

    The tangent is the head's own X axis laid on the surface. With the normal in head space the shader rebuilds
    the head's directions after skinning, so a turned head needs no script. Blender can only write MikkTSpace.
    `right` is in glTF axes (x left hand of the figure, y up, z front).
    """
    g = SH.read_glb(path)
    data = bytearray(g.pop("_bin"))
    g.pop("_bytes")
    g2 = dict(g, _bin=bytes(data))
    done = 0
    for m in g["meshes"]:
        for p in m["primitives"]:
            at = p["attributes"]
            uv = SH.accessor(g2, at["TEXCOORD_1"])
            if not len(uv) or uv[:, 0].max() < 1.5:
                continue
            n = unit(SH.accessor(g2, at["NORMAL"]).astype(float))
            r = np.array(right, float)
            t = r - n * (n @ r)[:, None]
            bad = np.linalg.norm(t, axis=1) < 1e-3
            t[bad] = (0, 0, 1)
            t = unit(t)
            while len(data) % 4:
                data.append(0)
            g["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(t) * 16, target=34962))
            data += np.c_[t, np.ones(len(t))].astype("<f4").tobytes()
            g["accessors"].append(dict(bufferView=len(g["bufferViews"]) - 1, componentType=5126, count=len(t), type="VEC4"))
            at["TANGENT"] = len(g["accessors"]) - 1
            done += 1
    while len(data) % 4:
        data.append(0)
    g["buffers"][0]["byteLength"] = len(data)
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(data)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(data), 0x004E4942) + bytes(data))
    return done
