"""Harness, belt, pouches, thigh straps, holster and the crystal pendant."""
import numpy as np

from charkit import A, box, curve, frame, grid_faces, lathe, lerp, mirror, mix, piece, place, prism, resample, rgb, spline, sstep, strip, tube, unit, both
from kite_body import (BRASS, BRASS_DK, GUN, LEATHER, LEATHER_DK, SILVER, buckle_at, fw, leg_at, leg_w, line_on, orient, suit_at, suit_path, torso_w)

HARNESS, HARNESS_LT = "#3d2b28", "#55403a"
PEND_TOP = A(0, 0, 1.372)


def loop_strap(rig, a, z, width, off, thick, col, W, mat="toon_leather", rows=None):
    """Closed strap on the suit; a: angles, z: one height or one per angle."""
    z = np.broadcast_to(np.asarray(z, float), a.shape)
    r = []
    for d, h in ((0., -1), (thick, -.86), (thick * 1.1, 0), (thick, .86), (0., 1)):
        r.append(suit_at(a, z + h * width / 2, off + d))
    v = np.stack(r, 1).reshape(-1, 3)
    n = len(a)
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i * 5 + k, j * 5 + k, j * 5 + k + 1, i * 5 + k + 1) for k in range(4)]
    return piece(v, f, mat, col, W(v), ink=.8, resp=.9, smooth=40, uv=np.stack([np.repeat(np.linspace(0, .8, n), 5), np.tile(np.linspace(0, width, 5), n)], 1))


def stud(p, n, r, col, w, h=.55, segs=8, ink=.3):
    v, f = lathe([(r, 0), (r, r * .25), (r * .7, r * h), (0, r * h * 1.15)], segs, frame(p, n))
    return piece(v, f, "toon_metal", col, w, ink=ink, resp=1, smooth=50)


def on_suit(a, z, off=0.):
    P, N = suit_path([(a, z - .004), (a, z), (a, z + .004)], 3, off)
    return P[1], N[1]


def harness(rig):
    W = lambda v: torso_w(rig, v, 0)
    out = []
    # from the collar to the pendant
    P, N = suit_path([(66, 1.428), (52, 1.412), (38, 1.392), (21, 1.376), (11, 1.366)], 12, .0016)
    v, f = strip(P, .0105, N, 0, .0030)
    out.append(both(orient(piece(v, f, "toon_leather", "#3a3a40", W(v), ink=.7, resp=.8, smooth=35, uv=np.stack([v[:, 0], v[:, 2]], 1))), rig))
    out.append(both(stud(P[-3] + N[-3] * .003, N[-3], .0052, BRASS, W(P[-3:-2])), rig))
    # ring that carries the pendant on both straps
    for s in (1, -1):
        c = P[-1] * A(s, 1, 1) + N[-1] * A(s, 1, 1) * .005 + A(-s * .004, 0, -.003)
        t = np.linspace(0, 2 * np.pi, 13)
        v, f = tube(c + np.stack([.0072 * np.cos(t), 0 * t - .002 * np.sin(t), .0078 * np.sin(t)], 1), .0016, 5, (0, -1, 0), caps=False)
        out.append(orient(piece(v, f, "toon_metal", BRASS, W(c[None]), ink=.4, resp=1)))
    # below the bust, round the back
    a = np.linspace(0, 360, 41)[:-1]
    z = 1.207 + .004 * np.cos(np.radians(a)) + .010 * sstep(60, 150, np.abs((a + 180) % 360 - 180))
    out.append(loop_strap(rig, a, z, .0165, .0012, .0028, HARNESS, W))
    # braces: plate with snap, strap, buckle, down to the belt
    pts = [(39, 1.212), (36, 1.175), (33, 1.135), (34, 1.10), (36, 1.062)]
    P, N = suit_path(pts, 14, .0012)
    v, f = strip(P, .0098, N, 0, .0030)
    out.append(both(orient(piece(v, f, "toon_leather", HARNESS, W(v), ink=.7, resp=.8, smooth=35, uv=np.stack([v[:, 0], v[:, 2]], 1))), rig))
    o, n = on_suit(38, 1.186, .0030)
    m = frame(o, n, (0, 0, 1))
    shape = [(-.0165, .020), (-.0165, -.010), (-.0125, -.020), (-.006, -.0245), (.006, -.0245), (.0125, -.020), (.0165, -.010), (.0165, .020)]
    v, f = prism(shape, .0042, m, .0010)
    out.append(both(piece(v, f, "toon_leather", "#2f2c31", W(v), ink=.7, resp=.8, smooth=30), rig))
    q = place([(0, .002, .0042)], m)[0]
    out.append(mirror(stud(q, n, .0092, "#d5d7dc", W(q[None]), segs=12), rig))                     # snap on her right
    t = np.linspace(0, 2 * np.pi, 15)
    v, f = tube(place(np.stack([.0082 * np.cos(t), .002 + .0082 * np.sin(t), 0 * t + .0052], 1), m), .0019, 6, n, caps=False)
    out.append(orient(piece(v, f, "toon_metal", SILVER, W(q[None]), ink=.3, resp=1)))             # eyelet on her left
    q, n2 = on_suit(34.5, 1.152, .0042)
    out.append(both(stud(q, n2, .0040, BRASS, W(q[None]), segs=7, ink=0), rig))
    q, n2 = on_suit(33, 1.122, .0044)
    for p in buckle_at(rig, frame(q, n2, (0, 0, 1)), .0275, .030, SILVER, W, bar=.0024, prong=False):
        out.append(both(p, rig))
    q, n2 = on_suit(33, 1.122, .0046)
    v, f = box((.021, .0045, .0035), frame(q, n2, (0, 0, 1)), .0008)
    out.append(both(piece(v, f, "toon_metal", "#8f9299", W(v), ink=0, resp=1, smooth=30), rig))
    q, n2 = on_suit(34.5, 1.088, .0042)
    out.append(both(stud(q, n2, .0036, "#d5d7dc", W(q[None]), segs=7, ink=0), rig))
    return out


