"""npckit: the face. Kite's depth-function face with the numbers of the figure; expressions as shape keys."""
from npc_base import *


# ------------------------------------------------------------------ face
@dataclass
class Face:
    skin: str = "#f6cfb8"
    warm: str = "#e59a83"
    lip: str = "#d58474"
    line: str = "#7a3a30"           # drawn lines on the skin: creases, mouth
    jaw: float = 1.0                # width of the lower face
    chin: float = 1.0               # width of the chin
    chin_len: float = 0.            # mm
    cheek: float = 1.0
    skull: float = 1.0
    eye_w: float = 1.0
    eye_up: float = 1.0             # height of the upper lid
    eye_lo: float = 1.0
    eye_tilt: float = 0.            # degrees, + = outer corner up
    lid: float = 0.                 # 0..1 heavy, straight upper lid
    eye_x: float = 42.5
    iris: str = "#8a6a2a"
    iris_size: float = 1.0
    lash: float = 1.0               # weight of the upper lash line
    flick: float = 1.0              # length of the outer lashes, 0 = none
    lower: float = 1.0
    brow: str = "#2a2030"
    brow_t: float = 1.0             # thickness
    brow_z: float = 0.
    brow_arch: float = 1.0
    brow_len: float = 1.0
    nose: float = 1.0               # height
    nose_w: float = 1.0
    nose_hook: float = 0.           # mm on the bridge
    nostril: float = 0.             # drawn nostril wings 0..1
    mouth: float = 1.0              # width
    lower_lip: float = .4           # drawn shade below the lip
    age: float = 0.                 # 0..1 drawn age lines
    smile_lines: float = 0.         # 0..1 only the lines beside the mouth
    bags: float = 0.
    hollow: float = 0.
    blush: float = 1.
    stubble: float = 0.
    stubble_col: str = "#5d5560"
    freckles: int = 0
    scars: list = field(default_factory=list)          # [(points, half width), ...] her left = +x
    soot: list = field(default_factory=list)           # [(x, z, radius), ...]
    rest: dict = field(default_factory=dict)           # resting expression, names of kite_face.REST
    rest_r: dict = field(default_factory=dict)         # other numbers for her right half (raised brow, crooked smile)


# expressions: absolute for the mouth, added to the resting face for brows and lids
MORPH = {
    "blink": dict(blink=1.),
    "smile": dict(more=1., _squint=.28, _brow_out=.8),
    "angry": dict(_brow_in=-6.5, _brow_out=1., _squint=.14, smile=-.9, _lid_up=-1.6),
    "surprised": dict(_brow_in=4.5, _brow_out=4.5, _lid_up=2.4, _open=7., wide=-3.),
    "sad": dict(_brow_in=5., _brow_out=-4., _lid_up=-1.2, smile=-1.8, _squint=.10),
    "mouth_open": dict(_open=14., wide=-1.5),
}


SPEECH = ("blink_l", "blink_r", "mouth_a", "mouth_i", "mouth_u", "mouth_e", "mouth_o")      # further keys Kite has: winks and vowels


def expression(rest, change):
    P = dict(rest)
    for k, v in change.items():
        if k == "more":                                # at least this smile, and always more than at rest
            P["smile"] = max(v, P["smile"] + .5)
        elif k[0] == "_":
            P[k[1:]] = P[k[1:]] + v
        else:
            P[k] = v
    return P


