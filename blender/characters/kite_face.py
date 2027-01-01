"""Kite's head without hair: face with edge loops, neck, ears, eyes, lashes, brows and mouth.

Local measure: millimetres, x = her left, f = forward, z = up from the eye line. The face is a depth function over
the front view (`Form`), so the mesh is laid out flat: a grid with holes for eye and mouth, rings inside the
holes, and the rest relaxed between them. Expressions are the same build with other parameters.
"""
import numpy as np

from charkit import (A, curve, frame, gauss, grid_faces, lerp, mix, piece, place, prism, relax, resample, rgb, spline, sstep, both,
                     join, mirror, tube, unit, face_normals)

SCALE = 1.11             # a head a little larger than life: 6.3 heads tall, as in the picture
EYE_Z = 1.5870           # eye line above the ground; chin 1.472, crown 1.749
HEAD_Y = -.012           # head axis in front of the spine

SKIN, SKIN_WARM, LIP = "#fcdccb", "#f5b09c", "#e28f80"
INK = "#1c1118"


def world(p):
    p = np.atleast_2d(np.asarray(p, float))
    return np.stack([p[:, 0], -p[:, 1], p[:, 2]], 1) * (SCALE / 1000) + A(0, HEAD_Y, EYE_Z)


class Form:
    """Smooth head form: horizontal sections with front depth F, half width W, side point C, exponent N."""
    F = curve([(-104, 65), (-102.5, 73), (-98, 80.5), (-90, 84.5), (-78, 86), (-62, 87), (-45, 88), (-25, 88.5), (-5, 88.6), (12, 89.8), (35, 90.8),
               (62, 86.5), (90, 76), (115, 60), (133, 38), (143, 14), (146, -8)])
    W = curve([(-105, 3.8), (-102, 10), (-98, 16.5), (-92, 24.5), (-84, 33.5), (-74, 43.5), (-62, 53), (-50, 62), (-36, 69.5), (-20, 75.2), (0, 79.2), (20, 81.8),
               (45, 82.5), (75, 78.8), (100, 70.8), (122, 57), (138, 35), (146, 2)])
    C = curve([(-104, 62), (-98, 58), (-92, 53), (-84, 46), (-74, 37), (-62, 26), (-50, 15), (-36, 5), (-20, -2), (0, -5), (146, -8)])
    N = curve([(-104, 2.), (-85, 2.05), (-60, 2.15), (-30, 2.4), (0, 2.6), (30, 2.5), (70, 2.3), (146, 2.)])
    B = curve([(-104, -60), (-60, -78), (-30, -92), (10, -103), (50, -105), (90, -92), (120, -66), (146, -8)])
    PHI = np.radians(np.linspace(0, 180, 361))

    @classmethod
    def section(cls, z):
        """x, f along PHI for every z: arrays (len(z), 361)."""
        z = np.atleast_1d(z)[:, None]
        w, f0, c, n, b = cls.W(z), cls.F(z), cls.C(z), cls.N(z), cls.B(z)
        s, k = np.abs(np.sin(cls.PHI)), np.cos(cls.PHI)
        x = w * s ** (2 / np.where(k >= 0, n, 2.15))
        f = np.where(k >= 0, c + (f0 - c) * np.abs(k) ** (2 / n), c - (c - b) * np.abs(k) ** (2 / 2.15))
        return x, f

    @classmethod
    def arc(cls, z):
        x, f = cls.section(z)
        d = np.hypot(np.diff(x, axis=1), np.diff(f, axis=1))
        return x, f, np.concatenate([np.zeros((len(x), 1)), np.cumsum(d, 1)], 1)

    @classmethod
    def at_u(cls, u, z):
        """Point on the smooth form at arc length u from the middle."""
        x, f, s = cls.arc(z)
        return np.stack([[np.interp(a, si, xi), np.interp(a, si, fi), zz] for a, si, xi, fi, zz in zip(u, s, x, f, z)])

    @classmethod
    def u_of_x(cls, x, z):
        xs, _, s = cls.arc(z)
        return np.array([np.interp(a, xi[:181], si[:181]) for a, xi, si in zip(np.atleast_1d(x), xs, s)])

    @classmethod
    def u_of_phi(cls, deg, z):
        _, _, s = cls.arc(z)
        return np.array([np.interp(a, np.degrees(cls.PHI), si) for a, si in zip(np.broadcast_to(deg, np.shape(z)), s)])

    @classmethod
    def depth(cls, x, z):
        w, f0, c, n = cls.W(z), cls.F(z), cls.C(z), cls.N(z)
        k = np.clip(np.abs(x) / w, 0, 1)
        return c + (f0 - c) * (1 - k ** n) ** (1 / n)


NOSE = curve([(-60, 0), (-41, 0), (-38.5, .6), (-36.5, 3.2), (-34.5, 7.6), (-32, 11.2), (-30, 11.9), (-27.5, 10.6), (-22, 6.9), (-14, 3.2), (-5, .8), (4, -.5), (14, 0), (60, 0)])
NOSE_W = curve([(-45, 7), (-35, 6.8), (-30, 6.), (-22, 5.2), (-10, 5.), (10, 7)])
EYE_X, EYE_DZ = 42.5, 0.


