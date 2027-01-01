"""Iron boar (CRT-A), 1.2 m at the shoulder: a wild boar with the remains of war gear grown into its hide
(docs/concepts/beast.png, variant C). First of all a real animal: proportions after Sus scrofa (head a third of
the length, high shoulder hump, narrow hips, short slim legs, long straight wedge of a skull).

One skinned mesh. The animal (skin, bristles) has blended weights; plates, spikes, tusks and hooves are rigid.
Build order: muscles as a distance field -> quad skin (sculpt.py) -> bone weights -> plates laid on the back ->
bristle tufts that follow the lie of the hair and come out from under the torn rims.

Bones: root, hips, spine_1 .. spine_3 (rump to shoulders), neck, head, jaw, ear.L/R, tail_1 .. tail_3,
  front legs  shoulder, upper, lower, hoof_F  (.L/.R)   shoulder blade, upper arm, forearm, foot
  hind legs   thigh, shin, hock, hoof_B       (.L/.R)
Faces -Y, origin on the ground below the middle of the trunk. The mouth stands open by a finger's width; the
jaw opens about X (+20 degrees is a full scream).
"""
import copy
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

import sculpt as SC
from aegis.assets import Asset, chain_weights, finish
from aegis.geo import MIRROR, R, S, T, Build, aim, bezier, lerp, linspace, pl as poly
from aegis.palette import surface_id

# ------------------------------------------------------------------ skeleton, left side
J = dict(
    hips=(0, .60, .865), sp1=(0, .36, .905), sp2=(0, .08, .935), sp3=(0, -.18, .960), nk=(0, -.46, .935), hd=(0, -.76, .865), nose=(0, -1.31, .605),
    jaw0=(0, -.84, .745), jaw1=(0, -1.24, .535),
    sh0=(.105, -.24, 1.03), sh1=(.185, -.455, .700), el=(.198, -.270, .550), ca=(.188, -.318, .300), fe=(.186, -.340, .120), ft=(.186, -.420, .020),
    hp=(.130, .500, .820), st=(.186, .310, .545), ho=(.170, .640, .372), fr=(.168, .600, .125), fb=(.168, .520, .020),
    t0=(0, .735, .860), t1=(0, .815, .755), t2=(0, .845, .615), t3=(0, .835, .475), ear0=(.092, -.770, .990), ear1=(.182, -.745, 1.165))
J = {k: V(v) for k, v in J.items()}
MOUTH = -.985                                      # y of the corner of the mouth


