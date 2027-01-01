"""Hammer captain (ENM-HAMMER), the 4 m mech at the river in art/concept/gameplay-combat.png.

Heavy hunched body, barrel chest with a furnace behind bars, boiler and exhaust stubs on the back,
high shoulder yokes beside a small domed head, boxy pauldrons, bell-shaped shins.

Bones carry the names of the player mechs: root, pelvis, spine_lower, spine_upper, neck, head,
shoulder / upper_arm / forearm / hand / thigh / shin / foot / toe .L .R, and
  socket_weapon_R   grip of the right hand: bone Y = direction of the hammer head (+Z of the model)
hammer_captain_hammer.glb: origin at the right-hand grip, head along +Z, striking faces +-Y.
The left hand belongs at z = HAMMER_LEFT_GRIP on the shaft (two-handed carry as in the picture).
"""
import math

from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, body_surf, lerp, linspace, net, wrap
from aegis.mech import pipe
from lowpoly import RUNE, along, block, limb, rune, sides, socket_matrix, strip, worn

LEAN = 22
WB = T(0, .02, 1.90) @ R("X", 8) @ T(0, 0, -1.90)
CH = T(0, 0, 2.08) @ R("X", LEAN) @ T(0, 0, -2.08)
NK, HE = CH @ V((0, -.20, 3.04)), CH @ V((0, -.27, 3.15))
HD = T(*HE) @ R("X", 4)
SJ = V((1.04, .02, 2.98))
SW = CH @ SJ
UL, FL = .60, .58
UA = T(*SW) @ R("Y", -30)
FA = UA @ T(0, 0, -UL) @ R("X", -24)
HIP, KNEE, ANK = V((.40, .02, 1.70)), V((.62, -.10, 1.06)), V((.74, .06, .40))
TH, SH = limb(HIP, KNEE), limb(KNEE, ANK)
FT = T(ANK.x, ANK.y, 0) @ R("Z", 11)
TOE = -.62
HK = 1.80                                   # hand size relative to the library hand
GRIP = V((0, 0, -FL - .205 * HK))
HAMMER_LEFT_GRIP = 1.15


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .4)), None, fwd),
        "pelvis": (V((0, .02, 1.74)), V((0, .02, 1.92)), "root", fwd),
        "spine_lower": (V((0, .02, 1.92)), V((0, 0, 2.16)), "pelvis", fwd),
        "spine_upper": (V((0, 0, 2.16)), NK, "spine_lower", fwd),
        "neck": (NK, HE, "spine_upper", fwd),
        "head": (HE, HD @ V((0, 0, .50)), "neck", fwd)}
    left = {
        "shoulder": (CH @ V((.50, .02, 2.98)), SW, "spine_upper", fwd),
        "upper_arm": (SW, UA @ V((0, 0, -UL)), "shoulder", fwd),
        "forearm": (UA @ V((0, 0, -UL)), FA @ V((0, 0, -FL)), "upper_arm", fwd),
        "hand": (FA @ V((0, 0, -FL)), FA @ V((0, 0, -FL - .45)), "forearm", fwd),
        "thigh": (HIP, KNEE, "pelvis", fwd),
        "shin": (KNEE, ANK, "thigh", fwd),
        "foot": (ANK, FT @ V((0, TOE * .54, .10)), "shin", up),
        "toe": (FT @ V((0, TOE * .54, .10)), FT @ V((0, TOE, .06)), "foot", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    g, d = MIRROR @ FA @ GRIP, (MIRROR @ FA).to_3x3()
    b["socket_weapon_R"] = (g, g + d @ V((0, -.4, 0)), "hand.R", up)
    return b


BONES = bone_table()
M_WEAPON = socket_matrix(BONES, "socket_weapon_R")


# ------------------------------------------------------------------ helpers
def pl(b, P, us, vs, flip=False, rivets=(), t=.045, trim=.034, bevel=.008, mat="iron", tmat="gold", sides="LRTB", rise=.010, r=.018, smooth=26, fine=False, back=False, **k):
    """Heavy armour plate; lists of points become a net.

    fine: real chamfers, for the plates that make the silhouette. The others keep square rims with the
    worn-edge flag, which costs a third. back: close the back side where one can look behind the plate.
    """
    if isinstance(P, list):
        P = net(P)
    at = b.plate(P, us=us, vs=vs, t=t, trim=trim, rise=rise, bevel=bevel if fine else 0, mat=mat, tmat=tmat, sides=sides, flip=flip, smooth=smooth, back=back, **k)
    if not fine and not trim:      # bordered plates: the library shades the rim as a rolled bead
        pc = b.pieces[-1]
        g = b.mats.index(mat)
        pc["edge"] = [int(m == g and not u) for m, u in zip(pc["mats"], pc["has_uv"])]
    for u, v in rivets:
        b.rivet(at(u, v), r, "brass", 5)
    return at


def chest_surf():
    return body_surf([(2.04, 2.04, .46, .36, .38), (2.25, 2.25, .60, .54, .46), (2.50, 2.50, .72, .70, .52), (2.75, 2.75, .76, .72, .54), (3.00, 3.00, .74, .60, .54),
                      (3.14, 3.14, .58, .42, .46)], n=2.9)


def front(x, z, off=0.0):
    """Plane of the furnace door in the chest frame."""
    return V((x, -.835 - (3.0 - z) * .16 - off, z))


def joint(b, m, r, w, bolts=5, segs=12):
    """Axle disc on both ends, local Z = axle. Cheaper than geo.hub."""
    with b.at(m):
        for q in (0, 180):
            with b.at(R("X", q)):
                h = w / 2
                pc = b.lathe([(r, 0), (r, h * .90), (r * .88, h), (r * .74, h), (r * .70, h * .88), (r * .34, h * .88), (r * .26, h * 1.02)], segs=segs, caps=(False, True),
                             mats=["dark", "gold", "gold", "gun", "gun", "brass"], smooth=30)
                worn(pc, range(segs, segs * 2))
                for k in range(bolts):
                    b.rivet(R("Z", 360 / bolts * k) @ T(r * .53, 0, h * .88), r * .075, "brass", 5)


def piston(b, p, q, r):
    b.piston(p, q, r=r, segs=8)


def gauntlet(b):
    """Closed left fist around a shaft along Y, origin at the wrist, back of the hand towards +X."""
    g, q = -.205 * HK, .060                    # shaft centre and radius
    b.lathe([(.10, -.10), (.125, -.06), (.125, .03), (.11, .06)], segs=12, mat="gun", caps=(False, False))
    block(b, [(-.285, .050, .165, .150, .02, .085), (-.08, .066, .150, .140, .03, .035)], "dark")
    # back plate with knuckle ridge
    pl(b, [[(.095, .125, -.055), (.125, 0, -.045), (.095, -.125, -.055)][::-1], [(.120, .170, -.17), (.155, 0, -.17), (.120, -.170, -.17)][::-1], [(.125, .165, -.29), (.160, 0, -.30), (.125, -.165, -.29)][::-1]],
       [0, .5, 1], [0, .5, 1], flip=False, t=.03, trim=.024, rise=.007, rivets=[(.18, .2), (.82, .2)], r=.014, smooth=20)
    for i in range(4):
        y, w = -.123 + i * .082, .037
        out = [(.150, g + .085), (.158, g - .030), (.090, g - .140), (-.045, g - .138), (-.118, g - .050), (-.108, g + .030)]
        inn = [(.066, g + .080), (q + .004, g - .010), (.035, g - .058), (-.030, g - .058), (-.064, g - .020), (-.066, g + .025)]
        rings = [[V((ox, y - w, oz)), V((ox, y + w, oz)), V((ix, y + w, iz)), V((ix, y - w, iz))] for (ox, oz), (ix, iz) in zip(out, inn)]
        b.loft(rings, mat="dark", caps=(False, True), smooth=20)
        for (x0, z0), (x1, z1), e in ((out[0], out[1], .020), (out[1], out[2], .018), (out[2], out[3], .014)):      # plates on the links
            a_, c_ = V((x0, 0, z0)), V((x1, 0, z1))
            d = (c_ - a_)
            n = V((-d.z, 0, d.x)).normalized()
            n = n if n.dot(a_ - V((0, 0, g))) > 0 else -n
            p0, p1 = a_ + d * .10 - n * .004, a_ + d * .90 - n * .004
            k = w * .90
            lo = [p0 + V((0, y - k, 0)), p0 + V((0, y + k, 0)), p1 + V((0, y + k, 0)), p1 + V((0, y - k, 0))]
            mid = (p0 + p1) / 2 + V((0, y, 0))
            hi = [mid + (v - mid) * .78 + n * e for v in lo]
            pc = b.loft([lo, hi], mat="iron", caps=(False, True), smooth=15)
            worn(pc, range(4))
    th = [(.02, -.165, -.135), (-.055, -.190, -.215), (-.115, -.165, -.300), (-.118, -.110, -.372)]
    rings = []
    for i, c in enumerate(th):
        c = V(c)
        k = (.045, .046, .042, .030)[i]
        rings.append([c + V((-k, -k * .6, 0)), c + V((k, -k, 0)), c + V((k, k, 0)), c + V((-k, k, 0))])
    b.loft(rings[::-1], mat="dark", smooth=20)


def boot(b, side):
    """Broad iron boot: sole block, three stepped lames, heel cup and a hinged toe cap. Origin under the ankle."""
    hy, zb = TOE * .54, .075

    def sec(w, h, z=zb):
        return [(-w, z), (w, z), (w * .99, z + (h - z) * .50), (w * .60, h), (-w * .60, h), (-w * .99, z + (h - z) * .50)]

    def lame(y0, y1, w, h0, h1, o):
        row = lambda y, h: [(-w - o, y, zb), (-w - o, y, zb + (h - zb) * .5), (-w * .60 - o * .5, y - .02, h + o), (0, y - .05, h + o + .012), (w * .60 + o * .5, y - .02, h + o), (w + o, y, zb + (h - zb) * .5),
                            (w + o, y, zb)]
        pl(b, [row(y0, h0), row(y1, h1)], [0, 1 / 6, 2 / 6, .5, 4 / 6, 5 / 6, 1], [0, 1], t=.035, trim=.030, rise=.010, sides="B", smooth=20, rivets=[(.13, .45), (.87, .45)], r=.016, tmat="gun", inlay=False)
    with b.bone(f"foot.{side}"):
        o = [(-.215, .33), (.215, .33), (.290, .18), (.300, hy), (-.300, hy), (-.290, .18)]
        b.prism(o, .075, mat="rubber", bevel=.010)
        along(b, [(.325, sec(.13, .24)), (.27, sec(.195, .36)), (.10, sec(.255, .43)), (-.06, sec(.265, .40)), (hy + .02, sec(.262, .25))], "gun", smooth=25)
        b.cyl((-.235, 0, ANK.z), (.235, 0, ANK.z), .125, segs=12, mat="dark", bevel=0)
        joint(b, T(0, 0, ANK.z) @ R("Y", 90), .095, .52, bolts=0, segs=10)
        lame(-.02, -.155, .272, .425, .375, .022)
        lame(-.125, -.245, .275, .375, .305, .014)
        lame(-.215, hy + .005, .277, .315, .240, .006)
        # heel cup
        pl(b, [[(.245, .02, .33), (.235, .22, .37), (.13, .335, .395), (-.13, .335, .395), (-.235, .22, .37), (-.245, .02, .33)],
               [(.285, .02, zb), (.275, .24, zb), (.15, .375, zb), (-.15, .375, zb), (-.275, .24, zb), (-.285, .02, zb)]], [0, .2, .4, .6, .8, 1], [0, 1], sides="TLR", t=.03, trim=.030, smooth=20,
           rivets=[(.12, .5), (.30, .5), (.70, .5), (.88, .5)], r=.016, tmat="gun", inlay=False)
    with b.bone(f"toe.{side}"):
        o = [(-.300, hy), (.300, hy), (.285, hy - .14), (.17, TOE), (-.17, TOE), (-.285, hy - .14)]
        b.prism(o, .075, mat="rubber", bevel=.010)
        pc = along(b, [(hy + .025, sec(.262, .225)), (hy - .05, sec(.285, .245)), (hy - .055, sec(.275, .225)), (hy - .17, sec(.250, .175)), (TOE - .005, sec(.150, .115))], "iron",
                   mats=["iron", "gold", "iron", "iron"], bright=(1,), smooth=18)


# ------------------------------------------------------------------ torso
def torso(b):
    C = chest_surf()
    with b.bone("spine_upper"), b.at(CH):
        with b.hidden():
            b.loft([[C(a, z, -.06) for a in range(0, 360, 30)] for z in (2.06, 2.25, 2.5, 3.0, 3.12)], mat="dark")
        for s in sides(b):
            # belly: two layers of curved plates
            pl(b, wrap(C, (17, 96), [(0, 2.36), (1, 2.44)], [(0, 2.10), (.5, 2.08), (1, 2.16)], .0), [0, .25, .5, .75, 1], [0, .5, 1], rivets=[(.12, .78), (.5, .78), (.88, .78)],
               sides="LRB", mat="iron")
            pl(b, wrap(C, (14, 100), [(0, 2.62), (1, 2.68)], [(0, 2.34), (.45, 2.30), (1, 2.40)], .035), [0, .25, .5, .75, 1], [0, .5, 1], sides="LRB",
               rivets=[(.10, .80), (.45, .80), (.90, .80)], mat="iron")
            # breast box
            pl(b, [[(.20, -.58, 3.13), (.50, -.56, 3.13), (.76, -.30, 3.08)], [(.285, -.812, 3.02), (.58, -.775, 3.02), (.84, -.36, 3.00)],
                   [(.150, -.915, 2.58), (.52, -.845, 2.63), (.78, -.38, 2.66)]], [0, .5, 1], [0, .5, 1], rivets=[(.14, .60), (.14, .92), (.62, .92), (.92, .92), (.92, .58)], smooth=18, fine=True)
            # flank and back plates
            pl(b, wrap(C, (100, 138), 2.95, [(0, 2.36), (1, 2.30)], .02), [0, .5, 1], [0, .33, .66, 1], mat="gun", trim=0, rivets=[(.15, .1), (.15, .9)])
            pl(b, wrap(C, (134, 172), 3.02, [(0, 2.30), (1, 2.22)], .045), [0, .5, 1], [0, .33, .66, 1], rivets=[(.2, .08), (.2, .92)])
            # yoke beside the head
            pl(b, [[(.34, .60, 2.78), (.70, .55, 2.80)], [(.33, .66, 3.06), (.75, .58, 3.06)], [(.32, .42, 3.38), (.76, .38, 3.32)], [(.32, -.06, 3.47), (.77, -.06, 3.40)],
                   [(.33, -.50, 3.36), (.76, -.46, 3.28)], [(.345, -.845, 3.08), (.76, -.69, 3.05)], [(.395, -.915, 2.80), (.72, -.80, 2.82)]],
               [0, .5, 1], [0, 1 / 6, 2 / 6, 3 / 6, 4 / 6, 5 / 6, 1], t=.07, trim=.042, rise=.014, bevel=.009,
               rivets=[(.5, .93), (.5, .80), (.18, .70), (.82, .70), (.18, .5), (.82, .5), (.18, .3), (.82, .3), (.5, .08)], r=.021, smooth=16, fine=True)
            # arm mount: stepped drum with a bright ring
            with b.at(T(.66, SJ.y, SJ.z) @ R("Y", 90)):
                b.lathe([(.37, -.06), (.37, .10), (.33, .13), (.33, .18), (.35, .19), (.35, .225), (.28, .24), (.24, .34)], segs=18, mats=["dark", "gun", "dark", "gold", "gold", "gun", "dark"],
                        caps=(False, False), smooth=30)
                for i in range(8):
                    b.rivet(R("Z", 45 * i + 22) @ T(.305, 0, .232), .020, "brass", 6)
            piston(b, (.45, -.46, 2.72), (.84, -.14, 2.84), .05)
            piston(b, (.45, .44, 2.70), (.84, .18, 2.84), .05)
        for i in range(3):        # vertebrae below the boiler
            with b.at(T(0, .47 - .035 * i, 2.27 - i * .10)):
                block(b, [(-.045, .13, .05, .06, .02), (.0, .15, .05, .09, .02), (.040, .12, .05, .06, .02)], "gun")
        # furnace door: frame, bars, glow
        o = [(-.19, 3.05), (.19, 3.05), (.285, 2.95), (.150, 2.56), (-.150, 2.56), (-.285, 2.95)][::-1]
        cz = 2.82

        def ring(k, off):
            return [front(x * k, cz + (z - cz) * k, off) for x, z in o]
        b.loft([ring(1.0, -.06), ring(1.0, .035), ring(.93, .060), ring(.80, .050), ring(.74, -.02), ring(.72, -.10)], mats=["gun", "gold", "gold", "dark", "dark"], bevel=.006,
               caps=(False, False), smooth=20)
        b.add(ring(.76, -.075), [[0, 1, 2, 3, 4, 5]], "rubber")
        # bed of coals at the bottom of the fire box, not a lamp
        coal = [(-.105, 2.625), (.105, 2.625), (.135, 2.700), (.098, 2.728), (.062, 2.706), (.020, 2.752), (-.030, 2.716), (-.070, 2.740), (-.132, 2.696)]
        b.add([front(x, z, -.068) for x, z in coal], [list(range(len(coal)))], "glow_gold")
        for i in range(5):
            x = (i - 2) * .078
            top = 2.985 if abs(i - 2) < 2 else 2.93
            p, q = front(x, top, .012), front(x * .52, 2.625 if abs(i - 2) < 2 else 2.70, .012)
            b.cyl(p, q, .017, segs=6, mat="dark", bevel=0)
        for z, w in ((2.90, .215), (2.74, .155)):
            b.cyl(front(-w, z, .020), front(w, z, .020), .015, segs=6, mat="gun", bevel=0)
        for s in (-1, 1):                         # hinge and latch
            with b.at(T(*front(s * .232, 2.79, .030)) @ R("Y", 19 * s)):
                b.cyl((0, 0, -.075), (0, 0, .075), .027, segs=8, mat="brass", bevel=.005)
        # keel plate below the door with the rune
        K = net([[(-.135, -.935, 2.575), (0, -.955, 2.575), (.135, -.935, 2.575)], [(-.165, -.800, 2.40), (0, -.850, 2.39), (.165, -.800, 2.40)],
                 [(-.100, -.570, 2.12), (0, -.62, 2.06), (.100, -.570, 2.12)]])
        pl(b, K, [0, .5, 1], [0, .25, .5, .75, 1], t=.10, fine=True, rivets=[(.16, .1), (.84, .1)])
        for s in sides(b):
            strip(b, [[(-.02, -.90, 2.575), (.150, -.905, 2.58), (.52, -.835, 2.63), (.78, -.37, 2.66)], [(0, -.66, 2.44), (.20, -.64, 2.46), (.50, -.52, 2.50), (.72, -.25, 2.54)]], "dark")
        # collar around the neck
        with b.at(T(0, -.14, 3.06) @ R("X", 10)):
            b.lathe([(.40, 0), (.36, .13), (.30, .15), (.27, .13), (.26, .0)], segs=18, mats=["gun", "gold", "gold", "dark"], caps=(False, False))
        boiler(b)
    with b.bone("spine_lower"), b.at(WB):
        W = body_surf([(1.84, 1.84, .36, .30, .28), (1.98, 1.98, .40, .33, .30), (2.16, 2.16, .46, .37, .34)], n=2.6)
        with b.hidden():
            b.loft([[W(a, z, -.02) for a in range(0, 360, 30)] for z in (1.84, 1.98, 2.16)], mat="rubber")
        for i, (z0, z1) in enumerate(((1.95, 1.84), (2.05, 1.935), (2.15, 2.035))):
            pl(b, wrap(W, (-52, 52), [(0, z0), (.5, z0 - .03), (1, z0)], [(0, z1), (.5, z1 - .035), (1, z1)], .03), [0, .25, .5, .75, 1], [0, 1], mat="gun", trim=0, bevel=.010, t=.035)
            pl(b, wrap(W, (128, 232), z0, z1, .02), [0, .5, 1], [0, 1], mat="gun", trim=0, bevel=.010, t=.035)
        for s in sides(b):
            piston(b, (.36, -.14, 1.84), (.45, -.15, 2.18), .045)
            piston(b, (.36, .14, 1.84), (.45, .16, 2.18), .045)
            b.hose([(.27, .26, 1.84), (.38, .33, 2.00), (.34, .32, 2.20)], .035, segs=6, ribs=.07, n=5)


def boiler(b):
    """Upright boiler on the back with bands, gauge, pipes and four exhaust stubs."""
    with b.at(T(0, .66, 0)):
        b.lathe([(.16, 2.26), (.30, 2.30), (.355, 2.40), (.355, 2.52), (.375, 2.525), (.375, 2.585), (.355, 2.59), (.355, 2.96), (.375, 2.965), (.375, 3.025), (.355, 3.03), (.34, 3.12),
                 (.22, 3.24), (.11, 3.27), (.11, 3.33), (.06, 3.35)], segs=16, smooth=35, caps=(True, True),
                mats=["dark", "iron", "iron", "gold", "gold", "gold", "iron", "gold", "gold", "gold", "iron", "iron", "iron", "brass", "brass"])
        for z in (2.555, 2.995):
            for i in range(5):
                a = -70 + 35 * i
                b.rivet(R("Z", 90 + a) @ T(.375, 0, z) @ R("Y", 90), .020, "brass", 6)
        # fire door at the back: three glowing slots
        for i in range(3):
            with b.at(T(0, .355, 2.68 + i * .085)):
                b.box((.26, .05, .060), mat="gun", bevel=.008)
                b.box((.15, .056, .011), mat="glow_gold", bevel=0)
    for s in sides(b):
        for x, y, z0, h, r, tilt in ((.34, .52, 3.00, .78, .085, 14), (.56, .46, 2.94, .58, .068, 20)):
            with b.at(T(x, y, z0) @ R("X", -LEAN - tilt) @ R("Y", 7)):
                b.lathe([(r * 1.35, 0), (r * 1.35, .24), (r, .27), (r, h * .55), (r * 1.16, h * .56), (r * 1.16, h * .64), (r, h * .65), (r, h - .10), (r * 1.25, h - .08), (r * 1.25, h),
                         (r * .85, h), (r * .78, h - .10)], segs=10, caps=(False, True), smooth=30,
                        mats=["gun", "gun", "dark", "gold", "gold", "gold", "dark", "brass", "brass", "brass", "rubber"])
        pipe(b, [(.20, .92, 2.44), (.42, .84, 2.40), (.52, .62, 2.56), (.52, .52, 2.90)], .040, mat="brass", n=4, segs=8)


# ------------------------------------------------------------------ head
def head(b):
    with b.bone("neck"):
        with b.at(T(*NK)):
            b.lathe([(.20, -.06), (.20, .02), (.225, .03), (.225, .06), (.195, .07), (.195, .12)], segs=16, mat="rubber", caps=(False, False))
    with b.bone("head"), b.at(HD):
        H = body_surf([(0, -.05, .140, .175, .150), (1, .06, .205, .255, .215), (2, .20, .238, .272, .262), (3, .33, .225, .240, .250), (4, .43, .165, .165, .185), (5, .485, .05, .05, .06)], n=2.25)
        with b.hidden():
            b.loft([[H(a, s, -.03) for a in range(0, 360, 24)] for s in (.05, 1, 2, 2.6, 3.4)], mat="dark")
        # riveted skull dome in two halves and a brass seam
        pl(b, wrap(H, (-118, 118), 4.9, [(0, 2.15), (.25, 2.30), (.5, 2.10), (.75, 2.30), (1, 2.15)], .010), [0, .12, .25, .38, .5, .62, .75, .88, 1], [0, .3, .6, 1], t=.03, trim=.020, sides="B", bevel=.005,
           rise=.007, rivets=[(.10, .80), (.25, .84), (.75, .84), (.90, .80)], r=.012, smooth=35)
        pl(b, wrap(H, (116, 244), 4.9, [(0, .75), (.5, .35), (1, .75)], .004), [0, .25, .5, .75, 1], [0, .33, .66, 1], t=.03, trim=.020, sides="B", bevel=.005, rise=.007,
           rivets=[(.1, .9), (.9, .9)], r=.012, smooth=35)
        line = [H(0, s, .018) for s in (2.05, 2.6, 3.2, 3.8, 4.4, 4.85)] + [H(180, s, .018) for s in (4.5, 3.8, 3.0, 2.2, 1.4)]
        rings = []
        for i, p in enumerate(line):
            t = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            n = V((1, 0, 0)).cross(t)
            n = n if n.dot(p - V((0, 0, .2))) > 0 else -n
            rings.append([p + V((.024, 0, 0)) - n * .02, p + V((.014, 0, 0)) + n * .020, p - V((.014, 0, 0)) + n * .020, p - V((.024, 0, 0)) - n * .02])
        b.loft(rings, mat="gold", bevel=.004, smooth=20)
        # face: dark visor band with eyes, grille jaw
        b.plate(wrap(H, (-66, 66), 2.35, 1.35, -.022), us=7, vs=2, t=.02, mat="rubber", bevel=0, back=False)
        for s in (-1, 1):
            b.plate(wrap(H, (s * 13, s * 44), [(0, 1.95), (1, 2.16)], [(0, 1.78), (.4, 1.76), (1, 1.99)], -.008), us=4, vs=2, t=.012, mat="glow_red", bevel=0, back=False, flip=s < 0)
            with b.at(T(s * .235, .02, .17) @ R("Y", 90 * s)):
                b.lathe([(.075, 0), (.075, .035), (.055, .045), (.035, .030)], segs=10, mats=["gold", "gold", "gun"], caps=(False, True))
            pl(b, wrap(H, (s * 46, s * 112), [(0, 1.62), (1, 2.10)], [(0, .30), (.5, .25), (1, .80)], .026), [0, .33, .66, 1], [0, .5, 1], t=.028, trim=.018, bevel=.005, rise=.006, flip=s < 0,
               rivets=[(.80, .3)], r=.012)
        pl(b, wrap(H, (-46, 46), [(0, 1.52), (.5, 1.28), (1, 1.52)], [(0, .30), (.3, .08), (.5, -.05), (.7, .08), (1, .30)], lambda u, v: .014 + .045 * max(0, 1 - abs(u - .5) * 2.6)),
           [0, .25, .5, .75, 1], [0, .5, 1], t=.028, trim=.016, bevel=.005, rise=.006, smooth=22)
        for s in (-1, 1):
            for i in range(3):
                p, q = H(s * (13 + 11 * i), 1.02, .046 - .010 * i), H(s * (12 + 10 * i), .45, .046 - .010 * i)
                with b.at(aim(p, q, up=V((p.x, p.y, 0)))):
                    b.box((.013, .014, (q - p).length), mat="rubber", bevel=0, center=False)
        # single horn on the left side, as in the picture
        pts = [V((.262, .04, .18)), V((.305, .05, .30)), V((.315, .055, .46)), V((.305, .06, .66)), V((.30, .06, .74))]
        b.tube(pts, [.030, .034, .024, .016, .004], segs=8, mat="gold")
        with b.at(T(.305, .05, .29)):
            b.lathe([(.036, -.03), (.046, -.02), (.046, .02), (.032, .03)], segs=10, mat="brass", caps=(False, False))


# ------------------------------------------------------------------ hips
def hips(b):
    Hp = body_surf([(1.40, 1.40, .12, .18, .18), (1.56, 1.56, .28, .28, .28), (1.72, 1.72, .42, .34, .32), (1.88, 1.88, .44, .35, .33), (1.94, 1.94, .40, .32, .30)], n=3.0)
    with b.bone("pelvis"):
        with b.hidden():
            b.loft([[Hp(a, s, -.03) for a in range(0, 360, 30)] for s in (1.41, 1.56, 1.72, 1.93)], mat="dark")
        for s in sides(b):
            for a0, a1 in ((24, 82), (87, 168)):
                pl(b, wrap(Hp, (a0, a1), 1.945, 1.775, .045), [0, .5, 1], [0, 1], sides="TB", rivets=[(.14, .5), (.5, .5), (.86, .5)], r=.021)
            b.cyl((.16, HIP.y, HIP.z), (.44, HIP.y, HIP.z), .20, segs=16, mat="gun", bevel=.01)
        buckle = [[(-.19, -.435, 1.975), (0, -.475, 1.965), (.19, -.435, 1.975)], [(-.235, -.450, 1.83), (0, -.50, 1.83), (.235, -.450, 1.83)], [(-.15, -.440, 1.71), (0, -.49, 1.66), (.15, -.440, 1.71)]]
        pl(b, buckle, [0, .5, 1], [0, .5, 1], rivets=[(.13, .18), (.87, .18)], t=.05)
        # cod plate: heavy box as in the picture
        pl(b, [[(-.165, -.41, 1.70), (0, -.45, 1.69), (.165, -.41, 1.70)], [(-.205, -.455, 1.42), (0, -.50, 1.42), (.205, -.455, 1.42)], [(-.13, -.43, 1.25), (0, -.47, 1.19), (.13, -.43, 1.25)]],
           [0, .5, 1], [0, .25, .5, .75, 1], back=True, rivets=[(.14, .12), (.86, .12)])

        def proj(x, y):
            return V((x, -.502 + abs(x) * .24 + .0, 1.47 + y)), V((0, -1, 0))
        rune(b, .26, .014, project=proj, mat="filigree")
        pl(b, [[(.23, .37, 1.80), (0, .40, 1.80), (-.23, .37, 1.80)], [(.30, .46, 1.45), (0, .50, 1.43), (-.30, .46, 1.45)], [(.20, .48, 1.27), (0, .52, 1.20), (-.20, .48, 1.27)]],
           [0, .5, 1], [0, .25, .5, .75, 1], back=True, rivets=[(.12, .12), (.88, .12)])


# ------------------------------------------------------------------ shoulder
def prow(x0, x1, yy, z0, z1, c=.16):
    return [(x0, -yy, z0), (x1 - c, -yy, lerp(z0, z1, .75)), (x1, -yy + c, z1), (x1, yy - c, z1), (x1 - c, yy, lerp(z0, z1, .75)), (x0, yy, z0)]


def shoulder(b):
    """Boxy pauldron: flat sloping top, steep walls, two lames below."""
    with b.at(T(0, SJ.y, 0)):
        x0 = .86
        top = [(x0, -.27, 3.46), (1.20, -.27, 3.42), (1.28, -.16, 3.40), (1.28, .16, 3.40), (1.20, .27, 3.42), (x0, .27, 3.46)]
        us = [0, .2, .4, .6, .8, 1]
        pl(b, [top, prow(x0 - .01, 1.47, .50, 3.33, 3.24), prow(x0 - .01, 1.57, .56, 3.00, 2.90), prow(x0 + .05, 1.60, .58, 2.84, 2.66)], us, [0, 1 / 3, 2 / 3, 1], t=.06, trim=.048, rise=.016, bevel=.010,
           sides="LRB", r=.024, rivets=[(.07, .62), (.07, .84), (.20, .84), (.40, .86), (.60, .86), (.80, .84), (.93, .84), (.93, .62)], smooth=18, fine=True)
        b.plate(net([[top[5], top[4], top[3]], [top[0], top[1], top[2]]]), us=[0, .5, 1], vs=[0, 1], t=.05, mat="iron", bevel=0)
        # inner lip
        pl(b, [[(x0 - .03, .30, 3.40), (x0 + .03, .30, 3.40)], [(x0 - .03, .25, 3.53), (x0 + .03, .25, 3.53)], [(x0 - .03, -.25, 3.53), (x0 + .03, -.25, 3.53)], [(x0 - .03, -.30, 3.40), (x0 + .03, -.30, 3.40)]],
           [0, 1], [0, .333, .667, 1], t=.05, trim=0, mat="gold", bevel=.008)
        with b.hidden():
            block(b, [(2.86, .30, .46, .46, .14, 1.20, 0), (3.30, .24, .38, .38, .12, 1.14, 0)], "dark", caps=(True, False), edges=False)
        for i, (z, dz) in enumerate(((2.90, .0), (2.72, .0))):
            a, c = .12 + .05 * i, .03 * i
            pl(b, [prow(x0 + a, 1.52 - c, .52 - c, z, z - .14), prow(x0 + a + .04, 1.575 - c, .55 - c, z - .20, z - .40)], us, [0, 1], t=.04, trim=.030, sides="BLR", bevel=.008, r=.018, back=True,
               rivets=[(.10, .5), (.30, .55), (.5, .6), (.70, .55), (.90, .5)], smooth=18)
        # rune on the front face
        for s in (-1, 1):
            m = aim((1.16, s * .545, 3.09), (1.16, s * .545 + s, 3.09 + .17), up=(0, 0, 1))
            rune(b, .30, .020, place=m @ T(0, 0, -.004), mat="filigree")
        x = x0 + .03
        b.add([V(v) for v in ((x, -.25, 3.51), (x, .25, 3.51), (x, .48, 3.30), (x, .50, 3.04), (x, -.50, 3.04), (x, -.48, 3.30))], [[0, 1, 2, 3, 4, 5]], "dark")
        # axle bracket
        b.cyl((.90, 0, 3.10), (1.18, 0, 3.10), .09, segs=12, mat="gun", bevel=.01)


# ------------------------------------------------------------------ arm
def arm(b, side):
    with b.bone(f"upper_arm.{side}"), b.at(UA):
        b.lathe([(.17, -.20), (.22, -.13), (.25, 0), (.22, .13), (.13, .22), (0, .25)], segs=18, mat="dark", caps=(False, False))
        b.cyl((0, 0, -.16), (0, 0, -UL + .02), .165, segs=14, mat="dark", bevel=0)
        U = body_surf([(-.62, -.62, .19, .20, .20), (-.45, -.45, .245, .255, .25), (-.28, -.28, .27, .28, .27), (-.12, -.12, .24, .25, .24)], n=2.5)
        pl(b, wrap(U, (-8, 188), [(0, -.20), (.5, -.13), (1, -.20)], [(0, -.44), (.5, -.52), (1, -.44)], .012), [0, .17, .33, .5, .67, .83, 1], [0, .5, 1], rivets=[(.08, .5), (.5, .84), (.92, .5)], tmat="gun", inlay=False)
        pl(b, wrap(U, (196, 344), -.22, -.46, -.01), [0, .33, .67, 1], [0, .5, 1], mat="gun", trim=0)
        for z in (-.50, -.545):
            b.lathe([(.165, z - .018), (.195, z - .008), (.195, z + .008), (.165, z + .018)], segs=14, mat="rubber", caps=(False, False))
        for y in (-.15, .15):
            piston(b, (-.05, y, -.24), (-.05, y * .9, -UL + .02), .042)
        for x in (-1, 1):
            with b.at(T(x * .175, 0, -UL + .09)):
                b.box((.05, .20, .34), mat="gun", bevel=.012, taper=(1, .8))
    with b.bone(f"forearm.{side}"), b.at(FA):
        joint(b, R("Y", 90), .165, .48)
        b.cyl((0, 0, 0), (0, 0, -FL + .02), .15, .13, segs=14, mat="dark", bevel=0)
        F = body_surf([(-.60, -.60, .195, .215, .215), (-.48, -.48, .235, .26, .255), (-.25, -.25, .285, .31, .32), (-.06, -.06, .265, .28, .32), (.06, .06, .22, .22, .30)], n=3.6)
        # elbow cop
        pl(b, wrap(F, (100, 260), [(0, .02), (.5, .24), (1, .02)], [(0, -.14), (.5, -.20), (1, -.14)], lambda u, v: .045 + .05 * math.sin(math.pi * u) * (1 - v)), [0, .25, .5, .75, 1], [0, .5, 1], back=True,
           rivets=[(.14, .7), (.86, .7)])
        block(b, [(-.17, .18, .04, .33, .06), (.12, .15, .04, .31, .06)], "gun", edges=False)      # fills the elbow cop
        # outer and inner shells
        pl(b, wrap(F, (-28, 176), [(0, -.06), (.55, -.02), (1, -.10)], [(0, -.44), (.5, -.50), (1, -.46)], .012), [0, .14, .30, .44, .58, .72, .86, 1], [0, .5, 1],
           rivets=[(.06, .14), (.06, .86), (.94, .14), (.94, .86), (.44, .88)], tmat="gun", inlay=False)
        pl(b, wrap(F, (184, 324), -.16, -.45, -.004), [0, .33, .67, 1], [0, .5, 1], mat="gun", trim=0, rivets=[(.12, .5), (.88, .5)])
        # raised block on the outer side
        pl(b, [[(.290, -.13, -.10), (.320, .0, -.08), (.290, .15, -.10)], [(.318, -.14, -.25), (.352, 0, -.25), (.318, .16, -.25)], [(.262, -.09, -.43), (.290, 0, -.47), (.262, .11, -.43)]],
           [0, .5, 1], [0, .5, 1], t=.05, rivets=[(.18, .14), (.82, .14)])
        # cuff
        pl(b, wrap(F, (0, 359.9), -.475, -.575, lambda u, v: .012 + .020 * v), linspace(0, 1, 13), [0, 1], sides="B", trim=.030, rivets=[(x, .35) for x in (.06, .31, .56, .81)])
        b.cyl((0, 0, -.568), (0, 0, -.44), .222, .20, segs=12, mat="dark", bevel=0)
    with b.bone(f"hand.{side}"), b.at(FA, T(0, 0, -FL)):
        gauntlet(b)


# ------------------------------------------------------------------ leg
def leg(b, side):
    TL, SL = (KNEE - HIP).length, (ANK - KNEE).length
    with b.bone(f"thigh.{side}"), b.at(TH):
        b.lathe([(.16, -.20), (.23, -.13), (.26, 0), (.23, .13), (.14, .22), (0, .25)], segs=18, mat="dark", caps=(False, False))
        b.cyl((0, 0, -.14), (0, 0, -TL + .02), .18, segs=14, mat="dark", bevel=0)
        Q = body_surf([(-.66, -.66, .245, .26, .25), (-.45, -.45, .295, .325, .31), (-.20, -.20, .305, .33, .32), (-.02, -.02, .26, .28, .28)], n=3.2)
        pl(b, wrap(Q, (-80, 100), [(0, -.10), (1, -.04)], [(0, -.50), (.45, -.56), (1, -.50)], lambda u, v: .012 + .022 * max(0, 1 - abs(u - .45) * 3)), [0, .15, .30, .45, .60, .78, 1], [0, .33, .67, 1],
           rivets=[(.08, .9), (.92, .9), (.45, .88)], smooth=22, tmat="gun", inlay=False)
        pl(b, wrap(Q, (108, 272), -.14, [(0, -.48), (.5, -.52), (1, -.48)], -.008), [0, .25, .5, .75, 1], [0, .5, 1], mat="gun", trim=0, rivets=[(.12, .9), (.88, .9)])
        # tassets: two layered hip plates
        Ts = body_surf([(-.50, -.50, .395, .43, .40), (-.20, -.20, .385, .41, .39), (.16, .16, .32, .33, .33)], n=3.0)
        pl(b, wrap(Ts, (4, 74), [(0, .06), (1, .10)], [(0, -.34), (.5, -.43), (1, -.38)], .0), [0, .25, .5, .75, 1], [0, .5, 1], sides="LRB", back=True, rivets=[(.14, .88), (.5, .88), (.86, .88)])
        pl(b, wrap(Ts, (62, 138), .13, [(0, -.30), (.5, -.38), (1, -.28)], .045), [0, .25, .5, .75, 1], [0, .5, 1], back=True, rivets=[(.14, .88), (.5, .88), (.86, .88), (.14, .12), (.86, .12)])
        b.cyl((.10, -.05, .10), (.36, -.07, .10), .05, segs=10, mat="gun", bevel=0)
        b.cyl((.10, .09, .10), (.36, .09, .10), .05, segs=10, mat="gun", bevel=0)
        for x in (-1, 1):
            with b.at(T(x * .20, .01, -TL + .09)):
                b.box((.06, .26, .36), mat="gun", bevel=.014, taper=(1, .8))
    with b.bone(f"shin.{side}"), b.at(SH):
        joint(b, R("Y", 90), .20, .57, bolts=6, segs=14)
        b.cyl((0, 0, 0), (0, 0, -SL + .04), .17, .14, segs=14, mat="dark", bevel=0)
        # knee block
        kn = [[(-.255, -.02, .24), (-.20, -.335, .30), (0, -.39, .33), (.20, -.335, .30), (.255, -.02, .24)],
              [(-.275, -.04, .0), (-.215, -.42, .0), (0, -.48, .0), (.215, -.42, .0), (.275, -.04, .0)],
              [(-.235, -.04, -.20), (-.185, -.36, -.235), (0, -.42, -.28), (.185, -.36, -.235), (.235, -.04, -.20)]]
        pl(b, kn, [0, .25, .5, .75, 1], [0, .25, .5, .75, 1], t=.06, trim=.042, rise=.014, bevel=.009, rivets=[(.12, .2), (.88, .2), (.12, .8), (.88, .8)], r=.021, smooth=20, fine=True)
        block(b, [(-.20, .175, .33, .05, .05), (.20, .185, .29, .05, .05)], "gun", edges=False)     # fills the knee box
        # bell-shaped shin
        N = body_surf([(-SL - .02, -SL - .02, .325, .36, .37), (-.60, -.60, .315, .345, .36), (-.42, -.42, .290, .315, .36), (-.22, -.22, .270, .285, .34), (-.08, -.08, .245, .25, .30)], n=3.2)
        pl(b, wrap(N, (-94, 94), -.18, [(0, -SL + .10), (.5, -SL + .17), (1, -SL + .10)], lambda u, v: .010 + .028 * max(0, 1 - abs(u - .5) * 2.8)), [0, .17, .33, .5, .67, .83, 1], [0, .33, .67, 1],
           rivets=[(.08, .88), (.92, .88), (.30, .9), (.70, .9)], smooth=22, tmat="gun", inlay=False)
        pl(b, wrap(N, (100, 260), [(0, -.10), (.5, .02), (1, -.10)], -SL + .08, .004), [0, .25, .5, .75, 1], [0, .33, .67, 1], rivets=[(.1, .14), (.9, .14), (.1, .9), (.9, .9)], tmat="gun", inlay=False)
        pl(b, wrap(N, (-130, 130), -SL + .19, [(0, -SL + .05), (.5, -SL - .045), (1, -SL + .05)], lambda u, v: .030 + .030 * v), [0, .17, .33, .5, .67, .83, 1], [0, 1], sides="BLR", back=True,
           rivets=[(.08, .45), (.33, .45), (.67, .45), (.92, .45)])
    with b.at(FT):
        boot(b, side)


def captain(b):
    torso(b)
    head(b)
    hips(b)
    for s in sides(b):
        with b.bone(f"shoulder.{s}"), b.at(CH):
            shoulder(b)
        arm(b, s)
        leg(b, s)


# ------------------------------------------------------------------ hammer
def hammer(b):
    """3.5 m war hammer, grip at the origin, head along +Z, striking faces towards +-Y."""
    Z = 2.30                                       # middle of the head
    b.lathe([(.046, -.78), (.056, -.74), (.056, .30), (.050, .34), (.050, 1.90)], segs=12, mats=["dark", "leather", "dark", "gun"], caps=(True, False))
    for z0, z1, r in ((-.80, -.70, .072), (.33, .39, .068), (.86, .90, .062), (1.40, 1.44, .062)):
        b.lathe([(r * .8, z0), (r, z0 + .015), (r, z1 - .015), (r * .8, z1)], segs=12, mat="gold", caps=(False, False))
    for i in range(12):                            # wrapped grip
        with b.at(T(0, 0, -.64 + i * .078) @ R("X", 9)):
            b.lathe([(.0555, -.012), (.064, 0), (.0555, .012)], segs=10, mat="leather", caps=(False, False))
    b.lathe([(0, -.93), (.05, -.91), (.085, -.85), (.085, -.80), (.05, -.77)], segs=12, mat="gold", caps=(False, False))
    # socket below the head
    b.lathe([(.060, 1.66), (.095, 1.70), (.095, 1.78), (.080, 1.80), (.080, 1.88), (.14, 1.92), (.14, 2.00), (.18, 2.03)], segs=14, mats=["gun", "gold", "gun", "dark", "gun", "gold", "gun"],
            caps=(False, False), bevel=.005)
    # head: chamfered block along Y
    w, h = .315, .335

    def oct_(y, k, c=.085):
        W, H = w * k, h * k
        p = [(-W + c, -H), (W - c, -H), (W, -H + c), (W, H - c), (W - c, H), (-W + c, H), (-W, H - c), (-W, -H + c)]
        return [V((x, y, Z + z)) for x, z in p]
    secs = [(.62, .74), (.60, .84), (.52, .88), (.515, 1.0), (.40, 1.0), (.395, .93), (.20, .93), (.195, 1.03), (.10, 1.03), (.095, .95), (-.095, .95), (-.10, 1.03), (-.195, 1.03), (-.20, .93), (-.395, .93),
            (-.40, 1.0), (-.515, 1.0), (-.52, .88), (-.60, .84), (-.62, .74)]
    m = ["steel", "gun", "gun", "iron", "gold", "iron", "gold", "gold", "gold", "iron", "gold", "gold", "gold", "iron", "gold", "iron", "gun", "gun", "steel"]
    b.loft([oct_(y, k) for y, k in secs], mats=m, bevel=.008, angle=50, smooth=20)
    for s in (-1, 1):
        # striking face: raised pyramid studs
        for i in (-1, 1):
            for j in (-1, 1):
                with b.at(T(i * .098, s * .615, Z + j * .105) @ R("X", -90 * s)):
                    b.lathe([(.100, 0), (.088, .030), (.020, .062)], segs=4, mat="steel", bevel=.004, caps=(False, True), angle=20, smooth=15)
        for y in (-.30, .30):
            for z in (-.17, .17):
                b.rivet(T(s * w * .925, y, Z + z) @ R("Y", 90 * s), .026, "brass", 7)
        # cartouche with the rune on both sides
        with b.at(T(s * w * 1.02, 0, Z) @ R("Y", 90 * s)):
            o = [(-.16, -.075), (-.13, -.105), (.13, -.105), (.16, -.075), (.16, .075), (.13, .105), (-.13, .105), (-.16, .075)]
            b.prism(o, .035, mat="gold", bevel=.006, side_mat="brass", back=False)
            b.prism([(x * .84, y * .76) for x, y in o], .040, mat="dark", bevel=.003, back=False)
            rune(b, .20, .052, place=R("Z", 90 if s < 0 else -90), mat="filigree")
        # glowing vents in the cheeks between the straps
        for y in (-.30, .30):
            with b.at(T(s * (w * .93 - .002), y, Z) @ R("Y", 90 * s)):
                b.box((.20, .105, .018), mat="gun", bevel=.005)
                for k in (-1, 0, 1):
                    with b.at(T(k * .055, 0, .004)):
                        b.box((.010, .060, .014), mat="glow_gold", bevel=0)
    # cap on top of the head
    with b.at(T(0, 0, Z + h * .95)):
        b.lathe([(.15, 0), (.15, .05), (.11, .07), (.11, .10), (.05, .15), (0, .16)], segs=12, mats=["gold", "gold", "gun", "gun", "gold"], caps=(False, False), bevel=.005, angle=40)


def posed(b):
    captain(b)
    with b.bone("socket_weapon_R"), b.at(M_WEAPON):
        hammer(b)


ASSETS = {
    "hammer_captain": Asset(build=captain, bones=BONES, budget=30000, size=(None, None, 4.0), tol=.08, ao=.6),
    "hammer_captain_hammer": Asset(build=hammer, budget=4000, ao=.3),
}
