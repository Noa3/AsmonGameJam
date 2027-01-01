"""Body under the jacket: suit torso with collar, trousers, boots, hands with fingerless gloves.

World metres; f = forward (= -Y). Also holds the weight fields that every layer of clothing shares, so that belt,
harness and jacket move with the suit below them.
"""
import numpy as np

import kite_rig as RG
from charkit import (A, both, box, curve, face_normals, frame, frames, gauss, grid_faces, join, lathe, lerp, mirror, mix, piece, place, prism, resample,
                     rgb, spline, sstep, strip, tube, unit, weld)

SUIT, SUIT_LT, SUIT_DK, SEAM = "#31323d", "#424453", "#23242e", "#15151c"
TROUSER = "#2a2b35"
BOOT, BOOT_DK, SOLE = "#6b4229", "#4b2c1d", "#241a18"
BRASS, BRASS_DK, SILVER, GUN = "#c9993f", "#8a6224", "#c3c6cc", "#4a4d55"
LEATHER, LEATHER_DK = "#54352a", "#3a241e"
GLOVE, GLOVE_LT = "#2c2a30", "#4a4648"
SKIN, SKIN_WARM = "#fbcfb6", "#f2a58a"


def fw(x, f, z):
    return np.stack(np.broadcast_arrays(np.asarray(x, float), -np.asarray(f, float), np.asarray(z, float)), -1)


# ------------------------------------------------------------------ weight fields
def torso_w(rig, p, arms=1.):
    """Blend along the spine by height, hips into the legs, shoulder region into clavicle and arm."""
    x, z = p[:, 0], p[:, 2]
    names = ["Hips", "Spine", "Chest", "UpperChest", "Neck"]
    joints = [(1.06, .035), (1.17, .035), (1.285, .035), (1.442, .020)]
    w = {n: np.ones(len(p)) for n in names}
    for i, (j, h) in enumerate(joints):
        t = sstep(j - h, j + h, z)
        for k, n in enumerate(names):
            w[n] = w[n] * ((1 - t) if k <= i else t)
    leg = sstep(.985, .865, z + .25 * np.abs(x) * 0) * .9
    left = sstep(-.02, .02, x)
    parts = [(n, v * (1 - leg)) for n, v in w.items()] + [("LeftUpperLeg", leg * left), ("RightUpperLeg", leg * (1 - left))]
    W = rig.mixw(parts)
    if arms:
        ax = np.abs(x)
        k = sstep(1.27, 1.40, z)
        sh = sstep(.045, .125, ax) * k * .75
        ar = sstep(.118, .205, ax) * k * arms
        for s, m in (("Left", x > 0), ("Right", x <= 0)):
            a, b = (sh * (1 - ar) * m)[:, None], (ar * m)[:, None]
            W = W * (1 - a - b) + rig.one(s + "Shoulder") * a + rig.one(s + "UpperArm") * b
    return W


def leg_w(rig, p, side="Left"):
    """Weights of her left leg (mirror for the right)."""
    z = p[:, 2]
    hip = sstep(.985, .865, z) * .9 + .1 * sstep(.90, .82, z)
    knee = sstep(.545, .455, z)
    return rig.mixw([("Hips", 1 - hip), (side + "UpperLeg", hip * (1 - knee)), (side + "LowerLeg", hip * knee)])


def arm_s(p):
    """Place along the left arm: 0 shoulder, 1 elbow, 2 wrist, 3 end of the palm."""
    p = np.asarray(p, float)
    a = (p - RG.SHOULDER) @ RG.ARM / RG.L_UP
    b = (p - RG.ELBOW) @ RG.FORE / RG.L_LOW
    c = (p - RG.WRIST) @ RG.H_D / RG.L_HAND
    return np.where(a < 1, np.minimum(a, 1), np.where(b < 1, 1 + np.clip(b, 0, 1), 2 + np.clip(c, 0, 1)))


def arm_w(rig, p, root=None):
    """Left arm. root: weights at the armhole, blended in over the first centimetres."""
    s = arm_s(p)
    e, h = sstep(.84, 1.16, s), sstep(1.88, 2.12, s)
    w = rig.mixw([("LeftUpperArm", 1 - e), ("LeftLowerArm", e * (1 - h)), ("LeftHand", e * h)])
    if root is not None:
        k = sstep(.0, .36, s)[:, None]
        w = root * (1 - k) + w * k
    return w


# ------------------------------------------------------------------ suit
SUIT_SEC = curve([  # z, half width, front, back, centre forward
    (.840, .150, .078, .100, -.006), (.880, .163, .086, .112, -.006), (.930, .168, .090, .113, -.006), (.980, .158, .091, .101, -.004), (1.03, .137, .087, .087, -.002),
    (1.075, .120, .083, .078, .0), (1.11, .1135, .082, .075, .002), (1.15, .117, .086, .078, .002), (1.20, .126, .092, .084, .0), (1.25, .134, .093, .090, -.002),
    (1.30, .140, .090, .094, -.004), (1.35, .141, .082, .095, -.006), (1.39, .128, .071, .088, -.009), (1.42, .095, .060, .074, -.011),
    (1.436, .066, .056, .062, -.011), (1.450, .0575, .0545, .0580, -.009), (1.490, .0560, .0545, .0570, -.006), (1.51, .0560, .0545, .0570, -.006)])


