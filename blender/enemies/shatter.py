"""Armour debris for every boss (CIN-SHATTER): torn plates, trim strips, gears, crown points, hoses. Built by paladin.py."""
import math
import random

from mathutils import Vector as V

import fracture as FR
from aegis.geo import R, aim, bezier, lerp, linspace, T
from paladin_base import BR, DK, GN, IR, TAU, fleuron, rivet


def ripped(w, h, seed, n, straight, cracks):
    """Outline of a torn-off piece of plate: [(point, tongue number or None on a factory edge)].

    Sides listed in `straight` (B, R, T, L) keep their factory edge. Cracks run in from the torn sides; the
    metal between two cracks is one tongue that bends as a whole.
    """
    r = random.Random(seed)
    lim = {"B": (1, -1), "T": (1, 1), "L": (0, -1), "R": (0, 1)}
    o = []
    for k in range(n):
        a = TAU * (k + r.uniform(-.3, .3)) / n
        s, c = math.sin(a), math.cos(a)
        q = (abs(s) ** 4 + abs(c) ** 4) ** -.25 * (1 - .24 * r.random())
        pt = [c * q * w / 2, s * q * h / 2]
        for side in straight:
            i, g = lim[side]
            e = (w, h)[i] / 2 * .86
            if pt[i] * g > e * .70:
                pt[i] = g * e
        o.append(tuple(pt))
    o = FR.ccw(o)

    def factory(p_, q_):
        return any(abs(p_[lim[s][0]] - q_[lim[s][0]]) < 1e-6 and abs(abs(p_[lim[s][0]]) - (w, h)[lim[s][0]] / 2 * .86) < 1e-6 for s in straight)
    out, tongue = [], 0
    torn_sides = [k for k in range(len(o)) if not factory(o[k], o[(k + 1) % len(o)])]
    split = set(r.sample(torn_sides, min(cracks, len(torn_sides))))
    for k in range(len(o)):
        p_, q_ = o[k], o[(k + 1) % len(o)]
        if k not in torn_sides:
            out.append((p_, None))
            continue
        L = math.hypot(q_[0] - p_[0], q_[1] - p_[1])
        way = FR.jag(p_, q_, max(.05, min(w, h) / 6), .05 * min(w, h) * min(1, L), seed * 31 + k)[:-1]
        if k in split:
            i = max(1, len(way) // 2)
            m = way[i] if i < len(way) else ((p_[0] + q_[0]) / 2, (p_[1] + q_[1]) / 2)
            dp = r.uniform(.45, .68)
            tip = (m[0] * (1 - dp) + r.uniform(-.06, .06) * w, m[1] * (1 - dp) + r.uniform(-.06, .06) * h)
            gx, gy = (q_[0] - p_[0]) / L * .018 * (1 + w), (q_[1] - p_[1]) / L * .018 * (1 + w)
            out += [(x, tongue) for x in way[:i]] + [((m[0] - gx, m[1] - gy), tongue), (tip, -1)]
            tongue += 1
            out += [((m[0] + gx, m[1] + gy), tongue)] + [(x, tongue) for x in way[i + 1:]]
        else:
            out += [(x, tongue) for x in way]
    return out


def debris(w, h, seed, radius, t=.035, mat=IR, straight=(), rivets=2, n=9, cracks=2, roll=1.0):
    """Torn armour piece: curved plate, tongues of sheet steel rolled out along the tears, rest of the trim."""
    def fn(b):
        r = random.Random(seed * 7)
        rows = ripped(w, h, seed, n, straight, cracks)
        o = [q for q, _ in rows]
        N = len(o)
        tear = [(o[k], o[(k + 1) % N], rows[k][1] if rows[k][1] not in (None, -1) else rows[(k + 1) % N][1]) for k in range(N) if rows[k][1] is not None and rows[k][1] != -1
                and rows[(k + 1) % N][1] != -1]
        bow = [r.choice((-1, 1, 1, 1)) * r.uniform(.45, 1.25) * roll for _ in range(cracks + 2)]
        tw, reach, rho = r.uniform(-.30, .30), min(w, h) * .24, min(w, h) * .15

        def pos(x, y, z=0.0):
            a = x / radius
            q = V((math.sin(a) * (radius + z), y, math.cos(a) * (radius + z) - radius))
            return R("Y", math.degrees(tw * y / max(h, .3))) @ q

        def bent(x, y, z=0.0):
            best = min(tear, key=lambda s: FR.seg_dist((x, y), s[0], s[1]))
            d = FR.seg_dist((x, y), best[0], best[1])
            k = bow[best[2] % len(bow)] if best[2] is not None and best[2] >= 0 else 0
            if d >= reach or abs(k) < 1e-3:
                return pos(x, y, z)
            e = V((best[1][0] - best[0][0], best[1][1] - best[0][1])).normalized()
            out = V((e.y, -e.x))
            g = min(1.9, (reach - d) / rho * abs(k))
            rr = rho / abs(k)
            s = reach - d
            x0, y0 = x - out.x * s, y - out.y * s
            sgn = 1 if k > 0 else -1
            m = rr * math.sin(g) - sgn * z * math.sin(g)
            return pos(x0 + out.x * m, y0 + out.y * m, sgn * rr * (1 - math.cos(g)) + z * math.cos(g))
        FR.sheet(b, bent, o, step=max(w, h) / 5.5, t=t, mat=mat, wall=GN, back_mat=DK, bevel=0, smooth=42)
        for k in range(N):
            if rows[k][1] is not None:
                continue
            p_, q_ = o[k], o[(k + 1) % N]
            nx, ny = -(q_[1] - p_[1]), q_[0] - p_[0]
            L = math.hypot(nx, ny)
            nx, ny = nx / L, ny / L
            b_ = min(.045, .15 * min(w, h))
            rings = [[bent(lerp(p_[0], q_[0], c) + nx * d, lerp(p_[1], q_[1], c) + ny * d, z) for d, z in ((b_, -.002), (b_ * .8, .012), (b_ * .2, .012), (0, -.004))] for c in (0, .25, .5, .75, 1)]
            b.loft(rings, mat=BR, closed=False, caps=(False, False), smooth=40)
            if L > .16:
                x, y = (p_[0] + q_[0]) / 2 + nx * b_ * 1.9, (p_[1] + q_[1]) / 2 + ny * b_ * 1.9
                rivet(b, aim(bent(x, y), bent(x, y, .2)), .018)
        for _ in range(rivets):
            x, y = r.uniform(-.22, .22) * w, r.uniform(-.22, .22) * h
            rivet(b, aim(bent(x, y), bent(x, y, .2)), .020)
    return fn


def rivet_strip(L, w, seed, bend=1.0, mat=BR):
    """Trim strip ripped off, twisted, with its rivets."""
    def fn(b):
        r = random.Random(seed)
        pts = bezier([(0, 0, 0), (L * .3, r.uniform(-.1, .1) * L * bend, .10 * L * bend), (L * .62, r.uniform(-.12, .12) * L * bend, -.04 * L * bend), (L * .95, r.uniform(-.1, .1) * L, .16 * L * bend)], 4)
        N = len(pts) - 1
        rings = []
        fr = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, N)] - pts[max(i - 1, 0)]).normalized()
            a = math.radians(r.uniform(-4, 4) + 70 * bend * math.sin(2.2 * i / N))
            s = V((-d.y, d.x, 0)).normalized()
            u = d.cross(s)
            s, u = s * math.cos(a) + u * math.sin(a), u * math.cos(a) - s * math.sin(a)
            k = w * (1 if 0 < i < N else .35 + .4 * r.random())
            rings.append([p - s * k - u * .012, p + s * k - u * .012, p + s * k + u * .012, p - s * k + u * .012])
            fr.append((p, u))
        b.loft(rings, mat=mat, bevel=.004, smooth=24)
        for i in range(2, N, 3):
            p, u = fr[i]
            rivet(b, aim(p + u * .012, p + u), w * .42, "gold")
    return fn


