"""Cropped red bomber jacket: shell with lining, stand-up collar, sleeves with folds, ribbed hem and cuffs, zip,
shoulder straps with rings, epaulettes, sleeve pockets, chest pockets with zip."""
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import kite_rig as RG
from charkit import (A, both, box, curve, face_normals, folds, frame, gauss, grid_faces, join, lathe, lerp, mix, piece, place, prism, relax, resample, rgb,
                     spline, sstep, strip, tube, unit)
from kite_body import BRASS, GUN, SILVER, arm_s, arm_w, buckle_at, fw, orient, torso_w

RED, RED_DK, RED_LT, LINING, RIB, RIB_DK = "#bb2c31", "#93222a", "#d23c38", "#64121c", "#a3262d", "#6c151d"
STRAP, STRAP_DK, TAPE = "#45434a", "#2c2b31", "#1b1a20"

SEC = curve([  # height at the side, half width, front, back, centre forward
    (1.100, .1440, .116, .112, -.002), (1.132, .1480, .120, .116, -.002), (1.146, .1640, .133, .131, -.002), (1.170, .1740, .140, .137, -.002), (1.21, .1780, .140, .135, -.002),
    (1.26, .1790, .138, .131, -.003), (1.325, .1790, .129, .127, -.005), (1.38, .1760, .112, .119, -.008), (1.445, .1600, .088, .103, -.012), (1.462, .1180, .077, .088, -.013),
    (1.474, .0860, .070, .079, -.013), (1.480, .0730, .067, .075, -.013)])
NB, NA, NN = 8, 6, 4                     # rows: hem to armpit, along the armhole, over the shoulder
CF, CA, CB = 6, 6, 6                     # columns: front, under the armhole, back
ROWS = [1.132, 1.142, 1.156, 1.176, 1.202, 1.232, 1.263, 1.295, 1.325, 1.347, 1.369, 1.391, 1.412, 1.431, 1.446, 1.458, 1.467, 1.474, 1.480]
EDGE_X = curve([(1.10, .099), (1.16, .099), (1.24, .094), (1.32, .086), (1.40, .076), (1.45, .070), (1.48, .062)])


def surf(a, z, x_front=None):
    """Jacket body: a degrees from the front, z height at the side; the shoulder line drops to the front."""
    rx, rf, rb, c = np.moveaxis(SEC(z), -1, 0)
    t = np.radians(a)
    s, k = np.sin(t), np.cos(t)
    n = 2.5
    q = (np.abs(s) ** n + np.abs(k) ** n) ** (-1 / n)
    x, f = rx * s * q, c + np.where(k >= 0, rf, rb) * k * q
    f = f + np.where(k > 0, .016 * np.exp(-((x - .085) / .05) ** 2 - ((z - 1.285) / .06) ** 2), 0)
    drop = sstep(1.38, 1.48, z) * (.050 * np.clip(k, 0, 1) ** .8 - .004 * np.clip(-k, 0, 1))
    drop = drop + .016 * sstep(.072, .150, np.abs(x)) * sstep(1.36, 1.45, z)          # shoulders slope: neck stays free
    return fw(x, f, z - drop)


