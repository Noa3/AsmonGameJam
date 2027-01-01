"""Blue Rapier, the 4 m fencing automaton of Mission 3 (ENM-RAPIER, boss, seen in close-up).

Reference: art/mechs/enemy-elite-blue-rapier.png (only the figure). Dark blue lacquer with gold
borders, beak mask, jabot, laced vest, coat tails made of leaf-shaped plates, high-heeled boots.

Parts: torso, head, arm_l, arm_r, leg_l, leg_r, coat, rapier and head_broken, torso_broken,
coat_broken, rapier_broken. Every part lights up alone (instance parameter tell_color).

Bones: names of the player mechs, plus
  jaw                          lower half of the beak
  plume_up_L/R_1..2, plume_low_L/R_1..3      head feathers
  jabot_1, jabot_2             lace at the throat
  (jabot and coat chains have blended weights: cloth folds, tail plates flex like spring steel. All else is rigid.)
  index|middle|ring|pinky|thumb_1..3.L/R     fingers, the right hand rests closed on the grip
  coat_L_1..4, coat_R_1..4     big tails at the back left and right
  coat_C_1..4                  centre tail
  coat_side_L_1..3, coat_side_R_1..3         tails over the hip
  socket_weapon_R              grip: bone Y runs along the blade, bone Z to the knuckles
`blue_rapier_weapon.glb` is the same rapier alone, origin at the grip, tip along +Z (Blender).
"""
import math
import random

from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import (MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn,
                       wrap)
from lowpoly import sides, socket_matrix

LQ, NV, G, BR, DK, GN = "lacquer", "navy", "gold", "brass", "dark", "gun"

# ------------------------------------------------------------------ landmarks
SH = V((.405, .030, 3.085))             # shoulder joint
EL, WR = 2.490, 1.945                   # elbow and wrist height with the arm hanging
HIP = V((.165, .020, 2.100))
KN, AN = 1.195, .345
STANCE = .235
ARM, BEND = 35, 12
AM = T(*SH) @ R("Y", -ARM) @ T(*-SH)                                     # upper arm, authored hanging
FM = AM @ T(SH.x, SH.y, EL) @ R("X", -BEND) @ T(-SH.x, -SH.y, -EL)       # forearm
HM = FM @ T(SH.x, SH.y, WR)                                              # hand frame, origin at the wrist
LM = T(*HIP) @ R("Y", -math.degrees(math.atan2(STANCE - HIP.x, HIP.z - AN))) @ T(*-HIP)
FT = T(STANCE, HIP.y, 0) @ R("Z", 7)                                     # foot frame on the ground

NECK0, NECK1, CROWN = V((0, .045, 3.235)), V((0, -.005, 3.560)), 4.0


# ------------------------------------------------------------------ surfaces
TRUNK = [(2.02, .085, .100, .120), (2.12, .165, .150, .170), (2.24, .208, .172, .195), (2.36, .196, .158, .180),
         (2.46, .170, .137, .150), (2.56, .156, .129, .137), (2.68, .166, .140, .142), (2.82, .202, .174, .162),
         (2.96, .238, .202, .180), (3.08, .248, .196, .188), (3.18, .222, .158, .180), (3.25, .160, .118, .145),
         (3.30, .110, .088, .110)]
CY = .018
TR = body_surf([(z, z, x, f, k, 0, CY) for z, x, f, k in TRUNK], n=2.4)
_tr = smooth_fn([(z, x, f, k) for z, x, f, k in TRUNK])


def front(x, z, off=0.0):
    """Point on the front of the trunk at x, z, pushed out by off."""
    rx, rf, _ = _tr(z)
    k = max(0.0, 1 - min(1, abs(x) / (rx + off)) ** 2.4) ** (1 / 2.4)
    return V((x, CY - (rf + off) * k, z))


def rear(x, z, off=0.0):
    rx, _, rb = _tr(z)
    k = max(0.0, 1 - min(1, abs(x) / (rx + off)) ** 2.4) ** (1 / 2.4)
    return V((x, CY + (rb + off) * k, z))


SKULL = body_surf([(z, z, x, f, k, 0, -.010) for z, x, f, k in (
    (3.555, .080, .095, .100), (3.62, .116, .132, .145), (3.70, .139, .155, .178), (3.80, .149, .165, .192),
    (3.89, .135, .150, .180), (3.95, .097, .108, .135), (3.985, .046, .052, .064), (3.996, .010, .010, .012))], n=2.3)


def faces_out(verts, faces, ref):
    """Turn all faces when the first one looks against ref."""
    a, b, c = (V(verts[i]) for i in faces[0][:3])
    return faces if (b - a).cross(c - a).dot(ref) > 0 else [f[::-1] for f in faces]


# ------------------------------------------------------------------ ornaments
def sheet(P, u0=.5, v0=.5, rot=0.0, flip=False):
    """Plane on a patch: project(x, y) in metres around (u0, v0) -> (point, normal). y points up the patch."""
    e = .02
    a, b_ = max(u0 - e, 0), min(u0 + e, 1)
    lu = (P(b_, v0) - P(a, v0)).length / (b_ - a)
    a, b_ = max(v0 - e, 0), min(v0 + e, 1)
    lv = (P(u0, b_) - P(u0, a)).length / (b_ - a)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def f(x, y):
        x, y = x * c - y * s, x * s + y * c
        u, v = min(max(u0 + x / lu, .01), .99), min(max(v0 - y / lv, .01), .99)
        q = 4e-3
        du = P(min(u + q, 1), v) - P(max(u - q, 0), v)
        dv = P(u, min(v + q, 1)) - P(u, max(v - q, 0))
        n = dv.cross(du).normalized() * (-1 if flip else 1)
        return P(u, v), n
    return f


def ribbon(b, proj, pts, w, h=.0045, mat="filigree", ends=(.3, .3), lift=.0):
    """Roof-shaped wire along 2D points on a surface: four triangles per segment."""
    n = len(pts)
    vs = []
    for i, p in enumerate(pts):
        a, c = V((*pts[max(i - 1, 0)], 0)), V((*pts[min(i + 1, n - 1)], 0))
        d = (c - a).normalized()
        t = i / (n - 1)
        k = w * .5 * min(1, lerp(ends[0], 1, min(1, t * 4)), lerp(ends[1], 1, min(1, (1 - t) * 4)))
        for x, hh in ((-k, -.0015), (0, h), (k, -.0015)):
            q, nr = proj(p[0] - d.y * x, p[1] + d.x * x)
            vs.append(q + nr * (hh + lift))
    fs = []
    for i in range(n - 1):
        fs += [[3 * i, 3 * i + 3, 3 * i + 4, 3 * i + 1], [3 * i + 1, 3 * i + 4, 3 * i + 5, 3 * i + 2]]
    q, nr = proj(*pts[0])
    b.add(vs, faces_out(vs, fs, nr), mat, smooth=15)


def along(P, flip=False):
    """Projector in the patch parameters themselves: lines follow the outline of a leaf."""
    def f(x, y):
        u, v = min(max(x, .005), .995), min(max(y, .005), .995)
        q = 4e-3
        n = (P(u, min(v + q, 1)) - P(u, max(v - q, 0))).cross(P(min(u + q, 1), v) - P(max(u - q, 0), v)).normalized()
        return P(u, v), n * (-1 if flip else 1)
    return f


def inline(b, P, pts, w=.006, h=.003, mat="filigree", flip=False):
    """Gold wire through (u, v) points of a patch; constant width in metres."""
    f = along(P, flip)
    L = [f(*q) for q in pts]
    n = len(L)
    vs, fs = [], []
    for i, (p, nr) in enumerate(L):
        d = (L[min(i + 1, n - 1)][0] - L[max(i - 1, 0)][0]).normalized()
        s = nr.cross(d).normalized()
        k = w * .5 * (.35 if i in (0, n - 1) else 1)
        vs += [p - s * k - nr * .0015, p + nr * h, p + s * k - nr * .0015]
    for i in range(n - 1):
        fs += [[3 * i, 3 * i + 3, 3 * i + 4, 3 * i + 1], [3 * i + 1, 3 * i + 4, 3 * i + 5, 3 * i + 2]]
    b.add(vs, faces_out(vs, fs, L[0][1]), mat, smooth=15)


def smooth2(pts, n=3):
    return [(p.x, p.y) for p in bezier([(x, y, 0) for x, y in pts], n)]


def curl(x, y, r, a0, a1, shrink=.22, n=8):
    """Spiral around (x, y): radius r at angle a0 down to r * shrink at a1 (degrees)."""
    out = []
    for i in range(n + 1):
        t = i / n
        a, q = math.radians(lerp(a0, a1, t)), r * lerp(1, shrink, t)
        out.append((x + q * math.cos(a), y + q * math.sin(a)))
    return out


def _mx(paths):
    return [[(-x, y) for x, y in p] for p in paths]


_side = [smooth2([(0, -.36), (.09, -.22), (.22, -.14)], 2) + curl(.235, .005, .145, -95, 235, .18, 11),
         smooth2([(.01, -.05), (.05, .10), (.12, .20)], 2) + curl(.165, .285, .085, -120, 170, .2, 8),
         smooth2([(.07, -.24), (.17, -.33), (.28, -.34)], 2)]
FLOURISH = [[(0, -.50), (0, -.20), (0, .10), (0, .42)]] + _side + _mx(_side)         # height 1, centred
_tip = [smooth2([(0, -.46), (.10, -.24), (.24, -.12)], 2) + curl(.255, .045, .165, -95, 235, .18, 11), smooth2([(.03, -.10), (.07, .14), (0, .44)], 2)]
BUD = _tip + _mx(_tip)                                                                # small lily for the tails
VOLUTE = [smooth2([(-.52, -.16), (-.36, .02), (-.14, .13), (.10, .14)], 2) + curl(.19, -.03, .175, 105, -290, .16, 13),
          smooth2([(-.25, .09), (-.12, .24), (.10, .30), (.30, .26)], 2),
          smooth2([(-.37, .01), (-.30, -.12), (-.19, -.20)], 2) + curl(-.13, -.115, .085, 235, 500, .25, 7),
          smooth2([(.34, .10), (.44, .03), (.53, -.12)], 2)]                          # running scroll, width 1
CORNER = [smooth2([(-.45, .02), (-.20, .07), (.06, .06)], 2) + curl(.15, -.09, .155, 110, -270, .16, 12),
          smooth2([(.16, .06), (.36, .02), (.42, -.16), (.40, -.45)], 3), smooth2([(-.28, .055), (-.20, -.08), (-.08, -.16)], 2)]


def ornament(b, proj, paths, size, w=.0095, h=.0045, dots=(), mat="filigree"):
    for p in paths:
        ribbon(b, proj, [(x * size, y * size) for x, y in p], w, h, mat)
    for x, y, r in dots:
        q, n = proj(x * size, y * size)
        b.rivet(aim(q, q + n, up=(0, 0, 1)), r, mat, segs=6)


# ------------------------------------------------------------------ building blocks
def curve(pts, n=8):
    """Arc-length parameter curve: f(t) -> (point, tangent)."""
    L = bezier(pts, n)
    d = [0.0]
    for p, q in zip(L, L[1:]):
        d.append(d[-1] + (q - p).length)

    def at(t):
        s = min(max(t, 0), 1) * d[-1]
        i = 0
        while i < len(d) - 2 and d[i + 1] < s:
            i += 1
        k = (s - d[i]) / max(d[i + 1] - d[i], 1e-9)
        return L[i].lerp(L[i + 1], k)

    def f(t):
        e = .02
        return at(t), (at(t + e) - at(t - e)).normalized()
    return f


LEAF = smooth_fn([(0, .42), (.25, .80), (.48, 1.0), (.70, .84), (.87, .46), (1, .012)])
BLADE = smooth_fn([(0, .40), (.30, .86), (.55, 1.0), (.80, .62), (1, .03)])


