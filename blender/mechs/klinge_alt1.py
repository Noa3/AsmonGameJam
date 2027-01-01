"""Klinge, armour set alt1 "Tiltmaster": tournament armour of a 5 m duelling machine.

The idea to remember: a tilting knight with two different sides. The left side is the closed guard (one large shoulder
plate with a raised neck guard, shell elbow, long hinged tasset), the right side is the free sword arm (narrow lames that
show the mechanism, disc in front of the armpit, short tassets). Frog-mouth helm with a long red horsehair plume.
It has been through many duels: notches in the rims, lance scars, a crack closed with staples, tally strokes on the left
gauntlet and a faded checker band on the guard plate.

Design: docs/concepts/alt_klinge.jpg (A). Skeleton, connectors, cape, weapons, loose plates and the seats of the six trophy
mounts are those of klinge.py. Functions named *_r are written for the left side and mirrored by build_class.py.
"""
import math
import random
from bisect import bisect_right

from mathutils import Vector as V

import klinge as K
from aegis import emblems as E
from aegis import hull as HL
from aegis.geo import R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, wrap
from aegis.hull import pad
from aegis.mech import ball_joint, hand, nozzle
from aegis.rig import KLINGE as SP, connector

G, IV, DK, RED, ST, LE, ML, BR, GN = "gold", "ivory", "dark", "cloth_red", "steel", "leather", "mail", "brass", "gun"
hit = K.hit


def tent(u, c=.5, w=.5):
    return max(0.0, 1 - abs(u - c) / w)


# ================================================================== things laid on a plate
class Sheet:
    """A plate and everything drawn on it. Follows the flat cells of the plate, so lines neither float nor sink."""

    def __init__(self, P, us, vs, flip=False):
        self.P, self.us, self.vs, self.sg = P, us, vs, -1 if flip else 1
        self.node = {}

    def n(self, u, v):
        e = 2e-3
        u, v = min(max(u, .004), .996), min(max(v, .004), .996)
        du, dv = self.P(u + e, v) - self.P(u - e, v), self.P(u, v + e) - self.P(u, v - e)
        return dv.cross(du).normalized() * self.sg

    def _q(self, i, j):
        if (i, j) not in self.node:
            self.node[i, j] = self.P(self.us[i], self.vs[j])
        return self.node[i, j]

    def p(self, u, v, off=0.0):
        i = min(max(bisect_right(self.us, u) - 1, 0), len(self.us) - 2)
        j = min(max(bisect_right(self.vs, v) - 1, 0), len(self.vs) - 2)
        a = (u - self.us[i]) / (self.us[i + 1] - self.us[i])
        c = (v - self.vs[j]) / (self.vs[j + 1] - self.vs[j])
        q = self._q(i, j).lerp(self._q(i + 1, j), a).lerp(self._q(i, j + 1).lerp(self._q(i + 1, j + 1), a), c)
        return q + self.n(u, v) * off if off else q

    def m(self, u, v, off=0.0, rot=0.0):
        """Matrix on the plate: +Z outwards, +Y up, turned by rot about the normal."""
        q, n = self.p(u, v), self.n(u, v)
        return aim(q + n * off, q + n * (off + 1), up=(0, 0, 1)) @ R("Z", rot)

    def find(self, x, z, m=.05):
        """(u, v) of the point that is seen at x, z from the front; None outside the plate."""
        u, v = .5, .5
        for _ in range(14):
            p = self.P(u, v)
            e = .01
            pu, pv = (self.P(u + e, v) - p) / e, (self.P(u, v + e) - p) / e
            d = pu.x * pv.z - pv.x * pu.z
            if abs(d) < 1e-9:
                return None
            rx, rz = x - p.x, z - p.z
            u = min(max(u + (rx * pv.z - pv.x * rz) / d, -.1), 1.1)
            v = min(max(v + (pu.x * rz - rx * pu.z) / d, -.1), 1.1)
        p = self.P(u, v)
        return (u, v) if m < u < 1 - m and m < v < 1 - m and abs(p.x - x) + abs(p.z - z) < .004 else None

    def cut(self, pts):
        """Adds the places where a path crosses a crease of the plate."""
        out = [pts[0]]
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            ts = {1.0}
            for a0, a1, grid in ((u0, u1, self.us), (v0, v1, self.vs)):
                if abs(a1 - a0) > 1e-9:
                    ts |= {t for t in ((g - a0) / (a1 - a0) for g in grid) if .03 < t < .97}
            out += [(lerp(u0, u1, t), lerp(v0, v1, t)) for t in sorted(ts)]
        return out

    def line(self, b, pts, w, mat="filigree", ridge=0.0, off=.0014):
        """Flat line of half width w, or a fluted ridge of height `ridge`. w: number or [(0..1, half width), ...]."""
        pts = self.cut(pts)
        q = [self.p(*c) for c in pts]
        L = [0.0]
        for a, c in zip(q, q[1:]):
            L.append(L[-1] + (c - a).length)
        wf = pl(w) if isinstance(w, (list, tuple)) else (lambda f: w)
        wm = max(wf(i / 10) for i in range(11))
        vs, k = [], 3 if ridge else 2
        for i, c in enumerate(pts):
            n = self.n(*c)
            t = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
            s, h = t.cross(n), wf(L[i] / max(L[-1], 1e-6))
            if ridge:
                vs += [q[i] - s * h - n * .004, q[i] + n * (ridge * h / wm), q[i] + s * h - n * .004]
            else:
                vs += [q[i] - s * h + n * off, q[i] + s * h + n * off]
        fs = [[k * i + j, k * i + j + 1, k * i + k + j + 1, k * i + k + j] for i in range(len(pts) - 1) for j in range(k - 1)]
        b.add(vs, fs, mat, smooth=25)["armour"] = True

    def cell(self, b, u0, u1, v0, v1, mat, off=.0013):
        """Painted field, cut along the creases."""
        U = [u0] + [g for g in self.us if u0 + .002 < g < u1 - .002] + [u1]
        W = [v0] + [g for g in self.vs if v0 + .002 < g < v1 - .002] + [v1]
        vs = [self.p(u, v, off) for u in U for v in W]
        nv = len(W)
        fs = [[i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j] for i in range(len(U) - 1) for j in range(nv - 1)]
        b.add(vs, [f[::self.sg] for f in fs], mat, smooth=60)["armour"] = True

    def gash(self, b, p0, p1, w=.007):
        """Cut of a blade or lance: bright torn lips and a dark groove."""
        m = (lerp(p0[0], p1[0], .45), lerp(p0[1], p1[1], .45) + .012)
        self.line(b, [p0, m, p1], [(0, .0008), (.35, w), (.7, w * .7), (1, .0008)], ST, off=.0016)
        self.line(b, [(lerp(p0[0], p1[0], .06), lerp(p0[1], p1[1], .06)), m, (lerp(p0[0], p1[0], .9), lerp(p0[1], p1[1], .9))],
                  [(0, .0004), (.4, w * .36), (1, .0004)], DK, off=.0024)


def skin(b, P, us, vs, **kw):
    """b.plate that hands back the Sheet for its decoration."""
    us = linspace(0, 1, us) if isinstance(us, int) else list(us)
    vs = linspace(0, 1, vs) if isinstance(vs, int) else list(vs)
    kw.setdefault("bevel", 0)         # a framed border shades as a rolled bead; chamfers only on the large plates in front
    b.plate(P, us=us, vs=vs, **kw)
    return Sheet(P, us, vs, kw.get("flip", False))


def ramp(*pts):
    """Window along v for flutes: ramp((.1, 0), (.25, 1), (.7, 1), (.85, 0))."""
    return pl(pts)


def fluted(us, *spans):
    """Columns for a fluted plate: spans (u0, u1, n) get n ridges each. Returns the columns and f(u), 1 on a ridge, 0 between."""
    us = linspace(0, 1, us) if isinstance(us, int) else list(us)
    gap = .55 * min((c - a) / (2 * n) for a, c, n in spans)
    grid = [u for u in us if u in (0, 1) or not any(a - gap < u < c + gap for a, c, _ in spans)]
    knots = [(a + (c - a) * k / (2 * n), k % 2) for a, c, n in spans for k in range(2 * n + 1)]
    return sorted(set(grid + [k[0] for k in knots])), pl(sorted(dict(knots).items()))


def riv(b, m, r, mat=G):
    """Small rivet of 15 triangles."""
    with b.at(m if not isinstance(m, tuple) else T(*m)):
        b.lathe([(r, 0), (r * .62, r * .6), (0, r * .74)], segs=5, mat=mat, caps=(False, False), smooth=60)


def armour(b, n0):
    """Pieces since n0 tear together with the plate below them."""
    for p in b.pieces[n0:]:
        p["armour"] = True


def crack(b, sh, pts, staples):
    """Old crack, closed with riveted steel staples."""
    sh.line(b, pts, [(0, .0045), (.6, .003), (1, .0006)], DK)
    n0 = len(b.pieces)
    for u, v, rot in staples:
        with b.at(sh.m(u, v, .002, rot)):
            b.box((.078, .020, .009), mat=ST, bevel=.002)
            for s in (-1, 1):
                riv(b, T(s * .027, 0, .004), .0085, BR)
    armour(b, n0)


