"""TRO-*: six golden boss trophies (model list 4.7c, 12.7), one per reward part.

Built once in Klinge scale (0.3 to 0.6 m); the engine scales them per mech class. Each is a rigid relief
piece: origin on the mounting surface of the mech part, Godot +Z out of that surface and +Y along the limb
(local relief frame below: x across, y up the limb, z out of the surface). The flat back reaches SKIRT metres
below the surface, so the piece seats on slightly curved plates too. Gold is fixed: the asset uses the
`machine` material (recolor = false), never the recolourable player material.

Every piece has its own outline, readable from 20 m: hammer over an anvil on round shock waves (hammerschlag), pair of
raised wings (aufwind), flame-shaped blade (glutklinge), round bolted gauge with pipes (kesseldruck), star (funke),
three sabres hanging down (klingentanz). Gold covers the face; dark metal only sits in slits and behind the crystal.
"""
import math
import os
import sys

from mathutils import Vector as V

from aegis.assets import Asset
from aegis.geo import R, S, T, bezier, lerp, linspace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ship"))
from kit import border, ccw, circle, offset, rect, studs  # noqa: E402

PI = math.pi
SKIRT = .0042                     # back of the base: 4 mm below the mounting surface


# ---------------------------------------------------------------- relief helpers
# All emblems are authored in the relief frame: x across, y up the limb, z out of the surface (0 = surface).
def inset(pts, d):
    return offset(ccw(pts), d)


def slab(b, pts, z0, z1, c=.005, mat="brass", top_mat=None, smooth=25):
    """Plate prism with a chamfered top arris: flat back at z0, face at z1."""
    pts = ccw(pts)
    rings = [[V((x, y, z0)) for x, y in pts], [V((x, y, z1 - c)) for x, y in pts]]
    if c:
        rings.append([V((x, y, z1)) for x, y in inset(pts, c)])
    return b.loft(rings, mat=mat, mats=[mat] * (len(rings) - 1), caps=(True, True), smooth=smooth)


def base(b, pts, t=.026, mat="brass", c=.006):
    """Flat-backed mounting plate: back at -SKIRT, top face at t."""
    return slab(b, pts, -SKIRT, t, c, mat)


def arc(b, cx, cy, r, a0, a1, z, rad, mat="gold", n=11, segs=4):
    """Raised ridge along a circular arc (degrees) in the relief plane."""
    path = [V((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), z)) for a in linspace(a0, a1, n)]
    return b.tube(path, rad, segs=segs, mat=mat)


def round_slab(b, pts, z0, z1, c, mat="gold", side="brass", smooth=50):
    """Cast relief: steep flank, then two chamfers, so that the edge turns over like a worn casting."""
    pts = ccw(pts)
    rings = [[V((x, y, z0)) for x, y in pts], [V((x, y, z1 - c)) for x, y in pts], [V((x, y, z1 - c * .36)) for x, y in inset(pts, c * .30)],
             [V((x, y, z1)) for x, y in inset(pts, c)]]
    return b.loft(rings, mat=mat, mats=[side, mat, mat], caps=(False, True), smooth=smooth)


def bolt(b, x, y, z, r=.014, h=.008, mat="gold", segs=6):
    """Hex bolt head facing out of the surface."""
    with b.at(T(x, y, z)):
        b.lathe([(r, 0), (r, h * .78), (r * .82, h), (0, h)], segs=segs, mat=mat, bevel=0, caps=(False, False), smooth=20)


SABRE = [(-1, -.35), (-1, .45), (-.78, .95), (-.42, 1.0), (-.28, .74), (.45, .46), (1, 0), (.1, -.35)]     # back, rib, hollow and ground edge
BLADE = [(-1, -.35), (-1, .62), (-.70, 1.0), (.02, .66), (1, 0), (.02, -.35)]        # flat back at u = -1, edge at u = +1
PLUME = [(-1, 0), (-.46, .68), (0, 1), (.46, .68), (1, 0), (0, -.5)]                 # feather with a raised shaft


