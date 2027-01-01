"""ENV-ROCK and ENV-CLIFF: boulders, river stones and cliff pieces of grey layered rock.

Origin: on the ground at the centre; the foot reaches below 0 so that stones sit in the terrain.
Cliffs face -Y in Blender (+Z in the engine). Their back is open and the top runs 5 to 9 m back: push both
into the slope. scree_* go to the foot of a cliff, the high side towards the wall.
Run: blender/run.sh blender/build_assets.py -- env/rocks [name ...]
"""
import math

import numpy as np
from aegis.assets import Asset
from envlib import add_rock, cells, facets, fbm, ico, simplify, smoothstep

RNG = np.random.default_rng


def polytope(d, planes):
    """Distance from the centre along the directions d to the nearest plane [(normal, offset)]."""
    r = np.full(len(d), 9e9)
    for n, o in planes:
        k = d @ n
        r = np.minimum(r, np.where(k > 1e-3, o / np.maximum(k, 1e-3), 9e9))
    return r


def boulder(size, tris, seed, top=.55, tilt=12, sides=5, taper=.30, corners=9, steps=.5, cracks=1, round_=.0,
            bed=.5, sink=.16, wet=False):
    """size = (x, y, z) in metres. Joint planes at the sides, one bedding plane on top, broken corners,
    ledges along the bedding, one or two open cracks."""
    def fn(b):
        rng = RNG(seed)
        d, f = ico(6)
        sz = np.array(size) / 2

        def unit(v):
            return np.array(v) / np.linalg.norm(v)

        def body(k, rng):
            pl = []
            a0 = rng.uniform(0, 6.28)
            for i in range(sides):
                a = a0 + 2 * math.pi * (i + rng.uniform(-.28, .28)) / sides
                pl.append((unit((math.cos(a), math.sin(a), taper * rng.uniform(.5, 1.5))), rng.uniform(.80, .97) * k))
            ta, tt = rng.uniform(0, 6.28), math.radians(tilt * rng.uniform(.6, 1.3))
            topn = unit((math.cos(ta) * math.sin(tt), math.sin(ta) * math.sin(tt), math.cos(tt)))
            pl.append((topn, top * k))
            pl.append((np.array((0, 0, -1.0)), .62))
            for i in range(corners):
                n = unit(rng.normal(size=3) * (1, 1, .8) + (0, 0, .25))
                pl.append((n, rng.uniform(.80, 1.02) * k))
            return pl, topn
        main, topn = body(1.0, rng)
        r = polytope(d, main)
        # a second, smaller body shifted to one side gives concave breaks and a stepped outline
        for i in range(2 if steps else 0):
            a = rng.uniform(0, 6.28)
            c = np.array((math.cos(a) * .30, math.sin(a) * .30, -.10 - .1 * i))
            pl, _ = body(.80 + .08 * i, rng)
            pl = [(n, o + n @ c) for n, o in pl if o + n @ c > .05]
            r = np.maximum(r, polytope(d, pl) * (1 if steps > .3 else .9))
        r = np.minimum(r, 1.25)
        p = d * r[:, None]
        m = sz.max()
        q = p * sz                                   # metres
        # bedding: continuous ledges around the stone, along the tilted top plane
        h = q @ topn + .05 * m * fbm(q, 1.1 / m, 3, .5, seed)
        lay = h / (m * .30) + 10
        fr = lay - np.floor(lay)
        rnd = np.sin(np.floor(lay) * 12.9 + seed) * .5
        groove = np.exp(-((fr - .5) / .055) ** 2)
        side = 1 - smoothstep(.75, .95, np.abs(d @ topn))
        k = 1 + bed * side * (.085 * rnd - .05 * groove * (fbm(q, 2.2 / m, 2, .5, seed + 5) > -.15))
        # open cracks: thin wedges through the body, one half slightly lower
        for i in range(cracks):
            a = rng.uniform(0, 3.14)
            n = unit((math.cos(a), math.sin(a), rng.uniform(-.35, .35)))
            s = q @ n - rng.uniform(-.25, .25) * m + .05 * m * fbm(q, 2.0 / m, 3, .5, seed + 20 + i)
            k *= 1 - .13 * np.exp(-(np.abs(s) / (.022 * m)) ** 1.2) - .035 * (s > 0)
        q = q * k[:, None]
        # broken facets of hand size, then grain
        f1, edge, rid = cells(q, 3.1 / m, seed + 2)
        nr = q / np.linalg.norm(q, axis=1)[:, None]
        amp = m * (.050 * (1 - round_))
        q = q + nr * ((rid - .5) * amp * smoothstep(0, .12, edge) + fbm(q, 2.6 / m, 5, .55, seed + 7) * m * .050
                      )[:, None]
        if round_:
            soft = d * sz * (1 + .10 * fbm(d, 1.4, 3, .5, seed + 11))[:, None]
            q = q * (1 - round_) + soft * round_
        # measure, then set size and sink the foot
        lo, hi = q.min(0), q.max(0)
        full = size[2] * (1 + sink)
        q = (q - (lo + hi) / 2) * (np.array((size[0], size[1], full)) / (hi - lo))
        q[:, 2] += full / 2 - size[2] * sink
        v, fc = simplify(q, f, tris)
        add_rock(b, v, fc, "rock_wet" if wet else "rock", smooth=32 if not round_ else 48, wear=1 - round_ * .6)
    return fn