def features(x, z):
    """What lies on the smooth form: nose, socket, lips, cheek."""
    x = np.abs(x)
    d = NOSE(z) * np.exp(-(x / NOSE_W(z)) ** 1.7)
    d -= 3.4 * np.exp(-((x - 41) / 25) ** 4 - ((z - 1) / 17) ** 4)
    d -= 1.4 * gauss(x - 10, 7) * gauss(z - 6, 12)                       # inner corner beside the bridge
    d += 1.5 * gauss(x - 40, 20) * gauss(z + 30, 15)                     # cheek
    d += 1.9 * gauss(x, 13) * gauss(z + 52.6, 3.2) + 1.9 * gauss(x, 11) * gauss(z + 61.5, 3.6)
    d -= 1.3 * gauss(x, 14) * gauss(z + 69, 5)
    d += 1.2 * gauss(x, 12) * gauss(z + 90, 9)
    return d


def skin(x, z, lift=0.):
    """Point on the finished face above the front-view position (x, z), pushed out by `lift`."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    f = Form.depth(x, z) + features(x, z)
    p = np.stack([x, f, z], -1)
    return p + head_normal(p) * np.asarray(lift, float)[..., None] if np.any(lift) else p


def head_normal(p):
    """Wanted light normal (x, f, z): an egg, no nose, no sockets. Gives one clean terminator."""
    q = np.stack([p[..., 0] / 84 ** 2, (p[..., 1] + 14) / 104 ** 2, (p[..., 2] - 8) / 150 ** 2], -1)
    return unit(q)


# ------------------------------------------------------------------ expressions: numbers the build reads
REST = dict(blink=0., smile=.18, open=0., wide=0., pucker=0., brow_in=.3, brow_out=.6, squint=.12, lid_up=-.6)
MORPHS = {
    "blink": dict(blink=1.),
    "smile": dict(smile=1., squint=.55, brow_out=1.),
    "angry": dict(brow_in=-6.5, brow_out=1.5, squint=.3, smile=-.9, lid_up=-2.4),
    "surprised": dict(brow_in=5., brow_out=5., lid_up=2.6, open=12., wide=-3.),
    "sad": dict(brow_in=4.5, brow_out=-4.5, lid_up=-1.6, smile=-1.8, squint=.25),
    "mouth_open": dict(open=15., wide=-1.5),
    "mouth_a": dict(open=17., wide=-1.), "mouth_i": dict(open=7., wide=6., smile=.2), "mouth_u": dict(open=6., wide=-10., pucker=4.),
    "mouth_e": dict(open=9., wide=2.5), "mouth_o": dict(open=12., wide=-7., pucker=2.),
}

UPPER = [(-22.0, -3.6), (-18.5, 1.2), (-13.0, 6.6), (-5.5, 10.0), (3.5, 11.0), (11.5, 10.2), (17.5, 7.2), (21.6, 2.4)]
LOWER = [(21.6, 2.4), (20.4, -3.0), (15.0, -8.0), (6.5, -10.8), (-2.5, -11.2), (-11.0, -9.6), (-17.5, -7.0), (-22.0, -3.6)]


UPPER, LOWER = [(1.10 * a, (1.01 if b > 2 else 1.08) * b) for a, b in UPPER], [(1.10 * a, 1.08 * b) for a, b in LOWER]


def lids(P):
    """Upper and lower lid edge in eye coordinates, 15 points each from the inner to the outer corner."""
    up = resample(spline(UPPER, 10), 15)
    lo = resample(spline(LOWER, 10), 15)[::-1].copy()
    up[:, 1] += P["lid_up"] * np.sin(np.linspace(0, np.pi, 15))
    lo[:, 1] += P["squint"] * 5.5 * np.sin(np.linspace(0, np.pi, 15)) ** .8
    if P["blink"]:
        t = np.linspace(0, 1, 15)
        line = np.stack([lerp(UPPER[0][0], UPPER[-1][0], t), -5. + 6.5 * t - 12. * np.sin(np.pi * t) ** .9], 1)
        up = lerp(up, line + A(0, .15), P["blink"])
        lo = lerp(lo, line - A(0, .15), P["blink"])
    return up, lo


def eye_ring(P, d):
    """28 points around the eye, d mm outside the lid edge; 0 = inner corner, then over the top."""
    up, lo = lids(P)
    rest_up, rest_lo = lids(REST)
    ring, rest = np.vstack([up, lo[-2:0:-1]]), np.vstack([rest_up, rest_lo[-2:0:-1]])
    out = unit(rest / A(24, 15) ** 2)
    k = np.exp(-d / 7.) if d > 0 else 1.
    return rest + out * d + (ring - rest) * k


def mouth_ring(P, d):
    """Half mouth, 15 points: middle of the upper lip, corner (7), middle of the lower lip."""
    t = np.linspace(0, 1, 8)
    half = 16.8 + P["wide"] * .5 + P["smile"] * 2.2
    x = half * np.sin(t * np.pi / 2) ** .92
    k = x / half
    lift = (3.7 + 3.0 * P["smile"]) * k ** 2.2 - .9 * np.exp(-((k - .45) / .3) ** 2) * .6
    bow = np.sqrt(np.clip(1 - k ** 2, 0, 1))
    zu = -57 + lift + P["open"] * .22 * bow + .12 * bow
    zl = -57 + lift - P["open"] * .78 * bow - .12 * bow
    up, lo = np.stack([x, zu], 1), np.stack([x, zl], 1)
    ring = np.vstack([up, lo[-2::-1]])
    if d <= 0:
        return ring
    a = np.linspace(np.pi / 2, -np.pi / 2, 15)
    big = np.stack([(17 + d * 1.05) * np.cos(a) ** .9, -56.6 + (1.5 + d) * np.sin(a) + 1.5 * np.cos(a)], 1)
    rest = mouth_ring(REST, 0)
    return big + (ring - rest) * np.exp(-d / 9.)


# ------------------------------------------------------------------ face mesh
NX, EX0, EX1 = 20, 4, 14                    # columns: total, eye hole
ROW_Z = [84, 66, 49, 34, 21]                # middle line above the eye hole
EY0, EY1 = 4, 8
MY0, MY1, MX = 17, 19, 6
MID_Z = [84, 66, 50, 36, 24, 14, 5, -4, -12.5, -19, -24.5, -29, -32.4, -35.6, -39.3, -43.5, -47.5, None, None, None, -75, -84, -92, -98.5, -102.6, -104]


def face_mesh(P):
    nr = len(MID_Z)
    nc = NX + 1
    idx = lambda i, j: j * nc + i
    uz = np.zeros((nr * nc, 2))
    fixed = np.zeros(nr * nc, bool)
    used = np.ones(nr * nc, bool)
    # start: straight rows
    jaw_z = np.concatenate([np.linspace(-104, -46, 120), np.full(30, -46.)])
    jaw_phi = np.concatenate([np.full(120, 90.), np.linspace(91, 124, 30)])
    ju = Form.u_of_phi(jaw_phi, jaw_z)
    jp = Form.at_u(ju, jaw_z)
    js = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(jp, axis=0), axis=1))])
    # the chin needs short edges, the cheek long ones
    q = np.linspace(0, 1, nc) ** 1.12 * js[-1]
    low = np.stack([np.interp(q, js, ju), np.interp(q, js, jaw_z)], 1)
    low[0] = (0, -104)
    ub = Form.u_of_phi(124., np.full(nr, 0.) + np.linspace(84, -46, nr))
    mid = np.array([0 if z is None else z for z in MID_Z], float)
    for j in range(nr):
        t = j / (nr - 1)
        for i in range(nc):
            s = i / (nc - 1)
            a, b = np.array([0, mid[j]]), np.array([ub[j], lerp(84, -46, t)])
            top, bot = np.array([ub[0] * s, 84]), low[i]
            uz[idx(i, j)] = (1 - s) * a + s * b + (1 - t) * top + t * bot - ((1 - s) * (1 - t) * np.array([0, 84]) + s * (1 - t) * np.array([ub[0], 84])
                                                                              + (1 - s) * t * np.array([0, -104]) + s * t * low[-1])
            fixed[idx(i, j)] = i in (0, nc - 1) or j in (0, nr - 1)

    def hole(i, j):
        return (EX0 <= i < EX1 and EY0 <= j < EY1) or (i < MX and MY0 <= j < MY1)
    # hole borders in ring order
    eb = [idx(EX0, EY0 + 2), idx(EX0, EY0 + 1)] + [idx(i, EY0) for i in range(EX0, EX1 + 1)] + [idx(EX1, j) for j in range(EY0 + 1, EY1)] \
        + [idx(i, EY1) for i in range(EX1, EX0 - 1, -1)] + [idx(EX0, EY0 + 3)]
    mb = [idx(i, MY0) for i in range(MX + 1)] + [idx(MX, MY0 + 1)] + [idx(i, MY1) for i in range(MX, -1, -1)]
    assert len(eb) == 28 and len(mb) == 15
    er, mr = eye_ring(REST, 8.5) + A(EYE_X, EYE_DZ), mouth_ring(REST, 9.)
    for ids, ring in ((eb, er), (mb, mr)):
        uz[ids] = np.stack([Form.u_of_x(ring[:, 0], ring[:, 1]), ring[:, 1]], 1)
        fixed[ids] = True
    for i in range(EX0 + 1, EX1):
        for j in range(EY0 + 1, EY1):
            used[idx(i, j)] = False
    for i in range(MX):
        used[idx(i, MY0 + 1)] = False
    fixed |= ~used
    faces = [q[::-1] for q in grid_faces(nc, nr, skip=hole)]
    uz = np.c_[uz, np.zeros(len(uz))]
    uz = relax(uz, faces, fixed, 400, .6)[:, :2]
    p = Form.at_u(uz[:, 0], uz[:, 1])
    front = Form.u_of_phi(88., uz[:, 1]) > uz[:, 0]
    k = np.where(front, 1., 0.)
    p[:, 1] += features(p[:, 0], p[:, 2]) * k
    # expressions pull the grid along with the rings
    for ids, ring, c in ((eb, eye_ring(P, 8.5) + A(EYE_X, EYE_DZ), A(EYE_X, 0)), (mb, mouth_ring(P, 9.), A(0, -57))):
        d = np.c_[ring - np.stack([p[ids][:, 0], p[ids][:, 2]], 1)]
        if np.abs(d).max() > 1e-6:
            for m in np.nonzero(used)[0]:
                r = np.hypot(p[ids][:, 0] - p[m, 0], p[ids][:, 2] - p[m, 2])
                w = np.exp(-(r / 9) ** 2)
                if w.max() > .02:
                    g = (d * w[:, None]).sum(0) / w.sum() * w.max()
                    if m in ids:
                        g = d[ids.index(m)]
                    p[m, 0] += g[0] * (p[m, 0] > 1e-6)
                    p[m, 2] += g[1]
    verts = [p]
    n = len(p)
    col = np.array([rgb(SKIN)] * n)
    loops = []

    def ring_band(outer, rings, close, cols):
        """Quads from a border list through further rings; returns the faces."""
        nonlocal n
        out, prev = [], list(outer)
        for r, c in zip(rings, cols):
            ids = list(range(n, n + len(r)))
            verts.append(r)
            loops.append(ids)
            n += len(r)
            col_all.append(np.broadcast_to(c, (len(r), 3)))
            m = len(ids)
            for a in range(m if close else m - 1):
                b = (a + 1) % m
                out.append((prev[a], ids[a], ids[b], prev[b]))
            prev = ids
        return out
    col_all = [col]
    c3 = A(EYE_X, EYE_DZ)

    def er3(d, back=0., grow=0.):
        r = eye_ring(P, d)
        r = r + unit(r / A(24, 15) ** 2) * grow + c3
        q = skin(r[:, 0], r[:, 1])
        q[:, 1] -= back
        return q
    warm = mix(SKIN, SKIN_WARM, .55)
    faces += ring_band(eb, [er3(5.2), er3(2.3), er3(0), er3(0, 1.6, .2), er3(0, 7.5, 1.5)], True,
                       [rgb(SKIN), mix(SKIN, SKIN_WARM, .15), warm, rgb("#9a7f92"), rgb("#80667c")])
    self_lid = loops[2]

    def mr3(d, back=0., out=0.):
        r = mouth_ring(P, d)
        q = skin(r[:, 0], r[:, 1])
        q[:, 1] += out + P["pucker"] * np.exp(-d / 8.) * np.exp(-(r[:, 0] / 14) ** 2) - back
        return q
    lip = mix(SKIN, LIP, .38)
    inner = mr3(0, 3.5)
    inner[:, 2] += np.where(np.arange(15) < 7, .8, -.8) * (np.arange(15) != 7)
    faces += ring_band(mb, [mr3(5.2), mr3(2.2), mr3(0), inner], False, [rgb(SKIN), mix(SKIN, lip, .55), lip, rgb("#8c3a36")])
    lip_ids = loops[7]
    v = np.concatenate(verts)
    cols = np.concatenate(col_all).copy()
    # blush on the cheek
    bl = .55 * np.exp(-((v[:, 0] - 47) / 18) ** 2 - ((v[:, 2] + 26) / 11) ** 2)
    tip = .32 * np.exp(-(v[:, 0] / 7) ** 2 - ((v[:, 2] + 33) / 5.5) ** 2)
    cols += (rgb(SKIN_WARM) - cols) * np.clip(bl + tip, 0, 1)[:, None]
    keep = np.zeros(len(v), bool)
    for q in faces:
        keep[list(q)] = True
    new = np.cumsum(keep) - 1
    faces = [tuple(int(new[i]) for i in q) for q in faces]
    half = np.full(len(v), -1)                       # -1 upper, +1 lower part of the mouth rings, 0 elsewhere
    half[:] = 0
    for ids in loops[5:]:
        for k_, i in enumerate(ids):
            half[i] = -1 if k_ < 7 else (1 if k_ > 7 else 0)
    for k_, i in enumerate(mb):
        half[i] = -1 if k_ < 7 else (1 if k_ > 7 else 0)
    jaw_row = [int(new[idx(i, nr - 1)]) for i in range(nc)]
    return v[keep], faces, cols[keep], half[keep], jaw_row


def jaw_weight(v, half):
    x, z = np.abs(v[:, 0]), v[:, 2]
    w = sstep(-52, -66, z) * (1 - sstep(30, 66, x))
    w = np.where(half < 0, 0, w)
    near = np.exp(-((x / 26) ** 4))
    return np.where(half > 0, np.maximum(w, near), np.where(z > -57, w * (1 - near), w))


def face_code(p):
    """Head-space normal for the shader: x left hand, y up, z front."""
    n = head_normal(p)
    return np.stack([n[:, 0], n[:, 2], n[:, 1]], 1)


def light_normal(p):
    n = head_normal(p)
    return np.stack([n[:, 0], -n[:, 1], n[:, 2]], 1)


# ------------------------------------------------------------------ everything
def eye_axes():
    yaw = np.radians(21)
    n = A(np.sin(yaw), np.cos(yaw), .0)
    return n, A(np.cos(yaw), -np.sin(yaw), 0), A(0, 0, 1.)


EYE_R = 46.
_up, _lo = lids(REST)
_ring = np.vstack([_up, _lo]) + A(EYE_X, 0)
_edge = skin(_ring[:, 0], _ring[:, 1])
_n, _s, _t = eye_axes()
_front = skin(A(EYE_X), A(0.))[0]
# the iris sphere touches the lid edge from behind with 1.3 mm of air
_gap = min(((q - _front) @ _n) - (np.sqrt(EYE_R ** 2 - min((q - _front) @ _s, 14, key=abs) ** 2 - min((q - _front) @ _t, 13, key=abs) ** 2) - EYE_R) for q in _edge)
EYE_P = _front + _n * (_gap - 1.3)               # front of the eyeball
EYE_C = EYE_P - _n * EYE_R                       # eye bone


def on_eye(a, b, lift=0.):
    """Point on the eyeball: a towards the temple, b up (mm)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.sqrt(np.maximum(EYE_R ** 2 - a ** 2 - b ** 2, 1.)) + lift
    return EYE_C + d[..., None] * _n + a[..., None] * _s + b[..., None] * _t


