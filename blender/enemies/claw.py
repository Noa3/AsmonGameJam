"""Crimson Claw (ENM-CLAW), boss of mission 3.

Reference: art/mechs/enemy-elite-crimson-claw.png, 1254 x 1254 pixels, straight front view. The model is
written in the pixel coordinates of that picture: helm crest (y 138) to sole (y 1193) is 5.0 m, so the
horn tips end at 5.5 m. `Lp` reads points on the viewer's left half, `Rp` on the viewer's right half; both
give the character's left side (+X), and the right side is mirrored. The third number is the depth in
metres towards the viewer.
"""
import math
import random

import bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, Build, aim, bezier, lerp, linspace, pl, smooth_fn
from aegis.mech import nozzle

K = 5.0 / 1055                  # metres per pixel of the reference
CH = .0045                      # one chamfer for all armour and machine blocks
RED, GUN, IRON, DK, ST = "oxide", "gun", "gun", "dark", "steel"
CLOTH, LINING = "cloth_wine", "cloth_dark"


def X(dx, y, d):
    """dx pixels to the character's left of the middle, picture height y, depth d towards the viewer."""
    return V((dx * K, -d, (1193 - y) * K))


def Lp(x, y, d, mid=652):
    return X(mid - x, y, d)


def Rp(x, y, d, mid=652):
    return X(x - mid, y, d)


def far(x, y, d):
    """The picture is a perspective view from about 12.7 m: spread what lies behind the body accordingly.
    x: pixels to the character's left."""
    f = 1 - d / 12.7
    return -40 + (x + 40) * f, 613 + (y - 613) * f, d


