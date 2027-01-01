"""ENV-BRIDGE, ENV-LOG, ENV-CAMP, ENV-FENCE: stone bridge, dead wood, abandoned camp, fences and carts.

Origin: on the ground at the centre; fence pieces start at their left post and run 3 m along +X. The bridge
runs along X, z = 0 is the bank, its piers reach 4 m below. Run: blender/run.sh blender/build_assets.py -- env/props
"""
import math

import numpy as np
from aegis.assets import Asset
from aegis.geo import R, T, bezier, pl
from envlib import Opening, V, Wall, _quad_piece, add_rock, beam, block, heap, n1, rubble, spot_disc, stone
from ruins import stone_box

TAU = 2 * math.pi
RNG = np.random.default_rng


# ---------------------------------------------------------------- bridge
def bridge(b):
    """Three arches, 30 m long, 5.4 m wide between the breast walls, one of which has fallen."""
    rng = RNG(7)
    L, H, W = 30.0, 3.2, 6.2
    camber = lambda x: 1.9 * max(0.0, 1 - (2 * x / L) ** 2)
    fn = lambda x, y, z: V((x, y, z + camber(x) * min(1, max(0, (z + 2.5) / (H + 2.5)))))
    ar = lambda x, w, h: Opening(x, -4.0, w, h, "round", ring=.55, mats=("limestone",), n=15 if w < 6 else 19, sill=False, proud=.07)
    Wall(b, L, H, W, 71, None, fn=fn, openings=[ar(-9.3, 5.6, 3.0), ar(0, 7.0, 3.1), ar(9.3, 5.6, 3.0)], detail="edge", back_detail="edge",
         block=(1.3, 2.5), dx=2.2, near=.0, z0=-4.0, dz=3)
    # cutwaters: pointed piers on both sides
    for x in (-5.05, 5.05):
        for s in (-1, 1):
            z = -4.0
            while z < .7:
                h = rng.uniform(.46, .58)
                k = 1 if z < .2 else .72
                e = rng.uniform(-.02, .02)
                o = [(x - 1.25 * k, s * (W / 2 - .2)), (x, s * (W / 2 + 1.35 * k + e)), (x + 1.25 * k, s * (W / 2 - .2))]
                with b.at(T(0, 0, z)):
                    b.prism(o, h - .012, mat="limestone", bevel=.018)
                z += h
    # road: cobbles with a camber, worn in the middle
    nx, ny = 26, 6
    vs, fs = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = -L / 2 + L * i / nx, (j / ny - .5) * (W - .9)
            rut = -.05 * math.exp(-((abs(y) - 1.1) / .35) ** 2)
            vs.append((x, y, H + camber(x) + .10 + rut + .03 * n1(x * 1.7 + y * 3, 1, 5)))
    w = ny + 1
    for i in range(nx):
        for j in range(ny):
            fs.append([i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1])
    b.add(vs, fs, "core", smooth=60)
    for s in (-1, 1):
        x = -L / 2
        while x < L / 2 - .1:
            q = min(rng.uniform(1.7, 2.6), L / 2 - x)
            q = L / 2 - x if L / 2 - x - q < .6 else q
            m = x + q / 2
            gone = s > 0 and 1.5 < m < 6.5
            f = lambda u, y, z: V((u, y, z + camber(u)))
            y0, y1 = sorted((s * (W / 2 + .12), s * (W / 2 - .42)))
            block(b, [(x + .006, H - .22), (x + q - .006, H - .22), (x + q - .006, H + .14), (x + .006, H + .14)], *sorted((s * (W / 2 + .24), s * (W / 2 - .5))), f, "limestone", rng)
            if not gone:
                top = H + .14 + .78 * (rng.uniform(.4, .8) if s > 0 and (.6 < m < 1.5 or 6.5 < m < 7.6) else 1)
                block(b, [(x + .008, H + .15), (x + q - .008, H + .15), (x + q - .008, top), (x + .008, top)], y0, y1, f, "limestone", rng)
                if top > H + .9:
                    block(b, [(x + .006, top + .01), (x + q - .006, top + .01), (x + q - .006, top + .20), (x + .006, top + .20)],
                          *sorted((s * (W / 2 + .2), s * (W / 2 - .5))), f, "limestone", rng, ch=.03)
            x += q
    for _ in range(7):
        x, y = rng.uniform(1.5, 6.5), rng.uniform(1.0, 2.7)
        stone(b, T(x, y, H + camber(x) + .22) @ R("Z", rng.uniform(0, 360)) @ R("X", rng.normal() * 9), rng.uniform(.3, .75, 3) * (1.3, 1, .7), rng=rng)