def eye_pieces(rig, P, side=1):
    """White, iris, pupil and glints of her left eye (side=-1: the glints for the mirrored copy)."""
    out = []
    eye, head = rig.one("LeftEye"), rig.one("Head")
    # white: shallow dish, darker under the upper lid and in the corners
    segs, rows = 28, [0., .60, .95, 1.22]
    up, lo = lids(REST)
    ring = np.vstack([up, lo[-2:0:-1]])
    v, c = [], []
    for r in rows:
        q = ring * max(r, 1e-3)
        d = -3.6 + 1.0 * r + 3.0 * max(0., r - .9)
        p = on_eye(q[:, 0], q[:, 1], d)
        p -= np.outer((q[:, 0] ** 2) / 400 * .0, _n)
        v.append(p)
        sh = sstep(.5, 11., q[:, 1]) * .85 + .12 * sstep(13, 21, np.abs(q[:, 0]))
        c.append(mix(mix("#e6dfe2", "#9c86a6", np.clip(sh, 0, 1)), "#eab7a8", .0))
    v, c = np.concatenate(v), np.concatenate(c)
    f = grid_faces(segs, len(rows), True)
    out.append(piece(world(v), f, "toon_eye", c, head, ink=0, ao=1))
    # iris: bowl behind the cornea, colours from the picture
    IW, IH, n = 13.5, 14.6, 28
    a = 2 * np.pi * np.arange(n) / n
    rad = [(1., 0.), (.885, -.25), (.885, -.25), (.72, -1.1), (.48, -1.9), (.30, -2.3), (.30, -2.3), (.0, -2.5)]
    v, c = [], []
    for k, (r, d) in enumerate(rad):
        x, z = IW * r * np.cos(a), IH * r * np.sin(a)
        if k >= 5:                                   # pupil: upright oval, a little above the middle
            x, z = 4.9 * (r / .3) * np.cos(a), 6.0 * (r / .3) * np.sin(a) + 1.1
        v.append(on_eye(x, z, d))
        h = z / IH
        base = mix(mix("#ffd24a", "#ee8f14", sstep(-.85, .05, h)), "#5e200c", sstep(-.02, .58, h))
        if k in (3, 4):
            base = mix(base, "#ffae22", .30 * (1 - sstep(-.3, .3, h)))
        if k < 2:
            base = mix("#7c3410", "#2c0e0e", sstep(-.9, .2, h))
        if k >= 6:
            base = mix("#7c1d10", "#3b0c10", sstep(-.3, .4, h))
        elif k == 5:
            base = mix(base, "#8a2c0c", .45)
        c.append(base)
    v, c = np.concatenate(v), np.concatenate(c)
    f = grid_faces(n, len(rad), True)
    f = [q for q in f if not (n <= q[0] < 2 * n or 5 * n <= q[0] < 6 * n)]     # colour steps: no faces between double rings
    out.append(piece(world(v), f, "toon_eye", c, eye, ink=0, ao=1, resp=.6))
    # glints sit on the cornea: same side in both eyes, because the light does not mirror
    def blob(cx, cz, rx, rz, tilt, m=12, sq=2.6):
        t = 2 * np.pi * np.arange(m) / m
        x = rx * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / sq)
        z = rz * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / sq)
        k = np.radians(tilt)
        x, z = x * np.cos(k) - z * np.sin(k) + cx, x * np.sin(k) + z * np.cos(k) + cz
        q = on_eye(x, z, .55)
        return piece(world(q), [tuple(range(m))], "toon_eye", "#ffffff", eye, ink=0, ao=1, resp=1.)
    out.append(blob(-5.7 * side, 6.0, 4.3, 3.2, -12 * side))
    out.append(blob(5.6 * side, -7.0, 1.9, 1.7, 0, 8, 2))
    return out


