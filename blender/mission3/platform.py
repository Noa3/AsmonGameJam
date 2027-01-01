"""M3-FORTRESS ready-made platforms for the bridge chain, plus courtyard paving, stairs, lamp and railing.

Run: blender/run.sh blender/build_assets.py -- mission3/platform [asset ...]

  platform_resupply   58 m along Y x 64 m across X, z = 0, bridge landings of 10 m at -Y and +Y
  platform_step_a     47 x 50 m
  platform_step_b     36 x 50 m
  stairs_wide         6 m wide stone stair, 4.5 m run, 3 m rise, rising towards +Y; origin centre of the foot
  paving_medallion    20 x 20 m brass compass star set flush in the paving, origin at the centre, top at z = 0
  lamp_post           5.2 m cast iron lamp post with a warm lantern, origin at the foot
  railing_10          10 m guard rail of iron and brass, 1.15 m high + 0.46 m stone curb (human scale)
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from common import (TAU, X, Y, Z, R, T, SLATE, PAVE, KERB, ang, bar, block8, box, cells, chain, corner_block, edge_frame, edge_trim, facing, flange, grate, hatch, ibeam,
                    kerb_run, lantern, line, linspace, pave, plate, channel_drain, flat_strip, slabs, vaults, wheel, post, rail, sheet, small_lamp, strips, studs, torus)


def pave_platform(s, L, W, border=3.0, k=1.25, mat=SLATE, bmat=PAVE):
    """Slate field with a pale stone border inside the kerb."""
    x0, x1, y0, y1 = -W / 2 + k, W / 2 - k, -L / 2 + k, L / 2 - k
    bx0, bx1, by0, by1 = -W / 2 + k + border, W / 2 - k - border, -L / 2 + k + border, L / 2 - k - border
    w = 5.5                                                    # the main road runs through in big worn slabs
    ny = max(3, round((by1 - by0) / 7))
    slabs(s, -w, w, y0, y1, 0.0, mat, 1.90, 90, 6, ny, lambda x, y: max(0.0, 1 - (abs(x) / 5.2) ** 2))
    for sx in (-1, 1):
        a, c = sorted((sx * w, sx * (w + .55)))
        box(s, (a, y0, -.2), (c, y1, .035), KERB, 0.0, axis=1, caps=False)
        xm = sx * (w + .55 + bx1) / 2
        for (e, f), unit, rot in (((w + .55, abs(xm)), 1.25, 0), ((abs(xm), bx1), 1.05, 90)):
            a, c = sorted((sx * e, sx * f))
            slabs(s, a, c, by0, by1, 0.0, mat, unit, rot, 2, ny)
        a, c = sorted((sx * (w + .55), sx * x1))
        slabs(s, a, c, y0, by0, 0.0, bmat, 1.45, 0, 2, 1)
        slabs(s, a, c, by1, y1, 0.0, bmat, 1.45, 0, 2, 1)
        a, c = sorted((sx * bx1, sx * x1))
        slabs(s, a, c, by0, by1, 0.0, bmat, 1.45, 0, 1, ny)
    return bx0, bx1, by0, by1


def platform(L, W, opens=("-Y", "+Y"), grand=False, chains=2, hatches=1, seed=1, njoist=5):
    """Rectangular platform from one mesh. grand = heavy corner piers with lamps; otherwise slim corner stones."""
    k = 1.25
    gap = (W / 2 - 5.0, W / 2 + 5.0)
    sides = [  # (p0, p1, interior)
        ((-W / 2, -L / 2), (W / 2, -L / 2), (0, 1)),
        ((W / 2, -L / 2), (W / 2, L / 2), (-1, 0)),
        ((W / 2, L / 2), (-W / 2, L / 2), (0, -1)),
        ((-W / 2, L / 2), (-W / 2, -L / 2), (1, 0)),
    ]
    names = ["-Y", "+X", "+Y", "-X"]
    corners = [(-W / 2 + k * .5, -L / 2 + k * .5), (W / 2 - k * .5, -L / 2 + k * .5), (W / 2 - k * .5, L / 2 - k * .5), (-W / 2 + k * .5, L / 2 - k * .5)]
    lean = dict(block=8.0 if not grand else 5.0, stud_pitch=5.2, rail_step=8.5 if not grand else 5.2, post_w=.12)

    def openings():
        for (p0, p1, n), nm in zip(sides, names):
            if nm in opens:
                yield p0, p1, n

    def stone(s):
        pave_platform(s, L, W)
        if W > L:
            vaults(s, -W / 2 + .7, W / 2 - .7, -L / 2 + .7, L / 2 - .7, 3.0)
        else:
            with s.at(R("Z", 90)):
                vaults(s, -L / 2 + .7, L / 2 - .7, -W / 2 + .7, W / 2 - .7, 3.0)
        for i, ((p0, p1, n), nm) in enumerate(zip(sides, names)):
            _edge(s, None, p0, p1, n, False, True, gap if nm in opens else None, random.Random(seed + i), False, **lean)
        for (x, y) in corners:
            if grand:
                box(s, (x - .92, y - .92, 0), (x + .92, y + .92, 2.5), KERB, .04, axis=2)
                box(s, (x - 1.10, y - 1.10, 2.5), (x + 1.10, y + 1.10, 2.86), KERB, .035, axis=0)
                box(s, (x - .8, y - .8, 2.86), (x + .8, y + .8, 3.02), KERB, .025, axis=2)
            else:
                box(s, (x - .76, y - .76, 0), (x + .76, y + .76, 1.9), KERB, 0.0, axis=2)
                box(s, (x - .90, y - .90, 1.9), (x + .90, y + .90, 2.12), KERB, 0.0, axis=0)
        # stone bollards at the bridge openings
        for p0, p1, n in openings():
            nmv = V((n[0], n[1], 0))
            d = (V((p1[0], p1[1], 0)) - V((p0[0], p0[1], 0))).normalized()
            c = (V((p0[0], p0[1], 0)) + V((p1[0], p1[1], 0))) / 2 - nmv * .95
            for sg in (-1, 1):
                q = c + d * sg * 5.55
                box(s, (q.x - .46, q.y - .46, 0), (q.x + .46, q.y + .46, 1.32), KERB, 0.0, axis=2)
                box(s, (q.x - .58, q.y - .58, 1.32), (q.x + .58, q.y + .58, 1.50), KERB, 0.0, axis=0)
                box(s, (q.x - .3, q.y - .3, 1.50), (q.x + .3, q.y + .3, 1.72), KERB, 0.0, axis=2)

    def metal(m):
        for i, ((p0, p1, n), nm) in enumerate(zip(sides, names)):
            _edge(_dummy_stone, m, p0, p1, n, True, True, gap if nm in opens else None, random.Random(seed + i), True, **lean)
        for i, (x, y) in enumerate(corners):
            zt = 3.02 if grand else 2.12
            with m.at(T(x, y, zt)):
                m.lathe([(.38, 0), (.30, .16), (.10, .26), (.08, .38), (0, .40)], segs=6, mat="brass", caps=(False, True), smooth=35)
            if grand:
                small_lamp(m, (x, y, zt + .38), .32, mat="iron")
        # thresholds and bollard caps at the openings
        for p0, p1, n in openings():
            nmv = V((n[0], n[1], 0))
            d = (V((p1[0], p1[1], 0)) - V((p0[0], p0[1], 0))).normalized()
            c0 = V((p0[0], p0[1], 0))
            L_ = (V((p1[0], p1[1], 0)) - c0).length
            mid = c0 + d * (L_ / 2) - nmv * .13
            with m.at(R("Z", math.atan2(d.y, d.x)) @ Matrix_T(mid)):
                box(m, (-5.0, -.05, -.24), (5.0, .62, .01), "steel", .01, axis=0)
                box(m, (-5.0, .62, -.03), (5.0, .80, .02), "brass", .008, axis=0)
            cc = c0 + d * (L_ / 2) - nmv * .95
            for sg in (-1, 1):
                q = cc + d * sg * 5.55
                with m.at(T(q.x, q.y, 1.72)):
                    m.lathe([(.28, 0), (.22, .12), (.08, .2), (.06, .32), (0, .36)], segs=6, mat="brass", caps=(False, True), smooth=35)
        # soffit, perimeter box girder, joists and fittings under the platform
        for (p0, p1, n) in sides:
            fm, length = edge_frame(p0, p1, n)
            with m.at(fm):
                box(m, (0, 0, -1.72), (length, .72, -.95), "iron", .02, axis=0)
                box(m, (0, -.05, -1.80), (length, .80, -1.70), "iron", axis=0)
                nn = max(2, round(length / 2.6))
                studs(m, [(((i + .5) * length / nn, .015, -1.36), (0, 1, 0)) for i in range(nn)], .036, "steel", 3)
        if W <= L:
            for y in linspace(-L / 2 + 2.5, L / 2 - 2.5, njoist):
                ibeam(m, (-W / 2 + .8, y, -1.02), (W / 2 - .8, y, -1.02), .3, .62, "iron", .035, up=Z, caps=False)
        else:
            for x in linspace(-W / 2 + 2.5, W / 2 - 2.5, njoist):
                ibeam(m, (x, -L / 2 + .8, -1.02), (x, L / 2 - .8, -1.02), .3, .62, "iron", .035, up=Z, caps=False)
        # chains with lamps, hatches, one warm lamp under the edge
        for i in range(chains):
            x = -W / 2 + W * (0.30 + .4 * i / max(1, chains - 1)) if chains > 1 else 0.0
            y = -L / 2 + L * (.32 if i % 2 else .70)
            p = V((x, y, -1.6))
            chain(m, p, p - Z * 5.5, 1.1, .16, .045, "iron")
            with m.at(T(*p - Z * 5.5)):
                m.lathe([(.15, 0), (.24, .12), (.32, .24), (.2, .32), (.06, .36), (0, .38)], segs=6, mat="iron", caps=(True, False), smooth=30)
            small_lamp(m, tuple(p - Z * 5.5 - Z * .02), .24, down=True)
        for i in range(hatches):
            hatch(m, (-W / 2 + W * (.2 + .6 * i / max(1, hatches)) + 1.0, -L / 2 + L * .5, -1.56), 1.9, 1.9, "dark", (0, 0, -1), "iron")
        with m.at(T(W / 2 - 3.0, -L / 2 + 1.4, -1.80)):
            m.lathe([(.16, -.28), (.34, -.2), (.24, -.10), (.12, 0)], segs=6, mat="iron", caps=(False, True), smooth=30)
        small_lamp(m, (W / 2 - 3.0, -L / 2 + 1.4, -2.02), .28, down=True)
        bx0, bx1, by0, by1 = -W / 2 + k + 3.0, W / 2 - k - 3.0, -L / 2 + k + 3.0, L / 2 - k - 3.0
        for sx in (-1, 1):
            channel_drain(m, (sx * 6.34, by0), (sx * 6.34, by1), .36)
            flat_strip(m, (sx * 5.41, -L / 2 + k), (sx * 5.41, L / 2 - k), .10, .016, "brass")
            xm = sx * (6.05 + bx1) / 2
            for x in (xm, sx * bx1):
                flat_strip(m, (x, by0), (x, by1), .16, .012, "steel")
            for y in (by0, by1) + ((0.0,) if grand else ()):
                flat_strip(m, (sx * 6.6, y), (sx * (bx1 + 2.9), y), .16, .011, "steel")
    return stone, metal


class _Dummy:
    """Swallows calls: lets edge_trim build only its stone or only its metal half."""
    def __init__(self, tag):
        object.__setattr__(self, "tag", tag)

    def at(self, *a):
        import contextlib

        @contextlib.contextmanager
        def cm():
            yield self
        return cm()

    def __getattr__(self, name):
        def f(*a, **k):
            return {"edge": {}} if name == "add" else None
        return f


_dummy_stone = _Dummy("stone")
_dummy_metal = _Dummy("metal")


def _edge(st, me, p0, p1, n, metal, kerb, gap, rng, rail_, **kw):
    """Stone-only or metal-only pass over edge_trim."""
    if metal:
        edge_trim(_dummy_stone, me, p0, p1, n, kerb=False, rail_=rail_, gap=gap, trim=True, **kw)
    else:
        edge_trim(st, _dummy_metal, p0, p1, n, kerb=kerb, rail_=False, gap=gap, rng=rng, trim=True, **kw)


def Matrix_T(p):
    from mathutils import Matrix
    return Matrix.Translation(p)


def resupply():
    st, me = platform(58, 64, ("-Y", "+Y"), grand=True, chains=2, hatches=1, seed=11, njoist=5)
    return {"stone": Node(st, material="env", near=("metal",)), "metal": Node(me, near=("stone",))}


def step_a():
    st, me = platform(47, 50, ("-Y", "+Y"), chains=1, hatches=1, seed=12, njoist=4)
    return {"stone": Node(st, material="env", near=("metal",)), "metal": Node(me, near=("stone",))}


def step_b():
    st, me = platform(36, 50, ("-Y", "+Y"), chains=1, hatches=1, seed=13, njoist=4)
    return {"stone": Node(st, material="env", near=("metal",)), "metal": Node(me, near=("stone",))}


# ---------------------------------------------------------------- courtyard pieces
def stairs_wide():
    """6 m wide stone stair rising 3 m over 4.5 m towards +Y; origin centre of the foot, z = 0 at the foot."""
    W, RUN, RISE, N = 6.0, 4.5, 3.0, 12

    def stone(s):
        for i in range(N):
            y0, y1 = -RUN / 2 + RUN * i / N, -RUN / 2 + RUN * (i + 1) / N
            zt = RISE * (i + 1) / N
            box(s, (-W / 2 + .05, y0 - .04, 0), (W / 2 - .05, y1 + .02, zt), KERB, .025, axis=2)
        # side stringer walls with a rounded cap
        for sx in (-1, 1):
            x0, x1 = sorted((sx * (W / 2 - .02), sx * (W / 2 + .62)))
            p = [(x0, -RUN / 2, -1.4), (x1, -RUN / 2, -1.4), (x1, RUN / 2, -1.4), (x0, RUN / 2, -1.4),
                 (x0, -RUN / 2, 1.05), (x1, -RUN / 2, 1.05), (x1, RUN / 2, RISE + 1.05), (x0, RUN / 2, RISE + 1.05)]
            block8(s, p, KERB, 15)
            p2 = [(min(x0, x1) - .06, RUN / 2 - .2, RISE + 1.05), (max(x0, x1) + .06, RUN / 2 - .2, RISE + 1.05), (max(x0, x1) + .06, RUN / 2 + .2, RISE + 1.05),
                  (min(x0, x1) - .06, RUN / 2 + .2, RISE + 1.05), (min(x0, x1) - .06, RUN / 2 - .2, RISE + 1.22), (max(x0, x1) + .06, RUN / 2 - .2, RISE + 1.22),
                  (max(x0, x1) + .06, RUN / 2 + .2, RISE + 1.22), (min(x0, x1) - .06, RUN / 2 + .2, RISE + 1.22)]
            block8(s, p2, KERB, 12)

    def metal(m):
        # brass nosings on every third step and a handrail on each stringer
        for sx in (-1, 1):
            x = sx * (W / 2 + .30)
            a = V((x, -RUN / 2, 1.05 + .18))
            c = V((x, RUN / 2, RISE + 1.05 + .18))
            d = (c - a).normalized()
            m.tube([a + Z * .95, c + Z * .95], .034, segs=5, mat="steel", caps=(False, False))
            m.tube([a + Z * .50, c + Z * .50], .024, segs=4, mat="iron", caps=(False, False))
            for t in (0.0, .5, 1.0):
                p = a.lerp(c, t)
                bar(m, (p.x, p.y, p.z), (p.x, p.y, p.z + .93), .085, .085, "iron", .012, up=(0, 1, 0))
                with m.at(T(p.x, p.y, p.z + .93)):
                    m.lathe([(.075, 0), (.085, .05), (.045, .11), (0, .14)], segs=4, mat="brass", caps=(False, False), smooth=40)
        for i in (2, 5, 8, 11):
            y = -RUN / 2 + RUN * (i + 1) / N - .06
            zt = RISE * (i + 1) / N
            box(m, (-W / 2 + .1, y - .05, zt - .02), (W / 2 - .1, y + .05, zt + .025), "brass", .008, axis=0)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


def paving_medallion():
    """Brass compass star of 20 m across, set 1 cm above the paving so that it can lie on any deck module."""
    def metal(m):
        z = .012
        torus(m, T(0, 0, z - .012), 9.4, .07, 24, 3, "brass")
        torus(m, T(0, 0, z - .012), 6.2, .05, 20, 3, "brass")
        torus(m, T(0, 0, z - .012), 2.4, .07, 14, 3, "brass")
        for i in range(8):
            a = TAU * i / 8
            L = 9.2 if i % 4 == 0 else (7.6 if i % 2 == 0 else 5.0)
            d = V((math.cos(a), math.sin(a), 0))
            n = V((-d.y, d.x, 0))
            w = .42 if i % 2 == 0 else .24
            # flat diamond ray, 2 triangles top plus thin side
            tip = d * L + Z * z
            base = d * .9 + Z * z
            for sg in (-1, 1):
                m.add([base, tip, d * (1.9 if i % 4 == 0 else 1.5) + n * sg * w + Z * z], [[0, 1, 2] if sg > 0 else [0, 2, 1]], "brass", smooth=10)
    return {"metal": Node(metal)}


def lamp_post():
    """5.2 m cast iron lamp post with a brass collar and a warm lantern; origin at the foot."""
    def metal(m):
        m.lathe([(.42, 0), (.42, .10), (.34, .18), (.36, .34), (.26, .48), (.2, 1.1), (.16, 1.2), (.185, 1.26), (.185, 1.36), (.15, 1.44),
                 (.12, 3.3), (.16, 3.34), (.16, 3.48), (.2, 3.56), (.34, 3.86), (.34, 3.94), (0, 3.94)], segs=8, mats=["iron"] * 12 + ["brass"] * 3 + ["iron"],
                caps=(True, True), smooth=35)
        studs(m, [((.36 * math.cos(a), .36 * math.sin(a), .10), (0, 0, 1)) for a in (TAU * i / 6 for i in range(6))], .045, "steel", 5, 1.0)
        for a in (0, TAU / 3, 2 * TAU / 3):
            m.tube([(.13 * math.cos(a), .13 * math.sin(a), 3.3), (.3 * math.cos(a), .3 * math.sin(a), 3.86)], .022, segs=4, mat="iron", caps=(False, False))
        lantern(m, (0, 0, 4.98), .85, hang=True)
    return {"metal": Node(metal)}


def railing_10():
    """10 m guard rail of iron with a brass hand rail on a stone curb; origin centre of the foot, running along X."""
    def stone(s):
        kerb_run(s, -5.0, 5.0, -0.62, 1.25, .46, 2.5, KERB, .06, random.Random(4))

    def metal(m):
        rail(m, (-5.0, 0.0, .46), (5.0, 0.0, .46), 1.15, 2.5, (True, True), True, "iron", "brass", "steel", w=.10)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


ASSETS = {
    "platform_resupply": Asset(nodes=resupply(), ao=.9, budget=5450),
    "platform_step_a": Asset(nodes=step_a(), ao=.9, budget=3550),
    "platform_step_b": Asset(nodes=step_b(), ao=.9, budget=3250),
    "stairs_wide": Asset(nodes=stairs_wide(), ao=.6, budget=850),
    "paving_medallion": Asset(nodes=paving_medallion(), ao=.3, budget=400),
    "lamp_post": Asset(nodes=lamp_post(), ao=.4, budget=550),
    "railing_10": Asset(nodes=railing_10(), ao=.5, budget=250),
}
