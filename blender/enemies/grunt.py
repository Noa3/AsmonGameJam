"""Steam lancer (ENM-GRUNT), 2.8 m: slender knight-machine on digitigrade legs (docs/concepts/grunt.png, variant C).

steam_lancer.glb has two skinned meshes on one rig: `body` and `shield` (hide the shield when it is lost and
drop steam_lancer_shield.glb instead). Bones carry the names of the player mechs: root, pelvis, spine_lower,
spine_upper, neck, head, shoulder / upper_arm / forearm / hand / thigh / shin / foot / toe .L .R, and
  hock.L .R          metatarsus between shin and foot, the extra joint of the digitigrade leg
  pile               spike of the pile bunker. Bone Y = thrust direction: move it by +PILE_STROKE to fire,
                     by -PILE_COCK to load. Rest pose = half way out
  socket_shield_L    shield mount: +Z of the shield model runs along the bone, its face looks along bone Z
steam_lancer_shield.glb: origin at the grip plate, face towards -Y, upright along +Z.
"""
import math

from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, wrap
from lowpoly import block, box4, limb, rod, sides, socket_matrix, stud, worn

IR, DK, GN, BR, ST, CU = "iron", "dark", "gun", "brass", "steel", "copper"
PILE_STROKE, PILE_COCK = .42, .24

# joints of the left side
HIP, KNEE, HOCK, FOOT = V((.225, .04, 1.47)), V((.325, -.29, 1.03)), V((.345, .235, .545)), V((.355, .02, .135))
SHO, ELB, WRI = V((.545, .01, 2.215)), V((.665, .075, 1.765)), V((.690, -.300, 1.520))
ELR, WRR = V((.690, .085, 1.765)), V((.735, -.335, 1.560))        # right arm, listed for the left side
TH, SH, HK = limb(HIP, KNEE), limb(KNEE, HOCK), limb(HOCK, FOOT)
FT = T(FOOT.x, FOOT.y, 0) @ R("Z", 7)
TOE = V((0, -.10, .075))
UA, FA = limb(SHO, ELB), limb(ELB, WRI)
UR, FR = limb(SHO, ELR), limb(ELR, WRR)
NK, HE = V((0, .0, 2.40)), V((0, -.01, 2.475))
BK = T(.060, .085, 0)                                              # bunker axis in the frame of the forearm
SHIELD_C = V((.845, -.385, 1.545))
SHIELD_M = T(*SHIELD_C) @ R("Z", 42) @ R("X", -4)


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .3)), None, fwd),
         "pelvis": (V((0, .03, 1.47)), V((0, .03, 1.62)), "root", fwd),
         "spine_lower": (V((0, .03, 1.62)), V((0, .02, 1.80)), "pelvis", fwd),
         "spine_upper": (V((0, .02, 1.80)), NK, "spine_lower", fwd),
         "neck": (NK, HE, "spine_upper", fwd),
         "head": (HE, V((0, 0, 2.80)), "neck", fwd)}

    def side(s, m, el, wr, fa):
        dr = (wr - el).normalized()
        rows = {"shoulder": (V((.28, .01, 2.24)), SHO, "spine_upper", fwd), "upper_arm": (SHO, el, "shoulder", fwd),
                "forearm": (el, wr, "upper_arm", up), "hand": (wr, wr + dr * .13, "forearm", up),
                "thigh": (HIP, KNEE, "pelvis", fwd), "shin": (KNEE, HOCK, "thigh", fwd), "hock": (HOCK, FOOT, "shin", fwd),
                "foot": (FOOT, FT @ TOE, "hock", up), "toe": (FT @ TOE, FT @ V((0, -.33, .03)), "foot", up)}
        for n, (h, t, p, r) in rows.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in rows else p, r)
    side("L", Matrix.Identity(4), ELB, WRI, FA)
    side("R", MIRROR, ELR, WRR, FR)
    p = MIRROR @ FR @ BK
    b["pile"] = (p @ V((0, 0, -.52)), p @ V((0, 0, -1.17)), "forearm.R", up)
    d = SHIELD_M.to_3x3()
    b["socket_shield_L"] = (SHIELD_C, SHIELD_C + d @ V((0, 0, .2)), "forearm.L", d @ V((0, -1, 0)))
    return b


BONES = bone_table()
SHIELD_AT = socket_matrix(BONES, "socket_shield_L")


# ------------------------------------------------------------------ helpers
def pl(b, P, us, vs, roll="", t=.010, rivets=(), r=.0062, mat=IR, flip=False, smooth=26, walls="LRTB", back=False, bevel=.0022, inlay=False, rmat=GN):
    """Sheet of real thickness with tight chamfers. P: net rows or a patch function.

    roll: sides whose rim is rolled over a wire, as on real armour, in the same metal. No coloured borders."""
    if isinstance(P, list):
        P = net(P)
    us = linspace(0, 1, us) if isinstance(us, int) else us
    vs = linspace(0, 1, vs) if isinstance(vs, int) else vs
    at = b.plate(P, us=us, vs=vs, t=t, trim=.009 if roll else 0, rise=.004, mat=mat, tmat=mat, sides=roll, flip=flip, back=back, back_mat=DK, bevel=bevel, smooth=smooth, walls=walls, inlay=inlay)
    for u, v in rivets:
        stud(b, at(u, v), r, rmat, 6)
    return at


def ram(b, p, q, r, split=.56, body=GN, rod_=ST, n=7):
    """Hydraulic ram with a brass gland between two brackets."""
    L = (V(q) - V(p)).length
    s = L * split
    with b.at(aim(p, q)):
        pc = b.lathe([(r, 0), (r, s - r), (r * 1.25, s - r), (r * 1.25, s), (r * .56, s), (r * .56, L)], segs=n, mats=[body, BR, BR, BR, rod_], caps=(True, False))
    return pc


