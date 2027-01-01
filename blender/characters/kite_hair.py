"""Kite's hair: chin-length layered indigo bob; on her right the wind lifts it into large separate S-curves with a
crimson underside and a few crimson strands.

Two ways to place a lock:
- on a smooth hair form around the skull: (azimuth, height, lift), azimuth 0 = front, +90 = her left, height in mm
  above the eye line, lift in mm off the form (back, sides, crown);
- drawn over the reference picture art/characters/pilot-kite.png: (pixel x, pixel y, width in pixels). `Picture`
  holds the camera of that picture, fitted to eyes, nose, mouth, chin and ear cup. Fringe strokes are laid on the
  hair form, the blown strokes get a depth (mm towards the camera of the picture).
"""
import numpy as np

from charkit import A, curve, frames, gauss, grid_faces, lerp, mix, piece, rgb, spline, resample, sstep, unit
from kite_face import Form, world

ROOT, MID, BLUE, TIP, WINE, DEEP = "#191d42", "#232c62", "#2f4488", "#b01a3a", "#4a1a4e", "#11142e"
CRIMSON, CRIMSON_DK, VIOLET, INDIGO, NAVY, PURPLE = "#d0344f", "#8c1a39", "#4c4a95", "#30387a", "#181b3c", "#2c1a3a"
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


class Picture:
    """Camera of the reference picture in head millimetres (x her left, f forward, z up)."""
    YAW, PITCH, ROLL, S, CX, CY, D = np.radians(11.45), np.radians(.81), np.radians(-7.71), .985, 599.3, 241.7, 1500.
    _y, _p, _r = np.array([[np.cos(a), np.sin(a)] for a in (YAW, PITCH, ROLL)])
    R = np.array([[_r[0], -_r[1], 0], [_r[1], _r[0], 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, _p[0], -_p[1]], [0, _p[1], _p[0]]]) \
        @ np.array([[_y[0], _y[1], 0], [0, 0, 1], [-_y[1], _y[0], 0]])
    _grid = None

    @classmethod
    def project(cls, X):
        C = np.asarray(X, float) @ cls.R.T
        k = cls.D / (cls.D - C[..., 2])
        return np.stack([cls.CX + cls.S * C[..., 0] * k, cls.CY - cls.S * C[..., 1] * k], -1)

    @classmethod
    def lift(cls, px, depth):
        """Pixel and depth towards the camera -> head millimetres."""
        px, depth = np.asarray(px, float), np.asarray(depth, float)
        k = cls.D / (cls.D - depth)
        C = np.stack([(px[:, 0] - cls.CX) / (cls.S * k), (cls.CY - px[:, 1]) / (cls.S * k), np.broadcast_to(depth, k.shape)], -1)
        return C @ cls.R

    @classmethod
    def on_form(cls, px, lift):
        """Pixel -> point on the hair form. Pixels outside its outline keep their distance to the outline."""
        if cls._grid is None:
            a, z = np.meshgrid(np.arange(-130, 130.1, .5), np.arange(-118, 157.1, .75))
            P = Hair.at(a.ravel(), z.ravel(), 0)
            P = P[(Hair.normal(P) @ cls.R[2]) > -.02]
            cls._grid = P
        out = []
        for q, l in zip(np.asarray(px, float), np.broadcast_to(lift, len(px))):
            P = cls._grid
            P = P + Hair.normal(P) * l
            Q = cls.project(P)
            d = ((Q - q) ** 2).sum(1)
            # the surface seen by the camera: of all close pixels the one in front
            i = np.argmin(d)
            r = (q - Q[i]) / cls.S if d[i] > 4 else np.zeros(2)
            out.append(P[i] + A(r[0], -r[1], 0) @ cls.R)
        return np.array(out)


def ring_v(p):
    return np.clip(.5 + (p[..., 2] - RING_Z + .05 * np.abs(p[..., 0])) / 80, 0, 1)


