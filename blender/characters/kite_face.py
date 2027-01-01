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

SKIN, SKIN_WARM, LIP = "#fbd2bd", "#ee9d8a", "#d4746c"
INK = "#21120f"

# How the face is drawn. npc_face.Head sets the same numbers for every other person (see npc_face.Face).
STYLE = dict(
    iris=("#ffd65c", "#f2991c", "#742c0e", "#5a2410"),      # light below, middle, dark under the lid, rim
    pupil=("#7e2612", "#3a0f0c"), iris_w=12.8, iris_h=14.3, iris_z=1.2, pupil_w=3.5, pupil_h=4.6,
    toe=.8,                                                # mm both irises turn towards the nose: the eyes meet at the viewer
    white=("#f8efec", "#c2a9b8"),                           # eyeball, its shade below the lid
    lash=curve([(0, .5), (.12, 1.8), (.35, 3.9), (.6, 5.0), (.82, 4.7), (1, 2.6)]), wing=.75, tips=2, rise=.15,                             # rise: how steeply the outer tip goes up
    lash_col="#21120f", lash_soft="#6b3526", lower=.42,     # colour, colour of the thin ends, half width of the lower line
    crease=(3.7, .42), crease_col="#a3573f",                # gap above the lash, half width
    brow=(10.5, 61.5, 21.0, curve([(0, 1.6), (.3, 5.0), (.6, 6.8), (.8, 5.2), (1, .4)]), curve([(0, .75), (.12, 1.35), (.4, 1.5), (.75, .95), (1, .10)])), brow_col="#3a2230",
    brow_pull=.022,                                         # m: the shader draws the brow this much nearer, so it reads through a fringe
    mouth=(.30, .56), mouth_col=("#b4664f", "#74301f"), lower_lip=.20,
    ear_top=1., ear_out=.20,                                            # how far the ears stand off; hers lie flat below the ear cups
    fringe=(16, 44, .34),                                   # drawn shade of the hair on the forehead: from, to (mm), strength
)


CHIN_UP = 4.              # mm: Kite's chin sits higher than the form below says; 0 for everybody else (npc_face: chin_len)


def world(p):
    p = np.array(np.atleast_2d(p), float)
    z = p[:, 2]
    p[:, 2] = z + CHIN_UP * sstep(-58, -104, z) * sstep(-165, -125, z)
    return np.stack([p[:, 0], -p[:, 1], p[:, 2]], 1) * (SCALE / 1000) + A(0, HEAD_Y, EYE_Z)


class Form:
    """Smooth head form: horizontal sections with front depth F, half width W, side point C, exponent N."""
    F = curve([(-104, 62), (-102.5, 69), (-98, 76), (-90, 80.6), (-78, 81.8), (-66, 82.4), (-52, 83.4), (-38, 84.2), (-22, 84.6), (-6, 84.8), (6, 85.6), (20, 88.6), (35, 90.6),
               (62, 86.5), (90, 76), (115, 60), (133, 38), (143, 14), (146, -8)])
    W = curve([(-105, 3.8), (-102, 9.2), (-98, 15.6), (-92, 23.8), (-84, 33.4), (-74, 43.8), (-62, 53.6), (-50, 62), (-36, 69.6), (-20, 75.2), (0, 79.2), (20, 81.8),
               (45, 82.5), (75, 78.8), (100, 70.8), (122, 57), (138, 35), (146, 2)])
    C = curve([(-104, 60), (-98, 53), (-92, 46), (-84, 36.5), (-74, 26), (-62, 14.5), (-50, 6), (-36, 0), (-20, -3.5), (0, -5.5), (146, -8)])
    N = curve([(-104, 2.), (-85, 2.02), (-60, 2.08), (-30, 2.22), (0, 2.34), (30, 2.36), (70, 2.25), (146, 2.)])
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


