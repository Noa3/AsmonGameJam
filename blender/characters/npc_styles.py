"""npckit: hairstyles out of locks. Heights in millimetres from the eye line, azimuth 0 = front, 90 = her left."""
from npc_base import *
from npc_hair import *


def tail_chain(pts, n=4):
    """hair_tail bones along a path given in head millimetres."""
    return {"hair_tail": (private("kite_face").world(resample(spline(np.array(pts, float), 8), n)), "Head", "Head")}


def swept_back(c, hair, lift=8, w=34, thick=6, lows=True, tone=0., lanes=7, seed=3):
    """Hair combed from the forehead over the crown to the nape. The roots are fine points at uneven heights, never a row of blunt ends."""
    R = np.random.RandomState(seed)
    for i in range(lanes):
        q = i * 4 / (lanes - 1)
        k = min(int(q), 3)
        L = lerp(LANES[k], LANES[k + 1], q - k)
        for s_ in (1, -1):
            j = R.rand(4) - .5
            P = L.copy()
            P[1:4, 2] *= lift / 8 * (1 + .35 * j[0])
            P[0, 1] += 7 - 9 * abs(j[1])                 # inside the hairline of the cap
            P[:, 0] += 5 * j[2]
            c.lock([(a * s_, z, l) for a, z, l in P], w * (.95 + .35 * j[3]), thick=thick, segs=9, root=.10, belly=.34, tone=tone + .16 * j[0])
    if lows:
        c.lock([(76, 10, 0), (92, 26, 5), (116, 16, 7), (146, -14, 6), (168, -62, 1)], w * .95, sym=True, thick=5, segs=8, root=.10, belly=.4, tone=tone)
        c.lock([(104, -18, 2), (122, -20, 5), (148, -44, 4), (172, -80, 0)], w * .8, sym=True, thick=5, segs=7, root=.3, shade=.15)


def side_part(c, sg=1, at=-22, w=40, tone=0., low=-58, vol=1.):
    """Hair from a side parting over the temples to the nape, uneven locks. sg: +1 = the large side is her left, at: azimuth of the parting."""
    rnd = np.random.RandomState(5)

    def L(pts, k=1., t=0., **kw):
        j = rnd.rand(3)
        c.lock([((a + 3 * (j[0] - .5)) * sg, z, l * vol + (2.5 * (j[1] - .3) if l > 4 else 0)) for a, z, l in pts], w * k * (.86 + .3 * j[2]), **{**dict(tip=.35, segs=8, tone=tone + t, belly=.5), **kw})
    # front waves: they spring from the parting down to the hairline and hide it
    L([(at + 1, 142, 2), (4, 128, 13), (34, 98, 18), (58, 50, 16), (74, -2, 11), (90, -40, 5)], 1.15, .12)
    L([(at, 118, 1), (-2, 114, 12), (24, 90, 18), (48, 50, 17), (64, 6, 12), (78, -30, 7)], 1.15, .04)
    L([(at, 94, 0), (-4, 97, 9), (20, 78, 15), (42, 44, 16), (58, 8, 12), (70, -22, 8)], 1.1, .10)
    L([(at, 74, 0), (-6, 82, 7), (14, 72, 12), (34, 48, 14), (50, 20, 12), (62, -6, 9)], .9, .0)
    L([(at - 2, 138, 2), (-46, 114, 12), (-64, 74, 14), (-78, 28, 11), (-92, -14, 6)], 1.05, .08)
    L([(at - 1, 112, 1), (-38, 104, 10), (-56, 72, 13), (-70, 30, 11), (-80, -6, 7)], 1., .0)
    L([(at - 1, 88, 0), (-34, 86, 8), (-50, 62, 12), (-64, 28, 11), (-74, -4, 7)], .9, .10)
    # crown and sides
    L([(at + 2, 148, 2), (32, 130, 9), (64, 96, 12), (92, 50, 9), (122, 2, 6), (160, low + 4, 2)], 1.15, -.05)
    L([(at + 6, 155, 1), (62, 144, 8), (96, 106, 10), (124, 58, 8), (150, 2, 5), (178, low, 2)], 1.15, .08)
    L([(at, 156, 0), (102, 153, 6), (138, 118, 8), (158, 60, 7), (175, 0, 4), (186, low - 4, 1)], 1.2, -.04)
    L([(at - 4, 148, 1), (-60, 130, 9), (-92, 92, 11), (-118, 46, 8), (-142, 0, 5), (-172, low, 2)], 1.15, -.05)
    L([(at - 4, 156, 0), (-106, 148, 7), (-138, 112, 9), (-160, 56, 7), (-176, 0, 4), (-188, low - 4, 1)], 1.15, .06)
    # above the ears
    for s_ in (1, -1):
        L([(68 * s_, 40, 4), (84 * s_, 26, 9), (108 * s_, 4, 7), (140 * s_, -30, 5), (170 * s_, low - 8, 1)], .95, .03)
        L([(94 * s_, 4, 2), (112 * s_, -18, 5), (140 * s_, -44, 4), (170 * s_, low - 16, 0)], .7, 0., shade=.12)