def cliff(length, height, tris, seed, depth=7.0, layers=5, ledge=1.0, curve=.0, bulge=1.2, res=.15, drop=.0,
          cap_rise=.5, lean=.10, joint=(2.6, 7.5), foot=2.0, fall=None):
    """Front of fractured beds with ledges. fall(s) lowers the top edge, s = 0..1 along the length."""
    def fn(b):
        rng = RNG(seed)
        ns = int(length * 1.25 / res)
        # plan curve: the ends turn back into the slope
        s = np.linspace(0, 1, ns)
        turn = np.radians(78)
        a = np.zeros(ns)
        e = .13
        a += -np.maximum(0, 1 - s / e) ** 1.3 * turn + np.maximum(0, (s - 1 + e) / e) ** 1.3 * turn
        a += (s - .5) * curve
        step = length * 1.16 / ns
        x = np.cumsum(np.cos(a)) * step
        y = np.cumsum(np.sin(a)) * step
        x -= (x.min() + x.max()) / 2
        y -= y[ns // 2]
        nx, ny = np.sin(a), -np.cos(a)                 # outwards
        arc = s * length * 1.16
        line = np.stack([arc, np.zeros(ns), np.zeros(ns)], 1)
        topz = height * (1 + .06 * fbm(line, .16, 3, .5, seed))
        if fall:
            topz = topz * np.array([fall(t) for t in s])
        # broken top edge: whole blocks of the upper bed are missing
        xj = np.cumsum(rng.uniform(1.5, 4.5, int(length)))
        cellv = rng.uniform(0, 1, len(xj) + 2)
        inner = np.clip(arc, arc[-1] * .17, arc[-1] * .83)               # the turned ends belong to one block
        topz = topz - np.where(cellv[np.searchsorted(xj, inner)] > .62, height * .07 * (1 + drop), 0)
        nf = int((height + foot) / res)
        t = np.linspace(0, 1, nf)
        Z = -foot + t[None, :] * (topz[:, None] + foot)
        S = np.repeat(arc[:, None], nf, 1)
        P = np.stack([np.repeat(x[:, None], nf, 1), np.repeat(y[:, None], nf, 1), Z], 2)
        flatp = P.reshape(-1, 3)
        # beds: one or two massive ones between thin ones; their borders wander and dip
        th = rng.permutation(np.concatenate([rng.uniform(1.6, 2.6, max(1, layers // 2)),
                                             rng.uniform(.35, .9, layers - max(1, layers // 2))]))
        cuts = np.cumsum(th) / th.sum() * height * 1.02
        dip = math.tan(math.radians(rng.uniform(3, 7) * rng.choice((-1, 1))))
        zz = Z - S * dip + length * .58 * dip + (.06 * height * fbm(flatp * (1, 1, .3), .13, 3, .5, seed + 1)).reshape(Z.shape)
        k = np.searchsorted(cuts[:-1], zz)
        # a bed recedes by a different amount along the cliff, so ledges come and go
        sets = np.concatenate([[0], rng.uniform(.25, 1.0, layers) * ledge])
        D = np.zeros_like(Z)
        for j in range(1, layers):
            along = .5 + 1.5 * fbm(np.stack([arc, np.full(ns, j * 7.7), np.zeros(ns)], 1), .11, 2, .5, seed + 60 + j)
            D = D - np.where(k >= j, sets[j] * np.clip(along, 0, 1.3)[:, None], 0)
        big = (facets(flatp * (1, 1, .45), .16, seed + 2, .9, .55) * bulge
               + fbm(flatp * (1, 1, .3), .07, 2, .5, seed + 5) * bulge * 2.2).reshape(Z.shape)
        D = D - lean * np.maximum(Z, 0) + big
        # joints: few long ones through the massive beds, small blocks only in patches
        patch = smoothstep(.02, .22, fbm(flatp, .17, 2, .5, seed + 77)).reshape(Z.shape)
        for lev, (lo, hi, off, yaw, gw, gd) in enumerate(((joint[0], joint[1], .55, .16, .09, .42),
                                                          (joint[0] * .28, joint[1] * .30, .22, .16, .05, .16))):
            for j in range(layers):
                f = (th[j] / th.max()) ** .5
                xs = np.cumsum(rng.uniform(lo, hi, int(length * 1.5 / lo) + 4) * (f if lev == 0 else 1)) - hi
                wob = (.55 * fbm(flatp, .22, 3, .5, seed + 30 + j + lev * 9)).reshape(Z.shape)
                ss = S + wob + (Z - height * .5) * rng.uniform(-.28, .28)
                i = np.clip(np.searchsorted(xs, ss), 1, len(xs) - 1)
                o = rng.uniform(-1, 1, len(xs)) * off * (.5 + .5 * f)
                w = rng.uniform(-1, 1, len(xs)) * yaw
                l, r_ = xs[i - 1], xs[i]
                m_ = (l + r_) / 2
                dj = np.maximum(np.minimum(ss - l, r_ - ss), 0)
                part = o[i] + w[i] * (ss - m_) - gd * rng.uniform(.3, 1, len(xs))[i] * np.exp(-(dj / gw) ** 1.3)
                if lev:       # the small blocks break in height too
                    zc = np.floor(zz / 1.1 + np.sin(i * 5.1))
                    part = (part + np.sin(zc * 9.7 + i * 3.3) * .20) * patch
                D = D + np.where(k == j, part, 0)
        cut_d = np.min(np.abs(zz[..., None] - cuts[None, None, :-1]), axis=2) if layers > 1 else zz * 0 + 9
        D = D - .20 * np.exp(-(cut_d / .09) ** 1.2) * smoothstep(-.2, .2, fbm(flatp, .3, 2, .5, seed + 78)).reshape(Z.shape)
        D = D + (facets(flatp, .55, seed + 3, .30, .16) + .10 * fbm(flatp, .9, 4, .55, seed + 4)).reshape(Z.shape)
        # on the turned ends the large setbacks would fold over each other; joints and broken faces stay
        ends = (smoothstep(0, .16, s) * smoothstep(0, .16, 1 - s))[:, None]
        broad = -lean * np.maximum(Z, 0)
        lim = .75 + 4.0 * ends
        D = broad * (.30 + .70 * ends) + np.where(ends < .999, lim * np.tanh((D - broad) / lim), D - broad)
        D = np.maximum(D, -depth * .8)
        fx, fy = P[..., 0] + nx[:, None] * D, P[..., 1] + ny[:, None] * D
        # the top runs back into the slope
        nc = 14
        rows = [np.stack([fx, fy, Z], 2)]
        edgep = rows[0][:, -1]
        u = (np.arange(1, nc + 1) / nc) ** 1.35
        bx, by = edgep[:, 0] * .90, np.full(ns, max(edgep[:, 1].max(), depth) + .2)
        cap = np.zeros((ns, nc, 3))
        for j in range(nc):
            cap[:, j, 0] = edgep[:, 0] * (1 - u[j]) + bx * u[j]
            cap[:, j, 1] = edgep[:, 1] * (1 - u[j]) + np.maximum(by, edgep[:, 1]) * u[j]
            smooth_top = np.convolve(np.pad(edgep[:, 2], 20, mode="edge"), np.ones(41) / 41, "valid")
            q = np.stack([cap[:, j, 0], cap[:, j, 1], cap[:, j, 0] * 0], 1)
            cap[:, j, 2] = (edgep[:, 2] * (1 - min(1, u[j] * 4)) + smooth_top * min(1, u[j] * 4) + cap_rise * u[j]
                            + .30 * fbm(q, .35, 4, .5, seed + 8) * min(1, u[j] * 3))
        G = np.concatenate([rows[0], cap], 1)
        nt = nf + nc
        G[..., 0] -= (G[:, :nf, 0].min() + G[:, :nf, 0].max()) / 2
        idx = np.arange(ns * nt).reshape(ns, nt)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], 2).reshape(-1, 4)
        v, fc = simplify(G.reshape(-1, 3), q.tolist(), tris)
        add_rock(b, v, fc, "rock", smooth=33)
    return fn


def scree(length, depth, height, n, seed):
    """Fan of broken rock below a cliff: small pieces high up, the big ones rolled to the foot. Leans to +Y."""
    def fn(b):
        rng = RNG(seed)
        d, f = ico(2)
        slope = lambda x, y: height * np.clip((y + depth / 2) / depth, 0, 1) ** 1.25 * (1 - .55 * abs(2 * x / length) ** 2.2)
        # bed of fine debris
        nx, ny = int(length / .55), int(depth / .55)
        X, Y = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-.5, .5, ny))
        p = np.stack([X.ravel() * length, Y.ravel() * depth, 0 * X.ravel()], 1)
        rim = np.minimum(1, 2.4 * np.minimum(.5 - np.abs(X.ravel()), np.where(Y.ravel() < 0, .5 + Y.ravel(), .5)))
        bed = lambda q, k: slope(q[:, 0], q[:, 1]) + .34 * fbm(q * (1, 1, 0), .8, 4, .6, seed) - .55 * (1 - k) ** .7 - .16
        p[:, 2] = bed(p, rim)
        idx = np.arange(nx * ny).reshape(ny, nx)
        q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], 2).reshape(-1, 4)
        b.add([tuple(v) for v in p], q.tolist(), "gravel", smooth=60)
        for i in range(n):
            u = rng.random()
            y = -depth / 2 + depth * (1 - u) ** .8 * .96
            x = rng.normal() * length * .24
            if abs(x) > length * .5:
                continue
            s = (.15 + .95 * u ** 2.4 * rng.random() ** 2.0) * rng.uniform(.7, 1.3) * height ** .3 * .8
            pl = [(v / np.linalg.norm(v), rng.uniform(.55, .95)) for v in rng.normal(size=(9, 3))]
            r = np.minimum(polytope(d, pl), 1.25)
            v = d * r[:, None] * np.array((1.25, .9, .62)) * rng.uniform(.8, 1.2, 3) * s
            a, t = rng.uniform(0, 6.28), rng.normal() * .3
            ca, sa = math.cos(a), math.sin(a)
            v = v @ np.array(((ca, sa, 0), (-sa, ca, 0), (0, 0, 1))) + 0
            k = min(1, 2.4 * min(.5 - abs(x) / length, .5 + y / depth if y < 0 else .5))
            g = max(-.05, float(bed(np.array([[x, y, 0.0]]), max(0, k))[0]))
            v[:, 2] += v[:, 0] * t + v[:, 1] * (height / depth * .7) + g + s * .10
            vv, ff = simplify(v + (x, y, 0), f, 40 if s > .5 else 20)
            add_rock(b, vv, ff, "scree", smooth=24)
    return fn


def rock(size, tris, seed, **kw):
    return Asset(build=boulder(size, tris, seed, **kw), material="env", budget=3000,
                 size=(*size[:2], size[2] * (1 + kw.get("sink", .16))), tol=.08, ao=max(size) * .32)


def cliff_asset(length, height, tris, seed, wide=None, **kw):
    return Asset(build=cliff(length, height, tris, seed, **kw), material="env", budget=10000, ao=2.4,
                 size=(wide or length, None, None), tol=.2)


ASSETS = {
    # findlings, 1.2 to 4 m
    "boulder_a": rock((4.0, 2.9, 2.0), 2700, 11, top=.50, tilt=14),
    "boulder_b": rock((3.1, 2.5, 2.2), 2400, 23, top=.66, tilt=20, sides=4, taper=.22),
    "boulder_c": rock((2.6, 1.9, 1.15), 1900, 37, top=.42, tilt=9, corners=7),
    "boulder_d": rock((3.5, 2.2, 1.5), 2400, 41, top=.46, tilt=17, cracks=2),
    "boulder_e": rock((1.7, 1.4, 1.1), 1400, 58, top=.60, tilt=15, sides=4),
    "boulder_f": rock((2.2, 2.0, 2.9), 2400, 64, top=.80, tilt=24, sides=4, taper=.16, cracks=2),
    # river stones, worn by the water
    "river_a": rock((1.5, 1.1, .55), 700, 71, round_=.55, steps=0, cracks=0, bed=.3, wet=True),
    "river_b": rock((1.0, .8, .42), 520, 82, round_=.62, steps=0, cracks=0, bed=.3, wet=True),
    "river_c": rock((.75, .5, .36), 420, 93, round_=.55, steps=0, cracks=0, bed=.3, wet=True),
    "river_d": rock((2.1, 1.5, .8), 1000, 97, round_=.42, steps=.2, cracks=1, bed=.4, wet=True),
    # debris fans for the foot of the cliffs: the high side is +Y, towards the wall
    "scree_a": Asset(build=scree(11, 5.0, 2.4, 128, 105), material="env", budget=3000, ao=.9),
    "scree_b": Asset(build=scree(7, 3.6, 1.5, 96, 106), material="env", budget=3000, ao=.9),
    # cliff pieces
    "cliff_a": cliff_asset(24, 15, 9800, 5, layers=6, ledge=1.3, depth=9, res=.17),
    "cliff_b": cliff_asset(18, 20, 9800, 8, layers=7, ledge=.9, depth=8, lean=.07, res=.17),
    "cliff_c": cliff_asset(14, 9, 7200, 13, layers=4, ledge=1.3, depth=6, curve=.5),
    "cliff_d": cliff_asset(25, 7, 8200, 21, layers=3, ledge=1.5, depth=6),
    "cliff_e": cliff_asset(10, 13, 7000, 34, layers=5, ledge=.8, depth=6, curve=1.1, lean=.06, wide=12),
    "cliff_f": cliff_asset(16, 5.5, 5200, 55, layers=3, ledge=1.1, depth=5, fall=lambda s: 1 - .55 * max(0, s - .45) / .55),
}