def leaf(b, pts, out, w, form=LEAF, camber=.18, fold=.0, roll=0.0, t=.010, trim=.014, mat=LQ, tmat=G, back_mat=NV,
         nv=7, us=(0, .5, 1), bevel=.0018, cut=None, rise=None, sidestr="LR", lo=0.0, smooth=35, back=True):
    """Leaf-shaped plate along a curve. out: direction of its face (vector or function of v).

    camber bends the long edges back, fold makes a keel along the middle. cut(u) ends the leaf early
    (torn versions). Returns the patch P(u, v)."""
    C = curve(pts)
    O = out if callable(out) else (lambda v: V(out))

    def P(u, v):
        hi = cut(u) if cut else 1.0
        v = lerp(lo, hi, v)
        c, t_ = C(v)
        n = O(v)
        n = (n - t_ * n.dot(t_)).normalized()
        if roll:
            n = Matrix.Rotation(math.radians(roll), 3, t_) @ n
        s = n.cross(t_)
        x, q = 2 * u - 1, w * form(v)
        return c + s * (x * q) + n * (q * (fold * (1 - abs(x)) - camber * x * x))
    b.plate(P, us=list(us), vs=linspace(0, 1, nv), t=t, trim=trim, rise=trim * .30 if rise is None else rise, mat=mat, tmat=tmat,
            back_mat=back_mat, sides=sidestr, bevel=bevel, smooth=smooth, inlay=False, back=back)
    return P


def plate(b, P, **kw):
    """Armour plate without the engraved line of the shader: this figure has real gold lines instead."""
    kw.setdefault("inlay", False)
    if kw.get("trim") and kw.get("sides", "LRTB") == "LRTB" and kw.get("t", 0) < .03:
        kw["bevel"] = 0          # the whole rim is a rolled bead already
    return b.plate(P, **kw)


def tube(b, path, r, **kw):
    """Round wire: shaded smooth even with few sides."""
    b.tube(path, r, **kw)
    b.pieces[-1]["smooth"] = 80


def lug(b, x, y, z, r, h, w, mat=GN):
    """Forged fork arm in the YZ plane: round eye at (x, y, z), tapering up by h, w thick, with a pin."""
    o = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-75, 76, 25)] + [(-h * .55, r * .72), (-h, r * .58), (-h, -r * .58), (-h * .55, -r * .72)]
    with b.at(T(x - w / 2, y, z) @ R("Y", 90)):
        b.prism(o, w, mat=mat, bevel=.002)
    b.pieces[-1]["smooth"] = 40


def ring(b, m, prof, mat=G, segs=20, mats=None, arc=360, smooth=40):
    """Open band of revolution about local Z."""
    with b.at(m):
        b.lathe(prof, segs=segs, mat=mat, mats=mats, caps=(False, False), arc=arc, smooth=smooth)


def band(b, m, r, h, d=.008, mat=G, segs=16, r2=None):
    """Moulded metal ring around a limb: half-round with a flat rim on both sides."""
    r2 = r if r2 is None else r2
    f = lambda t: lerp(r, r2, t)
    ring(b, m, [(f(0) - d, -h / 2), (f(.1) + d * .6, -h * .42), (f(.32) + d * .25, -h * .18), (f(.5) + d, 0), (f(.68) + d * .25, h * .18),
                (f(.9) + d * .6, h * .42), (f(1) - d, h / 2)], mat, segs, smooth=30)


def gear(b, m, r, teeth=12, w=.014, mat=BR, boss=GN, spokes=0):
    """Clock wheel, +Z outwards. With spokes the disc is open."""
    o = []
    for i in range(teeth):
        for k, q in ((-.30, .86), (-.17, 1.0), (.17, 1.0), (.30, .86)):
            a = 2 * math.pi * (i + k) / teeth
            o.append((r * q * math.cos(a), r * q * math.sin(a)))
    with b.at(m):
        if spokes:
            n = len(o)
            inner = [(r * .62 * math.cos(math.atan2(y, x)), r * .62 * math.sin(math.atan2(y, x))) for x, y in o]
            rows = [[V((x, y, z)) for x, y in q] for q, z in ((o, 0), (o, w), (inner, w), (inner, 0))]
            b.loft(rows, mat=mat, caps=(False, False), smooth=25)
            for i in range(spokes):
                with b.at(R("Z", 360 / spokes * i), T(r * .36, 0, w * .5)):
                    b.box((r * .60, r * .11, w * .6), mat=mat, bevel=0)
        else:
            b.prism(o, w, mat=mat, bevel=0, back=False)
        b.lathe([(r * .24, 0), (r * .24, w * 1.5), (r * .13, w * 1.9)], segs=10, mat=boss, caps=(False, True))


def ragged(seed, n=12, lo=.12, hi=.36):
    """Irregular tear line [(x, depth), ...] for x 0..1."""
    rnd = random.Random(seed)
    xs = [0] + sorted(min(max((i + rnd.uniform(-.34, .34)) / (n - 1), .02), .98) for i in range(1, n - 1)) + [1]
    return [(x, lerp(lo, hi, rnd.uniform(.0, .45) if i % 2 else rnd.uniform(.45, 1))) for i, x in enumerate(xs)]


def tear(b, f, seed, n=24, r=.0032, hot=.34):
    """Raw metal along a tear f(0..1); only a few places still glow."""
    pts = [f(t) for t in linspace(.01, .99, n)]
    tube(b, pts, r, segs=4, mat="steel")
    rnd = random.Random(seed)
    i = 0
    while i < n - 4:
        if rnd.random() < hot:
            k = rnd.choice((2, 3, 4))
            tube(b, pts[i:i + k + 1], [r * .5] + [r * 1.35] * (k - 1) + [r * .5], segs=5, mat="heat")
            i += k
        i += 2


def liner(b, x, y, rows, mat=DK, segs=14):
    """Inside of an open tube around (x, y): rows (z, radius) from top to bottom, faces look inwards."""
    with b.at(T(x, y, 0)):
        b.lathe([(r, z) for z, r in rows], segs=segs, mat=mat, caps=(False, False), smooth=60)


def torus(b, R_, r, m, segs=6, n=28, mat=G):
    """Closed wire ring in the local XY plane."""
    with b.at(m):
        rings = []
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            rings.append([V(((R_ + r * math.cos(t)) * c, (R_ + r * math.cos(t)) * s, r * math.sin(t)))
                          for t in (2 * math.pi * k / segs for k in range(segs))])
        b.loft(rings[::-1], mat=mat, caps=(False, False), smooth=60)     # reversed: the skin faces outwards


def ball(b, p, r, mat=G, segs=8):
    with b.at(T(*p)):
        b.lathe([(0, -r), (r * .72, -r * .7), (r, 0), (r * .72, r * .7), (0, r)], segs=segs, mat=mat, caps=(False, False), smooth=60)


# ------------------------------------------------------------------ hands
def _dir(curl_, spread):
    c, s = math.radians(curl_), math.radians(spread)
    return V((-math.sin(c), math.sin(s) * math.cos(c), -math.cos(c) * math.cos(s)))


TILT = 28                                               # the blade drops towards the fingers by this angle
GRIP = V((-.050, 0, -.180))                             # grip centre in the hand frame (left hand)
GDIR = V((0, -math.cos(math.radians(TILT)), -math.sin(math.radians(TILT))))
GUP = V((0, -math.sin(math.radians(TILT)), math.cos(math.radians(TILT))))      # across the grip, to the wrist
KNUCKLE = {"index": V((.010, -.052, -.163)), "middle": V((.015, -.018, -.170)), "ring": V((.011, .016, -.164)),
           "pinky": V((.003, .048, -.149))}
LINKS = {"index": (.078, .054, .046), "middle": (.086, .060, .050), "ring": (.080, .056, .048), "pinky": (.062, .044, .040)}


def finger_points(closed):
    """Joints of all fingers in the hand frame of the left hand: three links each."""
    out = {}
    for f, k in KNUCKLE.items():
        if closed:
            cz = GRIP.z + k.y * math.tan(math.radians(TILT))
            pts = [k]
            for r, a in ((.056, -42), (.046, -122), (.041, -192)):
                t = math.radians(a)
                pts.append(V((GRIP.x + r * math.cos(t), k.y, cz + r * math.sin(t))))
        else:
            c, s = {"index": ((6, 16, 26), -9), "middle": ((16, 30, 42), -2), "ring": ((26, 42, 52), 4), "pinky": ((14, 30, 40), 15)}[f]
            pts = [k]
            for L, a in zip(LINKS[f], c):
                pts.append(pts[-1] + _dir(a, s) * L)
        out[f] = pts
    if closed:
        out["thumb"] = [V(p) for p in ((-.008, -.046, -.050), (-.036, -.084, -.104), (-.046, -.104, -.164), (-.050, -.130, -.206))]
    else:
        out["thumb"] = [V(p) for p in ((-.008, -.046, -.050), (-.034, -.092, -.100), (-.048, -.118, -.155), (-.054, -.128, -.200))]
    return out


def hand(b, s, closed):
    """Slim steel hand, left-hand frame: fingers down -Z, back of the hand +X, thumb -Y."""
    with b.bone(f"hand.{s}"):
        # wrist: ball and ferrule
        b.lathe([(.028, -.050), (.040, -.034), (.046, -.012), (.046, .010), (.038, .030)], segs=14, mat=GN, caps=(True, False))
        ring(b, T(0, 0, -.026), [(.040, -.010), (.050, -.006), (.050, .006), (.040, .010)], G, 14)
        # palm
        rows = []
        for z, hw, x0, x1, cy in ((-.044, .030, -.018, .022, 0), (-.085, .050, -.024, .027, -.002), (-.130, .064, -.022, .028, -.002),
                                  (-.158, .066, -.018, .025, -.003)):
            c = .012
            rows.append([V((x, y + cy, z)) for x, y in ((x1, -hw + c), (x1, hw - c), (x1 - c, hw), (x0 + c, hw), (x0, hw - c), (x0, -hw + c),
                                                        (x0 + c, -hw), (x1 - c, -hw))][::-1])
        b.loft(rows, mat=DK, smooth=30, bevel=.0015)
        # back plate with a raised middle
        P = net([[(.030, -.030, -.050), (.036, 0, -.046), (.030, .030, -.050)], [(.034, -.052, -.092), (.044, 0, -.090), (.034, .050, -.092)],
                 [(.032, -.064, -.136), (.043, 0, -.140), (.031, .060, -.132)], [(.024, -.060, -.158), (.034, -.010, -.176), (.022, .056, -.150)]])
        plate(b, P, us=[0, .5, 1], vs=[0, .33, .66, 1], t=.009, trim=.009, rise=.003, mat=LQ, bevel=.0016, smooth=20)
        ornament(b, sheet(P, .5, .45), BUD, .080, w=.0048, h=.0025)
    F = finger_points(closed)
    for f, pts in F.items():
        w0 = {"thumb": .032, "pinky": .025}.get(f, .029)
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            L = (q - p).length
            w = w0 * (1 - .13 * i)
            # local +X looks to the back of the hand, +Y across the finger
            back = V((1, 0, 0)) if f != "thumb" else V((.45, -.9, .2))
            m = aim(p, q, up=back)
            with b.bone(f"{f}_{i + 1}.{s}"), b.at(m):
                # knuckle
                with b.at(R("Y", 90)):
                    b.lathe([(w * .30, -w * .56), (w * .52, -w * .50), (w * .52, w * .50), (w * .30, w * .56)], segs=8, mat=GN, smooth=50)
                e = .62 if i < 2 else .30
                h = w * .46
                prof = [(.16, .80), (.30, 1.0), (.72, .92), (1.0 if i < 2 else .97, e)]
                rings = [[V((x * h * 1.02 * k, y * h * k + (0 if i < 2 or t < .9 else -h * .25), L * t)) for x, y in
                          ((-.55, -1), (.55, -1), (1, -.45), (1, .55), (.55, 1), (-.55, 1), (-1, .55), (-1, -.45))] for t, k in prof]
                b.loft(rings, mat=DK, smooth=50)
                # finger plate on the back
                if i < 2 or f == "thumb":
                    a0, a1 = L * .20, L * (.80 if i < 2 else .86)
                    o = [V((-w * .44, h * .72, a0)), V((-w * .34, h * 1.28, a0)), V((w * .34, h * 1.28, a0)), V((w * .44, h * .72, a0))]
                    o2 = [V((v.x * .86, v.y * .94, a1)) for v in o]
                    b.loft([o, [V((v.x * 1.04, v.y * 1.04, lerp(a0, a1, .5))) for v in o], o2], mat=LQ if i == 0 else GN, smooth=25, bevel=.0012)
                    if i == 0:
                        ring(b, T(0, 0, L * .17), [(w * .46, -.004), (w * .60, 0), (w * .46, .004)], G, 8)


# ------------------------------------------------------------------ bones
def coat_dir(a):
    t = math.radians(a)
    return V((math.sin(t), -math.cos(t), 0))


