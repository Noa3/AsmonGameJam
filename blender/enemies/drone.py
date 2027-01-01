"""Wasp drone (ENM-DRONE), about 2 m span: clockwork ball with four dragonfly blades (docs/concepts/drone.png, C).

Origin = centre of the ball, not the ground: the drone always flies, so it is placed, turned and aimed about its
own middle. It reaches 1.0 m below the origin (stinger) and 0.5 m above it.

Bones (bone Y runs along the part, rest pose = hovering):
  body                          everything that does not move
  wing_FL wing_FR wing_BL wing_BR   blade root; beat or blur them about the bone's Z (up) axis or roll about Y
  gear_L gear_R                 big wheel behind the side grille, turns about bone Y
  gun                           gimbal under the chin (aim), gun_recoil = barrel, slides along -Y of the bone
  tail_1 .. tail_3, stinger     segmented tail
  jet_L jet_R                   small jets, bone Y = exhaust direction (attach flames here)
  antenna_L antenna_R
"""
import math

from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, bezier, lerp, linspace, net
from lowpoly import block, box4, rod, sides, stud, worn

IR, DK, GN, BR, ST, CU = "iron", "dark", "gun", "brass", "steel", "copper"

RX, RY, RZ = .340, .365, .335                       # half axes of the ball
# wing roots, yaw (forward is negative), length; the front pair sits higher
WINGS = {"F": (V((.215, -.085, .215)), -19, 17, .865), "B": (V((.225, .125, .185)), 23, 11, .800)}
TAIL = [V((0, .285, -.035)), V((0, .475, -.105)), V((0, .645, -.225)), V((0, .760, -.390)), V((0, .790, -.560))]
STING = V((0, .665, -.960))
GUN = V((0, -.120, -.375))
JET, JET_D = V((.262, .190, -.105)), V((.42, .80, -.42)).normalized()
GEAR_D = V((.845, -.095, -.525)).normalized()          # middle of the side opening
EYE, EYE_D = V((.146, -.292, .060)), V((.40, -1, .06)).normalized()


def ball(a, lat, off=0.0):
    """Point on the ball: a 0 front, 90 left; lat -90..90."""
    a, lat = math.radians(a), math.radians(lat)
    c = math.cos(lat)
    return V(((RX + off) * math.sin(a) * c, -(RY + off) * math.cos(a) * c, (RZ + off) * math.sin(lat)))


def wing_frame(k):
    """+X along the blade, +Z up, -Y forward."""
    p, yaw, lift, L = WINGS[k]
    return T(*p) @ R("Z", yaw) @ R("Y", -lift)


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .2)), None, fwd), "body": (V((0, 0, 0)), V((0, -.25, 0)), "root", up),
         "gun": (GUN, GUN + V((0, -.20, -.015)), "body", up), "gun_recoil": (GUN + V((0, -.20, -.015)), GUN + V((0, -.62, -.045)), "gun", up),
         "tail_1": (TAIL[0], TAIL[1], "body", up), "tail_2": (TAIL[1], TAIL[2], "tail_1", up), "tail_3": (TAIL[2], TAIL[4], "tail_2", up),
         "stinger": (TAIL[4], STING, "tail_3", fwd)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for k in "FB":
            f = m @ wing_frame(k)
            b[f"wing_{k}{s}"] = (f @ V((0, 0, 0)), f @ V((WINGS[k][3], 0, 0)), "body", f.to_3x3() @ V((0, 0, 1)))
        b[f"jet_{s}"] = (m @ JET, m @ (JET + JET_D * .16), "body", up)
        b[f"gear_{s}"] = (m @ (GEAR_D * .25), m @ (GEAR_D * .34), "body", up)
        b[f"antenna_{s}"] = (m @ V((.060, -.262, .215)), m @ V((.105, -.360, .400)), "body", fwd)
    return b


BONES = bone_table()


# ------------------------------------------------------------------ helpers
def pl(b, P, us, vs, t=.008, rivets=(), r=.0052, mat=IR, flip=False, smooth=32, walls="LRTB", back=None, bevel=.0016, rmat=GN):
    """Pressed sheet of real thickness with tight chamfers; back: surface of the inner side if it can be seen."""
    if isinstance(P, list):
        P = net(P)
    us = linspace(0, 1, us) if isinstance(us, int) else us
    vs = linspace(0, 1, vs) if isinstance(vs, int) else vs
    at = b.plate(P, us=us, vs=vs, t=t, trim=0, mat=mat, flip=flip, back=bool(back), back_mat=back or DK, bevel=bevel, smooth=smooth, walls=walls, inlay=False)
    for u, v in rivets:
        stud(b, at(u, v), r, rmat, 6)
    return at