def wisps(c, rows, tone=.3, sym=False, w=1.):
    """Loose strands, thin and pointed: [(points on the hair form, width), ...]."""
    for i, (pts, k) in enumerate(rows):
        c.lock(pts, k * w, sym=sym, thick=3.5, segs=8, simple=True, tip=.3, belly=.35, tone=tone + .1 * np.sin(i * 2.), ink=.7)


def bun(c, o, r, turns=5, col=None):
    """Knot of hair: soft ball with strands wound round it."""
    o = A(*o)
    n = c.normal(o)
    v, q = lathe([(r * .96 * np.sin(t), -r * .86 * np.cos(t)) for t in np.linspace(.25, np.pi, 8)][:-1] + [(0, r * .86)], 14, frame(o, n, (0, 1, 0)))
    p = piece(c.F.world(v), q, "toon_hair", mix(c.pal[0], c.pal[1], np.clip(.5 + (v - o) @ n / r, 0, 1)), c.fig.rig.one("Head"), ink=.9, uv=(0, 0))
    c.put(orient(p))
    u = unit(np.cross(n, A(1., .2, 0)))
    w = np.cross(n, u)
    for i in range(turns):
        t0 = i * 2 * np.pi / turns
        t = t0 + np.linspace(0, 2.3, 6)
        h = np.linspace(-.55, .8, 6)
        rr = np.sqrt(np.clip(1 - h ** 2, .05, 1)) * 1.02
        c.free([o + (u * np.cos(a) + w * np.sin(a)) * r * k + n * r * .86 * hh for a, k, hh in zip(t, rr, h)], [r * .3, r * .8, r * .95, r * .8, r * .5, 0], thick=5, tone=.12 * (i % 2), segs=9)


LANES = np.array([[(7, 70, 1), (9, 108, 8), (18, 146, 8), (168, 150, 6), (176, 100, 6), (177, 30, 2)], [(23, 68, 1), (29, 106, 8), (66, 145, 8), (145, 128, 8), (166, 62, 6), (172, 0, 1)],
                  [(40, 63, 1), (50, 96, 8), (88, 122, 8), (136, 100, 8), (160, 36, 6), (170, -20, 1)], [(56, 52, 1), (66, 78, 8), (96, 96, 8), (134, 72, 8), (158, 12, 5), (170, -42, 0)],
                  [(70, 34, 1), (80, 56, 7), (108, 62, 8), (140, 36, 7), (162, -18, 4), (174, -62, 0)]], float)