# ---------------------------------------------------------------- dead wood
def log(b, path, r, seed, ends=("cut", "broken"), bark="bark", stubs=5, flat=1.0, segs=12, strip=.0):
    """Trunk along a path. Cut ends show the wood, broken ends are splintered. strip: share without bark."""
    rng = RNG(seed)
    P = [V(p) for p in path]
    n = len(P)
    rad = pl([(i / (n - 1), q) for i, q in enumerate(r)]) if isinstance(r, (list, tuple)) else (lambda t: r)
    rows, acc = [], 0.0
    nrm = None
    for i, p in enumerate(P):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = t.orthogonal().normalized() if nrm is None else (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        acc += (p - P[i - 1]).length if i else 0
        row = []
        for k in range(segs + 1):
            a = TAU * (k % segs) / segs
            q = rad(i / (n - 1)) * (1 + .07 * n1(math.cos(a) * 1.7 + i * .6, 1, seed) + .05 * n1(math.sin(a) * 2.3 + i, 1.6, seed + 1))
            o = 0
            if i == n - 1 and ends[1] == "broken":
                o = -abs(.9 * n1(math.cos(a) * 2 + math.sin(a) * 3.1, 1.4, seed + 2)) * r[-1] * 3.2 if isinstance(r, (list, tuple)) else 0
            row.append((p + (nrm * math.cos(a) + bi * math.sin(a)) * q + t * o, TAU * k / segs * max(rad(.5), .12), acc + o))
        rows.append((row, t))
    vs, fs, uv, ms = [], [], [], []
    for i in range(n - 1):
        for k in range(segs):
            q = [rows[i][0][k], rows[i][0][k + 1], rows[i + 1][0][k + 1], rows[i + 1][0][k]]
            m = len(vs)
            vs += [x[0] for x in q]
            uv += [(x[1], x[2]) for x in q]
            fs.append([m, m + 1, m + 2, m + 3])
            bare = n1(k * .8 + i * .5, .7, seed + 8) * .5 + .5 < strip
            ms.append("deadwood" if bare else bark)
    for e, (row, t), sg in ((0, rows[0], -1), (1, rows[-1], 1)):
        c = sum((x[0] for x in row[:-1]), V()) / segs
        rr = rad(e)
        c = c - t * sg * (rr * (.6 if ends[e] == "broken" else 0 if ends[e] == "cut" else 1.6))
        for k in range(segs):
            m = len(vs)
            q = [row[k][0], row[k + 1][0], c] if sg > 0 else [row[k + 1][0], row[k][0], c]
            vs += q
            uv += [(.125 + .09 * math.cos(TAU * k / segs), .3 * k / segs), (.125 + .09 * math.cos(TAU * (k + 1) / segs), .3 * (k + 1) / segs), (.125, .1)]
            fs.append([m, m + 1, m + 2])
            ms.append("timber" if ends[e] != "hollow" else "deadwood")
    b.add(vs, fs, ms, smooth=48, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))
    for _ in range(stubs):                      # branch stubs
        t = rng.uniform(.2, .95)
        i = min(n - 2, int(t * (n - 1)))
        p = P[i].lerp(P[i + 1], t * (n - 1) - i)
        d = V(rng.normal(size=3))
        ax = (P[i + 1] - P[i]).normalized()
        d = (d - ax * d.dot(ax)).normalized() + ax * .5
        if p.z + d.z * .5 < 0:
            d.z = abs(d.z)
        q = rad(t)
        ln = rng.uniform(.25, .9) * (1 + q)
        b.cyl(p + d * q * .5, p + d * (q + ln), q * .22, q * .11, 6, "deadwood", bevel=0)


def root_plate(b, at, r, seed, facing):
    rng = RNG(seed)
    with b.at(T(*at) @ R("Z", facing)):
        for k in range(11):
            a = TAU * k / 11 + rng.normal() * .15
            d = V((.10, math.cos(a), math.sin(a)))
            L = r * rng.uniform(.7, 1.15)
            p = [V((0, 0, 0)) + d * r * .15, d * L * .55 + V((rng.uniform(-.15, .15), 0, 0)), d * L + V((rng.uniform(-.1, .35), rng.normal() * .12, rng.normal() * .12))]
            pts = bezier(p, 3)
            b.tube(pts, [r * .17 * (1 - .8 * i / (len(pts) - 1)) + .015 for i in range(len(pts))], 6, "bark")


def log_long(b):
    path = [(-2.9, 0, .42), (-1.5, .06, .44), (0, .03, .40), (1.5, -.06, .35), (2.7, .02, .30), (3.1, .04, .28)]
    log(b, path, [.40, .37, .34, .30, .27, .24], 11, ("cut", "broken"), strip=.28, stubs=7)
    root_plate(b, (-2.9, 0, .55), 1.05, 12, 180)


def log_short(b):
    log(b, [(-1.1, 0, .33), (-.3, .03, .34), (.5, .02, .33), (1.15, -.03, .33)], [.36, .35, .34, .33], 21, ("hollow", "cut"), strip=.5, stubs=2, segs=14)


def stump_cut(b):
    log(b, [(0, 0, -.3), (0, 0, .05), (.01, .01, .28), (.03, .0, .62)], [.66, .52, .40, .37], 31, ("cut", "cut"), stubs=0, segs=14)
    rng = RNG(32)
    for k in range(6):
        a = TAU * k / 6 + rng.normal() * .2
        d = V((math.cos(a), math.sin(a), 0))
        b.tube(bezier([d * .25 + V((0, 0, .22)), d * .62 + V((0, 0, .06)), d * rng.uniform(.95, 1.3) - V((0, 0, .12))], 3), [.15, .13, .11, .09, .07, .05, .03], 6, "bark")


