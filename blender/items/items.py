"""Loot, materials, projectiles, scrap and the Aether core (ITM-*, MECH-CORE).

Chest: bones root, lid (hinge at the back; turn about -X to open). Pickup: nodes crate, orb, ring_a, ring_b.
Sizes are larger than life on purpose: the camera follows a 5-9 m machine.
"""
import math

from mathutils import Vector as V

from aegis import emblems as E
from aegis.assets import Asset, Node
from aegis.geo import R, S, T, aim, bezier, lerp, linspace

PI = math.pi


def crystal(b, r, z, mat="crystal", segs=6, bevel=.006, twist=0):
    """Long faceted crystal: z = (tip below, lower shoulder, upper shoulder, tip above)."""
    with b.at(R("Z", twist)):
        b.lathe([(0, z[0]), (r * .94, z[1]), (r, z[2]), (0, z[3])], segs=segs, mat=mat, bevel=bevel, smooth=4, angle=10,
                caps=(False, False))


def rivets(b, pts, n, r, mat="brass"):
    for p in pts:
        b.rivet(aim(V(p), V(p) + V(n)), r=r, mat=mat, segs=5)


# ------------------------------------------------------------------ chest, 1 m
W, D, H = .96, .60, .40       # body
RY, RZ, Z0 = .30, .235, .455  # vault of the lid