def joint(b, m, r, w, n=10, mat=DK, ring=BR, inner=True):
    """Axle drum with a stepped brass face outside (+Z) and a plain one inside."""
    with b.at(m):
        h = w / 2
        b.lathe([(r, -h), (r, h * .84), (r * .80, h), (r * .48, h), (r * .42, h * .80)], segs=n, mats=[mat, GN, ring, DK], caps=(inner, True), smooth=32)
        stud(b, T(0, 0, h * .80), r * .24, GN, 6)


def bellows(b, r, z0, z1, k, n=12, ry=1.0, mat="rubber"):
    prof = []
    for i in range(k):
        a, c = lerp(z0, z1, i / k), lerp(z0, z1, (i + .5) / k)
        prof += [(r * .90, a), (r * 1.06, c)]
    with b.at(S(1, ry, 1)):
        b.lathe(prof + [(r * .90, z1)], segs=n, mat=mat, caps=(False, False), smooth=60)


def hose(b, pts, r, n=3, segs=6, mat="rubber", ends=BR):
    b.hose(pts, r, segs=segs, mat=mat, n=n)
    for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        d = (V(q) - V(p)).normalized()
        rod(b, V(p) - d * r * .5, V(p) + d * r * 1.8, r * 1.35, ends, n=6, caps=(False, True))


# ------------------------------------------------------------------ torso
CHEST = body_surf([(1.70, 1.70, .215, .205, .20), (1.84, 1.84, .305, .300, .255), (2.00, 2.00, .385, .365, .295), (2.15, 2.15, .415, .370, .315),
                   (2.27, 2.27, .400, .315, .305), (2.36, 2.36, .315, .225, .255), (2.43, 2.43, .190, .150, .180)], n=2.6)


def torso(b):
    C = CHEST
    with b.bone("spine_upper"):
        with b.hidden():
            b.loft([[C(a, z, -.035) for a in range(0, 360, 45)] for z in (1.72, 1.90, 2.12, 2.30, 2.40)], mat=DK)
        for s in sides(b):
            # breast plate, swept back from the keel
            pl(b, wrap(C, ((9, 7), (88, 84)), [(0, 2.330), (.45, 2.365), (1, 2.300)], [(0, 2.000), (.40, 1.985), (.72, 2.050), (1, 2.110)],
                       lambda u, v: .006 + .032 * math.sin(math.pi * min(1, v * 1.15)) * math.sin(math.pi * u) ** .6),
               [0, .22, .45, .72, 1], [0, .40, 1], rivets=[(.10, .10), (.90, .12), (.08, .88), (.90, .86)], r=.0075, t=.014, roll="B", smooth=42)
            # two rib lames
            pl(b, wrap(C, (11, 98), [(0, 2.020), (.5, 2.030), (1, 2.150)], [(0, 1.855), (.45, 1.850), (1, 1.955)], lambda u, v: lerp(-.016, .010, v)), [0, .33, .67, 1], [0, 1], rivets=[(.12, .45), (.88, .45)])
            pl(b, wrap(C, (13, 102), [(0, 1.885), (.5, 1.890), (1, 1.995)], [(0, 1.735), (.45, 1.725), (1, 1.820)], lambda u, v: lerp(-.016, .006, v)), [0, .33, .67, 1], [0, 1], rivets=[(.14, .45), (.86, .45)], mat=GN)
            # flank: side plate under the breast and back plates, with cooling slots
            pl(b, wrap(C, (80, 132), 2.285, [(0, 1.78), (1, 1.79)], -.016), 4, [0, .5, 1], mat=GN)
            for i in range(3):
                z = 2.05 - i * .055
                with b.at(aim(C(109, z, -.016), C(109, z, 1))):
                    box4(b, [(0, .007, .048, .048), (.0045, .0055, .045, .045)], "rubber", caps=(False, True))
            # back plate
            pl(b, wrap(C, (126, 170), [(0, 2.315), (1, 2.345)], [(0, 2.00), (.5, 1.93), (1, 1.89)], .006), [0, .5, 1], [0, .5, 1], rivets=[(.15, .12), (.15, .84), (.85, .84)], r=.0075)
            pl(b, wrap(C, (122, 172), [(0, 1.985), (1, 1.875)], [(0, 1.80), (1, 1.75)], -.002), 3, [0, 1], mat=GN)
            # shoulder root: collar, axle, two stays
            with b.at(T(.33, .01, 2.225) @ R("Y", 90)):
                b.lathe([(.125, -.03), (.125, .045), (.100, .060), (.078, .060), (.078, .16)], segs=10, mats=[GN, BR, BR, DK], caps=(False, False))
            ram(b, (.235, -.235, 2.245), (.47, -.07, 2.235), .019, n=6)
            # trapezius plate up to the gorget
            pl(b, [[(.125, .135, 2.435), (.145, .010, 2.440), (.118, -.120, 2.420)], [(.255, .150, 2.385), (.285, .010, 2.395), (.250, -.150, 2.370)], [(.365, .135, 2.325), (.390, .010, 2.340), (.360, -.150, 2.315)]],
               3, 3, flip=True)
        # keel plate that carries the core
        K = net([[(-.060, -.305, 2.325), (0, -.338, 2.335), (.060, -.305, 2.325)], [(-.105, -.400, 2.150), (0, -.455, 2.150), (.105, -.400, 2.150)],
                 [(-.085, -.385, 1.985), (0, -.450, 1.975), (.085, -.385, 1.985)], [(-.045, -.258, 1.760), (0, -.300, 1.725), (.045, -.258, 1.760)]])
        pl(b, K, 3, [0, .1667, .3333, .6667, .85, 1], t=.030, smooth=18, rivets=[(.5, .07), (.5, .90)], r=.0075)
        with b.at(T(0, -.462, 2.075) @ R("X", 92)):
            core_gem(b, .082, .130)
        # gorget
        G = body_surf([(0, 2.345, .245, .255, .225), (1, 2.420, .175, .190, .175), (2, 2.495, .160, .180, .165)], n=2.3)
        pl(b, wrap(G, (-128, 128), [(0, 1.45), (.25, 1.85), (.5, 1.25), (.75, 1.85), (1, 1.45)], [(0, .35), (.5, -.15), (1, .35)]), [0, .14, .28, .42, .58, .72, .86, 1], [0, .55, 1], smooth=34)
        boiler(b)
    with b.bone("spine_lower"):
        with b.at(T(0, .03, 0)):
            bellows(b, .155, 1.605, 1.765, 3, n=10, ry=.86)
        for s in sides(b):
            ram(b, (.140, -.055, 1.575), (.195, -.110, 1.80), .020, n=6)