def stump_torn(b):
    log(b, [(0, 0, -.3), (0, 0, .05), (.02, .01, .5), (.06, .0, 1.25), (.1, 0, 1.75)], [.62, .50, .38, .34, .31], 41, ("cut", "broken"), stubs=0, segs=14, strip=.35)
    rng = RNG(42)
    for k in range(7):                          # splinters
        a = rng.uniform(0, TAU)
        p = V((.1 + .20 * math.cos(a), .20 * math.sin(a), 1.35))
        beam(b, p, p + V((rng.normal() * .06, rng.normal() * .06, rng.uniform(.35, .85))), .09, .04, "timber", taper=.25, rng=rng)
    for k in range(5):
        a = TAU * k / 5 + rng.normal() * .2
        d = V((math.cos(a), math.sin(a), 0))
        b.tube(bezier([d * .25 + V((0, 0, .2)), d * .6 + V((0, 0, .05)), d * rng.uniform(.9, 1.2) - V((0, 0, .12))], 3), [.14, .12, .1, .085, .07, .05, .03], 6, "bark")


# ---------------------------------------------------------------- camp
def cloth(b, P, nu, nv, mat="canvas", keep=None, t=.008):
    """Two-sided cloth on P(u, v)."""
    for s in (1, -1):
        vs, fs, uv = [], [], []
        for i in range(nv + 1):
            for j in range(nu + 1):
                p = P(j / nu, i / nv)
                e = 1e-2
                n = (P(min(1, j / nu + e), i / nv) - P(max(0, j / nu - e), i / nv)).cross(P(j / nu, min(1, i / nv + e)) - P(j / nu, max(0, i / nv - e)))
                n = n.normalized() if n.length > 1e-9 else V((0, 0, 1))
                vs.append(p + n * t * s)
                uv.append((p.x + p.y * .4, p.z + p.y * .6))
        w = nu + 1
        for i in range(nv):
            for j in range(nu):
                if keep and not keep((j + .5) / nu, (i + .5) / nv):
                    continue
                q = [i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j]
                fs.append(q if s > 0 else q[::-1])
        b.add(vs, fs, mat, smooth=70, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))


def tent(b):
    """Ridge tent, 3.2 x 2.6 m, 2.1 m high, torn on one side."""
    rng = RNG(51)
    for y in (-1.6, 1.6):
        for s in (-1, 1):
            beam(b, (s * 1.18, y, -.1), (-s * .10, y, 2.32), .07, .07, "timber", rng=rng)
    beam(b, (0, -1.95, 2.10), (0, 1.95, 2.06), .08, .08, "timber", rng=rng)
    for s in (-1, 1):
        def P(u, v, s=s):
            y = -1.75 + 3.5 * u
            sag = .16 * math.sin(v * math.pi) * (1 - .4 * abs(math.cos(u * math.pi * 2))) + .05 * math.sin(u * 21 + s) * v
            return V((s * (1.34 * v) - s * sag, y, 2.13 - 2.10 * v - .03 * math.sin(u * math.pi * 2) ** 2))
        hole = (lambda u, v: not (s > 0 and .32 < u < .62 and v > .45 + .25 * abs(u - .45) * 4)) if s > 0 else None
        cloth(b, P if s < 0 else (lambda u, v: P(1 - u, v)), 14, 8, keep=hole)
    cloth(b, lambda u, v: V(((u - .5) * 2.5 * v, 1.62 + .03 * math.sin(u * 9), 2.05 - 2.05 * v)), 8, 6)
    cloth(b, lambda u, v: V((-.05 - 1.2 * v + .38 * u * v + .05 * math.sin(v * 9), -1.64 - .42 * u * v, 2.0 - 2.0 * v)), 4, 6)
    for s in (-1, 1):
        for y in (-1.5, 0, 1.5):
            b.cyl((s * 1.3, y, .05), (s * 1.85, y * 1.08, .0), .012, None, 4, "straw", 0)
            beam(b, (s * 1.80, y * 1.08, -.15), (s * 1.92, y * 1.08, .16), .05, .05, "timber", rng=rng)
    cloth(b, lambda u, v: V((-.55 + .9 * u, -.9 + 2.0 * v, .05 + .04 * n1(u * 3 + v * 5, 1, 3) + .10 * math.exp(-((v - .9) / .12) ** 2))), 5, 9, "cloth")


def tent_fallen(b):
    rng = RNG(55)
    hump = lambda x, y: .10 + .95 * math.exp(-((x + .5) ** 2 / .5 + (y - .2) ** 2 / 1.6)) + .35 * math.exp(-((x - 1.0) ** 2 / .3 + (y + .8) ** 2 / .5))
    cloth(b, lambda u, v: V(((u - .5) * 3.6 + .15 * math.sin(v * 7), (v - .5) * 3.3 + .15 * math.sin(u * 8), hump((u - .5) * 3.6, (v - .5) * 3.3) * min(1, 6 * min(u, 1 - u, v, 1 - v) + .05)
                                   + .05 * n1(u * 6 + v * 9, 1, 4))), 20, 18)
    beam(b, (-.5, .15, -.1), (-.42, .25, 1.35), .07, .07, "timber", rng=rng, broken=(0, .3))
    beam(b, (-1.9, -1.4, .06), (1.4, 1.5, .26), .08, .08, "timber", rng=rng, broken=(0, .2))