# Two families of eyes and nose. "level" is the normal case (Kite, most people): corners almost level, open lid, clear fold, a bridge
# between the eyes. "almond" is for East Asian people (the marshaller): rising corners, low fold, flat root of the nose.
NOSE = curve([(-60, 0), (-38, 0), (-35.5, 1.2), (-33.5, 4.8), (-31.7, 10.0), (-29.7, 14.4), (-27.7, 15.6), (-25.1, 14.7), (-20.6, 12.2), (-14, 9.6), (-7, 7.8), (0, 6.4), (8, 4.6), (16, 2.2), (26, 0), (60, 0)])
NOSE_W = curve([(-45, 7), (-33.5, 6.3), (-27.5, 5.5), (-20, 4.6), (-9, 4.4), (0, 4.6), (10, 6), (24, 9)])
DEEP = dict(socket=3.4, corner=2.2, cheek=3.0, bridge=.62)   # mm: eye socket, dip beside the bridge, round cheek; painted shade beside the bridge
EYE_X, EYE_DZ = 42.5, 0.


def features(x, z):
    """What lies on the smooth form: nose, socket, cheek, lips, chin."""
    x = np.abs(x)
    d = NOSE(z) * np.exp(-(x / NOSE_W(z)) ** 1.7)
    d = d - DEEP["socket"] * np.exp(-((x - 41) / 25) ** 4 - ((z - 1) / 17) ** 4)
    d -= DEEP["corner"] * gauss(x - 10, 7) * gauss(z - 6, 12)                       # inner corner beside the bridge
    d -= 5.0 * gauss(x - 66, 15) * gauss(z - 5, 15)                      # dip behind the outer corner: the far contour bends in at the eye
    d += DEEP["cheek"] * gauss(x - 55, 21) * gauss(z + 29, 16)                     # round cheek
    d += 1.6 * gauss(x - 36, 17) * gauss(z + 62, 16)                     # soft flesh beside the mouth, no hollow
    d += 2.1 * gauss(x, 12) * gauss(z + 52.2, 3.4) + 1.9 * gauss(x, 10.5) * gauss(z + 61.6, 3.6) - .7 * gauss(x, 12) * gauss(z + 57, 1.8)
    d -= 1.6 * gauss(x, 14) * gauss(z + 70, 5.5)
    d += 2.0 * gauss(x, 13) * gauss(z + 89, 9)
    return d


def over_eye(x, z, f):
    """Lids slide over the eyeball and its glints: nothing shines through a closed eye."""
    c = globals().get("EYE_C")
    if c is None:
        return f
    d = (EYE_R + 1.05) ** 2 - (np.abs(x) - c[0]) ** 2 - (z - c[2]) ** 2
    k = sstep(25, 20, np.abs(np.abs(x) - EYE_X)) * sstep(15.5, 11.5, np.abs(z))
    return np.where(k > 0, lerp(f, np.maximum(f, c[1] + np.sqrt(np.maximum(d, 1.))), k), f)


