"""ENV-RUINS: kit of pale limestone ruins on a 2 m grid. Every stone is modelled, broken edges show the core.

Origins: walls, window, arch, battlement, buttress and corners stand with their LEFT END (the corner
piece with its outer axis crossing) on the origin and run along +X, so they snap in 2 m steps at any
turn. Free pieces (columns, gate, stairs, floor, tower, rubble) have the origin at the centre on the ground.
Walls are 1 m thick, 6 m high; battlement_4 belongs on top of them at a height of 6 m.
Run: blender/run.sh blender/build_assets.py -- env/ruins [name ...]
"""
import math

import numpy as np
from aegis.assets import Asset
from aegis.geo import R, T, pl
from envlib import (Opening, V, Wall, beam, block, heap, n1, rubble, spot_disc, stone)

RNG = np.random.default_rng
TAU = 2 * math.pi


def crown(points, rough=.35, seed=1):
    """Broken top edge: straight pieces through [(x, height), ...] plus noise of a few stone sizes."""
    f = pl(points)
    return lambda x: f(x) + rough * (n1(x, .9, seed) * 1.1 + n1(x, 2.3, seed + 5) * .6)


def moulding(b, x0, x1, z, out=.10, h=.24, thick=1.0, seed=1, missing=.0, mat="limestone", sides=(-1, 1), fn=None):
    """String course: a row of projecting stones on one or both faces."""
    rng = RNG(seed)
    x = x0
    while x < x1 - .05:
        w = min(rng.uniform(.7, 1.3), x1 - x)
        if x1 - x - w < .35:
            w = x1 - x
        for s in sides:
            if rng.random() < missing:
                continue
            o = out + rng.uniform(-.012, .012)
            y0, y1 = sorted((s * (thick / 2 - .18), s * (thick / 2 + o)))
            block(b, [(x + .008, z), (x + w - .008, z), (x + w - .008, z + h), (x + .008, z + h)], y0, y1, fn, mat, rng,
                  ch=.02, jitter=.006)
        x += w


def wall(L, H=6.0, seed=1, top=None, rough=.35, ends=("flat", "flat"), openings=(), base=True, string=None, loose=.10,
         thick=1.0, foot_stones=0, **kw):
    def fn(b):
        rng = RNG(seed)
        c = crown(top, rough, seed) if top else None
        Wall(b, L, H, thick, seed, c, openings=[o() for o in openings], ends=ends, x0=0.0, loose=loose, z0=-.5,
             **({"core_stones": 1.6, "dx": .27} | kw))
        if base:
            x = 0.0
            while x < L - .01:                 # plinth: larger stones that stand out at the foot
                w = rng.uniform(.8, 1.4)
                w = L - x if L - x - w < .5 else w
                hit = any(o().x - o().r - .05 < x + w / 2 < o().x + o().r + .05 and o().z < .3 for o in openings)
                if not hit and (not top or c(x + w / 2) > .5):
                    for s in (-1, 1):
                        y0, y1 = sorted((s * (thick / 2 - .15), s * (thick / 2 + .13)))
                        block(b, [(x + .01, -.5), (x + w - .01, -.5), (x + w - .01, .48), (x + .01, .48)], y0, y1,
                              None, "limestone", rng, ch=.026, jitter=.012)
                x += w
        if string:
            moulding(b, 0, L, string, thick=thick, seed=seed + 3, missing=.12 if top else 0)
        if foot_stones:
            rubble(b, rng, lambda r: (r.uniform(.1, L - .1), r.choice((-1, 1)) * r.uniform(.75, 1.7)), foot_stones,
                   (.28, .75))
    return fn


def corner(H, seed, top=None, arm=2.0, thick=1.0):
    """Two arms: along +X and along +Y from the corner at the origin."""
    def fn(b):
        rng = RNG(seed)
        cx = crown(top[0], .35, seed) if top else None
        cy = crown(top[1], .35, seed + 9) if top else None
        h = thick / 2
        Wall(b, arm - h, H, thick, seed, cx, x0=h, ends=("none", "flat"), z0=-.5, core_stones=(1.3 if arm < 3 else .62), dx=.3)
        b_fn = lambda x, y, z: V((-y, x, z))
        Wall(b, arm - h, H, thick, seed + 1, cy, x0=h, ends=("none", "flat"), z0=-.5, fn=b_fn, core_stones=(1.3 if arm < 3 else .62), dx=.3)
        # quoins: long and short stones in turn, through the whole corner
        z, k = -.5, 0
        lim = min(cx(0), cy(0)) if top else H
        while z < lim - .2:
            hh = min(rng.uniform(.44, .58), H - z)
            if H - z - hh < .3:
                hh = H - z
            e = .035 + rng.uniform(-.01, .015)
            lx, ly = (h + .62, h + .02) if k % 2 else (h + .02, h + .62)
            stone_box(b, (-h - e, -h - e, z + .01), (lx, h - .02, z + hh - .01), rng)
            if not k % 2:
                stone_box(b, (-h - e, h - .05, z + .012), (h + e * .4, ly, z + hh - .012), rng)
            z += hh
            k += 1
        for s in range(2):
            f = None if s == 0 else b_fn
            x = h + .1
            while x < arm - .01:
                w = rng.uniform(.8, 1.3)
                w = arm - x if arm - x - w < .5 else w
                for sd in (-1, 1):
                    y0, y1 = sorted((sd * (h - .15), sd * (h + .13)))
                    block(b, [(x + .01, -.5), (x + w - .01, -.5), (x + w - .01, .48), (x + .01, .48)], y0, y1, f,
                          "limestone", rng, ch=.026)
                x += w
        stone_box(b, (-h - .14, -h - .14, -.5), (h + .1, h + .1, .48), rng, ch=.026)
    return fn