def gear_piece(r0, teeth, arc, w, seed):
    """Broken section of a gear wheel with one spoke left."""
    def fn(b):
        rr = random.Random(seed)
        o = []
        n = teeth * 4
        for k in range(n + 1):
            a = math.radians(arc) * k / n
            q = r0 * (1.0 if k % 4 in (1, 2) else .84)
            o.append((q * math.cos(a), q * math.sin(a)))
        inn = [(r0 * (.66 + .04 * rr.uniform(-1, 1)) * math.cos(a), r0 * .66 * math.sin(a)) for a in linspace(math.radians(arc), 0, 7)]
        end = [(r0 * .78 * math.cos(math.radians(arc + 5)), r0 * .78 * math.sin(math.radians(arc + 5)))]
        b.prism(o + end + inn + [(r0 * .76 * math.cos(-.07), r0 * .76 * math.sin(-.07))], w, mat=GN, side_mat="steel", bevel=.005)
        a = math.radians(arc * .5)
        d = V((math.cos(a), math.sin(a), 0))
        s = V((-d.y, d.x, 0))
        b.loft([[d * q + s * k + V((0, 0, w * .2)), d * q - s * k + V((0, 0, w * .2)), d * q - s * k + V((0, 0, w * .8)), d * q + s * k + V((0, 0, w * .8))]
                for q, k in ((r0 * .72, .075 * r0), (r0 * .40, .060 * r0), (r0 * (.20 + .1 * rr.random()), .03 * r0))], mat=BR, bevel=.005)
    return fn