class Locks:
    def __init__(self, rig):
        self.rig = rig
        self.out = []
        self.count = 0

    def lock(self, pts, width, thick=5., chain=None, segs=12, tip=.35, red=0., wine=.25, shade=0., tone=0., world_pts=None,
             belly=.42, blunt=.0, twist=0., simple=False, ink=1., face_to=None, glint=0., root=None, widths=None, ramp=None, free=False, tilt=0.):
        """pts: [(azimuth, z, lift), ...]. width: widest place in mm. red: share of the length that turns red.

        widths: one per control point of world_pts (mm) instead of the built-in leaf shape. ramp: [(place, colour), ...]
        along the lock. free: blown lock, its own rounded normals instead of those of the hair form; tilt turns it about its length.
        """
        if world_pts is None:
            P = np.array(pts, float)
            path = resample(spline(Hair.at(P[:, 0], P[:, 1], P[:, 2]), 8), segs + 1)
        else:
            fine = spline(world_pts, 8)
            path = resample(fine, segs + 1)
        t = np.linspace(0, 1, segs + 1)
        nrm = Hair.normal(path)
        if face_to is not None:                       # free part of a lock: its flat side turns to this direction
            k = sstep(.10, .55, t)[:, None]
            nrm = unit(nrm * (1 - k) + np.asarray(face_to, float) * k)
        T, S, N = frames(path, nrm)
        if tilt:
            k = np.radians(tilt)
            S, N = S * np.cos(k) + N * np.sin(k), N * np.cos(k) - S * np.sin(k)
        if twist:
            k = np.radians(twist) * sstep(.3, 1, t)[:, None]
            S, N = S * np.cos(k) + N * np.sin(k), N * np.cos(k) - S * np.sin(k)
        r0 = tip if root is None else root
        prof = np.where(t < belly, r0 + (1 - r0) * np.sin(np.pi / 2 * t / belly) ** 1.1,
                        np.maximum(np.cos(np.pi / 2 * (t - belly) / (1 - belly)), 0) ** .78)
        prof = np.maximum(prof, blunt)
        if widths is not None:                        # drawn widths, smooth between the control points
            L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))])
            width = float(np.max(widths))
            wf = spline(np.array(widths, float)[:, None], 8)[:, 0]
            prof = np.clip(np.interp(t, L_ / L_[-1], wf) / width, 0, 1.1)
            prof[-1] = 0
        w = width / 2 * prof
        h = thick * np.clip(prof, .12, 1) ** .7
        if free and not simple:
            sec = [(-1., -.1), (-.58, .62), (0., .95), (.58, .62), (1., -.1), (0, -.6)]
        elif simple:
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
        col = mix(mix(ROOT, MID, sstep(.02, .40, tt)), BLUE, np.clip(.34 * sstep(.22, .78, tt) + tone + .30 * (ch - .4) + glint, 0, 1))
        col = mix_rows(col, DEEP, np.clip(.85 * side ** 3 * (1 - .3 * tt) + .75 * under + shade, 0, 1))
        if red > 0:
            k = sstep(1 - red * 1.15, 1 - red * .45, tt + .05 * side)
            col = mix_rows(col, WINE, np.clip(k * 1.6, 0, 1))
            col = mix_rows(col, mix(TIP, "#a5143a", .55 * under + shade), sstep(1 - red * .85, 1 - red * .15, tt + .04 * side))
        elif wine > 0:
            col = mix_rows(col, "#3c2468", wine * 1.6 * sstep(.55, 1, tt))
        if ramp is not None:
            at, cs = zip(*ramp)
            col = np.stack([np.interp(tt, at, [rgb(c)[k] for c in cs]) for k in range(3)], 1)
            col = col * (1 + .10 * (ch - .5)) * (1 - (.16 * side ** 3 + .22 * under + shade))[:, None]
        across = np.tile([(a * .46 + .5) for a, _ in sec], segs + 1)
        uv = np.stack([cid + across, np.where(under > 0, 0, ring_v(v))], 1)
        g = self.weights(v, tt, chain)
        if free:                                      # rounded like a brush stroke: light upper half, dark lower half
            th = np.radians(np.array([a * 68 for a, _ in sec]))
            nn = (N[:, None] * np.cos(th)[None, :, None] + S[:, None] * np.sin(th)[None, :, None]).reshape(-1, 3)
            nn = np.where(under[:, None] > 0, -np.repeat(N, m, 0), nn)
            uv[:, 1] = 0
            nrm, nk = nn, np.full(len(v), .9)
        else:
            nrm, nk = unit(Hair.normal(v) + .35 * np.repeat(N, m, 0)), .50 * (1 - under)
        p = piece(world(v), f, "toon_hair", np.clip(col, 0, 1), g, ink=ink * np.clip(.25 + 1.5 * (1 - tt), .25, 1), uv=uv, smooth=75,
                  nrm=to_world_dir(nrm), nk=nk)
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
            s = np.clip((-v[:, 0] - 118) / 250, 0, 1) * 3             # by the distance from the head: strands that touch swing together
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
    edge = curve([(0, 60), (30, 56), (55, 40), (72, 14), (84, -4), (100, -34), (130, -52), (180, -60)])(az)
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


