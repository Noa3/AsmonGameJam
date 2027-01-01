"""Building blocks of the airship, its hangar and the workshop: boards, frames, rails, windows, lamps.

All sizes in metres. A matrix argument `m` places local X/Y on the surface and +Z on its normal.
Chamfer faces get the `edge` flag, so the machine material polishes them.
"""
import math

from mathutils import Matrix
from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, lerp, linspace

TAU = math.tau


def face(p, n, up=(0, 0, 1)):
    """Matrix at p with +Z along n and +Y as close to `up` as possible."""
    z = V(n).normalized()
    x = V(up).cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = V(p)
    return m


def sheet(b, P, us, vs, mat, flip=False, smooth=60, swap=False, closed=False):
    """One-sided surface P(u, v); normal = du x dv. Texture runs in metres, U along u (v with swap)."""
    us = linspace(0, 1, us) if isinstance(us, int) else list(us)
    vs = linspace(0, 1, vs) if isinstance(vs, int) else list(vs)
    G = [[V(P(u, v)) for v in vs] for u in us]
    nu, nv = len(us), len(vs)
    mi, mj = nu // 2, nv // 2
    lu, lv = [0.0], [0.0]
    for i in range(1, nu):
        lu.append(lu[-1] + (G[i][mj] - G[i - 1][mj]).length)
    for j in range(1, nv):
        lv.append(lv[-1] + (G[mi][j] - G[mi][j - 1]).length)
    verts = [p for row in G for p in row]
    puv = [(lv[j], lu[i]) if swap else (lu[i], lv[j]) for i in range(nu) for j in range(nv)]
    fs = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            f = [i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1]
            fs.append(f[::-1] if flip else f)
    return b.add(verts, fs, mat, smooth=smooth, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))


def board(b, m, L, W, H, mat="wood", bevel=0.0, faces="xXyYzZ"):
    """Timber along local X, centred, grain along its length. faces: sides that are built."""
    x, y, z = L / 2, W / 2, H / 2
    vs = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    table = {"z": [3, 2, 1, 0], "Z": [4, 5, 6, 7], "y": [0, 1, 5, 4], "X": [1, 2, 6, 5], "Y": [2, 3, 7, 6], "x": [3, 0, 4, 7]}
    fs = [table[k] for k in faces]
    with b.at(m):
        return b.add(vs, fs, mat, bevel=bevel, puv=[(p[0], p[1] + p[2]) for p in vs], psize=[None] * len(fs),
                     flat=[True] * len(fs))


def beam(b, p, q, w, h, mat="dark", up=(0, 0, 1), bevel=0.0, faces="xXyYzZ"):
    """Square bar from p to q: w across, h along `up`. Wood gets its grain along the bar."""
    p, q = V(p), V(q)
    d = (q - p).normalized()
    u = V(up)
    if abs(d.dot(u.normalized())) > .99:
        u = V((1, 0, 0))
    y = u.cross(d).normalized()
    z = d.cross(y)
    m = Matrix((d, y, z)).transposed().to_4x4()
    m.translation = (p + q) / 2
    return board(b, m, (q - p).length, w, h, mat, bevel, faces)


def studs(b, pts, r=.05, mat="gold", segs=4):
    """Many cheap rivets as one piece. pts: [(position, normal), ...]"""
    vs, fs = [], []
    for p, n in pts:
        p, n = V(p), V(n).normalized()
        t = n.orthogonal().normalized()
        s = n.cross(t)
        k = len(vs)
        for rr, h in ((r, 0), (r * .66, r * .55)):
            for i in range(segs):
                a = TAU * i / segs
                vs.append(p + (t * math.cos(a) + s * math.sin(a)) * rr + n * h)
        for i in range(segs):
            j = (i + 1) % segs
            fs.append([k + i, k + j, k + segs + j, k + segs + i])
        fs.append([k + segs + i for i in range(segs)])
    if vs:
        b.add(vs, fs, mat, smooth=70)