# ================================================================== small fittings
def rope(b, pts, r=.012, mat=G, pitch=.036, segs=5):
    """Roped edge, the turned rim of tournament armour: a round bar with slanted strands."""
    line, d = [V(p) for p in pts], [0.0]
    for a, c in zip(line, line[1:]):
        d.append(d[-1] + (c - a).length)
    n = max(4, 2 * round(d[-1] / pitch))
    nrm, out = None, []
    for i in range(n + 1):
        x = d[-1] * i / n
        k = min(max(bisect_right(d, x) - 1, 0), len(line) - 2)
        p = line[k].lerp(line[k + 1], (x - d[k]) / max(d[k + 1] - d[k], 1e-9))
        t = (line[min(k + 2, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        nrm = t.orthogonal().normalized() if nrm is None else (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        q = r * (.5 if i in (0, n) else 1.08 if i % 2 else .80)
        sl = 0 if i in (0, n) else .75
        out.append([p + (nrm * math.cos(a) + bi * math.sin(a)) * q + t * (math.cos(a) * r * sl) for a in (2 * math.pi * j / segs for j in range(segs))])
    b.loft(out, mat=mat, smooth=75)


def roll(b, pts, r=.009, mat=G, segs=5):
    """Plain rolled edge."""
    b.tube(pts, r, segs=segs, mat=mat)
    b.pieces[-1]["smooth"] = 80


def buckle(b, m, w=.030, h=.022, r=.006):
    """Frame, tongue and keeper; m: +Z off the strap, +Y along it."""
    with b.at(m):
        def rect(x, y, z):
            return [V((x, y, z)), V((-x, y, z)), V((-x, -y, z)), V((x, -y, z))]
        b.loft([rect(w + r, h + r, -.002), rect(w + r, h + r, r), rect(w - r, h - r, r), rect(w - r, h - r, -.002)], mat=BR, caps=(False, False),
               smooth=20)
        with b.at(T(0, .002, r * .9)):
            b.box((.007, h * 2.1, .006), mat=G, bevel=0)


def strap(b, pts, nrm, w=.020, t=.007, mat=LE, buckle_at=None, studs=()):
    """Leather strap along pts; nrm(p) is its outer side."""
    P = [V(p) for p in pts]
    N = [V(nrm(p)).normalized() for p in P]
    rings = []
    n0 = len(b.pieces)

    def dirs(i):
        t_ = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        return t_, t_.cross(N[i]).normalized()
    for i, p in enumerate(P):
        _, s = dirs(i)
        rings.append([p - s * w, p + s * w, p + s * w + N[i] * t, p - s * w + N[i] * t])
    b.loft(rings, mat=mat, smooth=35)
    if buckle_at is not None:
        i = buckle_at
        t_, _ = dirs(i)
        buckle(b, aim(P[i] + N[i] * t, P[i] + N[i] * (t + 1), up=t_), w * 1.35, w * 1.05)
    for i in studs:
        riv(b, aim(P[i] + N[i] * t, P[i] + N[i] * (t + 1)), .0080, BR)
    armour(b, n0)


def hinge(b, m, L=.080, r=.0095, leaf=.030, mat=BR):
    """Three knuckles along local X, one leaf up and one down, +Z outwards."""
    with b.at(m):
        for i in range(3):
            x0 = -L / 2 + L / 3 * i
            b.cyl((x0 + .0015, 0, r * .5), (x0 + L / 3 - .0015, 0, r * .5), r, segs=6, mat=G if i == 1 else mat, bevel=0, caps=(i == 0, i == 2))
        for s in (-1, 1):
            with b.at(T(0, s * (leaf * .5 + r * .5), .0015)):
                b.box((L * .9, leaf, .007), mat=mat, bevel=0)
                for q in (-1, 1):
                    riv(b, T(q * L * .28, s * leaf * .08, .003), .0070, G)


def rosette(b, m, r, petals=8, mats=(G, IV, G), h=1.0):
    """Turned boss with a fluted ring."""
    with b.at(m):
        b.lathe([(r, -.016), (r, .006 * h), (r * .93, .013 * h), (r * .80, .010 * h)], segs=petals * 2, mat=mats[0], caps=(False, False))
        ring = []
        for q, z, d in ((.80, .008, 0), (.60, .019, .0035), (.34, .020, .002)):
            ring.append([V((r * q * math.cos(a), r * q * math.sin(a), (z + d * (1 if i % 2 else -1)) * h))
                         for i, a in ((i, math.pi * i / petals) for i in range(petals * 2))])
        b.loft(ring, mat=mats[1], caps=(False, False), smooth=30)
        b.lathe([(r * .36, .012 * h), (r * .34, .028 * h), (r * .20, .037 * h), (0, .040 * h)], segs=petals * 2, mat=mats[2], caps=(False, False))


def laces(b, m, k=1.0):
    """Arming point: two red laces with brass tips that hold a plate to the lining."""
    with b.at(m):
        b.lathe([(.011 * k, 0), (.010 * k, .005), (0, .007)], segs=6, mat=BR, caps=(False, False))
        for s in (-1, 1):
            p = [(0, 0, .007), (s * .016 * k, -.022 * k, .016 * k), (s * .020 * k, -.070 * k, .012 * k)]
            b.tube(bezier(p, 2), .0042 * k, segs=4, mat=RED)
            b.cyl(p[-1], (s * .021 * k, -.092 * k, .009 * k), .0055 * k, .002 * k, segs=5, mat=BR, bevel=0)


def shell(b, c, t0, t1, Rf, r0=.035, dome=.07, ribs=8, depth=.007, rows=(0, .3, .64, 1), t=.020, trim=.014, boss=.046, notch=None):
    """Scallop shell on the outer side (+X) of a joint. Angle 0 is up, 90 forward; Rf(angle) = its reach."""
    c = V(c)

    def P(u, v):
        deg = lerp(t0, t1, u)
        a = math.radians(deg)
        crest = 1 - abs((u * ribs) % 1 - .5) * 2
        r = lerp(r0, Rf(deg), v) * (1 + .055 * crest * v)
        if notch and abs(u - notch) < .5 / ribs:
            r -= .030 * v ** 6 * (1 - abs(u - notch) * 2 * ribs)
        return c + V((dome * (1 - v ** 2.1) + depth * (crest * 2 - 1) * v ** .6, -math.sin(a) * r, math.cos(a) * r))
    sh = skin(b, P, ribs * 2 + 1, list(rows), t=t, trim=trim, sides="BLR", smooth=24, inlay=False)
    if boss:
        rosette(b, T(c.x + dome - .002, c.y, c.z) @ R("Y", 90), boss, 6, (G, G, BR))
    return sh


# ================================================================== helm
def prow_surf():
    return body_surf([(3.94, 3.94, .190, .244, .12, 0, -.01, .008), (4.02, 4.02, .204, .260, .14, 0, -.01, .014), (4.10, 4.10, .214, .264, .17, 0, -.01, .020),
                      (4.18, 4.18, .222, .274, .20, 0, -.01, .026), (4.25, 4.25, .238, .314, .21, 0, -.01, .032), (4.31, 4.31, .248, .348, .22, 0, -.01, .034)], n=2.15)


def helm(b):
    H, W = K.head_surf(), prow_surf()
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
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.030) for a in range(0, 360, 20)] for s in (4.05, 4.12, 4.22, 4.32, 4.42, 4.50)], mat=DK)
        with b.expose(.1):
            HL.rib(b, H, 4.14, 60, 300, -.036, w=.042, h=.011, n=8, mat=GN)
            HL.rib(b, H, 4.38, 70, 290, -.034, w=.036, h=.009, n=8, mat=GN)
            HL.cable(b, H, [(124, 4.06), (134, 4.14), (128, 4.30)], .010, -.012)
            HL.cable(b, H, [(236, 4.06), (226, 4.14), (232, 4.30)], .010, -.012)
            HL.pipe(b, H, [(168, 4.06), (174, 4.18), (168, 4.34)], .009, -.010, mat=BR)
            HL.pipe(b, H, [(-62, 4.05), (-54, 4.15), (-60, 4.24)], .010, -.006, mat="copper")
        hit(b, H, 54, 4.43, .120, .070, -24)
        hit(b, H, 212, 4.36, .125, .070, 40)
        # skull, back half first
        back = skin(b, wrap(H, (82, 278), 4.535, [(0, 4.235), (.18, 4.17), (.5, 4.115), (.82, 4.17), (1, 4.235)], .002), linspace(0, 1, 11), [0, .22, .48, .76, 1],
                    t=.020, trim=.014, sides="B", rise=.005, smooth=50, rivets=[(.14, .80), (.32, .84), (.68, .84), (.86, .80)], rivet_r=.008)
        # one nape lame below it
        NP = body_surf([(3.98, 3.98, .196, .2, .222, 0, -.005), (4.16, 4.16, .190, .2, .212, 0, -.005)], n=2.3)
        skin(b, wrap(NP, (100, 260), 4.175, [(0, 4.085), (.25, 4.062), (.5, 4.050), (.75, 4.062), (1, 4.085)], lambda u, v: .014 * v), 9, 3, mat="ivory2", t=.016, trim=.014, sides="BLR",
             smooth=50, rivets=[(.10, .45), (.90, .45)], rivet_r=.008)
        brow = [(0, 4.322), (.25, 4.328), (.5, 4.338), (.75, 4.328), (1, 4.322)]
        us, fl = fluted([0, .05, .46, .5, .54, .95, 1], (.10, .42, 3), (.58, .90, 3))
        win = ramp((.20, 0), (.46, 1), (.72, 1), (.86, 0))
        front = skin(b, wrap(H, (-96, 96), 4.535, brow, lambda u, v: .012 + .048 * tent(u, .5, .46) * v ** 1.7 + .0150 * fl(u) * win(v)), us, [0, .2, .46, .72, .86, 1], t=.024,
                     trim=.015, sides="LRB", rise=.006, smooth=26, rivets=[(.09, .90), (.91, .90), (.30, .90), (.70, .90)], rivet_r=.008)
        front.gash(b, (.66, .50), (.84, .60), .0055)
        b.lathe([(.104, 4.512), (.088, 4.534), (.050, 4.550), (0, 4.556)], segs=14, mat=IV, caps=(False, False), smooth=60)       # closes the crown under the comb
        b.pieces[-1]["armour"] = True
        # low comb with a roped ridge
        ridge = [front.p(.5, v) for v in (.90, .76, .58, .40, .22, .06)] + [back.p(.5, v) for v in (.04, .2, .38, .56, .70)]
        nr = [front.n(.5, v) for v in (.90, .76, .58, .40, .22, .06)] + [back.n(.5, v) for v in (.04, .2, .38, .56, .70)]
        nr[5] = nr[6] = V((0, 0, 1))
        hc = [.006, .026, .038, .045, .048, .049, .049, .046, .040, .028, .006]
        b.loft([[p + V((-.020, 0, 0)) - n * .006, p + V((-.008, 0, 0)) + n * h, p + V((.008, 0, 0)) + n * h, p + V((.020, 0, 0)) - n * .006] for p, n, h in zip(ridge, nr, hc)],
               mat=IV, smooth=30, bevel=0)
        b.pieces[-1]["armour"] = True
        roll(b, bezier([p + n * (h + .003) for p, n, h in zip(ridge, nr, hc)], 2), .0095)
        # the eye slit: a dark room behind the lip with two small lights
        with b.hidden():
            b.plate(wrap(H, (-84, 84), 4.365, 4.18, -.027), us=11, vs=2, t=.008, mat="rubber", bevel=0, back=False, smooth=60)
        for s in (-1, 1):
            b.plate(wrap(H, (s * 10, s * 27), [(0, 4.316), (1, 4.322)], [(0, 4.300), (1, 4.311)], -.020), us=4, vs=2, t=.006, mat="glow", bevel=0, back=False, flip=s < 0)
        # frog-mouth: the lip stands far in front of the brow
        top = [(0, 4.300), (.22, 4.290), (.5, 4.274), (.78, 4.290), (1, 4.300)]
        bot = [(0, 4.125), (.16, 4.072), (.5, 4.000), (.84, 4.072), (1, 4.125)]
        prow = skin(b, wrap(W, (-104, 104), top, bot, .004), linspace(0, 1, 15), [0, .16, .38, .62, .84, 1], bevel=.003, t=.022, trim=.014, sides="BLR", rise=.006, smooth=42,
                    rivets=[(.06, .30), (.94, .30)], rivet_r=.009)
        rope(b, [W(a, 4.276 + .00026 * abs(a), .002) for a in range(-98, 99, 7)], .0125)
        # left cheek: second plate, riveted over the side that meets the lance
        LC = lambda u, v: .014 + .006 * math.sin(math.pi * v)
        cheek = skin(b, wrap(W, (7, 84), [(0, 4.215), (.35, 4.240), (1, 4.235)], [(0, 4.055), (.30, 4.040), (.75, 4.085), (1, 4.135)], LC), 6, 4, t=.016, trim=.012, rise=.004, smooth=42, rivets=[(.08, .14), (.50, .13), (.92, .14), (.10, .86), (.88, .84)], rivet_r=.009)
        cheek.gash(b, (.24, .34), (.74, .62), .008)
        cheek.gash(b, (.40, .24), (.66, .36), .005)
        # right cheek: breathing holes in a lozenge
        for a, z in [(-30 - 10 * i - (5 if j else 0), 4.140 + .039 * j) for j in (-1, 0, 1) for i in range(3 if j else 4)]:
            p, n = W(a, z, .004), W(a, z, .05)
            with b.at(aim(p, n, up=(0, 0, 1))):
                b.lathe([(.0165, -.001), (.0140, .0045), (.0112, .0006), (0, .0006)], segs=8, mats=[G, G, "rubber"], caps=(False, False), smooth=30)
            b.pieces[-1]["armour"] = True
        # visor pivots
        for s in (-1, 1):
            rosette(b, T(s * .243, .010, 4.292) @ R("Y", 90 * s), .052, 8, (G, IV, BR))
            b.cyl((s * .19, .010, 4.292), (s * .245, .010, 4.292), .030, segs=10, mat=GN, bevel=0)
        # plume holder
        root, d = V((-.004, .085, 4.585)), V((-.10, .22, 1)).normalized()
        with b.at(aim(root - d * .05, root)):
            b.lathe([(.040, 0), (.044, .012), (.026, .034), (.022, .075), (.030, .088), (.030, .100), (.024, .104)], segs=12, mats=[G, G, BR, BR, G, G], caps=(False, True))
        plume(b, root + d * .045)


