"""npckit: hands, legs, boots, garments and everything that lies on them."""
from npc_base import *


# ------------------------------------------------------------------ body parts taken from Kite
def tint(p, frm, to):
    """Recolours a piece by the ratio of two colours: shading in the vertex colours stays."""
    p["col"] = np.clip(p["col"] * (rgb(to) / np.maximum(rgb(frm), .02)), 0, 1)
    return p


def half(p, side):
    """The left (+1) or right (-1) half of a mirrored piece."""
    q = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in p.items()}
    fs = [f for f in p["f"] if p["v"][list(f)][:, 0].mean() * side > 0]
    ids = sorted({i for f in fs for i in f})
    new = {i: k for k, i in enumerate(ids)}
    q["f"] = [tuple(new[i] for i in f) for f in fs]
    for k in ("v", "col", "ink", "resp", "uv", "nk", "crease", "w", "ao", "nrm"):
        if q[k] is not None:
            q[k] = q[k][ids]
    return q


def hands(fig, kind="fingerless", col="#3a2a24", side=0, plate=True):
    """kind: fingerless, glove, bare, brass, wraps. side: 0 both, 1 left, -1 right."""
    ps = KB.hands(fig.rig)
    out = []
    for i, p in enumerate(ps):
        nail = i in (2, 4, 6, 8, 10)
        if p["mat"] == "toon_skin":
            tint(p, KB.SKIN, fig.skin)
        if i == 0:
            if kind == "bare":
                p["mat"], p["resp"] = "toon_skin", p["resp"] * 0
                p["col"][:] = rgb(fig.skin)
            elif kind == "brass":
                p["mat"], p["resp"] = "toon_metal", p["resp"] * 0 + 1
                p["col"][:] = rgb(BRASS)
            else:
                tint(p, KB.GLOVE, col)
        elif i > 10:
            if kind in ("bare", "brass", "wraps") or not plate:
                continue
            if i == 11:
                p["col"][:] = mix(col, "#000000", .25)
        elif kind in ("glove", "brass"):
            if nail:
                continue
            p["mat"] = "toon_leather" if kind == "glove" else "toon_metal"
            p["col"][:] = rgb(col if kind == "glove" else BRASS_DK)
            p["resp"] = p["resp"] * 0 + .8
        out.append(half(p, side) if side else p)
    return out


def trousers(fig, col=CHARCOAL, dark=None, loose=1.0, shin=1.0, top=1.085, seams=True, pads=False, mat="toon_twill", resp=.8):
    """Kite's trousers over this trunk. loose: width at the thigh, shin: at the top of the boot."""
    B = private("kite_body")
    B.suit_at = fig.torso.at
    B.TROUSER, B.TROUSER_DK, B.SEAM, B.PIPING = col, dark or mix(col, "#000000", .28), mix(col, "#000000", .55), mix(col, "#ffffff", .18)
    sec, w = B.LEG_SEC, curve([(.20, shin), (.36, shin), (.46, lerp(shin, loose, .6)), (.60, loose), (.74, lerp(loose, 1, .25)), (.86, 1.)])

    def wide(z):
        q = np.array(sec(z))
        q[..., :3] = q[..., :3] * np.asarray(w(z))[..., None]
        return q
    B.LEG_SEC = wide
    ps = B.legs(fig.rig)
    out = [ps[0]] + (ps[1:3] + [ps[5]] if seams else []) + (ps[6:] if pads else [])
    n = 26
    a = 360 * np.arange(n) / n
    a = a - 9 * np.sin(np.radians(2 * a))
    zs = np.linspace(.905, top, max(3, int((top - .905) / .045) + 1))
    v = np.concatenate([fig.torso.at(a, z) for z in zs])
    uv = np.stack([np.tile(180 - np.abs((a % 360) - 180), len(zs)) / 360 * .8, v[:, 2]], 1)
    out.append(piece(v, grid_faces(n, len(zs), True), mat, col, torso_w(fig.rig, v), ink=.9, resp=.7 * sstep(.915, .99, v[:, 2]), uv=uv,
                     nrm=KB.waist_normal(v), nk=sstep(.95, .906, v[:, 2])))
    for p in (out[0], out[-1]):
        p["mat"] = mat
        v = p["v"]
        q = np.arctan2(np.abs(v[:, 0]) - .085, -v[:, 1])
        fr, bk = np.clip(np.cos(q), 0, 1), np.clip(-np.cos(q), 0, 1)
        m = gauss(v[:, 2] - .505, .050) * (.55 + .45 * bk) + gauss(v[:, 2] - .855, .045) * (fr + .25) * sstep(.17, .06, np.abs(v[:, 0])) + .9 * gauss(v[:, 2] - .375, .030)
        p["resp"] = resp / .8 * np.clip(m, 0, 1) * .95       # folds only where the cloth is pressed: knee, groin, top of the boot
        p["uv"][:, 1] += .11 * np.tanh(v[:, 0] / .03)
    return out


def boots(fig, col=LEATHER, metal=BRASS, cap=True, straps=3, studs=False):
    """Kite's boots in another leather. straps: how many of the three buckled straps stay, cap: metal toe."""
    ps = KB.boots(fig.rig)
    out = ps[:3] + ([ps[3]] if cap else [])
    rest = ps[4:]
    for i in range(3):                              # strap, frame, prong
        if i < straps:
            out += rest[i * 3:i * 3 + 3]
    out += rest[9:] if studs else rest[9:10]           # lace flap with or without its brass studs
    for p in out:
        if p["mat"] == "toon_leather":
            tint(p, KB.BOOT, col)
        elif p["mat"] == "toon_metal":
            tint(p, KB.BRASS, metal)
    return out


def round_leg(fig, prof, mat, col, segs=20, c=(.0935, -.016), squash=1.12, resp=.8, ink=1., smooth=60, wave=0., bone="LeftLowerLeg"):
    """Turned piece round the left shin (boot tops, gaiters), mirrored. prof: [(radius, z), ...]."""
    a = 2 * np.pi * np.arange(segs) / segs
    v = np.concatenate([fw(c[0] + (r + wave * np.sin(a * 5 + i)) * np.sin(a), c[1] + (r + wave * np.sin(a * 5 + i)) * squash * np.cos(a), z + 0 * a) for i, (r, z) in enumerate(prof)])
    f = [q[::-1] for q in grid_faces(segs, len(prof), True)]
    col = np.repeat(np.array([rgb(c_) for c_ in col]), segs, 0) if isinstance(col, list) else col
    p = piece(v, f, mat, col, fig.rig.one(bone), ink=ink, resp=resp, smooth=smooth, uv=np.stack([np.tile(np.abs(a - np.pi) * .06, len(prof)), v[:, 2]], 1))
    return both(p, fig.rig)