def ribbon(b, path, w, h, sec, mat="gold", flip=False, smooth=18):
    """Section `sec` along a path in the relief frame; w(s), h(s): half width and height. flip puts the edge on the other side."""
    P = [V(p) for p in path]
    n = len(P) - 1
    rings = []
    for i, p in enumerate(P):
        t = P[min(i + 1, n)] - P[max(i - 1, 0)]
        side = V((t.y, -t.x, 0)).normalized() * (-1 if flip else 1)          # to the right of the direction
        rings.append([p + side * (u * w(i / n)) + V((0, 0, v * h(i / n))) for u, v in sec])
    return b.loft(rings, mat=mat, caps=(True, True), smooth=smooth)


def TRO_asset(fn, **kw):
    return Asset(build=fn, material="machine", out="trophies", budget=2000, ao=.07, **kw)


def polar(r, a, x=0.0, y=0.0):
    return x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))


# ---------------------------------------------------------------- TRO-HAMMERSCHLAG (right shin)
ANVIL = [(-.200, .034), (-.150, .004), (-.098, -.014), (-.058, -.030), (-.046, -.060), (-.056, -.086), (-.112, -.104), (-.116, -.140), (.116, -.140),
         (.112, -.104), (.056, -.086), (.046, -.060), (.058, -.030), (.092, -.016), (.160, -.012), (.166, .040), (-.110, .040), (-.158, .046)]


def hammerschlag(b):
    with b.at(R("X", 90)):
        cy = -.088
        # round shock waves: three terraces that grow towards the blow, each with a rolled rim
        foot = [polar(.190, a, 0, cy) for a in linspace(188, 352, 13)]
        base(b, foot + [(.066, .000), (.066, .190), (.036, .232), (-.036, .232), (-.066, .190), (-.066, .000)], .020, "brass", .006)
        for r, z in ((.190, .020), (.154, .032), (.118, .044)):
            if r < .19:
                round_slab(b, [polar(r, a, 0, cy) for a in linspace(184, 356, 12)] + [(r * .5, -.02), (-r * .5, -.02)], z - .013, z, .006, "brass")
            arc(b, 0, cy, r - .007, 186, 354, z + .001, .0078, "gold", 14, 5)
        # neck plate under the hammer with its own rim
        round_slab(b, [(-.054, -.01), (.054, -.01), (.054, .184), (.029, .220), (-.029, .220), (-.054, .184)], .018, .034, .008, "gold")
        # anvil: stands proud of the plate, its horn leaves the outline
        round_slab(b, ANVIL, .016, .092, .013, "gold", "gold", 42)
        round_slab(b, [(-.100, .0405), (.1655, .0405), (.1655, .022), (-.084, .022)], .070, .099, .005, "gold", "gold")
        b.cyl((.128, .014, .080), (.128, .014, .0935), .0085, segs=8, mat="dark", bevel=0)                         # hardy hole
        # hammer coming down on it: head, cheeks, collar and the haft up to the right
        tilt = 27
        with b.at(T(-.050, .152, .078) @ R("Z", tilt) @ S(1.28, 1.28, 1.0)):
            o = [(-.040, -.082), (.040, -.082), (.047, -.070), (.047, -.046), (.037, -.036), (.037, .030), (.046, .040), (.046, .062), (.036, .080),
                 (-.036, .080), (-.046, .062), (-.046, .040), (-.037, .030), (-.037, -.036), (-.047, -.046), (-.047, -.070)]
            round_slab(b, o, -.048, .046, .011, "gold", "gold", 42)
            for y in (-.041, .035):
                slab(b, rect(.080, .0055, y=y), .030, .0475, .001, "dark")
            with b.at(R("Y", 90)):
                b.lathe([(.027, .030), (.027, .050), (.0185, .056), (.0160, .062), (.0150, .110), (.0160, .160), (.0210, .165), (.0230, .180), (.0185, .192), (0, .195)],
                        segs=9, mats=["gold", "gold", "gold", "leather", "leather", "gold", "gold", "gold", "gold"], caps=(False, False), smooth=40)


# ---------------------------------------------------------------- TRO-AUFWIND (left calf)
def vent(b, x, y, z, L, h, hot=False):
    """Slit between two lips: dark ground, hot=True with a glowing core."""
    slab(b, rect(L, h, x=x, y=y), z - .004, z + .0015, .0, "dark")
    if hot:
        slab(b, rect(L - .012, h * .58, x=x, y=y), z, z + .003, .0008, "heat")
    for s in (-1, 1):
        slab(b, rect(L + .010, .0065, x=x, y=y + s * (h / 2 + .0030)), z - .003, z + .0080, .0025, "gold")