def ribbon(x, z, lift, mat, col, w, rig):
    pass


def band(lo, hi, lift_lo, lift_hi, mid=None):
    """Mesh between two front-view curves on the face; optional raised middle row."""
    n = len(lo)
    rows = [skin(lo[:, 0], lo[:, 1], np.broadcast_to(lift_lo, (n,)))]
    if mid is not None:
        m = (lo + hi) / 2
        rows.append(skin(m[:, 0], m[:, 1], np.broadcast_to(mid, (n,))))
    rows.append(skin(hi[:, 0], hi[:, 1], np.broadcast_to(lift_hi, (n,))))
    return np.concatenate(rows), grid_faces(n, len(rows))


def lash_pieces(rig, P):
    head = rig.one("Head")
    out = []
    up, lo = lids(P)
    c = A(EYE_X, EYE_DZ)
    U = resample(up, 22)
    t = np.linspace(0, 1, 22)
    nrm = unit(np.stack([-np.gradient(U[:, 1]), np.gradient(U[:, 0])], 1))
    nrm = unit(nrm + A(0, .8))
    th = curve([(0, 1.0), (.08, 2.7), (.3, 5.9), (.55, 7.9), (.8, 8.5), (.93, 7.0), (1, 4.2)])(t)
    a = U - nrm * .35
    b = U + nrm * th[:, None] * (1 - .35 * P["blink"]) + A(1, 0) * (2.2 * t ** 3)[:, None]
    v, f = band(a + c, b + c, 1.5, .5, 1.5)
    col = np.concatenate([mix(INK, "#4a2018", .35 * (1 - np.abs(2 * t - 1))), np.array([rgb(INK)] * 22), np.array([rgb(INK)] * 22)])
    out.append(piece(world(v), f, "toon_eye", col, head, ink=0, ao=1))
    # flicks at the outer corner: three points, the longest lowest
    def flick(root, root2, tip, lift=1.2):
        m = 5
        s = np.linspace(0, 1, m)
        mid_ = (np.array(root) + np.array(root2)) / 2
        bend = A(.0, 1.2) * P.get("_flick", 1)
        pa = [lerp(np.array(root), np.array(tip), x) + bend * np.sin(np.pi * x) * .6 for x in s]
        pb = [lerp(np.array(root2), np.array(tip), x) + bend * np.sin(np.pi * x) * .2 for x in s]
        v, f = band(np.array(pb) + c, np.array(pa) + c, lift, lift)
        return piece(world(v), f, "toon_eye", INK, head, ink=0, ao=1)
    e, k = b[-1], U[-1]
    dn = A(0, -3.5 * P["blink"])
    out.append(flick(b[-2], k + A(-.3, -.8), k + A(10.4, 4.4) + dn))
    out.append(flick(b[-5], b[-2], b[-3] + A(7.6, 5.8) + dn))
    out.append(flick(b[-8], b[-6], b[-7] + A(4.8, 4.8) + dn * .6))
    # lower lash: thin line on the outer half with two short hairs
    L = resample(lo, 22)[9:]
    s = np.linspace(0, 1, len(L))
    h = curve([(0, .12), (.5, .55), (1, 1.1)])(s)
    v, f = band(L + c - np.c_[0 * h, h], L + c + np.c_[0 * h, h * .2 + .1], .5, .6)
    out.append(piece(world(v), f, "toon_eye", mix(SKIN_WARM, INK, np.tile(.55 + .4 * s, 2)), head, ink=0, ao=1))
    for q, tip in ((9, (2.0, -2.9)), (7, (1.1, -2.7))):
        r = L[q]
        out.append(flick(r + A(.7, 0), r + A(-.7, 0), r + A(*tip), .6))
    # crease above the lash
    K = resample(up, 18)[2:15]
    s = np.linspace(0, 1, len(K))
    K = K + np.stack([0 * s + 1.2 * s, curve([(0, 3.2), (.4, 7.3), (.8, 8.3), (1, 7.2)])(s) * (1 - .25 * P["blink"]) + 2.5 * P["blink"] * np.sin(np.pi * s)], 1)
    h = .42 * np.sin(np.pi * np.clip(s * .9 + .08, 0, 1)) ** .7
    v, f = band(K + c - np.c_[0 * h, h], K + c + np.c_[0 * h, h], .35, .35)
    out.append(piece(world(v), f, "toon_eye", mix(SKIN_WARM, "#5d2a22", .8), head, ink=0, ao=1))
    # brow: confident, low at the nose, full in the middle, thin outside
    s = np.linspace(0, 1, 12)
    bz = curve([(0, 22.2), (.3, 25.4), (.62, 27.9), (.82, 27.7), (1, 24.8)])(s)
    bx = lerp(11.5, 64, s)
    bz = bz + P["brow_in"] * (1 - s) ** 1.3 + P["brow_out"] * s ** .8
    h = curve([(0, .9), (.1, 1.75), (.45, 1.65), (.75, 1.05), (1, .12)])(s)
    v, f = band(np.stack([bx, bz - h], 1), np.stack([bx - .8 * (1 - s), bz + h], 1), .5, .5, 1.1)
    out.append(piece(world(v), f, "toon_eye", "#1b182e", head, ink=0, ao=1))
    return out


