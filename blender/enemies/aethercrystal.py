"""The giant Aether crystal of ENM-AETHERCORE: body, growth crystals, the 24 shards and the tables of its shader.

Crystal space: metres, ENGINE axes (x right, y up = crystal axis, z to the viewer), origin in the middle of the crystal.
`BODY` turns Blender coordinates of the finished model into crystal space.

body()      closed mesh: hull of 18 planes + parallel side crystals - growth steps - conchoidal chips, chamfered
shards()    body() cut along the walls of 24 cells. Neighbours share the same wall triangles, so they fit without a gap
tables()    writes game/assets/shaders/aether_core_data.gdshaderinc: hull, cells, fractures, veins. The cracks of
            `dying` in aether_core.gdshader run along the same cell walls, so the crystal bursts where it cracked

Cells: a power diagram of 24 seeds in the space g(p) = STRETCH * (p + warp(p)). The warp bends the walls in some zones
(conchoidal) and leaves them flat in others (planar cleavage).
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

from aegis import ship as SH
from aegis.geo import aim

CENTRE = V((0, 0, 4.95))
AXES = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # Blender -> engine axes
BODY = AXES @ Matrix.Translation(-CENTRE)
TAU = 2 * math.pi
N_SHARDS = 24


# ------------------------------------------------------------------ convex bodies from planes
# numpy on purpose: mathutils vectors have single precision, too coarse to recognise shared corners
def clip(faces, n, d):
    """Convex body, a list of (points, tag), cut with n.p <= d. The cut gets a cap with the tag None."""
    eps = 1e-9
    out, rim, cut = [], [], False
    for f, tag in faces:
        s = [float(n @ p) - d for p in f]
        g = []
        for i, a in enumerate(f):
            j = (i + 1) % len(f)
            if s[i] <= eps:
                g.append(a)
                if s[i] >= -eps:
                    rim.append(a)
            else:
                cut = True
            if (s[i] < -eps and s[j] > eps) or (s[i] > eps and s[j] < -eps):
                lo, hi, sl, sh = (a, f[j], s[i], s[j]) if s[i] < 0 else (f[j], a, s[j], s[i])
                g.append(lo + (hi - lo) * (sl / (sl - sh)))
                rim.append(g[-1])
        if len(g) > 2 and not all(abs(float(n @ p) - d) < 1e-8 for p in g):
            out.append((g, tag))
    if not cut:
        return faces
    pts = []
    for p in rim:
        if all(np.abs(p - q).max() > 1e-8 for q in pts):
            pts.append(p)
    if len(pts) > 2:
        c = sum(pts) / len(pts)
        u = np.cross(n, (1, 0, 0) if abs(n[0]) < .8 else (0, 1, 0))
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        out.append((sorted(pts, key=lambda p: math.atan2((p - c) @ w, (p - c) @ u)), None))
    return out


def cube(h):
    x, y, z = h
    p = [np.array((a * x, b * y, c * z), float) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    return [[p[i] for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]


def weld(faces, digits=7):
    vs, ix, fs = [], {}, []
    for f in faces:
        g = []
        for p in f:
            k = tuple(round(float(x), digits) + 0.0 for x in p)
            if k not in ix:
                ix[k] = len(vs)
                vs.append(V(p))
            if ix[k] not in g:
                g.append(ix[k])
        if len(g) > 2:
            fs.append(g)
    return vs, fs


def convex(planes, size=(4, 4, 4)):
    faces = [(f, None) for f in cube(size)]
    for n, d in planes:
        n = np.array(n, float)
        k = np.linalg.norm(n)
        faces = clip(faces, n / k, d / k)
    return weld([f for f, _ in faces])


# ------------------------------------------------------------------ the hull
def crystal_planes(side, top, bottom, el_top=46, el_bot=42, tip=2.7, lean_t=(.14, -.07), lean_b=(-.08, .05)):
    """Quartz habit: six prism faces at unequal distances, three large and three small faces on each end."""
    out = []
    for i, d in enumerate(side):
        a = math.radians(60 * i + 8)
        out.append((V((math.sin(a), 0, math.cos(a))), d))
    for s, el, ends, (lx, lz) in ((1, el_top, top, lean_t), (-1, el_bot, bottom, lean_b)):
        apex = V((lx, s * tip, lz))
        for i, e in enumerate(ends):
            a, r = math.radians(60 * i + 8), math.radians(el)
            n = V((math.sin(a) * math.cos(r), s * math.sin(r), math.cos(a) * math.cos(r)))
            out.append((n, n.dot(apex) + e))
    return out


HULL = crystal_planes((1.22, 1.42, 1.18, 1.36, 1.24, 1.46), (0, .15, .02, .22, 0, .10), (0, .16, .04, .07, 0, .18))
# parallel side crystals: scale, azimuth (0 front, 90 viewer's right), distance from the axis, height, lean
SIDES = [(.40, -38, 1.34, -.92, 3), (.30, 74, 1.42, -1.22, 8), (.24, 15, 1.44, -1.42, 12), (.58, 152, .86, .30, 2),
         (.21, 118, 1.36, -1.62, 17), (.15, -72, 1.38, .42, 5), (.34, -112, 1.34, -1.24, 9), (.12, 62, 1.42, .62, 4)]


def side_matrix(k):
    s, az, r, y, lean = SIDES[k]
    a = math.radians(az)
    o = V((math.sin(a), 0, math.cos(a)))
    m = Matrix.Translation(o * r + V((0, y, 0))) @ Matrix.Rotation(math.radians(lean), 4, V((0, 1, 0)).cross(o))
    return m @ Matrix.Rotation(k * .9, 4, "Y") @ Matrix.Scale(s, 4)


# ------------------------------------------------------------------ booleans
def _ob(vs, fs, name="tmp"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vs], [], fs)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _bool(a, c, op):
    m = a.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver = c, op, "MANIFOLD"
    me = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    a.modifiers.remove(m)
    a.data = me
    return a


def _free(*obs):
    for o in obs:
        bpy.data.objects.remove(o, do_unlink=True)


def _data(ob):
    return [v.co.copy() for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons]


def open_edges(fs):
    c = {}
    for f in fs:
        for a, b in zip(f, f[1:] + f[:1]):
            c[(a, b)] = c.get((a, b), 0) + 1
    return sum(1 for (a, b), n in c.items() if c.get((b, a), 0) != n)


def _step(i, lo, hi, depth, skew=(0, 0), wide=(-3, 3), slope=.35):
    """Cutter that lowers hull face i by `depth` between two slanting lines: a growth step."""
    n, d = HULL[i]
    up = (V((0, 1, 0)) - n * n.y).normalized()
    r = up.cross(n)
    o = n * d - up * (n * d).dot(up)
    q = [(wide[0], lo - skew[0]), (wide[1], lo + skew[0]), (wide[1], hi + skew[1]), (wide[0], hi - skew[1])]
    low = [o + r * x + up * y - n * depth for x, y in q]
    k = slope * depth
    q = [(wide[0] - k, lo - skew[0] - k), (wide[1] + k, lo + skew[0] - k), (wide[1] + k, hi + skew[1] + k), (wide[0] - k, hi - skew[1] + k)]
    top = [o + r * x + up * y + n * .6 for x, y in q]
    return low + top, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _dress(ob, dist):
    """Cleans the edges left by the booleans and cuts a chamfer along every sharp one; marks the chamfers."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for d in (.0012, dist):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.6), verts=bm.verts, edges=bm.edges)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.001)
    mark = bm.faces.layers.int.new("edge")
    # one short edge would clamp the width of every chamfer, so corners with short edges stay sharp
    free = {v for v in bm.verts if min(e.calc_length() for e in v.link_edges) > .052}
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle_signed(0) > math.radians(22) and e.verts[0] in free and e.verts[1] in free]
    res = bmesh.ops.bevel(bm, geom=es, offset=.016, offset_type="OFFSET", segments=1, profile=.5, affect="EDGES",
                          clamp_overlap=True, material=-1)
    for f in res["faces"]:
        f[mark] = 1
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.0002)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    return bm, mark