def boot_top(fig, col=LEATHER, lining=LEATHER_LT, h=.10):
    """Wide turned-over top, riding boots of the time."""
    return round_leg(fig, [(.060, .318), (.064, .338), (.072, .338 + h * .5), (.080, .338 + h), (.077, .342 + h), (.069, .338 + h * .8), (.060, .338 + h * .3)],
                     "toon_leather", [mix(lining, "#000000", .2), lining, lining, lining, lining, mix(col, "#000000", .3), mix(col, "#000000", .5)])


# ------------------------------------------------------------------ garments
YOKE_Z = [1.100, 1.21, 1.26, 1.325, 1.38, 1.445, 1.462, 1.474, 1.480]
SLIM = np.array([(.140, .098, .096, -.002), (.146, .100, .098, -.002), (.150, .101, .101, -.003), (.158, .100, .106, -.005), (.160, .092, .104, -.008),
                 (.149, .077, .091, -.012), (.110, .069, .080, -.013), (.082, .065, .074, -.013), (.070, .063, .071, -.013)])
WIDE = np.array([(.150, .120, .116, -.002), (.178, .140, .135, -.002), (.179, .138, .131, -.003), (.180, .129, .127, -.005), (.178, .112, .119, -.008),
                 (.161, .088, .103, -.012), (.118, .077, .088, -.013), (.086, .070, .079, -.013), (.073, .067, .075, -.013)])
ARM_ROWS = [1.347, 1.369, 1.391, 1.412, 1.431, 1.446]
NECK_ROWS = [1.458, 1.467, 1.474, 1.480]
SLEEVES = {  # place along the arm: radius
    "shirt": [(0, .062), (.07, .061), (.17, .058), (.30, .055), (.42, .054), (.50, .055), (.60, .060), (.70, .065), (.79, .067), (.845, .063), (.875, .052), (.905, .038)],
    "coat": [(0, .066), (.07, .065), (.17, .063), (.30, .060), (.42, .057), (.50, .056), (.60, .056), (.70, .056), (.80, .057), (.905, .058)],
    "tight": [(0, .061), (.07, .059), (.17, .056), (.30, .052), (.42, .049), (.50, .048), (.60, .047), (.70, .045), (.80, .041), (.905, .037)],
    "big": [(0, .070), (.07, .071), (.17, .070), (.30, .068), (.42, .067), (.50, .068), (.60, .071), (.70, .075), (.80, .078), (.905, .078)],
}