# ------------------------------------------------------------------ armour kit of this machine
def panel(b, pts, faces, t=.030, mat=RED, bevel=None, rivets=(), rr=.013, out=None, rmat=GUN, back=True, smooth=16):
    """Faceted armour plate: an open mesh (pts, faces) gets side walls, a back and one tight, even chamfer.

    out: a point behind the plate (default: behind its middle), decides which side is the front.
    rivets: 3D points near the surface, or (x, z) in metres which are projected from the front.
    """
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mid = sum((v.co for v in bm.verts), V()) / len(bm.verts)
    c = V(out) if out is not None else mid + V((0, .4, 0))
    if sum((f.calc_center_median() - c).dot(f.normal) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.verts.index_update()
    o = [v.co.copy() for v in bm.verts]
    n = [v.normal.copy() * min(v.calc_shell_factor(), 1.6) for v in bm.verts]
    of = [[v.index for v in f.verts] for f in bm.faces]
    border = []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            lo = e.link_loops[0]
            border.append((lo.vert.index, lo.link_loop_next.vert.index))
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    fs = [[v.index for v in f.verts] for f in bm.faces]
    tree = BVHTree.FromPolygons(verts, fs)
    bm.free()
    k = len(verts)
    verts += o + [p - q * t for p, q in zip(o, n)]
    m = len(o)
    hid = [False] * len(fs)
    for p, q in border:
        fs.append([k + q, k + p, k + m + p, k + m + q])
        hid.append(False)
    mats = [mat] * len(fs)
    if back:
        fs += [[k + m + i for i in reversed(f)] for f in of]
        hid += [True] * len(of)
        mats += ["rubber"] * len(of)
    b.add(verts, fs, mats, bevel=min(CH, t * .18) if bevel is None else bevel, angle=9, smooth=smooth, hidden=hid)
    for r in rivets:
        if len(r) == 2:
            p, q, *_ = tree.ray_cast(V((r[0], -9, r[1])), V((0, 1, 0)))
        else:
            p, q, *_ = tree.find_nearest(V(r))
        if p is not None:
            rivet(b, p, q, rr, rmat)


def rivet(b, p, n, r=.013, mat=GUN):
    """Hexagon bolt head."""
    with b.at(aim(p, p + n)):
        b.lathe([(r, -.002), (r, r * .46), (r * .80, r * .62)], segs=6, mat=mat, caps=(False, True), smooth=20)


def skin(b, rings, **k):
    """Loft whose outside is always outside, whatever way the rings run."""
    vol = 0.0
    n = len(rings[0])
    for q, w in zip(rings, rings[1:]):
        c = (sum(q, V()) + sum(w, V())) / (2 * n)
        for i in range(n):
            a, e, g, h = q[i], q[(i + 1) % n], w[(i + 1) % n], w[i]
            vol += (g - a).cross(h - e).dot((a + e + g + h) / 4 - c)
    b.loft(rings if vol > 0 else [list(reversed(r)) for r in rings], **k)


def sheet(b, rows, skip=(), **k):
    """Panel from rows of points (top to bottom), None = no point. skip: cells (row, column) left open."""
    pts, idx = [], {}
    for r, row in enumerate(rows):
        for c, p in enumerate(row):
            if p is not None:
                idx[r, c] = len(pts)
                pts.append(p)
    faces = []
    for r in range(len(rows) - 1):
        for c in range(max(len(x) for x in rows) - 1):
            q = [idx.get(i) for i in ((r, c), (r + 1, c), (r + 1, c + 1), (r, c + 1))]
            q = [i for i in q if i is not None]
            if (r, c) not in skip and len(q) > 2:
                faces.append(q)
    panel(b, pts, faces, **k)


def px(*pairs, side=Lp, mid=652):
    """Rivet places in picture pixels on the front of a plate."""
    return [(side(x, y, 0, mid).x, side(x, y, 0, mid).z) for x, y in pairs]


def grow(poly, q):
    """Offset a closed 2D outline (counter-clockwise) by q, outwards positive, with mitred corners."""
    out = []
    n = len(poly)
    for i in range(n):
        a, p, c = V(poly[i - 1]).to_2d(), V(poly[i]).to_2d(), V(poly[(i + 1) % n]).to_2d()
        d0, d1 = (p - a).normalized(), (c - p).normalized()
        n0, n1 = V((d0.y, -d0.x)), V((d1.y, -d1.x))
        m = (n0 + n1)
        m = m / max(m.length_squared / 2, .35)
        out.append(p + m * q)
    return out


def ccw(poly):
    poly = [V(p).to_2d() for p in poly]
    a = sum(p.x * q.y - q.x * p.y for p, q in zip(poly, poly[1:] + poly[:1]))
    return poly if a > 0 else poly[::-1]


def slab(b, poly, th, ch=.016, mat=GUN, bevel=None, foot=0.0, back=False):
    """Block with a 2D outline in local x/y, thickness along +z; ch: twice the chamfer, at most 2 CH.

    back: close the base too, for blocks that are seen from behind.
    """
    poly = ccw(poly)
    low = grow(poly, -foot) if foot else poly
    b.loft([[V((p.x, p.y, 0)) for p in low], [V((p.x, p.y, th)) for p in poly]], mat=mat, bevel=bevel or min(CH, ch * .5), angle=12, smooth=16, caps=(back, True))


def front(b, pairs, d0, d1, side=Lp, ch=.016, mat=GUN, mid=652, **k):
    """Block that faces the viewer, outline in picture pixels, from depth d0 to d1."""
    o = [side(x, y, 0, mid) for x, y in pairs]
    with b.at(T(0, -d0, 0) @ R("X", 90)):
        slab(b, [(p.x, p.z) for p in o], d1 - d0, ch=ch, mat=mat, back=d0 < -.03, **k)


def brick(b, m, sx, sy, sz, mat=GUN, ch=.016, taper=.82, **k):
    """Chamfered block, origin in the middle of its base, height along local z."""
    with b.at(m):
        slab(b, [(-sx / 2 * taper, -sy / 2), (sx / 2 * taper, -sy / 2), (sx / 2, -sy / 2 * .2), (sx / 2, sy / 2 * .55),
                 (sx / 2 * .8, sy / 2), (-sx / 2 * .8, sy / 2), (-sx / 2, sy / 2 * .55), (-sx / 2, -sy / 2 * .2)], sz, ch=ch, mat=mat, **k)


def latch(b, p, q, out, w=.030):
    """Draw latch or hinge across a seam from p to q: two lugs and a pin."""
    p, q, out = V(p), V(q), V(out).normalized()
    d = (q - p).normalized()
    with b.at(aim(p, q, up=out)):
        L = (q - p).length
        b.lathe([(w * .36, 0), (w * .36, L)], segs=7, mat=ST, smooth=50)
        for z in (.04, .38, .72):
            b.lathe([(w * .62, L * z), (w * .62, L * (z + .24))], segs=8, mat=GUN, smooth=50)


def louvre(b, pts, n=3, t=.018):
    """n open slots between four corner points (upper left, upper right, lower left, lower right)."""
    a, c, e, g = (V(x) for x in pts)
    nn = (c - a).cross(e - a).normalized()
    if nn.y > 0:
        nn = -nn
    if a.y > 0:
        nn = -nn if nn.y < 0 else nn
    for i in range(n):
        u0, u1 = (i + .12) / n, (i + .88) / n
        p0, p1, q0, q1 = a.lerp(e, u0), c.lerp(g, u0), a.lerp(e, u1), c.lerp(g, u1)
        v = [p0, p1, q1 + nn * t, q0 + nn * t, q0 + nn * t * .55, q1 + nn * t * .55, p1 - nn * .004, p0 - nn * .004, q0 - nn * .002, q1 - nn * .002]
        skin_faces(b, v[:4] + v[4:6], [[0, 1, 2, 3], [3, 2, 5, 4], [0, 3, 4], [1, 5, 2]], RED, nn)
        skin_faces(b, [q0 + nn * .002, q1 + nn * .002, p1 + nn * .002, p0 + nn * .002], [[0, 1, 2, 3]], "rubber", nn)


def skin_faces(b, pts, faces, mat, out):
    """Small open sheet whose first face looks towards `out`."""
    f = faces[0]
    n = (pts[f[1]] - pts[f[0]]).cross(pts[f[2]] - pts[f[0]])
    b.add(pts, faces if n.dot(out) > 0 else [x[::-1] for x in faces], mat, bevel=0, smooth=20)


def eye_bolt(b, p, n, r=.034):
    """Lifting eye."""
    with b.at(aim(p, p + V(n))):
        b.lathe([(r * .8, -.01), (r * .8, r * .35), (r * .45, r * .5), (r * .45, r * .9)], segs=8, mat=GUN, caps=(False, False))
        ring = [V((math.cos(h) * r, 0, r * 1.7 + math.sin(h) * r)) for h in [2 * math.pi * k / 10 for k in range(11)]]
        b.tube(ring, r * .30, segs=5, mat=GUN, caps=(False, False))


def both(b, fn):
    fn(b, 1)
    with b.mirrored():
        fn(b, -1)


# ------------------------------------------------------------------ joints
SHOULDER, ELBOW, WRIST = X(151, 340, 0), X(212, 484, -.02), X(272, 606, .07)
KNUCKLE = X(290, 664, .11)
HIP, KNEE, ANKLE = X(94, 590, 0), X(138, 838, .02), X(172, 1086, -.03)
TOE = X(177, 1160, .24)
NECK_Z, HEAD_Z = X(0, 300, 0).z, X(0, 250, 0).z
HC = 648                       # the helm sits 4 px left of the body axis in the picture


# station: (outer x, y, inner x, y); listed from the block to the tip
CLAWS = [
    [(311, 690, 337, 694), (297, 726, 327, 730), (281, 766, 309, 774), (272, 812, 294, 818), (270, 850, 289, 852),
     (275, 900, 291, 900), (286, 945, 297, 943), (299, 975, 304, 973), (309, 992, 309, 992)],
    [(341, 694, 367, 698), (328, 730, 356, 735), (314, 778, 339, 784), (307, 826, 328, 830), (307, 866, 325, 867),
     (313, 912, 328, 910), (325, 955, 335, 951), (341, 990, 346, 987), (356, 1014, 356, 1014)],
    [(371, 696, 396, 699), (360, 732, 388, 737), (349, 780, 374, 786), (344, 828, 365, 831), (345, 868, 362, 868),
     (351, 912, 365, 910), (362, 953, 372, 950), (377, 989, 382, 986), (392, 1014, 392, 1014)],
    [(401, 692, 427, 697), (394, 728, 420, 733), (386, 776, 410, 780), (384, 820, 404, 823), (386, 858, 402, 858),
     (393, 900, 405, 898), (403, 938, 411, 935), (413, 968, 417, 966), (422, 992, 422, 992)]]
CLAW_D = pl([(660, .16), (700, .20), (780, .27), (850, .27), (930, .20), (1014, .07)])


def claw_bones(i):
    c = CLAWS[i]
    x = (c[0][0] + c[0][2]) / 2
    root = (350, 367, 385, 401)[i]          # knuckles of the palm; the fingers fan out from there
    return [Lp(root, 644, .12), Lp(lerp(root, x, .85), 668, .15), Lp(x, 696, .185), Lp(c[-1][0], c[-1][1], CLAW_D(c[-1][1]))]


# tail: centre line from the pelvis to the throat of the spike (px offsets to the character's left)
TAIL = [(0, 578, -.34), (30, 628, -.72), (88, 690, -1.02), (165, 748, -1.16), (238, 773, -1.15), (308, 758, -1.08),
        (372, 704, -1.0), (432, 642, -.93), (486, 556, -.86), (520, 452, -.78), (530, 350, -.68), (511, 256, -.55),
        (462, 184, -.40), (398, 144, -.26), (352, 134, -.16)]
NSEG = 14


def tail_points():
    """Joints of the 14 segments, evenly spaced along the curve, plus the throat of the spike."""
    line = bezier([X(*far(*p)) if p[2] < -.4 else X(*p) for p in TAIL], 14)
    acc = [0.0]
    for a, c in zip(line, line[1:]):
        acc.append(acc[-1] + (c - a).length)
    out = []
    w = [1.0 - .018 * max(0, i - 6) for i in range(NSEG)]
    s = 0.0
    for i in range(NSEG + 1):
        d = acc[-1] * s / sum(w)
        j = max(0, min(len(acc) - 2, sum(1 for a in acc if a <= d) - 1))
        out.append(line[j].lerp(line[j + 1], (d - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)))
        if i < NSEG:
            s += w[i]
    return out


TP = tail_points()
TAIL_TIP = X(208, 231, .16)

CAPE_CHAIN = [X(-14, 285, -.40), X(-110, 352, -.60), X(-232, 458, -.72), X(-345, 575, -.80), X(-455, 690, -.86), X(-560, 800, -.90)]


def skeleton():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    z = lambda y: V((0, 0, (1193 - y) * K))
    b = {"root": (V(), V((0, 0, .5)), None, fwd),
         "pelvis": (z(580), z(528), "root", fwd), "spine_lower": (z(528), z(470), "pelvis", fwd),
         "spine_upper": (z(470), z(300), "spine_lower", fwd), "neck": (z(300), z(262), "spine_upper", fwd),
         "head": (X(0, 262, .05), X(0, 138, .05), "neck", fwd),
         "jaw": (X(0, 232, .02), X(0, 276, .26), "head", up)}
    left = {
        "shoulder.L": (X(70, 325, 0), SHOULDER, "spine_upper", fwd),
        "upper_arm.L": (SHOULDER, ELBOW, "shoulder.L", fwd), "forearm.L": (ELBOW, WRIST, "upper_arm.L", fwd),
        "hand.L": (WRIST, KNUCKLE, "forearm.L", fwd),
        "thumb_a.L": (Rp(880, 622, .07), Rp(868, 654, .10), "hand.L", fwd), "thumb_b.L": (Rp(868, 654, .10), Rp(868, 692, .13), "thumb_a.L", fwd),
        "thigh.L": (HIP, KNEE, "pelvis", fwd), "shin.L": (KNEE, ANKLE, "thigh.L", fwd),
        "foot.L": (ANKLE, TOE, "shin.L", up), "toe.L": (TOE, TOE + V((.01, -.30, -.04)), "foot.L", up)}
    for i in range(4):
        p = claw_bones(i)
        for j, n in enumerate("abc"):
            left[f"claw_{i + 1}_{n}.L"] = (p[j], p[j + 1], "hand.L" if j == 0 else f"claw_{i + 1}_{'abc'[j - 1]}.L", fwd)
    for n, (h, t, p, r) in left.items():
        b[n] = (h, t, p, r)
    flip = lambda n: n[:-2] + ".R" if n.endswith(".L") else n
    for n, (h, t, p, r) in left.items():
        b[flip(n)] = (MIRROR @ h, MIRROR @ t, flip(p), r)
    # bone i + 1 carries segment 2 i and shares segment 2 i + 1 with the next bone, so its pivot is the middle
    # of the shared segment: every ball joint then takes half of the turn
    pv = [TP[0]] + [(TP[2 * i - 1] + TP[2 * i]) / 2 for i in range(1, 8)] + [TAIL_TIP]
    for i in range(8):
        b[f"tail_{i + 1}"] = (pv[i], pv[i + 1], f"tail_{i}" if i else "pelvis", up)
    for i in range(5):
        b[f"cape_{i + 1}"] = (CAPE_CHAIN[i], CAPE_CHAIN[i + 1], f"cape_{i}" if i else "spine_upper", fwd)
    tb = [X(0, 575, .36), X(0, 680, .40), X(0, 785, .42), X(0, 884, .42)]
    for i in range(3):
        b[f"tabard_{i + 1}"] = (tb[i], tb[i + 1], f"tabard_{i}" if i else "pelvis", fwd)
    return b


# ------------------------------------------------------------------ head
H_PROF = pl([(138, .030), (157, .115), (167, .150), (184, .190), (192, .205), (206, .228), (224, .248), (243, .272), (283, .235)])
H_FALL = pl([(0, 0), (10, .016), (20, .046), (30, .098), (38, .170), (44, .250)])


def hd(dx, y, off=0.0):
    """Point on the front half of the helm."""
    s = 1 if dx >= 0 else -1
    return X(dx + s * (off * 40 if abs(dx) > 25 else 0), y, H_PROF(y) - H_FALL(abs(dx)) + off)


def head(b):
    with b.bone("neck"):
        b.lathe([(.150, X(0, 322, 0).z), (.150, X(0, 300, 0).z), (.128, X(0, 290, 0).z), (.128, X(0, 240, 0).z)], segs=16, mat=DK)
        for i in range(4):
            z = X(0, 304 - i * 13, 0).z
            b.lathe([(.130, z), (.152, z + .010), (.152, z + .030), (.130, z + .042)], segs=12, mat="rubber", caps=(False, False))
        for s in (-1, 1):
            b.piston((s * .10, -.13, X(0, 312, 0).z), (s * .085, -.145, X(0, 262, 0).z), r=.022, segs=10, rod=ST)
            b.piston((s * .15, .07, X(0, 312, 0).z), (s * .14, .06, X(0, 250, 0).z), r=.024, segs=10, rod=ST)
            b.hose([(s * .17, -.05, X(0, 318, 0).z), (s * .20, -.09, X(0, 292, 0).z), (s * .165, -.05, X(0, 262, 0).z)], .018, segs=6, ribs=.05, n=3)
    with b.bone("head"):
        with b.hidden():        # dark inner head
            rings = []
            for y, w, f, r in ((288, 16, .10, .08), (272, 27, .17, .13), (250, 33, .19, .17), (225, 35, .155, .19), (200, 34, .15, .19), (180, 27, .10, .15), (165, 14, .05, .07)):
                rings.append([X(w * math.sin(a), y, .02 + (f if math.cos(a) > 0 else r) * math.cos(a)) for a in [math.radians(q) for q in range(0, 360, 24)]])
            b.loft(rings, mat=DK)
        # crest tip, a four-sided spike
        tip = [X(0, 138, .03), hd(0, 157), hd(12, 167), X(17, 166, .02), X(0, 160, -.10), X(-17, 166, .02), hd(-12, 167)]
        panel(b, tip, [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 6], [0, 6, 1]], t=.02, out=X(0, 170, 0))
        # forehead: centre ridge plate, lower plate, diamond
        panel(b, [hd(0, 158, .002), hd(12, 168), hd(9, 184), hd(0, 183, .004), hd(-9, 184), hd(-12, 168)], [[0, 1, 2, 3], [0, 3, 4, 5]], t=.02)
        panel(b, [hd(0, 184), hd(19, 192), hd(10, 216), hd(0, 206), hd(-10, 216), hd(-19, 192)], [[0, 1, 2, 3], [0, 3, 4, 5]], t=.02)
        panel(b, [hd(0, 207), hd(10, 217), hd(0, 228), hd(-10, 217)], [[0, 1, 2], [0, 2, 3]], t=.02)

        def side(b, s):
            # domed plate beside the ridge, dark wedge below it, temple plate
            panel(b, [hd(12.5, 168), X(17, 165, .035), X(30, 173, -.005), hd(26, 186), hd(20, 192), hd(9.5, 184)], [[0, 1, 2, 3], [0, 3, 4, 5]],
                  t=.02)
            panel(b, [hd(20, 193), hd(26, 187), hd(33, 206), hd(12, 217)], [[0, 1, 2], [0, 2, 3]], t=.02)
            panel(b, [X(31, 174, -.01), X(39, 186, -.035), X(43, 200, -.01), hd(33, 207), hd(27, 187)], [[0, 1, 2], [0, 2, 3, 4]], t=.02)
            # back of the helm: two rows of plates around to the spine
            panel(b, [X(0, 161, -.11), X(17, 166, .010), X(31, 174, -.02), X(27, 184, -.155), X(0, 180, -.205)], [[0, 1, 2, 3], [0, 3, 4]], t=.02,
                  out=X(0, 200, .02))
            panel(b, [X(31, 175, -.03), X(39, 187, -.045), X(44, 203, -.03), X(44, 226, -.04), X(38, 226, -.165), X(36, 202, -.165), X(28, 185, -.158)],
                  [[0, 1, 2, 5, 6], [2, 3, 4, 5]], t=.02, out=X(0, 210, .02))
            panel(b, [X(0, 181, -.208), X(27, 185, -.162), X(35, 203, -.170), X(37, 227, -.172), X(32, 246, -.155), X(0, 256, -.205), X(0, 228, -.248), X(0, 204, -.242)],
                  [[0, 1, 2, 7], [7, 2, 3, 6], [6, 3, 4, 5]], t=.02, out=X(0, 210, .02))
            # brow bar, drawn down to the nose, and its side arm that runs to the ear
            sheet(b, [[hd(0, 215, .006), hd(20, 207, .004), hd(36, 199, .002), X(44, 196, .03)],
                      [hd(0, 221, .052), hd(20, 213, .046), hd(37, 204, .038), X(45.5, 199, .060)],
                      [hd(0, 232.5, .056), hd(20, 222.5, .046), hd(37, 212.5, .034), X(46, 211, .056)],
                      [hd(0, 234, .010), hd(20, 224, .004), hd(36, 214.5, 0), X(43, 214, .02)]], t=.014, rivets=[hd(33, 210, .05)], rr=.007)
            sheet(b, [[X(45.5, 198, .060), X(46.5, 200, -.05), X(44, 206, -.10)], [X(46, 212, .058), X(47.5, 214, -.05), X(44.5, 216, -.10)],
                      [X(41, 231, .040), X(45, 234, -.03), X(43, 232, -.10)]], t=.022, out=X(0, 212, 0))
            # eye in its dark socket
            panel(b, [hd(9, 232.5, .004), hd(17, 227.5, .004), hd(25.5, 224, .002), hd(22.5, 229, .004), hd(16.5, 232, .006)], [[0, 1, 4], [1, 2, 3, 4]],
                  t=.012, mat="glow_red", bevel=0, back=False)
            panel(b, [hd(3, 236, -.030), hd(5, 222, -.030), hd(34, 211, -.030), hd(36, 226, -.030), hd(20, 236, -.030)], [[0, 1, 2, 3, 4]], t=.01, mat=RED, bevel=0, back=False)
            # ear: bearing of the jaw and the two neck blocks under it
            with b.at(aim(X(40, 231, -.02), X(60, 231, -.02))):
                b.lathe([(.052, 0), (.052, .030), (.042, .042), (.030, .042), (.026, .034), (.016, .034), (.012, .046), (0, .048)], segs=14, mat=GUN, bevel=.002)
            for (x0, x1, y0, y1, d, r) in ((43, 62, 221, 249, -.05, .062), (41, 57, 249, 272, -.06, .05)):
                brick(b, aim(X(x0, (y0 + y1) / 2, d), X(x1, (y0 + y1) / 2 - 1, d + .03), up=(0, 0, 1)), r * 1.9, (y1 - y0) * K, (x1 - x0) * K, mat=IRON, ch=.018)
        both(b, side)
    with b.bone("jaw"):
        def mask(b, s):
            # visor guard with breathing slits: bars stand free in front of the dark inner head
            cols = [0, 6.5, 9.5, 13.5, 16.8, 21, 24.2, 27]
            top = pl([(0, 243), (16, 237.5), (27, 234)])
            st = pl([(0, 252), (9, 251), (16, 246), (24, 242), (27, 241)])
            sb = pl([(0, 272), (9, 270.5), (16, 265.5), (24, 260), (27, 258)])
            bt = pl([(0, 283), (4, 281.5), (9, 278.5), (16, 273), (24, 267.5), (27, 262)])
            rows = [[hd(c, f(c), .012) for c in cols] for f in (top, st, sb, bt)]
            sheet(b, rows, skip={(1, 1), (1, 3), (1, 5)}, t=.016, bevel=.0022)
            # cheek bar above the slits and the cheek plate
            sheet(b, [[hd(0, 236, .018), hd(16, 231, .012), hd(30, 227, .008), hd(38, 218, .0)],
                      [hd(0, 243.5, .030), hd(16, 238, .024), hd(31, 232, .018), hd(39, 222, .010)],
                      [hd(0, 246, .010), hd(16, 240, .006), hd(31, 235, .0), hd(39, 226, -.005)]], t=.010)
            panel(b, [hd(27.5, 235, .008), hd(31, 234, .006), hd(39, 225, .004), X(41, 240, .02), X(37, 256, .05), hd(28, 264, .006)], [[0, 1, 4, 5], [1, 2, 3, 4]],
                  t=.016, rivets=[hd(33.5, 250)], rr=.007)
            panel(b, [X(41, 241, .015), X(43, 236, -.03), X(41, 252, -.07), X(36, 262, -.06), X(36.5, 258, .04)], [[0, 1, 2, 3, 4]], t=.016, out=X(0, 245, -.02))
            # steel fangs behind the slits, seen when the jaw drops
            for i, x in enumerate((4, 10, 16, 21)):
                p = hd(x, 249 + i * .3, -.028)
                b.cyl(p, p + V((0, .004, .055 - .006 * i)), .013, .001, segs=5, mat=ST, bevel=0)
        both(b, mask)
        b.cyl(X(-34, 240, .01), X(34, 240, .01), .030, segs=10, mat=GUN)
    with b.bone("head"):
        for s in (-1, 1):
            for i, x in enumerate((6.5, 12.5, 18)):
                p = hd(s * x, 239, -.030)
                b.cyl(p, p - V((0, 0, .050 - .005 * i)), .013, .001, segs=5, mat=ST, bevel=0)


