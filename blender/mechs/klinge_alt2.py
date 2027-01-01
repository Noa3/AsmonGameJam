"""Klinge, armour set alt2 "Lancer loot": the duellist wears parts of the steam lancers he has beaten.

The idea to remember: a noble knight in pieces of a locomotive. Two big round lancer shields stand in front of the shoulders,
the breast is the front of a small boiler, and the blue crystal burns where the fire door used to be. Black iron is loot and
keeps its colour; ivory, gold and cloth are the work of his own workshop (the three recolourable groups, about half of the
visible surface).
What tells the story: the door frame and the hinge are still there, one horn of the helm is sawn off and capped, the left
shield lost a segment so that the arm can rise, enemy marks are filed off, nothing fits without a hand-made bracket, a weld
bead or a strap, no two bolts match, a tow chain serves as belt, and the beaten lancers are counted in tally strokes.

Design: docs/concepts/alt_klinge.jpg (C), shapes of blender/enemies/grunt.py. Skeleton, connectors, cape, weapons, loose
plates and the seats of the six trophy mounts are those of klinge.py. Functions named *_r are written for the left side and
mirrored by build_class.py.

The left shield is fixed (bone shoulder.L) because the trophy seat of the shoulder sits on it. The right shield and its lames
hang on upper_arm.R: a sword stroke lifts them with the arm instead of driving the arm through the disc.
"""
import math

from mathutils import Vector as V

import klinge as K
import klinge_alt1 as A
from aegis import emblems as E
from aegis import hull as HL
from aegis.geo import R, T, aim, bezier, body_surf, lerp, linspace, net, pl, smooth_fn, superellipse, wrap
from aegis.hull import pad
from aegis.mech import ball_joint, feather, hand, nozzle
from aegis.rig import KLINGE as SP, connector
from klinge_alt1 import Sheet, armour, hinge, riv, skin, strap, tent

G, IV, RED = "gold", "ivory", "cloth_red"                            # workshop: recolourable
IR, GN, DK, ST, BR = "black_iron", "gun", "dark", "steel", "brass"    # loot and machine: fixed
LE, ML, BO, TE, OAK = "leather", "mail", "bone", "temper", "oak"
hit = K.hit


def cos(a):
    return math.cos(math.radians(a))


def sin(a):
    return math.sin(math.radians(a))


# ================================================================== kit
def band(b, rings, mats, loop=False, bevel=0.0, smooth=35, tears=False):
    """Closed section swept along rings; mats: one surface per side of the section, or one name. Always faces outwards."""
    n, m = len(rings[0]), len(rings)
    vs, fs, fm = [V(p) for r in rings for p in r], [], []
    for i in range(m if loop else m - 1):
        j = (i + 1) % m
        for k in range(n):
            q = (k + 1) % n
            fs.append([i * n + k, i * n + q, j * n + q, j * n + k])
            fm.append(mats if isinstance(mats, str) else mats[k])
    if not loop:
        fs += [list(range(n))[::-1], [(m - 1) * n + k for k in range(n)]]
        fm += [mats if isinstance(mats, str) else mats[0]] * 2
    c = vs[0]
    if sum((vs[f[0]] - c).dot((vs[f[i]] - c).cross(vs[f[i + 1]] - c)) for f in fs for i in range(1, len(f) - 1)) < 0:
        fs = [f[::-1] for f in fs]
    pc = b.add(vs, fs, fm, bevel=bevel, smooth=smooth)
    pc["armour"] = tears
    return pc