def plume(b, o):
    """Horsehair: locks follow one long arc to the back and to the free side, and fall from it one after the other."""
    rng = random.Random(11)
    spine = bezier([o, (-.030, .140, 4.800), (-.115, .215, 4.935), (-.255, .315, 4.965), (-.400, .425, 4.880), (-.505, .520, 4.720), (-.560, .590, 4.530)], 8)
    n = len(spine) - 1

    def at(t):
        x = min(max(t, 0), 1) * n
        i = min(int(x), n - 1)
        return spine[i].lerp(spine[i + 1], x - i)
    locks = [(1.0, 0, .004, .036), (.95, .034, .006, .034), (.96, -.034, .008, .034), (.86, .014, .030, .032), (.84, -.022, .026, .030)]      # leave at, side, lift, half width
    locks += [(lerp(.34, .97, (i / 21) ** .8) + rng.uniform(-.03, .03), (-1, 1)[i % 2] * rng.uniform(.006, .058), rng.uniform(-.030, .008), rng.uniform(.024, .036)) for i in range(22)]
    for j, (a, side, lift, w) in enumerate(locks):
        fall = rng.uniform(.18, .42) * (1.05 - .25 * a) if j > 4 else rng.uniform(.14, .26)
        pts = []
        for i in range(4):
            t = a * (.12 + .88 * i / 3) if i else 0
            k = min(1, t * 2.2 + .12)
            pts.append(at(t) + V((.50, -.62, 0)).normalized().cross(V((0, 0, 1))) * side * k + V((0, 0, lift * k)))
        e = (at(a) - at(a - .08)).normalized()
        p, out = pts[-1], V((-.55 + side * 2, .50 + side * 2, 0))
        pts.append(p + e * (.10 + .06 * rng.random()) + out * .08 + V((0, 0, -fall * .32)))
        pts.append(p + e * .11 + out * (.15 + .16 * rng.random()) + V((0, 0, -fall)))
        line = bezier(pts, 2)
        L = len(line) - 1
        rings = []
        roll_ = rng.uniform(-.5, .5)
        for i, q in enumerate(line):
            t_ = (line[min(i + 1, L)] - line[max(i - 1, 0)]).normalized()
            s_ = t_.cross(V((.55 * math.sin(roll_), .55 * math.cos(roll_), .84))).normalized()
            h = t_.cross(s_)
            f = i / L
            hw = w * (.34 + .66 * min(1, f * 2.6)) * max(0, 1 - max(0, f - .58) / .42) ** .8 + .0008
            rings.append([q - s_ * hw, q + h * hw * .42, q + s_ * hw, q - h * hw * .42])
        b.loft(rings, mat=RED, smooth=60)


# ================================================================== torso
PEAK = pl([(3.24, 0), (3.30, .020), (3.36, .050), (3.43, .066), (3.52, .062), (3.62, .046), (3.74, .022), (3.86, 0)])
CORE = (0, 3.615)


def breast_surf():
    """Chest with a keel down the middle that stands out furthest just above the waist (peascod cut)."""
    C = K.chest_surf()
    return lambda a, z, off=0.0: C(a, z, off) + V((0, -PEAK(z) * max(0, 1 - abs((a + 180) % 360 - 180) / 58) ** 1.2, 0))


def skirt_surf():
    return body_surf([(3.06, 3.06, .262, .214, .205), (2.94, 2.94, .290, .246, .238), (2.80, 2.80, .330, .284, .275), (2.66, 2.66, .362, .312, .305),
                      (2.50, 2.50, .385, .332, .330)], n=2.4)


def torso(b):
    with b.bone("spine_upper"):
        chest_frame(b)
        breast(b)
        back(b)
    with b.bone("hatch"):
        hatch(b)
    with b.bone("spine_lower"):
        waist(b)
    with b.bone("pelvis"):
        hips(b)


def chest_frame(b):
    """Machine below the plates: as in the standard set, with mail instead of bare steel at the armpits."""
    C = K.chest_surf()
    connector(b, SP, "neck", "torso")
    with b.hidden():
        b.loft([[C(a, s, -.045) if not (-40 < ((a + 180) % 360 - 180) < 40 and s > 3.3) else C(a, s, -.15) for a in range(0, 360, 15)]
                for s in (3.26, 3.36, 3.48, 3.62, 3.76, 3.86, 3.91)], mat=DK)
        b.plate(wrap(C, (-34, 34), 3.82, 3.38, -.135), bevel=0, us=5, vs=[0, .33, .36, .66, .69, 1], t=.02, mat=LE, back=False)
    hit(b, C, 50, 3.60, .195, .115, -30)
    hit(b, C, -66, 3.47, .150, .085, 35)
    hit(b, C, 208, 3.63, .160, .100, -50)
    with b.expose(.1):
        for z_, a_ in ((3.38, 64), (3.53, 72), (3.68, 68), (3.82, 60)):
            HL.rib(b, C, z_, -a_, a_, -.036, w=.046, h=.015, n=8, mat=GN)
        for s in (-1, 1):
            HL.pipe(b, C, [(s * 29, 3.34), (s * 32, 3.56), (s * 27, 3.78)], .012, -.038, mat=BR)
            HL.cable(b, C, [(s * 56, 3.34), (s * 63, 3.52), (s * 54, 3.76)], .011, -.036)
        HL.rib(b, C, 3.48, 132, 228, -.038, w=.048, h=.013, n=8, mat=GN)
        HL.rib(b, C, 3.68, 138, 222, -.038, w=.048, h=.013, n=8, mat=GN)
        HL.cable(b, C, [(164, 3.34), (172, 3.50), (166, 3.74)], .010, -.036)
        HL.cable(b, C, [(196, 3.34), (188, 3.50), (194, 3.74)], .010, -.036)
    for s in (-1, 1):
        b.cyl((s * .22, .02, 3.72), (s * .50, .02, 3.72), .105, segs=12, mat=DK, bevel=0)
        b.piston((s * .20, -.16, 3.58), (s * .45, -.10, 3.67), r=.026, segs=6)       # only behind torn plates
        b.cyl((s * .44, .02, 3.80), (s * .44, .02, 3.875), .070, segs=14, mat=GN, bevel=.006)
        # mail gusset between breastplate and arm
        with b.at(T(s * .30, .02, 3.70) @ R("Y", 90 * s)):
            b.lathe([(.190, 0), (.182, .060), (.160, .120), (.146, .150), (.128, .152)], segs=18, mat=ML, caps=(False, False), smooth=60)
    with b.at(T(0, .02, 0)):
        b.lathe([(.245, 3.84), (.215, 3.88), (.196, 3.915)], segs=24, mat=GN, caps=(False, False))


# outline of one half of the breastplate as seen from the crystal: (angle about the chest, height)
RIM = [(17, 3.400), (40, 3.380), (64, 3.440), (86, 3.522), (91, 3.640), (86, 3.765), (46, 3.852), (17, 3.820)]
ARC = .0074         # metres per degree on the breast


def breast_half(s):
    """Patch whose columns run like rays from the crystal to the rim; flutes have the same width all along the rim."""
    B = breast_surf()
    q = [V((a * ARC, z - CORE[1])) for a, z in RIM]
    ang = [math.degrees(math.atan2(c.y, c.x)) for c in q]
    d = [0.0]
    for m, n in zip(q, q[1:]):
        d.append(d[-1] + (n - m).length)
    phi, reach = pl([(x / d[-1], a) for x, a in zip(d, ang)]), pl([(a, c.length) for a, c in zip(ang, q)])
    us, fl = fluted([0, .04, .96, 1], (.04, .96, 10))
    win = ramp((.10, .4), (.55, 1), (.80, 1), (.91, 0))

    def P(u, v):
        a = phi(u)
        r = lerp(.12, reach(a), v)
        x, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        off = .004 + .017 * math.sin(math.pi * v) ** .8 + .0112 * fl(u) * win(v)
        return B(s * x / ARC, CORE[1] + z, off)
    return P, us


def breast(b):
    B, C = breast_surf(), K.chest_surf()
    for s in (1, -1):
        f = s < 0
        P, us = breast_half(s)
        sh = skin(b, P, us, [0, .30, .55, .80, .91, 1], t=.030, trim=.020, sides="LRB", flip=f, back=False, smooth=26, rivets=[(.10, .87), (.38, .87), (.62, .87), (.90, .87)],
                  rivet_r=.011)
        if s > 0:
            sh.gash(b, (.60, .70), (.50, .50), .008)
            sh.gash(b, (.36, .72), (.30, .56), .006)
        else:
            sh.gash(b, (.22, .56), (.15, .74), .006)
            lance_rest(b, sh)
        # lower breast: second layer that carries the fauld straps
        skin(b, wrap(B, (s * 20, s * 92), [(0, 3.425), (.34, 3.405), (.68, 3.462), (1, 3.545)], [(0, 3.325), (.40, 3.288), (.70, 3.330), (1, 3.415)], -.010), 7, 3,
             mat="ivory2", t=.024, trim=.016, flip=f, smooth=45, rivets=[(.16, .62), (.50, .60), (.84, .60)], rivet_r=.009)
        # side: mail, closed by two buckled straps
        b.plate(wrap(C, (s * 84, s * 136), 3.68, [(0, 3.40), (.5, 3.36), (1, 3.40)], -.016), us=5, vs=3, t=.012, mat=ML, bevel=0, back=False, flip=f, smooth=60)
        for z in (3.595, 3.475):
            strap(b, [C(s * a, z + .0006 * (a - 84), .012) for a in (80, 90, 101, 112, 123, 134)], lambda p: (p.x, p.y * 1.4, 0), .021, buckle_at=2, studs=(0, 5))
        # trapezius
        P = net([[(s * .205, .10, 3.925), (s * .225, -.02, 3.925), (s * .19, -.125, 3.905)], [(s * .315, .125, 3.895), (s * .335, -.01, 3.900), (s * .300, -.165, 3.870)],
                 [(s * .405, .125, 3.845), (s * .425, -.01, 3.850), (s * .395, -.165, 3.820)]])
        b.plate(P, bevel=0, us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, flip=not f)
        # collar with a roped edge
        N = body_surf([(3.86, 3.86, .262, .225, .235, 0, .02), (4.05, 4.05, .238, .215, .225, 0, .02)], n=2.4)
        edge = [(0, 3.962), (.22, 3.985), (.55, 4.022), (1, 4.022)]
        skin(b, wrap(N, (s * 32, s * 174), edge, 3.87), [0, .11, .22, .4, .55, .78, 1], 3, t=.022, trim=.014, sides="LR", flip=f, smooth=45,
             rivets=[(.10, .45), (.48, .45), (.88, .45)], rivet_r=.010)
        h = pl(edge)
        roll(b, [N(s * a, h((a - 32) / 142), .002) for a in (33, 48, 63, 80, 97, 114, 131, 150, 174)], .0105)
    # gorget: two pointed lames
    for z, o, w in ((3.962, .000, 34), (3.905, .012, 38)):
        N = body_surf([(3.78, 3.78, .29, .285, .2), (3.90, 3.90, .25, .232, .2), (4.00, 4.00, .235, .205, .2)], n=2.3)
        skin(b, wrap(N, (-w, w), [(0, z), (.5, z - .018), (1, z)], [(0, z - .080), (.5, z - .125), (1, z - .080)], lambda u, v, o=o: o + .010 * tent(u) + .008 * v), [0, .17, .34, .5, .66, .83, 1], 3,
             t=.018, trim=.014, sides="BLR", smooth=30, rivets=[(.10, .42), (.90, .42)], rivet_r=.009)
    # right: leather strap over the shoulder that carries breast and back
    strap(b, [(-.318, .165, 3.888), (-.326, .075, 3.916), (-.328, -.015, 3.922), (-.316, -.100, 3.907), (-.300, -.172, 3.880), (-.288, -.232, 3.838), (-.280, -.276, 3.785)],
          lambda p: (0, p.y * 1.3, .30), .024, buckle_at=4, studs=(1, 6))
    for p, n in (((-.150, -.262, 3.832), (-.1, -1, .35)), ((.140, -.264, 3.832), (.1, -1, .35))):
        laces(b, aim(p, V(p) + V(n), up=(0, 0, 1)), 1.15)
    # cape clasp on the left collarbone
    with b.at(aim((.300, -.285, 3.805), (.330, -.45, 3.90))):
        b.lathe([(.070, -.03), (.078, 0), (.078, .012), (.066, .022), (.058, .012), (.030, .012), (.022, .030), (0, .034)], segs=20, mat=G)
        for o in E.star4(.085):
            with b.at(T(0, 0, .012)):
                b.prism(o, .008, mat=BR, back=False)


