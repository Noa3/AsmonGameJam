"""Kite's bob: dark blue, red tips, parted over her right eye. Every lock is a tapered solid mesh.

Locks are drawn on a smooth hair form around the skull: points (azimuth, height, lift), azimuth 0 = front,
+90 = her left, height in mm above the eye line, lift in mm off the form. They run from the whorl to the tip.
"""
import numpy as np

from charkit import A, curve, frames, gauss, grid_faces, lerp, mix, piece, rgb, spline, resample, sstep, unit
from kite_face import Form, world

ROOT, MID, BLUE, TIP, WINE, DEEP = "#1e2450", "#293570", "#2f5196", "#cf1f3b", "#6a1d55", "#090b1e"
WHORL = A(0., -22., 158.)
RING_Z = 86.


class Hair:
    """Outer form of the hair."""
    W = curve([(-120, 78), (-95, 86), (-70, 94), (-30, 99.5), (10, 100.5), (50, 97.5), (85, 88), (115, 71), (138, 48), (152, 24), (158, 2)])
    F = curve([(-120, 60), (-95, 72), (-60, 88), (-20, 97), (10, 102), (40, 104.5), (70, 101), (100, 87), (125, 65), (143, 38), (153, 10), (158, -20)])
    B = curve([(-120, -84), (-95, -101), (-60, -116), (-20, -124), (20, -126), (60, -121), (95, -106), (125, -82), (145, -56), (158, -24)])
    C = curve([(-120, -12), (0, -12), (100, -14), (158, -22)])

    @classmethod
    def at(cls, a, z, lift=0.):
        a, z = np.radians(np.asarray(a, float)), np.asarray(z, float)
        zz = np.minimum(z, 157.5)
        w, c = cls.W(zz), cls.C(zz)
        s, k = np.sin(a), np.cos(a)
        r = np.where(k >= 0, cls.F(zz) - c, c - cls.B(zz))
        e = 2.25
        q = (np.abs(s) ** e + np.abs(k) ** e) ** (-1 / e)
        p = np.stack([w * s * q, c + r * k * q, z], -1)
        return p + cls.normal(p) * np.asarray(lift, float)[..., None]

    @classmethod
    def normal(cls, p):
        q = np.stack([p[..., 0] / 100 ** 2, (p[..., 1] + 12) / 112 ** 2, (p[..., 2] - 30) / 128 ** 2], -1)
        q[..., 2] = np.maximum(q[..., 2], -.0012)
        return unit(q)


def ring_v(p):
    return np.clip(.5 + (p[..., 2] - RING_Z + .05 * np.abs(p[..., 0])) / 80, 0, 1)