def brow_on_hair(rig, P):
    """The brows again, laid just in front of the fringe so that they read through the hair as in the picture."""
    import kite_hair
    Head = kite_hair.Hair
    head = rig.one("Head")
    s = np.linspace(0, 1, 12)
    bz = curve([(0, 22.2), (.3, 25.4), (.62, 27.9), (.82, 27.7), (1, 24.8)])(s)
    bx = lerp(11.5, 64, s)
    bz = bz + P["brow_in"] * (1 - s) ** 1.3 + P["brow_out"] * s ** .8
    h = curve([(0, .9), (.1, 1.75), (.45, 1.65), (.75, 1.05), (1, .12)])(s)
    az = np.linspace(-80, 80, 321)

    def front(x, z):
        q = Head.at(az, np.full_like(az, z), 0)
        f_hair = np.interp(x, q[:, 0], q[:, 1])
        return max(Form.depth(x, z) + features(np.array([x]), np.array([z]))[0] + 2.5, f_hair + 13.5)
    rows = []
    h = h * .62
    for off, k in ((-1., 0.5), (0., 1.1), (1., 0.5)):
        xx = bx - .8 * (1 - s) * (off < 0) + 0 * s
        zz = bz + h * off
        yy = np.array([front(x_, z_) for x_, z_ in zip(xx, zz)])
        rows.append(np.stack([xx, yy, zz], 1))
    v = np.concatenate(rows)
    f = grid_faces(12, 3)
    fn = face_normals(v, f)
    if fn[0][1] > 0:
        f = [q[::-1] for q in f]
    return [piece(world(v), f, "toon_eye", "#232346", head, ink=0, ao=1)]


