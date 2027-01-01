"""Kit for blockouts of alternative armour sets (MECH-*-ALT1/ALT2): dark frame, plates, pose, pictures.

Everything uses the real skeleton, connector frames, body surfaces and trophy seats of the finished mechs.
The designs are in altklinge.py, altfalke.py and altbastion.py; blockouts.py has the groups that draw the sheets.
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mechs"))
from aegis import mats as M
from aegis import review as RV
from aegis import rig as RIG
from aegis.geo import MIRROR, R, S, T, Build, aim, bezier, body_surf, lerp, linspace, net, pl, wrap

IV, G, IR, DK, GN, BR, RED = "ivory", "gold", "iron", "dark", "gun", "brass", "cloth_red"
M.CHIPS = .15                 # clean paint: chips of the live material look like faults on a blockout
SLOTS = ("helm", "torso", "l_shoulder", "r_shoulder", "l_arm", "r_arm", "l_leg", "r_leg")
SEAT = {"torso": "torso", "l_shoulder": "l_shoulder", "l_arm": "l_arm", "r_arm": "r_arm", "l_leg": "l_leg", "r_leg": "r_leg"}


class Kit:
    """One mech class: spec, surfaces of the finished model and the sizes of the dark frame."""

    def __init__(self, cls):
        self.cls, self.sp = cls, RIG.SPECS[cls]
        self.mod = importlib.import_module(cls)
        self.k = self.sp.height / 5
        m = self.mod
        self.C, self.W, self.Hp, self.H = m.chest_surf(), m.waist_surf(), m.hip_surf(), m.head_surf()
        x, y, self.sz = self.sp.shoulder
        self.x, self.y = x, y
        self.hx, self.hy, self.hz = self.sp.hip
        self.F = m.forearm_surf(x, y)
        self.N = m.shin_surf() if cls == "falke" else m.shin_surf(self.hx, self.hy)
        # radii of the limb cores, hand size, grip, crystal (centre, w, h, d), zs of the dark body lofts
        self.ra, self.rl, self.hs, self.grip, self.gem, self.zs = {
            "klinge": (.080, .100, 1.22, .034, ((0, -.425, 3.615), .150, .285, .07),
                       ((3.26, 3.48, 3.70, 3.90), (2.93, 3.12, 3.34), (2.47, 2.72, 3.04))),
            "falke": (.076, .100, 1.35, .050, ((0, -.445, 5.290), .170, .330, .07),
                      ((4.74, 5.00, 5.28, 5.48, 5.62), (4.40, 4.67, 4.92), (3.77, 4.04, 4.50))),
            "bastion": (.20, .27, 3.20, .100, ((0, -.930, 6.620), .390, .615, .115),
                        ((5.92, 6.35, 6.85, 7.18), (5.22, 5.70, 6.12), (4.24, 4.75, 5.60)))}[cls]
        self.seats = m.mounts()
        self.core = -.05           # how far the dark chest lies below the surface of the standard chest
        self.c = None              # middle of the current part: plates turn away from it

    # ---- plates
    def sheet(self, b, P, us=5, vs=3, mat=IV, trim=None, t=None, sides="LRTB", out=None, c=None, back=False, tmat=G, smooth=30, **kw):
        """Armour plate on the patch P that turns its front away from the middle of the part (or towards `out`)."""
        k = self.k
        p = P(.5, .5)
        e = .02
        n = (P(.5, .5 + e) - P(.5, .5 - e)).cross(P(.5 + e, .5) - P(.5 - e, .5))
        if out is None:
            m = V(c if c is not None else self.c)
            out = p - V((m.x, m.y, p.z if len(m) < 3 or m.z == 0 else m.z))
        b.plate(P, us=us, vs=vs, t=.026 * k if t is None else t, trim=.024 * k if trim is None else trim, mat=mat, tmat=tmat, bevel=0, rise=0,
                sides=sides, flip=n.dot(V(out)) < 0, back=back, smooth=smooth, walls=sides if trim is None or trim else "", **kw)

    def skin(self, b, surf, a, top, bot, off=0.0, us=5, vs=3, **kw):
        """Plate wrapped around a body surface (see geo.wrap)."""
        s = top if not isinstance(top, (list, tuple)) else top[0][1]
        c = (surf(0, s) + surf(180, s)) / 2
        self.sheet(b, wrap(surf, a, top, bot, off), us, vs, c=(c.x, c.y, 0), **kw)

    def rows(self, b, rows, us=None, vs=None, smooth_net=False, **kw):
        """Plate from a control net."""
        nu, nv = len(rows[0]), len(rows)
        self.sheet(b, net(rows, smooth_net), linspace(0, 1, nu) if us is None else us, linspace(0, 1, nv) if vs is None else vs, **kw)

    # ---- solids
    def blade(self, b, line, wf, wb, side, th, mat=IV, edge=G, e=None, n=4, flat=False):
        """Flat ridged wing along `line`; wf/wb: width in front/behind per control point, side: direction of the front edge."""
        pts = bezier(line, n)
        L = len(pts) - 1
        f = lambda a, s: pl([(i / (len(a) - 1), q) for i, q in enumerate(a)])(s)
        e = .030 * self.k if e is None else e
        rings = []
        for i, p in enumerate(pts):
            s = i / L
            t = (pts[min(i + 1, L)] - pts[max(i - 1, 0)]).normalized()
            sd = V(side)
            d = (sd - t * sd.dot(t)).normalized()
            nr = t.cross(d).normalized()
            a, c, h = f(wf, s), f(wb, s), th * (1 - .75 * s)
            ea, ec = min(e, a * .6), min(e, c * .6)
            g = 1.0 if flat else .35
            rings.append([p + d * a, p + d * (a - ea) + nr * h * g, p + nr * h, p - d * (c - ec) + nr * h * g, p - d * c,
                          p - d * (c - ec) - nr * h * g, p - nr * h, p + d * (a - ea) - nr * h * g])
        cols = [edge, mat, mat, edge, edge, mat, mat, edge]
        self.solid(b, rings, cols)

    def solid(self, b, rings, cols, smooth=25, caps=True, rmats=None):
        """Closed loft; one material per column (or per ring step with rmats), turned outwards by its volume."""
        n = len(rings[0])
        vs = [V(p) for r in rings for p in r]
        fs, ms = [], []
        for q in range(len(rings) - 1):
            for j in range(n):
                j2 = (j + 1) % n
                fs.append([q * n + j, q * n + j2, (q + 1) * n + j2, (q + 1) * n + j])
                ms.append(rmats[q] if rmats else cols if isinstance(cols, str) else cols[j])
        if caps:
            fs += [list(range(n))[::-1], [(len(rings) - 1) * n + j for j in range(n)]]
            m0 = ms[0] if rmats or isinstance(cols, str) else cols[1]
            ms += [rmats[0] if rmats else m0, rmats[-1] if rmats else m0]
        c = sum(vs, V((0, 0, 0))) / len(vs)
        q = [p - c for p in vs]
        if sum(q[f[0]].dot(q[f[i]].cross(q[f[i + 1]])) for f in fs for i in range(1, len(f) - 1)) < 0:
            fs = [f[::-1] for f in fs]
        b.add(vs, fs, ms, smooth=smooth)

    def block(self, b, secs, mat=IV, cut=.28, rmats=None, keel=0.0, smooth=20):
        """Octagonal body: sections (z, half width, front y, back y[, x]); keel pushes the front middle out."""
        rings = []
        for s in secs:
            z, w, f, r = s[:4]
            x = s[4] if len(s) > 4 else 0
            d = (r - f) * cut
            ring = [V((x - w, f + d, z)), V((x - w * (1 - cut * 1.3), f, z))] + ([V((x, f - keel, z))] if keel else []) + \
                   [V((x + w * (1 - cut * 1.3), f, z)), V((x + w, f + d, z)), V((x + w, r - d, z)), V((x + w * (1 - cut * 1.3), r, z)),
                    V((x - w * (1 - cut * 1.3), r, z)), V((x - w, r - d, z))]
            rings.append(ring)
        self.solid(b, rings, mat, smooth=smooth, rmats=rmats)

    def crest(self, b, outer, inner, th, mat=IV, rim=G, rw=.25):
        """Flat comb between an outer and an inner line (points in space), gold along the outer edge."""
        rings = []
        for i, (o, p) in enumerate(zip(outer, inner)):
            o, p = V(o), V(p)
            a, c = V(outer[min(i + 1, len(outer) - 1)]), V(outer[max(i - 1, 0)])
            n = (a - c).cross(p - o).normalized()
            m = o.lerp(p, rw)
            rings.append([o + n * th * .35, m + n * th * .7, p + n * th, p - n * th, m - n * th * .7, o - n * th * .35])
        self.solid(b, rings, [rim, mat, mat, mat, rim, rim])

    def turned(self, b, m, prof, mats=IV, segs=12, arc=360, smooth=50):
        """Lathe body about +Z of the matrix m, open at both ends."""
        with b.at(m):
            b.lathe(prof, segs=segs, mats=mats if isinstance(mats, (list, tuple)) else [mats] * (len(prof) - 1), caps=(False, False), arc=arc, smooth=smooth)

    def noz(self, b, name, r, ln, s=1, collar=True, bone=None):
        """Visible thruster bell at the bone `name`, with an ivory collar that grows out of the armour."""
        p, d = self.sp.thrusters[name + "_L"]
        p, d = V(p), V(d).normalized()
        m = aim(p - d * ln * .55, p)
        prof = [(r * .62, 0), (r * 1.0, ln * .70), (r * 1.08, ln), (r * .86, ln * .97), (r * .42, ln * .14), (0, ln * .2)]
        self.turned(b, m, prof, [GN, BR, BR, GN, "heat"], segs=10)
        if collar:
            self.turned(b, m, [(r * .95, -ln * .85), (r * 1.18, -ln * .42), (r * 1.20, -ln * .02), (r * .80, 0)], [IV, IV, G], segs=10)

    # ---- dark frame, one function per slot
    def loft_surf(self, b, surf, zs, off, n=12, mat=DK):
        b.loft([[surf(a, z, off) for a in range(0, 360, 360 // n)] for z in zs], mat=mat, smooth=50)

    def band(self, b, name):
        """Armour side of a connector: collar around the shared loop of rig.ring_frames."""
        r = self.sp.rings[name][0]
        self.turned(b, RIG.ring_frames(self.sp)[name], [(r * 1.28, -.10 * r - .02), (r, 0)], DK, segs=10)

    def frame_helm(self, b):
        sp, k = self.sp, self.k
        r = sp.rings["neck"][0]
        with b.bone("neck"):
            b.cyl((0, .02 * k, sp.neck_z), (0, .0, sp.head_z + .06 * k), r * .84, r * .74, segs=12, mat=GN, bevel=0)
        with b.bone("head"):
            z0, z1 = sp.head_z, sp.crown_z
            self.loft_surf(b, self.H, [lerp(z0, z1, s) for s in (0, .3, .65, .93)], -.030 * k, 10)

    def pod(self, b):
        """Falke's shoulder thruster (part of the shoulder): nozzle on a flat fairing, no canister."""
        p, d = self.sp.thrusters["thruster_shoulder_L"]
        p, d = V(p), V(d).normalized()
        self.noz(b, "thruster_shoulder", .084, .20, collar=False)
        self.turned(b, aim(p - d * .11, p), [(.085, -.02), (.100, .01), (.102, .07), (.070, .085)], [IV, G, G], segs=8)
        self.blade(b, [(p.x - .06, .08, 5.56), (p.x - .05, .26, 5.74), (p.x - .035, .46, 5.93)], [.14, .125, .07], [.12, .125, .09], (0, -.6, 1), .060, n=1)

    def frame_torso(self, b):
        sp, k = self.sp, self.k
        zc, zw, zh = self.zs
        with b.bone("spine_upper"):
            self.loft_surf(b, self.C, zc, self.core * k)
            self.band(b, "neck")
            if self.cls != "falke":                         # clasp of the standard cape
                p, d, r = {"klinge": (V((.300, -.315, 3.805)), V((.03, -.165, .095)), .078), "bastion": (V((.80, -.72, 7.05)), V((.05, -.30, .10)), .155)}[self.cls]
                self.turned(b, aim(p, p + d), [(r * .9, -r * .4), (r, r * .15), (r * .6, r * .35), (0, r * .35)], [G, G, BR], segs=10)
            c, w, h, d = self.gem
            with b.at(T(*c) @ R("X", 90)):
                b.gem(w, h, d, frame=G, fw=.045 * k, fd=.045 * k)
            for s in (1, -1):
                with b.at(S(s, 1, 1)):
                    b.cyl((self.x * .45, self.y, self.sz), (self.x - .09 * k, self.y, self.sz), sp.rings["arm"][0] * .80, segs=10, mat=DK, bevel=0)
                    self.band(b, "arm")
                    self.noz(b, "thruster_back", *{"klinge": (.112, .235), "falke": (.134, .31), "bastion": (.20, .42)}[self.cls])
                    if self.cls == "bastion":
                        self.noz(b, "thruster_chest", .15, .26, collar=False)
        with b.bone("spine_lower"):
            self.loft_surf(b, self.W, zw, -.025 * k, mat="rubber")
        with b.bone("pelvis"):
            self.loft_surf(b, self.Hp, zh, -.03 * k)
            for s in (1, -1):
                with b.at(S(s, 1, 1)):
                    self.band(b, "hip")
                    if self.cls == "klinge":
                        self.noz(b, "thruster_hip", .060, .13, collar=False)

    def ball(self, b, name):
        r = self.sp.rings[name][0]
        off = {"arm": .62, "hip": .55}[name] * r
        q = math.hypot(r, off)
        self.turned(b, RIG.ring_frames(self.sp)[name] @ T(0, 0, off), [(q * math.cos(a), q * math.sin(a)) for a in (-.9, -.2, .6, 1.57)], DK, segs=10)

    def frame_arm(self, b, left):
        sp, k, x, y = self.sp, self.k, self.x, self.y
        with b.bone("upper_arm.L"):
            self.ball(b, "arm")
        ez, wz, r = sp.elbow_z, sp.wrist_z, self.ra
        with b.at(sp.arm_matrix()):
            with b.bone("upper_arm.L"):
                b.cyl((x, y, self.sz - .08 * k), (x, y, ez + .04 * k), r * 1.05, r * .9, segs=10, mat=GN, bevel=0)
            with b.bone("forearm.L"):
                w = r * 2.7
                self.turned(b, T(x, y, ez) @ R("Y", 90), [(0, -w / 2), (r * .95, -w / 2), (r * 1.1, -w * .36), (r * 1.1, w * .36), (r * .95, w / 2), (0, w / 2)],
                            [G, DK, DK, DK, G], segs=12)
                b.cyl((x, y, ez), (x, y, wz + .02 * k), r * .95, r * .75, segs=10, mat=DK, bevel=0)
            with b.bone("hand.L"), b.at(T(x, y, wz), S(self.hs)):
                self.hand(b, self.grip / self.hs, .9 if left and self.cls == "falke" else 0)

    def hand(self, b, g, open_):
        """Blocky left hand at the wrist: palm, four curled fingers around an axis along Y, thumb."""
        with b.at(T(.016, 0, -.095)):
            b.box((.095, .19, .15), mat=DK, bevel=0, taper=(.8, .8))
        with b.at(T(.072, 0, -.095) @ R("Y", 4)):
            b.box((.020, .20, .13), mat=IV, bevel=0, taper=(1, .8))
        rr = g + .024
        for i in range(4):
            y = -.072 + i * .048
            pts = [(.048, y, -.150)]
            for a, c in zip((32, -38, -112), (48, 12, -20)):
                a = math.radians(lerp(a, c, open_))
                q = rr * (1 + .6 * open_)
                pts.append((q * 1.05 * math.cos(a), y, -.205 + q * math.sin(a)))
            b.tube(pts, [.024, .023, .021, .017], segs=4, mat=DK)
        b.tube([(.0, -.10, -.08), (-.04, -.115, -.13), (-(rr + .008), -.09, -.19)], [.024, .023, .018], segs=4, mat=DK)

    def frame_leg(self, b):
        sp, k, hx, hy, r = self.sp, self.k, self.hx, self.hy, self.rl
        with b.bone("thigh.L"):
            self.ball(b, "hip")
        kz, az = sp.knee_z, sp.ankle_z
        with b.at(sp.leg_matrix()):
            with b.bone("thigh.L"):
                b.cyl((hx, hy, self.hz - .10 * k), (hx, hy, kz + .05 * k), r * 1.05, r * .9, segs=10, mat=GN, bevel=0)
            with b.bone("shin.L"):
                w = r * 2.9
                self.turned(b, T(hx, hy, kz) @ R("Y", 90), [(0, -w / 2), (r * .95, -w / 2), (r * 1.12, -w * .36), (r * 1.12, w * .36), (r * .95, w / 2), (0, w / 2)],
                            [G, DK, DK, DK, G], segs=12)
                b.cyl((hx, hy, kz), (hx, hy, az), r * .95, r * .75, segs=10, mat=DK, bevel=0)

    def shoe(self, b, secs, mat=IV, toe=None, sole=.05, bands=(), bw=.022, rim=G, smoothing=35):
        """Armoured foot in foot space: arches (y, half width, height[, bottom]) from heel to toe; `toe` = index of the hinge."""
        k = self.k

        def arch(y, w, h, z=0.0):
            z0 = z + sole * k
            return [V((-w, y, z0)), V((-w * .94, y, lerp(z0, h, .55))), V((-w * .52, y, lerp(z0, h, .94))), V((0, y, h)),
                    V((w * .52, y, lerp(z0, h, .94))), V((w * .94, y, lerp(z0, h, .55))), V((w, y, z0))]
        toe = len(secs) - 2 if toe is None else toe
        col = [pl([(s[0], s[i] if len(s) > i else 0) for s in secs[::-1]]) for i in (1, 2, 3)]
        for y in bands:            # gold lower edges of the foot lames
            with b.bone("foot.L" if y >= secs[toe][0] else "toe.L"):
                self.solid(b, [[V((p.x * 1.05, p.y, (p.z - sole * k) * 1.05 + sole * k)) for p in arch(yy, *[f(yy) for f in col])] for yy in (y, y - bw * k)], rim, smooth=40)
        for part, bone in ((secs[:toe + 1], "foot.L"), (secs[toe:], "toe.L")):
            if len(part) < 2:
                continue
            with b.bone(bone):
                self.solid(b, [arch(*s) for s in part], mat, smooth=smoothing)
                o = [(-s[1] * 1.04, s[0]) for s in part] + [(s[1] * 1.04, s[0]) for s in part[::-1]]
                lo = min((s[3] if len(s) > 3 else 0) for s in part)
                rings = [[V((x, y, z + (dict((s[0], s[3] if len(s) > 3 else 0) for s in part)[y]))) for x, y in o] for z in (0, sole * k * 1.3)]
                self.solid(b, rings, DK, smooth=20)

    def arm_shield(self, b, w=.34, h=.44, mat=IV, tmat=G, up=.02, bow=.03):
        """Lame that hangs outside the left upper arm and carries the trophy seat (bone upper_arm.L, hanging pose)."""
        k = self.k
        p, n, u = self.seats["l_arm"]
        I = self.sp.arm_matrix().inverted()
        m = aim(I @ p, I @ (p + n), up=I.to_3x3() @ u)

        def P(a, c):
            x, y = lerp(-w / 2, w / 2, a) * (1 - .12 * c), lerp(h / 2 + up, -h / 2 + up, c) - .05 * (1 - abs(2 * a - 1)) * (c > .5)
            return m @ V((x * k, y * k, (-.022 - bow * (2 * a - 1) ** 2) * k))
        self.sheet(b, P, us=5, vs=3, mat=mat, tmat=tmat, out=m.to_3x3() @ V((0, 0, 1)), back=True)
        c = m @ V((0, 0, -.03 * k))
        for s in (-1, 1):
            e = V((self.x, self.y + s * .05 * k, c.z + .06 * k))
            b.cyl(e, c + V((0, s * .06 * k, 0)), .022 * k, segs=6, mat=GN, bevel=0)

    def seat(self, b, slot, size=.27, mat=IV):
        """Free trophy seat (model list 4.7c): plain plate at the mount point of the shared skeleton."""
        p, n, up = self.seats[slot]
        if slot[0] == "r":                                     # right parts are built on the left and mirrored
            p, n, up = (V((-q.x, q.y, q.z)) for q in (p, n, up))
        h = size * self.k / 2
        m = aim(p, p + n, up=up)
        n_ = m.to_3x3() @ V((0, 0, 1))
        self.sheet(b, lambda u, v: m @ V((lerp(-h, h, u), lerp(h, -h, v), -.004 * self.k)), us=2, vs=2, t=.020 * self.k, trim=.013 * self.k, mat=mat, out=n_, inlay=False)
        return m