class Shell:
    """Garment for the upper body: shell with armholes over this trunk, open or closed in front.

    ease: 0 fitted shirt .. 1 wide coat. off: metres above the body. hem: lower edge. edge: [(z, x), ...] distance of the
    front edge from the middle, None = closed up to the neck.
    """
    CF, CA, CB = 6, 6, 6

    def __init__(s, fig, ease=.2, off=.006, hem=1.04, edge=None, crease=1.):
        s.fig, s.off, s.ease = fig, off, ease
        s.yoke = curve(np.c_[YOKE_Z, lerp(SLIM, WIDE, ease)])
        s.C = lerp(A(.158, .010, 1.388), A(.168, .010, 1.386), ease)
        s.ar = lerp(.0615, .068, ease)
        low = np.linspace(hem, 1.325, max(4, int(round((1.325 - hem) / .050)) + 1))
        zs = np.concatenate([low, ARM_ROWS, NECK_ROWS])
        nb, na, CF, CA, CB = len(low) - 1, 6, s.CF, s.CA, s.CB
        nc, nr = CF + CA + CB + 1, len(zs)
        s.nc, s.nr = nc, nr
        ex = curve(edge) if edge else None
        P = np.zeros((nr, nc, 3))
        for j, z in enumerate(zs):
            a0 = 0.
            if ex is not None:
                aa = np.linspace(0, 80, 321)
                a0 = np.interp(max(float(ex(z)), 0), s.surf(aa, np.full(321, z))[:, 0], aa)
            cols = np.concatenate([np.linspace(a0, 63, CF + 1), np.linspace(63, 119, CA + 1)[1:], np.linspace(119, 180, CB + 1)[1:]])
            P[j] = s.surf(cols, np.full(nc, z))
        idx = s.idx = lambda i, j: j * nc + i
        v = P.reshape(-1, 3)
        hole = lambda i, j: CF <= i < CF + CA and nb <= j < nb + na
        border = [idx(i, nb) for i in range(CF, CF + CA + 1)] + [idx(CF + CA, j) for j in range(nb + 1, nb + na + 1)] \
            + [idx(i, nb + na) for i in range(CF + CA - 1, CF - 1, -1)] + [idx(CF, j) for j in range(nb + na - 1, nb, -1)]
        m = len(border)
        s.ax = unit(A(.93, 0, -.37))
        eu = unit(np.cross(A(0, -1, 0), s.ax))
        eu = eu * np.sign(eu[2])
        v[border] = [s.C + A(0, -1, 0) * s.ar * .97 * np.cos(t) + eu * s.ar * np.sin(t) for t in (np.radians(-45) - np.arange(m) * 2 * np.pi / m)]
        used = np.ones(len(v), bool)
        for i in range(CF + 1, CF + CA):
            for j in range(nb + 1, nb + na):
                used[idx(i, j)] = False
        fixed = ~used
        fixed[border] = True
        for j in range(nr):
            fixed[idx(0, j)] = fixed[idx(nc - 1, j)] = True
        for i in range(nc):
            fixed[idx(i, nr - 1)] = True
            for j in range(nr):
                fixed[idx(i, j)] |= zs[j] < 1.22
        faces = grid_faces(nc, nr, skip=hole)
        v = relax(v, faces, fixed, 12, .5)
        v[np.abs(P.reshape(-1, 3)[:, 0]) < 1e-9, 0] = 0
        a = s.a = np.degrees(np.arctan2(v[:, 0], -v[:, 1]))
        k2 = A(.0027, 1.)
        L = [((74, 1.312), (36, 1.268), .0120, .0060), ((78, 1.270), (40, 1.215), .0130, .0066),
             ((96, 1.30), (88, 1.19), .0110, .0050), ((60, 1.06), (74, 1.15), .0110, .0052),
             ((109, 1.315), (128, 1.13), .0110, .0050), ((101, 1.03), (112, 1.20), .0100, .0048), ((150, 1.03), (143, 1.19), .0110, .0044), ((125, 1.03), (130, 1.14), .0090, .0036)]
        d, cr = folds(np.stack([a, v[:, 2]], 1) * k2, [(np.array(p) * k2, np.array(q) * k2, w_, h_ * crease) for p, q, w_, h_ in L])
        edge_ = np.zeros(len(v), bool)
        edge_[border] = True
        for j in range(nr):
            edge_[idx(0, j)] = True
        for i in range(nc):
            edge_[idx(i, 0)] = True
        d[edge_ | (v[:, 2] > 1.38)] = 0
        v = v + unit(v * A(1, 1, 0) - A(0, .003, 0)) * d[:, None]
        v[np.abs(P.reshape(-1, 3)[:, 0]) < 1e-9, 0] = 0
        s.v, s.border, s.cr = v, border, cr * crease
        s.keep = np.nonzero(used)[0]
        new = np.full(len(v), -1)
        new[s.keep] = np.arange(len(s.keep))
        s.f = [tuple(int(new[i]) for i in q) for q in faces]
        fn = face_normals(v[s.keep], s.f)
        cen = np.array([v[s.keep][list(q)].mean(0) for q in s.f]) * A(1, 1, 0)
        if (fn * cen).sum() < 0:
            s.f = [q[::-1] for q in s.f]
        s.w = torso_w(fig.rig, v)
        s.zs = zs
        s.open = edge is not None

    def surf(s, a, z):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        low = s.fig.torso.at(a, np.minimum(z, 1.345), s.off)
        rx, rf, rb, c = np.moveaxis(s.yoke(z), -1, 0)
        t = np.radians(a)
        sn, k = np.sin(t), np.cos(t)
        q = (np.abs(sn) ** 2.45 + np.abs(k) ** 2.45) ** (-1 / 2.45)
        x, f = (rx + .5 * s.off) * sn * q, c + (np.where(k >= 0, rf, rb) + .6 * s.off) * k * q
        drop = sstep(1.38, 1.48, z) * (.050 * np.clip(k, 0, 1) ** .8 - .004 * np.clip(-k, 0, 1)) + .016 * sstep(.072, .150, np.abs(x)) * sstep(1.36, 1.45, z)
        return lerp(low, fw(x, f, z - drop), sstep(1.262, 1.345, z)[..., None])

    def body(s, mat="toon_softleather", col=IVORY, lining=None, resp=.5, ink=1.):
        """The shell as pieces; lining: colour of the inside, needed when the front is open."""
        rig, k = s.fig.rig, s.keep
        uv = np.stack([np.radians(s.a) * .16, s.v[:, 2]], 1)
        o = piece(s.v[k], s.f, mat, col, s.w[k], ink=ink, resp=resp * sstep(178, 140, np.abs(s.a[k])), uv=uv[k], crease=.34 * s.cr[k])
        out = [both(o, rig, seam=True)]
        v, sa = out[0]["v"], np.arctan2(out[0]["v"][:, 0], -out[0]["v"][:, 1])
        if mat == "toon_drape":                        # long folds from shoulder and waist, calm between the shoulder blades
            out[0]["uv"] = hang_uv((np.pi - np.abs(sa)) * np.sign(sa) * .16, v[:, 2])
            bk = sstep(1.75, 2.2, np.abs(sa))
            out[0]["resp"] = resp * lerp(1, .15 + .85 * sstep(1.24, 1.06, v[:, 2]), bk)
        else:
            out[0]["uv"][:, 1] += .13 * np.sin(sa)      # left and right do not wrinkle alike
            out[0]["resp"] = out[0]["resp"] * lerp(1, .22 + .78 * sstep(1.22, 1.08, v[:, 2]), sstep(1.75, 2.2, np.abs(sa)))
        s.cloth, s.cloth_piece = Cloth([out[0]]), out[0]
        s.cloth.src = out[0]
        if lining is not None:
            n = np.zeros_like(s.v[k])
            for q, fn in zip(s.f, face_normals(s.v[k], s.f)):
                for i in q:
                    n[i] += fn
            inner = s.v[k] - unit(n) * .005
            inner[np.abs(s.v[k][:, 0]) < 1e-9, 0] = 0
            seen = lambda q: (np.abs(s.a[k][list(q)]) < 100).all() or (s.v[k][list(q), 2] < s.zs[2]).all() or (s.v[k][list(q), 2] > 1.44).all()
            out.append(both(piece(inner, [q[::-1] for q in s.f if seen(q)], mat, lining, s.w[k], ink=0, resp=.1, uv=uv[k]), rig, seam=True))
            e = [int(np.nonzero(k == s.idx(0, j))[0][0]) for j in range(s.nr)]
            r = piece(np.stack([s.v[k][e], inner[e]], 1).reshape(-1, 3), grid_faces(2, s.nr), mat, mix(col, "#000000", .2), np.repeat(s.w[k][e], 2, 0), ink=0, resp=.1)
            if face_normals(r["v"], r["f"]).sum(0)[0] > 0:
                K.flip(r)
            out.append(both(r, rig))
        return out

    def sleeve(s, style="shirt", col=IVORY, mat="toon_softleather", end=.905, fold=1., resp=.9, scale=1.):
        """Left sleeve from the armhole to `end` (place along the arm), mirrored."""
        rig = s.fig.rig
        R = curve(SLEEVES[style])
        arm = Arm(s.C)
        ring0, m = s.v[s.border], len(s.border)
        tt = np.array([.04, .15, .28, .41, .51, .61, .70, .78, .85, .905])
        tt = np.append(tt[tt < end - .012], end)
        up0 = unit(A(0, 0, 1) - s.ax * s.ax[2])
        fr0 = np.cross(up0, s.ax)
        fr0 = fr0 * np.sign(fr0 @ A(0, -1, 0))
        ang0 = np.unwrap(np.arctan2((ring0 - s.C) @ up0, (ring0 - s.C) @ fr0))
        d = np.sign(ang0[-1] - ang0[0])
        even = ang0.mean() + d * (np.arange(m) - (m - 1) / 2) * 2 * np.pi / m
        k2 = A(arm.L[-1], .064 * np.pi / 180)
        L = [((.05, -40), (.25, 48), .0100, .0044), ((.07, 215), (.27, 132), .0105, .0044), ((.20, -60), (.36, 10), .0090, .0034), ((.40, -75), (.49, 62), .0095, .0054),
             ((.47, -85), (.575, 50), .0100, .0062), ((.60, -75), (.66, 66), .0105, .0054), ((.42, 228), (.50, 110), .0095, .0050), ((.56, 215), (.66, 118), .0100, .0050),
             ((.71, -35), (.845, 40), .0105, .0060), ((.70, 72), (.86, 112), .0100, .0056), ((.72, 190), (.86, 138), .0105, .0060), ((.74, -110), (.865, -62), .0100, .0056)]
        L = [(np.array(p) * k2, np.array(q) * k2, w_, h_ * fold) for p, q, w_, h_ in L]
        rows, cr = [ring0], [np.zeros(m)]
        for i, t in enumerate(tt):
            p, T, fr, up = arm.at(t, s.ax if i == 0 else None)
            a = lerp(ang0, even, sstep(0, .15, t))
            c, sn = np.cos(a), np.sin(a)
            r = float(R(t)) * scale
            g, e = folds(np.stack([np.full(m, t), (np.degrees(a) + 100) % 360 - 100], 1) * k2, L)
            g = g * sstep(.02, .12, t) * sstep(0, .03, end - t + .004)
            if style == "shirt":
                g = g + .0048 * np.sin(a * 8 + 1.3) * sstep(.74, .85, t) * sstep(.905, .875, t) - .009 * gauss(t - .79, .09) * np.clip(-sn, 0, 1) * -1
            cr.append(e)
            q = p + fr * ((r + g) * c)[:, None] + up * ((r * .985 + g) * sn)[:, None]
            rows.append(lerp(ring0 + (p - s.C), q, sstep(0, .15, t)) if t < .15 else q)
        v = np.concatenate(rows)
        ss = np.repeat(np.concatenate([[0], tt]), m)
        k = sstep(0, .16, ss)[:, None]
        W = np.tile(s.w[s.border], (len(rows), 1)) * (1 - k) + arm_w(rig, v) * k
        uv = np.stack([np.tile(.42 * (.5 - np.abs(np.arange(m) / m - .5)), len(rows)), ss * arm.L[-1]], 1)
        o = orient(piece(v, grid_faces(m, len(rows), True), mat, col, W, ink=1, resp=resp * lerp(.5, 1., sstep(.18, .48, ss)), uv=uv, crease=.34 * fold * np.concatenate(cr)))
        sm = np.vstack([ring0, ring0[:1]])
        N = unit(sm - s.C + s.ax * .05)
        vv, ff = tube(sm + N * .0005, .0015, 4, N, caps=False)
        seam = orient(piece(vv, ff, mat, mix(col, "#000000", .35), np.repeat(np.vstack([s.w[s.border], s.w[s.border][:1]]), 4, 0), ink=.3, resp=.1))
        return [both(o, rig), both(seam, rig)]

    def rim(s, r=.004, col=None, mat="toon_softleather"):
        """Bound edge round the armholes of a garment without sleeves."""
        ring = s.v[s.border]
        P = np.vstack([ring, ring[:1]])
        vv, ff = tube(P, r, 6, unit(P - s.C), caps=False)
        return both(orient(piece(vv, ff, mat, col, np.repeat(np.vstack([s.w[s.border], s.w[s.border][:1]]), 6, 0), ink=.6, resp=.3)), s.fig.rig)

    def collar(s, prof, mat="toon_softleather", col=IVORY, inside=None, front=(1., 1.), turn=99, resp=.35, ink=.9, smooth=60):
        """Collar from the neck line. prof: [(out, up), ...] in metres from the seam outwards and up, over the edge and back.

        front: factors for (out, up) at the front edge. turn: from this row on the colour `inside` is used.
        """
        nc = s.nc
        base = np.array([s.v[s.idx(i, s.nr - 1)] for i in range(nc)])
        k = np.linspace(0, 1, nc)
        r = unit((base - A(0, .010, 0)) * A(1, 1, 0))
        fo, fu = (lerp(f_, 1., sstep(0, .45, k))[:, None] for f_ in front)
        rows = [base + r * o * fo + A(0, 0, u) * fu for o, u in prof]
        v = np.concatenate(rows)
        mid = np.tile(np.abs(base[:, 0]) < 1e-9, len(rows))
        v[mid, 0] = 0
        bw = np.tile(s.w[[s.idx(i, s.nr - 1) for i in range(nc)]], (len(rows), 1))
        up = np.clip(np.repeat([u for _, u in prof], nc) / .05, 0, 1)[:, None] * .35
        W = bw * (1 - up) + s.fig.rig.one("Neck") * up
        f = grid_faces(nc, len(rows))
        fn = face_normals(v, f)
        o_, u_ = np.array(prof, float).T
        out_ = np.sign((o_ * np.roll(u_, -1) - np.roll(o_, -1) * u_).sum())      # rises outside (+) or inside (-, turned collar)
        if fn[1 * (nc - 1) + nc // 2] @ r[nc // 2] * out_ < 0:
            f = [q[::-1] for q in f]
        c = np.repeat(np.array([rgb(inside if inside and j >= turn else col) for j in range(len(rows))]), nc, 0)
        uv = np.stack([np.tile(k * .24, len(rows)), np.repeat(np.arange(len(rows)) * .02, nc)], 1)
        if s.open and base[0, 0] > .004:               # closed front end
            e = tuple(j * nc for j in range(len(rows)))
            f = f + [e if face_normals(v, [e])[0][0] < 0 else e[::-1]]
        return both(piece(v, f, mat, c, W, ink=ink, resp=resp, uv=uv, smooth=smooth), s.fig.rig, seam=True)


def roll_collar(sh, r=.021, col=IVORY, mat="toon_softleather", bump=.14, out=.010, up=.012, fall=.13):
    """Thick shearling roll along the neck line of a garment; on an open coat it runs down both front edges and thins out there."""
    ring = [sh.idx(i, sh.nr - 1) for i in range(sh.nc)]
    top = sh.v[ring[0]][2]
    down = [j for j in range(sh.nr - 1) if sh.v[sh.idx(0, j)][2] > top - fall] if sh.open else []
    ids = [sh.idx(0, j) for j in down] + ring
    base, w = sh.v[ids], sh.w[ids]
    L = np.vstack([base, base[-2::-1] * A(-1, 1, 1)])
    W = np.vstack([w, sh.fig.rig.swap(w[-2::-1])])
    n = 64
    if not sh.open:
        L, W = np.vstack([L, L[:1]]), np.vstack([W, W[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    t = np.linspace(0, d[-1], n)
    P = np.stack([np.interp(t, d, L[:, k]) for k in range(3)], 1)
    W = np.stack([np.interp(t, d, W[:, k]) for k in range(W.shape[1])], 1)
    for _ in range(2):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    q = t / d[-1]
    e = np.minimum(q, 1 - q) * d[-1]                       # metres from the nearer end
    k = sstep(fall * .55, fall * 1.15, e) if sh.open else np.ones(n)
    P = P + unit((P - A(0, .010, 0)) * A(1, 1, 0)) * (out * lerp(.9, 1, k))[:, None] + A(0, 0, 1) * (up * k)[:, None]
    i_ = np.arange(n)
    rr = r * (1 + bump * (.6 * np.sin(i_ * .9) + .5 * np.sin(i_ * 1.63 + 1))) * (np.interp(e, [0, .012, .05, fall * 1.1], [.12, .42, .62, 1]) if sh.open else 1)
    v, f = tube(P, rr, 9, (0, 0, 1) if not sh.open else (0, -.5, 1), 1.1, caps=sh.open)
    return orient(piece(v, f, mat, mix(col, IVORY_DK if col == IVORY else mix(col, "#000000", .3), .55 * sstep(.2, -.8, np.sin(np.repeat(i_, 9) * .9))), np.repeat(W, 9, 0), ink=.9, resp=.1))


STAND = [(0, -.002), (.003, .012), (.003, .034), (.001, .037), (-.003, .035), (-.005, .010)]
TURNED = [(0, -.002), (-.003, .018), (-.001, .034), (.006, .039), (.016, .032), (.029, .008), (.027, .004), (.014, .020)]
HIGH = [(0, -.002), (.002, .020), (.010, .050), (.022, .078), (.021, .082), (.016, .078), (.004, .050), (-.004, .012)]


class Arm:
    """Centre line of the left sleeve, place t = 0 armhole .. 1 wrist (elbow about .55)."""

    def __init__(s, C=None):
        C = A(.160, .010, 1.388) if C is None else C
        E, W, S = RG.ELBOW, RG.WRIST, RG.SHOULDER
        s.P = spline([C, S + RG.ARM * .060 + A(.004, 0, .002), lerp(S, E, .55), E + A(.002, .004, 0), lerp(E, W, .5), lerp(E, W, .97)], 10)
        s.G = np.gradient(s.P, axis=0)
        s.L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))])

    def at(s, t, ax=None):
        q = t * s.L[-1]
        over = max(0., q - s.L[-1])
        p = np.array([np.interp(q, s.L, s.P[:, k]) for k in range(3)])
        T = unit(np.array([np.interp(q, s.L, s.G[:, k]) for k in range(3)]))
        p = p + T * over
        if ax is not None:
            T = unit(T + ax)
        up = unit(A(0, 0, 1) - T * T[2])
        fr = np.cross(up, T)
        return p, T, fr * np.sign(fr @ A(0, -1, 0)), up


