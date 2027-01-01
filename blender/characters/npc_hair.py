"""npckit: hair made of locks, beards, hats, goggles, glasses."""
from npc_base import *


# ------------------------------------------------------------------ hair, beards, hats (millimetres from the eye line)
class Coif:
    """Hair made of locks (kite_hair.Locks) in the colours of the figure. pal: deep, root, middle, light."""

    def __init__(s, fig, pal, mat="toon_hair", vol=1., top=1.):
        H = s.H = private("kite_hair")
        s.fig, s.F, s.mat = fig, fig.F, mat
        s.pal = pal
        H.world = fig.F.world
        H.DEEP, H.ROOT, H.MID, H.BLUE = pal
        H.WINE, H.TIP = pal[0], pal[1]
        C = H.Hair
        for n in ("W", "F", "B"):
            g = getattr(C, n)
            setattr(C, n, staticmethod(lambda z, g=g: g(z) * vol))
        s.at, s.normal = C.at, C.normal
        s.L = H.Locks(fig.rig)

    def put(s, p, mesh="hair"):
        p["mat"] = s.mat if p["mat"] == "toon_hair" else p["mat"]
        s.fig.add(mesh, p)
        return p

    def lock(s, pts, width, sym=False, **kw):
        """Lock on the hair form: [(azimuth, z, lift), ...]; sym: also mirrored."""
        kw.setdefault("wine", 0)
        kw.setdefault("segs", 9)
        for m in ((1, -1) if sym else (1,)):
            s.put(s.L.lock([(a * m, z, l) for a, z, l in pts], width, **kw))

    def free(s, pts, widths, sym=False, **kw):
        """Lock through points in millimetres (x, f, z) with a width per point."""
        kw.setdefault("wine", 0)
        kw.setdefault("segs", 10)
        chain = kw.pop("chain", None)
        for m in ((1, -1) if sym else (1,)):
            p = s.L.lock(None, 0, world_pts=np.array(pts, float) * A(m, 1, 1), widths=widths, **kw)
            if chain:
                s.hang(p, pts, chain)
            s.put(p)

    def hang(s, p, pts, chain):
        names = [n for n in s.fig.rig.names if n.startswith(chain + "_")]
        W0, W1 = s.F.world(np.array(pts[0], float))[0], s.F.world(np.array(pts[-1], float))[0]
        t = np.clip((p["v"] - W0) @ (W1 - W0) / ((W1 - W0) @ (W1 - W0)), 0, 1)
        k = sstep(0, .12, t)[:, None]
        p["w"] = s.fig.rig.one("Head") * (1 - k) + s.fig.rig.chain(names, t * len(names)) * k

    def cap(s, edge, lift=3.2, col=None, cols=13, ink=.5, rows=8, ring=False):
        """Closed layer on the skull down to edge = [(azimuth, z), ...]: ground below locks, or cropped hair."""
        F, az = s.F, np.linspace(0, 180, cols)
        e = curve(edge)(az)
        R = []
        for t in np.linspace(0, 1, rows):
            z = lerp(145.5, e, t ** 1.2)
            x, f = F.Form.section(z)
            deg = np.degrees(F.Form.PHI)
            p = np.stack([np.array([np.interp(a, deg, q) for a, q in zip(az, x)]), np.array([np.interp(a, deg, q) for a, q in zip(az, f)]), z], 1)
            R.append(p + s.normal(p) * (lift * (1 if t < .95 else .25)))
        v = np.concatenate(R)
        v[:cols] = A(0, -10, 146 + lift)
        v[np.tile(np.arange(cols) % (cols - 1) == 0, rows), 0] = 0
        g = [q[::-1] for q in grid_faces(cols, rows)]
        uv = np.stack([np.tile(np.arange(cols) * .35 + 300, rows), s.H.ring_v(v) if ring else 0 * v[:, 0]], 1)
        nr = s.normal(v)
        p = piece(F.world(v), g, "toon_hair", col or s.pal[0], s.fig.rig.one("Head"), ink=ink, uv=uv, nrm=s.H.to_world_dir(nr), nk=1, ao=None if ring else .6)
        s.put(both(p, s.fig.rig, seam=True))

    def puffs(s, spots, r, squash=.8, seed=1, segs=8, mixk=.55):
        """Tight curls: overlapping soft balls on the hair form. spots: [(azimuth, z, lift), ...]."""
        rnd = np.random.RandomState(seed)
        for a, z, l in spots:
            q = r * (.85 + .35 * rnd.rand())
            c = s.at(a, z, l)
            n = s.normal(c)
            prof = [(q * np.cos(t), q * squash * np.sin(t)) for t in np.linspace(-.9, np.pi / 2, 6)]
            prof[-1] = (0, q * squash)
            v, f = lathe(prof, segs, frame(c, n, (0, 1, 0), rnd.rand() * 40))
            hn = unit(unit(v - c) * (1 - mixk) + s.normal(v) * mixk)
            k = sstep(-.6, .8, (v - c) @ n / q)
            col = mix(s.pal[0], mix(s.pal[1], s.pal[2], rnd.rand()), k)
            p = piece(s.F.world(v), f, "toon_hair", col, s.fig.rig.one("Head"), ink=.8, uv=(0, 0), nrm=s.H.to_world_dir(hn), nk=.8)
            # local space is mirrored in depth: turn the faces
            s.put(orient(p))

    def braid(s, pts, r0, r1, n=None, chain=None, col=None, sides=7):
        """Plait along a path (millimetres): two rows of fat teardrops that lie over each other like scales."""
        Q = spline(np.array(pts, float), 10)
        L = np.linalg.norm(np.diff(Q, axis=0), axis=1).sum()
        n = n or int(L / (.50 * (r0 + r1) * .78))
        P = resample(Q, n + 1)
        T = unit(np.gradient(P, axis=0))
        prof = [(0, -1.55), (.52, -1.30), (.86, -.62), (.84, .10), (.52, .86), (0, 1.50)]
        for i in range(n):
            t = i / max(n - 1, 1)
            r = lerp(r0, r1, t ** 1.3)
            nn = s.normal(P[i])
            sd = unit(np.cross(T[i], nn))
            sg = 1 if i % 2 else -1
            d = unit(T[i] - sd * sg * .62)                 # from the outside to the middle, as strands are laid
            c = P[i] + sd * sg * r * .40 + nn * r * .06
            v, f = lathe([(q * r * .78, h * r) for q, h in prof], sides, frame(c, d, nn))
            v = c + (v - c) - nn * (((v - c) @ nn) * .18)[:, None]
            k = sstep(-.9, 1, ((v - c) @ nn) / r) * (1 - .55 * sstep(.5, 1.5, (v - c) @ d / r))
            base = col or mix(s.pal[1], s.pal[3], .35 + .3 * np.sin(i * 2.1))
            s.L.count += 1
            uv = np.stack([s.L.count + .5 + .42 * ((v - c) @ np.cross(d, nn)) / r, 0 * k], 1)
            p = orient(piece(s.F.world(v), f, "toon_hair", mix(s.pal[0], base, .15 + .85 * k), s.fig.rig.one("Head"), ink=.55, uv=uv))
            if chain:
                s.hang(p, pts, chain)
            s.put(p)

    # ---- beards
    def beard(s, edge=None, lift=4., col=None, tail=None):
        """Ground of a full beard: patch on jaw and chin. edge: [(z, x), ...] of its upper border."""
        F = s.F
        edge = curve(edge or [(-104, 0), (-74, 0), (-70, 9), (-64, 21), (-57, 27), (-47, 38), (-32, 56), (-8, 73), (12, 77)])
        zs = np.array([12, 0, -14, -27, -38, -47, -55, -62, -68, -73, -80, -88, -96, -103.])
        rows = []
        for z in zs:
            u0 = F.Form.u_of_x(np.array([float(edge(z))]), np.array([z]))[0]
            u1 = F.Form.u_of_phi(100., np.array([z]))[0]
            u = u0 + (max(u1 - u0, 2.)) * np.linspace(0, 1, 9)
            p = F.Form.at_u(u, np.full(9, z))
            fr = p[:, 1] > 20
            p[:, 1] += np.where(fr, F.features(p[:, 0], p[:, 2]), 0)
            n = F.head_normal(p)
            k = np.where(np.arange(9) == 0, .15, 1) * (1 if z < 8 else .2)
            rows.append(p + n * (lift * k)[:, None])
        v = np.concatenate(rows)
        v[np.abs(v[:, 0]) < .05, 0] = 0
        f = grid_faces(9, len(zs))
        p = piece(F.world(v), f, "toon_hair", col or s.pal[1], s.fig.rig.one("Head"), ink=.4, uv=(0, 0), nrm=F.light_normal(v), nk=.8, ao=.85)
        z = v[:, 2]
        jw = F.jaw_weight(v, np.where(z < -62, 1, 0) * 0)
        p["w"] = s.fig.rig.mixw([("Jaw", jw), ("Head", 1 - jw)])
        if face_normals(p["v"], p["f"]).sum(0)[1] > 0:
            K.flip(p)
        s.put(both(p, s.fig.rig, seam=True))

    def jaw_locks(s, rows, bone="Jaw", **kw):
        """Beard locks: [(x, z on the face, (dx, df, dz) to the tip, width), ...] mirrored."""
        for i, (x, z, d, w) in enumerate(rows):
            p0 = s.F.skin(np.array([x]), np.array([z]), 2.)[0] if x < 66 else s.F.Form.at_u(s.F.Form.u_of_phi(86., np.array([z])), np.array([z]))[0] + A(3, 0, 0)
            d = np.array(d, float)
            out = s.F.head_normal(p0[None])[0]
            L = np.linalg.norm(d)
            pts = [p0, p0 + d * .30 + out * L * .16, p0 + d * .68 + out * L * .14, p0 + d]
            for m in ((1, -1) if x > 0 else (1,)):
                q = s.L.lock(None, 0, world_pts=np.array(pts) * A(m, 1, 1), widths=[w * .62, w, w * .78, 0], wine=0, segs=6, thick=5, **kw)
                q["w"] = s.fig.rig.one(bone, len(q["v"]))
                s.put(q)

    def moustache(s, pts, widths, **kw):
        """One half in front-view points (x, z, lift), mirrored."""
        P = [s.F.skin(np.array([x]), np.array([z]), l)[0] for x, z, l in pts]
        for m in (1, -1):
            s.put(s.L.lock(None, 0, world_pts=np.array(P) * A(m, 1, 1), widths=widths, wine=0, segs=kw.get("segs", 9), thick=kw.get("thick", 5), ramp=kw.get("ramp")))

    # ---- hats
    def shell(s, rows, mat, col, a0=-180, a1=180, cols=24, ink=1., resp=.6, smooth=70, tilt=None, mesh="gear", flip=False, sc=(1, 1)):
        """Turned layer on the hair form. rows: [(z, lift[, dz per cos]), ...] from below to the top; a row may be a function of the azimuth."""
        full = a1 - a0 >= 360
        a = np.linspace(a0, a1, cols + (0 if full else 1), endpoint=not full)
        R = []
        for z, l in rows:
            zz = z(a) if callable(z) else np.full(len(a), float(z))
            ll = l(a) if callable(l) else np.full(len(a), float(l))
            p = s.at(a, np.minimum(zz, 157), ll)
            p[:, 2] += np.maximum(zz - 157, 0)
            R.append(p)
        v = np.concatenate(R) * A(sc[0], sc[1], 1)
        n = len(a)
        f = grid_faces(n, len(R), full)
        c = np.repeat(np.array([rgb(q) for q in col]), n, 0) if isinstance(col, list) else col
        if tilt is not None:
            v = tilt(v)
        p = piece(s.F.world(v), f, mat, c, s.fig.rig.one("Head"), ink=ink, resp=resp, smooth=smooth, uv=np.stack([np.tile(np.abs(np.radians(a)) * .1, len(R)), v[:, 2] / 1000], 1))
        c0 = s.F.world(np.array([[0, -10, 30.]]))[0]
        if (sum(x @ (p["v"][list(q)].mean(0) - c0) for q, x in zip(p["f"], face_normals(p["v"], p["f"]))) < 0) != flip:
            K.flip(p)
        return s.put(p, mesh)

    def rod(s, pts, r, mat, col, segs=8, tilt=None, mesh="gear", closed=False, n=None, ink=.7, resp=.9, bump=0.):
        """Tube through points in millimetres: piping, rolls, wires."""
        P = np.array(pts, float)
        if n:
            P = resample(spline(np.vstack([P, P[:1]]) if closed else P, 8), n)
        if tilt is not None:
            P = tilt(P)
        W = s.F.world(P)
        rr = np.broadcast_to(np.asarray(r, float), (len(W),)) / 1000 * s.F.SCALE * (1 + bump * np.sin(np.arange(len(W)) * 2.1))
        v, f = tube(W, rr, segs, (0, 0, 1) if np.ptp(W[:, 2]) < np.ptp(W[:, 0]) else (0, -1, 0), caps=not closed)
        return s.put(orient(piece(v, f, mat, col, s.fig.rig.one("Head"), ink=ink, resp=resp, smooth=70)), mesh)

    def solid(s, prof, c, n, mat, col, segs=16, up=(0, 0, 1), mesh="gear", ink=.7, smooth=45, oval=(1, 1), resp=1.):
        """Turned part at point c along n (millimetres, x f z): lenses, rivets, buttons."""
        W = s.F.world(np.array([c]))[0]
        d = unit(A(n[0], -n[1], n[2]))
        k = s.F.SCALE / 1000
        v, f = lathe([(r * k, z * k) for r, z in prof], segs)
        cc = col
        if isinstance(col, list):
            cc = np.concatenate([np.tile(rgb(q), (1 if r < 1e-7 else segs, 1)) for q, (r, _) in zip(col, prof)])
        return s.put(piece(place(v * A(oval[0], oval[1], 1), frame(W, d, (up[0], -up[1], up[2]))), f, mat, cc, s.fig.rig.one("Head"), ink=ink, resp=resp, smooth=smooth), mesh)


