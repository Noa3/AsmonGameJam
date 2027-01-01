"""Flesh, fur and wounds for creatures: everything that is the same for every animal.

`Flesh` collects pieces whose vertices carry the data of creature_part.gdshader, `Wounds` turns a list of cuts and
scars into vertex data, `cards` and `shells` grow the coat, `loft` makes teeth, claws and tongues. The species file
(sabrecat.py) decides what is where. No metal, no machine surfaces: kinds are the table KIND below.

Vertex data (creature_part.gdshader, creature_fur.gdshader)
  COLOR.r  ambient occlusion                COLOR.g  tone: coat 0 dark .. .5 .. 1 pale; tooth 0 root .. 1 tip; eye 1 = blind
  COLOR.b  kind / 255                       COLOR.a  height in the hair, 0 root .. 1 tip
  UV       metres, U runs along the hair    UV2.x    amount of hair (0 bare skin; cards: -1 .. 1 across the lock), UV2.y  + blood / - mud
  UV3, UV4 (CUSTOM0)  place in the frame of the nearest wound (x level, y down, 1 = half its length), distance
                      outside its reach (0 inside), code = kind + 4 * onset + 64 * angle + 2048 * aspect

A new creature, examples sabrecat.py (4 m) and greatboar.py (1.2 m, the shorter one to copy)
  1. <name>_body.py: skeleton points and the muscle field; look at it in grey first (run the file alone, 4 s)
  2. skin() gives the quads, coarse() lighter skins for the shells and the far version
  3. functions on the skin points: region, hair_uv (U along the hair), comb, length, tone, soil
  4. one Flesh each for skin, fur and shells, a WOUNDS list, tusks and claws with horn()
  5. own colours: copy creature_boar*.tres, register both names in assign_materials.gd and CREATURE_MATERIALS of
     SurfaceLibrary.gd. The patterns are made for 4 m: multiply the UVs by 4 / height, set body_scale = height / 4
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

KIND = dict(hide=0, card=1, shell=2, tooth=3, claw=4, eye=5, mucosa=6, saliva=7, whisker=8, tongue=9)
OPEN, FRESH, OLD, LINE = 0, 1, 2, 3        # wounds: open from the start; three cuts that come with `wound`; healed claw marks; one healed line


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ pieces
class Flesh:
    def __init__(self):
        self.p = []

    def add(self, v, f, kind, n=None, uv=None, ao=1.0, tone=.5, tip=0.0, fur=0.0, stain=0.0, w=None, wound=None):
        """w: {bone: weight per vertex or number}. Scalars are spread over all vertices."""
        v = np.asarray(v, float).reshape(-1, 3)
        k = len(v)
        full = lambda x: np.broadcast_to(np.asarray(x, float), (k,)).copy()
        f = [list(map(int, q)) for q in f]
        if n is None:
            n = vertex_normals(v, f)
        if uv is None:
            uv = np.stack([v[:, 1] + v[:, 2], v[:, 0] + .5 * v[:, 1]], 1)
        if wound is None:
            wound = np.tile([0, 0, 8., 0], (k, 1))
        self.p.append(dict(v=v, f=f, kind=KIND[kind], n=unit(n), uv=np.asarray(uv, float), ao=full(ao), tone=full(tone), tip=full(tip), fur=full(fur), stain=full(stain),
                           w={b: full(x) for b, x in (w or {}).items()}, wound=np.broadcast_to(np.asarray(wound, float), (k, 4)).copy()))
        return self.p[-1]

    def tris(self):
        return sum(len(q) - 2 for p in self.p for q in p["f"])

    def to_object(self, name, material, rig):
        vs = np.concatenate([p["v"] for p in self.p])
        base = np.cumsum([0] + [len(p["v"]) for p in self.p])
        fs = [[i + int(o) for i in q] for p, o in zip(self.p, base) for q in p["f"]]
        cat = lambda key: np.concatenate([p[key] for p in self.p])
        me = bpy.data.meshes.new(name)
        me.from_pydata(vs.tolist(), [], fs)
        li = np.empty(len(me.loops), "i")
        me.loops.foreach_get("vertex_index", li)
        kind = np.concatenate([np.full(len(p["v"]), p["kind"] / 255) for p in self.p])
        col = np.stack([cat("ao"), cat("tone"), kind, cat("tip")], 1)
        ca = me.color_attributes.new("surf", "FLOAT_COLOR", "CORNER")
        ca.data.foreach_set("color", np.clip(col, 0, 1)[li].astype("f").ravel())
        wd = cat("wound")
        for nm, uv in (("UVMap", cat("uv")), ("plate_size", np.stack([cat("fur"), cat("stain")], 1)), ("wound_a", wd[:, :2]), ("wound_b", wd[:, 2:])):
            u = uv.copy()
            u[:, 1] = 1 - u[:, 1]                                  # the exporter turns V around
            me.uv_layers.new(name=nm).data.foreach_set("uv", u[li].astype("f").ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.normals_split_custom_set_from_vertices(cat("n").tolist())
        me.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bones = sorted({b for p in self.p for b in p["w"]})
        W = np.zeros((len(vs), len(bones)))
        for p, o in zip(self.p, base):
            for b, x in p["w"].items():
                W[o:o + len(x), bones.index(b)] = x
        W = np.where(np.argsort(np.argsort(-W, 1, kind="stable"), 1) < 4, W, 0)
        W[W < .004] = 0
        assert (W.sum(1) > .01).all(), f"{name}: {int((W.sum(1) <= .01).sum())} vertices without a bone"
        W /= W.sum(1, keepdims=True)
        for j, b in enumerate(bones):
            g = ob.vertex_groups.new(name=b)
            x = np.round(W[:, j], 3)
            for val in np.unique(x[x > 0]):
                g.add(np.nonzero(x == val)[0].tolist(), float(val), "REPLACE")
        ob.modifiers.new("rig", "ARMATURE").object = rig
        ob.parent = rig
        return ob


def triangles(Q):
    return np.array([(f[0], f[i], f[i + 1]) for f in Q for i in range(1, len(f) - 1)])


def vertex_normals(v, f):
    t = triangles(f)
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, t[:, i], c)
    return unit(n)


def loft(rings, cap0=False, cap1=True):
    """Closed rings of equal length -> (v, f), faces outwards whatever the order of the points."""
    R = np.asarray(rings, float)
    m, n = R.shape[:2]
    v = R.reshape(-1, 3)
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    if cap0:
        f.append(list(range(n))[::-1])
    if cap1:
        f.append([(m - 1) * n + j for j in range(n)])
    c = R.mean(1)
    q = f[:n]
    s = sum(np.dot(np.cross(v[a[1]] - v[a[0]], v[a[2]] - v[a[0]]), v[a].mean(0) - (c[0] + c[1]) / 2) for a in q)
    return v, ([a[::-1] for a in f] if s < 0 else f)


def curve(pts, n):
    """Catmull-Rom through the points, n samples."""
    P = np.asarray(pts, float)
    P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for t in np.linspace(0, len(P) - 3 - 1e-9, n):
        i = int(t)
        t -= i
        a, b, c, d = P[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def horn(line, wide, flat, side, sides=6, point=True, power=1.5, blunt=None):
    """Tooth or claw along a curve: half widths `wide` (in the plane of the curve) and `flat` at the root. Returns v, f, t."""
    L = len(line) - 1
    rings, ts = [], []
    for i, p in enumerate(line):
        t = unit(line[min(i + 1, L)] - line[max(i - 1, 0)])
        s = unit(np.asarray(side, float) - t * np.dot(side, t))
        b = np.cross(t, s)
        k = (1 - (i / L) ** power) if point else 1 - .25 * i / L
        k = max(k, .03)
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            q = p + b * math.cos(a) * wide * k + s * math.sin(a) * flat * k
            if blunt is not None and i == L:
                q = q + t * blunt[j % len(blunt)]
            ring.append(q)
        rings.append(ring)
        ts += [i / L] * sides
    v, f = loft(rings)
    return v, f, np.array(ts)


# ------------------------------------------------------------------ wounds
class Wounds:
    """rows: (centre, normal, half length in metres, kind, aspect, angle in degrees, onset 0..1)."""

    def __init__(self, rows):
        self.rows = []
        for c, n, size, kind, aspect, angle, onset in rows:
            n = unit(n)
            down = unit(-np.array([0, 0, 1.]) + n * n[2])
            lvl = np.cross(down, n)
            code = kind + 4 * int(round(onset * 15)) + 64 * int(round((angle % 180) / 180 * 32) % 32) + 2048 * int(round(aspect * 20))
            self.rows.append((np.asarray(c, float), n, lvl, down, size, code, kind, aspect, math.radians(round((angle % 180) / 180 * 32) % 32 * 180 / 32)))

    def __call__(self, p, n):
        p, n = np.asarray(p, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3)
        E, Q = [], []
        for c, wn, lvl, down, size, code, *_ in self.rows:
            d = p - c
            x, y, z = d @ lvl / size, d @ down / size, d @ wn / size
            away = np.maximum(.1 - n @ wn, 0) * 8
            E.append(np.maximum.reduce([np.abs(x) / 1.6, np.abs(y - .7) / 2.1, np.abs(z) / 1.3]) + away)
            Q.append(np.stack([x, y], 1))
        E = np.array(E)
        o = np.argsort(E, 0)
        k, i = o[0], np.arange(len(p))
        e1, e2 = E[k, i], E[o[1], i]
        off = np.clip((e1 - 1) * 5, 0, 8)
        off = np.maximum(off, np.where(e2 < 1.25, np.clip((.30 - (e2 - e1)) * 10, 0, 8), 0))      # quiet strip between two wounds
        q = np.array(Q)[k, i]
        return np.stack([np.clip(q[:, 0], -4, 4), np.clip(q[:, 1], -4, 4), off, np.array([r[5] for r in self.rows], float)[k]], 1)

    def gash(self, p, n, kinds=(OPEN,)):
        """Distance from the middle line in widths of the gash (below 1 = open flesh) and the depth direction."""
        best = np.full(len(p), 9.)
        for c, wn, lvl, down, size, code, kind, aspect, a in self.rows:
            if kind not in kinds:
                continue
            d = (p - c)
            x, y = d @ lvl / size, d @ down / size
            u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
            w = aspect * np.sqrt(np.clip(1 - u * u, .0004, 1))
            e = np.where((np.abs(d @ wn) < size * .8) & (n @ wn > .1), np.hypot(np.maximum(np.abs(u) - 1, 0) / aspect, v / w), 9)
            best = np.minimum(best, e)
        return best


def refine(P, Q, hot, cuts=3):
    """Split the faces that touch `hot` vertices; their neighbours become triangles."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in P]
    for f in Q:
        bm.faces.new([vs[i] for i in f])
    bm.verts.index_update()
    edges = [e for e in bm.edges if any(any(hot[v.index] for v in f.verts) for f in e.link_faces)]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cuts, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.verts.index_update()
    out = np.array([v.co[:] for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return out


# ------------------------------------------------------------------ skin
def close(P, Q):
    """QuadriFlow leaves single faces out at thin parts (tail, toes): fill them. Returns P, Q and the number of faults left."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in P]
    for f in Q:
        bm.faces.new([vs[i] for i in f])
    for _ in range(3):
        rim = [e for e in bm.edges if e.is_boundary]
        if not rim:
            break
        bmesh.ops.holes_fill(bm, edges=rim, sides=0)
        rim = [e for e in bm.edges if e.is_boundary]
        if rim:                                                # a rim that touches itself: weld and try again
            bmesh.ops.remove_doubles(bm, verts=list({v for e in rim for v in e.verts}), dist=.004)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    left, parts = set(bm.verts), 0
    while left:
        parts += 1
        todo = [left.pop()]
        while todo:
            for ed in todo.pop().link_edges:
                for v in ed.verts:
                    if v in left:
                        left.discard(v)
                        todo.append(v)
    faults = sum(len(ed.link_faces) != 2 for ed in bm.edges) + 50 * (parts - 1)
    bm.verts.index_update()
    out = np.array([v.co[:] for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces], faults
    bm.free()
    return out


def skin(f, lo, hi, h, faces, dense, relax=6, must=()):
    """Like sculpt.skin, for shapes with thin parts (toes, lips): cells where the net would touch itself are blurred
    until every edge has two faces, so QuadriFlow always gets a clean half."""
    import sculpt as SC
    ys = np.linspace(lo[1] - .2, hi[1] + .2, 800)
    k = np.array([dense(y) for y in ys])
    Y = np.concatenate([[0], np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(ys))])
    z0 = .7

    def back(p):
        y = np.interp(p[:, 1], Y, ys)
        s = np.interp(y, ys, k)
        return np.stack([p[:, 0] / s, y, p[:, 2] / s + z0], 1)
    s = k[(ys >= lo[1]) & (ys <= hi[1])].max()
    a = np.array([-h / 2, np.interp(lo[1], ys, Y), (lo[2] - z0) * s])
    e = np.array([hi[0] * s, np.interp(hi[1], ys, Y), (hi[2] - z0) * s])
    ax = [np.arange(l, u + h, h) for l, u in zip(a, e)]
    n = [len(q) for q in ax]
    grid = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    D = np.concatenate([f(back(c)) for c in np.array_split(grid, 60)]).reshape(n)
    for it in range(40):
        flat, at = D.reshape(-1), [0]

        def table(c):
            i = at[0]
            at[0] += len(c)
            return flat[i:i + len(c)]
        P, Q = SC.surface_nets(table, a, e, h)
        E = np.sort(np.concatenate([Q[:, [i, i - 1]] for i in range(4)]), 1)
        u, c = np.unique(E, axis=0, return_counts=True)
        bad = np.concatenate([u[c > 2], u[(c == 1) & (np.abs(P[u]).max(1)[:, 0] > 1e-6)]])
        if not len(bad):
            break
        hit = np.zeros(n, bool)
        for m in np.floor((P[bad].mean(1) - a) / h).astype(int):
            i0, j0, k0 = np.maximum(m - 1 - it // 8, 0)
            i1, j1, k1 = m + 3 + it // 8
            hit[i0:i1, j0:j1, k0:k1] = True
        B = np.pad(D, 1, mode="edge")
        B[0] = B[3]                                           # the first two layers mirror each other at x = 0
        blur = sum(B[1 + i:n[0] + 1 + i, 1 + j:n[1] + 1 + j, 1 + q:n[2] + 1 + q] for i in (-1, 0, 1) for j in (-1, 0, 1) for q in (-1, 0, 1)) / 27
        D = np.where(hit, blur - .02 * h, D)
        D[0] = D[1]
    P[np.abs(P[:, 0]) < 1e-6, 0] = 0
    print("NET", len(Q), "faces after", it, "repairs, bad edges", len(bad))
    net = SC.to_mesh("net", P, Q).data
    ob = SC.to_mesh("sculpt", np.zeros((3, 3)), [(0, 1, 2)])
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    best, tries = None, [(near, seed) for seed in range(6) for near in (.0009, .0004, .00001)]
    for near, seed in tries:                                   # until one result is a single closed skin with every limb
        ob.data = net.copy()
        SC.tidy(ob, near)
        r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=True, smooth_normals=False, mode="FACES", target_faces=faces // 2, seed=seed)
        if r != {"FINISHED"}:
            continue
        V_, F_, faults = close(*SC.whole(ob))
        V_ = back(V_)
        lost = [m for m in must if np.linalg.norm(V_ - np.array(m), axis=1).min() > .06]
        print("QUADS", near, seed, len(F_), "faults", faults, "lost a limb" if lost else "complete")
        if not lost and (best is None or faults < best[0]):
            best = (faults, V_, F_)
            if not faults:
                break
    if best is None or best[0] > 6:
        raise RuntimeError("QuadriFlow found no complete skin")
    faults, V_, F_ = best
    bpy.data.objects.remove(ob)
    E = edges_of(F_)
    mid = np.abs(V_[:, 0]) < 1e-4
    for it in range(relax + 1):                                # even spacing along the surface, then back onto it
        if it:
            s, c = np.zeros_like(V_), np.zeros(len(V_))
            np.add.at(s, E[:, 0], V_[E[:, 1]])
            np.add.at(s, E[:, 1], V_[E[:, 0]])
            np.add.at(c, E.ravel(), 1)
            d = s / c[:, None] - V_
            g = f.grad(V_)
            V_ = V_ + .5 * (d - g * (d * g).sum(1)[:, None])
        for _ in range(3):
            V_ = V_ - f.grad(V_) * np.clip(f(V_), -.02, .02)[:, None]
        V_[mid, 0] = 0
    g = f.grad(V_)                                             # every face looks outwards
    out = []
    for q in F_:
        c = np.cross(V_[q[1]] - V_[q[0]], V_[q[2]] - V_[q[0]])
        out.append(list(q) if c @ g[q].mean(0) > 0 else list(q)[::-1])
    return V_, out


def coarse(f, P, Q, tris):
    """A lighter skin made from a good one by collapsing edges: keeps thin legs that QuadriFlow loses at low counts."""
    import sculpt as SC
    ob = SC.to_mesh("coarse", P, Q)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_symmetry, m.symmetry_axis = tris / sum(len(q) - 2 for q in Q), True, "X"
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V_, F_ = np.array([v.co[:] for v in me.vertices]), [list(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob)
    for _ in range(3):
        V_ = V_ - f.grad(V_) * np.clip(f(V_), -.01, .01)[:, None]
    print("COARSE", sum(len(q) - 2 for q in F_), "tris")
    return V_, F_


# ------------------------------------------------------------------ light and weights
def hollows(f, p, n, sizes=(.025, .05, .09)):
    """-1 in creases .. +1 on ridges, from the distance field: shades the muscles more than light alone does."""
    return sum(np.clip((f(p + n * d) - f(p) - d) / d * -4, -1, 1) * -1 for d in sizes) / len(sizes)


def occlusion(v, n, tree, dist, rays=44, lift=.006):
    d = []
    for i in range(rays):
        r, a = math.sqrt((i + .5) / rays), i * 2.399963
        d.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r)))
    out = np.empty(len(v))
    for i, (p, m) in enumerate(zip(v, n)):
        m = V(m)
        t = m.orthogonal().normalized()
        b = m.cross(t)
        o = V(p) + m * lift
        occ = 0.0
        for x, y, z in d:
            h = tree.ray_cast(o, t * x + b * y + m * z, dist)
            if h[0] is not None:
                occ += 1 - .55 * h[3] / dist
        out[i] = 1 - occ / rays
    return out


def heat(P, Q, rig, skip):
    """Bone heat of Blender on the bare skin; bones whose name starts with a word in `skip` stay out."""
    import sculpt as SC
    ob = SC.to_mesh("weights", P, Q)
    off = [n for n in rig.data.bones.keys() if n.startswith(skip)]
    for n in off:
        rig.data.bones[n].use_deform = False
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    W = {g.name: np.zeros(len(P)) for g in ob.vertex_groups}
    for v in ob.data.vertices:
        for g in v.groups:
            W[ob.vertex_groups[g.group].name][v.index] = g.weight
    for n in off:
        rig.data.bones[n].use_deform = True
    bpy.data.objects.remove(ob)
    bare = sum(W.values()) < .01
    print("WEIGHTS bare", int(bare.sum()), "of", len(P))
    return W


def edges_of(Q):
    return np.array(sorted({(min(f[i], f[i - 1]), max(f[i], f[i - 1])) for f in Q for i in range(len(f))}))


def smooth(W, Q, n, count, mask=1.0):
    """Spread weights over the skin, so that joints bend over a hand's width. W: {bone: values}."""
    E = edges_of(Q)
    M = np.stack(list(W.values()), 1)
    c = np.zeros(count)
    np.add.at(c, E.ravel(), 1)
    for _ in range(n):
        s = np.zeros_like(M)
        np.add.at(s, E[:, 0], M[E[:, 1]])
        np.add.at(s, E[:, 1], M[E[:, 0]])
        M = M + .5 * np.reshape(mask, (-1, 1)) * (s / c[:, None] - M)
    return dict(zip(W, M.T))


class Near:
    """Values of the nearest skin vertex."""

    def __init__(self, P):
        self.kd = KDTree(len(P))
        for i, p in enumerate(P):
            self.kd.insert(p, i)
        self.kd.balance()

    def __call__(self, q):
        return np.array([self.kd.find(V(x))[1] for x in np.asarray(q).reshape(-1, 3)])


# ------------------------------------------------------------------ coat
def scatter(P, Q, N, rng, count, gap, density=None, tries=40000):
    """Evenly spread points on the skin: (points, normals, index of a near vertex). gap(p) = distance in metres."""
    t = triangles(Q)
    A, B, C = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
    area = np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2
    if density is not None:
        area = area * density((A + B + C) / 3)
    pick = rng.choice(len(t), tries, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(tries)), rng.random(tries)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    p = (A[pick] * w[:, :1] + B[pick] * w[:, 1:2] + C[pick] * w[:, 2:])
    n = unit(N[t[pick, 0]] * w[:, :1] + N[t[pick, 1]] * w[:, 1:2] + N[t[pick, 2]] * w[:, 2:])
    g = gap(p)
    cell = float(np.max(g[g < 9])) if (g < 9).any() else 1
    grid, keep = {}, []
    for i in np.nonzero(g < 9)[0]:
        c = tuple((p[i] / cell).astype(int))
        if any(np.linalg.norm(p[i] - p[j]) < min(g[i], g[j]) for a in (-1, 0, 1) for b in (-1, 0, 1) for e in (-1, 0, 1) for j in grid.get((c[0] + a, c[1] + b, c[2] + e), ())):
            continue
        keep.append(i)
        grid.setdefault(c, []).append(i)
        if len(keep) >= count:
            break
    return p[keep], n[keep], t[pick, 0][keep]


def card(fl, p, d, n, L, W, rng, uv0, lift=.35, curl=.5, sag=.10, segs=3, tipw=.85, **data):
    """One lock of hair: a strip that leaves the skin at `lift` (radians), bends back to it and sags."""
    d = unit(d - n * np.dot(d, n))
    s = np.cross(n, d)
    roll = rng.normal(0, .15)
    s = unit(s * math.cos(roll) + n * math.sin(roll))
    out = unit(np.cross(d, s))
    q = p - n * .012
    v, tip = [], []
    for i in range(segs + 1):
        t = i / segs
        a = lift * (1 - curl * t)
        if i:
            q = q + (d * math.cos(a) + out * math.sin(a)) * L / segs + np.array([0, 0, -sag * L * t / segs])
        w = W * .5 * (.80 + .55 * t - (1.35 - tipw) * t * t)
        v += [q + s * w, q - s * w]
        tip += [t, t]
    f = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(segs)]
    tip = np.array(tip)
    u = np.stack([uv0[0] + tip * L, uv0[1] + np.tile([W * .5, -W * .5], segs + 1)], 1)
    k = len(v)
    nn = unit(np.tile(n * .85, (k, 1)) + out * .30 + d * .25 * tip[:, None])
    fl.add(v, f, "card", n=nn, uv=u, tip=tip, fur=np.tile([1., -1.], segs + 1), **data)


def shells(fl, P, Q, N, comb, length, layers, uv, data, lean=.95, keep=None, fade=False):
    """Layers of skin one above the other, the outermost first (it hides the ones below). length: metres per vertex. fade: let the
    coat run out to nothing at naked skin instead of ending with the last full face."""
    Q = [f for f in Q if (max if fade else min)(length[i] for i in f) > .004 and (keep is None or keep(f))]
    if not Q:
        return
    used = np.unique(np.concatenate([np.array(f) for f in Q]))
    new = -np.ones(len(P), int)
    new[used] = np.arange(len(used))
    Q = [[int(new[i]) for i in f] for f in Q]
    sub = lambda x: x[used]
    c = unit(comb - N * (comb * N).sum(1, keepdims=True))
    for i in range(layers, 0, -1):
        h = i / layers
        off = N * (length * h * math.cos(lean * h))[:, None] + c * (length * h * math.sin(lean * h))[:, None]
        fl.add(sub(P + off), Q, "shell", n=sub(unit(N + c * .25 * h)), uv=sub(uv), tip=h,
               **{k: ({b: sub(x) for b, x in val.items()} if isinstance(val, dict) else sub(val)) for k, val in data.items()})