def body(rig):
    nc = CF + CA + CB + 1
    nr = len(ROWS)
    zs = np.array(ROWS)
    P = np.zeros((nr, nc, 3))
    for j, z in enumerate(zs):
        # angle of the front edge from its distance to the middle
        aa = np.linspace(5, 80, 300)
        xs = surf(aa, np.full(300, z))[:, 0]
        a0 = np.interp(EDGE_X(z), xs, aa)
        a1, a2 = 63, 119
        cols = np.concatenate([np.linspace(a0, a1, CF + 1), np.linspace(a1, a2, CA + 1)[1:], np.linspace(a2, 180, CB + 1)[1:]])
        P[j] = surf(cols, np.full(nc, z))
    idx = lambda i, j: j * nc + i
    v = P.reshape(-1, 3)
    hole = lambda i, j: CF <= i < CF + CA and NB <= j < NB + NA
    # armhole: ring of points on a tilted oval, in the order of the grid border
    border = [idx(i, NB) for i in range(CF, CF + CA + 1)] + [idx(CF + CA, j) for j in range(NB + 1, NB + NA + 1)] \
        + [idx(i, NB + NA) for i in range(CF + CA - 1, CF - 1, -1)] + [idx(CF, j) for j in range(NB + NA - 1, NB, -1)]
    m = len(border)
    C = A(.168, .010, 1.386)
    ax = unit(A(.93, 0, -.37))
    e_f, e_u = A(0, -1, 0), unit(np.cross(A(0, -1, 0), ax))
    e_u = e_u * np.sign(e_u[2])
    # start at the front-bottom corner; the bottom side runs from front to back
    an = np.radians(-135 + 0 * 1.) - np.arange(m) * 2 * np.pi / m
    ringp = np.array([C + e_f * .066 * np.cos(np.pi - t) * -1 + e_u * .069 * np.sin(t) for t in (np.radians(-45) - np.arange(m) * 2 * np.pi / m)])
    v[border] = ringp
    used = np.ones(len(v), bool)
    for i in range(CF + 1, CF + CA):
        for j in range(NB + 1, NB + NA):
            used[idx(i, j)] = False
    fixed = ~used
    fixed[border] = True
    for j in range(nr):
        fixed[idx(0, j)] = fixed[idx(nc - 1, j)] = True
    for i in range(nc):
        fixed[idx(i, 0)] = fixed[idx(i, nr - 1)] = True
        for j in range(1, 6):
            fixed[idx(i, j)] = True
    faces = grid_faces(nc, nr, skip=hole)
    v = relax(v, faces, fixed, 14, .5)
    # large folds: pull from the armpit to the front edge, blouse over the hem
    nrm = unit(v - A(0, 0, 1) * v[:, 2:3] - A(0, .003, 0))
    a = np.degrees(np.arctan2(v[:, 0], -v[:, 1]))
    z = v[:, 2]
    lines = [((74, 1.312), (36, 1.268), .0135, .0092), ((78, 1.270), (40, 1.215), .0150, .0105), ((66, 1.228), (32, 1.178), .0125, .0074),
             ((110, 1.318), (150, 1.282), .0135, .0090), ((106, 1.275), (158, 1.222), .0155, .0105), ((128, 1.228), (168, 1.190), .0130, .0074),
             ((128, 1.362), (162, 1.302), .0130, .0110), ((136, 1.336), (178, 1.276), .0140, .0115), ((112, 1.362), (130, 1.322), .0120, .0095),
             ((150, 1.205), (178, 1.152), .0105, .0060), ((96, 1.338), (88, 1.242), .0120, .0078),
             ((34, 1.140), (41, 1.186), .0110, .0078), ((54, 1.140), (64, 1.200), .0120, .0092), ((77, 1.140), (86, 1.196), .0120, .0092), ((98, 1.140), (108, 1.204), .0125, .0092),
             ((122, 1.140), (130, 1.190), .0120, .0082), ((146, 1.140), (152, 1.196), .0120, .0082), ((168, 1.140), (172, 1.180), .0105, .0072)]
    k = A(.0029, 1.)                                          # degrees to metres
    d, crease = folds(np.stack([a, z], 1) * k, [(np.array(p) * k, np.array(q) * k, w_, h_) for p, q, w_, h_ in lines])
    d[fixed & (z > 1.3)] = 0
    for i in range(nc):
        d[idx(i, 0)] = 0
    v = v + nrm * d[:, None]
    v[[idx(nc - 1, j) for j in range(nr)], 0] = 0
    return v, faces, border, used, nc, nr, idx, crease


def shell(v, faces, used, t, skip_rim=()):
    """Lining: the same grid moved inwards; returns inner vertices."""
    n = np.zeros_like(v)
    fn = face_normals(v, faces)
    for q, k in zip(faces, fn):
        for i in q:
            n[i] += k
    return v - unit(n) * t, unit(n)


def collar(v, idx, nc, nr):
    """Stand-up collar from the neck row: outside up, rolled edge, inside down."""
    base = np.array([v[idx(i, nr - 1)] for i in range(nc)])
    k = np.linspace(0, 1, nc)                              # 0 front edge, 1 middle of the back
    top = np.stack([curve([(0, .136), (.2, .145), (.45, .135), (.7, .096), (1, 0)])(k), -curve([(0, .104), (.2, .064), (.45, .002), (.7, -.066), (1, -.114)])(k),
                    curve([(0, 1.504), (.2, 1.521), (.45, 1.531), (.7, 1.536), (1, 1.538)])(k)], 1)
    top[-1, 0] = 0
    out = unit(top - base * A(1, 1, 0) - A(0, 0, 1) * top[:, 2:3] + A(0, 0, .0))
    rows = []
    for t in (0., .18, .40, .62, .82, .96):
        p = lerp(base, top, t)
        # leaves the neck steeply, then opens
        p = p - (top - base) * A(1, 1, 0) * (.26 * np.sin(np.pi * t))[..., None]
        rows.append(p)
    return base, top, rows