def arm_tube(fig, prof, mat, col, segs=14, side=0, resp=.8, ink=.9, smooth=60, rib=0., caps=False, bone=None, flat=1.):
    """Turned piece round the arm: cuffs, bracers, rolled sleeves, bare forearms. prof: [(t, radius), ...], col: one or one per ring."""
    arm = Arm()
    a = 2 * np.pi * np.arange(segs) / segs
    rows = []
    for t, r in prof:
        p, T, fr, up = arm.at(t)
        rr = r - rib * (np.arange(segs) % 2)
        rows.append(p + fr * (rr * np.cos(a))[:, None] + up * (rr * flat * np.sin(a))[:, None])
    v = np.concatenate(rows)
    f = grid_faces(segs, len(rows), True)
    if caps:
        f += [tuple(range(segs))[::-1], tuple(range((len(rows) - 1) * segs, len(rows) * segs))]
    c = np.repeat(np.array([rgb(q) for q in col]), segs, 0) if isinstance(col, list) else col
    w = arm_w(fig.rig, v) if bone is None else fig.rig.one(bone)
    uv = np.stack([np.tile(np.abs(a - np.pi) * .04, len(rows)), np.repeat([t * .51 for t, _ in prof], segs)], 1)
    p = piece(v, f, mat, c, w, ink=ink, resp=resp, smooth=smooth, uv=uv)
    p = orient(p)
    return p if side == 1 else mirror(p, fig.rig) if side == -1 else both(p, fig.rig)