def suit_at(a, z, off=0.):
    """Point on the suit: a degrees from the front (+ = her left), z height."""
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
    rx, rf, rb, c = np.moveaxis(SUIT_SEC(z), -1, 0)
    t = np.radians(a)
    s, k = np.sin(t), np.cos(t)
    n = np.where(z > 1.44, 2., 2.25)
    q = (np.abs(s) ** n + np.abs(k) ** n) ** (-1 / n)
    r = np.where(k >= 0, rf, rb)
    x, f = rx * s * q, c + r * k * q
    ax = np.abs(x)
    bust = .036 * np.exp(-((ax - .064) / .050) ** 2 - ((z - 1.272) / np.where(z < 1.272, .046, .066)) ** 2)
    f = f + np.where(k > 0, bust * np.clip(k * 1.6, 0, 1), 0)
    f = f - np.where(k > 0, .006 * gauss(ax, .016) * gauss(z - 1.28, .06), 0)
    seat = .012 * np.exp(-((ax - .075) / .05) ** 2 - ((z - .915) / .055) ** 2)
    f = f - np.where(k < 0, seat, 0)
    f = f + np.where(k < 0, .010 * gauss(ax, .022) * sstep(1.0, 1.12, z) * sstep(1.42, 1.3, z), 0)      # groove of the spine
    p = fw(x, f, z)
    if np.any(off):
        rx2 = np.stack([x / rx ** 2, -(f - c) / r ** 2, 0 * x], -1)
        p = p + unit(rx2) * np.asarray(off, float)[..., None]
    return p


def line_on(path, half, lift, col, w, mat="toon_cloth", up=None, thick=0., ink=0., **kw):
    """Seam, strap or piping along a path of (point, normal) pairs."""
    P, N = path
    v, f = strip(P, half, N, lift, thick)
    return piece(v, f, mat, col, w(v) if callable(w) else w, ink=ink, smooth=40, **kw)


def torso(rig):
    n = 36
    zs = [.905, .935, .965, .995, 1.025, 1.055, 1.085, 1.11, 1.135, 1.16, 1.185, 1.208, 1.228, 1.248, 1.268, 1.288, 1.31, 1.335, 1.36, 1.385, 1.405, 1.422, 1.436, 1.450]
    a = 360 * np.arange(n) / n
    # columns are closer in front, where the jacket is open
    a = a - 9 * np.sin(np.radians(2 * a)) - 0 * a
    rows = [suit_at(a, z) for z in zs]
    v = np.concatenate(rows)
    # the back under the jacket is never seen
    f = grid_faces(n, len(zs), True, skip=lambda i, j: 11 <= i < 25 and 1.17 < zs[j] < 1.40)
    c = mix(SUIT, SUIT_DK, sstep(40, 100, np.abs((np.tile(a, len(zs)) + 180) % 360 - 180)) * .6)
    c = np.where((v[:, 2] < 1.04)[:, None], rgb(TROUSER), c)
    return piece(v, f, "toon_cloth", c, torso_w(rig, v), ink=.9, resp=1., uv=np.stack([np.tile(a, len(zs)) / 360 * .8, v[:, 2]], 1))


def suit_path(pts, n=14, off=.0006):
    """Path through (angle, z) points on the suit with its normals."""
    q = spline(np.array(pts, float), 8)
    q = resample(q * A(.0022, 1), n) / A(.0022, 1)
    p = suit_at(q[:, 0], q[:, 1])
    e = .4
    du = suit_at(q[:, 0] + e, q[:, 1]) - suit_at(q[:, 0] - e, q[:, 1])
    dz = suit_at(q[:, 0], q[:, 1] + .002) - suit_at(q[:, 0], q[:, 1] - .002)
    N = unit(np.cross(du, dz))
    return p + N * off, N