def gear(b, r, n, h, mat=BR, hub=.30, spokes=True):
    """Spur gear about local Z, its face at z = h."""
    o = []
    for i in range(n):
        for da, k in ((-.30, .84), (-.17, 1.0), (.17, 1.0), (.30, .84)):
            a = 2 * math.pi * (i + da) / n
            o.append((r * k * math.cos(a), r * k * math.sin(a)))
    N = len(o)
    inner = .62 if spokes else 0
    if not spokes:
        pc = b.prism(o, h, mat=mat, bevel=0, back=False)
        worn(pc, range(1, 1 + N))
    else:                                            # rim ring with a dark web behind
        rim = [(r * inner * math.cos(2 * math.pi * k / N - .30 * 2 * math.pi / n), r * inner * math.sin(2 * math.pi * k / N - .30 * 2 * math.pi / n)) for k in range(N)]
        pc = b.loft([[V((x, y, z)) for x, y in q] for q, z in ((o, 0), (o, h), (rim, h))], mat=mat, caps=(False, False), smooth=25)
        worn(pc, range(0, N))
        for i in range(4):
            with b.at(R("Z", 45 + 90 * i)):
                box4(b, [(0, r * .07, r * .68, 0), (h * .8, r * .055, r * .68, 0)], mat, caps=(False, True))
    b.lathe([(r * hub, 0), (r * hub, h * 1.25), (r * hub * .5, h * 1.5), (0, h * 1.5)], segs=8, mats=[GN, GN, ST], caps=(False, False))


# ------------------------------------------------------------------ ball
def body(b):
    with b.bone("body"):
        # dark core ball inside the shells, with the furnace glow that shows through the grilles
        with b.hidden():
            rows = [[ball(a, lat, o) for a in range(0, 360, 30)] for lat, o in ((-82, -.020), (-60, -.045), (-36, -.105), (-9, -.095), (-7, -.020), (40, -.020), (78, -.020))]
            b.loft(rows, mat=DK)
        # upper shell: eight riveted gores that leave gaps
        for i in range(8):
            a = 22.5 + 45 * i
            front = i in (0, 7)
            lo = 33 if front else 9.5
            pl(b, lambda u, v, a=a, lo=lo: ball(a + lerp(-21.8, 21.8, u), lerp(69, lo, v), .0), [0, .5, 1], [0, .5, 1], smooth=40,
               rivets=[(.14, .90), (.86, .90), (.5, .10)] if not front else [(.5, .10)])
        # crown: winding knob in a collar
        with b.at(T(0, 0, RZ * .90)):
            b.lathe([(.136, -.012), (.136, .014), (.130, .020), (.064, .024), (.058, .050)], segs=14, mats=[GN, GN, GN, DK], caps=(False, True), smooth=30)
            k9 = [(.050 if k % 2 else .044) for k in range(12)]                      # knurled filler cap
            b.loft([[V((q * f * math.cos(math.pi * k / 6), q * f * math.sin(math.pi * k / 6), z)) for k, q in enumerate(k9)] for f, z in ((1, .046), (1, .078), (.80, .084))], mat=BR, caps=(False, True), smooth=20)
        # equator: one turned bronze ring, bolted
        # it stops at both eye barrels, a short piece closes the nose
        prof = [(-.010, -.034), (-.010, .034), (.010, .031), (.0125, .028), (.0125, -.028), (.010, -.031)]
        e0 = math.degrees(math.atan2(EYE.x / RX, -EYE.y / RY))
        for a0, a1, n in ((e0 + 12, 360 - e0 - 12, 20), (-e0 + 10, e0 - 10, 2)):
            secs = []
            for k in range(n + 1):
                a = lerp(a0, a1, k / n)
                p = ball(a, 0)
                o = V((p.x / RX ** 2, p.y / RY ** 2, 0)).normalized()
                secs.append([p + o * d + V((0, 0, z)) for d, z in prof])
            b.loft(secs, mat=BR, caps=(True, True), smooth=32)
            for k in range(1, n, 2):
                p = secs[k][3].lerp(secs[k][4], .5)
                stud(b, aim(p, p + V((p.x / RX ** 2, p.y / RY ** 2, 0))), .0078, GN, 6)
        # lower bowl: chin, rear and keel; the sides stay open for the clockwork
        pl(b, lambda u, v: ball(lerp(-44, 44, u), lerp(-8, -66, v), 0), 5, [0, .33, .67, 1], rivets=[(.08, .12), (.92, .12), (.12, .86), (.88, .86)], smooth=40)
        pl(b, lambda u, v: ball(lerp(136, 224, u), lerp(-8, -66, v), 0), 5, [0, .33, .67, 1], rivets=[(.08, .5), (.92, .5)], smooth=40)
        with b.at(T(0, 0, -RZ * .93) @ R("X", 180)):
            b.lathe([(.150, -.020), (.150, .006), (.144, .012), (.070, .016), (.066, .050)], segs=12, mats=[GN, GN, GN, DK], caps=(False, True), smooth=30)
        for s in sides(b):
            window(b)
            eye(b)
            # pylon that carries both blade roots
            for k in "FB":
                p = WINGS[k][0]
                f = wing_frame(k)
                q = ball(*( (66, 24) if k == "F" else (112, 22)), -.02)
                with b.at(aim(q, f @ V((-.015, 0, 0)))):
                    b.lathe([(.052, -.020), (.046, .034), (.036, .040), (.034, (p - q).length * .75)], segs=8, mats=[GN, GN, DK], caps=(False, True))
            # jet pylon
            q = ball(126, -24, -.03)
            rod(b, q, JET - JET_D * .05, .046, DK, n=8)
        # brow ridge between the eyes, runs up to the crown
        pl(b, [[(-.030, -.070, .345), (0, -.072, .362), (.030, -.070, .345)], [(-.042, -.245, .268), (0, -.262, .284), (.042, -.245, .268)], [(-.034, -.345, .150), (0, -.372, .160), (.034, -.345, .150)],
               [(-.014, -.372, .020), (0, -.392, .020), (.014, -.372, .020)]], 3, [0, .17, .3333, .5, .6667, .85, 1], smooth=22, t=.030, rivets=[(.5, .10)])