# ------------------------------------------------------------------ drawn over the reference picture
# bone chain of the blown hair: pixel x, y and depth
SWEEP = Picture.lift(np.array([(486, 190), (430, 200), (372, 206), (310, 222), (252, 262)]), np.array([-45, -52, -56, -58, -60]))

# blown strokes: points (pixel x, pixel y, width in pixels), depth from root to tip, tilt, colours, rings of the mesh
RED_UP = [(0, NAVY), (.22, PURPLE), (.40, CRIMSON_DK), (.58, CRIMSON), (1, "#dc405a")]
RED_LOW = [(0, NAVY), (.25, PURPLE), (.5, CRIMSON_DK), (1, "#b42748")]
BLOWN = [
    # the big upper sheet: from the crown behind the headband down to a fine straight tip
    ([(654, 90, 8), (612, 66, 26), (566, 70, 38), (520, 92, 44), (482, 120, 46), (446, 146, 40), (412, 168, 26), (386, 183, 12), (366, 194, 0)], (-22, -34, -46, -44, -40), -14,
     [(0, INDIGO), (.35, VIOLET), (1, "#57529f")], 15),
    # second sheet, curls up at its end like a hook
    ([(560, 96, 26), (510, 122, 42), (466, 146, 42), (428, 164, 32), (392, 173, 23), (360, 166, 20), (341, 150, 18), (334, 131, 14), (341, 113, 8), (366, 100, 0)], (-44, -58, -34), 10,
     [(0, INDIGO), (.45, "#3c4288"), (1, VIOLET)], 20),
    # long blue stroke below it
    ([(540, 140, 40), (488, 164, 44), (440, 182, 34), (396, 188, 24), (354, 184, 19), (328, 175, 14), (314, 163, 8), (318, 153, 0)], (-50, -72, -58), 16,
     [(0, NAVY), (.4, "#2d3c80"), (.8, "#3a4f9a"), (1, VIOLET)], 17),
    # dark body behind everything
    ([(540, 190, 52), (488, 204, 60), (440, 214, 58), (396, 222, 46), (356, 224, 30), (326, 220, 14), (308, 215, 0)], (-62, -92, -84), 0,
     [(0, NAVY), (.6, "#1a1e44"), (1, "#232a5c")], 13),
    # crimson: high arc
    ([(510, 176, 30), (450, 190, 30), (402, 188, 26), (362, 172, 20), (334, 154, 15), (306, 142, 12), (279, 139, 10), (250, 146, 8), (228, 161, 5), (210, 181, 0)], (-70, -84, -40), 12, RED_UP, 20),
    # crimson: the broad hook, largest shape of the silhouette
    ([(520, 206, 40), (456, 212, 44), (400, 203, 44), (350, 198, 42), (308, 202, 37), (272, 217, 29), (248, 240, 20), (235, 264, 12), (236, 287, 7), (251, 306, 0)], (-64, -66, -20), -8, RED_UP, 20),
    # crimson: thin companion above the hook
    ([(420, 190, 12), (372, 176, 11), (330, 173, 8), (296, 178, 6), (262, 192, 5), (238, 212, 4), (225, 232, 3), (220, 252, 0)], (-60, -56, -50), 0, RED_UP, 15),
    # blue that turns crimson: long hook down to the height of the collar
    ([(524, 182, 42), (468, 192, 46), (420, 205, 42), (380, 223, 35), (353, 250, 31), (337, 280, 27), (333, 310, 21), (342, 333, 13), (358, 345, 6), (376, 347, 0)], (-40, -34, 8), -10,
     [(0, NAVY), (.25, INDIGO), (.46, "#2f3b80"), (.60, "#4a205e"), (.76, "#94173f"), (1, "#a81c42")], 20),
    # crimson underside behind it
    ([(530, 236, 24), (480, 250, 26), (436, 257, 24), (402, 255, 23), (374, 260, 23), (356, 278, 18), (348, 298, 9), (350, 316, 0)], (-74, -78, -40), 20,
     [(0, PURPLE), (.2, CRIMSON_DK), (1, "#9c1538")], 14),
    # lower navy sheet with a fine tip
    ([(540, 262, 46), (490, 272, 42), (446, 277, 32), (408, 277, 20), (380, 270, 9), (362, 262, 0)], (-80, -104, -92), -6, [(0, NAVY), (.6, "#211a3e"), (1, PURPLE)], 11),
    # lower hook: purple above, crimson below
    ([(545, 284, 44), (496, 296, 36), (452, 303, 28), (414, 305, 21), (382, 300, 13), (352, 285, 0)], (-60, -76, -62), 10, [(0, PURPLE), (.45, "#4c1540"), (1, CRIMSON_DK)], 12),
    ([(540, 300, 26), (494, 310, 20), (452, 315, 14), (420, 316, 8), (386, 308, 0)], (-44, -52, -40), -20, [(0, PURPLE), (.3, CRIMSON_DK), (1, CRIMSON)], 10),
    # small crimson hook that falls out of it
    ([(480, 290, 16), (456, 300, 16), (440, 312, 11), (430, 326, 8), (429, 339, 4), (438, 348, 0)], (-40, -36, -30), 0, [(0, CRIMSON_DK), (1, "#b01b40")], 10),
]
# loose hairs: thin, they cross the gaps
FINE = [
    ([(500, 98, 2), (470, 106, 2.6), (430, 113, 2.4), (392, 111, 2), (360, 106, 0)], (-40, -60), VIOLET),
    ([(470, 134, 2), (440, 141, 2.6), (408, 138, 2.4), (387, 124, 2), (380, 108, 0)], (-50, -20), INDIGO),
    ([(348, 112, 2), (326, 105, 2.4), (306, 110, 2.4), (293, 125, 2), (289, 141, 0)], (-40, -44), "#6b2a45"),
    ([(452, 190, 3), (408, 198, 4), (364, 220, 4), (330, 252, 3.6), (314, 290, 3), (320, 326, 0)], (-10, 26), "#a02347"),
    ([(336, 152, 3), (318, 158, 4), (304, 166, 3), (295, 178, 0)], (-50, -66), "#4a4a80"),
    ([(535, 314, 4), (490, 327, 5), (446, 332, 4.5), (410, 328, 3.4), (388, 316, 0)], (-50, -40), "#6d1733"),
]
# fringe and sides, laid on the hair form: points, lift at the root and the tip, share of crimson, tone
DRAWN = [
    # her right of the parting: a large sheet whose lower edge runs across the forehead
    ([(634, 95, 12), (613, 124, 36), (592, 158, 42), (569, 188, 32), (551, 209, 16), (540, 224, 0)], (5, 8), 0, .05),
    ([(630, 91, 12), (592, 110, 40), (562, 145, 46), (541, 188, 42), (535, 228, 32), (545, 258, 17), (566, 279, 0)], (4, 6), 0, .02),
    ([(622, 87, 12), (576, 100, 38), (544, 136, 44), (534, 182, 38), (535, 232, 30), (541, 270, 20), (562, 295, 0)], (2, 3), 0, .08),
    ([(604, 84, 12), (558, 106, 34), (531, 152, 36), (526, 210, 27), (526, 262, 26), (532, 304, 24), (545, 341, 16), (563, 367, 0)], (1, 3), .16, .0),
    # middle spikes
    ([(641, 93, 10), (630, 126, 28), (622, 166, 27), (616, 202, 19), (602, 239, 0)], (7, 9), 0, .07),
    ([(643, 93, 12), (647, 130, 34), (644, 172, 42), (636, 211, 42), (621, 238, 26), (599, 256, 0)], (5, 7), 0, .03),
    ([(648, 93, 10), (663, 130, 30), (669, 170, 34), (666, 206, 28), (656, 229, 15), (642, 246, 0)], (7, 8), 0, .08),
    ([(652, 94, 10), (677, 125, 30), (690, 162, 34), (691, 200, 28), (684, 224, 14), (672, 241, 0)], (5, 6), 0, .04),
    # her left: falls in front of the ear to the jaw, crimson end
    ([(655, 95, 10), (690, 124, 30), (705, 166, 34), (708, 212, 34), (702, 252, 28), (686, 280, 16), (659, 291, 0)], (4, 5), 0, .06),
    ([(660, 97, 10), (700, 130, 28), (716, 176, 30), (717, 226, 28), (709, 272, 27), (695, 308, 21), (674, 342, 12), (643, 371, 0)], (1, 4), .30, .10),
    ([(668, 100, 8), (708, 135, 24), (722, 180, 30), (727, 226, 28), (720, 274, 23), (708, 308, 14), (690, 336, 0)], (0, 2), 0, .22),
    ([(700, 262, 22), (690, 292, 24), (679, 318, 20), (662, 344, 11), (640, 372, 0)], (-8, -8), 1.3, .0),
]


