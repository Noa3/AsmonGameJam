"""Headset (CHR-KITE-HEADSET): cream ear cups with brass ring, padded headband, flip-up visor on its own bone."""
import numpy as np

from charkit import A, box, curve, frame, frames, grid_faces, lathe, lerp, mix, piece, place, resample, rgb, spline, sstep, strip, tube, unit, both, mirror
from kite_body import BRASS, BRASS_DK, GUN, SILVER, orient
from kite_face import SCALE, world
from kite_hair import Hair

CREAM, CREAM_DK, PAD, BAND, BAND_LT = "#eee5cd", "#c6b794", "#26242a", "#5d5754", "#7a726c"
CUP = A(105., -7., -10.)                # middle of the left ear cup, head millimetres
OUT = unit(A(1., .42, .05))            # axis of the cup
HINGE = A(108., -6., 34.)


def cup_frame():
    o = world(CUP)[0]
    z = unit(A(OUT[0], -OUT[1], OUT[2]))
    return frame(o, z, (0, 0, 1))


def cups(rig, W):
    M = cup_frame()
    S = SCALE * 1.24 / 1000
    out = []

    def turned(prof, col, mat, segs=18, oval=(.90, 1.06), ink=.8, smooth=40, resp=1., off=(0, 0), plain=False):
        v, f = lathe([(r * S, z * S) for r, z in prof], segs)
        v = v * A(oval[0], oval[1], 1) + A(off[0] * S, off[1] * S, 0)
        c = np.concatenate([np.array([rgb(col[i] if isinstance(col, list) else col)] * (1 if r < 1e-7 else segs)) for i, (r, _) in enumerate(prof)])
        u = place(v, M)
        return piece(u, f, mat, c, W, ink=ink, resp=resp, smooth=smooth, uv=None if plain else np.stack([u[:, 1], u[:, 2]], 1))
    # cushion, seam, shell, step, brass ring, dark cap
    out.append(turned([(0, -7), (23, -7), (24, -16), (34, -17), (41, -13), (43.5, -6), (42, 1), (38, 4)], ["#17161a", "#17161a", PAD, PAD, "#34323a", "#34323a", PAD, PAD], "toon_leather", ink=.9, smooth=60, resp=.7))
    out.append(turned([(39, 2), (41.5, 4), (42, 9), (39.5, 15.5), (33, 21), (25.5, 24)], [CREAM_DK, CREAM, CREAM, CREAM, CREAM, CREAM_DK], "toon_leather", ink=.9, smooth=60, resp=.9, plain=True))
    out.append(turned([(26, 23), (26, 27), (23.5, 28.8), (20.5, 27.8), (20, 25)], "#c9ccd1", "toon_metal", smooth=40, ink=.5))
    out.append(turned([(20.5, 25), (19, 29.5), (12.5, 32), (11.8, 31.2), (0, 32.4)], ["#3a3b42", "#3a3b42", "#4a4b53", "#1d1d22", "#26262c"], "toon_metal", segs=14, ink=.3, smooth=35))
    # kite emblem on the cap
    o = [(0, 8.6), (5.4, 1.6), (0, -8.6), (-5.4, 1.6)]
    v = [(x * S * .9, y * S, 33.0 * S) for x, y in o] + [(0, 1.6 * S, 34.4 * S)]
    out.append(piece(place(v, M), [(0, 4, 1)[::-1], (1, 4, 2)[::-1], (2, 4, 3)[::-1], (3, 4, 0)[::-1]], "toon_metal", "#e9dcae", W, ink=0, resp=1, smooth=5))
    # small screw holes on the shell
    for a in (35, 145):
        t = np.radians(a)
        q = place([(37.5 * .9 * np.cos(t) * S, 37.5 * 1.06 * np.sin(t) * S, 17.2 * S)], M)[0]
        v, f = lathe([(.0021, 0), (.0021, .0006), (0, .0009)], 6, frame(q, unit(M[:3, :3] @ A(np.cos(t) * .8, np.sin(t) * .8, 1))))
        out.append(piece(v, f, "toon_metal", GUN, W, ink=0, resp=1))
    return out