def stone_box(b, lo, hi, rng, mat="limestone", ch=.018):
    return block(b, [(lo[0], lo[2]), (hi[0], lo[2]), (hi[0], hi[2]), (lo[0], hi[2])], lo[1], hi[1], None, mat, rng, ch=ch)


# ---------------------------------------------------------------- columns
def drum(b, z0, z1, r0, r1, rng, segs=20, mat="limestone", m=None, flutes=True):
    g = .004
    ch = .012 * rng.uniform(.7, 1.5)
    prof = [(r0 - ch, z0 + g), (r0, z0 + g + ch), (r1, z1 - g - ch), (r1 - ch, z1 - g)]
    with b.at(m or T(rng.uniform(-.014, .014), rng.uniform(-.014, .014), 0) @ R("Z", rng.uniform(0, 360))):
        p = b.lathe(prof, segs=segs, mat=mat, smooth=50)
        p["edge"] = [1 if abs(k // segs - 1) == 1 and k < segs * 3 else 0 for k in range(len(p["f"]))]
        return p


def column(H=8.0, r=.56, seed=1, broken=None, fallen=False):
    def fn(b):
        rng = RNG(seed)
        # base: plinth, torus, scotia, torus
        stone_box(b, (-r * 1.55, -r * 1.55, -.45), (r * 1.55, r * 1.55, .32), rng, ch=.026)
        b.lathe([(r * 1.42, .32), (r * 1.50, .40), (r * 1.46, .50), (r * 1.26, .56), (r * 1.20, .64), (r * 1.30, .70),
                 (r * 1.28, .78), (r * 1.06, .84)], segs=22, mat="limestone", smooth=60)
        z, top = .84, (broken or H - 1.05)
        ent = lambda q: r * (1 - .15 * ((q - .84) / (H - 1.9)) ** 1.6)
        while z < top - .1:
            h = min(rng.uniform(.95, 1.35), top - z)
            if top - z - h < .45:
                h = top - z
            drum(b, z, z + h, ent(z), ent(z + h), rng)
            z += h
        if broken:
            # slanted break with splinters standing
            n, a0 = 20, rng.uniform(0, 6.28)
            rr = ent(z)
            vs, fs = [], []
            hts = []
            for k in range(n):
                a = TAU * k / n
                hts.append(z + .12 + .55 * (1 + math.cos(a - a0)) * .5 + .18 * n1(math.cos(a) * 2 + math.sin(a) * 3, 1.3, seed))
            for k in range(n):
                a = TAU * k / n
                vs += [(rr * math.cos(a), rr * math.sin(a), z), (rr * math.cos(a), rr * math.sin(a), hts[k]),
                       (rr * .5 * math.cos(a + .1), rr * .5 * math.sin(a + .1), (hts[k] + z + .3) / 2 + rng.uniform(-.1, .12))]
            vs.append((0, 0, z + .25))
            for k in range(n):
                a, c = k * 3, (k + 1) % n * 3
                fs += [[a, c, c + 1, a + 1], [a + 1, c + 1, c + 2, a + 2], [a + 2, c + 2, len(vs) - 1]]
            b.add(vs, fs, "limestone", smooth=32)
            rubble(b, rng, spot_disc(1.9, 1.7), 7, (.2, .6))
        else:
            rr = ent(z)
            capital(b, z, rr, rng)
    return fn


def capital(b, z, rr, rng, mat="limestone"):
    b.lathe([(rr * 1.0, z), (rr * 1.10, z + .03), (rr * 1.10, z + .10), (rr * 1.0, z + .13), (rr * 1.04, z + .34),
             (rr * 1.22, z + .58), (rr * 1.46, z + .74)], segs=20, mat=mat, smooth=50)
    for k in range(8):                       # leaves that curl outwards
        a = TAU * k / 8 + (.39 if k % 2 else 0) * 0
        big = k % 2 == 0
        h = .62 if big else .46
        prof = [(1.03, .10, .17), (1.10, .24, .19), (1.16, h * .72, .15), (1.38, h, .10), (1.46, h - .08, .05)]
        vs, fs = [], []
        for q, zz, w in prof:
            for s in (-1, 0, 1):
                e = .035 if s == 0 else 0
                ca, sa = math.cos(a), math.sin(a)
                rad, tan = rr * q + e, s * w * rr * 1.6
                vs.append((ca * rad - sa * tan, sa * rad + ca * tan, z + zz))
        for i in range(len(prof) - 1):
            for j in range(2):
                o = i * 3 + j
                fs += [[o, o + 1, o + 4, o + 3]]
        b.add(vs, fs, mat, smooth=40)
    a = rr * 1.62
    stone_box(b, (-a, -a, z + .74), (a, a, z + 1.02), rng, mat, ch=.026)


def column_fallen(b):
    rng = RNG(77)
    x = -3.0
    for k in range(4):
        h = rng.uniform(1.0, 1.35)
        m = T(x + h / 2, rng.uniform(-.25, .25) + (.8 if k == 3 else 0), .44) @ R("Z", rng.uniform(-14, 14) + (35 if k == 3 else 0)) @ R("Y", 90) @ T(0, 0, -h / 2)
        drum(b, 0, h, .54 - .02 * k, .52 - .02 * k, rng, m=m)
        x += h + rng.uniform(.08, .5)
    with b.at(T(2.9, -.3, .42) @ R("Z", 25) @ R("X", 62) @ T(0, 0, -.55)):
        capital(b, 0, .46, rng)
    heap(b, rng, 2.0, 1.1, .22, seed=4)
    rubble(b, rng, spot_disc(3.4, 1.5), 9, (.2, .55))


# ---------------------------------------------------------------- larger modules
def gate(b):
    """Gate for machines: 10 m wide, 11 m high, the opening is 6 m wide and 8.4 m high."""
    rng = RNG(5)
    c = crown([(-5, 8.2), (-3.9, 9.9), (-1.5, 10.9), (1.5, 10.9), (3.6, 10.9), (4.4, 9.4), (5, 7.6)], .30, 5)
    o = Opening(0, -.6, 6.0, 6.0, "round", ring=.85, mats=("limestone", "terracotta"), n=21, sill=False, proud=.10)
    Wall(b, 10, 11, 2.0, 5, c, openings=[o], z0=-.6, block=(.95, 1.8), course=(.5, .68), loose=.12, core_stones=.45, dx=.5, chips=.33, mortar_step=2.4)
    for s in (-1, 1):                          # piers with imposts
        for sd in (-1, 1):
            z = -.6
            while z < 5.0:
                h = rng.uniform(.62, .85)
                h = 5.05 - z if 5.05 - z - h < .4 else h
                x0, x1 = sorted((s * 3.05, s * (4.15 + rng.uniform(-.05, .05))))
                y0, y1 = sorted((sd * .8, sd * (1.28 + rng.uniform(-.015, .015) + (.12 if z < .5 else 0))))
                stone_box(b, (x0, y0, z + .012), (x1, y1, z + h - .012), rng, ch=.026)
                z += h
        x0, x1 = sorted((s * 2.86, s * 4.34))
        stone_box(b, (x0, -1.46, 5.06), (x1, 1.46, 5.38), rng, ch=.035)
    moulding(b, -4.3, 4.0, 9.85, .22, .32, 2.0, 7, .10)
    # brass crest: shield with a sword above the key stone, on both faces
    for s in (-1, 1):
        with b.at(T(0, s * 1.16, 8.9) @ (R("Z", 180) if s > 0 else R("Z", 0)) @ R("X", 90)):
            o_ = [(-.62, .62), (.62, .62), (.62, -.05), (.40, -.55), (0, -.90), (-.40, -.55), (-.62, -.05)]
            b.prism(o_, .12, mat="brass", bevel=.03)
            b.prism([(x * .80, y * .80) for x, y in o_], .17, mat="iron", bevel=.02)
            b.prism([(-.055, .36), (.055, .36), (.055, -.44), (0, -.60), (-.055, -.44)], .23, mat="brass", bevel=.015)
            b.prism([(-.26, .20), (.26, .20), (.26, .29), (-.26, .29)], .23, mat="brass", bevel=.015)
    rubble(b, rng, lambda r: (r.choice((-1, 1)) * r.uniform(3.2, 5.6), r.choice((-1, 1)) * r.uniform(1.3, 2.6)), 14, (.3, .95))


def arch_free(b):
    """Free standing remains of an arcade: two columns, one whole arch and the start of the next."""
    rng = RNG(15)
    for x in (-2.0, 2.0):
        with b.at(T(x, 0, 0)):
            column(6.0, .46, int(30 + x))(b)
    fn = lambda x, y, z: V((x, y, z + 5.98))
    c = crown([(-3.6, .5), (-2.7, 1.5), (-1.5, 2.75), (1.7, 2.75), (2.5, 2.2), (3.1, .6)], .2, 15)
    Wall(b, 6.0, 2.7, .92, 15, c, fn=fn, x0=-2.9, block=(.5, .95), course=(.38, .5),
         openings=[Opening(0, -.6, 3.1, .62, "round", ring=.48, mats=("limestone", "terracotta"), sill=False)], ends="flat")
    for x, s in ((-2.9, 1), (2.9, -1)):
        pass
    rubble(b, rng, spot_disc(3.6, 2.0), 12, (.25, .7))


def stairs(b):
    """4 m wide, rises 2 m over 4 m towards +Y, cheek walls at both sides, two steps are broken."""
    rng = RNG(21)
    n = 8
    for k in range(n):
        y = -2 + 4 * k / n
        z = 2.0 * (k + 1) / n
        x = -1.75
        while x < 1.74:
            w = rng.uniform(.8, 1.5)
            w = 1.75 - x if 1.75 - x - w < .5 else w
            dz = rng.uniform(-.018, .012)
            if not (k in (4, 5) and x < -.6):
                with b.at(T(0, 0, dz) @ R("X", rng.uniform(-.8, .8))):
                    stone_box(b, (x + .006, y - .02, z - .34), (x + w - .006, y + .62, z), rng, ch=.02)
            x += w
    vs = [(-1.75, -2, -.4), (1.75, -2, -.4), (1.75, 2, -.4), (-1.75, 2, -.4), (-1.75, -2, .0), (1.75, -2, .0), (1.75, 2, 1.72), (-1.75, 2, 1.72)]
    b.add(vs, [[4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6]], "core")
    for s in (-1, 1):
        for k in range(4):
            y = -2 + k
            top = .55 + .5 * (k + .35)
            if s < 0 and k == 3:
                top -= .5
            stone_box(b, (s * 2.0 - .25, y + .008, -.45), (s * 2.0 + .25, y + .992, top * .5), rng, ch=.02)
            stone_box(b, (s * 2.0 - .25, y + .008, top * .5 + .015), (s * 2.0 + .25, y + .992, top), rng, ch=.02)
            if not (s < 0 and k == 3):
                vs = [(s * 2 - .32, y, top), (s * 2 + .32, y, top), (s * 2 + .32, y + 1, top), (s * 2 - .32, y + 1, top)]
                stone(b, T(s * 2, y + .5, top + .09) @ R("X", rng.uniform(-1, 1)), (.66, .99, .2), rng=rng, chip=0)
    with b.at(T(0, 2.0, 0)):
        Wall(b, 4.5, 2.0, .3, 22, None, sides="B", z0=-.4)
    rubble(b, rng, lambda r: (r.uniform(-1.9, -.4), r.uniform(-.5, .6)), 5, (.25, .5), ground=lambda x, y: .95 + (y + .2) * .5)


def floor(b):
    """4 x 4 m of flagstones, the surface lies at z = 0.05, one corner is gone."""
    rng = RNG(33)
    y = -2.0
    while y < 1.99:
        d = rng.uniform(.62, 1.0)
        d = 2 - y if 2 - y - d < .45 else d
        x = -2.0
        while x < 1.99:
            w = rng.uniform(.6, 1.35)
            w = 2 - x if 2 - x - w < .5 else w
            if (x + w / 2) + (y + d / 2) < 2.45 + rng.uniform(-.2, .2):
                t = .05 + rng.uniform(-.022, .012)
                g = .013
                ang = T(x + w / 2, y + d / 2, t) @ R("X", rng.normal() * .5) @ R("Y", rng.normal() * .5)
                with b.at(ang @ R("X", -90)):
                    block(b, [(-w / 2 + g, -d / 2 + g), (w / 2 - g, -d / 2 + g), (w / 2 - g, d / 2 - g), (-w / 2 + g, d / 2 - g)],
                          0.0, .22, None, "limestone", rng, ch=.014, jitter=.010)
            x += w
        y += d
    b.add([(-2, -2, -.035), (2, -2, -.035), (2, .6, -.035), (.6, 2, -.035), (-2, 2, -.035),
           (-2, -2, -.3), (2, -2, -.3), (2, .6, -.3), (.6, 2, -.3), (-2, 2, -.3)],
          [[0, 1, 2, 3, 4]] + [[5 + i, 5 + (i + 1) % 5, (i + 1) % 5, i] for i in range(5)], "soil")
    rubble(b, rng, lambda r: (r.uniform(1.0, 1.9), r.uniform(1.0, 1.9)), 5, (.18, .4))


def parapet(b, L=4.0, seed=41, gone=(), thick=.55, x0=0.0, fn=None, merlon=1.0, gap=1.0, h=.95, mh=1.0, corbels=True):
    """Walkway parapet with merlons; z = 0 is the top of the wall below."""
    rng = RNG(seed)
    f0 = fn or (lambda x, y, z: V((x, y, z)))
    off = -(1.0 - thick) / 2 - .16
    f = lambda x, y, z: f0(x, y + off, z)
    if corbels:
        n = int(L / .8)
        for k in range(n):
            x = x0 + (k + .5) * L / n
            block(b, [(x - .15, -.42), (x + .15, -.42), (x + .15, -.02), (x - .15, -.02)], -.5 - .16, -.3, f0, "limestone", rng, ch=.026)
            block(b, [(x - .15, -.72), (x + .15, -.72), (x + .15, -.40), (x - .15, -.40)], -.5 - .06, -.3, f0, "limestone", rng, ch=.026)
    Wall(b, L, h, thick, seed, None, fn=f, x0=x0, z0=.0, course=(.44, .5), block=(.5, .95))
    x = x0 + gap / 2
    k = 0
    while x + merlon <= x0 + L + .01:
        if k not in gone:
            fk = lambda q, y, z, x=x: f(q, y, z + h)
            top = mh * rng.uniform(.96, 1.0)
            c = crown([(x, top * rng.uniform(.5, .9)), (x + merlon, top * 1.3)], .1, seed + k) if (k + seed) % 5 == 2 else None
            Wall(b, merlon, top, thick, seed + 50 + k, c, fn=fk, x0=x, z0=.0, course=(.42, .5), block=(.45, .8))
            if c is None:
                block(b, [(x - .06, top), (x + merlon + .06, top), (x + merlon + .02, top + .16), (x - .02, top + .16)],
                      -thick / 2 - .07, thick / 2 + .07, fk, "limestone", rng, ch=.022)
        x += merlon + gap
        k += 1


def battlement(b):
    parapet(b, 4.0, 41)
    with b.at(T(0, .18, 0)):                # walkway slabs
        rng = RNG(3)
        x = 0.0
        while x < 3.99:
            w = rng.uniform(.8, 1.3)
            w = 4 - x if 4 - x - w < .5 else w
            stone_box(b, (x + .008, -.35, -.02), (x + w - .008, .45, .09), rng, ch=.016)
            x += w


def buttress(b):
    """Sloping pier, 1.4 m wide, leans on a wall: its back touches the wall face (y = -0.5)."""
    rng = RNG(51)
    z, k = -.5, 0
    with b.at(T(1.0, 0, 0)):
        while z < 5.3:
            h = rng.uniform(.46, .6)
            d = 1.75 * max(.18, 1 - max(0, z) / 5.9) + .15
            w = 1.36 + (.18 if z < .3 else 0)
            y0, y1 = -.5 - d, -.38
            if k % 2:
                m = rng.uniform(-.25, .25)
                stone_box(b, (-w / 2, y0, z + .01), (m - .01, y1, z + h - .01), rng, ch=.022)
                stone_box(b, (m + .01, y0 + rng.uniform(-.02, .02), z + .01), (w / 2, y1, z + h - .01), rng, ch=.022)
            else:
                m = y0 + d * rng.uniform(.4, .6)
                stone_box(b, (-w / 2, y0, z + .01), (w / 2, m - .01, z + h - .01), rng, ch=.022)
                if y1 - m > .15:
                    stone_box(b, (-w / 2 + .01, m + .01, z + .01), (w / 2 - .01, y1, z + h - .01), rng, ch=.022)
            z += h
            k += 1
        # weathering: steep cap slab
        block(b, [(-.76, 0), (.76, 0), (.76, .2), (-.76, .2)], -.55, .55,
              lambda x, y, zz: V((x, -.78 + y * .55 - zz * .5, z + .28 + y * .62 + zz * .6)), "limestone", rng, ch=.022)


def tower_stump(b):
    """Broken round tower, 6 m across, up to 7.5 m high; the breach opens to -Y."""
    r = 2.5
    fn = lambda x, y, z: V(((r - y) * math.sin(x / r), -(r - y) * math.cos(x / r), z))
    L = TAU * r
    c = crown([(-L / 2, 7.2), (-L * .30, 6.6), (-L * .16, 2.6), (-.6, .9), (.9, .7), (L * .17, 3.2), (L * .30, 5.0), (L / 2, 7.2)], .45, 61)
    Wall(b, L, 7.8, 1.0, 61, c, fn=fn, ends="none", dx=.45, radius=r, z0=-.5, block=(.7, 1.35), loose=.12, core_stones=.4, chips=.35, mortar_step=2.4, back_detail="free",
         openings=[Opening(-L * .36, 3.4, .5, 1.1, "round", ring=.26)])
    rng = RNG(62)
    with b.at(T(0, -2.6, 0)):
        heap(b, rng, 2.6, 2.0, .75, seed=8)
        rubble(b, rng, spot_disc(2.6, 1.9), 22, (.3, .9), ground=lambda x, y: .55 * max(0, 1 - math.hypot(x / 2.6, y / 2)))
    heap(b, rng, 1.9, 1.9, .5, seed=9)


def rubble_small(b):
    rng = RNG(71)
    g = heap(b, rng, 1.3, 1.0, .30, seed=2)
    rubble(b, rng, spot_disc(1.35, 1.0), 20, (.18, .62), ground=g)


def rubble_large(b):
    """Collapsed bay: stones, lime, roof beams and terracotta tiles."""
    rng = RNG(73)
    g = heap(b, rng, 2.9, 2.2, 1.05, seed=3)
    rubble(b, rng, spot_disc(2.9, 2.1), 44, (.28, 1.0), ground=g, tilt=.8)
    for p0, p1 in (((-2.7, -1.0, .15), (1.3, .7, 1.75)), ((-.4, -1.9, .1), (1.5, 1.2, 1.35)), ((-1.9, 1.5, .2), (.9, .2, 1.5))):
        beam(b, p0, p1, .22, .24, "timber", rng=rng, broken=(.1, .5), segs=2, sag=.01)
    for _ in range(26):
        x, y = spot_disc(2.5, 1.9, .5, -.2)(rng)
        tile(b, T(x, y, g(x, y) + .10) @ R("Z", rng.uniform(0, 360)) @ R("X", rng.normal() * 22) @ R("Y", rng.normal() * 22), rng)


def tile(b, m, rng, L=.42, r=.10, mat="terracotta"):
    """Barrel tile, about 0.4 m long."""
    n = 5
    vs, fs = [], []
    for i, (z, k) in enumerate(((-L / 2, 1.1), (L / 2, .9))):
        for o in (r, r - .022):
            for j in range(n + 1):
                a = math.pi * j / n
                vs.append((o * k * math.cos(a), z, o * k * math.sin(a) * .8))
    w = n + 1
    for j in range(n):
        fs.append([j, 2 * w + j, 2 * w + j + 1, j + 1])
        fs.append([w + j, w + j + 1, 3 * w + j + 1, 3 * w + j])
        fs.append([j, j + 1, w + j + 1, w + j])
        fs.append([2 * w + j, 3 * w + j, 3 * w + j + 1, 2 * w + j + 1])
    fs += [[0, w, 3 * w, 2 * w], [n, 2 * w + n, 3 * w + n, w + n]]
    with b.at(m):
        b.add(vs, fs, mat, smooth=50)


def roof_part(b):
    """Piece of a fallen roof: rafters, battens and rows of terracotta tiles, lies on its eaves."""
    rng = RNG(81)
    with b.at(T(0, 0, .25) @ R("X", 24) @ R("Y", -5)):
        for x in (-1.6, -.55, .5, 1.55):
            beam(b, (x, -1.9, 0), (x + rng.uniform(-.05, .05), 2.0 - rng.uniform(0, .9), 0), .14, .18, "timber", rng=rng, broken=(.05, .45))
        for k in range(8):
            y = -1.75 + k * .46
            beam(b, (-1.9 + rng.uniform(0, .3), y, .12), (1.9 - rng.uniform(0, .8) * (k > 4), y, .12), .07, .05, "timber", rng=rng, broken=(.1, .2))
        for k in range(8):
            for j in range(17):
                x, y = -1.75 + j * .215, -1.75 + k * .44
                if x * .5 + y > 1.05 + rng.uniform(-.35, .35) or rng.random() < .10:
                    continue
                tile(b, T(x + rng.normal() * .008, y, .17 + rng.uniform(0, .012)) @ R("X", 4) @ R("Z", rng.normal() * 1.5), rng, L=.52, r=.115)
    for _ in range(14):
        x, y = spot_disc(2.3, 1.2, 0, -2.0)(rng)
        tile(b, T(x, y, .04) @ R("Z", rng.uniform(0, 360)) @ R("X", rng.normal() * 8), rng)
    rubble(b, rng, spot_disc(1.8, 1.0, 0, 1.2), 9, (.35, .8))


# ---------------------------------------------------------------- SHARED-RUINKIT2
def breach_8(b):
    """8 m of wall with a hole that a machine fits through; the rubble lies in the gap."""
    top = [(0, 5.9), (1.2, 5.6), (1.9, 3.8), (2.5, 1.3), (3.4, .35), (4.9, .3), (5.6, 1.2), (6.1, 3.3), (6.9, 5.2), (8, 5.9)]
    Wall(b, 8, 6, 1.0, 14, crown(top, .35, 14), ends="flat", x0=0.0, loose=.1, z0=-.5, core_stones=.9, dx=.34, block=(.7, 1.45))
    rng = RNG(14)
    with b.at(T(4.2, 0, 0)):
        g = heap(b, rng, 2.2, 2.3, .55, seed=14)
        rubble(b, rng, spot_disc(2.2, 2.4), 24, (.3, .95), ground=g, tilt=.7)


def wall_round(b):
    """Quarter circle, radius 6 m to the wall axis: from the origin along +X, then turning to +Y."""
    r = 6.0
    fn = lambda x, y, z: V(((r - y) * math.sin(x / r), r - (r - y) * math.cos(x / r), z))
    L = r * math.pi / 2
    Wall(b, L, 6, 1.0, 16, crown([(0, 5.9), (2.5, 5.9), (4.2, 5.0), (6.0, 5.3), (7.6, 3.6), (L, 2.6)], .3, 16), fn=fn, x0=0.0, z0=-.5,
         core_stones=.9, dx=.36, block=(.7, 1.45), radius=r, chips=.7, mortar_step=1.1, openings=[Opening(3.0, 2.2, .5, 1.5, "round", ring=.28)])


def pier(H, seed, broken):
    """Square pier, 1.5 m wide, with base and impost."""
    def fn(b):
        rng = RNG(seed)
        stone_box(b, (-1.0, -1.0, -.5), (1.0, 1.0, .34), rng, ch=.026)
        stone_box(b, (-.88, -.88, .35), (.88, .88, .62), rng, ch=.026)
        z, k = .63, 0
        while z < H - .25:
            h = min(rng.uniform(.42, .62), H - z)
            e = .75
            if broken and z > H - 1.1:
                e2 = rng.uniform(-.1, .5)
                stone_box(b, (-e, -e, z), (e2, rng.uniform(.0, .7), z + h * rng.uniform(.7, 1)), rng)
            elif k % 2:
                m = rng.uniform(-.25, .25)
                stone_box(b, (-e, -e, z + .006), (m - .006, e, z + h - .006), rng)
                stone_box(b, (m + .006, -e, z + .006), (e, e, z + h - .006), rng)
            else:
                m = rng.uniform(-.25, .25)
                stone_box(b, (-e, -e, z + .006), (e, m - .006, z + h - .006), rng)
                stone_box(b, (-e, m + .006, z + .006), (e, e, z + h - .006), rng)
            z += h
            k += 1
        if not broken:
            stone_box(b, (-.90, -.90, z), (.90, .90, z + .22), rng, ch=.03)
            stone_box(b, (-1.02, -1.02, z + .225), (1.02, 1.02, z + .48), rng, ch=.03)
        else:
            rubble(b, rng, spot_disc(1.9, 1.9, power=.35), 9, (.3, .8))
    return fn


def well(b):
    rng = RNG(18)
    r = .95
    fn = lambda x, y, z: V(((r - y) * math.sin(x / r), -(r - y) * math.cos(x / r), z))
    Wall(b, TAU * r, .9, .34, 18, None, fn=fn, ends="none", dx=.22, z0=-.3, block=(.34, .62), course=(.26, .36), radius=r)
    for k in range(9):
        a0, a1 = TAU * k / 9 + .008, TAU * (k + 1) / 9 - .008
        if k == 3:
            continue
        m = lambda x, y, z: V((-y * math.sin(x), y * math.cos(x), z))
        block(b, [(a0, .9), (a1, .9), (a1, 1.04), (a0, 1.04)], -1.20, -.70, m, "limestone", rng, ch=.012, jitter=.003)
    b.add([(1.0 * math.cos(TAU * k / 16), 1.0 * math.sin(TAU * k / 16), -.1) for k in range(16)], [list(range(16))], "ember")
    for s in (-1, 1):
        beam(b, (s * 1.0, 0, -.2), (s * 1.0, 0, 2.35), .15, .15, "timber", rng=rng)
    beam(b, (-1.2, 0, 1.75), (1.2, 0, 1.75), .13, .13, "timber", rng=rng)
    b.cyl((-.3, 0, 1.75), (.3, 0, 1.75), .11, None, 10, "straw", 0)
    for s in (-1, 1):
        for k in range(8):
            if s > 0 and k in (4, 5, 7):
                continue
            x = -1.3 + .37 * k
            beam(b, (x, s * .95, 1.95), (x + .03, 0, 2.62), .35, .035, "planks", rng=rng, broken=(.12, 0))
    beam(b, (-1.4, 0, 2.60), (1.4, 0, 2.60), .09, .09, "timber", rng=rng)


def monument(b):
    """Broken war memorial: stepped base, pedestal with a brass plate, stump of an obelisk."""
    rng = RNG(19)
    for i, (w, z0, z1) in enumerate(((1.9, -.4, .28), (1.45, .29, .56), (1.05, .57, .84))):
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, x1 = sorted((sx * .006, sx * w))
                y0, y1 = sorted((sy * .006, sy * w))
                stone_box(b, (x0, y0, z0), (x1, y1, z1 + rng.uniform(-.012, .008)), rng)
    stone_box(b, (-.78, -.78, .85), (.78, .78, 2.1), rng, ch=.02)
    stone_box(b, (-.92, -.92, 2.11), (.92, .92, 2.34), rng, ch=.03)
    block(b, [(-.55, 2.35), (.55, 2.35), (.49, 3.9), (-.49, 3.9)], -.52, .52, None, "limestone", rng, ch=.03)
    stone(b, T(.03, .02, 4.15) @ R("Z", 4), (.95, .95, .75), rng=rng, chip=3)
    with b.at(T(0, -.765, 1.48) @ R("X", 90)):
        b.prism([(-.48, .36), (.48, .36), (.48, -.36), (-.48, -.36)], .04, mat="brass", bevel=.01)
        b.prism([(-.05, .28), (.05, .28), (.05, -.20), (0, -.30), (-.05, -.20)], .065, mat="iron", bevel=.008)
        b.prism([(-.2, .12), (.2, .12), (.2, .18), (-.2, .18)], .065, mat="iron", bevel=.008)
    stone(b, T(1.9, -1.5, .34) @ R("Z", 35) @ R("Y", 78), (.85, .85, 2.1), rng=rng, chip=2)
    rubble(b, rng, spot_disc(2.6, 2.3, power=.3), 9, (.2, .6))


W = lambda fn, size=None, budget=8000, tol=.14: Asset(build=fn, material="env", budget=budget, size=size, tol=tol, ao=1.1)
ASSETS = {
    "wall_2": W(wall(2, seed=1, string=5.3), (2, None, None)),
    "wall_4": W(wall(4, seed=2, string=5.3), (4, None, None)),
    "wall_4_worn": W(wall(4, seed=3, top=[(0, 5.9), (1.1, 5.2), (1.9, 5.5), (3, 4.6), (4, 5.8)], foot_stones=4), (4, None, None)),
    "wall_4_low": W(wall(4, 3.4, seed=4, top=[(0, 1.5), (1.2, 2.3), (2.4, 1.5), (4, 1.0)], foot_stones=7), (4, None, None)),
    "wall_4_broken_a": W(wall(4, seed=5, top=[(0, 5.9), (.9, 5.3), (1.7, 3.5), (2.6, 2.7), (3.3, 1.2), (4, .7)], foot_stones=9), (4, None, None)),
    "wall_4_broken_b": W(wall(4, seed=6, top=[(0, 5.5), (.8, 4.9), (1.4, 2.6), (2.2, 1.0), (2.9, 1.9), (3.4, 4.2), (4, 5.4)], foot_stones=10), (4, None, None)),
    "wall_2_broken": W(wall(2, seed=7, top=[(0, 4.4), (.7, 3.1), (1.3, 1.5), (2, .6)], foot_stones=5), (2, None, None)),
    "corner": W(corner(6, 8), None),
    "corner_broken": W(corner(8, 9, ([(0, 7.8), (1.2, 6.9), (2.2, 4.6), (4, 1.2)], [(0, 7.8), (1.5, 5.4), (2.6, 3.4), (4, 2.2)]), arm=4.0), None),
    "window_4": W(wall(4, seed=10, string=5.3, openings=[lambda: Opening(2, 1.7, 1.3, 1.5, "pointed", ring=.34)]), (4, None, None)),
    "window_4_broken": W(wall(4, seed=11, top=[(0, 5.9), (1, 5.6), (2, 4.4), (3, 4.9), (3.5, 3.2), (4, 2.0)], foot_stones=6,
                              openings=[lambda: Opening(2, 1.7, 1.3, 1.5, "pointed", ring=.34, missing=())]), (4, None, None)),
    "arch_4": W(wall(4, seed=12, string=5.3, openings=[lambda: Opening(2, -.5, 2.2, 3.3, "round", ring=.46, mats=("limestone", "terracotta"), sill=False)]), (4, None, None)),
    "gate": W(gate, (10, None, 11), tol=.16),
    "arcade": W(arch_free),
    "column": W(column(), (None, None, 8.4), tol=.08),
    "column_broken": W(column(seed=3, broken=3.6)),
    "column_fallen": W(column_fallen),
    "stairs": W(stairs),
    "floor_4": W(floor, (4, 4, None)),
    "battlement_4": W(battlement, (4, None, None)),
    "buttress": W(buttress),
    "tower_stump": W(tower_stump),
    "rubble_s": W(rubble_small),
    "rubble_l": W(rubble_large),
    "roof_part": W(roof_part),
    # SHARED-RUINKIT2
    "breach_8": W(breach_8, (8, None, None), tol=.2), "wall_round": W(wall_round), "pier": W(pier(5.2, 24, False)), "pier_broken": W(pier(3.3, 25, True)),
    "well": W(well), "monument": W(monument),
}
