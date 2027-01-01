"""Turns the finished player mechs into light wrecks: thin recorder, poses, torn holes, draped cloth, visible faces.

The mech modules (blender/mechs/klinge.py ...) stay untouched. Their part functions run into `Lean`, a Build that
records the same plates with fewer rows and columns (only those that carry a crease or a curve), without chamfers,
rivets and backs of bolts. After that everything works on whole pieces in rest position, then in the pose:

    L = Lean("hulk", k=1.0); mech_parts(L, klinge, RIG.KLINGE)    # slot by slot, tagged piece["slot"]
    hole(L, frame, r=.3)                                          # real hole with bent tongues, all plates in reach
    P = Pose(RIG.KLINGE); P.turn(...); P.limb(...); P.apply(L)
    slim(L, budget, k)                                            # drops faces nobody can see, then the smallest pieces

Nothing here is a decimation: a face either stays as the builder made it or is left out.
"""
import importlib
import math
import os
import random
import sys

import bpy  # noqa: F401  (Build needs it)
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

import fracture as FR
from aegis import rig as RIG
from aegis.geo import Build, R, T, aim, bezier, lerp, linspace
from aegis.palette import SURFACES

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mechs"))

# Surfaces of the living machine -> what is left of them after years. No id with a glow.
WEAR = {"crystal": "lacquer", "crystal_red": "lacquer", "crystal_amber": "lacquer", "glow": "rubber", "heat": "rubber",
        "filigree": "brass", "ivory2": "ivory", "gun": "old_iron", "steel": "gun"}


def old(name):
    return WEAR.get(name, name)