def core_gem(b, w, h):
    """Small amber stone, set deep in a bolted bronze bezel, facing local +Z."""
    o = [(0, h / 2), (-w / 2, 0), (0, -h / 2), (w / 2, 0)]
    b.add([(x, y, -.014) for x, y in o] + [(x * .5, y * .5, .002) for x, y in o], [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], "crystal_amber", bevel=.0018, angle=10, smooth=5)

    def q(k, z):
        return [V((x * k, y * k, z)) for x, y in o]
    b.loft([q(1.52, -.030), q(1.52, .006), q(1.44, .010), q(1.12, .010), q(1.0, -.012)], mat=BR, caps=(False, False), smooth=12, bevel=.0016, angle=20)


def boiler(b):
    """Copper boiler on the back: bands, fire door, gauge, exhaust stack and a safety valve."""
    y0 = .445
    with b.at(T(0, y0, 0)):
        b.lathe([(.09, 1.735), (.150, 1.765), (.178, 1.815), (.190, 1.820), (.190, 1.858), (.178, 1.862), (.178, 2.165), (.190, 2.170), (.190, 2.208), (.178, 2.212), (.168, 2.270), (.110, 2.325), (.055, 2.340)], segs=12,
                mats=[DK, CU, BR, BR, BR, CU, BR, BR, BR, CU, CU, CU], smooth=35, caps=(True, True))
        for z in (1.839, 2.189):
            for i in range(4):
                stud(b, R("Z", 20 + 46 * i) @ T(.190, 0, z) @ R("Y", 90), .0095, BR, 5)
        # cast fire door: three thin slots show the fire, hinge left, latch right
        with b.at(T(0, .170, 2.005) @ R("X", -90) @ R("Z", 180)):
            b.lathe([(.100, -.03), (.100, .014), (.094, .020), (.080, .020), (.076, .013), (0, .013)], segs=14, mats=[GN, GN, GN, GN, DK], caps=(False, False), smooth=32)
            for i in range(3):
                with b.at(T(0, -.034 + i * .034, .013)):
                    w = .046 if i == 1 else .036
                    b.add([(-w, -.0055, .0008), (w, -.0055, .0008), (w, .0055, .0008), (-w, .0055, .0008)], [[0, 1, 2, 3]], "heat")
                    for y in (-.0095, .0095):
                        with b.at(T(0, y, 0)):
                            box4(b, [(0, w + .008, .0042, .0042), (.006, w + .006, .003, .003)], GN, caps=(False, True))
            for x in (-1, 1):
                with b.at(T(x * .100, 0, .006)):
                    box4(b, [(-.016, .020, .016 if x < 0 else .030, .016 if x < 0 else .030), (.017, .016, .012 if x < 0 else .026, .012 if x < 0 else .026)], DK, caps=(False, True))
    for s in sides(b):                           # saddle arms between chest and boiler
        for z in (2.19,):
            pts = [(.215, .215, z), (.215, .400, z), (.150, .440, z)]
            b.loft([[V((x - .012, y, zz - .022)), V((x + .014, y, zz - .022)), V((x + .014, y, zz + .022)), V((x - .012, y, zz + .022))] for x, y, zz in pts[::-1]], mat=GN, caps=(False, False), smooth=20)
    # exhaust stack, off centre
    line = [(.055, .445, 2.315), (.070, .450, 2.390), (.095, .500, 2.490), (.105, .530, 2.660)]
    b.tube(line, [.060, .056, .054, .052], segs=9, mat=CU, caps=(False, False))
    with b.at(aim(line[2], line[3])):
        b.lathe([(.056, .020), (.066, .024), (.066, .052), (.056, .056)], segs=9, mat=BR, caps=(False, False))
        L = (V(line[3]) - V(line[2])).length
        b.lathe([(.054, L - .05), (.072, L - .03), (.072, L + .012), (.054, L + .012), (.044, L - .05), (0, L - .06)], segs=9, mats=[BR, BR, BR, DK, "rubber"], caps=(False, False))
    with b.at(T(-.070, .445, 2.310)):            # safety valve
        b.lathe([(.032, 0), (.026, .050), (.042, .056), (.042, .078), (.014, .088), (.012, .125), (0, .130)], segs=7, mats=[BR, BR, BR, BR, ST, ST], caps=(False, False))
    with b.at(T(-.165, .520, 2.075) @ R("Z", 62) @ R("X", -90)):        # pressure gauge
        b.lathe([(.040, -.02), (.040, .016), (.031, .020), (.029, .012), (0, .012)], segs=8, mats=[BR, BR, BR, "glass"], caps=(False, False))
    # steam pipes to chest and shoulders
    for s in sides(b):
        b.tube(bezier([(.150, .505, 1.800), (.270, .470, 1.770), CHEST(132, 1.85, .150), CHEST(132, 1.86, -.02)], 2), .018, segs=6, mat=BR, caps=(False, False))
    b.tube(bezier([(.130, .530, 2.245), (.270, .500, 2.310), CHEST(140, 2.27, .140), CHEST(140, 2.25, -.02)], 2), .020, segs=6, mat=CU, caps=(False, False))