def crate(b, w=.9, d=.6, h=.55, seed=61, lid=True, broken=False):
    rng = RNG(seed)
    n = 3
    for s in (-1, 1):
        for k in range(n):
            z = h * (k + .5) / n
            if broken and s > 0 and k == 2:
                continue
            beam(b, (-w / 2, s * d / 2, z), (w / 2, s * d / 2, z), h / n * .97, .025, "planks", up=(0, 1, 0) , rng=rng, broken=(0, .15 if broken and k == 1 else 0))
            beam(b, (s * w / 2, -d / 2, z), (s * w / 2, d / 2, z), h / n * .97, .025, "planks", up=(1, 0, 0), rng=rng)
        for x in (-w / 2 + .05, w / 2 - .05):
            beam(b, (x, s * (d / 2 + .02), .0), (x, s * (d / 2 + .02), h), .08, .03, "timber", up=(0, 1, 0), rng=rng)
    b.add([(-w / 2, -d / 2, .03), (w / 2, -d / 2, .03), (w / 2, d / 2, .03), (-w / 2, d / 2, .03)], [[0, 1, 2, 3]], "planks")
    if lid:
        m = T(0, 0, h + .02) if not broken else T(w * .55, .1, h * .45) @ R("Y", 62)
        with b.at(m):
            for k in range(3):
                y = -d / 2 + d * (k + .5) / 3
                beam(b, (-w / 2 - .02, y, 0), (w / 2 + .02, y, 0), d / 3 * .97, .028, "planks", rng=rng)
            for x in (-w * .32, w * .32):
                beam(b, (x, -d / 2, .03), (x, d / 2, .03), .07, .025, "timber", rng=rng)


def barrel(b, r=.30, h=.88, seed=65):
    n = 16
    rng = RNG(seed)
    prof = [(0, .84), (.18, .95), (.5, 1.0), (.82, .95), (1, .84)]
    for k in range(n):
        a0, a1 = TAU * k / n + .01, TAU * (k + 1) / n - .01
        vs, fs, uv = [], [], []
        e = rng.uniform(-.004, .005)
        u0 = (k % 8) * .25 + .02
        for t, q in prof:
            for a, u in ((a0, u0), (a1, u0 + .12)):
                vs.append((r * q * math.cos(a) + e * math.cos(a), r * q * math.sin(a) + e * math.sin(a), h * t))
                uv.append((u, h * t))
        for i in range(len(prof) - 1):
            fs.append([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])
        b.add(vs, fs, "planks", smooth=40, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))
    for z, q in ((.06, .875), (.27, .985), (.73, .985), (.94, .875)):
        b.lathe([(r * q, h * z - .022), (r * q + .008, h * z - .018), (r * q + .008, h * z + .018), (r * q, h * z + .022)], n, "iron", caps=(False, False))
    for z, s in ((.04, -1), (.96, 1)):
        vs = [(r * .84 * math.cos(TAU * k / n), r * .84 * math.sin(TAU * k / n), h * z) for k in range(n)]
        b.add(vs, [list(range(n)) if s > 0 else list(range(n))[::-1]], "planks")


def campfire(b):
    rng = RNG(71)
    for k in range(11):
        a = TAU * k / 11 + rng.normal() * .08
        s = rng.uniform(.17, .30)
        stone(b, T(.58 * math.cos(a), .58 * math.sin(a), s * .22) @ R("Z", math.degrees(a) + rng.normal() * 20), (s, s * 1.25, s * .75), "scree", rng, chip=2, bevel=0)
    g = heap(b, rng, .55, .55, .10, "ember", res=.16, seed=4)
    for k in range(6):
        a = TAU * k / 6 + rng.normal() * .25
        beam(b, (.50 * math.cos(a), .50 * math.sin(a), .05), (.06 * math.cos(a + 1), .06 * math.sin(a + 1), .24), .07, .07, "char", rng=rng, broken=(0, .08))
    for s in (-1, 1):                          # forked sticks with a spit and a kettle
        beam(b, (s * .85, 0, -.1), (s * .80, .02, 1.08), .05, .05, "timber", rng=rng)
        beam(b, (s * .80, .02, .98), (s * .80, .16, 1.16), .04, .04, "timber", rng=rng)
    beam(b, (-1.0, .03, 1.09), (1.0, .03, 1.07), .045, .045, "iron", rng=rng)
    b.cyl((0, .03, 1.08), (0, .03, .78), .008, None, 5, "iron", 0)
    with b.at(T(0, .03, .46)):
        b.lathe([(.05, 0), (.17, .03), (.215, .14), (.20, .26), (.215, .30), (.19, .30), (.17, .10), (0, .05)], 16, "iron", caps=(True, False), smooth=45)