def crown_point(k, seed):
    def fn(b):
        fleuron(b, R("Z", 8 * seed), .47 * k, k, "gold")
        o = FR.jag((-.16 * k, -.02), (-.13 * k, -.15 * k), .05, .012, seed)[:-1] + FR.jag((-.13 * k, -.15 * k), (.15 * k, -.13 * k), .05, .014, seed + 1)[:-1] + [(.17 * k, -.02)]
        FR.sheet(b, lambda x, y, z=0: V((x, y, z - 1.4 * x * x + .012)), o, step=.08, t=.026, mat="gold", wall=GN, back_mat=BR, bevel=.003)
        rivet(b, T(0, -.075 * k, .012), .020, BR)
    return fn


def torn_hose(L, r, seed):
    def fn(b):
        q = random.Random(seed)
        pts = [(0, 0, 0), (L * .3, .16 * L, .10 * L), (L * .65, -.08 * L, .05 * L), (L, .10 * L * q.uniform(-1, 1), .20 * L)]
        b.hose(pts, r, segs=5, mat="rubber", ribs=L / 4, n=3)
        for p, d in ((V(pts[0]), V(pts[0]) - V(pts[1])), (V(pts[-1]), V(pts[-1]) - V(pts[-2]))):
            with b.at(aim(p, p + d)):
                b.lathe([(r * 1.1, -r), (r * 1.5, -r * .6), (r * 1.5, r * .6), (r * 1.1, r), (r * .5, r * .3)], segs=8, mat=BR, caps=(False, True))
    return fn


SHATTER = [
    debris(1.95, 1.25, 1, 1.05, .050, straight="B", n=10, cracks=3), debris(1.55, 1.00, 2, .80, .046, straight="L", n=10, cracks=3), debris(1.30, .90, 3, .70, .046, straight="BR", n=10),
    debris(1.05, .95, 4, .60, .042, straight="T", n=9, cracks=3), debris(.95, .62, 5, .55, .040, n=9, cracks=3), debris(.80, .70, 6, .48, .040, straight="R"),
    debris(.72, .40, 7, .50, .034, mat=GN), debris(.58, .48, 8, .42, .034, straight="B"), debris(.46, .32, 9, .40, .030, n=8),
    debris(.34, .26, 10, .35, .028, n=7, rivets=1, cracks=1), debris(.24, .18, 11, .30, .024, n=7, rivets=1, cracks=1),
    rivet_strip(1.70, .050, 1, .9), rivet_strip(1.05, .042, 2, 1.1), rivet_strip(.60, .036, 3, 1.3, GN),
    gear_piece(.55, 5, 105, .11, 1), gear_piece(.30, 4, 130, .07, 2),
    crown_point(1.0, 1), crown_point(1.5, 2), torn_hose(.85, .045, 1),
    debris(.60, 1.35, 12, .26, .038, straight="L", n=10, cracks=3),
]
