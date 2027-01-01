"""What steam lancer (grunt.py) and wasp drone (drone.py) share: a detail switch, small mechanical shapes, a pose helper and
the export of several skinned parts with blended weights, soot, a stance in the node transforms and a second surface.

The cheap surfaces themselves (solid, sheet, bar, pipe, cloth ...) come from soldiers.py.
"""
import math
from dataclasses import replace

from mathutils import Matrix, Vector as V

from aegis import assets as AS
from aegis.geo import Build, R, T, aim, bezier, lerp
from soldiers import bar, finish, oval, pipe, sheet, solid, stick, weigh

TAU = math.tau


class Detail:
    """q.n(near, far) picks the amount of detail, q.lo is read by the helpers of soldiers.py."""

    def __init__(self, lo=False):
        self.lo = lo

    def n(self, hi, lo):
        return lo if self.lo else hi


# ------------------------------------------------------------------ shapes
def turn_z(b, rows, n, mat, **k):
    """Turned body about local Z from (z, radius), bottom to top."""
    return solid(b, [oval(n, z, r, r) for z, r in rows], mat, **k)


def ram(b, q, p, e, r, split=.56, body="gun", n=6, rod="steel"):
    """Hydraulic ram: barrel with a brass gland, bright rod, an eye at both ends."""
    L = (V(e) - V(p)).length
    s = L * split
    with b.at(aim(p, e)):
        if q.lo:
            turn_z(b, [(0, r), (s, r), (s, r * .6), (L, r * .6)], 4, body, mats=[body, body, rod])
            return
        turn_z(b, [(0, r), (s - r * 1.1, r), (s - r * 1.0, r * 1.24), (s, r * 1.24), (s + .002, r * .58), (L, r * .58)], n, body,
               mats=[body, "brass", "brass", "brass", rod], bright=(1, 2))