def bar(b, pts, nrm, w, t, mat=GN, bevel=.003, tears=False):
    """Forged flat iron of width 2w and thickness t along pts; nrm (vector or nrm(i)) is its outer side."""
    P = [V(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = V(nrm(i) if callable(nrm) else nrm)
        n = (n - d * n.dot(d)).normalized()
        s = d.cross(n)
        rings.append([p - s * w, p + s * w, p + s * w + n * t, p - s * w + n * t])
    return band(b, rings, mat, bevel=bevel, smooth=25, tears=tears)


def bolt(b, m, r=.012, mat=ST, h=.7, n=6):
    """Hexagon or square bolt head."""
    with b.at(m):
        b.lathe([(r, -.003), (r, r * h)], segs=n, mat=mat, caps=(False, True), smooth=10)


def mixed(b, places, r=.012, seed=0):
    """Bolts from a box of leftovers: hexagon, square and round heads in four metals."""
    for i, m in enumerate(places):
        k = (i * 7 + int(seed) * 3) % 5
        if k in (0, 3):
            bolt(b, m, r * 1.05, ST if k else BR, .7)
        elif k == 1:
            bolt(b, m @ R("Z", 20 * i), r * .95, GN, .9, 4)
        else:
            riv(b, m, r * 1.05, GN if k == 4 else G)


def weld(b, pts, r=.0075, step=.017, mat=TE):
    """Weld bead: a row of flat drops."""
    P, out, acc, dist = [V(p) for p in pts], [], 0.0, 0.0
    for a, c in zip(P, P[1:]):
        d = (c - a).length
        while acc <= dist + d:
            out.append(a.lerp(c, (acc - dist) / max(d, 1e-9)))
            acc += step
        dist += d
    b.tube(out, [r * ((1.15, .72, 1.0, .66)[i % 4]) for i in range(len(out))], segs=4, mat=mat)
    b.pieces[-1]["smooth"] = 60


def chain(b, pts, w=.024, L=.074, r=.0085, mat=ST):
    """Tow chain: closed links, each turned by 90 degrees."""
    P, dist, acc, k, side = bezier(pts, 10), 0.0, 0.0, 0, V((0, 0, 1))
    for a, c in zip(P, P[1:]):
        d = (c - a).length
        t = (c - a).normalized()
        while acc <= dist + d:
            o = a.lerp(c, (acc - dist) / d)
            side = (side - t * side.dot(t)).normalized()
            x = side if k % 2 else t.cross(side)
            nn = t.cross(x)
            rings = []
            for u, v in ((.5, 0), (.33, .92), (-.33, .92), (-.5, 0), (-.33, -.92), (.33, -.92)):
                q, e = o + t * u * L + x * v * w, (t * u * L * 1.2 + x * v * w).normalized()
                rings.append([q + e * r, q + nn * r, q - e * r, q - nn * r])
            band(b, rings, mat if k % 5 else GN, loop=True, smooth=50)
            acc += L - 2.5 * r
            k += 1
        dist += d


def wheel(b, r, w, a0=0, a1=360, spokes=6, tyre=G, mat=GN, seg=15, pin=None):
    """Driving wheel in the current frame: axle and face +Z. a0..a1 (degrees) is what is left of its rim."""
    full, h = a1 - a0 >= 360, w / 2
    n = max(4, round((a1 - a0) / seg))

    def pt(a, q, z):
        return V((q * cos(a), q * sin(a), z))

    def sec(a):
        return [pt(a, r * .80, -h), pt(a, r * 1.055, -h), pt(a, r * 1.055, -h * .45), pt(a, r, -h * .35), pt(a, r * .985, h), pt(a, r * .875, h), pt(a, r * .80, h * .45)]
    band(b, [sec(a0 + (a1 - a0) * i / n) for i in range(n if full else n + 1)], [mat, tyre, tyre, tyre, tyre, mat, mat], loop=full, smooth=32)
    for i in range(spokes):
        a = a0 + (a1 - a0) * (i / spokes if full else (i + .5) / spokes)
        d, e = V((cos(a), sin(a), 0)), V((-sin(a), cos(a), 0))
        rings = [[d * q + e * (hw * x) + V((0, 0, hz * y)) for x, y in ((-1, -.5), (0, -1), (1, -.5), (1, .5), (0, 1), (-1, .5))] for q, hw, hz in ((r * .20, r * .085, h * .85), (r * .83, r * .055, h * .55))]
        b.loft(rings, mat=mat, caps=(False, False), smooth=50)
    b.lathe([(r * .27, -h), (r * .27, h * 1.05), (r * .22, h * 1.35), (r * .14, h * 1.35), (r * .12, h * 1.9), (0, h * 2.0)], segs=12, mats=[mat, mat, tyre, GN, ST], caps=(False, False), smooth=30)
    if pin is not None:                   # crank pin with its boss, balance weight opposite
        with b.at(T(*pt(pin, r * .52, 0))):
            b.lathe([(r * .15, -h * .3), (r * .15, h * 1.15), (r * .10, h * 1.3), (r * .10, h * 2.3), (0, h * 2.3)], segs=8, mats=[mat, mat, BR, BR], caps=(False, False), smooth=30)
        band(b, [[pt(pin + 180 + x, r * .50, h * .1), pt(pin + 180 + x, r * .84, h * .1), pt(pin + 180 + x, r * .84, h * .8), pt(pin + 180 + x, r * .50, h * .8)] for x in (-32, -11, 11, 32)], mat, smooth=25)


def poly(f, corners):
    """Faceted version of a body surface: straight between the given angles."""
    cs = sorted(corners)
    cs.append(cs[0] + 360)

    def g(a, s, off=0.0):
        x = (a - cs[0]) % 360 + cs[0]
        i = next(k for k in range(len(cs) - 1) if cs[k] <= x <= cs[k + 1] + 1e-9)
        return f(cs[i], s, off).lerp(f(cs[i + 1], s, off), (x - cs[i]) / (cs[i + 1] - cs[i]))
    g.corners = cs
    return g


def cols(g, a0, a1, more=()):
    """Columns of a plate from a0 to a1 on `poly`: every corner in between, plus extra shares."""
    c = {q + 360 * k for q in g.corners for k in (-1, 0, 1)}
    return sorted({0.0, 1.0, *more, *(round((q - a0) / (a1 - a0), 6) for q in c if a0 + 3 < q < a1 - 3)})


def boiler(b, P, us, vs, mat=IR, **kw):
    """Plate of cut boiler iron: worn chamfers, no engraved line. Tears like armour, whatever metal it is."""
    n0 = len(b.pieces)
    sh = skin(b, P, us, vs, mat=mat, **{**dict(inlay=False, bevel=.004, smooth=22, t=.024, rivet_mat=GN), **kw})
    armour(b, n0)
    return sh


def seam(b, sh, p0, p1, n, w=.019, mat=GN):
    """Lap seam of a boiler: a strap over the joint with a row of rivets."""
    c = sh.cut([p0, p1])
    nn = [sh.n(*q) for q in c]
    bar(b, [sh.p(*q) for q in c], lambda i: nn[i], w, .007, mat, bevel=.002, tears=True)
    n0 = len(b.pieces)
    for i in range(n):
        t = (i + .5) / n
        riv(b, sh.m(lerp(p0[0], p1[0], t), lerp(p0[1], p1[1], t), .006), .0100, (IR, GN, ST)[(i * 2) % 3])
    armour(b, n0)


def filed(b, sh, u, v, du, dv):
    """Place where an enemy mark was ground off: a dull hollow, the bright strokes of the file, a last bit of the old paint."""
    o = [(u + du * k * cos(a), v + dv * k * sin(a)) for a, k in zip(range(0, 360, 36), (1, .78, 1.10, .9, 1.04, .84, 1.12, .80, 1.06, .88))]
    vs = [sh.p(u, v, .0026)] + [sh.p(*q, .0016) for q in o]
    f = [[0, i + 1, (i + 1) % 10 + 1] for i in range(10)]
    n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
    b.add(vs, f if n.dot(sh.n(u, v)) > 0 else [q[::-1] for q in f], GN, smooth=60)["armour"] = True
    for k, x0, x1, w in ((-.82, -.30, .42, .0020), (-.60, -.80, .55, .0034), (-.40, -.55, .86, .0022), (-.18, -1.02, .35, .0036), (.02, -.45, 1.05, .0026), (.20, -.95, .70, .0038), (.42, -.50, .92, .0022), (.62, -.78, .30, .0032), (.84, -.25, .52, .0020)):
        sh.line(b, [(u + du * x0, v + dv * (k - .16)), (u + du * x1, v + dv * (k + .10))], [(0, .0005), (.35, w), (1, .0005)], ST, off=.0042)
    sh.line(b, [(u - du * .66, v + dv * .70), (u - du * .20, v + dv * .98), (u + du * .30, v + dv * .92)], [(0, .001), (.5, .0055), (1, .002)], BO, off=.0036)


def tally(b, sh, u, v, du, dv, n, mat=GN, w=.0042):
    """Strokes in fives, one for every beaten lancer."""
    for i in range(n):
        g, k = divmod(i, 5)
        u0 = u + du * (g * 5.6 + k)
        if k < 4:
            sh.line(b, [(u0, v + dv * .06 * (k % 3)), (u0 - du * .12, v + dv * (1 - .07 * (k % 2)))], [(0, w * .7), (.5, w), (1, w * .5)], mat)
        else:
            sh.line(b, [(u0 - du * 4.6, v + dv * .78), (u0 - du * .5, v + dv * .22)], [(0, w * .6), (.5, w), (1, w * .5)], mat, off=.0022)


# ------------------------------------------------------------------ the round shield of the lancer
class Disc(Sheet):
    """Domed round shield in its own frame: face +Z, +X away from the body, +Y up. cut = (angle, distance) of a sawn off segment."""

    def __init__(self, R0, dome, cut=None, dents=(), seam=292.5, r0=.06, n=32):
        self.R0, self.dome, self.cutter, self.dents, self.seam, self.r0 = R0, dome, cut, dents, seam, r0
        an = [seam + 360 * i / n for i in range(n + 1)]
        if cut:
            half = math.degrees(math.acos(cut[1] / R0))
            for q in (cut[0] - half, cut[0] + half):
                q = (q - seam) % 360 + seam
                an = [a for a in an if abs(a - q) > 4.5 or a in (an[0], an[-1])] + [q]
        self.an = sorted(an)
        super().__init__(self.at, [(a - seam) / 360 for a in self.an], [0, .22, .48, .74, 1])

    def rf(self, a):
        if self.cutter:
            c = cos(a - self.cutter[0])
            if c > 0:
                return min(self.R0, self.cutter[1] / max(c, 1e-6))
        return self.R0

    def h(self, x, y):
        z = self.dome * (1 - (x * x + y * y) / self.R0 ** 2)
        return z - sum(d * math.exp(-((x - p) ** 2 + (y - q) ** 2) / (w * w)) for p, q, d, w in self.dents)

    def pt(self, a, r, off=0.0):
        x, y = r * cos(a), r * sin(a)
        return V((x, y, self.h(x, y) + off))

    def at(self, u, v):
        a = self.seam + 360 * u
        return self.pt(a, lerp(self.r0, self.rf(a), v))

    def uv(self, x, y):
        a = (math.degrees(math.atan2(y, x)) - self.seam) % 360 + self.seam
        return (a - self.seam) / 360, (math.hypot(x, y) - self.r0) / (self.rf(a) - self.r0)

    def path(self, b, pts, w, mat, off=.0016):
        """Straight painted stroke between points in metres."""
        q = []
        for p0, p1 in zip(pts, pts[1:]):
            n = max(2, round(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / .035))         # short steps: u, v are polar
            q += [self.uv(lerp(p0[0], p1[0], i / n), lerp(p0[1], p1[1], i / n)) for i in range(n)]
        self.line(b, q + [self.uv(*pts[-1])], w, mat, off=off)

    def scar(self, b, x0, y0, x1, y1, w=.008):
        self.gash(b, self.uv(x0, y0), self.uv(x1, y1), w)

    def sector(self, b, a, c, mat):
        """Skin of the shield from angle a to c (both on columns, counter-clockwise)."""
        ua = ((a - self.seam) % 360) / 360
        uc = ua + (c - a) / 360
        k = [q for u in self.us for q in (u, u + 1) if ua - 1e-6 <= q <= uc + 1e-6]
        us = sorted({round(min(max((q - ua) / (uc - ua), 0), 1), 6) for q in k})
        return skin(b, lambda u, v: self.at(lerp(ua, uc, u), v), us, self.vs, mat=mat, t=.014, trim=0, walls="", back=False, smooth=50, inlay=False)

    def rim(self, b, mat=G, bolts=11):
        def p(a, q, z):
            return V((q * cos(a), q * sin(a), self.h(q * cos(a), q * sin(a)) + z))
        rings = []
        for a in self.an[:-1]:
            q = self.rf(a)
            rings.append([p(a, q - .036, -.002), p(a, q - .030, .013), p(a, q + .002, .015), p(a, q + .011, -.004), p(a, q + .002, -.034), p(a, q - .032, -.034)])
        band(b, rings, [mat, mat, mat, mat, GN, GN], loop=True, smooth=45, tears=True)
        n0 = len(b.pieces)
        mixed(b, [T(*p(a, self.rf(a) - .015, .012)) for a in (self.seam + 360 / bolts * (i + .4) for i in range(bolts))], .0105, 1)
        armour(b, n0)

    def boards(self, b, n=6, off=-.020):
        """Body of the shield: oak boards, seen from behind and through torn iron; two iron bars across."""
        def reach(x, s):
            y = self.R0
            while y > 0 and math.hypot(x, y) > self.rf(math.degrees(math.atan2(s * y, x))) - .012:
                y -= .008
            return s * y
        xs = linspace(-self.R0 + .03, self.R0 - .03, n + 1)
        for i in range(n):
            ends = [(x, reach(x, -1), reach(x, 1)) for x in (xs[i], xs[i + 1])]
            for z, fs in ((off - .005 * (i % 2), [[2, 3, 1, 0], [4, 5, 3, 2]]), (off + .004, [[0, 1, 3, 2], [2, 3, 5, 4]])):
                b.add([V((x, lerp(lo, hi, t), self.h(x, lerp(lo, hi, t)) + z)) for t in (0, .5, 1) for x, lo, hi in ends], fs, OAK, smooth=50)
        for y in (-.155, .165):
            bar(b, [V((x, y, self.h(x, y) + off - .001)) for x in (-.33, 0, .28)], (0, 0, -1), .020, .010, GN, bevel=0)

    def straps(self, b, angles, r0=.085, mat=GN):
        for i, a in enumerate(angles):
            r1 = self.rf(a) - .030
            bar(b, [self.pt(a, lerp(r0, r1, t), -.002) for t in (0, .5, 1)], (0, 0, 1), .0175, .012, mat, bevel=.0025, tears=True)
            n0 = len(b.pieces)
            mixed(b, [T(*self.pt(a, lerp(r0, r1, t), .010)) for t in (.16, .86)], .0095, i)
            armour(b, n0)

    def boss(self, b, k=1.0, spike=.0):
        """Turned boss of the lancer with the stub of its spike."""
        with b.at(T(0, 0, self.h(0, 0) - .012)):
            b.lathe([(.108 * k, .0), (.108 * k, .016), (.096 * k, .026), (.082 * k, .024), (.078 * k, .046), (.056 * k, .078), (.030 * k, .092), (.026 * k, .104)], segs=18, mats=[GN, GN, GN, G, G, G, GN], caps=(False, True), smooth=40)
            b.pieces[-1]["armour"] = True
            if spike:
                b.lathe([(.022 * k, .100), (.019 * k, .100 + spike * .6), (.006, .100 + spike)], segs=7, mat=ST, caps=(False, True), smooth=30)
            n0 = len(b.pieces)
            mixed(b, [T(.096 * k * cos(a), .096 * k * sin(a), .024) for a in range(20, 380, 60)], .0085, 2)
            armour(b, n0)


GLYPH = {"I": (.46, [(0, 0, 0, 1)]), "V": (.86, [(-.30, 1, 0, 0), (0, 0, .30, 1)]), "X": (.86, [(-.28, 0, .28, 1), (-.28, 1, .28, 0)])}


def numeral(b, disc, text, cx, cy, size, rot=0, mat=BO, face=1, w=.0075):
    """Faded Roman number of the regiment. face=-1 for parts that the build mirrors."""
    x0 = -sum(GLYPH[c][0] for c in text) / 2
    for k, c in enumerate(text):
        x0 += GLYPH[c][0] / 2
        for j, (ax, ay, bx, by) in enumerate(GLYPH[c][1]):
            p = []
            for gx, gy in ((ax, ay), (bx, by)):
                x, y = (x0 + gx) * size * face, (gy - .5) * size
                p.append(V((cx + x * cos(rot) - y * sin(rot), cy + x * sin(rot) + y * cos(rot))))
            m0, m1 = ((.44, .56) if (k + j) % 2 else (.70, .78))         # worn through in the middle
            disc.path(b, [p[0], p[0].lerp(p[1], m0)], [(0, w), (.6, w * .9), (1, w * .35)], mat)
            disc.path(b, [p[0].lerp(p[1], m1), p[1]], [(0, w * .4), (.5, w), (1, w * .8)], mat)
        x0 += GLYPH[c][0] / 2


# ================================================================== helm
def prow_surf():
    """Frog-mouth of the lancer: a keel in front, round behind."""
    rows = smooth_fn([(3.985, .152, .200, .150), (4.05, .190, .268, .180), (4.13, .216, .322, .196), (4.20, .228, .354, .206), (4.27, .232, .370, .212)])

    def f(a, z, off=0.0):
        rx, rf, rb = rows(z)
        x, y = superellipse(a, rx + off, rf + off, rb + off, 1.48 if cos(a) > 0 else 2.2)
        return V((x, y - .01, z))
    return f


def neck(b):
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        b.lathe([(.143, 3.935), (.118, 3.965), (.112, 4.12)], segs=20, mat=DK, caps=(False, False))
        for i in range(4):
            z = 3.975 + i * .033
            with b.at(T(0, .018, 0)):
                b.lathe([(.116, z), (.134, z + .007), (.134, z + .017), (.116, z + .024)], segs=20, mat="rubber", caps=(False, False))
        for s in (-1, 1):
            b.hose([(s * .125, -.03, 3.95), (s * .145, -.055, 4.02), (s * .115, -.10, 4.10)], .016, segs=6, mat=BR, n=4)
            b.piston((s * .09, .135, 3.94), (s * .10, .12, 4.13), r=.017, segs=8)


def helm(b):
    """Ivory skull of a knight behind the black frog-mouth of a lancer."""
    H, W = K.head_surf(), prow_surf()
    neck(b)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.030) for a in range(0, 360, 20)] for s in (4.05, 4.12, 4.22, 4.32, 4.42, 4.50)], mat=DK)
        with b.expose(.1):
            HL.rib(b, H, 4.14, 60, 300, -.036, w=.042, h=.011, n=8, mat=GN)
            HL.rib(b, H, 4.39, 70, 290, -.034, w=.036, h=.009, n=8, mat=GN)
            HL.cable(b, H, [(124, 4.06), (134, 4.14), (128, 4.30)], .010, -.012)
            HL.pipe(b, H, [(226, 4.06), (222, 4.18), (228, 4.34)], .010, -.010, mat=BR)
            HL.pipe(b, H, [(-62, 4.05), (-54, 4.15), (-60, 4.24)], .010, -.006, mat="copper")
        hit(b, H, 40, 4.44, .115, .065, -20)
        hit(b, H, 214, 4.36, .125, .070, 40)
        hit(b, W, -62, 4.14, .105, .060, 62, 2)
        front, back_ = skull(b, H)
        prow(b, H, W)
        horns(b)
        crest(b, front, back_)