_cache = {}


def body():
    """(points, faces, kind per face: 0 facet, .5 chamfer) in crystal space."""
    if "body" in _cache:
        return _cache["body"]
    r = random.Random(11)
    ob = _ob(*convex(HULL))
    # the prism tapers towards the top in steps, each face at its own heights
    for i in range(6):
        y, dep = r.uniform(-1.0, -.45), 0
        for _ in range(3):
            dep += r.uniform(.018, .042)
            c = _ob(*_step(i, y, 4, dep, (r.uniform(-.10, .10), 0)))
            _bool(ob, c, "DIFFERENCE")
            _free(c)
            y += r.uniform(.42, .85)
        if i % 2 == 0:      # a lath that did not reach the edge
            x = r.uniform(-.42, .05)
            c = _ob(*_step(i, r.uniform(-.9, -.2), r.uniform(.5, 1.1), dep + .022, (.12, -.15), (x, x + r.uniform(.30, .55))))
            _bool(ob, c, "DIFFERENCE")
            _free(c)
    for i in (6, 8, 10, 7, 12, 14, 16):          # steps on the end faces
        sg = 1 if i < 12 else -1
        lo = r.uniform(-.55, -.15)
        for k in range(2):
            c = _ob(*_step(i, (HULL[i][0] * HULL[i][1]).y * 0 + lo + 1.35 * sg + k * .42, 9 if sg > 0 else lo + 1.35 * sg + k * .42 + .30,
                           .018 + .016 * k, (r.uniform(-.25, .25), r.uniform(-.2, .2))))
            _bool(ob, c, "DIFFERENCE")
            _free(c)
    for k in range(len(SIDES)):
        m = side_matrix(k)
        vs, fs = convex(HULL)
        c = _ob([m @ v for v in vs], fs)
        _bool(ob, c, "UNION")
        _free(c)
    # shell-shaped chips where something hit an edge of the prism: number of the edge, height, size, depth
    for i, y, size, bite in ((5, 1.15, .42, .085), (0, .10, .34, .07), (1, 1.28, .46, .09), (4, .55, .40, .08), (3, 1.05, .30, .07)):
        (n, d), (m, e) = HULL[i], HULL[(i + 1) % 6]
        det = n.x * m.z - n.z * m.x
        edge = V(((d * m.z - e * n.z) / det, 0, (n.x * e - m.x * d) / det))
        o = (edge.normalized() + V((0, .25, 0))).normalized()
        hit = edge.length
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=size)
        bm.transform(Matrix.Translation(V((0, y, 0)) + o * (hit + size - bite)) @ Matrix.Diagonal((1, 1.5, 1, 1)))
        c = _ob([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces])
        bm.free()
        _bool(ob, c, "DIFFERENCE")
        _free(c)
    for dist in (.030, .024, .018, .012, .007, .003, 0):       # the coarsest cleaning that keeps the solid closed
        bm, mark = _dress(ob, dist)
        if all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts):
            break
        bm.free()
    _free(ob)
    bm.verts.index_update()
    out = ([v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], [.5 * f[mark] for f in bm.faces])
    bm.free()
    _cache["body"] = out
    return out