def window(b):
    """Side opening: glowing bed, big wheel on its own bone, pinion, curved grille bars in a brass frame."""
    d = GEAR_D
    m = aim(d * .290, d * .5, up=(0, 0, 1))
    with b.at(m):
        b.lathe([(.150, -.030), (.150, -.004), (.042, .0), (.038, -.006)], segs=14, mats=[DK, GN, DK], caps=(False, False), smooth=30)      # bridge plate
        b.lathe([(.038, -.006), (0, -.004)], segs=10, mat="heat", caps=(False, False))          # fire bed, mostly hidden by the wheel
        with b.bone("gear_" + "LR"[b.matrix.determinant() < 0]):
            with b.at(T(0, 0, .020)):
                gear(b, .112, 12, .016)
        with b.at(T(-.112, -.080, .008) @ R("Z", 9)):
            gear(b, .050, 7, .030, ST, hub=.40, spokes=False)

    # frame and bars follow the ball
    def rim(k, off):
        out = []
        for i in range(14):
            t = 2 * math.pi * i / 14
            out.append(ball(84 + 39 * k * math.cos(t), -33 + 26 * k * math.sin(t), off))
        return out
    b.loft([rim(1.08, -.020), rim(1.08, .003), rim(1.04, .007), rim(.93, .007), rim(.91, -.016)], mat=GN, caps=(False, False), smooth=30)
    for i in range(5):
        a = 84 + (i - 2) * 13.5
        h = 26 * .93 * math.sqrt(1 - ((i - 2) * 13.5 / 39) ** 2)
        pts = [ball(a, -33 + h * t, .004) for t in (-1, -.35, .35, 1)]
        b.tube(pts, .0070, segs=4, mat=ST, caps=(False, False))


