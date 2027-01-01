"""M3-FORTRESS rock keels: torn-off pieces of mountain that carry the platforms.

Run: blender/run.sh blender/build_assets.py -- mission3/keels [asset ...]

Origin: middle of the flat top, z = 0 (place it 1.1 m below the deck, the floor girders sink into the rock).
  keel_a   broken ridge, 68 x 34 m, 41 m deep: three fangs in a row, one long side sheared off flat
  keel_b   torn massif, 106 x 76 m, 57 m deep: thin shelf, one heavy off-centre mass, a second one behind a deep notch
  keel_c   leaning splinter, 42 x 32 m, 31 m deep: one wedge with a chisel end, a wide overhang on one side
  *_lod1   the same field with fewer triangles, without iron and loose stones
Nodes: rock (env: rock, scree, ashlar footings, limestone coping), iron (machine: tie rods, anchor plates).

The rock is a union of convex blocks bounded by two vertical joint sets, corner breaks and dipping beds, minus
convex bites. The field is sampled on a grid, meshed with surface nets and decimated, so blocks may overhang.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aegis.assets import Asset, Node  # noqa: E402
from common import EL, TAU, T, Z, ashlar_face, bar, box, facing, plate, studs  # noqa: E402

RNG = np.random.default_rng


# ---------------------------------------------------------------- convex blocks as rows (nx, ny, nz, offset)
def prism(c, r, rot, top, bot, lean=(0, 0), taper=.25, seed=0, dip=(20, 24), cut=(200, 50), corners=3, skew=10):
    """Joint block: four joint planes, corner breaks, a bedding plane and a break at the foot.

    c, r: middle and half extents in plan at z = 0; rot: direction of the joints in degrees; top, bot: levels;
    lean: metres sideways per metre of depth; taper: share of the width lost at the foot;
    dip, cut: (azimuth, angle from the horizontal) of the two planes that meet at the foot."""
    rng = RNG(seed)
    L = -bot
    out = []
    a0 = math.radians(rot)

    def side(a, d):
        nx, ny = math.cos(a), math.sin(a)
        nz = nx * lean[0] + ny * lean[1] - d * taper / L
        k = math.sqrt(1 + nz * nz)
        out.append((nx / k, ny / k, nz / k, (nx * c[0] + ny * c[1] + d) / k))
    for i in range(4):
        side(a0 + TAU * i / 4 + math.radians(rng.uniform(-skew, skew)), r[i % 2] * rng.uniform(.88, 1.0))
    for i in rng.permutation(4)[:corners]:
        t = math.radians(rng.uniform(32, 58))
        side(a0 + TAU * i / 4 + t, (r[i % 2] * math.cos(t) + r[(i + 1) % 2] * math.sin(t)) * rng.uniform(.70, .90))
    foot = (c[0] + lean[0] * L, c[1] + lean[1] * L, bot)
    for az, deg in (dip, cut):
        a, d = math.radians(az), math.radians(deg)
        n = (math.sin(d) * math.cos(a), math.sin(d) * math.sin(a), -math.cos(d))
        out.append((*n, sum(p * q for p, q in zip(n, foot))))
    out.append((0, 0, 1, top))
    return np.array(out)


def shards(blocks, seed, per=7, joint=20):
    """Thin slabs that still hang on the joints of the big blocks; some end lower than the block: the spurs."""
    rng = RNG(seed)
    out = []
    for c, r, rot, top, bot, lean, taper in blocks:
        for k in range(max(3, round(per * math.sqrt(r[0] * r[1]) / 11))):
            a = rng.uniform(0, TAU)
            q = math.radians(rot + 90 * round((math.degrees(a) - rot) / 90))       # the face it clings to
            d = r[0] if abs(math.cos(q - math.radians(rot))) > .7 else r[1]
            w = r[1] if d == r[0] else r[0]
            s = rng.uniform(-.8, .8) * w
            z0 = top + rng.uniform(.0, .42) * bot if rng.random() < .75 else top
            z1 = z0 + bot * rng.uniform(.28, .66)
            z1 = max(z1, bot * 1.06)
            keep = d * (1 - taper * (-(z0 + z1) / 2) / -bot) - rng.uniform(.2, 1.6)
            x = c[0] + math.cos(q) * keep - math.sin(q) * s
            y = c[1] + math.sin(q) * keep + math.cos(q) * s
            t = rng.uniform(1.9, 3.8)
            out.append(prism((x, y), (t, rng.uniform(2.2, 5.2)), math.degrees(q), z0, z1,
                             (lean[0] + math.cos(q) * rng.uniform(-.14, .04), lean[1] + math.sin(q) * rng.uniform(-.14, .04)),
                             rng.uniform(.30, .80), int(rng.integers(1e6)), (joint + rng.uniform(-35, 35), rng.uniform(32, 58)),
                             (rng.uniform(0, 360), rng.uniform(50, 70)), 2, 14))
    return out


# ---------------------------------------------------------------- field and mesh
def surface_nets(F, org, h):
    """Quads of the surface F = 0 (inside negative) with one vertex per cell."""
    S = F < 0
    nx, ny, nz = (n - 1 for n in F.shape)
    acc, cnt = np.zeros((nx, ny, nz, 3)), np.zeros((nx, ny, nz))
    co = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    at = lambda A, c: A[c[0]:c[0] + nx, c[1]:c[1] + ny, c[2]:c[2] + nz]  # noqa: E731
    for p in co:
        for ax in range(3):
            if p[ax]:
                continue
            q = list(p)
            q[ax] = 1
            a, c = at(F, p), at(F, q)
            m = at(S, p) != at(S, q)
            t = np.where(m, a / np.where(m, a - c, 1), 0)
            for i in range(3):
                acc[..., i] += np.where(m, p[i] + (t if i == ax else 0), 0)
            cnt += m
    on = cnt > 0
    idx = np.full(on.shape, -1)
    idx[on] = np.arange(on.sum())
    grid = np.stack(np.nonzero(on), 1)
    v = (grid + acc[on] / cnt[on][:, None]) * h + np.array(org)
    faces = []
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        sl = [slice(None)] * 3
        sl[ax] = slice(0, -1)
        sh = [slice(None)] * 3
        sh[ax] = slice(1, None)
        a, c = S[tuple(sl)], S[tuple(sh)]
        g = np.stack(np.nonzero(a != c), 1)
        g = g[(g[:, u] > 0) & (g[:, w] > 0) & (g[:, u] < F.shape[u] - 1) & (g[:, w] < F.shape[w] - 1)]
        def cell(du, dw):
            e = g.copy()
            e[:, u] -= du
            e[:, w] -= dw
            return idx[e[:, 0], e[:, 1], e[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        out = a[g[:, 0], g[:, 1], g[:, 2]]
        faces.append(np.where(out[:, None], q, q[:, ::-1]))
    return v, np.concatenate(faces)


class Rock:
    def __init__(self, half, depth, h, seed, strike=(28, 21), rough=1.0):
        self.h, self.seed, self.rough = h, seed, rough
        self.org = (-half[0], -half[1], -depth)
        ax = [np.arange(o, e + h, h) for o, e in zip(self.org, (half[0], half[1], 2.5 * h))]
        self.ax = ax
        self.F = np.full([len(a) for a in ax], 50.0)
        a, d = math.radians(strike[0]), math.radians(strike[1])
        self.bed = np.array((math.sin(d) * math.cos(a), math.sin(d) * math.sin(a), math.cos(d)))

    def block(self, pl):
        X, Y_, Z_ = np.meshgrid(*self.ax, indexing="ij", sparse=True)
        f = np.full(self.F.shape, -99.0)
        for nx, ny, nz, o in pl:
            np.maximum(f, nx * X + ny * Y_ + nz * Z_ - o, out=f)
        return f

    def add(self, pl, k=0.0):
        self.F = np.minimum(self.F, self.block(pl))

    def cut(self, pl):
        self.F = np.maximum(self.F, -self.block(pl))

    def mesh(self, tris):
        near = np.abs(self.F) < 3.2
        g = np.stack(np.nonzero(near), 1)
        p = np.stack([self.ax[i][g[:, i]] for i in range(3)], 1)
        s, r = self.seed, self.rough
        # broken faces: tall facets between vertical joints, then hand-sized breaks
        d = .55 * EL.facets(p * (1, 1, .38), .12, s + 1, .45, .62) + .12 * EL.facets(p * (1, 1, .6), .40, s + 2, .5, .5)
        d += .16 * EL.fbm(p, .16, 2, .5, s + 3)
        # open vertical clefts along the two joint sets, wandering a little
        w = EL.fbm(p * (1, 1, .3), .07, 2, .5, s + 4) * 3.2
        for a, sp in ((.42, 8.5), (2.02, 11.5)):
            u = (p[:, 0] * math.cos(a) + p[:, 1] * math.sin(a) + w) / sp
            j = np.abs(u - np.round(u)) * sp
            on = EL.smoothstep(-.05, .25, EL.fbm(p * (1, 1, .25) + np.round(u)[:, None] * 7.7, .06, 2, .5, s + 5))
            d -= 1.9 * np.exp(-(j / .75) ** 1.5) * on
        # dipping beds, only here and there and never level
        b = p @ self.bed / 4.6 + .35 * EL.fbm(p, .05, 2, .5, s + 6)
        on = EL.smoothstep(.02, .30, EL.fbm(p, .045, 2, .5, s + 7))
        d += on * (np.sin(np.floor(b) * 12.9) * .62 - .55 * np.exp(-((b - np.round(b)) * 4.6 / .30) ** 2))
        F = self.F.copy()
        F[near] -= d * r
        top = self.ax[2][None, None, :]                      # the top is dressed flat to carry the floor girders
        F = np.maximum(F, top - (-.02))
        F = np.clip(F, -2 * self.h, 2 * self.h)
        v, f = surface_nets(F, self.org, self.h)
        # small loose islands of the field are dropped
        v, f = biggest(v, f)
        for _ in range(4):                                   # collapse stops early at pinched corners: clean up and go on
            v, f = EL.simplify(v, [list(q) for q in f], tris)
            if len(f) < tris * 1.08:
                break
        return v, f


def biggest(v, f):
    lab = np.arange(len(v))
    while True:
        m = lab[f].min(1)
        new = lab.copy()
        for k in range(4):
            np.minimum.at(new, f[:, k], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    ids, n = np.unique(lab, return_counts=True)
    keep = lab == ids[n.argmax()]
    re = np.cumsum(keep) - 1
    return v[keep], re[f[keep[f].all(1)]]


# ---------------------------------------------------------------- built parts
def footing(s, p, q, h, t=1.5, seed=1, butt=True):
    """Dressed stone retaining wall between the rock ledge and the deck: battered courses, coping, buttresses, weep holes.
    p -> q with the outside on the right; top at z = .25, foot at -h (steps down in two halves)."""
    p, q = V((*p, 0)), V((*q, 0))
    d = (q - p).normalized()
    out = V((d.y, -d.x, 0))
    L = (q - p).length
    rng = RNG(seed)
    n = max(2, round(L / 5.5))
    for i in range(n):
        a, c = L * i / n, L * (i + 1) / n
        hh = h * (1.0 if i % 2 == 0 else rng.uniform(.72, .9))
        lo, hi = [p + d * u + out * (.10 * hh) for u in (a, c)], [p + d * u for u in (a, c)]
        zb = V((0, 0, -hh))
        ashlar_face(s, lo[0] + zb, lo[1] + zb, hi[1] - Z * .35, hi[0] - Z * .35)
        back = -out * (t + .1 * hh)
        s.add([lo[0] + zb, lo[1] + zb, lo[1] + zb + back, lo[0] + zb + back], [[3, 2, 1, 0]], "limestone", smooth=10)      # bed seen from below
        for u, k in ((0, 0), (1, 1)):                                                     # cheeks where the foot steps
            e = [lo[u] + zb, hi[u] - Z * .35, hi[u] - Z * .35 - out * t, lo[u] + zb + back]
            s.add(e, [[0, 1, 2, 3] if k else [3, 2, 1, 0]], "ashlar", smooth=10)
        if butt:
            m = p + d * a + out * .05
            with s.at(facing(m, out)):                       # +Z outwards, +Y up
                hb = hh * .86
                v = [(-.75, -hb, 0), (.75, -hb, 0), (.75, -hb, .1 * hh + .95), (-.75, -hb, .1 * hh + .95),
                     (-.75, -.7, 0), (.75, -.7, 0), (.75, -1.5, .62), (-.75, -1.5, .62)]
                s.add(v, [[0, 1, 2, 3], [3, 2, 6, 7], [7, 6, 5, 4], [0, 3, 7, 4], [2, 1, 5, 6]], "ashlar", smooth=10)
    with s.at(facing(p + d * L / 2, out)):
        box(s, (-L / 2 - .15, -.36, -t), (L / 2 + .15, .12, .22), "limestone", .0, axis=0)


def tie(m, tree, a, z, reach, top=-.35, twin=.34):
    """Pair of forged tie rods from an anchor plate in the rock up to a shoe on the floor girders. a: azimuth in degrees."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    hit = tree.ray_cast(V((c * 90, s * 90, z)), V((-c, -s, 0)))
    if hit[0] is None:
        return
    P, N = hit[0], hit[1]
    N = (N + V((c, s, 0)) * .8).normalized()
    Q = V((P.x + c * reach, P.y + s * reach, top))
    d = (Q - P).normalized()
    side = d.cross(Z).normalized()
    with m.at(facing(P + N * .05, N)):
        plate(m, T(0, 0, -.35), 1.7, 1.7, .55, .05, "iron")
        studs(m, [((x, y, .2), (0, 0, 1)) for x in (-.6, .6) for y in (-.6, .6)], .12, "steel", 4)
    for k in (-1, 1):
        a0, a1 = P + side * k * twin + N * .15, Q + side * k * twin
        m.tube([a0, a1], .095, segs=4, mat="steel", caps=(False, False))
        t = a0.lerp(a1, .30)
        m.tube([t - d * .55, t - d * .42, t + d * .42, t + d * .55], .15, segs=5, mat="brass", caps=(True, True))
    bar(m, P + N * .32 - side * .7, P + N * .32 + side * .7, .34, .34, "iron", .012, up=N)
    bar(m, Q - side * .75, Q + side * .75, .5, .55, "iron", .012, up=Z)