# ------------------------------------------------------------------ horns
# stations in pixels of the viewer's left half: outer x, y, inner x, y, ridge share, depth, half thickness
HORN_BIG = [[(600, 226, 606, 196, -.01, .060), (584, 211, 592, 184, -.04, .058), (566, 203, 573, 175, -.07, .056), (549, 199, 557, 171, -.085, .052)],
            [(540, 198, 556, 171, -.085, .060), (535, 186, 551, 166, -.095, .050), (528, 172, 544, 155, -.10, .048), (513, 156, 537, 139, -.10, .044)],
            [(501, 152, 537, 138, -.10, .058), (504, 130, 535, 122, -.095, .050), (509, 112, 537, 104, -.08, .045), (519, 87, 545, 82, -.05, .038),
             (534, 65, 555, 64, -.01, .029), (553, 49, 567, 49, .04, .018), (583, 32, 583, 32, .10, .001)]]
HORN_SMALL = [[(600, 198, 614, 188, .00, .044), (592, 184, 606, 172, -.015, .042), (582, 171, 599, 159, -.03, .038)],
              [(580, 170, 598, 158, -.03, .038), (573, 162, 592, 149, -.035, .034)],
              [(568, 162, 592, 149, -.035, .044), (569, 146, 590, 138, -.03, .038), (573, 128, 592, 124, -.015, .032), (582, 110, 598, 108, .01, .024),
               (594, 97, 603, 97, .04, .015), (612, 84, 612, 84, .075, .001)]]


def horn(b, parts, cut=None):
    """Ridged steel horn, one forged body with a spur at every joint. cut = (part, station): torn off there."""
    rings = []
    for n, st in enumerate(parts):
        for k, (xo, yo, xi, yi, d, h) in enumerate(st):
            if cut and (n, k) > cut:
                break
            a, c = Lp(xo, yo, d, HC), Lp(xi, yi, d, HC)
            m = a.lerp(c, .52)
            rings.append([a, m + V((0, -h, 0)), c, m + V((0, h, 0))])
    if cut:
        a, e = rings[-2], rings[-1]
        d = (e[1] - a[1])
        rings[-1] = [e[0] + d * .1, e[1] + d * .55, e[2] - d * .35, e[3] + d * .05]
        c = sum(rings[-1], V()) / 4 - d * .45
        rings.append([p.lerp(c, .55) for p in rings[-1]])
    skin(b, rings, mat=ST, bevel=.003, angle=14, smooth=18)


def horn_sockets(b):
    for (a, c, r) in ((Lp(609, 208, .0, HC), Lp(592, 199, -.03, HC), .066), (Lp(618, 195, .0, HC), Lp(606, 181, -.005, HC), .050)):
        with b.at(aim(a, c)):
            L = (c - a).length
            b.lathe([(r * .9, -L * .6), (r * 1.18, L * .05), (r * 1.18, L * .45), (r * .98, L * .62)], segs=8, mat=DK, bevel=.004)


def horns(b, broken=False):
    with b.bone("head"):
        horn_sockets(b)
        horn(b, HORN_BIG)
        horn(b, HORN_SMALL)
        with b.mirrored():
            horn_sockets(b)
            horn(b, HORN_BIG, cut=(1, 2) if broken else None)
            horn(b, HORN_SMALL)


# ------------------------------------------------------------------ torso
C_PROF = pl([(298, .24), (306, .31), (320, .415), (336, .465), (352, .497), (377, .535), (400, .525), (415, .507), (460, .455), (490, .415), (506, .335)])
C_FALL = pl([(0, 0), (30, .004), (45, .018), (60, .045), (80, .090), (95, .130), (105, .180), (113, .235), (125, .330), (131, .385), (140, .46)])
C_WIDTH = pl([(298, 112), (330, 122), (376, 131), (402, 128), (430, 118), (452, 108), (490, 74), (506, 70)])
B_PROF = pl([(298, .27), (320, .36), (350, .41), (385, .43), (430, .40), (470, .34), (510, .28)])


def cd(dx, y, off=0.0):
    """Point on the chest, off = metres in front of it."""
    f = C_FALL(abs(dx) * 131 / C_WIDTH(y))
    return X(dx * (1 + off * .5), y, C_PROF(y) - f + off)


def bd(dx, y, off=0.0):
    """Point on the back."""
    f = C_FALL(abs(dx) * 131 / C_WIDTH(y)) * .92
    return X(dx * (1 + off * .5), y, -(B_PROF(y) - f + off))


def chest_plates(b, s, torn=False):
    """One half of the breastplate. torn: the character's left half after the break."""
    o = X(0, 400, 0)
    r = lambda *q: [cd(x, y) for x, y in q]
    # collar plate
    panel(b, [cd(24, 320), cd(50, 311), cd(75, 303), cd(88, 311), cd(77, 329), cd(50, 331), cd(31, 333)], [[0, 1, 5, 6], [1, 2, 3, 4, 5]], t=.04, out=o)
    # shoulder corner plate
    panel(b, [cd(92, 313), cd(110, 321), cd(125, 342), cd(132, 366), cd(127, 377), cd(96, 377), cd(80, 332), cd(95, 352)],
          [[0, 1, 2, 7, 6], [7, 2, 3, 4], [7, 4, 5, 6]], t=.04, out=o, rivets=r((106, 327), (94, 330), (121, 365), (101, 369)))
    if not torn:
        # pectoral plate with its bright crease
        panel(b, [cd(75, 333), cd(52, 334), cd(31, 337), cd(6, 352), cd(6, 377), cd(34, 377), cd(95, 374), cd(6, 396), cd(23, 403), cd(45, 415), cd(83, 405)],
              [[0, 1, 5, 6], [1, 2, 3, 4, 5], [6, 5, 9, 10], [5, 4, 7, 8, 9]], t=.045, out=o,
              rivets=r((72, 341), (34, 343), (86, 364), (80, 396), (47, 406), (41, 384)), rr=.015)
        # flank plate that runs down to the belt
        panel(b, [cd(129, 381), cd(96, 383), cd(84, 408), cd(46, 418), cd(40, 425), cd(28, 458), cd(29, 486), cd(51, 491), cd(69, 461), cd(105, 453), cd(127, 403),
                  cd(60, 427), cd(38, 481)],
              [[0, 1, 2, 10], [2, 3, 11, 10], [10, 11, 8, 9], [11, 3, 4, 5, 12], [11, 12, 7, 8], [12, 5, 6, 7]], t=.045, out=o,
              rivets=r((98, 444), (44, 470), (58, 480), (118, 398)), rr=.014)
    else:
        # stump of the pectoral plate, a bent sheet that stands off, and half of the flank plate
        jag = [cd(75, 333), cd(58, 334), cd(66, 349), cd(54, 356), cd(64, 371), cd(95, 374), cd(83, 405), cd(66, 409), cd(72, 393), cd(61, 386)]
        panel(b, jag, [[0, 1, 2, 4, 5], [2, 3, 4], [5, 4, 9, 8], [5, 8, 7, 6]], t=.045, out=o, rivets=r((72, 341), (86, 364), (80, 396)), rr=.015)
        panel(b, [cd(24, 404, .02), cd(45, 416, .02), cd(40, 392, .13), cd(50, 375, .25), cd(33, 366, .29), cd(26, 380, .17)], [[0, 1, 2, 5], [5, 2, 3, 4]], t=.03, out=o)
        panel(b, [cd(129, 381), cd(96, 383), cd(84, 408), cd(70, 414), cd(78, 428), cd(64, 436), cd(74, 452), cd(69, 461), cd(105, 453), cd(127, 403)],
              [[0, 1, 2, 9], [2, 3, 4, 9], [9, 4, 5, 6], [9, 6, 7, 8]], t=.045, out=o, rivets=r((98, 444), (118, 398)), rr=.014)
        panel(b, [cd(60, 445, -.02), cd(50, 440, .03), cd(36, 452, .05), cd(28, 462), cd(29, 486), cd(51, 491), cd(66, 466, -.01)], [[0, 1, 2, 6], [2, 3, 4, 5, 6]], t=.04, out=o)


def crystal(b, broken=False):
    """The red core in its steel frame."""
    c = X(0, 383, .572)
    w, h = 43 * K, 68 * K
    with b.at(T(*c) @ R("X", 90 - 3)):
        k = .16
        o = [V((0, h / 2, 0)), V((-w / 2, 0, 0)), V((0, -h / 2, 0)), V((w / 2, 0, 0))]
        d = .075
        # four main facets, each split along its middle, and a small table in the centre
        vs = [p - V((0, 0, .02)) for p in o] + [V((p.x * k, p.y * k * .62, d)) for p in o]
        fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
        b.add(vs, fs, "crystal_red", bevel=.006, angle=8, smooth=5)

        def dia(q):     # diamond outline grown by q metres
            u = q * math.hypot(w, h) / (w * h) * 2
            return [p * (1 + u) for p in o]
        rings = [[p + V((0, 0, z)) for p in dia(q)] for q, z in ((.074, -.13), (.074, .010), (.060, .044), (.026, .058), (.010, .030), (.0, -.03))]
        if broken:      # the frame is bent open at its upper left arm
            for r in rings:
                r[3] = r[3] + V((.050, .035, .075))
                r[0] = r[0] + V((.012, .020, .030))
        b.loft(rings, mat=ST, mats=[DK, GUN, GUN, GUN, DK], caps=(False, False), bevel=.003, angle=12, smooth=16)


def spine_upper_core(b, broken=False):
    """Dark chest box, ribs, shoulder axles."""
    rings = []
    for y in (296, 306, 320, 345, 376, 402, 430, 456, 480, 503):
        ring = []
        for a in range(0, 360, 15):
            t = math.radians(a)
            dx = math.sin(t)
            w = C_WIDTH(y)
            q = dx * w * .97
            f = (C_PROF(y) if math.cos(t) >= 0 else B_PROF(y)) - .055
            f = f - C_FALL(min(abs(dx) ** 1.0 * 131 * .97, 131)) * (f / .48)
            if broken and y in (345, 376, 402, 430) and math.cos(t) > .5 and 5 < a < 50:
                f -= .20        # cavity behind the torn plates
            ring.append(X(q, y, f * (1 if math.cos(t) >= 0 else -1)))
        rings.append(ring)
    with b.hidden():
        b.loft(rings, mat="rubber")


def collar(b):
    """Ring of blocks around the neck, low at the front, high at the back."""
    def at(a, rx, rz, lift=0):
        t = math.radians(a)
        x, d = math.sin(t) * rx, math.cos(t) * rz
        return X(x / K, 276 + 30 * math.cos(t) - lift, d)
    spans = [(-17, 17, 24, 1.0), (19, 33, 24, .9), (35, 66, 38, 1.16), (69, 95, 34, 1.08), (98, 126, 34, 1.05), (129, 155, 32, 1.0), (158, 202, 34, 1.1)]
    for a0, a1, h, k in spans:
        for s in ((1,) if a0 < 0 or a1 > 180 else (1, -1)):
            rings = []
            ax = [a0, lerp(a0, a1, .22), lerp(a0, a1, .78), a1]
            up, dn = h * .55, -h * .62
            # section at each angle: inner low, outer low, outer mid, chamfer, top, inner top
            for j, a in enumerate(ax):
                e = 0 if j in (1, 2) else 1
                q = 0 if e == 0 else .030
                rx, rz = .400 * k, .345 * k
                pr = [(rx - .085, dn + 2), (rx + .004 - q * .6, dn + e * 2), (rx + .040 - q, dn * .25), (rx + .018 - q, up * .62), (rx - .030 - q * .5, up - e * 3), (rx - .080, up * .75 - e * 2)]
                rings.append([at(s * a, p, p * rz / rx, l) for p, l in pr])
            skin(b, rings, mat=IRON, bevel=CH, angle=12, smooth=16)
            if a1 - a0 > 25:
                for a in (lerp(a0, a1, .5),):
                    p = at(s * a, .400 * k + .034, (.345 * k) * (.400 * k + .034) / (.400 * k), -h * .28)
                    n = V((p.x * 1.0, p.y * 1.2, .06)).normalized()
                    rivet(b, p - n * .004, n, .013)


