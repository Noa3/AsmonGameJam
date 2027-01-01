"""SHARED-RUINKIT2: extra ruins pieces usable in all three missions, pale limestone like ENV-RUINS.

Every piece has its origin at the centre on the ground (y = 0 is the foot line, blocks reach below it).
Run: blender/run.sh blender/build_assets.py -- env/ruinkit2 [name ...]
"""
import math

import numpy as np
from aegis.assets import Asset
from aegis.geo import R, T, lerp, pl
from envlib import V, Wall, _quad_piece, beam, block, heap, n1, rubble, spot_disc, stone

RNG = np.random.default_rng
TAU = 2 * math.pi


def crown(points, rough=.35, seed=1):
    f = pl(points)
    return lambda x: f(x) + rough * (n1(x, .9, seed) * 1.1 + n1(x, 2.3, seed + 5) * .6)


# ---------------------------------------------------------------- helpers
def stone_box(b, lo, hi, rng, mat="limestone", ch=.018):
    lo, hi = [min(a, c) for a, c in zip(lo, hi)], [max(a, c) for a, c in zip(lo, hi)]      # swapped corners turned stones inside out
    return block(b, [(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], lo[1], hi[1], None, mat, rng, ch=ch)


# ---------------------------------------------------------------- collapsed vault
def vault_collapsed(b):
    """5 m of barrel vault over two walls. At -X the barrel is whole, towards +X its crown has come down.

    The shell is 0.4 m thick, built of staggered courses along X, and every stone at the break is a whole block, so the
    edge shows the thickness. Three transverse ribs of limestone and terracotta carry it; they outlast the shell.
    """
    rng = RNG(301)
    L, r, H, t = 5.0, 2.1, 2.25, .40                    # length, inner radius, top of the walls, shell
    cz, rm = H + .25, r + .2                             # springing line above the impost course
    # --- walls 0.75 m thick
    for s in (1, -1):
        with b.at(T(0, s * (r + .375), 0), R("Z", 0 if s > 0 else 180)):
            e = .46                                      # bonded ends: through stones and pairs in turn, no joint runs up the wall
            w = Wall(b, L - 2 * e, H, .75, 301 + s, None, x0=-L / 2 + e, z0=-.40, block=(.9, 1.6), course=(.42, .56), chips=1.6, ends="none", dx=.9, mortar_step=1.4,
                     rough=.34, depth=.028)
            for x0, x1 in ((-L / 2, -L / 2 + e), (L / 2 - e, L / 2)):
                for k, (z0, z1) in enumerate(zip(w.zs, w.zs[1:])):
                    q = rng.uniform(-.14, .14)
                    for y0, y1 in (((-.375, .375),) if (k + (x0 > 0)) % 2 else ((-.375, q - .005), (q + .005, .375))):
                        o = rng.uniform(-.008, .012, 2)
                        stone_box(b, (x0 + .005, y0 - o[0] * (y0 < -.3), z0 + .006), (x1 - .005, y1 + o[1] * (y1 > .3), z1 - .006), rng, ch=.018)
        # impost course, stands out on the inside
        x = -L / 2
        while x < L / 2 - .01:
            w = rng.uniform(.95, 1.45)
            w = L / 2 - x if L / 2 - x - w < .6 else w
            y0, y1 = sorted((s * (r - .15), s * (r + .735)))
            stone_box(b, (x + .007, y0, H + .004), (x + w - .007, y1, H + .246), rng, ch=.024)
            x += w
    # --- shell
    n = 15
    step = math.pi * rm / n
    fn = lambda x, y, z: V((x, (r + y) * math.cos(z / rm), cz + (r + y) * math.sin(z / rm)))
    up = pl([(-2.5, 200), (-.95, 200), (-.70, 96), (0, 70), (.9, 52), (1.7, 33), (2.5, 41)])      # height of the break on the +Y side, degrees
    dn = pl([(-2.5, 200), (-1.15, 200), (-.85, 84), (-.2, 47), (.7, 26), (1.5, 13), (2.5, 24)])   # and on the -Y side
    for k in range(n):
        a = 180 * (k + .5) / n
        lim, ang = (up, a) if a <= 90 else (dn, 180 - a)
        x, first = -L / 2, True
        while x < L / 2 - .01:
            w = rng.uniform(.80, 1.25) * (.55 if first and k % 2 else 1)
            first = False
            w = L / 2 - x if L / 2 - x - w < .42 else w
            if ang < lim(x + w * .5) + rng.uniform(-4, 5):
                o, e = rng.uniform(-.014, .016), rng.uniform(-.02, .02)
                z0, z1, g = k * step, (k + 1) * step, .006
                block(b, [(x + g, z0 + g), (x + w - g, z0 + g), (x + w - g, z1 - g), (x + g, z1 - g)], o, t + e, fn, "limestone", rng, ch=.018, jitter=.004)
                for d, flip in ((.035, False), (t - .04, True)):           # bed mortar closes the joints
                    q = [fn(u, d, v) for u, v in ((x - g, z0 - g), (x + w + g, z0 - g), (x + w + g, z1 + g), (x - g, z1 + g))]
                    b.add(q, [[3, 2, 1, 0] if flip else [0, 1, 2, 3]], "mortar")
            x += w
    # --- ribs, one voussoir pale, one red
    m, rw, hw = 17, r - .05, .24
    fr = lambda x, y, z: V((x, (rw + y) * math.cos(z), cz + (rw + y) * math.sin(z)))

    def rib_stone(x, k, f=fr):
        a0, a1, g = math.pi * k / m, math.pi * (k + 1) / m, .004
        block(b, [(x - hw, a0 + g), (x + hw, a0 + g), (x + hw, a1 - g), (x - hw, a1 - g)], -.14 + rng.uniform(-.008, .008), .10, f,
              "terracotta" if k % 2 else "limestone", rng, ch=.016, jitter=.002)
    for x, hi, lo in ((-2.10, 180, 180), (.05, 82, 52), (2.10, 50, 33)):
        for k in range(m):
            a = 180 * (k + .5) / m
            if (a < hi if a <= 90 else 180 - a < lo):
                rib_stone(x, k)
        for s in (1, -1):                                # corbel below the impost
            o = [(r - .15, H), (r - .11, H - .16), (r + .02, H - .46), (r + .16, H - .46), (r + .16, H)]
            vs = [(x - hw, s * y, z) for y, z in o] + [(x + hw, s * y, z) for y, z in o]
            fs = [list(range(5)), [9, 8, 7, 6, 5]] + [[(i + 1) % 5, i, 5 + i, 5 + (i + 1) % 5] for i in range(5)]
            b.add(vs, fs if s < 0 else [f[::-1] for f in fs], "limestone", bevel=.016, angle=18, smooth=30)
    # --- rubble packing on the haunches, from the outer edge of the wall up to the shell, washed out unevenly
    for s, lim in ((1, up), (-1, dn)):
        xs = np.linspace(-L / 2 + .02, L / 2 - .02, 17)
        vs, fs, hold = [], [], []
        for i, x in enumerate(xs):
            low = 1.3 * n1(x * 1.15 + 7 * s, 1.0, 307) + rng.uniform(-.05, .05)
            top = math.radians(max(8, min(25 + 24 * low, lim(x) - 5)))
            e = V((0, (r + t - .03) * math.cos(top), cz + (r + t - .03) * math.sin(top)))
            a = V((0, r + .70 - .30 * max(0.0, min(1.0, .25 - low * 1.3)) + rng.uniform(-.03, .0), H + .27 + .14 * max(0.0, low)))      # bares the impost where it is low
            row = [V((0, a.y + .01, H + .20)), a] + [a.lerp(e, q) + V((0, .05 * rng.uniform(-1, 1), (.13 if q < .5 else .09) * rng.uniform(-1, .8))) for q in (.34, .70)] + [e]
            vs += [(x, s * p.y, p.z) for p in row]
            hold.append((x, a, e))
        m5 = 5
        for i in range(len(xs) - 1):
            for q in range(m5 - 1):
                f = [i * m5 + q, i * m5 + q + 1, (i + 1) * m5 + q + 1, (i + 1) * m5 + q]
                fs.append(f[::-1] if s < 0 else f)
        for i, rev in ((0, s > 0), (len(xs) - 1, s < 0)):
            f = [i * m5 + q for q in range(m5)]
            fs.append(f[::-1] if rev else f)
        b.add(vs, fs, "core", smooth=14)
        for q in (4, 11):                                 # larger stones of the packing, bedded in the slope
            x, a, e = hold[q]
            u = rng.uniform(.30, .72)
            p = a.lerp(e, u)
            tilt = math.degrees(math.atan2(e.z - a.z, a.y - e.y))
            sz = rng.uniform(.9, 1.15, 3) * (.46, .36, .20)
            stone(b, T(x, s * (p.y - .05), p.z - .075) @ R("X", -s * tilt * .8) @ R("Z", rng.uniform(-35, 35)), sz, "limestone", rng, chip=1, bevel=.014)
    # --- what is missing above lies below: lime and rubble, shell stones, a piece of the rib in one
    with b.at(T(1.05, -.25, 0)):
        g = heap(b, rng, 1.75, 1.75, .62, "core", res=.36, seed=303)
        spots = ((-.95, .45, 20), (-.35, 1.05, 75), (.35, .55, -25), (.95, 1.0, 10), (1.15, .05, 60), (.15, -.20, 110), (-.60, -.55, -40), (.60, -.85, 15), (-.05, -1.20, 80),
                 (1.25, -.90, -60), (-1.35, -.35, 50))
        for i, (x, y, yaw) in enumerate(spots):
            lie = (0, 90, 90, 180, 90)[i % 5]             # on its bed, on a side, on its back
            with b.at(T(x, y, max(g(x, y), 0) + (.15 if lie == 90 else .17)) @ R("Z", yaw) @ R("X", lie + rng.normal() * 11) @ R("Y", rng.normal() * 9)):
                w = rng.uniform(.34, .52)
                block(b, [(-w, -.20), (w, -.20), (w, .20), (-w, .20)], -.20, .20, lambda u, v, z: V((u, v, z * (1 + .22 * v))), "limestone", rng, ch=.022, jitter=.02)
        with b.at(T(-.45, .15, g(-.45, .15) + .16) @ R("Z", 38) @ R("X", 6) @ R("Y", 84) @ T(0, 0, -cz - rw * .985)):
            for k in (7, 8, 9):
                rib_stone(0, k)
    rubble(b, rng, spot_disc(1.9, 1.5, .9, -.2), 8, (.18, .40), chip=(1, 1))


# ---------------------------------------------------------------- broken bridge pier
def course(b, rng, out, z0, z1, parity=0, proud=0.0, size=(.70, 1.25), gone=None, top=False, ch=(.014, .026), hollow=.34, dep=None):
    """One course of dressed facing around a closed plan `out` (counter-clockwise). Quoins turn the corners in one piece.

    gone(x, y): True where the stone is lost; there the rubble core shows, set back by `hollow` (0: nothing is built, the
    caller puts the core there). dep: how far the beds and ends of the stones reach inwards.
    """
    n = len(out)
    P = [V((*p, 0)) for p in out]
    E = [(P[(i + 1) % n] - P[i]) for i in range(n)]
    N = [V((e.y, -e.x, 0)).normalized() for e in E]
    Ln = [e.length for e in E]
    at = [sum(Ln[:i]) for i in range(n + 1)]
    # joints: never closer than 0.26 m to a corner, long and short quoins in turn
    cuts = []
    for i in range(n):
        a = .26 + (.30 if (i + parity) % 2 else 0) * min(1, Ln[i] / 1.6)
        c = Ln[i] - .26 - (.30 if (i + parity) % 2 == 0 else 0) * min(1, Ln[i] / 1.6)
        if c - a < .30:
            cuts.append(at[i] + Ln[i] / 2)
            continue
        m = max(1, round((c - a) / rng.uniform(*size)))
        w = np.cumsum([0] + list(rng.uniform(.75, 1.25, m)))
        cuts += [at[i] + a + (c - a) * q for q in w / w[-1]]
    total = at[-1]
    vs, fs, ms, ed = [], [], [], []

    def quad(pts, mat, e=0):
        k = len(vs)
        vs.extend(pts)
        fs.append(list(range(k, k + len(pts))))
        ms.append(mat)
        ed.append(e)

    def spot(u):
        u = u % total
        i = max(q for q in range(n) if at[q] <= u + 1e-9)
        return P[i] + E[i] * ((u - at[i]) / Ln[i]), N[i], i
    for a, c in zip(cuts, cuts[1:] + [cuts[0] + total]):
        g = .007
        pts, nr = [], []
        p, nn, _ = spot(a + g)
        pts.append(p)
        nr.append(nn)
        for i in range(2 * n):                            # corners inside the stone: a worn arris 5 cm wide
            u = at[i % n] + (total if i >= n else 0)
            if a + .05 < u < c - .05:
                j = i % n
                for d, q in ((-.026, j - 1), (.026, j)):
                    pts.append(P[j] + E[q] * (d / Ln[q]))
                    nr.append(N[q])
        p, nn, _ = spot(c - g)
        pts.append(p)
        nr.append(nn)
        k = len(pts)
        mid = sum(pts, V((0, 0, 0))) / k
        lost = gone and gone(mid.x, mid.y)
        h0, h1 = z0 + g, z1 - g
        up = V((0, 0, 1))
        if lost:                                          # hollow with the core behind
            for j in range(k - 1 if hollow else 0):
                q0, q1 = pts[j] - nr[j] * hollow, pts[j + 1] - nr[j + 1] * hollow
                quad([q0 + up * (z0 + .03), q1 + up * (z0 + .03), q1 + up * (z1 - .02), q0 + up * (z1 - .02)], "core")
                quad([pts[j] - nr[j] * .05 + up * z0, pts[j + 1] - nr[j + 1] * .05 + up * z0, q1 + up * (z0 + .03), q0 + up * (z0 + .03)], "core")
                quad([q0 + up * (z1 - .02), q1 + up * (z1 - .02), pts[j + 1] - nr[j + 1] * .05 + up * z1, pts[j] - nr[j] * .05 + up * z1], "core")
            continue
        o = proud + rng.uniform(-.012, .022)
        cc = rng.uniform(*ch)
        pts = [p + q * o for p, q in zip(pts, nr)]
        tg = [(pts[1] - pts[0]).normalized()] + [V((0, 0, 0))] * (k - 2) + [(pts[-2] - pts[-1]).normalized()]
        tilt = rng.uniform(-.006, .006, 2)
        F0 = [p + t * cc + up * (h0 + cc) + q * tilt[0] for p, t, q in zip(pts, tg, nr)]
        F1 = [p + t * cc + up * (h1 - cc) + q * tilt[1] for p, t, q in zip(pts, tg, nr)]
        B0 = [p - q * cc + up * h0 for p, q in zip(pts, nr)]
        B1 = [p - q * cc + up * h1 for p, q in zip(pts, nr)]
        dq = dep or (.34 if top or gone else .07)
        D0 = [p - q * dq + up * h0 for p, q in zip(pts, nr)]
        D1 = [p - q * dq + up * h1 for p, q in zip(pts, nr)]
        for j in range(k - 1):
            edge = 1 if (pts[j + 1] - pts[j]).length < .07 else 0
            quad([F0[j], F0[j + 1], F1[j + 1], F1[j]], "limestone", edge)
            quad([B0[j], B0[j + 1], F0[j + 1], F0[j]], "limestone", 1)
            quad([F1[j], F1[j + 1], B1[j + 1], B1[j]], "limestone", 1)
            quad([B1[j], B1[j + 1], D1[j + 1], D1[j]], "limestone")
            quad([D0[j], D0[j + 1], B0[j + 1], B0[j]], "limestone")
            m0, m1 = pts[j] - nr[j] * (.04 + o), pts[j + 1] - nr[j + 1] * (.04 + o)
            e0, e1 = -tg[0] * .014 if j == 0 else V((0, 0, 0)), -tg[-1] * .014 if j == k - 2 else V((0, 0, 0))
            if not edge:
                quad([m0 + e0 + up * z0, m1 + e1 + up * z0, m1 + e1 + up * z1, m0 + e0 + up * z1], "mortar")
        quad([D0[0], B0[0], B1[0], D1[0]], "limestone")
        quad([B0[0], F0[0], F1[0], B1[0]], "limestone", 1)
        quad([F0[-1], B0[-1], B1[-1], F1[-1]], "limestone", 1)
        quad([B0[-1], D0[-1], D1[-1], B1[-1]], "limestone")
    _quad_piece(b, vs, fs, ms, ed, smooth=28)


def grow(out, d):
    """Plan outline moved outwards by d with mitred corners."""
    n = len(out)
    r = []
    for i in range(n):
        a, p, c = (V((*out[q % n], 0)) for q in (i - 1, i, i + 1))
        n0, n1_ = (V((e.y, -e.x, 0)).normalized() for e in ((p - a), (c - p)))
        k = n0 + n1_
        r.append(tuple((p + k * (d / max(k.length_squared / 2, .4))).xy))
    return r


def bridge_pier(b):
    """River pier of a stone bridge that ran along X: pointed cutwater upstream (-Y), blunt one downstream.

    Above the impost the barrels of two arches spring to both sides; +X still reaches out seven courses, -X broke off
    early. The current has washed stones out of the footing at the nose and laid the oak piles bare.
    """
    rng = RNG(311)
    hx, hy = 1.05, 1.70                                   # body of the pier, half width and half length
    plan = [(-hx, -hy), (0, -3.10), (hx, -hy), (hx, hy), (.60, 2.38), (-.60, 2.38), (-hx, hy)]
    zi, zs = 3.52, 3.82                                   # under and above the impost course
    wash = lambda x, y: y < -1.0 and x < .75 and (x + .7) ** 2 + (y + 2.5) ** 2 < 2.3
    wash2 = lambda x, y: y < -1.75 and x < .30
    course(b, rng, grow(plan, .46), -.45, .10, 0, size=(.95, 1.5), gone=wash, ch=(.022, .034), hollow=0, dep=.56)
    course(b, rng, grow(plan, .28), .10, .46, 1, size=(.85, 1.35), gone=wash, ch=(.022, .034), hollow=0, dep=.38)
    course(b, rng, grow(plan, .10), .46, .78, 0, size=(.75, 1.25), gone=wash2, ch=(.030, .044), hollow=0, dep=.22)
    rows = []                                             # rubble core of the footing, eaten into at the nose
    for z, d in ((-.45, .0), (-.10, -.05), (.14, -.13), (.34, -.10), (.56, -.09), (.785, -.055)):
        o = grow(plan, d)
        q = [p for a, c in zip(o, o[1:] + o[:1]) for p in (a, (a[0] * .62 + c[0] * .38, a[1] * .62 + c[1] * .38))]
        k = .0 if z > .7 else 1.0
        rows.append([V((x * (1 - k * rng.uniform(0, .07)), y * (1 - k * rng.uniform(0, .045)), z + k * rng.uniform(-.05, .05))) for x, y in q])
    b.loft(rows, mat="core", caps=(False, False), smooth=30)
    z, k = .78, 1
    while z < zi - .05:
        h = rng.uniform(.44, .58)
        h = zi - z if zi - z - h < .36 else h
        course(b, rng, plan, z, z + h, k, size=(.85, 1.4))
        z += h
        k += 1
    course(b, rng, plan, zi, zs, k, proud=.12, top=True, ch=(.03, .045))
    b.add([(*p, zs - .02) for p in grow(plan, .02)], [list(range(len(plan)))], "mortar")
    # --- weathered caps on both cutwaters: sloping courses, the upstream one has lost its top
    for o, apex, lv, keep in (([(-hx, -hy), (0, -3.10), (hx, -hy)], (0, -hy), ((0, .36), (.36, .68), (.68, .96)), 2),
                              ([(hx, hy), (.60, 2.38), (-.60, 2.38), (-hx, hy)], (0, hy), ((0, .50), (.50, .95)), 2)):
        for i, (q0, q1) in enumerate(lv[:keep]):
            c = V((*apex, 0))
            rows = [[c + (V((*p, 0)) - c) * (1 - q) * 1.03 + V((0, 0, zs + 1.15 * q + dz)) for p in o] for q, dz in ((q0, .006), (q0, .07), (q1, -.006))]
            b.loft(rows, mat="limestone", bevel=.022, angle=20, smooth=30)
    # --- arch barrels: voussoirs 0.55 m deep, radius 3.2 m, four stones across the bridge
    R_, t = 3.2, .55
    st = .455 / (R_ + t / 2)
    for s, tops in ((1, (7, 6, 7, 6, 5)), (-1, (2, 3, 4, 3, 2))):
        f = lambda u, y, a, s=s: V((s * (hx + R_ - (R_ + y) * math.cos(a)), s * u, zs + (R_ + y) * math.sin(a)))
        for c in range(7):
            e = [-hy] + sorted(-hy + 2 * hy * (q + (.5 if c % 2 else 0) + rng.uniform(-.08, .08)) / 4 for q in range(0 if c % 2 else 1, 4)) + [hy]
            e = [q for i, q in enumerate(e) if i == 0 or i == len(e) - 1 or min(q + hy, hy - q) > .30]
            for u0, u1 in zip(e, e[1:]):
                col = min(4, int((((u0 + u1) / 2) + hy) / (2 * hy) * 5))
                if c >= tops[col]:
                    continue
                g = .007
                red = c % 2 == 1 and (u0 == -hy or u1 == hy)
                block(b, [(u0 + g, c * st + g / R_), (u1 - g, c * st + g / R_), (u1 - g, (c + 1) * st - g / R_), (u0 + g, (c + 1) * st - g / R_)],
                      rng.uniform(-.012, .016), t + rng.uniform(-.03, .03), f, "terracotta" if red else "limestone", rng, ch=.020, jitter=.003)
    # --- spandrel between the two rings: faced towards the river, rubble inside
    ext = lambda z: hx + R_ - math.sqrt(max((R_ + t) ** 2 - (z - zs) ** 2, .01))
    z = zs
    for c in range(5):
        h = .46
        a0, a1 = ext(z + .01) - .02, ext(z + h) - .02
        for s in (-1, 1):
            y0, y1 = sorted((s * (hy - .42), s * (hy - .01 + rng.uniform(-.01, .015))))
            m = rng.uniform(-.22, .22)
            parts = [(-1, m, (c < 3) if s < 0 else (c < 4)), (m, 1, c < 5 if s < 0 else c < 4)]
            for p, q, ok in parts:
                if ok:
                    lo0, lo1, hi0, hi1 = (-a0 if p == -1 else p), (a0 if q == 1 else q), (-a1 if p == -1 else p), (a1 if q == 1 else q)
                    block(b, [(lo0 + .007, z + .007), (lo1 - .007, z + .007), (hi1 - .007, z + h - .007), (hi0 + .007, z + h - .007)], y0, y1, None, "limestone", rng,
                          ch=.020, jitter=.004)
        z += h
    top = lambda x, y: 5.42 + .50 * x - .10 * abs(y) + .16 * n1(x * 2.1 + y * 1.3, 1.1, 318)
    nx, ny = 6, 8
    vs, fs = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            y = -hy + .05 + (2 * hy - .1) * j / ny
            x = lerp(-1, 1, i / nx)
            zz = top(x * .8, y) + rng.uniform(-.07, .07)
            x *= ext(min(zz, zs + 2.4)) + .03
            vs.append((x, y, zz))
    w = ny + 1
    for i in range(nx):
        for j in range(ny):
            fs.append([i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1])
    for j0, rev in ((0, False), (ny, True)):              # torn face of the core above the last facing stones
        for i in range(nx):
            p, q = vs[i * w + j0], vs[(i + 1) * w + j0]
            k0 = len(vs)
            vs += [p, q, (q[0] * .9, q[1], zs + .4), (p[0] * .9, p[1], zs + .4)]
            fs.append([k0 + 3, k0 + 2, k0 + 1, k0] if not rev else [k0, k0 + 1, k0 + 2, k0 + 3])
    b.add(vs, fs, "core", smooth=40)
    for _ in range(9):                                    # loose core stones in the break
        x, y = rng.uniform(-.75, .95), rng.uniform(-1.35, 1.35)
        stone(b, T(x, y, top(x, y) + .05) @ R("Z", rng.uniform(0, 360)) @ R("X", rng.normal() * 14), rng.uniform(.26, .46, 3) * (1.2, .95, .7), "limestone", rng, chip=2, bevel=.014)
    # --- washed-out nose: oak piles in the hollow, lost footing stones in front
    for x, y, h, lean in ((-.66, -2.78, .34, 5), (-1.12, -2.30, .18, -7), (-.18, -3.24, .24, 3), (-1.52, -1.86, .10, 8)):
        with b.at(T(x, y, 0) @ R("X", lean) @ R("Y", lean * .6)):
            b.lathe([(.115, -.45), (.108, h - .03), (.085, h), (.0, h + .025)], segs=9, mat="timber", caps=(False, False), smooth=50)
    for x, y, yaw, sz, tip in ((-2.05, -2.75, 32, (1.05, .58, .42), 9), (-1.05, -3.75, -18, (.92, .62, .36), -7), (-2.75, -1.55, 70, (.80, .52, .36), 12), (2.35, 1.1, 64, (.86, .55, .46), -10),
                               (2.75, -.35, 15, (.74, .46, .45), 16), (-2.25, .95, -40, (.78, .55, .45), 8)):
        stone(b, T(x, y, sz[2] * .30) @ R("Z", yaw) @ R("X", tip) @ R("Y", tip * .6), sz, "limestone", rng, chip=1, bevel=.022)
    rubble(b, rng, lambda q: (q.choice((-1, 1)) * q.uniform(1.7, 2.9), q.uniform(-2.6, 2.2)), 9, (.20, .42), chip=(1, 1))


# ---------------------------------------------------------------- toppled statue base
def statue_base(b):
    """Stepped limestone pedestal of a monument; the statue is snapped off at the ankles, fragments lie around."""
    rng = RNG(321)
    # three steps of dressed blocks
    for i, (w, z0, z1) in enumerate(((2.7, -.45, .30), (2.25, .31, .62), (1.85, .63, .92))):
        n = 4 - (i > 0)
        x = -w / 2
        for k in range(n):
            bw = w / n
            x0, x1 = x + .006, x + bw - .006
            for s in (-1, 1):
                y0, y1 = (-w / 2 + .006, -w / 2 + bw * .5) if s < 0 else (w / 2 - bw * .5, w / 2 - .006)
                stone_box(b, (x0, min(y0, y1), z0 + .006), (x1, max(y0, y1), z1 - .006), rng, ch=.022)
            x += bw
        # inner fill of the step so that nothing shows through
        stone_box(b, (-w / 2 + bw * .35, -w / 2 + bw * .35, z0 + .02), (w / 2 - bw * .35, w / 2 - bw * .35, z1 - .01), rng, ch=.016)
    # pedestal shaft: solid die with dressed corner pilasters standing a little proud
    pz0, pz1 = .93, 2.05
    stone_box(b, (-.70, -.70, pz0 + .004), (.70, .70, pz1 - .004), rng, ch=.024)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lo = (sx * .70 - (.22 if sx < 0 else 0), sy * .70 - (.22 if sy < 0 else 0), pz0 + .006)
            hi = (sx * .70 + (0 if sx < 0 else .22), sy * .70 + (0 if sy < 0 else .22), pz1 - .006)
            stone_box(b, lo, hi, rng, ch=.018)
    # cornice: long stones standing out
    zc0, zc1 = pz1, pz1 + .28
    x = -1.0
    while x < 1.0 - .05:
        w = min(rng.uniform(.65, 1.1), 1.0 - x)
        for s in (-1, 1):
            y0, y1 = (-.90, -.28) if s < 0 else (.90, .28)
            stone_box(b, (x + .008, y0, zc0 + .004), (x + w - .008, y1, zc1 - .004), rng, ch=.026)
        stone_box(b, (x + .01, -.28, zc0 + .004), (x + w - .01, .28, zc1 - .004), rng, ch=.02)
        x += w
    # bronze/stone feet on the plinth, snapped off above the ankles
    top = zc1
    for s in (-1, 1):
        # foot and ankle stump from stacked chipped pieces
        stone(b, T(s * .28, -.02, top + .09) @ R("Z", 8 * s), (.30, .62, .18), "limestone", rng, chip=2, bevel=.03)
        stone(b, T(s * .28, .16, top + .32) @ R("X", -12), (.26, .26, .46), "limestone", rng, chip=3, bevel=.03)
    # a piece of drapery between them, broken jagged
    vs, fs = [], []
    n = 10
    for k in range(n):
        a = TAU * k / n
        rr = .22
        h = .30 + .20 * max(0, math.sin(a * 2 + .6)) + .10 * n1(math.cos(a) * 2.1, 1.2, 321)
        vs += [(rr * 1.7 * math.cos(a), rr * 1.3 * math.sin(a) + .05, top), (rr * math.cos(a), rr * .9 * math.sin(a) + .05, top + h),
               (rr * .35 * math.cos(a), rr * .3 * math.sin(a) + .05, top + h * .72)]
    vs.append((0, .05, top + .16))
    for k in range(n):
        a, c = k * 3, ((k + 1) % n) * 3
        fs += [[a, c, c + 1, a + 1], [a + 1, c + 1, c + 2, a + 2], [a + 2, c + 2, len(vs) - 1]]
    b.add(vs, fs, "limestone", smooth=28)
    # fallen statue fragments around the base: folded drapery (flat rocks) and broken limbs
    frags = [(-1.9, -.9, 24, (1.15, .55, .42)), (1.75, 1.1, -38, (1.35, .62, .5)), (1.9, -.8, 72, (.85, .48, .36)),
             (-1.2, 1.8, 12, (.95, .42, .34)), (.4, 2.0, 55, (.6, .34, .28))]
    for x, y, yaw, sz in frags:
        m = T(x, y, sz[2] * .36) @ R("Z", yaw) @ R("X", rng.normal() * 9) @ R("Y", rng.normal() * 9)
        stone(b, m, sz, "limestone", rng, chip=4, bevel=.04)
        for _ in range(2):                              # folds of the drapery as ridges along the piece
            d = V((math.cos(math.radians(yaw + 90)), math.sin(math.radians(yaw + 90)), 0))
            o = V((x, y, sz[2] * .62))
            beam(b, o - d * sz[0] * .30 + V((rng.normal() * .1, rng.normal() * .1, 0)), o + d * sz[0] * .30 + V((rng.normal() * .1, 0, rng.normal() * .04)),
                 .11, .09, "limestone", up=(0, 0, 1), rng=rng, taper=.7)
    # a broken arm / leg segment and the head broken off
    with b.at(T(-.9, .9, .24) @ R("Z", 30) @ R("X", 90)):
        b.cyl((0, 0, 0), (0, 0, .9), .17, .13, 10, "limestone", .02)
    stone(b, T(-.75, .96, .26) @ R("Z", 40) @ R("X", 20), (.42, .38, .40), "limestone", rng, chip=4, bevel=.05)
    rubble(b, rng, spot_disc(2.4, 2.4, power=.55), 10, (.18, .42))


# ---------------------------------------------------------------- retaining wall with buttress
def retaining_wall(b):
    """8 m long, 2.4 m high retaining wall along +X from the origin, with a string course and two stepped buttresses."""
    rng = RNG(331)
    L, H = 8.0, 2.4
    Wall(b, L, H, .9, 331, None, ends="flat", x0=0.0, z0=-.65, loose=.05, detail="full", block=(.64, 1.25), course=(.33, .46),
         chips=.9, core_stones=.8, dx=.34, sink=.12)
    # plinth stones standing out on the front (earth) side
    x = 0.0
    while x < L - .02:
        w = min(rng.uniform(.9, 1.5), L - x)
        block(b, [(x + .01, -.65), (x + w - .01, -.65), (x + w - .01, .18), (x + .01, .18)], -.70, -.30, None, "limestone", rng, ch=.026, jitter=.012)
        x += w
    # coping: long stones laid on the wall top (missing in the broken middle), overhanging both faces
    x = 0.0
    while x < L - .05:
        w = min(rng.uniform(.75, 1.25), L - x)
        if not (3.7 < x + .5 < 4.7):
            block(b, [(x + .006, H - .02), (x + w - .006, H - .02), (x + w - .006, H + .17), (x + .006, H + .17)], -.66, .66, None, "limestone", rng, ch=.028, jitter=.008)
        x += w
    # two stepped buttresses on the front
    for bx in (2.1, 6.1):
        for k, (dep, z1, hw) in enumerate(((.95, .62, .62), (.70, 1.42, .5), (.48, 2.05, .38))):
            z0 = 0.0 if k == 0 else prev
            stone_box(b, (bx - hw, -.45 - dep, z0 + .006), (bx + hw, -.45 + .04, z1 - .006), rng, ch=.028)
            if k > 0:
                stone_box(b, (bx - hw * .62, -.45 - dep * .55, z0 + .006), (bx + hw * .62, -.45 + .02, z1 - .008), rng, ch=.024)
            prev = z1
        # sloping weathering stone on top of the buttress: low in front, high at the wall
        vs = [(bx - .42, -.45 - .58, 2.04), (bx + .42, -.45 - .58, 2.04), (bx + .42, -.45 - .58, 2.14), (bx - .42, -.45 - .58, 2.14),
              (bx - .42, -.45 + .06, 2.16), (bx + .42, -.45 + .06, 2.16), (bx + .42, -.45 + .06, 2.30), (bx - .42, -.45 + .06, 2.30)]
        fs = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
        b.add(vs, fs, "limestone", bevel=.024, angle=26, smooth=30)
    rubble(b, rng, lambda r: (r.uniform(.2, L - .2), r.uniform(-1.6, -.9)), 7, (.24, .55))


def _asset(fn, budget=8000, ao=.8, size=None, tol=.2):
    return Asset(build=fn, material="env", budget=budget, ao=ao, size=size, tol=tol)


ASSETS = {
    "vault_collapsed": _asset(vault_collapsed, size=(5.6, None, None)),
    "bridge_pier_ruin": _asset(bridge_pier),
    "statue_base": _asset(statue_base, ao=.7),
    "retaining_wall": _asset(retaining_wall, size=(8.0, None, None)),
}