def turn_about(c, ax, deg):
    """Rotation of head points about an axis through c, for tilted hats."""
    k, t = unit(A(*ax)), np.radians(deg)
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + np.sin(t) * Kx + (1 - np.cos(t)) * Kx @ Kx
    return lambda v: (v - A(*c)) @ R.T + A(*c)


def tricorne(co, col=GREEN_DK, trim=BRASS, tilt=6, z=72, size=1., corners=(0, 120, -120), band=OXBLOOD):
    """Cocked hat with three upturned brims, metal braid along the edge and a cockade."""
    T = turn_about((0, -12, 80), (0, 1, 0), tilt)
    co.shell([(z, 7), (z + 18, 8), (z + 42, 8), (z + 62, 4), (z + 76, -6), (z + 84, -30), (z + 86, -60)], "toon_softleather", col, tilt=T, cols=24, resp=.2)
    a = np.linspace(-180, 180, 48, endpoint=False)
    inner = co.at(a, np.full(48, float(z)), 7.)
    c = np.max([np.cos(np.radians(np.clip((a - q + 180) % 360 - 180, -60, 60) * 1.5)) for q in corners], 0) ** 1.6
    w = (50 + 42 * c) * size
    th = np.radians(lerp(80, 10, c))
    d = unit((inner - A(0, -12, 0)) * A(1, 1, 0))
    R = []
    for t, k in ((0, 0), (.35, .55), (.7, .88), (1, 1)):
        R.append(inner + d * (w * t * np.cos(th * k) + 3 * t * (1 - c))[:, None] + A(0, 0, 1) * (w * t * np.sin(th * k))[:, None])
    v = T(np.concatenate(R))
    f = grid_faces(48, 4, True)
    W = co.fig.rig.one("Head")
    for off, fl in ((0, False), (2.4, True)):
        q = v.copy()
        q[:, 2] -= off
        q -= np.tile(d, (4, 1)) * off * .6
        p = piece(co.F.world(q), f if fl else [x[::-1] for x in f], "toon_softleather", mix(col, "#000000", .12 if fl else 0), W, ink=.9 if fl else 0, resp=.2)
        if (face_normals(p["v"], p["f"])[:, 2].sum() > 0) == fl:
            K.flip(p)
        co.put(p, "gear")
    co.rod(v[-48:], 2.6, "toon_metal" if trim in (BRASS, STEEL) else "toon_softleather", trim, 6, closed=False, ink=.3)
    co.shell([(z + 4, 9.6), (z + 16, 10.6)], "toon_softleather", band, tilt=T, cols=24, ink=.2)
    k = int(np.argmin(np.abs(a - 52)))
    p0 = v[2 * 48 + k]
    nn = unit(d[k] + A(0, 0, .15))
    co.solid([(15, 0), (15, 2), (12, 4), (9, 3.4), (8, 5), (0, 6.5)], p0 + nn * 3, nn, "toon_metal", [trim, trim, trim, band, trim, trim], 14)


