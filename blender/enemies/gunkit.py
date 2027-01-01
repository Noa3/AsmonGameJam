"""What siege cannon (siegegun.py) and catwalk turret (vulture.py) share: cast sculpture from a distance field, timber, feathers,
surfaces to hang things on, torn tubes, and the export of several skinned parts on one rig.

Cheap surfaces (solid, sheet, bar, pipe, cloth) come from soldiers.py, mechanics and chains from rigkit.py, scars and signs
from hammer.py, the distance field from blender/creatures/sculpt.py.
"""
import math
import os
import sys
from dataclasses import replace

import numpy as np
from mathutils import Vector as V

from aegis import assets as AS
from aegis.geo import Build, R, T, aim, lerp, net
from hammer import finish, rng
from rigkit import blend, turn_z
from soldiers import oval, put, sheet, solid

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "creatures"))
from sculpt import Field, capsule, ellipsoid, surface_nets  # noqa: E402

TAU = math.tau


# ------------------------------------------------------------------ turned bodies
def yturn(b, x, z, rows, n, mat, **k):
    """Turned body about a line along Y through (x, z); rows = (y, radius)."""
    with b.at(T(x, 0, z) @ R("X", 90)):
        return turn_z(b, [(-y, r) for y, r in rows], n, mat, **k)


def xturn(b, y, z, rows, n, mat, **k):
    """Turned body about a line along X through (y, z); rows = (x, radius)."""
    with b.at(T(0, y, z) @ R("Y", 90)):
        return turn_z(b, rows, n, mat, **k)


def torus(b, m, r, t, n, k, mat, squash=1.0, **kw):
    """Ring about local Z: radius r, thickness t, n segments with k corners."""
    with b.at(m):
        rows = [[V(((r + t * math.cos(TAU * j / k)) * math.cos(TAU * i / n), (r + t * math.cos(TAU * j / k)) * math.sin(TAU * i / n), t * squash * math.sin(TAU * j / k))) for j in range(k)] for i in range(n + 1)]
        return solid(b, rows, mat, **{"smooth": 60, **kw})


def gear(b, q, m, r, h, teeth, mat="gun", tooth=.030, top=True):
    """Toothed disc about local Z from z = 0 to h; r = root of the teeth."""
    with b.at(m):
        if q.lo:
            turn_z(b, [(0, r + tooth * .5), (h, r + tooth * .5), (h, r * .5)], 10, mat)
            return
        turn_z(b, [(0, r), (h, r), (h, r * .55)] if top else [(0, r), (h, r)], max(12, teeth), mat)
        for i in range(teeth):
            a = TAU * i / teeth
            c, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            w = math.pi * r / teeth * .62
            v = [c * (r - .004) - s * w, c * (r + tooth) - s * w * .6, c * (r + tooth) + s * w * .6, c * (r - .004) + s * w]
            v += [p + V((0, 0, h)) for p in v]
            put(b, v, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [4, 5, 6, 7]], mat, [0, 1, 0, 0], smooth=10)


# ------------------------------------------------------------------ timber and plates from a side view
def inset(poly, d):
    """Moves every edge of a counter-clockwise 2D outline inwards by d."""
    n, out = len(poly), []
    for i in range(n):
        p, a, c = V(poly[i]), V(poly[i - 1]), V(poly[(i + 1) % n])
        e, f = (p - a).normalized(), (c - p).normalized()
        k = V((-e.y, e.x)) + V((-f.y, f.x))
        out.append(p + k * (d / max(.35, 1 + e.dot(f))))
    return out


def board(b, outline, x0, x1, mat="oak", ch=.014, both=False, **k):
    """Plank or plate cut along a side view: outline = (y, z), from x0 (inside) to x1 (outside), chamfered outside."""
    o = [V(p) for p in outline]
    if sum(p.x * c.y - c.x * p.y for p, c in zip(o, o[1:] + o[:1])) < 0:
        o.reverse()
    s = 1 if x1 > x0 else -1
    i = inset(o, ch)
    rings = [(x0, o), (x1 - s * ch, o), (x1, i)]
    if both:
        rings = [(x0, i), (x0 + s * ch, o)] + rings[1:]
    return solid(b, [[V((x, p.x, p.y)) for p in r] for x, r in rings], mat, caps=(True, True), bright=(0, 2) if both else (1,), smooth=12, **k)