def chest(b):
    with b.bone("root"):
        b_ = .034
        # boards
        for s in (-1, 1):
            for i in range(3):
                z = .075 + .125 * i
                with b.at(T(0, s * (D / 2 - b_ / 2), z + .0575)):
                    b.box((W - .06, b_, .126), mat="wood", bevel=.007)
                with b.at(T(s * (W / 2 - b_ / 2), 0, z + .0575)):
                    b.box((b_, D - .06, .126), mat="wood", bevel=.007)
        with b.at(T(0, 0, .065)):
            b.box((W - .03, D - .03, .04), mat="gun", bevel=.008)
        # base and upper frame
        for z, h, m in ((.055, .05, "gun"), (H + .035, .045, "gun")):
            for s in (-1, 1):
                with b.at(T(0, s * (D / 2), z)):
                    b.box((W + .03, .035, h), mat=m, bevel=.007)
                with b.at(T(s * (W / 2), 0, z)):
                    b.box((.035, D, h), mat=m, bevel=.007)
        # corner posts, claw feet
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * W / 2, sy * D / 2
                with b.at(T(x, y, .245)):
                    b.box((.085, .085, .36), mat="brass", bevel=.014)
                with b.at(T(x + sx * .008, y + sy * .008, 0)):
                    b.lathe([(.036, 0), (.058, .012), (.060, .040), (.040, .065)], segs=7, mat="gun")
                rivets(b, [(x, y + sy * .0425, z) for z in (.12, .37)], (0, sy, 0), .011, "gold")
        # straps with gold inlay and the lock plate
        for x in (-.245, .245):
            for s in (-1, 1):
                with b.at(T(x, s * (D / 2 + .004), .245)):
                    b.box((.085, .018, .34), mat="gun", bevel=.005)
                rivets(b, [(x, s * (D / 2 + .013), z) for z in (.10, .39)], (0, s, 0), .010)
                for z, k in ((.18, .8), (.245, 1.1), (.31, .8)) if s < 0 else ():
                    with b.at(T(x, s * (D / 2 + .011), z) @ R("X", 90 * -s if s > 0 else 90)):
                        b.prism([(-.022 * k, 0), (0, -.034 * k), (.022 * k, 0), (0, .034 * k)], .010, mat="filigree", bevel=0, back=False)
        with b.at(T(0, -D / 2 - .002, .29) @ R("X", 90)):
            b.prism([(-.10, .115), (.10, .115), (.115, .03), (.07, -.10), (0, -.145), (-.07, -.10), (-.115, .03)], .024, mat="gun",
                    side_mat="gold", bevel=.006)
            with b.at(T(0, -.005, .024)):
                E.stamp(b, E.fleur_de_lis(), T(0, -.045, 0), .12, .008, bevel=0)
        # ring handles on both ends
        for s in (-1, 1):
            with b.at(T(s * (W / 2 + .006), 0, .30)):
                b.box((.022, .20, .060), mat="gun", bevel=.006)
                for y in (-.075, .075):
                    b.cyl((0, y, 0), (s * .035, y, 0), .016, mat="brass", segs=6, bevel=0)
                b.tube(bezier([(s * .030, -.075, .0), (s * .042, -.070, -.075), (s * .046, 0, -.105), (s * .042, .070, -.075), (s * .030, .075, 0)], 2),
                       .0115, segs=5, mat="brass")
        # inside: leather lining, glowing heap of loot that only shows when the lid opens
        with b.at(T(0, 0, .17)):
            b.box((W - .08, D - .08, .17), mat="leather", bevel=.02)
        for i, (x, y, r, h, a, c) in enumerate(((-.20, .02, .055, .24, 18, "crystal"), (-.08, -.09, .045, .20, -24, "crystal"), (.05, .05, .065, .28, 6, "crystal"),
                                                (-.30, -.10, .035, .15, -35, "crystal"))):
            with b.at(T(x, y, .24), R("Y", a), R("X", a * .7)):
                crystal(b, r, (-.05, .0, h * .62, h), c, bevel=.003, twist=i * 17)
        for i, (x, y, a) in enumerate(((.25, -.08, 12), (.27, .06, -8), (.255, -.01, 30))):
            with b.at(T(x, y, .285 + (i == 2) * .052), R("Z", a)):
                b.box((.20, .085, .05), mat="gold", bevel=.008, taper=(.84, .74))
    with b.bone("lid"):
        def arc(a, k=1.0, o=0.0):
            a = math.radians(a)
            return V((0, -math.cos(a) * (RY * k + o), Z0 + math.sin(a) * (RZ * k + o)))

        def tilt(a):
            a = math.radians(a)
            return math.degrees(math.atan2(math.cos(a) / RY, math.sin(a) / RZ))
        n = 6
        for i in range(n):
            p, q = arc(180 * i / n), arc(180 * (i + 1) / n)
            m = (p + q) / 2
            with b.at(T(0, m.y, m.z), R("X", tilt(180 * (i + .5) / n))):
                b.box((W - .05, (q - p).length + .006, .032), mat="wood", bevel=.006)
        # half-moon ends
        for s in (-1, 1):
            o = [(y, z) for _, y, z in [arc(180 * i / 10, .965) for i in range(11)]]
            m = T(s * (W / 2 - .035), 0, 0) @ R("Z", 90) @ R("X", 90)
            with b.at(m):
                b.prism(o[::-1] if o[0][0] > 0 else o, .03, mat="wood", bevel=.004)
        # bands over the vault
        for x, w, t, m in ((-W / 2 + .010, .070, .018, "brass"), (W / 2 - .010, .070, .018, "brass"), (-.245, .085, .016, "gun"), (.245, .085, .016, "gun")):
            rings = []
            for i in range(7):
                p, q = arc(30 * i, 1, .012), arc(30 * i, 1, .012 + t)
                rings.append([V((x - w / 2, p.y, p.z)), V((x - w / 2, q.y, q.z)), V((x + w / 2, q.y, q.z)), V((x + w / 2, p.y, p.z))])
            b.loft(rings, mat=m, bevel=.004 if m == "brass" else 0, smooth=30)
            for a in (15, 45, 75, 105, 135, 165):
                p = V((x, 0, 0)) + (arc(a - 15, 1, .012 + t) + arc(a + 15, 1, .012 + t)) / 2
                with b.at(T(*p), R("X", tilt(a))):
                    if m == "gun" and a in (45, 75, 105, 135):
                        b.prism([(-.022, 0), (0, -.036), (.022, 0), (0, .036)], .006, mat="filigree", bevel=0, back=False)
                    elif m != "gun" or a in (15, 165):
                        b.rivet(T(0, 0, -.001), r=.011, mat="gold", segs=5)
        # rim
        for s in (-1, 1):
            with b.at(T(0, s * (RY + .004), Z0 + .012)):
                b.box((W + .02, .034, .040), mat="gun", bevel=.006)
            with b.at(T(s * (W / 2 - .006), 0, Z0 + .012)):
                b.box((.034, D - .02, .040), mat="gun", bevel=.006)
        # hasp with the rarity crystal
        with b.at(T(0, -RY - .020, Z0 - .005) @ R("X", 90)):
            b.prism([(-.050, .075), (.050, .075), (.058, .0), (.034, -.070), (-.034, -.070), (-.058, 0)], .026, mat="brass", side_mat="gold", bevel=.006)
            with b.at(T(0, .004, .026)):
                b.gem(.052, .090, .020, mat="crystal", frame="gold", fw=.010, fd=.012)
        # hinges
        for x in (-.245, .245):
            b.cyl((x - .05, RY + .030, Z0 - .01), (x + .05, RY + .030, Z0 - .01), .018, mat="brass", segs=7, bevel=0)