def belt(rig):
    W = lambda v: torso_w(rig, v, 0)
    out = []
    a = np.linspace(0, 360, 37)[:-1]
    zb = 1.040
    z = zb + .006 * np.cos(np.radians(a)) * -1 + .004
    out.append(loop_strap(rig, a, z, .034, .0016, .0042, LEATHER, W))
    # big buckle
    q, n = on_suit(2, zb - .002, .0062)
    M = frame(q, unit(n * A(1, 1, .2)), (0, 0, 1))
    out += buckle_at(rig, M, .056, .047, "#d4d6da", W, bar=.0038, depth=.0048)
    for ang, w_ in ((17, .011), (24, .008)):
        q, n = on_suit(ang, zb - .0015, .0040)
        v, f = box((w_, .0385, .0055), frame(q, n, (0, 0, 1)), .0012)
        out.append(piece(v, f, "toon_leather", LEATHER_DK, W(v), ink=.5, resp=.8, smooth=30))
    for ang in (-17, -24, -52):
        q, n = on_suit(ang, zb - .001, .0062)
        v, f = lathe([(.0022, 0), (.0016, .0004), (0, .0002)], 6, frame(q, n))
        out.append(piece(v, f, "toon_leather", "#150d0b", W(q[None]), ink=0, resp=.2))
    # tabs with studs; from them straps run down to the thighs
    q, n = on_suit(37, zb - .004, .0050)
    M = frame(q, n, (.16, 0, 1))
    shape = [(-.017, .022), (-.020, -.012), (-.010, -.030), (.012, -.033), (.020, -.014), (.017, .022)]
    v, f = prism(shape, .0046, M, .0012)
    out.append(both(piece(v, f, "toon_leather", "#4a2f27", W(v), ink=.7, resp=.9, smooth=30), rig))
    q = place([(0, .002, .0046)], M)[0]
    out.append(both(stud(q, n, .0078, "#d5d7dc", W(q[None]), segs=11), rig))
    return out