def flat_cap(co, col=LEATHER, tilt=0, visor=None, puff=1.):
    """Soft working cap with a short peak."""
    T = turn_about((0, -12, 80), (0, 1, 0), tilt)
    q = resample(spline([(58, 5), (68, 6.5), (76, 15 * puff), (92, 25 * puff), (112, 25 * puff), (132, 17 * puff), (147, 2), (156, -22), (158, -60)], 6), 13)
    co.shell([tuple(x) for x in q], "toon_softleather", col, tilt=T, resp=.35, cols=28, smooth=180)
    co.shell([(56, 6.5), (70, 8)], "toon_softleather", mix(col, "#000000", .3), tilt=T, ink=.3)
    a = np.linspace(-58, 58, 15)
    k = np.cos(np.radians(a) * 90 / 58)
    i_ = co.at(a, np.full(15, 62.), 7.)
    o_ = i_ + unit((i_ - A(0, -12, 0)) * A(1, 1, 0)) * (36 * k ** .6)[:, None] + A(0, 0, 1) * (-11 * k)[:, None]
    m_ = (i_ + o_) / 2 + A(0, 0, 3) * k[:, None]
    v = T(np.concatenate([i_, m_, o_, o_ - A(0, 0, 3), i_ - A(0, 0, 4)]))
    p = orient(piece(co.F.world(v), grid_faces(15, 5), "toon_leather", visor or LEATHER_DK, co.fig.rig.one("Head"), ink=.8, resp=.8, smooth=60))
    if face_normals(p["v"], p["f"])[:28][:, 2].sum() < 0:
        K.flip(p)
    co.put(p, "gear")
    co.solid([(6, 0), (6, 2), (0, 5)], T(np.array([[0, -14, 146.]]))[0], (0, 0, 1), "toon_softleather", mix(col, "#000000", .2), 8)