def jacket(rig):
    v, faces, border, used, nc, nr, idx, crease = body(rig)
    w = torso_w(rig, v)
    # front edges hang on their own bones
    edge = gauss(np.degrees(np.arctan2(v[:, 0], -v[:, 1])) - 20, 34) * sstep(1.36, 1.14, v[:, 2])
    k = np.clip(edge * .85, 0, .85)[:, None]
    wl = lambda z: rig.chain(["jacket_l_1", "jacket_l_2"], np.clip((1.33 - z) / .11, 0, 2))
    w = w * (1 - k) + wl(v[:, 2]) * k
    inner, n = shell(v, faces, used, .006)
    keep = np.nonzero(used)[0]
    new = np.full(len(v), -1)
    new[keep] = np.arange(len(keep))
    F = [tuple(int(new[i]) for i in q) for q in faces]
    fo = [q for q in F]
    a = np.degrees(np.arctan2(v[:, 0], -v[:, 1]))
    uv = np.stack([np.radians(a) * .17, v[:, 2]], 1)
    shade = .35 * sstep(1.17, 1.14, v[:, 2])
    out = []
    o = piece(v[keep], fo, "toon_softleather", mix(RED, RED_DK, shade[keep]), w[keep], ink=1, resp=.45 * sstep(178, 140, np.abs(a[keep])), uv=uv[keep], crease=.34 * crease[keep])
    if (face_normals(o["v"], o["f"])[3] @ (o["v"][o["f"][3][0]] * A(1, 1, 0))) < 0:
        o["f"] = [q[::-1] for q in o["f"]]
    out.append(both(o, rig, seam=True))
    # lining only where the open front and the hem show it
    seen = lambda q: (np.abs(a[keep][list(q)]) < 92).all() or (v[keep][list(q), 2] < 1.18).all()
    i_ = piece(inner[keep] * A(1, 1, 1), [q[::-1] for q in o["f"] if seen(q)], "toon_softleather", LINING, w[keep], ink=0, resp=.2, uv=uv[keep])
    i_["v"][np.abs(v[keep][:, 0]) < 1e-9, 0] = 0
    out.append(both(i_, rig, seam=True))
    # front edge: folded border between shell and lining
    e = [idx(0, j) for j in range(nr)]
    rim = np.stack([v[e], inner[e]], 1).reshape(-1, 3)
    r = piece(rim, grid_faces(2, nr), "toon_softleather", RED_DK, np.repeat(w[e], 2, 0), ink=0, resp=.4)
    fn = face_normals(r["v"], r["f"])
    if fn.sum(0)[0] > 0:
        r["f"] = [q[::-1] for q in r["f"]]
    out.append(both(r, rig))

    # ---- collar
    base, top, rows = collar(v, idx, nc, nr)
    cv = np.concatenate(rows)
    cf = grid_faces(nc, len(rows))
    _, cn = shell(cv, cf, None, 0)
    s = np.sign((cn[nc * 2 + 9] @ (cv[nc * 2 + 9] * A(1, 1, 0))))
    cn = cn * s
    th = .0045
    R = np.array(rows)
    Nn = cn.reshape(len(rows), nc, 3)
    lay = [R[j] + Nn[j] * .0012 * (j > 0) for j in range(len(rows))]
    lay += [top + Nn[-1] * 0 + A(0, 0, .0015)] + [R[j] - Nn[j] * th for j in (5, 3, 1, 0)]
    cv = np.concatenate(lay)
    cv[np.tile(np.arange(nc) == nc - 1, len(lay)), 0] = 0
    f = grid_faces(nc, len(lay))
    fn = face_normals(cv, f)
    if fn[nc * 2 + 9] @ (cv[nc * 2 + 9] * A(1, 1, 0)) < 0:
        f = [q[::-1] for q in f]
    # closing the front end of the collar
    L = len(lay)
    half = len(rows)
    ends = []
    for q in ((0, 1, 9, 10), (1, 2, 3, 8, 9), (3, 4, 5, 7, 8), (5, 6, 7)):
        ends.append(tuple(j * nc for j in q))
    fe = face_normals(cv, ends)
    f += [q if n_[0] < 0 else q[::-1] for q, n_ in zip(ends, fe)]
    jn = np.repeat(np.arange(L), nc)
    kk = np.tile(np.linspace(0, 1, nc), L)
    hgt = np.array([0, .18, .40, .62, .82, .96, 1, .96, .62, .18, 0])[jn]
    cc = np.where((jn < half)[:, None], mix(RED, RED_DK, .35 * (1 - hgt) ** 2), mix("#8c1a24", "#4a0c14", sstep(.95, .2, hgt)))
    bw = np.tile(w[[idx(i, nr - 1) for i in range(nc)]], (L, 1))
    lift = (hgt * .55)[:, None]
    cw = bw * (1 - lift) + rig.chain(["collar_l"], np.ones(len(cv))) * lift * sstep(.95, .5, kk)[:, None] + rig.one("UpperChest") * lift * (1 - sstep(.95, .5, kk))[:, None]
    out.append(both(piece(cv, f, "toon_softleather", cc, cw, ink=1, resp=.35, uv=np.stack([kk * .24, hgt * .09], 1), smooth=60), rig, seam=True))

    # ---- zip: tape and teeth along the front edge and up the collar
    zp = [v[idx(0, j)] for j in range(0, nr)] + [lay[j][0] for j in range(1, half)] + [top[0]]
    zn = [n[idx(0, j)] for j in range(0, nr)] + [Nn[j][0] for j in range(1, half)] + [Nn[-1][0]]
    zp, zn = np.array(zp), np.array(zn)
    zn = unit(zn + A(0, -.4, 0))
    zin = zp - zn * .0025
    tang = unit(np.gradient(zp, axis=0))
    side = np.cross(tang, zn)
    side = side * np.sign(side[:, :1] * -1 + 1e-9)            # towards the middle
    L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(zp, axis=0), axis=1))])

    def along(s_):
        return [np.stack([np.interp(s_, L_, q[:, k_]) for k_ in range(3)], 1) for q in (zin, zn, side, tang)]
    wz = np.vstack([w[[idx(0, j) for j in range(nr)]], cw[[j * nc for j in range(1, half)]], cw[[(half) * nc]]])

    def zw(s_):
        W = np.stack([np.interp(s_, L_, wz[:, b]) for b in range(wz.shape[1])], 1)
        return W / W.sum(1, keepdims=True)
    st = np.linspace(.0, L_[-1] - .002, 24)
    p, nn, sd, tg = along(st)
    vv, ff = strip(p + sd * .0035, .0058, nn, .0, .0016)
    t_ = piece(vv, ff, "toon_softleather", TAPE, zw(np.repeat(st, 4)), ink=.4, smooth=35)
    out.append(both(orient(t_), rig))
    nt = 46
    st = np.linspace(.006, L_[-1] - .006, nt)
    p, nn, sd, tg = along(st)
    tv, tf = [], []
    for i in range(nt):
        q = p[i] + sd[i] * .0078 + nn[i] * .0008
        a_, b_, c_ = sd[i] * .0046, tg[i] * .0031, nn[i] * .0022
        bb = len(tv)
        tv += [q - a_ - b_, q + a_ - b_, q + a_ + b_, q - a_ + b_, q - a_ * .8 - b_ * .8 + c_, q + a_ * .7 - b_ * .8 + c_, q + a_ * .7 + b_ * .8 + c_, q - a_ * .8 + b_ * .8 + c_]
        fs = [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)]
        hand = np.cross(a_, b_) @ c_
        tf += [tuple(bb + x for x in (r_ if hand > 0 else r_[::-1])) for r_ in fs]
    out.append(both(piece(np.array(tv), tf, "toon_metal", "#b0b4ba", zw(np.repeat(st, 8)), ink=0, resp=1, smooth=20, ao=1), rig))
    # slider at the hem of her left side, as in the picture
    q, n0, s0 = zin[1], zn[1], side[1]
    M = frame(q + s0 * .008 + n0 * .0038 + A(0, 0, .002), n0, (0, 0, 1))
    for sz, c0, off in (((.013, .016, .005), SILVER, (0, 0, 0)), ((.0065, .012, .003), "#9a9da5", (0, -.013, .001)), ((.0095, .024, .0026), SILVER, (0, -.029, .001))):
        M2 = M.copy()
        M2[:3, 3] = place([off], M)[0]
        vv, ff = box(sz, M2, .0012)
        out.append(piece(vv, ff, "toon_metal", c0, rig.one("jacket_l_2"), ink=.5, resp=1, smooth=30))

    # ---- hem: ribbed band, closed with a flap and a snap
    nrib = 20
    h0 = v[[idx(i, 0) for i in range(nc)]]
    path = resample(h0, nrib * 2 + 1)
    cen = A(0, .003, 0)
    on = unit((path - cen) * A(1, 1, 0))
    rows, cs = [], []
    wave = np.where(np.arange(nrib * 2 + 1) % 2 == 0, 1., 0.)
    flat = np.arange(nrib * 2 + 1) < 8
    wave = np.where(flat, .75, wave)
    for z_, d, amp in ((.003, -.003, 0), (-.001, .0012, 1), (-.031, .0008, 1), (-.0345, -.003, .3), (-.028, -.0075, 0)):
        rows.append(path + on * (d - .0026 * (1 - wave) * amp)[:, None] + A(0, 0, z_))
        cs.append(mix(RIB, RIB_DK, (1 - wave) * .9 if amp == 1 else np.full(len(path), .8)))
    hv = np.concatenate(rows)
    hv[np.tile(np.arange(len(path)) == len(path) - 1, len(rows)), 0] = 0
    f = grid_faces(len(path), len(rows))
    f.append(tuple(i * len(path) for i in range(len(rows))))
    hp = piece(hv, f, "toon_softleather", np.concatenate(cs), 0 * hv[:, :1] + rig.one("Spine"), ink=.9, resp=.3, smooth=50)
    fn = face_normals(hv, f)
    if fn[len(path) + 20] @ on[20] < 0:
        hp["f"] = [x[::-1] for x in hp["f"]]
    ww = np.stack([np.interp(np.linspace(0, 1, len(path)), np.linspace(0, 1, nc), w[[idx(i, 0) for i in range(nc)]][:, b]) for b in range(w.shape[1])], 1)
    hp["w"] = np.tile(ww, (len(rows), 1))
    out.append(both(hp, rig, seam=True))
    q = path[5] + on[5] * .0022 + A(0, 0, -.016)
    vv, ff = lathe([(.0062, 0), (.0062, .0012), (.0045, .0026), (0, .003)], 10, frame(q, on[5]))
    out.append(both(piece(vv, ff, "toon_metal", SILVER, ww[5:6], ink=.5, resp=1, smooth=50), rig))
    return out, v, border, w, o, (nc, nr, idx)