_flare = pl([(40, .14), (60, .28), (85, .50), (115, .84), (150, 1.08), (180, 1.16)])
_long = pl([(40, .66), (60, .68), (85, .78), (115, .92), (150, 1.02), (180, 1.05)])
_out = smooth_fn([(-.2, -.02), (0, 0), (.12, .090), (.30, .235), (.50, .345), (.75, .435), (1, .490), (1.15, .525)])
_down = smooth_fn([(-.2, -.10), (0, 0), (.12, .120), (.30, .350), (.50, .665), (.75, 1.065), (1, 1.450), (1.15, 1.690)])
BELT = 2.385


def tail(a, s, off=0.0):
    """Sheet the coat tails lie on: azimuth a (0 front, 90 left, 180 back), s = 0 belt .. 1 tips."""
    def p(a, s):
        return TR(a, BELT, .012) + coat_dir(a) * (_out(s) * _flare(abs(a))) - V((0, 0, _down(s) * _long(abs(a))))
    q = p(a, s)
    if off:
        ds = p(a, s + .01) - p(a, s - .01)
        da = p(a + 1, s) - p(a - 1, s)
        q = q + da.cross(ds).normalized() * -off
    return q


def tail_normal(a, s):
    return (tail(a, s, .01) - tail(a, s)).normalized()


PLUME_UP = [V(p) for p in ((.028, -.120, 3.950), (.036, -.020, 4.005), (.048, .110, 4.040), (.064, .250, 4.030), (.080, .370, 3.995),
                           (.096, .480, 4.010), (.112, .590, 4.085))]