def flight_cap(co, col=LEATHER, fur=IVORY, flaps=True, seam=None, lift=7.):
    """Leather flying cap with fur-lined edge, ear flaps and seams."""
    e = curve([(0, 57), (30, 56), (52, 48), (66, 20), (74, -30), (84, -66 if flaps else -18), (104, -66 if flaps else -24), (118, -48), (150, -62), (180, -66)])
    lo = lambda a: e(np.abs(a))
    rows = [((lambda a, t=t: lerp(146., lo(a), (1 - t) ** 1.15)), lift) for t in np.linspace(0, .94, 9)]
    co.shell(rows + [(151, lift - 4), (153, lift - 40)], "toon_leather", col, cols=32, resp=.8)
    a = np.linspace(-180, 180, 64, endpoint=False)
    P = co.at(a, lo(a), lift - 1.5)
    co.rod(np.vstack([P, P[:1]]), 7.5, "toon_softleather", fur, 8, bump=.16, resp=.2)
    for q in (0, 62, -62):
        z = np.linspace(66 if q == 0 else 60, 150, 12)
        co.rod(co.at(np.full(12, float(q)), z, lift + .6), 1.5, "toon_leather", seam or mix(col, "#000000", .4), 5, ink=0)
    for m in (1, -1):
        co.solid([(8, 0), (8, 2.5), (5, 4.5), (0, 5)], co.at(np.array([92. * m]), np.array([-8.]), lift)[0], (m, .1, 0), "toon_metal", BRASS, 12)