def forearm(fig, side=0, t0=.42, mat="toon_skin", col=None, k=1.):
    """Bare forearm from above the elbow to the glove."""
    return arm_tube(fig, [(t0, .044 * k), (.52, .0425 * k), (.58, .0425 * k), (.66, .0440 * k), (.74, .0410 * k), (.82, .0350 * k), (.90, .0295 * k), (.96, .0270)], mat, col or fig.skin, 14, side, resp=0., ink=.9)


def upper_arm(fig, side=0, col=None, k=1.):
    """Bare shoulder and upper arm below a garment without sleeves."""
    return arm_tube(fig, [(-.02, .050 * k), (.06, .057 * k), (.14, .0575 * k), (.24, .053 * k), (.34, .049 * k), (.44, .045 * k), (.53, .0428 * k)], "toon_skin", col or fig.skin, 16, side, resp=0., ink=.9)


def chest(fig, z0=1.27):
    """Skin in the opening of a collar."""
    a, zs = np.linspace(-62, 62, 11), np.linspace(z0, 1.452, 7)
    v = np.concatenate([fig.torso.at(a, z, -.001) for z in zs])
    p = piece(v, grid_faces(11, 7), "toon_skin", fig.skin, torso_w(fig.rig, v), ink=.3)
    if face_normals(p["v"], p["f"]).sum(0)[1] > 0:
        K.flip(p)
    return p


def cuff(fig, kind, col, trim=BRASS, mat="toon_softleather", side=0):
    """band: buttoned linen band; deep: wide turned-back coat cuff with buttons; roll: rolled-up sleeve; fur: thick roll."""
    dk = mix(col, "#000000", .3)
    if kind == "band":
        return [arm_tube(fig, [(.885, .036), (.890, .0415), (.935, .0395), (.945, .037), (.93, .033)], mat, [dk, col, col, col, dk], 14, side, .3)]
    if kind == "roll":
        return [arm_tube(fig, [(.43, .050), (.435, .0605), (.455, .0640), (.475, .0630), (.480, .0660), (.505, .0670), (.525, .0625), (.520, .0520), (.49, .046)], mat,
                         [dk, col, col, dk, col, col, col, dk, dk], 16, side, .5, smooth=50)]
    if kind == "fur":
        return [arm_tube(fig, [(.80, .055), (.79, .068), (.815, .077), (.845, .076), (.875, .078), (.905, .070), (.90, .052)], mat, col, 16, side, .3, rib=.0035)]
    out = [arm_tube(fig, [(.86, .050), (.72, .0655), (.725, .0690), (.80, .0705), (.895, .0735), (.905, .0725), (.895, .0640), (.84, .055)], mat, [dk, col, col, col, col, col, dk, dk], 18, side, .5),
           arm_tube(fig, [(.735, .0700), (.738, .0718), (.752, .0722), (.756, .0706)], "toon_metal", trim, 18, side, 1., .4)]
    arm = Arm()
    for t in (.775, .825, .875):
        p, T, fr, up = arm.at(t)
        d = unit(fr * .55 + up)
        q = p + d * .0712
        b = KG.stud(q, d, .0062, trim, arm_w(fig.rig, q[None]))
        out.append(b if side == 1 else mirror(b, fig.rig) if side == -1 else both(b, fig.rig))
    return out


# ------------------------------------------------------------------ what lies on the clothes
def lay(C, pts, n, lift=.0006):
    """Path through rough points (x, y, z), pulled onto the cloth. Returns points and normals."""
    Q = resample(spline(np.array(pts, float), 8), n)
    P, N = np.array([C.near(q) for q in Q]).transpose(1, 0, 2)
    sg = np.sign(((P - A(0, .0, 0)) * A(1, 1, 0) * N).sum(1))
    N = N * np.where(sg == 0, 1, sg)[:, None]
    for _ in range(2):
        N[1:-1] = unit(N[:-2] + 2 * N[1:-1] + N[2:])
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    for i in range(n):                                # never below the cloth
        h = C.near(P[i])[0]
        d = (h - P[i]) @ N[i]
        P[i] = P[i] + N[i] * max(d, 0)
    return P + N * lift, N