def suit_details(rig):
    W = lambda v: torso_w(rig, v)
    out = []
    # collar: thick band with piping, closing flap and brass stud
    zs = [1.440, 1.444, 1.466, 1.484, 1.4885, 1.486, 1.46]
    off = [.0012, .0042, .0040, .0040, .0015, -.0015, -.0020]
    a = 360 * np.arange(28) / 28
    rows = []
    for z, o in zip(zs, off):
        zz = z - .005 - .015 * np.cos(np.radians(a)) * sstep(1.44, 1.487, z)
        rows.append(suit_at(a, zz, o))
    v = np.concatenate(rows)
    c = np.repeat([0, 0, .2, .2, .6, 0, 0], 28)
    w = rig.mixw([("UpperChest", 1 - sstep(1.436, 1.466, v[:, 2])), ("Neck", sstep(1.436, 1.466, v[:, 2]))])
    out.append(piece(v, grid_faces(28, len(zs), True), "toon_cloth", mix(SUIT, SUIT_LT, c), w, ink=.8, resp=.6, smooth=60))
    # flap in front of the collar
    zf = np.linspace(1.431, 1.464, 4)
    p = suit_at(np.zeros(4), zf, .0045)
    v, f = strip(p, .0105, A(0, -1, .15), 0, .0022)
    out.append(piece(v, f, "toon_cloth", SUIT_LT, rig.one("Neck"), ink=.6, smooth=30, resp=.6))
    v, f = lathe([(.0052, 0), (.0052, .0016), (.0036, .003), (0, .0034)], 10, frame(suit_at(0., 1.453, .0066), (0, -1, .1)))
    out.append(piece(v, f, "toon_metal", BRASS, rig.one("Neck"), ink=.5, resp=1, smooth=50))
    # zip from the collar to the belt: silver line on a dark tape
    z = np.linspace(1.432, 1.045, 34)
    P = suit_at(0 * z, z, .0006)
    N = np.tile(A(0, -1, 0), (34, 1))
    out.append(line_on((P, N), .0055, .0004, SEAM, W))
    z = np.linspace(1.402, 1.05, 70)
    P = suit_at(0 * z, z, .0014)
    v, f = strip(P, .0021 * (1 + .45 * (np.arange(70) % 2)), np.tile(A(0, -1, 0), (70, 1)), .0006)
    out.append(piece(v, f, "toon_metal", mix("#8f939b", SILVER, np.repeat(np.arange(70) % 2, 2)), W(v), ink=0, resp=1))
    # puller with ring
    v, f = tube(suit_at(0., 1.405, .0045) + np.stack([.0072 * np.cos(q := np.linspace(0, 2 * np.pi, 13)), 0 * q, .0085 * np.sin(q)], 1), .0017, 5, (0, -1, 0), caps=False)
    out.append(piece(v, f, "toon_metal", SILVER, W(v), ink=.4, resp=1))
    v, f = box((.0062, .003, .026), frame(suit_at(0., 1.383, .0045), (0, .10, 1), (0, -1, 0)), .0008)
    out.append(piece(v, f, "toon_metal", "#8b8f98", W(v), ink=.4, resp=1, smooth=30))
    # seams
    for pts in ([(0, 1.447), (24, 1.432), (48, 1.41), (70, 1.385)], [(37, 1.40), (36, 1.33), (35, 1.27), (37, 1.215), (31, 1.15), (29, 1.10), (31, 1.055)],
                [(62, 1.34), (64, 1.27), (66, 1.2), (62, 1.12), (63, 1.06)], [(0, 1.345), (16, 1.344), (34, 1.338), (56, 1.33)], [(150, 1.42), (148, 1.3), (152, 1.18), (156, 1.06)],
                [(180, 1.44), (180, 1.3), (180, 1.18), (180, 1.06)], [(40, .985), (52, .955), (62, .935), (78, .925)]):
        q = suit_path(pts, 16)
        s = line_on(q, .0011, .0003, SEAM, W)
        out.append(s if pts[0][0] == 180 else both(s, rig))
    return out


LEG_SEC = curve([(.20, .046, .046, .052, .094, -.016), (.28, .049, .048, .058, .093, -.013), (.34, .053, .051, .066, .092, -.010), (.40, .0555, .053, .068, .091, -.007),
             (.455, .0545, .057, .060, .090, -.001), (.50, .0565, .063, .056, .089, .003), (.545, .060, .064, .060, .088, .002), (.60, .066, .070, .069, .087, -.001),
             (.70, .076, .081, .082, .085, -.004), (.79, .0845, .088, .094, .083, -.006), (.86, .088, .088, .102, .082, -.006)])

def leg_at(deg, z, off=0.):
    """Point and normal on her left trouser leg: deg 0 front, 90 outside."""
    deg, z = np.broadcast_arrays(np.asarray(deg, float), np.asarray(z, float))
    S = LEG_SEC(z)
    t = np.radians(deg)
    r = (np.abs(np.sin(t)) ** 2.1 + np.abs(np.cos(t)) ** 2.1) ** (-1 / 2.1)
    P = fw(S[..., 3] + S[..., 0] * np.sin(t) * r, S[..., 4] + np.where(np.cos(t) > 0, S[..., 1], S[..., 2]) * np.cos(t) * r, z)
    N = unit(fw(np.sin(t), np.cos(t), 0 * z))
    return P + N * np.asarray(off, float)[..., None], N