class Locks:
    def __init__(self, rig):
        self.rig = rig
        self.out = []
        self.count = 0

    def lock(self, pts, width, thick=5., chain=None, segs=12, tip=.35, red=0., wine=.25, shade=0., tone=0., world_pts=None,
             belly=.42, blunt=.0, twist=0., simple=False, ink=1., face_to=None):
        """pts: [(azimuth, z, lift), ...]. width: widest place in mm. red: share of the length that turns red."""
        if world_pts is None:
            P = np.array(pts, float)
            path = resample(spline(Hair.at(P[:, 0], P[:, 1], P[:, 2]), 8), segs + 1)
        else:
            path = resample(spline(world_pts, 8), segs + 1)
        t = np.linspace(0, 1, segs + 1)
        nrm = Hair.normal(path)
        if face_to is not None:                       # free part of a lock: its flat side turns to this direction
            k = sstep(.15, .6, t)[:, None]
            nrm = unit(nrm * (1 - k) + np.asarray(face_to, float) * k)
        T, S, N = frames(path, nrm)
        if twist:
            k = np.radians(twist) * sstep(.3, 1, t)[:, None]
            S, N = S * np.cos(k) + N * np.sin(k), N * np.cos(k) - S * np.sin(k)
        prof = np.where(t < belly, tip + (1 - tip) * np.sin(np.pi / 2 * t / belly) ** 1.1,
                        np.maximum(np.cos(np.pi / 2 * (t - belly) / (1 - belly)), 0) ** .78)
        prof = np.maximum(prof, blunt)
        w = width / 2 * prof
        h = thick * np.clip(prof, .12, 1) ** .7
        if simple:
            sec = [(-1., -.05), (-.35, .8), (.35, .8), (1., -.05), (0, -.35)]
        else:
            sec = [(-1., -.1), (-.78, .50), (0., 1.), (.78, .50), (1., -.1), (0, -.45)]
        m = len(sec)
        rows = np.stack([path + S * (w * a)[:, None] + N * (h * b)[:, None] for a, b in sec], 1)
        v = rows.reshape(-1, 3)
        # last ring collapses into the point
        f = [q[::-1] for q in grid_faces(m, segs + 1, True)]
        tt = np.repeat(t, m)
        side = np.tile([abs(a) for a, _ in sec], segs + 1)
        under = np.tile([1. if b < -.2 else 0. for _, b in sec], segs + 1)
        self.count += 1
        cid = self.count
        ch = np.sin(cid * 12.9898) * 43758.547 % 1
        col = mix(mix(ROOT, MID, sstep(.02, .45, tt)), BLUE, np.clip(.30 * sstep(.25, .8, tt) + tone + .30 * (ch - .4), 0, 1))
        col = mix_rows(col, DEEP, np.clip(.85 * side ** 3 * (1 - .3 * tt) + .75 * under + shade, 0, 1))
        if red > 0:
            k = sstep(1 - red * 1.15, 1 - red * .45, tt + .05 * side)
            col = mix_rows(col, WINE, np.clip(k * 1.6, 0, 1))
            col = mix_rows(col, mix(TIP, "#9c1236", .55 * under + shade), sstep(1 - red * .85, 1 - red * .15, tt + .04 * side))
        elif wine > 0:
            col = mix_rows(col, "#3c2468", wine * 1.6 * sstep(.55, 1, tt))
        across = np.tile([(a * .46 + .5) for a, _ in sec], segs + 1)
        uv = np.stack([cid + across, np.where(under > 0, 0, ring_v(v))], 1)
        g = self.weights(v, tt, chain)
        p = piece(world(v), f, "toon_hair", np.clip(col, 0, 1), g, ink=ink * np.clip(.25 + 1.5 * (1 - tt), .25, 1), uv=uv, smooth=75,
                  nrm=to_world_dir(unit(Hair.normal(v) + .35 * np.repeat(N, m, 0))), nk=.50 * (1 - under))
        self.out.append(p)
        return p

    def weights(self, v, t, chain):
        rig = self.rig
        if chain is None:
            return rig.one("Head", len(v))
        names = [f"{chain}_{i}" for i in (1, 2, 3)]
        z0 = {"hair_top": None}.get(chain, 30.)
        if chain in ("hair_top",):
            s = np.clip((t - .1) / .9, 0, 1) * 3
        elif chain.startswith("hair_sweep"):
            s = np.clip((t - .30) / .70, 0, 1) * 3
        elif chain == "hair_bang":
            s = np.clip((70 - v[:, 2]) / 70, 0, 1) * 2.4
        else:
            s = np.clip((z0 - v[:, 2]) / 125, 0, 1) * 3
        k = sstep(0, .7, s)[:, None]
        return rig.one("Head") * (1 - k) + rig.chain(names, s) * k


def mix_rows(c, to, k):
    to = rgb(to) if isinstance(to, str) else to
    return c + (to - c) * np.broadcast_to(np.asarray(k, float), (len(c),))[:, None]


def to_world_dir(n):
    return np.stack([n[:, 0], -n[:, 1], n[:, 2]], 1)


def cap(rig):
    """Dark under-layer on the skull, so that no skin shows between the locks."""
    az = np.linspace(0, 180, 13)
    edge = curve([(0, 64), (30, 58), (55, 40), (72, 14), (84, -4), (100, -34), (130, -52), (180, -60)])(az)
    rows = []
    for t in np.linspace(0, 1, 9):
        z = lerp(145.5, edge, t ** 1.25)
        x, f = Form.section(z)
        x = np.array([np.interp(a, np.degrees(Form.PHI), q) for a, q in zip(az, x)])
        f = np.array([np.interp(a, np.degrees(Form.PHI), q) for a, q in zip(az, f)])
        p = np.stack([x, f, z], 1)
        rows.append(p + Hair.normal(p) * 3.2)
    v = np.concatenate(rows)
    v[:13] = A(0, -10, 150)
    v[np.tile(np.arange(13) % 12 == 0, 9), 0] = 0
    f = [q[::-1] for q in grid_faces(13, 9)]
    from charkit import both
    return both(piece(world(v), f, "toon_hair", DEEP, rig.one("Head"), ink=0, uv=(0, 0), nrm=to_world_dir(Hair.normal(v)), nk=1, ao=.45), rig, seam=True)