def mouth_line(rig, P):
    """Drawn line on the edge of the upper lip, over the full width."""
    r = mouth_ring(P, 0)
    rest = r[:8]
    x = np.concatenate([-rest[::-1][:-1, 0], rest[:, 0]])
    z = np.concatenate([rest[::-1][:-1, 1], rest[:, 1]])
    Q = resample(np.stack([x, z], 1), 21)
    s = np.abs(np.linspace(-1, 1, 21))
    h = curve([(0, .34), (.5, .46), (.85, .68), (1, .15)])(s)
    Q[:, 1] += .5 * (s > .99)
    lo, hi = Q - np.c_[0 * h, h * 1.15], Q + np.c_[0 * h, h * .85]
    v, f = band(lo, hi, .45, .45)
    v[:, 1] += P["pucker"] * np.exp(-(v[:, 0] / 14) ** 2)
    return [piece(world(v), f, "toon_eye", mix("#8a3a30", "#571d1c", np.tile(s, 2) * .6), rig.one("Head"), ink=0, ao=1)]


def mouth_inside(rig, P):
    """Bag, two rows of teeth, tongue. Hidden while the lips are closed."""
    out = []
    head, jaw = rig.one("Head"), rig.one("Jaw")
    # bag: half ellipsoid open to the front
    n, m = 12, 5
    v = []
    for j in range(m):
        t = np.pi / 2 * j / (m - 1)
        a = 2 * np.pi * np.arange(n) / n
        r = np.cos(t)
        v.append(np.stack([19 * max(r, .05) * np.cos(a), 80 - 30 * np.sin(t) + 0 * a, -57 + 11 * max(r, .05) * np.sin(a)], 1))
    v = np.concatenate(v)
    v[:n, 1] -= np.abs(v[:n, 0]) * .25
    w = lerp(head, jaw, sstep(-55, -59, v[:, 2])[:, None])
    out.append(piece(world(v), grid_faces(n, m, True), "toon_eye", mix("#7d2a2c", "#3a0f16", np.repeat(np.linspace(0, 1, m), n)), w, ink=0, ao=1))
    drop = P["open"] * .78
    for s, bone, z0, z1 in ((1, head, -52.5, -58.8), (-1, jaw, -61.5 - drop, -65 - drop)):
        a = np.linspace(-1, 1, 9)
        x = 15.5 * np.sin(a * 1.25) / np.sin(1.25)
        f0 = 80.5 - 9 * a ** 2
        v = np.concatenate([np.stack([x, f0, 0 * a + z0], 1), np.stack([x * .97, f0 - .6, 0 * a + z1], 1)])
        out.append(piece(world(v), [q[::-1] for q in grid_faces(9, 2)] if s > 0 else [q[::-1] for q in grid_faces(9, 2)], "toon_eye", "#fbf4ee", bone, ink=0, ao=1))
    a = 2 * np.pi * np.arange(8) / 8
    v = np.concatenate([np.stack([9.5 * k * np.cos(a), 66 + 11 * k * np.sin(a), 0 * a - 62.5 - .62 * drop - 2.5 * (1 - h)], 1) for k, h in ((1, 0), (.7, 1), (.05, 1.1))])
    out.append(piece(world(v), grid_faces(8, 3, True), "toon_eye", "#e0766f", jaw, ink=0, ao=1))
    return out