def plume(b, x, y, z, ang, L, curl, W, H=.0125, lift=.012, mat="gold", n=7):
    """One feather: root at (x, y, z), direction `ang` degrees from +Y towards +X, turning by `curl` up to the tip."""
    p, path = V((x, y, z)), []
    for i in range(n):
        q = i / (n - 1)
        path.append(p + V((0, 0, lift * q)))
        a = math.radians(ang + curl * (q + .5 / (n - 1)))
        p = p + V((math.sin(a), math.cos(a), 0)) * (L / (n - 1))

    def w(s):
        k = .42 + .58 * math.sin(min(1, s * 2.0) * PI / 2)
        return W * k * (1 if s < .62 else math.sqrt(max(0, 1 - ((s - .62) / .385) ** 2))) + .0008

    def h(s):
        return H * (1 - .55 * s)
    return ribbon(b, path, w, h, PLUME, mat)


def aufwind(b):
    with b.at(R("X", 90)):
        # mount: drop-shaped shield that the wings grow from
        o = [(0, -.262), (.040, -.218), (.064, -.150), (.082, -.080), (.084, -.015), (.058, .040), (0, .062)]
        o = o + [(-x, y) for x, y in o[-2:0:-1]]
        base(b, o, .018, "brass", .005)
        round_slab(b, inset(o, .007), .016, .034, .009, "gold")
        for y, L in ((-.196, .046), (-.168, .062), (-.140, .074)):
            vent(b, 0, y, .034, L, .012)
        # two wings of four feathers, the longest on top, short coverts over their roots
        for s in (-1, 1):
            with b.at(S(s, 1, 1)):
                for x, y, z, ang, L, curl, W in ((.040, -.084, .024, 84, .170, -34, .027), (.038, -.060, .031, 64, .226, -32, .030),
                                                 (.034, -.038, .039, 44, .280, -28, .032), (.026, -.016, .047, 24, .340, -22, .034)):
                    plume(b, x, y, z, ang, L, curl, W)
                for x, y, z, ang, L, W in ((.030, -.076, .040, 76, .098, .020), (.028, -.056, .047, 54, .126, .023), (.020, -.040, .055, 32, .146, .025)):
                    plume(b, x, y, z, ang, L, -12, W, .0105, .004, "brass", 5)
        # hub of the wings
        with b.at(T(0, -.066, .030)):
            b.lathe([(.046, 0), (.046, .026), (.040, .034), (.033, .034), (.030, .028)], segs=16, mat="gold", caps=(False, False), smooth=38)
            b.lathe([(.030, .028), (.018, .034), (.011, .044), (0, .048)], segs=12, mats=["dark", "gold", "gold"], caps=(False, False), smooth=45)