def scree(b, tree, spots, seed):
    """Broken stones lying in pockets: found by rays from above inside the bites."""
    rng = RNG(seed)
    for (x, y, z, n) in spots:
        for _ in range(n):
            p = V((x + rng.normal() * 1.6, y + rng.normal() * 1.6, z))
            hit = tree.ray_cast(p, V((0, 0, -1)), 12)
            if hit[0] is None or hit[1].z < .25:
                continue
            k = rng.uniform(.7, 1.9)
            EL.stone(b, T(*hit[0]) @ T(0, 0, k * .2) @ EL.euler(*rng.uniform(-.5, .5, 2), rng.uniform(0, 6)), (k * 1.25, k * .9, k * .7), "scree", rng, chip=2, bevel=0)


def keel(spec, tris, lod=False):
    """Returns the nodes of one keel. The mesh is made once and shared by both builders."""
    store = {}

    def solid():
        if not store:
            r = Rock(spec["half"], spec["depth"], spec["h"] * (2.1 if lod else 1), spec["seed"], spec.get("bed", (28, 21)))
            for c, rr, rot, top, bot, lean, taper, dip, cut in spec["blocks"]:
                r.add(prism(c, rr, rot, top, bot, lean, taper, int(abs(c[0] * 7 + c[1] * 3)) + spec["seed"], dip, cut))
            for pl in shards([b[:7] for b in spec["blocks"]], spec["seed"] + 40, spec.get("per", 7) * .7):
                r.add(pl)
            for c, rr, rot, top, bot, lean, taper, dip, cut in spec.get("bites", ()):
                r.cut(prism(c, rr, rot, top, bot, lean, taper, int(abs(c[0] * 5 + c[1])) + 3, dip, cut, 2))
            for p, q, h in spec["walls"]:                    # every retaining wall stands on a ledge of rock
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                L = math.dist(p, q)
                a = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
                o = (math.sin(math.radians(a)), -math.cos(math.radians(a)))
                r.add(prism((m[0] - o[0] * 4.0, m[1] - o[1] * 4.0), (L / 2 + 1.2, 5.6), a, -h * .80, -h - 9, (-o[0] * .35, -o[1] * .35), .45, spec["seed"],
                            (a - 90, 38), (a + 60, 30), 1, 3))
                keepout = prism((m[0] + o[0] * 9.0, m[1] + o[1] * 9.0), (L / 2 + 1.0, 9.4), a, 3, -h * .80, (0, 0), 0.0, 1, (0, 0), (0, 0), 0, 0)
                r.cut(keepout)
            store["v"], store["f"] = r.mesh(tris)
            store["tree"] = BVHTree.FromPolygons([V(p) for p in store["v"]], store["f"])
        return store

    def stone(b):
        s = solid()
        EL.add_rock(b, s["v"], s["f"], "rock", smooth=24, wear=.8)
        for i, (p, q, h) in enumerate(spec["walls"]):
            footing(b, p, q, h, seed=spec["seed"] + i, butt=not lod)
        if not lod:
            scree(b, s["tree"], spec.get("scree", ()), spec["seed"] + 90)

    def iron(m):
        t = solid()["tree"]
        for a, z, reach in spec["ties"]:
            tie(m, t, a, z, reach)
    n = {"rock": Node(stone, material="env")}
    if not lod:
        n["iron"] = Node(iron, near=("rock",))
    return n