# ------------------------------------------------------------------ head
def head(b):
    with b.bone("neck"):
        with b.at(T(0, .005, 0)):
            bellows(b, .088, 2.385, 2.500, 2, n=8)
    H = body_surf([(0, 2.455, .080, .105, .095), (1, 2.515, .118, .150, .128), (2, 2.590, .130, .168, .148), (3, 2.660, .116, .138, .140, 0, .006), (4, 2.735, .076, .082, .100, 0, .026),
                   (5, 2.795, .034, .034, .050, 0, .050), (5.6, 2.830, .006, .006, .010, 0, .068)], n=2.15)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.020) for a in range(0, 360, 36)] for s in (.05, 1, 2, 3, 4)], mat=DK)
        # tall skull in two halves, drawn to a point that leans back
        for s in sides(b):
            pl(b, wrap(H, ((2, 4), (180, 178)), 5.55, [(0, 2.52), (.22, 2.36), (.36, 2.10), (.44, .95), (.75, .42), (1, .30)], .004), [0, .22, .36, .44, .70, 1], [0, .22, .45, .72, 1], walls="B", smooth=38,
               rivets=[(.50, .90), (.80, .92)], r=.0055)
        # comb over the crown
        line = [H(0, s, .004) for s in (2.55, 3.1, 3.8, 4.6)] + [V((0, .068, 2.838))] + [H(180, s, .004) for s in (4.6, 3.6, 2.6, 1.4)]
        hh = [.006, .016, .022, .020, .016, .020, .020, .016, .004]
        rings = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            n = V((1, 0, 0)).cross(t)
            n = n if n.dot(p - V((0, .01, 2.56))) > 0 else -n
            rings.append([p - n * .008 - V((.011, 0, 0)), p - n * .008 + V((.011, 0, 0)), p + n * hh[i]])
        b.loft(rings[::-1], mat=GN, smooth=20)
        # eyes in the dark gap below the brow
        for s in sides(b):
            pl(b, wrap(H, (0, 74), 2.60, 1.72, -.012), 4, [0, 1], mat="rubber", walls="", bevel=0)
            # narrow sights: hot filament behind a slit, not a lamp
            pl(b, wrap(H, (12, 47), [(0, 2.08), (1, 2.30)], [(0, 2.00), (1, 2.19)], .001), 3, [0, 1], mat="glow_red", walls="", bevel=0)
            # brow
            pl(b, wrap(H, (0, 84), [(0, 3.05), (1, 2.80)], [(0, 2.20), (.15, 2.28), (1, 2.58)], lambda u, v: .016 + .016 * v + .016 * max(0, 1 - u * 4)), [0, .15, .55, 1], [0, 1], smooth=24)
            # hinge of the visor
            with b.at(T(.112, .020, 2.575) @ R("Y", 90)):
                b.lathe([(.030, 0), (.030, .021), (.024, .026)], segs=8, mat=GN, caps=(False, True), smooth=32)
            # cheek plate that closes over the jaw
            pl(b, wrap(H, ((44, 38), (112, 92)), [(0, 1.84), (.5, 2.05), (1, 2.15)], [(0, .25), (.5, .30), (1, .75)], .016), 3, [0, .5, 1], rivets=[(.80, .76)], r=.0055)
        # beak visor
        v0 = [[(-.098, -.108, 2.575), (-.050, -.172, 2.560), (0, -.205, 2.552), (.050, -.172, 2.560), (.098, -.108, 2.575)],
              [(-.096, -.112, 2.520), (-.052, -.196, 2.502), (0, -.262, 2.488), (.052, -.196, 2.502), (.096, -.112, 2.520)],
              [(-.068, -.092, 2.440), (-.038, -.150, 2.424), (0, -.190, 2.408), (.038, -.150, 2.424), (.068, -.092, 2.440)]]
        pl(b, v0, [0, .25, .5, .75, 1], [0, .5, 1], smooth=16)
        for s in sides(b):
            for i in range(3):
                p = V((.030 + .020 * i, -.222 + .030 * i, 2.487 + .005 * i))
                with b.at(aim(p, p + V((.80, -.62, -.10)))):
                    box4(b, [(-.01, .0040, .020, .020), (.0015, .0040, .018, .018)], "rubber", caps=(False, True))


