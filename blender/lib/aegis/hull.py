"""Inner hull machinery and trophy mounting patches for the player mechs (model list 4.7b/c).

Everything here is built with exposure 0: it never tears. The machinery sits in the gap between the
dark inner shell (or limb core) and the outer armour plates, so it only shows through torn plates.
"""
import math

from mathutils import Vector as V

from .geo import aim, bezier, lerp


def _frame(surf, a, z, off):
    """Point and outward normal on a body surface."""
    p = surf(a, z, off)
    n = (surf(a, z, off + .02) - surf(a, z, off)).normalized()
    return p, n


def rib(b, surf, z, a0, a1, off, w=.040, h=.012, n=8, mat="gun", smooth=30):
    """Raised rib band around a body surface at height z between the angles a0 and a1 (any order)."""
    a0, a1 = max(a0, a1), min(a0, a1)       # falling angles: the loft faces outwards
    with b.expose(0.1):     # inner hull: protected from tearing, lit like an interior part
        _rib(b, surf, z, a0, a1, off, w, h, n, mat, smooth)


def _rib(b, surf, z, a0, a1, off, w, h, n, mat, smooth):
    rings = []
    for i in range(n + 1):
        a = lerp(a0, a1, i / n)
        rings.append([surf(a, z - w * .5, off), surf(a, z, off + h),
                      surf(a, z + w * .5, off), surf(a, z, off - .006)])
    b.loft(rings, mat=mat, caps=(False, False), smooth=smooth)


def rib_ring(b, surf, z, off, w=.040, h=.012, n=12, mat="gun"):
    """Closed rib ring around the whole body at height z."""
    rib(b, surf, z, 0, 360, off, w, h, n, mat)
    # close the last-to-first seam by overlapping the end slightly
    rib(b, surf, z, 355, 365, off, w, h, 2, mat)


def cable(b, surf, pts, r=.011, off=0.0, segs=6, mat="rubber", n=3):
    """Hose that follows a body surface through (angle, z) points."""
    with b.expose(0.1):
        path = [surf(a, z, off) for a, z in pts]
        b.tube(bezier(path, n), r, segs=segs, mat=mat, caps=(True, True))


def pipe(b, surf, pts, r=.012, off=0.0, segs=6, mat="brass", n=3):
    """Straight metal pipe along the surface through (angle, z) points."""
    with b.expose(0.1):
        path = [surf(a, z, off) for a, z in pts]
        b.tube(path, r, segs=segs, mat=mat, caps=(True, True))


def ring_lathe(b, cx, cy, z, r, w=.040, h=.010, segs=10, mat="brass"):
    """Rib ring around a limb core cylinder at (cx, cy, z) in the current transform."""
    from .geo import T
    with b.expose(0.1), b.at(T(cx, cy, z)):
        b.lathe([(r, -w * .5), (r + h, 0), (r, w * .5), (r - .012, 0)], segs=segs, mat=mat,
                caps=(False, False), smooth=30)
        b.lathe([(r + h * .35, -w * .22), (r + h * 1.25, 0), (r + h * .35, w * .22)], segs=8,
                mat="steel", caps=(False, False), smooth=30)


def block(b, surf, a, z, off, size, mat="gun", bevel=.006):
    """Small box block sitting on the surface, its +Z along the normal."""
    p, n = _frame(surf, a, z, off)
    with b.expose(0.1), b.at(aim(p, p + n, up=(0, 0, 1))):
        b.box(size, mat=mat, bevel=bevel)