def lance_rest(b, sh):
    """Hinged steel arm on the right breast that takes the recoil of the lance."""
    uv = sh.find(-.268, 3.628) or (.5, .5)
    n0 = len(b.pieces)
    with b.at(sh.m(*uv, .010), R("Z", -6), S(1.12)):
        b.box((.074, .130, .014), mat=ST, bevel=.003)
        for x in (-.025, .025):
            for y in (-.050, .050):
                riv(b, T(x, y, .006), .0105, G)
        for s in (-1, 1):
            with b.at(T(s * .022, 0, .020)):
                b.box((.012, .060, .034), mat=GN, bevel=.003)
        b.cyl((-.036, .004, .026), (.036, .004, .026), .011, segs=8, mat=BR, bevel=0)
        bar = bezier([(0, .002, .024), (0, .000, .080), (0, .020, .130), (0, .060, .152), (0, .082, .146)], 2)
        rings = []
        for i, p in enumerate(bar):
            f = i / (len(bar) - 1)
            t = (bar[min(i + 1, len(bar) - 1)] - bar[max(i - 1, 0)]).normalized()
            n = V((1, 0, 0)).cross(t)
            w, h = lerp(.020, .030, f), lerp(.019, .011, f)
            rings.append([p + V((-w, 0, 0)) - n * h, p + V((w, 0, 0)) - n * h, p + V((w, 0, 0)) + n * h, p + V((-w, 0, 0)) + n * h])
        b.loft(rings, mat=ST, smooth=40)
        b.cyl((0, -.046, .012), (0, .004, .084), .008, segs=6, mat=GN, bevel=0)
    armour(b, n0)


def back(b):
    """Smooth back with two nozzles."""
    C = K.chest_surf()
    for s in (1, -1):
        us, fl = fluted([0, .06, .94, 1], (.10, .90, 4))
        win = ramp((.10, 0), (.28, 1), (.72, 1), (.88, 0))
        skin(b, wrap(C, (s * 130, s * 177), [(0, 3.79), (1, 3.865)], [(0, 3.50), (.55, 3.44), (1, 3.40)], lambda u, v: .004 + .011 * fl(u) * win(v)), us, [0, .10, .28, .72, .88, 1],
             t=.030, trim=.020, flip=s < 0, smooth=26, back=False)
    spine = net([[(.060, .262, 3.88), (0, .300, 3.89), (-.060, .262, 3.88)], [(.085, .318, 3.70), (0, .362, 3.70), (-.085, .318, 3.70)],
                 [(.060, .300, 3.48), (0, .345, 3.47), (-.060, .300, 3.48)], [(.030, .262, 3.33), (0, .290, 3.28), (-.030, .262, 3.33)]])
    b.plate(spine, bevel=.004, us=[0, .5, 1], vs=[0, .17, .3333, .5, .6667, .85, 1], t=.030, trim=.018, smooth=20, rivets=[(.5, .12)], rivet_r=.011)
    yoke = net([[(.250, .262, 3.865), (.12, .318, 3.872), (0, .338, 3.875), (-.12, .318, 3.872), (-.250, .262, 3.865)],
                [(.240, .285, 3.795), (.12, .342, 3.790), (0, .362, 3.775), (-.12, .342, 3.790), (-.240, .285, 3.795)]])
    b.plate(yoke, bevel=.005, us=[0, .25, .5, .75, 1], vs=2, t=.026, mat=G, tmat=G, smooth=20, rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_r=.012, rivet_mat=BR)
    for s in (-1, 1):
        p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
        p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
        nozzle(b, aim(p - d * .13, p), .112, .235, segs=16)
        with b.at(aim(p - d * .32, p)):        # collar, blue and brown from the heat of the nozzle
            b.lathe([(.060, -.03), (.104, .02), (.110, .05), (.110, .12), (.086, .15)], segs=18, mats=[G, G, IV, "temper"], bevel=.004)
        Hs = net([[(s * .19, .270, 3.72), (s * .29, .285, 3.74), (s * .39, .200, 3.71)], [(s * .20, .350, 3.61), (s * .31, .385, 3.63), (s * .41, .290, 3.60)],
                  [(s * .235, .405, 3.525), (s * .33, .430, 3.515), (s * .415, .350, 3.515)]])
        b.plate(Hs, bevel=0, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.016, flip=s > 0, smooth=24)


def hatch(b):
    """Keel plate with the crystal; flutes run on from its setting over the whole breast."""
    B = breast_surf()
    sh = skin(b, wrap(B, (-23, 23), [(0, 3.805), (.5, 3.780), (1, 3.805)], [(0, 3.455), (.25, 3.375), (.5, 3.300), (.75, 3.375), (1, 3.455)],
                      lambda u, v: .027 + .010 * tent(u)), [0, .125, .25, .375, .5, .625, .75, .875, 1], [0, .2, .4, .6, .8, 1], bevel=.004, t=.034, trim=.018, smooth=24,
              rivets=[(.10, .10), (.90, .10), (.20, .84), (.80, .84)], rivet_r=.011)
    for a, r0, r1 in ((62, .135, .215), (78, .165, .205), (102, .165, .205), (118, .135, .215), (-52, .135, .225), (-66, .150, .285), (-114, .150, .285), (-128, .135, .225)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [sh.find(ca * r, CORE[1] + sa * r, .04) for r in (r0, r1)]
        if all(pts):
            sh.line(b, pts, [(0, .0052), (1, .0008)])
    K.crystal_mount(b, (0, -.428, 3.615), .150, .285)
    for s in (-1, 1):
        b.cyl((s * .06, -.262, 3.842), (s * .15, -.254, 3.842), .020, segs=10, mat=G)


def waist(b):
    W = K.waist_surf()
    with b.hidden():
        b.loft([[W(a, s, -.022) for a in range(0, 360, 18)] for s in (2.93, 3.02, 3.12, 3.24, 3.34)], mat=ML, smooth=60)
    a, top, bot, off = K.PAD_TORSO
    b.plate(wrap(W, (-54, 54), [(0, 3.235), (.16, 3.265), (.5, 3.275), (.84, 3.265), (1, 3.235)], [(0, 3.045), (.5, 3.00), (1, 3.045)], .004), bevel=0,
            us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .5, 1], t=.022, trim=.016, smooth=26)
    pad(b, wrap(W, a, top, bot, off), t=.016, trim=.018, smooth=26, back=False)
    for s in (-1, 1):
        for i, (z0, z1) in enumerate(((3.322, 3.222), (3.222, 3.122), (3.122, 3.022))):       # narrow lames on leather
            b.plate(wrap(W, (s * 52, s * 102), [(0, z0), (1, z0 + .035)], [(0, z1 + .012), (1, z1 + .047)], .004), bevel=0, us=4, vs=2, t=.018, mat=GN, flip=s < 0, smooth=50)
        strap(b, [W(s * 76, z, .018) for z in (3.34, 3.26, 3.16, 3.06, 2.98)], lambda p: (p.x, p.y, 0), .013, studs=(1, 2, 3))
        b.piston((s * .195, -.120, 3.00), (s * .262, -.125, 3.32), r=.022)
        b.hose([(s * .16, .15, 2.99), (s * .215, .17, 3.13), (s * .19, .19, 3.32)], .022, segs=6, mat="rubber", ribs=.062)
    for i in range(4):
        with b.at(T(0, .168 + .012 * abs(i - 1.2), 3.005 + i * .088)):
            b.box((.10, .07, .066), mat=GN, bevel=.010, taper=(.8, .7))


HOOPS = ((3.045, 2.928), (2.950, 2.830), (2.852, 2.730), (2.752, 2.636))


def hips(b):
    Hp, FS = K.hip_surf(), skirt_surf()
    K.connector_sides(b)
    with b.hidden():
        b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (2.46, 2.58, 2.72, 2.86, 3.0, 3.04)], mat=ML, smooth=60)
    with b.expose(.1):
        for z in (2.96, 2.80):
            HL.rib(b, FS, z, -98, 98, -.045, w=.034, h=.012, n=8, mat=GN)
        HL.pipe(b, FS, [(-60, 3.0), (-50, 2.84), (-58, 2.70)], .010, -.036, mat="copper")
        HL.cable(b, FS, [(42, 3.0), (52, 2.84), (40, 2.70)], .010, -.036)
    # hooped skirt: four lames on a leather lining, arched over the thighs
    us = linspace(0, 1, 15)
    for i, (z0, z1) in enumerate(HOOPS):
        last = i == 3
        lo = [(0, z1 + .022), (.24, z1 + .010), (.40, z1 - .006), (.5, z1 - (.085 if last else .030 if i else .048)), (.60, z1 - .006), (.76, z1 + .010), (1, z1 + .022)]
        hi = [(0, z0), (.30, z0 - .020), (.4286, z0 - .025), (.5, z0 - .030), (.5714, z0 - .025), (.70, z0 - .020), (1, z0)]
        if not i:           # dips below the trophy on the belly
            hi[2:5] = [(.4286, z0 - .096), (.5, z0 - .122), (.5714, z0 - .096)]
        if i == 2:          # a sword stroke that opened the rim
            lo = lo[:5] + [(.655, z1 + .004), (.6786, z1 + .034), (.70, z1 + .010)] + lo[5:]
        sh = skin(b, wrap(FS, (-106, 106), hi, lo, lambda u, v, i=i: .004 + .010 * i + .012 * v), us, [0, .5, 1], t=.018, trim=.015, sides="B", back_mat=LE,
                  smooth=50, rivets=[(u, .40) for u in (.035, .25, .75, .965)], rivet_r=.009)
        if i == 2:
            sh.gash(b, (.66, .20), (.682, .78), .006)
        if last:
            sh.line(b, [(u, .46 + .17 * (1 if k % 2 else -1)) for k, u in enumerate(linspace(.30, .70, 17))], .0030)
    # leather hem below the last hoop, cut into tongues
    z1 = HOOPS[3][1]
    b.plate(wrap(FS, (-104, 104), [(0, z1 + .04), (.5, z1 - .04), (1, z1 + .04)], [(k / 22, (z1 + (-.012 if k % 2 else .014) - .092 * tent(k / 22, .5, .24) + .018 * abs(k / 11 - 1))) for k in range(23)], .024), bevel=0,
            us=linspace(0, 1, 23), vs=2, t=.006, mat=LE, smooth=50)
    # heart of the skirt: small gold boss
    p, q = FS(0, 2.865, .030), FS(0, 2.865, .20)
    rosette(b, aim(p, q, up=(0, 0, 1)), .050, 8, (G, IV, G), h=1.2)
    # sword belt: from the left hip across the front down to the scabbard on the right
    belt = [(a, lerp(2.985, 2.765, ((62 - a) / 160) ** 1.15)) for a in (62, 48, 34, 20, 6, -8, -22, -36, -50, -64, -78, -90, -98)]
    pts = [FS(a, z, .046 if abs(a) > 14 else .040) for a, z in belt]
    strap(b, pts, lambda p: (p.x, p.y, .1), .024, .008, buckle_at=2, studs=(0, 4, 6, 7, 8, 9, 10, 11))
    with b.at(aim(pts[-1], pts[-1] + V((pts[-1].x, pts[-1].y, 0)), up=(0, 0, 1))):
        b.box((.060, .070, .022), mat=G, bevel=.005)
        b.cyl((-.02, -.020, .012), (-.02, -.085, .018), .010, segs=6, mat=BR, bevel=0)
    # culet: three lames at the back
    for i, (z0, z1) in enumerate(((3.045, 2.90), (2.925, 2.77), (2.795, 2.60))):
        lo = [(0, z1 + .05), (.5, z1 - (.02 if i < 2 else .10)), (1, z1 + .05)]
        skin(b, wrap(FS, (138, 222), z0, lo, lambda u, v, i=i: .004 + .010 * i + .012 * v), [0, .17, .33, .5, .67, .83, 1], 3, t=.018, trim=.015, sides="BLR", back_mat=LE, smooth=50, rivets=[(.10, .40), (.90, .40)], rivet_r=.009)
    for s in (-1, 1):
        p, d = V(SP.thrusters["thruster_hip_L"][0]), V(SP.thrusters["thruster_hip_L"][1]).normalized()
        p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
        nozzle(b, aim(p - d * .07, p), .058, .13, segs=12)
        b.cyl((s * .22, .12, 2.90), p - d * .09, .036, segs=10, mat=GN)
    b.wound(aim(FS(30, 2.80, .03), FS(30, 2.80, .3), up=(0, 0, 1)), .150, .085, rot=-20, late=1)