def skull(b, H):
    back_ = skin(b, wrap(H, (80, 280), 4.535, [(0, 4.30), (.10, 4.235), (.2, 4.17), (.5, 4.115), (.8, 4.17), (.9, 4.235), (1, 4.30)], .004), linspace(0, 1, 11), [0, .22, .48, .76, 1],
                 t=.020, trim=.014, sides="B", rise=.005, smooth=50, rivets=[(.16, .84), (.34, .86), (.66, .86), (.84, .84)], rivet_r=.008)
    NP = body_surf([(3.97, 3.97, .200, .2, .232, 0, -.005), (4.06, 4.06, .196, .2, .222, 0, -.005), (4.18, 4.18, .194, .2, .216, 0, -.005)], n=2.3)
    for z0, z1, o in ((4.180, 4.100, .004), (4.115, 4.042, .008)):
        boiler(b, wrap(NP, (98, 262), z0, [(0, z1 + .040), (.25, z1 + .012), (.5, z1), (.75, z1 + .012), (1, z1 + .040)], lambda u, v, o=o: o + .012 * v), 9, 2, t=.015, trim=.012, sides="B",
               bevel=0, smooth=50, rivets=[(.10, .45), (.5, .45), (.90, .45)], rivet_r=.009)
    brow = [(0, 4.338), (.25, 4.330), (.42, 4.326), (.5, 4.304), (.58, 4.326), (.75, 4.330), (1, 4.338)]
    front = skin(b, wrap(H, (-98, 98), 4.535, brow, lambda u, v: .010 + .020 * v * v + .030 * tent(u, .5, .12) * v ** 1.5), [0, .09, .2, .31, .42, .5, .58, .69, .8, .91, 1], [0, .22, .48, .76, 1],
                 bevel=.003, t=.024, trim=.016, sides="B", rise=.007, smooth=40)
    front.gash(b, (.64, .46), (.80, .62), .0065)
    front.gash(b, (.68, .36), (.79, .47), .004)
    b.lathe([(.108, 4.508), (.090, 4.534), (.050, 4.550), (0, 4.556)], segs=14, mat=IV, caps=(False, False), smooth=60)
    b.pieces[-1]["armour"] = True
    # pivots: odd nuts on gilded washers
    for s in (-1, 1):
        with b.at(T(s * .236, .012, 4.300) @ R("Y", 90 * s)):
            b.lathe([(.046, -.03), (.046, .010), (.038, .016), (.026, .016)], segs=12, mats=[GN, G, G], caps=(False, True), smooth=30)
            bolt(b, T(0, 0, .016), .024, ST if s > 0 else BR, .6)
    return front, back_


def prow(b, H, W):
    """Eye slit, the looted frog-mouth with its gilded lip, breaths on the right, the workshop's plate on the left cheek."""
    with b.hidden():
        b.plate(wrap(H, (-88, 88), 4.365, 4.17, -.026), us=11, vs=2, t=.008, mat="rubber", bevel=0, back=False, smooth=60)
    for s in (-1, 1):
        b.plate(wrap(H, (s * 7, s * 50), [(0, 4.300), (1, 4.320)], [(0, 4.266), (.4, 4.268), (1, 4.300)], -.012), us=5, vs=2, t=.006, mat="glow", bevel=0, back=False, flip=s < 0)
    top = pl([(-104, 4.296), (-50, 4.262), (0, 4.236), (50, 4.262), (104, 4.296)])
    us = [0, .09, .19, .29, .39, .46, .5, .54, .61, .71, .81, .91, 1]
    pr = boiler(b, wrap(W, (-104, 104), [(u, top(lerp(-104, 104, u))) for u in us], [(0, 4.125), (.16, 4.060), (.5, 3.985), (.84, 4.060), (1, 4.125)], .004), us, [0, .30, .62, .84, 1], bevel=.003, t=.022,
                trim=.013, sides="BLR", smooth=34)
    seam(b, pr, (.5, .10), (.5, .90), 4, .0115)
    an = linspace(-104, 104, 19)
    band(b, [[W(a, top(a) - .012, .002), W(a, top(a) - .008, .013), W(a, top(a) + .007, .011), W(a, top(a) + .011, -.016), W(a, top(a) - .010, -.020)] for a in an], G, smooth=45, tears=True)
    m = len(an)                           # shelf behind the lip: nobody looks into the chin from above
    b.add([W(a, top(a) - .004, -.016) for a in an] + [H(a, 4.215, -.020) for a in an], [[i, i + 1, m + i + 1, m + i] for i in range(m - 1)], DK, smooth=60)
    pr.gash(b, (.15, .24), (.34, .31), .0055)
    for i in range(5):                    # breaths, cut with the torch: a deep slot between raised lips
        u, v0 = .380 - .052 * i, .34 + .03 * (i % 2)
        q0, q1 = pr.p(u, v0, .003), pr.p(u, .74, .003)
        nn, sd = pr.n(u, .55), (pr.p(u + .01, .55) - pr.p(u - .01, .55)).normalized()
        for x, w, h, mat in ((-.0100, .0032, .0055, ST), (.0100, .0032, .0055, ST), (0, .0072, .0015, "rubber")):
            bar(b, [q0 + sd * x, q0.lerp(q1, .5) + sd * x + nn * (pr.p(u, (v0 + .74) / 2, .003) - q0.lerp(q1, .5)).dot(nn), q1 + sd * x], nn, w, h, mat, bevel=0, tears=True)
    cheek = skin(b, wrap(W, (12, 86), [(0, 4.212), (.35, 4.226), (1, 4.244)], [(0, 4.062), (.30, 4.052), (.75, 4.088), (1, 4.130)], lambda u, v: .017 + .005 * sin(180 * v)), [0, .22, .45, .7, 1], [0, .5, 1],
                 bevel=.003, t=.016, trim=.012, rise=.004, smooth=42, inlay=False)
    mixed(b, [cheek.m(*c) for c in ((.09, .15), (.50, .13), (.91, .16), (.10, .84), (.52, .87), (.90, .82))], .0095, 1)
    cheek.gash(b, (.26, .36), (.72, .60), .0075)


def keratin(b, P, rr, segs=10):
    """Horn along P: the grain runs lengthwise, because the texture is stretched along the tube."""
    vs, uv, nrm, L = [], [], None, 0.0
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = V((0, .3, -1)) if nrm is None else nrm
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        L += (p - P[i - 1]).length if i else 0
        for k in range(segs + 1):
            a = 360 * (k % segs) / segs
            vs.append(p + (nrm * cos(a) + bi * sin(a)) * rr[i])
            uv.append((.30 * k / segs, L * .16))
    m = segs + 1
    fs = [[i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k] for i in range(len(P) - 1) for k in range(segs)]
    b.add(vs, fs, BO, smooth=70, puv=uv, psize=[None] * len(fs), flat=[True] * len(fs))


def horns(b):
    """The left horn is whole; the right one was sawn off, capped with gilded brass and carries a red favour."""
    horn = smooth_fn([(0, .205, .005, 4.392, .054), (.2, .300, .012, 4.400, .052), (.4, .392, -.004, 4.438, .045), (.6, .448, -.050, 4.520, .035), (.8, .462, -.125, 4.640, .021), (1, .428, -.215, 4.790, .002)])
    for s in (1, -1):
        n = 13 if s > 0 else 5
        q = [horn((1 if s > 0 else .30) * i / (n - 1)) for i in range(n)]
        P = [V((x * s, y, z)) for x, y, z, _ in q]
        keratin(b, P, [r * (1.05 if i % 2 else .96) if i < 7 else r for i, (*_, r) in enumerate(q)])
        with b.at(aim(P[0] - (P[1] - P[0]).normalized() * .03, P[1])):
            b.lathe([(.074, 0), (.074, .028), (.066, .036), (.058, .036), (.058, .062), (.050, .068)], segs=12, mats=[GN, GN, G, G, G], caps=(False, False), smooth=30)
            mixed(b, [T(.066 * cos(a), .066 * sin(a), .034) for a in (20, 110, 200, 290)], .0085)
    with b.at(aim(P[-1] - (P[-1] - P[-2]).normalized() * .030, P[-1] + (P[-1] - P[-2]))):
        b.lathe([(.049, -.006), (.054, .0), (.054, .012), (.050, .016), (.050, .044), (.044, .054), (.018, .058), (.018, .068), (0, .071)], segs=14, mats=[G, G, G, G, G, G, BR, BR], caps=(False, False), smooth=32)
    e = P[-2]
    for p2, p3, w in (((-.045, .075, -.115), (-.030, .170, -.300), .030), ((-.010, .100, -.090), (.010, .215, -.215), .026)):
        strap(b, bezier([e + V((0, .052, .020)), e + V((-.02, .070, -.030)), e + V(p2), e + V(p3)], 3), lambda p: (-.55, .2, .5), w, .004, mat=RED)
    with b.at(aim(e - (P[-1] - e).normalized() * .016, P[-1])):
        b.lathe([(.053, -.018), (.061, -.008), (.061, .010), (.053, .020)], segs=10, mat=RED, caps=(False, False))


def crest(b, front, back_):
    """Iron hoop that carries the horns, notched comb, three gilded feathers: still the crest of Klinge."""
    H = K.head_surf()
    rg = [(front.p(.5, v), front.n(.5, v)) for v in (.92, .76, .56, .36, .16)] + [(back_.p(.5, v), back_.n(.5, v)) for v in (.10, .28, .46, .64)]
    hc = (.008, .034, .046, .050, .030, .052, .050, .038, .008)
    band(b, [[p + V((-.013, 0, 0)) - n * .006, p + V((.013, 0, 0)) - n * .006, p + V((.0055, 0, 0)) + n * h, p + V((-.0055, 0, 0)) + n * h] for (p, n), h in zip(rg, hc)], G, bevel=.002, smooth=30, tears=True)
    side = [(4.33, .012), (4.42, .012), (4.49, .012), (4.527, .012)]
    pts = [H(-90, *q) for q in side] + [V((0, 0, 4.570))] + [H(90, *q) for q in side[::-1]]
    strap(b, pts, lambda p: (p.x, 0, max(p.z - 4.36, .02)), .027, .012, mat=GN, studs=(1, 2, 6, 7))
    with b.at(T(0, .045, 4.560) @ R("X", -16)):
        b.lathe([(.040, -.02), (.040, .012), (.030, .020), (.030, .050), (.036, .056), (.036, .070), (.026, .078)], segs=10, mats=[GN, G, G, G, BR, BR], smooth=30)
    root = V((0, .062, 4.620))
    for x, p, w, sd in ((0, [(0, .095, 4.74), (0, .195, 4.885), (0, .375, 4.985)], .062, (0, 1, 0)), (.014, [(.022, .115, 4.70), (.055, .245, 4.800), (.100, .430, 4.850)], .054, (.55, .8, 0)),
                        (-.014, [(-.022, .115, 4.70), (-.055, .245, 4.800), (-.100, .430, 4.850)], .054, (-.55, .8, 0))):
        feather(b, [root + V((x, 0, 0))] + p, w, thick=.012, notches=6, n=6, side=sd)


# ================================================================== torso
CZ, RING = 3.606, .292                                                # height of the boiler axis, radius of the smokebox ring
BM = T(0, -.392, CZ) @ R("X", 90)                                     # boiler frame: x = left, y = up, z = forward


def torso(b):
    with b.bone("spine_upper"):
        w0 = len(b.wounds)
        A.chest_frame(b)                                              # machine, cockpit pad, mail at the armpits, throat
        del b.wounds[w0:]
        C = K.chest_surf()
        hit(b, C, 64, 3.68, .170, .100, -30)
        hit(b, C, -70, 3.44, .150, .085, 35)
        hit(b, C, 208, 3.63, .160, .100, -50)
        boiler_front(b)
        for s in (1, -1):
            breast(b, s)
        collar(b)
        back(b)
    with b.bone("hatch"):
        hatch(b)
    with b.bone("spine_lower"):
        waist(b)
    with b.bone("pelvis"):
        hips(b)