# ------------------------------------------------------------------ part drop, 0.6 m
def orb_ring(r, w, t, mat="brass", segs=28):
    def fn(b):
        with b.at(T(0, 0, .36)):
            b.lathe([(r - t, -w * .5), (r, -w * .5), (r + t * .5, 0), (r, w * .5), (r - t, w * .5), (r - t, -w * .5)], segs=segs, mat=mat,
                    caps=(False, False), smooth=40)
    return fn


def ring_b(b):
    with b.at(T(0, 0, .36), R("X", 90), T(0, 0, -.36)):
        orb_ring(.205, .030, .012, "gold", 24)(b)


def orb(b):
    with b.at(T(0, 0, .36)):
        crystal(b, .125, (-.19, -.06, .06, .19), bevel=.006)


def pickup_base(b):
    b.lathe([(.14, 0), (.21, .0), (.225, .018), (.19, .045), (.10, .06), (.05, .075), (.032, .10)], segs=12, mat="gun",
            mats=["gun", "brass", "brass", "gun", "gun", "gun"], caps=(True, True), smooth=25)
    for i in range(3):
        with b.at(R("Z", 120 * i + 30)):
            b.tube(bezier([(.15, 0, .03), (.245, 0, .12), (.272, 0, .24), (.262, 0, .36)], 3), [.017, .017, .016, .015, .014, .013, .012, .012, .012, .012], segs=5, mat="brass")
            with b.at(T(.262, 0, .36)):
                b.lathe([(.0, -.028), (.022, -.012), (.022, .012), (0, .028)], segs=6, mat="gold", caps=(False, False))


# ------------------------------------------------------------------ materials
def steel_plate(b):
    for i, (a, x) in enumerate(((3, 0), (-9, .01), (6, -.008))):
        with b.at(T(x, 0, .012 + .045 * i), R("Z", a)):
            b.prism([(-.24, -.14), (-.20, -.18), (.20, -.18), (.24, -.14), (.24, .14), (.20, .18), (-.20, .18), (-.24, .14)], .036, mat="steel", bevel=.007)
            if i == 2:
                E.stamp(b, E.star4(.5), T(0, 0, .036), .18, .006, mat="gun")
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        b.rivet(T(sx * .185, sy * .125, .036), r=.018, mat="gun", segs=6)


def aether_crystal(b):
    b.lathe([(.17, 0), (.20, .03), (.15, .07), (.06, .10)], segs=7, mat="gun", smooth=5, bevel=.006)
    for x, y, r, h, ax, ay in ((0, 0, .085, .50, 0, 3), (.09, .03, .058, .33, 0, 26), (-.09, -.01, .060, .36, 4, -22), (.02, -.09, .050, .28, 30, 2), (-.03, .09, .046, .25, -32, -4)):
        with b.at(T(x, y, .05), R("X", ax), R("Y", ay)):
            crystal(b, r, (-.05, .02, h * .72, h), twist=h * 300, bevel=.004)