def strap(fig, C, pts, width, col=LEATHER, n=22, thick=.0036, mat="toon_leather", sym=False, lift=.0006, edge=None, resp=.8):
    P, N = lay(C, pts, n, lift)
    W = C.weights(P)
    v, f = strip(P, width / 2, N, 0, thick)
    out = [orient(piece(v, f, mat, col, np.repeat(W, 4, 0), ink=.8, resp=resp, smooth=35, uv=np.stack([np.repeat(np.linspace(0, .4, n), 4), np.tile([0, .004, width, width + .004], n)], 1)))]
    if edge:                                          # trimmed borders
        _, S, _ = frames(P, N)
        for s_ in (-1, 1):
            v, f = strip(P + S * (width * .40 * s_) + N * (thick + .0005), width * .06, N)
            out.append(piece(v, f, "toon_metal" if edge == BRASS else mat, edge, np.repeat(W, 2, 0), ink=0, resp=1))
    return [both(p, fig.rig) for p in out] if sym else out


def belt(fig, C, z, width=.036, col=LEATHER, thick=.0042, buckle=BRASS, tilt=0., n=30, a_b=0., mat="toon_leather", lift=.001, size=1.35):
    """Closed belt found by rays from outside; z: height, tilt: metres lower on her left side."""
    a = np.radians(np.linspace(0, 360, n + 1)[:-1])
    dr = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
    zz = z - tilt * np.sin(a) + .004 * np.cos(a) * -1
    rad = []
    for d, z_ in zip(dr, zz):
        r = []
        for dz in (-width * .42, 0, width * .42):
            h = C.tree.ray_cast(d * .7 + A(0, 0, z_ + dz), -d)
            r.append(np.hypot(h[0][0], h[0][1]) if h[0] is not None else 0)
        rad.append(max(r))
    rad = np.array(rad)
    for _ in range(2):
        rad = np.maximum(rad, (np.roll(rad, 1) + np.roll(rad, -1)) / 2)
    P = dr * rad[:, None] + A(0, 0, 1) * zz[:, None]
    W = C.weights(P)
    rows = [P + dr * (lift + d) + A(0, 0, h * width / 2) for d, h in ((0., -1), (thick, -.86), (thick * 1.1, 0), (thick, .86), (0., 1))]
    v = np.stack(rows, 1).reshape(-1, 3)
    f = [(i * 5 + k, (i + 1) % n * 5 + k, (i + 1) % n * 5 + k + 1, i * 5 + k + 1) for i in range(n) for k in range(4)]
    out = [piece(v, f, mat, col, np.repeat(W, 5, 0), ink=.8, resp=.9, smooth=40, uv=np.stack([np.repeat(np.linspace(0, .9, n), 5), np.tile(np.linspace(0, width, 5), n)], 1))]

    def at(deg, lift_=0.):
        """Place on the belt: point, outward normal, weights."""
        i = deg % 360 / 360 * n
        j, t = int(i) % n, i % 1
        p = lerp(P[j], P[(j + 1) % n], t)
        d = unit(lerp(dr[j], dr[(j + 1) % n], t))
        return p + d * (lift + thick + lift_), d, W[j:j + 1]
    if buckle:
        o, nn, w = at(a_b, .0005)
        out += buckle_at(fig.rig, frame(o, nn), width * 1.5 * size / 1.35, width * size, buckle, np.repeat(w, 1, 0) if False else (lambda q: np.repeat(w, len(q), 0)), bar=width * .11, depth=.005)
    return out, at


def hang(fig, at, deg, size, col, mat="toon_leather", trim=BRASS, drop=.55):
    """Pouch on a belt (Kite's pouch), `at` from belt()."""
    o, n, w = at(deg)
    n = unit(n * A(1, 1, 0))
    return KG.pouch(fig.rig, frame(o - A(0, 0, size[1] * (drop - .35)), n), size, col, lambda v: np.repeat(w, len(v), 0), mat, trim=trim)