# ================================================================== shoulders
def shoulder_mount(b, D, s0=.10, s1=1.0, a=(-22, 202), deep=-.080):
    """Bracket on the torso, inner shell, ribs and lines between shell and plates."""
    x, y, _ = SP.shoulder
    b.cyl((.44, y, 3.868), (.44, y, 3.93), .058, segs=14, mat=GN, bevel=.006)
    with b.at(T(.49, y, 3.925)):
        b.box((.20, .11, .045), mat=DK, bevel=.010)
    with b.hidden():
        b.plate(wrap(D, a, s0, s1, deep), us=9, vs=4, t=.012, mat=GN, bevel=0, back=True)


def haute_surf():
    """Neck guard: stands around the left side of the helm, clear of the turning visor."""
    return body_surf([(3.90, 3.90, .410, .390, .390, .010, .02), (4.06, 4.06, .424, .418, .405, .010, .02), (4.26, 4.26, .460, .462, .432, .012, .02),
                      (4.48, 4.48, .518, .512, .474, .014, .02)], n=2.15)


def shoulder_l(b):
    """Guard side: one large plate from the neck to the upper arm, a raised neck guard and one lame below."""
    x, y, z = SP.shoulder
    D = K.shoulder_surf(x, y)
    with b.bone("shoulder.L"), b.at(T(x, y, z), R("Y", -7), T(-x, -y, -z)):
        shoulder_mount(b, D)
        with b.expose(.1):
            for s_ in (.40, .60, .82):
                HL.rib(b, D, s_, 14, 172, -.074, w=.040, h=.036, n=8, mat=ST)
            HL.pipe(b, D, [(66, .30), (70, .55), (66, .92)], .013, -.040, mat=BR)
            HL.pipe(b, D, [(112, .30), (106, .55), (110, .92)], .011, -.042, mat="copper")
            HL.cable(b, D, [(44, .36), (86, .50), (98, .70), (140, .84)], .010, -.034, n=2)
        hit(b, D, 100, .40, .190, .115, 32)
        hit(b, D, 176, .92, .155, .085, -20)
        a, top, bot, off = K.PAD_SHOULDER
        pad(b, wrap(D, a, top, bot, off), t=.020, trim=.018, smooth=28, back=False)
        # main plate, longest in front of the arm; two notches in its rim
        A0, A1 = (-70, -40), (246, 212)
        us = linspace(0, 1, 25)
        lo = [(0, .74), (.0833, .98), (.17, 1.16), (.25, 1.20), (.3333, 1.14), (.45, 1.06), (.5, 1.045), (.525, .985), (.5417, .975), (.56, 1.04), (.66, 1.05), (.74, 1.02), (.7917, .955),
              (.82, 1.00), (.9167, .92), (1, .74)]
        flare = lambda u, v: .034 * max(0, v - .62) ** 1.3 * 3.0 * min(1, abs(u - .262) * 5 + .25)
        main = skin(b, wrap(D, (A0, A1), .07, lo, flare), us, [0, .14, .30, .46, .62, .78, .90, 1], t=.030, trim=.022, bevel=.005, sides="BLR", smooth=45)
        rosette(b, T(x + .010, y, 4.058), .136, 12, (G, IV, BR), h=.9)
        for q in b.pieces[-3:]:
            q["armour"] = True
        # engraved border between two gold lines
        band = [u for u in linspace(.04, .96, 41)]
        for v_ in (.870, .785):
            main.line(b, [(u, v_) for u in us[1:-1]], .0026)
        main.line(b, [(u, .8275 + .022 * math.sin(k * math.pi / 2)) for k, u in enumerate(band)], .0030)
        # faded checker band in the cloth colour, painted over and rubbed off again
        rng = random.Random(8)
        for i in range(24):
            for j in range(2):
                if (i + j) % 2 or i in (0, 23):
                    continue
                c0, c1 = (.030 if rng.random() < .22 else 0), (.030 if rng.random() < .22 else 0)
                cu = .012 if rng.random() < .25 else 0
                main.cell(b, i / 24 + .0008, (i + 1) / 24 - .0008 - cu, .455 + .115 * j + c0 * (j == 0), .570 + .115 * j - c1 * (j == 1), RED)
        for v_ in (.440, .700):
            main.line(b, [(u, v_) for u in us[1:-1]], .0022, RED)
        for p0, p1, w in (((.44, .30), (.60, .46), .010), ((.53, .26), (.61, .36), .006), ((.40, .70), (.47, .56), .006), ((.10, .44), (.17, .66), .007), ((.70, .24), (.80, .34), .006)):
            main.gash(b, p0, p1, w)
        crack(b, main, [(.5417, .985), (.556, .90), (.545, .80), (.566, .70), (.560, .60)], [(.551, .875, 8), (.555, .755, -14), (.563, .645, 6)])
        for u in (.045, .375, .44, .62, .70, .88, .955):
            riv(b, main.m(u, .925), .014, G)
            b.pieces[-1]["armour"] = True
        # lame below the main plate
        lame = skin(b, wrap(D, (4, 186), .93, [(0, 1.24), (.14, 1.34), (.3, 1.30), (.5, 1.27), (.75, 1.25), (1, 1.14)], lambda u, v: -.030 + .030 * v), linspace(0, 1, 13), [0, .5, .8, 1],
                    mat="ivory2", t=.022, trim=.020, sides="BLR", smooth=45, rivets=[(.07, .70), (.34, .72), (.66, .72), (.93, .70)], rivet_r=.011)
        lame.gash(b, (.40, .62), (.50, .86), .006)
    with b.bone("shoulder.L"):
        # neck guard, riveted to the crown, stayed by two rods
        N = haute_surf()
        edge = [(0, 4.155), (.10, 4.235), (.30, 4.360), (.52, 4.425), (.74, 4.395), (.90, 4.290), (1, 4.190)]
        us, fl = fluted([0, .05, .95, 1], (.09, .91, 7))
        win = ramp((.10, 0), (.28, 1), (.60, .8), (.76, 0))
        hp = skin(b, wrap(N, (40, 130), edge, [(0, 4.060), (.16, 3.985), (.35, 3.945), (.72, 3.945), (.88, 3.985), (1, 4.070)], lambda u, v: .019 * fl(u) * win(v)), us,
                  [0, .10, .28, .60, .76, 1], t=.022, trim=.015, sides="BLR", smooth=26, back_mat=LE, rivets=[(.28, .84), (.42, .86), (.58, .86), (.72, .84)], rivet_r=.012)
        h = pl(edge)
        rope(b, [N(40 + 90 * u, h(u) + .002, -.008) for u in linspace(0, 1, 22)], .0150)
        hp.gash(b, (.30, .30), (.46, .18), .006)
        for a_, yy in ((68, -.080), (106, .110)):
            q = N(a_, 4.120, .004)
            b.cyl((.545, y + yy, 4.032), q, .0135, segs=7, mat=ST, bevel=0)
            b.cyl(q - V((.012, 0, 0)), q + V((.018, 0, -.010)), .022, segs=8, mat=BR, bevel=.002)
            with b.at(T(.552, y + yy, 4.034)):
                b.box((.054, .040, .036), mat=BR, bevel=.005)
        for a_, zz in ((50, 4.10), (70, 4.10), (90, 4.10), (110, 4.10), (58, 4.24), (80, 4.27), (102, 4.27), (120, 4.20)):      # nails of the lining
            q, n = N(a_, zz, -.0225), N(a_, zz, -.2)
            riv(b, aim(q, n), .010, BR)


def slim_surf(x, y):
    return body_surf([(0, 4.050, .020, .020, .020, x, y), (.06, 4.040, .080, .095, .095, x, y), (.2, 4.000, .150, .168, .165, x, y), (.5, 3.890, .222, .235, .228, x, y),
                      (1, 3.690, .250, .258, .250, x, y), (1.5, 3.460, .235, .242, .235, x, y), (2, 3.250, .200, .208, .200, x, y)], n=2.25)


def shoulder_r(b):
    """Sword side: a small cap and close, narrow lames; the lower ones ride on the arm and show the slides between them."""
    x, y, z = SP.shoulder
    D = slim_surf(x, y)
    with b.bone("shoulder.L"), b.at(T(x, y, z), R("Y", -7), T(-x, -y, -z)):
        shoulder_mount(b, D, .14, .86, (-20, 200), -.060)
        with b.expose(.1):
            for s_ in (.46, .74):
                HL.rib(b, D, s_, 10, 172, -.052, w=.034, h=.022, n=8, mat=ST)
            HL.pipe(b, D, [(60, .30), (64, .55), (60, .84)], .011, -.030, mat="copper")
            HL.cable(b, D, [(120, .34), (112, .55), (124, .84)], .010, -.030, n=2)
        hit(b, D, 72, .42, .165, .090, -20)
        us, fl = fluted([0, .05, .95, 1], (.09, .91, 10))
        win = ramp((.08, .15), (.40, 1), (.66, 1), (.80, 0))
        cap = skin(b, wrap(D, ((-60, -34), (240, 208)), .07, [(0, .50), (.2, .60), (.5, .70), (.8, .60), (1, .50)], lambda u, v: .026 + .006 * v + .021 * fl(u) * win(v)), us,
                   [0, .18, .40, .66, .80, 1], t=.024, trim=.018, sides="B", smooth=26, rivets=[(.16, .88), (.38, .88), (.62, .88), (.84, .88)], rivet_r=.011)
        cap.gash(b, (.56, .30), (.68, .56), .007)
        rosette(b, T(x, y, 4.062), .112, 10, (G, IV, BR), h=.9)
        for q in b.pieces[-3:]:
            q["armour"] = True
        skin(b, wrap(D, (-30, 208), .56, [(0, .76), (.25, .86), (.5, .96), (.75, .86), (1, .76)], lambda u, v: .012 + .016 * v), linspace(0, 1, 13), 3, t=.020, trim=.017, sides="BLR",
             smooth=45, rivets=[(.07, .62), (.5, .66), (.93, .62)], rivet_r=.010)
        # disc in front of the armpit, hanging on a strap
        c, n = V((x - .158, y - .318, 3.668)), V((.10, -1, .06)).normalized()
        strap(b, [c + V((.055, .070, .200)), c + V((.042, .026, .150)), c + V((.022, .002, .085)), c + V((.0, .0, .01))], lambda p: (0, -1, .35), .017, buckle_at=1)
        rosette(b, aim(c, c + n, up=(0, 0, 1)), .112, 10, (G, IV, ST), h=.9)
        b.cyl(c + V((.05, .18, .0)), c, .016, segs=6, mat=GN, bevel=0)
    with b.bone("upper_arm.L"), b.at(SP.arm_matrix()):
        for i, (s0, s1, o) in enumerate(((.84, 1.13, -.002), (1.16, 1.40, -.014), (1.43, 1.66, -.022))):
            skin(b, wrap(D, (-22 + 6 * i, 202 - 6 * i), s0, [(0, s1 - .10), (.25, s1 - .02), (.5, s1 + .04), (.75, s1 - .02), (1, s1 - .10)], lambda u, v, o=o: o + .018 * v), linspace(0, 1, 11),
                 [0, .5, 1], t=.018, trim=.015, sides="TBLR" if i else "BLR", smooth=45, rivets=[(.10, .55), (.90, .55)], rivet_r=.010)
        # slides the lames run on: seen in the gaps
        for a_ in (18, 62, 118, 164):
            strap(b, [D(a_, s_, -.032 - .008 * k) for k, s_ in enumerate((.78, 1.0, 1.2, 1.4, 1.62))], lambda p: (p.x - x, p.y - y, 0), .012, .006, mat=BR if a_ in (62, 118) else LE)
        with b.expose(.1):
            for zz, r in ((3.60, .188), (3.475, .178)):
                with b.at(T(x, y, zz)):
                    b.lathe([(r - .02, -.024), (r, -.012), (r, .012), (r - .02, .024)], segs=18, mat=GN, caps=(False, False), smooth=30)
        hit(b, D, 40, 1.24, .125, .070, 15)