PLUME_LOW = [V(p) for p in ((.074, -.085, 3.915), (.104, .030, 3.940), (.140, .170, 3.925), (.176, .320, 3.860), (.206, .440, 3.765),
                            (.232, .560, 3.705), (.256, .690, 3.715))]


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .4)), None, fwd),
        "pelvis": (V((0, CY, 2.20)), V((0, CY, 2.44)), "root", fwd),
        "spine_lower": (V((0, CY, 2.44)), V((0, CY, 2.74)), "pelvis", fwd),
        "spine_upper": (V((0, CY, 2.74)), NECK0, "spine_lower", fwd),
        "neck": (NECK0, NECK1, "spine_upper", fwd),
        "head": (NECK1, V((0, -.005, CROWN)), "neck", fwd),
        "jaw": (V((0, -.075, 3.700)), V((0, -.50, 3.590)), "head", up),
        "jabot_1": (V((0, -.130, 3.225)), V((0, -.215, 3.050)), "spine_upper", fwd),
        "jabot_2": (V((0, -.215, 3.050)), V((0, -.235, 2.840)), "jabot_1", fwd)}

    def chain(name, pts, parent, roll, n=None):
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            b[f"{name}_{i + 1}"] = (p, q, parent if i == 0 else f"{name}_{i}", roll)
    left = {
        "shoulder": (V((.12, .03, 3.12)), SH, "spine_upper", fwd),
        "upper_arm": (SH, AM @ V((SH.x, SH.y, EL)), "shoulder", fwd),
        "forearm": (AM @ V((SH.x, SH.y, EL)), HM @ V((0, 0, 0)), "upper_arm", fwd),
        "hand": (HM @ V((0, 0, 0)), HM @ V((0, 0, -.16)), "forearm", fwd),
        "thigh": (HIP, LM @ V((HIP.x, HIP.y, KN)), "pelvis", fwd),
        "shin": (LM @ V((HIP.x, HIP.y, KN)), V((STANCE, HIP.y, AN)), "thigh", fwd),
        "foot": (V((STANCE, HIP.y, AN)), FT @ V((0, -.245, .035)), "shin", up),
        "toe": (FT @ V((0, -.245, .035)), FT @ V((0, -.45, .020)), "foot", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
        M = m @ HM
        for f, pts in finger_points(s == "R").items():
            for i in range(3):
                b[f"{f}_{i + 1}.{s}"] = (M @ pts[i], M @ pts[i + 1], f"{f}_{i}.{s}" if i else f"hand.{s}", fwd)
        chain(f"plume_up_{s}", [m @ PLUME_UP[i] for i in (0, 3, 6)], "head", up)
        chain(f"plume_low_{s}", [m @ PLUME_LOW[i] for i in (0, 2, 4, 6)], "head", up)
        k = 1 if s == "L" else -1
        chain(f"coat_{s}", [tail(138 * k, x) for x in (0, .25, .50, .75, 1)], "pelvis", fwd)
        chain(f"coat_side_{s}", [tail(74 * k, x) for x in (0, .30, .62, .92)], "pelvis", fwd)
    chain("coat_C", [tail(180, x) for x in (0, .25, .50, .75, 1)], "pelvis", fwd)
    M = MIRROR @ HM
    g, d, u = M @ GRIP, M.to_3x3() @ GDIR, M.to_3x3() @ GUP
    b["socket_weapon_R"] = (g, g + d * .2, "hand.R", -u)
    return b


BONES = bone_table()
M_RAPIER = socket_matrix(BONES, "socket_weapon_R")


# ------------------------------------------------------------------ head
# left half of the mask in cross-section: ridge, middle, edge at v (0 crown .. 1 tip of the beak)
_mask = smooth_fn([(v, *r, *m, *e) for v, r, m, e in (
    (0, (0, -.050, 3.998), (.080, -.036, 3.972), (.149, .010, 3.870)),
    (.14, (0, -.152, 3.952), (.084, -.130, 3.926), (.159, -.060, 3.845)),
    (.28, (0, -.218, 3.886), (.066, -.196, 3.856), (.128, -.146, 3.818)),
    (.42, (0, -.272, 3.820), (.044, -.257, 3.796), (.074, -.224, 3.768)),
    (.56, (0, -.345, 3.764), (.029, -.334, 3.743), (.046, -.314, 3.713)),
    (.71, (0, -.428, 3.708), (.019, -.420, 3.690), (.029, -.404, 3.664)),
    (.86, (0, -.512, 3.643), (.011, -.506, 3.630), (.016, -.496, 3.612)),
    (1, (0, -.590, 3.566), (.003, -.587, 3.562), (.004, -.584, 3.557)))])


def mask(u, v):
    q = _mask(v)
    x = abs(2 * u - 1)
    r, m, e = V(q[0:3]), V(q[3:6]), V(q[6:9])
    p = r.lerp(m, x * 2) if x < .5 else m.lerp(e, x * 2 - 1)
    if x > .5 and v < .34:                      # the wings of the brow follow the round skull
        p = p + V((.72, -.12, .68)) * (.020 * math.sin(math.pi * (x * 2 - 1)) * (1 - v / .34))
    return V((p.x if u >= .5 else -p.x, p.y, p.z))


def head(b, broken=False):
    K = SKULL
    # ---- neck: open clockwork spine with tendons
    with b.bone("neck"):
        ax = NECK1 - NECK0
        m = aim(NECK0, NECK1)
        L = ax.length
        with b.at(m):
            b.lathe([(.060, -.02), (.052, .04), (.046, L * .5), (.050, L * .8), (.064, L + .02)], segs=16, mat=DK)
            for i in range(6):
                z = .055 + i * .040
                ring(b, T(0, 0, z), [(.046, -.013), (.060, -.007), (.060, .007), (.046, .013)], GN if i % 2 else DK, 14)
                with b.at(T(0, -.062, z)):       # vertebra at the nape
                    b.box((.030, .036, .024), mat=BR if i % 2 == 0 else GN, bevel=.005, taper=(.8, .8))
            for k in range(8):                   # tendons
                a = math.radians(22.5 + 45 * k)
                c, s = math.cos(a), math.sin(a)
                tube(b, [V((.070 * c, .070 * s, .0)), V((.061 * c, .061 * s, L * .30)), V((.060 * c, .060 * s, L * .65)), V((.074 * c, .074 * s, L + .01))],
                       .0095, segs=6, mat=GN if k % 2 else DK)
                for z, r0 in ((L * .22, .063), (L * .72, .062)):
                    if k % 2:
                        with b.at(T(r0 * c, r0 * s, z)):
                            b.lathe([(.011, -.014), (.0145, -.010), (.0145, .010), (.011, .014)], segs=7, mat=G, caps=(False, False))
            band(b, T(0, 0, L * .97), .070, .030, .007, G, 18)
    with b.bone("head"):
        with b.hidden():
            b.loft([[K(a, s, -.022) for a in range(0, 360, 20)] for s in (3.56, 3.64, 3.74, 3.84, 3.92, 3.97)], mat=DK)
        # skull shell with a low trim that climbs from the ear to the nape
        plate(b, wrap(K, ((84, 42), (276, 318)), 3.990, [(0, 3.872), (.085, 3.842), (.10, 3.690), (.24, 3.655), (.38, 3.690), (.5, 3.715), (.62, 3.690), (.76, 3.655), (.90, 3.690), (.915, 3.842), (1, 3.872)], .004),
              us=[0, .085, .10, .17, .24, .31, .38, .44, .5, .56, .62, .69, .76, .83, .90, .915, 1], vs=[0, .12, .28, .5, .75, 1], t=.014, trim=.012, sides="B", mat=LQ, bevel=0, back=False)
        # nape guard: flares out to a point, gold edge
        NG = body_surf([(0, 3.830, .153, .15, .196, 0, -.010), (.5, 3.735, .152, .15, .206, 0, -.010), (1, 3.640, .150, .15, .236, 0, -.010)], n=2.3)
        plate(b, wrap(NG, (122, 238), [(0, .42), (.25, .22), (.5, .02), (.75, .22), (1, .42)], [(0, .78), (.25, .74), (.5, 1.0), (.75, .74), (1, .78)], .010),
                us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .5, 1], t=.012, trim=.012, mat=LQ, bevel=.0015, smooth=24)
        for s in sides(b):
            hurt = broken and s == "L"
            # side panel: from behind the eye over the jaw hinge to the chin
            P = wrap(K, (34, 128), [(0, 3.735), (.22, 3.800), (.45, 3.852), (1, 3.800)], [(0, 3.595), (.16, 3.575), (.42, 3.600), (.72, 3.650), (1, 3.702)], .013)
            plate(b, P, us=[0, .11, .22, .34, .45, .6, .8, 1], vs=[0, .33, .66, 1], t=.012, trim=.012, sides="TBL", mat=LQ, bevel=.0015, back=False)
            ornament(b, sheet(P, .40, .70, 24), VOLUTE, .105, w=.006, h=.003)
            # ear hub: a clock wheel under a gold bezel
            e = K(88, 3.772, .012)
            with b.at(aim(e, e + V((1, .05, .10)))):
                b.lathe([(.040, -.012), (.046, 0), (.046, .010), (.038, .016), (.033, .010), (.033, .004)], segs=18, mat=G, caps=(False, False))
                b.lathe([(.034, .004), (0, .005)], segs=14, mat=DK, caps=(False, False))
                gear(b, T(0, 0, .004), .029, 9, .006)
            # jaw trim: a gold moulding along the lower edge, from the chin to the nape
            line = [K(a, z, .018) for a, z in ((30, 3.590), (48, 3.572), (72, 3.592), (100, 3.642), (126, 3.700))]
            tube(b, bezier(line, 3), .0075, segs=6, mat=G)
            # eye: dark socket, glowing almond, gold rim
            plate(b, wrap(K, (9, 72), [(0, 3.800), (.5, 3.850), (1, 3.850)], [(0, 3.735), (.5, 3.728), (1, 3.765)], -.010), us=6, vs=3, t=.005, mat="rubber", bevel=0,
                    back=False)
            top, bot = [(0, 3.760), (.18, 3.788), (.45, 3.815), (.75, 3.826), (1, 3.806)], [(0, 3.750), (.25, 3.737), (.55, 3.743), (.82, 3.768), (1, 3.802)]
            E_ = wrap(K, (21, 63), top, bot, lambda u, v: .000 + .014 * math.sin(math.pi * u) * math.sin(math.pi * v))
            if not hurt:
                plate(b, E_, us=8, vs=4, t=.004, mat="crystal_amber", bevel=0, back=False, smooth=60)
                core = lambda u, v: E_(.16 + .58 * u, .5 + (v - .5) * .56 * math.sin(math.pi * min(.985, max(.015, u))) ** .8) + (E_(.45, .5) - V((0, -.01, E_(.45, .5).z))).normalized() * .0022
                plate(b, core, us=12, vs=4, t=.002, mat="glow_gold", bevel=0, back=False, smooth=60)
            rim = [E_(u, 0) for u in linspace(0, 1, 8)] + [E_(u, 1) for u in linspace(1, 0, 8)[1:]]
            tube(b, [p + (p - V((0, 0, p.z))).normalized() * .004 for p in rim], .0055, segs=5, mat=G)
            # cheek plate below the eye
            Q = wrap(K, (12, 74), [(0, 3.735), (.3, 3.722), (.6, 3.730), (1, 3.786)], [(0, 3.694), (.35, 3.676), (.72, 3.692), (1, 3.748)], .016)
            plate(b, Q, us=[0, .3, .6, .8, 1], vs=[0, .5, 1], t=.010, trim=.008, mat=GN, bevel=.0016, smooth=25, back=False)
            # the fang: a pointed plate under the cheek
            f0 = net([[(.050, -.205, 3.705), (.088, -.182, 3.694), (.122, -.138, 3.690)], [(.062, -.208, 3.655), (.088, -.190, 3.644), (.110, -.160, 3.642)],
                      [(.080, -.202, 3.598), (.083, -.202, 3.584), (.086, -.198, 3.598)]])
            plate(b, f0, us=[0, .5, 1], vs=[0, .25, .5, .75, 1], t=.010, trim=.009, sides="LRT", mat=GN, bevel=.0016, smooth=20)
            b.rivet(aim(V((.090, -.186, 3.672)), V((.125, -.240, 3.675))), .0085, G, segs=8)
            b.cyl((.060, -.120, 3.665), (.086, -.178, 3.668), .012, segs=7, mat=GN, bevel=0)
            # lore: closes the cheek between brow, eye and beak
            if not hurt:
                top_ = [mask(1, v) + V((-.007, .004, -.002)) for v in (.37, .46, .54, .63)]
                low_ = [V(q) for q in ((.088, -.186, 3.720), (.068, -.226, 3.710), (.052, -.274, 3.699), (.036, -.338, 3.682))]
                plate(b, net([top_[::-1], [p_.lerp(q_, .5) + V((.002, 0, 0)) for p_, q_ in zip(top_, low_)][::-1], low_[::-1]]), us=[0, .3333, .6667, 1], vs=3, t=.006, mat=DK, bevel=0, smooth=60)
        # ---- brow mask and upper beak
        vs = [0, .07, .14, .21, .28, .35, .42, .49, .56, .635, .71, .785, .86, .93, 1]
        if not broken:
            plate(b, mask, us=[0, .125, .25, .5, .75, .875, 1], vs=vs, t=.010, trim=.011, rise=.004, sides="LRT", mat=GN, bevel=.0015, smooth=18)
            for s in sides(b):
                ornament(b, sheet(mask, .74, .16, -28), VOLUTE, .095, w=.0055, h=.003)
        else:
            # the left half is torn off: ragged line from the crown to a snapped beak
            edge = pl([(x, .30 + 1.15 * y) for x, y in ragged(5, 11, .12, .40)])
            hi = .70
            plate(b, lambda u, v: mask(u * edge(v), v * hi * (1 - .05 * math.sin(u * 19))), us=[0, .3, .6, .82, 1],
                    vs=[0, .05, .10, .15, .20, .25, .30, .36, .42, .48, .55, .61, .68, .74, .80, .86, .92, 1], t=.010, trim=.010, rise=.004, sides="L", mat=GN, bevel=.0015,
                    smooth=18)
            tear(b, lambda v: mask(edge(v) * .99, v * hi * (1 - .05 * math.sin(edge(v) * 19))) + V((.001, .003, 0)), 3, 34)
            # clockwork behind it
            gear(b, T(.062, -.135, 3.868) @ R("X", 62) @ R("Y", 30), .052, 12, .010, spokes=4)
            gear(b, T(.030, -.196, 3.815) @ R("X", 78) @ R("Y", 20), .034, 9, .010, mat=G)
            gear(b, T(.094, -.118, 3.790) @ R("X", 80) @ R("Y", 52), .036, 10, .009, mat="copper")
            ball(b, (.052, -.142, 3.796), .020, "heat", 12)
            for p in (((.02, -.16, 3.72), (.05, -.27, 3.73), (.03, -.34, 3.70)), ((.06, -.15, 3.75), (.10, -.24, 3.79), (.13, -.27, 3.74))):
                b.hose([V(q) for q in p], .007, segs=5, mat="copper", n=5)
            # a bent shard still hangs at the temple
            leaf(b, [(.135, -.02, 3.850), (.185, -.075, 3.862), (.215, -.135, 3.835)], (.5, -.2, .8), .040, trim=.008, mat=GN, nv=5, bevel=.0016)
        # crest socket: gold clasp that holds the feathers
        with b.at(T(0, -.040, 3.984) @ R("X", 12)):
            b.box((.084, .100, .024), mat=G, bevel=.006, taper=(.66, .76))
        ridge = bezier([(0, .00, 3.998), (0, .07, 3.992), (0, .15, 3.940), (0, .195, 3.860), (0, .205, 3.790)], 3)
        tube(b, ridge, [.0085] * len(ridge), segs=4, mat=G)
        for s in sides(b):
            tube(b, [K(a, z, .006) for a, z in ((62, 3.875), (84, 3.905), (108, 3.915), (134, 3.905), (158, 3.870))], .0048, segs=5, mat=G)
            ornament(b, sheet(wrap(K, (95, 165), 3.89, 3.74, .004), .5, .45), VOLUTE, .110, w=.0075)
    # ---- head feathers: two per side, keeled blades with a gold edge
    for s in sides(b):
        for name, pts, w, cuts, out, mat in (("plume_up", PLUME_UP, .038, (3, 6), (.95, -.10, .55), LQ), ("plume_low", PLUME_LOW, .052, (2, 4, 6), (.90, -.10, .62), LQ)):
            n = len(cuts)
            form = smooth_fn([(0, .45), (.25, .80), (.50, 1.0), (.68, .86), (.84, .44), (1, .02)])
            for i in range(n):
                lo = ([0] + [c / 6 for c in cuts])[i]
                hi = cuts[i] / 6
                if broken and s == "L" and name == "plume_low" and i == n - 1:
                    continue
                with b.bone(f"{name}_{s}_{i + 1}"):
                    lap = .03 if i < n - 1 else 0
                    leaf(b, pts, out, w, form=form, camber=.25, fold=.30, t=.007, trim=.010, mat=mat, back_mat=DK, lo=lo, cut=(lambda u, h=hi + lap: h),
                         nv=7 if n == 2 else 6, bevel=0, smooth=40)
    # ---- lower beak
    with b.bone("jaw"):
        jaw = smooth_fn([(0, .060, -.185, 3.712, .030), (.25, .046, -.275, 3.704, .030), (.5, .030, -.365, 3.668, .024), (.75, .017, -.455, 3.618, .016),
                         (1, .003, -.545, 3.562, .005)])

        def low(u, v):
            w, y, z, d = jaw(v)
            x = 2 * u - 1
            return V((w * x, y, z - d * (1 - abs(x) ** 1.6)))
        plate(b, low, us=[0, .25, .5, .75, 1], vs=linspace(0, 1, 7), t=.008, trim=.008, rise=.003, sides="LR", mat=DK, tmat=G, bevel=.0016, flip=True, smooth=25)
        b.cyl((-.058, -.172, 3.700), (.058, -.172, 3.700), .013, segs=10, mat=GN, bevel=0)


# ------------------------------------------------------------------ torso
def spiral_spring(b, m, r, mat="steel", turns=2.5, n=26):
    with b.at(m):
        tube(b, [V((lerp(r, r * .18, i / n) * math.cos(2 * math.pi * turns * i / n), lerp(r, r * .18, i / n) * math.sin(2 * math.pi * turns * i / n), 0)) for i in range(n + 1)],
               .0035, segs=4, mat=mat)


def bar(b, x0, x1, z, off=.030, knob=True):
    """Gold clasp across the vest with round buttons at the ends."""
    p, q = front(x0, z - .012, off), front(x1, z + .012, off)
    mid = front((x0 + x1) / 2, z, off + .006)
    tube(b, [p, mid, q], .0075, segs=6, mat=G)
    for k, e in ((-1, p), (1, q)):
        n = (e - V((0, CY, e.z))).normalized()
        with b.at(aim(e - n * .012, e + n)):
            b.lathe([(.013, 0), (.0165, .010), (.0165, .018), (.010, .026), (0, .028)], segs=10, mat=G, caps=(False, False), smooth=45)


def lace(b, torn=False):
    """Jabot: two pleated falls of cloth under the brooch."""
    def fall(z0, z1, w0, w1, off, folds, phase, drop, nu):
        def P(u, v):
            x = 2 * u - 1
            w = lerp(w0, w1, v ** .70)
            t = u * folds + phase + .16 * math.sin(u * 7.3 + phase * 5)
            f = (.5 + .5 * math.cos(2 * math.pi * t)) ** .75                     # 1 crest, 0 valley
            deep = .030 * (1 + .35 * math.sin(u * 5.1 + phase * 9)) * (.25 + .75 * v)
            z = lerp(z0, z1, v) + .055 * x * x * v - .016 * f * v + .010 * math.sin(u * 4.3 + phase * 7) * v
            if torn:
                z = lerp(z0, z, .70 + .30 * math.sin(u * 17) ** 2)
            p = front(x * w * .92, max(z, 2.70), off + .008)
            lean = .016 * v * v * math.sin(2 * math.pi * t + 1.2) + .014 * v          # crests roll over to one side
            belly = .020 * math.sin(math.pi * min(1, v * 1.15)) + drop * v
            return V((p.x + lean, p.y - f * deep - belly, z))
        plate(b, P, us=linspace(0, 1, nu), vs=[0, .16, .38, .68, 1], t=.0045, mat="canvas", back_mat="canvas", bevel=0, smooth=70)
    with b.bone("jabot_2"):
        fall(3.215, 2.835, .032, .150, .014, 4.3, .10, .008, 31)
        fall(3.222, 2.985, .028, .128, .052, 3.4, .42, .016, 25)


def torso(b, broken=False):
    # ---- chest
    with b.bone("spine_upper"):
        with b.hidden():
            b.loft([[TR(a, s, -.030) for a in range(0, 360, 18)] for s in (2.74, 2.84, 2.96, 3.08, 3.18, 3.26)], mat=DK)
        # laced front panel
        P = lambda u, v: front(lerp(-1, 1, u) * lerp(.090, .070, v), lerp(3.19, 2.690, v), .010)
        if not broken:
            plate(b, P, us=5, vs=6, t=.010, mat=DK, bevel=0, back=False)
        for s in sides(b):
            hurt = broken and s == "L"
            tube(b, [front(lerp(.088, .070, t), lerp(3.14, 2.712, t), .024) for t in linspace(.25 if hurt else 0, 1, 7)], .0065, segs=6, mat=G)
            # breast plate, rounded like a cup
            top = [(0, 3.105), (.35, 3.170), (1, 3.120)]
            bot = [(0, 2.880), (.22, 2.800), (.45, 2.768), (.72, 2.795), (1, 2.880)]
            cup = lambda u, v: .010 + .034 * math.sin(math.pi * min(1, .12 + u * .88)) ** .8 * math.sin(math.pi * min(1, .15 + .80 * v)) ** .8
            P = wrap(TR, (21, 100), top, bot, cup)
            if not hurt:
                plate(b, P, us=[0, .11, .22, .33, .45, .58, .72, .86, 1], vs=[0, .2, .42, .64, .84, 1], t=.014, trim=.012, mat=LQ, bevel=.0018, back=False)
                ornament(b, sheet(P, .26, .24, 6), VOLUTE, .125, w=.0070, h=.0035, dots=[(-.42, -.34, .006), (.40, -.20, .005)])
            else:
                torn_chest(b, P)
            # side plate under the arm
            plate(b, wrap(TR, (98, 134), 3.02, [(0, 2.80), (1, 2.77)], .006), us=4, vs=4, t=.012, trim=.010, mat=LQ, bevel=.0015, back=False)
            # lapel: wide at the collar bone, peaked outwards, runs down beside the breast
            lz = smooth_fn([(0, 24, 74, .034), (.18, 33, 92, .050), (.34, 48, 98, .054), (.62, 64, 97, .038), (1, 74, 90, .010)])

            def lap(u, v):
                a0, a1, o = lz(v)
                z = lerp(3.215, 2.700, v) - .050 * (1 - v) * abs(u - .42) * 2
                return TR(lerp(a0, a1, u), min(z, 3.235), o + .010 * math.sin(math.pi * u))
            plate(b, lap, us=[0, .2, .42, .7, 1], vs=[0, .09, .18, .26, .34, .48, .62, .8, 1], t=.012, trim=.014, sides="LRBT", mat=LQ, bevel=.0018, smooth=26)
            ornament(b, sheet(lap, .50, .165, 0), CORNER, .105, w=.0065, h=.0032)
            # clasp on the lapel edge
            for v, n in ((.36, 1), (.60, 1)):
                p, q = lap(.10, v) + V((-.016, -.012, .004)), lap(.55, v) + V((0, -.010, .010))
                tube(b, [p, p.lerp(q, .5) + V((.002, -.006, 0)), q], .0062, segs=6, mat=G)
                ball(b, p, .0135, G, 9)
            # shoulder yoke and armhole ring
            b.cyl((.15, .03, 3.095), (.40, .03, 3.085), .074, segs=16, mat=DK)
            b.piston((.14, -.095, 3.00), (.33, -.050, 3.06), r=.016, segs=7)
            # falling collar: lies over the shoulder, its front end is a point
            KL = body_surf([(0, 3.325, .118, .118, .124, 0, .040), (.35, 3.285, .168, .150, .168, 0, .036), (.7, 3.225, .242, .178, .206, 0, .030), (1, 3.165, .300, .200, .226, 0, .026)],
                           n=2.3)
            C = wrap(KL, (38, 180), 0, [(0, 1.14), (.10, 1.0), (.30, .90), (.55, .96), (.80, .98), (1, 1.06)], .010)
            plate(b, C, us=[0, .10, .2, .3, .42, .55, .68, .80, .9, 1], vs=[0, .3, .65, 1], t=.012, trim=.014, sides="LB", mat=LQ, bevel=.0018, smooth=70)
            ornament(b, sheet(C, .22, .62, -12), VOLUTE, .11, w=.0075)
            ornament(b, sheet(C, .80, .60, 8), FLOURISH, .125, w=.0075)
            # back of the coat
            B_ = wrap(TR, (112, 173), [(0, 3.10), (.5, 3.16), (1, 3.17)], [(0, 2.80), (.5, 2.745), (1, 2.700)], .010)
            plate(b, B_, us=[0, .2, .4, .6, .8, 1], vs=[0, .25, .5, .75, 1], t=.014, trim=.014, mat=LQ, bevel=.0018, back=False)
            ornament(b, sheet(B_, .42, .72, 0), FLOURISH, .17, w=.0070, h=.0035, dots=[(0, .42, .006)])
        # armhole seams: double gold line around the sleeve, on the shoulder bone
        for s in sides(b):
            with b.bone(f"shoulder.{s}"):
                for x, r in ((.318, .176), (.345, .184)):
                    arc = [V((x - .018 * math.cos(t), SH.y + r * math.sin(t) * .98, SH.z + .006 + r * math.cos(t))) for t in
                           (math.radians(a) for a in range(-128, 129, 16))]
                    tube(b, arc, .0080, segs=5, mat=G)
                arm = lambda u, v: V((lerp(.285, .352, v) - .020 * math.cos(math.radians(lerp(-132, 132, u))), SH.y - math.sin(math.radians(lerp(-132, 132, u))) * lerp(.168, .182, v) * .98,
                                      SH.z + .004 + math.cos(math.radians(lerp(-132, 132, u))) * lerp(.168, .182, v)))
                plate(b, arm, us=17, vs=3, t=.012, mat=LQ, bevel=0, flip=True, back=False)
                for a in (-58, 58):                       # small gold loops across the seam
                    t = math.radians(a)
                    c = V((.330, SH.y + .186 * math.sin(t), SH.z + .186 * math.cos(t)))
                    d = V((0, math.sin(t), math.cos(t)))
                    tube(b, [c + V((-.034, 0, 0)), c + d * .012, c + V((.034, 0, 0))], .0075, segs=6, mat=G)
                    ball(b, c + V((.036, 0, 0)), .0130, G, 8)
                    ball(b, c + V((-.036, 0, 0)), .0130, G, 8)
        # stand collar, open at the throat
        ST = body_surf([(0, 3.235, .124, .114, .124, 0, .036), (.5, 3.325, .108, .102, .110, 0, .030), (1, 3.420, .120, .116, .122, 0, .020)], n=2.2)
        plate(b, wrap(ST, (6, 354), 0, [(0, .74), (.14, .86), (.5, 1.10), (.86, .86), (1, .74)]), us=linspace(0, 1, 19), vs=[0, .45, 1], t=.012, trim=.012, mat=LQ, bevel=.0015, flip=True)
        for z, o in ((.10, .010), (.24, .010)):
            tube(b, [ST(a, z, o) for a in linspace(8, 352, 23)], .0050, segs=5, mat=G)
        # throat ornament and brooch
        for s in (-1, 1):
            tube(b, [ST(s * 8, .62, .014), ST(s * 17, .50, .020), ST(s * 15, .28, .020), ST(s * 5, .18, .020)], .0085, segs=6, mat=BR)
        c = front(0, 3.232, .030)
        with b.at(aim(c, c + V((0, -1, .22)))):
            b.lathe([(.034, -.030), (.040, -.004), (.040, .008), (.031, .018), (.026, .012)], segs=18, mat=G, caps=(False, False))
            b.lathe([(.026, .010), (.020, .022), (.010, .028), (0, .029)], segs=14, mat="crystal_amber", caps=(False, False), smooth=50)
            for i in range(8):
                a = math.pi / 4 * i
                b.rivet(T(.0345 * math.cos(a), .0345 * math.sin(a), .0145), .0052, BR, segs=5)
        # clockwork window between the shoulder blades
        c = rear(0, 3.020, .044)
        with b.at(aim(c, c + V((0, 1, .10)), up=(0, 0, 1))):
            b.lathe([(.104, -.050), (.102, -.010), (.106, -.002), (.104, .010), (.095, .018), (.085, .012), (.081, .002), (.081, -.024)], segs=28, mat=G,
                    mats=[LQ, G, G, G, G, G, GN], caps=(False, False))
            b.lathe([(.082, -.022), (0, -.020)], segs=20, mat="rubber", caps=(False, False))
            gear(b, T(-.022, .020, -.018), .052, 14, .008, spokes=5)
            gear(b, T(.038, -.018, -.012), .034, 10, .008, mat=G)
            gear(b, T(-.016, -.046, -.014), .026, 9, .010, mat="copper")
            gear(b, T(.030, .046, -.020), .024, 8, .010, mat="steel")
            for i in range(12):
                a = math.pi / 6 * i
                b.rivet(T(.093 * math.cos(a), .093 * math.sin(a), .0165), .0055, BR, segs=5)
            b.lathe([(.010, -.006), (.010, .014), (.006, .018)], segs=8, mat="steel", caps=(False, True))          # winding arbor
        # bars of the vest
        for z, w in ((2.865, .078), (2.775, .074)) if not broken else ((2.775, .074),):
            bar(b, -w, w, z)
    if not broken:
        lace(b)
    else:
        lace(b, True)
    # spine ornament: gold vertebrae from the window to the belt
    for i, z in enumerate((2.885, 2.830, 2.775, 2.700, 2.645, 2.590, 2.535, 2.480)):
        with b.bone("spine_upper" if z > 2.74 else "spine_lower"):
            w = [.036, .032, .029, .027, .026, .026, .027, .030][i]
            c = rear(0, z, .020)
            n = V((0, 1, .18 if z > 2.7 else -.05)).normalized()
            with b.at(aim(c, c + n, up=(0, 0, 1))):
                o = [(-w * 1.5, .010), (-w * .55, .026), (0, .018), (w * .55, .026), (w * 1.5, .010), (w * .62, -.014), (0, -.032), (-w * .62, -.014)]
                b.prism(o, .016, mat=G, bevel=.0020, back=False, taper=.80)
                b.rivet(T(0, .001, .016), .007, BR, segs=6)
    # ---- waist
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[TR(a, s, -.016) for a in range(0, 360, 18)] for s in (2.40, 2.50, 2.60, 2.70, 2.78)], mat="rubber")
        for s in sides(b):
            F = wrap(TR, (22, 78), [(0, 2.900), (.3, 2.845), (1, 2.850)], [(0, 2.335), (.5, 2.372), (1, 2.385)], .002)
            plate(b, F, us=[0, .33, .66, 1], vs=[0, .25, .5, .75, 1], t=.010, trim=.007, sides="LR", mat=LQ, bevel=.0015, back=False)
            plate(b, wrap(TR, (80, 124), [(0, 2.830), (1, 2.80)], 2.385, .000), us=4, vs=5, t=.010, trim=.007, sides="R", mat=LQ, bevel=.0015, back=False)
            plate(b, wrap(TR, (126, 174), [(0, 2.800), (1, 2.720)], 2.385, .002), us=4, vs=5, t=.010, trim=.007, sides="L", mat=LQ, bevel=.0015, back=False)
            for z in (2.66, 2.58, 2.50):                    # eyelets along the front seam
                with b.at(aim(front(.100, z, .004), front(.100, z, .004) + (front(.100, z, .02) - V((0, CY, z))))):
                    b.lathe([(.0085, 0), (.0085, .004), (.0045, .005)], segs=7, mat=G, caps=(False, False))

        # vest point with the gold border
        def vest(u, v):
            zt, zb = 2.780, pl([(0, 2.430), (.5, 2.255), (1, 2.430)])(u)
            z = lerp(zt, zb, v)
            return front((2 * u - 1) * lerp(.072, .066, v), z, .018 + .030 * v ** 2 + .006 * (1 - abs(2 * u - 1)))
        plate(b, vest, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.012, trim=.013, sides="LRB", mat=DK, bevel=.0018, smooth=25)
        for z, w in ((2.685, .070), (2.600, .068), (2.515, .067)):
            bar(b, -w, w, z, .034)
    # ---- hips
    with b.bone("pelvis"):
        with b.hidden():
            b.loft([[TR(a, s, -.012) for a in range(0, 360, 20)] for s in (2.04, 2.12, 2.22, 2.32, 2.42)], mat=DK)
        HF = body_surf([(0, 2.430, .186, .152, .166, 0, CY), (.5, 2.330, .214, .182, .205, 0, CY), (1, 2.200, .268, .226, .250, 0, CY)], n=2.4)
        for s in sides(b):
            # flared hem flap with a point towards the vest
            P = wrap(HF, (23, 88), [(0, .05), (1, .02)], [(0, 1.02), (.14, .88), (.5, .74), (1, .66)], .002)
            plate(b, P, us=[0, .14, .32, .5, .75, 1], vs=[0, .33, .66, 1], t=.012, trim=.015, sides="LRB", mat=LQ, bevel=.0018)
            ornament(b, sheet(P, .27, .56, -8), VOLUTE, .105, w=.0065, h=.0032)
            # hip bearing
            b.cyl((.10, HIP.y, HIP.z), (.245, HIP.y, HIP.z), .075, segs=18, mat=GN, bevel=.006)
            # seat plate under the tails
            plate(b, wrap(TR, (100, 174), 2.38, [(0, 2.16), (1, 2.08)], .004), us=5, vs=4, t=.012, trim=.010, sides="B", mat=LQ, bevel=.0015, back=False)
            # bow at the waist seam
            c = TR(126, 2.402, .050)
            o = coat_dir(126)
            sd = V((0, 0, 1)).cross(o).normalized()
            for d, L, w in ((sd * .80 - V((0, 0, .60)), .165, .038), (-sd * .80 - V((0, 0, .60)), .150, .036), (sd * .28 - V((0, 0, .95)), .215, .030), (-sd * .22 - V((0, 0, .97)), .185, .028)):
                d = d.normalized()
                leaf(b, [c, c + d * L * .5 + o * .030, c + d * L + o * (.014 + .20 * L)], o, w, trim=.009, mat=LQ, nv=5, t=.006, bevel=0)
            ball(b, c + o * .018, .0200, G, 10)
        # belt: covers the roots of the tails, closed by a clasp on both sides of the vest
        belt = lambda u, v: TR(lerp(33, 327, u), lerp(2.436, 2.366, v), .036 + .006 * math.sin(math.pi * v))
        plate(b, belt, us=29, vs=2, t=.030, trim=.012, rise=.004, sides="TB", mat=LQ, bevel=.0018, back=False, smooth=50)
        for s in sides(b):
            c, n = belt(0, .5), (belt(0, .5) - V((0, CY, 2.40))).normalized()
            with b.at(aim(c - n * .012, c + n, up=(0, 0, 1))):
                b.prism([(-.018, -.044), (.018, -.044), (.026, 0), (.018, .044), (-.018, .044), (-.026, 0)], .020, mat=G, bevel=.003, back=False, taper=.80)
                b.rivet(T(0, 0, .020), .0085, BR, segs=8)
        # pointed centre plate

        def tab(u, v):
            w = pl([(0, .088), (.35, .112), (.55, .100), (1, .004)])(v)
            z = lerp(2.345, 1.865, v)
            x = (2 * u - 1) * w
            y = -.162 - .050 * math.sin(math.pi * min(1, v * .75)) + .060 * (abs(x) / .112) ** 1.6
            return V((x, y, z))
        plate(b, tab, us=[0, .25, .5, .75, 1], vs=[0, .17, .35, .55, .75, .9, 1], t=.013, trim=.018, sides="LRT", mat=LQ, bevel=.0020, smooth=22)
        ornament(b, sheet(tab, .5, .44), FLOURISH, .200, w=.0078, h=.004, dots=[(0, .44, .008), (0, -.62, .007)])
        b.cyl((-.05, -.13, 2.315), (.05, -.13, 2.315), .020, segs=8, mat=GN)