def stroke3(rows, depth):
    """Picture stroke -> control points and widths in head millimetres."""
    Q = np.array(rows, float)
    d = np.interp(np.linspace(0, 1, len(Q)), np.linspace(0, 1, len(depth)), depth)
    return Picture.lift(Q[:, :2], d), Q[:, 2] / Picture.S


def style(L):
    wind = Picture.R[2]                            # direction to the camera of the picture
    HANG = lambda a: not -152 < a < -76            # behind her right ear cup the hair flies, it does not hang

    def chain_of(a):
        s = "l" if a > 0 else "r"
        return "hair_back_c" if abs(a) > 150 else "hair_back_" + s if abs(a) > 105 else "hair_side_" + s
    # ---- back and sides, lower layer: closes the bob, crimson innermost
    for i, a in enumerate(np.linspace(-172, 172, 15)):
        s = np.sign(a) or 1
        if abs(a) < 62 or not HANG(a):
            continue
        end = -92 - 9 * np.sin(i * 2.3)
        L.lock([(a, 118, -9), (a, 70, -8), (a, 10, -7), (a + 3 * s, -45, -8), (a + 9 * np.sin(i * 1.7), end, -16)], 46, 5, chain_of(a), segs=7, tip=.8,
               red=.34, shade=.30, simple=True, belly=.6, ink=.6)
    # ---- upper layer: from the whorl over the crown, round bob, ends turn in to the neck
    rows = [(a, 1) for a in (66, 84, 101, 118, 135, 152, 169, 186)] + [(-a, -1) for a in (64, 158)]
    for i, (a, s) in enumerate(rows):
        c = np.sin(i * 2.7 + 1)
        b = a + 7 * c
        L.lock([(a * .9, 156, -2), (a * .97, 128, 1), (a, 84, 4), (a, 30, 6), (a + 2 * c, -25, 5), (b, -66, -1), (b + 9 * c, -98 - 7 * c, -12)],
               54 if i < 2 else 43, 7, chain_of(a), segs=9, tip=.30, red=.20 + .05 * c, tone=.05 * c, belly=.56)
    # ---- shorter layer over it with staggered ends
    for i, a in enumerate((76, 108, 128, 146, 172, -170)):
        c = np.cos(i * 2.1)
        L.lock([(a * .93, 152, 1), (a, 112, 5), (a + 3 * c, 56, 9), (a + 5 * c, 4, 10), (a + 11 * c, -40 - 12 * c, 7)], 30, 6, chain_of(a), segs=8, tip=.25,
               tone=.10 + .05 * c, belly=.5, wine=.5)

    # ---- blown hair on her right, seen from the front exactly as in the picture
    for rows_, depth, tilt, ramp, segs in BLOWN:
        P, w = stroke3(rows_, depth)
        L.lock(None, 0, 10., "hair_sweep", segs=segs, widths=w, ramp=ramp, free=True, tilt=tilt, world_pts=P, face_to=wind)
    for rows_, depth, c in FINE:
        P, w = stroke3(rows_, depth)
        L.lock(None, 0, 2.4, "hair_sweep", segs=11, widths=w, ramp=[(0, c), (1, c)], free=True, simple=True, world_pts=P, face_to=wind, ink=.35)
    # the same wind on the back of the head, which the picture does not show: leaves the bob behind the ear
    for i, (a, z0, end, w, ramp) in enumerate((
            (-168, 128, (-230, -84, 52), 46, [(0, MID), (.6, INDIGO), (1, VIOLET)]),
            (-160, 96, (-262, -118, 22), 46, [(0, MID), (.6, INDIGO), (1, "#3a4f9a")]),
            (-172, 66, (-226, -142, -18), 44, [(0, ROOT), (.5, "#27306c"), (1, INDIGO)]),
            (-156, 40, (-250, -128, -58), 42, [(0, ROOT), (.45, PURPLE), (.7, CRIMSON_DK), (1, CRIMSON)]),
            (-166, 8, (-196, -134, -92), 40, [(0, ROOT), (.5, PURPLE), (1, CRIMSON_DK)]),
            (-176, 146, (-216, -52, 78), 40, [(0, MID), (.6, "#3c4288"), (1, VIOLET)]))):
        p0, p1 = Hair.at(a, z0, 2), Hair.at(a + 30, z0 - 12, 6)
        e = A(*end)
        mid = lerp(p1, e, .5) + A(0, -18, 10 + 6 * np.cos(i * 2.))
        hook = A(-34, 26, -34 + 30 * (i % 2))
        P = np.array([p0, p1, mid, e, e + hook * A(.75, .5, .6), e + hook * A(.95, 1, 1.5)])
        L.lock(None, 0, 9., "hair_sweep", segs=13, widths=[w * .6, w, w * .9, w * .5, w * .25, 0], ramp=ramp, free=True, world_pts=P,
               face_to=unit(A(-.45, -1, .25)), tilt=8 * (-1) ** i)

    # ---- fringe and face locks, drawn over the picture and laid on the form
    for i, (rows_, lift, red, tone) in enumerate(DRAWN):
        Q = np.array(rows_, float)
        l = np.interp(np.linspace(0, 1, len(Q)), [0, .35, 1], [0, lift[0], lift[1]])
        P = Picture.on_form(Q[:, :2], l)
        ch = "hair_bang" if i in (0, 4, 5, 6, 7) else "hair_front_r" if i in (1, 2, 3) else "hair_front_l"
        L.lock(None, 0, 7., ch, segs=13 if len(Q) > 6 else 11, widths=Q[:, 2] / Picture.S * 1.04, world_pts=P, red=red, wine=.55, tone=tone, shade=.25 if red > 1 else 0.)
    # second row below the fringe: fills the gaps, darker, stays above the eyes
    for p1, p3, w in (((-50, 96), (-70, 26), 40), ((-28, 100), (-52, 48), 36), ((2, 96), (-2, 40), 38), ((22, 92), (26, 34), 38), ((40, 88), (52, 20), 40), ((58, 84), (68, -16), 38)):
        L.lock([(p1[0] * .3, 147, -3), (p1[0] * .8, 118, -2), (p1[0], p1[1], -2.0), (p3[0], p3[1], -2.0)], w, 4.5, "hair_bang", segs=6, tip=.5, wine=.35, shade=.22,
               belly=.45, simple=True, root=.5)
    # inner locks beside the cheeks
    for s, ch in ((1, "hair_front_l"), (-1, "hair_front_r")):
        L.lock([(58 * s, 90, -3), (72 * s, 44, -3), (76 * s, -8, -5), (70 * s, -66, -9), (62 * s, -92, -12)], 38, 5, ch, segs=8, tip=.5, red=.3, shade=.30, belly=.5, simple=True)
    # ---- thin hairs: the loop on the crown, the long flick on her left, one light hair across the fringe
    P = Picture.on_form([(676, 88)], 0)
    c = Picture.project(P[0]) - A(676, 88)
    loop = np.array([(668, 104, 5), (677, 84, 7), (678, 71, 8), (662, 53, 6.5), (634, 47, 4), (604, 56, 0)])
    dep = (P[0] @ Picture.R.T)[2]
    L.lock(None, 0, 3., "hair_top", segs=12, widths=loop[:, 2], world_pts=Picture.lift(loop[:, :2] + c, dep - np.array([8, 2, 4, 10, 16, 20.])), wine=0, tone=.2, ink=.6)
    L.lock(None, 0, 3., "hair_front_l", segs=11, widths=[4, 7, 7, 6, 4, 0], wine=.2, tone=.3, ink=.6,
           world_pts=Picture.on_form([(712, 138), (727, 166), (737, 204), (740, 236), (735, 264), (722, 286)], 2))
    L.lock(None, 0, 2., "hair_bang", segs=10, widths=[2, 2.4, 2.4, 2, 0], wine=0, tone=.8, ink=.0, simple=True,
           world_pts=Picture.on_form([(664, 100), (672, 130), (668, 162), (650, 188), (622, 200)], 13))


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
    chain("hair_sweep", SWEEP)
    c = Hair.at(14, 148, 0)
    chain("hair_top", [c, c + A(-6, -4, 31), c + A(-46, -4, 30)])


def build(kit):
    L = Locks(kit.rig)
    style(L)
    kit.add("kite_hair", cap(kit.rig))
    for p in L.out:
        kit.add("kite_hair", p)