# ------------------------------------------------------------------ sleeve
def sleeve_path():
    S0 = A(.168, .010, 1.386)
    pts = [S0, RG.SHOULDER + RG.ARM * .060 + A(.004, 0, .002), lerp(RG.SHOULDER, RG.ELBOW, .55), RG.ELBOW + A(.002, .004, 0), lerp(RG.ELBOW, RG.WRIST, .5), lerp(RG.ELBOW, RG.WRIST, .97)]
    return spline(pts, 10)


def sleeve(rig, v, border, w):
    ring0 = v[border]
    m = len(border)
    P = sleeve_path()
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    tt = np.array([.03, .08, .15, .24, .34, .44, .53, .61, .69, .76, .82, .862, .892, .905])
    p = np.stack([np.interp(tt * L[-1], L, P[:, k]) for k in range(3)], 1)
    T = unit(np.stack([np.interp(tt * L[-1], L, np.gradient(P, axis=0)[:, k]) for k in range(3)], 1))
    ax0 = unit(A(.93, 0, -.37))
    T[0] = unit(T[0] + ax0)
    eu = A(0, 0, 1.)
    R = curve([(0, .066, .069), (.07, .066, .068), (.17, .0640, .0640), (.30, .0614, .0598), (.42, .0614, .0592), (.50, .0636, .0606), (.60, .0690, .0665), (.70, .0755, .0730),
               (.79, .0800, .0785), (.845, .0780, .0765), (.875, .0690, .0680), (.895, .0540, .0530), (.905, .0455, .0445)])
    # the order of the border runs front-bottom -> back: angle of each border point around the axis
    C = A(.168, .010, 1.386)
    up0 = unit(eu - ax0 * (eu @ ax0))
    fr0 = np.cross(up0, ax0) * np.sign(np.cross(up0, ax0) @ A(0, -1, 0))
    ang0 = np.unwrap(np.arctan2((ring0 - C) @ up0, (ring0 - C) @ fr0))
    d = np.sign(ang0[-1] - ang0[0])
    even = ang0.mean() + d * (np.arange(m) - (m - 1) / 2) * 2 * np.pi / m
    rows = [ring0]
    cr = [np.zeros(m)]
    # place along the sleeve (share of its length) and angle: 0 front, 90 outside, 180 back, -90 body side
    lines = [((.05, -40), (.25, 48), .0100, .0046), ((.07, 215), (.27, 132), .0105, .0046), ((.20, -60), (.36, 10), .0090, .0034),
             ((.40, -75), (.49, 62), .0095, .0058), ((.47, -85), (.575, 50), .0100, .0068), ((.60, -75), (.66, 66), .0105, .0060), ((.42, 228), (.50, 110), .0095, .0050),
             ((.56, 215), (.66, 118), .0100, .0052), ((.71, -35), (.845, 40), .0105, .0068), ((.70, 72), (.86, 112), .0100, .0062), ((.72, 190), (.86, 138), .0105, .0066),
             ((.74, -110), (.865, -62), .0100, .0062), ((.77, 232), (.87, 214), .0090, .0054)]
    k2 = A(L[-1], .064 * np.pi / 180)
    lines = [(np.array(a_) * k2, np.array(b_) * k2, w_, h_) for a_, b_, w_, h_ in lines]
    for i, t in enumerate(tt):
        up = unit(eu - T[i] * (eu @ T[i]))
        fr = np.cross(up, T[i])
        fr = fr * np.sign(fr @ A(0, -1, 0))
        a = lerp(ang0, even, sstep(0, .15, t))
        c, s = np.cos(a), np.sin(a)                       # c: front, s: up = outside of the arm
        rf, ru = R(t)
        deg = (np.degrees(a) + 100) % 360 - 100           # -100 .. 260, seam under the arm
        g, e = folds(np.stack([np.full(m, t), deg], 1) * k2, lines)
        g *= sstep(.02, .12, t)
        g += .0062 * np.sin(a * 8 + 1.3) * sstep(.74, .85, t) * sstep(.905, .875, t)      # gathered above the cuff
        cr.append(e)
        sag = -.011 * gauss(t - .79, .09) * np.clip(-s, 0, 1)   # cloth hangs under the forearm
        q = p[i] + fr * ((rf + g - sag) * c)[:, None] + up * ((ru + g - sag) * s)[:, None]
        if t < .15:
            q = lerp(ring0 + (p[i] - C), q, sstep(0, .15, t))
        rows.append(q)
    sv = np.concatenate(rows)
    f = grid_faces(m, len(rows), True)
    wr = np.tile(w[border], (len(rows), 1))
    ss = np.repeat(np.concatenate([[0], tt]), m)
    wa = rig.mixw([("LeftUpperArm", np.ones(len(sv)))])
    s_arm = arm_s(sv)
    e, h = sstep(.80, 1.20, s_arm), sstep(1.90, 2.10, s_arm)
    wa = rig.mixw([("LeftUpperArm", 1 - e), ("LeftLowerArm", e * (1 - .7 * h)), ("LeftHand", e * h * .7)])
    k = sstep(0, .16, ss)[:, None]
    W = wr * (1 - k) + wa * k
    col = mix(RED, RED_DK, .30 * sstep(.86, .90, ss))
    uv = np.stack([np.tile(.42 * (.5 - np.abs(np.arange(m) / m - .5)), len(rows)), ss * L[-1]], 1)      # mirrored round the arm: no jump in the drawn folds
    out = [orient(piece(sv, f, "toon_softleather", col, W, ink=1, resp=lerp(.45, .95, sstep(.18, .48, ss)), uv=uv, crease=.34 * np.concatenate(cr)))]
    # seam round the armhole
    sm = np.vstack([ring0, ring0[:1]])
    N = unit(sm - C + ax0 * .05)
    vv, ff = tube(sm + N * .0005, .0016, 4, N, caps=False)
    out.append(orient(piece(vv, ff, "toon_softleather", RED_DK, np.repeat(np.vstack([w[border], w[border][:1]]), 4, 0), ink=.3, resp=.2)))
    # ribbed cuff
    nr_ = 13
    i = -1
    up = unit(eu - T[i] * (eu @ T[i]))
    fr = np.cross(up, T[i])
    fr = fr * np.sign(fr @ A(0, -1, 0))
    a = 2 * np.pi * np.arange(nr_ * 2) / (nr_ * 2)
    wave = (np.arange(nr_ * 2) % 2 == 0) * 1.
    rw, cs = [], []
    o0 = p[-1]
    ax = unit(RG.WRIST - RG.ELBOW)
    for s_, r_, amp in ((-.004, .0430, 0), (.003, .0455, 1), (.034, .0418, 1), (.0395, .0385, .3), (.030, .0335, 0)):
        rr = r_ - .0024 * (1 - wave) * amp
        rw.append(o0 + ax * s_ + fr * (rr * np.cos(a))[:, None] + up * (rr * np.sin(a))[:, None])
        cs.append(mix(RIB, RIB_DK, (1 - wave) * .9 if amp == 1 else np.full(len(a), .7)))
    cv = np.concatenate(rw)
    q = (arm_s(cv) - 1.9) / .2
    h = np.clip(q, 0, 1) * .7
    out.append(orient(piece(cv, grid_faces(nr_ * 2, len(rw), True), "toon_softleather", np.concatenate(cs), rig.mixw([("LeftLowerArm", 1 - h), ("LeftHand", h)]), ink=.9, resp=.3, smooth=50)))
    return out