def torn_chest(b, P):
    """The left breast plate is ripped open: ragged rim, bent flaps, running clockwork and a hot core."""
    rt, rb_, rl, rr = ragged(21, 12, .10, .34), ragged(22, 12, .10, .36), ragged(23, 8, .10, .30), ragged(24, 8, .08, .26)
    top, bot, le, ri = pl(rt), pl([(x, 1 - y) for x, y in rb_]), pl(rl), pl([(x, 1 - y) for x, y in rr])
    kw = dict(t=.014, mat=LQ, bevel=.0015, trim=.012, back_mat=GN)
    # the metal round the hole is pushed out and curls
    bend = lambda u, v, k: P(u, v) + (P(u, v) - V((0, CY, P(u, v).z))).normalized() * k * .050 * (1 + .5 * math.sin(u * 11 + v * 7))
    plate(b, lambda u, v: bend(u, v * top(u), v ** 2 * .6), us=[x for x, _ in rt], vs=4, sides="LRT", **kw)
    plate(b, lambda u, v: bend(u, lerp(bot(u), 1, v), (1 - v) ** 2), us=[x for x, _ in rb_], vs=4, sides="LRB", **kw)
    plate(b, lambda u, v: bend(u * le(v), lerp(.20, .80, v), u ** 2 * .7), us=4, vs=[x for x, _ in rl], sides="L", **kw)
    plate(b, lambda u, v: bend(lerp(ri(v), 1, u), lerp(.20, .80, v), (1 - u) ** 2 * .5), us=4, vs=[x for x, _ in rr], sides="R", **kw)
    tear(b, lambda t: bend(t, top(t), .6), 31, 26)
    tear(b, lambda t: bend(t, bot(t), 1), 32, 26)
    c = P(.46, .52)
    n = (c - V((0, CY, c.z))).normalized()
    m = aim(c - n * .050, c, up=(0, 0, 1))
    with b.at(m):
        b.lathe([(.125, -.006), (0, -.004)], segs=20, mat="rubber", caps=(False, False))
        gear(b, T(-.035, .030, .006), .066, 16, .012, spokes=5)
        gear(b, T(.052, -.014, .016), .046, 12, .012, mat=G)
        gear(b, T(-.022, -.066, .014), .040, 11, .012, mat="copper")
        gear(b, T(.060, .070, .002), .038, 10, .012, mat="steel")
        gear(b, T(-.088, -.026, .010), .030, 9, .010, mat=G)
        ball(b, (.008, -.006, .016), .020, "heat", 12)
        spiral_spring(b, T(-.035, .030, .030), .038)
    for a, d, r in (((.3, .25), (.34, .45), .006), ((.62, .30), (.58, .62), .007), ((.35, .72), (.52, .60), .005)):
        p, q = P(*a), P(*d)
        b.hose([p - n * .02, p.lerp(q, .5) + n * .045 - V((0, 0, .03)), q - n * .02], r, segs=5, mat="copper", n=6)