def boiler_front(b):
    """Front ring of the locomotive: drum, bolted flange, frame and hinge of the lost fire door."""
    with b.at(BM):
        rows = [(RING - .018, -.215), (RING - .018, -.095), (RING - .008, -.090), (RING - .008, -.066), (RING - .018, -.061), (RING - .018, -.040), (RING, -.036), (RING, .002), (RING - .008, .010),
                (.250, .010), (.246, .000), (.240, .000), (.240, .018), (.232, .026), (.208, .026), (.200, .016), (.200, -.040)]
        b.lathe(rows, segs=32, mats=[IR, GN, G, GN, IR, GN, IR, IR, IR, DK, DK, G, G, G, GN, DK], caps=(False, False), smooth=28)
        b.pieces[-1]["armour"] = True
        n0 = len(b.pieces)
        mixed(b, [T((RING - .021) * cos(a), (RING - .021) * sin(a), .009) for a in (24 * (i + .5) for i in range(15)) if not 155 < a < 205], .0155, 3)
        armour(b, n0)
        # hinge of the fire door: knuckles, stubs of the sawn-off straps, a weld that now holds the pin
        for y in (.088, -.088):
            hinge(b, T(-.246, y, .024) @ R("Z", 90), .092, .0150, .052, GN)
            bar(b, [(-.215, y, .027), (-.190, y * .97, .030)], (0, 0, 1), .020, .011, IR, bevel=.003)
        b.cyl((-.246, -.150, .030), (-.246, .150, .030), .0075, segs=6, mat=ST, bevel=0)
        weld(b, [(-.266, -.045, .016), (-.262, 0, .018), (-.266, .045, .016)], .009)
        # latch on the other side
        with b.at(T(.246, .0, .018) @ R("Z", -16)):
            b.box((.060, .092, .020), mat=GN, bevel=.004)
            b.cyl((0, .010, .008), (.004, .100, .040), .0105, .008, segs=6, mat=ST, bevel=0)
            with b.at(T(.004, .104, .041)):
                b.lathe([(.004, -.018), (.018, -.010), (.020, .004), (.010, .018), (0, .020)], segs=8, mat=G, caps=(False, False), smooth=70)
            mixed(b, [T(.016 * s, -.028, .010) for s in (-1, 1)], .0095)
    # saddle between ring and belly, cut out above the trophy seat
    C = K.chest_surf()
    sd = boiler(b, wrap(C, (-36, 36), [(0, 3.405), (.25, 3.382), (.5, 3.375), (.75, 3.382), (1, 3.405)], [(0, 3.300), (.10, 3.304), (.17, 3.340), (.83, 3.340), (.90, 3.304), (1, 3.300)],
                        lambda u, v: .006 + .050 * (1 - v) * tent(u, .5, .7)), [0, .10, .17, .5, .83, .90, 1], 3, mat=GN, trim=.012, sides="B", tmat=G, bevel=0, smooth=40)
    mixed(b, [sd.m(u, .45) for u in (.07, .93)], .0120, 2)


def breast(b, s):
    """Ivory half of the breast, cut out around the boiler ring, over a lower plate of looted iron."""
    C, f = K.chest_surf(), s < 0
    ARC = .0074
    OUT = [(-60, 47, 3.338), (-36, 66, 3.415), (-12, 87, 3.525), (8, 92, 3.640), (28, 86, 3.772), (44, 62, 3.845), (54, 46, 3.866)]
    oa, oz = pl([(p, a) for p, a, _ in OUT]), pl([(p, z) for p, _, z in OUT])

    def P(u, v):
        ph = lerp(-60, 54, u)
        r0 = RING - .006
        return C(s * lerp(r0 * cos(ph) / ARC, oa(ph), v), lerp(CZ + r0 * sin(ph), oz(ph), v), .012 + .036 * sin(180 * min(1, v * 1.06)) ** .8)
    sh = skin(b, P, [0, .10, .22, .36, .50, .62, .76, .88, 1], [0, .26, .52, .78, 1], bevel=.004, t=.030, trim=.021, sides="LRB", flip=f, back=False, smooth=45)
    mixed(b, [sh.m(u, v, .006) for u, v in ((.06, .88), (.30, .90), (.62, .90), (.93, .86))], .0115, s)
    lo = boiler(b, wrap(C, (s * 30, s * 94), [(0, 3.412), (.34, 3.418), (.68, 3.480), (1, 3.560)], [(0, 3.308), (.40, 3.290), (.70, 3.335), (1, 3.420)], lambda u, v: -.006 + .012 * v), [0, .2, .4, .7, 1], 3,
                trim=.014, sides="B", tmat=G, flip=f, bevel=.003)
    if s > 0:
        sh.gash(b, (.66, .30), (.52, .74), .008)
        sh.gash(b, (.56, .36), (.44, .70), .006)
    else:                                 # a lance went in here: steel patch, riveted over it
        n0 = len(b.pieces)
        uc, vc = .50, .50
        nn = sh.n(uc, vc)

        def Q(u, v):
            return P(uc + (u - .5) * -.26, vc + (v - .5) * .40 + .05 * (u - .5)) + nn * .014
        b.plate(Q, us=4, vs=3, t=.018, mat=ST, bevel=.003, back=False, smooth=40)
        mixed(b, [aim(Q(u, v), Q(u, v) + nn) for u, v in ((.12, .14), (.5, .10), (.88, .14), (.12, .86), (.5, .90), (.88, .86))], .0095, 5)
        armour(b, n0)
        lo.gash(b, (.30, .30), (.62, .70), .006)
    # side: mail closed by two straps
    b.plate(wrap(C, (s * 84, s * 136), 3.68, [(0, 3.40), (.5, 3.36), (1, 3.40)], -.016), us=5, vs=3, t=.012, mat=ML, bevel=0, back=False, flip=f, smooth=60)
    for z in (3.595, 3.475):
        strap(b, [C(s * a, z + .0006 * (a - 84), .014) for a in (80, 90, 101, 112, 123, 134)], lambda p: (p.x, p.y * 1.4, 0), .021, buckle_at=2, studs=(0, 5))
    # trapezius
    P2 = net([[(s * .205, .10, 3.925), (s * .225, -.02, 3.925), (s * .19, -.125, 3.905)], [(s * .315, .125, 3.895), (s * .335, -.01, 3.900), (s * .300, -.165, 3.870)],
              [(s * .405, .125, 3.845), (s * .425, -.01, 3.850), (s * .395, -.165, 3.820)]])
    b.plate(P2, bevel=.003, us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, flip=not f)


def collar(b):
    """Rolled neck ring of the lancer between two ivory collar plates."""
    N = body_surf([(3.86, 3.86, .262, .225, .235, 0, .02), (4.05, 4.05, .238, .215, .225, 0, .02)], n=2.4)
    for s in (-1, 1):
        skin(b, wrap(N, (s * 36, s * 174), [(0, 3.962), (.22, 3.985), (.55, 4.024), (1, 4.024)], 3.87), [0, .11, .22, .4, .55, .78, 1], 3, t=.022, trim=.016, sides="TLR", flip=s < 0, smooth=45,
             rivets=[(.10, .45), (.48, .45), (.88, .45)], rivet_r=.010)
    F = body_surf([(3.78, 3.78, .29, .285, .2), (3.90, 3.90, .25, .232, .2), (4.00, 4.00, .235, .205, .2)], n=2.3)
    g = boiler(b, wrap(F, (-44, 44), [(0, 3.948), (.5, 3.922), (1, 3.948)], [(0, 3.845), (.5, 3.815), (1, 3.845)], lambda u, v: .010 + .008 * v), [0, .2, .4, .6, .8, 1], 3, mat=GN, trim=.014, tmat=G, sides="T", bevel=0, smooth=45)
    mixed(b, [g.m(u, .42) for u in (.07, .93)], .011, 4)
    # right: strap over the shoulder; left: clasp of the cape, made of a coupling nut
    strap(b, [(-.318, .165, 3.888), (-.326, .075, 3.916), (-.328, -.015, 3.922), (-.316, -.100, 3.907), (-.302, -.172, 3.882), (-.292, -.236, 3.842), (-.290, -.290, 3.785)],
          lambda p: (0, p.y * 1.3, .30), .024, buckle_at=4, studs=(1, 6))
    with b.at(aim((.300, -.285, 3.805), (.330, -.45, 3.90))):
        b.lathe([(.070, -.03), (.078, 0), (.078, .012), (.066, .022), (.056, .014)], segs=20, mat=G, caps=(False, True))
        b.lathe([(.050, .010), (.050, .036), (.042, .042), (.024, .042), (.024, .020)], segs=6, mat=GN, caps=(False, True), smooth=10)
        bolt(b, T(0, 0, .022), .018, BR, .7, 4)


def back(b):
    """Smooth back with two nozzles; soot and heat colours around them."""
    C = K.chest_surf()
    for s in (1, -1):
        sh = skin(b, wrap(C, (s * 130, s * 177), [(0, 3.79), (1, 3.865)], [(0, 3.50), (.55, 3.44), (1, 3.40)], .004), [0, .28, .55, .8, 1], [0, .33, .66, 1], bevel=.004, t=.030, trim=.020, flip=s < 0, smooth=45, back=False,
                  rivets=[(.16, .2), (.84, .2), (.84, .8)], rivet_r=.011)
        if s > 0:
            sh.gash(b, (.24, .36), (.60, .58), .007)
        else:
            tally(b, sh, .30, .30, .035, .16, 5)
    spine = net([[(.060, .262, 3.88), (0, .300, 3.89), (-.060, .262, 3.88)], [(.085, .318, 3.70), (0, .362, 3.70), (-.085, .318, 3.70)],
                 [(.060, .300, 3.48), (0, .345, 3.47), (-.060, .300, 3.48)], [(.030, .262, 3.33), (0, .290, 3.28), (-.030, .262, 3.33)]])
    sp = boiler(b, spine, [0, .5, 1], [0, .17, .3333, .5, .6667, .85, 1], t=.030, trim=.018, tmat=G, smooth=20)
    mixed(b, [sp.m(u, v, .002) for u, v in ((.30, .40), (.70, .40), (.30, .62), (.70, .62))], .012, 1)
    yoke = net([[(.250, .262, 3.865), (.12, .318, 3.872), (0, .338, 3.875), (-.12, .318, 3.872), (-.250, .262, 3.865)],
                [(.240, .285, 3.795), (.12, .342, 3.790), (0, .362, 3.775), (-.12, .342, 3.790), (-.240, .285, 3.795)]])
    b.plate(yoke, bevel=.005, us=[0, .25, .5, .75, 1], vs=2, t=.026, mat=G, tmat=G, smooth=20, rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_r=.012, rivet_mat=BR)
    for s in (-1, 1):
        p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
        p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
        nozzle(b, aim(p - d * .13, p), .112, .235, segs=16)
        with b.at(aim(p - d * .32, p)):
            b.lathe([(.060, -.03), (.104, .02), (.110, .05), (.110, .12), (.086, .15)], segs=18, mats=[GN, G, "scorched", TE], bevel=.004)
        Hs = net([[(s * .19, .270, 3.72), (s * .29, .285, 3.74), (s * .39, .200, 3.71)], [(s * .20, .350, 3.61), (s * .31, .385, 3.63), (s * .41, .290, 3.60)],
                  [(s * .235, .405, 3.525), (s * .33, .430, 3.515), (s * .415, .350, 3.515)]])
        b.plate(Hs, bevel=.003, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.016, tmat=TE, sides="B", flip=s > 0, smooth=24, inlay=False)


def hatch(b):
    """Ivory disc in the frame of the fire door, the crystal in its middle. Opens with the cockpit."""
    with b.at(BM):
        b.lathe([(.197, -.040), (.197, .006), (.188, .012), (.168, .012), (.164, .008), (.154, .008), (.150, .013), (.06, .020)], segs=28, mats=[GN, G, IV, GN, GN, GN, IV], caps=(False, True), smooth=30)
        b.pieces[-1]["armour"] = True
        for i, a in enumerate((45, 135, 225, 315)):
            with b.at(R("Z", a), T(.176, 0, .011)):
                b.box((.050, .034, .012), mat=G, bevel=.003)
                bolt(b, T(0, 0, .006), .010, ST if i % 2 else BR)
    K.crystal_mount(b, (0, -.428, 3.615), .150, .285)
    for s in (-1, 1):
        b.cyl((s * .06, -.262, 3.842), (s * .15, -.254, 3.842), .020, segs=10, mat=G)