def skin(x, z, lift=0.):
    """Point on the finished face above the front-view position (x, z), pushed out by `lift`."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    f = over_eye(x, z, Form.depth(x, z) + features(x, z))
    p = np.stack([x, f, z], -1)
    return p + head_normal(p) * np.asarray(lift, float)[..., None] if np.any(lift) else p


def head_normal(p):
    """Wanted light normal (x, f, z): an egg, no nose, no sockets. Gives one clean terminator."""
    q = np.stack([p[..., 0] / 84 ** 2, (p[..., 1] + 14) / 104 ** 2, (p[..., 2] - 8) / 150 ** 2], -1)
    return unit(q)


# ------------------------------------------------------------------ expressions: numbers the build reads
REST = dict(blink=0., smile=.34, open=0., wide=0., pucker=0., brow_in=.2, brow_out=.5, squint=.10, lid_up=-.5, lid_in=0., lid_out=0., iris=1.)
REST_R = {**REST, "smile": .12}                  # her right corner of the mouth stays lower: a confident half smile
MORPHS = {
    "blink": dict(blink=1.),
    "smile": dict(smile=1.45, wide=5., squint=.85, lid_up=-1.3, brow_out=2.2, brow_in=2.),
    "angry": dict(brow_in=-6.8, brow_out=2.4, squint=.42, smile=-.95, wide=-1., lid_up=-1.3, lid_in=-3.4, iris=.94),
    "surprised": dict(brow_in=5., brow_out=5., lid_up=2.2, open=10., wide=-5., squint=-.10, iris=.86),
    "sad": dict(brow_in=6., brow_out=-4.4, lid_up=-1.2, lid_out=-3.4, smile=-1.3, wide=-3., squint=.24),
    "mouth_open": dict(open=14., wide=-1.5),
    "mouth_a": dict(open=15., wide=-1.), "mouth_i": dict(open=6., wide=6., smile=.4), "mouth_u": dict(open=5.5, wide=-11., pucker=3.5),
    "mouth_e": dict(open=8.5, wide=2.5), "mouth_o": dict(open=11., wide=-8., pucker=2.),
}

UPPER = [(-20.6, -2.6), (-18.0, 3.4), (-13.0, 8.9), (-5.6, 12.2), (2.0, 12.8), (10.6, 10.6), (17.0, 5.6), (21.6, -1.2)]
LOWER = [(21.6, -1.2), (19.6, -5.6), (14.6, -9.6), (6.8, -11.6), (-2.5, -11.4), (-11.0, -9.4), (-17.0, -6.2), (-20.6, -2.6)]
ALMOND = dict(
    UPPER = [(-21.4, -4.6), (-18.4, .4), (-13.0, 5.7), (-5.6, 9.2), (2.8, 10.4), (11.0, 9.5), (17.6, 6.6), (22.4, 2.3)],
    LOWER = [(22.4, 2.3), (20.6, -3.0), (15.2, -7.9), (6.8, -10.4), (-2.5, -10.9), (-11.2, -9.7), (-17.4, -7.5), (-21.4, -4.6)],
    NOSE=curve([(-60, 0), (-38, 0), (-35.5, .8), (-33.5, 3.6), (-31.7, 7.8), (-29.7, 11.4), (-27.7, 12.4), (-25.1, 11.3), (-20.6, 8.0), (-14, 4.6), (-7, 2.2), (0, .9), (8, .1), (16, 0), (60, 0)]),
    NOSE_W=curve([(-45, 7), (-33.5, 6.6), (-27.5, 5.9), (-20, 5.), (-9, 4.8), (10, 7)]),
    DEEP=dict(socket=2.4, corner=1.2, cheek=4.6, bridge=0.))
LASH_ALMOND = curve([(0, .5), (.12, 1.7), (.35, 3.6), (.6, 5.2), (.82, 6.1), (1, 4.6)])        # heaviest at the outer corner


def lids(P):
    """Upper and lower lid edge in eye coordinates, 15 points each from the inner to the outer corner."""
    up = resample(spline(UPPER, 10), 15)
    lo = resample(spline(LOWER, 10), 15)[::-1].copy()
    t = np.linspace(0, 1, 15)
    arch = np.sin(np.pi * t)
    up[:, 1] += P["lid_up"] * arch + P["lid_in"] * arch * (1 - t) * 1.6 + P["lid_out"] * arch * t * 1.6
    lo[:, 1] += P["squint"] * 5.5 * arch ** .8
    if P["blink"]:                                # closed: one soft line that hangs down, near the lower lid
        drop = .74 * (-min(z for _, z in LOWER)) + 1.2
        line = np.stack([lerp(UPPER[0][0], UPPER[-1][0], t), lerp(UPPER[0][1] + .6, UPPER[-1][1] - 2.6, t) - drop * arch ** .85], 1)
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
    half = 15.9 + P["wide"] * .5 + P["smile"] * 2.2
    x = half * np.sin(t * np.pi / 2) ** .92
    k = x / half
    lift = (1.9 + 4.2 * P["smile"]) * k ** 2.4 - .45 * np.exp(-((k - .5) / .3) ** 2)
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
NX, EX0, EX1 = 24, 4, 14                    # columns: total, eye hole
ROW_Z = [84, 66, 49, 34, 21]                # middle line above the eye hole
EY0, EY1 = 4, 8
MY0, MY1, MX = 17, 19, 6
MID_Z = [84, 66, 50, 36, 24, 14, 5, -4, -12.5, -18, -23, -26.8, -30, -33.2, -37.2, -42.5, -47.5, None, None, None, -75, -84, -92, -98.5, -102.6, -104]


def face_mesh(P):
    nr = len(MID_Z)
    nc = NX + 1
    idx = lambda i, j: j * nc + i
    uz = np.zeros((nr * nc, 2))
    fixed = np.zeros(nr * nc, bool)
    used = np.ones(nr * nc, bool)
    # start: straight rows
    # lower border: chin, jaw, a round angle of the jaw and up behind the ear, without a corner
    jaw = resample(spline([(90, -104), (90, -97), (90, -86), (90.5, -74), (93, -63.5), (98, -55), (105.5, -48.5), (114.5, -43.5), (124, -40)], 12) * A(.9, 1), 150) / A(.9, 1)
    jaw_z, jaw_phi = jaw[:, 1], jaw[:, 0]
    ju = Form.u_of_phi(jaw_phi, jaw_z)
    jp = Form.at_u(ju, jaw_z)
    js = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(jp, axis=0), axis=1))])
    # the chin needs short edges, the cheek long ones
    q = np.linspace(0, 1, nc) ** 1.16 * js[-1]
    low = np.stack([np.interp(q, js, ju), np.interp(q, js, jaw_z)], 1)
    low[0] = (0, -104)
    ub = Form.u_of_phi(124., np.linspace(84, -40, nr))
    mid = np.array([0 if z is None else z for z in MID_Z], float)
    for j in range(nr):
        t = j / (nr - 1)
        for i in range(nc):
            s = i / (nc - 1)
            a, b = np.array([0, mid[j]]), np.array([ub[j], lerp(84, -40, t)])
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
    nape = sstep(98, 122, np.degrees(np.arctan2(p[:, 0], p[:, 1] + 5))) * sstep(0, -34, p[:, 2])      # behind the ear the head turns in to the neck
    p[:, 0] *= 1 - .17 * nape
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
    wall = mix(STYLE["white"][0], SKIN_WARM, .35)
    faces += ring_band(eb, [er3(5.2), er3(2.3), er3(0), er3(0, .9, .1), er3(0, 3.2, 2.4)], True,
                       [rgb(SKIN), mix(SKIN, SKIN_WARM, .15), warm, wall, wall])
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
    bl = .46 * np.exp(-((v[:, 0] - 48) / 17) ** 2 - ((v[:, 2] + 26) / 9) ** 2)
    tip = .22 * np.exp(-(v[:, 0] / 7) ** 2 - ((v[:, 2] + 30.5) / 5.5) ** 2)
    z0, z1, k = STYLE["fringe"]
    fr = k * sstep(z0, z1, v[:, 2]) * (v[:, 1] > -20)
    # the light normals of the face know no nose: paint the flanks of the bridge, or it is flat from the front
    br = DEEP["bridge"] * gauss(v[:, 0] - 8.0, 3.2) * sstep(-31, -20, v[:, 2]) * sstep(17, 5, v[:, 2]) * (v[:, 1] > 0)
    cols += (rgb(SKIN_WARM) - cols) * np.clip(np.maximum(np.maximum(bl + tip, fr), br), 0, 1)[:, None]
    # a smile pushes the cheek up and forward
    sm = max(P["smile"] - .4, 0) * gauss(v[:, 0] - 43, 17) * gauss(v[:, 2] + 27, 8)
    v[:, 1] += 2.2 * sm
    v[:, 2] += 1.6 * sm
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
def eye_axes(yaw=21.):
    yaw = np.radians(yaw)
    return A(np.sin(yaw), np.cos(yaw), .0), A(np.cos(yaw), -np.sin(yaw), 0), A(0, 0, 1.)


def fit_eye():
    """Flat eyeball just behind the lids: size and turn are chosen so that the gap to the lid edge is even. Run again after the lids change."""
    global EYE_R, EYE_P, EYE_C, _n, _s, _t, EYE_BONE, EYE_TIP
    EYE_C = None
    up, lo = lids(REST)
    r = np.vstack([up, lo])
    r = r[np.abs(r[:, 0]) < 17] + A(EYE_X, 0)               # the corners are white only, the iris never gets there
    edge = skin(r[:, 0], r[:, 1])
    front = skin(A(EYE_X), A(0.))[0]
    best = None
    for yaw in np.arange(14., 34.1, 1.):
        n, s, t = eye_axes(yaw)
        q = edge - front
        for R in (38., 44., 50., 58., 68.):
            a, b = q @ s, q @ t
            gap = q @ n - (np.sqrt(R ** 2 - a ** 2 - b ** 2) - R)
            if best is None or np.ptp(gap) < best[0]:
                best = (np.ptp(gap), R, front + n * (gap.min() - 1.), n, s, t)
    _, EYE_R, EYE_P, _n, _s, _t = best
    EYE_C = EYE_P - _n * EYE_R                              # eye bone
    EYE_BONE, EYE_TIP = world(EYE_C)[0], world(EYE_P)[0]


fit_eye()


def on_eye(a, b, lift=0.):
    """Point on the eyeball: a towards the temple, b up (mm)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.sqrt(np.maximum(EYE_R ** 2 - a ** 2 - b ** 2, 1.)) + lift
    return EYE_C + d[..., None] * _n + a[..., None] * _s + b[..., None] * _t