def bald(c, edge=((0, 70), (40, 66), (64, 50), (80, 26), (100, -6), (130, -50), (180, -72)), lift=.5):
    """Skin over the skull where there is no hair. The border needs a band, a hat or hair on it."""
    c.cap(list(edge), lift=lift, col=c.fig.skin, ink=.9, cols=19, rows=10)
    p = c.fig.kit.meshes["npc_hair"][-1]
    p["mat"], p["ao"] = "toon_skin", np.ones(len(p["v"]))


def cornrows(c, n=8, w=19):
    """Narrow plaits close to the head, combed to the back."""
    for i in range(n):
        q = i * 4 / (n - 1)
        k = min(int(q), 3)
        c.lock([tuple(p) for p in lerp(LANES[k], LANES[k + 1], q - k)], w, sym=True, thick=9, segs=10, tip=.75, belly=.5, blunt=.55, tone=.12 * (i % 2))


def fringe(c, tips, lift=7, seed=1, root=142, tone=.06):
    """Pointed locks over the forehead and beside the face: tips = [(azimuth, height of the tip, width), ...].

    root: height where they begin; below 100 they come out from under a cap or cloth.
    """
    R = np.random.RandomState(seed)
    for a, z, w in tips:
        j = R.rand(3) - .5
        b = a + 9 * j[0]
        end = [(b + 8 * j[2], lerp(min(root, 112), z, .82), lift + 2), (b + 15 * j[2] - .06 * a, z, lift - 3)]
        if root > 100:
            P = [(a * .30, root, 0), (a * .72, 116, lift), (b, lerp(112, z, .5), lift + 4 + 3 * j[1])] + end
        else:
            P = [(a, root, 0), (a, lerp(root, z, .25), lift * .6), (b, lerp(root, z, .55), lift + 2)] + end
        c.lock(P, w * 1.12, thick=6, segs=8, tip=.35 if root > 100 else .7, belly=.52 if root > 100 else .4, tone=tone + .14 * j[1])


def nape(c, z, lift=7, w=40, n=7, seed=3, top=150):
    """Sides and back, hanging, uneven tips at the height z. top: where the locks begin, a height or a curve over the azimuth below a cap."""
    R = np.random.RandomState(seed)
    for s_ in (1, -1):
        for i, a in enumerate(np.linspace(74, 172, n)):
            j = R.rand(3) - .5
            end = [((a + 3 * j[0]) * s_, lerp(56, z, .55), lift), ((a + 16 * j[1]) * s_, z + 16 * j[2], lift - 6)]
            if callable(top):
                h = float(top(a))
                P = [(a * s_, h, 0), ((a + 1) * s_, lerp(h, z, .3), lift * .7), ((a + 3 * j[0]) * s_, lerp(h, z, .7), lift), end[1]]
            else:
                P = [(a * .92 * s_, top, -1), (a * s_, 112, 3), ((a + 2) * s_, 56, lift)] + end
            c.lock(P, w * (1 + .3 * j[2]), thick=7, segs=8, tip=.35 if not callable(top) else .8, belly=.58, tone=.12 * j[0])


def mop(c, seed, z, w=36, drop=1.):
    """Short tousled hair: lower row, shorter upper row that stands off."""
    nape(c, -52 * drop, 6, w * 1.1, 7, seed)
    R = np.random.RandomState(seed + 1)
    for s_ in (1, -1):
        for i, a in enumerate((28, 56, 82, 106, 130, 154, 176)):
            j = R.rand(4) - .5
            c.lock([(a * .8 * s_, 157, 1), ((a + 4 * j[0]) * s_, 134, 7), ((a + 8 * j[1]) * s_, 92, 12), ((a + 20 * j[2]) * s_, 46 + 30 * j[3], 15)], w, thick=7, segs=8, tip=.3, belly=.5, tone=.10 + .12 * j[0])