def torso(b, broken=False):
    o = X(0, 400, 0)
    with b.bone("spine_upper"):
        spine_upper_core(b, broken)
        collar(b)
        # rubber gaiter that seals the collar to the chest
        b.loft([[X(math.sin(a) * q / K, 276 + 30 * math.cos(a) + dy, math.cos(a) * q * .9) for a in [math.radians(h) for h in range(0, 360, 24)]] for dy, q in ((2, .345), (16, .40), (30, .46))],
               mat="rubber", caps=(False, False), smooth=60)
        chest_plates(b, 1, torn=broken)
        with b.mirrored():
            chest_plates(b, -1)
        # centre plates: bib above the crystal, keel and prow below it
        panel(b, [cd(-24, 321), cd(24, 321), cd(30, 334), cd(18, 346), cd(-18, 346), cd(-30, 334)], [[0, 1, 2, 5], [5, 2, 3, 4]], t=.04, out=o)
        if not broken:
            panel(b, [cd(-39, 417), cd(-20, 405), cd(20, 405), cd(39, 417), cd(24, 460), cd(-24, 460)], [[0, 1, 2, 3], [0, 3, 4, 5]], t=.04, out=o,
                  rivets=[cd(20, 453), cd(-20, 453)])
        else:
            panel(b, [cd(-39, 417), cd(-20, 405), cd(-6, 412), cd(-10, 428), cd(4, 437), cd(-2, 460), cd(-24, 460)], [[0, 1, 2, 3], [0, 3, 4, 5, 6]], t=.04, out=o,
                  rivets=[cd(-20, 453)])
        panel(b, [cd(-26, 463), cd(26, 463), cd(30, 490), cd(23, 505), cd(-23, 505), cd(-30, 490)], [[0, 1, 2, 5], [5, 2, 3, 4]], t=.04, out=o,
              rivets=[cd(16, 484), cd(-16, 484)])
        crystal(b, broken)
        if broken:
            guts(b)

        def half(b, s):
            # shoulder axle
            b.cyl(X(80, 340, 0), X(150, 340, 0), .125, segs=16, mat=DK, bevel=0)
            b.cyl(X(118, 340, 0), X(127, 340, 0), .150, segs=16, mat=GUN, bevel=.008)
            # three overlapping lames between collar and shoulder, each slides under the one nearer to the neck
            for i in range(3):
                rows = []
                for q in (i / 3 - .02, (i + 1) / 3 + .07):
                    lift = .016 * (2 - i)
                    x, top, low, d = lerp(80, 126, q), lerp(279, 300, q) - lift / K, lerp(312, 330, q), lerp(.285, .240, q) + lift
                    rows.append([X(x - 3, low, d), X(x - 1, lerp(top, low, .42), d - .015), X(x, top + 3, d * .55), X(x, top, -d * .10), X(x, top + 3, -d * .62), X(x - 1, lerp(top, low, .42), -d - .005),
                                 X(x - 3, low, -d - .03)])
                sheet(b, rows, t=.026, mat=GUN, out=X(95, 330, 0), rivets=[X(lerp(80, 126, (i + .5) / 3), lerp(300, 320, i / 3), .4), X(lerp(80, 126, (i + .5) / 3), lerp(300, 320, i / 3), -.4)], rr=.012)
            # rib blocks on the flank
            for rows, riv in (([(136, 146, 366), (140, 149, 396), (128, 136, 428)], 380), ([(132, 141, 434), (126, 134, 458), (102, 110, 486)], 446)):
                sheet(b, [[X(x0, y, .17), X(x1, y, .05), X(x1, y, -.09), X(x0, y, -.20)] for x0, x1, y in rows], mat=GUN, t=.030, out=X(60, 420, 0),
                      rivets=[X(160, riv, .02), X(160, riv, -.06)], rr=.013)
            b.piston(X(112, 372, .02), X(94, 470, .04), r=.040, body=DK, rod=ST)
            b.hose([X(122, 380, -.06), X(124, 425, -.10), X(98, 478, -.08)], .030, segs=6, ribs=.055, n=4)
            # back: shoulder blade plates in the same pattern as the chest
            panel(b, [bd(15, 322), bd(58, 311), bd(88, 314), bd(104, 348), bd(72, 372), bd(15, 364), bd(60, 338)], [[0, 1, 6, 5], [1, 2, 3, 6], [6, 3, 4, 5]], t=.04, out=o,
                  rivets=[bd(24, 328), bd(24, 356), bd(84, 322), bd(94, 346), bd(68, 362)], rr=.014)
            panel(b, [bd(92, 315), bd(112, 324), bd(131, 368), bd(126, 377), bd(100, 377), bd(76, 373), bd(108, 349)], [[0, 1, 2, 6], [6, 2, 3, 4, 5]], t=.04, out=o,
                  rivets=[bd(106, 330), bd(120, 368)])
            panel(b, [bd(15, 369), bd(71, 377), bd(99, 382), bd(88, 412), bd(44, 428), bd(15, 420), bd(60, 400)], [[0, 1, 6, 5], [1, 2, 3, 6], [6, 3, 4, 5]], t=.04, out=o,
                  rivets=[bd(24, 378), bd(90, 388), bd(24, 412)])
            panel(b, [bd(128, 382), bd(104, 383), bd(92, 415), bd(74, 424), bd(66, 452), bd(104, 455), bd(126, 404)], [[0, 1, 2, 6], [2, 3, 4, 5, 6]], t=.04, out=o,
                  rivets=[bd(112, 392), bd(98, 446)])
            louvre(b, [bd(104, 408, .002), bd(82, 423, .002), bd(101, 438, .002), bd(76, 440, .002)])
            eye_bolt(b, bd(40, 326), (0, .8, .6))
            # exhaust between shoulder blade and loin
            e0, e1 = X(50, 440, -.30), X(64, 462, -.62)
            with b.at(aim(e0, e1)):
                b.lathe([(.150, -.06), (.150, .06), (.128, .085), (.112, .09), (.112, .20)], segs=8, mat=IRON, bevel=.006)
                for i in range(8):
                    a = math.radians(45 * i + 22.5)
                    rivet(b, V((.132 * math.cos(a), .132 * math.sin(a), .078)), V((math.cos(a) * .4, math.sin(a) * .4, 1)).normalized(), .011)
            nozzle(b, aim(e1 - (e1 - e0).normalized() * .17, e1 + (e1 - e0)), .100, .24, body=DK, lip=GUN, segs=16)
            # shackle that holds the cape
            with b.at(aim(X(66, 300, -.25), X(70, 288, -.42))):
                b.lathe([(.060, -.05), (.072, 0), (.072, .03), (.055, .05), (.038, .05), (.032, .035), (0, .04)], segs=10, mat="brass", bevel=.003)
        both(b, half)
        # spine
        for i, (y, d, w) in enumerate(((316, .36, .15), (340, .42, .16), (364, .45, .165), (388, .455, .165), (412, .45, .16), (436, .42, .155), (459, .385, .15))):
            vertebra(b, X(0, y, -d), w)
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[X(w * math.sin(a), y, (f if math.cos(a) > 0 else r) * math.cos(a)) for a in [math.radians(q) for q in range(0, 360, 20)]]
                    for y, w, f, r in ((470, 84, .32, .26), (495, 79, .28, .25), (520, 82, .28, .26), (545, 86, .29, .27))], mat="rubber")
        # belly: three sliding lames over a rubber bellows, hinged to the hydraulic columns at the sides
        W = pl([(470, 90), (500, 83), (530, 88)])
        F = pl([(470, .345), (500, .310), (530, .320)])
        arc = lambda a, y, q: X(W(y) * math.sin(math.radians(a)) * (1 + q), y, F(y) * math.cos(math.radians(a)) ** .8 + q * .36)
        for i in range(5):
            y = 478 + i * 11
            b.loft([[X((W(y) + g) * .96 * math.sin(h), yy, (F(y) * .92 + g * K) * math.cos(h)) for h in [math.radians(x) for x in range(-90, 91, 30)]] for yy, g in ((y - 5, 0), (y, 4), (y + 5, 0))],
                   mat="rubber", closed=False, caps=(False, False), smooth=60)
        for i, (y0, y1) in enumerate(((484, 501), (499, 516), (514, 533))):
            q = .075 - .022 * i
            sheet(b, [[arc(a, y, q + (.012 if y == y1 else 0)) for a in (-64, -40, -15, 15, 40, 64)] for y in (y0, y1)], mat=GUN, t=.024, out=X(0, 500, 0),
                  rivets=[arc(a, (y0 + y1) / 2, q) for a in (-52, -27, 27, 52)], rr=.010)

        def waist(b, s):
            for d, r in ((.125, .046), (-.115, .046)):      # hydraulic columns with their eyes
                b.piston(X(80, 531, d), X(95, 468, d * .9), r=r, body=DK, rod=ST)
                b.cyl(X(74, 528, d), X(88, 528, d), .050, segs=10, mat=GUN, bevel=.003)
                b.cyl(X(88, 472, d * .9), X(104, 472, d * .9), .050, segs=10, mat=GUN, bevel=.003)
            sheet(b, [[X(92, 505, .11), X(99, 506, .04), X(99, 506, -.05), X(92, 505, -.11)], [X(93, 536, .13), X(103, 536, .05), X(103, 536, -.06), X(93, 536, -.13)]], mat=GUN, t=.030, out=X(40, 520, 0),
                  rivets=[X(120, 520, 0)], rr=.014)
            b.hose([X(52, 535, -.22), X(72, 505, -.28), X(56, 462, -.27)], .028, segs=6, ribs=.055, n=4)
            b.hose([X(66, 536, .20), X(90, 505, .21), X(78, 470, .24)], .020, segs=6, n=3)
        both(b, waist)
        for y, d, w in ((482, .345, .145), (504, .315, .145), (526, .31, .15)):
            vertebra(b, X(0, y, -d), w)
    pelvis(b)


def vertebra(b, p, w):
    """Spine block with a red crest, facing backwards."""
    with b.at(aim(p + V((0, -.06, 0)), p + V((0, 1, .10)), up=(0, 0, 1))):
        slab(b, [(-w * .50, -.030), (-w * .32, -.050), (w * .32, -.050), (w * .50, -.030), (w * .50, .030), (w * .30, .048), (-w * .30, .048), (-w * .50, .030)], .125, ch=.020, mat=IRON)
        with b.at(T(0, 0, .11)):
            slab(b, [(-w * .15, -.046), (w * .15, -.046), (w * .17, .020), (0, .050), (-w * .17, .020)], .050, ch=.016, mat=RED)


def guts(b):
    """What the torn breastplate shows: glowing channels, cables, bent ribs."""
    for y, dx, w in ((358, 34, .030), (390, 48, .040), (414, 30, .026)):     # small burst pipes, still hot
        c = cd(dx, y, -.13)
        b.cyl(c + V((-w * 2, .02, 0)), c + V((w * 2, .02, .01)), .030, segs=8, mat=DK, bevel=0)
        b.cyl(c + V((-w * .5, -.008, 0)), c + V((w * .5, -.008, .004)), .012, .006, segs=6, mat="heat", bevel=0)
    random.seed(4)
    for i in range(7):
        a = cd(14 + 9 * i, 345 + 9 * (i % 3), -.15)
        m = cd(18 + 8 * i, 385 + 6 * (i % 2), .00 + .03 * (i % 3))
        e = cd(24 + 7 * i, 420 + 7 * (i % 3), .03 * (i % 2) - .04)
        b.tube(bezier([a, m, e], 4), .011 + .004 * (i % 2), segs=5, mat="rubber" if i % 3 else "copper")
        if i % 2:
            b.cyl(e, e + (e - m).normalized() * .03, .007, .001, segs=5, mat="heat", bevel=0)
    for y in (348, 372, 396, 424):
        b.tube([cd(6, y, -.10), cd(36, y + 4, -.06), cd(70, y + 2, -.07)], .022, segs=5, mat=GUN, squash=.5)