def eye_pieces(rig, P, side=1):
    """White, iris, pupil and glints of her left eye (side=-1: the glints for the mirrored copy)."""
    S, out = STYLE, []
    eye, head = rig.one("LeftEye"), rig.one("Head")
    # white: shallow dish that comes up to the lid edge, so no wall shows from the side; soft shade of the lid on it
    up, lo = lids(REST)
    ring = np.vstack([up, lo[-2:0:-1]])
    v, c = [], []
    for r in (0., .55, .84, 1., 1.16):
        q = ring * max(r, 1e-3)
        p = on_eye(q[:, 0], q[:, 1], -2.4)
        e = skin(q[:, 0] + EYE_X, q[:, 1])                  # depth of the lids at this place
        rim = e[:, 1] - (1.0 if r <= 1 else 2.6)
        ball = on_eye(q[:, 0], q[:, 1], -.9)
        free = sstep(13.5, 18, np.abs(q[:, 0]))             # beyond the reach of the iris
        k = float(sstep(.55, 1., r))
        want = np.stack([e[:, 0], lerp(np.minimum(rim, ball[:, 1]), rim, free), q[:, 1]], 1)
        v.append(lerp(p, want, k))
        sh = sstep(1.5, 9.5, q[:, 1]) * .80 + .10 * sstep(14, 21, np.abs(q[:, 0]))
        c.append(mix(S["white"][0], S["white"][1], np.clip(sh, 0, 1)))
    out.append(piece(world(np.concatenate(v)), grid_faces(28, 5, True), "toon_eye", np.concatenate(c), head, ink=0, ao=1))
    # iris: shallow bowl, taller than wide, its top below the lid
    IW, IH, n = S["iris_w"] * P["iris"], S["iris_h"] * P["iris"], 24
    lit, base_c, dark, rim_c = S["iris"]
    a = 2 * np.pi * np.arange(n) / n
    rad = [(1., 0.), (.91, -.15), (.91, -.15), (.66, -.7), (.30, -1.1), (.30, -1.1), (.0, -1.2)]
    v, c = [], []
    for k, (r, d) in enumerate(rad):
        x, z = IW * r * np.cos(a), IH * r * np.sin(a)
        if k >= 4:                                          # pupil: small upright oval
            x, z = S["pupil_w"] * P["iris"] * (r / .3) * np.cos(a), S["pupil_h"] * P["iris"] * (r / .3) * np.sin(a) + .6
        h = z / IH
        v.append(on_eye(x - S["toe"], z + S["iris_z"], d))
        q = mix(lit, base_c, sstep(-.80, .02, h))
        q = q + (rgb(dark) - q) * sstep(-.04, .56, h)[:, None]
        if k < 2:
            q = mix(rim_c, mix(rim_c, "#1a0a0a", .6), sstep(-.6, .5, h))
        if k >= 5:
            q = mix(S["pupil"][0], S["pupil"][1], sstep(-.3, .3, h))
        elif k == 4:
            q = q + (rgb(dark) - q) * .30
        c.append(q)
    f = [q for q in grid_faces(n, len(rad), True) if not (n <= q[0] < 2 * n or 4 * n <= q[0] < 5 * n)]     # colour steps: no faces between double rings
    out.append(piece(world(np.concatenate(v)), f, "toon_eye", np.concatenate(c), eye, ink=0, ao=1, resp=.6))

    # glints sit on the cornea: same side in both eyes, because the light does not mirror
    def blob(cx, cz, rx, rz, tilt, m=16, sq=2.15):
        t = 2 * np.pi * np.arange(m) / m
        x = rx * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / sq)
        z = rz * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / sq)
        k = np.radians(tilt)
        x, z = x * np.cos(k) - z * np.sin(k) + cx - S["toe"], x * np.sin(k) + z * np.cos(k) + cz
        return piece(world(on_eye(x, z, .35)), [tuple(range(m))], "toon_eye", "#ffffff", eye, ink=0, ao=1, resp=1.)
    g = S["iris_w"] / 12.6
    top = min(5.6, up[:, 1].max() - 5.0)
    out.append(blob(-4.9 * g * side, top, 3.5 * g, 2.9 * g, -14 * side))
    out.append(blob(5.0 * g * side, -6.6 * g, 1.5 * g, 1.3 * g, 0, 9, 2))
    return out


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
    """Upper lash as one tapered stroke with its outer tip, lower line on the outer part, crease."""
    S, head, c, out = STYLE, rig.one("Head"), A(EYE_X, EYE_DZ), []
    up, lo = lids(P)
    bl, w, m = P["blink"], S["wing"], 17
    U, t = resample(up, m), np.linspace(0, 1, m)
    nrm = unit(unit(np.stack([-np.gradient(U[:, 1]), np.gradient(U[:, 0])], 1)) + A(0, .8))
    th = S["lash"](t) * (1 - .30 * bl)
    a = U - nrm * .35
    b = U + nrm * th[:, None] + A(1.5 * w, 0) * (t ** 3)[:, None]
    q = np.linspace(0, 1, 6)[1:, None]
    tip = U[-1] + A(.8 + 7.4 * w, .4 + 3.6 * w * S["rise"]) + A(-.8, -5.2) * bl * w
    lower = np.vstack([a, lerp(a[-1], tip, q) + A(0, -.9 * w) * np.sin(np.pi * q)])
    upper = np.vstack([b, lerp(b[-1], tip, q) + A(0, -.5 * w) * np.sin(np.pi * q)])
    lift = np.concatenate([np.full(m, 1.2), 1.2 + 1.2 * q[:, 0]])
    v, f = band(lower + c, upper + c, lift, np.maximum(lift - .6, .6))
    s = np.concatenate([t, 1 + .3 * q[:, 0]])
    col = mix(S["lash_col"], S["lash_soft"], np.clip(.75 * sstep(.22, 0, s) + .55 * sstep(1.12, 1.3, s), 0, 1))
    out.append(piece(world(v), f, "toon_eye", np.concatenate([mix_to(col, S["lash_soft"], .28), col]), head, ink=0, ao=1))
    if S["tips"] > 1:                                        # one more small tip above the corner
        r0, r1 = b[-4], b[-1]
        e = r1 + A(3.6, 3.6 * S["rise"]) * w + A(-.4, -3.4) * bl * w
        x = np.linspace(0, 1, 4)[:, None]
        v, f = band(lerp(r1 - A(.6, .8), e, x) + c, lerp(r0 - A(0, .4), e, x) + A(0, -.5 * w) * np.sin(np.pi * x) + c, 1.1, 1.0)
        out.append(piece(world(v), f, "toon_eye", S["lash_col"], head, ink=0, ao=1))
    L = resample(lo, 20)[10:]
    s = np.linspace(0, 1, len(L))
    h = S["lower"] * curve([(0, .12), (.5, .55), (1, 1)])(s)
    v, f = band(L + c - np.c_[0 * h, h * 1.3], L + c + np.c_[0 * h, h * .2], .8, .8)
    out.append(piece(world(v), f, "toon_eye", mix(SKIN_WARM, S["lash_soft"], np.tile(.30 + .65 * s, 2)), head, ink=0, ao=1))
    gap, half = S["crease"]
    i0, i1 = 2, m - 2
    s = np.linspace(0, 1, i1 - i0)
    Kk = U[i0:i1] + nrm[i0:i1] * (S["lash"](t[i0:i1]) + gap * (.55 + .45 * np.sin(np.pi * s)))[:, None] + A(0, 1.6) * (bl * np.sin(np.pi * s))[:, None]
    h = half * np.sin(np.pi * np.clip(s * .88 + .09, 0, 1)) ** .8
    v, f = band(Kk + c - np.c_[0 * h, h], Kk + c + np.c_[0 * h, h], .45, .45)
    out.append(piece(world(v), f, "toon_eye", S["crease_col"], head, ink=0, ao=1))
    return out