def bone_table():
    f, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .25)), None, f), "hips": (J["sp1"], J["hips"], "root", up), "spine_1": (J["sp1"], J["sp2"], "hips", up), "spine_2": (J["sp2"], J["sp3"], "spine_1", up),
         "spine_3": (J["sp3"], J["nk"], "spine_2", up), "neck": (J["nk"], J["hd"], "spine_3", up), "head": (J["hd"], J["nose"], "neck", up), "jaw": (J["jaw0"], J["jaw1"], "head", up),
         "tail_1": (J["t0"], J["t1"], "hips", f), "tail_2": (J["t1"], J["t2"], "tail_1", f), "tail_3": (J["t2"], J["t3"], "tail_2", f)}
    side = {"ear": ("ear0", "ear1", "head", f), "shoulder": ("sh0", "sh1", "spine_3", f), "upper": ("sh1", "el", "shoulder", f), "lower": ("el", "ca", "upper", f), "hoof_F": ("fe", "ft", "lower", up),
            "thigh": ("hp", "st", "hips", f), "shin": ("st", "ho", "thigh", f), "hock": ("ho", "fr", "shin", f), "hoof_B": ("fr", "fb", "hock", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in side.items():
            b[f"{n}.{s}"] = (m @ J[h], m @ J[t], f"{p}.{s}" if p in side else p, r)
    return b


BONES = bone_table()


# ------------------------------------------------------------------ anatomy
def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mouth_line(y):
    """Height of the gap between the lips along the snout."""
    t = np.clip((MOUTH - y) / .38, 0, 1)
    return .636 - .104 * t + .008 * np.sin(t * 8.5)


EYE = [0, -.952, .838]                             # x is found on the surface


def surface_x(F, y, z):
    x = np.linspace(0, .3, 600)
    d = F(np.stack([x, 0 * x + y, 0 * x + z], 1), False)
    return float(x[np.argmax(d > 0)])


def anatomy():
    F = SC.Field()
    e, c, rx = F.ell, F.cap, lambda d: SC.rot("x", d)
    # trunk: short and deep, hump over the shoulder blades, flank drawn up, falling croup
    e((0, -.12, .795), (.255, .44, .330))
    e((0, .17, .760), (.245, .39, .275), .14)
    e((0, .44, .790), (.180, .30, .228), .14)
    e((0, -.26, 1.000), (.135, .36, .205), .16)
    e((0, -.45, .745), (.185, .23, .245), .12)                       # brisket
    # front quarter
    e((.150, -.325, .825), (.108, .190, .270), .09, rx(-22))         # shoulder muscle
    e((.182, -.315, .625), (.074, .115, .135), .07, rx(20))          # triceps
    c((.190, -.350, .585), (.196, -.290, .520), .084, .072, .07)
    c((.198, -.285, .535), (.190, -.322, .335), .070, .042, .05)     # forearm
    e((.198, -.328, .445), (.042, .046, .085), .05, rx(10))
    e((.188, -.322, .296), (.044, .048, .050), .04)                  # wrist
    c((.187, -.318, .285), (.186, -.342, .140), .036, .034, .03)
    c((.186, -.342, .140), (.186, -.372, .070), .040, .043, .03)
    # hind quarter: ham, stifle, gaskin, hock
    e((.118, .480, .735), (.100, .200, .225), .10, rx(24))
    c((.140, .470, .710), (.182, .345, .560), .135, .086, .08)
    e((.128, .610, .660), (.066, .085, .150), .08, rx(-10))
    c((.184, .345, .555), (.172, .590, .400), .080, .040, .06)
    e((.174, .510, .470), (.044, .066, .070), .06, rx(-46))
    e((.170, .664, .398), (.024, .030, .040), .045)                  # point of the hock
    c((.170, .628, .365), (.168, .604, .140), .038, .031, .035)
    c((.168, .604, .140), (.168, .570, .070), .036, .040, .03)
    # neck and head: one long wedge that grows out of the shoulders
    c((0, -.34, .905), (0, -.72, .850), .275, .215, .14, (.84, 1, 1.05))
    e((0, -.80, .855), (.145, .215, .185), .09)                      # skull
    c((0, -.78, .880), (0, -1.225, .662), .118, .062, .09, (1, 1, 1.0))      # straight bridge of the nose
    c((0, -.90, .770), (0, -1.240, .618), .132, .072, .07, (.86, 1, 1.0))    # upper jaw
    e((0, -1.318, .604), (.074, .016, .064), .030, rx(16))           # disc
    e((.088, -.800, .735), (.066, .150, .140), .07, rx(12))          # jowl
    c((0, -.82, .680), (0, -1.225, .545), .118, .050, .05, (.95, 1, .95))    # lower jaw
    e((.076, -.935, .880), (.036, .080, .024), .04, rx(26))          # brow
    e((.056, -1.160, .635), (.030, .056, .036), .035, rx(20))        # lip over the tusk
    e((.094, -.905, .775), (.028, .095, .028), .04, rx(22))          # cheek bone

    def mouth(p):
        gape = .0035 + .0065 * np.clip((MOUTH - p[:, 1]) / .36, 0, 1)
        return np.maximum(np.abs(p[:, 2] - mouth_line(p[:, 1]) + .7 * p[:, 0] ** 2) - gape, p[:, 1] - MOUTH)
    F.cut(mouth, .008)
    F.cut(lambda p: SC.ellipsoid(p, (.028, -1.338, .606), (.0150, .034, .0205), rx(16)), .006)
    EYE[0] = surface_x(F, EYE[1], EYE[2])
    F.cut(lambda p: SC.ellipsoid(p, (EYE[0] + .004, EYE[1] - .002, EYE[2]), (.020, .027, .017)), .018)

    # creases and sinews
    def snout_wrinkles(p):
        m = ramp(-p[:, 1], 1.03, 1.11) * (1 - ramp(-p[:, 1], 1.25, 1.29)) * ramp(p[:, 2] - mouth_line(p[:, 1]), .02, .06)
        return .0060 * m * np.sin((p[:, 1] + 1.8 * p[:, 0] ** 2 + .25 * p[:, 2]) * 2 * math.pi / .040)

    def neck_folds(p):
        y = p[:, 1] - .55 * (p[:, 2] - .8)
        m = ramp(-y, .58, .64) * (1 - ramp(-y, .74, .80)) * (1 - ramp(p[:, 2], .88, .98)) * ramp(p[:, 0], .06, .14)
        return .010 * m * np.sin(y * 2 * math.pi / .075)

    def ribs(p):
        m = ramp(p[:, 1], -.10, .04) * (1 - ramp(p[:, 1], .30, .40)) * ramp(p[:, 2], .56, .66) * (1 - ramp(p[:, 2], .82, .94)) * ramp(p[:, 0], .13, .19)
        return .0045 * m * np.sin((p[:, 1] - .45 * (p[:, 2] - .7)) * 2 * math.pi / .085)

    def lumps(p):
        n = np.sin(p[:, 1] * 11 + 2.1 * np.sin(p[:, 2] * 7)) * np.sin(p[:, 2] * 13 + 1.7 * np.sin(p[:, 1] * 5)) + .5 * np.sin(p[:, 1] * 27 + p[:, 0] * 9) * np.sin(p[:, 2] * 23)
        return .0045 * n * ramp(p[:, 2], .35, .55) * (1 - ramp(-p[:, 1], .80, .95))
    F.warp += [snout_wrinkles, neck_folds, ribs, lumps]
    return F


class Back:
    """Trunk as a surface: angle a (0 along the spine, 90 left flank, 180 belly) and y -> point and normal."""

    def __init__(self, F):
        self.A, self.Y, self.z = np.arange(-180, 181, 6.0), np.arange(-.86, .74, .03), .80
        a, y = np.meshgrid(np.radians(self.A), self.Y, indexing="ij")
        d = np.stack([np.sin(a), 0 * a, np.cos(a)], -1).reshape(-1, 3)
        o = np.stack([0 * y, y, 0 * y + self.z], -1).reshape(-1, 3)
        lo, hi = np.full(len(d), .02), np.full(len(d), .62)
        for r in np.arange(.02, .50, .02):                            # first way out, so that legs do not count
            out = F(o + d * r, False) > 0
            hi = np.where(out & (hi > .6), r, hi)
        lo = hi - .02
        for _ in range(12):
            m = (lo + hi) / 2
            i = F(o + d * m[:, None], False) < 0
            lo, hi = np.where(i, m, lo), np.where(i, hi, m)
        p = o + d * lo[:, None]
        n = a.shape
        self.p, self.n = p.reshape(*n, 3), F.grad(p, False).reshape(*n, 3)

    def __call__(self, a, y, off=0.0):
        i, j = (a + 180) / 6, (y - self.Y[0]) / .03
        i0, j0 = min(max(int(i), 0), len(self.A) - 2), min(max(int(j), 0), len(self.Y) - 2)
        u, v = i - i0, j - j0
        w = ((1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v)
        k = ((i0, j0), (i0 + 1, j0), (i0, j0 + 1), (i0 + 1, j0 + 1))
        p = sum(q * self.p[c] for q, c in zip(w, k))
        n = sum(q * self.n[c] for q, c in zip(w, k))
        return V(p + n / np.linalg.norm(n) * off)


# ------------------------------------------------------------------ war gear
def forged(B):
    """The back without its muscles: what a smith would hammer out. Never lies below the hide."""
    G = copy.copy(B)
    p = B.p.copy()
    for _ in range(10):
        q = np.concatenate([p[-2:-1], p, p[1:2]], 0)
        p = (q[:-2] + 2 * p + q[2:]) / 4
        q = np.concatenate([2 * p[:, :1] - p[:, 1:2], p, 2 * p[:, -1:] - p[:, -2:-1]], 1)
        p = (q[:, :-2] + 2 * p + q[:, 2:]) / 4
    c = np.stack([0 * B.p[..., 0], B.p[..., 1], 0 * B.p[..., 0] + B.z], -1)
    r0, r1 = np.linalg.norm(B.p - c, axis=-1), np.linalg.norm(p - c, axis=-1)
    d = (B.p - c) / r0[..., None]
    G.p = c + d * (r1 + .5 * np.maximum(r0 - r1, 0))[..., None]
    G.n = np.stack([ndi_blur(B.n[..., i]) for i in range(3)], -1)
    return G


def ndi_blur(a, n=6):
    for _ in range(n):
        q = np.pad(a, 1, mode="edge")
        a = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + 4 * a) / 8
    return a


def gear(b, B):
    """Old plates: bone, y range, angle of the upper and lower rim (jagged where it is torn), height above the hide."""
    G = forged(B)

    def plate(bone, y0, y1, top, bot, off=.012, sink=.016, us=None, vs=6, mat="old_iron", skew=0.0, rivets=(), flip=False, t=.007, two=False):
        """top / bot: angle, or (smooth rim, [(u, eaten rim)]): only the last strip of the plate is ragged."""
        def split(e):
            if not isinstance(e, tuple):
                f = poly(e) if isinstance(e, list) else (lambda u: e)
                return f, f, []
            return poly(e[0]), poly(e[1]), [x for x, _ in e[1]]
        (ft, jt, ut), (fb, jb, ub) = split(top), split(bot)
        vv = ([0, .14] if two else [0]) + list(linspace(.14 if two else 0, .86, vs)[1:]) + [1]

        def P(u, v):
            a = lerp(ft(u), fb(u), v) + (jb(u) - fb(u)) * max(0, v - .86) / .14 + ((jt(u) - ft(u)) * max(0, .14 - v) / .14 if two else 0)
            edge = max(0, v - .70) / .30
            if two:
                edge = max(edge, max(0, .30 - v) / .30)
            y = lerp(y0, y1, u) + skew * abs(a) / 90
            # stiff in the middle, the lower rim sinks into the hide, here more, there less
            p = G(a, y, off + .006 * math.sin(math.pi * u)).lerp(B(a, y, off - sink * (.75 + .25 * math.sin(u * 9 + y0 * 20))), edge ** 1.6)
            k = .0022 * math.sin(a * .31 + y * 47) * math.sin(y * 31 - a * .17)          # dents
            return p * (1 + k)
        u_ = sorted({0, 1, *ut, *ub}) if (ut or ub) else linspace(0, 1, 5)
        u_ = [u for i, u in enumerate(u_) if i in (0, len(u_) - 1) or u - u_[i - 1] > .03]
        with b.bone(bone):
            at = b.plate(P, us=us or u_, vs=vv, t=t, trim=0, mat=mat, back=False, bevel=.0016, flip=flip, smooth=34, inlay=False)
            for u, v in rivets:
                b.rivet(at(u, v), .0085, "old_iron", segs=6)
        return at

    def spike(bone, p, d, h, r=.019, bent=0.0, broken=False):
        """Forged spike in a riveted foot; some have snapped off."""
        p, nrm, _, _ = seat.ray_cast(V((0, p, 2)), V((0, 0, -1)))      # sits on the plate, whatever lies on top there
        m = aim(p - V(d).normalized() * .004, p + V(d))
        with b.bone(bone), b.at(m):
            b.lathe([(r * 1.75, -.016), (r * 1.6, .004), (r * 1.15, .010), (r * 1.0, .012)], segs=8, mat="old_iron", caps=(False, False), smooth=30)
            k = [V((0, 0, .010)), V((0, bent * .2, h * .45)), V((0, bent, h))]
            rr = [r, r * .68, r * .40 if broken else .0012]
            ring = [[q + V((rad * math.cos(math.pi / 2.5 * i), rad * math.sin(math.pi / 2.5 * i), (.008 * (i % 2) if broken and n == 2 else 0))) for i in range(5)] for n, (q, rad) in enumerate(zip(k, rr))]
            b.loft(ring, mat="iron", caps=(False, broken), smooth=24)

    def rim(base, seed, n=10, rough=3.2, tears=(), sign=1):
        """Rim eaten by rust: small irregular steps, and a few real tears (u, width, depth in degrees)."""
        r = np.random.default_rng(seed)
        f = poly(base)
        out = []
        for i in range(n + 1):
            u = min(max((i + (r.uniform(-.28, .28) if 0 < i < n else 0)) / n, 0), 1)
            d = r.normal(0, rough)
            for tu, tw, td in tears:
                d -= td * max(0, 1 - abs(u - tu) / tw)
            out.append((u, f(u) + sign * d))
        return base, out
    # crinet: two lames over the neck
    plate("neck", -.665, -.520, rim([(0, -47), (1, -51)], 3, 5, 2.0, sign=-1), rim([(0, 48), (1, 54)], 4, 6, 2.4, [(.55, .2, 9)]), off=.014, vs=7, mat="old_iron", two=True, skew=-.045, rivets=[(.22, .14), (.22, .86), (.2, .5)])
    plate("spine_3", -.545, -.385, rim([(0, -58), (1, -62)], 5, 5, 2.0, [(.7, .25, 12)], sign=-1), rim([(0, 60), (1, 63)], 6, 6, 2.2), off=.018, vs=7, mat="old_iron", two=True, skew=-.045,
          rivets=[(.25, .10), (.25, .30), (.25, .70), (.25, .90)])
    # shoulder plates, the right one torn open at its rear corner
    plate("spine_3", -.430, .000, [(0, 9), (1, 8)], rim([(0, 66), (.18, 80), (.45, 87), (.75, 83), (1, 62)], 7, 12, 2.4, [(.36, .07, 15)]), off=.016, vs=6, mat="old_iron",
          rivets=[(.06, .10), (.06, .55), (.94, .10), (.94, .50), (.62, .88), (.22, .84), (.5, .08)])
    plate("spine_3", -.430, -.015, [(0, -9), (1, -8)], rim([(0, -66), (.18, -80), (.45, -84), (.60, -74), (.70, -50), (1, -36)], 8, 12, 2.6, [(.30, .06, 10)], sign=-1), off=.016, vs=6, mat="old_iron", flip=True,
          rivets=[(.06, .10), (.06, .55), (.94, .18), (.42, .88), (.16, .82), (.5, .08)])
    # ridge strap that holds both shoulder plates
    plate("spine_3", -.450, .010, -13, [(0, 13), (.33, 12), (.66, 13), (1, 12)], off=.026, sink=.006, vs=3, mat="old_iron", two=True, rivets=[(.05, .2), (.05, .8), (.95, .2), (.95, .8)])
    # back plate and the last torn lame over the loin
    plate("spine_2", -.045, .220, rim([(0, -60), (1, -50)], 9, 7, 2.6, [(.62, .16, 14)], sign=-1), rim([(0, 72), (.5, 70), (1, 58)], 10, 8, 2.6, [(.66, .12, 12)]), off=.012, vs=8, mat="old_iron", two=True,
          rivets=[(.1, .07), (.1, .28), (.1, .74), (.1, .92), (.9, .25), (.9, .75)])
    plate("spine_1", .195, .385, rim([(0, -40), (.5, -40), (1, -22)], 11, 6, 3.0, [(.5, .2, 8)], sign=-1), rim([(0, 56), (.5, 52), (1, 36)], 12, 6, 3.0, [(.4, .15, 9)]), off=.010, vs=6, mat="old_iron", two=True,
          rivets=[(.1, .1), (.1, .9), (.1, .5)])
    vs, fs = [], []
    for pc in b.pieces:
        fs += [[i + len(vs) for i in f] for f in pc["f"]]
        vs += [V(v) for v in pc["v"]]
    seat = BVHTree.FromPolygons(vs, fs)
    for bone, y, h, tilt, bent, broken in (("neck", -.625, .070, .45, .0, False), ("spine_3", -.490, .095, .50, .012, False), ("spine_3", -.345, .050, .45, 0, True), ("spine_3", -.215, .125, .55, .0, False),
                                           ("spine_3", -.075, .105, .60, .018, False), ("spine_2", .075, .115, .62, .0, False), ("spine_2", .175, .040, .60, 0, True), ("spine_1", .300, .080, .70, .014, False)):
        spike(bone, y, (0, tilt * .8, 1), h, bent=bent, broken=broken)


def straps(b, B):
    """Girth of cracked leather around the belly, riveted to the back plate at both ends."""
    def P(u, v):
        a = lerp(58, 318, v)
        up = max(0, 1 - min(v, 1 - v) / .10)
        a = a if a <= 180 else a - 360
        return B(a, .055 + .048 * u + .03 * math.sin(math.radians(a)) * (1 - up), .011 + .016 * min(1, up * 1.6))
    at = b.plate(P, us=2, vs=[0, .03, .06, .10, .16, .24, .32, .41, .5, .59, .68, .76, .84, .90, .94, .97, 1], t=.006, mat="leather", back=False, bevel=0, smooth=60, inlay=False)
    for v in (.018, .982):
        b.rivet(at(.5, v), .011, "old_iron", segs=6)


def swell(F, B):
    """Hide that has crept up around the lower rims, thick in some places, gone in others."""
    pts = []
    for y0, y1, a0, am, a1 in ((-.44, -.01, 66, 92, 63), (-.44, -.13, -66, -90, -74), (-.03, .215, 74, 72, 58), (-.03, .215, -62, -62, -50), (-.66, -.40, 50, 56, 63), (-.66, -.40, -49, -56, -62), (.215, .385, 56, 52, 36)):
        for u in np.linspace(0, 1, 26):
            a = a0 * (1 - u) ** 2 + 2 * am * u * (1 - u) + a1 * u * u
            pts.append([*B(a + math.copysign(2.0, a), lerp(y0, y1, u)), .55 + .45 * math.sin(u * 13 + y0 * 31)])
    Lp = np.array([q for q in pts if q[0] > 0] + [(-x, y, z, k) for x, y, z, k in pts if x < 0])      # the field is symmetric

    def roll(p):
        out = np.zeros(len(p))
        for i in range(0, len(p), 20000):
            d = np.linalg.norm(p[i:i + 20000, None] - Lp[None, :, :3], axis=2)
            j = d.argmin(1)
            out[i:i + 20000] = .017 * Lp[j, 3] * np.exp(-(d[np.arange(len(j)), j] / .024) ** 2)
        return out
    F.warp.append(roll)


# ------------------------------------------------------------------ solid parts
def grain(pc, k):
    """Box mapping of a piece with its texture k times finer (k < 1: smoother)."""
    v = np.asarray(pc["v"])
    uv = []
    for f in pc["f"]:
        ax = int(np.argmax(np.abs(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]))))
        uv += [(*(k * np.delete(v[i], ax)), 0, 0) for i in f]
    pc["plate"], pc["has_uv"] = uv, [1] * len(pc["f"])