def component(p):
    """Which crystal a surface point belongs to: -1 the body, else the number of a side crystal."""
    for k in range(len(SIDES)):
        if k not in _cache:
            _cache[k] = side_matrix(k).inverted()
        q = _cache[k] @ p
        if abs(max(n.dot(q) - d for n, d in HULL)) * SIDES[k][0] < .012:
            return k
    return -1


# ------------------------------------------------------------------ cells
STRETCH = (1, .96, 1)


def warp(p):
    s = math.sin
    x, y, z = (float(c) for c in p)
    m = min(1, max(0, (s(y * 1.3 + x * .9 + .5) + .5) / 1.1))
    m = m * m * (3 - 2 * m)
    return np.array((.085 * s(y * 2.1 + .3) + .026 * s(z * 5.3 + 2.2),
                     .085 * s(z * 2.6 + 1.7) + .026 * s(x * 4.7 + .4),
                     .085 * s(x * 1.9 + 4.1) + .026 * s(y * 6.1 + 5.0))) * m


def unwarp(g):
    q = np.asarray(g, float) / np.array(STRETCH)
    p = q.copy()
    for _ in range(40):
        p = q - warp(p)
    return p


def solid(vs, fs):
    """True if every edge has exactly two faces and every point one fan of faces."""
    ob = _ob(vs, fs)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    ok = bool(bm.faces) and all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
    bm.free()
    _free(ob)
    return ok