# ---------------------------------------------------------------- TRO-GLUTKLINGE (right forearm)
def glutklinge(b):
    with b.at(R("X", 90)):
        # narrow spine on the arm with two straps
        spine = [(-.058, .120), (.058, .120), (.074, .060), (.074, -.170), (.046, -.232), (-.046, -.232), (-.074, -.170), (-.074, .060)]
        base(b, spine, .018, "brass", .005)
        for y, half, hh in ((.040, .138, .027), (-.160, .124, .027)):
            o = [(-half, y - hh * .62), (-half * .62, y - hh), (half * .62, y - hh), (half, y - hh * .62), (half, y + hh * .62), (half * .62, y + hh),
                 (-half * .62, y + hh), (-half, y + hh * .62)]
            base(b, o, .014, "brass", .004)
            round_slab(b, inset(o, .005), .012, .030, .008, "gold")
            for x in (-half + .020, half - .020):
                bolt(b, x, y, .029, .0105, .009, "brass")
        # flame-shaped blade: flat back with two tongues on the left, sweeping edge on the right
        path = bezier([(-.012, -.222, .040), (-.016, -.110, .044), (-.004, .020, .046), (.006, .140, .046), (-.010, .250, .046), (-.052, .348, .046)], 3)

        def w(s):
            k = .60 + .40 * math.sin(min(1, s * 1.9) * PI / 2)
            return .062 * k * (1 if s < .50 else max(0, 1 - ((s - .50) / .505) ** 1.7)) + .0008

        def h(s):
            return .034 * (1 - .62 * s ** 2) * min(1, .55 + s * 5)
        ribbon(b, path, w, h, [(-1, -.5), (-1, .55), (-.74, 1.0), (.26, 1.0), (1, .05), (.26, -.5)], "gold", False, 24)
        for p, mid, tip, W in (((-.044, -.040), (-.100, .050), (-.116, .172), .026), ((-.036, .070), (-.074, .150), (-.108, .262), .021)):
            tongue = bezier([(*p, .044), (*mid, .046), (*tip, .040)], 4)
            ribbon(b, tongue, lambda s, W=W: W * (.75 + .5 * s if s < .35 else .925 * (1 - ((s - .35) / .655) ** 1.5)) + .0008, lambda s: .022 * (1 - .6 * s), BLADE,
                   "gold", True, 24)
        # slits through the flat of the blade, embers behind them
        n = len(path) - 1
        for q in (.12, .215, .31, .405, .50):
            k = int(q * n)
            p = path[k].lerp(path[k + 1], q * n - k)
            z, half = p.z + h(q), .5 * w(q)                            # the flat runs from -.74 to +.26 of the half width
            with b.at(T(p.x - .24 * w(q), p.y, 0) @ R("Z", 20)):
                slab(b, rect(half * 1.66, .0200), z - .004, z + .0010, 0, "dark")
                slab(b, rect(half * 1.46, .0125), z - .002, z + .0024, .0008, "heat")
                for sg in (-1, 1):
                    slab(b, rect(half * 1.72, .0040, y=sg * .0112), z - .004, z + .0042, .0014, "gold")
        # hilt block at the wrist end
        round_slab(b, [(-.052, -.214), (.052, -.214), (.044, -.252), (-.044, -.252)], .010, .062, .010, "gold", "gold")
        bolt(b, 0, -.232, .061, .0125, .009, "brass")