def offset(pts, d):
    """Closed polygon (counter-clockwise) moved inwards by d with mitred corners."""
    n = len(pts)
    out = []
    for i in range(n):
        a, p, c = (V((*pts[k % n][:2], 0)) for k in (i - 1, i, i + 1))
        d0, d1 = (p - a).normalized(), (c - p).normalized()
        n0, n1 = V((-d0.y, d0.x, 0)), V((-d1.y, d1.x, 0))
        k = n0 + n1
        k = k / max(k.length_squared / 2, .35)
        out.append((p.x + k.x * d, p.y + k.y * d))
    return out


def ccw(pts):
    return list(pts) if sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(pts, pts[1:] + pts[:1])) > 0 else list(pts)[::-1]


def border(b, pts, w, h, mat="gold", z=0.0, c=None, smooth=25, seat=False):
    """Raised frame along the inside of a closed outline (local X/Y), width w, height h above z."""
    pts = ccw(pts)
    c = min(w, h) * .28 if c is None else c
    rows = [(0, 0), (0, h - c), (c, h), (w - c, h), (w, h - c), (w, 0)]
    if seat:
        rows = [(0, 0), (c, h), (w - c, h), (w, 0)]
    rings = [[V((*p, z + hh)) for p in offset(pts, dd)] for dd, hh in rows]
    pc = b.loft(rings, mat=mat, caps=(False, False), smooth=smooth)
    n = len(pts)
    if not seat:
        for r in (1, 3):
            for k in range(n):
                pc["edge"][r * n + k] = 1
    return pc


def panel(b, pts, z=0.0, mat="green", inset=None):
    """Flat convex sheet with an inner ring of vertices, so occlusion stays at the rim instead of darkening it all."""
    pts = ccw(pts)
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    inset = min(max(xs) - min(xs), max(ys) - min(ys)) * .24 if inset is None else inset
    n = len(pts)
    vs = [(*q[:2], z) for q in pts] + [(*q, z) for q in offset(pts, inset)]
    b.add(vs, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [[n + k for k in range(n)]], mat)


def framed(b, m, pts, t, w, h, mat="green", tmat="gold", back=False, convex=True):
    """Flat panel with a raised border."""
    with b.at(m):
        if convex:
            panel(b, pts, t, mat)
        else:
            b.prism(ccw(pts), t, mat=mat, bevel=0, back=back)
        border(b, pts, w, h, tmat, z=0)


def rect(w, h, c=0.0, x=0.0, y=0.0):
    """Centred rectangle, optionally with cut corners."""
    a, d = w / 2, h / 2
    if not c:
        o = [(-a, -d), (a, -d), (a, d), (-a, d)]
    else:
        o = [(-a + c, -d), (a - c, -d), (a, -d + c), (a, d - c), (a - c, d), (-a + c, d), (-a, d - c), (-a, -d + c)]
    return [(p + x, q + y) for p, q in o]


def circle(r, n, a0=0.0, x=0.0, y=0.0):
    return [(x + r * math.cos(TAU * i / n + a0), y + r * math.sin(TAU * i / n + a0)) for i in range(n)]