def wheel(b, r, mat="timber", spokes=10, w=.07, n=20):
    """Spoked wheel around local Z."""
    b.lathe([(r - .07, -w / 2), (r, -w / 2), (r, w / 2), (r - .07, w / 2), (r - .07, -w / 2)], n, mat, caps=(False, False), smooth=30)
    b.lathe([(r, -w / 2 * .9), (r + .012, -w / 2 * .9), (r + .012, w / 2 * .9), (r, w / 2 * .9)], n, "iron", caps=(False, False), smooth=30)
    b.lathe([(.06, -.14), (.085, -.10), (.10, 0), (.085, .10), (.06, .14)], 10, mat, smooth=40)
    for k in range(spokes):
        a = TAU * k / spokes
        d = V((math.cos(a), math.sin(a), 0))
        beam(b, d * .08, d * (r - .05), .045, .05, mat, up=(0, 0, 1))


def wagon(b, seed=81, lost=True):
    """Two-axle supply wagon; one wheel is off and the bed has come down on that corner."""
    rng = RNG(seed)
    tilt = R("X", 7) @ R("Y", 5) if lost else R("X", 0)
    with b.at(T(0, 0, .0) @ tilt):
        z = .86
        for k in range(6):
            beam(b, (-1.5, -.6 + .24 * k, z), (1.5, -.6 + .24 * k, z), .235, .035, "planks", rng=rng, broken=(0, .25 if k == 2 else 0))
        for x in (-1.1, 0, 1.1):
            beam(b, (x, -.72, z - .06), (x, .72, z - .06), .09, .09, "timber", rng=rng)
        for s in (-1, 1):
            beam(b, (-1.5, s * .45, z - .15), (1.5, s * .45, z - .15), .10, .12, "timber", rng=rng)
            for k in range(2):
                if s > 0 and k == 1:
                    continue
                beam(b, (-1.5, s * .73, z + .14 + .24 * k), (1.5, s * .73, z + .14 + .24 * k), .225, .03, "planks", up=(0, 1, 0), rng=rng)
            for x in (-1.45, -.5, .5, 1.45):
                beam(b, (x, s * .755, z - .05), (x, s * .80, z + .52), .06, .05, "timber", up=(0, 1, 0), rng=rng)
        for s in (-1, 1):
            beam(b, (s * 1.5, -.70, z + .14), (s * 1.5, .70, z + .14), .225, .03, "planks", up=(1, 0, 0), rng=rng)
        for x in (-1.0, 1.0):
            beam(b, (x, -.98, .52), (x, .98, .52), .10, .11, "timber", rng=rng)
            for s in (-1, 1):
                beam(b, (x, s * .45, .5), (x, s * .45, z - .15), .10, .10, "timber", rng=rng)
                if lost and x > 0 and s < 0:
                    continue
                with b.at(T(x, s * .92, .52) @ R("X", 90) @ R("Z", rng.uniform(0, 36))):
                    wheel(b, .52)
        beam(b, (1.5, .1, .55), (3.5, .25, .12), .10, .10, "timber", rng=rng, segs=2)
        for x in np.linspace(-1.35, 1.35, 4)[:3]:                 # bows of the cover, two with torn canvas
            pts = [V((x, .78 * math.cos(a), z + .48 + .95 * math.sin(a))) for a in np.linspace(0, math.pi, 8)]
            b.tube(pts, .022, 5, "timber")
        tear = lambda v: .50 + .42 * abs(n1(v * 4.3, 1, 83)) + .30 * (1 - v) ** 3 + .10 * n1(v * 17, 1, 84)
        cloth(b, lambda u, v: V((-1.38 + 1.05 * u * tear(v), .79 * math.cos(math.pi * v), z + .50 + (.96 - .06 * math.sin(u * math.pi)) * math.sin(math.pi * v)
                                 - .10 * max(0, u - .6) * (1 + n1(v * 9, 1, 85)))), 6, 20)
    if lost:
        with b.at(T(1.7, -1.75, .07) @ R("X", 6) @ R("Y", -5)):
            wheel(b, .52)


def fence(b, seed=91, state=0):
    """3 m of split-rail fence: two posts (the right one belongs to the next piece), three rails."""
    rng = RNG(seed)
    beam(b, (0, 0, -.5), (rng.normal() * .03, rng.normal() * .03, 1.28), .13, .12, "deadwood", rng=rng, broken=(0, .05))
    for k, z in enumerate((.35, .72, 1.08)):
        y = -.09 + rng.normal() * .01
        if state and k == 2:
            beam(b, (.1, y, z), (1.25, y, z - .22), .11, .06, "deadwood", up=(0, 1, 0), rng=rng, broken=(0, .35))
            beam(b, (1.5, -.5, .04), (3.1, -.15, .05), .11, .06, "deadwood", rng=rng, broken=(.3, 0))
        elif state and k == 1:
            beam(b, (-.05, y, z), (2.95, y - .15, .06), .11, .06, "deadwood", up=(0, 1, 0), rng=rng, segs=2)
        else:
            beam(b, (-.12, y, z + rng.normal() * .02), (3.12, y, z + rng.normal() * .03), .11, .06, "deadwood", up=(0, 1, 0), rng=rng, segs=3, sag=.006)