def waist(b):
    W = K.waist_surf()
    with b.hidden():
        b.loft([[W(a, s, -.022) for a in range(0, 360, 18)] for s in (2.93, 3.02, 3.12, 3.24, 3.34)], mat=ML, smooth=60)
    a, top, bot, off = K.PAD_TORSO
    b.plate(wrap(W, (-50, 50), [(0, 3.235), (.16, 3.265), (.5, 3.275), (.84, 3.265), (1, 3.235)], [(0, 3.030), (.5, 3.00), (1, 3.030)], .004), bevel=.003, us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .5, 1], t=.022, trim=.016, smooth=26)
    pad(b, wrap(W, a, top, bot, off), t=.016, trim=.018, smooth=26, back=False)
    for s in (-1, 1):
        # upright slats, the upper end of the cow-catcher
        for i, a_ in enumerate((60, 73, 86, 99)):
            bar(b, [W(s * a_, z, .002 + .010 * k) for k, z in enumerate((3.345 + .008 * i, 3.19, 3.005))], V((sin(s * a_), -cos(a_), 0)), .0165, .018, (IV, GN)[i % 2], bevel=.003, tears=True)
        strap(b, [W(s * q, 3.115 + .004 * abs(q - 80), .032) for q in (52, 62, 74, 86, 98, 106)], lambda p: (p.x, p.y, 0), .020, buckle_at=3, studs=(0, 5))
        b.hose([(s * .16, .15, 2.99), (s * .215, .17, 3.13), (s * .19, .19, 3.32)], .022, segs=6, mat="rubber", ribs=.062)
    for i in range(4):
        with b.at(T(0, .168 + .012 * abs(i - 1.2), 3.005 + i * .088)):
            b.box((.10, .07, .066), mat=GN, bevel=.010, taper=(.8, .7))


def hips(b):
    """Belt plates, hip nozzles, cow-catcher, tabard over red cloth, tow chain."""
    Hp = K.hip_surf()
    K.connector_sides(b)
    with b.hidden():
        b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (2.46, 2.58, 2.72, 2.86, 3.0, 3.04)], mat=ML, smooth=60)
    for s in (-1, 1):
        for i, (a0, a1) in enumerate(((22, 66), (69, 112), (115, 172))):
            loot = (s, i) in ((-1, 0), (1, 2))
            sh = (boiler if loot else skin)(b, wrap(Hp, (s * a0, s * a1), 3.045, [(0, 2.915), (.5, 2.900), (1, 2.915)], .022), [0, .5, 1], [0, .5, 1], bevel=.003, t=.028, trim=.016, sides="TB", flip=s < 0, smooth=40)
            mixed(b, [sh.m(u, .5) for u in (.14, .86)], .0115, i + s)
        skin(b, wrap(Hp, (s * 34, s * 66), 2.90, [(0, 2.66), (1, 2.76)], .010), 3, 3, t=.024, trim=.018, flip=s < 0)
        p, d = V(SP.thrusters["thruster_hip_L"][0]), V(SP.thrusters["thruster_hip_L"][1]).normalized()
        p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
        nozzle(b, aim(p - d * .07, p), .058, .13, segs=12)
        b.cyl((s * .22, .12, 2.90), p - d * .09, .036, segs=10, mat=GN)
    catcher(b, Hp)
    tabard(b)
    # tow chain as belt, its hook hangs at the right hip
    chain(b, [(.292, -.045, 2.985), (.262, -.215, 2.955), (.165, -.345, 2.895), (.020, -.392, 2.852), (-.130, -.372, 2.862), (-.250, -.245, 2.915), (-.300, -.075, 2.950)])
    chain(b, [(-.306, -.062, 2.935), (-.322, -.064, 2.86), (-.330, -.062, 2.800)], .020, .064, .0075)
    hk = bezier([(-.332, -.062, 2.795), (-.334, -.062, 2.735), (-.334, -.100, 2.690), (-.334, -.045, 2.660), (-.334, -.005, 2.715)], 3)
    b.tube(hk, [.010 + .006 * sin(180 * i / (len(hk) - 1)) for i in range(len(hk))], segs=7, mat=ST)
    b.pieces[-1]["smooth"] = 70
    for x, y, z in ((.292, -.045, 2.985), (-.300, -.075, 2.950)):
        with b.at(aim((x * .93, y, z), (x * 2, y * 1.5, z))):
            b.lathe([(.030, -.01), (.030, .016), (.020, .026), (.020, .040), (.026, .046), (0, .050)], segs=8, mats=[GN, G, G, G, G], caps=(False, False), smooth=30)
    # rear skirt
    rear = net([[(.17, .225, 2.90), (0, .255, 2.90), (-.17, .225, 2.90)], [(.215, .285, 2.56), (0, .325, 2.56), (-.215, .285, 2.56)], [(.15, .315, 2.28), (0, .350, 2.18), (-.15, .315, 2.28)]])
    skin(b, rear, [0, .25, .5, .75, 1], [0, .25, .5, .75, 1], bevel=.004, t=.024, trim=.022, smooth=20, rivets=[(.12, .12), (.88, .12)], rivet_r=.011)


def catcher(b, Hp):
    """Small plough of a locomotive below the belly: black slats in front of an ivory plate."""
    def top(u, o=0.0):
        return V((.208 * u, -.322 + .062 * u * u - o, 2.902 + .040 * abs(u)))

    def toe(u, o=0.0):
        return V((.262 * u, -.512 + .175 * abs(u) ** 1.25 - o, 2.480 + .165 * abs(u)))

    def nr(u, z=.34):
        return V((.62 * u, -1, z))
    nine = linspace(-1, 1, 9)
    skin(b, lambda u, v: top(2 * u - 1, -.040).lerp(toe(2 * u - 1, -.055), v) + V((0, .018 * sin(180 * v), 0)), linspace(0, 1, 9), [0, .5, 1], t=.014, trim=.014, sides="B", inlay=False, smooth=30)
    m = top(.55).lerp(toe(.55), .5)
    b.wound(aim(m, m + nr(.55), up=(0, 0, 1)), .120, .080, rot=60)
    for i, u in enumerate(nine):
        k = {2: .018, 6: -.022}.get(i, 0)            # two slats are bent
        bar(b, [top(u), top(u).lerp(toe(u), .5) + V((k, .022 + abs(k), 0)), toe(u)], nr(u), .0195, .020, (IR, GN, IR)[i % 3], bevel=.0035, tears=True)
    ub = (-1.07, -.66, -.33, 0, .33, .66, 1.07)
    bar(b, [top(u, .012) for u in ub], lambda i: nr(ub[i]), .024, .020, IR, bevel=.004, tears=True)
    bar(b, [toe(u, .004) for u in ub], lambda i: nr(ub[i], -.20), .032, .030, IR, bevel=.005, tears=True)
    bar(b, [toe(u, .004) + V((0, -.002, -.034)) for u in ub], lambda i: nr(ub[i], -.20), .007, .034, G, bevel=0, tears=True)       # re-edged like a blade
    n0 = len(b.pieces)
    mixed(b, [aim(top(u, .034), top(u, .034) + nr(u)) for u in (-.95, -.5, 0, .5, .95)] + [aim(toe(u, .034), toe(u, .034) + nr(u, -.20)) for u in (-.95, -.62, -.25, .25, .62, .95)], .0125, 1)
    armour(b, n0)
    for s in (-1, 1):                 # hand-forged hangers up to the belt
        bar(b, [Hp(s * 34, 2.985, .052), Hp(s * 34, 2.925, .056), top(s * .78, .030) + V((0, 0, .01))], V((.5 * s, -1, .1)), .016, .010, GN, bevel=.002)
        bolt(b, aim(Hp(s * 34, 2.965, .062), Hp(s * 34, 2.965, .2)), .013, BR if s > 0 else ST)


def tabard(b):
    """Ivory tabard with the lily of the house over a torn strip of the lancer's horse cloth, dyed in the colour of the house."""
    tab = net([[(-.092, -.352, 2.560), (0, -.392, 2.560), (.092, -.352, 2.560)], [(-.138, -.362, 2.320), (0, -.404, 2.320), (.138, -.362, 2.320)],
               [(-.158, -.362, 2.040), (0, -.402, 2.040), (.158, -.362, 2.040)], [(-.074, -.356, 1.935), (0, -.386, 1.835), (.074, -.356, 1.935)]])
    sh = skin(b, tab, [0, .25, .5, .75, 1], [0, .18, .3333, .5, .6667, .85, 1], bevel=.004, t=.022, trim=.021, smooth=20)
    n0 = len(b.pieces)

    def proj(x, y):
        uv = sh.find(x, 2.165 + y, .01) or (.5 + x / .30, .55)
        return sh.p(*uv), sh.n(*uv)
    E.stamp(b, E.fleur_de_lis(), None, .285, .009, project=proj)
    armour(b, n0)
    b.wound(sh.m(.80, .26), .130, .075, rot=60, late=1)
    X = linspace(-1, 1, 11)
    rows = [[(w * x, y + .016 * math.sin(x * 7.5 + z * 2) * (3.6 - z) - .010 * abs(x), z) for x in X] for z, w, y in ((2.60, .150, -.315), (2.36, .175, -.328), (2.10, .196, -.330), (1.86, .205, -.326))]
    bite = (0, .05, -.02, .07, .0, -.05, .03, -.03, .08, .02, .11)
    rows.append([(.205 * x, -.322 + .030 * math.sin(x * 7.5 + 3.2), 1.690 + e) for x, e in zip(X, bite)])
    b.plate(net(rows), us=linspace(0, 1, 11), vs=[0, .25, .5, .75, 1], t=.006, mat=RED, back_mat=RED, bevel=0, smooth=70, inlay=False)


# ================================================================== shoulders
def under(b, D):
    """Machine of the shoulder and the small ivory cap behind the shield; call inside the frame of the shoulder."""
    x, y, _ = SP.shoulder
    A.shoulder_mount(b, D, .14, .90, (-20, 200), -.060)
    with b.expose(.1):
        for s_ in (.46, .74):
            HL.rib(b, D, s_, 10, 172, -.052, w=.034, h=.022, n=8, mat=ST)
        HL.pipe(b, D, [(60, .30), (64, .55), (60, .84)], .011, -.030, mat="copper")
    cap = skin(b, wrap(D, ((-62, -38), (242, 212)), .07, [(0, .48), (.2, .62), (.5, .78), (.8, .62), (1, .48)], .018), linspace(0, 1, 13), [0, .3, .65, 1], bevel=.003, t=.024, trim=.018, sides="B", smooth=45)
    mixed(b, [cap.m(u, .84) for u in (.10, .30, .5, .70, .90)], .012, 2)
    with b.at(T(x, y, 4.052)):
        b.lathe([(.080, -.016), (.080, .012), (.068, .020), (.050, .020)], segs=16, mat=G, caps=(False, True), smooth=30)
        bolt(b, T(0, 0, .020), .034, GN, .62)
    return cap


LD = dict(R0=.400, dome=.066, cut=(-45, .285), dents=((.18, .20, .020, .07), (-.24, .16, .014, .05)))
RD = dict(R0=.400, dome=.066, dents=((.16, -.20, .022, .075), (-.10, .25, .016, .05), (-.30, -.06, .012, .05)))