# ------------------------------------------------------------------ what sits on the cloth
class Cloth:
    """Finds places on the finished jacket by rays, so straps and pockets lie on the folds."""

    def __init__(self, ps):
        vs, fs, ws = [], [], []
        for p in ps:
            b = len(vs)
            vs += [tuple(x) for x in p["v"]]
            fs += [tuple(i + b for i in q) for q in p["f"]]
            ws.append(p["w"])
        self.v, self.f, self.w = np.array(vs), fs, np.concatenate(ws)
        self.tree = BVHTree.FromPolygons(vs, fs)

    def hit(self, o, d):
        h = self.tree.ray_cast(V(o), V(unit(d)))
        assert h[0] is not None, f"nothing under {o}"
        return np.array(h[0]), np.array(h[1]) * (-1 if np.array(h[1]) @ np.asarray(d, float) > 0 else 1)

    def near(self, p):
        h = self.tree.find_nearest(V(p))
        return np.array(h[0]), np.array(h[1])

    def weights(self, p):
        """Weights of the cloth below each point."""
        out = []
        for q in np.atleast_2d(p):
            h = self.tree.find_nearest(V(q))
            ids = list(self.f[h[2]])
            d = 1 / (np.linalg.norm(self.v[ids] - np.array(h[0]), axis=1) + 1e-5)
            w = (self.w[ids] * d[:, None]).sum(0)
            out.append(w / w.sum())
        return np.array(out)

    def path(self, rays, n, ease=2):
        """rays: [(origin, direction), ...] -> smooth path of n points with normals."""
        h = [self.hit(*r) for r in rays]
        P = resample(spline([a for a, _ in h], 6), n)
        N = np.array([b for _, b in h])
        k = np.linspace(0, len(h) - 1, n)
        N = unit(np.stack([np.interp(k, np.arange(len(h)), N[:, j]) for j in range(3)], 1))
        return P, N


