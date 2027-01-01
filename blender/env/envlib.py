"""Shared tools of the environment kit: noise, rock meshes, masonry, timber.

Surface names come from palette.ENV. Everything ends in a geo.Build made with env=True.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

V = Vector


# ---------------------------------------------------------------- noise (numpy, vectorised)
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263)
         + iz.astype(np.uint32) * np.uint32(2147483647) + np.uint32(seed * 1274126177 & 0xffffffff))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = (h ^ (h >> np.uint32(16))) * np.uint32(2246822519)
    return h ^ (h >> np.uint32(13))


def perlin(p, seed=0):
    """Gradient noise, about -1..1. p: (n, 3)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    with np.errstate(over="ignore"):
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    h = _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
                    a = (h & np.uint32(1023)) / 1024 * 2 * np.pi
                    z = ((h >> np.uint32(10)) & np.uint32(1023)) / 511.5 - 1
                    r = np.sqrt(np.maximum(0, 1 - z * z))
                    g = (r * np.cos(a) * (f[:, 0] - dx) + r * np.sin(a) * (f[:, 1] - dy) + z * (f[:, 2] - dz))
                    w = (np.where(dx, u[:, 0], 1 - u[:, 0]) * np.where(dy, u[:, 1], 1 - u[:, 1])
                         * np.where(dz, u[:, 2], 1 - u[:, 2]))
                    out = out + g * w
    return out * 1.5


def fbm(p, freq=1.0, octaves=4, gain=.5, seed=0):
    p = np.asarray(p, float) * freq
    out, a, s = 0, 1.0, 0
    for k in range(octaves):
        out = out + perlin(p * 2 ** k + k * 17.3, seed + k) * a
        s += a
        a *= gain
    return out / s


def cells(p, freq=1.0, seed=0):
    """Worley noise: (distance to the nearest point, second minus first, random value of the cell)."""
    p = np.asarray(p, float) * freq
    i = np.floor(p).astype(np.int64)
    f1, f2 = np.full(len(p), 9.0), np.full(len(p), 9.0)
    idv = np.zeros(len(p))
    with np.errstate(over="ignore"):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = i + (dx, dy, dz)
                    q = np.stack([(_hash(c[:, 0], c[:, 1], c[:, 2], seed + s) & np.uint32(65535)) / 65536
                                  for s in (1, 2, 3)], 1)
                    d = np.linalg.norm(c + q - p, axis=1)
                    r = (_hash(c[:, 0], c[:, 1], c[:, 2], seed + 9) & np.uint32(65535)) / 65536
                    near = d < f1
                    f2 = np.where(near, f1, np.minimum(f2, d))
                    idv = np.where(near, r, idv)
                    f1 = np.where(near, d, f1)
    return f1, f2 - f1, idv


def facets(p, freq=1.0, seed=0, tilt=.5, step=.5):
    """Piecewise flat offset: every Worley cell is a plane with its own level and slope."""
    p = np.asarray(p, float) * freq
    i = np.floor(p).astype(np.int64)
    f1 = np.full(len(p), 9.0)
    out = np.zeros(len(p))
    with np.errstate(over="ignore"):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = i + (dx, dy, dz)
                    h = [(_hash(c[:, 0], c[:, 1], c[:, 2], seed + s) & np.uint32(65535)) / 65536 for s in range(7)]
                    e = p - (c + np.stack(h[:3], 1))
                    d = np.linalg.norm(e, axis=1)
                    o = (h[3] - .5) * 2 * step + (e * (np.stack(h[4:7], 1) - .5) * 2 * tilt).sum(1)
                    near = d < f1
                    out = np.where(near, o, out)
                    f1 = np.where(near, d, f1)
    return out