def style(L):
    W = (0, 157, 0)
    # ---- back and sides, lower layer: closes the bob
    for i, a in enumerate(np.linspace(-172, 172, 15)):
        s = np.sign(a) or 1
        if abs(a) < 62:
            continue
        ch = "hair_back_c" if abs(a) > 150 else ("hair_back_l" if s > 0 else "hair_back_r") if abs(a) > 105 else ("hair_side_l" if s > 0 else "hair_side_r")
        end = -88 - 9 * np.sin(i * 2.3)
        L.lock([(a, 118, -9), (a, 70, -8), (a, 10, -7), (a + 3 * s, -45, -8), (a + 9 * np.sin(i * 1.7), end, -14)], 46, 5, ch, segs=8, tip=.8,
               red=.30, shade=.30, simple=True, belly=.6, ink=.6)
    # ---- upper layer: from the whorl over the crown, staggered ends
    rows = [(a, 1) for a in (66, 84, 101, 118, 135, 152, 169, 186)] + [(-a, -1) for a in (64, 81, 98, 115, 132, 149, 166)]
    for i, (a, s) in enumerate(rows):
        c = np.sin(i * 2.7 + 1)
        flick = 9 + 8 * np.cos(i * 1.9)
        b = a + 7 * c
        ch = "hair_back_c" if abs(a) > 150 else ("hair_back_l" if s > 0 else "hair_back_r") if abs(a) > 105 else ("hair_side_l" if s > 0 else "hair_side_r")
        L.lock([(a * .9, 156, -2), (a * .97, 128, 0), (a, 84, 1), (a, 30, 1.5), (a + 2 * c, -25, 1), (b, -66, -3), (b + 8 * c, -92 - 7 * c, flick - 8)],
               40, 7, ch, segs=10, tip=.28, red=.27 + .05 * c, tone=.06 * c, belly=.52)
    # ---- accents between them: thinner, shorter, lifted
    for i, a in enumerate((74, 110, 144, 176, -74, -165)):
        s = np.sign(a)
        c = np.cos(i * 2.1)
        ch = "hair_back_c" if abs(a) > 150 else ("hair_back_l" if s > 0 else "hair_back_r") if abs(a) > 105 else ("hair_side_l" if s > 0 else "hair_side_r")
        L.lock([(a * .93, 150, 1), (a, 112, 4), (a + 3 * c, 50, 6), (a + 6 * c, -10, 6.5), (a + 12 * c, -58 - 10 * c, 9 + 6 * c)], 19, 6, ch, segs=11, tip=.2,
               red=.34, tone=.12, belly=.5)
    # ---- fringe, from the parting above her right brow
    bangs = [  # azimuth, height of: shoulder, middle, tip; lift, width, tone
        ((-13, 122), (-28, 86), (-48, 42), (-39, -31), 6, 44, .04),     # big sweep to her right, ends on the cheek
        ((-21, 118), (-38, 80), (-58, 30), (-42, -55), 4, 42, .0),
        ((-2, 126), (-3, 88), (-5, 46), (-9, -10), 6.5, 46, .04),         # centre, ends between the eyes
        ((8, 124), (13, 86), (12, 48), (6, 13), 4.5, 36, .0),
        ((15, 122), (25, 84), (28, 46), (25, 15), 6, 40, .05),
        ((24, 120), (38, 82), (43, 44), (39, 17), 5, 36, .02),
        ((32, 118), (48, 80), (54, 42), (41, -24), 6, 40, .05),
        ((40, 116), (57, 76), (63, 28), (43, -52), 4.5, 40, .0),
    ]
    for i, (p0, p1, p2, p3, lift, w, tone) in enumerate(bangs):
        L.lock([(p0[0] * .2, 151, -1), (p0[0], p0[1], lift - 1), (p1[0], p1[1], lift + 1), (p2[0], p2[1], lift), (p3[0], p3[1], lift - 2)], w, 6.5, "hair_bang",
               segs=15 if i < 2 else 12, tip=.34, wine=.55, tone=tone, belly=.46)
    # second row below the fringe: fills the gaps, darker
    for p1, p3, w in (((-44, 74), (-62, 2), 34), ((2, 82), (-4, 24), 34), ((20, 82), (17, 26), 32), ((33, 80), (33, 24), 32), ((48, 76), (50, 8), 34)):
        L.lock([(p1[0] * .3, 147, -4), (p1[0] * .8, 114, -2.5), (p1[0], p1[1], -2), (p3[0], p3[1], -3)], w, 4, "hair_bang", segs=8, tip=.5, wine=.3, shade=.30,
               belly=.45, simple=True)
    # ---- locks that frame the face, red at the ends
    for s, ch in ((1, "hair_front_l"), (-1, "hair_front_r")):
        L.lock([(42 * s, 128, 1), (62 * s, 92, 3), (69 * s, 40, 4), (68 * s, -20, 3), (58 * s, -74, -2), (43 * s, -117 - 4 * s, -9)], 36, 7.5, ch, segs=15, tip=.3,
               red=.34, tone=.05, belly=.48)
        L.lock([(52 * s, 120, -2), (74 * s, 80, 0), (82 * s, 20, 1), (81 * s, -40, 1), (71 * s, -96 + 3 * s, 1)], 36, 6, ch, segs=11, tip=.4, red=.3, shade=.12,
               belly=.55)
        L.lock([(56 * s, 90, -3), (62 * s, 44, -3), (62 * s, -8, -5), (52 * s, -62, -10)], 34, 5, ch, segs=8, tip=.5, wine=.6, shade=.30, belly=.5, simple=True)
    # ---- short swept locks on her right: the wind of the picture, in the length of a bob
    wind = unit(A(-.78, -.62, 0))
    for i, (a0, z0, size, w, up) in enumerate(((-98, 40, 1.0, 30, 34), (-114, 50, 1.25, 32, 44), (-106, 4, 1.15, 32, -30), (-126, 16, 1.30, 34, -38), (-114, -34, .85, 28, -26),
                                               (-138, -22, 1.05, 32, -34), (-152, 24, .85, 28, 26))):
        p2 = Hair.at(a0 - 9, z0 - 22, 8)
        pts = [Hair.at(a0 + 4, z0 + 62, 1), Hair.at(a0, z0 + 24, 4), p2, p2 + wind * 36 * size + A(0, 0, -6 if up > 0 else 7), p2 + wind * 70 * size + A(0, 0, up * .16), p2 + wind * 90 * size + A(0, 0, up)]
        L.lock(None, w, 10., "hair_sweep", segs=11, tip=.3, red=.50, belly=.48, world_pts=np.array(pts), tone=.05, face_to=(-.48, .60, .64))
    # ---- thin hairs: one loop on the crown, a few loose ones
    c = Hair.at(14, 148, 0)
    L.lock(None, 6.5, 3., "hair_top", segs=12, tip=.5, wine=0, tone=.1, belly=.35,
           world_pts=np.array([c, c + A(3, -2, 16), c + A(-6, -4, 31), c + A(-26, -6, 37), c + A(-46, -4, 30)]), ink=.6)
    c = Hair.at(-60, 110, 2)
    L.lock(None, 4.5, 2.2, "hair_sweep", segs=10, tip=.5, wine=0, tone=.2, world_pts=np.array([c, Hair.at(-88, 92, 9), Hair.at(-112, 80, 18), Hair.at(-126, 84, 36)]), ink=.5)
    L.lock([(24, 124, 6), (40, 92, 9), (44, 56, 9), (30, 34, 7)], 3.6, 2, "hair_bang", segs=10, tip=.4, wine=0, tone=.3, ink=.4, simple=True)