def volume(v, f):
    return sum(np.dot(v[q[0]], np.cross(v[q[i]], v[q[i + 1]])) for q in f for i in range(1, len(q) - 1)) / 6


def hoof(b, side, fr, ft, hind):
    """Cloven foot: two horn toes side by side with a steep front wall, two dew claws behind."""
    with b.bone(f"hoof_{'B' if hind else 'F'}.{side}"):
        y0 = fr.y - .020
        for s in (-1, 1):
            with b.at(T(fr.x + s * .0205, y0, 0) @ R("Z", s * 5)):
                rows = []
                #        height, half width, toe, heel
                for z, w, f, k in ((.001, .0185, .066, .030), (.012, .0190, .064, .031), (.048, .0185, .045, .032), (.078, .0165, .030, .030), (.100, .010, .012, .018)):
                    pts = [(-s * w * .92, k * .7), (-s * w * .92, -f * .60), (-s * w * .45, -f), (s * w * .35, -f * .92), (s * w, -f * .45), (s * w, k * .5), (s * w * .4, k)]
                    rows.append([V((x, y, z)) for x, y in pts])
                pc = b.loft(rows, mat="rubber", bevel=0, smooth=40)
                v = np.array([q[:] for q in pc["v"]])
                if volume(v - v.mean(0), pc["f"]) < 0:
                    pc["f"] = [q[::-1] for q in pc["f"]]
                grain(pc, 6)
            with b.at(aim((fr.x + s * .022, fr.y + .026, .118), (fr.x + s * .027, fr.y + .050, .070))):
                grain(b.lathe([(.012, -.01), (.0110, .016), (.0060, .032), (0, .036)], segs=6, mat="rubber", caps=(False, False), smooth=50), 6)