# ------------------------------------------------------------------ thinning
def seg_err(C, i, a, b):
    """Largest distance of the points of column i to the lines between the columns a and b."""
    d = C[b] - C[a]
    t = np.clip(((C[i] - C[a]) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    return float(np.sqrt(((C[i] - C[a] - d * t[..., None]) ** 2).sum(-1)).max())


def thin(C, tol):
    """Douglas-Peucker over columns of points: numbers of the columns that have to stay."""
    C = np.asarray(C, float)
    if C.ndim == 2:
        C = C[:, None, :]
    keep = {0, len(C) - 1}
    todo = [(0, len(C) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        e, i = max((seg_err(C, i, a, b), i) for i in range(a + 1, b))
        if e > tol:
            keep.add(i)
            todo += [(a, i), (i, b)]
    return sorted(keep)


def longest(mats, keep, size):
    """One surface per remaining segment: the one that covered most of it."""
    out = []
    for a, b in zip(keep, keep[1:]):
        n = {}
        for i in range(a, b):
            n[mats[i]] = n.get(mats[i], 0) + size[i]
        out.append(max(n, key=n.get))
    return out


class Lean(Build):
    """Build that keeps the shape of a part and leaves out what a wreck in the landscape does not need."""

    def __init__(self, name, k=1.0, tol=.010, border=.30, small=.055, flat=False):
        super().__init__(name, rivet_segs=4)
        self.k, self.tol, self.border, self.small = k, tol * k, border * k, small * k
        self.mech = True
        self.flat = flat               # far version: plates are single sheets without thickness and back
        self.slot = ""

    def _mat(self, name):
        return super()._mat(old(name))

    def add(self, verts, faces, mats, bevel=0.0, **kw):
        p = super().add(verts, faces, mats, bevel=0.0, **kw)
        p["slot"] = self.slot
        v = p["v"]
        if len(v) and (v.max(0) - v.min(0)).max() < self.small:
            p["skip"] = True
        return p

    def plate(self, P, us=5, vs=4, t=.03, trim=.0, rise=None, mat="ivory", tmat="gold", back_mat="dark", bevel=0, sides="LRTB",
              flip=False, back=True, rivets=None, rivet_r=.01, rivet_mat="gold", smooth=40, inlay=True, walls="LRTB",
              rivet_segs=None, expose=None):
        us = linspace(0, 1, us) if isinstance(us, int) else list(us)
        vs = linspace(0, 1, vs) if isinstance(vs, int) else list(vs)
        G = np.array([[tuple(P(u, v)) for v in vs] for u in us])
        us = [us[i] for i in thin(G, self.tol)]
        vs = [vs[i] for i in thin(G.transpose(1, 0, 2), self.tol)]
        w = np.sqrt((np.diff(G, axis=0) ** 2).sum(-1)).sum(0).mean()
        h = np.sqrt((np.diff(G, axis=1) ** 2).sum(-1)).sum(1).mean()
        wide = min(w, h) > self.border and trim > 0
        mat, tmat = old(mat), old(tmat)
        place = super().plate(P, us=us, vs=vs, t=t, trim=trim if wide else 0, rise=0, mat=mat, tmat=tmat, back_mat="old_iron", bevel=0,
                              sides=sides, flip=flip, back=not self.flat, smooth=max(smooth, 30), inlay=inlay, walls="" if self.flat else walls, expose=expose)
        p = self.pieces[-1]
        p["sheet"] = self.flat
        p["size"] = (w, h)
        if not wide and SURFACES[mat][1] == "paint":       # no border strips: the shader needs the size for chips and line
            n, m = 0, self.mats.index(mat)
            for f, fm, has in zip(p["f"], p["mats"], p["has_uv"]):
                for c in range(len(f)):
                    if has and fm == m:
                        p["plate"][n + c] = (*p["plate"][n + c][:2], w, h)
                n += len(f)
        return place

    def rivet(self, *a, **kw):
        pass

    def lathe(self, prof, segs=16, mat="dark", bevel=0.0, caps=(True, True), mats=None, arc=360, smooth=40, angle=30):
        prof = [tuple(p) for p in prof]
        keep = thin(np.array([(r, z) for r, z in prof]), self.tol * .8)
        if len(keep) == 2 and len(prof) > 2 and prof[keep[0]][0] < 1e-6 and prof[keep[1]][0] < 1e-6:
            keep.insert(1, max(range(len(prof)), key=lambda i: prof[i][0]))
        d = [math.dist(a, b) + 1e-9 for a, b in zip(prof, prof[1:])]
        mats = longest(mats or [mat] * (len(prof) - 1), keep, d)
        r = max(p[0] for p in prof)
        n = math.pi / math.acos(max(.2, 1 - self.tol * .9 / max(r, 1e-4))) if r > self.tol else 4
        segs = int(min(segs, max(5 if r < .08 * self.k else 6, min(14, math.ceil(n)))))
        return super().lathe([prof[i] for i in keep], segs=segs, mats=mats, caps=caps, arc=arc, smooth=max(smooth, 50))

    def loft(self, rings, mat="dark", bevel=0.0, caps=(True, True), closed=True, mats=None, smooth=40, angle=30, inward=False):
        C = np.array([[tuple(p) for p in r] for r in rings])
        q = thin(C, self.tol)
        d = np.sqrt((np.diff(C, axis=0) ** 2).sum(-1)).mean(1) + 1e-9
        mats = longest(mats or [mat] * (len(rings) - 1), q, d)
        C = C[q]
        if closed and C.shape[1] > 6:
            n = C.shape[1]
            D = np.concatenate([C, C[:, :1]], 1).transpose(1, 0, 2)
            h = n // 2
            k = thin(D[:h + 1], self.tol) + [h + i for i in thin(D[h:], self.tol)][1:-1]
            if len(k) > 3:
                C = C[:, k]
        return super().loft([[V(p) for p in r] for r in C], caps=caps, closed=closed, mats=mats, smooth=max(smooth, 32), inward=inward)

    def tube(self, path, r, segs=8, mat="dark", caps=(True, True), squash=1.0, bevel=0.0):
        m = (max(r) if isinstance(r, (list, tuple)) else r) / self.k
        p = super().tube(path, r, segs=min(segs, 3 if m < .012 else 4 if m < .022 else 5 if m < .05 else 7), mat=mat, caps=caps, squash=squash)
        p["smooth"] = 95
        return p

    def hose(self, path, r, segs=8, mat="rubber", ribs=.0, rib_mat=None, n=8):
        self.tube(bezier(path, 4), r, segs, mat)

    def box(self, size, mat="dark", bevel=0, taper=(1, 1), shear=(0, 0), center=True):
        return super().box(size, mat, 0, taper, shear, center)

    def prism(self, outline, depth, mat="gold", bevel=0, side_mat=None, back=True, taper=1.0, project=None):
        o = [V((p[0], p[1])) for p in outline]
        h = len(o) // 2
        if len(o) > 6:
            C = np.array([(p.x, p.y, 0) for p in o + o[:1]])
            k = thin(C[:h + 1], self.tol * .8) + [h + i for i in thin(C[h:], self.tol * .8)][1:-1]
            o = [o[i] for i in k] if len(k) > 2 else o
        return super().prism(o, depth, mat=mat, side_mat=side_mat, back=back, taper=taper, project=project)

    def hub(self, m, r, w, mat="dark", ring="gold", bolts=6, segs=20, cap="dark"):
        with self.at(m):
            self.lathe([(r * .55, -w / 2), (r, -w * .40), (r, w * .40), (r * .55, w / 2)], segs=segs, mats=[ring, mat, ring])

    def _gem(self, w, h, d, mat="crystal", frame=None, fw=.02, fd=.03):
        """Dead crystal: split across, one half sunk and turned, a corner gone; black glass without light."""
        q = [V((0, h / 2, 0)), V((-w / 2, 0, 0)), V((0, -h / 2, 0)), V((w / 2, 0, 0))]
        a, b_ = q[0].lerp(q[1], .62), q[2].lerp(q[3], .45)
        c = V((w * .05, -h * .04, 0))
        for o, off, hi in (([a, q[1], q[2], b_], V((0, 0, -d * .55)), (-.10, -.12, .80)), ([a, b_, q[3], q[0].lerp(q[3], .22)], V((0, 0, 0)), (.12, .10, .95))):
            top = V((c.x + hi[0] * w, c.y + hi[1] * h, d * hi[2]))
            o = [p * .97 + off for p in o]
            fs = [[i, (i + 1) % 4, 4] for i in range(4)]
            self.add(o + [top + off], fs, "lacquer", smooth=5)
            self.pieces[-1]["keep"] = True
        if frame:
            s = lambda g: [V((p.x * (1 + g * math.hypot(w, h) / (w * h) * 2), p.y * (1 + g * math.hypot(w, h) / (w * h) * 2), 0)) for p in q]
            A, B, C = s(0), s(fw), s(fw * .45)
            z = V((0, 0, 1))
            Build.loft(self, [[p - z * fd for p in B], [p + z * fd for p in C], [p - z * fd * .8 for p in A]], mat=frame, caps=(False, False), smooth=20)


def mech_parts(L, name, slots=None):
    """Run the part functions of a class into L, slot by slot (the same table as mechs/build_class.py)."""
    mod, sp = importlib.import_module(name), RIG.SPECS[name]
    k = sp.height / 5
    if hasattr(mod, "pad"):        # trophy seats: a wreck carries a plain applied plate there
        mod.pad = lambda b, P, t=.03, trim=.018, smooth=30, **kw: b.plate(P, us=3, vs=3, t=t, trim=trim, smooth=smooth)
    g = lambda n, d: getattr(mod, n, d)

    def torso(b):
        mod.torso(b)
        mod.torso_arm_rings(b)
    table = {"helm": (mod.helm, 0), "torso": (torso, 0), "l_shoulder": (g("shoulder_l", mod.shoulder), 0), "r_shoulder": (g("shoulder_r", mod.shoulder), 1),
             "l_arm": (g("arm_l", mod.arm), 0), "r_arm": (g("arm_r", mod.arm), 1), "l_leg": (g("leg_l", mod.leg), 0), "r_leg": (g("leg_r", mod.leg), 1)}
    for slot, (fn, mir) in table.items():
        if slots and slot not in slots:
            continue
        L.slot = slot
        L.guard = [(aim(p, p + n, up=up), .17 * k, 10.0) for p, n, up in mod.mounts().values()]
        first = len(L.pieces)
        if mir:
            with L.mirrored():
                fn(L)
            for p in L.pieces[first:]:
                p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")
        else:
            fn(L)
    L.slot, L.guard, L.wounds = "", [], []
    L.pieces = [p for p in L.pieces if not p.get("skip")]
    for p in L.pieces:                 # the dark shells inside chest, hips and helm close the view through a hole
        if all(p["hidden"]) and min(p["v"].max(0) - p["v"].min(0)) > .25 * k:
            p["keep"] = True
    return mod, sp


def sub(L, fn, m, slot, **tag):
    """Run fn(L) as its own group, placed by the matrix m in world space."""
    others, L.pieces = L.pieces, []       # some builders centre everything they find in the Build
    L.slot = slot
    fn(L)
    new = [p for p in L.pieces if not p.get("skip")]
    for p in new:
        move(p, m)
        p.update(placed=True, **tag)
    L.slot = ""
    L.pieces = others + new
    return new


# ------------------------------------------------------------------ pieces
def tris(pieces):
    return sum(len(f) - 2 for p in pieces for f in p["f"])


def tree_of(pieces):
    vs, fs, own = [], [], []
    for n, p in enumerate(pieces):
        o = len(vs)
        vs += p["v"].tolist()
        fs += [[i + o for i in f] for f in p["f"]]
        own += [(n, i) for i in range(len(p["f"]))]
    return BVHTree.FromPolygons(vs, fs), own


def move(p, m):
    m = np.array(m)
    p["v"] = p["v"] @ m[:3, :3].T + m[:3, 3]


def armour(p):
    return bool(p.get("armour"))


def aimed(pieces, a, b, who=armour):
    """First piece on the line a -> b: (piece, frame with +Z out of the surface, +Y up)."""
    sel = [p for p in pieces if who(p)]
    tree, own = tree_of(sel)
    a, b = V(a), V(b)
    hit = tree.ray_cast(a, (b - a).normalized())
    assert hit[0] is not None, f"nothing between {a} and {b}"
    n = hit[1] if hit[1].dot(a - b) > 0 else -hit[1]
    return sel[own[hit[2]][0]], aim(hit[0], hit[0] + n, up=(0, 0, 1))


def faces_only(p, keep):
    """Leave only the faces whose number is in keep; loop data stay in step."""
    n, loops, pl = 0, [], p["plate"]
    for i, f in enumerate(p["f"]):
        if i in keep:
            loops += pl[n:n + len(f)]
        n += len(f)
    for key in ("f", "mats", "hidden", "has_uv", "edge"):
        p[key] = [x for i, x in enumerate(p[key]) if i in keep]
    p["plate"] = loops
    used = sorted({i for f in p["f"] for i in f})
    new = {o: j for j, o in enumerate(used)}
    p["v"] = p["v"][used] if used else p["v"][:0]
    p["f"] = [[new[i] for i in f] for f in p["f"]]


# ------------------------------------------------------------------ holes
def hole(L, pieces, F, r, n=9, seed=1, ry=None, depth=None, lift=.35, reach=1.5, t=None, wall="old_iron", ragged=.38):
    """Cut a real hole into every piece within reach; the rim splits into tongues that stand out of the plate.

    The fifth value of the loop data is the burn: 1 at the rim, 0 at reach; hulk_grime.gdshader reads it from COLOR.g.
    F: frame with +Z out of the plate. r, ry: half size. lift: how far the tongues bend, share of r.
    """
    rnd = random.Random(seed)
    ry = ry or r
    depth = depth or r
    t = t or .022 * L.k
    th = [2 * math.pi * (i + rnd.uniform(-.25, .25)) / n for i in range(n)]
    rad = [(1 if i % 2 else 1 - ragged) * rnd.uniform(.84, 1.10) for i in range(n)]
    up = [lift * r * (rnd.uniform(.55, 1.2) if not i % 2 else rnd.uniform(-.05, .30)) for i in range(n)]
    rim = [(r * q * math.cos(a), ry * q * math.sin(a)) for a, q in zip(th, rad)]
    far = [(r * reach * math.cos(a + .2), ry * reach * math.sin(a + .2)) for a in th[::1]]
    Fi = np.array(F.inverted())
    M = np.array(F)

    def shape(x, y):
        """Lift of a point on the plate near the rim."""
        a = math.atan2(y / ry, x / r) % (2 * math.pi)
        d = math.hypot(x / r, y / ry)
        tt = [q % (2 * math.pi) for q in th]
        ix = sorted(range(n), key=lambda i: tt[i])
        j = next((c for c in range(n) if tt[ix[c]] > a), 0)
        p, q = ix[j - 1], ix[j]
        w = ((a - tt[p]) % (2 * math.pi)) / max((tt[q] - tt[p]) % (2 * math.pi), 1e-6)
        e, u = lerp(rad[p], rad[q], w), lerp(up[p], up[q], w)
        s = max(0, min(1, (reach - d) / max(reach - e, .05)))
        return u * s ** 1.6, e
    count = 0
    for p in pieces:
        v = p["v"] @ Fi[:3, :3].T + Fi[:3, 3]
        if (np.hypot(v[:, 0].clip(v[:, 0].min(), v[:, 0].max()), v[:, 1]).min() > r * 3 and len(v) > 40) or v[:, 2].min() > depth or v[:, 2].max() < -depth:
            continue
        out = dict(f=[], mats=[], hidden=[], has_uv=[], edge=[], plate=[])
        nv, ix = [], {}
        touched = False

        def vid(q):
            key = tuple(round(c, 5) for c in q)
            if key not in ix:
                ix[key] = len(nv)
                nv.append(q)
            return ix[key]
        ln = 0
        walls = []
        for fi, f in enumerate(p["f"]):
            uv = [(*c, 0.0)[:5] for c in p["plate"][ln:ln + len(f)]]
            ln += len(f)
            row = [p[c][fi] for c in ("mats", "hidden", "has_uv", "edge")]

            def put(pts, uvs):
                ids = [vid(q) for q in pts]
                if len(set(ids)) < 3:
                    return
                out["f"].append(ids)
                for c, x in zip(("mats", "hidden", "has_uv", "edge"), row):
                    out[c].append(x)
                out["plate"] += uvs
            q = v[f]
            lo, hi = q.min(0), q.max(0)
            if lo[0] > r * reach or hi[0] < -r * reach or lo[1] > ry * reach or hi[1] < -ry * reach or lo[2] > depth or hi[2] < -depth:
                put([tuple(c) for c in q], list(uv))
                continue
            for k in range(1, len(f) - 1):
                tri = np.array([q[0], q[k], q[k + 1]])
                tuv = np.array([uv[0], uv[k], uv[k + 1]], float)
                nr = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                ln_ = np.linalg.norm(nr)
                c = tri.mean(0)
                if ln_ < 1e-10:
                    continue
                if abs(nr[2]) / ln_ < .18 or abs(c[2]) > depth:
                    if FR.inside(c, rim) and abs(c[2]) < depth:
                        touched = True
                        continue
                    put([tuple(x) for x in tri], [tuple(x) for x in tuv])
                    continue
                P, T_ = FR.cdt([[tuple(x[:2]) for x in tri], rim, far])
                area = nr[2]
                for g in T_:
                    m = FR.centre(P, g)
                    if not FR.inside(m, [tuple(x[:2]) for x in tri]):
                        continue
                    if FR.inside(m, rim):
                        touched = True
                        continue
                    g = g if area > 0 else g[::-1]
                    pts, uvs = [], []
                    for i in g:
                        x, y = P[i]
                        w1 = ((x - tri[0][0]) * (tri[2][1] - tri[0][1]) - (y - tri[0][1]) * (tri[2][0] - tri[0][0])) / area
                        w2 = ((tri[1][0] - tri[0][0]) * (y - tri[0][1]) - (tri[1][1] - tri[0][1]) * (x - tri[0][0])) / area
                        z = tri[0][2] + w1 * (tri[1][2] - tri[0][2]) + w2 * (tri[2][2] - tri[0][2])
                        pts.append((x, y, z))
                        c = tuv[0] + w1 * (tuv[1] - tuv[0]) + w2 * (tuv[2] - tuv[0])
                        burnt = (reach - math.hypot(x / r, y / ry)) / (reach - .85)
                        uvs.append((*c[:4], max(c[4], min(1, max(0, burnt)))))
                    put(pts, uvs)
                    if area > 0 and not p.get("sheet"):
                        for a, b in zip(range(3), (1, 2, 0)):
                            if all(FR.dist(P[g[s]], rim) < 1e-4 for s in (a, b)) and FR.dist(((P[g[a]][0] + P[g[b]][0]) / 2, (P[g[a]][1] + P[g[b]][1]) / 2), rim) < 1e-4:
                                walls.append((pts[a], pts[b]))
        if not touched:
            continue
        count += 1
        for a, b in walls:
            lo = [(x, y, z - t) for x, y, z in (a, b)]
            out["f"].append([vid(a), vid(lo[0]), vid(lo[1]), vid(b)])
            out["mats"].append(L._mat(wall))
            out["hidden"].append(False)
            out["has_uv"].append(0)
            out["edge"].append(0)
            out["plate"] += [(0, 0, 0, 0, 1)] * 4
        nv = np.array(nv, float).reshape(-1, 3)
        for i, (x, y, z) in enumerate(nv):
            if abs(z) < depth and math.hypot(x / r, y / ry) < reach:
                h, _ = shape(x, y)
                nv[i, 2] += h
                nv[i, :2] *= 1 + .25 * max(h, 0) / r      # the tongues open outwards
        p.update(out)
        p["v"] = nv @ M[:3, :3].T + M[:3, 3]
    L.pieces = [p for p in L.pieces if p["f"]]
    return count


def dent(pieces, F, r, d):
    """Press everything within r of the frame inwards by d."""
    Fi, M = np.array(F.inverted()), np.array(F)
    for p in pieces:
        v = p["v"] @ Fi[:3, :3].T + Fi[:3, 3]
        w = np.exp(-(v[:, 0] ** 2 + v[:, 1] ** 2) / (r * r) * 1.4) * (np.abs(v[:, 2]) < r)
        v[:, 2] -= d * w
        p["v"] = v @ M[:3, :3].T + M[:3, 3]


# ------------------------------------------------------------------ pose
def turn_to(r1, r2, w1, w2):
    """Rotation that brings the directions r1, r2 to w1, w2 (the second pair only as far as it fits)."""
    def frame(a, b):
        a, b = V(a).normalized(), V(b)
        b = (b - a * a.dot(b)).normalized()
        return Matrix((a, b, a.cross(b))).transposed()
    return (frame(w1, w2) @ frame(r1, r2).transposed()).to_4x4()


def stand(up, fwd):
    """Turn of a machine whose head points to `up` and whose chest faces `fwd`."""
    return turn_to((0, 0, 1), (0, -1, 0), up, fwd)


class Pose:
    """World matrix per bone. Limbs are set by target points, the rest by turns about the model's axes (degrees)."""

    def __init__(self, sp, hips, *turns):
        """hips: where the middle between the hip joints goes. turns: [(axis, degrees), ...] or one matrix (see stand())."""
        self.sp, self.tab = sp, RIG.bone_table(sp)
        c = V((0, 0, sp.hip[2]))
        m = turns[0] if turns and isinstance(turns[0], Matrix) else self.rot(turns)
        self.D = {"root": Matrix.Identity(4), "pelvis": T(*hips) @ m @ T(*-c)}

    @staticmethod
    def rot(turns):
        m = Matrix.Identity(4)
        for ax, a in turns:
            m = R(ax, a) @ m
        return m

    def of(self, bone):
        if bone not in self.D:
            self.D[bone] = self.of(self.tab[bone][2])
        return self.D[bone]

    def head(self, bone):
        return self.of(bone) @ self.tab[bone][0]

    def turn(self, bone, *turns):
        h = self.tab[bone][0]
        self.D[bone] = self.of(self.tab[bone][2]) @ T(*h) @ self.rot(turns) @ T(*-h)

    def limb(self, a, b, c, target, pole, back=False):
        """Two-bone reach: the joint of bone c goes to target, the middle joint leans to pole. back: knee, not elbow."""
        S0, E0, W0 = (self.tab[x][0] for x in (a, b, c))
        S1, W1 = self.head(a), V(target)
        l1, l2 = (E0 - S0).length, (W0 - E0).length
        d = W1 - S1
        D_ = min(d.length, (l1 + l2) * .999)
        e = d.normalized()
        W1 = S1 + e * D_
        x = (l1 * l1 + D_ * D_ - l2 * l2) / (2 * D_)
        h = math.sqrt(max(0, l1 * l1 - x * x))
        s = V(pole) - S1
        s = (s - e * s.dot(e)).normalized()
        E1 = S1 + e * x + s * h
        d0, d1, d2 = (E0 - S0).normalized(), (E1 - S1).normalized(), (W1 - E1).normalized()
        n0 = V((1, 0, 0)) if back else V((-1, 0, 0))
        n0 = (n0 - d0 * n0.dot(d0)).normalized()
        n1 = d1.cross(d2).normalized()

        def frame(z, n):
            return Matrix((n, z.cross(n), z)).transposed()
        for bone, o0, o1, u in ((a, S0, S1, d1), (b, E0, E1, d2)):
            z0 = d0 if bone == a else (W0 - E0).normalized()
            m0 = (n0 - z0 * n0.dot(z0)).normalized()
            m = (frame(u, n1) @ frame(z0, m0).transposed()).to_4x4()
            self.D[bone] = T(*o1) @ m @ T(*-o0)
        self.D[c] = T(*W1) @ self.D[b].to_3x3().to_4x4() @ T(*-W0)
        return E1, W1

    def face(self, bone, r1, r2, w1, w2, at=None):
        """Turn a bone about its joint: its rest directions r1, r2 point to w1, w2 in the world. at: torn off, lies there."""
        h = self.tab[bone][0]
        o = self.head(bone) if at is None else V(at)
        self.D[bone] = T(*o) @ turn_to(r1, r2, w1, w2) @ T(*-h)

    def along(self, bone):
        """Rest direction of a bone."""
        return (self.tab[bone][1] - self.tab[bone][0]).normalized()

    def socket(self, bone):
        """Frame in which a weapon file of the class is authored, the same place as BoneAttachment3D gives it."""
        h, t, _, r = self.tab[bone][:4]
        y = (t - h).normalized()
        z = (V(r) - y * y.dot(V(r))).normalized()
        m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
        m.translation = h
        return self.of(bone) @ m @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

    def apply(self, pieces):
        for p in pieces:
            if not p.get("placed"):
                move(p, self.of(p["bone"]))


# ------------------------------------------------------------------ cloth, cables, earth
def drape(L, tree, a, b, c, d, nu, nv, seed=1, off=.04, sag=.02, rag=.25, mat="cloth_red", holes=4, floor=-.02, fold=.05, settle=14):
    """Rotten cloth that fell on the wreck. a, b: upper edge, d, c: lower edge as plan points (x, y); seen from above."""
    rnd = random.Random(seed)
    k = L.k
    a, b, c, d = (V(p) for p in (a, b, c, d))
    Q, H, Z = {}, {}, {}
    ph = rnd.uniform(0, 6)
    for i in range(nu + 1):
        cut = 1 - rag * rnd.uniform(0, 1) * (1 if i % 2 else .4)
        for j in range(nv + 1):
            u, v = i / nu, j / nv * (cut if j == nv else 1 - (1 - cut) * .6 * j / nv)
            p = a.lerp(b, u).lerp(d.lerp(c, u), v)
            p = p + V((rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * .18 * min((b - a).length / nu, (d - a).length / nv)
            hit = tree.ray_cast(V((p.x, p.y, 30)), V((0, 0, -1)))[0]
            h = max(floor, hit.z if hit else -9) + off * k
            Q[i, j], H[i, j] = p, h
            Z[i, j] = h
    for _ in range(settle):
        for (i, j), h in H.items():
            nb = [Z[q] for q in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if q in Z]
            Z[i, j] = max(h, sum(nb) / len(nb) - sag * k)
    vs = []
    for (i, j), p in Q.items():
        w = fold * k * (.3 + .7 * j / nv) * (math.sin(i * 2.4 + ph + .6 * math.sin(j * .9)) * .5 + .5)
        vs.append(V((p.x, p.y, Z[i, j] + w)))
    gone = {(rnd.randrange(nu), rnd.randrange(nv // 2, nv)) for _ in range(holes)}
    n = len(vs)
    vid = lambda i, j: i * (nv + 1) + j
    ccw = (b - a).cross(d - a) > 0
    fs = []
    for i in range(nu):
        for j in range(nv):
            q = [vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1)]
            q = q if ccw else q[::-1]
            pair = [q[:3], [q[0], q[2], q[3]]] if (i + j) % 2 else [[q[0], q[1], q[3]], q[1:]]
            fs += pair[:1] if (i, j) in gone else pair         # holes are slits, half a cell each
    under = [p - V((0, 0, .012 * k)) for p in vs]
    L.add(vs + under, fs + [[i + n for i in reversed(f)] for f in fs], mat, smooth=85)
    L.pieces[-1].update(placed=True, keep=True, slot="cloth")


def cable(L, pts, r, mat="rubber", end="copper", n=3, segs=None):
    """Torn hose along points, its cores spread at the end."""
    path = bezier(pts, n)
    Build.tube(L, path, r, segs=segs or 5, mat=old(mat))
    L.pieces[-1].update(placed=True, keep=True, slot="cable", smooth=95)
    if end:
        p, d = path[-1], (path[-1] - path[-2]).normalized()
        q = d.orthogonal().normalized()
        for s in (-1, 1):
            Build.tube(L, [p - d * r, p + d * r * 2.2 + q * s * r * 1.1, p + d * r * 3.6 + q * s * r * 2.6], [r * .42, r * .36, r * .12], segs=3, mat=end)
            L.pieces[-1].update(placed=True, keep=True, slot="cable", smooth=95)


def earth(L, line, width, height, seed=1, n=10, m=5, mat="mud", deep=.50):
    """Bank of overgrown soil along a line of plan points, its skirt runs into the ground."""
    rnd = random.Random(seed)
    pts = bezier([V((*p, 0)) for p in line], max(1, n // (len(line) - 1)))
    rings = []
    N = len(pts) - 1
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, N)] - pts[max(i - 1, 0)]).normalized()
        s = V((t.y, -t.x, 0))
        e = math.sin(math.pi * (.06 + .88 * i / N)) ** .7
        row = []
        for j in range(m + 1):
            x = 2 * j / m - 1
            w, h = width(i / N) if callable(width) else width, height(i / N) if callable(height) else height
            z = h * e * max(0, 1 - abs(x) ** 1.7) * rnd.uniform(.72, 1.25)
            z = -deep if j in (0, m) else z - .06
            row.append(p + s * x * w * e * rnd.uniform(.88, 1.15) + t * rnd.uniform(-.1, .1) * w + V((0, 0, z)))
        rings.append(row)
    vs = [p for r in rings for p in r]
    fs = []
    for i in range(N):
        for j in range(m):
            q = [i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1]
            fs += [q[:3], [q[0], q[2], q[3]]] if (i + j) % 2 else [[q[0], q[1], q[3]], q[1:]]
    c = (vs[fs[0][1]] - vs[fs[0][0]]).cross(vs[fs[0][2]] - vs[fs[0][0]])
    up = sum(((vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])).z for f in fs)
    L.add(vs, fs if up > 0 else [f[::-1] for f in fs], mat, smooth=75)
    L.pieces[-1].update(placed=True, keep=True, slot="earth")


# ------------------------------------------------------------------ what can be seen
def slim(L, budget, size=1.0, floor=-.55, low=-.30, reach=14.0, rays=14, say="", thresh=.006):
    """Leave out faces below the ground and faces nobody can see, then the pieces that show least for their triangles.

    size: exponent of the visible area; above 1 the far version keeps the large shells and loses the small parts first.
    """
    for p in L.pieces:
        z = p["v"][:, 2]
        faces_only(p, {i for i, f in enumerate(p["f"]) if max(z[j] for j in f) > floor})
    L.pieces = [p for p in L.pieces if p["f"]]
    t0 = tris(L.pieces)
    tree, _ = tree_of(L.pieces)
    D = [V((math.sqrt(1 - z * z) * math.cos(i * 2.39996), math.sqrt(1 - z * z) * math.sin(i * 2.39996), z)) for i in range(rays) for z in [(i + .5) / rays]]
    for p in L.pieces:
        v = [V(x) for x in p["v"]]
        seen, area = [], 0.0
        for f in p["f"]:
            q = [v[i] for i in f]
            c = sum(q, V()) / len(q)
            n = V()
            for i in range(1, len(q) - 1):
                n += (q[i] - q[0]).cross(q[i + 1] - q[0])
            A = n.length / 2
            if A < 1e-9:
                seen.append(0)
                continue
            n.normalize()
            x = n.orthogonal().normalized()
            y = n.cross(x)
            free = tot = 0
            for o in [c] + [c.lerp(w, .82) for w in q]:
                if o.z < low - .25:
                    tot += rays
                    continue
                o = o + n * .003 * L.k
                for d in D:
                    w = x * d.x + y * d.y + n * d.z
                    tot += 1
                    far = reach if w.z > -.02 else min(reach, (o.z - low) / -w.z)
                    if w.z < -.02 and far < reach * .6:
                        continue                      # ends in the ground near the wreck
                    if tree.ray_cast(o, w, far)[0] is None:
                        free += 1
            seen.append(free / tot)
            area += A * free / tot
        p["see"] = area
        faces_only(p, {i for i, s in enumerate(seen) if s > thresh or p["slot"] == "cloth"})
    L.pieces = [p for p in L.pieces if p["f"]]
    t1 = tris(L.pieces)

    def weight(p):       # far version: helm and armour make the class, machinery does not
        return 1 if size == 1 else (6 if p["slot"] == "helm" else 1) * (1 if armour(p) or p.get("placed") else .3)
    rank = sorted((p for p in L.pieces if not p.get("keep")), key=lambda p: weight(p) * p["see"] ** size / (tris([p]) + 6))
    now, gone = t1, 0
    lost = set()
    while now > budget and rank:
        p = rank.pop(0)
        now -= tris([p])
        lost.add(id(p))
        gone += 1
    L.pieces = [p for p in L.pieces if id(p) not in lost]
    print(f"SLIM {say}: {t0} tris, {t1} visible, {now} after leaving out {gone} small pieces; {len(L.pieces)} pieces")


def hand_over(L, b):
    """Give the finished pieces to the Build of the exporter."""
    b.mats, b.mech = L.mats, True
    for p in L.pieces:
        p["bone"] = "root"
        for key in ("plate_at", "plate_size", "bead"):
            p.pop(key, None)
        p["edge_loop"] = [c[4] if len(c) > 4 else 0.0 for c in p["plate"]]
        p["plate"] = [tuple(c[:4]) for c in p["plate"]]
    b.pieces = L.pieces