def legs(rig):
    """Pelvis below the torso grid and the left trouser leg, mirrored."""
    n = 36
    a = 360 * np.arange(n) / n
    a = a - 9 * np.sin(np.radians(2 * a))
    top = suit_at(a, .905)[:19]                       # front middle ... back middle over her left side
    k = 5
    t = np.linspace(0, 1, k + 2)[1:-1]
    fr, bk = .058, -.082
    mid = fw(0 * t, lerp(bk, fr, t), .858 - .008 * np.sin(np.pi * t))
    z1 = .880
    r1 = suit_at(a, z1)[:19].copy()
    r1[0], r1[-1] = fw(0., .074, .876), fw(0., -.100, .880)
    # leg rings, 24 points: 19 outside + 5 bridge points
    sec = LEG_SEC
    ring0 = np.vstack([r1, mid])
    m = len(ring0)
    c0 = A(.082, .006, .87)
    ang = np.unwrap(np.arctan2(ring0[:, 0] - c0[0], -(ring0[:, 1] - c0[1])))
    even = ang[0] + np.linspace(0, 1, m + 1)[:-1] * 2 * np.pi
    zs = [.845, .818, .775, .72, .66, .61, .575, .55, .528, .506, .484, .46, .425, .385, .345, .305]
    rows = [ring0]
    for i, z in enumerate(zs):
        rx, rf, rb, cx, cf = sec(z)
        b = sstep(0, 5, i + 1)
        th = lerp(ang, even, b)
        s, q = np.sin(th), np.cos(th)
        r = (np.abs(s) ** 2.1 + np.abs(q) ** 2.1) ** (-1 / 2.1)
        x, f = cx + rx * s * r, cf + np.where(q > 0, rf, rb) * q * r
        # folds behind and above the knee, stacked folds over the boot
        d = .0030 * np.sin((z - .50) * 2 * np.pi / .034 + .9 * s) * gauss(z - .508, .035) * np.clip(.35 - q, 0, 1)
        d += .0024 * np.sin(z * 2 * np.pi / .040 + 1.3 * s) * gauss(z - .385, .045)
        d += .0022 * np.sin((z + .35 * x) * 2 * np.pi / .05) * gauss(z - .83, .04) * np.clip(q, 0, 1)
        p = fw(x + d * s, f + d * q, z + 0 * x)
        inner = np.clip(-(x - cx) / .088, 0, 1) * sstep(.75, .845, z)
        p[:, 0] = np.maximum(p[:, 0], .0035)
        p[:, 2] += .004 * inner
        rows.append(p)
    v = np.concatenate([top] + rows)
    f = grid_faces(19, 1)
    f = [(i, i + 1, 19 + i + 1, 19 + i) for i in range(18)]
    f = [q[::-1] for q in f] + [q[::-1] for q in grid_faces(m, len(rows), True, 19)]
    z = v[:, 2]
    w = leg_w(rig, v)
    w[:19] = torso_w(rig, v[:19], 0)
    mid_line = np.abs(v[:, 0]) < .012
    hip = w[:, rig.idx["LeftUpperLeg"]].copy()
    share = .5 * (1 - sstep(0, .02, v[:, 0]))
    w[:, rig.idx["RightUpperLeg"]] += hip * share * (z > .84)
    w[:, rig.idx["LeftUpperLeg"]] -= hip * share * (z > .84)
    c = mix(TROUSER, SUIT_DK, np.clip((v[:, 0] < .03) * .5, 0, 1))
    p = piece(v, f, "toon_cloth", c, w, ink=.9, resp=.4, uv=np.stack([np.arctan2(v[:, 0] - .085, -v[:, 1]) * .07, z], 1))
    out = [both(p, rig, seam=True)]
    # seams and knee pad
    def leg_line(deg, z0, z1, n=16, off=.0006):
        z = np.linspace(z0, z1, n)
        S = sec(z)
        t = np.radians(np.broadcast_to(deg, z.shape))
        r = (np.abs(np.sin(t)) ** 2.1 + np.abs(np.cos(t)) ** 2.1) ** (-1 / 2.1)
        P = fw(S[:, 3] + S[:, 0] * np.sin(t) * r, S[:, 4] + np.where(np.cos(t) > 0, S[:, 1], S[:, 2]) * np.cos(t) * r, z)
        N = unit(fw(np.sin(t), np.cos(t), 0 * z))
        return P + N * off, N
    LW = lambda q: leg_w(rig, q)
    out.append(both(line_on(leg_line(92, .84, .35, 22), .0011, .0008, SEAM, LW), rig))
    # knee: padded panel with three ribs
    rows, cs = [], []
    zz = np.linspace(.572, .438, 10)
    aa = np.linspace(-58, 58, 7)
    for j, z_ in enumerate(zz):
        S = sec(z_)
        t = np.radians(aa * (1 - .25 * abs(j - 4.5) / 4.5))
        r = (np.abs(np.sin(t)) ** 2.1 + np.abs(np.cos(t)) ** 2.1) ** (-1 / 2.1)
        o = .0015 if j in (0, 9) else .0048 + .0022 * np.cos((z_ - .505) * 2 * np.pi / .0447)
        ed = np.where(np.abs(aa) > 57, .0012, o)
        rows.append(fw(S[3] + (S[0] + ed) * np.sin(t) * r, S[4] + (S[1] + ed) * np.cos(t) * r, z_))
        cs.append(mix("#30313c", "#1f2028", np.full(7, .5 - .5 * np.cos((z_ - .505) * 2 * np.pi / .0447))))
    v = np.concatenate(rows)
    out.append(both(piece(v, [q[::-1] for q in grid_faces(7, 10)], "toon_leather", np.concatenate(cs), LW(v), ink=.5, resp=.5, uv=v[:, [0, 2]]), rig))
    out[-1]["sec"] = None
    return out