# ---------------------------------------------------------------- the three islands
# block: (middle, half extents, joint direction, top, foot, lean per metre, taper, dip (azimuth, angle), foot break)
A = dict(
    half=(40, 24), depth=45, h=.62, seed=311, bed=(15, 26), per=8,
    blocks=[((-3, 0), (27, 12.5), 8, 0, -15, (.0, .10), .22, (200, 16), (20, 12)),
            ((-20, 1), (10.5, 10), 14, 0, -41, (-.10, .05), .62, (190, 42), (20, 58)),
            ((0, 2), (9.5, 9.5), 4, 0, -25, (.10, .05), .45, (30, 35), (215, 48)),
            ((17, 0), (11, 10), 12, 0, -33, (.14, .10), .55, (15, 38), (190, 62)),
            ((29, 3), (6.5, 7), 20, 0, -13, (.12, -.10), .30, (160, 30), (0, 48))],
    bites=[((8, -15), (13, 6.5), 8, -9, -24, (0, .1), .1, (90, 20), (270, 30)),
           ((-32, 9), (6, 8), 20, -6, -21, (0, 0), .2, (40, 30), (200, 20))],
    walls=[((-26, -12.5), (-9, -13.6), 5.5), ((13, 13.0), (-5, 14.4), 4.2), ((31.5, -5), (33, 7), 4.5)],
    ties=[(200, -13, 7), (222, -12, 6), (300, -11, 7), (328, -10, 6), (35, -10, 6), (75, -11, 7), (128, -12, 7), (160, -14, 6)],
    scree=[(8, -12, -8, 6), (-29, 8, -7, 5)])