# ================================================================== arms
def arm_core(b, plate_u):
    """Joint, rods, hoses and fork of the standard arm; plate_u(U) adds the plates of the upper arm."""
    x, y, z = SP.shoulder
    ez = SP.elbow_z
    b.cyl((x, y, z - .08), (x, y, ez + .05), .082, .070, segs=16, mat=GN)
    for zz in (3.52, 3.47, 3.42):
        with b.at(T(x, y, zz)):
            b.lathe([(.080, -.016), (.094, -.008), (.094, .008), (.080, .016)], segs=16, mat="rubber", caps=(False, False))
    U = K.upper_surf(x, y)
    with b.expose(.1):
        HL.ring_lathe(b, x, y, 3.27, .080, .040, .010)
        for ang, m_, r_ in ((22, BR, .011), (72, "rubber", .010), (150, "copper", .010)):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            b.tube(bezier([(x + .094 * ca, y + .094 * sa, 3.52), (x + .100 * ca, y + .100 * sa, 3.34), (x + .094 * ca, y + .094 * sa, 3.16)], 2), r_, segs=6, mat=m_)
    plate_u(U)
    for s in (-1, 1):
        b.piston((x + s * .055, y - .105, 3.40), (x + s * .055, y - .100, ez + .03), r=.024)
    b.hose([(x - .05, y + .10, 3.40), (x - .09, y + .14, 3.22), (x - .04, y + .12, 3.02)], .018, segs=6, mat="rubber", ribs=.042)
    for s in (-1, 1):
        with b.at(T(x + s * .088, y, ez + .055)):
            b.box((.028, .110, .19), mat=GN, bevel=.008, taper=(1, .8))


def fore_core(b, hub_w=.245):
    x, y, _ = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    b.hub(T(x, y, ez) @ R("Y", 90), .088, hub_w, mat=DK, bolts=6, segs=20)
    b.cyl((x, y, ez), (x, y, wz + .03), .074, .058, segs=14, mat=DK)
    with b.expose(.1):
        HL.ring_lathe(b, x, y, 2.94, .080, .040, .010)
        HL.ring_lathe(b, x, y, 2.74, .071, .040, .010)
        for ang, m_, r_ in ((24, BR, .010), (70, "rubber", .010)):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            b.tube(bezier([(x + .086 * ca, y + .086 * sa, 3.00), (x + .080 * ca, y + .080 * sa, 2.82), (x + .068 * ca, y + .068 * sa, 2.62)], 2), r_, segs=6, mat=m_)


def arm_l(b):
    """Guard arm: shell-shaped elbow and one large fluted gauntlet plate with a flared cuff."""
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        def upper(U):
            skin(b, wrap(U, (18, 176), [(0, 3.50), (.5, 3.56), (1, 3.50)], [(0, 3.27), (.35, 3.23), (.6, 3.20), (1, 3.28)]), 9, 3, t=.022, trim=.018, smooth=45,
                 rivets=[(.10, .5), (.90, .5)], rivet_r=.010)
            a, top, bot, off = K.PAD_UPPER
            pad(b, wrap(K.arm_shield_surf(x, y), a, top, bot, off), t=.026, trim=.018, smooth=26)
            with b.expose(0):
                for s in (-1, 1):
                    b.cyl((x + .125, y + s * .050, 3.285), (x + .292, y + s * .070, 3.235), .020, segs=8, mat=GN, bevel=0)
                    b.cyl((x + .268, y + s * .067, 3.242), (x + .296, y + s * .070, 3.234), .032, segs=8, mat=BR, bevel=0)
                with b.at(T(x + .140, y, 3.280)):
                    b.box((.034, .175, .085), mat=GN, bevel=.008)
            b.plate(wrap(U, (196, 340), [(0, 3.43), (1, 3.43)], [(0, 3.27), (.5, 3.24), (1, 3.27)], -.014), us=[0, .33, .66, 1], vs=3, t=.018, mat=GN, bevel=.005)
        with b.bone("upper_arm.L"):
            arm_core(b, upper)
        with b.bone("forearm.L"):
            fore_core(b)
            # shell over the elbow: widest behind and above the joint
            reach = pl([(-210, .130), (-150, .170), (-95, .225), (-45, .250), (0, .205), (40, .150), (75, .120)])
            shell(b, (x + .118, y + .004, ez), -205, 72, reach, dome=.072, ribs=11, depth=.0075, boss=.050, notch=.409)
            M = body_surf([(3.02, 3.02, .138, .150, .160, x, y), (2.90, 2.90, .154, .170, .176, x, y), (2.74, 2.74, .147, .160, .160, x, y), (2.60, 2.60, .136, .148, .146, x, y),
                           (2.50, 2.50, .148, .164, .160, x, y), (2.42, 2.42, .176, .196, .190, x, y)], n=2.45)
            hit(b, M, 30, 2.80, .165, .090, 40)
            hit(b, M, 156, 2.70, .120, .070, -20)
            # couter behind the joint
            skin(b, wrap(M, (84, 232), [(0, 3.06), (.35, 3.16), (.6, 3.20), (1, 3.08)], [(0, 2.96), (.5, 2.90), (1, 2.97)], lambda u, v: .016 + .030 * (1 - v) * math.sin(math.pi * u)),
                 9, 4, t=.022, trim=.016, smooth=45, rivets=[(.18, .76), (.84, .74)], rivet_r=.010)
            us, fl = fluted([0, .035, .5, .54, .58, .62, .65, .6786, .70, 1], (.07, .46, 4), (.74, .95, 2))
            win = ramp((.10, .1), (.30, .8), (.68, 1), (.82, 0))
            g = skin(b, wrap(M, (-34, 202), [(0, 2.945), (.3, 2.985), (.55, 2.940), (.8, 2.960), (1, 2.945)],
                             [(0, 2.475), (.25, 2.440), (.5, 2.415), (.64, 2.428), (.6786, 2.462), (.71, 2.432), (1, 2.475)], lambda u, v: .006 + .0175 * fl(u) * win(v)), us,
                     [0, .10, .30, .68, .82, .92, 1], t=.026, trim=.020, smooth=26, rivets=[(.045, .12), (.045, .80), (.955, .12), (.955, .80)], rivet_r=.011)
            g.line(b, [(u, .875 + .016 * (1 if k % 2 else -1)) for k, u in enumerate(linspace(.06, .94, 41))], .0028)
            # tally of won duels, painted by hand
            for i, (du, c) in enumerate(((0, 4), (.105, 4))):
                for k in range(c):
                    u0 = .485 + du + k * .0165
                    g.line(b, [(u0, .30 + .012 * (k % 3)), (u0 - .004, .485 + .010 * ((k + i) % 2))], [(0, .0045), (.5, .0052), (1, .0028)], RED)
                if c == 4:
                    g.line(b, [(.476 + du, .455), (.546 + du, .335)], [(0, .0045), (.5, .0052), (1, .0028)], RED)
            g.gash(b, (.50, .60), (.66, .74), .007)
            # inner side: leather sleeve and two buckled straps
            b.plate(wrap(M, (200, 328), 2.965, [(0, 2.50), (.5, 2.53), (1, 2.50)], -.020), bevel=0, us=5, vs=3, t=.014, mat="harness", back=False, smooth=60)
            for zz in (2.865, 2.625):
                strap(b, [M(a_, zz, -.002 + .034 * (abs(a_ - 264) / 72) ** 6) for a_ in (192, 206, 228, 252, 276, 300, 322, 334)], lambda p: (p.x - x, p.y - y, 0), .021,
                      buckle_at=4, studs=(0, 7))
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            hand(b, 1.22, grip=.034)
            with b.at(S(1.22)):           # lame over the knuckles: the closed hand of the guard side
                Kn = net([[(.082, -.098, -.142), (.098, 0, -.150), (.082, .098, -.142)], [(.094, -.104, -.185), (.110, 0, -.195), (.094, .104, -.185)],
                          [(.078, -.096, -.232), (.092, 0, -.246), (.078, .096, -.232)]])
                b.plate(Kn, bevel=.0025, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.012, trim=.011, rise=.004, smooth=24, rivets=[(.14, .3), (.86, .3)], rivet_r=.007)


def arm_r(b):
    """Sword arm: slim, with open lames; a small fluted disc on the elbow."""
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        def upper(U):
            for z0, z1, o in ((3.50, 3.40, .004), (3.375, 3.285, .000), (3.262, 3.185, -.004)):
                skin(b, wrap(U, (2, 184), [(0, z0 - .02), (.5, z0), (1, z0 - .02)], [(0, z1), (.5, z1 - .018), (1, z1)], lambda u, v, o=o: o + .010 * v), 9, 3, t=.016, trim=.012, smooth=45, rivets=[(.08, .5), (.92, .5)], rivet_r=.009)
            for a_ in (40, 92, 146):
                strap(b, [U(a_, zz, -.016) for zz in (3.52, 3.40, 3.28, 3.17)], lambda p: (p.x - x, p.y - y, 0), .010, .005, mat=BR if a_ == 92 else LE)
            b.plate(wrap(U, (196, 340), [(0, 3.43), (1, 3.43)], [(0, 3.27), (.5, 3.24), (1, 3.27)], -.014), us=[0, .33, .66, 1], vs=3, t=.018, mat=GN, bevel=.005)
        with b.bone("upper_arm.L"):
            arm_core(b, upper)
        with b.bone("forearm.L"):
            fore_core(b)
            F = K.forearm_surf(x, y)
            a, top, bot, off = K.PAD_RFOREARM
            pad(b, wrap(F, a, top, bot, off), t=.020, trim=.018, smooth=28, back=False)
            hit(b, F, 6, 2.82, .150, .080, 62)
            reach = pl([(-200, .100), (-90, .135), (-20, .145), (60, .110), (100, .100)])
            shell(b, (x + .124, y, ez), -200, 110, reach, r0=.030, dome=.040, ribs=10, depth=.005, rows=(0, .4, 1), t=.016, trim=.012, boss=.038)
            skin(b, wrap(F, (104, 226), [(0, 3.10), (.5, 3.175), (1, 3.10)], [(0, 2.985), (.5, 2.945), (1, 2.985)], lambda u, v: .022 + .026 * (1 - v) * math.sin(math.pi * u)), 7, 4, t=.020,
                 trim=.014, smooth=45, rivets=[(.14, .74), (.86, .74)], rivet_r=.010)
            us, fl = fluted([0, .035, .26, .31, .37, .43, .5, .57, .63, .69, .74, .97, 1], (.055, .215, 2), (.785, .945, 2))
            win = ramp((.10, 0), (.28, 1), (.70, 1), (.86, 0))
            skin(b, wrap(F, (-4, 188), [(0, 2.985), (.3, 2.985), (.55, 2.955), (.8, 2.985), (1, 2.985)], [(0, 2.63), (.3, 2.61), (.5, 2.59), (.7, 2.61), (1, 2.63)],
                         lambda u, v: .008 + .012 * fl(u) * win(v)), us, [0, .10, .28, .70, .86, 1], t=.022, trim=.016, smooth=26, rivets=[(.24, .88), (.76, .88)], rivet_r=.010)
            # inner side: dark shell, hinges behind, straps in front
            b.plate(wrap(F, (196, 348), [(0, 2.965), (.5, 2.93), (1, 2.965)], [(0, 2.65), (.5, 2.64), (1, 2.65)], -.010), bevel=0, us=[0, .25, .5, .75, 1], vs=3, t=.018, mat=GN, smooth=45)
            for zz in (2.885, 2.700):
                strap(b, [F(a_, zz, .000 + .030 * (abs(a_ - 274) / 86) ** 6) for a_ in (188, 204, 228, 252, 276, 300, 324, 344, 358)], lambda p: (p.x - x, p.y - y, 0), .018, buckle_at=5,
                      studs=(0, 8))
            # slim cuff of two lames
            for z0, z1, o in ((2.605, 2.545, .004), (2.560, 2.490, .014)):
                skin(b, wrap(F, (-4, 352), z0, [(0, z1), (.27, z1 - .022), (.5, z1), (.77, z1 - .010), (1, z1)], lambda u, v, o=o: o + .010 * v), 15, 2, t=.016, trim=.013, sides="B", smooth=45, rivets=[(.27, .45), (.77, .45)], rivet_r=.009)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            hand(b, 1.22, grip=.034)