def n1(x, freq=1.0, seed=0, octaves=3):
    """Noise of one number (for crowns, jitter along a wall)."""
    return float(fbm(np.array([[x, seed * 3.7, .5]]), freq, octaves, .55, seed)[0])


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- rock meshes
def simplify(verts, faces, tris, planar=True):
    """Decimate to a triangle count; keeps creases better than any regular grid does."""
    me = bpy.data.meshes.new("tmp")
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate()
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    have = sum(len(p.vertices) - 2 for p in me.polygons)
    if have > tris:
        m = ob.modifiers.new("d", "DECIMATE")
        m.ratio = tris / have
        m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bm = bmesh.new()
    bm.from_mesh(me2)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.verts.index_update()
    out = (np.array([tuple(v.co) for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(me2)
    return out


def add_rock(b, verts, faces, mat="rock", smooth=34, wear=1.0):
    """Adds a rock mesh and marks its convex ridges as worn (COLOR.g). mat may be a list per face."""
    p = b.add(verts, faces, mat, smooth=smooth)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in p["v"]]
    for f in p["f"]:
        bm.faces.new([vs[i] for i in f])
    bm.normal_update()
    w = np.zeros(len(vs))
    bm.verts.index_update()
    for i, v in enumerate(bm.verts):
        s = [e.calc_face_angle_signed(0) for e in v.link_edges if len(e.link_faces) == 2]
        if s:
            w[i] = max(0.0, max(s) * .75 + sum(s) / len(s) * 1.2)
    bm.free()
    w = np.clip((w - .30) / .75, 0, 1) * wear
    p["edge_loop"] = np.array([w[i] for f in p["f"] for i in f])
    return p


def ico(n):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=n, radius=1)
    v = np.array([tuple(x.co) for x in bm.verts])
    f = [[x.index for x in q.verts] for q in bm.faces]
    bm.free()
    return v, f


# ---------------------------------------------------------------- masonry
def _quad_piece(b, verts, faces, mat, edges, uv=None, smooth=20):
    """Adds quads whose corners are not shared; uv: metres per vertex or None for box mapping."""
    p = b.add(verts, faces, mat, smooth=smooth,
              puv=uv, psize=None if uv is None else [None] * len(faces),
              flat=None if uv is None else [True] * len(faces))
    if len(p["edge"]) == len(edges):
        p["edge"] = list(edges)
    return p


class Wall:
    """Masonry made of single stones on a local sheet: x along the wall, z up, y through it.

    The outer face looks to -y. `fn(x, y, z)` bends the sheet (round towers, tapering). The crown is
    a function x -> height; stones above it are missing, the rubble core behind them shows.
    openings: list of Opening. detail "full" models every stone, "edge" only those near crowns,
    openings and corners and leaves the rest to the ashlar texture (courses of 0.5 m match it).
    """

    def __init__(self, b, length, height, thick=1.0, seed=1, crown=None, fn=None, openings=(),
                 course=(.36, .62), block=(.58, 1.30), detail="full", sides="FB", ends="flat", x0=None, z0=0.0,
                 joint=.014, depth=.020, stone="limestone", core="core", flat="ashlar", band=(), loose=.0,
                 rough=1.0, dx=.4, near=.9, back_detail=None, foot=0.0, gaps=0.0,
                 core_stones=1.0, sink=.16, dz=5.0, radius=None, chips=1.0, mortar_step=.7):
        self.b, self.L, self.H, self.t = b, length, height, thick
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.crown = crown or (lambda x: height)
        self.fn = fn or (lambda x, y, z: V((x, y, z)))
        self.openings = sorted(openings, key=lambda o: o.z)
        self.block, self.joint, self.depth = block, joint, depth
        self.stone, self.core_m, self.flat_m = stone, core, flat
        self.detail, self.back_detail = detail, back_detail or detail
        self.x0 = -length / 2 if x0 is None else x0
        self.z0 = z0
        self.rough, self.near, self.loose, self.gaps = rough, near, loose, gaps
        self.ends = ends if isinstance(ends, (tuple, list)) else (ends, ends)
        self.band, self.dz, self.radius = band, dz, radius     # radius of a round tower: flat stones move out by their rise
        self.chips, self.mortar_step = chips, mortar_step      # broken arrises per stone, rows of the uneven mortar
        self.chip_rng = np.random.default_rng(seed + 900)
        self.sink = sink                 # the core ends this much below the crown line, the stones stand out
        zs = [z0]
        while zs[-1] < height - 1e-6:
            zs.append(zs[-1] + (.5 if detail == "edge" else self.rng.uniform(*course)))
        if detail != "edge":
            k = (height - z0) / (zs[-1] - z0)
            zs = [z0 + (z - z0) * k for z in zs]
        self.zs = zs
        self.cov = {-1: [], 1: []}       # where a dressed stone covers the core
        self.core(dx, foot)
        for side in sides:
            self.face(side)
        if crown and core_stones:
            self.rubble_edge(core_stones)
        for o in self.openings:
            o.ring(self)

    # -- solid intervals
    def holes(self, za, zb):
        return [iv for iv in (o.interval(za, zb) for o in self.openings) if iv]

    def crown_at(self, x):
        return min(self.crown(x), self.H)

    def face(self, side):
        rng, s = self.rng, (-1 if side == "F" else 1)
        x1 = self.x0 + self.L
        for k in range(len(self.zs) - 1):
            za, zb = self.zs[k], self.zs[k + 1]
            x = self.x0
            cuts = [x]
            first = True
            while x < x1 - 1e-6:
                w = rng.uniform(*self.block) * (rng.uniform(.5, .8) if first and k % 2 else 1)
                first = False
                if x1 - x - w < self.block[0] * .7:
                    w = x1 - x
                cuts.append(x + w)
                x += w
            spans = []
            holes = self.holes(za, zb)
            for a, c in zip(cuts, cuts[1:]):
                parts = [(a, c, a <= self.x0 + 1e-6, c >= x1 - 1e-6, False, False)]
                for h0, h1 in holes:
                    nxt = []
                    for (p, q, l, r, jl, jr) in parts:
                        if h1 <= p or h0 >= q:
                            nxt.append((p, q, l, r, jl, jr))
                            continue
                        if h0 - p > .10:
                            nxt.append((p, h0, l, False, jl, True))
                        if q - h1 > .10:
                            nxt.append((h1, q, False, r, True, jr))
                    parts = nxt
                spans += parts
            for (a, c, el, er, jl, jr) in spans:
                mid = (a + c) / 2
                top = min(self.crown_at(a * .8 + c * .2), self.crown_at(a * .2 + c * .8))
                if zb > top + .24 * (zb - za) + (rng.uniform(-.16, .34) if top < self.H - .02 else .1):
                    continue
                free = top < self.H - .02 and zb > top - self.near * .75
                if self.gaps and rng.random() < self.gaps:
                    continue
                if free and rng.random() < self.loose:
                    continue
                if side == "B" and self.back_detail == "free" and not (free or jl or jr):
                    continue
                edge = free or jl or jr or (el and self.ends[0] != "none") or (er and self.ends[1] != "none")
                det = self.detail if side == "F" else self.back_detail
                if det == "edge" and not edge and not zb > top - .30:
                    near_o = any(o.near(mid, (za + zb) / 2, self.near) for o in self.openings)
                    if not near_o and rng.random() > .05:
                        continue
                self.stone_at(s, a, c, za, zb, edge, el, er, jl or jr, free)

    def covered(self, s, x, z, w, h):
        return any(a < x + w and c > x - w and za < z + h and zb > z - h for a, c, za, zb in self.cov[s])

    def spall(self, cor, k):
        """Damage along the arrises: per edge a list of (x, z on the edge, x, z set back, depth)."""
        rng = self.chip_rng
        out = [[], [], [], []]
        for i in range(4):
            (x0, z0), (x1, z1) = cor[i], cor[(i + 1) % 4]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < .26 or rng.random() > (.34, .18, .30, .18)[i] * k:
                continue
            w = min(rng.uniform(.07, .26), L * .55)
            t = rng.uniform(.10 * L, .90 * L - w)
            d = rng.uniform(.012, .030) + .10 * w
            ux, uz = (x1 - x0) / L, (z1 - z0) / L
            m = rng.uniform(.2, .45)
            for q, e in ((0, 0), (m, 1), (m + rng.uniform(.15, .4), rng.uniform(.5, 1)), (1, 0)):
                u = t + w * q
                p = (x0 + ux * u, z0 + uz * u)
                out[i].append((*p, p[0] - uz * d * e, p[1] + ux * d * e, d * e))
        return out

    def stone_at(self, s, a, c, za, zb, full, el, er, jamb, free):
        rng, j = self.rng, self.joint
        self.cov[s].append((a, c, za, zb))
        r = self.rough
        out = rng.uniform(-.014, .030) * r + (.02 if jamb else 0) - (.03 if rng.random() < .07 * r else 0)
        if self.radius:
            out += (c - a) ** 2 / (8 * self.radius) * (1 if s < 0 else 0) + .006
        ch = rng.uniform(.009, .020) * (1.4 if free else 1)
        hy = self.t / 2
        dp = (hy - .02) if full else 0
        a2, c2 = a + (0 if el and not full else j / 2), c - (0 if er and not full else j / 2)
        z2, z3 = za + j / 2, zb - j / 2
        if free:
            z3 -= rng.uniform(0, .05)
        tilt = rng.uniform(-1, 1, 4) * .009 * r
        jit = (rng.random((4, 2)) - .5) * (.045 if free else .016) * r
        yb = s * (hy - self.depth)                       # joint depth
        yf = s * (hy + out)
        cor = [(a2, z2), (c2, z2), (c2, z3), (a2, z3)]
        cor = [(x + jit[i][0], z + jit[i][1]) for i, (x, z) in enumerate(cor)]
        # some corners are knocked off
        chip = [rng.uniform(.03, .10) * min(1, r) if rng.random() < (.34 if free else .17) * min(r, 1.3) else 0 for _ in range(4)]
        inn = [(x + (ch + chip[i] * 1.2) * (1 if i in (0, 3) else -1), z + (ch + chip[i]) * (1 if i < 2 else -1))
               for i, (x, z) in enumerate(cor)]
        vs, fs, ed = [], [], []

        def quad(pts, e):
            n = len(vs)
            vs.extend(self.fn(*p) for p in (pts if s < 0 else pts[::-1]))
            fs.append(list(range(n, n + len(pts))))
            ed.append(e)
        F = [(x, yf + s * tilt[i], z) for i, (x, z) in enumerate(inn)]
        B = [(x, yf - s * ch * .9, z) for x, z in cor]
        lean = self.detail == "edge" and not full          # large buildings: joint and arris in one face
        notch = self.spall(cor, self.chips * r * (1.5 if free else 1)) if self.detail == "full" else [[]] * 4
        Fn, Bn = [], []                                    # per edge the extra points of a broken arris
        for i in range(4):
            i2 = (i + 1) % 4
            nx, nz = ((0, 1), (-1, 0), (0, -1), (1, 0))[i]
            fl, bl = [], []
            for (x, z, xi, zi, d) in notch[i]:
                t = math.hypot(x - cor[i][0], z - cor[i][1]) / math.hypot(cor[i2][0] - cor[i][0], cor[i2][1] - cor[i][1])
                fl.append((xi + nx * ch, yf + s * (tilt[i] * (1 - t) + tilt[i2] * t), zi + nz * ch))
                bl.append((x, yf - s * min(ch * .9 + d * .8, self.depth + .02), z))
            Fn.append(fl)
            Bn.append(bl)
        quad([p for i in range(4) for p in [F[i]] + Fn[i]], 0)
        for i in range(0 if not lean else 4, 4):
            i2 = (i + 1) % 4
            lo, hi = [B[i]] + Bn[i] + [B[i2]], [F[i]] + Fn[i] + [F[i2]]
            for q in range(len(lo) - 1):
                quad([lo[q], lo[q + 1], hi[q + 1], hi[q]], 1)
        D = [(x, s * (hy - dp), z) for x, z in cor] if full else [(x, yb - s * .045, z) for x, z in cor]
        for i in range(0 if lean or jamb else 1, 4):       # the bed face below is never seen
            i2 = (i + 1) % 4
            quad([D[i], D[i2], F[i2], F[i]] if lean else [D[i], D[i2], B[i2]] + Bn[i][::-1] + [B[i]], 0)
        if free:
            quad(D[::-1], 0)
        mat = self.stone
        for z, h, m in self.band:
            if abs((za + zb) / 2 - z) < h:
                mat = m
        _quad_piece(self.b, vs, fs, mat, ed, smooth=28)

    def core(self, dx, foot):
        """Rubble core with the mortar plane behind the stones; in "edge" detail it is the ashlar face."""
        x1 = self.x0 + self.L
        marks = {self.x0, x1}
        for o in self.openings:
            marks |= set(o.marks())
        marks = sorted(m for m in marks if self.x0 - 1e-6 <= m <= x1 + 1e-6)
        xs = [marks[0]]
        for m in marks[1:]:
            n = max(1, round((m - xs[-1]) / dx))
            a = xs[-1]
            xs += [a + (m - a) * (i + 1) / n for i in range(n)]
        rng = self.rng
        tops = []
        for x in xs:
            c = self.crown_at(min(max(x, self.x0 + .01), x1 - .01))
            broken = c < self.H - .02
            tops.append([max(self.z0 + .02, c + (rng.uniform(-.24, .16) - self.sink if broken else -self.depth))
                         for _ in range(3)])
        hy = self.t / 2 - self.depth
        full = self.detail == "full"
        r2 = np.random.default_rng(self.seed + 70)
        back = [[0.0, 0.0, 0.0] for _ in xs]               # the core recedes where the wall is torn
        for i, x in enumerate(xs):
            held = (i == 0 and self.ends[0] != "none") or (i == len(xs) - 1 and self.ends[1] != "none")
            if full and not held and self.crown_at(min(max(x, self.x0 + .01), x1 - .01)) < self.H - .02:
                back[i] = [min(.26, self.t * .24) * r2.uniform(.25, 1), 0.0, min(.26, self.t * .24) * r2.uniform(.25, 1)]
        ys = (-hy, 0.0, hy)
        yt = [(-hy + q[0], 0.0, hy - q[2]) for q in back]

        def mortar(x, z):                                  # flush in places, washed out in others
            q = n1(x * 1.1 + z * 2.7 + 5.3 * self.seed, .8, self.seed + 71)
            return (.012 * q - .030 * max(0.0, q - .12) / .5) if full else 0.0
        for det, s in ((self.detail, -1), (self.back_detail, 1)):
            mat = self.flat_m if det in ("edge", "free") else self.core_m
            vs, fs, uv, ms = [], [], [], []
            side = 0 if s < 0 else 2
            yy = s * (hy + (self.depth * .75 if det in ("edge", "free") else 0))
            for i in range(len(xs) - 1):
                a, c = xs[i], xs[i + 1]
                for (b0, b1, t0, t1) in self.solid(a, c, tops[i][0 if s < 0 else 2], tops[i + 1][0 if s < 0 else 2]):
                    if det == "full":
                        torn = back[i][side] + back[i + 1][side] > 0 and t0 == tops[i][side]
                        lim = min(t0, t1) - (.75 if torn else .3)
                        lev = [(b0, b1)] + [(g, g) for g in np.arange(self.z0 + .6, lim, self.mortar_step) if g > max(b0, b1) + .25]
                        if torn and lim > max(b0, b1) + .1:
                            lev.append((t0 - .5, t1 - .5))
                        lev.append((t0, t1))
                        for q, ((l0, l1), (h0, h1)) in enumerate(zip(lev, lev[1:])):
                            y = lambda k, z, top: s * (hy + mortar(xs[k], z) - (back[k][side] if top and torn else 0))
                            last = q == len(lev) - 2
                            pts = [(a, y(i, l0, False), l0), (c, y(i + 1, l1, False), l1), (c, y(i + 1, h1, last), h1), (a, y(i, h0, last), h0)]
                            pts = pts if s < 0 else pts[::-1]
                            n = len(vs)
                            vs += [self.fn(*p) for p in pts]
                            fs.append([n, n + 1, n + 2, n + 3])
                            ms.append(self.core_m if last and torn else "mortar")
                        continue
                    m = max(1, int(max(t0 - b0, t1 - b1) / self.dz + .5))
                    lev = [(b0 + (t0 - b0) * q / m, b1 + (t1 - b1) * q / m) for q in range(m + 1)]
                    if det in ("edge", "free") and min(t0 - b0, t1 - b1) > 2.5 and self.dz < 10:       # keeps the shade of merlons short
                        lev.insert(-1, (t0 - .7, t1 - .7))
                    for (l0, l1), (h0, h1) in zip(lev, lev[1:]):
                        pts = [(a, yy, l0), (c, yy, l1), (c, yy, h1), (a, yy, h0)]
                        pts = pts if s < 0 else pts[::-1]
                        n = len(vs)
                        vs += [self.fn(*p) for p in pts]
                        uv += [(p[0] * -s + 9.3 * self.seed % 4, p[2] - foot) for p in pts]
                        fs.append([n, n + 1, n + 2, n + 3])
            if fs:
                _quad_piece(self.b, vs, fs, ms or mat, [0] * len(fs), uv=uv or None, smooth=30)
        # crown, undersides and ends
        vs, fs = [], []

        def quad(*pts):
            n = len(vs)
            vs.extend(self.fn(*p) for p in pts)
            fs.append([n, n + 1, n + 2, n + 3])
        for i in range(len(xs) - 1):
            a, c = xs[i], xs[i + 1]
            iv = self.solid(a, c, 0, 0, raw=True)
            for j in range(2):
                if iv[-1][3]:
                    quad((a, yt[i][j], tops[i][j]), (c, yt[i + 1][j], tops[i + 1][j]), (c, yt[i + 1][j + 1], tops[i + 1][j + 1]),
                         (a, yt[i][j + 1], tops[i][j + 1]))
            for (b0, b1, _, is_top) in iv:
                if b0 is not None and b0 > self.z0 + 1e-6:
                    quad((a, hy, b0), (c, hy, b1), (c, -hy, b1), (a, -hy, b0))
        for i, sgn in ((0, -1), (len(xs) - 1, 1)):
            if self.ends[0 if sgn < 0 else 1] == "none":
                continue
            x = xs[i] - sgn * self.depth
            for j in range(2):
                q = [(x, ys[j], self.z0), (x, ys[j + 1], self.z0), (x, ys[j + 1], tops[i][j + 1]), (x, ys[j], tops[i][j])]
                quad(*(q if sgn > 0 else q[::-1]))
        for o in self.openings:                # reveal behind the jamb stones
            for s in (-1, 1):
                x, z1 = o.x + s * (o.r + .03), min(o.z + o.h + .25, self.crown_at(o.x + s * o.r) - .1)
                if self.x0 < x < x1 and z1 > o.z:
                    q = [(x, -hy, o.z), (x, hy, o.z), (x, hy, z1), (x, -hy, z1)]
                    quad(*(q if s < 0 else q[::-1]))
        if fs:
            self.b.add(vs, fs, self.core_m, smooth=42)

    def rubble_edge(self, amount):
        """Small stones of the core along the break: they give the torn outline."""
        rng = np.random.default_rng(self.seed + 400)
        x, x1 = self.x0 + .08, self.x0 + self.L - .08
        last = self.crown_at(x)
        while x < x1:
            c = self.crown_at(x)
            slope = abs(c - last)
            last = c
            if c < self.H - .02 and not any(iv and iv[0] < x < iv[1] for iv in (o.interval(c - .6, c - .1) for o in self.openings)):
                for _ in range(int((1 + slope / .28) * amount * 1.6 + rng.random())):
                    s = rng.uniform(.16, .44) * np.array([1.2, .9, .66])
                    zz = c - self.sink - rng.uniform(-.04, .20) - rng.random() * slope
                    if zz < self.z0 + .2:
                        continue
                    y = rng.uniform(-1, 1) * max(.02, self.t / 2 - .10 - s[1] * .58)
                    if all(self.covered(q, x, zz + s[2] * .5, .02, .02) for q in (-1, 1)) and rng.random() < .8:
                        continue                          # hidden between the facings
                    p = self.fn(x, y, zz)
                    d = (self.fn(x + .05, y, zz) - p)
                    m = Matrix.Translation(p) @ euler(rng.normal() * .15, rng.normal() * .15, math.atan2(d.y, d.x) + rng.normal() * .35)
                    stone(self.b, m, s, self.stone if rng.random() < .8 else self.core_m, rng, chip=2, bevel=0)
                if amount > 1:             # the torn face: stones of the core stand out between the last courses
                    for sd in (-1, 1):
                        for _ in range(int(2.2 + slope / .16 + rng.random())):
                            s = rng.uniform(.18, .40) * np.array([1.15, .55, .8])
                            zz = c - self.sink - rng.uniform(.05, .75) - rng.random() * slope
                            if zz < self.z0 + .2:
                                continue
                            u = x + rng.uniform(-.1, .1)
                            if self.covered(sd, u, zz, s[0] * .36, s[2] * .36):
                                continue                  # only where the dressed stone is gone, and set back from its face
                            p = self.fn(u, sd * (self.t / 2 - rng.uniform(.035, .14) - s[1] * .5), zz)
                            d = self.fn(x + .05, 0, zz) - self.fn(x, 0, zz)
                            stone(self.b, Matrix.Translation(p) @ euler(rng.normal() * .07, rng.normal() * .13, math.atan2(d.y, d.x) + rng.normal() * .08),
                                  s, self.stone, rng, chip=2, bevel=0)
            x += rng.uniform(.16, .30)

    def solid(self, a, c, t0, t1, raw=False):
        """Solid parts of the column a..c as (bottom left, bottom right, top left, top right)."""
        out = [[self.z0, self.z0, t0, t1]]
        rawv = [[self.z0, self.z0, None, True]]
        for o in self.openings:
            cut = o.column(a, c)
            if not cut:
                continue
            (l0, l1), (h0, h1) = cut          # opening from l to h at the left and right edge
            if not out:
                break
            last = out.pop()
            if min(l0, l1) > self.z0 + .02:
                out.append([last[0], last[1], l0, l1])
            lr = rawv.pop()
            rawv.append([lr[0], lr[1], None, False])
            if h0 < t0 - .02 or h1 < t1 - .02:
                out.append([h0, h1, max(t0, h0), max(t1, h1)])
            rawv.append([h0, h1, None, True])
        return rawv if raw else out


class Opening:
    """Window, door or gate. arch: "round", "pointed", "flat" (lintel). Springs at z + h."""

    def __init__(self, x, z, w, h, arch="round", ring=.42, mats=("limestone",), n=None, sill=True, open_top=False,
                 missing=(), proud=.04):
        self.x, self.z, self.w, self.h, self.arch = x, z, w, h, arch
        self.ring_h, self.mats, self.n, self.sill = ring, mats, n, sill
        self.missing, self.proud = set(missing), proud
        self.r = w / 2
        self.rise = {"round": w / 2, "flat": 0, "pointed": w * .78}[arch]

    def top(self, x, extra=0.0):
        """Height of the opening at x, with the ring when extra is its thickness."""
        d = abs(x - self.x)
        r = self.r + extra
        if d >= r:
            return None
        if self.arch == "flat":
            return self.z + self.h + extra
        if self.arch == "round":
            return self.z + self.h + math.sqrt(r * r - d * d)
        # pointed: two arcs with the centre beyond the middle
        R = (self.r * self.r + self.rise ** 2) / (2 * self.r)
        cx = R - self.r
        return self.z + self.h + math.sqrt(max(0, (R + extra) ** 2 - (d + cx) ** 2))

    def steps(self):
        return max(7, int(self.r * 4) | 1)

    def marks(self):
        n = self.steps() if self.arch != "flat" else 2
        return [self.x - self.r * math.cos(math.pi * i / (n - 1)) for i in range(n)]

    def interval(self, za, zb):
        zm = (za + zb) / 2
        top = self.z + self.h + self.rise + self.ring_h
        if zb <= self.z + .05 or za >= top - .08:
            return None
        if zm <= self.z + self.h + (.0 if self.arch != "flat" else 0):
            return self.x - self.r, self.x + self.r
        lo, hi = 0.0, self.r + self.ring_h
        for _ in range(24):                   # half width where the ring is as high as the course
            m = (lo + hi) / 2
            t = self.top(self.x + m, self.ring_h)
            if t is not None and t > zm:
                lo = m
            else:
                hi = m
        return (self.x - lo, self.x + lo) if lo > .05 else None

    def near(self, x, z, d):
        return abs(x - self.x) < self.r + self.ring_h + d * .6 and self.z - d * .6 < z < self.z + self.h + self.rise + self.ring_h + d * .6

    def column(self, a, c):
        m = (a + c) / 2
        if not self.x - self.r < m < self.x + self.r:
            return None
        e = 1e-4
        t0, t1 = self.top(max(a, self.x - self.r + e)), self.top(min(c, self.x + self.r - e))
        up = .03 + (self.r * (1 - math.cos(math.pi / (self.steps() - 1) / 2)) * 1.6 if self.arch != "flat" else 0)
        return (self.z, self.z), (t0 + up, t1 + up)

    def ring(self, w):
        """Voussoirs, lintel and sill as single stones through the whole wall."""
        rng, b = w.rng, w.b
        hy = w.t / 2 + self.proud
        if self.sill and self.z > w.z0 + .1:
            block(b, [(self.x - self.r - .12, self.z - .20), (self.x + self.r + .12, self.z - .20),
                      (self.x + self.r + .12, self.z + .02), (self.x - self.r - .12, self.z + .02)],
                  -hy - .05, hy + .05, w.fn, w.stone, rng)
        if self.arch == "flat":
            z = self.z + self.h
            e = .28
            if 0 not in self.missing:
                block(b, [(self.x - self.r - e, z), (self.x + self.r + e, z), (self.x + self.r + e, z + self.ring_h),
                          (self.x - self.r - e, z + self.ring_h)], -hy, hy, w.fn, self.mats[0], rng)
            return
        z = self.z + self.h
        R = self.r if self.arch == "round" else (self.r ** 2 + self.rise ** 2) / (2 * self.r)
        for side in ((0,) if self.arch == "round" else (1, -1)):
            if self.arch == "round":
                a0, a1, cx = math.pi, 0.0, self.x
            else:
                cx = self.x - side * (R - self.r)
                a0, a1 = (0.0, math.acos((R - self.r) / R)) if side > 0 else (math.pi, math.pi - math.acos((R - self.r) / R))
            arc = abs(a1 - a0) * (R + self.ring_h / 2)
            n = self.n or max(3, round(arc / .42))
            if self.arch == "round" and n % 2 == 0:
                n += 1
            for k in range(n):
                if k in self.missing:
                    continue
                t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
                g = .010 / R * (1 if t1 > t0 else -1)
                t0, t1 = t0 + g, t1 - g
                key = self.arch == "round" and k == n // 2
                h = self.ring_h * (1.28 if key else rng.uniform(.92, 1.10))
                q = [(cx + R * math.cos(t0), z + R * math.sin(t0)), (cx + R * math.cos(t1), z + R * math.sin(t1)),
                     (cx + (R + h) * math.cos(t1), z + (R + h) * math.sin(t1)),
                     (cx + (R + h) * math.cos(t0), z + (R + h) * math.sin(t0))]
                p = .05 if key else rng.uniform(-.015, .025)
                block(b, q, -hy - p, hy + p, w.fn, self.mats[k % len(self.mats)], rng)


def block(b, quad, y0, y1, fn=None, mat="limestone", rng=None, ch=.018, jitter=.012):
    """Stone from a quad in the x/z plane, pushed from y0 to y1, chamfered on both faces."""
    fn = fn or (lambda x, y, z: V((x, y, z)))
    rng = rng or np.random.default_rng(1)
    area = sum(quad[i][0] * quad[(i + 1) % 4][1] - quad[(i + 1) % 4][0] * quad[i][1] for i in range(4))
    if area < 0:
        quad = quad[::-1]
    c = np.mean(quad, axis=0)
    q = [np.array(p) + (rng.random(2) - .5) * jitter * 2 for p in quad]

    def shrink(p):
        d = c - p
        n = np.linalg.norm(d)
        return p + d / max(n, 1e-6) * min(ch * 1.4, n * .4)
    inn = [shrink(p) for p in q]
    rings = [[(p[0], y0, p[1]) for p in inn], [(p[0], y0 + ch, p[1]) for p in q],
             [(p[0], y1 - ch, p[1]) for p in q], [(p[0], y1, p[1]) for p in inn]]
    vs, fs, ed = [], [], []

    def face(pts, e):
        n = len(vs)
        vs.extend(fn(*p) for p in pts)
        fs.append([n, n + 1, n + 2, n + 3])
        ed.append(e)
    face(rings[0], 0)
    face(rings[3][::-1], 0)
    for r in range(3):
        for i in range(4):
            i2 = (i + 1) % 4
            face([rings[r + 1][i], rings[r + 1][i2], rings[r][i2], rings[r][i]], 0 if r == 1 else 1)
    return _quad_piece(b, vs, fs, mat, ed, smooth=28)


def stone(b, m, size, mat="limestone", rng=None, chip=1, bevel=.018):
    """Loose dressed stone: a box with worn edges and one or two broken corners. m: Matrix."""
    rng = rng or np.random.default_rng(1)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V([c * s * (1 + rng.uniform(-.05, .05)) for c, s in zip(v.co, size)])
    for _ in range(chip):
        n = V(rng.normal(size=3))
        n = V([x / s for x, s in zip(n, size)]).normalized()
        d = sum(abs(n[i]) * size[i] / 2 for i in range(3)) * rng.uniform(.62, .86)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * d, plane_no=n, clear_outer=True)
        es = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if es:
            bmesh.ops.edgenet_fill(bm, edges=es)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    vs = [tuple(v.co) for v in bm.verts]
    fs = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    with b.at(m):
        return b.add(vs, fs, mat, bevel=min(bevel, min(size) * .16), angle=25, smooth=30)