def pelvis(b):
    with b.bone("pelvis"):
        with b.hidden():
            b.loft([[X(w * math.sin(a), y, (f if math.cos(a) > 0 else r) * math.cos(a)) for a in [math.radians(q) for q in range(0, 360, 20)]]
                    for y, w, f, r in ((526, 84, .27, .26), (548, 92, .31, .30), (575, 84, .32, .31), (600, 58, .28, .28), (632, 30, .18, .20), (650, 12, .07, .08))], mat="rubber")
        ov = [math.radians(q) for q in range(0, 360, 20)]
        b.loft([[X(.505 * k * math.sin(a) / K, y, .325 * k * math.cos(a)) for a in ov] for y, k in ((562, .86), (558, 1), (532, 1), (528, .86))], mat=DK, caps=(False, False))
        with b.at(T(*X(0, 545, -.315)) @ R("X", -90)):
            slab(b, [(-.15, -.07), (-.12, -.0975), (.12, -.0975), (.15, -.07), (.15, .07), (.12, .0975), (-.12, .0975), (-.15, .07)], .080, mat=GUN)
        # buckle: a Y of steel with the red keystone in its fork
        y_ = [(-46, 541), (-26, 541), (-15, 565), (15, 565), (26, 541), (46, 541), (49, 570), (28, 580), (19, 600), (-19, 600), (-28, 580), (-49, 570)]
        front(b, [(652 - a, c) for a, c in y_], .30, .43, mat=IRON, ch=.022)
        front(b, [(652 - a, c) for a, c in ((-11, 575), (11, 575), (11, 592), (-11, 592))], .41, .445, mat=GUN, ch=.008)
        front(b, [(652 - a, c) for a, c in ((-7.5, 578), (7.5, 578), (7.5, 589), (-7.5, 589))], .43, .452, mat=DK, ch=.005)
        front(b, [(652 - a, c) for a, c in ((-17, 527), (17, 527), (22.5, 539), (16, 560), (-16, 560), (-22.5, 539))], .27, .40, mat=RED, ch=.020)
        for a, c in ((-38, 549), (38, 549), (-38, 563), (38, 563), (-23, 572), (23, 572)):
            p = X(a, c, .43)
            rivet(b, p, V((0, -1, 0)), .012)
        for a, c in ((-12, 533), (12, 533), (-9, 553), (9, 553)):
            rivet(b, X(a, c, .40), V((0, -1, 0)), .010)

        def half(b, s):
            # belt: plates and links on one oval, so they all meet at the same gap
            rx, rz = .530, .350
            for a, w, h, n in ((33, .215, .195, 2), (57, .115, .150, 1), (82, .215, .195, 2), (109, .115, .150, 1), (134, .215, .195, 2), (154, .115, .150, 1)):
                t = math.radians(a)
                x, d = rx * math.sin(t), rz * math.cos(t)
                yaw = math.degrees(math.atan2(x / rx ** 2, d / rz ** 2))
                with b.at(T(*X(x / K, 545, d)) @ R("Z", yaw) @ R("X", 90) @ T(0, 0, -.035)):
                    slab(b, [(-w / 2, -h * .36), (-w * .40, -h / 2), (w * .40, -h / 2), (w / 2, -h * .36), (w / 2, h * .36), (w * .40, h / 2), (-w * .40, h / 2), (-w / 2, h * .36)],
                         .080 if n == 2 else .055, mat=GUN)
                    for q in ((-1, 1) if n == 2 else (0,)):
                        rivet(b, V((q * w * .33, 0, .080 if n == 2 else .055)), V((0, 0, 1)), .015)
            # hip guard: long bent slab that hangs outside the hip joint
            g = [[Lp(545, 569, .22), Lp(521, 568, .17), Lp(519, 569, .02), Lp(520, 569, -.13)], [Lp(538, 584, .24), Lp(510, 582, .18), Lp(506, 583, .02), Lp(508, 583, -.14)],
                 [Lp(521, 614, .237), Lp(497, 610, .18), Lp(492, 611, .02), Lp(495, 611, -.14)], [Lp(526, 606, .215), Lp(502, 602, .165), Lp(498, 603, .02), Lp(501, 603, -.125)],
                 [Lp(513, 632, .215), Lp(489, 630, .160), Lp(484, 631, .02), Lp(487, 630, -.125)], [Lp(503, 650, .18), Lp(487, 653, .14), Lp(483, 656, .02), Lp(486, 654, -.105)]]
            c = X(90, 620, 0)
            sheet(b, g[:3], mat=GUN, t=.040, out=c, rivets=[Lp(527, 578, .5), Lp(517, 602, .5), Lp(400, 583, .09), Lp(400, 604, .09), Lp(400, 583, -.07), Lp(400, 604, -.07)], rr=.014)
            sheet(b, g[3:], mat=GUN, t=.035, out=c, rivets=[Lp(504, 634, .5), Lp(400, 634, .09), Lp(400, 634, -.07)], rr=.014)
            b.cyl(X(100, 575, 0), X(133, 576, .02), .045, segs=10, mat=GUN)
            b.cyl(X(104, 590, .05), X(140, 590, .05), .028, segs=8, mat=ST)
            # rear skirt plate
            panel(b, [X(18, 566, -.36), X(70, 562, -.34), X(86, 590, -.33), X(70, 640, -.37), X(38, 664, -.36), X(22, 620, -.39), X(52, 606, -.42)],
                  [[0, 1, 6, 5], [1, 2, 3, 6], [6, 3, 4, 5]], t=.035, out=X(50, 600, 0), rivets=[X(60, 572, -.4), X(74, 590, -.4), X(44, 648, -.4)])
        both(b, half)
        # socket of the tail
        d = (TP[1] - TP[0]).normalized()
        with b.at(aim(TP[0] - d * .16, TP[0] + d)):
            b.lathe([(.20, -.04), (.255, .02), (.255, .09), (.225, .12), (.19, .12), (.185, .17)], segs=12, mat=IRON, bevel=.008)
    tabard(b)


def tabard(b):
    """War cloth in front of the hips: dark field, red border, arrow point."""
    ys = [566, 590, 620, 650, 680, 710, 740, 770, 797, 812, 823, 829, 845, 861, 884]
    wo = pl([(566, 49), (700, 50), (797, 50), (823, 28), (829, 27), (884, .3)])
    wi = pl([(566, 40), (790, 40.5), (823, 17.5), (832, 14.5), (861, .2), (884, .1)])

    def d(x, y):
        t = (y - 566) / 318
        return .335 + .10 * t ** .6 - .020 * (abs(x) / 50) ** 2 + .030 * t * math.sin(x * .12 + 1.0 + y * .006) + .018 * math.sin(y * .03) * t
    red, dark = ([], []), ([], [])
    for y in ys:
        a, c = wo(y), wi(y)
        xs = [-a, -c, -c * .6, -c * .2, c * .2, c * .6, c, a]
        for j, x in enumerate(xs):
            red[0].append((j, y, x))
    rows = [[X(x, y, d(x, y) + (0 if j in (0, 1, 6, 7) else -.010)) for j, yy, x in red[0] if yy == y] for y in ys]
    n = len(ys)
    for cols, mat, dd, t in (((0, 1), CLOTH, .004, .014), ((6, 7), CLOTH, .004, .014), ((1, 2, 3, 4, 5, 6), LINING, 0, .008)):
        pts, fs = [], []
        m = n if mat == CLOTH else n - 1
        for r in range(m):
            for c in cols:
                pts.append(rows[r][c] + V((0, -dd, 0)))
        w = len(cols)
        fs = [[r * w + c, (r + 1) * w + c, (r + 1) * w + c + 1, r * w + c + 1] for r in range(m - 1) for c in range(w - 1)]
        k = len(pts)
        back = [p + V((0, t, 0)) for p in pts]
        fb = [[i + k for i in reversed(f)] for f in fs]
        rim = [r * w for r in range(m)] + [(m - 1) * w + c for c in range(1, w)] + [r * w + w - 1 for r in range(m - 2, -1, -1)] + list(range(w - 2, 0, -1))
        side = [[rim[i], rim[i] + k, rim[(i + 1) % len(rim)] + k, rim[(i + 1) % len(rim)]] for i in range(len(rim))]
        with b.bone("tabard_1"):
            b.add(pts + back, fs + [f for f in side] + fb, mat, bevel=.003 if mat == CLOTH else 0, angle=50, smooth=50)


# ------------------------------------------------------------------ arms (character's left = viewer's right)
def shoulder(b):
    c = SHOULDER
    with b.bone("shoulder.L"):
        # bearing disc, its axle runs front to back
        for s in (1, -1):
            with b.at(T(*c) @ R("X", 90 * s)):
                b.lathe([(.128, 0), (.128, .265), (.116, .290), (.092, .290), (.084, .272), (.074, .272), (.066, .290), (.020, .290), (.014, .300), (0, .302)], segs=24, mat=GUN,
                        mats=[DK, IRON, GUN, GUN, DK, GUN, IRON, IRON, GUN], bevel=.0025, caps=(False, False))
        # pauldron, one shell over front, top and rear
        f = [Rp(787, 281, .20), Rp(842, 283, .20), Rp(842, 290, .255), Rp(787, 289, .255), Rp(796, 310, .285), Rp(826, 313, .290), Rp(836, 324, .295), Rp(834, 357, .295),
             Rp(876, 363, .275), Rp(884, 324, .245), Rp(899, 368, .165), Rp(894, 384, .145), Rp(884, 397, .190)]
        g = [V((p.x, -p.y * .96, p.z)) for p in f]
        k = len(f)
        sidef = [[0, 1, 2, 3], [3, 2, 5, 4], [5, 2, 9, 8, 7, 6], [9, 10, 11, 12, 8], [1, 9, 2]]
        fs = sidef + [[i + k for i in q] for q in sidef] + [[0, 1, 1 + k, k], [1, 9, 9 + k, 1 + k], [9, 10, 10 + k, 9 + k], [10, 11, 11 + k, 10 + k]]
        riv = [Rp(799, 299, .4), Rp(834, 293, .4), Rp(844, 348, .4), Rp(873, 328, .4), Rp(875, 352, .4)]
        panel(b, f + g, fs, t=.045, out=c + V((.05, 0, -.05)), rivets=riv + [V((p.x, -p.y, p.z)) for p in riv], rr=.015)
        for d in (.13, -.13):
            eye_bolt(b, Rp(824, 282, d), (.05, 0, 1))
        # steel cheek on the outside
        p, q = Rp(889, 330, 0), Rp(900, 364, 0)
        u = (q - p).normalized()
        nrm = V((-u.z, 0, u.x))
        if nrm.x < 0:
            nrm = -nrm
        with b.at(aim((p + q) / 2 + nrm * .002, (p + q) / 2 + nrm, up=-u)):
            slab(b, [(-.095, -.075), (-.07, -.092), (.07, -.092), (.095, -.075), (.095, .06), (.06, .088), (-.06, .088), (-.095, .06)], .045, ch=.020, mat=IRON)
        b.cyl(c + V((.02, 0, .0)), c + V((.16, 0, .06)), .14, segs=14, mat=DK, bevel=0)
        # second, darker plate edge that looks out under the top
        front(b, [(789, 272), (838, 276), (846, 284), (789, 284)], -.16, .17, side=Rp, mat=RED, ch=.014)


def arm(b):
    shoulder(b)
    with b.bone("upper_arm.L"):
        d = (ELBOW - SHOULDER).normalized()
        b.cyl(SHOULDER - d * .02, ELBOW - d * .10, .120, .098, segs=14, mat=DK, bevel=0)
        front(b, [(817, 362), (850, 360), (855, 378), (846, 390), (824, 393), (818, 380)], .05, .225, side=Rp, mat=IRON, ch=.020)
        front(b, [(858, 366), (874, 366), (880, 388), (864, 392)], .02, .185, side=Rp, mat=GUN, ch=.016)
        front(b, [(800, 372), (814, 366), (818, 392), (804, 398)], .00, .17, side=Rp, mat=GUN, ch=.016)
        rows = [[None, Rp(820, 398, .10), Rp(856, 386, .10), None],
                [Rp(800, 420, .03), Rp(817, 408, .195), Rp(857, 394, .195), Rp(869, 391, .09)],
                [Rp(801, 441, .03), Rp(833, 463, .215), Rp(869, 450, .215), Rp(885, 444, .09)],
                [Rp(823, 481, .04), Rp(835, 479, .165), Rp(877, 468, .160), Rp(884, 469, .09)]]
        riv = [Rp(826, 413, .3), Rp(849, 405, .3), Rp(839, 451, .3), Rp(863, 443, .3)]
        panel_u(b, rows, riv, c=Rp(842, 430, 0))
        back = [[V((p.x, -p.y * .95, p.z)) if p else None for p in r] for r in rows]
        panel_u(b, back, [V((p.x, -p.y, p.z)) for p in riv], c=Rp(842, 430, 0))
        # outer plate, a little lower than the front and rear shells
        sheet(b, [[Rp(866, 388, .11), Rp(882, 397, .07), Rp(882, 397, -.07), Rp(866, 388, -.11)], [Rp(876, 418, .135), Rp(890, 426, .08), Rp(890, 426, -.08), Rp(876, 418, -.135)],
                  [Rp(884, 434, .125), Rp(893, 438, .07), Rp(893, 438, -.07), Rp(884, 434, -.125)], [Rp(886, 458, .09), Rp(891, 462, .05), Rp(891, 462, -.05), Rp(886, 458, -.09)]],
              t=.035, out=Rp(842, 430, 0))
        latch(b, Rp(870, 404, .125), Rp(877, 424, .140), (1, -1, 0))
        b.hose([Rp(872, 452, -.15), Rp(888, 470, -.235), Rp(892, 496, -.245), Rp(884, 520, -.19)], .022, segs=6, ribs=.05, n=4)
        b.cyl(Rp(868, 446, -.13), Rp(876, 457, -.18), .036, segs=8, mat=GUN, bevel=.003)
        b.cyl(Rp(806, 424, 0), Rp(822, 470, -.01), .075, .070, segs=8, mat=DK, bevel=0)
        # elbow slab and fork
        front(b, [(846, 462), (874, 456), (880, 498), (851, 502)], .06, .165, side=Rp, mat=GUN, ch=.018)
        for s in (-1, 1):
            b.piston(Rp(850 + s * 14, 440, -.13), Rp(862 + s * 13, 486, -.11), r=.028)
    with b.bone("forearm.L"):
        ax = (WRIST - ELBOW).normalized()
        b.hub(T(*ELBOW) @ R("Y", 90 + 22), .118, .30, mat=DK, ring=GUN, bolts=0, segs=14)
        b.cyl(ELBOW, WRIST, .105, .090, segs=14, mat=DK, bevel=0)
        # faceted guards on both sides of the elbow
        front(b, [(893, 470), (903, 472), (913, 492), (915, 510), (900, 508), (892, 492)], -.10, .12, side=Rp, mat=IRON, ch=.024)
        front(b, [(830, 499), (839, 490), (848, 496), (849, 512), (836, 534), (827, 532), (825, 512)], -.10, .12, side=Rp, mat=IRON, ch=.024)
        rows = [[None, Rp(848, 500, .13), Rp(890, 486, .13), None],
                [Rp(826, 536, .05), Rp(846, 509, .250), Rp(893, 493, .250), Rp(906, 500, .10)],
                [Rp(827, 557, .05), Rp(874, 566, .285), Rp(914, 558, .285), Rp(934, 540, .10)],
                [Rp(857, 596, .08), Rp(867, 614, .195), Rp(936, 598, .200), Rp(943, 590, .12)]]
        riv = [Rp(857, 515, .4), Rp(888, 504, .4), Rp(879, 557, .4), Rp(907, 550, .4)]
        panel_u(b, rows, riv, c=Rp(884, 548, .02), rr=.016)
        back = [[V((p.x, -p.y * .84 + -.01, p.z)) if p else None for p in r] for r in rows]
        panel_u(b, back, [V((p.x, -p.y, p.z)) for p in riv], c=Rp(884, 548, .0), rr=.016)
        # outer plate with the stepped top
        sheet(b, [[Rp(902, 504, .14), Rp(911, 497, .10), Rp(911, 497, -.07), Rp(902, 504, -.11)], [Rp(924, 528, .165), Rp(934, 530, .11), Rp(934, 530, -.08), Rp(924, 528, -.14)],
                  [Rp(938, 566, .165), Rp(945, 576, .12), Rp(945, 576, -.06), Rp(938, 566, -.12)], [Rp(938, 590, .15), Rp(944, 598, .11), Rp(944, 598, -.02), Rp(938, 592, -.08)]],
              t=.035, out=Rp(880, 548, .02))
        latch(b, Rp(913, 520, .165), Rp(922, 540, .180), (1, -1, 0))
        latch(b, Rp(927, 560, .190), Rp(934, 578, .185), (1, -1, 0))
        front(b, [(880, 574), (922, 566), (928, 592), (884, 602)], .06, .190, side=Rp, mat=DK, ch=.018)
        front(b, [(876, 594), (926, 584), (932, 604), (880, 614)], .04, .215, side=Rp, mat=IRON, ch=.020)
        front(b, [(876, 594), (926, 584), (932, 604), (880, 614)], -.15, .00, side=Rp, mat=GUN, ch=.012)
        for s in (-1, 1):
            b.piston(Rp(884 + s * 20, 570, -.10), Rp(903 + s * 18, 606, -.05), r=.024)
    with b.bone("hand.L"):
        hand(b)