def kerchief(co, col=OXBLOOD, spots=None, front=58, lift=6., knot=True):
    """Head cloth tied in the neck."""
    e = curve([(0, front), (40, front - 4), (70, 26), (95, -4), (130, -34), (180, -44)])
    lo = lambda a: e(np.abs(a))
    rows = [((lambda a, t=t: lerp(148., lo(a), (1 - t) ** 1.1)), (lambda a, t=t: lift + 2.0 * np.sin(np.radians(a) * 4 + 5 * t) * (1 - t))) for t in np.linspace(0, .94, 9)]
    co.shell(rows + [(154, lift - 5), (155, lift - 45)], "toon_softleather", col, cols=30, resp=.8)
    a = np.linspace(-180, 180, 49)
    co.rod(co.at(a, lo(a), lift), 3.4, "toon_softleather", mix(col, "#000000", .18), 6, ink=.4)
    if knot:
        for s_ in (1, -1):
            co.free([(4 * s_, -118, -38), (26 * s_, -140, -46), (40 * s_, -150, -78), (34 * s_, -152, -112)], [14, 30, 26, 6], ramp=[(0, col), (1, mix(col, "#000000", .15))], free=True, thick=6, simple=True)


def goggles(co, z=84, lift=12, glass="#3f7f86", rim=BRASS, strap_col=LEATHER_DK, r=21, apart=23, lenses=(1, -1), tilt=None, a=None):
    """Flying goggles pushed up on the forehead: two turned cups, bridge, leather strap round the head."""
    T = tilt or (lambda v: np.atleast_2d(v))
    az = np.linspace(-180, 180, 41)
    P = T(co.at(az, z - 16 * sstep(30, 150, np.abs(az)), lift - 7.))
    N = np.stack([co.normal(P)[:, 0], -co.normal(P)[:, 1], co.normal(P)[:, 2]], 1)
    v, f = strip(co.F.world(P), .0095 * co.F.SCALE, N, 0, .004)
    co.put(orient(piece(v, f, "toon_leather", strap_col, co.fig.rig.one("Head"), ink=.7, resp=.8, smooth=40)), "gear")
    for m in lenses:
        c = T(co.at(np.array([float(apart * m)]), np.array([float(z)]), lift - 7.))[0]
        n = unit(co.normal(c) * A(.55, 1, .35))
        co.solid([(r * 1.14, -5), (r * 1.18, 3), (r * 1.02, 9)], c, n, "toon_leather", strap_col, 18)
        co.solid([(r * 1.04, 7), (r * 1.10, 9), (r * 1.10, 15), (r * .96, 17.5), (r * .84, 16), (r * .82, 12)], c, n, "toon_metal", rim, 18)
        co.solid([(r * .84, 12.5), (r * .5, 15), (0, 16)], c, n, "toon_metal", [mix(glass, "#000000", .35), glass, mix(glass, "#ffffff", .35)], 18, ink=0)
    if len(lenses) > 1:
        q = T(co.at(np.linspace(-7, 7, 5), np.full(5, float(z)), lift + 1.))
        co.rod(q, 3.2, "toon_metal", rim, 6)