def band(rig, W):
    """Headband over the hair with slider, yoke and hinge."""
    out = []
    top = [Hair.at(91, 90, 9), Hair.at(88, 112, 10), Hair.at(81, 137, 11), Hair.at(66, 151, 11), A(0, 8, 166)]
    full = np.array(top + [p * A(-1, 1, 1) for p in top[-2::-1]])
    P = resample(spline(full, 6), 24)
    n = len(P)
    up = Hair.normal(P)
    Pw, N = world(P), np.stack([up[:, 0], -up[:, 1], up[:, 2]], 1)
    _, S, N = frames(Pw, N)
    t = np.abs(np.linspace(-1, 1, n))
    hw = lerp(.0150, .0105, t ** 2)
    rows = []
    sec = [(-1., -.0010), (-1.02, .0050), (-.82, .0112), (0, .0128), (.82, .0112), (1.02, .0050), (1., -.0010)]
    for h, d in sec:
        rows.append(Pw + S * (hw * h)[:, None] + N * d)
    v = np.stack(rows, 1).reshape(-1, 3)
    m = len(sec)
    c = np.tile([0, 0, .6, 1, .6, 0, 0], n)
    f = grid_faces(m, n) + [tuple(range(m)), tuple((n - 1) * m + k for k in range(m))[::-1]]
    out.append(orient(piece(v, f, "toon_leather", mix(BAND, BAND_LT, c), W, ink=.9, resp=.9, smooth=50, uv=np.stack([np.repeat(np.linspace(0, .4, n), m), np.tile(np.linspace(0, .03, m), n)], 1))))
    # cushion below
    k = slice(3, n - 3)
    rows = [Pw[k] + S[k] * (hw[k] * h)[:, None] + N[k] * d for h, d in ((-.92, -.0008), (-.80, -.0092), (.80, -.0092), (.92, -.0008))]
    v = np.stack(rows, 1).reshape(-1, 3)
    nk = len(Pw[k])
    f = grid_faces(4, nk) + [(0, 1, 2, 3), tuple((nk - 1) * 4 + i for i in range(4))[::-1]]
    out.append(orient(piece(v, f, "toon_leather", PAD, W, ink=.5, resp=.6, smooth=60)))
    # left end: clamp, slider, yoke
    o = Pw[0] if Pw[0][0] > 0 else Pw[-1]
    nn = N[0] if Pw[0][0] > 0 else N[-1]
    M = frame(o + nn * .002 + A(0, 0, .001), nn, (0, 0, 1))
    v, f = box((.028, .019, .014), M, .0025)
    M[:3, 3] -= M[:3, 2] * .003
    one = [piece(v, f, "toon_metal", "#a9a3a0", W, ink=.8, resp=1, smooth=40)]
    a, b = world(Hair.at(90, 94, 13))[0], world(A(115, -9, 34))[0]
    y = frame((a + b) / 2, unit(A(.80, -.60, .12)), b - a)
    v, f = box((.0190, np.linalg.norm(b - a) + .004, .0070), y, .0016)
    one.append(piece(v, f, "toon_leather", "#f3f1ea", W, ink=.7, resp=1, smooth=35))
    y2 = y.copy()
    y2[:3, 3] += y[:3, 2] * .0032
    v, f = box((.0090, .016, .0012), y2)
    one.append(piece(v, f, "toon_leather", "#1d1c20", W, ink=0, resp=.4, smooth=30))
    # fork that holds the cup
    Mc = cup_frame()
    t = np.radians(np.linspace(38, 142, 9))
    arc = np.stack([.0440 * .93 * np.cos(t), .0440 * 1.10 * np.sin(t), 0 * t + .0075], 1)
    v, f = tube(place(arc, Mc), .0030, 6, Mc[:3, 2], 1.3)
    one.append(orient(piece(v, f, "toon_metal", "#c9c4bb", W, ink=.6, resp=1)))
    return out + [both(p, rig) for p in one]


def visor(rig):
    """Narrow curved glass, flipped up onto the hair. Bone `visor` turns it down in front of the eyes (about -62 degrees)."""
    W = rig.one("visor")
    out = []
    az = np.linspace(-46, 46, 13)

    def at(a, z, lift):
        return Hair.at(a, z, lift)
    # stowed close to the band: a narrow dark strip
    lo, hi = 139 - 13 * (np.abs(az) / 46) ** 2, 152 - 19 * (np.abs(az) / 46) ** 2
    rows, cols = [], []
    for k, l in ((0, 11), (.33, 13.0), (.67, 13.0), (1, 11)):
        rows.append(at(az, lerp(lo, hi, k), l))
        cols.append(mix("#1d242b", "#3c4c54", np.full(13, k) * .8 + .1 * np.cos(np.radians(az * 3))))
    v = world(np.concatenate(rows))
    f = grid_faces(13, 4)
    g = piece(v, f, "toon_metal", np.concatenate(cols), W, ink=.8, resp=1, smooth=180, ao=1)
    back = piece(v - 0, [q[::-1] for q in f], "toon_metal", "#11161b", W, ink=0, resp=.4, smooth=180, ao=1)
    from charkit import face_normals
    if face_normals(v, f)[7 + 13] @ A(0, -1, .3) < 0:
        g["f"], back["f"] = back["f"], g["f"]
    out += [g, back]
    edge = np.vstack([rows[0], rows[1][-1:], rows[2][-1:], rows[3][::-1], rows[2][:1], rows[1][:1], rows[0][:1]])
    v, f = tube(world(edge), .0019, 4, unit(world(edge) - world(A(0, -12, 90))[0]), caps=False)
    out.append(orient(piece(v, f, "toon_metal", "#55535a", W, ink=.5, resp=1)))
    # arms back to the hinge above the cups
    arm = [rows[1][-1], Hair.at(72, 88, 12), Hair.at(82, 62, 13), HINGE + A(6, 2, 2)]
    P = resample(spline(np.array(arm), 6), 7)
    v, f = tube(world(P), np.linspace(.0026, .0036, 7), 5, (0, 0, 1), 1.)
    out.append(both(orient(piece(v, f, "toon_metal", "#3a383f", W, ink=.6, resp=1)), rig))
    M = frame(world(HINGE + A(0, 0, 0))[0], (1, 0, 0), (0, 0, 1))
    v, f = lathe([(.0085, 0), (.0085, .009), (.0070, .0105), (.0035, .0105), (0, .0112)], 12, M)
    out.append(both(piece(v, f, "toon_metal", BRASS, W, ink=.6, resp=1, smooth=40), rig))
    return out


def build(kit):
    rig = kit.rig
    W = rig.one("Head")
    for p in [both(c, rig) for c in cups(rig, W)] + band(rig, W) + visor(rig):
        kit.add("kite_headset", p)


def bones(B):
    h = world(HINGE)[0] * A(0, 1, 1)
    B["visor"] = (tuple(h), tuple(h + A(0, -.06, .08)), "Head", (1, 0, 0))