# ------------------------------------------------------------------ hips
def hips(b):
    P = body_surf([(1.34, 1.34, .070, .120, .120), (1.44, 1.44, .150, .160, .160), (1.54, 1.54, .200, .175, .180), (1.62, 1.62, .195, .165, .170)], n=2.7)
    with b.bone("pelvis"), b.at(T(0, .03, 0)):
        b.loft([[P(a, z, -.012) for a in range(0, 360, 30)] for z in (1.345, 1.44, 1.54, 1.615)], mat=DK)
        pl(b, wrap(P, (28, 332), 1.625, 1.545, .020), 9, [0, 1], rivets=[(.10, .5), (.30, .5), (.70, .5), (.90, .5)])
        # buckle and pointed cod plate
        pl(b, [[(-.095, -.180, 1.640), (0, -.215, 1.632), (.095, -.180, 1.640)], [(-.120, -.195, 1.560), (0, -.235, 1.555), (.120, -.195, 1.560)], [(-.060, -.190, 1.490), (0, -.225, 1.450), (.060, -.190, 1.490)]], 3, 3, t=.026, smooth=18,
           rivets=[(.16, .2), (.84, .2)], r=.0075)
        pl(b, [[(-.055, -.195, 1.475), (0, -.222, 1.450), (.055, -.195, 1.475)], [(-.088, -.215, 1.330), (0, -.250, 1.320), (.088, -.215, 1.330)], [(-.030, -.205, 1.190), (0, -.228, 1.130), (.030, -.205, 1.190)]], 3, 3, t=.020, smooth=18,
           inlay=True, back=True)
        pl(b, [[(.105, .190, 1.560), (0, .205, 1.560), (-.105, .190, 1.560)], [(.130, .225, 1.400), (0, .255, 1.395), (-.130, .225, 1.400)], [(.070, .235, 1.270), (0, .262, 1.220), (-.070, .235, 1.270)]], 3, 3, t=.020, smooth=18,
           rivets=[(.14, .2), (.86, .2)], r=.0075, back=True)
        for s in sides(b):
            with b.at(T(.10, HIP.y - .03, HIP.z) @ R("Y", 90)):
                b.lathe([(.105, 0), (.105, .045), (.085, .055)], segs=12, mats=[GN, BR], caps=(False, True))


# ------------------------------------------------------------------ legs
def leg(b, side):
    TL, SL, HL = (KNEE - HIP).length, (HOCK - KNEE).length, (FOOT - HOCK).length
    X = R("Y", 90)
    with b.bone(f"thigh.{side}"), b.at(TH):
        joint(b, T(.012, 0, 0) @ X, .108, .150, n=9)
        box4(b, [(-TL + .01, .046, .050, .050), (-.34, .060, .070, .066), (-.06, .054, .062, .062)], DK, caps=(False, False))
        Q = body_surf([(-.50, -.50, .082, .098, .092), (-.34, -.34, .100, .128, .112), (-.16, -.16, .118, .150, .132), (.02, .02, .108, .128, .122)], n=2.7)
        pl(b, wrap(Q, (-84, 78), [(0, -.085), (.5, -.010), (1, -.055)], [(0, -.40), (.52, -.475), (1, -.42)], lambda u, v: .004 + .018 * max(0, 1 - abs(u - .52) * 3)), [0, .25, .52, .78, 1], [0, .5, 1],
           rivets=[(.10, .86), (.90, .86)], r=.0075, smooth=20)
        pl(b, wrap(Q, (88, 262), -.10, [(0, -.40), (.5, -.35), (1, -.40)], -.006), [0, .33, .67, 1], [0, 1], mat=GN)
        # hip tasset
        D = body_surf([(-.26, -.26, .175, .200, .170), (.02, .02, .155, .175, .160), (.13, .13, .120, .135, .130)], n=2.5)
        pl(b, wrap(D, (10, 132), [(0, .11), (.5, .13), (1, .11)], [(0, -.185), (.45, -.280), (1, -.160)]), [0, .22, .45, .72, 1], [0, .5, 1], t=.020, rivets=[(.12, .14), (.88, .14), (.45, .82)], r=.0075, smooth=24, back=True)
        rod(b, (.04, 0, .075), (.150, 0, .075), .030, GN, n=8, caps=(False, False))
        for x in (-1, 1):                        # knee fork
            with b.at(T(x * .062, 0, -TL + .045)):
                box4(b, [(-.085, .012, .040, .040), (.10, .012, .058, .058)], GN, caps=(True, False))
        ram(b, (.0, .095, -.30), (.0, .100, -TL - .070), .026, n=6)
    with b.bone(f"shin.{side}"), b.at(SH):
        joint(b, X, .086, .216, n=9)
        box4(b, [(-SL + .03, .033, .036, .040), (-.40, .042, .047, .051), (-.05, .047, .051, .060)], DK, caps=(False, False))
        # pointed knee cop
        pl(b, [[(-.088, -.010, .085), (-.060, -.098, .120), (0, -.135, .165), (.060, -.098, .120), (.088, -.010, .085)], [(-.098, -.030, .0), (-.070, -.125, .0), (0, -.178, .0), (.070, -.125, .0), (.098, -.030, .0)],
               [(-.076, -.020, -.090), (-.050, -.108, -.110), (0, -.142, -.145), (.050, -.108, -.110), (.076, -.020, -.090)]], 5, 3, t=.020, smooth=18, rivets=[(.10, .5), (.90, .5)], r=.0075)
        N = body_surf([(-.62, -.62, .058, .066, .062), (-.46, -.46, .068, .080, .076), (-.26, -.26, .084, .098, .104), (-.10, -.10, .080, .090, .100)], n=2.7)
        pl(b, wrap(N, (-98, 98), [(0, -.145), (.5, -.120), (1, -.145)], [(0, -.52), (.5, -.60), (1, -.52)], lambda u, v: .005 + .020 * max(0, 1 - abs(u - .5) * 3)), [0, .22, .5, .78, 1], [0, .5, 1],
           rivets=[(.10, .12), (.90, .12), (.12, .85), (.88, .85)], smooth=18)
        # calf shell and the long tendon ram to the hock
        pl(b, wrap(N, (112, 248), [(0, -.10), (.5, -.06), (1, -.10)], [(0, -.34), (.5, -.40), (1, -.34)], .012), 3, [0, .5, 1], rivets=[(.5, .82)])
        for x in (-1, 1):
            with b.at(T(x * .050, 0, -SL + .04)):
                box4(b, [(-.065, .010, .032, .032), (.10, .010, .044, .044)], GN, caps=(True, False))
        ram(b, (.0, .098, -.36), (.0, .108, -SL - .055), .023, n=7)
        hose(b, [(.066, .060, -.14), (.108, .100, -.30), (.070, .070, -.50)], .012, n=2, segs=4)
    with b.bone(f"hock.{side}"), b.at(HK):
        joint(b, X, .068, .146, n=9)
        # heel spur behind the joint takes the tendon
        box4(b, [(-.012, .020, -.030, .118), (.040, .016, -.025, .095)], GN)
        for x in (-1, 1):                        # twin metatarsus rods
            rod(b, (x * .030, 0, -.02), (x * .030, 0, -HL + .02), .021, DK, n=6, caps=(False, False))
        M_ = body_surf([(-.34, -.34, .066, .074, .060), (-.18, -.18, .062, .066, .060), (-.05, -.05, .066, .072, .070)], n=2.6)
        pl(b, wrap(M_, (-104, 104), [(0, -.070), (.5, -.035), (1, -.070)], [(0, -.315), (.5, -.365), (1, -.315)], lambda u, v: .004 + .016 * max(0, 1 - abs(u - .5) * 3)), [0, .24, .5, .76, 1], [0, .5, 1], smooth=18)
        ram(b, (.0, .064, -.10), (.0, .060, -HL + .01), .018, n=6)
    with b.at(FT):
        foot(b, side)