def thighs(rig):
    """Loops round both thighs, hangers to the belt, holster on her right leg."""
    LW = lambda v: leg_w(rig, v)
    out = []
    n = 20
    a = np.linspace(0, 360, n + 1)[:-1]
    for z0, tilt, w in ((.760, .010, .026), (.690, .004, .020)):
        r = []
        z = z0 + tilt * np.sin(np.radians(a))
        for d, h in ((.0005, -1), (.0042, -.85), (.0042, .85), (.0005, 1)):
            r.append(leg_at(a, z + h * w / 2, d)[0])
        v = np.stack(r, 1).reshape(-1, 3)
        f = [(i * 4 + k, ((i + 1) % n) * 4 + k, ((i + 1) % n) * 4 + k + 1, i * 4 + k + 1) for i in range(n) for k in range(3)]
        out.append(both(piece(v, f, "toon_leather", LEATHER, LW(v), ink=.8, resp=.9, smooth=40, uv=np.stack([np.repeat(a / 360 * .5, 4), np.tile(np.linspace(0, w, 4), n)], 1)), rig))
        q, nn = leg_at(28., z0 + tilt * .47, .0048)
        for p in buckle_at(rig, frame(q, nn, (0, 0, 1)), .026, w * 1.35, BRASS, LW, bar=.0024):
            out.append(both(p, rig))
    # hangers: belt tab -> outside of the thigh
    P0, N0 = suit_path([(41, 1.018), (50, .985), (60, .955), (70, .925)], 8, .0016)
    P1, N1 = leg_at(np.array([78., 84, 88]), np.array([.880, .830, .772]), .002)
    P = resample(spline(np.vstack([P0[::2], P0[-1:], P1]), 5), 16)
    N = unit(P - A(.082, .006, 0) * A(1, 1, 0) - A(0, 0, 1) * P[:, 2:3])
    k = sstep(.99, .90, P[:, 2])[:, None]
    N = unit(np.repeat(N0[:1], 16, 0) * (1 - k) + N * k)
    v, f = strip(P, .0100, N, .0012, .0036)
    w = torso_w(rig, v, 0) * (1 - np.repeat(k, 4, 0)) + LW(v) * np.repeat(k, 4, 0)
    out.append(both(orient(piece(v, f, "toon_leather", LEATHER, w, ink=.8, resp=.9, smooth=35, uv=np.stack([v[:, 1], v[:, 2]], 1))), rig))
    # ---- holster (built on the left leg, delivered on her right)
    o, nn = leg_at(94., .742, .012)
    M = frame(o, nn, (.0, -.10, 1))
    h = []
    shape = [(-.024, .052), (-.027, .010), (-.021, -.060), (-.015, -.088), (.010, -.088), (.017, -.060), (.024, .010), (.030, .052)]
    v, f = prism(shape, .027, M, .005)
    h.append(piece(v, f, "toon_leather", "#5a3829", LW(v), ink=1, resp=.9, smooth=40, uv=np.stack([v[:, 1], v[:, 2]], 1)))
    v, f = prism([(x * 1.10, y * 1.04 - .0005) for x, y in [(-.0235, -.062), (-.018, -.088), (.012, -.088), (.0195, -.062)]], .0295, M, .003)
    h.append(piece(v, f, "toon_metal", BRASS, LW(v), ink=.6, resp=1, smooth=30))
    v, f = prism([(-.030, .018), (-.031, .034), (.034, .034), (.033, .018)], .0305, M, .002)
    h.append(piece(v, f, "toon_leather", LEATHER_DK, LW(v), ink=.6, resp=.8, smooth=30))
    q = place([(.002, .026, .0305)], M)[0]
    h.append(stud(q, nn, .0058, BRASS, LW(q[None])))
    # signal pistol: grip, frame, hammer
    G = M @ frame((-.004, .052, .0135), (-.42, 1, 0), (0, 0, 1))
    for sz, off, c, mt in (((.030, .019, .030), (.0, 0, .008), GUN, "toon_metal"), ((.021, .017, .056), (-.006, 0, .044), "#6a4128", "toon_leather"), ((.025, .020, .010), (-.006, 0, .074), BRASS, "toon_metal")):
        M2 = np.eye(4)
        M2[:3, 3] = off
        v, f = box(sz, G @ M2, .003)
        h.append(piece(v, f, mt, c, LW(v), ink=.8, resp=1, smooth=40))
    G2 = G.copy()
    G2[:3, 3] = place([(.017, 0, .022)], G)[0]
    v, f = box((.008, .006, .020), G2, .0012)
    h.append(piece(v, f, "toon_metal", "#9a9da5", LW(v), ink=.4, resp=1, smooth=30))
    out += [mirror(x, rig) for x in h]
    # small case on her left thigh
    o, nn = leg_at(96., .730, .0042)
    M = frame(o, nn, (0, -.06, 1))
    out += pouch(rig, M, (.046, .064, .024), "#4f3a30", LW, "toon_leather")
    return out