def left_frame():
    """Frame of the left shield: its skin passes 3.4 cm behind the trophy seat, the boss lies up and outwards from it."""
    x, y, _ = SP.shoulder
    p, n, _ = K.mounts()["l_shoulder"]
    ex = V((0, 0, 1)).cross(n).normalized()
    d = ex * .195 + n.cross(ex) * .125
    m = aim(p + d, p + d + n * cos(10) + d.normalized() * sin(10), up=(0, 0, 1))
    a, top, bot, off = K.PAD_SHOULDER
    P, Sx = wrap(K.shoulder_surf(x, y), a, top, bot, off), K._shoulder_xf()
    disc, inv = Disc(**LD), m.inverted()
    q = [inv @ (Sx @ P(u / 4, v / 4)) for u in range(5) for v in range(5)]
    return m @ T(0, 0, min(c.z - disc.h(c.x, c.y) for c in q) - .034), disc, P, Sx


def brace(b, d, a0, px, py, lug):
    """Bracket of flat iron from a point of the shoulder to the back of the disc, both in the frame of the disc."""
    e0 = d.pt(math.degrees(math.atan2(py, px)), math.hypot(px, py), -.030)
    bar(b, [a0, a0.lerp(e0, .55) + V((0, 0, -.018)), e0 + V((0, 0, -.022)), e0 + V((0, lug, -.020))], (.4, .8, -.2), .018, .012, GN, bevel=.0025)


def shoulder_l(b):
    """Guard side: the shield stands fixed in front of the shoulder and carries the trophy seat on a welded block."""
    x, y, z = SP.shoulder
    D = A.slim_surf(x, y)
    M, d, P, Sx = left_frame()
    with b.bone("shoulder.L"):
        with b.at(Sx):
            under(b, D)
            pad(b, P, t=.020, trim=.018, smooth=28, back=False)
            # one lame of boiler iron below the cap, short: the trophy of the upper arm hangs below
            lam = boiler(b, wrap(D, (-20, 205), .58, [(0, .90), (.25, 1.00), (.5, 1.10), (.75, 1.00), (1, .90)], lambda u, v: .006 + .022 * v), linspace(0, 1, 11), [0, .5, 1], t=.020, trim=.018, tmat=G, sides="B", smooth=45, bevel=0)
            mixed(b, [lam.m(u, .55) for u in (.07, .5, .93)], .011, 3)
        with b.at(M):
            inv = M.inverted()
            high = [inv @ (Sx @ P(u, v)) for u, v in ((.20, .03), (.80, .03), (.97, .20), (.97, .80), (.80, .97), (.20, .97), (.03, .80), (.03, .20))]
            low = [V((q.x, q.y, d.h(q.x, q.y) - .004)) for q in high]
            with b.expose(0):
                band(b, [low, [q - V((0, 0, .010)) for q in high]], GN, smooth=15)
                c = sum(low, V()) / 8
                weld(b, [c + (q - c) * 1.03 + V((0, 0, .004)) for q in low + low[:1]], .0095, .020)
            d.sector(b, 0, 90, IV)
            d.sector(b, 90, 180, IR)
            d.sector(b, 180, 270, IV)
            d.sector(b, 270, 360, IR)
            d.boards(b)
            d.rim(b)
            d.straps(b, (0, 90, 180, 270))
            d.boss(b, .94, .030)
            numeral(b, d, "IV", -.150, .205, .135, 10)
            for dx in (0, .052, .100):                       # three claws of a beast
                d.scar(b, .075 + dx, .300 - dx * .45, .175 + dx, .105 - dx * .30, .0085 - dx * .02)
            d.scar(b, -.335, .060, -.215, .130, .006)
            b.wound(T(*d.pt(38, .255)), .125, .080, rot=-35, late=0)
            b.cyl(inv @ V((x + .01, y - .01, 3.93)), d.pt(0, 0, -.030), .050, .042, segs=10, mat=GN, bevel=0)
            for q, px, py in (((.50, .14, 4.00), -.17, .165), ((.74, .16, 3.95), .16, .165), ((.76, .02, 3.66), -.02, -.155)):
                brace(b, d, inv @ V(q), px, py, .05)
        hit(b, D, 168, .52, .140, .080, -20)


def shoulder_r(b):
    """Sword side: shield and lames ride on the arm, so a stroke lifts the disc like a wing."""
    x, y, z = SP.shoulder
    D = A.slim_surf(x, y)
    with b.bone("shoulder.L"), b.at(K._shoulder_xf()):
        under(b, D)
        hit(b, D, 158, .46, .140, .080, 20)
    with b.bone("upper_arm.L"), b.at(SP.arm_matrix()):
        for i, (s0, s1, o) in enumerate(((.84, 1.14, .002), (1.16, 1.42, -.012))):
            sh = (skin if i else boiler)(b, wrap(D, (-20 + 6 * i, 202 - 6 * i), s0, [(0, s1 - .10), (.25, s1 - .02), (.5, s1 + .04), (.75, s1 - .02), (1, s1 - .10)], lambda u, v, o=o: o + .018 * v), linspace(0, 1, 11), [0, .5, 1],
                                         t=.018, trim=.016, tmat=G, sides="B", smooth=45, bevel=0)
            mixed(b, [sh.m(u, .55) for u in (.08, .5, .92)], .011, i)
        for a_ in (18, 64, 116, 164):
            strap(b, [D(a_, s_, -.032 - .008 * k) for k, s_ in enumerate((.78, 1.0, 1.2, 1.4))], lambda p: (p.x - x, p.y - y, 0), .012, .006, mat=LE)
        with b.expose(.1), b.at(T(x, y, 3.60)):
            b.lathe([(.168, -.024), (.188, -.012), (.188, .012), (.168, .024)], segs=18, mat=GN, caps=(False, False), smooth=30)
        c = V((x + .262, y - .185, z + .060))
        M, d = aim(c, c + V((sin(37) * cos(13), -cos(37) * cos(13), sin(13))), up=(0, 0, 1)), Disc(seam=247.5, **RD)
        with b.at(M):
            inv = M.inverted()
            d.sector(b, 45, 225, IR)
            d.sector(b, 225, 405, IV)
            d.boards(b)
            d.rim(b, bolts=12)
            d.straps(b, (45, 225))
            d.boss(b, 1.0, .075)
            numeral(b, d, "XII", -.060, .255, .120, -4, face=-1)
            h = math.sqrt(.5)
            for k, (e0, e1) in enumerate(((-.19, .23), (-.17, .14), (-.155, .165))):     # three stripes of the squadron, black on ivory, half rubbed off
                q, em = (.170 + .062 * k) * h, lerp(e0, e1, .5)
                d.path(b, [(q + e0 * h, -q + e0 * h), (q + em * h, -q + em * h)], .0165, IR)
                d.path(b, [(q + em * h, -q + em * h), (q + e1 * h, -q + e1 * h)], [(0, .0165), (.7, .012), (1, .002)], IR)
            filed(b, d, *d.uv(-.265, .060), .030, .17)
            for dx in (0, .046):
                d.scar(b, .030 + dx, -.150 - dx * .3, .150 + dx, -.330 + dx * .6, .008)
            d.scar(b, -.110, -.120, -.235, -.215, .006)
            b.wound(T(*d.pt(-20, .25)), .130, .080, rot=50, late=0)
            b.wound(T(*d.pt(200, .27)), .090, .060, rot=-20, late=2)
            b.cyl(inv @ V((x + .10, y - .07, z - .02)), d.pt(0, 0, -.030), .046, .040, segs=10, mat=GN, bevel=0)
            for q, px, py in (((x + .02, y - .225, z - .10), -.15, -.155), ((x + .235, y + .02, z - .10), .14, -.155), ((x + .17, y + .10, z + .02), .13, .165)):
                brace(b, d, inv @ V(q), px, py, -.05 if py > 0 else .05)


# ================================================================== arms
ARMC = (-30, 20, 66, 114, 160, 206, 252, 296)                       # edges of the sleeves


def arm(b, left):
    """Joint and rods of the standard arm in sleeves of bent boiler plate; a piece of driving wheel guards the elbow."""
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z

    def nrm(p):
        return p.x - x, p.y - y, 0

    def upper(U):
        Up = poly(U, ARMC)
        sl = boiler(b, wrap(Up, (-12, 192), [(0, 3.49), (.5, 3.55), (1, 3.49)], [(0, 3.255), (.38, 3.215), (.6, 3.20), (1, 3.27)], .010), cols(Up, -12, 192), [0, .5, 1], trim=.016, tmat=G, sides="B", smooth=18)
        mixed(b, [sl.m(u, v) for u, v in ((.09, .40), (.91, .40), (.09, .80), (.91, .80))], .0105, left)
        weld(b, [Up(163, q, .013) for q in (3.50, 3.40, 3.30, 3.22)], .0075)
        if left:
            a, top, bot, off = K.PAD_UPPER
            pad(b, wrap(K.arm_shield_surf(x, y), a, top, bot, off), t=.026, trim=.018, smooth=26)
            with b.expose(0):
                for s in (-1, 1):
                    bar(b, [(x + .120, y + s * .052, 3.300), (x + .215, y + s * .066, 3.285), (x + .286, y + s * .074, 3.275), (x + .288, y + s * .074, 3.170)], (.2, 0, 1), .016, .013, GN)
                    bolt(b, T(x + .175, y + s * .060, 3.306), .011, BR if s > 0 else ST)
                with b.at(T(x + .145, y, 3.280)):
                    b.box((.034, .175, .085), mat=GN, bevel=.008)
        else:
            skin(b, wrap(Up, (26, 150), [(0, 3.445), (.5, 3.475), (1, 3.445)], [(0, 3.300), (.5, 3.262), (1, 3.300)], .032), cols(Up, 26, 150), 3, bevel=.003, t=.020, trim=.016, smooth=18, rivets=[(.10, .5), (.90, .5)], rivet_r=.010)
        b.plate(wrap(U, (196, 340), [(0, 3.43), (1, 3.43)], [(0, 3.27), (.5, 3.24), (1, 3.27)], -.014), us=[0, .33, .66, 1], vs=3, t=.018, mat=GN, bevel=.005)
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        with b.bone("upper_arm.L"):
            A.arm_core(b, upper)
        with b.bone("forearm.L"):
            A.fore_core(b)
            r, a0, a1 = (.205, 8, 222) if left else (.160, -6, 236)
            with b.at(T(x + .153, y, ez) @ R("Y", 90)):
                wheel(b, r, .046, a0, a1, 6)
            for a_ in (a0 + 4, a1 - 4):                     # torch cut, closed with a bead
                weld(b, [(x + .153 + h, y + r * k * sin(a_), ez - r * k * cos(a_)) for k, h in ((.82, .026), (.93, .027), (1.03, .018))], .008, .015)
            (sleeve_l if left else sleeve_r)(b, x, y, nrm)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            hand(b, 1.22, grip=.034)


def couter(b, M, off=.016):
    """Ivory plate behind and above the elbow."""
    return skin(b, wrap(M, (88, 232), [(0, 3.06), (.35, 3.16), (.6, 3.20), (1, 3.08)], [(0, 2.96), (.5, 2.90), (1, 2.97)], lambda u, v: off + .030 * (1 - v) * sin(180 * u)), 9, 4, t=.022, trim=.016, bevel=.003, smooth=45,
                rivets=[(.18, .76), (.84, .74)], rivet_r=.010)


