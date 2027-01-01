"""Hard-surface modelling primitives for the AEGIS asset kit.

Everything is authored in metres, Blender axes (Z up, character faces -Y, its left hand is +X).
A `Build` collects pieces; every piece belongs to exactly one bone (rigid weights) and carries
one material per face. Chamfers are real geometry, so edges catch light without a high-poly bake.

Typical use:
    b = Build("klinge_helm_default")
    with b.bone("head"), b.at(T(0, 0, 4.2)):
        b.plate(wrap(surf, (-60, 60), top, bottom), us, vs, mat="ivory", trim=.02)
    obj = b.to_object()
"""
import math
from contextlib import contextmanager

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

V = Vector


# ---------------------------------------------------------------- transforms
def T(x=0, y=0, z=0):
    return Matrix.Translation((x, y, z))


def R(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x=1, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return Matrix.Diagonal((x, y, z, 1))


MIRROR = S(-1, 1, 1)


def aim(a, b, up=(0, -1, 0)):
    """Matrix whose origin is `a`, +Z points to `b`, and +Y leans towards `up`."""
    a, b = V(a), V(b)
    z = (b - a).normalized()
    u = V(up)
    if abs(z.dot(u.normalized())) > .995:
        u = V((1, 0, 0))
    x = u.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = a
    return m


# ---------------------------------------------------------------- curves
def lerp(a, b, t):
    return a + (b - a) * t


def pl(points):
    """Piecewise-linear function from [(x, y), ...]."""
    xs, ys = zip(*points)
    return lambda x: float(np.interp(x, xs, ys))


def smooth_fn(points):
    """Monotone cubic (PCHIP) through [(x, y...), ...]; y may be a tuple."""
    xs = np.array([p[0] for p in points], float)
    ys = np.array([p[1:] for p in points], float)
    h = np.diff(xs)
    d = np.diff(ys, axis=0) / h[:, None]
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        same = d[i - 1] * d[i] > 0
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        m[i] = np.where(same, hm, 0)

    def f(x):
        x = min(max(x, xs[0]), xs[-1])
        i = min(int(np.searchsorted(xs, x, "right")) - 1, len(xs) - 2)
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        y = ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
             + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
        return y if len(y) > 1 else float(y[0])
    return f


def bezier(points, n=12):
    """Catmull-Rom through 3D points, n samples per span."""
    P = [V(p) for p in points]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                             + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return out


def linspace(a, b, n):
    return [lerp(a, b, i / (n - 1)) for i in range(n)]


# ---------------------------------------------------------------- surfaces
def superellipse(a, rx, ryf, ryb, n):
    """Point on a superellipse. a in degrees: 0 front (-Y), 90 character's left (+X)."""
    t = math.radians(a)
    s, c = math.sin(t), math.cos(t)
    ry = ryf if c >= 0 else ryb
    k = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
    return rx * s * k, -ry * c * k


def body_surf(sections, n=2.5, smooth=True):
    """Surface around a limb or body. sections: (s, z, rx, ry_front, ry_back[, cx, cy[, keel]]).

    Returns f(angle_deg, s, off=0) -> Vector. `keel` pushes a sharp ridge out at angle 0.
    """
    rows = sorted(tuple(r) + (0,) * (8 - len(r)) for r in sections)
    if smooth:
        g = smooth_fn(rows)
    else:
        xs = [r[0] for r in rows]
        cols = list(zip(*rows))[1:]
        g = lambda s: [float(np.interp(s, xs, c)) for c in cols]

    def f(a, s, off=0.0):
        z, rx, rf, rb, cx, cy, keel = g(s)
        x, y = superellipse(a, rx + off, rf + off, rb + off, n)
        if keel:
            w = max(0.0, 1 - abs((a + 180) % 360 - 180) / 50)
            y -= keel * w
        return V((x + cx, y + cy, z))
    return f


def wrap(surf, angles, top, bot, off=0.0):
    """Plate domain on a body surface.

    angles: (a0, a1) or ((a0_top, a0_bot), (a1_top, a1_bot)). top/bot: s values, or [(u, s), ...]
    for shaped edges. off: number, or function(u, v) for flare.
    """
    a0, a1 = angles
    a0 = a0 if isinstance(a0, tuple) else (a0, a0)
    a1 = a1 if isinstance(a1, tuple) else (a1, a1)
    ft = pl(top) if isinstance(top, (list, tuple)) else (lambda u: top)
    fb = pl(bot) if isinstance(bot, (list, tuple)) else (lambda u: bot)
    fo = off if callable(off) else (lambda u, v: off)

    def P(u, v):
        a = lerp(lerp(a0[0], a0[1], v), lerp(a1[0], a1[1], v), u)
        return surf(a, lerp(ft(u), fb(u), v), fo(u, v))
    return P


def net(rows, smooth=False):
    """Plate domain from a control net: rows top->bottom, each row character-right->left."""
    A = np.array([[tuple(p) for p in r] for r in rows], float)
    nv, nu = A.shape[:2]
    us, vs = np.linspace(0, 1, nu), np.linspace(0, 1, nv)
    if smooth:
        rowf = [smooth_fn([(u, *A[j, i]) for i, u in enumerate(us)]) for j in range(nv)]

        def P(u, v):
            pts = [(vv, *rowf[j](u)) for j, vv in enumerate(vs)]
            return V(smooth_fn(pts)(v)) if nv > 2 else V(pts[0][1:]).lerp(V(pts[1][1:]), v)
        return P

    def P(u, v):
        i = min(int(u * (nu - 1)), nu - 2)
        j = min(int(v * (nv - 1)), nv - 2)
        tu, tv = u * (nu - 1) - i, v * (nv - 1) - j
        p = lerp(lerp(A[j, i], A[j, i + 1], tu), lerp(A[j + 1, i], A[j + 1, i + 1], tu), tv)
        return V(p)
    return P


# ---------------------------------------------------------------- builder
class Build:
    def __init__(self, name, default_bone="root", env=False, rivet_segs=7):
        self.name = name
        self.env = env             # surface names mean palette.ENV (material env) instead of SURFACES
        self.rivet_segs = rivet_segs
        self._m = [Matrix.Identity(4)]
        self._bone = [default_bone]
        self._hidden = [False]
        self._expose = [1.0]       # 0 = never tears (connectors, crystal, mounts, inner hull)
        self.guard = []            # [(frame matrix, radius, depth)] where exposure is forced to 0
        self.mech = False          # player mech part: writes the wound channels CUSTOM0.yzw
        self.wounds = []           # large tears, see wound()
        self.pieces = []           # dict(v, f, mats, hidden, bone, angle)
        self.mats = []

    # -- context ------------------------------------------------------------
    @contextmanager
    def at(self, *ms):
        m = self._m[-1]
        for x in ms:
            m = m @ x
        self._m.append(m)
        yield self
        self._m.pop()

    @contextmanager
    def bone(self, name):
        self._bone.append(name)
        yield self
        self._bone.pop()

    @contextmanager
    def hidden(self):
        """Pieces that are mostly covered: smaller share of the texture."""
        self._hidden.append(True)
        yield self
        self._hidden.pop()

    @contextmanager
    def expose(self, value):
        """Set the tear exposure (UV3.x) of the pieces built inside this block."""
        self._expose.append(value)
        yield self
        self._expose.pop()

    def wound(self, m, rx, ry=None, rot=0.0, depth=None, late=None):
        """One large tear. m: Matrix with +Z out of the plate (`place(u, v)` of plate() returns it).

        rx, ry: half size in metres, rot: turn about the normal in degrees, depth: reach along the normal.
        late: 0..3, the order in which the tears of a part open (wear .56, .67, .78, .89).
        """
        M = self._m[-1] @ m @ R("Z", rot)
        M = Matrix([[*(M.col[c][r] / M.col[c].xyz.length for c in range(3)), M[r][3]] for r in range(3)] + [[0, 0, 0, 1]])
        ry = rx * .7 if ry is None else ry
        self.wounds.append(dict(M=M, rx=rx, ry=ry, depth=depth or max(rx, ry) * 1.3,
                                late=len(self.wounds) % 4 if late is None else late))

    def auto_wounds(self, k=1.0, most=3):
        """Places one to three tears on large, exposed, uncovered plates; the part's name is the seed."""
        import random
        import zlib
        from mathutils.bvhtree import BVHTree
        rng = random.Random(zlib.crc32(self.name.encode()))
        vs, fs = [], []
        for p in self.pieces:
            o = len(vs)
            vs += [tuple(v) for v in p["v"]]
            fs += [[i + o for i in f] for f in p["f"]]
        tree = BVHTree.FromPolygons(vs, fs)
        guard = [(M.inverted(), rad, dep) for M, rad, dep in self.guard]
        cand, area = [], 0.0
        for n, p in enumerate(self.pieces):
            if not p.get("armour") or p.get("expose", 1) < .3 or "plate_at" not in p:
                continue
            pw, ph = p["plate_size"]
            if min(pw, ph) < .13 * k:
                continue
            seen = False
            for u in (.10, .3, .5, .7, .90):
                for v in (.2, .4, .6, .8):
                    m = p["plate_at"](u, v)
                    q, nr = m.translation, m.col[2].xyz.normalized()
                    if any(abs((g @ q).z) < dep and (g @ q).xy.length < rad + .09 * k for g, rad, dep in guard):
                        continue
                    if tree.ray_cast(q + nr * .03 * k, nr, .6 * k)[0] is not None:
                        continue
                    seen = True
                    face = .45 + .45 * abs(nr.x) + .45 * max(0, -nr.y) + .15 * max(0, nr.z)
                    cand.append((math.sqrt(pw * ph) / k * face * rng.uniform(.7, 1.3), n, m, pw, ph))
            area += pw * ph if seen else 0
        want = min(most, 1 + (area > .30 * k * k) + (area > .75 * k * k))
        used = []
        for _, n, m, pw, ph in sorted(cand, key=lambda c: -c[0]):
            if len(used) >= want:
                break
            if any(n == a or (m.translation - b).length < .42 * k for a, b in used):
                continue
            used.append((n, m.translation.copy()))
            r = min(k * rng.uniform(.19, .26) * (1 - .15 * len(used)), .55 * max(pw, ph), .95 * min(pw, ph))
            self._m.append(Matrix.Identity(4))
            self.wound(m, r, r * rng.uniform(.45, .80), rot=rng.uniform(-75, 75))
            self._m.pop()

    def _wound_data(self):
        """CUSTOM0.yzw per face corner: place in the frame of the nearest wound (1 = its edge) and 4 * seed + 2 + depth."""
        import zlib
        base = zlib.crc32(self.name.encode()) % 40
        fr = [(np.array(w["M"].inverted()), np.array((w["rx"], w["ry"], w["depth"])), 4 * (1 + (base + 7 * i) % 50) + w["late"])
              for i, w in enumerate(self.wounds)]
        out = []
        for p in self.pieces:
            idx = [i for f in p["f"] for i in f]
            row = np.full((len(idx), 3), (9, 9, 2), "f")
            e = self._exposure(p)
            if fr and ((p.get("armour") and e > .3) or .02 < e < .25):
                v = p["v"]
                pts = np.concatenate([v, [v[f].mean(0) for f in p["f"]]])
                best = (3.3, None)
                for Mi, size, seed in fr:
                    q = (pts @ Mi[:3, :3].T + Mi[:3, 3]) / size
                    d = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2 + 4 * np.maximum(np.abs(q[:, 2]) - .8, 0) ** 2).min()
                    if d < best[0]:
                        best = (d, (Mi, size, seed))
                if best[1]:
                    Mi, size, seed = best[1]
                    q = (v @ Mi[:3, :3].T + Mi[:3, 3]) / size
                    row = np.stack([q[:, 0], q[:, 1], seed * 4 + 2 + np.clip(q[:, 2], -1.9, 1.9)], 1)[idx].astype("f")
            out.append(row)
        return np.concatenate(out)

    def _exposure(self, p):
        """Shells, rods and joints of a mech that carry no armour paint count as inner hull (0.1)."""
        from .palette import SURFACES
        e = p.get("expose", 1.0)
        if not self.mech or e != 1.0 or p.get("armour"):
            return e
        return e if any(SURFACES[self.mats[m]][1] in ("paint", "cloth") for m in set(p["mats"])) else .1

    @contextmanager
    def mirrored(self):
        with self.at(MIRROR):
            yield self

    @property
    def matrix(self):
        return self._m[-1]

    def _mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    # -- core ---------------------------------------------------------------
    def add(self, verts, faces, mats, bevel=0.0, angle=30, hidden=None, segs=1, smooth=40,
            puv=None, psize=None, flat=None, expose=None):
        """Add raw geometry. mats: one name or one per face. bevel: chamfer width in metres.

        puv: per vertex (x, y) position on the plate in metres, psize: the plate's (w, h) per face
        or None; the painted material reads both to draw the inlay line along the border.
        expose: tear exposure override (default: the `expose` context value).
        """
        bm = bmesh.new()
        lp, ls = bm.loops.layers.uv.new("plate"), bm.loops.layers.uv.new("psize")
        hp = bm.faces.layers.int.new("has_uv")
        ed = bm.faces.layers.int.new("edge")
        vs = [bm.verts.new(v) for v in verts]
        names = [mats] * len(faces) if isinstance(mats, str) else mats
        hid = hidden if hidden is not None else [False] * len(faces)
        hl = bm.faces.layers.int.new("hid")
        bm.verts.index_update()
        done = []
        for f, mname, h in zip(faces, names, hid):
            if len(set(f)) < 3:
                done.append(0)
                continue
            try:
                face = bm.faces.new([vs[i] for i in dict.fromkeys(f)])
            except ValueError:
                done.append(0)
                continue
            face.material_index = self._mat(mname)
            face[hl] = int(h)
            if puv is not None and flat[len(done)]:
                face[hp] = 1
                for lo in face.loops:
                    lo[lp].uv = puv[lo.vert.index]
                    if psize[len(done)] is not None:
                        lo[ls].uv = psize[len(done)]
            done.append(1)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.normal_update()
        if bevel > 0:
            lim = math.radians(angle)
            es = []
            for e in bm.edges:
                if len(e.link_faces) != 2 or any(f[hl] for f in e.link_faces):
                    continue
                if e.calc_face_angle_signed(0) > lim:
                    es.append(e)
            if es:
                res = bmesh.ops.bevel(bm, geom=es, offset=bevel, offset_type="OFFSET", segments=segs,
                                profile=.5, affect="EDGES", clamp_overlap=True, material=-1,
                                miter_outer="SHARP", miter_inner="SHARP")
                for f in res["faces"]:
                    f[ed] = 1
        m = self._m[-1]
        bm.transform(m)
        if m.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.verts.index_update()
        bm.normal_update()
        piece = dict(
            v=np.array([tuple(v.co) for v in bm.verts]),
            f=[[v.index for v in f.verts] for f in bm.faces],
            mats=[f.material_index for f in bm.faces],
            hidden=[bool(f[hl]) or self._hidden[-1] for f in bm.faces],
            plate=[(*lo[lp].uv, *lo[ls].uv) for f in bm.faces for lo in f.loops],
            has_uv=[f[hp] for f in bm.faces], edge=[f[ed] for f in bm.faces],
            bone=self._bone[-1], smooth=smooth,
            expose=self._expose[-1] if expose is None else expose)
        bm.free()
        self.pieces.append(piece)
        return piece

    # -- plates -------------------------------------------------------------
    def plate(self, P, us=5, vs=4, t=.03, trim=.0, rise=None, mat="ivory", tmat="gold",
              back_mat="dark", bevel=.005, sides="LRTB", flip=False, back=True, rivets=None,
              rivet_r=.012, rivet_mat="gold", smooth=40, inlay=True, walls="LRTB",
              rivet_segs=None, expose=None):
        """Armour plate on the patch P(u, v); u runs to the character's left, v downwards.

        trim: width of the raised metal border on the given sides (Left, Right, Top, Bottom of
        the u/v domain). rivets: list of (u, v). us/vs: count or explicit parameters (put creases
        there). Returns a sampler place(u, v, off) -> Matrix with +Z on the surface normal.
        walls: sides that get an outer side wall; leave out covered ones on crowd models.
        """
        us = linspace(0, 1, us) if isinstance(us, int) else list(us)
        vs = linspace(0, 1, vs) if isinstance(vs, int) else list(vs)
        rise = trim * .35 if rise is None else rise
        sgn = -1 if flip else 1

        def ulen(v):
            q = [P(x, v) for x in linspace(0, 1, 17)]
            return max(sum((a - b).length for a, b in zip(q, q[1:])), 1e-6)

        def vlen(u):
            q = [P(u, x) for x in linspace(0, 1, 17)]
            return max(sum((a - b).length for a, b in zip(q, q[1:])), 1e-6)

        L = trim > 0 and "L" in sides
        Rr = trim > 0 and "R" in sides
        Tt = trim > 0 and "T" in sides
        B = trim > 0 and "B" in sides
        ui = [("e", 0)] + ([("l", 0)] if L else []) + [("m", x) for x in us[1:-1]] \
            + ([("r", 1)] if Rr else []) + [("e", 1)]
        vi = [("e", 0)] + ([("l", 0)] if Tt else []) + [("m", x) for x in vs[1:-1]] \
            + ([("r", 1)] if B else []) + [("e", 1)]

        def res(tag, x, lo, hi):
            if tag == "e":
                return x
            if tag == "l":
                return lo
            if tag == "r":
                return 1 - hi
            return min(max(x, lo * 1.25 if lo else 0), 1 - (hi * 1.25 if hi else 0)) \
                if (x < lo * 1.25 or x > 1 - hi * 1.25) else x

        NU, NV = len(ui), len(vi)
        UV = [[None] * NV for _ in range(NU)]
        ulens = [ulen(x) for _, x in vi]
        vlens = [vlen(x) for _, x in ui]
        for i, (tu, xu) in enumerate(ui):
            for j, (tv, xv) in enumerate(vi):
                iu = min(trim / ulens[j], .3)
                iv = min(trim / vlens[i], .3)
                UV[i][j] = (res(tu, xu, iu if L else 0, iu if Rr else 0),
                            res(tv, xv, iv if Tt else 0, iv if B else 0))

        def normal(u, v):
            e = 2e-3
            du = P(min(u + e, 1), v) - P(max(u - e, 0), v)
            dv = P(u, min(v + e, 1)) - P(u, max(v - e, 0))
            n = dv.cross(du)
            if n.length < 1e-12:
                u2, v2 = lerp(u, .5, .05), lerp(v, .5, .05)
                du = P(u2 + e, v2) - P(u2 - e, v2)
                dv = P(u2, v2 + e) - P(u2, v2 - e)
                n = dv.cross(du)
            return n.normalized() * sgn

        verts, faces, mats, hid = [], [], [], []
        puv, psize = [], []
        pw, ph = sum(ulens) / len(ulens), sum(vlens) / len(vlens)
        cache = {}
        O = [[P(*UV[i][j]) for j in range(NV)] for i in range(NU)]
        N = [[normal(*UV[i][j]) for j in range(NV)] for i in range(NU)]

        def vid(kind, i, j):
            key = (kind, i, j)
            if key not in cache:
                d = {"lo": 0, "hi": rise, "bk": -t}[kind]
                cache[key] = len(verts)
                verts.append(O[i][j] + N[i][j] * d)
                puv.append((UV[i][j][0] * pw, UV[i][j][1] * ph))
            return cache[key]

        def is_trim(i, j):
            return ((L and i == 0) or (Rr and i == NU - 2) or (Tt and j == 0) or (B and j == NV - 2))

        level = [["hi" if is_trim(i, j) else "lo" for j in range(NV - 1)] for i in range(NU - 1)]
        both = {}
        for i in range(NU - 1):
            for j in range(NV - 1):
                for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                    both.setdefault((a, b), set()).add(level[i][j])

        flat = []                  # False: side wall, gets box projection instead of plate UV

        def face(ids, mname, h=False, side=False):
            faces.append(ids if sgn > 0 else ids[::-1])
            mats.append(mname)
            hid.append(h)
            psize.append((pw, ph) if inlay and trim and mname == mat and not h else None)
            flat.append(not side)

        def wall(a, b, k, mname):
            """Outer side wall below the top edge a->b (top face uses a->b)."""
            ids = [vid(k, *b), vid(k, *a)]
            if k == "hi" and "lo" in both[a] and len(both[a]) == 2:
                ids.append(vid("lo", *a))
            ids += [vid("bk", *a), vid("bk", *b)]
            if k == "hi" and "lo" in both[b] and len(both[b]) == 2:
                ids.append(vid("lo", *b))
            face(ids, mname, side=True)

        for i in range(NU - 1):
            for j in range(NV - 1):
                k = level[i][j]
                mname = tmat if k == "hi" else mat
                q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                face([vid(k, *c) for c in q], mname)
                if back:
                    face([vid("bk", *c) for c in reversed(q)], back_mat, True)
                for (a, b), (ni, nj), sd in (((q[0], q[1]), (i - 1, j), "L"), ((q[1], q[2]), (i, j + 1), "B"),
                                             ((q[2], q[3]), (i + 1, j), "R"), ((q[3], q[0]), (i, j - 1), "T")):
                    if not (0 <= ni < NU - 1 and 0 <= nj < NV - 1):
                        if sd in walls:
                            wall(a, b, k, mname)
                    elif k == "hi" and level[ni][nj] == "lo":
                        face([vid("hi", *b), vid("hi", *a), vid("lo", *a), vid("lo", *b)], tmat, side=True)
        self.add(verts, faces, mats, bevel=bevel, hidden=hid, smooth=smooth, puv=puv, psize=psize,
                 flat=flat, expose=expose)
        if trim and tmat != mat:
            self.pieces[-1]["bead"] = self.mats.index(tmat)     # border shades as one rolled bead
        from .palette import SURFACES
        armour = not self.env and SURFACES.get(mat, (0, ""))[1] == "paint"      # tears with border, back and rivets
        self.pieces[-1]["armour"] = armour

        def place(u, v, off=0.0):
            p, n = P(u, v), normal(u, v)
            m = aim(p + n * off, p + n * (off + 1), up=(0, 0, 1))
            return m
        self.pieces[-1]["plate_at"] = lambda u, v, m=self._m[-1]: m @ place(u, v)
        self.pieces[-1]["plate_size"] = (pw, ph)
        for (u, v) in rivets or ():
            self.rivet(place(u, v), rivet_r, rivet_mat, segs=rivet_segs or self.rivet_segs)
            self.pieces[-1]["armour"] = armour
        return place

    # -- solids -------------------------------------------------------------
    def rivet(self, m, r=.012, mat="gold", segs=7):
        prof = [(r, 0), (r * .92, r * .38), (r * .5, r * .66)]
        with self.at(m if isinstance(m, Matrix) else T(*m)):
            self.lathe(prof + [(0, r * .74)], segs=segs, mat=mat, bevel=0, caps=(False, False))

    def lathe(self, prof, segs=16, mat="dark", bevel=0.0, caps=(True, True), mats=None, arc=360,
              smooth=40, angle=30):
        """Revolve [(radius, z), ...] about local Z, listed bottom to top. mats: per segment."""
        verts, faces, fm = [], [], []
        full = arc >= 360
        n = segs if full else segs + 1
        ring = []
        for r, z in prof:
            if r < 1e-7:
                ring.append([len(verts)])
                verts.append((0, 0, z))
            else:
                ring.append(list(range(len(verts), len(verts) + n)))
                for k in range(n):
                    a = math.radians(arc) * k / segs
                    verts.append((r * math.cos(a), r * math.sin(a), z))
        for q in range(len(prof) - 1):
            A, B = ring[q], ring[q + 1]
            mname = mats[q] if mats else mat
            for k in range(segs):
                k2 = (k + 1) % n if full else k + 1
                a0, a1 = A[k % len(A)], A[k2 % len(A)]
                b0, b1 = B[k % len(B)], B[k2 % len(B)]
                f = list(dict.fromkeys([a0, a1, b1, b0]))
                if len(f) > 2:
                    faces.append(f)
                    fm.append(mname)
        if full and caps[0] and len(ring[0]) > 1:
            faces.append(ring[0][::-1])
            fm.append(mats[0] if mats else mat)
        if full and caps[1] and len(ring[-1]) > 1:
            faces.append(ring[-1])
            fm.append(mats[-1] if mats else mat)
        return self.add(verts, faces, fm, bevel=bevel, smooth=smooth, angle=angle)

    def cyl(self, a, b, r, r2=None, segs=14, mat="dark", bevel=.004, caps=(True, True)):
        """Cylinder or cone from point a to point b."""
        a, b = V(a), V(b)
        with self.at(aim(a, b)):
            return self.lathe([(r, 0), (r if r2 is None else r2, (b - a).length)], segs=segs,
                              mat=mat, bevel=bevel, caps=caps)

    def loft(self, rings, mat="dark", bevel=0.0, caps=(True, True), closed=True, mats=None,
             smooth=40, angle=30, inward=False):
        """Skin equal-length point rings (each counter-clockwise seen from the last ring).

        A body with both caps is turned outwards by itself, mirrored rings included; inward=True keeps a room.
        """
        n = len(rings[0])
        verts = [p for r in rings for p in r]
        faces, fm = [], []
        for q in range(len(rings) - 1):
            for k in range(n if closed else n - 1):
                k2 = (k + 1) % n
                faces.append([q * n + k, q * n + k2, (q + 1) * n + k2, (q + 1) * n + k])
                fm.append(mats[q] if mats else mat)
        if closed and caps[0]:
            faces.append(list(range(n))[::-1])
            fm.append(mats[0] if mats else mat)
        if closed and caps[1]:
            faces.append([(len(rings) - 1) * n + k for k in range(n)])
            fm.append(mats[-1] if mats else mat)
        if closed and caps[0] and caps[1] and not inward:
            c = sum((V(p) for p in verts), V((0, 0, 0))) / len(verts)
            q = [V(p) - c for p in verts]
            if sum(q[f[0]].dot(q[f[i]].cross(q[f[i + 1]])) for f in faces for i in range(1, len(f) - 1)) < 0:
                faces = [f[::-1] for f in faces]
        return self.add(verts, faces, fm, bevel=bevel, smooth=smooth, angle=angle)

    def tube(self, path, r, segs=8, mat="dark", caps=(True, True), squash=1.0, bevel=0.0):
        """Sweep a circle along a path; r is a number or one per point."""
        P = [V(p) for p in path]
        rr = [r] * len(P) if isinstance(r, (int, float)) else list(r)
        rings = []
        nrm = None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if nrm is None:
                nrm = t.orthogonal().normalized()
            nrm = (nrm - t * nrm.dot(t)).normalized()
            bi = t.cross(nrm)
            rings.append([p + (nrm * math.cos(2 * math.pi * k / segs)
                               + bi * math.sin(2 * math.pi * k / segs) * squash) * rr[i]
                          for k in range(segs)])
        return self.loft(rings, mat=mat, caps=caps, bevel=bevel)

    def hose(self, path, r, segs=8, mat="rubber", ribs=.0, rib_mat=None, n=8):
        """Hose along control points, optionally with ribs every `ribs` metres."""
        pts = bezier(path, n)
        self.tube(pts, r, segs, mat)
        if ribs:
            dist, acc = 0.0, ribs * .5
            for a, b in zip(pts, pts[1:]):
                d = (b - a).length
                while acc <= dist + d:
                    p = a.lerp(b, (acc - dist) / d)
                    with self.at(aim(p, p + (b - a))):
                        w = ribs * .22
                        self.lathe([(r * 1.02, -w), (r * 1.25, -w * .6), (r * 1.25, w * .6),
                                    (r * 1.02, w)], segs=segs, mat=rib_mat or mat,
                                   caps=(False, False))
                    acc += ribs
                dist += d

    def box(self, size, mat="dark", bevel=.006, taper=(1, 1), shear=(0, 0), center=True):
        """Box; taper scales the top face in x/y, shear shifts it."""
        sx, sy, sz = (s / 2 for s in size)
        z0, z1 = (-sz, sz) if center else (0, 2 * sz)
        tx, ty = taper
        ox, oy = shear
        vs = [(-sx, -sy, z0), (sx, -sy, z0), (sx, sy, z0), (-sx, sy, z0),
              (-sx * tx + ox, -sy * ty + oy, z1), (sx * tx + ox, -sy * ty + oy, z1),
              (sx * tx + ox, sy * ty + oy, z1), (-sx * tx + ox, sy * ty + oy, z1)]
        fs = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        return self.add(vs, fs, mat, bevel=bevel)

    def prism(self, outline, depth, mat="gold", bevel=.004, side_mat=None, back=True, taper=1.0,
              project=None):
        """Extrude a 2D outline (counter-clockwise, x/y) along local +Z by depth."""
        pts = [V((p[0], p[1], 0)) for p in outline]
        area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
        if area < 0:
            pts.reverse()
        n = len(pts)
        c = sum(pts, V()) / n
        top = [c + (p - c) * taper + V((0, 0, depth)) for p in pts]
        verts = pts + top
        if project:
            verts = [project(p) for p in verts]
        faces = [list(range(n, 2 * n))]
        mats = [mat]
        for k in range(n):
            k2 = (k + 1) % n
            faces.append([k, k2, n + k2, n + k])
            mats.append(side_mat or mat)
        if back:
            faces.append(list(range(n))[::-1])
            mats.append(side_mat or mat)
        return self.add(verts, faces, mats, bevel=bevel, angle=40, smooth=30)

    # -- mechanical details ---------------------------------------------------
    def piston(self, a, b, r=.03, split=.55, body="dark", rod="brass", segs=12):
        """Hydraulic cylinder from a to b; the rod side is polished brass."""
        a, b = V(a), V(b)
        L = (b - a).length
        s = L * split
        with self.at(aim(a, b)):
            self.lathe([(r * .7, 0), (r, r * .3), (r, s - r * .6), (r * 1.22, s - r * .5),
                        (r * 1.22, s), (r * .62, s + .001), (r * .62, L - r), (r * .9, L - r * .9),
                        (r * .9, L)], segs=segs, bevel=0,
                       mats=[body, body, body, rod, rod, rod, rod, body])

    def hub(self, m, r, w, mat="dark", ring="gold", bolts=6, segs=20, cap="dark"):
        """Joint disc on both ends of an axle: local Z is the axle, w the total width."""
        with self.at(m):
            for s in (1, -1):
                with self.at(R("X", 0 if s > 0 else 180)):
                    h = w / 2
                    self.lathe([(r, 0), (r, h * .78), (r * .9, h * .86), (r * .72, h * .86),
                                (r * .70, h * .74), (r * .46, h * .74), (r * .42, h),
                                (r * .2, h * 1.04)], segs=segs, caps=(False, True),
                               mats=[mat, mat, ring, ring, mat, cap, cap])
                    for k in range(bolts):
                        a = 2 * math.pi * k / bolts
                        self.rivet(T(r * .58 * math.cos(a), r * .58 * math.sin(a), h * .74),
                                   r * .07, ring, segs=6)

    def gem(self, w, h, d, mat="crystal", frame=None, fw=.02, fd=.03):
        """Diamond crystal facing local +Z, w wide, h tall, d deep; optional metal frame. Never tears."""
        with self.expose(0):
            self._gem(w, h, d, mat, frame, fw, fd)

    def _gem(self, w, h, d, mat="crystal", frame=None, fw=.02, fd=.03):
        o = [(0, h / 2), (-w / 2, 0), (0, -h / 2), (w / 2, 0)]
        k = .42
        vs = [(x, y, 0) for x, y in o] + [(x * k, y * k, d) for x, y in o]
        fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
        self.add(vs, fs, mat, bevel=min(w, h) * .018, angle=10, smooth=5)
        if frame:
            def off(q):
                # offset the diamond outline by q metres
                s = q * math.hypot(w, h) / (w * h) * 2
                return [(x * (1 + s), y * (1 + s)) for x, y in o]
            a, b_ = off(0), off(fw)
            c = off(fw * .45)
            rings = [[V((*p, -fd)) for p in b_], [V((*p, fd * .45)) for p in b_],
                     [V((*p, fd)) for p in c], [V((*p, fd * .25)) for p in a],
                     [V((*p, -fd * .2)) for p in a]]
            self.loft(rings, mat=frame, caps=(False, False), bevel=fw * .08, angle=12, smooth=20)

    # -- output ---------------------------------------------------------------
    def _surface_data(self, me, pl4, pid):
        """UVMap in metres, UV2 = plate size, colour attribute `surf` (AO, edge, id, random).

        Names come from palette.SURFACES, or from palette.ENV when the build was made with env=True.
        """
        from .palette import surface_id
        n = len(me.loops)
        vi = np.empty(n, "i")
        me.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(me.vertices) * 3, "f")
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[vi]
        cnt = np.array([p.loop_total for p in me.polygons])
        nr = np.repeat(np.array([p.normal[:] for p in me.polygons], "f"), cnt, axis=0)
        ax = np.abs(nr).argmax(axis=1)
        box = np.where((ax == 0)[:, None], co[:, [1, 2]],
                       np.where((ax == 1)[:, None], co[:, [0, 2]], co[:, [0, 1]]))
        has = np.repeat([h for p in self.pieces for h in p["has_uv"]], cnt).astype(bool)
        if self.env:               # triplanar surfaces ignore the UV: no seams, fewer vertices
            from .palette import ENV, TRI
            tri = np.array([ENV[m][2] == TRI for m in self.mats])
            fmt = np.concatenate([p["mats"] for p in self.pieces]).astype(int)
            box = np.where(np.repeat(tri[fmt], cnt)[:, None], co[:, [0, 2]] + co[:, [1, 1]] * .31, box)
        uv = np.where(has[:, None], pl4[:, :2], box)
        # glTF flips V; store it flipped so that the engine reads plain metres
        for nm, a in (("UVMap", uv), ("UV2", pl4[:, 2:4])):
            la = me.uv_layers.new(name=nm, do_init=False)
            la.data.foreach_set("uv", np.stack([a[:, 0], 1 - a[:, 1]], 1).astype("f").ravel())
        # UV3.x = tear exposure per vertex, zero inside the connector guard zones
        pcount = np.array([sum(len(f) for f in p["f"]) for p in self.pieces], "i")
        exp = np.repeat(np.array([self._exposure(p) for p in self.pieces], "f"), pcount)
        if len(exp) != n:
            exp = np.resize(exp, n)
        for M, rad, dep in self.guard:
            Mi = np.array(M.inverted(), "f")
            loc = co @ Mi[:3, :3].T + Mi[:3, 3]
            inside = (np.abs(loc[:, 2]) < dep) & (np.hypot(loc[:, 0], loc[:, 1]) < rad)
            exp = np.where(inside, 0.0, exp)
        # the other three values: place in the frame of the nearest wound (player mechs, else 0)
        wd = self._wound_data() if self.mech else np.zeros((n, 3), "f")
        la = me.uv_layers.new(name="UV3", do_init=False)
        la.data.foreach_set("uv", np.stack([exp, 1 - wd[:, 0]], 1).astype("f").ravel())
        la = me.uv_layers.new(name="UV4", do_init=False)   # second half of CUSTOM0 (RGBA float)
        la.data.foreach_set("uv", np.stack([wd[:, 1], 1 - wd[:, 2]], 1).astype("f").ravel())
        ids = np.array([surface_id(m, self.env) for m in self.mats])
        fm = np.concatenate([p["mats"] for p in self.pieces]).astype(int)
        rnd = np.random.default_rng(7).random(len(self.pieces) + 1)
        for k, p in enumerate(self.pieces):     # piece["rnd"]: same tone on fragments of one plate
            rnd[k] = p.get("rnd", rnd[k])
        col = np.ones((n, 4), "f")
        col[:, 1] = np.repeat([e for p in self.pieces for e in p["edge"]], cnt)
        if any("edge_loop" in p for p in self.pieces):      # rocks: smooth wear per face corner
            col[:, 1] = np.concatenate([p["edge_loop"] if "edge_loop" in p else
                                        np.repeat(p["edge"], [len(f) for f in p["f"]]) for p in self.pieces])
        col[:, 2] = np.repeat(ids[fm], cnt) / 255
        col[:, 3] = np.round(np.repeat(rnd[pid], cnt) * 255) / 255
        ca = me.color_attributes.new("surf", "FLOAT_COLOR", "CORNER")
        ca.data.foreach_set("color", col.ravel())
        me.color_attributes.active_color = ca

    def tris(self):
        return sum(len(f) - 2 for p in self.pieces for f in p["f"])

    def to_object(self, collection=None):
        """Join all pieces into one mesh object with bone vertex groups and face attributes."""
        import importlib
        from . import mats as M
        vs, fs, fm, hid, bone, sm = [], [], [], [], [], []
        bead = []
        base = 0
        names = []
        pid = []
        for k, p in enumerate(self.pieces):
            vs.append(p["v"])
            fs += [[i + base for i in f] for f in p["f"]]
            fm += p["mats"]
            hid += p["hidden"]
            pid += [k] * len(p["f"])
            if p["bone"] not in names:
                names.append(p["bone"])
            bone += [names.index(p["bone"])] * len(p["v"])
            sm += [p["smooth"]] * len(p["f"])
            bead += [p.get("bead", -1) == m for m in p["mats"]]
            base += len(p["v"])
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(np.concatenate(vs).tolist(), [], fs)
        for n in self.mats:
            me.materials.append(M.plain("env_" + n) if self.env else M.get(n))
        me.polygons.foreach_set("material_index", fm)
        a = me.attributes.new("hid", "BOOLEAN", "FACE")
        a.data.foreach_set("value", hid)
        a = me.attributes.new("piece", "INT", "FACE")
        a.data.foreach_set("value", pid)
        pl4 = np.array([c for p in self.pieces for c in p["plate"]], "f")
        self._surface_data(me, pl4, pid)
        for nm, cols in (("plate", slice(0, 2)), ("psize", slice(2, 4))):
            la = me.attributes.new(nm, "FLOAT2", "CORNER")
            la.data.foreach_set("vector", pl4[:, cols].ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(fs))
        # sharp edges by per-piece angle
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for e in bm.edges:
            if len(e.link_faces) == 2:
                lim = math.radians(min(sm[f.index] for f in e.link_faces))
                e.smooth = e.calc_face_angle(0) < lim or all(bead[f.index] for f in e.link_faces)
        bm.to_mesh(me)
        bm.free()
        me.validate()
        ob = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        bone = np.array(bone)
        for k, n in enumerate(names):
            both = n.split("+")     # "tail_1+tail_2": a stiff piece that turns half way between two bones
            for part in both:
                g = ob.vertex_groups.get(part) or ob.vertex_groups.new(name=part)
                g.add(np.nonzero(bone == k)[0].tolist(), 1.0 / len(both), "REPLACE")
        mod = ob.modifiers.new("WN", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        mod.weight = 60
        return ob