def pouch(rig, M, size, col, W, mat, lid=.42, trim=BRASS):
    """Case with lid, stud and back plate. M: +Z away from the body, +Y up."""
    w, h, d = size
    out = []

    def at(x, y, z):
        m = M.copy()
        m[:3, 3] = place([(x, y, z)], M)[0]
        return m
    v, f = box((w, h, d), at(0, 0, d / 2), min(w, h) * .13, .94)
    out.append(piece(v, f, mat, mix(col, "#000000", .12), W(v), ink=1, resp=.9, smooth=40, uv=np.stack([v[:, 0], v[:, 2]], 1)))
    v, f = box((w * 1.07, h * lid, d * 1.10), at(0, h * (.5 - lid / 2) + .0015, d * .55), min(w, h) * .13, .95)
    out.append(piece(v, f, mat, col, W(v), ink=.9, resp=1, smooth=40, uv=np.stack([v[:, 0], v[:, 2]], 1)))
    q = place([(0, h * (.5 - lid) + h * .12, d * 1.10)], M)[0]
    out.append(stud(q, M[:3, 2], .0052, trim, W(q[None]), segs=9))
    return out


def pouches(rig):
    W = lambda v: torso_w(rig, v, 0)
    out = []
    # her right: two brass-coloured cases, the front one larger
    for a, z, s, c in ((-60, 1.005, (.052, .072, .034), "#c29a3c"), (-90, 1.012, (.046, .060, .036), "#a98433")):
        o, n = on_suit(a, z, .0060)
        n = unit(n * A(1, 1, 0))
        out += pouch(rig, frame(o, n, (0, 0, 1)), s, c, lambda v: np.repeat(torso_w(rig, o[None], 0), len(v), 0), "toon_metal", trim="#6b4c1c")
        # wire handle at the side
        M = frame(o, n, (0, 0, 1))
        sx = -1
        t = np.linspace(-np.pi / 2, np.pi / 2, 7)
        v, f = tube(place(np.stack([sx * (s[0] * .5 + .008 * np.cos(t)), .012 * np.sin(t) - .010, 0 * t + s[2] * .5], 1), M), .0018, 5, n)
        out.append(orient(piece(v, f, "toon_metal", BRASS, torso_w(rig, o[None], 0), ink=.3, resp=1)))
    # her left: dark instrument case, leather pouch behind
    o, n = on_suit(70, 1.000, .0060)
    n = unit(n * A(1, 1, 0))
    out += pouch(rig, frame(o, n, (0, 0, 1)), (.036, .082, .028), "#35464b", lambda v: np.repeat(torso_w(rig, o[None], 0), len(v), 0), "toon_metal", lid=.25, trim=SILVER)
    for a in (128, -130):
        o, n = on_suit(a, 1.008, .0060)
        n = unit(n * A(1, 1, 0))
        w0 = torso_w(rig, o[None], 0)
        out += pouch(rig, frame(o, n, (0, 0, 1)), (.056, .054, .026), "#5d3d30", lambda v: np.repeat(w0, len(v), 0), "toon_leather")
    return out