def post(b):
    """Milestone post with a broken sign board."""
    rng = RNG(95)
    beam(b, (0, 0, -.5), (.06, .02, 2.25), .15, .15, "deadwood", rng=rng, broken=(0, .08))
    with b.at(T(.04, -.10, 1.82) @ R("Y", 4)):
        beam(b, (-.28, 0, 0), (.82, 0, 0), .26, .035, "planks", up=(0, 1, 0), rng=rng, broken=(0, .22))
    with b.at(T(.04, -.10, 1.45) @ R("Y", -11)):
        beam(b, (.25, 0, 0), (-.75, 0, 0), .22, .035, "planks", up=(0, 1, 0), rng=rng, broken=(0, .1))
    for s in range(4):
        stone(b, T(rng.normal() * .22, rng.normal() * .22, .06) @ R("Z", rng.uniform(0, 360)), (.3, .22, .2), "scree", rng, chip=2, bevel=0)


def handcart(b):
    rng = RNG(97)
    with b.at(T(-.1, 0, .44) @ R("Y", -13)):
        for k in range(4):
            beam(b, (-.75, -.33 + .22 * k, 0), (.75, -.33 + .22 * k, 0), .215, .03, "planks", rng=rng)
        for s in (-1, 1):
            beam(b, (-1.0, s * .42, -.04), (1.55, s * .36, -.04), .07, .08, "timber", rng=rng)
            beam(b, (-.75, s * .45, .15), (.75, s * .45, .15), .24, .03, "planks", up=(0, 1, 0), rng=rng)
            with b.at(T(0, s * .56, -.03) @ R("X", 90)):
                wheel(b, .42, spokes=8)
        beam(b, (-.75, -.44, .15), (-.75, .44, .15), .24, .03, "planks", up=(1, 0, 0), rng=rng)
        beam(b, (0, -.6, -.03), (0, .6, -.03), .06, .06, "iron", rng=rng)
    beam(b, (1.0, .0, .02), (1.32, .0, .16), .05, .05, "timber", rng=rng)


def fence_wattle(b):
    """3 m woven wattle hurdle: thin withies bend around five hazel stakes, alternating front and back."""
    rng = RNG(101)
    sx = (0.0, .72, 1.47, 2.21, 2.94)
    for i, x in enumerate(sx):
        lean = rng.normal() * .02
        h = rng.uniform(1.06, 1.22)
        beam(b, (x, 0, -.45), (x + lean, rng.normal() * .022, h), .062, .058, "deadwood", rng=rng, ch=.014, taper=.74)
    off = .055                                    # centre of a withy lying against a stake
    z = .11
    row = 0
    while z < 1.04:
        z0 = z + rng.normal() * .006
        drift = rng.normal() * .014
        pts, rad = [], []
        pattern = [1 if (j + row) % 2 == 0 else -1 for j in range(len(sx))]
        short = row in (5, 11)                    # two withies were broken off part way
        last = len(sx) - 1 if not short else (2 if row == 5 else 3)
        pts.append((sx[0] - rng.uniform(.05, .11), pattern[0] * off * .9, z0 + rng.normal() * .01))
        rad.append(.011)
        for j in range(last + 1):
            pts.append((sx[j], pattern[j] * off, z0 + .018 * (sx[j] / 3.0)))
            rad.append(rng.uniform(.017, .022))
            if j < last:
                pts.append(((sx[j] + sx[j + 1]) / 2, drift * (.5 + .5 * (j % 2)), z0 + .018 * ((sx[j] + sx[j + 1]) / 6.0)))
                rad.append(rng.uniform(.015, .020))
        if not short:
            pts.append((sx[-1] + rng.uniform(.04, .10), pattern[-1] * off * .85, z0 + .02))
            rad.append(.010)
        b.tube(pts, rad, 4, "deadwood")
        z += rng.uniform(.054, .066)
        row += 1
    # two binding withies twisted round the stake heads
    for zz in (1.00,):
        pts = [(x - .06, .054 if (j % 2) else -.054, zz + .01 * j) for j, x in enumerate(sx)]
        b.tube(pts, [.013] * len(pts), 4, "deadwood")
    for _ in range(2):
        stone(b, T(rng.uniform(-.2, 3.1), rng.uniform(.12, .28), .04) @ R("Z", rng.uniform(0, 360)), (.22, .16, .14), "scree", rng, chip=1, bevel=0)