def panel_u(b, rows, rivets, c, rr=.014, **k):
    """Front (or rear) shell of a limb: U shape with two prongs, 4 rows by 4 columns (see `arm`)."""
    pts = [p for r in rows for p in r]
    idx = [i for i, p in enumerate(pts) if p is not None]
    m = {i: j for j, i in enumerate(idx)}
    fs = [[1, 5, 6, 2], [1, 4, 5], [2, 6, 7], [4, 8, 9, 5], [5, 9, 10, 6], [6, 10, 11, 7], [8, 12, 13, 9], [10, 14, 15, 11]]
    panel(b, [pts[i] for i in idx], [[m[i] for i in f] for f in fs], t=.038, out=c, rivets=rivets, rr=rr, **k)


def hand(b):
    b.cyl(WRIST, Rp(930, 640, .09), .095, .11, segs=12, mat=DK, bevel=0)
    # palm block
    with b.at(aim(Rp(926, 612, .09), Rp(938, 660, .12))):
        b.box((.30, .17, .235), mat=DK, bevel=.03, taper=(1.15, .9), center=False)
    # back of the hand
    rows = [[Rp(884, 612, .12), Rp(888, 606, .235), Rp(943, 601, .235), Rp(951, 606, .13)],
            [Rp(893, 642, .15), Rp(897, 648, .290), Rp(958, 645, .290), Rp(966, 638, .15)],
            [Rp(896, 654, .15), Rp(898, 656, .245), Rp(958, 653, .245), Rp(966, 648, .14)]]
    sheet(b, rows, t=.035, out=Rp(925, 625, .05), rivets=[Rp(903, 612, .4), Rp(937, 609, .4), Rp(908, 638, .4), Rp(948, 636, .4)], rr=.014)
    sheet(b, [[Rp(952, 612, .18), Rp(960, 618, .10), Rp(958, 618, -.02)], [Rp(965, 634, .20), Rp(972, 640, .11), Rp(970, 640, -.02)], [Rp(964, 646, .17), Rp(968, 650, .10), Rp(966, 650, .0)]],
          t=.03, out=Rp(925, 625, .05))
    # rear plate of the palm
    sheet(b, [[Rp(893, 614, .0), Rp(905, 612, -.045), Rp(935, 610, -.045), Rp(950, 612, .0)], [Rp(900, 650, .03), Rp(910, 654, -.02), Rp(950, 652, -.02), Rp(962, 648, .03)]],
          mat=IRON, t=.03, out=Rp(925, 630, .09))
    with b.bone("thumb_a.L"):
        b.cyl(Rp(890, 626, .07), Rp(872, 652, .10), .050, segs=10, mat=DK, bevel=0)
        front(b, [(858, 628), (866, 615), (882, 613), (891, 626), (890, 648), (876, 654), (857, 651)], -.02, .20, side=Rp, mat=IRON, ch=.030)
    with b.bone("thumb_b.L"):
        front(b, [(853, 660), (858, 653), (879, 655), (886, 664), (884, 682), (871, 694), (858, 686)], .00, .215, side=Rp, mat=IRON, ch=.028)
        b.cyl(Rp(870, 690, .11), Rp(868, 716, .09), .036, .004, segs=6, mat=ST)


# ------------------------------------------------------------------ claws (viewer's left half, character's left)
def claws(b, broken=False):
    random.seed(11)
    for i, st in enumerate(CLAWS):
        pa, pb, pc, pt = claw_bones(i)
        x = (st[0][0] + st[0][2]) / 2
        with b.bone(f"claw_{i + 1}_a.L"):
            b.cyl(pa + (pa - pb) * .8, pb + (pc - pb) * .5, .038, segs=8, mat=DK, bevel=0)
            with b.at(aim(pa + (pa - pb) * .2, pb)):
                b.box((.066, .075, .085), mat=GUN, bevel=.012, center=False, taper=(.92, .92))
        with b.bone(f"claw_{i + 1}_b.L"):
            # knuckle block: front face, two dark side cheeks
            bx = (pb.x + pc.x) / 2
            cx = 652 - bx / K
            w, yy, dd = 11, (-5, -1, 1, 0)[i], (-.015, .005, .010, 0)[i]
            front(b, [(cx - w, 672 + yy), (cx - w + 2, 670 + yy), (cx + w - 1, 671 + yy), (cx + w + 1, 674 + yy), (cx + w - 2, 698 + yy), (cx + w - 4, 700 + yy), (cx - w - 1, 698 + yy), (cx - w - 2, 696 + yy)],
                  .05, .255 + dd, mat=GUN)
            rivet(b, Lp(cx - 1, 686 + yy, .255 + dd), V((0, -1, 0)), .016)
            b.cyl(Lp(cx - w - 1, 684, .12), Lp(cx + w + 1, 684, .12), .030, segs=8, mat=DK, bevel=0)
        with b.bone(f"claw_{i + 1}_c.L"):
            cut = {1: 4, 2: 2}.get(i) if broken else None
            blade(b, st, cut, bend=(.16 if broken and i == 3 else 0))


def blade(b, st, cut=None, bend=0.0):
    """Curved claw: outer flat, front ridge, sharp inner edge, rear ridge. cut: snapped after that station."""
    fn = smooth_fn([(k, *q) for k, q in enumerate(st)])
    n = 17
    rings = []
    last = len(st) - 1
    for k in range(n):
        s = last * k / (n - 1)
        if cut is not None and s > cut:
            break
        xo, yo, xi, yi = fn(s)
        t = s / last
        d = CLAW_D((yo + yi) / 2) + bend * t ** 2
        h = .046 * (1 - t ** 1.6) + .0008
        a, c = Lp(xo, yo, d), Lp(xi, yi, d)
        if bend:
            a, c = a + V((bend * .8 * t ** 3, 0, 0)), c + V((bend * .8 * t ** 3, 0, 0))
        m, g = a.lerp(c, .40), a.lerp(c, .80)     # spine flat, ridge, hollow, ground bevel at the cutting edge
        rings.append([a + V((0, -h * .40, 0)), m + V((0, -h, 0)), g + V((0, -h * .42, 0)), c, g + V((0, h * .42, 0)), m + V((0, h, 0)), a + V((0, h * .40, 0))])
    if cut is not None:     # torn end
        e, p = rings[-1], rings[-2]
        d = e[1] - p[1]
        rings.append([e[0] + d * .9, e[1] + d * .5, e[2] + d * .1, e[3] - d * .15, e[4] + d * .2, e[5] + d * .45, e[6] + d * .8])
        mid = sum(rings[-1], V()) / 7 - d * .35
        rings.append([q.lerp(mid, .5) for q in rings[-1]])
    # tang inside the block
    f = rings[0]
    up = (rings[0][1] - rings[1][1]) * .7
    rings.insert(0, [p + up for p in f])
    skin(b, rings, mat=ST, bevel=.0022, angle=14, smooth=18)
    if cut is not None:
        q = sum(rings[-1], V()) / 7
        b.cyl(q - V((0, 0, -.01)), q - V((0, 0, .012)), .012, .004, segs=5, mat="heat", bevel=0)


# ------------------------------------------------------------------ legs (viewer's left half, character's left)
def leg(b):
    c = X(118, 680, 0)
    with b.bone("thigh.L"):
        with b.at(T(*HIP)):
            b.lathe([(0, -.20), (.10, -.175), (.175, -.10), (.20, 0), (.175, .10), (.10, .175), (0, .20)], segs=18, mat=GUN, caps=(False, False))
        b.cyl(HIP, KNEE, .150, .120, segs=14, mat=DK, bevel=0)
        # hip blocks above the plate
        front(b, [(553, 569), (585, 567), (589, 600), (584, 612), (552, 608), (548, 590)], .02, .245, mat=IRON, ch=.028)
        front(b, [(588, 582), (602, 584), (606, 616), (590, 618)], .00, .18, mat=GUN, ch=.020)
        rows = [[None, Lp(536, 600, .17), Lp(587, 606, .17), None],
                [Lp(506, 638, .09), Lp(532, 611, .285), Lp(581, 620, .285), Lp(603, 648, .07)],
                [Lp(492, 694, .12), Lp(511, 701, .325), Lp(565, 710, .325), Lp(594, 690, .09)],
                [Lp(487, 737, .11), Lp(503, 743, .210), Lp(569, 755, .200), Lp(583, 752, .11)]]
        riv = [Lp(538, 619, .5), Lp(573, 625, .5), Lp(521, 692, .5), Lp(558, 697, .5)]
        panel_u(b, rows, riv, c=c, rr=.018)
        back = [[V((p.x, -p.y * .92, p.z)) if p else None for p in r] for r in rows]
        panel_u(b, back, [V((p.x, -p.y, p.z)) for p in riv], c=c, rr=.018)
        front(b, [(541, 600), (580, 606), (578, 614), (539, 608)], .20, .292, mat=GUN)
        for q in ((546, 605), (574, 609)):
            rivet(b, Lp(*q, .292), V((0, -1, 0)), .010)
        # outer and inner side plates
        sheet(b, [[Lp(501, 640, .12), Lp(491, 652, .08), Lp(491, 652, -.08), Lp(501, 640, -.12)], [Lp(489, 676, .15), Lp(480, 688, .09), Lp(480, 688, -.09), Lp(489, 676, -.15)],
                  [Lp(487, 712, .15), Lp(479, 722, .09), Lp(479, 722, -.09), Lp(487, 712, -.15)], [Lp(491, 742, .10), Lp(487, 748, .06), Lp(487, 748, -.06), Lp(491, 742, -.10)]],
              t=.04, out=c)
        sheet(b, [[Lp(602, 660, .10), Lp(606, 664, .05), Lp(606, 664, -.05), Lp(602, 660, -.10)], [Lp(600, 704, .13), Lp(608, 710, .07), Lp(608, 710, -.07), Lp(600, 704, -.13)],
                  [Lp(590, 752, .11), Lp(594, 756, .05), Lp(594, 756, -.05), Lp(590, 752, -.11)]], t=.04, out=c)
        latch(b, Lp(494, 664, .135), Lp(491, 686, .145), (-1, -1, 0), .034)
        latch(b, Lp(490, 704, .145), Lp(489, 724, .135), (-1, -1, 0), .034)
        # slab between thigh and knee, pistons behind it
        front(b, [(517, 700), (560, 704), (553, 768), (546, 784), (509, 780), (509, 762)], .08, .215, mat=IRON, ch=.022)
        for q in ((517, 758), (547, 761)):
            rivet(b, Lp(*q, .215), V((0, -1, 0)), .012)
        front(b, [(562, 752), (576, 754), (582, 772), (572, 790), (560, 786)], -.05, .15, mat=GUN, ch=.020)
        front(b, [(488, 744), (502, 748), (502, 786), (488, 790), (482, 770)], -.05, .15, mat=GUN, ch=.020)
        for x in (512, 546):
            b.piston(Lp(x + 6, 720, -.16), Lp(x - 6, 812, -.14), r=.040, body=DK, rod=ST)
        b.hose([Lp(552, 712, -.18), Lp(566, 770, -.24), Lp(534, 846, -.20)], .032, segs=6, ribs=.06, n=4)
    with b.bone("shin.L"):
        knee(b)
        shin(b)
    foot(b)