def trim(rig, C):
    """Her left side: epaulette, strap with ring, chest pocket, sleeve pocket."""
    out = []
    front = lambda x, z: (A(x, -1, z), A(0, 1, 0))
    # ---- shoulder strap: from the back over the shoulder, down to the ring
    rays = [(A(.108, 1, 1.385), A(0, -1, 0)), (A(.109, 1, 1.415), A(0, -1, 0)), (A(.1095, .6, 1.70), A(0, -2.2, -1)), (A(.110, .5, 2), A(0, -1, -1.25)), (A(.110, .045, 2), A(0, 0, -1)), (A(.111, .01, 2), A(0, 0, -1)), (A(.112, -.03, 2), A(0, 0, -1)),
            front(.114, 1.405), front(.116, 1.375), front(.117, 1.345), front(.1175, 1.322)]
    P, N = C.path(rays, 24)
    for k_ in range(24):                                   # never below the cloth
        h_, n_ = C.near(P[k_])
        P[k_] = h_ + N[k_] * .0006
    W = C.weights(P)
    vv, ff = strip(P, .0165, N, .0005, .0042)
    out.append(orient(piece(vv, ff, "toon_leather", STRAP, np.repeat(W, 4, 0), ink=.8, resp=.7, smooth=35, uv=np.stack([np.repeat(np.linspace(0, .3, 24), 4), np.tile([0, .004, .03, .034], 24)], 1))))
    # stitched edges
    _, S, _ = __import__("charkit").frames(P, N)
    for s_ in (-1, 1):
        vv, ff = strip(P + S * .0125 * s_ + N * .0049, .0007, N)
        out.append(piece(vv, ff, "toon_leather", "#6d6a72", np.repeat(W, 2, 0), ink=0))
    # doubled end with a bar, the ring hangs in it
    vv, ff = strip(P[18:22], .0180, N[18:22], .0040, .0030)
    out.append(orient(piece(vv, ff, "toon_leather", STRAP_DK, np.repeat(W[18:22], 4, 0), ink=.5, resp=.7, smooth=35)))
    c, nn = P[-1] + N[-1] * .006, N[-1]
    dn = unit(A(0, 0, -1) - nn * (A(0, 0, -1) @ nn))
    sd = np.cross(dn, nn)
    t = np.linspace(0, 2 * np.pi, 21)
    R = .0205
    o = c + dn * .012
    q = o + sd * (R * np.cos(t))[:, None] + dn * (R * .92 * np.sin(t))[:, None] + nn * (.0015 + .002 * np.sin(t))[:, None]
    vv, ff = tube(q, .0033, 7, nn, caps=False)
    out.append(orient(piece(vv, ff, "toon_metal", "#cfd1d6", C.weights(P[-1]), ink=.7, resp=1)))
    # tab beside the ring with a snap, towards the zip
    h, n1 = C.hit(*front(.088, 1.327))
    vv, ff = box((.030, .0165, .004), frame(h + n1 * .0015, n1, (0, 0, 1)), .0015)
    out.append(piece(vv, ff, "toon_leather", STRAP_DK, C.weights(h), ink=.6, resp=.7, smooth=30))
    vv, ff = lathe([(.0048, 0), (.0048, .0012), (.0032, .0024), (0, .0028)], 9, frame(h + n1 * .0036 + A(-.004, 0, 0), n1))
    out.append(piece(vv, ff, "toon_metal", "#e3e4e8", C.weights(h), ink=.3, resp=1, smooth=50))
    # ---- epaulette: dark moulded plate on the shoulder, brass button at the neck end
    down = lambda x, y: (A(x, y, 2), A(0, 0, -1))
    P, N = C.path([down(.090, .004), down(.108, .004), down(.128, .004), down(.147, .004), down(.164, .004)], 9)
    W = C.weights(P)
    hw = np.array([.0165, .0195, .0205, .0215, .0225, .0235, .0235, .0220, .0160])
    rows = []
    _, S, NN = __import__("charkit").frames(P, N)
    for d_, s_ in ((.0, -1.), (.0070, -.93), (.0098, -.62), (.0098, .62), (.0070, .93), (.0, 1.)):
        rows.append(P + S * (hw * s_)[:, None] + N * (.0006 + d_ + (.0045 if d_ > 0 else 0)) * np.where(np.arange(9) % 8 == 0, .75, 1)[:, None])
    vv = np.stack(rows, 1).reshape(-1, 3)
    ff = grid_faces(6, 9) + [(0, 1, 2, 3, 4, 5), tuple(8 * 6 + k for k in range(6))[::-1]]
    out.append(orient(piece(vv, ff, "toon_leather", mix("#3d3c42", "#2a292f", np.tile([1, .5, 0, 0, .5, 1], 9)), np.repeat(W, 6, 0), ink=.9, resp=1, smooth=40)))
    k = np.arange(3, 7)
    vv, ff = strip(P[k] + N[k] * .0151, .0035, N[k], 0, .0004)
    out.append(piece(vv, ff, "toon_leather", "#141418", np.repeat(W[k], 4, 0), ink=0, smooth=30))
    vv, ff = lathe([(.0108, 0), (.0112, .002), (.0095, .0052), (.005, .0068), (0, .0072)], 12, frame(P[1] + N[1] * .0135, N[1]))
    out.append(piece(vv, ff, "toon_metal", "#e0982c", W[1:2], ink=.6, resp=1, smooth=60))
    # ---- chest pocket: slanted zip in a dark border
    P, N = C.path([front(.118, 1.262), front(.128, 1.235), front(.140, 1.205), front(.150, 1.180)], 20)
    W = C.weights(P)
    vv, ff = strip(P, .0068, N, .0004, .0022)
    out.append(orient(piece(vv, ff, "toon_softleather", RED_DK, np.repeat(W, 4, 0), ink=.5, smooth=35)))
    vv, ff = strip(P[1:-1] + N[1:-1] * .0026, .0042, N[1:-1], 0, .0006)
    out.append(orient(piece(vv, ff, "toon_softleather", TAPE, np.repeat(W[1:-1], 4, 0), ink=0, smooth=35)))
    T2 = resample(P, 34)[2:-2]
    N2 = np.stack([np.interp(np.linspace(0, 1, 30), np.linspace(0, 1, 20), N[:, j]) for j in range(3)], 1)
    vv, ff = strip(T2 + N2 * .0036, .0020 * (1 + .5 * (np.arange(30) % 2)), N2)
    out.append(piece(vv, ff, "toon_metal", mix("#85888f", SILVER, np.repeat(np.arange(30) % 2, 2)), C.weights(np.repeat(T2, 2, 0)), ink=0, resp=1))
    M = frame(P[-2] + N[-2] * .005, N[-2], P[-3] - P[-1])
    for sz, off in (((.009, .010, .0035), (0, 0, 0)), ((.0062, .017, .0022), (0, -.0125, .0005))):
        M2 = M.copy()
        M2[:3, 3] = place([off], M)[0]
        vv, ff = box(sz, M2, .0008)
        out.append(piece(vv, ff, "toon_metal", SILVER, W[-2:-1], ink=.4, resp=1, smooth=30))
    # ---- sleeve pocket on the outside of the upper arm
    ax = RG.ARM
    for_ = A(0, -1, 0)
    so = unit(np.cross(for_, ax))
    so = so * np.sign(so[0])
    look = unit(so + for_ * .55)

    def patch(s0, s1, half, lift, thick, col, mat, rows_=5, cols=7, round_=.0):
        """Cushion that wraps the sleeve between two places along the arm."""
        pts, nr_ = [], []
        for s_ in np.linspace(s0, s1, rows_):
            for a_ in np.linspace(-half, half, cols):
                c0 = RG.SHOULDER + ax * s_ * RG.L_UP
                d_ = look * np.cos(a_) + np.cross(ax, look) * np.sin(a_)
                h_, n_ = C.hit(c0 + d_ * .3, -d_)
                pts.append(h_)
                nr_.append(d_)
        pts, nr_ = np.array(pts), np.array(nr_)
        edge = np.array([[j in (0, rows_ - 1) or i in (0, cols - 1) for i in range(cols)] for j in range(rows_)]).ravel()
        r_ = np.linalg.norm((pts - RG.SHOULDER) - np.outer((pts - RG.SHOULDER) @ ax, ax), axis=1)
        pts = pts + nr_ * (np.maximum(np.median(r_) - r_, 0) + lift)[:, None]
        tp = pts + nr_ * (thick * np.where(edge, .72, 1.))[:, None]
        cen = tp.mean(0)
        tp = np.where(edge[:, None], tp + (cen - tp) * .045, tp)
        vv = np.concatenate([pts - nr_ * .006, tp])
        n_ = rows_ * cols
        ff = [tuple(i + n_ for i in q) for q in grid_faces(cols, rows_)]
        rim = [i for i in range(cols)] + [j * cols + cols - 1 for j in range(1, rows_)] + [(rows_ - 1) * cols + i for i in range(cols - 2, -1, -1)] + [j * cols for j in range(rows_ - 2, 0, -1)]
        side = [(rim[i], rim[(i + 1) % len(rim)], rim[(i + 1) % len(rim)] + n_, rim[i] + n_) for i in range(len(rim))]
        fn1 = face_normals(vv, ff)
        if fn1[0] @ look < 0:
            ff = [q[::-1] for q in ff]
        fs_ = face_normals(vv, side)
        side = [q if (n0 @ (vv[list(q)].mean(0) - cen)) > 0 else q[::-1] for q, n0 in zip(side, fs_)]
        return piece(vv, ff + side, mat, col, arm_w(rig, vv), ink=.8, resp=.8, smooth=45, uv=np.stack([vv[:, 1], vv[:, 2]], 1)), pts.reshape(rows_, cols, 3), nr_.reshape(rows_, cols, 3)
    p1, g1, n1 = patch(.60, 1.02, .50, .0006, .0085, RED, "toon_softleather", 6, 7)
    p2, g2, n2 = patch(.44, .64, .60, .0035, .0110, "#34343a", "toon_leather", 4, 7)
    out += [p1, p2]
    # dark pleat in the pocket, stud on the flap
    mid = np.array([g1[j, 3] + n1[j, 3] * .0098 for j in range(1, 6)])
    vv, ff = strip(mid, .0045, n1[1:6, 3], 0, .0004)
    out.append(piece(vv, ff, "toon_softleather", "#3a0a12", arm_w(rig, vv), ink=0, smooth=30))
    vv, ff = lathe([(.0042, 0), (.0042, .001), (.0028, .0022), (0, .0026)], 8, frame(g2[2, 3] + n2[2, 3] * .0142, n2[2, 3]))
    out.append(piece(vv, ff, "toon_metal", SILVER, arm_w(rig, vv), ink=.3, resp=1, smooth=50))
    # panel seams: beside the zip, yoke and middle of the back
    back = lambda x_, z_: (A(x_, .8, z_), A(0, -1, 0))
    for rays, n_ in (([front(EDGE_X(z_) + .027, z_) for z_ in (1.405, 1.37, 1.335, 1.30, 1.265, 1.23, 1.195, 1.165, 1.142)], 26),
                     ([(A(x_, 1, 1.395 - .15 * x_ * x_), A(0, -1, 0)) for x_ in (.002, .04, .08, .12, .145)], 12),
                     ([back(x_, 1.352 + .30 * x_ * x_) for x_ in np.linspace(0., .115, 7)], 22),          # yoke across the back
                     ([back(0., z_) for z_ in (1.398, 1.36, 1.31, 1.265, 1.22, 1.175, 1.145)], 18),        # centre back
                     ([back(.070, z_) for z_ in (1.345, 1.30, 1.26, 1.22, 1.18, 1.145)], 16)):               # back panels
        P, N = C.path(rays, n_)
        P = P + N * .0016
        vv, ff = strip(P, .0014, N, .0007)
        out.append(piece(vv, ff, "toon_softleather", "#7c0f1b", np.repeat(C.weights(P), 2, 0), ink=0))
    return [both(p, rig) for p in out]


def build(kit):
    rig = kit.rig
    ps, v, border, w, shell_piece, grid = jacket(rig)
    for p in ps:
        kit.add("kite_jacket", p)
    sl = sleeve(rig, v, border, w)
    for p in sl:
        kit.add("kite_jacket", both(p, rig))
    C = Cloth([shell_piece, sl[0]])
    for p in trim(rig, C):
        kit.add("kite_jacket", p)


def bones(B):
    for s, n in ((1, "l"), (-1, "r")):
        B[f"jacket_{n}_1"] = ((s * .11, -.10, 1.33), (s * .115, -.118, 1.22), "UpperChest")
        B[f"jacket_{n}_2"] = ((s * .115, -.118, 1.22), (s * .11, -.112, 1.105), f"jacket_{n}_1")
        B[f"collar_{n}"] = ((s * .070, -.055, 1.43), (s * .112, -.078, 1.494), "UpperChest")