def bones(B):
    """hair_*_1..3 chains: down the sides and the back, along the sweep, over the crown."""
    def chain(name, pts):
        p = resample(spline(pts, 8), 4)
        parent = "Head"
        for i in range(3):
            a, b = world(p[i])[0], world(p[i + 1])[0]
            B[f"{name}_{i + 1}"] = (tuple(a), tuple(b), parent, (1, 0, 0) if abs(b[0] - a[0]) < .9 * np.linalg.norm(b - a) else (0, 0, 1))
            parent = f"{name}_{i + 1}"
    for s, n in ((1, "l"), (-1, "r")):
        chain(f"hair_front_{n}", [Hair.at(71 * s, 30), Hair.at(72 * s, -30), Hair.at(60 * s, -98)])
        chain(f"hair_side_{n}", [Hair.at(90 * s, 30), Hair.at(90 * s, -30), Hair.at(90 * s, -95)])
        chain(f"hair_back_{n}", [Hair.at(135 * s, 30), Hair.at(135 * s, -30), Hair.at(135 * s, -95)])
    chain("hair_back_c", [Hair.at(180, 30), Hair.at(180, -30), Hair.at(180, -95)])
    chain("hair_bang", [Hair.at(0, 70), Hair.at(0, 35), Hair.at(0, 0)])
    chain("hair_sweep", [Hair.at(-112, 50, 4), Hair.at(-122, 5, 20), Hair.at(-128, -5, 80)])
    c = Hair.at(14, 148, 0)
    chain("hair_top", [c, c + A(-6, -4, 31), c + A(-46, -4, 30)])


def build(kit):
    L = Locks(kit.rig)
    style(L)
    kit.add("kite_hair", cap(kit.rig))
    for p in L.out:
        kit.add("kite_hair", p)