def arcane_brass(b):
    """Trapezoid ingot with a glowing rune, standing on a second one."""
    for z, a, k in ((0, 12, 1), (.13, -16, .92)):
        with b.at(T(0, 0, z), R("Z", a)):
            b.box((.40 * k, .20 * k, .125), mat="brass", bevel=.012, taper=(.82, .68), center=False)
    with b.at(T(0, 0, .252), R("Z", -16)):
        b.prism([(-.115, -.042), (.115, -.042), (.135, 0), (.115, .042), (-.115, .042), (-.135, 0)], .006, mat="gold", bevel=.002)
        for x in (-.070, .070):
            b.prism([(x - .016, 0), (x, -.030), (x + .016, 0), (x, .030)], .010, mat="glow", bevel=0)
        E.stamp(b, E.star4(.5), T(0, 0, .006), .060, .005, mat="glow", bevel=0)


# ------------------------------------------------------------------ projectiles
def cannonball(b):
    with b.at(T(0, 0, .15)):
        b.lathe([(0, -.15)] + [(.15 * math.sin(t), -.15 * math.cos(t)) for t in linspace(.42, PI - .42, 6)] + [(0, .15)], segs=12, mat="gun",
                caps=(False, False), smooth=60)
        b.lathe([(.149, -.020), (.158, -.012), (.158, .012), (.149, .020)], segs=12, mat="brass", caps=(False, False))
        for i in range(4):
            with b.at(R("Z", 90 * i), T(.150, 0, 0), R("Y", 90)):
                b.lathe([(.030, 0), (.022, .014), (0, .016)], segs=6, mat="heat", caps=(False, False))