# ---------------------------------------------------------------- assembly
BONE = {"helm": "head", "torso": "spine_upper", "shoulder": "shoulder.L", "arm": "forearm.L", "leg": "shin.L"}


def build_part(q, design, slot, name):
    """One slot of a design as a Build. Right parts are authored on the left side and mirrored."""
    sp, b = q.sp, Build(name, rivet_segs=5)
    left = not slot.startswith("r_")
    kind = slot.split("_")[-1]

    def fill():
        if kind == "helm":
            q.c = (0, 0, lerp(sp.head_z, sp.crown_z, .4))
            q.frame_helm(b)
            with b.bone("head"):
                design["helm"](q, b)
        elif kind == "torso":
            q.c = (0, .03 * q.k, 0)
            q.core = design.get("core", -.05)
            q.frame_torso(b)
            design["torso"](q, b)
            with b.bone("spine_upper"):
                q.seat(b, "torso")
        elif kind == "shoulder":
            q.c = (q.x, q.y, q.sz)
            with b.bone("shoulder.L"):
                if sp.name == "falke":
                    q.pod(b)
                design["shoulder"](q, b, left)
                if left:
                    q.seat(b, "l_shoulder", .26)
        elif kind == "arm":
            q.c = (q.x, q.y, 0)
            q.frame_arm(b, left)
            with b.at(sp.arm_matrix()):
                design["arm"](q, b, left)
            with b.bone("upper_arm.L" if left else "forearm.L"):
                q.seat(b, slot)
        elif kind == "leg":
            q.c = (q.hx, q.hy, 0)
            q.frame_leg(b)
            with b.at(sp.leg_matrix()):
                design["leg"](q, b, left)
            with b.bone("shin.L"):
                q.seat(b, slot)
            q.c = (0, 0, .1 * q.k)
            with b.at(sp.foot_matrix()):
                design["foot"](q, b, left)
    if left:
        fill()
    else:
        with b.mirrored():
            fill()
        for p in b.pieces:
            p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")
    return b