def euler(x=0, y=0, z=0):
    return Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X")


def rubble(b, rng, spot, n, size=(.35, .9), mat="limestone", ground=None, chip=(0, 2), sink=.28, tilt=.5):
    """Fallen stones: spot(rng) -> (x, y). They lie flat-ish and sit partly in the ground."""
    for _ in range(n):
        x, y = spot(rng)
        s = rng.uniform(*size) * np.array([1.25, .85, .62]) * rng.uniform(.8, 1.2, 3)
        z = ground(x, y) if ground else 0.0
        m = Matrix.Translation((x, y, z + s[2] * (.5 - sink * rng.uniform(.3, 1)))) @ euler(
            rng.normal() * tilt * .5, rng.normal() * tilt * .5, rng.uniform(0, 6.28))
        stone(b, m, s, mat, rng, chip=int(rng.integers(chip[0], chip[1] + 1)))


def heap(b, rng, rx, ry, h, mat="core", res=.28, seed=1, flat=.0):
    """Low mound of small rubble and lime under the big stones. Returns ground(x, y)."""
    def ground(x, y):
        d = math.hypot(x / rx, y / ry)
        k = max(0.0, 1 - d) ** .85 if d < 1 else 0
        return h * k * (1 + .35 * n1(x * 1.3 + y * 2.1, .9, seed)) - .06
    nr, na = max(4, int(max(rx, ry) / res)), max(14, int(2.2 * (rx + ry) / res * .7))
    vs, fs = [(0, 0, ground(0, 0))], []
    for i in range(1, nr + 1):
        q = (i / nr) ** .9
        for k in range(na):
            a = 2 * math.pi * k / na
            w = 1 + .16 * n1(math.cos(a) * 1.7 + math.sin(a) * 2.9, 1.0, seed + 3)
            x, y = rx * q * w * math.cos(a), ry * q * w * math.sin(a)
            z = ground(x / w, y / w) + rng.uniform(-.05, .05) * (i < nr)
            vs.append((x, y, z if i < nr else -.12))
    for k in range(na):
        fs.append([0, 1 + k, 1 + (k + 1) % na])
    for i in range(nr - 1):
        for k in range(na):
            a, c = 1 + i * na + k, 1 + i * na + (k + 1) % na
            fs.append([a, a + na, c + na, c])
    b.add(vs, fs, mat, smooth=50)
    return ground