def bolt(b):
    """Flies along -Y."""
    b.cyl((0, .30, 0), (0, -.14, 0), .016, mat="gun", segs=7, bevel=0)
    with b.at(aim((0, -.13, 0), (0, -.30, 0))):
        b.loft([[V((r, 0, z)), V((0, r * .45, z)), V((-r, 0, z)), V((0, -r * .45, z))] for r, z in ((.018, 0), (.046, .035), (.001, .17))], mat="steel", smooth=5)
        b.lathe([(.022, -.05), (.026, -.03), (.026, .005), (.018, .012)], segs=8, mat="brass")
    for i in range(3):
        with b.at(R("Y", 120 * i)):
            b.add([(0, .30, .012), (0, .14, .012), (0, .20, .070), (0, .31, .078), (.004, .30, .012), (.004, .14, .012), (.004, .20, .070), (.004, .31, .078)],
                  [(0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "brass")
    with b.at(T(0, .27, 0) @ R("X", 90)):
        b.lathe([(.020, -.02), (.022, 0), (.020, .02)], segs=7, mat="glow_red", caps=(False, False))


# ------------------------------------------------------------------ Aether core, 0.4 m (after Kite's pendant)
def aether_core(b):
    """Two stacked crystals in a brass clamp; the larger one below. Stands on its tip at the origin."""
    crystal(b, .062, (-.006, .085, .150, .225), bevel=.003, twist=30)
    crystal(b, .044, (.205, .270, .306, .411), bevel=.003, twist=30)
    # collar between the two stones
    b.lathe([(.026, .186), (.046, .192), (.050, .206), (.040, .219), (.046, .232), (.040, .246), (.024, .250)], segs=12, mat="gold", bevel=.002, smooth=30)
    for i in range(6):
        with b.at(R("Z", 60 * i)):
            # claws that follow the edges of the stones
            b.tube([(.040, 0, .200), (.064, 0, .160), (.0665, 0, .118), (.060, 0, .088), (.049, 0, .070)], [.0085, .0085, .008, .007, .003], segs=5, mat="gold")
            if i % 2 == 0:
                b.tube([(.036, 0, .240), (.049, 0, .275), (.045, 0, .300), (.030, 0, .333)], [.0065, .006, .005, .002], segs=5, mat="gold")
    # waist ring with two clamp blocks that lock into the chest of the mech
    b.lathe([(.064, .108), (.076, .112), (.076, .130), (.064, .134), (.064, .108)], segs=18, mat="brass", caps=(False, False), smooth=30)
    for s in (-1, 1):
        with b.at(T(s * .090, 0, .121)):
            b.box((.040, .046, .056), mat="brass", bevel=.006)
            with b.at(T(s * .022, 0, 0)):
                b.box((.014, .026, .034), mat="gun", bevel=.003)
            b.rivet(T(0, -.023, 0) @ R("X", 90), r=.011, mat="gold", segs=7)
            b.rivet(T(0, .023, 0) @ R("X", -90), r=.011, mat="gold", segs=7)
        b.tube(bezier([(s * .090, 0, .148), (s * .088, 0, .190), (s * .050, 0, .214)], 3), .0075, segs=6, mat="gold")


# ------------------------------------------------------------------ scrap of destroyed enemies
def gear(r, teeth, t, mat, cut=None):
    def fn(b):
        o = []
        n = cut or teeth
        for i in range(n):
            for da, rr in ((-.30, r * .82), (-.17, r), (.17, r), (.30, r * .82)):
                a = 2 * PI * (i + da) / teeth
                o.append((rr * math.cos(a), rr * math.sin(a)))
        if cut:     # torn apart: jagged line back to the start
            o += [(-r * .30, -r * .10), (r * .08, r * .14), (r * .22, -r * .12)]
        with b.at(T(0, 0, t / 2)):
            b.prism(o, t, mat=mat)
            if not cut:
                b.cyl((0, 0, -t * .5), (0, 0, t * 1.6), r * .26, mat="gun", segs=8, bevel=0)
    return fn


def torn_plate(w, h, bend, mat="iron", trim="brass", seed=0):
    def fn(b):
        def j(x):
            return math.sin(x * 37.7 + seed * 5.1) * .5 + math.sin(x * 91.3 + seed) * .5

        def P(u, v):
            x = (u - .5) * w * (1 + .10 * j(v) * (u > .9))
            y = (v - .5) * h * (1 + .22 * j(u + 3) * (v > .9))
            a = (u - .5) * bend
            z = (1 - math.cos(a)) * w / max(abs(bend), .2) + .09 * w * j(u * .4 + v * .7) * v ** 2
            return V((x, -y, z + .03))
        b.plate(P, us=5, vs=3, t=.022, trim=.04, sides="TL", mat=mat, tmat=trim, bevel=0, rivets=[(.15, .12), (.5, .12), (.85, .12)], rivet_r=.012)
    return fn


def pipe_bit(b):
    pts = bezier([(-.35, 0, .05), (-.1, .02, .05), (.12, .05, .08), (.24, .20, .15)], 3)
    b.tube(pts, .045, segs=8, mat="copper")
    for p, q in ((pts[0], pts[1]), (pts[5], pts[6])):
        with b.at(aim(p, q)):
            b.lathe([(.046, -.015), (.064, -.010), (.064, .025), (.046, .030)], segs=8, mat="brass")
    b.tube([pts[-1], pts[-1] + (pts[-1] - pts[-2]).normalized() * .03], [.050, .030], segs=8, mat="heat")


def spring(b):
    n = 26
    b.tube([V((-.22 + .44 * i / n + .02 * math.sin(i * .3), .07 * math.cos(i * .75), .085 + .07 * math.sin(i * .75))) for i in range(n + 1)],
           .012, segs=5, mat="steel")


def piston(b):
    b.cyl((-.30, 0, .07), (.02, 0, .07), .065, mat="gun", segs=9, bevel=0)
    b.cyl((.02, 0, .07), (.06, 0, .07), .075, mat="brass", segs=9, bevel=0)
    b.tube([(.06, 0, .07), (.24, .01, .075), (.36, .06, .10)], .028, segs=7, mat="steel")
    with b.at(T(-.34, 0, .07), R("X", 90), T(0, 0, -.03)):
        b.lathe([(.030, 0), (.062, 0), (.062, .06), (.030, .06), (.030, 0)], segs=9, mat="iron", caps=(False, False))


def scrap_hand(b):
    with b.at(T(0, 0, .06)):
        b.box((.17, .19, .08), mat="iron", bevel=.012)
    for i, (x, c) in enumerate(((-.065, .2), (-.022, .7), (.022, .4), (.065, 1.0))):
        b.tube([(x, -.09, .07), (x * 1.1, -.16, .09 - .01 * c), (x * 1.15, -.21, .075 - .03 * c), (x * 1.15, -.235, .05 - .03 * c)], [.021, .020, .017, .012], segs=5, mat="dark")
    b.tube([(.08, .0, .07), (.14, -.06, .06), (.145, -.12, .04)], [.024, .021, .014], segs=5, mat="dark")
    b.cyl((0, .09, .06), (0, .16, .07), .05, mat="brass", segs=8, bevel=0)
    b.tube([(.02, .15, .07), (.05, .22, .10), (.03, .27, .05)], [.012, .012, .010], segs=4, mat="rubber")


def scrap_arm(b):
    b.loft([[V((x, math.cos(t) * r, .12 + math.sin(t) * r * .9)) for t in [2 * PI * i / 8 for i in range(8)]] for x, r in ((-.34, .07), (-.26, .11), (.10, .13), (.16, .09))],
           mat="iron", bevel=.008, smooth=25)
    b.cyl((.16, 0, .12), (.30, 0, .12), .06, mat="dark", segs=8, bevel=0)
    for y, z, l in ((.03, .15, .46), (-.03, .10, .40), (0, .09, .50)):
        b.tube([(.28, y, z), (.36, y * 1.6, z + .03), (l, y * 3, z - .05)], .011, segs=4, mat="copper")
    b.cyl((-.10, 0, .12), (-.05, 0, .12), .145, mat="brass", segs=8, bevel=0)


def scrap_helm(b):
    """Cracked soldier helmet, lying on its side."""
    with b.at(T(0, 0, .14), R("X", 64), R("Y", 18)):
        b.lathe([(.135, -.13), (.150, -.04), (.140, .06), (.085, .14), (0, .165)], segs=10, mat="iron", caps=(False, False), arc=300, smooth=25)
        b.lathe([(.120, -.13), (.130, .05), (0, .145)], segs=8, mat="dark", caps=(False, False), smooth=40)
        b.lathe([(.152, -.030), (.160, -.02), (.160, .0), (.152, .010)], segs=10, mat="brass", caps=(False, False), arc=300)


ASSETS = {
    # 4.9k instead of 4k: the chest is opened in front of the camera
    "chest": Asset(build=chest, bones={"root": ((0, 0, 0), (0, 0, .3), None), "lid": ((0, RY + .030, Z0 - .01), (0, -RY, Z0 - .01), "root")},
                   budget=4000, size=(1.0, .68, .72), tol=.10, ao=.20),
    "pickup": Asset(nodes={"crate": Node(pickup_base), "orb": Node(orb, (0, 0, .36)), "ring_a": Node(orb_ring(.235, .026, .010), (0, 0, .36)),
                           "ring_b": Node(ring_b, (0, 0, .36))}, budget=1500, size=(.55, .55, .6), tol=.12, ao=.15),
    "mat_steel_plate": Asset(build=steel_plate, budget=800, ao=.12),
    "mat_aether_crystal": Asset(build=aether_crystal, budget=800, ao=.15),
    "mat_arcane_brass": Asset(build=arcane_brass, budget=800, ao=.12),
    "cannonball": Asset(build=cannonball, budget=400, ao=.05),
    "bolt": Asset(build=bolt, budget=400, ao=.05),
    "aether_core": Asset(build=aether_core, budget=2000, size=(None, None, .40), ao=.06),
    "debris_01_gear": Asset(build=gear(.24, 8, .05, "brass"), budget=300, ao=.1),
    "debris_02_gear_half": Asset(build=gear(.34, 12, .05, "gun", cut=6), budget=300, ao=.1),
    "debris_03_plate": Asset(build=torn_plate(.62, .44, 1.5, seed=1), budget=300, ao=.15),
    "debris_04_plate": Asset(build=torn_plate(.95, .55, -1.0, seed=4), budget=300, ao=.15),
    "debris_05_pipe": Asset(build=pipe_bit, budget=300, ao=.1),
    "debris_06_spring": Asset(build=spring, budget=300, ao=.08),
    "debris_07_piston": Asset(build=piston, budget=300, ao=.1),
    "debris_08_hand": Asset(build=scrap_hand, budget=300, ao=.08),
    "debris_09_arm": Asset(build=scrap_arm, budget=300, ao=.1),
    "debris_10_helm": Asset(build=scrap_helm, budget=300, ao=.1),
}