def standard_part(q, slot):
    """The finished part, from the builder of the mech module."""
    m = q.mod
    g = lambda n, d: getattr(m, n, d)
    kind = slot.split("_")[-1]

    def torso(b):
        m.torso(b)
        m.torso_arm_rings(b)
    fn = {"helm": m.helm, "torso": torso}.get(kind) or g(f"{kind}_{slot[0]}", getattr(m, kind))
    b = Build("std_" + slot, rivet_segs=5)
    if slot.startswith("r_"):
        with b.mirrored():
            fn(b)
        for p in b.pieces:
            p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")
    else:
        fn(b)
    return b


WEAPONS = {"klinge": {"sword": "socket_weapon_R", "scabbard": "socket_hip_R"}, "falke": {"spear": "socket_weapon_R", "winch": "socket_winch_L"},
           "bastion": {"hammer": "socket_weapon_R", "shield": "socket_shield_L"}}


def stand(rig, cls):
    """The pose `stand` of ModelReview.gd: turns about the model's axes (Godot), parent before child."""
    t = {"upper_arm.L": (0, 0, -26), "upper_arm.R": (0, 0, 26), "forearm.L": (-14, 0, 0), "forearm.R": (-14, 0, 0)}
    if cls == "bastion":
        t.update({"upper_arm.R": (10, 0, 26), "forearm.R": (-66, 0, 20), "hand.R": (20, 0, 0), "socket_weapon_R": (39.5, -122.4, -127.5)})
    for n, (ex, ey, ez) in t.items():
        pb = rig.pose.bones[n]
        r = (R("Z", ey) @ R("X", ex) @ R("Y", -ez)).to_quaternion()       # Godot order YXZ in Blender axes
        g = pb.bone.matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = g.inverted() @ r @ g
    bpy.context.view_layer.update()