def neck(rig, jaw_pts):
    """From the jaw line inwards and down into the collar. jaw_pts: (n, 3) local, middle of the chin to behind the ear."""
    n = len(jaw_pts)
    a = np.radians(np.linspace(0, 180, n))
    rings, cols = [jaw_pts], []
    back = jaw_pts.copy()

    def ring(z, rx, rf, rb, cf):
        k = np.cos(a)
        return np.stack([rx * np.sin(a), cf + np.where(k > 0, rf, rb) * k, np.broadcast_to(z, a.shape) + 0 * a], 1)
    top = ring(-92 + 42 * sstep(20, 130, np.degrees(a)), 45, 43, 47, -14)
    rings.append(lerp(jaw_pts, top, .38) + np.stack([0 * a, 0 * a, 3.2 * np.cos(a / 2) ** 2], 1))
    rings.append(lerp(jaw_pts, top, .74) + np.stack([0 * a, 0 * a, 2.0 * np.cos(a / 2) ** 2], 1))
    rings.append(top)
    rings.append(ring(-112 + 24 * sstep(20, 130, np.degrees(a)), 44.5, 43, 46, -18))
    rings.append(ring(-130., 44, 42.5, 45, -19))
    rings.append(ring(-160., 48, 44, 47, -22))
    v = np.concatenate(rings)
    f = [q[::-1] for q in grid_faces(n, len(rings))]
    k = np.repeat(np.arange(len(rings)), n)
    wn = sstep(0, 1, np.clip((k - .5) / 4.5, 0, 1))
    jw = np.where(k == 0, 1, np.where(k == 1, .7, np.where(k == 2, .35, 0))) * jaw_weight(v, np.zeros(len(v)))
    w = rig.mixw([("Jaw", jw), ("Head", (1 - jw) * (1 - wn)), ("Neck", (1 - jw) * wn * (1 - sstep(-128, -160, v[:, 2]) * .6)),
                  ("UpperChest", (1 - jw) * wn * sstep(-128, -160, v[:, 2]) * .6)])
    col = mix(SKIN, SKIN_WARM, .10 + .0 * v[:, 2])
    return piece(world(v), f, "toon_skin", col, w, ink=.8, smooth=180)