def fence_gate(b):
    """3 m field gate between two posts: five bars, a diagonal brace and iron straps; the leaf has dropped."""
    rng = RNG(103)
    for x, lean in ((0.0, .02), (3.0, -.015)):
        beam(b, (x, 0, -.5), (x + lean, rng.normal() * .02, 1.38), .16, .15, "deadwood", rng=rng, taper=.88, ch=.014)
        for z in (.42, 1.02):
            beam(b, (x - .02, -.10, z), (x + .02, .10, z), .035, .03, "iron", up=(1, 0, 0), rng=rng)   # iron band
    # the leaf hangs from two iron hinges on the left post and has sagged at the far end
    sag = R("Z", -2.6)
    for z in (.44, 1.02):
        b.cyl((-.02, -.10, z), (-.02, -.20, z), .018, None, 8, "iron", .0)       # pintle pin
        with b.at(T(.06, -.11, 0) @ sag):
            beam(b, (-.12, -.055, z), (.62, -.055, z - .015), .05, .022, "iron", up=(0, 1, 0), rng=rng)   # strap over the stile
            for px in (.16, .42, .60):
                b.cyl((px, -.06, z), (px, -.085, z), .014, None, 6, "iron", .0)
    with b.at(T(.06, -.11, 0) @ sag):
        for x in (.14, 2.62):
            beam(b, (x, 0, .32), (x, 0, 1.16), .085, .055, "timber", up=(0, 1, 0), rng=rng)
        for k, z in enumerate((.36, .55, .75, .95, 1.14)):
            if k == 2:                                          # middle bar snapped at the far end
                beam(b, (.05, 0, z), (2.24, 0, z - .025), .10, .038, "timber", up=(0, 1, 0), rng=rng, segs=2, broken=(0, .30))
                beam(b, (2.50, .01, z - .045), (2.74, 0, z), .10, .038, "timber", up=(0, 1, 0), rng=rng, broken=(.26, 0))
            else:
                beam(b, (.02, 0, z), (2.76, 0, z), .10, .036, "timber", up=(0, 1, 0), rng=rng, segs=2, sag=.008)
        beam(b, (.16, .052, .40), (2.60, .052, 1.12), .085, .032, "timber", up=(0, 1, 0), rng=rng, segs=2)   # brace on the back
        for x, z in ((.55, .36), (.55, .95), (2.3, .95), (2.3, .55)):        # pegs through the stiles
            b.cyl((x, -.045, z), (x, -.075, z), .012, None, 6, "timber", .0)
        b.cyl((2.48, -.055, .82), (2.72, -.055, .82), .016, None, 8, "iron", .0)   # latch bar
    for _ in range(2):
        stone(b, T(rng.uniform(.1, 2.8), rng.uniform(-.35, .35), .05) @ R("Z", rng.uniform(0, 360)), (.26, .2, .16), "scree", rng, chip=1, bevel=0)


def post_tether(b):
    """Old tethering post: split, leaning oak with a rope groove, iron band and ring, packed with stones at the foot."""
    rng = RNG(109)
    top = V((.07, -.05, 1.46))
    beam(b, (0, 0, -.5), top, .19, .18, "deadwood", rng=rng, taper=.86, ch=.022, segs=3, broken=(0, .10))
    axis = (top - V((0, 0, -.5))).normalized()
    at = lambda z: V((0, 0, -.5)) + axis * (z + .5)
    for z, h in ((.98, .050), (.30, .040)):                       # iron bands hold the split wood together
        c = at(z)
        for sx, sy, lx, ly in ((0, -1, .105, .012), (0, 1, .105, .012), (-1, 0, .012, .105), (1, 0, .012, .105)):
            p = c + V((sx * .094, sy * .090, 0))
            with b.at(T(p.x, p.y, p.z)):
                b.box((lx * 2, ly * 2, h), mat="iron", bevel=.003)
    c = at(.98) + V((0, -.118, 0))                                # eye and ring, hanging
    b.cyl(c + V((0, .02, 0)), c + V((0, -.045, 0)), .016, None, 8, "iron", .0)
    ring = [c + V((.085 * math.sin(a), -.040 + .010 * math.cos(a), -.085 + .085 * math.cos(a))) for a in np.linspace(0, TAU, 19)]
    b.tube(ring, .0115, 7, "iron", caps=(False, False))
    for k in range(3):                                            # rope remains: three turns and a frayed end
        z = .66 + .034 * k
        q = at(z)
        b.tube([q + V((.108 * math.cos(a), .104 * math.sin(a), .010 * math.sin(a + k))) for a in np.linspace(0, TAU, 15)], .016, 6, "canvas", caps=(False, False))
    q = at(.66)
    b.tube([q + V((.10, -.05, 0)), q + V((.135, -.09, -.10)), q + V((.12, -.12, -.27)), q + V((.15, -.13, -.42))], [.016, .016, .014, .006], 6, "canvas")
    heap(b, rng, .46, .40, .08, "soil", res=.15, seed=9, flat=.2)
    for k in range(5):
        a = k * TAU / 5 + rng.uniform(-.3, .3)
        stone(b, T(.24 * math.cos(a), .22 * math.sin(a), .05) @ R("Z", rng.uniform(0, 360)), (rng.uniform(.16, .26), .15, .13), "limestone", rng, chip=1, bevel=0)