def toe(b, yaw, L, w, x=0.0, y=0.0, h=.085):
    """Two-link toe with a knuckle plate and a steel claw, pointing to -Y of its frame."""
    with b.at(T(x, y, 0) @ R("Z", yaw)):
        secs = [(.0, w, h, .018), (-.45 * L, w * 1.02, h * .82, .012), (-L, w * .70, h * .58, .010)]
        b.loft([[V((-ww, yy, z)), V((ww, yy, z)), V((ww, yy, hh * .7)), V((ww * .5, yy, hh)), V((-ww * .5, yy, hh)), V((-ww, yy, hh * .7))] for yy, ww, hh, z in secs], mat=IR, mats=[GN, IR], caps=(False, True), smooth=22)
        pc = b.loft([[V((-ww, yy, z0)), V((ww, yy, z0)), V((0, yy, z1))] for yy, ww, z0, z1 in ((-.90 * L, w * .58, .012, h * .62), (-L - .045, w * .40, .010, h * .44), (-L - .115, .002, .000, .004))], mat=ST, caps=(False, False), smooth=25)
        if L > .1:
            rod(b, (-w * 1.10, -.45 * L, h * .48), (w * 1.10, -.45 * L, h * .48), h * .28, GN, n=5)


def foot(b, side):
    with b.bone(f"foot.{side}"):
        joint(b, T(0, 0, FOOT.z) @ R("Y", 90), .070, .150, n=9)
        block(b, [(.012, .070, .085, .070, .022), (.060, .082, .100, .080, .026), (.150, .050, .055, .050, .018)], DK, mats=[GN, DK], caps=(True, False), bright=(0,))
        pl(b, [[(-.060, -.035, .185), (0, -.060, .200), (.060, -.035, .185)], [(-.092, -.105, .112), (0, -.130, .122), (.092, -.105, .112)]], 3, 2, smooth=20)
        with b.at(T(0, .060, 0) @ R("Z", 180)):  # rear spur
            toe(b, 0, .085, .030, h=.080)
    with b.bone(f"toe.{side}"):
        for x, a, L in ((-.058, 17, .150), (0, 0, .185), (.058, -17, .150)):
            toe(b, a * -1, L, .034, x, -.085, h=.088)


# ------------------------------------------------------------------ arms
def pauldron(b):
    """Three pointed lames that fan out over the shoulder."""
    x, y, z = SHO
    D = body_surf([(0, z + .195, .020, .020, .020, x - .03, y), (.35, z + .165, .105, .125, .125, x - .02, y), (.7, z + .090, .160, .175, .175, x - .01, y), (1, z - .010, .178, .188, .188, x, y), (1.4, z - .130, .172, .176, .176, x + .005, y),
                   (1.8, z - .240, .150, .150, .150, x + .01, y)], n=2.3)
    pl(b, wrap(D, (-34, 214), .10, [(0, .84), (.5, 1.16), (1, .84)]), [0, .16, .33, .5, .67, .84, 1], [0, .42, 1], t=.020, rivets=[(.10, .80), (.37, .80), (.63, .80), (.90, .80)], r=.0075, smooth=30, back=True)
    for s0, s1, o, a in ((.90, 1.34, -.020, 6), (1.22, 1.66, -.036, 12)):
        pl(b, wrap(D, (-20 + a, 200 - a), s0, [(0, s1 - .12), (.5, s1 + .10), (1, s1 - .12)], lambda u, v, o=o: o + .018 * v), [0, .25, .5, .75, 1], [0, 1], walls="LRB", rivets=[(.12, .6), (.88, .6)], smooth=30, back=True)


def upper_arm(b, m, L):
    with b.at(m):
        joint(b, R("Y", 90), .088, .150, n=9)
        box4(b, [(-L + .03, .038, .042, .042), (-.07, .046, .050, .050)], DK, caps=(False, False))
        U = body_surf([(-.36, -.36, .066, .074, .072), (-.22, -.22, .080, .088, .086), (-.10, -.10, .074, .082, .082)], n=2.6)
        pl(b, wrap(U, (-30, 190), -.13, [(0, -.31), (.5, -.37), (1, -.31)], .002), [0, .33, .67, 1], [0, 1], rivets=[(.12, .5), (.88, .5)])
        for x in (-1, 1):
            with b.at(T(x * .052, 0, -L + .035)):
                box4(b, [(-.065, .010, .032, .032), (.08, .010, .044, .044)], GN, caps=(True, False))


