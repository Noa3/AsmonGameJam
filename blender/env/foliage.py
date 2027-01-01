"""ENV-PINE, ENV-BUSH, ENV-GRASS: trees and ground plants made of curved alpha cards.

Origin: on the ground at the stem. Material `foliage` (atlas: blender/env/atlas.py), trunks use `env`.
  COLOR.r occlusion inside the crown, .g sway weight, .b phase per branch, .a random colour value
Levels: pine_a (near), pine_a_lod1 (middle, ~30 m), pine_a_far (three crossed pictures, from ~90 m).
The far pictures come out of the finished trees: run atlas.py -- far after a change of a pine.
Run: blender/run.sh blender/build_assets.py -- env/foliage [name ...]
"""
import math

import bpy
import numpy as np
from aegis import ship as SH
from aegis.assets import Asset
from aegis.palette import ENV
from atlas import REGION, uv_rect
from envlib import n1

TAU = 2 * math.pi
Z = np.array((0, 0, 1.0))


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


class Cards:
    def __init__(self):
        self.v, self.f, self.uv, self.n, self.c, self.m = [], [], [], [], [], []

    def grid(self, P, N, U, C, mat=0):
        """Patch of rows x columns: positions, normals, uv and colours as lists of rows."""
        k, w = len(self.v), len(P[0])
        for r in range(len(P)):
            self.v += [tuple(p) for p in P[r]]
            self.n += [tuple(unit(x)) for x in N[r]]
            self.uv += [tuple(x) for x in U[r]]
            self.c += [tuple(x) for x in C[r]]
        for r in range(len(P) - 1):
            for j in range(w - 1):
                a = k + r * w + j
                self.f.append((a, a + 1, a + w + 1, a + w))
                self.m.append(mat)

    def to_object(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for mn in ("foliage", "env"):
            me.materials.append(bpy.data.materials.get(mn) or bpy.data.materials.new(mn))
        me.polygons.foreach_set("material_index", self.m)
        vi = np.array([i for f in self.f for i in f])
        for nm, data in (("UVMap", np.array(self.uv)[vi]), ("UV2", np.zeros((len(vi), 2)) + (0, 1))):
            la = me.uv_layers.new(name=nm, do_init=False)
            la.data.foreach_set("uv", data.astype("f").ravel())
        ca = me.color_attributes.new("surf", "FLOAT_COLOR", "CORNER")
        ca.data.foreach_set("color", np.clip(np.array(self.c)[vi], 0, 1).astype("f").ravel())
        me.color_attributes.active_color = ca
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        me.normals_split_custom_set([self.n[i] for i in vi])
        used = sorted(set(self.m))
        if used == [0]:
            me.materials.pop(index=1)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def strip(c, path, side, width, region, fold=.0, ao=(1, 1), sway=(0, 1), phase=0, rnd=.5, out=None, up=.45, mix=.55,
          cols=2, flip=False, along="x", droop_ao=.0):
    """Card that follows `path`. side: vector or one per point across the card. fold lowers the rims.

    along "x": the sprite grows to the right (boughs), "y": upwards (grass, leaves).
    out(p): soft normal that the whole plant shares."""
    u0, v0, u1, v1 = uv_rect(region)
    n = len(path)
    P, N, U, C = [], [], [], []
    for i, p in enumerate(path):
        t = i / (n - 1)
        d = unit(np.subtract(path[min(i + 1, n - 1)], path[max(i - 1, 0)]))
        s = unit(side if np.ndim(side) == 1 else side[i])
        nn = unit(np.cross(d, s))
        if nn[2] < 0:
            nn = -nn
        row_p, row_n, row_u, row_c = [], [], [], []
        for j in range(cols + 1):
            q = j / cols * 2 - 1
            x = np.asarray(p) + s * q * width / 2 - nn * abs(q) * fold * width / 2
            soft = out(x) if out else nn
            cn = unit(nn + s * q * fold * .8)
            row_p.append(x)
            row_n.append(unit(np.asarray(soft) * mix + cn * (1 - mix) + Z * up * .3))
            a, b = (t, (q + 1) / 2) if along == "x" else ((q + 1) / 2, t)
            if flip:
                a, b = (a, 1 - b) if along == "x" else (1 - a, b)
            row_u.append((u0 + (u1 - u0) * a, v0 + (v1 - v0) * b))
            row_c.append((ao[0] + (ao[1] - ao[0]) * t - droop_ao * abs(q), sway[0] + (sway[1] - sway[0]) * t ** 1.5, phase, rnd))
        P.append(row_p)
        N.append(row_n)
        U.append(row_u)
        C.append(row_c)
    c.grid(P, N, U, C)


def trunk(c, H, r0, axis, segs, rows, top=.0, rnd=.5, mat="bark", jag=0):
    """Tapered stem with root flare. UV in metres, grain along V."""
    idn = ENV[mat][0] / 255
    P, N, U, C = [], [], [], []
    zs = [-.5, 0, .25, .7] + [1.4 + (H - 1.4) * (i / (rows - 4)) ** 1.0 for i in range(rows - 3)]
    for z in zs:
        t = max(0, z / H)
        r = r0 * ((1 - t) ** .85 * (1 - top) + top) + r0 * .55 * math.exp(-max(z, 0) / .32)
        o = axis(z)
        rp, rn, ru, rc = [], [], [], []
        for j in range(segs + 1):
            a = TAU * j / segs
            lob = 1 + .16 * math.exp(-max(z, 0) / .5) * math.sin(a * 5 + r0 * 40) + .05 * n1(math.cos(a) * 1.5 + z * .8, 1, 3)
            d = np.array((math.cos(a), math.sin(a), 0))
            h = z
            if jag and z == zs[-1]:
                h = z + jag * (.5 + .5 * math.sin(a * 2 + 1)) * (.6 + .4 * math.sin(a * 5))
            rp.append(o + d * r * lob + Z * h)
            rn.append(d + Z * .05)
            ru.append((a * max(r0 * .8, .10), 1 - h))
            rc.append((min(1, .55 + .45 * min(1, max(z, 0) / .5)) * .85, 0, idn, rnd))
        P.append(rp)
        N.append(rn)
        U.append(ru)
        C.append(rc)
    c.grid(P, N, U, C, 1)


def pine(H, seed, R=.22, base=.12, spacing=.50, per=6, dens=1.0, lean=.02, droop=1.0, gaps=.06, level=0, dbh=.019, tips=1.0):
    """Norway spruce: whorls on a straight stem. Young boughs rise, old ones hang and lift their tips."""
    def custom(name, rig):
        rng = np.random.default_rng(seed)
        keep = np.random.default_rng(seed + 1)
        c = Cards()
        la, wob = rng.uniform(0, TAU), rng.uniform(0, 9)

        def axis(z):
            k = lean * z * (1 - .35 * z / H)
            return np.array((math.cos(la) * k + .05 * H / 15 * math.sin(z * .45 + wob), math.sin(la) * k + .05 * H / 15 * math.cos(z * .38 + wob), 0))
        trunk(c, H * .985, H * dbh / 2, axis, 10 if level == 0 else 6, 12 if level == 0 else 7)
        # light comes from one side more than from the other: the crown is never round
        sun, sunk = rng.uniform(0, TAU), rng.uniform(.10, .20)

        def reach(t, a):
            shape = (1 - t) ** .78 * (1 - .35 * max(0, (.20 - t) / .20) ** 1.2)
            return max(.16, R * H * shape * (1 + sunk * math.cos(a - sun)))

        def soft(p):
            o = axis(max(0, min(H, p[2])))
            d = np.array((p[0] - o[0], p[1] - o[1], 0))
            return unit(unit(d) + Z * .42)
        z = H * base
        a0 = rng.uniform(0, TAU)
        k = 0
        while z < H * .975:
            t = (z / H - base) / (1 - base)
            a0 += 2.4 + rng.uniform(-.3, .3)
            m = max(3, round(per * (1.0 - .35 * t) * dens))
            vig = rng.uniform(.80, 1.12)                 # good and bad years
            rows = [(a0 + TAU * i / m + rng.normal() * .22, z + rng.normal() * spacing * .15, rng.uniform(.74, 1.10) * vig, 0) for i in range(m)]
            for _ in range(round(2.2 * dens * (1 - .5 * t))):      # weaker boughs between the whorls
                rows.append((rng.uniform(0, TAU), z + rng.uniform(.25, .75) * spacing, rng.uniform(.38, .70), 1))
            for a, zb, f, minor in rows:
                p_gap, ph, rv, bend, sp, fl = rng.random(), rng.random(), rng.random(), rng.normal(), int(rng.integers(0, 3)), rng.random() < .5
                roll, sz = rng.normal() * .22, rng.uniform(.92, 1.15)
                if p_gap < gaps * (2.2 if t < .25 else 1) or zb > H * .985:
                    continue
                if level and keep.random() > (.80 if not minor else .35):
                    continue
                tt = max(0.0, min(1, (zb / H - base) / (1 - base)))
                L = reach(tt, a) * f
                d = np.array((math.cos(a), math.sin(a), 0))
                side0 = np.array((-math.sin(a), math.cos(a), 0))
                # pitch at the stem: +50 degrees at the top, -18 at the bottom; then gravity, then the tip
                pit = math.radians(52 * tt ** 1.5 + 4 - 24 * droop * (1 - tt) ** 1.4 + rng.normal() * 5)
                o = axis(zb) + Z * zb
                ns = 3 if level == 0 and not minor else 2
                path = []
                for i in range(ns + 1):
                    u = i / ns
                    hang = -.17 * droop * (1 - tt * .8) * math.sin(u * math.pi * .78) * L + .11 * L * u ** 3 * tips * (1 - tt * .5)
                    path.append(o + d * L * u * math.cos(pit) + Z * (L * u * math.sin(pit) + hang) + side0 * bend * .05 * L * u * u)
                side = side0 * math.cos(roll) + Z * math.sin(roll)
                w = L * (.56 if L > 1.2 else .66) * sz * (1.28 if level else 1)
                deep = .30 + .22 * tt
                reg = ("pine_a", "pine_b", "pine_c")[sp]
                strip(c, path, side, w, reg, .20 + .25 * sz * abs(roll), (deep, 1.0), (0, min(.55, L * .14)), ph, rv, soft, flip=fl, droop_ao=.08)
                # side boughs leave the plane of the main bough: no flat leaves
                if level == 0 and L > .8 and not minor:
                    for q, (u, sg, k2) in enumerate(((.30, 1, .58), (.42, -1, .54), (.62, 1, .40))[:3 if L > 1.7 else 2]):
                        sg = sg if fl else -sg
                        i = min(ns - 1, int(u * ns))
                        o2 = path[i] + (path[i + 1] - path[i]) * (u * ns - i)
                        a2 = a + sg * (.62 + .1 * bend)
                        d2, s2 = np.array((math.cos(a2), math.sin(a2), 0)), np.array((-math.sin(a2), math.cos(a2), 0))
                        l2, tw = L * k2 * sz, (-.35 if q % 2 else .30) + roll
                        sl = math.tan(pit) * .6 - .16 - .08 * q
                        p2 = [o2 + d2 * l2 * v + Z * (l2 * (sl * v + .14 * v * v) - .02) for v in (0, .5, 1)]
                        strip(c, p2, s2 * math.cos(tw) + Z * math.sin(tw), l2 * .58, ("pine_b", "pine_c", "pine_a")[(sp + q) % 3], .18,
                              (deep * .9, .96), (min(.4, L * .05), min(.6, L * .15)), ph + .07 * q, rv, soft, flip=q % 2 == 0, droop_ao=.06)
                # twigs hang below an old bough like a comb
                if level == 0 and L > 1.0 and tt < .80 and not minor:
                    hp = [p - Z * (.15 + .02 * i) * L * .62 for i, p in enumerate(path)][(0 if L < 2 else 0):]
                    strip(c, [hp[0], hp[len(hp) // 2], hp[-1]], Z * .95 + side0 * (.32 if fl else -.32), w * .56, reg, 0, (deep * .75, .74),
                          (0, min(.6, L * .16)), ph + .1, rv, soft, cols=1, flip=not fl)
            z += spacing * (1.05 - .45 * t) * rng.uniform(.82, 1.18)
            k += 1
        # leader
        o = axis(H) + Z * (H * .93)
        for i in range(2):
            a = rng.uniform(0, TAU) + i * 1.57
            s = np.array((math.cos(a), math.sin(a), 0))
            strip(c, [o - Z * H * .01, o + Z * H * .035, o + Z * H * .07], s, H * .024, "tuft", 0, (.55, .9), (0, .12), .3, .6, soft, cols=1, along="y")
        # dead twigs below the green crown
        if base > .06 and level == 0:
            for i in range(int(7 + H * .5)):
                zb = H * base * rng.uniform(.30, 1.15)
                a, L = rng.uniform(0, TAU), H * rng.uniform(.035, .075)
                d, s = np.array((math.cos(a), math.sin(a), -.12)), np.array((-math.sin(a), math.cos(a), 0))
                o = axis(zb) + Z * zb
                strip(c, [o, o + d * L * .5, o + d * L - Z * L * .1], s * .8 + Z * rng.uniform(-.6, .6), L * .9, "dead", 0, (.5, .8), (0, .05), .2, .5, soft, cols=1)
        return [c.to_object(name)]
    return custom


def snag(H, seed, level=0):
    """Dead spruce: grey stem with a broken top, bare boughs."""
    def custom(name, rig):
        rng = np.random.default_rng(seed)
        c = Cards()
        axis = lambda z: np.array((.030 * z + .05 * math.sin(z * .5), .012 * z, 0))
        trunk(c, H, H * .0125, axis, 10 if level == 0 else 6, 12 if level == 0 else 6, top=.34, mat="bark" if level else "deadwood", jag=.8)
        soft = lambda p: unit((p[0], p[1], .5))
        z = H * .16
        while z < H * .97:
            t = z / H
            for i in range(int(rng.integers(2, 5))):
                a = rng.uniform(0, TAU)
                L = H * .17 * (1 - .62 * t) * rng.uniform(.35, 1.1)
                d, s = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
                o, pit = axis(z) + Z * z, rng.uniform(-.45, .12)
                path = [o + d * L * u + Z * (pit * L * u + .10 * L * u ** 2) for u in (0, .5, 1)]
                for q in range(1 if level else 2):
                    strip(c, path, s * math.cos(q * 1.3 + .3) + Z * math.sin(q * 1.3 + .3), L * .95, "dead", 0, (.6, .95), (0, .06), rng.random(), rng.random(), soft, cols=1, flip=rng.random() < .5)
                if rng.random() < .10 and not level:          # last grey-green lichen needles
                    strip(c, path, s, L * .4, "pine_c", .2, (.5, .8), (0, .1), .4, 1.0, soft)
            z += rng.uniform(.34, .75)
        return [c.to_object(name)]
    return custom


def far(H, width, region):
    def custom(name, rig):
        c = Cards()
        r = REGION[region]
        wd = H * r[2] / r[3]
        for i in range(3):
            a = math.pi * i / 3 + .2
            s = np.array((math.cos(a), math.sin(a), 0))
            out = lambda p: unit((p[0], p[1], width * .5))
            strip(c, [Z * 0, Z * H * .5, Z * H], s, wd, region, 0, (.50, .74), (0, .10), i / 3, .5, out, cols=2, along="y", mix=.9)
        return [c.to_object(name)]
    return custom


def bush(H, W, seed, region, n, card=.9, tilt=(.1, 1.05), twigs=0, flat=.0):
    """Several stems from one root, cards lean outwards in three rings."""
    def custom(name, rig):
        rng = np.random.default_rng(seed)
        c = Cards()
        mid = np.array((0, 0, H * .30))
        soft = lambda p: unit((np.asarray(p) - mid) * (1, 1, 1.2) + Z * .12)
        for i in range(n):
            q = (i + .5) / n
            a = i * 2.39996 + rng.normal() * .3
            lean = tilt[0] + (tilt[1] - tilt[0]) * q ** .8 + rng.normal() * .08
            d = np.array((math.cos(a), math.sin(a), 0))
            s = np.array((-math.sin(a), math.cos(a), 0))
            s = unit(s + d * rng.normal() * .35)
            o = d * W * .5 * q * rng.uniform(.20, .55) * (1 - flat) + d * W * .5 * flat * q
            h = H * (1 - .30 * q) * rng.uniform(.74, 1.03) * card
            path = []
            for u in (0, .5, 1):
                an = lean * (.55 + .6 * u)
                path.append(o + d * math.sin(an) * h * u + Z * (math.cos(an) * h * u - .04))
            strip(c, path, s, h * rng.uniform(.85, 1.1), region, .16, (.28 + .25 * q, 1.0), (0, .20 * h), rng.random(), rng.random(), soft,
                  along="y", flip=rng.random() < .5, mix=.62)
        for i in range(twigs):
            a = rng.uniform(0, TAU)
            d, s = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            L = W * .5 * rng.uniform(.8, 1.1)
            z = H * rng.uniform(.1, .5)
            strip(c, [d * L * .15 + Z * z, d * L * .6 + Z * (z + L * .28), d * L * 1.05 + Z * (z + L * .22)], s, L * .5, "twig", .2, (.35, 1), (0, .2 * L), rng.random(), rng.random(), soft)
        return [c.to_object(name)]
    return custom


def fern_plant(R, seed, n=13):
    def custom(name, rig):
        rng = np.random.default_rng(seed)
        c = Cards()
        soft = lambda p: unit((p[0], p[1], .55))
        for i in range(n):
            a = TAU * i / n * 1.0 + rng.normal() * .22 + (i % 2) * .2
            L = R * rng.uniform(.72, 1.08)
            d, s = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            rise = rng.uniform(.85, 1.25) if i % 3 else 1.6
            path = [d * L * (.04 + .96 * u ** 1.15) + Z * (L * (rise * u - (rise * .52 + .10) * u ** 2.1) - .03) for u in np.linspace(0, 1, 6)]
            strip(c, path, s + Z * rng.normal() * .15, L * .46, "fern", .22, (.30, 1), (0, .22 * L), rng.random(), rng.random(), soft, mix=.35, flip=rng.random() < .5)
        for i in range(4):                       # young fronds in the middle
            a = rng.uniform(0, TAU)
            d, s = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))
            L = R * .6
            strip(c, [d * L * .3 * u * u + Z * L * u for u in (0, .5, 1)], s, L * .4, "fern", .2, (.25, .9), (0, .1), rng.random(), rng.random(), soft)
        return [c.to_object(name)]
    return custom


def tuft(H, W, seed, region, n, lean=.5, wide=1.0):
    """Grass or flowers: crossed, slightly bent cards around one root."""
    def custom(name, rig):
        rng = np.random.default_rng(seed)
        c = Cards()
        soft = lambda p: unit((p[0] * .6, p[1] * .6, .8))
        for i in range(n):
            a = math.pi * i / n * (1 if n < 6 else 2) + rng.normal() * .15
            s = np.array((math.cos(a), math.sin(a), 0))
            d = np.array((-math.sin(a), math.cos(a), 0)) * rng.choice((-1, 1))
            o = (s * rng.normal() * .35 + d * rng.uniform(-.2, .8)) * W * .30
            h = H * rng.uniform(.74, 1.0)
            path = [o + d * h * lean * rng.uniform(.5, 1) * u ** 1.8 + Z * (h * u * (1 - .12 * u) - .02) for u in (0, .4, .75, 1)]
            strip(c, path, s, h * wide * rng.uniform(.9, 1.15), region, .0, (.42, 1.0), (0, h * .42), rng.random(), rng.random(), soft, cols=1,
                  along="y", flip=rng.random() < .5, mix=.8)
        return [c.to_object(name)]
    return custom


def F(fn, budget, size=None, tol=.12):
    return Asset(custom=fn, material="foliage", budget=budget, size=size, tol=tol)


PINES = {
    "pine_a": dict(H=18.0, seed=101, R=.185, base=.13, spacing=.56, per=6, droop=1.1, gaps=.07),
    "pine_b": dict(H=13.0, seed=207, R=.20, base=.16, spacing=.52, per=5, droop=.9, gaps=.14, lean=.035),
    "pine_c": dict(H=8.5, seed=311, R=.235, base=.05, spacing=.38, per=6, droop=.6, gaps=.05, dbh=.021),
}
ASSETS = {}
for _n, _k in PINES.items():
    ASSETS[_n] = F(pine(**_k), 6000, (None, None, _k["H"]))
    ASSETS[_n + "_lod1"] = F(pine(**_k, level=1), 1800, (None, None, _k["H"]))
    ASSETS[_n + "_far"] = F(far(_k["H"] * 1.02, _k["R"] * _k["H"] * 2, "far_" + _n[-1]), 24)
ASSETS |= {
    "pine_dead": F(snag(13.5, 401), 3000, (None, None, 14.0)),
    "pine_dead_lod1": F(snag(13.5, 401, 1), 900),
    "pine_dead_far": F(far(14.5, 4, "far_dead"), 24),
    "bush_a": F(bush(1.45, 1.9, 501, "leaves_a", 34, twigs=10), 1500, (None, None, 1.45), .2),
    "bush_b": F(bush(1.05, 1.5, 502, "leaves_b", 30), 1500, (None, None, 1.05), .2),
    "bush_c": F(bush(.62, 2.0, 503, "leaves_b", 40, card=1.0, flat=.72), 1500, (None, None, .62), .25),
    "fern": F(fern_plant(.95, 504), 1500),
    "heather": F(bush(.42, 1.1, 505, "heather", 30, card=1.0, flat=.72, tilt=(.05, .7)), 1500, (None, None, .42), .25),
    "grass_a": F(tuft(.48, .5, 601, "grass", 9), 300),
    "grass_b": F(tuft(.34, .7, 602, "grass", 11, lean=.75), 300),
    "grass_c": F(tuft(.62, .4, 603, "grass", 7, lean=.3), 300),
    "grass_lod": F(tuft(.42, .95, 606, "grass", 3, lean=.6, wide=1.1), 60),
    "flower_a": F(tuft(.42, .4, 604, "daisy", 6, lean=.25, wide=.5), 300),
    "flower_b": F(tuft(.50, .4, 605, "bell", 6, lean=.25, wide=.5), 300),
}