def eye(b):
    """Dark glass in a turned barrel; only the filament deep in the middle is hot."""
    with b.at(aim(EYE, EYE + EYE_D, up=(0, 0, 1))):
        b.lathe([(.090, -.075), (.116, -.030), (.118, .030), (.113, .036), (.100, .036), (.094, .024), (.086, .022)], segs=14, mats=[DK, GN, GN, BR, BR, "rubber"], caps=(False, False), smooth=32)
        b.lathe([(.088, .018), (.074, .041), (.050, .055), (.028, .061)], segs=12, mat="lacquer", caps=(False, False), smooth=70)
        b.lathe([(.028, .061), (.022, .0625), (.019, .060)], segs=10, mat="crystal_red", caps=(False, False), smooth=70)
        b.lathe([(.019, .060), (0, .0635)], segs=8, mat="glow_red", caps=(False, False), smooth=70)
        for i in range(6):
            stud(b, R("Z", 30 + 60 * i) @ T(.107, 0, .036), .0050, GN, 5)
    # hooded brow
    def P(u, v):
        t = math.radians(lerp(38, 172, u))
        o = aim(EYE, EYE + EYE_D, up=(0, 0, 1))
        x = -math.cos(t)
        return o @ V((-x * .136, math.sin(t) * .130 + .012, lerp(-.050, .088 - .035 * abs(u - .5), v)))
    pl(b, P, 6, [0, 1], t=.012, smooth=40, flip=True, walls="LRB", back=DK)