# ------------------------------------------------------------------ boots
def boots(rig):
    out = []
    n = 18
    th = 2 * np.pi * np.arange(n) / n
    cx, cf = .094, -.018

    def ring(T, B, w, e=2.5, flat=0., x=0.):
        """Section through the boot: T top/front point, B bottom/back point as (f, z), w half width."""
        T, B = np.array(T), np.array(B)
        mid, half = (T + B) / 2, (T - B) / 2
        s, c = np.sin(th), np.cos(th)
        r = (np.abs(s) ** e + np.abs(c) ** e) ** (-1 / e)
        q = mid + half * (c * r)[:, None]
        return fw(cx + x + w * s * r, cf + q[:, 0], q[:, 1])
    # shaft from the cuff down, then the foot: the section turns from level to upright
    shaft = [(.345, .066, .064, .076), (.33, .0655, .0635, .0755), (.29, .0625, .061, .0735), (.25, .057, .0585, .068), (.21, .052, .056, .060), (.175, .0485, .0545, .056),
             (.148, .047, .056, .056)]
    rows = [ring((f, z), (-b, z), w, 2.15) for z, w, f, b in shaft]
    for i, k in ((2, .002), (4, .0025), (5, .002)):
        rows[i][:, :2] += (rows[i][:, :2] - A(cx, -cf)) * k * 12 * np.sin(3 * th + i)[:, None] * .25
    foot = [((.062, .128), (-.064, .105), .0475), ((.074, .112), (-.070, .060), .047), ((.090, .100), (-.066, .024), .046), ((.108, .090), (-.030, .016), .046),
            ((.128, .080), (.030, .016), .0485), ((.150, .071), (.085, .016), .0525), ((.172, .062), (.135, .016), .0520), ((.190, .050), (.172, .017), .0450),
            ((.200, .038), (.192, .020), .0330)]
    rows += [ring(T, B, w, 2.5, x=.004 * i / 8) for i, (T, B, w) in enumerate(foot)]
    v = np.concatenate(rows)
    f = [q[::-1] for q in grid_faces(n, len(rows), True)]
    f.append(tuple(range((len(rows) - 1) * n, len(rows) * n))[::-1])
    s = np.repeat(np.arange(len(rows)), n)
    toes = sstep(.100, .145, -v[:, 1] - cf * 0 - .018 + .018)
    ank = sstep(.145, .085, v[:, 2])

    def BW(q):
        a = sstep(.150, .090, q[:, 2])
        t = sstep(.082, .118, -q[:, 1])
        return rig.mixw([("LeftLowerLeg", 1 - a), ("LeftFoot", a * (1 - t)), ("LeftToes", a * t)])
    c = mix(BOOT, BOOT_DK, .45 * (s % 2 == 0) * (s < 6) + .0)
    c = mix(BOOT, BOOT_DK, np.clip(.5 * sstep(.05, .0, v[:, 2] - .016), 0, 1))
    out.append(piece(v, f, "toon_leather", c, BW(v), ink=1, resp=.8, uv=np.stack([np.tile(th, len(rows)) * .06, v[:, 2] - v[:, 1]], 1), smooth=80))
    # inside of the cuff and its rolled edge
    e = [ring((.064 + d, z), (-.076 - d, z), .066 + d, 2.15) for d, z in ((.0005, .318), (.0050, .323), (.0050, .350), (-.002, .352), (-.008, .32))]
    vv = np.concatenate(e)
    out.append(piece(vv, [q for q in grid_faces(n, len(e), True)], "toon_leather", mix(BOOT_DK, "#2a1712", np.repeat([.2, 0, 0, .3, 1], n)), BW(vv), ink=.8, resp=.7, smooth=60))
    # sole with heel, welt line in brass
    k = 24
    t = np.linspace(0, 1, 13)
    wi = curve([(-.078, .020), (-.066, .036), (-.03, .042), (.03, .040), (.09, .050), (.14, .0545), (.175, .047), (.198, .026)])
    fs = -.078 + (.198 + .078) * (1 - np.cos(np.pi * t)) / 2
    o = np.concatenate([np.stack([cx + .003 + wi(fs), fs + cf], 1), np.stack([cx + .003 - wi(fs[::-1]), fs[::-1] + cf], 1)])
    m = len(o)

    def level(z, d=0., lift=0.):
        q = o + unit(o - A(cx + .003, .06 + cf)) * d
        return fw(q[:, 0], q[:, 1], z + lift * sstep(.15, .2, o[:, 1]))
    lv = [level(.030, -.002, .006), level(.029, .004, .006), level(.016, .0045, .004), level(.0135, .003, .004), level(.0, .003, .004)]
    vs = np.concatenate(lv)
    fa = [q[::-1] for q in grid_faces(m, len(lv), True)] + [tuple(range((len(lv) - 1) * m, len(lv) * m))]
    out.append(piece(vs, fa, "toon_leather", mix(SOLE, "#3b2a22", np.repeat([0, 1, 1, 0, 0], m)), BW(vs), ink=.8, resp=.4, smooth=35))
    # brass toe cap and heel plate: shells over the last sections
    def shell(rr, j0, j1, d):
        q = [r + unit(r - r.mean(0)) * d for r in rr]
        ids = list(range(j0, j1 + 1))
        vq = np.concatenate([r[ids] for r in q] + [q[-1].mean(0)[None]])
        m_ = len(ids)
        ff = [x[::-1] for x in grid_faces(m_, len(rr))]
        return vq, ff
    tip = [lerp(rows[-4], rows[-3], .5), rows[-3], rows[-2], rows[-1]]
    vq, ff = shell([np.roll(r, 5, 0) for r in tip], 0, 10, .0028)
    L = len(vq) - 1
    ff += [(L - 11 + i, L - 11 + i + 1, L) for i in range(10)]
    vq[L] = vq[L - 6] * .5 + vq[L] * .5 + A(0, -.003, 0)
    out.append(piece(vq, [q[::-1] if i >= len(ff) - 12 and False else q for i, q in enumerate(ff)], "toon_metal", BRASS, BW(vq), ink=.7, resp=1, smooth=70))
    # straps: two round the shaft, one over the instep
    def strap(R, width, buckle=True, col=LEATHER_DK, at=3):
        P = np.vstack([R, R[:1]])
        c0 = R.mean(0)
        N = unit(P - c0)
        ax = unit(np.cross(P[1] - P[0], N[0]))
        q = []
        for d, h in ((.0006, -1), (.0036, -.85), (.0036, .85), (.0006, 1)):
            q.append(P + N * d + ax * width / 2 * h)
        vs_ = np.stack(q, 1).reshape(-1, 3)
        fs_ = grid_faces(4, len(P))
        fn = face_normals(vs_, fs_)
        if (fn[4] @ N[1]) < 0:
            fs_ = [x[::-1] for x in fs_]
        r = [piece(vs_, fs_, "toon_leather", col, BW(vs_), ink=.6, resp=.8, smooth=35, uv=np.stack([np.repeat(np.linspace(0, .3, len(P)), 4), np.tile([0, .005, .02, .025], len(P))], 1))]
        if buckle:
            o_, nn = R[at], N[at]
            up = ax if ax[2] > 0 else -ax
            M = frame(o_ + nn * .0045, nn, up)
            r += buckle_at(rig, M, width * 1.45, width * 1.15, BRASS, BW)
        return r
    def mid_ring(i, t):
        return lerp(rows[i], rows[i + 1], t)
    for i, t_ in ((1, .8), (3, .85)):
        out += strap(mid_ring(i, t_), .020, at=3)
    out += strap(lerp(rows[8], rows[9], .2), .019, at=3)
    # lace flap in front: overlapping tongue with brass studs
    pts = [rows[i][0] for i in (1, 2, 3, 4, 5, 6, 7, 8)]
    P = resample(spline(pts, 4), 12)
    N = unit(np.gradient(P, axis=0))
    N = unit(np.cross(N, A(1, 0, 0)))
    N = N * np.sign(-N[:, 1:2] + 1e-9)
    vv, ff = strip(P, np.linspace(.020, .014, 12), N, -.002, .0042)
    out.append(piece(vv, ff, "toon_leather", BOOT_DK, BW(vv), ink=.5, resp=.7, smooth=35))
    for i in (2, 5, 8):
        for s_ in (-1, 1):
            p_ = P[i] + A(s_ * .010, 0, 0) + N[i] * .002
            vv, ff = lathe([(.0033, 0), (.0033, .001), (.0018, .0022), (0, .0024)], 7, frame(p_, N[i]))
            out.append(piece(vv, ff, "toon_metal", BRASS, BW(vv), ink=0, resp=1, smooth=50))
    return [both(p, rig) for p in out]