# ---------------------------------------------------------------- timber
def beam(b, p0, p1, w=.2, h=None, mat="timber", up=(0, 0, 1), ch=.012, taper=1.0, rng=None, sag=0.0, broken=(0, 0),
         segs=1):
    """Squared timber or board from p0 to p1 with the grain along it. broken: splinter length per end."""
    rng = rng or np.random.default_rng(int(abs(sum(p0) * 977 + sum(p1) * 131)) % 99991)
    h = h or w
    p0, p1 = V(p0), V(p1)
    L = (p1 - p0).length
    z = (p1 - p0) / L
    x = V(up).cross(z)
    x = V((1, 0, 0)) if x.length < 1e-4 else x.normalized()
    y = z.cross(x)
    ch = min(ch, w * .25, h * .25)
    prof = [(-w / 2 + ch, -h / 2), (w / 2 - ch, -h / 2), (w / 2, -h / 2 + ch), (w / 2, h / 2 - ch),
            (w / 2 - ch, h / 2), (-w / 2 + ch, h / 2), (-w / 2, h / 2 - ch), (-w / 2, -h / 2 + ch)]
    if min(w, h) < .075 or ch == 0:                   # laths: plain square section
        prof = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    n = len(prof)
    rows = []
    for i in range(segs + 1):
        t = i / segs
        k = 1 + (taper - 1) * t
        c = p0 + z * (L * t) + y * (-sag * 4 * t * (1 - t) * L)
        row = []
        for j, (a, e) in enumerate(prof):
            o = 0.0
            if i == 0 and broken[0]:
                o = broken[0] * rng.random()
            if i == segs and broken[1]:
                o = -broken[1] * rng.random()
            row.append((c + x * a * k + y * e * k + z * o, L * t + o))
        rows.append(row)
    vs, fs, uv, ed = [], [], [], []
    board = int(rng.integers(0, 8)) * .25 + .125

    def put(pts, uvs, e):
        m = len(vs)
        vs.extend(pts)
        uv.extend(uvs)
        fs.append(list(range(m, m + len(pts))))
        ed.append(e)
    for i in range(segs):
        for j in range(n):
            j2 = (j + 1) % n
            a, c = prof[j], prof[j2]
            size = math.hypot(c[0] - a[0], c[1] - a[1])
            side = w if j in (0, n // 2) else h
            f = min(1.0, .20 / max(side, .01))
            off = (j * 4 // n) * .25 + board
            u0, u1 = off - size / 2 * f, off + size / 2 * f
            put([rows[i][j][0], rows[i][j2][0], rows[i + 1][j2][0], rows[i + 1][j][0]],
                [(u0, rows[i][j][1]), (u1, rows[i][j2][1]), (u1, rows[i + 1][j2][1]), (u0, rows[i + 1][j][1])], j % 2 if n == 8 else 0)
    for row, rev in ((rows[0], True), (rows[-1], False)):
        pts = [r[0] for r in row]
        uvs = [(board + p[0] * .3, p[1] * .3) for p in prof]
        put(pts[::-1] if rev else pts, uvs[::-1] if rev else uvs, 0)
    return _quad_piece(b, vs, fs, mat, ed, uv=uv, smooth=25)


def spot_disc(rx, ry, cx=0, cy=0, power=.5):
    def f(rng):
        a, r = rng.uniform(0, 2 * math.pi), rng.random() ** power
        return cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
    return f