# ------------------------------------------------------------------ arms
def arm(b, s):
    x, y, z = SH
    with b.at(AM), b.bone(f"upper_arm.{s}"):
        b.cyl((x, y, z + .02), (x, y, EL + .05), .058, .050, segs=14, mat=DK)
        with b.at(T(x, y, z)):
            b.lathe([(0, .125), (.070, .104), (.110, .060), (.125, 0), (.110, -.060), (.080, -.10)], segs=18, mat=DK, caps=(False, False))
        # sleeve head: puffed cap, pleated towards the seam
        D = body_surf([(0, z + .178, .030, .030, .030, x, y), (.10, z + .168, .088, .090, .090, x, y), (.28, z + .120, .138, .142, .142, x, y), (.50, z + .030, .166, .168, .168, x, y),
                       (.72, z - .075, .156, .156, .156, x, y), (.88, z - .165, .130, .130, .130, x, y), (1, z - .240, .110, .110, .110, x, y)], n=2.15)
        cap = wrap(D, ((-62, -76), (242, 256)), .06, [(0, .88), (.25, .96), (.5, 1.06), (.75, .96), (1, .88)], .004)
        plate(b, cap, us=linspace(0, 1, 15), vs=[0, .14, .32, .52, .72, .88, 1], t=.013, trim=.014, sides="B", mat=LQ, bevel=.0018, smooth=75)
        ornament(b, sheet(cap, .30, .62, 0), VOLUTE, .14, w=.0070, h=.0035)
        for a in (28, 152):                                   # gold seams from the crown to the hem
            tube(b, [D(a + 10 * math.sin(t * 3), t, .012) for t in linspace(.22, .98, 9)], .0058, segs=5, mat=G)
        tube(b, [D(90, t, .008) for t in (.10, .22, .38, .55, .72, .88, 1.03)], [.006, .010, .0115, .0115, .010, .009, .005], segs=5, mat=G)
        # second sleeve lame
        U = body_surf([(0, z - .190, .108, .110, .110, x, y), (.5, z - .290, .102, .104, .104, x, y), (1, z - .375, .088, .090, .090, x, y)], n=2.2)
        plate(b, wrap(U, (-172, 172), 0, [(0, .78), (.25, .90), (.5, 1.12), (.75, .90), (1, .78)], lambda u, v: .002 + .010 * v), us=linspace(0, 1, 17), vs=[0, .5, 1], t=.012, trim=.012,
                sides="B", mat=LQ, bevel=.0018, smooth=75)
        # slim upper arm with gold lines
        A = body_surf([(0, z - .30, .078, .080, .080, x, y), (1, z - .505, .068, .070, .070, x, y)], n=2.4)
        plate(b, wrap(A, (-178, 178), 0, 1), us=15, vs=3, t=.012, mat=LQ, bevel=0, smooth=75, back=False)
        for a in (20, 90, 160, 270):
            tube(b, [A(a, t, .003) for t in (.30, .62, .93)], .0042, segs=5, mat=G)
        band(b, T(x, y, z - .512), .069, .036, .010, G)
        # fork to the elbow
        for k in (-1, 1):
            lug(b, x + k * .053, y, EL, .038, .100, .015)
    with b.at(FM), b.bone(f"forearm.{s}"):
        # elbow: bearing with gold rings, seen through the gap as in the picture
        b.hub(T(x, y, EL) @ R("Y", 90), .050, .150, mat=DK, ring=G, bolts=4, segs=14)
        with b.at(T(x, y, EL)):
            b.lathe([(0, .056), (.034, .046), (.055, .014), (.055, -.014), (.050, -.05), (.046, -.14)], segs=16, mat=GN, caps=(False, False))
        for dz, r in ((-.030, .060), (-.058, .058)):
            band(b, T(x, y, EL + dz), r, .018, .006, BR)
        b.cyl((x, y, EL - .05), (x, y, WR + .015), .044, .036, segs=12, mat=DK)
        # forearm: bell-mouthed at the elbow, tapers to the wrist
        F = body_surf([(0, EL - .055, .112, .116, .120, x, y), (.12, EL - .100, .106, .110, .116, x, y), (.35, EL - .190, .090, .092, .098, x, y), (.65, EL - .320, .070, .070, .074, x, y),
                       (1, WR + .070, .053, .053, .055, x, y)], n=2.25)
        W = wrap(F, (-178, 178), [(0, .00), (.25, .03), (.5, -.0), (.75, .03), (1, .00)], 1.0)
        plate(b, W, us=linspace(0, 1, 17), vs=[0, .12, .3, .5, .75, 1], t=.012, mat=LQ, bevel=.0015, smooth=75, back_mat=DK, back=False)
        liner(b, x, y, [(EL - .050, .102), (EL - .20, .080), (WR + .09, .044)])
        # mouth ring with a pointed collar
        plate(b, wrap(F, (-178, 178), -.0, [(0, .10), (.14, .20), (.25, .12), (.5, .22), (.75, .12), (.86, .20), (1, .10)], lambda u, v: .012 - .004 * v), us=linspace(0, 1, 17), vs=3, t=.012, trim=.011,
              rise=.005, sides="TB", mat=LQ, bevel=.0018)
        ring(b, T(x, y, EL - .052), [(.100, .012), (.116, .012), (.126, .004), (.126, -.010), (.118, -.016)][::-1], G, 24)
        for a, t1 in ((8, .95), (90, .95), (172, .95), (270, .95)):
            tube(b, [F(a + 8 * math.sin(t * 3.1) * (1 if a < 90 else -1 if a < 200 else 0), t, .0035) for t in linspace(.16, t1, 6)], .0045, segs=5, mat=G)
        Q = wrap(F, (40, 140), .22, .62, .001)
        ornament(b, sheet(Q, .5, .42, 90), VOLUTE, .13, w=.0065, h=.0032)
        # wrist: double gold cuff
        band(b, T(x, y, WR + .078), .057, .030, .009, G)
        band(b, T(x, y, WR + .044), .050, .022, .008, BR)
        for k in (0, 90, 180, 270):
            ball(b, F(k, 1, .016) + V((0, 0, .008)), .0095, G, 7)
    with b.at(HM):
        hand(b, s, s == "R")


def arm_l(b):
    arm(b, "L")


def arm_r(b):
    with b.mirrored():
        arm(b, "R")