def mix_to(col, c, k):
    return col + (rgb(c) - col) * k


def brow_piece(rig, P):
    """One clean stroke. UV.x = metres the shader pulls it towards the camera: no second brow on the hair is needed."""
    x0, x1, z0, line, thick = STYLE["brow"]
    s = np.linspace(0, 1, 12)
    bx = lerp(x0, x1, s)
    bz = z0 + line(s) + P["brow_in"] * (1 - s) ** 1.3 + P["brow_out"] * s ** .8
    h = thick(s)
    v, f = band(np.stack([bx, bz - h], 1), np.stack([bx - .6 * (1 - s), bz + h], 1), .6, .6, 1.2)
    return piece(world(v), f, "toon_eye", STYLE["brow_col"], rig.one("Head"), ink=0, ao=1, uv=(STYLE["brow_pull"], 0))


def mouth_line(rig, P, Pr=None):
    """Drawn line between the lips: light and thin in the middle, darker at the corners; soft shade below the lip."""
    S = STYLE
    l, r = mouth_ring(P, 0)[:8], mouth_ring(Pr or P, 0)[:8]
    Q = resample(np.vstack([(r * A(-1, 1))[::-1][:-1], l]), 23)
    s = np.abs(np.linspace(-1, 1, 23))
    h = curve([(0, S["mouth"][0]), (.5, S["mouth"][0] * 1.15), (.86, S["mouth"][1]), (1, .12)])(s)
    v, f = band(Q - np.c_[0 * h, h * 1.1], Q + np.c_[0 * h, h * .9], .45, .45)
    v[:, 1] += P["pucker"] * np.exp(-(v[:, 0] / 14) ** 2)
    out = [piece(world(v), f, "toon_eye", mix(S["mouth_col"][0], S["mouth_col"][1], np.tile(sstep(.25, .9, s), 2)), rig.one("Head"), ink=0, ao=1)]
    x = np.linspace(-1, 1, 9)
    h = S["lower_lip"] * np.maximum(1 - x ** 2, .03) ** .6
    L = np.stack([6.2 * x, -65.6 - .78 * P["open"] + .9 * x ** 2], 1)
    v, f = band(L - np.c_[0 * h, h], L + np.c_[0 * h, h], .35, .35)
    v[:, 1] += P["pucker"] * np.exp(-(v[:, 0] / 14) ** 2) * .5
    return out + [piece(world(v), f, "toon_eye", mix(SKIN, SKIN_WARM, .85), rig.one("Jaw"), ink=0, ao=1)]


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
    col = mix(SKIN, SKIN_WARM, .15 + .0 * v[:, 2])
    shade = .31 + .30 * sstep(-120, -155, v[:, 2])          # the chin throws one clean shade on the neck
    return piece(world(v), f, "toon_skin", col, w, ink=.8, smooth=180, ao=shade)