def milestone(b):
    """Wayside milestone: a rounded limestone slab, weathered and leaning, with a cut band under the head."""
    rng = RNG(105)
    w, d, h = .34, .22, 1.02
    out = [(-w / 2, -.42), (w / 2, -.42), (w / 2, h * .52), (w * .42, h * .78), (w * .20, h * .95), (0.0, h * 1.0),
           (-w * .20, h * .95), (-w * .42, h * .78), (-w / 2, h * .52)]
    tilt = R("X", 5) @ R("Y", -6)
    with b.at(tilt @ T(0, d / 2, 0) @ R("X", 90)):
        p = b.prism(out, d, "limestone", bevel=.016, taper=.96)
        p["edge"] = [1 if k < len(p["f"]) else 0 for k in range(len(p["f"]))]
    # worn raised band across the face, as on old wayside markers
    with b.at(tilt):
        block(b, [(-w * .40, h * .60), (w * .40, h * .60), (w * .40, h * .66), (-w * .40, h * .66)], -d / 2 - .022, -d / 2 + .002, None, "limestone", rng, ch=.006, jitter=.003)
        block(b, [(-.035, h * .74), (.035, h * .74), (.035, h * .88), (-.035, h * .88)], -d / 2 - .020, -d / 2 + .002, None, "limestone", rng, ch=.005, jitter=.001)
        block(b, [(-.085, h * .80), (.085, h * .80), (.085, h * .835), (-.085, h * .835)], -d / 2 - .020, -d / 2 + .002, None, "limestone", rng, ch=.005, jitter=.001)
    heap(b, rng, .42, .34, .07, "soil", res=.15, seed=5, flat=.2)
    for _ in range(3):
        stone(b, T(rng.normal() * .3, rng.uniform(.14, .3), .04) @ R("Z", rng.uniform(0, 360)), (.2, .15, .12), "limestone", rng, chip=2, bevel=0)


def haycart(b):
    """Two-wheeled hay cart: plank bed, ladder sides, long shafts on the ground, load of loose hay."""
    rng = RNG(107)
    tilt = R("X", -3) @ R("Y", 2)                        # the shafts rest on the ground
    with b.at(T(0, 0, 0) @ tilt):
        x0, x1 = -1.15, 1.15
        for k in range(5):
            y = -.48 + .24 * k
            beam(b, (x0, y, .78), (x1, y, .78 + rng.normal() * .01), .225, .035, "planks", rng=rng, segs=2, broken=(0, .14 if k == 1 else 0))
        for x in (-.9, 0.0, .9):
            beam(b, (x, -.60, .72), (x, .60, .72), .085, .085, "timber", rng=rng)
        for s in (-1, 1):
            beam(b, (-1.22, s * .42, .68), (1.22, s * .42, .68), .10, .11, "timber", rng=rng, segs=2)
            for k in (1, 2):
                beam(b, (-1.16, s * .60, .82 + .24 * k), (1.16, s * .60, .82 + .24 * k), .22, .028, "planks", up=(0, 1, 0), rng=rng)
            for x in (-1.14, -.40, .40, 1.14):
                beam(b, (x, s * .62, .78), (x, s * .66, 1.34), .055, .05, "timber", up=(0, 1, 0), rng=rng)
        for s in (-1, 1):
            beam(b, (1.22, s * .42, .66), (2.55, s * .34, .06), .075, .085, "timber", rng=rng, segs=2)   # shafts
        beam(b, (-1.16, -.48, .80), (-1.16, .48, .80), .22, .03, "planks", up=(1, 0, 0), rng=rng)
        beam(b, (1.16, -.48, .80), (1.16, .48, .80), .22, .03, "planks", up=(1, 0, 0), rng=rng)
        for s in (-1, 1):
            with b.at(T(0, s * .70, .58) @ R("X", 90) @ R("Z", rng.uniform(0, 24))):
                wheel(b, .54, spokes=7, n=16)
        beam(b, (0, -.64, .58), (0, .64, .58), .065, .07, "timber", rng=rng)
        # hay load heaped in the bed and over the side rails
        with b.at(T(0, 0, .82)):
            hay = heap(b, rng, .84, .47, .74, "straw", res=.20, seed=8)
            for _ in range(6):                                 # wisps hanging over the sides and back
                a = rng.uniform(0, TAU)
                x, y = .86 * math.cos(a), .48 * math.sin(a)
                p = V((x, y, hay(x, y) * .55))
                d = V((math.cos(a), math.sin(a), -.30)).normalized()
                beam(b, p, p + d * rng.uniform(.20, .44) + V((0, 0, rng.uniform(-.14, .02))), .05, .012, "straw", up=(0, 0, 1),
                     rng=rng, taper=.4, broken=(0, .08))


E = lambda fn, budget, ao=.6, size=None, tol=.15: Asset(build=fn, material="env", budget=budget, ao=ao, size=size, tol=tol)
ASSETS = {
    "bridge": E(bridge, 10000, 1.6, (30, None, None)),
    "log_a": E(log_long, 1500), "log_b": E(log_short, 1500), "stump_a": E(stump_cut, 1500), "stump_b": E(stump_torn, 1500),
    "tent": E(tent, 2500), "tent_fallen": E(tent_fallen, 2500), "crate": E(crate, 1500, .3),
    "crate_broken": E(lambda b: crate(b, seed=62, broken=True), 1500, .3), "barrel": E(barrel, 1500, .3),
    "campfire": E(campfire, 2500, .4), "wagon": E(wagon, 6000),
    "fence_a": E(fence, 1500), "fence_b": E(lambda b: fence(b, 92, 1), 1500), "signpost": E(post, 1500), "handcart": E(handcart, 2500),
    "fence_wattle": E(fence_wattle, 1500, .5), "fence_gate": E(fence_gate, 1500, .5),
    "milestone": E(milestone, 1500, .5), "post_tether": E(post_tether, 1500, .5), "haycart": E(haycart, 1500, .7),
}