def splinters():
    """(point, half depth) of the small pieces: both tips, tips of the side crystals, corners of the shoulders."""
    out = [(V((.12, 2.40, -.05)), .36), (V((-.07, -2.45, .04)), .34)]
    for k, size in ((0, .24), (6, .22)):
        out.append((side_matrix(k) @ V((.08, 2.2, -.04)), size))
    vs, _ = convex(HULL)
    for az, up, size in ((20, 1, .22), (-95, 1, .20), (-35, -1, .20)):
        o = V((math.sin(math.radians(az)), up * .9, math.cos(math.radians(az))))
        c = max((v for v in vs if .6 < v.y * up < 1.9), key=lambda v: v.dot(o))
        out.append((c * .93, size))
    return out


def seeds():
    """24 seeds (position in g space, weight): 17 large pieces and the splinters. Of 60 throws the one with the smallest largest piece."""
    if "seeds" in _cache:
        return _cache["seeds"]
    rng = np.random.default_rng(29)
    P = rng.uniform((-1.9, -2.7, -1.9), (1.9, 2.7, 1.9), (40000, 3))
    inside = np.zeros(len(P), bool)
    for m in [Matrix()] + [side_matrix(k) for k in range(len(SIDES))]:
        pl = np.array([(*(m.to_3x3() @ n).normalized(), d * m.to_scale().x + (m.to_3x3() @ n).normalized().dot(m.translation)) for n, d in HULL])
        inside |= (P @ pl[:, :3].T < pl[:, 3]).all(1)
    P = P[inside][:7000]
    G = np.array([p + warp(p) for p in P]) * np.array(STRETCH)
    small = splinters()
    big = N_SHARDS - len(small)
    throws = []
    for _ in range(60):
        S = G[rng.choice(len(G), big, replace=False)]
        for _ in range(8):
            own = ((G[:, None] - S[None]) ** 2).sum(2).argmin(1)
            S = np.array([G[own == k].mean(0) for k in range(big)])
        S += rng.normal(0, .06, S.shape)
        out = [(s, float(w)) for s, w in zip(S, rng.uniform(-.03, .03, big))]
        for c, size in small:
            g = (np.array(c, float) + warp(c)) * np.array(STRETCH)
            # weight that puts the wall towards the nearest large piece at the distance `size`
            out.append((g, float(max(2 * size * np.linalg.norm(q - g) - (q - g) @ (q - g) + w for q, w in out[:big]))))
        own = (((G[:, None] - np.array([s for s, _ in out])[None]) ** 2).sum(2) - np.array([w for _, w in out])).argmin(1)
        far = max(np.ptp(P[own == k], axis=0).max() if (own == k).sum() > 3 else 9 for k in range(N_SHARDS))
        throws.append((far, len(throws), out))
    for _, _, out in sorted(throws, key=lambda x: x[:2]):
        _cache["seeds"] = [(np.round(s, 4), round(w, 4)) for s, w in out]
        _cache["cells"] = cells()
        if all(solid(*c) for c in _cache["cells"]):     # walls that meet in almost one point can fold over
            return _cache["seeds"]
    raise RuntimeError("no throw gives 24 closed cells")