def arch(w, h, n=6):
    """Window outline with a round top; origin at the middle of the sill."""
    r = w / 2
    return [(-r, 0), (r, 0)] + [(r * math.cos(math.pi * i / n), h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def window(b, m, w, h, lvl=0, frame="brass", fw=.13, glass="pane", depth=.16, bars=(1, 2), sill=True, lit=True):
    """Arched window on a wall: old glass with a lamp behind it, frame, glazing bars and a sill."""
    pts = arch(w, h, 7 if not lvl else 3)
    with b.at(m):
        b.prism(pts, .03, mat=glass, bevel=0, back=False)
        if lvl < 2:
            border(b, pts, fw, depth, frame, seat=bool(lvl))
        if lvl == 0:
            for i in range(bars[0]):
                x = w * ((i + 1) / (bars[0] + 1) - .5)
                top = h - w / 2 + math.sqrt(max(0, (w / 2) ** 2 - x * x))
                board(b, T(x, top / 2, .06) @ R("Z", 90), top - fw, .05, .06, frame, faces="yYZ")
            for i in range(bars[1]):
                y = (h - w * .35) * (i + 1) / (bars[1] + 1)
                board(b, T(0, y, .05), w - fw, .045, .05, frame, faces="yYZ")
            if sill:
                board(b, T(0, -.06, depth * .7), w + .24, .12, depth * 1.4, frame, faces="xXyYZ")
            p = b.matrix.translation
            if lit and glass == "pane" and int(abs(p.x * 3 + p.y * 7 + p.z)) % 4:     # oil lamp close behind the glass
                x = w * (.24 if int(abs(p.y * 5)) % 2 else -.24)
                with b.at(T(x, h * .46, .034)):
                    b.prism([(.07 * math.cos(a), .12 * math.sin(a) + .02) for a in (TAU * i / 6 for i in range(6))], .004, mat="glow_gold", bevel=0, back=False)


def pipe(b, pts, r, mat="brass", segs=8, n=5, collars=True, straight=False):
    """Bent pipe with flanges at its ends (and at inner points when collars='all')."""
    line = [V(p) for p in pts] if straight else bezier(pts, n)
    b.tube(line, r, segs=segs, mat=mat)
    if not collars:
        return
    idx = [0, len(line) - 1] + (list(range(n, len(line) - 1, n)) if collars == "all" and not straight else [])
    for i in idx:
        p = line[i]
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        with b.at(aim(p - d * r * .6, p + d)):
            b.lathe([(r * 1.0, 0), (r * 1.45, .0), (r * 1.45, r * 1.2), (r, r * 1.2)], segs=segs, mat=mat, caps=(False, False), smooth=20)


def rail(b, pts, h=1.0, lvl=0, step=1.7, closed=False, mat="brass", r=.045, rails=(1.0, .52), knobs=True, kick=False):
    """Guard rail along a floor line."""
    P = [V(p) for p in pts]
    if closed:
        P.append(P[0])
    if lvl >= 2:
        return
    up = V((0, 0, 1))
    for k in rails if not lvl else rails[:1]:
        for a, c in zip(P, P[1:]):
            b.tube([a + up * h * k, c + up * h * k], r if k == rails[0] else r * .7, segs=5 if not lvl else 3, mat=mat, caps=(False, False))
    if kick and not lvl:
        for a, c in zip(P, P[1:]):
            beam(b, a + up * .09, c + up * .09, .04, .16, mat, faces="yYZ")
    spots = []
    for a, c in zip(P, P[1:]):
        L = (c - a).length
        n = max(1, round(L / (step * (1 + lvl))))
        spots += [a.lerp(c, i / n) for i in range(n)]
    if not closed:
        spots.append(P[-1])
    for p in spots:
        if lvl:
            b.tube([p, p + up * h], r, segs=3, mat=mat, caps=(False, False))
            continue
        with b.at(T(*p)):
            prof = [(r * 1.9, 0), (r * .95, r * 1.6), (r * .95, h)]
            if knobs:
                prof += [(r * 1.75, h + r * 1.3), (r * .7, h + r * 3.0)]
            b.lathe(prof, segs=5, mat=mat, caps=(False, True))


def lantern(b, p, s=1.0, lvl=0, hang=False, arm=None):
    """Hexagonal lantern, 1.5 m high at s = 1; origin at its foot, or at its eye with hang."""
    with b.at(T(*p), S(s)):
        if hang:
            b.cyl((0, 0, -.35), (0, 0, 0), .03, segs=5, mat="brass", bevel=0)
        with b.at(T(0, 0, -1.72 if hang else 0)):
            n = 6 if not lvl else 4
            b.lathe([(.12, 0), (.30, .10), (.34, .20), (.26, .26)], segs=n, mat="brass", smooth=15)
            if lvl:
                b.lathe([(.16, .26), (.16, .98)], segs=n, mat="glass", smooth=15, caps=(False, False))
            else:                                       # open cage with a small flame, the thin glass is left out
                b.lathe([(.10, .24), (.10, .36), (.04, .42)], segs=6, mat="brass", caps=(False, True))
                b.lathe([(.02, .42), (.055, .50), (.05, .58), (0, .74)], segs=6, mat="glow_gold", caps=(False, False), smooth=70)
            b.lathe([(.44, .96), (.44, 1.06), (.30, 1.20), (.13, 1.28), (.13, 1.38), (.05, 1.46)], segs=n, mat="gold", smooth=15)
            if not lvl:
                for i in range(6):
                    a = TAU * i / 6
                    c, q = math.cos(a), math.sin(a)
                    b.tube([(.26 * c, .26 * q, .24), (.355 * c, .355 * q, 1.0)], .026, segs=4, mat="brass", caps=(False, False))
    if arm is not None:
        a = V(arm)
        q = V(p) + (V((0, 0, 0)) if hang else V((0, 0, .05 * s)))
        b.tube(bezier([a, a.lerp(q, .5) + V((0, 0, .18 * s)), q], 3), .045 * s, segs=5, mat="brass")


def pendant(b, p, drop, r=.55, lvl=0):
    """Workshop lamp: rod, enamel shade, glowing bulb. p is the ceiling point."""
    with b.at(T(*p)):
        b.cyl((0, 0, -drop), (0, 0, 0), .03, segs=5, mat="brass", bevel=0)
        b.lathe([(.14, 0), (.14, -.05), (.05, -.12)][::-1], segs=6, mat="brass", smooth=20)
        with b.at(T(0, 0, -drop)):
            n = 12 if not lvl else 8
            q = r / .6                                  # depth of the shade follows its width
            b.lathe([(r, -.34 * q), (r * 1.04, -.30 * q), (r * .62, -.10 * q), (r * .26, .02 * q), (r * .22, .14 * q), (.04, .18 * q)],
                    segs=n, mats=["brass", "green", "green", "brass", "brass"], caps=(False, False))
            b.lathe([(r * .24, -.02 * q), (r * .62, -.14 * q), (r, -.34 * q)][::-1], segs=n, mat="ivory2", caps=(False, False))
            b.lathe([(0, -.24 * q - .10), (.085, -.24 * q - .06), (.10, -.24 * q + .03), (.05, -.24 * q + .15)], segs=7, mat="glow_gold", caps=(False, False), smooth=70)
            b.lathe([(.06, -.24 * q + .14), (.07, .0)], segs=6, mat="brass", caps=(False, False))


def chimney(b, p, r, h, lvl=0, mat="iron", cap="copper"):
    """Smoke stack with flared head, collars and rivets; p is the foot."""
    n = (9, 7, 5)[lvl]
    with b.at(T(*p)):
        if lvl == 2:
            b.lathe([(r, 0), (r, h), (0, h)], segs=n, mat=mat, caps=(False, False))
            return
        if lvl == 1:
            b.lathe([(r * 1.3, 0), (r, r * .5), (r, h - r * .9), (r * 1.42, h - r * .7), (r * 1.3, h), (r * .8, h - r * .2)], segs=n,
                    mats=[mat, mat, cap, cap, cap], caps=(False, True), smooth=30)
            return
        b.lathe([(r * 1.45, 0), (r * 1.45, r * .25), (r * 1.15, r * .45), (r, r * .6), (r, h * .42), (r * 1.18, h * .42 + .02),
                 (r * 1.18, h * .42 + r * .45), (r, h * .42 + r * .5), (r, h * .74), (r * 1.18, h * .74 + .02), (r * 1.18, h * .74 + r * .4),
                 (r, h * .74 + r * .45), (r, h - r * .9), (r * 1.42, h - r * .7), (r * 1.42, h - r * .1), (r * 1.3, h), (r * .95, h),
                 (r * .8, h - r * .9), (0, h - r)], segs=n,
                mats=[cap, cap, mat, mat, cap, cap, cap, mat, cap, cap, cap, mat, cap, cap, cap, cap, "dark", "dark"],
                caps=(False, False), smooth=30)


def dome(b, p, r, h, lvl=0, mat="gold", base="brass", ball=True):
    """Ribbed half dome with a knob."""
    n = (16, 10, 6)[lvl]
    with b.at(T(*p)):
        prof = [(r * 1.12, 0), (r * 1.12, h * .12), (r * 1.0, h * .18)]
        k = (5, 3, 2)[lvl]
        for i in range(k):
            a = math.pi / 2 * (i + .15) / k
            prof.append((r * math.cos(a) * .97, h * .18 + h * .66 * math.sin(a)))
        prof += [(r * .13, h * .86), (r * .13, h * .9)]
        if ball:
            prof += [(r * .17, h * .95), (r * .10, h)]
        b.lathe(prof, segs=n, mats=[base, base] + [mat] * (len(prof) - 3), caps=(False, True))
        if not lvl:
            for i in range(9):
                a = TAU * i / 9
                pts = [(r * math.cos(t) * .98 * math.cos(a), r * math.cos(t) * .98 * math.sin(a), h * .19 + h * .665 * math.sin(t))
                       for t in linspace(.12, 1.42, 5)]
                b.tube(pts, r * .03, segs=4, mat=base, caps=(False, False))
            studs(b, [((r * 1.06 * math.cos(a), r * 1.06 * math.sin(a), h * .15), (math.cos(a) * .5, math.sin(a) * .5, 1))
                      for a in (TAU * i / 12 for i in range(12))], r * .04)


def gear(b, m, r, teeth=12, t=.12, spokes=6, mat="gold", hub=True, project=None, rim=.24):
    """Cog wheel lying in the local X/Y plane. project(x, y, z) -> point bends it onto a surface."""
    ring = []
    ri = r * (1 - rim)
    for i in range(teeth):
        for k, q in ((.06, 1), (.44, 1), (.56, .84), (.94, .84)):
            a = TAU * (i + k) / teeth
            ring.append((q * r, a))
    n = len(ring)
    f = project or (lambda x, y, z: V((x, y, z)))
    rows = [[f(q * math.cos(a), q * math.sin(a), 0) for q, a in ring], [f(q * math.cos(a), q * math.sin(a), t) for q, a in ring],
            [f(ri * math.cos(a), ri * math.sin(a), t) for q, a in ring], [f(ri * math.cos(a), ri * math.sin(a), 0) for q, a in ring]]
    with b.at(m):
        b.loft(rows, mat=mat, caps=(False, False), smooth=25)
        for i in range(spokes):
            a = TAU * i / spokes
            c, s = math.cos(a), math.sin(a)
            w = r * .055
            o = [(r * .16 * c + w * s, r * .16 * s - w * c), (ri * 1.02 * c + w * s, ri * 1.02 * s - w * c),
                 (ri * 1.02 * c - w * s, ri * 1.02 * s + w * c), (r * .16 * c - w * s, r * .16 * s + w * c)]
            b.prism(o, t * .7, mat=mat, bevel=0, back=False, project=(lambda p: f(p.x, p.y, p.z)) if project else None)
        if hub:
            b.prism(circle(r * .24, 12), t * 1.25, mat=mat, bevel=0, back=False, project=(lambda p: f(p.x, p.y, p.z)) if project else None)
            b.prism(circle(r * .11, 8), t * 1.9, mat="dark" if mat != "dark" else "gold", bevel=0, back=False,
                    project=(lambda p: f(p.x, p.y, p.z)) if project else None)


def scroll(b, m, pts, curls, r=.06, mat="filigree", t=.05, segs=4, project=None):
    """Acanthus line: a curve with spiral ends. curls: [(0 start | 1 end, turn direction, size), ...]

    project(x, y) -> point bends it onto a surface (then `m` should be the identity).
    """
    line = bezier([(x, y, 0) for x, y in pts], 4)
    for end, sgn, size in curls:
        p = line[-1] if end else line[0]
        d = (line[-1] - line[-2] if end else line[0] - line[1]).normalized()
        nrm = V((-d.y, d.x, 0)) * sgn
        c = p + nrm * size
        a0 = math.atan2(-nrm.y, -nrm.x)
        sp = []
        for i in range(1, 10):
            q = i / 9
            a = a0 + sgn * q * TAU * 1.15
            sp.append(c + V((math.cos(a), math.sin(a), 0)) * size * (1 - .78 * q))
        line = line + sp if end else sp[::-1] + line
    if project:
        line = [V(project(p.x, p.y)) for p in line]
    with b.at(m, T(0, 0, 0 if project else t * .3)):
        b.tube(line, [r * (.45 + .55 * math.sin(math.pi * lerp(.08, .92, i / (len(line) - 1)))) for i in range(len(line))],
               segs=segs, mat=mat, caps=(False, False))


def crate(b, m, s=(1, 1, 1), lvl=0):
    """Wooden crate standing on its origin, with corner posts, battens and a diagonal."""
    x, y, z = s
    t = min(s) * .08
    with b.at(m):
        with b.at(T(0, 0, z / 2)):
            b.box((x - t, y - t, z - t), mat="wood", bevel=0)
            for rot, w in ((0, x), (90, y), (180, x), (270, y)):
                d = (y if rot % 180 == 0 else x) / 2
                with b.at(R("Z", rot), T(0, -d, 0), R("X", 90)):
                    border(b, rect(w, z), t * 1.5, t, "wood", z=-t, c=t * .2)
                    if not lvl:
                        L = math.hypot(w - 2 * t, z - 2 * t)
                        board(b, T(0, 0, -t * .5) @ R("Z", math.degrees(math.atan2(z, w))), L * .93, t * 1.3, t * .8, "wood", faces="yYZ")
            with b.at(T(0, 0, z / 2)):
                border(b, rect(x, y), t * 1.5, t, "wood", z=-t, c=t * .2)


def barrel(b, m, r=.42, h=1.1, lvl=0, mat="wood", hoop="brass"):
    n = 14 if not lvl else 8
    with b.at(m):
        prof = [(r * .78, 0), (r * .80, 0), (r * .92, h * .18), (r, h * .5), (r * .92, h * .82), (r * .80, h), (r * .74, h), (r * .74, h * .96), (0, h * .96)]
        b.lathe(prof, segs=n, mat=mat, caps=(True, False), smooth=30)
        for z, q in ((.06, .835), (.27, .955), (.73, .955), (.94, .835)):
            d = h * .035
            b.lathe([(r * q, h * z - d), (r * (q + .035), h * z - d), (r * (q + .035), h * z + d), (r * q, h * z + d)], segs=n, mat=hoop,
                    caps=(False, False), smooth=20)


def ladder(b, p, q, w=.55, lvl=0, step=.32, mat="iron", out=(0, -1, 0)):
    """Rungs and stiles from p to q; `out` points away from the wall."""
    p, q = V(p), V(q)
    d = (q - p).normalized()
    s = d.cross(V(out)).normalized() * (w / 2)
    for k in (-1, 1):
        beam(b, p + s * k, q + s * k, .05, .09, mat, up=out)
    if lvl < 2:
        n = int((q - p).length / step)
        for i in range(1, n):
            c = p + d * (i * step)
            b.tube([c - s, c + s], .022, segs=5 if not lvl else 3, mat=mat, caps=(False, False))


def rod(b, p, q, r, body="gun", tip="brass", split=.55, segs=8):
    """Cheap hydraulic strut: thick cylinder with a collar, thin polished rod."""
    p, q = V(p), V(q)
    L = (q - p).length
    with b.at(aim(p, q)):
        b.lathe([(r, 0), (r, L * split), (r * 1.25, L * split), (r * 1.25, L * split + r * .8), (r * .62, L * split + r * .8), (r * .62, L)], segs=segs,
                mats=[body, tip, tip, tip, tip], caps=(False, False), smooth=30)