def mane(c):
    """Grey mane to the shoulders, combed back from the temples."""
    R = np.random.RandomState(8)
    for s_ in (1, -1):
        for i, a in enumerate((92, 108, 126, 144, 162, 176)):
            j = R.rand(3) - .5
            c.lock([((a - 26) * s_, 62, 2), ((a - 10) * s_, 44, 9), (a * s_, 0, 13), ((a + 4) * s_, -52, 13), ((a + 2 + 8 * j[0]) * s_, -96, 12), ((a + 14 * j[1]) * s_, -124 + 20 * j[2], 20)], 40, thick=8, segs=10, tip=.35, belly=.6, tone=.16 * j[0])
    c.lock([(-20, 92, 2), (-34, 92, 15), (-50, 70, 21), (-62, 34, 18), (-66, -6, 14)], 24, thick=6, segs=9, root=.15, belly=.4, tone=.25)
    c.lock([(-30, 86, 2), (-46, 78, 11), (-60, 48, 15), (-70, 14, 13)], 15, thick=5, segs=8, root=.15, belly=.4, tone=.10)


def crown_plait(c, r=15):
    """Plait laid round the head like a wreath."""
    swept_back(c, None, 6, 36)
    a = np.linspace(-180, 180, 25)
    c.braid(c.at(a, 104 - 34 * sstep(20, 170, np.abs(a)), 13.), r, r, sides=6)
    wisps(c, [([(48, 64, 1), (60, 52, 7), (70, 20, 10), (70, -22, 9), (62, -56, 11)], 15), ([(56, 56, 1), (66, 38, 8), (74, 6, 10), (76, -26, 9)], 9), ([(-46, 66, 1), (-60, 50, 8), (-70, 16, 11), (-72, -24, 9), (-66, -46, 10)], 14)])


def cloud(c, o, r, seed=1, n=20):
    """Round puff of tight curls at a point in head millimetres."""
    R, o = np.random.RandomState(seed), A(*o)
    g = np.pi * (3 - np.sqrt(5))
    balls = [(o, r * .80, 12)]
    for i in range(n):
        y = 1 - 2 * (i + .5) / n
        q = np.sqrt(1 - y * y)
        balls.append((o + A(q * np.cos(g * i), q * np.sin(g * i), y) * r * .70, r * (.36 + .10 * R.rand()), 7))
    for i, (p0, q, m) in enumerate(balls):
        prof = [(q * np.sin(t), -q * np.cos(t)) for t in np.linspace(0, np.pi, 7 if m > 7 else 6)]
        prof[0], prof[-1] = (0, -q), (0, q)
        v, f = lathe(prof, m, frame(p0, unit(p0 - o + A(0, 0, 1e-3)), (0, 1, .1)))
        n_ = unit(unit(v - p0) * .45 + unit(v - o) * .55)
        k = np.clip(np.linalg.norm(v - o, axis=1) / r - .45, 0, 1) * (.55 + .45 * n_[:, 2])
        c.put(orient(piece(c.F.world(v), f, "toon_hair", mix(c.pal[0], c.pal[2], k), c.fig.rig.one("Head"), ink=.7, uv=(0, 0), nrm=c.H.to_world_dir(n_), nk=.8)))


def jaw_lock(c, m, x, z, d, w, ramp):
    """One beard lock on one side (m = +1 her left)."""
    F = c.F
    p0 = F.skin(np.array([x]), np.array([z]), 2.)[0] if x < 66 else F.Form.at_u(F.Form.u_of_phi(86., np.array([z])), np.array([z]))[0] + A(3, 0, 0)
    d, out = np.array(d, float), F.head_normal(p0[None])[0]
    L = np.linalg.norm(d)
    q = c.L.lock(None, 0, world_pts=np.array([p0, p0 + d * .30 + out * L * .16, p0 + d * .68 + out * L * .14, p0 + d]) * A(m, 1, 1), widths=[w * .62, w, w * .78, 0], wine=0, segs=6, thick=6, ramp=ramp)
    q["w"] = c.fig.rig.one("Jaw", len(q["v"]))
    c.put(q)