def ear(rig):
    """Shell with rolled rim, bowl and lobe: six rows of the same outline, leaning back from the cheek."""
    o = [(-8, 5), (-6, 13), (0, 20), (7, 22.5), (13.5, 19), (17, 11), (16.5, 1), (13, -8), (9, -15), (5.5, -22), (0, -26.5), (-5.5, -25), (-7.5, -18.5), (-8.5, -10), (-8.5, -3)]
    o = resample(spline(o + o[:1], 4), 19)[:-1] * A(.94, .92)
    o[:, 1] = np.where(o[:, 1] > 0, o[:, 1] * STYLE["ear_top"], o[:, 1])
    n, c, out = len(o), A(3, -1), STYLE["ear_out"]
    sunk, lobe = sstep(-10, 2, o[:, 0]), sstep(-12, -24, o[:, 1])       # towards the cheek the rim sinks into the head
    rows = []
    for k, d in ((.74, -7.), (1., 1.5), (1.02, 5.6), (.86, 5.0), (.66, 1.6), (.34, -.5)):
        q = c + (o - c) * k
        d = d * lerp(.45, 1, sunk) * np.where(k < .9, lerp(1, .6, lobe), 1)
        d = d - 46 * (1 - STYLE["ear_top"]) * sstep(-20, -2, q[:, 1])       # covered by combed hair: the upper half sinks in, no tip pokes out
        rows.append(np.stack([79.3 + (q[:, 0] + 9) * out + d, -8 - q[:, 0] + .25 * d - .10 * q[:, 1], q[:, 1] + 1], 1))
    v = np.concatenate(rows)
    f = grid_faces(n, len(rows), True) + [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    k = np.repeat([.2, .1, 0, .1, .6, .8], n)
    p = piece(world(v), f, "toon_skin", mix(SKIN, SKIN_WARM, k), rig.one("Head"), ink=.5, smooth=70)
    top = face_normals(p["v"], p["f"])[2 * n:3 * n]                        # the rim looks outwards
    if top[:, 0].sum() < 0:
        p["f"] = [q[::-1] for q in p["f"]]
    return p


def face_half(rig, P, side=1, paint=None, uv_x=1.):
    """Skin of one half with its weights, ink and face data, and the row of its jaw line."""
    v, f, col, half, jaw = face_mesh(P)
    if paint is not None:
        col = paint(v, col)
    return [v, f, col, half, jaw, side, uv_x]


def face_piece(rig, left, right):
    """Both halves joined on the middle line; each half may carry its own expression."""
    mid = np.abs(left[0][:, 0]) < 1e-6
    m = (left[0][mid] + right[0][mid]) / 2
    left[0][mid], right[0][mid] = m, m
    ps = []
    for v, f, col, half, _, side, uv_x in (left, right):
        w = jaw_weight(v, half)
        p = piece(world(v), f, "toon_skin", col, rig.mixw([("Jaw", w), ("Head", 1 - w)]), ink=np.where(half != 0, .0, .9),
                  uv=np.stack([v[:, 0] / 1000 / uv_x, v[:, 2] / 1000], 1), ao=1, nrm=light_normal(v), nk=1, face=face_code(v))
        # no ink hull inside the eye and mouth rings: it would show as dirt in the openings
        r = np.hypot((v[:, 0] - EYE_X) / 24, v[:, 2] / 16)
        p["ink"] = p["ink"] * sstep(1.25, 1.8, r) * sstep(.9, 1.6, np.hypot(v[:, 0] / 20, (v[:, 2] + 57) / 7))
        if side < 0:
            p = mirror(p, rig)
            p["face"] = p["face"] * A(-1, 1, 1)
            p["uv"][:, 0] *= -1                   # face coordinates: her right side is negative
        ps.append(p)
    fa = join(*ps)
    fa["face"] = np.concatenate([p["face"] for p in ps])
    return weld_face(fa)


def build(rig, P=None, Pr=None):
    """All pieces in a fixed order; the same order for every expression. P: her left half, Pr: her right half."""
    P, Pr = P or REST, Pr or (REST_R if P is None else P)
    left, right = face_half(rig, P), face_half(rig, Pr, -1)
    out = [face_piece(rig, left, right)]
    out += [both(neck(rig, left[0][left[4]]), rig, seam=True), both(ear(rig), rig)]
    out += eye_pieces(rig, P, 1) + [mirror(e, rig) for e in eye_pieces(rig, Pr, -1)]
    out += lash_pieces(rig, P) + [mirror(e, rig) for e in lash_pieces(rig, Pr)]
    out += [brow_piece(rig, P), mirror(brow_piece(rig, Pr), rig)]
    out += mouth_line(rig, P, Pr) + mouth_inside(rig, P)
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
        ps = build(rig, {**REST, **change}, {**REST_R, **change})
        if k == "blink":
            out["blink_l"], out["blink_r"] = diff(ps, 1), diff(ps, -1)
            out["blink"] = diff(ps)
        else:
            out[k] = diff(ps)
    return out