def beam(b, p, e, w, h, mat="oak", up=(0, 0, 1), ch=.012, caps=(True, True), taper=1.0, **k):
    """Squared timber with chamfered corners from p to e, w wide and h high; ch = 0: plain, 12 triangles."""
    with b.at(aim(p, e, up=up)):
        L = (V(e) - V(p)).length
        if not ch:
            return solid(b, [[V((x * w / 2 * s, y * h / 2 * s, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, s in ((0, 1), (L, taper))], mat, caps=caps, smooth=10, **k)
        rings = []
        for z, s in ((0, 1), (L, taper)):
            x, y = w / 2 * s, h / 2 * s
            rings.append([V((u, v, z)) for u, v in ((-x + ch, -y), (x - ch, -y), (x, -y + ch), (x, y - ch), (x - ch, y), (-x + ch, y), (-x, y - ch), (-x, -y + ch))])
        return solid(b, rings, mat, caps=caps, bcols=(1, 3, 5, 7), smooth=10, **k)


def splinters(b, p, d, r, L, seed, n=4, mat="wood"):
    """Broken end of a timber at p in direction d: long uneven spikes of pale wood."""
    g = rng("splinter", seed)
    with b.at(aim(p, V(p) + V(d))):
        for i in range(n):
            a = TAU * (i + g.uniform(-.2, .2)) / n
            c = V((math.cos(a), math.sin(a), 0)) * r * .45
            l, w = L * g.uniform(.45, 1), r * g.uniform(.45, .7)
            ring = [c + V((math.cos(t), math.sin(t), 0)) * w for t in (a, a + 2.1, a + 4.2)]
            pc = solid(b, [ring, [c * 1.5 + V((0, 0, l))] * 3], mat, smooth=5)
            pc["edge"] = [1] * len(pc["f"])


def tuft(b, p, d, L, w, h, up=(0, 0, 1), mat="bronze", bend=.0, tip=1, fat=.45, lying=False):
    """Cast lock of bristles or a flame of relief: flat body, sharp tip. 16 triangles, 6 when it lies on a surface."""
    with b.at(aim(p, V(p) + V(d), up=up)):
        rings = []
        for t, k in ((0, .62), (fat, 1.0), (1, .03)):
            o = V((0, bend * t * t * L, L * t))
            rings.append([o + V((-w / 2 * k, 0, 0)), o + V((0, -h * .25 * k, 0)), o + V((w / 2 * k, 0, 0)), o + V((0, h * k, 0))])
        if lying:
            rows = [[r[0], r[3], r[2]] for r in rings[:2]] + [[V((0, bend * L, L))] * 3]
            pc = sheet(b, rows, mat, (0, -L, L / 2), walls="", smooth=70, bright=(1,) if tip else ())
            pc["dirt"] = ([.45, .8, .45, .85, 1, .85] + [1.0] * len(pc["v"]))[:len(pc["v"])]
            return pc
        return solid(b, rings, mat, bright=(1,) if tip else (), smooth=28)


def feather(b, q, m, L, w, mat="gun", crown=.014, bow=.03, t=.007, notch=0.0, back="dark", bright=(), walls=""):
    """Long plate like a flight feather: local +Y = direction, +Z = outside. Ridge in the middle, rounded point."""
    with b.at(m):
        prof = ((0, .66), (.38, 1.0), (.84, .80), (1.0, .10)) if not q.lo else ((0, .7), (.72, 1.0), (1.0, .12))
        rows = []
        for v, k in prof:
            z = -bow * (v - .35) ** 2 * 2.2
            rows.append([V((x * w / 2 * k, v * L - (notch * abs(x) if v > .9 else 0), z + (crown * k if x == 0 else 0))) for x in (-1, 0, 1)])
        return sheet(b, rows, mat, (0, L * .5, -5), t=t, walls=walls if not q.lo else "", back=back, smooth=18, bright=bright)


# ------------------------------------------------------------------ places on a plate
class Face:
    """Bent plate from a net of points; gives points, normals and frames on it. out = a direction that leaves the plate."""

    def __init__(self, rows, out):
        self.rows, self.f, self.out = [[V(p) for p in r] for r in rows], net(rows), V(out)

    def at(self, u, v, off=0.0):
        e = .01
        p = self.f(u, v)
        n = (self.f(min(1, u + e), v) - self.f(max(0, u - e), v)).cross(self.f(u, min(1, v + e)) - self.f(u, max(0, v - e))).normalized()
        n = n if n.dot(self.out) > 0 else -n
        return p + n * off, n

    def frame(self, u, v, off=0.0, up=(0, 0, 1)):
        p, n = self.at(u, v, off)
        return aim(p, p + n, up=up)


def stud(b, m, r, mat="steel", n=5):
    """Domed rivet of n triangles, shaded round."""
    with b.at(m):
        b.lathe([(r, 0), (0, r * .62)], segs=n, mat=mat, caps=(False, False), smooth=75)


def crack(b, pts, nrm, w=.016, mat="dark"):
    """Drying crack or seam: one dark, pointed strip on a surface."""
    P, N = [V(p) for p in pts], V(nrm).normalized()
    s = [N.cross(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() * w * (.5 if 0 < i < len(P) - 1 else .04) for i in range(len(P))]
    return sheet(b, [[p + N * .002 - o, p + N * .002 + o] for p, o in zip(P, s)], mat, P[0] - N, walls="", smooth=10)


def patina(pc, n, rows, seed=1, lo=.30):
    """Verdigris in the recesses of a turned body: rows = (y, radius) as given to yturn, n = corners."""
    g = rng("patina", seed)
    out = []
    for j, (y, r) in enumerate(rows):
        deep = any(abs(rows[k][0] - y) < .05 and rows[k][1] - r > .015 for k in (j - 1, j + 1) if 0 <= k < len(rows))
        low = [.5 - .5 * math.cos(TAU * (i + .5) / n) for i in range(n)]                       # 0 on top, 1 below (angle 0 = up in yturn)
        out += [(g.uniform(lo, lo + .12) if deep else 1) * (1 - .12 * k) for k in low]
    pc["dirt"] = (out + [1.0] * len(pc["v"]))[:len(pc["v"])]
    return pc


# ------------------------------------------------------------------ cast sculpture
def cast(b, field, lo, hi, h, faces, mat, paint=None, smooth=62, rub=.034, keep=.62):
    """Skin of a distance field, symmetrical in X, reduced to `faces` triangles. Convex ridges get worn edges.

    paint(point) -> material or None."""
    import bpy
    P, F = surface_nets(field, lo, hi, h)
    me = bpy.data.meshes.new("cast")
    me.from_pydata(P.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("cast", me)
    bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio, d.use_symmetry, d.symmetry_axis = min(1, faces / (2 * len(F))), True, "X"
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = np.array([v.co[:] for v in ev.vertices])
    fs = [list(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(ob)
    N = np.array([np.cross(vs[f[1]] - vs[f[0]], vs[f[2]] - vs[f[0]]) for f in fs])
    C = np.array([vs[f].mean(0) for f in fs])
    G = field.grad(C)
    if (N * G).sum() < 0:
        fs = [f[::-1] for f in fs]
    deep = field(C - G * rub)                                   # flat metal: -rub, a ridge stays closer to the surface
    ms = [(paint and paint(c)) or mat for c in C]
    pc = put(b, [V(p) for p in vs], fs, ms, [int(x > -rub * keep) for x in deep], smooth)
    hollow = np.clip((field(vs - field.grad(vs) * rub) + rub) / rub, -1, 0)                 # 0 flat or ridge, below: recess with verdigris
    if len(pc["v"]) == len(vs):
        pc["dirt"] = [float(x) for x in np.clip(1 + 2.6 * hollow, .22, 1)]
    return pc


def skin_point(field, p):
    """Nearest point of a distance field to p and the normal there."""
    q = np.array([tuple(p)], float)
    for _ in range(6):
        q = q - field(q)[:, None] * field.grad(q)
    return V(q[0]), V(field.grad(q)[0])


# ------------------------------------------------------------------ burst tubes
def burst(b, r0, r1, L, n, seed, mat="gun", inner="dark", curl=1.0, t=.012, hot=True, rows=4):
    """Ring of torn tongues about local Z: starts at z = 0 with radius r0 and peels outwards."""
    g = rng("burst", seed)
    a = 0.0
    cuts = [g.uniform(.6, 1.4) for _ in range(n)]
    tot = sum(cuts)
    for i, c in enumerate(cuts):
        w = TAU * c / tot
        l, k = L * g.uniform(.55, 1.1), curl * g.uniform(.55, 1.25)
        net_ = []
        for j in range(rows):
            v = j / (rows - 1)
            th = k * v * 1.25
            r = r0 + (r1 - r0) * v + l * (1 - math.cos(th)) * .62
            z = l * math.sin(th) / max(k * 1.25, .2) * .9
            sp = w * (.5 - .36 * v ** 1.6)
            tw = g.uniform(-.06, .06) * v
            net_.append([V((r * math.cos(a + w / 2 + s * sp + tw), r * math.sin(a + w / 2 + s * sp + tw), z + (l * .10 * (1 - abs(s)) * v))) for s in (-1, 0, 1)])
        sheet(b, net_, mat, (0, 0, L * .3), t=t, walls="LRB", back=inner, smooth=35, bright=(rows - 2,))
        a += w


# ------------------------------------------------------------------ export
def delivered(assets):
    """For Asset(custom=...): a.parts on one rig with soot, dirt, blended weights; <part>_broken is not seen by the others."""
    def go(name, rig):
        a = assets()[name]
        by = {}
        for n, fn in a.parts.items():
            b = Build(n)
            fn(b)
            by[n] = (b, b.to_object())
            count = {}
            for p in b.pieces:
                count[p["bone"]] = count.get(p["bone"], 0) + sum(len(f) - 2 for f in p["f"])
            print("PART %-16s %6d tris" % (n, b.tris()), count)
        common = [x for n, (b, _) in by.items() if not n.endswith("_broken") for x in b.__dict__.get("soots", ())]
        for n, (b, ob) in by.items():
            stem = n.removesuffix("_broken")
            own = b.__dict__.get("soots", []) if n != stem else []
            finish(ob, b, a, [o for m, (_, o) in by.items() if not m.endswith("_broken") and m != stem], common + own)
        for n, (b, ob) in by.items():
            AS.skin(ob, replace(a, soft=None), rig, f"{name}/{n}")
            blend(ob, b)
        for n, (b, ob) in by.items():
            buried(ob, [o for m, (_, o) in by.items() if m != n and not m.endswith("_broken")] if not n.endswith("_broken") else [])
        return [o for _, o in by.values()]
    return go


def buried(ob, others=(), reach=1.6):
    """Drops faces that are covered by other faces of the SAME bone, so nothing opens when the gun turns, tips or recoils."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    rays = [V((math.sqrt(k) * math.cos(i * 2.399963), math.sqrt(k) * math.sin(i * 2.399963), math.sqrt(1 - k))) for i, k in enumerate((j + .5) / 48 for j in range(48))]

    def groups(o):
        names = {g.index: g.name for g in o.vertex_groups}
        bone = [max(v.groups, key=lambda g: g.weight).group if v.groups else -1 for v in o.data.vertices]
        by = {}
        for p in o.data.polygons:
            by.setdefault(names.get(bone[p.vertices[0]]), []).append(p.index)
        return by
    mine, rest = groups(ob), [(o, groups(o)) for o in others]
    drop = []
    for name, faces in mine.items():
        vs, fs = [], []
        for o, by in [(ob, mine)] + rest:
            k = len(vs)
            if name in by:
                vs += [v.co.copy() for v in o.data.vertices]
                fs += [[k + i for i in o.data.polygons[f].vertices] for f in by[name]]
        tree = BVHTree.FromPolygons(vs, fs)
        for f in faces:
            p = ob.data.polygons[f]
            n, c = p.normal.copy(), p.center.copy()
            if n.length < .5:
                continue
            t = n.orthogonal().normalized()
            u = n.cross(t)
            dirs = [t * r.x + u * r.y + n * r.z for r in rays]
            if not any(tree.ray_cast(o + n * .0015, d, reach)[0] is None for o in [c] + [ob.data.vertices[i].co.lerp(c, .12) for i in p.vertices] for d in dirs):
                drop.append(f)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    n = sum(len(bm.faces[i].verts) - 2 for i in drop)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in drop], context="FACES_ONLY")
    bm.to_mesh(ob.data)
    bm.free()
    print("BURIED", ob.name, n, "triangles dropped, left", sum(len(p.vertices) - 2 for p in ob.data.polygons))


__all__ = ["Face", "Field", "beam", "board", "burst", "capsule", "cast", "crack", "delivered", "ellipsoid", "feather", "gear", "inset", "lerp", "oval", "patina", "skin_point", "splinters", "stud", "torus", "tuft", "xturn", "yturn"]
