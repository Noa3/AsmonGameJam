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
    eyes: str = "level"             # "almond": rising corners, low lid fold and flat bridge (kite_face.ALMOND)
    iris: str = "#8a6a2a"
    iris_size: float = 1.0
    lash: float = 1.0               # weight of the upper lash line; men about .35
    flick: float = 1.0              # length of the outer tip, 0 = none (men)
    lower: float = 1.0
    lash_col: str = "#21120f"
    brow: str = "#2a2030"
    brow_t: float = 1.0             # thickness
    brow_z: float = 0.
    brow_arch: float = 1.0
    brow_len: float = 1.0
    columns: int = 24               # of half the face mesh; 20 and more
    ear_out: float = .40            # how far the ears stand off
    ear_top: float = 1.0            # height of the upper half; small where combed hair covers it
    brow_pull: float = .004         # m towards the camera: .022 lets the brow read through a fringe (Kite)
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
    "smile": dict(more=1.4, _wide=4., _squint=.55, _lid_up=-.8, _brow_out=1.6, _brow_in=1.2),
    "angry": dict(_brow_in=-6.5, _brow_out=1.6, _squint=.28, smile=-.95, _lid_up=-.9, _lid_in=-3.),
    "surprised": dict(_brow_in=4.8, _brow_out=4.8, _lid_up=2.4, _open=7., wide=-4., _squint=-.15, iris=.86),
    "sad": dict(_brow_in=5.6, _brow_out=-4.2, _lid_up=-.9, _lid_out=-3., smile=-1.3, wide=-2., _squint=.10),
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
        F.NX, F.CHIN_UP = f.columns, 0.
        if f.eyes == "almond":
            F.__dict__.update(F.ALMOND)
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
        s.style(up, lo)
        n0, w0, feat, ring, wor = F.NOSE, F.NOSE_W, F.features, F.mouth_ring, F.world
        F.NOSE = lambda z: n0(z) * f.nose + f.nose_hook * gauss(np.asarray(z, float) + 10, 8)
        F.NOSE_W = lambda z: w0(z) * f.nose_w
        F.features = lambda x, z: feat(x, z) - 3. * f.hollow * gauss(np.abs(x) - 46, 14) * gauss(np.asarray(z, float) + 42, 14)
        F.mouth_ring = lambda P, d: ring(P, d) * A(1 + (f.mouth - 1) * np.exp(-max(d, 0) / 12), 1)
        F.world = lambda p: wor(s.warp(p))
        F.fit_eye()                                   # again at the end of a subclass that changes F.features
        s.rest = {**F.REST, **f.rest}
        s.rest_r = {**s.rest, **f.rest_r}

    def style(s, up, lo):
        """The numbers of Kite's drawing style (kite_face.STYLE) for this person."""
        f, F = s.f, s.F
        S, dark = F.STYLE, "#140a10"
        base, k = rgb(f.iris), f.iris_size
        w, h = 12.8 * k, 14.3 * k
        # the iris touches the lower lid; its top is hidden, the pupil never
        z = min(lo[:, 1].min() + .87 * h, up[:, 1].max() - 5.4)
        S.update(iris=(mix(base, "#ffeeb0", .46), base, mix(base, dark, .62), mix(base, dark, .70)), pupil=(mix(base, dark, .80), rgb(dark)),
                 iris_w=w, iris_h=h, iris_z=z, pupil_w=3.5 * k, pupil_h=4.6 * k)
        almond = f.eyes == "almond"
        full = F.LASH_ALMOND if almond else S["lash"]
        S.update(lash=lambda t: np.maximum(full(t) * f.lash, .25), wing=1.15 * f.flick, tips=2 if f.flick > .5 else 1, lash_col=f.lash_col,
                 lash_soft=mix(f.line, f.lash_col, .35), lower=.42 * f.lower, crease=(2.0 + .3 * f.lash, .28 + .10 * f.age) if almond else (3.3 + .4 * f.lash, .36 + .10 * f.age), rise=1. if almond else .15, crease_col=mix(f.skin, f.line, .62))
        x0 = 11.5 + f.eye_x - 42.5
        rise = curve([(0, 0), (.3, 3.2), (.62, 5.7), (.82, 5.5), (1, 2.6)]) if almond else curve([(0, 1.8), (.3, 4.6), (.6, 6.0), (.8, 4.4), (1, -.4)])
        thick = curve([(0, .8), (.12, 1.45), (.45, 1.6), (.75, 1.1), (1, .10)])
        S.update(brow=(x0, x0 + 52.5 * f.brow_len, 22.2 + f.brow_z, lambda q: rise(q) * f.brow_arch, lambda q: thick(q) * f.brow_t), brow_col=f.brow, brow_pull=f.brow_pull,
                 mouth_col=(mix(f.skin, f.line, .78), mix(f.line, "#3c1014", .45)), lower_lip=.16 + .5 * f.lower_lip, fringe=(44, 84, .30), ear_out=f.ear_out, ear_top=f.ear_top)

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

    # ---- eyes, lids, lashes, brow: Kite's drawing with the numbers of `style`
    def eyes(s, rig, P, side):
        return s.F.eye_pieces(rig, P, side)

    def lashes(s, rig, P):
        return s.F.lash_pieces(rig, P) + [s.F.brow_piece(rig, P)]

    # ---- drawn lines of one half that follow the expression
    def lines(s, rig, P):
        f = s.f
        out = []
        sm = max(f.age, f.smile_lines)
        lift = 1.6 * P["smile"]
        soft = mix(f.skin, f.line, .40)                # a fold, not a cut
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
        return s.F.mouth_line(rig, Pl, Pr) + s.F.mouth_inside(rig, Pl)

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
        left, right = F.face_half(rig, Pl, 1, s.paint, f.nose_w ** .6), F.face_half(rig, Pr, -1, s.paint, f.nose_w ** .6)
        out = [F.face_piece(rig, left, right)]
        out.append(both(F.neck(rig, left[0][left[4]]), rig, seam=True))
        out.append(both(F.ear(rig), rig))
        out += s.eyes(rig, Pl, 1) + [mirror(e, rig) for e in s.eyes(rig, Pr, -1)]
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