def sleeve_l(b, x, y, nrm):
    """Left sleeve: iron box of four bends, an ivory shield plate on top with the tally of beaten lancers."""
    M = body_surf([(3.02, 3.02, .136, .148, .158, x, y), (2.90, 2.90, .150, .166, .172, x, y), (2.74, 2.74, .144, .156, .158, x, y), (2.60, 2.60, .126, .138, .138, x, y), (2.47, 2.47, .140, .156, .152, x, y)], n=2.7)
    Mp = poly(M, ARMC)
    hit(b, M, 20, 2.78, .150, .080, 50)
    hit(b, M, 150, 2.70, .120, .070, -20)
    couter(b, M)
    g = boiler(b, wrap(Mp, (-34, 206), [(0, 2.955), (.3, 2.985), (.55, 2.945), (.8, 2.965), (1, 2.950)], [(0, 2.585), (.5, 2.565), (1, 2.585)], .008), cols(Mp, -34, 206), [0, .3, .7, 1], trim=.016, sides="TB", tmat=GN, smooth=18)
    mixed(b, [g.m(u, v) for u, v in ((.06, .12), (.06, .86), (.94, .12), (.94, .86))], .0115, 3)
    seam(b, g, (.155, .07), (.155, .93), 6, .016)
    sh = skin(b, wrap(Mp, (36, 150), [(0, 2.900), (.5, 2.935), (1, 2.900)], [(0, 2.650), (.27, 2.590), (.5, 2.560), (.73, 2.590), (1, 2.650)], .034), cols(Mp, 36, 150, (.5,)), [0, .22, .55, .8, 1], t=.024, trim=.018, bevel=.004, smooth=18, inlay=False)
    mixed(b, [sh.m(u, v, .004) for u, v in ((.10, .10), (.90, .10), (.5, .88))], .0125, 1)
    tally(b, sh, .34, .30, .032, .17, 9)
    sh.gash(b, (.36, .62), (.70, .76), .007)
    sleeve_back(b, M, nrm, (2.865, 2.660))
    cuff(b, M, False)


def sleeve_r(b, x, y, nrm):
    """Right sleeve: slimmer; its outer side is the plate of the trophy seat."""
    F = K.forearm_surf(x, y)
    Fp = poly(F, ARMC)
    a, top, bot, off = K.PAD_RFOREARM
    pad(b, wrap(F, a, top, bot, off), t=.020, trim=.018, smooth=28, back=False)
    hit(b, F, 6, 2.82, .150, .080, 62)
    couter(b, F, .022)
    skin(b, wrap(Fp, (34, 156), 2.965, [(0, 2.625), (.5, 2.590), (1, 2.625)], -.002), cols(Fp, 34, 156), [0, .3, .7, 1], t=.020, trim=.016, bevel=.003, smooth=18, inlay=False)
    for a0, a1 in ((-32, 34), (156, 210)):
        g = boiler(b, wrap(Fp, (a0, a1), 2.955, 2.605, .010), cols(Fp, a0, a1), [0, .5, 1], trim=.014, sides="TB", tmat=GN, smooth=18)
        mixed(b, [g.m(.5, v) for v in (.13, .87)], .0115, a0)
        if a0 < 0:
            g.gash(b, (.22, .34), (.72, .62), .007)
    sleeve_back(b, F, nrm, (2.885, 2.700))
    cuff(b, F, True)


def sleeve_back(b, M, nrm, zs):
    """Inner side of the forearm: leather and two buckled straps."""
    b.plate(wrap(M, (204, 332), 2.965, [(0, 2.56), (.5, 2.55), (1, 2.56)], -.016), bevel=0, us=5, vs=3, t=.014, mat=LE, back=False, smooth=60)
    for zz in zs:
        strap(b, [M(a_, zz, .032 * (abs(a_ - 266) / 72) ** 6) for a_ in (194, 208, 230, 254, 278, 302, 324, 338)], nrm, .019, buckle_at=4, studs=(0, 7))


def cuff(b, M, loot):
    sh = (boiler if loot else skin)(b, wrap(M, (-4, 352), 2.585, [(0, 2.475), (.27, 2.440), (.5, 2.475), (.77, 2.460), (1, 2.475)], lambda u, v: .004 + .020 * v), 15, 2, t=.020, trim=.016, tmat=G, sides="B", smooth=45, bevel=0)
    mixed(b, [sh.m(u, .42) for u in (.03, .27, .52, .77)], .0105, 4)


def arm_l(b):
    arm(b, True)


def arm_r(b):
    arm(b, False)


# ================================================================== legs
LEGC = (-150, -106, -64, -24, 24, 66, 110, 150)                     # edges of cuisse and tassets


def leg(b, left):
    hx, hy, _ = SP.hip

    def nrm(p):
        return p.x - hx, p.y - hy, 0
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        A.leg_core(b)
        with b.bone("thigh.L"):
            hip_wheel(b, left, hx, hy, thigh(b, left, hx, hy, nrm))
            A.hip_lame(b)                                             # covers the joint when the camera looks down
        knee(b, left, hx, hy)
        with b.bone("shin.L"):
            greave(b, left, hx, hy, nrm)
    foot(b)


def leg_l(b):
    leg(b, True)


def leg_r(b):
    leg(b, False)


def thigh(b, left, hx, hy, nrm):
    """Ivory cuisse, rear plate on straps; a slab of boiler plate as tasset under a short ivory one."""
    Q = body_surf([(2.52, 2.52, .170, .186, .180, hx, hy), (2.36, 2.36, .186, .208, .196, hx, hy), (2.10, 2.10, .180, .200, .190, hx, hy), (1.90, 1.90, .170, .184, .174, hx, hy), (1.80, 1.80, .172, .184, .172, hx, hy)], n=2.9)
    Qp = poly(Q, LEGC)
    cu = skin(b, wrap(Qp, (-84, 102), [(0, 2.38), (.40, 2.47), (1, 2.40)], [(0, 1.965), (.22, 1.915), (.45, 1.890), (.72, 1.915), (1, 1.935)], .010), cols(Qp, -84, 102), [0, .33, .67, 1], t=.028, trim=.020, bevel=.004, smooth=18,
              rivets=[(.07, .16), (.93, .88)], rivet_r=.012)
    boiler(b, wrap(Qp, (108, 268), [(0, 2.34), (.5, 2.30), (1, 2.34)], [(0, 1.98), (.5, 1.94), (1, 1.98)], -.006), cols(Qp, 108, 268), 3, mat=GN, bevel=0, smooth=18)
    for zz in (2.23, 2.04):
        strap(b, [Q(a_, zz, .010 + .016 * (abs(a_ - 185) / 82) ** 6) for a_ in (100, 118, 140, 164, 188, 212, 236, 256, 270)], nrm, .020, buckle_at=1, studs=(0, 8))
    if left:
        cu.gash(b, (.16, .46), (.34, .66), .008)
    else:
        tally(b, cu, .20, .42, .026, .17, 7)
    TS = body_surf([(2.96, 2.96, .235, .250, .245, hx - .02, hy), (2.70, 2.70, .285, .300, .285, hx - .01, hy), (2.40, 2.40, .312, .328, .305, hx, hy), (2.04, 2.04, .324, .342, .315, hx, hy)], n=3.0)
    Tp = poly(TS, LEGC)
    slab = boiler(b, wrap(Tp, (4, 96), 2.62, [(0, 2.20), (.26, 2.11), (.55, 2.05), (1, 2.19)], .0), cols(Tp, 4, 96), [0, .35, .70, 1], t=.030, trim=.022, tmat=G, sides="B", bevel=.005, smooth=18)
    seam(b, slab, (.025, .845), (.975, .845), 8)
    mixed(b, [slab.m(u, v) for u, v in ((.07, .52), (.93, .52))], .0135, left)
    if left:
        filed(b, slab, .34, .58, .11, .17)
        slab.gash(b, (.58, .44), (.80, .74), .009)
    else:
        slab.gash(b, (.24, .42), (.50, .66), .009)
        slab.gash(b, (.20, .54), (.40, .74), .006)
    iv = skin(b, wrap(Tp, (0, 104), [(0, 2.72), (.5, 2.79), (1, 2.74)], [(0, 2.50), (.30, 2.42), (.60, 2.36), (.80, 2.42), (1, 2.46)], .032), cols(Tp, 0, 104), [0, .45, 1], t=.026, trim=.022, bevel=.005, smooth=18)
    mixed(b, [iv.m(u, v, .004) for u, v in ((.10, .22), (.86, .22))], .013, 2)
    b.plate(wrap(Tp, (104, 150), 2.68, [(0, 2.26), (.5, 2.22), (1, 2.30)], .012), us=3, vs=3, t=.024, trim=.020, bevel=.003, smooth=18, rivets=[(.5, .84)], rivet_r=.012)
    for a_ in (12,):                      # strap that hangs the plates on the belt
        strap(b, [TS(a_, zz, o) for zz, o in ((2.885, -.006), (2.82, .004), (2.755, .034), (2.680, .036))], nrm, .021, buckle_at=2, studs=(3,))
    hit(b, TS, 26, 2.30, .150, .095, -28)
    hit(b, TS, 66, 2.58, .130, .075, 15)
    return Tp


def hip_wheel(b, left, hx, hy, Tp):
    """Driving wheel on the outer front of the hip; its rod ends in a guide bolted on the tasset and moves nothing."""
    n = V((.70, -.71, .05)).normalized()
    c = Tp(45, 2.545, .072)
    m = aim(c, c + n, up=(0, 0, 1))
    b.cyl(c - n * .10, c - n * .01, .060, .050, segs=10, mat=GN, bevel=0)
    pin = -72 if left else -108
    with b.at(m):
        wheel(b, .158, .050, 0, 360, 7 if left else 6, pin=pin, seg=16.37)
    p = m @ V((.158 * .52 * cos(pin), .158 * .52 * sin(pin), .046))
    e = Tp(45, 2.165, .058)
    bar(b, [p.lerp(e, t) for t in (.06, .5, .97)], n, .017, .013, ST, bevel=.003)
    for q, r in ((p, .032), (e, .030)):
        with b.at(aim(q - n * .004, q + n)):
            b.lathe([(r, 0), (r, .020), (r * .7, .024), (r * .45, .024), (r * .4, .032), (0, .032)], segs=10, mats=[G, G, GN, GN, GN], caps=(False, False), smooth=30)
    with b.at(aim(e - n * .052, e, up=(0, 0, 1))):                   # crosshead guide
        b.box((.064, .104, .030), mat=GN, bevel=.005, center=False)
        mixed(b, [T(0, q, .030) for q in (-.038, .038)], .0105, left)
    b.cyl(e - n * .03, e, .020, segs=8, mat=GN, bevel=0)