def cells(step=.28):
    """Closed solids, one per seed, in crystal space: ([points], [faces]); walls are shared triangle for triangle."""
    sd = seeds()
    raw = []
    for i, (s, w) in enumerate(sd):
        faces = [(f, "box") for f in cube((3.1, 3.1, 3.1))]
        for j, (q, u) in enumerate(sd):
            if j != i:
                n = q - s
                k = np.linalg.norm(n)
                faces = [(f, j if t is None else t) for f, t in clip(faces, n / k, float(q @ q - u - s @ s + w) / 2 / k)]
        raw.append([(f, None if t == "box" else t) for f, t in faces])
    edge, wall = {}, {}

    def key(p):
        return tuple(round(float(x), 6) + 0.0 for x in p)

    def line(a, c):
        k = (key(a), key(c))
        if k[0] > k[1]:
            return line(c, a)[::-1]
        if k not in edge:
            n = max(1, round(float(np.linalg.norm(c - a)) / step))
            edge[k] = [np.array(k[0]) + (np.array(k[1]) - np.array(k[0])) * (t / n) for t in range(n + 1)]
        return edge[k]

    def tess(f):
        loop = []
        for a, c in zip(f, f[1:] + f[:1]):
            if key(a) != key(c):
                loop += line(a, c)[:-1]
        c = sum(loop) / len(loop)
        rad = sum(float(np.linalg.norm(p - c)) for p in loop) / len(loop)
        rings = max(1, min(4, round(rad / step * .8)))
        tris, prev = [], loop
        for k in range(1, rings):
            cur = [p + (c - p) * (k / rings) for p in loop]
            if len(loop) > 9 and k == rings - 1:
                cur = cur[::2]
                # halve the ring: triangles between n and n/2 points
                m = len(cur)
                n = len(prev)
                i = j = 0
                while i < n or j < m:
                    if j >= m or (i < n and (i + 1) / n <= (j + 1) / m + 1e-9):
                        tris.append((prev[i % n], prev[(i + 1) % n], cur[j % m]))
                        i += 1
                    else:
                        tris.append((prev[i % n], cur[(j + 1) % m], cur[j % m]))
                        j += 1
            else:
                n = len(prev)
                for i in range(n):
                    a, e, g, h = prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]
                    tris += [(a, e, g), (a, g, h)]
            prev = cur
        tris += [(prev[i], prev[(i + 1) % len(prev)], c) for i in range(len(prev))]
        return [tuple(unwarp(p) for p in t) for t in tris]
    out = []
    for i, faces in enumerate(raw):
        tris = []
        for f, j in faces:
            if j is not None and j < i and (j, i) in wall:
                tris += [t[::-1] for t in wall[(j, i)]]
                continue
            t = tess(f)
            if j is not None:
                wall[(i, j)] = t
            tris += t
        out.append(weld(tris, 6))
    return out


def shards():
    """[(centre, points, faces, kind per face)], kind: 0 facet, .5 chamfer, 1 fracture. Crystal space."""
    if "shards" in _cache:
        return _cache["shards"]
    vs, fs, kind = body()
    tree = BVHTree.FromPolygons(vs, fs)
    out = []
    seeds()
    for cv, cf in _cache["cells"]:
        ob = _ob(vs, fs)
        c = _ob(cv, cf)
        _bool(ob, c, "INTERSECT")
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
        bm.verts.index_update()
        p, f = [v.co.copy() for v in bm.verts], [tuple(v.index for v in q.verts) for q in bm.faces]
        bm.free()
        _free(ob, c)
        vol, mid = 0, V()
        for t in f:
            a, b_, d = (p[k] for k in t)
            x = a.dot(b_.cross(d)) / 6
            vol += x
            mid += (a + b_ + d) * x / 4
        k = []
        for t in f:
            _, n, q, dist = tree.find_nearest(sum((p[j] for j in t), V()) / 3)
            own = (p[t[1]] - p[t[0]]).cross(p[t[2]] - p[t[0]]).normalized()
            k.append(kind[q] if dist < 4e-4 or dist < 4e-3 and own.dot(n) > .97 else 1)
        out.append((mid / vol, p, f, k, vol))
    # a sliver of the skin can be taken for a wall: a real wall always has the neighbour's face on it
    trees = [BVHTree.FromPolygons(s[1], s[2]) for s in out]
    for i, (_, p, f, k, _) in enumerate(out):
        for j, t in enumerate(f):
            m = sum((p[x] for x in t), V()) / 3
            _, _, q, dist = tree.find_nearest(m)
            if k[j] == 1 and dist < .03 and all((trees[o].find_nearest(m, 1e-3)[0] is None) for o in range(len(out)) if o != i):
                k[j] = kind[q]
    _cache["shards"] = out
    return out


# ------------------------------------------------------------------ pieces for geo.Build
def _tag(piece, rest, seed, shard=None, comp=False):
    piece.update(rest=rest, seed=seed, shard=shard, comp=comp)
    piece["rnd"] = (seed * .37) % 1
    return piece


def add_body(b):
    vs, fs, kind = body()
    inv = BODY.inverted()
    with b.expose(0):
        p = b.add([inv @ v for v in vs], fs, "crystal", smooth=20)
    if len(p["f"]) == len(kind):
        p["edge"] = kind
    return _tag(p, BODY @ b.matrix.inverted(), 0, comp=True)