class Head:
    """Kite's face builder with the numbers of this figure."""

    def __init__(s, f):
        s.f = f
        F = s.F = private("kite_face")
        F.SKIN, F.SKIN_WARM, F.LIP = f.skin, f.warm, f.lip
        up, lo = np.array(F.UPPER), np.array(F.LOWER)
        tilt = np.tan(np.radians(f.eye_tilt))
        cut = up[:, 1].max() * (1 - .42 * f.lid)
        up[:, 1] = lerp(up[:, 1], np.minimum(up[:, 1], cut - .05 * np.abs(up[:, 0])), sstep(0, .05, f.lid))
        up[:, 1] = np.where(up[:, 1] > 2.6, up[:, 1] * f.eye_up, up[:, 1])
        lo[:, 1] = np.where(lo[:, 1] < -3.9, lo[:, 1] * f.eye_lo, lo[:, 1])
        lo[0], lo[-1] = up[-1], up[0]
        for q in (up, lo):
            q[:, 0] *= f.eye_w
            q[:, 1] += q[:, 0] * tilt
        F.UPPER, F.LOWER, F.EYE_X = [tuple(q) for q in up], [tuple(q) for q in lo], f.eye_x
        n0, w0, feat, ring, wor = F.NOSE, F.NOSE_W, F.features, F.mouth_ring, F.world
        F.NOSE = lambda z: n0(z) * f.nose + f.nose_hook * gauss(np.asarray(z, float) + 10, 8)
        F.NOSE_W = lambda z: w0(z) * f.nose_w
        F.features = lambda x, z: feat(x, z) - 3. * f.hollow * gauss(np.abs(x) - 46, 14) * gauss(np.asarray(z, float) + 42, 14)
        F.mouth_ring = lambda P, d: ring(P, d) * A(1 + (f.mouth - 1) * np.exp(-max(d, 0) / 12), 1)
        F.world = lambda p: wor(s.warp(p))
        # the eye sits behind the new lids (kite_face does this once at import)
        ul, ll = F.lids(F.REST)
        r = np.vstack([ul, ll]) + A(F.EYE_X, 0)
        edge = F.skin(r[:, 0], r[:, 1])
        n, sd, t = F.eye_axes()
        front = F.skin(A(F.EYE_X), A(0.))[0]
        R = F.EYE_R
        gap = min(((q - front) @ n) - (np.sqrt(R ** 2 - min((q - front) @ sd, 14, key=abs) ** 2 - min((q - front) @ t, 13, key=abs) ** 2) - R) for q in edge)
        F.EYE_P = front + n * (gap - 1.3)
        F.EYE_C = F.EYE_P - n * R
        s.rest = {**F.REST, **f.rest}
        s.rest_r = {**s.rest, **f.rest_r}

    def warp(s, p):
        """Shape of the head in local millimetres; runs over face, ears, neck, hair and hats alike."""
        f = s.f
        p = np.array(np.atleast_2d(p), float)
        x, z = p[:, 0].copy(), p[:, 2].copy()
        low = sstep(-8, -72, z) * sstep(-170, -125, z)
        k = 1 + (f.jaw - 1) * low + (f.chin - 1) * sstep(-66, -98, z) * sstep(-150, -115, z) * np.exp(-(x / 34) ** 4)
        k = k + (f.cheek - 1) * gauss(z + 22, 30) + (f.skull - 1) * sstep(10, 60, z)
        p[:, 0] = x * k
        p[:, 2] = z - f.chin_len * sstep(-40, -104, z) * sstep(-165, -125, z)
        return p

    def ink(s, rig, pts, half, col, lift=.45, mirror_=True, n=12, ends=(.15, .05), bone="Head"):
        """Drawn line on the face along front-view points; half = widest half width in mm."""
        Q = resample(spline(np.array(pts, float), 8), n)
        t = np.linspace(0, 1, n)
        g = np.gradient(Q, axis=0)
        nr = unit(np.stack([-g[:, 1], g[:, 0]], 1))
        h = half * np.maximum(np.sin(np.pi * np.clip(t, 0, 1)) ** .7, np.interp(t, [0, .3, .7, 1], [ends[0], 0, 0, ends[1]]))
        v, f = s.F.band(Q - nr * h[:, None], Q + nr * h[:, None], lift, lift)
        p = piece(s.F.world(v), f, "toon_eye", col, rig.one(bone), ink=0, ao=1)
        if face_normals(p["v"], p["f"]).sum(0)[1] > 0:
            K.flip(p)
        return both(p, rig) if mirror_ else p

    # ---- eyes: as Kite's, other colours and size
    def eyes(s, rig, side):
        F, f = s.F, s.f
        out = []
        eye, head = rig.one("LeftEye"), rig.one("Head")
        up, lo = F.lids(F.REST)
        ring = np.vstack([up, lo[-2:0:-1]])
        v, c = [], []
        rows = [0., .60, .95, 1.22]
        for r in rows:
            q = ring * max(r, 1e-3)
            v.append(F.on_eye(q[:, 0], q[:, 1], -3.6 + r + 3. * max(0., r - .9)))
            sh = sstep(.5, 11., q[:, 1]) * .85 + .12 * sstep(13, 21, np.abs(q[:, 0]))
            c.append(mix("#e6dfe2", "#9c86a6", np.clip(sh, 0, 1)))
        out.append(piece(F.world(np.concatenate(v)), grid_faces(28, 4, True), "toon_eye", np.concatenate(c), head, ink=0, ao=1))
        IW, IH, n = 13.5 * f.iris_size, 14.6 * f.iris_size, 28
        a = 2 * np.pi * np.arange(n) / n
        rad = [(1., 0.), (.885, -.25), (.885, -.25), (.72, -1.1), (.48, -1.9), (.30, -2.3), (.30, -2.3), (.0, -2.5)]
        base = rgb(f.iris)
        light, dark, rim = mix(base, "#fff4c8", .42), mix(base, "#140a16", .66), mix(base, "#120812", .80)
        v, c = [], []
        for k, (r, d) in enumerate(rad):
            x, z = IW * r * np.cos(a), IH * r * np.sin(a)
            if k >= 5:
                x, z = 4.9 * f.iris_size * (r / .3) * np.cos(a), 6. * f.iris_size * (r / .3) * np.sin(a) + 1.1
            v.append(F.on_eye(x, z, d))
            h = z / IH
            q = mix(light, base, sstep(-.85, .05, h))
            q = q + (dark - q) * sstep(-.02, .58, h)[:, None]
            if k < 2:
                q = mix(mix(base, "#1a0c14", .55), rim, sstep(-.9, .2, h))
            if k >= 6:
                q = mix(mix(base, "#1a0c18", .78), "#140a14", sstep(-.3, .4, h))
            elif k == 5:
                q = q + (dark - q) * .45
            c.append(q)
        fc = [q for q in grid_faces(n, len(rad), True) if not (n <= q[0] < 2 * n or 5 * n <= q[0] < 6 * n)]
        out.append(piece(F.world(np.concatenate(v)), fc, "toon_eye", np.concatenate(c), eye, ink=0, ao=1, resp=.5))

        def blob(cx, cz, rx, rz, tl, m=12, sq=2.6):
            t = 2 * np.pi * np.arange(m) / m
            x = rx * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / sq)
            z = rz * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / sq)
            k = np.radians(tl)
            x, z = x * np.cos(k) - z * np.sin(k) + cx, x * np.sin(k) + z * np.cos(k) + cz
            return piece(F.world(F.on_eye(x, z, .55)), [tuple(range(m))], "toon_eye", "#ffffff", eye, ink=0, ao=1, resp=1.)
        top = min(6., up[:, 1].max() - 5.2)
        out.append(blob(-5.7 * side, top, 4.0, 2.9, -12 * side))
        out.append(blob(5.4 * side, -6.6, 1.8, 1.6, 0, 8, 2))
        return out

    # ---- lids, lashes, brow of one half
    def lashes(s, rig, P):
        F, f = s.F, s.f
        out, head = [], rig.one("Head")
        c = A(F.EYE_X, 0)
        up, lo = F.lids(P)
        U = resample(up, 20)
        t = np.linspace(0, 1, 20)
        nrm = unit(unit(np.stack([-np.gradient(U[:, 1]), np.gradient(U[:, 0])], 1)) + A(0, .8))
        th = curve([(0, 1.0), (.08, 2.6), (.3, 5.2), (.55, 6.9), (.8, 7.4), (.93, 6.2), (1, 3.4)])(t) * (.34 + .58 * f.lash)
        a = U - nrm * .35
        b = U + nrm * th[:, None] * (1 - .35 * P["blink"]) + A(1, 0) * (1.9 * f.flick * t ** 3)[:, None]
        v, fc = F.band(a + c, b + c, 1.5, .5, 1.5)
        dark = mix(F.INK, f.line, .18)
        out.append(piece(F.world(v), fc, "toon_eye", dark, head, ink=0, ao=1))

        def flick(r0, r1, tip, lift=1.2):
            q = np.linspace(0, 1, 5)
            pa = [lerp(np.array(r0), np.array(tip), x) + A(0, .7) * np.sin(np.pi * x) for x in q]
            pb = [lerp(np.array(r1), np.array(tip), x) + A(0, .2) * np.sin(np.pi * x) for x in q]
            v, fc = F.band(np.array(pb) + c, np.array(pa) + c, lift, lift)
            return piece(F.world(v), fc, "toon_eye", dark, head, ink=0, ao=1)
        k_, dn, fl = U[-1], A(0, -3.5 * P["blink"]), max(f.flick, .02)
        out.append(flick(b[-2], k_ + A(-.3, -.8), k_ + A(10.0 * fl, 4.2 * fl) + dn))
        out.append(flick(b[-5], b[-2], b[-3] + A(7.2 * fl, 5.4 * fl) + dn))
        # lower lid line
        L = resample(lo, 20)[5:]
        q = np.linspace(0, 1, len(L))
        h = curve([(0, .10), (.5, .42), (1, .8)])(q) * (.45 + .55 * f.lower)
        v, fc = F.band(L + c - np.c_[0 * h, h], L + c + np.c_[0 * h, h * .2 + .1], .5, .6)
        out.append(piece(F.world(v), fc, "toon_eye", mix(f.warm, dark, np.tile(.45 + .45 * q, 2)), head, ink=0, ao=1))
        # crease above the lash, heavier with age
        Kk = resample(up, 18)[2:16]
        q = np.linspace(0, 1, len(Kk))
        lift_ = curve([(0, 2.6), (.4, 6.3), (.8, 7.2), (1, 6.0)])(q) * (.55 + .45 * f.lash)
        Kk = Kk + np.stack([1.2 * q, lift_ * (1 - .25 * P["blink"]) + 2.5 * P["blink"] * np.sin(np.pi * q)], 1)
        h = (.40 + .35 * f.age) * np.sin(np.pi * np.clip(q * .9 + .08, 0, 1)) ** .7
        v, fc = F.band(Kk + c - np.c_[0 * h, h], Kk + c + np.c_[0 * h, h], .35, .35)
        out.append(piece(F.world(v), fc, "toon_eye", f.line, head, ink=0, ao=1))
        # brow
        q = np.linspace(0, 1, 12)
        bz = 22.2 + (curve([(0, 0), (.3, 3.2), (.62, 5.7), (.82, 5.5), (1, 2.6)])(q)) * f.brow_arch + f.brow_z
        bx = lerp(11.5, 11.5 + 52.5 * f.brow_len, q) + (f.eye_x - 42.5)
        bz = bz + P["brow_in"] * (1 - q) ** 1.3 + P["brow_out"] * q ** .8
        h = curve([(0, 1.1), (.1, 1.85), (.45, 1.75), (.75, 1.25), (1, .12)])(q) * f.brow_t
        v, fc = F.band(np.stack([bx, bz - h], 1), np.stack([bx - .8 * (1 - q), bz + h], 1), .6, .6, 1.2 + .8 * max(0, f.brow_t - 1))
        out.append(piece(F.world(v), fc, "toon_eye", f.brow, head, ink=0, ao=1))
        return out

    # ---- drawn lines of one half that follow the expression
    def lines(s, rig, P):
        f = s.f
        out = []
        sm = max(f.age, f.smile_lines)
        lift = 1.6 * P["smile"]
        soft = mix(f.skin, f.line, .62)
        put = lambda *a, **k: out.append(s.ink(rig, *a, mirror_=False, **k))
        if sm > 0:                                     # from the nose past the corner of the mouth
            w = 23.5 + 2.2 * P["smile"]
            put([(12.5, -33), (17.5, -39 + lift * .5), (w, -48 + lift), (w + 1.5, -57 + lift * .6)], .30 + .45 * sm, soft)
        if f.age > 0:
            put([(F_x := f.eye_x - 15, -13.5), (F_x + 10, -18.2), (F_x + 22, -18.5)], .28 + .30 * f.age, soft)
            e = f.eye_x + 26 * f.eye_w
            put([(e + 1, 3), (e + 6, 5.5), (e + 9.5, 9)], .26 + .22 * f.age, soft)
            put([(e + 1, -1), (e + 6.5, -1.5), (e + 10, -.5)], .26 + .22 * f.age, soft)
        if f.age > .45:
            up = P["brow_in"] * .5
            put([(1.5, 47 + up), (16, 48.5 + up), (34, 46.5 + up), (46, 43 + up)], .22 + .22 * f.age, soft)
            put([(3, 56 + up * .8), (16, 57.5 + up * .8), (31, 56 + up * .8)], .18 + .20 * f.age, soft)
            put([(20, -69), (23.5, -75), (24, -82)], .20 + .25 * f.age, soft)
        # frown line: always there, so that no expression changes the topology; it sinks into the skin when the brow is calm
        k = max(float(sstep(.15, .3, f.age)), float(sstep(-.8, -2.5, P["brow_in"])))
        put([(5.2, 17 + P["brow_in"] * .4), (4.4, 22 + P["brow_in"] * .4), (5.6, 27 + P["brow_in"] * .4)][::-1], .05 + .37 * k, soft, lift=-1.5 + 1.95 * k)
        if f.nostril > 0:
            w = 7.2 * f.nose_w
            put([(w * .42, -36.6), (w * .95, -35.4), (w * 1.28, -31.5)], .34 + .36 * f.nostril, mix(f.skin, f.line, .85))
        return out

    def mouth(s, rig, Pl, Pr):
        """Line of the lips over the full width, each half with its own expression, and the shade below the lip."""
        F, f = s.F, s.f
        l, r = F.mouth_ring(Pl, 0)[:8], F.mouth_ring(Pr, 0)[:8]
        Q = resample(np.vstack([(r * A(-1, 1))[::-1][:-1], l]), 21)
        q = np.abs(np.linspace(-1, 1, 21))
        h = curve([(0, .36), (.5, .50), (.85, .74), (1, .15)])(q)
        v, fc = F.band(Q - np.c_[0 * h, h * 1.15], Q + np.c_[0 * h, h * .85], .45, .45)
        out = [piece(F.world(v), fc, "toon_eye", mix(mix(f.line, "#501a1a", .4), "#3c1014", np.tile(q, 2) * .6), rig.one("Head"), ink=0, ao=1)]
        d = -Pl["open"] * .78
        out.append(s.ink(rig, [(-7.5, -65.2 + d), (0, -66.4 + d), (7.5, -65.2 + d)], .25 + .75 * f.lower_lip, mix(f.skin, f.warm, .9), .35, False, bone="Jaw"))
        return out + F.mouth_inside(rig, Pl)

    def paint(s, v, col):
        """Soft vertex paint: stubble, hollow cheeks, rings under the eyes, soot."""
        f = s.f
        x, z = v[:, 0], v[:, 2]

        def to(c, k):
            nonlocal col
            col = col + (rgb(c) - col) * np.clip(k, 0, 1)[:, None]
        if f.blush != 1:
            to(f.skin, (1 - min(f.blush, 1)) * np.exp(-((x - 47) / 20) ** 2 - ((z + 26) / 13) ** 2))
        if f.stubble:
            jaw = np.maximum(sstep(-58, -72, z), sstep(32, 52, x) * sstep(-18, -40, z))
            lip = np.exp(-((z + 47) / 4.5) ** 2) * sstep(30, 20, x)
            to(mix(f.skin, f.stubble_col, .6), f.stubble * np.maximum(jaw, lip))
        if f.hollow:
            to(mix(f.skin, f.warm, .8), .8 * f.hollow * np.exp(-((x - 50 + .25 * (z + 40)) / 11) ** 2 - ((z + 42) / 16) ** 2))
        if f.bags:
            to(mix(f.skin, "#6a4a78", .5), f.bags * np.exp(-((x - f.eye_x) / 17) ** 2 - ((z + 15.5) / 4.5) ** 2))
        for sx, sz, r in f.soot:
            to("#3a3236", .75 * np.exp(-((x - sx) ** 2 + ((z - sz) * 1.5) ** 2) / r ** 2))
        return col

    def build(s, rig, Pl, Pr):
        """All pieces in a fixed order, the same for every expression."""
        F, f = s.F, s.f
        halves = []
        for P in (Pl, Pr):
            v, fc, col, half, jaw = F.face_mesh(P)
            halves.append((v, fc, s.paint(v, col), half, jaw))
        (vl, fl, cl, hl, jaw), (vr, *_r) = halves
        mid = np.abs(vl[:, 0]) < 1e-6
        m = (vl[mid] + vr[mid]) / 2
        vl[mid], vr[mid] = m, m
        ps = []
        for (v, fc, col, half, _), sg in zip(halves, (1, -1)):
            w = F.jaw_weight(v, half)
            p = piece(F.world(v), fc, "toon_skin", col, rig.mixw([("Jaw", w), ("Head", 1 - w)]), ink=np.where(half != 0, 0., .9),
                      uv=np.stack([v[:, 0] / 1000 / f.nose_w ** .6, v[:, 2] / 1000], 1), ao=1, nrm=F.light_normal(v), nk=1, face=F.face_code(v))
            r = np.hypot((v[:, 0] - F.EYE_X) / 24, v[:, 2] / 16)
            p["ink"] = p["ink"] * sstep(1.25, 1.8, r) * sstep(.9, 1.6, np.hypot(v[:, 0] / 20, (v[:, 2] + 57) / 7))
            if sg < 0:
                p = mirror(p, rig)
                p["face"] = p["face"] * A(-1, 1, 1)
                p["uv"][:, 0] *= -1
            ps.append(p)
        fa = K.join(*ps)
        fa["face"] = np.concatenate([q["face"] for q in ps])
        out = [F.weld_face(fa)]
        out.append(both(F.neck(rig, vl[jaw]), rig, seam=True))
        out.append(both(F.ear(rig), rig))
        out += s.eyes(rig, 1) + [mirror(e, rig) for e in s.eyes(rig, -1)]
        out += s.lashes(rig, Pl) + [mirror(e, rig) for e in s.lashes(rig, Pr)]
        out += s.lines(rig, Pl) + [mirror(e, rig) for e in s.lines(rig, Pr)]
        out += s.mouth(rig, Pl, Pr)
        # marks that do not move with the expression
        rnd = np.random.RandomState(7)
        for i in range(f.freckles):
            x, z = 14 + 46 * rnd.rand(), -14 - 15 * rnd.rand()
            r = .7 + .5 * rnd.rand()
            t = 2 * np.pi * np.arange(6) / 6
            q = F.skin(x + r * np.cos(t), z + r * np.sin(t), .35)
            out.append(both(piece(F.world(q), [tuple(range(6))[::-1]], "toon_eye", mix(f.skin, f.line, .42), rig.one("Head"), ink=0, ao=1), rig))
            if face_normals(out[-1]["v"], out[-1]["f"])[0][1] > 0:
                K.flip(out[-1])
        for pts, h in f.scars:
            out.append(s.ink(rig, pts, h, mix(mix(f.skin, "#fff0e8", .45), f.warm, .25), .5, False))
        return out