def tusk(b, pts, r, n=5):
    """Ivory with the three-edged section of a canine; the root is stained."""
    line = bezier(pts, 3)
    L = len(line) - 1
    rings, nrm = [], V((0, 1, 0))
    for i, p in enumerate(line):
        t = (line[min(i + 1, L)] - line[max(i - 1, 0)]).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        q = r * (1 - (i / L) ** 1.6) + .0012
        rings.append([p + (nrm * math.cos(2 * math.pi * k / n) + bi * math.sin(2 * math.pi * k / n)) * q * (1.15 if k == 0 else 1) for k in range(n)])
    grain(b.loft(rings, mat="bone", caps=(False, True), smooth=60), 5)


def solids(b):
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        with b.at(m):
            hoof(b, s, J["fe"], J["ft"], False)
            hoof(b, s, J["fr"], J["fb"], True)
            with b.bone("jaw"):
                tusk(b, [V((.048, -1.130, .585)), V((.082, -1.168, .606)), V((.102, -1.186, .652)), V((.101, -1.174, .706)), V((.084, -1.148, .742))], .0165)
            with b.bone("head"):
                tusk(b, [V((.058, -1.085, .640)), V((.092, -1.106, .642)), V((.111, -1.118, .668)), V((.113, -1.115, .698))], .0145)
                # dark wet eye, deep below the brow, with a small red iris
                with b.at(aim((EYE[0] - .0215, EYE[1], EYE[2]), (EYE[0] + .05, EYE[1] - .030, EYE[2] + .002), up=(0, 0, 1))):
                    b.lathe([(.0200, .000), (.0190, .0075), (.0150, .0140), (.0090, .0182)], segs=10, mat="lacquer", caps=(False, False), smooth=80)
                    b.lathe([(.0092, .0180), (.0066, .0196), (.0038, .0206)], segs=8, mat="crystal_red", caps=(False, False), smooth=80)
                    b.lathe([(.0036, .0204), (0, .0212)], segs=6, mat="lacquer", caps=(False, False), smooth=80)
                    lid = [V((.0235 * math.cos(t), .0150 * math.sin(t) * (1 if math.sin(t) > 0 else .9), .0125 + .005 * math.sin(t))) for t in np.linspace(0, 2 * math.pi, 11)]
                    b.tube(lid, .0068, segs=5, mat="hide", caps=(False, False))
            with b.bone(f"ear.{s}"):
                ear(b, notch=s == "R")
    with b.bone("tail_1"):
        line = [J["t0"] + V((0, -.05, .01))] + bezier([J["t0"], J["t1"], J["t2"], J["t3"]], 2)
        pc = b.tube(line, [.032, .027, .022, .019, .016, .014, .012, .010], segs=6, mat="bristle")
        v = np.asarray(pc["v"])                            # hair along the tail
        pc["plate"] = [(-float(v[i][2] - v[i][1]), float(v[i][0]) * 1.5, 0, 0) for f in pc["f"] for i in f]
        pc["has_uv"] = [1] * len(pc["f"])