# ================================================================== legs
def leg_core(b):
    """Machine of the standard leg down to the ankle; call inside the leg matrix."""
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    with b.bone("thigh.L"):
        b.cyl((hx, hy, hz - .10), (hx, hy, kz + .06), .105, .085, segs=16, mat=GN)
        with b.expose(.1):
            for z_, r_ in ((2.40, .108), (2.16, .100), (1.92, .094)):
                HL.ring_lathe(b, hx, hy, z_, r_, .044, .010)
            for ang, m_ in ((18, BR), (66, "rubber")):
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                b.tube(bezier([(hx + .112 * ca, hy + .112 * sa, 2.46), (hx + .102 * ca, hy + .102 * sa, 2.16), (hx + .094 * ca, hy + .094 * sa, 1.86)], 2), .011, segs=6, mat=m_)
        for s in (-1, 1):
            b.piston((hx + s * .078, hy - .125, 2.02), (hx + s * .078, hy - .115, kz + .05), r=.030)
            with b.at(T(hx + s * .108, hy, kz + .07)):
                b.box((.034, .150, .26), mat=GN, bevel=.010, taper=(1, .8))
        b.hose([(hx, hy + .12, 2.02), (hx + .01, hy + .18, 1.86), (hx, hy + .15, 1.66)], .024, segs=7, mat="rubber", ribs=.050)
        b.cyl((hx + .10, hy - .05, 2.80), (hx + .18, hy - .08, 2.74), .028, segs=8, mat=GN, bevel=0)
    with b.bone("shin.L"):
        b.hub(T(hx, hy, kz) @ R("Y", 90), .118, .315, mat=DK, bolts=6, segs=20)
        b.cyl((hx, hy, kz), (hx, hy, az + .04), .092, .070, segs=14, mat=DK)
        with b.expose(.1):
            for z_, r_ in ((1.40, .088), (1.12, .080), (.84, .073)):
                HL.ring_lathe(b, hx, hy, z_, r_, .046, .011)
            for ang, m_ in ((20, BR), (68, "rubber")):
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                b.tube(bezier([(hx + .100 * ca, hy + .100 * sa, 1.54), (hx + .086 * ca, hy + .086 * sa, 1.22), (hx + .078 * ca, hy + .078 * sa, .86)], 2), .011, segs=6, mat=m_)


def cuisse(b):
    hx, hy, _ = SP.hip
    Q = body_surf([(2.52, 2.52, .172, .188, .182, hx, hy), (2.36, 2.36, .188, .210, .198, hx, hy), (2.10, 2.10, .180, .200, .190, hx, hy), (1.90, 1.90, .172, .186, .176, hx, hy),
                   (1.80, 1.80, .176, .188, .176, hx, hy)], n=2.6)
    us, fl = fluted([0, .07, .45, .93, 1], (.10, .42, 3), (.48, .80, 3))
    win = ramp((.34, 0), (.60, .8), (.80, 1), (.90, 0))
    sh = skin(b, wrap(Q, (-84, 102), [(0, 2.38), (.40, 2.48), (1, 2.40)], [(0, 1.965), (.22, 1.925), (.45, 1.895), (.72, 1.925), (1, 1.935)],
                      lambda u, v: .006 + .010 * tent(u, .45, .30) + .0190 * fl(u) * win(v)), us, [0, .34, .60, .80, .90, 1], t=.028, trim=.020, smooth=26,
              rivets=[(.07, .16), (.93, .16), (.93, .88)], rivet_r=.012)
    skin(b, wrap(Q, (110, 268), [(0, 2.34), (.5, 2.30), (1, 2.34)], [(0, 1.98), (.5, 1.94), (1, 1.98)], -.010), 7, 4, t=.024, trim=.018, smooth=45,
         rivets=[(.10, .5), (.90, .5)], rivet_r=.011)
    return Q


def tasset_surf():
    hx, hy, _ = SP.hip
    return body_surf([(2.78, 2.78, .290, .372, .30, hx, hy), (2.62, 2.62, .300, .380, .30, hx, hy), (2.40, 2.40, .320, .392, .31, hx, hy), (2.10, 2.10, .328, .388, .30, hx, hy),
                      (1.84, 1.84, .318, .372, .29, hx, hy)], n=2.35)


def hip_lame(b):
    """Top lame of the tassets: covers the hip joint beside the skirt."""
    hx, hy, _ = SP.hip
    HS = body_surf([(0, 2.905, .035, .040, .035, hx, hy), (1, 2.885, .100, .115, .105, hx, hy), (2, 2.835, .170, .195, .180, hx, hy), (3, 2.765, .228, .262, .240, hx, hy),
                    (4, 2.690, .268, .318, .275, hx, hy), (5, 2.620, .290, .345, .290, hx, hy)], n=2.2)
    skin(b, wrap(HS, (16, 128), .2, [(0, 4.2), (.5, 4.8), (1, 4.2)], 0), 9, [0, .25, .5, .75, 1], t=.020, trim=.016, sides="LR", smooth=45, mat="ivory2",
         rivets=[(.14, .55), (.5, .50), (.86, .55)], rivet_r=.010)


def poleyn(b, big):
    """Fluted knee cop between two lames, with a shell-shaped wing on the outer side."""
    hx, hy, _ = SP.hip
    Kn = body_surf([(1.90, 1.90, .182, .192, .15, hx, hy), (1.78, 1.78, .196, .208, .15, hx, hy), (1.62, 1.62, .214, .232, .16, hx, hy), (1.44, 1.44, .196, .214, .165, hx, hy),
                    (1.30, 1.30, .176, .196, .17, hx, hy)], n=2.5)
    with b.bone("thigh.L"):
        skin(b, wrap(Kn, (-70, 74), 1.895, [(0, 1.765), (.5, 1.735), (1, 1.765)], lambda u, v: .004 + .010 * tent(u)), 9, 3, mat="ivory2", t=.020, trim=.016, sides="TLR", smooth=40,
             rivets=[(.08, .5), (.92, .5)], rivet_r=.011)
    with b.bone("shin.L"):
        us, fl = fluted([0, .07, .5, .93, 1], (.10, .46, 3), (.54, .90, 3))
        win = ramp((.10, 0), (.28, .9), (.46, 1), (.70, .9), (.90, 0))
        bulge = lambda u, v: .010 + .012 * math.sin(math.pi * v) + .034 * tent(u, .5, .44) ** 1.3 * tent(v, .46, .56) + .014 * tent(u, .5, .10) + .0170 * fl(u) * win(v)
        cop = skin(b, wrap(Kn, (-82, 80), [(0, 1.735), (.25, 1.765), (.5, 1.800), (.75, 1.765), (1, 1.735)], [(0, 1.49), (.25, 1.455), (.5, 1.395), (.75, 1.455), (1, 1.49)], bulge),
                   us, [0, .10, .28, .46, .70, .90, 1], t=.028, trim=.018, smooth=33, rivets=[(.06, .5), (.94, .5)], rivet_r=.013)
        lam = skin(b, wrap(Kn, (-74, 74), [(0, 1.515), (.5, 1.47), (1, 1.515)], [(0, 1.385), (.3, 1.355), (.5, 1.285), (.7, 1.355), (1, 1.385)], lambda u, v: .002 + .014 * tent(u) + .008 * v), 9, 3,
                   mat="ivory2", t=.020, trim=.018, sides="BLR", smooth=40, rivets=[(.08, .5), (.92, .5)], rivet_r=.011)
        k = 1.0 if big else .80
        reach = pl([(-230, .125 * k), (-160, .150 * k), (-95, .215 * k), (-55, .185 * k), (0, .150 * k), (60, .160 * k), (115, .130 * k), (140, .120 * k)])
        shell(b, (hx + .196, hy + .004, SP.knee_z), -222, 138, reach, r0=.036, dome=.052, ribs=12 if big else 11, depth=.006, rows=(0, .35, .7, 1), t=.018, trim=.014, boss=.044,
              notch=.375 if big else None)
    return Kn, cop, lam


def greave(b, left):
    """Smooth closed greave: fluted in front, hinged behind, buckled on the inner side. Carries the trophy seat."""
    hx, hy, _ = SP.hip
    N = K.shin_surf(hx, hy)
    c = 72 / 212
    us, fl = fluted([0, .025, c, .575, .615, .655, .70, .745, .79, .835, .88, .925, .965, 1], (.045, .315, 3), (.365, .54, 2))
    win = ramp((.08, 0), (.22, 1), (.66, .8), (.79, 0))
    front = skin(b, wrap(N, (-72, 140), [(0, 1.255), (.2, 1.30), (c, 1.345), (.50, 1.300), (.68, 1.275), (1, 1.245)], [(0, .545), (c, .520), (.7, .545), (1, .560)],
                         lambda u, v: .006 + .020 * tent(u, c, .20) * (1 - .4 * v) + .026 * max(0, v - .86) / .14 + .0175 * fl(u) * win(v)), us, [0, .08, .22, .44, .66, .79, .90, 1], t=.026,
                 trim=.018, smooth=26, rivets=[(.035, .10), (.035, .80), (.95, .10), (.95, .80)], rivet_r=.011)
    front.line(b, [(u, .835) for u in linspace(.03, .97, 12)], .0028)
    front.line(b, [(u, .868 + .011 * (1 if k % 2 else -1)) for k, u in enumerate(linspace(.05, .95, 33))], .0028)
    us, fl = fluted([0, .07, .93, 1], (.14, .86, 4))
    win = ramp((.08, 0), (.24, 1), (.60, 1), (.80, 0))
    rear = skin(b, wrap(N, (148, 276), [(0, 1.235), (.28, 1.27), (.63, 1.24), (1, 1.18)], [(0, .560), (.5, .545), (1, .555)],
                        lambda u, v: .004 + .026 * max(0, v - .86) / .14 + .0150 * fl(u) * win(v)), us, [0, .08, .24, .60, .80, .90, 1], t=.024, trim=.018, smooth=26)
    for zz in ((1.10, .70) if not left else (.86, .68)):        # hinges behind the seat of the trophy
        p = N(144, zz, .012)
        hinge(b, aim(p, N(144, zz, .2), up=(-p.y + hy, p.x - hx, 0)), .085)
    for zz in (1.12, .88, .68):
        strap(b, [N(a_, zz, .012 + .018 * (abs(a_ - 282) / 30) ** 2) for a_ in (255, 266, 277, 288, 299, 308)], lambda p: (p.x - hx, p.y - hy, 0), .018, buckle_at=2, studs=(0, 5))
    # flared lame over the ankle
    skin(b, wrap(N, (-136, 136), .570, [(0, .440), (.25, .415), (.5, .372), (.75, .415), (1, .440)], lambda u, v: .024 + .034 * v + .010 * tent(u, .5, .25)), 13, 3, mat="ivory2", t=.020, trim=.018,
         sides="BLR", smooth=45, rivets=[(.08, .5), (.92, .5)], rivet_r=.011)
    a, top, bot, off = K.PAD_LLEG if left else K.PAD_RLEG
    pad(b, wrap(N, a, top, bot, off), t=.020, trim=.018, smooth=26, us=4, back=False)
    return N, front