def patch(fig, C, left, right, n, m, lift=.0008, thick=.003, mat="toon_softleather", col=IVORY, back=False, sym=False, resp=.3, ink=.8, swell=0., top=False, trim=None):
    """Ruled panel on the cloth between two curves of front-view points (x, z): lapels, pockets, bibs, yokes.

    top: the points are (x, y) and the panel is laid on from above (epaulettes).
    """
    L, R = (resample(spline(np.array(q, float), 6), n) for q in (left, right))
    u = np.linspace(0, 1, m)
    G = L[:, None] * (1 - u)[None, :, None] + R[:, None] * u[None, :, None]
    pts, nr = [], []
    for a, b in G.reshape(-1, 2):
        o, d = (A(a, b, 2), A(0, 0, -1)) if top else (A(a, 1 if back else -1, b), A(0, -1 if back else 1, 0))
        for _ in range(40):                           # beside the cloth (armhole): slide towards the middle
            h = C.tree.ray_cast(o, d)
            if h[0] is not None:
                break
            o = o - A(np.sign(a) * .003, 0, 0)
        nn = np.array(h[1])
        pts.append(np.array(h[0]))
        nr.append(nn * (-1 if nn @ d > 0 else 1))
    pts, nr = np.array(pts), np.array(nr)
    avg = A(0, 0, 1) if top else A(0, 1 if back else -1, 0)
    nr = unit(nr + .35 * avg)
    uu, vv = np.meshgrid(u, np.linspace(0, 1, n))
    edge = ((uu < 1e-6) | (uu > 1 - 1e-6) | (vv < 1e-6) | (vv > 1 - 1e-6)).ravel()
    sw = (swell * (1 - (2 * uu - 1) ** 2) * (1 - (2 * vv - 1) ** 2)).ravel()
    tp = pts + nr * (lift + thick * np.where(edge, .7, 1) + sw)[:, None]
    bt = pts + nr * (lift - .004)
    N = n * m
    v = np.concatenate([tp, bt])
    f = grid_faces(m, n)
    rim = list(range(m)) + [j * m + m - 1 for j in range(1, n)] + [(n - 1) * m + i for i in range(m - 2, -1, -1)] + [j * m for j in range(n - 2, 0, -1)]
    sd = [(rim[i], rim[i] + N, rim[(i + 1) % len(rim)] + N, rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    if (face_normals(v, f) @ avg).sum() < 0:
        f = [q[::-1] for q in f]
    cen = tp.mean(0)
    fs = face_normals(v, sd)
    if sum(q_ @ (v[list(q)].mean(0) - cen) for q, q_ in zip(sd, fs)) < 0:
        sd = [q[::-1] for q in sd]
    W = C.weights(pts)
    out = [piece(v, f + sd, mat, col, np.concatenate([W, W]), ink=ink, resp=resp, smooth=45, uv=np.stack([v[:, 0], v[:, 1 if top else 2]], 1))]
    if trim is not None:                              # metal or coloured piping along the border
        P = tp[rim + rim[:1]] + np.array(nr)[rim + rim[:1]] * .0006
        vv_, ff = tube(P, .0016, 5, np.array(nr)[rim + rim[:1]], caps=False)
        out.append(orient(piece(vv_, ff, "toon_metal" if isinstance(trim, str) and trim in (BRASS, STEEL) else mat, trim, np.repeat(W[rim + rim[:1]], 5, 0), ink=.3, resp=1)))
    return [both(p, fig.rig) for p in out] if sym else out


def buttons(fig, C, spots, r=.0062, col=BRASS, lift=.001, sym=False, back=False):
    out = []
    for x, z in spots:
        h, n = C.hit(A(x, 1 if back else -1, z), A(0, -1 if back else 1, 0))
        p = KG.stud(h + n * lift, n, r, col, C.weights(h), segs=9)
        out.append(both(p, fig.rig) if sym else p)
    return out


def skirt(fig, z0, z1, a0, a1, flare=.10, off=.012, cols=10, rows=8, col=GREEN, lining=OXBLOOD_DK, mat="toon_drape", wave=.010, nw=3., hem=None, trim=None, sym=True,
          resp=.6, start=0., soft=True):
    """Hanging cloth below the waist (coat tails, aprons, tunics) from angle a0 to a1 (0 front, 90 her left, 180 back).

    hem: [(angle, metres shorter), ...]. Hangs on the skirt_* bones, stiff cloth (soft=False) on hips and thighs.
    """
    rig = fig.rig
    a = np.linspace(a0, a1, cols)
    t = np.linspace(0, 1, rows)
    cut = curve(hem)(a) if hem else 0 * a
    out_, in_ = [], []
    for tt in t:
        z = z0 + (z1 + cut - z0) * tt
        b = fig.torso.at(a, np.maximum(z, .915), off)
        d = unit((b - A(0, 0, 0)) * A(1, 1, 0))
        k = flare * tt ** 1.15 + start * sstep(0, .15, tt) + wave * tt * np.cos(np.radians(a) * 2 * nw + .6)
        q = b + d * k[:, None]
        q[:, 2] = z
        out_.append(q)
        in_.append(q - d * .0045)
    v = np.concatenate(out_ + in_)
    n = rows * cols
    f = grid_faces(cols, rows)
    rim = list(range(cols)) + [j * cols + cols - 1 for j in range(1, rows)] + [(rows - 1) * cols + i for i in range(cols - 2, -1, -1)] + [j * cols for j in range(rows - 2, 0, -1)]
    fn = face_normals(v, f)
    if sum(x @ (v[list(q)].mean(0) * A(1, 1, 0)) for q, x in zip(f, fn)) < 0:
        f = [q[::-1] for q in f]
    sd = [(rim[i], rim[i] + n, rim[(i + 1) % len(rim)] + n, rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    cen = v.mean(0)
    sd = [q if x @ (v[list(q)].mean(0) - v[:n].reshape(rows, cols, 3)[rows // 2, cols // 2]) > 0 else q[::-1] for q, x in zip(sd, face_normals(v, sd))]
    tt = np.tile(np.repeat(t, cols), 2)
    aa = np.tile(np.tile(a, rows), 2)
    k0 = sstep(.0, .30, tt)[:, None]
    hipw = torso_w(rig, v * A(1, 1, 0) + A(0, 0, 1) * np.maximum(v[:, 2:3], .99), 0)
    x = v[:, 0]
    if soft:
        bk, lf = sstep(70, 120, np.abs(aa))[:, None], sstep(-.03, .03, x)[:, None]
        low = 0
        for w_, share in (("front", 1 - bk), ("back", bk)):
            for sd_, sh in (("l", lf), ("r", 1 - lf)):
                low = low + rig.chain([f"skirt_{w_}_{sd_}_1", f"skirt_{w_}_{sd_}_2"], tt * 2) * share * sh
    else:
        lf = sstep(-.05, .05, x)[:, None]
        low = (rig.one("LeftUpperLeg") * lf + rig.one("RightUpperLeg") * (1 - lf)) * .55 + rig.one("Hips") * .45
    W = hipw * (1 - k0) + low * k0
    uv = hang_uv(np.radians(aa) * .17, v[:, 2])
    fo = piece(v[:n], f, mat, col, W[:n], ink=1, resp=resp * lerp(.55, 1, tt[:n]), uv=uv[:n], crease=.25 * tt[:n] * np.clip(-np.cos(np.radians(aa[:n]) * 2 * nw + .6), 0, 1))
    fi = piece(v[n:], [q[::-1] for q in f], mat, lining, W[n:], ink=0, resp=.2, uv=uv[n:])
    rm = piece(v, sd, mat, mix(col, "#000000", .15), W, ink=0, resp=.1)
    out = [fo, fi, rm]
    if trim:
        ids = [j * cols for j in range(rows)] + [(rows - 1) * cols + i for i in range(1, cols)] + ([j * cols + cols - 1 for j in range(rows - 2, -1, -1)] if a1 < 175 else [])
        P = v[ids]
        N = unit(P * A(1, 1, 0))
        vv, ff = strip(P + N * .0008, .0042, N, 0, .0014)
        out.append(orient(piece(vv, ff, "toon_metal" if trim == BRASS else mat, trim, np.repeat(W[ids], 4, 0), ink=.2, resp=1, smooth=40)))
    if sym:
        out = [both(p, rig) for p in out]
        for p in out[:2]:                              # the other half hangs in other folds
            p["uv"][len(p["uv"]) // 2:] += hang_uv(3.37, 1.9)
    return out


CAPE_SEC = curve([(.40, .290, .175, .215, -.005), (.80, .266, .158, .182, -.005), (1.10, .248, .142, .156, -.006), (1.33, .236, .126, .136, -.008), (1.41, .214, .112, .124, -.010),
                  (1.445, .176, .098, .112, -.012), (1.464, .126, .084, .096, -.013), (1.478, .084, .073, .081, -.013)])


def cape(fig, z1=.50, a0=22, col=GREEN, lining=OXBLOOD, mat="toon_drape", cols=15, wave=.016, flare=1., trim=None, a1=180, sym=True, short=None, wide=1.):
    """Coat or cape worn over the shoulders; hangs on the bones cape_1..3 (chains={"cape": ...})."""
    if sym:
        a1, cols, sym = 360 - a0, 2 * cols - 1, False
    zs = np.concatenate([[1.478, 1.466, 1.452, 1.436, 1.412, 1.378], np.linspace(1.33, z1, max(4, int((1.33 - z1) / .09)))])
    a = np.linspace(a0, a1, cols)
    rows, cr = [], []
    for z in zs:
        zz = z if short is None or z > 1.3 else z + (1.33 - z) * curve(short)(np.minimum(a, 360 - a)) / max(1.33 - z1, .01)
        S = CAPE_SEC(zz + 0 * a)
        t = np.radians(a)
        sn, k = np.sin(t), np.cos(t)
        q = (np.abs(sn) ** 2.3 + np.abs(k) ** 2.3) ** (-1 / 2.3)
        dn = sstep(1.33, z1, zz)
        g = 1 + (flare - 1) * dn
        ph = np.cos(np.radians(a) * 9 + .9 * np.sin(np.radians(a) * 1.5) + .5)
        w = wave * (.25 * sstep(1.30, 1.1, zz) + .95 * dn) * ph * (1 + .35 * np.sin(np.radians(a) * 2.5))
        cr.append(.30 * dn * np.clip(-ph, 0, 1) ** 2)
        x, f = (S[:, 0] * g * wide + w) * sn * q, S[:, 3] + (np.where(k > 0, S[:, 1], S[:, 2]) * g + w) * k * q
        drop = sstep(1.38, 1.48, zz) * (.050 * np.clip(k, 0, 1) ** .8) + .014 * sstep(.08, .18, np.abs(x)) * sstep(1.36, 1.45, zz)
        rows.append(fw(x, f, zz - drop))
    nr = len(rows)
    v = np.concatenate(rows)
    f = grid_faces(cols, nr)
    c = np.array([v[list(q)].mean(0) for q in f]) * A(1, 1, 0)
    if (face_normals(v, f) * c).sum() < 0:
        f = [q[::-1] for q in f]
    n = np.zeros_like(v)
    for q, x in zip(f, face_normals(v, f)):
        for i in q:
            n[i] += x
    n = unit(n)
    inn = v - n * .005
    seam = np.abs(v[:, 0]) < 1e-9
    inn[seam, 0] = 0
    k = np.clip((1.40 - v[:, 2]) / (1.40 - z1), 0, 1)
    top = sstep(0, .16, k)[:, None]
    sh = sstep(.07, .16, np.abs(v[:, 0]))[:, None] * .5 * sstep(1.36, 1.42, v[:, 2])[:, None]
    lf = (v[:, 0] > 0)[:, None]
    rig = fig.rig
    up = rig.one("UpperChest") * (1 - sh) + (rig.one("LeftShoulder") * lf + rig.one("RightShoulder") * (1 - lf)) * sh
    W = up * (1 - top) + rig.chain(["cape_1", "cape_2", "cape_3"], k * 3) * top
    uv = hang_uv(np.tile(np.radians(a - 180) * .22, nr), v[:, 2])
    calm = lerp(1, sstep(1.28, .98, v[:, 2]), np.tile(sstep(95, 130, np.minimum(a, 360 - a)), nr))      # quiet cloth between the shoulder blades
    out = [piece(v, f, mat, col, W, ink=1, resp=.15 + .75 * calm * sstep(1.38, 1.15, v[:, 2]), uv=uv, crease=np.concatenate(cr)), piece(inn, [q[::-1] for q in f], mat, lining, W, ink=0, resp=.2, uv=uv)]
    for ids in ([j * cols for j in range(nr)], [(nr - 1) * cols + i for i in range(cols)], [j * cols + cols - 1 for j in range(nr)][::-1]):
        if sym and np.abs(v[ids][:, 0]).max() < 1e-6:
            continue
        r = piece(np.stack([v[ids], inn[ids]], 1).reshape(-1, 3), grid_faces(2, len(ids)), mat, mix(col, "#000000", .2), np.repeat(W[ids], 2, 0), ink=0, resp=.1)
        m = v.reshape(nr, cols, 3)[nr // 2, cols // 2]
        fn = face_normals(r["v"], r["f"])
        if sum(x @ (r["v"][list(q)].mean(0) - m) for q, x in zip(r["f"], fn)) < 0:
            K.flip(r)
        out.append(r)
        if trim:
            vv, ff = strip(v[ids] + n[ids] * .0008, .0055, n[ids], 0, .0014)
            out.append(orient(piece(vv, ff, "toon_metal" if trim == BRASS else mat, trim, np.repeat(W[ids], 4, 0), ink=.2, resp=1, smooth=40)))
    return [both(p, rig, seam=True) for p in out] if sym else out


CAPE_CHAIN = {"cape": ([(0, .125, 1.40), (0, .150, 1.08), (0, .180, .76), (0, .205, .46)], "UpperChest", "cape")}


def scarf(fig, col=OXBLOOD, stripe=None, r=.030, tails=(), z=1.452, n=26, mat="toon_softleather", wide=1., knot=True):
    """Thick wound neck cloth, two turns. tails: [(points, width, chain or None), ...] in metres."""
    out = []
    rig = fig.rig
    a = np.linspace(0, 2 * np.pi, n + 1)
    for i, (dz, rr, k) in enumerate(((0., 1., 1.), (.026, .84, .88))):
        P = np.stack([.082 * wide * k * np.sin(a + i), .004 - .080 * wide * k * np.cos(a + i) - .012 * np.cos(a + i) * (1 - i), z + dz - .022 * np.cos(a + i) * (1 - .3 * i) + .004 * np.sin(3 * a)], 1)
        P[-1] = P[0]
        rad = r * rr * (1 + .10 * np.sin(5 * a + i * 2))
        v, f = tube(P, rad, 9, (0, 0, 1), 1.05, caps=False)
        c = np.tile(rgb(col), (len(v), 1))
        if stripe:
            c = np.where((np.repeat(np.arange(n + 1), 9) % 6 < 3)[:, None], c, rgb(stripe))
        out.append(orient(piece(v, f, mat, c, rig.mixw([("Neck", np.full(len(v), .6)), ("UpperChest", np.full(len(v), .4))]), ink=1, resp=.7, uv=np.stack([np.tile(np.abs(np.arange(9) - 4) * .02, n + 1), np.repeat(a * .08, 9)], 1))))
    for pts, w, chain in tails:
        m = 22
        P = resample(spline(np.array(pts, float), 8), m)
        t = np.linspace(0, 1, m)
        T = unit(np.gradient(P, axis=0))
        side = unit(np.cross(T, A(0, -1, .15)))
        N = np.cross(side, T)
        ww = w / 2 * (.65 + .35 * sstep(0, .25, t))
        rows = []
        for u_, h in ((-1, 0), (-.5, .009), (0, -.004), (.5, .009), (1, 0), (.5, -.004), (0, -.013), (-.5, -.004)):
            rows.append(P + side * (ww * u_)[:, None] + N * (h + .004 * np.sin(t * 14 + u_))[:, None])
        v = np.stack(rows, 1).reshape(-1, 3)
        f = [q[::-1] for q in grid_faces(8, m, True)] + [tuple(range(8)), tuple(range((m - 1) * 8, m * 8))[::-1]]
        c = np.tile(rgb(col), (len(v), 1))
        if stripe:
            c = np.where((np.repeat(np.arange(m), 8) % 4 < 2)[:, None], c, rgb(stripe))
        W = rig.one("UpperChest") if not chain else rig.chain([b for b in rig.names if b.startswith(chain + "_")], np.repeat(t, 8) * sum(b.startswith(chain + "_") for b in rig.names))
        out.append(orient(piece(v, f, mat, c, W, ink=1, resp=.6, smooth=70, uv=np.stack([np.tile([0, .03, .06, .09, .12, .09, .06, .03], m), np.repeat(t * .6, 8)], 1))))
    return out