def knee(b):
    c = X(138, 838, 0)
    b.hub(T(*KNEE) @ R("Y", 90 + 10), .165, .46, mat=DK, ring=GUN, bolts=0, segs=14)
    # knee box: notched top with a steel cap, four rivets, two prongs
    pts = [Lp(489, 774, .20), Lp(497, 775, .215), Lp(496, 804, .285), Lp(537, 809, .285), Lp(547, 778, .215), Lp(557, 783, .20),     # 0-5 top edge with notch
           Lp(486, 815, .310), Lp(543, 822, .310), Lp(478, 872, .325), Lp(533, 883, .325),                                         # 6-9 front facet
           Lp(464, 808, .10), Lp(457, 866, .10), Lp(572, 818, .10), Lp(563, 850, .11),                                             # 10-13 sides
           Lp(461, 893, .12), Lp(470, 896, .215), Lp(537, 908, .215), Lp(548, 896, .12)]                                            # 14-17 prongs
    fs = [[0, 1, 2, 6], [2, 3, 7, 6], [3, 4, 5, 7], [6, 7, 9, 8], [0, 6, 8, 11, 10], [5, 12, 13, 9, 7], [8, 15, 14, 11], [9, 13, 17, 16]]
    panel(b, pts, fs, t=.040, out=c, rivets=[Lp(492, 823, .5), Lp(532, 828, .5), Lp(486, 868, .5), Lp(524, 873, .5)], rr=.019)
    with b.at(T(0, -.215, 0) @ T(*Lp(521, 791, 0)) @ R("X", 90 - 14)):
        slab(b, [(-.112, -.072), (.084, -.086), (.112, .070), (-.116, .080)], .070, mat=GUN)
        for x, y in ((-.062, -.036), (.050, -.044)):
            rivet(b, V((x, y, .070)), V((0, 0, 1)), .013)
    # side shells
    for x0, x1, s in ((464, 453, 1), (575, 583, -1)):
        sheet(b, [[Lp(x0, 812, .11), Lp(x1 + 2 * s, 815, .06), Lp(x1 + 2 * s, 815, -.08), Lp(x0, 812, -.13)], [Lp(x0 - 4 * s, 846, .14), Lp(x1, 842, .08), Lp(x1, 842, -.09), Lp(x0 - 4 * s, 846, -.15)],
                  [Lp(x0 - 1 * s, 876, .11), Lp(x1 + 5 * s, 876, .06), Lp(x1 + 5 * s, 876, -.07), Lp(x0 - 1 * s, 876, -.12)]], t=.04, out=c)
    front(b, [(552, 866), (566, 862), (571, 880), (563, 898), (550, 896)], -.06, .13, mat=GUN, ch=.020)
    # rear of the knee
    sheet(b, [[Lp(480, 822, -.18), Lp(498, 818, -.235), Lp(540, 823, -.235), Lp(560, 830, -.18)], [Lp(474, 866, -.19), Lp(490, 876, -.25), Lp(534, 882, -.25), Lp(554, 874, -.19)]],
          mat=IRON, t=.04, out=c)


def shin(b):
    c = X(155, 970, -.02)
    b.cyl(KNEE, ANKLE, .135, .110, segs=14, mat=DK, bevel=0)
    front(b, [(486, 886), (529, 890), (518, 940), (514, 952), (481, 948), (480, 935)], .06, .215, mat=IRON, ch=.022)
    front(b, [(470, 1018), (502, 1022), (498, 1072), (492, 1086), (458, 1082), (461, 1060)], .04, .195, mat=IRON, ch=.022)
    # greave: two horns beside the notch, long front facet, prongs over the ankle
    pts = [Lp(459, 891, .155), Lp(468, 912, .225), Lp(476, 925, .245), Lp(478, 942, .275), Lp(516, 947, .275), Lp(527, 926, .245), Lp(540, 915, .215), Lp(552, 900, .155),   # 0-7
           Lp(471, 951, .305), Lp(518, 957, .305), Lp(461, 1022, .285), Lp(506, 1027, .285),                                                                             # 8-11
           Lp(447, 920, .05), Lp(434, 945, .03), Lp(439, 994, .05), Lp(563, 912, .05), Lp(566, 950, .03), Lp(545, 1000, .05),                                               # 12-17
           Lp(434, 1052, .09), Lp(442, 1059, .175), Lp(522, 1062, .175), Lp(535, 1054, .09), Lp(450, 950, .17), Lp(546, 952, .17)]                                          # 18-23
    fs = [[0, 1, 22, 13, 12], [1, 2, 3, 8, 22], [3, 4, 9, 8], [4, 5, 6, 23, 9], [6, 7, 15, 16, 23], [8, 9, 11, 10], [22, 8, 10, 14, 13], [9, 23, 16, 17, 11], [10, 19, 18, 14], [11, 17, 21, 20]]
    panel(b, pts, fs, t=.042, out=c, rivets=[Lp(478, 959, .5), Lp(509, 963, .5), Lp(469, 1015, .5), Lp(498, 1018, .5)], rr=.018)
    latch(b, Lp(437, 950, .035), Lp(438, 978, .045), (-1, -1, 0), .034)
    latch(b, Lp(438, 1012, .065), Lp(436, 1038, .085), (-1, -1, 0), .034)
    latch(b, Lp(563, 958, .040), Lp(553, 984, .050), (1, -1, 0), .034)
    # calf: outer, inner and rear shells
    for x0, x1, x2, s in ((440, 433, 437, 1), (562, 567, 541, -1)):
        sheet(b, [[Lp(x0 + 10 * s, 904, .06), Lp(x0 + 8 * s, 902, -.06), Lp(x0 + 18 * s, 906, -.17)], [Lp(x1, 948, .03), Lp(x1 - 1 * s, 948, -.09), Lp(x1 + 16 * s, 950, -.245)],
                  [Lp(x2, 1002, .03), Lp(x2, 1002, -.08), Lp(x2 + 12 * s, 1004, -.205)], [Lp(x2 + 1 * s, 1048, .05), Lp(x2 + 1 * s, 1050, -.06), Lp(x2 + 12 * s, 1046, -.15)]],
              t=.04, out=c)
    sheet(b, [[Lp(460, 908, -.19), Lp(500, 916, -.25), Lp(542, 910, -.19)], [Lp(450, 950, -.265), Lp(499, 952, -.33), Lp(549, 953, -.265)], [Lp(452, 1004, -.220), Lp(486, 1010, -.275), Lp(526, 1006, -.220)],
              [Lp(452, 1040, -.165), Lp(484, 1054, -.20), Lp(520, 1044, -.165)]], t=.04, out=c,
          rivets=[Lp(474, 934, -.4), Lp(526, 937, -.4), Lp(468, 1028, -.4), Lp(506, 1031, -.4)], rr=.016)
    b.piston(Lp(484, 1040, -.14), Lp(478, 1110, -.17), r=.040, body=DK, rod=ST)


def foot(b):
    c = X(176, 1150, .05)
    with b.bone("foot.L"):
        b.hub(T(*ANKLE) @ R("Y", 90), .100, .42, mat=GUN, ring=DK, bolts=0, segs=12)
        # ankle guards
        front(b, [(422, 1060), (433, 1038), (442, 1062), (444, 1100), (434, 1108), (422, 1086)], -.10, .11, mat=IRON, ch=.024)
        front(b, [(524, 1066), (534, 1056), (545, 1076), (544, 1094), (537, 1108), (524, 1102)], -.10, .11, mat=IRON, ch=.024)
        front(b, [(443, 1068), (458, 1060), (458, 1092), (438, 1096)], .00, .185, mat=GUN, ch=.020)
        front(b, [(500, 1068), (512, 1066), (526, 1092), (504, 1096)], .00, .185, mat=GUN, ch=.020)
        # sole and heel block
        sole = [(403, -.30), (424, -.40), (524, -.40), (545, -.30), (549, -.02), (545, .22), (403, .22), (399, -.02)]
        with b.at(T(0, 0, .0)):
            slab(b, [(Lp(x, 0, d).x, -d) for x, d in sole], .060, mat="rubber")
            slab(b, [(lerp(.8346, Lp(x, 0, d).x, .84), -d * .74) for x, d in sole], .24, mat=DK)
        # instep shell
        pts = [Lp(441, 1076, .150), Lp(504, 1076, .150), Lp(440, 1081, .225), Lp(505, 1081, .225), Lp(435, 1113, .395), Lp(500, 1114, .395),
               Lp(412, 1108, .13), Lp(405, 1139, .16), Lp(414, 1146, .315), Lp(531, 1109, .13), Lp(536, 1140, .16), Lp(521, 1146, .315), Lp(422, 1086, .05), Lp(524, 1086, .05)]
        fs = [[0, 1, 3, 2], [2, 3, 5, 4], [0, 2, 4, 6, 12], [4, 8, 7, 6], [1, 13, 9, 5, 3], [5, 9, 10, 11]]
        panel(b, pts, fs, t=.040, out=c, rivets=[Lp(448, 1086, .5), Lp(496, 1086, .5), Lp(444, 1108, .5), Lp(492, 1108, .5), Lp(415, 1132, .5), Lp(524, 1133, .5)], rr=.017)
        # heel: side wings and rear cup
        for x0, x1, s in ((410, 400, 1), (532, 548, -1)):
            sheet(b, [[Lp(x0 + 2 * s, 1108, .10), Lp(x0 + 3 * s, 1106, -.06), Lp(x0 + 12 * s, 1100, -.20)], [Lp(x1, 1140, .13), Lp(x1, 1140, -.08), Lp(x1 + 12 * s, 1138, -.28)]],
                  t=.035, out=c)
            front(b, [(x1 - 8 * s, 1146), (x1 + 2 * s, 1138), (x1 + 16 * s, 1142), (x1 + 16 * s, 1176), (x1 - 9 * s, 1176)], -.16, .20, mat=IRON, ch=.024)
        sheet(b, [[Lp(430, 1098, -.20), Lp(474, 1090, -.24), Lp(518, 1098, -.20)], [Lp(418, 1140, -.315), Lp(474, 1136, -.375), Lp(530, 1140, -.315)]], t=.035, out=c,
              rivets=[Lp(440, 1128, -.5), Lp(508, 1128, -.5)], rr=.016)
        with b.at(T(*X(178, 1176, -.24)) @ R("X", -90)):
            slab(b, [(-.20, .07), (.20, .07), (.20, -.10), (.15, -.15), (-.15, -.15), (-.20, -.10)], .17, ch=.028, mat=IRON)
    with b.bone("toe.L"):
        # steel toe cap: centre facet, two cheeks, foot band
        pts = [Lp(443, 1121, .335), Lp(495, 1122, .335), Lp(460, 1173, .625), Lp(478, 1173, .625), Lp(417, 1152, .230), Lp(523, 1152, .230), Lp(419, 1170, .400), Lp(521, 1170, .400),
               Lp(460, 1190, .640), Lp(478, 1190, .640), Lp(414, 1190, .410), Lp(526, 1190, .410), Lp(405, 1156, .18), Lp(535, 1156, .18), Lp(400, 1190, .18), Lp(540, 1190, .18)]
        fs = [[0, 1, 3, 2], [0, 2, 6, 4], [1, 5, 7, 3], [2, 3, 9, 8], [2, 8, 10, 6], [3, 7, 11, 9], [4, 6, 10, 14, 12], [5, 13, 15, 11, 7]]
        panel(b, pts, fs, t=.04, mat=IRON, out=X(176, 1180, .2),
              rivets=[Lp(484, 1131, .7), Lp(455, 1131, .7), Lp(425, 1160, .7), Lp(514, 1160, .7)], rr=.014)
        with b.at(T(0, 0, .0)):
            slab(b, [(Lp(x, 0, d).x, -d) for x, d in ((402, .20), (536, .20), (522, .40), (480, .61), (458, .61), (416, .40))], .05, ch=.010, mat=DK, foot=.01)
        b.cyl(Lp(410, 1158, .21), Lp(530, 1158, .21), .055, segs=10, mat=DK, bevel=0)


# ------------------------------------------------------------------ tail
def tail(b, broken=False):
    n = NSEG
    stop = 8 if broken else n
    for i in range(stop):
        a, c = TP[i], TP[i + 1]
        L = (c - a).length
        k = i // 2 + 1
        r = lerp(.215, .160, max(0, (i - 2) / (n - 3)) ** 1.1)
        r1 = lerp(.215, .160, max(0, (i - 1) / (n - 3)) ** 1.1)
        name = f"tail_{k}" if i % 2 == 0 else f"tail_{k}+tail_{min(k + 1, 8)}"
        prev = TP[i - 1] if i else a - (c - a)
        with b.bone(name), b.at(aim(a, c, up=(0, 0, 1))):
            # ball that turns in the socket of the segment before it
            q = r * .90
            b.lathe([(q * math.cos(math.radians(h)), q * math.sin(math.radians(h))) for h in (-62, -42, -24, -8, 8, 24)], segs=14, mat=DK, caps=(True, False), smooth=50)
            seg(b, L, r, r1, last=broken and i == stop - 1)
    if broken:
        stump(b, TP[stop - 1], TP[stop], "tail_4+tail_5")
        return
    with b.bone("tail_8"):
        spike(b)