def ear(rig):
    """Shell with rim and lobe; mostly under the hair."""
    o = spline([(0, -33), (8, -25), (11, -8), (13, 8), (6, 18), (-6, 19), (-12, 9), (-11, -8), (-7, -24), (0, -33)], 2)[:-1]
    o = o * A(1., 1.)
    n = len(o)
    c = A(-1, -4)
    rows = []
    for k, d in ((.72, 0), (1., 6), (1.02, 10), (.84, 10.5), (.66, 6.5), (.3, 5.5)):
        q = c + (o - c) * k
        rows.append(np.stack([78.5 + d + .22 * -q[:, 0], -9 - q[:, 0], q[:, 1] + 1], 1))
    v = np.concatenate(rows)
    f = [q for q in grid_faces(n, len(rows), True)] + [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    k = np.repeat([0, 0, .1, .1, .5, .7], n)
    p = piece(world(v), f, "toon_skin", mix(SKIN, SKIN_WARM, k), rig.one("Head"), ink=.5)
    fn = face_normals(p["v"], p["f"])
    if (fn[:n] @ A(0, 0, 1)).sum() > 1e9:
        pass
    return p


def build(rig, P=REST):
    """All pieces in a fixed order; the same order for every expression."""
    v, f, col, half, jaw = face_mesh(P)
    w = jaw_weight(v, half)
    W = rig.mixw([("Jaw", w), ("Head", 1 - w)])
    uv = np.stack([v[:, 0] / 1000, v[:, 2] / 1000], 1)
    seen = sstep(-70, -20, v[:, 1] - 20) * 0 + 1
    p = piece(world(v), f, "toon_skin", col, W, ink=np.where(half != 0, .0, .9) * seen, uv=uv, ao=1, nrm=light_normal(v), nk=1, face=face_code(v))
    # no ink hull inside the eye and mouth rings: it would show as dirt in the openings
    r = np.hypot((v[:, 0] - EYE_X) / 24, v[:, 2] / 16)
    p["ink"] = p["ink"] * sstep(1.25, 1.8, r) * sstep(.9, 1.6, np.hypot(v[:, 0] / 20, (v[:, 2] + 57) / 7))
    q = mirror(p, rig)
    q["face"] = q["face"] * A(-1, 1, 1)
    q["uv"][:, 0] *= -1                       # face coordinates: her right side is negative
    fa = join(p, q)
    fa["face"] = np.concatenate([p["face"], q["face"]])
    fa = weld_face(fa)
    out = [fa]
    nk = both(neck(rig, v[jaw]), rig, seam=True)
    out += [nk, both(ear(rig), rig)]
    eyes = eye_pieces(rig, P, 1)
    other = [mirror(e, rig) for e in eye_pieces(rig, P, -1)]
    out += eyes + other
    for e in lash_pieces(rig, P):
        out.append(both(e, rig))
    for e in brow_on_hair(rig, P):
        out.append(both(e, rig))
    out += mouth_line(rig, P) + mouth_inside(rig, P)
    return out


def weld_face(p):
    from charkit import weld
    fc = p["face"]
    key = np.round(p["v"] / 1e-5).astype(np.int64)
    _, first = np.unique(key, axis=0, return_index=True)
    keep = np.sort(first)
    q = weld(p)
    q["face"] = fc[keep]
    assert len(q["face"]) == len(q["v"])
    return q


def morphs(rig, base):
    """key -> list of vertex offsets per piece (None where nothing moves)."""
    out = {}

    def diff(ps, side=0):
        r = []
        for a, b in zip(base, ps):
            assert len(a["v"]) == len(b["v"]), "expression changed the topology"
            d = b["v"] - a["v"]
            if side:
                d = d * sstep(-.004, .004, a["v"][:, 0] * side)[:, None]
            r.append(d if np.abs(d).max() > 1e-6 else None)
        return r
    for k, change in MORPHS.items():
        ps = build(rig, {**REST, **change})
        if k == "blink":
            out["blink_l"], out["blink_r"] = diff(ps, 1), diff(ps, -1)
            out["blink"] = diff(ps)
        else:
            out[k] = diff(ps)
    return out


EYE_BONE = world(EYE_C)[0]
EYE_TIP = world(EYE_P)[0]