def leg_l(b):
    """Guard leg: one long tasset of three hinged plates."""
    hx, hy, _ = SP.hip
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        leg_core(b)
        with b.bone("thigh.L"):
            Q = cuisse(b)
            hip_lame(b)
            TS = tasset_surf()
            a = (-26, 112)
            us, fl = fluted([0, .07, .90, 1], (.12, .5556, 4), (.60, .85, 2))
            win = ramp((.10, 0), (.28, 1), (.55, .8), (.74, 0))
            for i, (z0, z1, o) in enumerate(((2.675, 2.420, .010), (2.412, 2.160, .012), (2.152, 1.860, .008))):
                lo = [(0, z1), (1, z1)] if i < 2 else [(0, z1 + .185), (.20, z1 + .070), (.42, z1 - .030), (.5, z1 - .020), (.5556, z1 + .034), (.60, z1 + .010), (.80, z1 + .115), (1, z1 + .220)]
                hi = z0 if i else [(0, z0 - .05), (.45, z0), (1, z0 - .02)]
                off = (lambda u, v, o=o: o + .006 * tent(u, .42, .30)) if i < 2 else (lambda u, v, o=o: o + .006 * tent(u, .42, .30) + .0190 * fl(u) * win(v))
                sh = skin(b, wrap(TS, a, hi, lo, off), 9 if i < 2 else us, [0, .5, 1] if i < 2 else [0, .10, .28, .55, .74, 1], t=.024, trim=.019, smooth=26,
                          rivets=[(.10, .5), (.90, .5)] if i < 2 else [(.07, .16), (.93, .16)], rivet_r=.011)
                if i == 1:
                    sh.gash(b, (.28, .30), (.56, .66), .009)
                    sh.gash(b, (.52, .22), (.64, .46), .005)
                elif not i:
                    sh.line(b, [(u, .55 + .12 * (1 if k % 2 else -1)) for k, u in enumerate(linspace(.17, .83, 25))], .0030)
            for zz, aa in ((2.416, (8, 84)), (2.156, (10, 78))):
                for a_ in aa:
                    hinge(b, aim(TS(a_, zz, .020), TS(a_, zz, .2), up=(0, 0, 1)), .088, leaf=.034)
            for a_ in (12, 52, 92):          # straps that hang the tasset on the skirt
                strap(b, [TS(a_, zz, o) for zz, o in ((2.765, .004), (2.72, .010), (2.665, .024), (2.595, .024))], lambda p: (p.x - hx, p.y - hy, 0), .020, buckle_at=2, studs=(3,))
        Kn, cop, _ = poleyn(b, True)
        with b.bone("shin.L"):
            N, front = greave(b, True)
            hit(b, N, 8, .98, .190, .085, 72)
            hit(b, TS, 30, 2.26, .165, .100, -28)
            hit(b, TS, 84, 2.52, .120, .070, 15)
            front.gash(b, (.24, .62), (.46, .72), .007)
    foot(b)


def leg_r(b):
    """Stepping leg: two short tassets, the fluted cuisse stays free."""
    hx, hy, _ = SP.hip
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        leg_core(b)
        with b.bone("thigh.L"):
            Q = cuisse(b)
            hip_lame(b)
            TS = tasset_surf()
            for i, (z0, z1, o, a) in enumerate(((2.675, 2.490, .010, (-10, 106)), (2.515, 2.345, -.014, (-4, 100)))):
                lo = [(0, z1 + .030), (.5, z1 - .012), (1, z1 + .030)] if not i else [(0, z1 + .060), (.25, z1 + .010), (.5, z1 - .045), (.75, z1 + .010), (1, z1 + .060)]
                sh = skin(b, wrap(TS, a, [(0, z0 - .03), (.5, z0 + .01), (1, z0 - .03)], lo, lambda u, v, o=o: o + .010 * v), 9, 3, t=.022, trim=.018, sides="BLR" if i else "LRTB", smooth=45, rivets=[(.10, .5), (.90, .5)], rivet_r=.011)
                if not i:
                    sh.line(b, [(u, .52 + .15 * (1 if k % 2 else -1)) for k, u in enumerate(linspace(.17, .83, 21))], .0030)
            for a_ in (18, 78):
                strap(b, [TS(a_, zz, o) for zz, o in ((2.765, .004), (2.72, .010), (2.665, .024), (2.595, .024))], lambda p: (p.x - hx, p.y - hy, 0), .020, buckle_at=2, studs=(3,))
        Kn, cop, _ = poleyn(b, False)
        with b.bone("shin.L"):
            cop.gash(b, (.58, .30), (.74, .66), .007)
            N, front = greave(b, False)
            hit(b, Kn, 22, 1.60, .165, .100, -18)
            hit(b, Q, 40, 2.14, .165, .095, 30)
            hit(b, N, -30, .84, .130, .070, 60)
            # a mended place on the shin: riveted steel patch
            n0 = len(b.pieces)
            P = lambda u, v: front.P(lerp(.245, .425, u), lerp(.205, .345, v) + .018 * (u - .5)) + front.n(lerp(.245, .425, u), lerp(.205, .345, v)) * .016
            b.plate(P, bevel=.003, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, mat=ST, back=False, smooth=40,
                    rivets=[(.08, .14), (.36, .12), (.64, .12), (.92, .14), (.08, .86), (.36, .88), (.64, .88), (.92, .86)], rivet_r=.0085, rivet_mat=GN)
            armour(b, n0)
    foot(b)


def foot(b):
    """Pointed sabaton on a flat sole: five close lames, long toe cap with a ridge, spur at the heel."""
    W, heel, toe, top, sole = .186, .215, -.690, .480, .050
    hinge_y = -.312
    with b.at(SP.foot_matrix()):
        with b.bone("foot.L"):
            o = [(-W * .72, heel), (W * .72, heel), (W, heel * .35), (W * 1.02, hinge_y), (-W * 1.02, hinge_y), (-W, heel * .35)]
            b.prism(o, sole, mat=DK, bevel=.008, side_mat="rubber")
            with b.at(T(0, 0, sole)):
                b.prism([(x * .9, y * .94) for x, y in o], .030, mat=GN, bevel=.006)
            b.cyl((-W * .74, 0, top * .86), (W * .74, 0, top * .86), .068, segs=16, mat=GN, bevel=.008)
            b.cyl((-W * .80, 0, top * .86), (W * .80, 0, top * .86), .036, segs=12, mat=G, bevel=.006)
            with b.at(T(0, .0, top * .50)):
                b.box((W * 1.05, .20, top * .62), mat=DK, bevel=.02, taper=(.72, .6))
            for s in (-1, 1):
                b.piston((s * W * .62, .10, top * .22), (s * W * .48, .02, top * .84), r=.019, segs=8)

        def arch(y0, y1, w0, w1, h0, h1, dip=.045, n=2.3):
            def P(u, v):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** n + abs(c) ** n) ** (-1 / n)
                w, h = lerp(w0, w1, v), lerp(h0, h1, v)
                return V((w * s * q, lerp(y0, y1, v) - dip * (abs(c) ** 1.5) * v, zb + (h - zb) * c * q + .012 * tent(u, .5, .12)))
            return P
        zb, ym, n = sole * .9, heel * .15, 4
        with b.bone("foot.L"):
            for i in range(n):
                f0, f1 = i / n, (i + 1) / n
                y0, y1 = lerp(ym, hinge_y, f0) + .020, lerp(ym, hinge_y, f1) - .020
                h0, h1 = lerp(top * .88, top * .43, f0 ** .8), lerp(top * .82, top * .41, f1 ** .8)
                o_ = .010 * (n - i)
                b.plate(arch(y0, y1, W * 1.02 + o_, W * 1.05 + o_, h0 + o_, h1 + o_), bevel=0, us=[0, .14, .34, .5, .66, .86, 1], vs=[0, .5, 1], t=.016, trim=.015, sides="B", inlay=False, rise=.005,
                        smooth=45, rivets=[(.10, .45), (.90, .45)], rivet_r=.009)
            tg = body_surf([(0, top * .62, W * .80, .165, .1), (1, top * 1.02, W * .66, .130, .1)], n=2.5)
            b.plate(wrap(tg, (-74, 74), [(0, .72), (.5, 1), (1, .72)], 0), bevel=0, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.016, trim=.016, sides="TLR", rise=.005, smooth=45)
            hs = body_surf([(0, zb - .01, W * .98, .1, heel * 1.06), (1, top * .50, W * .86, .1, heel * .98), (2, top * 1.02, W * .70, .1, heel * .80)], n=2.6)
            b.plate(wrap(hs, (96, 264), [(0, 1.25), (.5, 2), (1, 1.25)], 0), bevel=0, us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.018, trim=.018, sides="TLR", rise=.006, smooth=45)
            # spur
            strap(b, [(s_ * W * 1.0, y_, top * .46 + .03 * (y_ > .1)) for s_, y_ in ((-1, .02), (-1, .10), (-.70, heel * 1.06), (0, heel * 1.17), (.70, heel * 1.06), (1, .10), (1, .02))],
                  lambda p: (p.x, max(p.y, .001) * 1.2, 0), .013, .008, buckle_at=5)
            z_ = top * .46 + .03
            b.loft([[V((x, y, z_ + d)) for x, d in ((-.016 * k, 0), (0, .012 * k), (.016 * k, 0), (0, -.012 * k))] for y, k in ((heel * 1.12, 1.2), (heel * 1.35, .8), (heel * 1.62, .7))], mat=G, smooth=30)
            with b.at(T(0, heel * 1.70, z_ + .004), R("Y", 90), T(0, 0, -.005)):
                b.prism([((.040 if k % 2 == 0 else .019) * math.cos(math.pi * k / 7), (.040 if k % 2 == 0 else .019) * math.sin(math.pi * k / 7)) for k in range(14)], .010, mat=BR, bevel=0)
        with b.bone("toe.L"):
            prof = [(0, 1.02), (.25, .96), (.50, .78), (.72, .53), (.90, .24), (1, .05)]
            L = lambda f: lerp(hinge_y - .006, toe, f)
            b.prism([(W * w, L(f)) for f, w in prof] + [(-W * w, L(f)) for f, w in reversed(prof)], sole, mat=DK, bevel=.007, side_mat="rubber")
            b.cyl((-W * .9, hinge_y, sole + .03), (W * .9, hinge_y, sole + .03), .030, segs=10, mat=GN)
            ht, width = top * .43, pl(prof)

            def cap(u, f, o=0.0):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** 2.3 + abs(c) ** 2.3) ** (-1 / 2.3)
                h = lerp(ht, zb + .034, f ** 1.05) + o
                return V(((W * (width(f) * 1.03 + .035) + o) * s * q, L(f) + .006 - .026 * abs(c) ** 2 * (1 - f), zb + (h - zb) * c * q + .022 * tent(u, .5, .17) * (1 - f * .5)))
            for f0, f1, o in ((0, .25, .016), (.21, .46, .008)):
                b.plate(inlay=False, P=lambda u, v: cap(u, lerp(f0, f1, v), o), bevel=0, us=[0, .13, .32, .5, .68, .87, 1], vs=2, t=.014, trim=.014, sides="B", rise=.005, smooth=45, mat="ivory2",
                        rivets=[(.10, .45), (.90, .45)], rivet_r=.009)
            b.plate(lambda u, v: cap(u, lerp(.42, 1, v)), bevel=0, us=[0, .13, .32, .5, .68, .87, 1], vs=[0, .33, .66, .88, 1], t=.016, trim=.014, sides="B", rise=.005, smooth=40)


# shared with the standard set; only the checks in scratch look these up here
mounts, cape, ATTACHMENTS, torso_arm_rings = K.mounts, K.cape, K.ATTACHMENTS, K.torso_arm_rings