def fist(b, k=1.0):
    """Closed fist around a bar along local X... fingers curl over the top (-Y) of the frame."""
    with b.at(S(k)):
        block(b, [(-.095, .046, .030, .026, .012), (-.030, .040, .032, .030, .012), (.02, .030, .030, .030, .010)], GN, caps=(True, False), edges=False)
        for i in range(4):
            x, w = -.0375 + i * .025, .0110
            pts = [(-.034, -.070), (-.038, -.118), (.006, -.136), (.030, -.090)]
            inn = [(-.014, -.072), (-.014, -.102), (.002, -.110), (.012, -.090)]
            rings = [[V((x + w, oy, oz)), V((x - w, oy, oz)), V((x - w, iy, iz)), V((x + w, iy, iz))] for (oy, oz), (iy, iz) in zip(pts, inn)]
            worn(b.loft(rings, mat=DK, caps=(False, True), smooth=20), (0, 4))
        with b.at(T(-.050, -.012, -.070) @ R("Y", 20)):
            box4(b, [(-.050, .010, .012, .012), (.020, .013, .015, .015)], DK, caps=(True, False))


def forearm(b, L, outer=True):
    joint(b, R("Y", 90), .070, .150, n=9)
    box4(b, [(-L + .01, .031, .033, .033), (-.03, .040, .042, .042)], DK, caps=(False, False))
    F = body_surf([(-L + .02, -L + .02, .060, .062, .062), (-L * .55, -L * .55, .078, .082, .082), (-.06, -.06, .076, .084, .088)], n=2.7)
    # elbow cop with a spike, behind the joint
    pl(b, [[(.066, .010, .090), (0, .070, .125), (-.066, .010, .090)], [(.080, .062, .020), (0, .118, .030), (-.080, .062, .020)], [(.062, .078, -.070), (0, .108, -.095), (-.062, .078, -.070)]], 3, 3, smooth=18)
    with b.at(aim((0, .098, .030), (0, .30, .075))):
        b.lathe([(.022, 0), (.016, .05), (0, .125)], segs=5, mat=ST, caps=(False, False), smooth=20)
    # vambrace: top shell and lower shell
    pl(b, wrap(F, (-78, 100), [(0, -.085), (.5, -.060), (1, -.085)], [(0, -L + .065), (.5, -L + .020), (1, -L + .065)], lambda u, v: .004 + .012 * max(0, 1 - abs(u - .5) * 3)), [0, .25, .5, .75, 1], [0, .5, 1],
       rivets=[(.12, .14), (.88, .14)], smooth=20)
    pl(b, wrap(F, (106, 276), -.10, -L + .06, -.004), 4, [0, 1], mat=GN)
    return F


def arm_left(b):
    UL, FL = (ELB - SHO).length, (WRI - ELB).length
    with b.bone("shoulder.L"):
        pauldron(b)
    with b.bone("upper_arm.L"):
        upper_arm(b, UA, UL)
    with b.bone("forearm.L"):
        with b.at(FA):
            forearm(b, FL)
            # arm of the shield mount
            for z in (-.15, -.31):
                with b.at(T(0, 0, z)):
                    block(b, [(-.014, .094, .094, .090, .026), (.014, .094, .094, .090, .026)], GN, caps=(True, True), edges=False)
        a = FA @ V((.08, 0, -.23))
        c = SHIELD_M @ V((0, .035, 0))
        rod(b, a, c, .034, GN, n=8)
    with b.bone("hand.L"), b.at(FA, T(0, 0, -FL)):
        fist(b)


def arm_right(b):
    """Right arm, written for the left side and mirrored by the caller."""
    UL, FL = (ELR - SHO).length, (WRR - ELR).length
    with b.bone("shoulder.R"):
        pauldron(b)
    with b.bone("upper_arm.R"):
        upper_arm(b, UR, UL)
    with b.bone("forearm.R"), b.at(FR):
        forearm(b, FL)
        bunker(b)
    with b.bone("hand.R"), b.at(FR, T(0, 0, -FL)):
        fist(b)
    with b.bone("pile"), b.at(FR, BK):
        pile(b)


def bunker(b):
    """Breech, steam cylinder, two recoil rams and the muzzle clamp; axis = local -Z of BK."""
    with b.at(BK):
        # breech behind the elbow, cylinder, muzzle block
        b.lathe([(.040, .285), (.078, .255), (.090, .232), (.090, .118), (.080, .112), (.080, -.122), (.092, -.126), (.092, -.160), (.080, -.166), (.080, -.398), (.100, -.404), (.103, -.500), (.088, -.522), (.056, -.522), (.050, -.44)][::-1],
                segs=9, smooth=32, caps=(False, True), mats=[DK, GN, GN, GN, GN, GN, GN, BR, BR, BR, IR, GN, IR, BR])
        for i in range(5):                       # bolts of the breech ring
            stud(b, R("Z", 20 + 72 * i) @ T(.092, 0, .176) @ R("Y", 90), .010, BR, 5)
        # valve wheel on the breech
        with b.at(T(0, 0, .285)):
            b.lathe([(.012, 0), (.012, .035), (0, .038)], segs=6, mat=ST, caps=(False, False))
            b.lathe([(.040, .020), (.050, .026), (.040, .032), (.034, .026), (.040, .020)], segs=8, mat=BR, caps=(False, False), smooth=60)
            for a in (0, 60, 120):
                with b.at(R("Z", a) @ T(0, 0, .026)):
                    box4(b, [(-.004, .040, .005, .005), (.004, .040, .005, .005)], BR, caps=(False, True))
        # recoil rams on both sides, guide rail below
        for a in (-18, 198):
            p = V((.118 * math.cos(math.radians(a)), .118 * math.sin(math.radians(a)), 0))
            ram(b, p + V((0, 0, -.02)), p + V((0, 0, -.445)), .020, split=.60, n=6)
            for z in (-.03, -.45):
                with b.at(T(p.x * .93, p.y * .93, z) @ R("Z", a)):
                    box4(b, [(-.014, .026, .022, .022), (.014, .026, .022, .022)], GN)
        with b.at(T(0, .100, -.13)):
            box4(b, [(-.30, .020, .020, .012), (.20, .020, .020, .012)], DK)
            for i in range(3):
                with b.at(T(0, .010, -.25 + i * .18)):
                    box4(b, [(-.012, .030, .018, .014), (.012, .030, .018, .014)], BR)
        # glowing vents around the muzzle
        for i in range(4):
            with b.at(R("Z", 45 + 90 * i) @ T(.101, 0, -.465) @ R("Y", 90)):
                box4(b, [(0, .012, .030, .030), (.0065, .012, .030, .030)], "heat", caps=(False, True))
        # handle below the muzzle that the fist holds
    rod(b, (-.055, .0, -FR_GRIP), (.055, .0, -FR_GRIP), .013, DK, n=6)
    for x in (-.060, .060):
        b.tube([(x, .0, -FR_GRIP), (x * .9 + .01, .055, -FR_GRIP + .01)], .012, segs=5, mat=GN)