B = dict(
    half=(62, 48), depth=61, h=.88, seed=527, bed=(70, 24), per=8,
    blocks=[((2, 0), (50, 33), 6, 0, -19, (.0, .0), .30, (35, 17), (215, 15)),
            ((-18, 2), (24, 21), 18, 0, -57, (.10, -.06), .80, (150, 46), (330, 58)),
            ((-32, -9), (15, 13), 30, 0, -40, (-.06, -.08), .66, (210, 44), (40, 62)),
            ((-2, 12), (14, 12), 10, 0, -39, (.10, .04), .62, (60, 46), (250, 58)),
            ((30, -5), (16, 16), -8, 0, -42, (.02, -.02), .74, (300, 46), (100, 60)),
            ((40, 12), (11, 12), 12, 0, -20, (.18, .12), .40, (40, 32), (230, 40)),
            ((14, -24), (13, 8), 4, 0, -19, (.0, -.16), .42, (280, 34), (90, 45))],
    bites=[((12, -4), (5.5, 17), 14, -23, -45, (0, 0), -.9, (90, 10), (270, 12)),
           ((-46, 20), (12, 12), 24, -8, -26, (0, 0), .2, (120, 24), (300, 20)),
           ((36, -30), (15, 9), -6, -7, -19, (0, .1), .1, (90, 18), (270, 30))],
    walls=[((-38, -27.5), (-16, -31.5), 6.5), ((48.5, -14), (50.5, 8), 5.5), ((26, 30.0), (4, 32.5), 5.0), ((-50, 12), (-51.5, -8), 6.0)],
    ties=[(205, -17, 9), (226, -16, 8), (248, -15, 8), (292, -12, 8), (322, -13, 8), (345, -14, 9), (30, -12, 8), (62, -14, 8), (105, -15, 9), (150, -18, 9)],
    scree=[(-44, 16, -9, 6), (34, -27, -8, 6)])