EAR_RIM = {}


def ear(b, notch=False):
    """Upright leaf-shaped ear: hairy outside, bare inside, edges rolled forward."""
    a, c = J["ear0"] - V((.010, -.004, .030)), J["ear1"]
    ax = (c - a).normalized()
    L = (c - a).length
    fwd = V((.80, -1, .05))
    fwd = (fwd - ax * fwd.dot(ax)).normalized()
    sd = ax.cross(fwd)
    vs = (0, .16, .36, .58, .80, 1)
    ws = (.030, .046, .056, .050, .030, .002)
    us = (-1, -.55, 0, .55, 1)

    def grid(off):
        out = []
        for v, w in zip(vs, ws):
            row = []
            for u in us:
                if notch and abs(v - .58) < .01 and u == 1:
                    u = .35
                p = a + ax * (L * v) + sd * (w * u) + fwd * (.030 * (abs(u) ** 1.6) * (1 - .5 * v) - .014 + off) + fwd * (-.018 * v * v)
                row.append(p)
            out.append(row)
        return out
    EAR_RIM["R" if notch else "L"] = [(row[k], ax, sd * (1 if k else -1), fwd) for row in grid(-.003)[:-1] for k in (0, -1)]
    for off, mat, inv in ((0, "hide", False), (-.007, "bristle", True)):
        g = grid(off)
        n = len(us)
        vv = [p for r in g for p in r]
        ff = []
        for j in range(len(vs) - 1):
            for i in range(n - 1):
                q = [j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i]
                ff.append(q if inv else q[::-1])
        # the winding must look along +fwd for the inner side
        p0, p1, p2 = (vv[k] for k in ff[0][:3])
        if ((p1 - p0).cross(p2 - p0)).dot(fwd) < 0 if not inv else ((p1 - p0).cross(p2 - p0)).dot(fwd) > 0:
            ff = [f[::-1] for f in ff]
        grain(b.add(vv, ff, mat, smooth=70), 4)


# ------------------------------------------------------------------ bristles
def noise(p, k=1.0):
    q = np.asarray(p) * k
    return np.sin(q[:, 0] * 7.1 + 2.3 * np.sin(q[:, 1] * 4.7)) * np.sin(q[:, 1] * 9.3 + 1.9 * np.sin(q[:, 2] * 6.1)) + .5 * np.sin(q[:, 2] * 21 + q[:, 1] * 17)