# ------------------------------------------------------------------ legs
def leg(b, s):
    x, y, z = HIP
    with b.at(LM), b.bone(f"thigh.{s}"):
        with b.at(T(x, y, z)):
            b.lathe([(0, .118), (.066, .098), (.104, .050), (.118, 0), (.104, -.060)], segs=18, mat=DK, caps=(False, False))
        b.cyl((x, y, z), (x, y, KN + .06), .070, .050, segs=14, mat=DK)
        Q = body_surf([(0, 2.120, .134, .146, .152, x, y), (.16, 1.980, .146, .158, .164, x, y), (.40, 1.780, .138, .146, .150, x, y), (.70, 1.540, .114, .120, .120, x, y),
                       (1, 1.300, .096, .102, .098, x, y)], n=2.35)
        # cuisse: front shell, back shell, top roll
        P = wrap(Q, (-96, 100), [(0, .10), (.28, .02), (.6, .03), (1, .12)], [(0, .89), (.25, .93), (.5, 1.0), (.75, .93), (1, .89)], .006)
        plate(b, P, us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .25, .5, .75, 1], t=.014, trim=.014, mat=LQ, bevel=.0020)
        plate(b, wrap(Q, (102, 262), .10, [(0, .86), (.5, .80), (1, .86)], -.002), us=[0, .17, .34, .5, .66, .83, 1], vs=[0, .25, .5, .75, 1], t=.013, trim=.012, mat=LQ, bevel=.0018, back=False)
        for a in (-44, 46):                       # long gold lines
            tube(b, [Q(a * lerp(1, .72, t), lerp(.17, .945, t), .009) for t in linspace(0, 1, 7)], .0055, segs=5, mat=G)
        ornament(b, sheet(P, .5, .55), FLOURISH, .20, w=.0072, h=.0036)
        # garter: double gold band, pointed on the outside
        for o, t0 in ((.016, .135), (.016, .205)):
            tube(b, [Q(a, t0 + .05 * max(0, 1 - abs(((a - 90 + 180) % 360) - 180) / 70), o) for a in range(-180, 181, 24)], .0085, segs=5, mat=G, caps=(False, False))
        with b.at(aim(Q(90, .20, .018), Q(90, .20, .1), up=(0, 0, 1))):
            b.prism([(0, .050), (-.030, 0), (0, -.062), (.030, 0)], .010, mat=G, bevel=.0020, back=False, taper=.75)
            b.rivet(T(0, -.004, .010), .010, BR, segs=8)
        # upper hip shell: overlaps the cuisse
        plate(b, wrap(Q, (-58, 140), [(0, -.12), (.5, -.20), (1, -.10)], [(0, .02), (.3, .13), (.62, .15), (1, .04)], .020), us=[0, .15, .3, .45, .62, .8, 1], vs=[0, .5, 1], t=.013, trim=.013,
                sides="B", mat=LQ, bevel=.0018)
        # knee fork
        for k in (-1, 1):
            lug(b, x + k * .072, y, KN, .052, .165, .020)
        b.hose([(x, y + .075, 1.42), (x, y + .105, 1.28), (x, y + .085, 1.12)], .013, segs=6, mat="rubber", n=5)
        for k in (-1, 1):
            b.piston((x + k * .042, y + .070, 1.44), (x + k * .042, y + .060, KN + .02), r=.014, segs=8)
    with b.at(LM), b.bone(f"shin.{s}"):
        # knee bearing with a gold face
        b.hub(T(x, y, KN) @ R("Y", 90), .068, .205, mat=DK, ring=G, bolts=4, segs=18)
        b.cyl((x, y, KN), (x, y, AN + .03), .052, .040, segs=12, mat=DK)
        N = body_surf([(0, KN + .020, .086, .100, .070, x, y), (.12, KN - .080, .096, .106, .104, x, y), (.28, KN - .200, .100, .100, .132, x, y + .004), (.50, KN - .380, .083, .084, .108, x, y + .004),
                       (.75, KN - .580, .062, .066, .070, x, y), (1, AN + .035, .056, .060, .060, x, y)], n=2.3)
        # greave front with a keel
        P = wrap(N, (-98, 98), [(0, .10), (.3, .08), (.5, .12), (.7, .08), (1, .10)], [(0, .97), (.5, 1.0), (1, .97)], lambda u, v: .006 + .010 * max(0, 1 - abs(u - .5) * 3.2))
        plate(b, P, us=[0, .14, .28, .40, .5, .60, .72, .86, 1], vs=[0, .14, .3, .46, .64, .82, 1], t=.013, trim=.011, sides="LR", mat=LQ, bevel=.0018, smooth=28)
        # engraved chain down the shin
        sp = sheet(P, .5, .55)
        for k in (-1, 1):
            ribbon(b, sp, [(k * .016, .24), (k * .016, .08), (k * .012, -.10), (k * .004, -.25)], .0050, .003)
        for i in range(7):
            h = .215 - .062 * i
            ribbon(b, sp, [(0, h + .018), (.0075, h), (0, h - .018)], .0040, .0035)
        # calf shell
        plate(b, wrap(N, (100, 260), [(0, .06), (.5, .10), (1, .06)], [(0, .44), (.25, .48), (.5, .60), (.75, .48), (1, .44)], .004), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                vs=[0, .25, .5, .75, 1], t=.013, trim=.013, mat=LQ, bevel=.0018, back=False)
        plate(b, wrap(N, (104, 256), .42, .98, -.006), us=6, vs=5, t=.010, mat=DK, bevel=.0015, back=False)
        for k in (-1, 1):                         # side line that swings round the calf
            tube(b, [N(k * a, t, .013) for a, t in ((98, .44), (88, .52), (78, .62), (80, .75), (92, .88), (98, .97))], .0062, segs=5, mat=G)
        # knee plate: pointed top loop, long point over the shin
        KP = body_surf([(0, KN + .095, .070, .120, .05, x, y), (.35, KN + .010, .098, .136, .07, x, y), (.7, KN - .110, .104, .124, .08, x, y), (1, KN - .245, .100, .106, .09, x, y)], n=2.5)
        Kp = wrap(KP, ((-52, -88), (52, 88)), [(0, .16), (.3, .05), (.5, -.05), (.7, .05), (1, .16)], [(0, .52), (.25, .66), (.5, 1.04), (.75, .66), (1, .52)],
                  lambda u, v: .008 + .016 * max(0, 1 - abs(u - .5) * 2.6))
        plate(b, Kp, us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .25, .5, .75, 1], t=.015, trim=.015, mat=LQ, bevel=.0020, smooth=24)
        ornament(b, sheet(Kp, .5, .60), BUD, .110, w=.0060, h=.0035)
        # knee roll: thick gold lip over the joint, as in the picture
        tube(b, [KP(a, lerp(.40, .28, abs(a) / 80), .022) for a in range(-80, 81, 10)], .0115, segs=6, mat=G)
        for k in (-1, 1):
            ball(b, KP(k * 82, .28, .020), .0175, G, 9)
            b.cyl((x + k * .085, y, KN), KP(k * 70, .36, .0), .012, segs=7, mat=GN)
        # ankle cuff: flared, pointed at the sides
        AC = body_surf([(0, AN + .125, .058, .064, .064, x, y), (.5, AN + .070, .072, .082, .080, x, y), (1, AN + .005, .098, .112, .106, x, y)], n=2.1)
        plate(b, wrap(AC, (-180, 180), 0, [(0, .62), (.125, .78), (.25, 1.05), (.375, .70), (.5, .52), (.625, .70), (.75, 1.05), (.875, .78), (1, .62)]), us=linspace(0, 1, 17), vs=[0, .5, 1],
                t=.012, trim=.014, sides="B", mat=LQ, bevel=.0018)
        band(b, T(x, y, AN + .126), .0665, .026, .008, G)
    boot(b, s)


def boot(b, s):
    """Pointed high-heeled boot in the foot frame: ankle above the origin, toe along -Y."""
    sec = smooth_fn([(-.115, .318, .175, .050), (-.060, .352, .155, .061), (0, .366, .128, .064), (.070, .330, .084, .066), (.140, .262, .040, .070), (.205, .192, .012, .073),
                     (.270, .136, .006, .071), (.340, .094, .006, .057), (.410, .060, .006, .036), (.480, .030, .006, .006)])

    def skin(a, d, off=0.0):
        """a: 0 on top, 90 left side, 180 sole. d: distance in front of the ankle."""
        zt, zb, w = sec(d)
        c, h = (zt + zb) / 2, (zt - zb) / 2
        t = math.radians(a)
        q = (abs(math.sin(t)) ** 2.3 + abs(math.cos(t)) ** 2.3) ** (-1 / 2.3)
        return V(((w + off) * math.sin(t) * q, -d, c + (h + off) * math.cos(t) * q))

    def piece(a0, a1, d0, d1, off=.0):
        """u from the right to the left side, v towards the toe; a and d may depend on u."""
        f0 = d0 if callable(d0) else (lambda u: d0)
        f1 = d1 if callable(d1) else (lambda u: d1)
        return lambda u, v: skin(lerp(a0, a1, u), lerp(f0(u), f1(u), v), off)
    with b.at(FT):
        with b.bone(f"foot.{s}"):
            with b.hidden():
                b.loft([[skin(a, d, -.006) for a in range(0, 360, 30)][::-1] for d in (-.112, -.06, 0, .07, .14, .205, .262)], mat=DK)
            # shaft into the cuff
            b.lathe([(.046, .300), (.052, .345), (.046, .400)], segs=14, mat=GN, caps=(False, True))
            b.cyl((-.066, 0, .345), (.066, 0, .345), .026, segs=12, mat=G, bevel=.004)
            # quarter: dark side panels
            plate(b, piece(-140, 140, -.055, .250, .002), us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .25, .5, .75, 1], t=.008, mat=LQ, bevel=.0015, back=False)
            # vamp: pointed shield over the instep, double gold line
            V0 = piece(-104, 104, pl([(0, .035), (.25, .045), (.5, .075), (.75, .045), (1, .035)]), pl([(0, .085), (.2, .165), (.5, .285), (.8, .165), (1, .085)]), .012)
            plate(b, V0, us=[0, .1, .2, .35, .5, .65, .8, .9, 1], vs=[0, .25, .5, .75, 1], t=.011, trim=.012, mat=LQ, bevel=.0015, smooth=60, back=False)
            for k in (-1, 1):
                tube(b, [skin(k * a, d, .014) for a, d in ((112, .040), (108, .085), (88, .150), (60, .205), (30, .255), (0, .300))], .0052, segs=5, mat=G)
                tube(b, [skin(k * a, d, .016) for a, d in ((112, .040), (117, .024), (124, .024), (127, .036), (122, .046), (116, .042))], .0050, segs=5, mat=G)       # small curl at the end
                tube(b, [skin(k * a, d, .012) for a, d in ((6, .068), (7, .16), (5, .262))], .0036, segs=4, mat=G)
            # heel counter with a gold U
            Hc = lambda u, v: skin(lerp(-118, 118, u), lerp(-.112, .012 - .030 * abs(2 * u - 1), v), .006)
            plate(b, Hc, us=[0, .14, .28, .42, .5, .58, .72, .86, 1], vs=[0, .33, .66, 1], t=.008, mat=LQ, bevel=.0015, back=False)
            for k in (-1, 1):
                tube(b, [skin(k * a, d, .012) for a, d in ((40, .010), (88, .012), (122, -.010), (134, -.050), (116, -.092), (80, -.108), (30, -.110))], .0062, segs=5, mat=G)
                p = skin(k * 84, -.045, .006)
                b.rivet(aim(p, p + V((k, 0, 0)), up=(0, 0, 1)), .0115, G, segs=9)
            # sole bridge and heel
            sole = [[V((w * x, -d, skin(180, d).z + dz)) for x, dz in ((-1, .016), (-1, -.006), (1, -.006), (1, .016))] for d, w in
                    ((-.116, .044), (-.05, .052), (.02, .046), (.09, .044), (.16, .056), (.225, .066), (.262, .067))]
            b.loft(sole, mat=GN, bevel=.0020, smooth=30)
            hz = .172
            b.loft([[V((x * w, y0 * k - cy, z)) for x, y0 in ((-1, 1), (-.7, -1), (.7, -1), (1, 1))] for z, w, k, cy in
                    ((0, .027, .026, -.082), (.010, .029, .028, -.082), (.070, .031, .032, -.080), (.130, .040, .046, -.070), (hz, .050, .062, -.055))], mat=LQ, bevel=.004, smooth=30)
            with b.at(T(0, .082, 0)):
                b.box((.066, .064, .014), mat=BR, bevel=.0020, center=False)
        with b.bone(f"toe.{s}"):
            with b.hidden():
                b.loft([[skin(a, d, -.006) for a in range(0, 360, 30)][::-1] for d in (.240, .300, .360, .420, .470)], mat=DK)
            plate(b, piece(-112, 112, pl([(0, .212), (.5, .245), (1, .212)]), .482, .004), us=[0, .14, .28, .4, .5, .6, .72, .86, 1], vs=[0, .2, .42, .64, .84, 1], t=.009, trim=.008, sides="T", mat=LQ,
                    bevel=.0015, smooth=60, back=False)
            # welt: brass strip round the toe
            w_ = [skin(k, d, .006) for k, d in [(-112, d) for d in (.215, .27, .34, .41, .462)] + [(0, .492)] + [(112, d) for d in (.462, .41, .34, .27, .215)]]
            tube(b, [V((p.x, p.y, max(p.z * .5, .014))) for p in w_], .0085, segs=5, mat=BR)
            o = [(.066, -.235), (.070, -.27), (.055, -.345), (.034, -.415), (.006, -.488), (-.006, -.488), (-.034, -.415), (-.055, -.345), (-.070, -.27), (-.066, -.235)]
            b.prism(o, .014, mat="rubber", bevel=.0020)


def leg_l(b):
    leg(b, "L")