def wheel(b, q, r, w, spokes=6, mat="gun", tyre="steel", crank=0.0):
    """Spoked driving wheel, flat on local XY, face towards +Z, with counterweight and crank pin at angle `crank`."""
    n = q.n(15, 8)
    solid(b, [oval(n, z, k, k) for z, k in ((-w / 2, r * .80), (-w / 2, r), (w / 2, r), (w / 2, r * .90), (w * .22, r * .80), (-w / 2, r * .80))], mat,
          mats=[mat, tyre, tyre, mat, mat], bright=(1, 2), smooth=35)
    if q.lo:
        b.add([V((r * .82 * math.cos(TAU * k / 6), r * .82 * math.sin(TAU * k / 6), 0)) for k in range(6)], [list(range(6))], "dark")
        return
    for i in range(spokes):
        a = TAU * i / spokes + crank
        d, e = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        solid(b, [[d * k + e * (x * h) + V((0, 0, z * w * .30)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, h in ((r * .18, r * .085), (r * .84, r * .055))], mat, smooth=10, bcols=(2,))
    turn_z(b, [(-w / 2, r * .26), (w * .55, r * .26), (w * .68, r * .18), (w * .68, r * .02)], 8, mat, mats=[mat, "brass", "brass"])
    a0, a1 = crank + math.pi - .62, crank + math.pi + .62                 # counterweight
    sheet(b, [[V((k * math.cos(lerp(a0, a1, t)), k * math.sin(lerp(a0, a1, t)), w * .36)) for t in (0, .25, .5, .75, 1)] for k in (r * .86, r * .50)], mat, (0, 0, -1), t=.008, walls="B", smooth=30)


def conrod(b, p, e, nrm, w, d, mat="steel"):
    """Coupling rod with two brass bearings between the pins p and e; nrm = its outer face."""
    p, e, nrm = V(p), V(e), V(nrm).normalized()
    c = (e - p).normalized()
    m = [p + c * w * .9, p.lerp(e, .5), e - c * w * .9]
    bar(b, [x + nrm * d for x in m], lambda i: nrm, w, d, mat, bright=(0, 1, 2), smooth=15)
    bar(b, [x + nrm * (d + .001) for x in (m[0] + c * .02, m[2] - c * .02)], lambda i: nrm, w * .38, .001, "dark", bright=())       # milled groove
    for x in (p, e):
        with b.at(aim(x, x + nrm)):
            turn_z(b, [(-d * .2, w * .92), (d * 1.35, w * .92), (d * 1.55, w * .70), (d * 1.55, w * .40), (d * 2.0, w * .34), (d * 2.0, .001)], 8, "brass", mats=["brass", "brass", "brass", "gun", "gun"], bright=(1,))


def spokeless_hub(b, q, m, r, z0, z1, ring="brass", mat="dark", n=9):
    """Axle drum along local Z with a stepped face at z1."""
    with b.at(m):
        rows = [(z0, r), (z1 - r * .12, r), (z1, r * .84), (z1, r * .52), (z1 - r * .12, r * .46), (z1 - r * .12, .001)]
        turn_z(b, rows if not q.lo else [rows[0], rows[1], (z1, .001)], q.n(n, 6), mat, mats=[mat, "gun", ring, mat, "gun"] if not q.lo else [mat, ring], bright=(1,), smooth=32)


def chain(b, pts, w=.016, step=.042, mat="steel", sag=3):
    """Hanging chain: flat links that turn by 90 degrees from one to the next."""
    P = bezier(pts, 8)
    dist, acc, k, side = 0.0, 0.0, 0, V((1, 0, 0))
    for a, c in zip(P, P[1:]):
        d = (c - a).length
        t = (c - a).normalized()
        while acc <= dist + d:
            p = a.lerp(c, (acc - dist) / d)
            side = (side - t * side.dot(t)).normalized()
            x, y = (side, t.cross(side)) if k % 2 else (t.cross(side), side)
            rings = []
            for s, g, h in ((-.68, .45, .5), (0, 1, .42), (.68, .45, .5)):
                c0 = p + t * step * s
                rings.append([c0 + x * w * g, c0 + y * w * h, c0 - x * w * g, c0 - y * w * h])
            solid(b, rings, mat, bright=(0,) if k % 3 else (), smooth=20)
            acc += step
            k += 1
        dist += d


def gash(b, pts, place, w, lips="steel", groove="dark", n=5):
    """Claw mark: torn lips beside a dark groove. place(x, y) -> (point, normal); pts = two ends and a middle."""
    rows = []
    P = [V((*p, 0)) for p in pts]
    for j in range(n + 1):
        t = j / n
        c = P[0].lerp(P[1], t).lerp(P[1].lerp(P[2], t), t)
        d = (P[1].lerp(P[2], t) - P[0].lerp(P[1], t)).normalized()
        o = V((-d.y, d.x, 0))
        k = w * math.sin(math.pi * (.08 + .86 * t)) * (1 + .25 * math.sin(j * 2.7)) + .0006
        row = []
        for s, h in ((-2.0, .001), (-1, .0065), (0, .0015), (1, .0065), (2.0, .001)):
            q, nr = place(*(c + o * s * k).xy)
            row.append(V(q) + V(nr) * h)
        rows.append(row)
    c, nr = place(*P[1].xy)
    for cols, m in (((0, 1), lips), ((1, 2, 3), groove), ((3, 4), lips)):
        sheet(b, [[r[i] for i in cols] for r in rows], m, V(c) - V(nr), walls="", bright=range(n), smooth=10)


# ------------------------------------------------------------------ pose and export
class Pose:
    """Deformation matrix of every bone in model space, built from parent to child."""

    def __init__(self, bones):
        self.B, self.D, self.say = bones, {"root": Matrix.Identity(4)}, []

    def about(self, bone, x=0, y=0, z=0, shift=(0, 0, 0)):
        h = V(self.B[bone][0])
        self.D[bone] = T(*shift) @ self.D[self.B[bone][2]] @ T(*h) @ R("Z", z) @ R("Y", y) @ R("X", x) @ T(*-h)

    def fill(self):
        for n, row in self.B.items():
            if n not in self.D:
                self.D[n] = self.D[row[2]]
        return self.D


def film(ob, b, name="membrane"):
    """Pieces marked with piece["film"] get the second surface of the mesh."""
    import bpy
    o, mine = 0, []
    for p in b.pieces:
        if p.get("film"):
            mine.append((o, o + len(p["v"])))
        o += len(p["v"])
    if not mine:
        return
    ob.data.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
    for f in ob.data.polygons:
        if any(a <= f.vertices[0] < c for a, c in mine):
            f.material_index = 1


def blend(ob, b):
    o = 0
    for p in b.pieces:
        for i, ws in enumerate(p.get("w", ())):
            tot = sum(ws.values())
            for g in ob.vertex_groups:
                g.remove([o + i])
            for bone, w in ws.items():
                if w / tot > .004:
                    (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([o + i], w / tot, "REPLACE")
        o += len(p["v"])


def slim(obs, moving=()):
    """Drops faces that nobody can see: every ray from them ends on the same part within 0.7 m, in the bind pose and in the stance.

    Faces on the bones `moving` stay, they come out when the part slides or opens."""
    import bmesh
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    rays = [V((math.sqrt(k) * math.cos(i * 2.399963), math.sqrt(k) * math.sin(i * 2.399963), math.sqrt(1 - k))) for i, k in enumerate((j + .5) / 64 for j in range(64))]
    for ob in obs:
        keep = {ob.vertex_groups[n].index for n in moving if n in ob.vertex_groups}
        polys = [tuple(p.vertices) for p in ob.data.polygons]
        seen = [any(g.group in keep for g in ob.data.vertices[f[0]].groups) for f in polys]
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        for src in (ob.data, ev):
            co = [v.co.copy() for v in src.vertices]
            tree = BVHTree.FromPolygons(co, polys)
            for i, f in enumerate(polys):
                if seen[i]:
                    continue
                c = sum((co[j] for j in f), V()) / len(f)
                n = sum(((co[f[j]] - co[f[0]]).cross(co[f[j + 1]] - co[f[0]]) for j in range(1, len(f) - 1)), V())
                if n.length < 1e-12:
                    continue
                n.normalize()
                t = n.orthogonal().normalized()
                u = n.cross(t)
                for o in [c] + [co[j].lerp(c, .15) for j in f]:
                    if any(tree.ray_cast(o + n * .0015, t * r.x + u * r.y + n * r.z, .7)[0] is None for r in rays):
                        seen[i] = True
                        break
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i, s in enumerate(seen) if not s], context="FACES_ONLY")
        bm.to_mesh(ob.data)
        bm.free()
        print("SLIM", ob.name, "faces dropped", seen.count(False), "of", len(seen))


def skinned(assets, stance=None, moving=()):
    """For Asset(custom=...): builds a.parts on one rig and leaves the rig in `stance()` -> Pose."""
    def go(name, rig):
        import bpy
        import numpy as np
        a = assets()[name]
        obs = []
        for part, fn in a.parts.items():
            b = Build(part)
            fn(b)
            ob = b.to_object()
            finish(ob, b, a)
            film(ob, b)
            obs.append(ob)
            if not rig:
                ob.vertex_groups.clear()
                continue
            AS.skin(ob, replace(a, soft=None), rig, f"{name}/{part}")     # weights come from piece["w"]
            blend(ob, b)
            if part in a.bones:                                          # Godot would rename a bone that is called like a mesh
                ob.name = part + "_part"
        if stance:
            p = stance()
            D = p.fill()
            for n in a.bones:
                rig.pose.bones[n].matrix = D[n] @ rig.data.bones[n].matrix_local
                bpy.context.view_layer.update()
            rig["stance"] = name
            lo, hi = [], []
            for ob in obs:
                ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
                co = np.empty(len(ev.vertices) * 3, "f")
                ev.vertices.foreach_get("co", co)
                lo.append(co.reshape(-1, 3).min(0))
                hi.append(co.reshape(-1, 3).max(0))
            lo, hi = np.min(lo, 0), np.max(hi, 0)
            print("STANCE", name, "x %.2f..%.2f y %.2f..%.2f z %.3f..%.2f |" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), ", ".join(p.say))
            slim(obs, moving)
        return obs
    return go


__all__ = ["Detail", "Pose", "bar", "chain", "conrod", "gash", "oval", "pipe", "ram", "sheet", "skinned", "solid", "spokeless_hub", "stick", "turn_z", "weigh", "wheel"]