C = dict(
    half=(28, 23), depth=35, h=.48, seed=741, bed=(200, 30), per=9,
    blocks=[((1, 0), (19, 14), 16, 0, -8, (.05, .0), .18, (190, 14), (10, 10)),
            ((-6, 1), (12, 11), 22, 0, -31, (.36, .05), .58, (205, 30), (20, 66)),
            ((8, -3), (8.5, 8), 10, 0, -19, (.30, -.08), .45, (30, 42), (230, 40)),
            ((-13, -5), (5.5, 6), 30, 0, -14, (-.06, -.10), .40, (220, 36), (60, 44))],
    bites=[((-17, 8), (8, 8), 18, -6, -20, (.3, 0), .1, (60, 24), (240, 26)),
           ((16, 10), (8, 7), 12, -6, -15, (0, 0), .2, (120, 26), (300, 22))],
    walls=[((-13, -12.2), (2, -14.4), 4.4), ((18.5, -5), (19, 6), 3.8)],
    ties=[(215, -9, 4), (250, -9, 4), (318, -8, 4), (20, -9, 4), (70, -7, 4), (120, -7, 4), (165, -9, 4)],
    scree=[(-15, 7, -6, 5), (15, 9, -6, 5)])


ASSETS = {
    "keel_a": Asset(nodes=keel(A, 2700), ao=5.0, budget=4400),
    "keel_b": Asset(nodes=keel(B, 3500), ao=7.0, budget=5650),
    "keel_c": Asset(nodes=keel(C, 2200), ao=4.0, budget=3700),
    "keel_a_lod1": Asset(nodes=keel(A, 760, True), ao=5.0, budget=950),
    "keel_b_lod1": Asset(nodes=keel(B, 860, True), ao=7.0, budget=1100),
    "keel_c_lod1": Asset(nodes=keel(C, 620, True), ao=4.0, budget=800),
}