def leg_r(b):
    with b.mirrored():
        leg(b, "R")


# ------------------------------------------------------------------ coat tails
def tail_bone(a, s):
    """Nearest coat bone for a leaf whose middle lies at azimuth a and height s."""
    k = "L" if a > 0 else "R"
    if abs(a) > 168:
        return f"coat_C_{min(4, int(s * 4) + 1)}"
    if abs(a) > 104:
        return f"coat_{k}_{min(4, int(s * 4) + 1)}"
    return f"coat_side_{k}_{1 if s < .30 else 2 if s < .62 else 3}"


# a0, a1: azimuth at root and tip; s0, s1: from belt (0) to the longest tip (1); w: half width;
# lift: height above the sheet; orn: 0 none, 1 chevron, 2 chevron and scroll, 3 peacock eye
LEAVES = [
    # longest row, two narrow ones hang over the thigh
    (58, 60, .02, .72, .086, -.004, 1), (92, 90, .34, .88, .148, .000, 1), (117, 116, .38, 1.00, .166, .004, 3), (143, 142, .42, 1.06, .166, .004, 3),
    (168, 169, .44, 1.13, .150, .000, 3),
    # middle row
    (78, 77, .10, .57, .120, .030, 2), (104, 103, .14, .67, .145, .032, 2), (130, 129, .18, .76, .156, .034, 2),
    (156, 156, .20, .82, .150, .034, 2),
    # top row
    (66, 65, -.03, .30, .088, .050, 1), (90, 90, -.03, .36, .104, .056, 1), (116, 116, -.03, .43, .116, .062, 2), (142, 142, -.03, .48, .120, .064, 2),
    (167, 168, -.03, .49, .112, .062, 1),
]
CENTRE = [(180, 180, .30, .97, .150, .022, 3), (180, 180, -.04, .27, .090, .100, 1)]

def tail_leaf(b, row, torn=0.0, seed=0):
    a0, a1, s0, s1, w, lift, orn = row
    am = (a0 + a1) / 2
    sg = 1 if am > 0 else -1
    j = lambda k: math.sin(a0 * 12.9 + s0 * 78.2 + k * 37.7)          # every leaf hangs a little differently
    a1, s1, w = a1 + 2.2 * j(1), s1 + .016 * j(2), w * (1.05 + .04 * j(3))
    pts = []
    for t in (0, .25, .5, .75, 1):
        a, s = lerp(a0, a1, t), lerp(s0, s1, t)
        pts.append(tail(a, s, lift * min(1, .25 + 2.6 * t) * (1 - .25 * t) + (.046 + .014 * j(5)) * t ** 3 + .014 * math.sin(math.pi * t)))
    N = lambda v: tail_normal(lerp(a0, a1, v), max(0, lerp(s0, s1, v)))
    roll = 2 * j(4) if abs(a0) == 180 else -11 * sg + 3.5 * j(4)
    cut = None
    if torn:
        rag = pl(ragged(seed + 11, 8, 0, .24))
        cut = lambda u: torn - rag(u)
    with b.bone(tail_bone(am, (s0 + s1) / 2)):
        top = s0 < 0 and abs(am) != 180
        P = leaf(b, pts, N, w, camber=.15, fold=.10, roll=roll, t=.010, trim=.0155, rise=.006, mat=LQ, back_mat=LQ, nv=9 if top else 11, cut=cut, bevel=0,
                 us=(0, .5, 1) if not torn else [x for x, _ in ragged(seed + 11, 8)], smooth=40, back=not top)
        if torn:
            tear(b, lambda u: P(lerp(.05, .95, u), .995), seed, 14, .0028, .13)
            return
        # engraved contour that follows the edge and closes over the tip
        v0 = .42 if s0 > .05 else .30
        inline(b, P, [(.22, v0), (.21, .58), (.23, .72), (.28, .84), (.38, .91), (.5, .945), (.62, .91), (.72, .84), (.77, .72), (.79, .58), (.78, v0)], w=.0062)
        k = w / .15
        if orn:
            inline(b, P, [(.23, .70), (.36, .745), (.5, .79), (.64, .745), (.77, .70)], w=.0058)
        if orn == 2:
            ornament(b, sheet(P, .5, .60), BUD, .165 * k, w=.0080, h=.004)
            b.rivet(aim(along(P)(.5, .84)[0], along(P)(.5, .84)[0] + along(P)(.5, .84)[1]), .0070, "filigree", segs=6)
        if orn == 3:
            q, n = along(P)(.5, .69)
            with b.at(aim(q, q + n)):
                b.lathe([(.029, -.002), (.033, .006), (.026, .010), (.021, .004)], segs=16, mat=G, caps=(False, False))
                b.lathe([(.021, .003), (.012, .009), (0, .011)], segs=12, mat="crystal", caps=(False, False), smooth=50)
            ornament(b, sheet(P, .5, .55), BUD, .190 * k, w=.0085, h=.004)


def coat(b, broken=False):
    gone = {(143, 142), (130, 129)} if broken else set()
    hit = {(117, 116): .62, (156, 156): .55, (92, 90): .70, (104, 103): .60, (168, 169): .58}
    for k in (1, -1):
        for i, row in enumerate(LEAVES):
            a0, a1, s0, *rest = row
            r = (a0 * k, a1 * k, s0, *rest)
            if broken and s0 > .1:
                if k > 0 and (a0, a1) in gone:
                    continue
                if (a0, a1) in hit and (k > 0 or i % 2):
                    tail_leaf(b, r, torn=hit[(a0, a1)], seed=i)
                    continue
            tail_leaf(b, r)
    for row in CENTRE:
        tail_leaf(b, row, torn=.6 if broken and row[2] > .1 else 0, seed=3)


# ------------------------------------------------------------------ rapier
def rapier_model(b, broken=False):
    """Origin at the grip, blade along +Z, knuckles at -Y, wrist at +Y. 2.6 m over all."""
    z0, z1 = .205, 2.330
    # blade: flat hexagon with a fuller near the hilt
    prof = [(0, .0230, .0110, .55), (.03, .0230, .0110, .55), (.34, .0200, .0100, .55), (.36, .0195, .0100, 1.0), (.75, .0140, .0080, 1.0), (.94, .0085, .0055, 1.0), (1.0, .0008, .0006, 1.0)]

    def ring8(t, w, d, f, dy=0.0):
        z = lerp(z0, z1, t)
        return [V((0, -w + dy, z)), V((d, -w * .35 + dy, z)), V((d * f, dy, z)), V((d, w * .35 + dy, z)), V((0, w + dy, z)), V((-d, w * .35 + dy, z)), V((-d * f, dy, z)),
                V((-d, -w * .35 + dy, z))]
    if not broken:
        b.loft([ring8(*r) for r in prof], mat="steel", smooth=14)
    else:
        rows = [ring8(*r) for r in prof[:2]] + [ring8(.20, .0215, .0105, .55), ring8(.30, .0205, .0100, .55, .004)]
        end = ring8(.345, .0200, .0098, .6, .010)
        for i, dz in enumerate((.075, -.02, .035, -.045, .010, -.03, .05, .02)):
            end[i] = end[i] + V((0, 0, dz))
        b.loft(rows + [end], mat="steel", smooth=14, mats=["steel"] * 4)
        tear(b, lambda t: end[int(t * 7.99)].lerp(end[(int(t * 7.99) + 1) % 8], t * 7.99 % 1), 4, 17, .0016, .4)
    # ricasso block with the two small quillon knobs
    with b.at(T(0, 0, .196)):
        b.box((.042, .062, .074), mat=G, bevel=.006, taper=(.78, .96))
    for k in (-1, 1):
        tube(b, bezier([(0, k * .020, .190), (0, k * .055, .200), (0, k * .078, .232), (0, k * .070, .262)], 3), [.0110, .0105, .0100, .0095, .0090, .0085, .0080, .0080, .0080, .0080], segs=7, mat=G)
        ball(b, (0, k * .069, .268), .0150, G, 10)
        tube(b, bezier([(k * .016, 0, .185), (k * .050, 0, .196), (k * .068, 0, .222)], 3), .0085, segs=6, mat=BR)
        ball(b, (k * .069, 0, .227), .0125, BR, 9)
    # cup guard: pierced bowl open to the hand
    b.lathe([(.026, .176), (.060, .168), (.090, .146), (.112, .112), (.121, .070), (.128, .062), (.128, .052), (.119, .050), (.113, .066), (.104, .108), (.083, .138), (.055, .158), (.020, .164)][::-1],
            segs=28, mats=([GN] * 6 + [G, G, G] + [BR] * 3), caps=(False, False), smooth=50)
    for i in range(10):                              # ribs of the bowl
        a = 36 * i
        with b.at(R("Z", a)):
            pts = [(.040, 0, .1745), (.078, 0, .1595), (.104, 0, .131), (.1205, 0, .090), (.1265, 0, .064)]
            tube(b, [V(p) for p in pts], [.0030, .0045, .0050, .0045, .0035], segs=4, mat=G)
    # big loops around the hand: they leave the wrist side free
    def circ(R_, cz, nrm, r, mat=G, n=28):
        torus(b, R_, r, aim((0, 0, cz), V((0, 0, cz)) + V(nrm)), 7, n, mat)
    t = math.radians(38)
    if not broken:
        circ(.182, .020, (0, -math.sin(t), math.cos(t)), .0085)
    else:
        m = aim((0, 0, .02), V((0, 0, .02)) + V((0, -math.sin(t), math.cos(t))))
        pts = [m @ V((.182 * math.cos(a), .182 * math.sin(a) * (1 - .2 * max(0, math.sin(a * .5)) ** 6), .05 * max(0, math.sin(a * .5)) ** 8)) for a in
               (math.radians(d) for d in range(40, 331, 12))]
        tube(b, pts, .0085, segs=7, mat=G)
        ball(b, pts[-1], .0095, "heat", 7)
        ball(b, pts[0], .0095, "heat", 7)
    circ(.156, .058, (math.sin(t) * .75, math.sin(t) * .55, math.cos(t)), .0075)
    # meridian bars from the block to the pommel: knuckle bow and two side bars
    for a, r_ in ((-90, .186), (-18, .180), (198, .180)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(.020, .188), (.085, .182), (.150, .118), (r_, .020), (.158, -.085), (.090, -.150), (.022, -.176)]
        L = bezier([(r * c, r * s, z) for r, z in pts], 3)
        tube(b, L, [.0072 + .0025 * math.sin(math.pi * i / (len(L) - 1)) for i in range(len(L))], segs=6, mat=G)
        ball(b, (r_ * c, r_ * s, .020), .0135, BR, 9)
    # grip: leather with brass wire
    b.lathe([(.0190, -.132), (.0225, -.075), (.0210, 0), (.0230, .070), (.0200, .165)], segs=12, mat="leather", caps=(False, False))
    for i in range(12):
        ring(b, T(0, 0, -.118 + i * .0165) @ R("X", 9), [(.0205, -.0035), (.0250, 0), (.0205, .0035)], BR if i % 3 == 0 else "leather", 12)
    ring(b, T(0, 0, -.136), [(.020, -.008), (.029, -.005), (.029, .005), (.020, .008)], G, 12)
    # pommel: faceted pear with a finial
    b.lathe([(0, -.236), (.0085, -.230), (.0085, -.220), (.020, -.212), (.033, -.186), (.031, -.164), (.020, -.146), (.017, -.138)], segs=10, mat=G, caps=(False, False), smooth=20)


def rapier(b, broken=False):
    with b.bone("socket_weapon_R"), b.at(M_RAPIER):
        rapier_model(b, broken)


PARTS = {"torso": torso, "head": head, "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r, "coat": coat, "rapier": rapier,
         "head_broken": lambda b: head(b, True), "torso_broken": lambda b: torso(b, True), "coat_broken": lambda b: coat(b, True),
         "rapier_broken": lambda b: rapier(b, True)}

ASSETS = {
    "blue_rapier": Asset(parts=PARTS, bones=BONES, soft={"jabot": ["jabot_1", "jabot_2"],
                               **{c: [f"{c}_{i}" for i in range(1, n + 1)] for c, n in (("coat_L", 4), ("coat_R", 4), ("coat_C", 4), ("coat_side_L", 3), ("coat_side_R", 3))}}, budget=80000, size=(None, None, 4.0), ao=.30),
    "blue_rapier_weapon": Asset(build=rapier_model, budget=6000, ao=.15),
}