def buckle_at(rig, M, w, h, col, W, bar=.0022, depth=.0028, prong=True):
    """Rectangular frame buckle with a prong; M: +Z out of the strap, +Y across the strap."""
    o = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    c = min(w, h) * .16
    oct_ = lambda a, b, c: [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]
    out_, in_ = np.array(oct_(w / 2, h / 2, c)), np.array(oct_(w / 2 - 2 * bar, h / 2 - 2 * bar, c * .5))
    mid = (out_ + in_) / 2
    rows = [np.c_[out_, np.zeros(8)], np.c_[out_ * .97 + mid * .03, np.full(8, depth)], np.c_[in_ * .97 + mid * .03, np.full(8, depth)], np.c_[in_, np.zeros(8)]]
    v = place(np.concatenate(rows), M)
    f = grid_faces(8, 4, True)
    r = [piece(v, f, "toon_metal", col, W(v) if callable(W) else W, ink=.5, resp=1, smooth=40)]
    if prong:
        a = place([(-w / 2 + bar, 0, depth * .8), (0, 0, depth * 1.35), (w / 2 - bar * .5, 0, depth * 1.1)], M)
        v, f = tube(a, bar * .55, 5, M[:3, 2])
        r.append(piece(v, f, "toon_metal", col, W(v) if callable(W) else W, ink=0, resp=1))
    return r