# ------------------------------------------------------------------ blades
def wing(b, k, side):
    """Dragonfly blade: forged leading spar, riveted ribs, thin steel skin on both sides and a small marker lamp near the tip."""
    L = WINGS[k][3]
    with b.bone(f"wing_{k}{side}"), b.at(wing_frame(k)):
        # root: ball in a fork
        b.lathe([(0, -.044), (.032, -.030), (.044, 0), (.032, .030), (0, .044)], segs=8, mat=ST, caps=(False, False), smooth=50)
        with b.at(R("Y", 90)):
            b.lathe([(.030, .030), (.032, .104), (.020, .112), (.014, .20)], segs=8, mats=[GN, GN, GN], caps=(False, False), smooth=30)
        lead = [(.10, -.010), (.26, -.062), (.52, -.088), (.78, -.078), (.94, -.042), (1.0, .004)]
        trail = [(.10, .018), (.26, .066), (.52, .104), (.78, .104), (.94, .062), (1.0, .006)]

        def at(u, v):
            """u along the blade, v 0 leading .. 1 trailing; pitched and slightly cambered."""
            i = min(int(u * 5), 4)
            f = u * 5 - i
            x = lerp(lead[i][0], lead[i + 1][0], f) * L
            y = lerp(lerp(lead[i][1], lead[i + 1][1], f), lerp(trail[i][1], trail[i + 1][1], f), v)
            z = -y * .22 + .010 * math.sin(math.pi * v) + .035 * (x / L) ** 2
            return V((x, y, z))
        us = [0, .2, .4, .6, .8, 1]
        pl(b, lambda u, v: at(u, v), us, [0, .42, 1], t=.005, mat=ST, smooth=50, back=IR, walls="LRB", flip=True, bevel=0)
        # leading spar and two ribs
        b.tube([at(u, .0) for u in us], [.012, .012, .011, .009, .007, .003], segs=5, mat=GN, caps=(False, True))
        for v0, v1, r in ((.42, .46, .0055), (.72, .74, .0045)):
            pts = [at(u, lerp(v0, v1, u)) + V((0, 0, -.002)) for u in (.03, .25, .5, .75, .96)]
            b.tube(pts, r, segs=4, mat=ST, caps=(False, False))
        for u, v0, v1 in ((.22, .0, .44), (.40, .44, 1), (.52, .0, .44), (.68, .44, 1)):
            p, q = at(u, v0), at(u + .05, v1)
            b.tube([p, q], .0040, segs=4, mat=ST, caps=(False, False))
        # marker lamp
        cell = [at(.90, .10), at(.90, .34), at(.93, .34), at(.93, .10)]
        up = V((0, 0, .0075))
        b.add([p + up for p in cell] + [p - up * 1.6 for p in cell], [[3, 2, 1, 0][::-1], [4, 5, 6, 7][::-1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "glow_red")


# ------------------------------------------------------------------ tail
def tail(b):
    line = bezier(TAIL, 2)                          # nine points, eight steps
    bones = ["tail_1", "tail_1", "tail_2", "tail_2", "tail_3", "tail_3", "tail_3"]
    rad = [.190, .184, .168, .150, .130, .108, .088, .074]
    with b.bone("tail_1"):
        with b.at(aim(line[0] - V((0, .05, -.01)), line[1])):
            b.lathe([(.145, -.04), (.165, .03), (.150, .07)], segs=10, mat="rubber", caps=(False, False))
    for i in range(7):
        p, q = line[i], line[i + 1]
        d = (q - p).length
        r0, r1 = rad[i], rad[i + 1]
        with b.bone(bones[i]), b.at(aim(p, q, up=(0, 0, 1)), S(1, .90, 1)):
            # each ring slides under the one before it; a dark gap shows the bellows
            b.lathe([(r0 * .965, .010), (r0, d * .30), (r0 * 1.015, d * 1.06), (r0 * .96, d * 1.09), (r1 * .78, d * 1.02), (r1 * .70, d * 1.34)], segs=10, mats=[IR, IR, GN, DK, "rubber"], caps=(False, False), smooth=36)
            if i < 6:
                with b.at(R("Z", 90)):               # dorsal keel
                    v = [V((r0 * .95, -.016, d * .10)), V((r0 * .95, .016, d * .10)), V((r0 * 1.03, 0, d * 1.12)), V((r0 * 1.15, 0, d * .86)), V((r0 * 1.02, 0, d * .12))]
                    b.add(v, [[0, 1, 4], [1, 2, 3, 4], [2, 0, 4, 3]], GN, smooth=10)
    with b.bone("stinger"):
        p = line[7]
        with b.at(aim(p, STING, up=(0, -1, 0))):
            L = (STING - p).length
            # venom bulb with glowing windows, then the needle
            b.lathe([(.058, -.020), (.080, .020), (.090, .060), (.074, .104), (.050, .122), (.050, .146), (.034, .156)], segs=10, mats=[DK, IR, IR, GN, BR, BR], caps=(False, False), smooth=35)
            for i in range(3):
                with b.at(R("Z", 120 * i + 30) @ T(.0820, 0, .062) @ R("Y", 84)):
                    b.add([(-.024, 0, 0), (0, -.007, 0), (.024, 0, 0), (0, .007, 0), (0, 0, .008)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]], "glow_red", smooth=5)
            b.loft([[V((r * math.cos(a), r * math.sin(a), z)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)] for r, z in ((.036, .150), (.030, .215), (.017, L - .10), (.002, L))], mat=ST, caps=(False, False), smooth=12)
            for s in (1, -1):                        # barbs
                for z in (.255,):
                    b.loft([[V((s * .024, -.006, z)), V((s * .024, .006, z)), V((s * .016, 0, z + .034))], [V((s * .060, -.001, z - .030)), V((s * .060, .001, z - .030)), V((s * .058, 0, z - .026))]][::s], mat=ST, caps=(False, True), smooth=15)


# ------------------------------------------------------------------ gun, jets, antennae, mandibles
def gun(b):
    d = V((0, -.20, -.015)).normalized()
    with b.bone("gun"):
        for s in (-1, 1):                            # fork of the gimbal
            with b.at(T(s * .062, GUN.y, GUN.z + .010)):
                box4(b, [(-.030, .010, .034, .034), (.075, .010, .042, .042)], GN, caps=(True, True))
        rod(b, GUN + V((-.084, 0, 0)), GUN + V((.084, 0, 0)), .024, GN, n=8)
        with b.at(aim(GUN + V((0, .135, .010)), GUN + d * .3, up=(0, 0, 1))):
            # receiver, +Z = muzzle
            block(b, [(0, .034, .040, .034, .012), (.030, .048, .056, .050, .014), (.250, .048, .056, .050, .014), (.290, .036, .042, .038, .012)], IR, mats=[GN, IR, GN], caps=(True, True))
            for z in (.075, .125, .175):
                for s in (-1, 1):
                    with b.at(T(s * .048, 0, z) @ R("Y", 90 * s)):
                        box4(b, [(0, .014, .030, .030), (.006, .012, .028, .028)], DK, caps=(False, True))
            # drum magazine on the left side
            with b.at(T(-.050, -.006, .150) @ R("Y", -90)):
                b.lathe([(.075, 0), (.084, .010), (.084, .060), (.074, .070), (.030, .070), (.026, .084), (0, .086)], segs=12, mats=[GN, IR, GN, GN, BR, BR], caps=(False, False), smooth=30)
        b.hose([GUN + V((.045, .10, .03)), GUN + V((.10, .13, .07)), GUN + V((.085, .12, .150))], .018, segs=6, n=3)
    with b.bone("gun_recoil"), b.at(aim(GUN + d * .15, GUN + d * .6, up=(0, 0, 1))):
        b.lathe([(.026, 0), (.026, .05), (.040, .055), (.040, .245), (.030, .250), (.024, .255), (.024, .385), (.036, .392), (.042, .410), (.042, .452), (.030, .462), (.020, .462), (.016, .42), (0, .42)], segs=9,
                mats=[ST, GN, GN, GN, GN, GN, GN, BR, BR, GN, DK, DK, DK], caps=(False, False), smooth=32)
        for z in (.085, .125, .165, .205):           # jacket slots
            for i in range(5):
                with b.at(R("Z", 72 * i + (36 if z in (.125, .205) else 0)) @ T(.0385, 0, z) @ R("Y", 90)):
                    b.add([(-.013, -.007, .003), (.013, -.007, .003), (.013, .007, .003), (-.013, .007, .003)], [[0, 1, 2, 3]], "rubber")


def jet(b, side):
    with b.bone(f"jet_{side}"), b.at(aim(JET - JET_D * .04, JET + JET_D)):
        b.lathe([(.040, -.040), (.060, -.022), (.062, .030), (.054, .044), (.070, .125), (.076, .158), (.070, .158), (.046, .070)], segs=10, mats=[DK, IR, GN, ST, ST, GN, "rubber"], caps=(True, False), smooth=34)
        b.lathe([(.030, .074), (0, .084)], segs=8, mat="heat", caps=(False, False), smooth=60)


def antenna(b, side):
    with b.bone(f"antenna_{side}"):
        p = [V((.060, -.262, .215)), V((.078, -.305, .310)), V((.105, -.375, .385)), V((.150, -.500, .415)), V((.190, -.610, .385))]
        with b.at(aim(p[0], p[1])):
            b.lathe([(.024, -.02), (.024, .016), (.014, .028)], segs=7, mats=[GN, GN], caps=(False, True))
        b.tube(p[:3], [.011, .010, .009], segs=5, mat=GN)
        b.tube(p[2:], [.0085, .007, .005], segs=5, mat=ST)
        for q, r in ((p[1], .014), (p[2], .015)):
            with b.at(T(*q)):
                b.lathe([(0, -r), (r, 0), (0, r)], segs=6, mat=BR, caps=(False, False), smooth=70)
        with b.at(T(*p[4])):
            b.lathe([(0, -.011), (.010, 0), (0, .011)], segs=6, mat="glow_red", caps=(False, False), smooth=70)


def mandible(b):
    with b.bone("body"):
        pts = [V((.085, -.300, -.185)), V((.120, -.385, -.235)), V((.098, -.465, -.272)), V((.040, -.510, -.290))]
        rr = [.030, .030, .020, .002]
        rings = [[p + V((-r * .6, 0, r * .5)), p + V((r * .7, 0, r * .5)), p + V((r * .5, 0, -r * .8)), p + V((-r * .5, 0, -r * .8))] for p, r in zip(pts, rr)]
        b.loft(rings[::-1], mat=ST, mats=[ST, ST, GN], caps=(False, True), smooth=20)
        rod(b, (.055, -.315, -.200), (.125, -.300, -.185), .020, GN, n=7)


def leg(b, y, spread, reach):
    """Folded grab leg under the ball."""
    with b.bone("body"):
        a, c, d, e = V((.150, y, -.262)), V((.285 + spread, y + reach * .3, -.305)), V((.235 + spread, y + reach, -.475)), V((.205 + spread, y + reach * .7, -.565))
        rod(b, a, c, .024, DK, n=6, r2=.018)
        rod(b, c, d, .018, IR, n=6, r2=.012)
        with b.at(T(*c)):
            b.lathe([(0, -.030), (.030, 0), (0, .030)], segs=7, mat=BR, caps=(False, False), smooth=60)
        rod(b, d, e, .013, ST, n=5, r2=.001)


def drone(b):
    body(b)
    gun(b)
    tail(b)
    for s in sides(b):
        for k in "FB":
            wing(b, k, s)
        jet(b, s)
        antenna(b, s)
        mandible(b)
        for y, sp, re in ((-.060, .02, -.075), (.075, .03, .10)):
            leg(b, y, sp, re)


ASSETS = {"wasp_drone": Asset(build=drone, bones=BONES, budget=8000, size=(2.1, None, None), ao=.28)}