def spectacles(co, r=19.5, col=BRASS, ear=True, z=-1., out=15., one=0):
    """Round wire glasses in front of the eyes. one: +1/-1 = monocle on that side."""
    F = co.F
    t = np.linspace(0, 2 * np.pi, 25)
    for m in ((1, -1) if not one else (one,)):
        c = F.skin(np.array([F.EYE_X]), np.array([0.]))[0] * A(m, 1, 1) + A(-1.5 * m, out, z)
        yaw = np.radians(14 * m)
        sx = A(np.cos(yaw), -np.sin(yaw), 0)
        co.rod(c + np.cos(t)[:, None] * sx * r + np.sin(t)[:, None] * A(0, 0, 1) * r * .97, 1.25, "toon_metal", col, 6, ink=.25)
        if ear and not one:
            p = c + sx * r * m
            co.rod([p, (80 * m, 30, 4), (84 * m, -8, 2)], 1.1, "toon_metal", col, 5, n=8, ink=.2)
    if not one:
        a = F.skin(np.array([0.]), np.array([2.]))[0]
        co.rod([(-25 + 2, a[1] + 8, 2 + z), (0, a[1] + 10, 5 + z), (25 - 2, a[1] + 8, 2 + z)], 1.25, "toon_metal", col, 6, n=7, ink=.2)


def eye_patch(co, side=1, col=LEATHER_DK, metal=None, z=14):
    """Patch over one eye with its strap; metal: brass shutter plate instead of leather."""
    F = co.F
    o = [(-25, 11), (-10, 17), (10, 17), (26, 11), (24, -6), (8, -19), (-6, -18), (-23, -5)]
    o = resample(spline(o + o[:1], 4), 25)[:-1]
    rows = [F.skin((o[:, 0] * k + F.EYE_X), o[:, 1] * k, l) for k, l in ((1., .6), (1., 4.), (.88, 6.), (.45, 9.), (.02, 10.))]
    v = np.concatenate(rows) * A(side, 1, 1)
    p = piece(F.world(v), grid_faces(24, 5, True), "toon_metal" if metal else "toon_leather", metal or col, co.fig.rig.one("Head"), ink=.8, resp=.9, smooth=40)
    co.put(orient(p), "gear")
    az = np.linspace(-180, 180, 37)
    sl = 30 * np.sin(np.radians(az)) * -side
    P = co.at(az, 34 + sl * .9, 1.)
    fr = np.abs(az) < 62
    x = np.clip(P[:, 0], -72, 72)
    q = F.skin(x, P[:, 2], 2.)
    P = np.where(fr[:, None], q, P)
    N = co.normal(P)
    v, f = strip(F.world(P), .0042, np.stack([N[:, 0], -N[:, 1], N[:, 2]], 1), 0, .002)
    co.put(orient(piece(v, f, "toon_leather", col, co.fig.rig.one("Head"), ink=.4, resp=.7, smooth=40)), "gear")