def seg(b, L, r, r1, last=False):
    """One segment along +Z: riveted collar, then a faceted red sleeve that ends over the next neck."""
    N = 8
    g = [math.pi / N + 2 * math.pi * k / N for k in range(N)]
    ring = lambda q, z: [V((q * math.cos(a), q * math.sin(a), z)) for a in g]
    z0, z1 = r * .20, r * .20 + .095
    b.loft([ring(r * .84, z0 + .020), ring(r * 1.02, z0), ring(r * 1.18, z0), ring(r * 1.18, z1), ring(r * .95, z1)], mat=GUN, bevel=.0035,
           caps=(False, False), angle=14, smooth=18)
    for k in range(0, N, 2):
        a = 2 * math.pi * k / N + math.pi / 2
        q = r * 1.18 * math.cos(math.pi / N)
        rivet(b, V((q * math.cos(a), q * math.sin(a), (z0 + z1) / 2)), V((math.cos(a), math.sin(a), 0)), .014)
    e = L - r1 * .24
    out = [ring(r * .97, z1 - .01), ring(r * 1.02, lerp(z1, e, .30)), ring(lerp(r, r1, .7) * 1.02, lerp(z1, e, .70)), ring(r1 * 1.0, e), ring(r1 * .93, e), ring(r1 * .93, L * .70)]
    if last:            # torn sleeve
        rnd = random.Random(3)
        cut = [lerp(.45, .92, rnd.random()) for _ in range(N)]
        out = [out[0], out[1], [p.lerp(q, c) for p, q, c in zip(out[1], out[3], cut)], [p.lerp(q, c) * 1.0 - V((p.x, p.y, 0)) * .12 for p, q, c in zip(out[1], out[3], cut)],
               [V((p.x * .8, p.y * .8, L * .35)) for p in out[1]]]
    b.loft(out, mat=RED, mats=[RED] * (len(out) - 2) + [DK], bevel=.0035, caps=(False, False), angle=14, smooth=18)


def stump(b, a, c, bone):
    """Glowing throat and loose cables behind the torn segment."""
    d = (c - a).normalized()
    with b.bone(bone):
        with b.at(aim(a, c, up=(0, 0, 1))):
            L = (c - a).length
            b.lathe([(.145, L * .30), (.145, L * .44), (.10, L * .48), (0, L * .50)], segs=12, mat=DK, caps=(False, False))
            b.lathe([(.085, L * .47), (.060, L * .55), (0, L * .57)], segs=10, mat="heat", caps=(False, False))
            rnd = random.Random(9)
            for i in range(6):
                t = i * 1.05
                p = V((.09 * math.cos(t), .09 * math.sin(t), L * .45))
                q = V((.12 * math.cos(t + .4), .12 * math.sin(t + .4), L * (.9 + .25 * rnd.random())))
                e = q + V((.06 * math.cos(t), .06 * math.sin(t) - .05, .05 + .08 * rnd.random()))
                b.tube(bezier([p, q, e], 4), .014, segs=5, mat="rubber" if i % 2 else "copper")


def spike(b):
    """Scorpion sting: a dark socket and a faceted steel horn that bends down."""
    a = TP[NSEG]
    d = (a - TP[NSEG - 1]).normalized()
    with b.at(aim(a - d * .07, a + d, up=(0, 0, 1))):
        b.lathe([(.135, -.06), (.135, .05), (.165, .07), (.165, .15), (.12, .18)], segs=8, mat=IRON, bevel=.006)
    # stations: top ridge, upper flank, lower edge in picture pixels (viewer's right half)
    st = [((1054, 90), (1044, 120), (1016, 184), -.17, .135), ((1010, 84), (998, 122), (1001, 189), -.12, .190), ((975, 107), (962, 138), (962, 188), -.05, .165), ((937, 134), (925, 153), (936, 184), .02, .115),
          ((898, 178), (892, 187), (900, 205), .09, .060), ((861, 231), (861, 231), (861, 231), .16, .001)]
    rings = []
    for t, m, l, dd, h in st:
        p, q, r = Rp(*t, dd), Rp(*m, dd), Rp(*l, dd)
        g = q.lerp(r, .72)
        rings.append([p + V((0, -h * .22, 0)), q + V((0, -h, 0)), g + V((0, -h * .62, 0)), r, g + V((0, h * .62, 0)), q + V((0, h, 0)), p + V((0, h * .22, 0))])
    skin(b, rings, mat=ST, bevel=.005, angle=12, smooth=16)
    for x, y in ((1003, 150),):
        rivet(b, Rp(x, y, .035), V((-.2, -1, 0)).normalized(), .016)


# ------------------------------------------------------------------ cape
# hem control points: u, x, y (picture), depth, then the ray from the collar to it
RAYS = [
    (0.00, [(520, 300, -.33), (400, 352, -.38), (300, 468, -.36), (232, 560, -.32), (168, 618, -.28)]),
    (0.09, [(528, 282, -.33), (408, 322, -.37), (270, 440, -.33), (160, 560, -.26), (88, 626, -.22)]),
    (0.17, [(536, 268, -.33), (415, 290, -.38), (255, 410, -.37), (110, 550, -.29), (28, 686, -.27)]),
    (0.25, [(545, 258, -.34), (425, 262, -.42), (250, 380, -.47), (110, 500, -.42), (52, 592, -.38)]),
    (0.33, [(555, 250, -.34), (440, 242, -.47), (246, 362, -.56), (100, 452, -.56), (17, 552, -.50)]),
    (0.42, [(568, 246, -.35), (470, 226, -.52), (262, 348, -.68), (140, 428, -.72), (55, 476, -.68)]),
    (0.52, [(588, 250, -.37), (490, 262, -.60), (300, 400, -.86), (150, 500, -.93), (60, 600, -.92)]),
    (0.62, [(606, 258, -.38), (505, 310, -.68), (335, 460, -.97), (150, 610, -1.06), (22, 774, -1.04)]),
    (0.74, [(626, 266, -.40), (535, 360, -.74), (390, 540, -1.0), (230, 740, -1.10), (108, 900, -1.08)]),
    (0.85, [(648, 274, -.41), (575, 395, -.78), (450, 560, -1.0), (310, 710, -1.06), (212, 814, -1.02)]),
    (0.92, [(670, 276, -.41), (610, 410, -.80), (500, 570, -.96), (390, 680, -.96), (300, 756, -.92)]),
    (1.00, [(700, 274, -.40), (645, 420, -.80), (560, 540, -.88), (510, 610, -.82), (478, 655, -.76)])]


def cape(b):
    """Torn war cape that blows to the character's right; written mirrored, like the picture's left half."""
    random.seed(21)
    rays = [(u, [Lp(*(r[k] if k < 2 else (652 + far(-(652 - r[k][0]), *r[k][1:])[0], *far(0, *r[k][1:])[1:]))) for k in range(5)]) for u, r in RAYS]
    cols = [smooth_fn([(u, *r[k]) for u, r in rays]) for k in range(5)]
    vk = [0, .25, .55, .80, 1.0]

    def raw(u, v):
        fn = smooth_fn([(vk[k], *cols[k](u)) for k in range(5)])
        return V(fn(v)) if v <= 1 else V(fn(1)) + (V(fn(1)) - V(fn(.96))) * (v - 1) / .04

    def P(u, v, lift=0.0):
        e = .012
        n = (raw(min(1, u + e), v) - raw(max(0, u - e), v)).cross(raw(u, min(1, v + e)) - raw(u, max(0, v - e)))
        n = n.normalized() if n.length > 1e-9 else V((0, 0, 1))
        # folds run from the collar to the hem: tight ropes at the top, broad waves below
        q = math.sin(u * 52 + 1.2 * math.sin(v * 3))
        a = (abs(q) ** .6 * (1 if q > 0 else -1)) * .026 * max(0, 1 - v) ** .7
        f = math.sin(u * 31 + .8 + 1.5 * v)
        a += (1 - 2 * abs(f) ** .7) * .060 * v ** .6 + math.sin(u * 11 + 2.0 * v) * .035 * v
        return raw(u, v) + n * (a + lift)

    def torn(n, lo, hi, big):
        """Hem factors: two slow waves, noise, and a deep rip every few columns."""
        return [1 + big * (math.sin(i / n * 61) + .7 * math.sin(i / n * 103 + 1)) + random.uniform(lo, hi) - (.06 if i % 9 == 4 else 0) for i in range(n)]
    nu = 78
    tear = torn(nu, -.040, .030, .030)
    vs = [0, .06, .14, .24, .35, .47, .59, .70, .80, .88, .95, 1.0]
    with b.mirrored():
        with b.bone("cape_1"):
            us = linspace(0, 1, nu)
            cloth(b, [[P(u, v * lerp(1, tear[i], v ** 5)) for v in vs] for i, u in enumerate(us)], CLOTH)
            # a second, shorter layer of dark cloth on top: the shaded upper half of the picture
            nm = 46
            tear = torn(nm, -.10, .05, .05)
            us = linspace(.13, .86, nm)
            vs = [0, .2, .42, .64, .84, 1.0]
            cloth(b, [[P(u, v * (.40 + .13 * math.sin(3.1 * i / (nm - 1))) * lerp(1, tear[i], v ** 4), -.022 - .012 * math.sin(i * 1.3)) for v in vs]
                      for i, u in enumerate(us)], "cloth_dark")
        with b.bone("spine_upper"):
            bundle(b, [(18, 266, -.40), (70, 247, -.33), (130, 235, -.30), (190, 232, -.38), (250, 250, -.50), (312, 296, -.61), (372, 352, -.70)],
                   pl([(0, .7), (.2, 1.15), (.5, 1.1), (.75, .75), (1, .15)]), 3.6)
    # the free end is thrown over the left shoulder and hangs down behind it
    with b.bone("spine_upper"):
        over = [(18, 266, -.40), (66, 252, -.33), (122, 240, -.27), (176, 248, -.28), (212, 284, -.34), (222, 330, -.41)]
        bundle(b, over, pl([(0, .7), (.2, 1.1), (.5, 1.2), (.8, .9), (1, .25)]), -3.2)
        line = bezier([X(*q) for q in over], 6)
        nu = 27
        tear = torn(nu, -.10, .08, .07)
        low = smooth_fn([(0, *X(26, 372, -.53)), (.3, *X(70, 418, -.56)), (.6, *X(128, 432, -.55)), (.85, *X(186, 420, -.50)), (1, *X(214, 392, -.46))])
        cols = []
        for i in range(nu):
            u = i / (nu - 1)
            p = line[min(int(u * (len(line) - 1)), len(line) - 2)].lerp(line[min(int(u * (len(line) - 1)) + 1, len(line) - 1)], u * (len(line) - 1) % 1)
            e, col = V(low(u)), []
            for v in (0, .18, .38, .60, .82, 1.0):
                w = v * lerp(1, tear[i], v ** 4)
                q = p.lerp(e, w) + V((0, .11 * math.sin(math.pi * min(w, 1)) ** .8 + .035 * (1 - 2 * abs(math.sin(u * 15 + v)) ** .7) * (.3 + .7 * v), 0))
                col.append(q)
            cols.append(col)
        cloth(b, cols, LINING)


def cloth(b, grid, mat, t=.012):
    """Two-sided cloth from columns of points: mat outside, dark lining inside."""
    nu, nv = len(grid), len(grid[0])
    pts = [p for c in grid for p in c]
    faces = [[i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j] for i in range(nu - 1) for j in range(nv - 1)]
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in pts]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    bm.normal_update()
    nrm = [v.normal.copy() for v in bm.verts]
    bm.free()
    k = len(pts)
    fs = faces + [[i + k for i in reversed(f)] for f in faces]
    mats = [mat] * len(faces) + [LINING] * len(faces)
    rim = list(range(nv)) + [i * nv + nv - 1 for i in range(1, nu)] + [(nu - 1) * nv + j for j in range(nv - 2, -1, -1)] + [i * nv for i in range(nu - 2, 0, -1)]
    for a, c in zip(rim, rim[1:] + rim[:1]):
        fs.append([c, a, a + k, c + k])
        mats.append(mat)
    b.add(pts + [p - q * t for p, q in zip(pts, nrm)], fs, mats, smooth=70)


def bundle(b, path, size, twist, n=4):
    """Gathered cloth: n thick folds twisted around a path (picture offsets to the left, depth)."""
    line = bezier([X(*p) for p in path], 3)
    m = len(line) - 1
    for i in range(n):
        rings = []
        for j, p in enumerate(line):
            t = (line[min(j + 1, m)] - line[max(j - 1, 0)]).normalized()
            q = t.cross(V((0, 0, 1))).normalized()
            w = q.cross(t)
            v = j / m
            k = size(v)
            a = 2 * math.pi * i / n + twist * v
            c = p + (q * math.cos(a) * 1.15 + w * math.sin(a) * .8) * .066 * k
            r = .072 * k * (1 + .12 * math.sin(7 * v + i * 2))
            rings.append([c + (q * math.cos(h) * 1.1 + w * math.sin(h) * .9) * r * (1 + .10 * math.sin(3 * h + 5 * v)) for h in [2 * math.pi * x / 9 for x in range(9)]])
        skin(b, rings, mat="cloth_dark", smooth=80)


# ------------------------------------------------------------------ asset
def left(fn, **k):
    return lambda b: fn(b, **k)


def right(fn, **k):
    def go(b):
        orig = b.bone
        b.bone = lambda n: orig("+".join(q[:-2] + ".R" if q.endswith(".L") else q for q in n.split("+")))
        with b.mirrored():
            fn(b, **k)
        b.bone = orig
    return go


PARTS = {
    "torso": left(torso), "head": left(head), "horns": left(horns),
    "arm_l": left(arm), "arm_r": right(arm), "claws_l": left(claws), "claws_r": right(claws),
    "leg_l": left(leg), "leg_r": right(leg), "tail": left(tail), "cape": left(cape),
    "horns_broken": left(horns, broken=True), "torso_broken": left(torso, broken=True),
    "claws_r_broken": right(claws, broken=True), "tail_broken": left(tail, broken=True)}

ASSETS = {
    "crimson_claw": Asset(parts=PARTS, bones=skeleton(), budget=80000, size=(None, None, 5.5),
                          soft={"cape": [f"cape_{i}" for i in range(1, 6)], "tabard": [f"tabard_{i}" for i in range(1, 4)]}),
}