def knee(b, left, hx, hy):
    """Pyramid of four welded plates with a steel point, ivory wings on both sides."""
    Kn = body_surf([(1.90, 1.90, .180, .190, .15, hx, hy), (1.78, 1.78, .196, .208, .15, hx, hy), (1.62, 1.62, .212, .230, .16, hx, hy), (1.44, 1.44, .196, .214, .165, hx, hy), (1.30, 1.30, .176, .196, .17, hx, hy)], n=2.9)
    with b.bone("thigh.L"):
        boiler(b, wrap(Kn, (-72, 76), 1.895, [(0, 1.785), (.5, 1.745), (1, 1.785)], lambda u, v: .004 + .012 * v), 7, 2, t=.020, trim=.016, tmat=G, sides="B", bevel=0, smooth=40, rivets=[(.08, .45), (.92, .45)], rivet_r=.011)
    with b.bone("shin.L"):
        for s in (-1, 1):
            skin(b, wrap(Kn, (s * 28, s * 100), [(0, 1.800), (.5, 1.800), (1, 1.710)], [(0, 1.415), (.5, 1.425), (1, 1.530)], lambda u, v: .004 + .010 * sin(180 * v)), [0, .25, .5, .75, 1], [0, .33, .67, 1], t=.026, trim=.018, bevel=.004, flip=s < 0, smooth=45)
            with b.at(T(hx + s * .208, hy + .004, SP.knee_z) @ R("Y", 90 * s)):
                b.lathe([(.062, -.03), (.062, .012), (.052, .020), (.036, .020), (.034, .010)], segs=14, mats=[GN, G, G, GN], caps=(False, True), smooth=30)
                bolt(b, T(0, 0, .010), .026, ST if (s > 0) == left else BR, .8)

        def o(w, h, yy, z):
            return [V((hx - w, hy + yy, z - h)), V((hx + w, hy + yy, z - h)), V((hx + w, hy + yy, z + h)), V((hx - w, hy + yy, z + h))]
        z0, k = 1.625, 1.0 if left else .94
        tip = z0 + .014
        b.loft([o(.158, .172, -.150, z0), o(.166, .182, -.222, z0), o(.166, .182, -.234, z0), o(.150, .166, -.240, z0), o(.030, .034, -.372 * k, tip)], mats=[GN, G, G, IR], bevel=.005, smooth=15)
        b.pieces[-1]["armour"] = True
        b.loft([o(.036, .040, -.358 * k, tip), o(.033, .037, -.378 * k, tip), o(.003, .003, -.432 * k, tip + .004)], mat=ST, smooth=12, bevel=.002)
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            if (sx, sz) != (1 if left else -1, 1):
                weld(b, [(hx + sx * .150, hy - .241, z0 + sz * .166), (hx + sx * .040, hy - .364 * k, tip + sz * .044)], .0072, .019)
            p = V((hx + sx * .132, hy - .250, z0 + sz * .062))
            bolt(b, aim(p, p + V((sx * .17, -.25, sz * .01))), .013, (ST, BR)[sx == sz])
        up = net([o(.150, .166, -.241, z0)[:1:-1], o(.030, .034, -.373 * k, tip)[:1:-1]])          # upper face, the camera sees it
        Sheet(up, [0, .5, 1], [0, .5, 1]).gash(b, (.28, .22), (.62, .52), .007)
        p = V((hx + .07, hy - .30, z0 - .06))
        b.wound(aim(p, p + V((.3, -1, -.3)), up=(0, 0, 1)), .110, .080, rot=30)
        boiler(b, wrap(Kn, (-66, 66), [(0, 1.475), (.5, 1.455), (1, 1.475)], [(0, 1.370), (.3, 1.345), (.5, 1.300), (.7, 1.345), (1, 1.370)], lambda u, v: .002 + .014 * tent(u) + .010 * v), [0, .18, .36, .5, .64, .82, 1], 3, mat=GN, t=.020, trim=.016, tmat=G, sides="B",
               bevel=0, smooth=40)


def greave(b, left, hx, hy, nrm):
    """Ivory greave with a looted rail on the shin, iron calf plate on hinges and straps, flared lames over the ankle."""
    N = K.shin_surf(hx, hy)
    Np = poly(N, (-180, -140, -98, -60, -22, 0, 22, 60, 104, 142))
    c = 70 / 210
    front = skin(b, wrap(Np, (-70, 140), [(0, 1.265), (c, 1.320), (.68, 1.275), (1, 1.250)], [(0, .585), (c, .545), (.7, .570), (1, .590)], lambda u, v: .006 + .020 * tent(u, c, .11)), cols(Np, -70, 140), [0, .33, .67, 1], t=.026,
                 trim=.020, bevel=.004, smooth=18, rivets=[(.045, .10), (.045, .88), (.95, .88)], rivet_r=.012)
    rear = boiler(b, wrap(Np, (147, 277), [(0, 1.240), (.28, 1.275), (.63, 1.245), (1, 1.185)], [(0, .600), (.5, .580), (1, .595)], .004), cols(Np, 147, 277), [0, .5, 1], mat=GN, trim=.018, tmat=IR, smooth=18)
    mixed(b, [rear.m(u, v) for u, v in ((.14, .12), (.86, .14), (.14, .86), (.86, .86), (.5, .90))], .0125, left)
    for zz in ((1.10, .72) if not left else (.86, .70)):              # behind the seat of the trophy
        p = N(144, zz, .012)
        hinge(b, aim(p, N(144, zz, .2), up=(-p.y + hy, p.x - hx, 0)), .085, mat=GN)
    for zz in (1.12, .88, .68):
        strap(b, [N(a_, zz, .012 + .018 * (abs(a_ - 283) / 30) ** 2) for a_ in (256, 267, 278, 289, 300, 309)], nrm, .018, buckle_at=2, studs=(0, 5))
    zs = (1.235, .99, .64) if left else (1.235, 1.05, .86)           # rail along the edge of the shin, bolted on by hand
    bar(b, [N(0, q, .024) for q in zs], (0, -1, 0), .021, .016, IR, bevel=.004, tears=True)
    n0 = len(b.pieces)
    mixed(b, [aim(N(0, q, .040), N(0, q, .2)) for q in (zs[0] - .035, lerp(zs[0], zs[2], .5), zs[2] + .035)], .0125, 1)
    armour(b, n0)
    if left:
        front.gash(b, (.12, .40), (.26, .56), .008)
    else:                                 # below the short rail a steel patch over an old hole
        n0 = len(b.pieces)

        def P(u, v):
            return front.P(lerp(.235, .415, u), lerp(.70, .88, v) + .02 * (u - .5)) + front.n(lerp(.235, .415, u), .79) * .014
        b.plate(P, bevel=.003, us=[0, .28, .5444, .8, 1], vs=[0, 1], t=.020, mat=ST, back=False, smooth=20)
        mixed(b, [aim(P(u, v), P(u, v) + front.n(lerp(.235, .415, u), .79)) for u, v in ((.10, .16), (.36, .14), (.78, .14), (.10, .84), (.36, .86), (.92, .84))], .009, 2)
        armour(b, n0)
    b.piston((hx, hy + .232, 1.20), (hx, hy + .188, .66), r=.024, segs=8, rod=ST)              # rod on the calf: decoration
    for q, w in ((1.20, .232), (.66, .188)):
        with b.at(T(hx, hy + w - .012, q)):
            b.box((.070, .050, .046), mat=GN, bevel=.006)
    for z0, z1, o, loot in ((.625, .500, .010, False), (.520, .365, .024, True)):
        (boiler if loot else skin)(b, wrap(N, (-132, 132), z0, [(0, z1 + .055), (.25, z1 + .030), (.5, z1 - .020), (.75, z1 + .030), (1, z1 + .055)], lambda u, v, o=o: o + .030 * v + .010 * tent(u, .5, .25)), 11, 2,
                                   rivets=[(.08, .5), (.92, .5)], rivet_r=.011, t=.022, trim=.018, tmat=G, sides="B", smooth=40, bevel=.003)
    hit(b, N, 8, .96, .180, .080, 72)
    hit(b, N, 200, .86, .140, .080, 20)
    a, top, bot, off = K.PAD_LLEG if left else K.PAD_RLEG
    pad(b, wrap(N, a, top, bot, off), t=.020, trim=.018, smooth=26, us=4, back=False)


def foot(b):
    """Three-toed iron shoe of the walker under ivory lames. Everything stands flat on the ground."""
    W, heel, top, sole, hy = .180, .205, .470, .050, -.300

    def arch(y0, y1, w0, w1, h0, h1, n=3.0):
        def P(u, v):
            s, c = sin(lerp(-90, 90, u)), cos(lerp(-90, 90, u))
            q = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
            return V((lerp(w0, w1, v) * s * q, lerp(y0, y1, v) - .030 * abs(c) ** 1.5 * v, sole * .9 + (lerp(h0, h1, v) - sole * .9) * c * q + .012 * tent(u, .5, .12)))
        return P
    with b.at(SP.foot_matrix()):
        with b.bone("foot.L"):
            o = [(-W * .70, heel), (W * .70, heel), (W, heel * .35), (W * 1.02, hy), (-W * 1.02, hy), (-W, heel * .35)]
            b.prism(o, sole, mat=DK, bevel=.007, side_mat=GN)
            with b.at(T(0, 0, sole)):
                b.prism([(q * .90, w * .94) for q, w in o], .030, mat=GN, bevel=.005)
            b.cyl((-W * .74, 0, top * .86), (W * .74, 0, top * .86), .066, segs=16, mat=GN, bevel=.008)
            b.cyl((-W * .82, 0, top * .86), (W * .82, 0, top * .86), .036, segs=12, mat=G, bevel=.006)
            with b.at(T(0, 0, top * .50)):
                b.box((W * 1.05, .20, top * .62), mat=DK, bevel=.02, taper=(.72, .6))
            for s in (-1, 1):
                b.piston((s * W * .62, .10, top * .22), (s * W * .48, .02, top * .84), r=.019, segs=8)
            for i, (y0, y1, h0, h1, mat) in enumerate(((.035, -.100, .430, .365, IV), (-.075, -.205, .350, .275, IR), (-.180, -.315, .268, .205, IV))):
                e = .010 * (3 - i)
                (skin if mat == IV else boiler)(b, arch(y0, y1, W + e, W * 1.04 + e, h0 + e, h1 + e), [0, .14, .30, .5, .70, .86, 1], 2, t=.018, trim=.016, tmat=G, sides="B", rise=.006, smooth=40, bevel=.003,
                                                rivets=[(.10, .45), (.90, .45)], rivet_r=.010)
            tg = body_surf([(0, top * .62, W * .80, .165, .1), (1, top * 1.02, W * .66, .130, .1)], n=2.5)
            b.plate(wrap(tg, (-74, 74), [(0, .72), (.5, 1), (1, .72)], 0), bevel=0, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.016, trim=.016, sides="TLR", rise=.005, smooth=45)
            hs = body_surf([(0, sole * .9 - .01, W * .98, .1, heel * 1.06), (1, top * .50, W * .86, .1, heel * .98), (2, top * 1.02, W * .70, .1, heel * .80)], n=2.8)
            boiler(b, wrap(hs, (96, 264), [(0, 1.25), (.5, 2), (1, 1.25)], 0), [0, .2, .5, .8, 1], [0, .5, 1], t=.018, trim=.018, tmat=G, sides="T", bevel=0, smooth=40)
            talon(b, [(0, heel * .96, .030), (0, heel * 1.32, .040), (0, heel * 1.70, .100)], [(.052, .125), (.036, .085), (.002, .004)])
            strap(b, [(s_ * W, y_, top * .44) for s_, y_ in ((-1, .02), (-1, .10), (-.72, heel * 1.06), (0, heel * 1.16), (.72, heel * 1.06), (1, .10), (1, .02))], lambda p: (p.x, max(p.y, .001) * 1.2, 0), .016, .008, buckle_at=5)
        with b.bone("toe.L"):
            b.cyl((-W * .94, hy, sole + .034), (W * .94, hy, sole + .034), .040, segs=10, mat=GN, bevel=.004)
            for s in (-1, 0, 1):
                def q(f, s=s):
                    return V((lerp(s * .116, s * .178, f ** .8), hy - .010 - .400 * (1.0 if s == 0 else .88) * f, .004))
                # two links that overlap, then the steel claw
                talon(b, [q(0), q(.23), q(.46)], [(.060, .150), (.062, .152), (.056, .138)], IR)
                talon(b, [q(.38), q(.56), q(.74)], [(.052, .122), (.053, .121), (.045, .100)], GN if s else IR)
                talon(b, [q(.40), q(.47)], [(.061, .147), (.060, .142)], G)
                talon(b, [q(.66), q(.82), q(1.0)], [(.040, .086), (.030, .064), (.002, .010)])
                bolt(b, T(*(q(.20) + V((0, 0, .149)))), .013, (ST, BR, G)[s])


def talon(b, pts, sizes, mat=ST):
    """Link or claw along pts with a flat underside: sections of half width w and height h."""
    P, rings = [V(p) for p in pts], []
    for i, (p, (w, h)) in enumerate(zip(P, sizes)):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        s = V((-d.y, d.x, 0)).normalized()
        rings.append([p - s * w, p + s * w, p + s * w + V((0, 0, h * .52)), p + s * w * .46 + V((0, 0, h)), p - s * w * .46 + V((0, 0, h)), p - s * w + V((0, 0, h * .52))])
    band(b, rings, mat, bevel=.0035 if sizes[0][1] > .05 and mat != G else 0, smooth=28)


# shared with the standard set; build_class.py and the checks look these up here
mounts, cape, ATTACHMENTS, torso_arm_rings = K.mounts, K.cape, K.ATTACHMENTS, K.torso_arm_rings