def pendant(rig):
    """Two stacked crystals in a brass clamp: the same design as items/aether_core, flat enough to wear."""
    out = []
    y = min(suit_at(a, z)[1] for a in (0, 12, -12, 20, -20) for z in (1.24, 1.27, 1.30, 1.33))
    O = A(0, y - .013, 1.204)
    flat = .62

    def W(v):
        t = (PEND_TOP[2] - v[:, 2]) / .084
        return rig.chain(["pendant_1", "pendant_2"], np.clip(t, 0, 2))

    def stone(prof, tw=0.):
        segs = 8
        v, f = lathe(prof, segs)
        k = np.radians(tw)
        v = np.stack([v[:, 0] * np.cos(k) - v[:, 1] * np.sin(k), v[:, 0] * np.sin(k) + v[:, 1] * np.cos(k), v[:, 2]], 1) * A(1, flat, 1) + O
        u = np.stack([v[:, 0], v[:, 2]], 1)
        # facet bands: bright crown, saturated waist, deeper foot (per ring along the profile)
        cs, i = [], 0
        for r, z in prof:
            n = 1 if r < 1e-7 else segs
            h = (z - prof[0][1]) / max(prof[-1][1] - prof[0][1], 1e-6)
            cs += [mix("#0d9fc0", "#18d8e8", .35 + .5 * np.sin(np.pi * h)), ] * 0
            band = mix("#12b9bd", "#19d3cf", np.clip(np.sin(np.pi * h) * 1.35, 0, 1))
            cs += [band] * n
            i += n
        return piece(v, f, "toon_crystal", np.array(cs[:len(v)]), W(v), ink=0, resp=1, smooth=5, uv=u, ao=1)
    out.append(stone([(0, .002), (.0130, .010), (.0218, .026), (.0228, .046), (.0212, .062), (.0138, .076), (0, .084)]))
    out.append(stone([(0, .084), (.0098, .094), (.0178, .106), (.0192, .122), (.0150, .140), (.0082, .154), (0, .172)]))

    def bar(pts, r, sq=1.25, ends=True, col=BRASS):
        p = np.array(pts)
        v, f = tube(p * A(1, 1, 1) + O, r, 4, (0, -1, 0), sq, ends, np.pi / 4)
        return orient(piece(v, f, "toon_metal", col, W(v), ink=.7, resp=1, smooth=30))
    for s in (1, -1):
        # upper claw: along the lower edge of the small stone, then round the waist into the lower clamp
        out.append(bar([(s * .0240, -.002, .142), (s * .0238, -.003, .124), (s * .0130, -.006, .100), (s * .0088, -.008, .088)], [.0058, .0072, .0078, .0074]))
        out.append(bar([(s * .0062, -.008, .088), (s * .0158, -.006, .080), (s * .0240, -.004, .070), (s * .0262, -.003, .056)], [.0074, .0072, .0072, .0072]))
        out.append(bar([(s * .0266, -.002, .046), (s * .0250, -.003, .032), (s * .0144, -.003, .0135), (s * .0030, -.002, -.0038)], [.0068, .0064, .0056, .0026]))
        m = np.eye(4)
        m[:3, 3] = O + A(s * .0320, -.001, .054)
        v, f = box((.0165, .0210, .028), m, .0032)
        out.append(piece(v, f, "toon_metal", "#c2922f", W(v), ink=.8, resp=1, smooth=30, uv=np.stack([v[:, 1], v[:, 2]], 1)))
    m = np.eye(4)
    m[:3, 3] = O + A(0, -.0075, .0875)
    v, f = box((.0265, .0140, .0125), m, .0030)
    out.append(piece(v, f, "toon_metal", BRASS, W(v), ink=.6, resp=1, smooth=30))
    # back plate towards the suit
    m[:3, 3] = O + A(0, .0095, .075)
    v, f = box((.016, .006, .10), m, .0015)
    out.append(piece(v, f, "toon_metal", BRASS_DK, W(v), ink=0, resp=.6, smooth=30))
    # side straps to the chest band
    P, N = suit_path([(14, 1.262), (24, 1.250), (36, 1.234), (52, 1.220)], 8, .0016)
    P[0] = O + A(.034, .004, .052)
    P = resample(spline(P[[0, 2, 4, 7]], 6), 8)
    v, f = strip(P, .0058, N, .0006, .0026)
    k = sstep(.030, .055, v[:, 0])[:, None]
    out.append(both(orient(piece(v, f, "toon_leather", HARNESS, W(v) * (1 - k) + torso_w(rig, v, 0) * k, ink=.6, resp=.8, smooth=35)), rig))
    return out


def build(kit):
    rig = kit.rig
    for p in harness(rig) + belt(rig) + pouches(rig) + thighs(rig) + pendant(rig):
        kit.add("kite_gear", p)


def bones(B):
    y = -.128
    B["pendant_1"] = ((0, y, 1.372), (0, y, 1.288), "UpperChest")
    B["pendant_2"] = ((0, y, 1.288), (0, y, 1.204), "pendant_1")