def pad(b, P, t=.030, trim=.018, mat="ivory", tmat="gold", bevel=.004, us=3, vs=3, smooth=30,
        back=True):
    """Free trophy seat, the same on every slot: chamfered plate, slim border, shadow joint, recessed
    seat on the surface P, four bolt holes in the corners. Never tears; no inlay line.

    us: columns of the seat between the chamfers (3 = one in the middle, more for strong curvature).
    """
    def size(f):
        q = [f(i / 12) for i in range(13)]
        return max(sum((m - n).length for m, n in zip(q, q[1:])), 1e-6)
    w, h = size(lambda x: P(x, .5)), size(lambda x: P(.5, x))
    cut = .19 * min(w, h)
    cu, cv = cut / w, cut / h
    k = min(w, h) / .26
    inner = [cu + (1 - 2 * cu) * i / (us - 1) for i in range(us)]
    o = [(u, 0) for u in inner] + [(1, v) for v in (cv, .5, 1 - cv)] \
        + [(u, 1) for u in reversed(inner)] + [(0, v) for v in (1 - cv, .5, cv)]
    n = len(o)

    def nrm(u, v):
        e = 2e-3
        du = P(min(u + e, 1), v) - P(max(u - e, 0), v)
        dv = P(u, min(v + e, 1)) - P(u, max(v - e, 0))
        return dv.cross(du).normalized()

    def at(u, v, off):
        return P(u, v) + nrm(u, v) * off

    def ring(inset, off, f=1.0):
        fu, fv = f * (1 - 2 * inset / w), f * (1 - 2 * inset / h)
        return [at(.5 + (u - .5) * fu, .5 + (v - .5) * fv, off) for u, v in o]
    b0 = trim * .62
    rise = .007 * k
    loops = [ring(0, -t), ring(0, rise * .45), ring(.0035 * k, rise), ring(b0, rise), ring(b0 + .002 * k, -.003 * k),
             ring(b0 + .009 * k, 0), ring(b0, 0, .5)]
    band = [tmat, tmat, tmat, tmat, "dark", mat]
    verts = [p for l in loops for p in l] + [at(.5, .5, 0)]
    faces, mats = [], []
    for r, m in enumerate(band):
        for i in range(n):
            j = (i + 1) % n
            faces.append([r * n + i, (r + 1) * n + i, (r + 1) * n + j, r * n + j])
            mats.append(m)
    for i in range(n):
        faces.append([(len(loops) - 1) * n + i, len(verts) - 1, (len(loops) - 1) * n + (i + 1) % n])
        mats.append(mat)
    if back:
        faces.append(list(range(n)))
        mats.append("dark")

    def place(u, v, off=0.0):
        p, q = P(u, v), nrm(u, v)
        return aim(p + q * off, p + q * (off + 1), up=(0, 0, 1))
    with b.expose(0):
        b.add(verts, faces, mats, smooth=smooth)
        du, dv = (b0 + .030 * k) / w, (b0 + .030 * k) / h
        r = .0085 * k
        for u, v in ((du + cu * .32, dv + cv * .32), (1 - du - cu * .32, dv + cv * .32),
                     (du + cu * .32, 1 - dv - cv * .32), (1 - du - cu * .32, 1 - dv - cv * .32)):
            with b.at(place(u, v)):
                b.lathe([(r * 1.5, -.001), (r * 1.1, .0030 * k), (0, .0008)], segs=6, mats=[tmat, "dark"],
                        caps=(False, False), smooth=20)
    return place


def pad_frame(P, off=.006):
    """(point, normal, up) at the centre of a plate patch, matching Build.plate's normal."""
    e = 2e-3

    def nrm(u, v):
        du = P(min(u + e, 1), v) - P(max(u - e, 0), v)
        dv = P(u, min(v + e, 1)) - P(u, max(v - e, 0))
        return dv.cross(du).normalized()
    p, n = P(.5, .5), nrm(.5, .5)
    up = V((0, 0, 1))
    up = up - n * up.dot(n)
    if up.length < .15:
        up = V((0, -1, 0)) - n * V((0, -1, 0)).dot(n)
    return p + n * off, n, up.normalized()


def mirror_mount(m):
    """Mirror a (point, normal, up) over the X = 0 plane; the up axis of a slanted limb turns over as well."""
    return tuple(V((-a.x, a.y, a.z)) for a in m)