# ---------------------------------------------------------------- TRO-KESSELDRUCK (belly, flat round gauge)
def kesseldruck(b):
    with b.at(R("X", 90)):
        # flange with eight bolted ears: round, toothed outline
        b.lathe([(.158, -SKIRT), (.158, .012), (.151, .019), (.121, .021)], segs=28, mats=["brass", "gold", "gold"], caps=(True, False), smooth=34)
        for i in range(8):
            x, y = polar(.155, 45 * i + 22.5)
            with b.at(T(x, y, 0)):
                b.lathe([(.029, -SKIRT), (.029, .020), (.023, .026)], segs=9, mats=["brass", "gold"], caps=(False, True), smooth=34)
                b.lathe([(.0155, .024), (.0155, .036), (.0125, .039), (0, .039)], segs=6, mat="gold", caps=(False, False), smooth=20)
        # bezel and dial
        r = .096
        b.lathe([(.122, .018), (.122, .046), (.115, .056), (.105, .057), (r, .050), (r, .034)], segs=28, mats=["gold"] * 4 + ["dark"], caps=(False, False), smooth=36)
        b.add([(*polar(r + .001, 360 / 28 * k), .036) for k in range(28)], [list(range(28))], "ivory")
        vs, fs, ms = [], [], []

        def mark(a, r0, r1, w, z, mat):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            k = len(vs)
            vs.extend([(r0 * c + w * s_, r0 * s_ - w * c, z), (r1 * c + w * s_, r1 * s_ - w * c, z), (r1 * c - w * s_, r1 * s_ + w * c, z), (r0 * c - w * s_, r0 * s_ + w * c, z)])
            fs.append([k, k + 1, k + 2, k + 3])
            ms.append(mat)
        for i in range(13):
            big = i % 3 == 0
            mark(225 - 22.5 * i, .064 if big else .074, .086, .0030 if big else .0017, .0366, "dark")
        for i in range(4):
            mark(20 - 15 * i, .050, .060, .0072, .0365, "crimson")
        b.add(vs, fs, ms)
        a = math.radians(28)
        c, s_ = math.cos(a), math.sin(a)
        needle = [(-.026, -.0065), (-.026, .0065), (.0, .0060), (.080, .0010), (.080, -.0010), (0, -.0060)]
        slab(b, [(x * c - y * s_, x * s_ + y * c) for x, y in needle], .040, .0440, .0010, "gun")
        b.lathe([(.0125, .036), (.0125, .047), (.008, .051), (0, .052)], segs=10, mat="gold", caps=(False, False), smooth=40)
        # two pipes leave the flange at the sides and turn down, unions at the joints
        for s in (-1, 1):
            with b.at(S(s, 1, 1)):
                line = bezier([(.140, .010, .026), (.186, .008, .028), (.208, -.018, .028), (.210, -.062, .026), (.210, -.100, .024)], 2)
                b.tube(line, .0165, segs=8, mat="copper")
                b.pieces[-1]["smooth"] = 80
                with b.at(T(.160, .0095, .027) @ R("Y", 90)):
                    b.lathe([(.0235, 0), (.0235, .018), (.0180, .022)], segs=6, mat="gold", caps=(True, False), smooth=20)
                with b.at(T(.210, -.074, .025) @ R("X", 90)):
                    b.lathe([(.0180, -.004), (.0270, 0), (.0270, .020), (.0230, .026), (0, .026)], segs=10, mats=["gold", "gold", "gold", "dark"], caps=(False, False), smooth=28)
        # relief valve with its handwheel below the dial
        with b.at(T(0, -.160, .004)):                                 # its bracket stands 2 cm off the mount: the belt plates lie below it
            slab(b, [(-.050, .034), (-.050, -.006), (-.032, -.034), (.032, -.034), (.050, -.006), (.050, .034)], .017, .032, .005, "brass")
            b.lathe([(.022, .030), (.022, .036), (.011, .040), (.011, .050)], segs=10, mat="brass", caps=(False, False), smooth=34)
            b.lathe([(.030, .050), (.0365, .0435), (.043, .050), (.0365, .0565), (.030, .050)], segs=16, mat="gold", caps=(False, False), smooth=95)
            b.lathe([(.012, .046), (.012, .056), (0, .060)], segs=8, mat="gold", caps=(False, False), smooth=40)
            for i in range(4):
                with b.at(R("Z", 90 * i + 45)):
                    b.tube([(.009, 0, .051), (.033, 0, .050)], .0042, segs=4, mat="gold", caps=(False, False))


# ---------------------------------------------------------------- TRO-FUNKE (front of the left shoulder)
def ray(b, ang, r0, r1, w, z0, z1, mat="gold"):
    """Star ray with a sharp ridge: two facets, drawn out to a point."""
    with b.at(R("Z", ang)):
        m = lerp(r0, r1, .30)
        vs = [(r0, 0, z1 * .9), (m, 0, z1), (r1, 0, z0 + .004), (r0, w * .62, z0), (m, w, z0), (r0, -w * .62, z0), (m, -w, z0),
              (r0, w * .62, .001), (m, w, .001), (r1, 0, .001), (m, -w, .001), (r0, -w * .62, .001)]
        fs = [[0, 1, 4, 3], [1, 2, 4], [0, 5, 6, 1], [1, 6, 2], [3, 4, 8, 7], [4, 2, 9, 8], [2, 6, 10, 9], [6, 5, 11, 10], [7, 8, 9, 10, 11], [0, 3, 7, 11, 5]]
        b.add(vs, fs, mat, bevel=.0016, angle=20, smooth=12)