def freeze(obs, place):
    """Apply pose and modifiers, then put the objects to their place in the picture."""
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in obs:
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        mw = ob.matrix_world.copy()
        ob.modifiers.clear()
        ob.data = me
        ob.parent = None
        ob.matrix_world = place @ mw


def check_seats(q, obs, rig):
    """Free space in front of every trophy seat in the standing pose: 7 x 7 rays from a 0.25 k square, 0.02 to 0.20 k deep."""
    dg = bpy.context.evaluated_depsgraph_get()
    vs, fs = [], []
    for ob in obs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        o = len(vs)
        vs += [tuple(v.co) for v in me.vertices]
        fs += [[i + o for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    tree = BVHTree.FromPolygons(vs, fs)
    k, out = q.k, []
    for slot in q.seats:
        m = rig.pose.bones["trophy_mount_" + slot].matrix            # +Z out of the plate, +Y up the limb
        n = m.to_3x3() @ V((0, 0, 1))
        free = sum(tree.ray_cast(m @ V((lerp(-.125, .125, i / 6) * k, lerp(-.125, .125, j / 6) * k, .018 * k)), n, .18 * k)[0] is None
                   for i in range(7) for j in range(7))
        hits = [tree.ray_cast(m @ V((lerp(-.11, .11, i / 8) * k, lerp(-.11, .11, j / 8) * k, .06 * k)), -n, .2 * k)[3] for i in range(9) for j in range(9)]
        clean = sum(h is not None and h > .058 * k for h in hits)       # nothing of the armour below pokes through the plate
        out.append(f"{slot} {free}/49 {clean}/81")
    return "; ".join(out)


def mech(cls, design=None, place=None, slots=None, weapons=(), cape=True, boiler=True, tag=""):
    """Posed mech in the scene. design: dict of part functions; slots: only these from the design, the rest standard."""
    q = Kit(cls)
    rig = RIG.build_rig(q.sp, mounts=q.seats)
    builds, obs = {}, []
    for s in SLOTS:
        builds[s] = build_part(q, design, s, f"{cls}_{s}{tag}") if design and (slots is None or s in slots) else standard_part(q, s)
    if design and slots is None:
        n = sum(b.tris() for b in builds.values())
        zs = [v[2] for b in builds.values() for p in b.pieces for v in p["v"]]
        xs = [abs(v[0]) for b in builds.values() for p in b.pieces for v in p["v"]]
        print(f"ALTSET {cls}{tag} {n} tris, top {max(zs):.2f} m, half width {max(xs):.2f} m (rest pose), "
              + " ".join(f"{s}={b.tris()}" for s, b in builds.items() if s[:2] != "r_"))
    extra = {}
    if cape:
        extra["cape"] = Build("std_cape")
        q.mod.cape(extra["cape"])
    if boiler and cls == "bastion":
        for path, (fn, mir) in q.mod.EXTRAS.items():
            s = path.split("/")[0]
            if design and (slots is None or s in slots):
                continue                                   # the alternative shoulders have no boilers
            b = extra["boiler_" + s] = Build("std_boiler_" + s)
            if mir:
                with b.mirrored():
                    fn(b)
                for p in b.pieces:
                    p["bone"] = p["bone"].replace(".L", ".R")
            else:
                fn(b)
    for n, b in {**builds, **extra}.items():
        ob = b.to_object()
        ob["cloth"] = n == "cape"
        mod = ob.modifiers.new("rig", "ARMATURE")
        mod.object = rig
        if n == "cape":                                     # not bent in this pose: one bone is enough
            ob.vertex_groups.clear()
            ob.vertex_groups.new(name="root").add(range(len(ob.data.vertices)), 1.0, "REPLACE")
        obs.append(ob)
    stand(rig, cls)
    if design and slots is None:
        print(f"SEATS {cls}{tag} {check_seats(q, obs[:8], rig)}")
    to_bone = R("X", -90)                                   # glTF axes: a weapon file hangs on its socket bone unturned
    for w in weapons:
        fn = q.mod.ATTACHMENTS[w]
        b = Build("w_" + w)
        fn(b)
        ob = b.to_object()
        ob["cloth"] = False
        ob.vertex_groups.clear()
        ob.matrix_world = rig.pose.bones[WEAPONS[cls][w]].matrix @ to_bone
        obs.append(ob)
        if w == "winch":
            eye = rig.pose.bones["socket_winch_L"].matrix @ V((.205, .475, -.105))
            for i in range(6):
                b = Build("w_chain")
                q.mod.ATTACHMENTS["chain_link" if i < 5 else "anchor"](b)
                ob = b.to_object()
                ob["cloth"] = False
                ob.vertex_groups.clear()
                ob.matrix_world = T(*(eye - V((0, 0, .12 + .156 * i - (.06 if i == 5 else 0))))) @ R("Z", 90 * (i % 2))
                obs.append(ob)
    bpy.context.view_layer.update()
    freeze(obs, place or Matrix.Identity(4))
    bpy.data.objects.remove(rig)
    return obs


# ---------------------------------------------------------------- pictures
def plain(name, col, emit=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value, e.inputs[1].default_value = (*col, 1), emit
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def flat_scene(samples=8):
    """White sheet for silhouettes, no lights."""
    RV.reset()
    RV.use_gpu()
    w = bpy.data.worlds.new("paper")
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.86, .82, .74, 1), 1
    bpy.context.scene.view_settings.view_transform = "Standard"


def blacken(obs):
    k, c = plain("sil_black", (.004, .004, .005)), plain("sil_cloth", (.42, .36, .31))
    for ob in obs:
        ob.data.materials.clear()
        ob.data.materials.append(c if ob.get("cloth") else k)
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        for p in ("plate", "psize"):
            if p in ob.data.attributes:
                ob.data.attributes.remove(ob.data.attributes[p])


def letter(txt, x, y, z, size, col=(.95, .93, .88), align="CENTER"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = txt, size, align, "BOTTOM"
    ob = bpy.data.objects.new("t", cu)
    ob.location, ob.rotation_euler = (x, y, z), (math.radians(90), 0, 0)
    cu.materials.append(plain("letter_%02x" % int(col[0] * 255), col))
    bpy.context.scene.collection.objects.link(ob)


def jpg(src, dst, limit=390, size=None):
    """PNG to JPEG below `limit` KB."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    for quality in range(93, 50, -3):
        im.save(dst, quality=quality, optimize=True, subsampling=0)
        if os.path.getsize(dst) <= limit * 1024:
            break
    print("PICTURE", dst, im.size, os.path.getsize(dst) // 1024, "KB")


LAYOUT = {"klinge": dict(gap=3.05, height=5.55, mid=2.62, arms=("sword", "scabbard")),
          "falke": dict(gap=4.30, height=7.8, mid=3.66, arms=("spear", "winch")),
          "bastion": dict(gap=5.35, height=10.6, mid=4.95, arms=("hammer", "shield"), xs=(-1.58, -.42, .53, 1.47))}
NAMES = {}                 # {class: {"A": name}} filled by the design modules


def sheet(cls, designs, out, samples=64):
    """Colour sheet 1600 x 800: standard, A, B, C in the same light and pose."""
    L = LAYOUT[cls]
    k = RIG.SPECS[cls].height / 5
    RV.reset()
    RV.use_gpu()
    RV.studio(L["height"], 1.2)
    M.SCALE = k
    for i, key in enumerate(("std", "A", "B", "C")):
        x = L.get("xs", (-1.5, -.5, .5, 1.5))[i] * L["gap"]
        arms = [w for w in L["arms"] if key == "std" or w != "shield"]
        mech(cls, designs.get(key), T(x, 0, 0) @ R("Z", 27), weapons=arms, tag="_" + key)
        letter({"std": "Standard"}.get(key, key), x - L["gap"] * (.26 if key == "std" else .44), -1.6 * k, L["height"] * .895, .26 * k if key == "std" else .46 * k, align="LEFT")
        if key != "std":
            letter(NAMES[cls][key], x - L["gap"] * .44 + .42 * k, -1.6 * k, L["height"] * .895 + .04 * k, .17 * k, align="LEFT")
    png = f"{out}/alt_{cls}.png"
    RV.shoot(png, (0, 0, L["mid"]), yaw=0, pitch=3.5, height=L["height"], res=(1600, 800), samples=samples, lens=110)
    jpg(png, f"{out}/alt_{cls}.jpg")


def silhouettes(cls, designs, out):
    """Black front views 1600 x 600, without weapons; cloth in grey."""
    L = LAYOUT[cls]
    k = RIG.SPECS[cls].height / 5
    flat_scene()
    H = L["height"] * .99
    gap = H * 1.1 * 1600 / 600 / 4
    for i, key in enumerate(("std", "A", "B", "C")):
        x = (i - 1.5) * gap
        blacken(mech(cls, designs.get(key), T(x, 0, 0), tag="_" + key))
        letter({"std": "Standard"}.get(key, key), x - gap * .46, -3 * k, .08 * k, .22 * k if key == "std" else .46 * k, col=(.25, .13, .08), align="LEFT")
    png = f"{out}/alt_silhouettes_{cls}.png"
    RV.shoot(png, (0, 0, L["height"] * .487), yaw=0, pitch=0, height=H, res=(1600, 600), samples=16, ortho=True)
    jpg(png, f"{out}/alt_silhouettes_{cls}.jpg")


def mixed(designs, out, samples=56):
    """Upper bodies of the standard mechs with helm and left shoulder of A, B and C: 3 x 3 pictures."""
    from PIL import Image
    W, Hh = 533, 400
    board = Image.new("RGB", (1600, 1200), (24, 22, 20))
    for r, cls in enumerate(("klinge", "falke", "bastion")):
        sp = RIG.SPECS[cls]
        k = sp.height / 5
        M.SCALE = k
        for c, key in enumerate("ABC"):
            RV.reset()
            RV.use_gpu()
            RV.studio(sp.height, 1.2)
            mech(cls, designs[cls][key], R("Z", -24), slots=("helm", "l_shoulder"), weapons=() if cls == "bastion" else LAYOUT[cls]["arms"])
            z = {"klinge": 3.86, "falke": 5.62, "bastion": 6.95}[cls]
            letter(key, -1.16 * k, -1.2 * k, z + .66 * k, .30 * k)
            png = f"{out}/mixed_{cls}_{key}.png"
            RV.shoot(png, (0, 0, z), yaw=0, pitch=4, height=(2.15 if cls == "klinge" else 2.4) * k, res=(W, Hh), samples=samples, lens=110)
            board.paste(Image.open(png).convert("RGB").resize((W, Hh)), (c * (W + 1), r * Hh))
    board.save(f"{out}/alt_mixed.png")
    jpg(f"{out}/alt_mixed.png", f"{out}/alt_mixed.jpg")


def look(cls, key, design, out, samples=24, weapons=False):
    """Working picture: three-quarter, front, side, back and silhouettes of one design in a row."""
    from PIL import Image
    L = LAYOUT[cls]
    k = RIG.SPECS[cls].height / 5
    tiles = []
    RV.reset()
    RV.use_gpu()
    RV.studio(L["height"], 1.2)
    M.SCALE = k
    obs = mech(cls, design, weapons=[w for w in L["arms"] if w != "shield"] if weapons else (), tag="_" + key)
    for nm, yaw, pitch in (("q", -27, 4), ("front", 0, 2), ("ql", 40, 4), ("side", 90, 2), ("back", 155, 10)):
        f = f"{out}/look_{cls}_{key}_{nm}.png"
        RV.shoot(f, (0, 0, L["mid"]), yaw=yaw, pitch=pitch, height=L["height"], res=(560, 800), samples=samples, lens=110)
        tiles.append(f)
    w = bpy.context.scene.world
    for o in [o for o in bpy.data.objects if o.type == "LIGHT" or o.name.startswith("floor")]:
        bpy.data.objects.remove(o)
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    nt.links.remove(bg.inputs[0].links[0])
    bg.inputs[0].default_value = (.85, .82, .75, 1)
    blacken(obs)
    for nm, yaw in (("sf", 0), ("ss", 90)):
        f = f"{out}/look_{cls}_{key}_{nm}.png"
        RV.shoot(f, (0, 0, L["mid"]), yaw=yaw, pitch=0, height=L["height"], res=(280, 400), samples=8, ortho=True)
        tiles.append(f)
    board = Image.new("RGB", (560 * 5 + 280, 800))
    for i, f in enumerate(tiles):
        board.paste(Image.open(f).convert("RGB"), (560 * i, 0) if i < 5 else (2800, 400 * (i - 5)))
        os.remove(f)
    board.save(f"{out}/look_{cls}_{key}.jpg", quality=90)
    print("LOOK", f"{out}/look_{cls}_{key}.jpg")