FR_GRIP = (WRR - ELR).length + .097


def pile(b):
    """Hardened steel stake: turned shaft with two wiper grooves, ground to a four-sided point."""
    b.lathe([(.037, -.44), (.037, -.650), (.033, -.656), (.033, -.672), (.037, -.678), (.037, -.960)][::-1], segs=12, mat=ST, caps=(False, False), smooth=40)
    n = 12

    def sec(z, r, k):
        """k 0 round, 1 square."""
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            sq = .78 / max(abs(math.cos(a)), abs(math.sin(a)))
            out.append(V((r * math.cos(a) * lerp(1, sq, k), r * math.sin(a) * lerp(1, sq, k), z)))
        return out
    b.loft([sec(z, r, k) for z, r, k in ((-.960, .037, 0), (-.985, .036, .6), (-1.14, .021, 1), (-1.235, .002, 1))][::-1], mat=ST, caps=(True, False), smooth=18)


# ------------------------------------------------------------------ shield
def shield(b):
    """Round shield, r = .5 m, face towards -Y: six overlapping iron leaves on a dished back plate, bound rim, bronze boss."""
    RR, n = .50, 22
    dish = .060

    def face(r, a, off=0.0):
        return V((r * math.cos(a), r * math.sin(a), .030 + dish * (1 - (r / RR) ** 2) + off))
    with b.at(R("X", 90)):                       # +Z outwards, +Y up
        b.lathe([(RR - .020, .014), (RR + .002, .016), (RR + .004, .042), (RR - .018, .046), (RR - .020, .036)], segs=n, mat=BR, caps=(False, False), smooth=40)
        back = [[V((r * math.cos(-2 * math.pi * k / n), r * math.sin(-2 * math.pi * k / n), .016 + dish * .9 * (1 - (r / RR) ** 2))) for k in range(n)] for r in (RR - .010, .30, .10)]
        b.loft(back, mat=GN, caps=(False, True), smooth=50)
        for i in range(6):                       # leaves: each one lies on the next
            def P(u, v, i=i):
                a = math.radians(90 - 60 * i - lerp(-31.5, 29.5, u))
                return face(lerp(RR - .020, .150, v), a, .003 + .0075 * (1 - u))
            pl(b, P, [0, .25, .5, .75, 1], [0, .5, 1], walls="L", t=.009, smooth=40, bevel=.0018, rivets=[(.055, .09), (.055, .60)], r=.0075)
        # boss: spun bronze dome on a riveted flange, short spike
        b.lathe([(.170, .084), (.170, .097), (.122, .104), (.112, .124), (.084, .160), (.044, .180), (.022, .184), (.014, .222), (0, .258)], segs=14,
                mats=[GN, GN, GN, BR, BR, BR, GN, ST], caps=(False, False), smooth=40)
        for i in range(6):
            stud(b, R("Z", 30 + 60 * i) @ T(.146, 0, .102), .0085, GN, 6)
        for a in (45, 135, 225, 315):            # four forged clips hold the rim
            with b.at(R("Z", a) @ T(RR - .010, 0, .029)):
                box4(b, [(-.021, .020, .026, .026), (.021, .018, .024, .024)], GN)
    with b.at(R("X", -90)):                      # mount plate on the inside
        b.lathe([(.090, -.072), (.090, -.030), (.084, -.026), (.050, -.022), (.050, .040)], segs=8, mats=[GN, GN, GN, DK], caps=(False, True), smooth=32)
    for x in (-1, 1):                            # two straps of the grip
        b.tube([(x * .20, -.060, .0), (x * .16, .010, .0), (x * .05, .016, .0)], .012, segs=5, mat=GN, caps=(False, False))


def body(b):
    torso(b)
    head(b)
    hips(b)
    arm_left(b)
    with b.mirrored():
        arm_right(b)
    for s in sides(b):
        leg(b, s)


def worn_shield(b):
    with b.bone("socket_shield_L"), b.at(SHIELD_AT):
        shield(b)


ASSETS = {
    "steam_lancer": Asset(parts={"body": body, "shield": worn_shield}, bones=BONES, budget=12000, size=(None, None, 2.8), tol=.04, ao=.40),
    "steam_lancer_shield": Asset(build=shield, budget=1200, ao=.25),
}