def add_shard(b, i):
    """Shard i around its own centre, axes as in the assembled crystal."""
    c, vs, fs, kind, _ = shards()[i]
    with b.expose(0):
        p = b.add([AXES.inverted() @ (v - c) for v in vs], fs, "crystal", smooth=24)
    if len(p["f"]) == len(kind):
        p["edge"] = kind
    rad = max((v - c).length for v in vs)
    return _tag(p, Matrix.Translation(c) @ AXES, 0, (*c, rad * .85), comp=True)


def grow(b, at, towards, L, r=.19, seed=1, dull=False):
    """One crystal of length L that stands on the point `at` and points along `towards`. 30 triangles, from 0.75 m on 100."""
    rng = random.Random(f"grow{seed}")
    pl = crystal_planes([r * L * rng.uniform(.78, 1.12) for _ in range(6)], [rng.uniform(0, .10) * r * L * (i % 2) for i in range(6)],
                        [0] * 6, el_top=rng.uniform(33, 42), tip=L, lean_t=(rng.uniform(-.3, .3) * r * L, rng.uniform(-.3, .3) * r * L))[:12]
    vs, fs = convex(pl + [(V((0, -1, 0)), .02 * L)], (L, L * 1.2, L))
    fs = [f for f in fs if not all(vs[i].y < -.015 * L for i in f)]
    m = aim(at, V(at) + V(towards), up=(rng.uniform(-1, 1), rng.uniform(-1, 1), .3))
    loc = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # crystal axes -> piece frame (+Z along)
    with b.at(m @ loc), b.expose(0):
        p = b.add(vs, fs, "crystal", bevel=.007 if L > .75 else 0, angle=20, smooth=14)
        rest = Matrix.Translation((0, 2.7, 0)) @ Matrix.Scale(3.7 / L, 4) @ Matrix.Translation((0, -L, 0)) @ b.matrix.inverted()
    p["edge"] = [.5 * e for e in p["edge"]]
    return _tag(p, rest, seed + (100 if dull else 0))


# ------------------------------------------------------------------ finishing: two surfaces in one mesh
def finish(ob, b, others=(), dist=.45, shade=None):
    """Occlusion, vertex channels of the crystal shader, materials `machine` and `aether_core`.

    Crystal faces: CUSTOM0.xyz place in crystal space (small crystals are scaled to the size of the body),
    .w number of the crystal (0 body, 100 + n burnt out), UV + UV2 = centre and radius of a shard, COLOR.g .5 chamfer, 1 fracture.
    shade(x, y, z): factor on the occlusion of machine faces (soot).
    """
    me = ob.data
    SH.bake_ao(ob, others, dist=dist, lift=.004)
    n = len(me.loops)
    vi = np.empty(n, "i")
    me.loops.foreach_get("vertex_index", vi)
    pid = np.empty(len(me.polygons), "i")
    me.attributes["piece"].data.foreach_get("value", pid)
    cnt = np.array([p.loop_total for p in me.polygons])
    lp = np.repeat(pid, cnt)
    co = np.empty(len(me.vertices) * 3, "f")
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(float)
    mid = np.array([p.center[:] for p in me.polygons], float)
    uv = {k: np.empty(n * 2, "f") for k in ("UVMap", "UV2", "UV3", "UV4")}
    for k, a in uv.items():
        me.uv_layers[k].data.foreach_get("uv", a)
    uv = {k: a.reshape(-1, 2) for k, a in uv.items()}
    glass = np.zeros(len(me.polygons), bool)
    for k, p in enumerate(b.pieces):
        if "rest" not in p:
            continue
        faces = np.nonzero(pid == k)[0]
        glass[faces] = True
        loops = np.nonzero(lp == k)[0]
        M = np.array(p["rest"])
        q = co[vi[loops]] @ M[:3, :3].T + M[:3, 3]
        w = np.full(len(loops), float(p["seed"]))
        if p["comp"]:               # faces of the side crystals live in their own space
            fm = mid[faces] @ M[:3, :3].T + M[:3, 3]
            of = {f: component(V(c)) for f, c in zip(faces, fm)}
            pf = np.repeat(np.arange(len(me.polygons)), cnt)[loops]
            comp = np.array([of[f] for f in pf])
            for s in set(comp) - {-1}:
                I = np.array(side_matrix(s).inverted())
                sel = comp == s
                q[sel] = q[sel] @ I[:3, :3].T + I[:3, 3]
                w[sel] = 40 + s
        c = p["shard"] or (0, 0, 0, 0)
        uv["UVMap"][loops] = (c[0], 1 - c[1])
        uv["UV2"][loops] = (c[2], 1 - c[3])
        uv["UV3"][loops] = np.stack([q[:, 0], 1 - q[:, 1]], 1)
        uv["UV4"][loops] = np.stack([q[:, 2], 1 - w], 1)
    for k, a in uv.items():
        me.uv_layers[k].data.foreach_set("uv", a.astype("f").ravel())
    if shade:
        ca = me.color_attributes["surf"]
        col = np.empty(n * 4, "f")
        ca.data.foreach_get("color", col)
        col = col.reshape(-1, 4)
        gl = np.repeat(glass, cnt)
        f = np.array([shade(*c) for c in co])
        col[:, 0] = np.where(gl, col[:, 0], col[:, 0] * f[vi])
        ca.data.foreach_set("color", col.ravel())
    me.materials.clear()
    names = (["machine"] if not glass.all() else []) + (["aether_core"] if glass.any() else [])
    for nm in names:
        me.materials.append(bpy.data.materials.get(nm) or bpy.data.materials.new(nm))
    me.polygons.foreach_set("material_index", (glass & (len(names) > 1)).astype("i"))
    for nm in ("plate", "psize", "hid", "piece"):
        if nm in me.attributes:
            me.attributes.remove(me.attributes[nm])