def coat(P, Q, N, tree_plates, rng, budget):
    """Tufts as [(root, direction, normal, length, width, kind, lift)], evenly spread, longer where the coat is long."""
    Pn = np.asarray(P)
    tri = np.array([t for f in Q for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3])) if len(f) == 4] + [tuple(f) for f in Q if len(f) == 3])
    A, B_, C = Pn[tri[:, 0]], Pn[tri[:, 1]], Pn[tri[:, 2]]
    area = np.linalg.norm(np.cross(B_ - A, C - A), axis=1) / 2
    n = 26000
    pick = rng.choice(len(tri), n, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    p = A[pick] * w[:, :1] + B_[pick] * w[:, 1:2] + C[pick] * w[:, 2:]
    nr = N[tri[pick, 0]] * w[:, :1] + N[tri[pick, 1]] * w[:, 1:2] + N[tri[pick, 2]] * w[:, 2:]
    nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    top = ramp(nr[:, 2], .55, .9) * (z > .9)
    belly = ramp(-nr[:, 2], .25, .7) * (z > .40) * (y > -.62)
    leg = z < .52
    low = z < .36
    head = y < -.70
    cheek = head & (y > -.92) & (z < .84) & (x > .07)
    crest = (x < .045) & (nr[:, 2] > .6) & (y > -.84)
    ln = .092 + .014 * ramp(y, -.1, .3) + .020 * top + .012 * belly - .046 * leg - .014 * low - .050 * ramp(-y, .86, .98) + .035 * cheek + .030 * ((y < -.35) & (y > -.72) & ~leg)
    ln = np.maximum(ln, .030)
    ham = (y > .55) & (z > .42)
    lift = .33 - .12 * ramp(y, -.10, .25) + .12 * belly + .10 * cheek - .08 * ham - .24 * ramp(-y, .86, .98) - .10 * leg
    d = np.stack([0 * y, 1 + 0 * y, -.50 * (1 - np.abs(nr[:, 2])) - .2 * belly], 1)
    d[leg] = [0, .22, -1]
    d[cheek] = [0, 1, -.75]
    hide_face = (y < -1.10) | (low & (z < .135)) | (np.linalg.norm(np.stack([x - EYE[0], y - EYE[1] + .010, z - EYE[2]], 1), axis=1) < .046) | ((y < MOUTH + .03) & (np.abs(z - mouth_line(y)) < .03))
    ok = ~hide_face
    # not under the plates, but close to the rims
    for i in np.nonzero(ok & (z > .55) & (y > -.8))[0]:
        o = V(p[i])
        h = tree_plates.ray_cast(o - V(nr[i]) * .004, V(nr[i]), .09)
        if h[0] is not None:
            e = V(d[i]) * .035
            if tree_plates.ray_cast(o + e, V(nr[i]), .09)[0] is not None and tree_plates.ray_cast(o + e * 2.2, V(nr[i]), .09)[0] is not None:
                ok[i] = False
    idx = np.nonzero(ok)[0]
    size = ln * np.where(crest, .9, 1)
    gap = .32 * size * np.where(low, 1.2, 1) * np.where(head, .95, 1)
    keep, grid = [], {}
    k0 = 1.0
    for i in idx:                                                    # greedy even spread
        c = tuple((p[i] / .05).astype(int))
        near = [j for a in (-1, 0, 1) for b_ in (-1, 0, 1) for e in (-1, 0, 1) for j in grid.get((c[0] + a, c[1] + b_, c[2] + e), ())]
        if any(np.linalg.norm(p[i] - p[j]) < k0 * min(gap[i], gap[j]) for j in near):
            continue
        keep.append(i)
        grid.setdefault(c, []).append(i)
        if len(keep) >= budget:
            break
    out = []
    for i in keep:
        q = d[i] - nr[i] * (d[i] @ nr[i])
        q = q / max(np.linalg.norm(q), 1e-6)
        s = np.cross(nr[i], q)
        a = rng.normal(0, .27)
        q = q * math.cos(a) + s * math.sin(a)
        L = ln[i] * rng.uniform(.8, 1.25)
        mud = (z[i] < .50 + .10 * noise(p[i:i + 1], 1.3)[0]) and rng.random() < .40
        out.append((p[i], q, nr[i], L, L * rng.uniform(.13, .25), "mud" if mud else "bristle", lift[i] + rng.normal(0, .05)))
    return out


def tuft(b, p, d, n, L, W, mat, lift, bone=None):
    """One clump of bristles: a slim lozenge, root under the skin, widest at a third, curved down to the tip."""
    s = np.cross(n, d)
    up = n * math.sin(lift) + d * math.cos(lift)
    r = p - n * .008 - d * .010
    m = r + up * L * .36 + n * .002
    tip = r + up * L - n * L * .13 * math.sin(min(lift * 2.2, 1.5)) + s * W * .30
    w = W * .5
    v = [r, m + s * w - n * .002, m - s * w - n * .002, tip]
    f = [[2, 1, 0], [3, 1, 2]]
    if L > .105:                                       # long ones bend
        k = r + up * L * .72 - n * L * .045
        v = [r, m + s * w - n * .002, m - s * w - n * .002, k + s * w * .62, k - s * w * .50, tip]
        f = [[2, 1, 0], [4, 3, 1, 2], [5, 3, 4]]
    t = [float((x - r) @ up) for x in v]
    c = [float((x - r) @ s) for x in v]
    b.pieces.append(dict(v=np.array(v), f=f, mats=[b._mat(mat)] * len(f), hidden=[False] * len(f), has_uv=[1] * len(f), edge=[0] * len(f), bone=bone or "root", smooth=180, tip=[x / max(t) for x in t],
                         plate=[(t[k], c[k] * 1.5, 0, 0) for q in f for k in q]))


def lock(b, p, d, L, W, rng, sides=(1, -1)):
    """Hanging or standing lock that shows in the outline from both sides."""
    d = d / np.linalg.norm(d)
    for sd in sides:
        n = np.array([sd, 0, 0]) - d * d[0] * sd
        tuft(b, p, d, n / np.linalg.norm(n), L, W, "bristle", .03)


def mane(b, B, rng, F):
    """Stiff crest from the poll to the tail, parted where the plates lie, and the shaggy underline."""
    for lo, hi, n, L in ((-.90, -.665, 30, .125), (.375, .69, 24, .075)):
        for i in range(n):
            y = lerp(lo, hi, i / (n - 1)) + rng.normal(0, .006)
            x = rng.normal(0, .015)
            p = np.array(B(math.degrees(x / .30), min(max(y, -.855), .70), -.006))
            if y < -.855:
                p += np.array([0, y + .855, (y + .855) * .42])
            k = L * rng.uniform(.7, 1.25)
            lock(b, p, np.array([rng.normal(0, .14), .60 + .45 * rng.random(), .70]), k, k * .17, rng)
    for lo, hi, n, L in ((-.66, -.28, 30, .110), (-.26, .46, 34, .080)):       # throat and brisket, belly
        for i in range(n):
            y = lerp(lo, hi, i / (n - 1)) + rng.normal(0, .008)
            a = 180 + rng.normal(0, 16)
            p = np.array(B(a if a <= 180 else a - 360, y, -.006))
            if abs(float(F(p[None])[0])) > .02:            # the ray ran down a leg
                continue
            k = L * rng.uniform(.7, 1.3)
            lock(b, p, np.array([rng.normal(0, .12), .75 + .3 * rng.random(), -.70]), k, k * .20, rng)


# ------------------------------------------------------------------ assembly
def skin_weights(P, Q, rig):
    """Bone heat on the bare skin, jaw by the line of the mouth. Returns {bone: array}."""
    ob = SC.to_mesh("weights", P, Q)
    off = [n for n in rig.data.bones.keys() if n.split(".")[0].split("_")[0] in ("root", "ear", "tail", "jaw")]
    for n in off:
        rig.data.bones[n].use_deform = False
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    W = {g.name: np.zeros(len(P)) for g in ob.vertex_groups}
    for v in ob.data.vertices:
        for g in v.groups:
            W[ob.vertex_groups[g.group].name][v.index] = g.weight
    for n in off:
        rig.data.bones[n].use_deform = True
    bpy.data.objects.remove(ob)
    total = sum(W.values())
    print("WEIGHTS bare", int((total < .01).sum()), "of", len(P))
    low = ramp(mouth_line(P[:, 1]) - P[:, 2] - .7 * P[:, 0] ** 2, -.004, .004)
    k = np.where(P[:, 1] < MOUTH, low, low * ramp(-P[:, 1], .80, -MOUTH)) * (P[:, 1] < -.78)
    W["jaw"] = k * (W["head"] + W.get("neck", 0))
    W["head"] = W["head"] * (1 - k)
    W["neck"] = W["neck"] * (1 - k)
    return W


def body_mesh(F, quads):
    return SC.skin(F, (-.40, -1.44, -.02), (.40, .86, 1.28), .0115, quads, dense=lambda y: 1 + .75 * (1 - float(ramp(y, -.98, -.78))),
                   must=[(x * v.x, v.y + .03, v.z) for v in (J["fe"], J["fr"]) for x in (1, -1)])


def build(name, rig):
    rng = np.random.default_rng(13)
    F = anatomy()
    B = Back(F)
    swell(F, B)
    P, Q = body_mesh(F, 2900)
    W = skin_weights(P, Q, rig)
    N = F.grad(P, False)
    b = Build(name)
    hard = Build("gear")
    gear(hard, B)
    vs, fs = [], []
    for pc in hard.pieces:
        fs += [[i + len(vs) for i in f] for f in pc["f"]]
        vs += [V(v) for v in pc["v"]]
    tree = BVHTree.FromPolygons(vs, fs)
    for pc in hard.pieces:                                # pits of rust are smaller than the grain of leather
        if hard.mats[pc["mats"][0]] == "old_iron" and any(pc["has_uv"]):
            pc["plate"] = [(q[0] * 2.6, q[1] * 2.6, *q[2:]) for q in pc["plate"]]
    # skin that lies well below the plates is never seen
    cov = np.array([p[2] > .6 and -.72 < p[1] < .42 and tree.ray_cast(V(p) - V(n) * .004, V(n), .07)[0] is not None for p, n in zip(P, N)])
    nb = cov.copy()
    for f in Q:
        if not all(cov[i] for i in f):
            nb[f] = False
    nb2 = nb.copy()
    for f in Q:
        if not all(nb[i] for i in f):
            nb2[f] = False
    Q = [f for f in Q if not all(nb2[i] for i in f)]
    used = np.unique(np.concatenate([np.array(f) for f in Q]))
    new = -np.ones(len(P), int)
    new[used] = np.arange(len(used))
    Q = [[int(new[i]) for i in f] for f in Q]
    P, N, W = P[used], N[used], {k: w[used] for k, w in W.items()}

    # ---- skin: hair runs along U
    mid = np.array([P[f].mean(0) for f in Q])
    nm = noise(mid, 1.3)
    mats, uv = [], []
    zc = poly([(-1.30, .625), (-.95, .775), (-.70, .82), (-.4, .79), (1, .76)])
    for f, c, n_ in zip(Q, mid, nm):
        y, z = c[1], c[2]
        if y < -1.300 or (y < MOUTH and abs(z - mouth_line(y) + .7 * c[0] ** 2) < .012) or z < .100:
            m = "hide"
        else:
            m = "bristle"
        mats.append(b._mat(m))
        if m != "bristle":
            ax = int(np.argmax(np.abs(np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]))))
            uv += [(*(4 * np.delete(P[i], ax)), 0, 0) for i in f]
            continue
        leg = z < .50 and abs(c[0]) > .09
        if leg:
            a0 = math.atan2(c[1] - (-.31 if y < .1 else .52), abs(c[0]) - .18)
            for i in f:
                a = math.atan2(P[i][1] - (-.31 if y < .1 else .52), abs(P[i][0]) - .18)
                a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi
                uv.append((P[i][2], a * .07 * 1.4, 0, 0))
        elif c[1] > .5 and abs(N[f].mean(0)[1]) > .72:            # rump: hair hangs down
            uv += [(float(P[i][2]), float(P[i][0]) * 1.4, 0, 0) for i in f]
        else:
            a0 = math.atan2(c[0], c[2] - zc(c[1]))
            for i in f:
                a = math.atan2(P[i][0], P[i][2] - zc(P[i][1]))
                a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi
                uv.append((P[i][1] - .35 * abs(a) * .25, a * lerp(.27, .12, float(ramp(-P[i][1], .75, 1.15))) * 1.4, 0, 0))
    b.pieces.append(dict(v=P, f=Q, mats=mats, hidden=[False] * len(Q), plate=uv, has_uv=[1] * len(mats), edge=[0] * len(Q), bone="root", smooth=180))
    # ---- soft pieces: bristles, strap
    tufts = coat(P, Q, N, tree, rng, 1345)
    for t in tufts:
        tuft(b, *t)
    mane(b, B, rng, F)
    for i in range(11):                                   # tassel of the tail, turns with its last bone
        a = 2 * math.pi * i / 11
        o = np.array(J["t3"]) + np.array([.006 * math.cos(a), .006 * math.sin(a), .035 * rng.random()])
        tuft(b, o, np.array([0, 0, -1.0]), np.array([math.cos(a), math.sin(a), 0]), rng.uniform(.10, .16), .020, "bristle", .16 + .1 * rng.random(), bone="tail_3")
    scratch = Build("x")                                  # the ears come later, their rims are needed now
    for s, sg in (("L", 1), ("R", -1)):
        ear(scratch, notch=s == "R")
        for p, ax, out, fwd in EAR_RIM[s]:
            for k in range(2):
                m = np.array([sg, 1, 1])
                d = V(ax) * .9 + V(out) * rng.uniform(.25, .8) - V(fwd) * .15
                q = V(p) + V(ax) * rng.uniform(-.01, .02) - V(out) * .008
                for face in (1, -1):
                    tuft(b, np.array(q) * m, np.array(d.normalized()) * m, np.array(V(fwd) * face) * m, rng.uniform(.026, .042), .008, "bristle", .02, bone=f"ear.{s}")
    soft_tufts = len(b.pieces)
    straps(b, B)
    soft = len(b.pieces)
    solids(b)
    b.pieces += [dict(pc, mats=[b._mat(hard.mats[m]) for m in pc["mats"]]) for pc in hard.pieces]
    counts = [len(pc["v"]) for pc in b.pieces]
    start = np.concatenate([[0], np.cumsum(counts)])
    print("TRIS skin", sum(len(f) - 2 for f in Q), "bristles", sum(len(f) - 2 for pc in b.pieces[1:soft_tufts] for f in pc["f"]), len(tufts), "solids",
          sum(len(f) - 2 for pc in b.pieces[soft:len(b.pieces) - len(hard.pieces)] for f in pc["f"]), "gear", hard.tris())
    ob = b.to_object()
    me = ob.data
    a = ASSETS[name]
    finish(ob, a)

    # ---- weights: skin from bone heat, tufts and strap from the skin below their root
    for n in rig.data.bones.keys():
        if n not in ob.vertex_groups:
            ob.vertex_groups.new(name=n)
    names = list(W)
    M = np.stack([W[n] for n in names], 1)
    M = np.where(np.argsort(np.argsort(-M, 1), 1) < 4, M, 0)
    M = M / np.maximum(M.sum(1, keepdims=True), 1e-9)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(P))
    for i, p in enumerate(P):
        kd.insert(p, i)
    kd.balance()
    rows = {n: [] for n in names}
    root = ob.vertex_groups["root"]
    for k in range(soft):
        if b.pieces[k]["bone"] != "root":
            continue
        ids = range(start[k], start[k + 1])
        root.remove(list(ids))
        if k == 0:
            w = M
        elif k < soft_tufts:
            w = np.repeat(M[[kd.find(V(b.pieces[k]["v"][:2].mean(0)))[1]]], len(ids), 0)
        else:
            w = M[[kd.find(V(v))[1] for v in b.pieces[k]["v"]]]
        for j, n in enumerate(names):
            for i, x in zip(ids, w[:, j]):
                if x > .004:
                    ob.vertex_groups[n].add([i], float(x), "REPLACE")
    chain_weights(ob, rig, ["tail_1", "tail_2", "tail_3"])
    for g in [g for g in ob.vertex_groups if g.name == "root"]:
        pass

    # ---- shading normals: a tuft is lit like the body below it, not like a shard
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="WN")
    me = ob.data
    nl = np.empty(len(me.loops) * 3, "f")
    me.corner_normals.foreach_get("vector", nl)
    nl = nl.reshape(-1, 3).copy()
    col = np.empty(len(me.loops) * 4, "f")
    me.color_attributes["surf"].data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    def tone(p):
        """Coat pattern as occlusion: black legs, dark spine and ears, grizzled flanks, pale cheeks."""
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        t = .96 - .55 * (1 - ramp(z, .34, .60)) - .22 * ramp(z, .96, 1.08) * (y > -.7) - .30 * ramp(-y, 1.02, 1.24) + .06 * noise(p, 1.1)
        return np.clip(t, .30, 1)
    li = 0
    first_gear = len(b.pieces) - len(hard.pieces)
    for k, pc in enumerate(b.pieces):
        ids = [i for f in pc["f"] for i in f]
        cnt, q = len(ids), np.asarray(pc["v"])[ids]
        c = col[li:li + cnt]
        if k == 0:
            mt = np.repeat(np.array(pc["mats"]), [len(f) for f in pc["f"]]) == b.mats.index("bristle")
            c[:, 0] = np.where(mt, np.maximum(c[:, 0], .55) * tone(q), c[:, 0] * np.where(q[:, 2] < .3, .42, np.where((q[:, 1] > -1.285) & (q[:, 1] < MOUTH + .03), .22, .80)))
            c[:, 1] = np.where(mt, .22 + .18 * noise(q, 2.1), .15)
        elif k < soft_tufts:
            nb_ = N[kd.find(V(pc["v"][0]))[1]]
            m = nl[li:li + cnt] * .35 + nb_ * .9
            nl[li:li + cnt] = m / np.linalg.norm(m, axis=1, keepdims=True)
            tip = np.array(pc["tip"])[ids]
            pale = .5 + .5 * math.sin(k * 12.9898)                  # some tufts are bleached
            base = tone(np.repeat(np.asarray(pc["v"])[:1], cnt, 0)) * (.45 if pc["bone"] != "root" else 1)
            c[:, 0] = np.clip(base * (.62 + .24 * tip + .10 * pale), .2, 1)
            c[:, 1] = np.clip(.16 + (.10 + .28 * pale) * tip ** 2 * base, 0, 1)
        elif k >= first_gear:                            # old iron: rust runs everywhere, dirt sits at the hide
            n_ = noise(q, 3.3) + .6 * noise(q, 7.1)
            dull = np.repeat(np.array([b.mats[m] in ("rust", "old_iron") for m in pc["mats"]]), [len(f) for f in pc["f"]])
            low_ = 1 - ramp(c[:, 0], .3, .85)
            c[:, 0] *= np.clip(np.where(dull, .62, .60) + .26 * n_ - .25 * low_, .16, 1)
            c[:, 1] = np.where(dull, np.clip(c[:, 1] * .5, 0, .5), np.maximum(c[:, 1] * .8, np.clip(.62 + .30 * noise(q, 1.7), .2, .9)))
        li += cnt
    me.color_attributes["surf"].data.foreach_set("color", col.ravel())
    me.normals_split_custom_set(nl.tolist())
    ob.modifiers.new("rig", "ARMATURE").object = rig
    ob.parent = rig
    return [ob]


ASSETS = {"iron_boar": Asset(custom=build, bones=BONES, soft={"skin": ["spine_1"]}, budget=15000, size=(None, None, None), ao=.30)}