def funke(b):
    with b.at(R("X", 90)):
        slab(b, circle(.094, 20), -SKIRT, .012, .004, "brass", smooth=28)
        # long rays up and down, shorter across, diagonals between, fine rays behind
        for a, r in ((90, .232), (270, .196), (0, .176), (180, .176)):
            ray(b, a, .050, r, .033, .012, .040)
        for a in (45, 135, 225, 315):
            ray(b, a, .050, .140, .025, .009, .030)
        for i in range(8):
            ray(b, 22.5 + 45 * i, .060, .114, .012, .006, .019, "brass")
        # setting: stepped ring
        b.lathe([(.078, .010), (.078, .036), (.071, .045), (.061, .045), (.055, .036), (.051, .030)], segs=20, mat="gold", caps=(False, False), smooth=34)
        b.lathe([(.052, .030), (0, .026)], segs=20, mat="dark", caps=(False, False), smooth=40)
        # splinter of turquoise crystal, longer than the ring, held by four claws
        with b.at(T(0, .004, .046), R("Z", -14)):
            rows = ((-.088, .0010, -.002), (-.052, .0190, .0), (.030, .0270, .002), (.060, .0170, .002), (.092, .0010, -.001))
            rings = [[V((rr * math.cos(math.radians(60 * k + 30)), y, z + rr * .80 * math.sin(math.radians(60 * k + 30)))) for k in range(6)] for y, rr, z in rows]
            b.loft(rings, mat="crystal", caps=(True, True), smooth=5, bevel=.0012, angle=14)
            for sx in (-1, 1):
                for y0 in (-.034, .034):
                    q = bezier([(sx * .056, y0 * 1.15, -.014), (sx * .050, y0 * 1.1, .010), (sx * .030, y0, .025), (sx * .008, y0 * .92, .0265 if y0 > 0 else .0235)], 2)
                    b.tube(q, linspace(.0095, .0045, len(q)), segs=6, mat="gold")
                    b.pieces[-1]["smooth"] = 80


# ---------------------------------------------------------------- TRO-KLINGENTANZ (left upper arm)
def klingentanz(b):
    with b.at(R("X", 90)):
        # clasp on the arm: flat back on the seat, face bulging with the limb (radius .42)
        Rc, half = .42, .142

        def top(x):
            return .046 - (Rc - math.sqrt(Rc * Rc - x * x))
        xs = linspace(-half, half, 9)
        ends = [.72, .92, 1, 1, 1, 1, 1, .92, .72]
        rows = []
        for x, k in zip(xs, ends):
            y0, y1, zt = .022 - .052 * k, .030 + .050 * k, top(x)
            rows.append([V((x, y0, -SKIRT)), V((x, y1, -SKIRT)), V((x, y1, zt - .012)), V((x, y1 - .011, zt)), V((x, y0 + .011, zt)), V((x, y0, zt - .012))])
        b.loft(rows, mat="gold", caps=(True, True), smooth=34)
        for y, k in ((.074, 1), (-.024, -1)):                          # rolled rims
            path = [V((x, .026 + (y - .026) * (.5 + .5 * e) - k * .003, top(x) + .001)) for x, e in zip(xs, ends)]
            b.tube(path, .0062, segs=5, mat="brass")
        for x in (-.112, .112):
            bolt(b, x, .026, top(x) - .002, .012, .010, "brass")
        # three sabres fan out downwards from sockets: crescents with a ground steel edge. They run 7 cm above the arm, so that
        # the elbow plates of all three classes pass below them
        fins = ((-.070, (-.154, -.070), (-.174, -.162), (-.134, -.252), .034, True), (.0, (.018, -.095), (.014, -.205), (-.020, -.306), .037, False),
                (.070, (.154, -.070), (.174, -.162), (.134, -.252), .034, False))
        for x, m1, m2, tip, W, flip in fins:
            path = bezier([(x, .020, .062), (*m1, .073), (*m2, .077), (*tip, .074)], 4)

            def w(s, W=W):
                return W * (.66 + .34 * math.sin(min(1, s * 3.0) * PI / 2)) * (1 - s ** 2.1) ** .9 + .0006

            def h(s):
                return .0225 * (1 - .60 * s)
            k = len(SABRE)
            pc = ribbon(b, path, w, h, SABRE, "gold", not flip, 16)
            steel = b._mat("steel")
            for q in range(len(path) - 1):                            # the ground facet beside the cutting edge
                pc["mats"][q * k + SABRE.index((1, 0)) - 1] = steel
            round_slab(b, rect(.066, .046, .011, x=x, y=.026), .034, .086, .011, "gold", "gold")
            bolt(b, x, .026, .085, .0130, .010, "brass")


ASSETS = {
    "tro_hammerschlag": TRO_asset(hammerschlag),
    "tro_aufwind": TRO_asset(aufwind),
    "tro_glutklinge": TRO_asset(glutklinge),
    "tro_kesseldruck": TRO_asset(kesseldruck),
    "tro_funke": TRO_asset(funke),
    "tro_klingentanz": TRO_asset(klingentanz),
}