# ------------------------------------------------------------------ hands
def hands(rig):
    out = []
    H = RG.hand
    hw = [(-.060, .0265, .0235), (-.028, .0255, .0205), (0., .0265, .0185), (.022, .0315, .0168), (.044, .0365, .0155), (.066, .0395, .0140)]
    u = np.linspace(.94, -.94, 9)

    def ring(d, w, t, arch=.0025):
        top = np.stack([u * w, t * (1 - np.abs(u) ** 3.2) ** .55 + arch * (1 - u ** 2)], 1)
        bot = np.stack([u * w, -t * (1 - np.abs(u) ** 3.2) ** .55 * .92], 1)
        q = np.vstack([top, [(-w, 0)], bot[::-1], [(w, 0)]])          # 0..8 top, 9 little side, 10..18 bottom (little -> thumb), 19 thumb side
        # heel of the thumb
        q[:, 1] -= .006 * np.exp(-((q[:, 0] - .018) / .014) ** 2) * (q[:, 1] < 0) * gauss(d - .026, .024)
        return np.array([H(d, a, b) for a, b in q])
    rows = [ring(*r) for r in hw]
    kd = curve([(-.040, .077), (-.026, .083), (-.009, .088), (.008, .091), (.026, .088), (.041, .083)])
    last = []
    for j, a in enumerate(np.concatenate([u, [-1.], u[::-1], [1.]])):
        w, t = .0400, .0125
        tt = a * w
        b = 0. if j in (9, 19) else (t * (1 - abs(a) ** 3.2) ** .55 + .003 * (1 - a * a)) * (1 if j < 9 else -.95)
        web = j in (2, 4, 6, 12, 14, 16)
        last.append(H(kd(tt) + (.0035 if web else .0), tt, b - (.0016 if web and j < 9 else 0)))
    rows.append(np.array(last))
    v = [np.concatenate(rows)]
    m = 20
    base = len(rows) * m
    faces = []
    thumb_rows = (3, 4)
    for q in grid_faces(m, len(rows), True):
        j, i = divmod(q[0], m)
        if j in (2, 3, 4)[:2] and i in (18, 19):
            continue
        faces.append(q)
    lastb = (len(rows) - 1) * m
    web_id = {}
    for k, (top, bot) in enumerate(((2, 16), (4, 14), (6, 12))):
        p = (v[0][lastb + top] + v[0][lastb + bot]) / 2 + RG.H_D * .001
        web_id[k + 1] = base
        v.append(p[None])
        base += 1
    web_id[0], web_id[4] = lastb + 19, lastb + 9
    wt = [None]

    def HW(q, d=None):
        s = (q - RG.WRIST) @ RG.H_D
        k = sstep(-.022, .016, s)
        return rig.mixw([("LeftLowerArm", 1 - k), ("LeftHand", k)])
    W = [HW(v[0])] + [rig.one("LeftHand")] * 3
    extra = []
    for i, name in enumerate(("Index", "Middle", "Ring", "Little")):
        path = RG.finger_path(name)
        t, b_ = [lastb + 2 * i + k for k in range(3)], [lastb + 18 - 2 * i - k for k in range(3)]
        loop = [t[0], t[1], t[2], web_id[i + 1], b_[2], b_[1], b_[0], web_id[i]]
        r0 = {"Index": .0092, "Middle": .0095, "Ring": .0090, "Little": .0080}[name]
        ang = np.radians([135, 90, 45, 0, -45, -90, -135, 180])
        d0 = unit(path[1] - path[0])
        side = -unit(np.cross(d0, RG.H_B))
        side = side * np.sign(side @ -RG.H_T)
        nb = unit(np.cross(d0, side))
        nb = nb * np.sign(nb @ RG.H_B)

        def sec(p, r, sq=1.):
            return np.array([p + side * r * np.cos(a) + nb * r * sq * np.sin(a) for a in ang])
        prev = loop
        bones = [f"Left{name}{x}" for x in ("Proximal", "Intermediate", "Distal")]
        for q, r, kk in ((.30, r0 * 1.10, .5), (.50, r0 * 1.12, 1.), (.56, r0 * 1.16, 1.), (.585, r0 * 1.10, 1.), (.56, r0 * .9, 1.)):
            p = lerp(path[0], path[1], q)
            ids = list(range(base, base + 8))
            v.append(sec(p, r))
            base += 8
            W.append(rig.one("LeftHand", 8) * (1 - kk) + rig.one(bones[0], 8) * kk)
            faces += [(prev[a], prev[(a + 1) % 8], ids[(a + 1) % 8], ids[a]) for a in range(8)]
            prev = ids
        for x in t:
            pass
        # bare finger from inside the glove to the tip
        P = [lerp(path[0], path[1], .40), lerp(path[0], path[1], .84), path[1], lerp(path[1], path[2], .22), lerp(path[1], path[2], .80),
             path[2], lerp(path[2], path[3], .30), lerp(path[2], path[3], .75), lerp(path[2], path[3], .95), path[3]]
        R = np.array([.97, .96, 1., .95, .89, .90, .84, .74, .50, .0]) * r0
        S = np.array([.3, .82, 1, 1.22, 1.8, 2, 2.25, 2.6, 2.9, 3])
        nf = len(P) - 1
        vv = [sec(p, r, .94) for p, r in zip(P[:-1], R[:-1])]
        P = np.array(P)
        vv = np.concatenate(vv + [P[-1][None]])
        ff = [q[::-1] for q in grid_faces(8, nf, True)] + [(8 * nf - 8 + a, 8 * nf, 8 * nf - 8 + (a + 1) % 8)[::-1] for a in range(8)]
        ss = np.append(np.repeat(S[:-1], 8), 3.)
        w = rig.chain(bones, np.clip(ss, 0, 3))
        # rigid in the middle of each bone, blended over the joints
        w = np.zeros((len(ss), len(rig.names)), "f")
        j1, j2 = sstep(.82, 1.18, ss), sstep(1.8, 2.2, ss)
        w[:, rig.idx[bones[0]]], w[:, rig.idx[bones[1]]], w[:, rig.idx[bones[2]]] = 1 - j1, j1 * (1 - j2), j2
        nail = np.zeros(len(ss))
        col = mix(SKIN, SKIN_WARM, .15 + .35 * sstep(2.5, 3, ss))
        extra.append(piece(vv, ff, "toon_skin", col, w, ink=.6))
    # thumb: grows out of the hole in the side of the palm
    r_ = lambda j, i: j * m + i
    hole = [r_(2, 0), r_(3, 0), r_(4, 0), r_(4, 19), r_(4, 18), r_(3, 18), r_(2, 18), r_(2, 19)]
    tp = RG.thumb_path()
    V0 = np.concatenate(v)
    d0 = unit(tp[1] - tp[0])
    e1 = unit(np.cross(d0, RG.H_B))
    e2 = np.cross(e1, d0) * -1
    e2 = e2 * np.sign(e2 @ RG.H_B)
    cen = V0[hole].mean(0)
    ang = np.unwrap([np.arctan2((V0[h] - cen) @ e2, (V0[h] - cen) @ e1) for h in hole])
    sgn = np.sign(ang[-1] - ang[0])
    even = ang.mean() + sgn * (np.arange(8) - 3.5) * np.pi / 4

    def tsec(p, r, ax):
        a1 = unit(np.cross(ax, RG.H_B))
        a2 = np.cross(a1, ax) * -1
        a2 = a2 * np.sign(a2 @ RG.H_B)
        return np.array([p + a1 * r * np.cos(a) + a2 * r * .92 * np.sin(a) for a in even])
    prev = hole
    TB = ["LeftThumbMetacarpal", "LeftThumbProximal", "LeftThumbDistal"]
    a1, a2 = unit(tp[1] - tp[0]), unit(tp[2] - tp[1])
    for p, r, ax, w in ((lerp(tp[0], tp[1], .55), .0140, a1, (.45, .55, 0)), (lerp(tp[0], tp[1], .92), .0118, a1, (0, .7, .3)), (lerp(tp[1], tp[2], .42), .0108, a2, (0, 0, 1)),
                       (lerp(tp[1], tp[2], .50), .0113, a2, (0, 0, 1)), (lerp(tp[1], tp[2], .53), .0107, a2, (0, 0, 1)), (lerp(tp[1], tp[2], .49), .009, a2, (0, 0, 1))):
        ids = list(range(base, base + 8))
        v.append(tsec(p, r, ax))
        base += 8
        W.append(rig.one("LeftHand", 8) * w[0] + rig.one(TB[0], 8) * w[1] + rig.one(TB[1], 8) * w[2])
        faces += [(prev[a], prev[(a + 1) % 8], ids[(a + 1) % 8], ids[a])[::1] for a in range(8)]
        prev = ids
    a3 = unit(tp[3] - tp[2])
    P = [lerp(tp[1], tp[2], .36), lerp(tp[1], tp[2], .7), tp[2], lerp(tp[2], tp[3], .3), lerp(tp[2], tp[3], .7), lerp(tp[2], tp[3], .93)]
    vv = np.concatenate([tsec(p, r, ax) for p, r, ax in zip(P, (.0094, .0092, .0098, .0095, .0080, .0050), (a2, a2, unit(a2 + a3), a3, a3, a3))] + [tp[3][None]])
    ss = np.append(np.repeat([.4, .7, 1, 1.3, 1.7, 1.9], 8), 2)
    k = sstep(.75, 1.25, ss)
    w = rig.one(TB[1], len(ss)) * (1 - k)[:, None] + rig.one(TB[2], len(ss)) * k[:, None]
    ff = grid_faces(8, 6, True) + [(40 + a, 40 + (a + 1) % 8, 48) for a in range(8)]
    extra.append(orient(piece(vv, ff, "toon_skin", mix(SKIN, SKIN_WARM, .2 + .3 * sstep(1.4, 2, ss)), w, ink=.6)))
    V_ = np.concatenate(v)
    Wt = np.concatenate([x if x.shape[0] > 1 else x for x in W])
    d = (V_ - RG.WRIST) @ RG.H_D
    bk = (V_ - RG.WRIST) @ RG.H_B
    col = mix(GLOVE, GLOVE_LT, .5 * sstep(.0, .012, bk) * sstep(.02, .05, d) * sstep(.1, .07, d))
    g = orient(piece(V_, faces, "toon_leather", col, Wt, ink=.8, resp=.7, smooth=75, uv=np.stack([(V_ - RG.WRIST) @ RG.H_T, d], 1)))
    out += [g] + [orient(e) for e in extra]
    # back of the glove: padded plate with brass studs, strap at the wrist
    pts = np.array([H(x, 0, .0) for x in np.linspace(.020, .072, 6)])
    lift = np.array([.0195, .0195, .0190, .0182, .0172, .0160])
    P = pts + RG.H_B * lift[:, None] + RG.H_T * -.002
    vv, ff = strip(P, np.array([.012, .017, .020, .021, .020, .014]), RG.H_B, -.0045, .0055)
    out.append(orient(piece(vv, ff, "toon_leather", LEATHER, rig.one("LeftHand"), ink=.5, resp=.8, smooth=35)))
    for x, t in ((.032, .0), (.058, .010), (.058, -.014)):
        vv, ff = lathe([(.0030, 0), (.0030, .001), (.0017, .002), (0, .0022)], 7, frame(H(x, t, .0195 - .03 * (x - .03) - 6 * t * t), RG.H_B))
        out.append(piece(vv, ff, "toon_metal", BRASS, rig.one("LeftHand"), ink=0, resp=1, smooth=50))
    return [both(p, rig) for p in out]


def orient(p):
    """Turn a closed or nearly closed piece right side out (signed volume)."""
    v = p["v"] - p["v"].mean(0)
    vol = sum(np.dot(v[q[0]], np.cross(v[q[k]], v[q[k + 1]])) for q in p["f"] for k in range(1, len(q) - 1))
    if vol < 0:
        p["f"] = [q[::-1] for q in p["f"]]
    return p


def build(kit):
    rig = kit.rig
    for p in [torso(rig)] + suit_details(rig) + legs(rig) + boots(rig) + hands(rig):
        kit.add("kite_body", p)