# ------------------------------------------------------------------ tables of the shader
def veins():
    """Cracks filled with light inside the crystal: list of (start, end, strength). Few and long, or they look like a web."""
    r = random.Random(5)
    out = []
    for k in range(2):
        a0, tw = k * 2.7 + .9, (1.5, -1.1)[k]
        pts = []
        for i in range(5):
            y = (-2.35, -1.55)[k] + (4.2, 3.3)[k] * i / 4
            rad = (.10 + .62 * math.sin(math.pi * i / 4) ** .8) * r.uniform(.75, 1.2)
            pts.append(V((rad * math.cos(a0 + tw * i / 2), y + r.uniform(-.2, .2), rad * math.sin(a0 + tw * i / 2))))
        out += [(p, q, 1.0 - .15 * i) for i, (p, q) in enumerate(zip(pts, pts[1:]))]
        for i in (1, 3):            # branches run out to the skin
            p = pts[i]
            o = V((p.x, 0, p.z)).normalized()
            o = (o + V((r.uniform(-.6, .6), r.uniform(.3, 1.2), r.uniform(-.6, .6)))).normalized()
            out.append((p, p + o * r.uniform(.7, 1.1), .5))
    return out


def fractures():
    """Healed fractures, few and strong: (normal, distance, centre, radius)."""
    r = random.Random(3)
    out = []
    for y, rad, tilt in ((1.25, .95, .75), (.35, 1.15, -.55), (-.65, 1.05, .45), (-1.55, .85, -.8)):
        a = r.uniform(0, TAU)
        n = V((math.cos(a), tilt, math.sin(a))).normalized()
        c = V((r.uniform(-.45, .45), y, r.uniform(-.45, .45)))
        out.append((n, n.dot(c), c, rad))
    return out


def tables():
    def v4(rows):
        return ",\n".join("\tvec4(%.4f, %.4f, %.4f, %.4f)" % tuple(x) for x in rows)
    ve, fr = veins(), fractures()
    t = ["// Generated by blender/enemies/aethercrystal.py (tables). Crystal space: metres, y up, origin in the middle."]
    for nm, rows in (("HULL", [(*n, d) for n, d in HULL]), ("CELL", [(*s, w) for s, w in seeds()]),
                     ("VEIN_A", [(*a, s) for a, _, s in ve]), ("VEIN_B", [(*c, 0) for _, c, _ in ve]),
                     ("FRACTURE", [(*n, d) for n, d, _, _ in fr]), ("FRACTURE_AT", [(*c, r) for _, _, c, r in fr])):
        t.append(f"const int {nm}_COUNT = {len(rows)};\nconst vec4 {nm}[{len(rows)}] = {{\n{v4(rows)}\n}};")
    t.append("const vec3 CELL_STRETCH = vec3(%.3f, %.3f, %.3f);" % tuple(STRETCH))
    p = os.path.join(SH.GAME, "shaders", "aether_core_data.gdshaderinc")
    open(p, "w").write("\n".join(t) + "\n")
