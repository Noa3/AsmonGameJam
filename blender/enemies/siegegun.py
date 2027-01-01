"""Siege cannon (ENM-CANNON): a beast on wheels.

The idea: a bronze boar roars over the valley. Its open jaws hold the muzzle, its bristles run back along the barrel, and behind
the battered shield a furnace with a crooked chimney does the work of the powder chamber.

It must work as a gun: wheels and trail (root) carry a slewing ring, two timber cheeks (turret) hold the trunnions of a cradle
(pitch), barrel and furnace (recoil) run back 0.55 m on two rails against springs. The toothed arc below the cradle sits in a worm
that the handwheel drives. Everything aims towards -Y at rest. Called by guns.py.
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, lerp, linspace
from gunkit import Face, Field, beam, board, burst, capsule, cast, crack, ellipsoid, patina, skin_point, splinters, stud, torus, tuft, xturn, yturn
from hammer import anvil_sign, chain as links, gouge, rng, scorch, torn
from lowpoly import rod, sides
from rigkit import Detail, turn_z
from soldiers import arrow, bar, cloth, facing, oval, pipe, sheet, slab, soiled, solid, soot, stick, weigh

TAU = math.tau
PZ, RZ = 2.30, 1.27            # trunnion, slewing ring
WR, WX = .94, 1.22             # wheel radius and track
HY, HS = -2.06, 1.10           # neck of the beast, its size
FWD, UP, SIDE = V((0, -1, 0)), V((0, 0, 1)), V((1, 0, 0))
DOOR = V((-.20, 1.045, PZ))    # hinge of the fire door
LEVER = V((.30, .86, PZ + .30))
HAND = V((.66, .40, 1.78))     # elevation wheel
RAG = V((-.72, -.80, 3.13))

BONES = {
    "root": (V((0, 0, 0)), V((0, 0, .4)), None, FWD),
    "wheel_L": (V((WX, 0, WR)), V((WX + .3, 0, WR)), "root", UP),
    "wheel_R": (V((-WX, 0, WR)), V((-WX - .3, 0, WR)), "root", UP),
    "turret": (V((0, 0, RZ)), V((0, 0, RZ + .6)), "root", FWD),
    "handwheel": (HAND, HAND + V((.2, 0, 0)), "turret", UP),
    "rag_1": (RAG, RAG + V((0, -.03, -.36)), "turret", FWD),
    "rag_2": (RAG + V((0, -.03, -.36)), RAG + V((0, -.05, -.74)), "rag_1", FWD),
    "pitch": (V((0, 0, PZ)), V((0, -.6, PZ)), "turret", UP),
    "recoil": (V((0, -.9, PZ)), V((0, -1.5, PZ)), "pitch", UP),
    "breech_door": (DOOR, DOOR + V((0, 0, .3)), "recoil", FWD),
    "lever": (LEVER, LEVER + V((.10, .06, .26)), "recoil", FWD),
    "socket_muzzle": (V((0, -3.06, PZ)), V((0, -3.3, PZ)), "recoil", UP),
    "socket_smoke": (V((-.17, .74, PZ + 1.53)), V((-.17, .78, PZ + 1.75)), "recoil", FWD),
    "socket_breech": (V((0, 1.10, PZ)), V((0, 1.4, PZ)), "recoil", UP),
}


# ------------------------------------------------------------------ the beast
def boar():
    """Boar's head as a distance field: x, y = -forward, z; mouth axis = bore."""
    f = Field()

    def P(x, a, z):
        return (x, -a, z)
    f.cap(P(0, -.10, .02), P(0, .30, .07), .265, .265, .06)
    f.ell(P(0, .28, .15), (.28, .31, .26), .06)
    f.cap(P(0, .30, .315), P(0, .93, .318), .150, .104, .08)                       # long upper jaw
    f.ell(P(0, .99, .322), (.138, .048, .120), .025)                                # disc of the snout
    f.ell(P(.225, .32, -.05), (.115, .20, .20), .05)                               # jowl
    f.cap(P(.09, .55, .400), P(.250, .28, .375), .040, .058, .025)                  # angry brow
    f.cap(P(.185, .20, -.19), P(.090, .82, -.345), .088, .050, .05)                 # lower jaw
    f.ell(P(0, .85, -.345), (.120, .085, .060), .04)
    f.cap(P(.10, .92, .235), P(.205, .50, .135), .034, .050, .03)                   # lip, curled up
    f.cap(P(.215, .44, .11), P(.215, .42, -.15), .040, .045, .03)                   # corner of the mouth
    f.cut(lambda p: capsule(p, P(0, .16, -.03), P(0, 1.2, -.035), .185, .235), .02)
    f.cut(lambda p: ellipsoid(p, P(.215, .49, .305), (.050, .075, .038)), .015)
    f.cut(lambda p: ellipsoid(p, P(.054, 1.035, .328), (.026, .045, .040)), .01)

    def wrinkles(p):
        a = -p[:, 1]
        m = ((a > .50) & (a < .93) & (p[:, 2] > .25)).astype(float)
        import numpy as np
        return .010 * np.sin((a + .25 * np.abs(p[:, 0])) * TAU / .088) * m * np.clip((a - .50) * 12, 0, 1) * np.clip((.93 - a) * 12, 0, 1)
    f.warp.append(wrinkles)
    return f


def eyes(b, left, right):
    """Ember slits deep below the brow, slanting down towards the snout."""
    for s in sides(b):
        solid(b, [[V((.180 + x * .028, -.485 - y * .066 - x * .008, .303 - y * .020 + z * .019)) for y, z in ((-1, .3), (-.1, -1), (1, -.2), (.1, 1))] for x in (0, 1)], left if s == "L" else right, caps=(False, True), smooth=60)


def tusk(pc, n):
    """Brown at the root, pale towards the tip."""
    k = len(pc["v"])
    pc["dirt"] = [min(1, .28 + .95 * (i // n) * n / k) for i in range(k)]


def head(b, q, part="bronze"):
    """part: bronze = the casting, glow = eyes and throat (they light up before a shot)."""
    with b.at(T(0, HY, PZ) @ S(HS)):
        if part == "glow":
            eyes(b, "heat", "heat")
            yturn(b, 0, -.02, [(-.43, .245), (-.50, .150)], q.n(12, 8), "coal")
            # the true muzzle: heat-blued steel tube between the jaws
            yturn(b, 0, -.02, [(-.48, .150), (-.70, .150), (-.725, .174), (-.80, .172), (-.82, .114), (-.55, .108), (-.55, .002)] if not q.lo else [(-.30, .16), (-.80, .168), (-.80, .112), (-.60, .002)], q.n(13, 8), "temper",
                  mats=["temper", "temper", "temper", "steel", "dark", "rubber"] if not q.lo else ["temper", "steel", "rubber"], bright=(1, 3), smooth=40)
            soot(b, (0, -.84, -.02), .20, .6)
            return
        mouth = boar().cut_[0][0]
        import numpy as np

        def paint(c):
            a = -c[1]
            if a > .30 and mouth(np.array([[abs(c[0]), c[1], c[2]]]))[0] < .012 and a < .93 - .25 * abs(c[2]):
                return "dark"
            if a > .99 and abs(abs(c[0]) - .054) < .020 and abs(c[2] - .328) < .030:
                return "dark"
        cast(b, boar(), (-.46, -1.10, -.50), (.46, .08, .56), .023 if not q.lo else .035, q.n(880, 250), "bronze", paint)
        for s in sides(b):
            # lower tusks: long, iron-capped; the right one is broken off
            t = [(.150, -.700, -.270), (.255, -.765, -.120), (.335, -.780, .070), (.350, -.745, .250), (.305, -.700, .400)]
            r = [.050, .047, .039, .026, .003]
            if s == "R":
                t, r = t[:3] + [(.346, -.775, .125)], r[:3] + [.030]
            if q.lo:
                t, r = t[::2] if s == "L" else t[:3], r[::2] if s == "L" else r[:3]
            tusk(pipe(b, t, r, "ivory2", n=q.n(6, 4), caps=(False, s == "R"), smooth=70), q.n(6, 4))
            if not q.lo:
                with b.at(aim(t[1], t[2])):
                    turn_z(b, [(-.026, .048), (-.018, .060), (.034, .054)], 6, "brass", bright=(0,))
                tusk(pipe(b, [(.150, -.66, .175), (.235, -.70, .165), (.280, -.70, .255), (.265, -.665, .345)], [.036, .033, .022, .002], "ivory2", n=5, smooth=70), 5)
                for i, (x, y, z, h) in enumerate(((.035, -.935, -.262, .060), (.092, -.900, -.262, .050), (.130, -.800, -.245, .042), (.030, -.960, .205, -.055), (.080, -.935, .205, -.045), (.140, -.850, .190, -.050), (.165, -.580, .165, -.055), (.175, -.60, -.215, .05))):
                    w = .021
                    solid(b, [[V((x - w, y, z)), V((x, y - w, z)), V((x + w, y, z)), V((x, y + w, z))], [V((x, y, z + h))] * 4], "ivory2", smooth=20)
                    b.pieces[-1]["dirt"] = [.35] * 4 + [.95] * (len(b.pieces[-1]["v"]) - 4)
            # ears, laid back; the right one is notched
            e = V((.205, -.165, .330))
            tip = e + V((.235, .235, .185)) * (1 if s == "L" else .78)
            d = tip - e
            w = V((.02, -.5, .55)).normalized() * .105
            o = V((.62, -.50, -.45)).normalized()
            rows = [[e - w * .55, e - o * .050, e + w * .55], [e + d * .42 - w * .95, e + d * .42 - o * .055, e + d * .42 + w * .9], [tip - w * .05, tip, tip + w * .05]]
            sheet(b, rows, "bronze", e + d * .4 - o, t=.020, walls="LR", back="bronze", smooth=45)
            if s == "R" and not q.lo:
                stud(b, facing(e + d * .55 + o * .004, o), .020, "gun")
        if not q.lo:                                                                 # cheek beard, brow bristles and an old blow over the snout
            f = boar()
            for s in sides(b):
                for x, a, z, L, w, dx, dz in ((.30, .44, .20, .20, .085, .10, .30), (.34, .36, .09, .27, .110, .06, .06), (.34, .40, -.04, .28, .115, .06, -.06), (.32, .36, -.17, .26, .110, .02, -.16),
                                              (.24, .44, -.28, .24, .095, .0, -.20), (.14, .66, -.38, .20, .080, .0, -.30), (.20, .34, .42, .20, .070, .22, .45), (.12, .30, .44, .18, .065, .08, .55)):
                    p, n = skin_point(f, (x, -a, z))
                    tuft(b, p - n * .008, V((dx, 1, dz)) - n * (V((dx, 1, dz)).dot(n) * .80), L, w, .034, up=n, bend=.05, lying=True, tip=0)
            pts = [skin_point(f, c) for c in ((-.13, -.62, .44), (-.02, -.72, .48), (.10, -.80, .44))]
            gouge(b, [p for p, _ in pts], pts[1][1], .020, .005, "bronze")
        # bristles: a mane of cast locks around the neck and a crest that runs back along the barrel
        g = rng("mane")
        for ring, (y, r, n, L) in enumerate(((-.13, .262, 11, .26), (.00, .268, 13, .40), (.16, .262, 12, .42)) if not q.lo else ((.02, .27, 8, .42),)):
            for i in range(n):
                a = TAU * (i + .5 * ring) / n + g.uniform(-.08, .08)
                o = V((math.sin(a), 0, math.cos(a)))
                k = (1.10 if o.z > .2 else .85) * g.uniform(.80, 1.20)
                if ring == 0 and not q.lo and o.z < -.75:
                    continue
                tuft(b, o * (r - .012) + V((0, y - .14, .03)), V((0, 1, 0)) + o * (.07 if o.z > -.3 else .0) + V((-o.z, 0, o.x)) * g.uniform(-.10, .10), L * k * 1.12, .140 * (1 if not q.lo else 1.6), .042, up=o, bend=.02, lying=True, tip=i % 4 == 0)
        for i, y in enumerate((-.42, -.31, -.20, -.09, .02, .14, .26, .38) if not q.lo else (-.30, -.02, .28)):
            tuft(b, (0.012 * (-1) ** i, y, .385 - .30 * max(0, y + .10) ** 1.1 + (-.02 if y < -.3 else 0)), (.07 * (-1) ** i, 1, .62 - .4 * max(0, y)), (.24 + .06 * math.sin(i * 1.7)) * (1 if not q.lo else 1.3), .070, .085, up=(0, -.6, 1), bend=-.10)
        soot(b, (0, -.72, -.02), .42, .80)


def barrel(b, q):
    """Cast barrel from the furnace to the neck of the beast, all bands in front of the rings of the cradle."""
    n = q.n(15, 9)
    rows = [(.34, .345), (-.74, .318), (-.76, .352), (-.86, .352), (-.88, .320), (-1.12, .312), (-1.14, .342), (-1.22, .340), (-1.245, .288), (-1.84, .256), (-1.86, .296), (-1.94, .296), (-1.965, .262), (-2.16, .268)]
    if q.lo:
        rows = [(.34, .345), (-.74, .33), (-.80, .352), (-1.20, .335), (-1.26, .285), (-2.16, .27)]
    patina(yturn(b, 0, PZ, rows, n, "bronze", bright=(2, 5, 8) if not q.lo else (), smooth=32), n, rows)
    if q.lo:
        return
    for i in range(12):                                                              # relief: a band of flames
        a = TAU * (i + .5) / 12
        o = V((math.sin(a), 0, math.cos(a)))
        up = i % 2
        tuft(b, V((0, -.895 if up else -1.110, PZ)) + o * .308, (0, -1 if up else 1, 0), .215, .125, .036, up=o, fat=.35, lying=True)
    for s in (-1, 1):                                                                # lifting handles
        pipe(b, [(s * .07, -1.34, PZ + .27), (s * .09, -1.36, PZ + .36), (s * .09, -1.55, PZ + .36), (s * .07, -1.57, PZ + .25)], .024, "bronze", n=5, smooth=70)
    anvil_sign(b, aim((0, -1.72, PZ + .252), (0, -1.74, PZ + 1.25), up=(0, 1, 0)), .15, .016, "bronze")


# ------------------------------------------------------------------ furnace breech
def furnace(b, q):
    n = q.n(13, 9)
    rows = [(.28, .33), (.30, .397), (.365, .395), (.37, .375), (.86, .375), (.865, .407), (.955, .407), (.99, .350), (1.00, .215)]
    mats = ["bronze", "brass", "gun", "scorched", "gun", "brass", "gun", "scorched"]
    if q.lo:
        rows, mats = [(.28, .34), (.28, .39), (.96, .39), (1.00, .34), (1.00, .20)], ["brass", "scorched", "gun", "gun"]
    yturn(b, 0, PZ, rows, n, "scorched", mats=mats, bright=(1, 5) if not q.lo else (), smooth=32)
    top = V((-.10, .56, PZ + .34))
    chimney = [top, top + V((0, 0, .36)), top + V((-.07, .10, .66)), top + V((-.07, .165, 1.06))]
    pipe(b, chimney, [.100, .096, .096, .096], "gun", n=q.n(8, 5), smooth=60)
    with b.at(aim(chimney[2], chimney[3])):
        if q.lo:
            turn_z(b, [(.34, .10), (.40, .15), (.53, .135), (.50, .02)], 5, "gun", mats=["brass", "gun", "rubber"])
        else:
            turn_z(b, [(.03, .114), (.09, .114)], 8, "brass", bright=(0,))
            turn_z(b, [(.33, .096), (.37, .138), (.44, .138), (.45, .095), (.34, .080)], 8, "brass", mats=["brass", "brass", "gun", "rubber"], bright=(1,))
            for a in range(3):                                                       # rain hat on three stays
                t = TAU * a / 3
                stick(b, (.118 * math.cos(t), .118 * math.sin(t), .42), (.110 * math.cos(t), .110 * math.sin(t), .53), .009, "gun", n=3)
            turn_z(b, [(.520, .02), (.525, .168), (.605, .002)], 8, "gun", smooth=25)
    soot(b, chimney[3], .55, .8)
    soot(b, (0, 1.05, PZ + .16), .40, .6)
    if q.lo:
        return
    with b.at(T(*chimney[0])):
        turn_z(b, [(-.02, .150), (.035, .145), (.040, .10)], 9, "brass", bright=(0,))
    with b.at(aim(chimney[1], chimney[1] + V((0, 0, 1)))):                            # patched bend
        turn_z(b, [(-.03, .106), (.05, .108)], 8, "copper")
    # pressure gauge, safety valve, steam pipes
    c, d = V((.17, .70, PZ + .33)), V((.12, .62, .78)).normalized()
    stick(b, c, c + d * .10, .030, "brass", n=6)
    with b.at(aim(c + d * .10, c + d, up=(0, 0, 1))):
        turn_z(b, [(0, .070), (.010, .098), (.050, .092), (.040, .078), (.040, .002)], 10, "brass", mats=["brass", "brass", "dark", "canvas"], bright=(1,))
        b.add([V((-.006, -.016, .046)), V((.006, -.016, .046)), V((.040, .050, .046))], [[0, 1, 2]], "crimson")
        for a in (-120, -60, 0, 60, 120):
            t = math.radians(a + 90)
            p = V((math.cos(t), math.sin(t), 0))
            w = V((-p.y, p.x, 0)) * .005
            b.add([p * .070 - w + V((0, 0, .043)), p * .070 + w + V((0, 0, .043)), p * .050 + V((0, 0, .043))], [[0, 1, 2]], "dark")
    for s in (-1, 1):
        pipe(b, [V((s * .27, .44, PZ + .25)), V((s * .38, .40, PZ + .30)), V((s * .41, .24, PZ + .20)), V((s * .33, .10, PZ + .10))], .026, "copper", n=5, smooth=70)
    with b.at(T(-.26, .74, PZ + .27) @ R("Y", -40)):
        turn_z(b, [(0, .045), (.05, .045), (.06, .028), (.10, .030), (.110, .050), (.14, .012)], 6, "brass", bright=(3,))
    for s in (-1, 1):                                                                # frame of the draught slits, their glow is in door()
        o = V((s * math.sin(math.radians(78)), 0, math.cos(math.radians(78))))
        p = V((0, .61, PZ)) + o * .368
        slab(b, aim(p, p + o, up=(0, 0, 1)), .34, .215, .022, "gun")
    with b.bone("lever"):
        t = LEVER + V((.17, .12, .34))
        bar(b, [LEVER, LEVER.lerp(t, .5) + V((.02, 0, 0)), t], lambda i: V((.3, 1, 0)), .035, .016, "steel", bright=(0, 1))
        with b.at(T(*t)):
            turn_z(b, [(-.045, .012), (-.02, .040), (.02, .040), (.045, .004)], 7, "brass", smooth=70)
        with b.at(aim(LEVER - V((.02, .0, 0)), LEVER + V((.3, .9, 0)))):
            turn_z(b, [(-.06, .045), (.03, .045), (.04, .025)], 7, "gun", bright=(0,))


def door(b, q, glow=True):
    """Round fire door of cast iron: bars in front of the coals, hinge on the left, latch on the right."""
    if glow:
        yturn(b, 0, PZ, [(.955, .225), (.990, .002)], q.n(12, 8), "coal")
        for s in (-1, 1):
            o = V((s * math.sin(math.radians(78)), 0, math.cos(math.radians(78))))
            for k in range(3 if not q.lo else 1):
                p = V((0, .51 + .10 * k if not q.lo else .61, PZ)) + o * .395
                h = V((-o.z, 0, o.x)) * .070
                w = V((0, .019 if not q.lo else .07, 0))
                f = [p - h - w, p - h + w, p + h + w, p + h - w]
                b.add(f, [[0, 1, 2, 3] if (f[1] - f[0]).cross(f[2] - f[1]).dot(o) > 0 else [3, 2, 1, 0]], "heat")
    with b.bone("breech_door"):
        rows = [(1.012, .262), (1.050, .262), (1.064, .236), (1.060, .165), (1.030, .158)] if not q.lo else [(1.01, .25), (1.06, .25), (1.06, .16)]
        yturn(b, 0, PZ, rows, q.n(14, 8), "gun", mats=["brass", "brass", "gun", "gun"] if not q.lo else ["brass", "gun"], bright=(1, 2), smooth=35)
        for x in ((-.082, 0, .082) if not q.lo else (0,)):
            h = math.sqrt(.165 ** 2 - x * x) + .01
            beam(b, (x, 1.045, PZ - h), (x, 1.045, PZ + h), .024, .022, "dark", up=(0, 1, 0), ch=0, caps=(False, False))
        if q.lo:
            return
        beam(b, (-.16, 1.055, PZ + .0), (.16, 1.055, PZ + .0), .030, .018, "dark", up=(0, 1, 0), ch=0, caps=(False, False))
        for z in (-.15, .15):
            beam(b, (-.245, 1.060, PZ + z), (-.06, 1.072, PZ + z * 1.05), .018, .050, "gun", up=(0, 0, 1), ch=0)
        rod(b, (DOOR.x - .05, 1.05, PZ - .19), (DOOR.x - .05, 1.05, PZ + .19), .020, "brass", 6)
        beam(b, (.17, 1.072, PZ + .03), (.31, 1.085, PZ - .03), .020, .034, "steel", up=(0, 0, 1), ch=0)
        for i in range(8):
            a = TAU * (i + .5) / 8
            p = V((.214 * math.cos(a), 1.061, PZ + .214 * math.sin(a)))
            stud(b, aim(p, p + V((0, 1, 0))), .014, "steel", 4)


def gun(b, q=None):
    q = q or Detail()
    with b.bone("recoil"):
        barrel(b, q)
        head(b, q)
        furnace(b, q)


def maw(b, q=None):
    """Everything that glows before a shot: eyes and throat of the beast, fire door."""
    q = q or Detail()
    with b.bone("recoil"):
        head(b, q, "glow")
        door(b, q)


SAG = T(.02, -1.36, PZ - .26) @ R("X", 21) @ R("Y", -12) @ T(0, 1.30, -PZ)           # the front half with the head after the burst


def maw_broken(b):
    """After the burst: fire door flung open, coals bare, the last glow in the sagging head."""
    q = Detail()
    with b.bone("recoil"):
        with b.at(SAG):
            with b.at(T(0, HY, PZ) @ S(HS)):
                eyes(b, "glow_red", "dark")
                yturn(b, 0, -.02, [(-.48, .150), (-.70, .150), (-.725, .174), (-.80, .172), (-.82, .114), (-.55, .108), (-.55, .002)], 13, "temper", mats=["temper", "temper", "temper", "steel", "dark", "coal"], bright=(1, 3), smooth=40)
        yturn(b, 0, PZ, [(.955, .225), (.990, .002)], 12, "coal")
        with b.at(T(DOOR.x - .05, DOOR.y, PZ) @ R("Z", 118) @ R("X", 7) @ T(.05 - DOOR.x, -DOOR.y, -PZ)):
            door(b, q, False)


def gun_broken(b):
    """Burst barrel: the front with the head sags, torn bronze tongues around a white-hot bore."""
    q = Detail()
    with b.bone("recoil"):
        yturn(b, 0, PZ, [(.34, .345), (.10, .335), (-.74, .318), (-.76, .352), (-.86, .352), (-.88, .322)], 20, "bronze", bright=(3,), smooth=32)
        with b.at(T(0, -.86, PZ) @ R("X", 90)):
            burst(b, .322, .46, .80, 7, 3, "bronze", "gun", curl=1.35, t=.050, rows=5)
        yturn(b, 0, PZ, [(-.60, .24), (-1.04, .20), (-1.20, .13), (-1.20, .002)], 10, "coal", smooth=60)
        with b.at(SAG):
            yturn(b, 0, PZ, [(-1.42, .292), (-1.62, .268), (-1.84, .256), (-1.86, .292), (-1.94, .298), (-1.96, .262), (-2.16, .268)], 18, "bronze", bright=(3,), smooth=32)
            with b.at(T(0, -1.44, PZ) @ R("X", -90)):
                burst(b, .290, .36, .34, 7, 8, "bronze", "gun", curl=.9, t=.045, rows=4)
            yturn(b, 0, PZ, [(-1.50, .25), (-1.36, .18), (-1.36, .002)], 10, "coal", smooth=60)
            head(b, q)
        for a, e in (((.10, -.90, PZ - .30), (.14, -1.50, PZ - .52)), ((-.18, -.92, PZ - .25), (-.10, -1.50, PZ - .55))):      # last strips that hold the head
            bar(b, [a, V(a).lerp(V(e), .5) + V((0, 0, -.08)), e], lambda i: V((0, 0, -1)), .11, .04, "bronze", bright=(0, 1))
        furnace(b, q)
        soot(b, (0, -1.15, PZ), .75, .75)


# ------------------------------------------------------------------ wheels
def hub_frame(s):
    return T(WX, 0, WR) @ R("Y", 90)            # local +Z outwards; the right side comes from sides()


def rim(b, a0, a1, n, closed, seed=1):
    g = rng("rim", seed)
    prof = ((-.080, .760), (-.094, WR), (.094, WR), (.088, .892), (.080, .760))
    rings = []
    for i in range(n + 1):
        a = math.radians(lerp(a0, a1, i / n))
        k = 1 if closed and i in (0, n) else 1 + g.uniform(-.004, .004)
        rings.append([V((r * k * math.cos(a), r * k * math.sin(a), z)) for z, r in prof])
    return solid(b, rings, "oak", cols=["oak", "gun", "gun", "oak", "oak"], bcols=(2,), smooth=32, caps=(not closed, not closed))


def spoke(b, a, r0=.15, r1=.785, mat="oak", w=.062, L=1.0):
    d, e = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    rings = []
    for t, k in ((0, 1.0), (1, .74)):
        t *= L
        c = d * lerp(r0, r1, t) + V((0, 0, lerp(.055, 0, t)))
        rings.append([c - e * w * .55 * k, c + V((0, 0, w * .62 * k)), c + e * w * .55 * k, c - V((0, 0, w * .62 * k))])
    return solid(b, rings, mat, smooth=25, bcols=(1,))


def wheel(b, q, s, broken=False):
    """Oak wheel with iron tyre. The right one has been mended: a raw pole instead of a spoke, fishplates, a rope."""
    g = rng("wheel", s)
    with b.at(hub_frame(s)):
        if q.lo:
            rim(b, 0, 360, 14, True)
            for i in range(5):
                spoke(b, TAU * i / 5 + .2, w=.10)
            turn_z(b, [(-.14, .17), (.13, .20), (.28, .12), (.30, .002)], 6, "oak", mats=["oak", "gun", "brass"])
            return
        gap = (-148, 40)                       # the piece that is left, degrees; local x points down, y to the back
        if broken:
            rim(b, *gap, 13, False, 2)
            # the iron tyre has sprung off at one end
            a = math.radians(gap[1])
            p0, t0, r_ = V((math.cos(a), math.sin(a), 0)) * WR, V((-math.sin(a), math.cos(a), 0)), V((math.cos(a), math.sin(a), 0))
            pts = [p0 + t0 * x + r_ * y for x, y in ((-.05, 0), (.18, .06), (.36, .19), (.48, .38), (.50, .58))]
            bar(b, pts, lambda i: (r_ * (1 - i * .2) - t0 * i * .25), .19, .014, "gun", bright=(0, 2), ends=True)
            bar(b, [x - r_ * .016 for x in pts], lambda i: -(r_ * (1 - i * .2) - t0 * i * .25), .19, .002, "rust", bright=())
            for e, sg in ((gap[0], -1), (gap[1], 1)):
                a = math.radians(e)
                p = V((math.cos(a), math.sin(a), 0)) * .83
                splinters(b, p, V((-math.sin(a), math.cos(a), 0)) * sg, .085, .24, e, 5)
        else:
            rim(b, 0, 360, 19, True)
        for i in range(10):
            a = TAU * (i + .5) / 10
            deg = (math.degrees(a) + 180) % 360 - 180
            if broken and not gap[0] + 6 < deg < gap[1] - 4:
                L = g.uniform(.35, .7)
                spoke(b, a, L=L)
                d = V((math.cos(a), math.sin(a), 0))
                splinters(b, d * lerp(.15, .785, L * .97) + V((0, 0, .055 * (1 - L))), d, .042, .20, i, 4)
                continue
            if s == "R" and i == 6:             # the mended spoke
                d, e = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                pipe(b, [d * .16 + V((0, 0, .06)), d * .45 + V((0, 0, .055)) + e * .018, d * .80 + V((0, 0, .03))], [.034, .040, .032], "bristle", n=6, smooth=70)
                for t in (.30, .62):
                    with b.at(aim(d * t + V((0, 0, .058)), d + V((0, 0, .02)))):
                        turn_z(b, [(-.03, .050), (.03, .050)], 7, "gun", bright=(0,))
                continue
            spoke(b, a + g.uniform(-.02, .02))
        turn_z(b, [(-.14, .150), (.02, .205), (.11, .212), (.165, .208), (.17, .165), (.25, .142), (.30, .148), (.345, .070)], 9, "oak",
               mats=["oak", "oak", "gun", "gun", "oak", "brass", "brass"], bright=(2, 5), caps=(False, True), smooth=35)
        beam(b, (.11, .0, .325), (-.11, .0, .325), .022, .030, "steel", up=(0, 0, 1), ch=0)
        for i in range(5):                      # clamps over the joints of the felloes
            a = TAU * i / 5 + .02
            deg = (math.degrees(a) + 180) % 360 - 180
            if broken and not gap[0] + 6 < deg < gap[1] - 6:
                continue
            c = V((math.cos(a), math.sin(a), 0))
            slab(b, aim(c * .828 + V((0, 0, .079)), c * .828 + V((0, 0, 1)), up=c), .17, .115, .014, "gun")
        if s == "R":                            # fishplate and rope on the cracked felloe
            a0 = TAU * 6.5 / 10
            pts = [V((math.cos(a0 + x), math.sin(a0 + x), 0)) * .825 + V((0, 0, .100)) for x in (-.26, -.09, .09, .26)]
            bar(b, pts, lambda i: V((0, 0, 1)), .075, .022, "steel", bright=(0,), ends=True)
            for p in pts:
                stud(b, aim(p, p + V((0, 0, 1))), .020, "gun", 5)
            for x in (.34, .385, .43):
                c = V((math.cos(a0 + x), math.sin(a0 + x), 0))
                t = V((-c.y, c.x, 0))
                pipe(b, [c * r + V((0, 0, z)) + t * .01 * i for i, (r, z) in enumerate(((.745, -.09), (.745, .095), (.952, .11), (.952, -.11)))], .016, "bristle", n=4)
    soot(b, (WX, 0, .02), .42, .62)


def wheel_l(b, q=None):
    with b.bone("wheel_L"):
        wheel(b, q or Detail(), "L")


def wheel_l_broken(b):
    with b.bone("wheel_L"):
        wheel(b, Detail(), "L", True)
    with b.bone("root"):                                     # what has broken off lies beside it
        with b.at(T(1.72, .62, .085) @ R("X", 4) @ R("Z", 35) @ T(-.83, 0, 0)):
            rim(b, -24, 26, 4, False, 5)
            for e, sg in ((-24, -1), (26, 1)):
                a = math.radians(e)
                splinters(b, V((math.cos(a), math.sin(a), 0)) * .83, V((-math.sin(a), math.cos(a), 0)) * sg, .085, .20, e, 5)
        for x, y, a, L in ((1.55, -.35, 70, .52), (1.95, .10, 20, .40), (1.60, 1.25, -35, .46)):
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), .0))
            p = V((x, y, .035))
            beam(b, p, p + d * L, .062, .055, ch=0)
            splinters(b, p + d * L, d, .040, .16, x, 4)


# ------------------------------------------------------------------ carriage on the ground
TRAIL = [(-.66, .90), (-.66, 1.10), (.30, 1.16), (1.00, .98), (2.42, .36), (2.56, .12), (2.36, .02), (1.55, .36), (.60, .74), (.10, .82)]


def carriage(b, q):
    """Axle, two bracket cheeks of split timber, spades in the soil."""
    beam(b, (-1.06, 0, WR + .01), (1.06, 0, WR + .01), .24, .22, "oak", ch=.02, caps=(False, False))
    for s in sides(b):
        board(b, TRAIL if not q.lo else TRAIL[::2], .38, .55, "oak", ch=.022)
        if q.lo:
            continue
        # iron: shoe along the upper edge, bands, bolts
        X = .552
        line = [V((X, y, z)) for y, z in ((1.02, .945), (1.60, .695), (2.36, .355))]
        bar(b, line, lambda i: V((1, 0, 0)), .060, .012, "gun")
        for y0, z0, z1 in ((-.50, .90, 1.11), (.42, .79, 1.12), (1.32, .46, .84)):
            bar(b, [(X, y0, z1), (X + .002, y0 + .01, (z0 + z1) / 2), (X, y0 + .03, z0)], lambda i: V((1, 0, 0)), .085, .014, "gun")
            for z in (z1 - .05, z0 + .05):
                stud(b, facing((X + .012, y0 + .015, z), (1, 0, 0)), .024, "steel")
        for p in ((-.20, 1.02), (.80, .90), (1.95, .47)):
            stud(b, facing((X, *p), (1, 0, 0)), .030, "gun", 6)
        # drying cracks of old oak
        for y, z, L, sl in ((.05, .93, .62, -.02), (1.15, .78, .55, -.40), (-.45, 1.02, .30, .03)) if s == "L" else ((.25, 1.0, .5, -.05), (1.60, .58, .60, -.42)):
            crack(b, [(X - .001, y + L * t, z + sl * L * t + .012 * math.sin(t * 5)) for t in (0, .35, .7, 1)], (1, 0, 0), .020)
        # spade: iron blade with a rib, driven into the earth
        sheet(b, [[(.30, 2.44, .46), (.48, 2.46, .48), (.68, 2.44, .44)], [(.24, 2.58, .20), (.48, 2.62, .20), (.74, 2.58, .20)], [(.28, 2.72, -.06), (.48, 2.78, -.08), (.70, 2.72, -.06)]], "gun", (.48, 1.5, .2), t=.03, walls="LRT", back="gun", rim=.03, rsides="T", smooth=20)
        # axle arm and bands
        with b.at(T(0, 0, WR) @ R("Y", 90)):
            turn_z(b, [(.90, .138), (1.00, .138), (1.10, .080)], 7, "gun", bright=(0,))
        for y in (-.64,):                       # tow hooks in front
            pipe(b, [(.46, y, 1.0), (.46, y - .12, 1.0), (.46, y - .14, .88), (.46, y - .05, .88)], [.030, .028, .026, .010], "gun", n=4)
            slab(b, facing((.46, y - .018, 1.0), (0, -1, 0)), .13, .13, .020, "gun")
    # cross beams, step for the loader, slewing ring
    for p, w, h in (((-.5, 1.10), .20, .16), ((.40, 1.13), .20, .16)) if not q.lo else ():
        beam(b, (-.74, *p), (.74, *p), h, w, "oak", ch=.018)
    beam(b, (-.40, 2.20, .36), (.40, 2.20, .36), .16, .18, "oak", ch=.02, caps=(False, False))
    with b.at(T(0, 0, 0)):
        turn_z(b, [(1.10, .62), (1.12, .68), (1.21, .68), (1.25, .56)] if not q.lo else [(1.0, .60), (1.24, .66)], q.n(15, 8), "gun", mats=["gun", "gun", "brass"] if not q.lo else None, bright=(1,), smooth=30)
    if q.lo:
        return
    for i in range(10):
        a = TAU * (i + .5) / 10
        stud(b, T(.64 * math.cos(a), .64 * math.sin(a), 1.222), .022, "steel", 4)
    for i, y in enumerate((1.26, 1.47, 1.68)):  # boards to stand on
        z = 1.005 - (y - .95) * .435
        with b.at(T(0, y, z + .015) @ R("X", -23.5) @ R("Z", (2, -1, 3)[i])):
            b.box((.96 + .05 * i, .175, .040), "wood", bevel=0)
    # trail ring for the tow horse, chain between the hooks
    beam(b, (0, 2.20, .36), (0, 2.66, .16), .10, .09, "gun", ch=.012)
    torus(b, aim((0, 2.78, .13), (0, 2.90, 1.1)), .105, .026, 8, 3, "steel")
    links(b, [(-.46, -.77, .87), (-.34, -.82, .58), (-.04, -.86, .42), (.28, -.82, .56), (.46, -.77, .87)], L=.215, w=.120, r=.0185, mat="gun", n=5, fine=5)
    soot(b, (0, 2.6, .0), .55, .55)


def earth(b, q):
    """Dug soil at the spades and a sandbag wall, so that the recoil has something to push against."""
    g = rng("earth")
    n, rows = q.n(14, 8), []
    for r, h in ((1.0, -.03), (.80, .07), (.50, .20), (.16, .25)):
        rows.append([V((.98 * r * math.cos(t) * (1 + g.uniform(-.10, .10)), 2.52 + .44 * r * math.sin(t) * (1 + g.uniform(-.12, .12)), h * (1 + g.uniform(-.25, .25)) if h > 0 else h)) for t in (TAU * i / n for i in range(n))])
    solid(b, rows if not q.lo else rows[::2], "mud", caps=(False, True), smooth=50)
    bags = ((-.60, 2.68, .10, 8), (.05, 2.90, .09, -4), (.66, 2.68, .10, -14), (-.28, 2.80, .27, 3)) if not q.lo else ((0, 2.84, .14, 0),)
    for i, (x, y, z, a) in enumerate(bags):
        k = 1 if not q.lo else 2.6
        with b.at(T(x, y, z) @ R("Z", a) @ R("Y", 90) @ R("X", g.uniform(-4, 4))):
            solid(b, [oval(q.n(6, 5), t * .33 * k, rx, ry, cx=g.uniform(-.008, .008)) for t, rx, ry in ((-1, .045, .08), (-.55, .092, .160), (.60, .088, .155), (1, .04, .07))], ("canvas", "harness", "fur", "canvas")[i], caps=(True, True), smooth=70)
            b.pieces[-1]["dirt"] = [g.uniform(.02, .42) for _ in b.pieces[-1]["v"]]


def gabion(b, q, x, y, r=.31, h=.74):
    """Wicker basket full of earth."""
    n, m = q.n(12, 7), q.n(8, 2)
    with b.at(T(x, y, 0) @ R("X", 2) @ R("Y", -3)):
        rings = []
        for j in range(m):
            z = h * j / (m - 1)
            k = r * (.93 + .07 * math.sin(math.pi * j / (m - 1)))
            rings.append([V(((k + (.019 if (i + j) % 2 else -.019) * (not q.lo)) * math.cos(TAU * i / n), (k + (.019 if (i + j) % 2 else -.019) * (not q.lo)) * math.sin(TAU * i / n), z)) for i in range(n)])
        pc = solid(b, rings, "bristle", smooth=8)
        pc["dirt"] = [1 if (i // n + i % n) % 2 else .62 for i in range(len(pc["v"]))]            # woven: every second crossing lies behind
        turn_z(b, [(h - .05, r * .97), (h + .02, r * .7), (h + .07, r * .15)], n // 2, "mud", caps=(False, True), smooth=60)
        if not q.lo:
            for i in range(6):
                a = TAU * i / 6 + .05
                c = V((math.cos(a), math.sin(a), 0)) * (r + .004)
                stick(b, c + V((0, 0, .02)), c * 1.04 + V((0, 0, h + .09 + .03 * math.sin(i * 2.3))), .020, "oak", n=3, r2=.012)


def shell(b, q, m, L=.60, r=.090):
    with b.at(m):
        if q.lo:
            turn_z(b, [(0, r), (L * .6, r), (L, .01)], 5, "brass", mats=["brass", "steel"])
            return
        turn_z(b, [(0, r * 1.06), (L * .55, r), (L * .60, r * .92), (L * .80, r * .68), (L, r * .16)], 6, "brass", mats=["brass", "copper", "steel", "steel"], caps=(False, True), smooth=60)


def stores(b, q):
    """Ammunition rack, ramrod, water bucket, rope: what the crew needs within reach."""
    cx, cy = .98, 1.56
    for x, y in ((-.15, -.24), (.15, -.24), (.15, .02), (-.15, .26)) if not q.lo else ((0, -.2), (0, .1)):
        shell(b, q, T(cx + x, cy + y, .10) @ R("Z", 50 * x), r=.090 if not q.lo else .15)
    if q.lo:
        beam(b, (cx, cy - .45, .22), (cx, cy + .45, .22), .50, .30, "wood")
        return
    for z, h in ((.07, .05), (.36, .07)):
        for s in (-1, 1):
            beam(b, (cx + s * .30, cy - .46, z), (cx + s * .30, cy + .46, z + .01), .035, h, "oak", ch=0)
            beam(b, (cx - .31, cy + s * .42, z), (cx + .31, cy + s * .42, z), .035, h, "oak", ch=0, caps=(False, False))
    for x in (-1, 1):
        for y in (-1, 1):
            beam(b, (cx + x * .30, cy + y * .42, 0), (cx + x * .31, cy + y * .42, .46), .055, .055, "oak", ch=0)
    b.add([V((cx - .3, cy - .42, .098)), V((cx + .3, cy - .42, .098)), V((cx + .3, cy + .42, .098)), V((cx - .3, cy + .42, .098))], [[0, 1, 2, 3]], "wood")
    shell(b, q, T(1.20, .98 + .10, .085) @ R("Z", 24) @ R("X", -88))                   # one rolled off
    # ramrod on two hooks along the right cheek
    a, e = V((-.64, .36, 1.02)), V((-.64, 2.30, .19))
    stick(b, a, e, .020, "wood", n=6)
    with b.at(aim(a.lerp(e, -.10), e)):
        turn_z(b, [(0, .030), (.06, .072), (.17, .066), (.21, .03)], 7, "canvas", caps=(True, False), smooth=70)
    for t in (.18, .70):
        p = a.lerp(e, t)
        bar(b, [p + V((.085, 0, .03)), p + V((.02, 0, -.032)), p + V((-.035, 0, -.02)), p + V((-.040, 0, .035))], lambda i: V((-.5, 0, -1)), .035, .008, "gun", bright=())
    # bucket below the right axle
    with b.at(T(-.80, .34, .48) @ R("X", -3) @ R("Y", 4)):
        turn_z(b, [(0, .105), (.05, .112), (.085, .117), (.20, .131), (.235, .136), (.29, .140), (.22, .118), (.22, .002)], 7, "oak", mats=["oak", "gun", "oak", "gun", "oak", "oak", "lacquer"], smooth=35)
        pipe(b, [(-.137, 0, .26), (-.10, 0, .42), (0, 0, .49), (.10, 0, .42), (.137, 0, .26)], .008, "gun", n=3)
        stick(b, (0, 0, .48), (.02, -.10, .60), .010, "gun", n=3)
    # coil of rope on the trail
    for i, (z, r) in enumerate(((.012, .165),)):
        torus(b, T(.47, 1.86, .625 + z * .9) @ R("X", -23.5) @ R("Z", 30 * i) @ T(.0, .01 * i, 0), r, .034, 10, 3, "canvas")
    # arrows of the last raid
    arrow(b, V((-.47, -.55, 1.11)), V((-.25, -.75, .50)).normalized(), .42)


def body_root(b, q):
    carriage(b, q)
    earth(b, q)
    gabion(b, q, -1.02, 1.80, .34, .78)
    stores(b, q)
    with b.bone("wheel_R"):
        with b.mirrored():
            wheel(b, q, "R")


# ------------------------------------------------------------------ upper carriage
CHEEK = [(-.70, 1.36), (-.62, 1.66), (-.27, 2.30), (-.20, 2.45), (.20, 2.45), (.28, 2.28), (.48, 1.82), (.80, 1.62), (.84, 1.36)]


def upper(b, q):
    turn_z(b, [(1.265, .66), (1.34, .66), (1.36, .62), (1.36, .30)] if not q.lo else [(1.26, .64), (1.36, .64), (1.36, .3)], q.n(15, 8), "gun", mats=["gun", "gun", "scorched"] if not q.lo else None, bright=(0,), smooth=30)
    for s in sides(b):
        board(b, CHEEK if not q.lo else CHEEK[::2], .44, .58, "oak", ch=.020)
        if q.lo:
            continue
        X = .582
        for line in (((-.66, 1.40), (-.58, 1.66), (-.24, 2.28)), ((.25, 2.28), (.45, 1.84), (.76, 1.66))):      # iron along both edges
            bar(b, [V((X, y, z)) for y, z in line], lambda i: V((1, 0, 0)), .075, .014, "gun")
            for y, z in line[:2]:
                stud(b, facing((X + .014, y, z), (1, 0, 0)), .022, "steel")
        bar(b, [(X, -.58, 1.42), (X, .10, 1.42), (X, .78, 1.42)], lambda i: V((1, 0, 0)), .10, .014, "gun")
        for y in (-.35, .10, .55):
            stud(b, facing((X + .014, y, 1.42), (1, 0, 0)), .026, "gun", 6)
        # cap square: iron strap over the trunnion with two keys
        cap = [V((.51, .185 * math.cos(t), PZ + .185 * math.sin(t))) for t in linspace(math.pi * 1.06, -math.pi * .06, 7)]
        bar(b, [V((.51, -.30, 2.34))] + cap + [V((.51, .30, 2.34))], lambda i: V((0, 0, 1)) if i in (0, 8) else V((0, cap[i - 1].y, cap[i - 1].z - PZ)), .155, .026, "gun", bright=(0, 2))
        for y in (-.25, .25):
            with b.at(T(.51, y, 2.34)):
                turn_z(b, [(0, .032), (.05, .032), (.10, .016)], 5, "steel", bright=(0,), caps=(False, True))
        crack(b, [(X, .02, 2.05), (X, .05, 1.85), (X, .01, 1.62)], (1, 0, 0), .020)
        # stays of the shield
        for p, e in (((.51, -.30, 2.20), (.62, -.86, 2.82)), ((.51, -.60, 1.55), (.58, -.85, 1.72))):
            rod(b, p, e, .026, "gun", 6, caps=(False, False))
    if q.lo:
        sheet(b, [[(-.66, .55, 1.72), (-.66, .80, 1.72)], [(-.66, .55, 1.66), (-.66, .80, 1.66)]], "gun", (0, .6, 1.7))
        return
    beam(b, (-.45, -.52, 1.52), (.45, -.52, 1.52), .14, .18, "oak", ch=.016, caps=(False, False))
    beam(b, (-.45, .62, 1.47), (.45, .62, 1.47), .14, .14, "oak", ch=.016, caps=(False, False))
    # worm of the elevation gear under the toothed arc
    rod(b, (-.45, .0, PZ - .74), (HAND.x, .0, PZ - .74), .020, "steel", 6, caps=(False, False))
    with b.at(T(0, -.16, PZ - .735) @ R("X", -90)):
        turn_z(b, [(z * .053, .062 if z % 2 else .040) for z in range(7)], 5, "brass", smooth=15, caps=(True, True))
    for y in (-.20, .20):
        beam(b, (0, y, 1.35), (0, y, PZ - .69), .12, .05, "gun", up=(0, 1, 0), ch=0)
    # shaft housing between worm and handwheel
    beam(b, (.60, .0, PZ - .74), (.60, HAND.y, HAND.z), .05, .07, "gun", up=(1, 0, 0), ch=.01)
    # seat of the gunner on the right, foot rest below
    stick(b, (-.55, .56, 1.44), (-.70, .62, 1.60), .028, "gun", n=5)
    with b.at(T(-.72, .63, 1.60) @ R("X", 6)):
        solid(b, [oval(9, z, rx, ry) for z, rx, ry in ((-.004, .07, .07), (.055, .175, .155), (.022, .135, .120), (.014, .002, .002))], "harness", mats=["gun", "harness", "harness"], smooth=55)
    beam(b, (-.60, .30, 1.40), (-.84, .30, 1.38), .14, .03, "gun", ch=0)


def handwheel(b, q):
    with b.bone("handwheel"):
        m = T(*(HAND + V((.10, 0, 0)))) @ R("Y", 90)
        torus(b, m, .185, .021, q.n(12, 7), 3, "brass")
        if q.lo:
            return
        with b.at(m):
            turn_z(b, [(-.12, .034), (-.02, .036), (.0, .052), (.030, .044)], 6, "gun", bright=(2,), caps=(False, True))
            for i in range(4):
                a = TAU * i / 4 + .4
                beam(b, (.04 * math.cos(a), .04 * math.sin(a), 0), (.180 * math.cos(a), .180 * math.sin(a), 0), .026, .018, "gun", ch=0, caps=(False, False))
            stick(b, (.0, .185, .01), (.0, .185, .12), .020, "wood", n=6, caps=(False, True))


def panel(s):
    """Upper shield plate, rows top to bottom. Left: whole. Right: the upper corner is torn off and folded."""
    k = 1 if s == "L" else -1
    rows = [[(.27, -.80, 3.20), (.56, -.80, 3.17), (.84, -.74, 3.06), (1.02, -.62, 2.86)],
            [(.34, -.875, 2.86), (.62, -.870, 2.84), (.94, -.80, 2.76), (1.13, -.66, 2.64)],
            [(.385, -.915, 2.45), (.66, -.910, 2.44), (1.00, -.835, 2.42), (1.19, -.68, 2.38)],
            [(.385, -.910, 2.06), (.66, -.905, 2.05), (1.00, -.830, 2.05), (1.17, -.68, 2.08)]]
    if s == "R":
        rows[0][2], rows[0][3] = (.80, -.70, 2.93), (.90, -.62, 2.80)
        rows[1][3] = (1.06, -.70, 2.60)
        rows[2][1] = (.66, -.880, 2.46)                                             # dent
        rows[1][1] = (.60, -.850, 2.84)
        rows[3][3] = (1.12, -.62, 2.02)
    return [[V((k * x, y, z)) for x, y, z in r] for r in rows]


APRON = [[(-.66, -.72, 2.02), (-.44, -.845, 1.99), (-.40, -.865, 1.76), (.40, -.865, 1.76), (.44, -.845, 1.99), (.66, -.72, 2.02)], [(-.64, -.74, 1.74), (-.43, -.855, 1.72), (-.38, -.87, 1.62), (.38, -.87, 1.62), (.43, -.855, 1.72), (.64, -.74, 1.74)],
         [(-.60, -.72, 1.44), (-.40, -.82, 1.42), (-.34, -.84, 1.39), (.34, -.84, 1.38), (.40, -.82, 1.43), (.60, -.72, 1.44)]]


def shield(b, q):
    for s in ("L", "R"):
        rows = panel(s)
        k = 1 if s == "L" else -1
        if q.lo:
            sheet(b, [r[::3] if i else [r[0], r[2]] for i, r in enumerate(rows) if i != 2], "gun" if s == "L" else "scorched", (k * .6, 0, 2.5), walls="", back="dark", smooth=20)
            continue
        pc = sheet(b, rows, "gun" if s == "L" else "scorched", (k * .6, 0, 2.5), t=.038, rim=.050, rmat="gun", rsides="LRTB", walls="LRTB", back="scorched", lip=.014, smooth=28)
        scorch(pc, s, .62, 1.0)
        f = Face(rows, (k * .25, -1, .1))
        for u, v in ((.045, .05), (.045, .36), (.045, .68), (.045, .95), (.36, .955), (.68, .955), (.95, .94), (.955, .60), (.955, .30), (.36, .04), (.66, .045)):
            stud(b, f.frame(u, v, .012), .024, "steel" if (u + v) % .3 > .1 else "gun")
        # angle irons on the crew's side
        for v in (.42, .86):
            pts = [f.at(u, v, -.045)[0] for u in (.06, .5, .94)]
            bar(b, pts, lambda i, f=f, v=v: -f.at((.06, .5, .94)[i], v)[1], .070, .030, "scorched", bright=(0, 2))
    if q.lo:
        sheet(b, [[APRON[j][i] for i in (0, 2, 3, 5)] for j in (0, 2)], "scorched", (0, 0, 1.7), walls="", back="dark", smooth=20)
        sheet(b, [[(-.30, -.80, 3.28), (.30, -.80, 3.28)], [(-.34, -.85, 3.06), (.34, -.85, 3.06)]], "gun", (0, 0, 3), walls="", back="dark")
        cloth(b, [[V((x, -.84 - .03 * i, 3.12 - .36 * i)) for x in (-.84, -.43)] for i in range(3)], "oxblood", w=rag_w)
        return
    pc = sheet(b, APRON, "scorched", (0, 0, 1.7), t=.034, rim=.045, rmat="gun", rsides="LRTB", walls="LRTB", back="scorched", lip=.012, smooth=28)
    scorch(pc, 3, .55, .95)
    A = Face(APRON, (0, -1, 0))
    for u, v in ((.05, .08), (.17, .08), (.83, .08), (.95, .08), (.05, .92), (.28, .92), (.5, .92), (.72, .92), (.95, .92)):
        stud(b, A.frame(u, v, .010), .022, "steel")
    lintel = [[(-.30, -.795, 3.26), (0, -.805, 3.31), (.30, -.795, 3.26)], [(-.33, -.845, 3.065), (0, -.855, 3.065), (.33, -.845, 3.065)]]
    sheet(b, lintel, "gun", (0, 0, 3.1), t=.036, rim=.040, rmat="brass", rsides="TB", walls="LRTB", back="dark", lip=.012, smooth=28)
    for x in (-.26, .26):
        for z in (3.225, 3.105):
            stud(b, facing((x, -.850 + (z - 3.065) * .26, z), (0, -1, .25)), .024, "brass")
    L, K = Face(panel("L"), (.25, -1, .1)), Face(panel("R"), (-.25, -1, .1))
    anvil_sign(b, L.frame(.52, .40, .002), .36, .016, "brass")
    # the eye slit of the gunner with its sliding shutter
    m = K.frame(.40, .46, .002)
    slab(b, m, .36, .135, .030, "gun")
    slab(b, m @ T(0, 0, .0305), .29, .062, .002, "rubber", bright=False)
    slab(b, m @ T(-.135, 0, .030), .13, .115, .024, "steel")
    stud(b, m @ T(-.135, 0, .054), .020, "gun", 6)
    # claws of something large
    for i in range(3):
        pts = []
        for t in (0, .3, .65, 1):
            p, nr = K.at(.90 - .50 * t + .02 * i, .30 + .155 * i + .36 * t, .002)
            pts.append(p)
        gouge(b, pts, K.at(.6, .6)[1], .052, .010, "steel")
    # a plate of the last paladin, nailed over the hole
    m = L.frame(.70, .80, .004) @ R("Z", -11)
    with b.at(m):
        o = [(-.20, -.10), (.06, -.13), (.21, -.06), (.19, .10), (-.02, .125), (-.19, .09)]
        solid(b, [[V((x, y, 0)) for x, y in o], [V((x, y, .020)) for x, y in o], [V((x * .86, y * .80, .026)) for x, y in o]], "ivory", mats=["gold", "gold"], caps=(False, True), bright=(1,), smooth=15)
        b.pieces[-1]["mats"][-1] = b._mat("ivory2")
        for x, y in ((-.15, .06), (.15, -.04), (.14, .07), (-.14, -.07)):
            stud(b, T(x, y, .024), .018, "gun")
    # arrows
    for f, u, v, d in ((L, .22, .22, (.30, -.9, .28)), (L, .88, .30, (.1, -.95, .40)), (K, .24, .84, (-.35, -.9, .12)), (A, .10, .40, (-.1, -1, .30))):
        arrow(b, f.at(u, v)[0], V(d).normalized(), .40)
    # tongue of the torn corner
    sheet(b, torn([[(-.76, -.71, 2.96), (-.84, -.685, 2.89), (-.91, -.635, 2.80)], [(-.84, -.64, 3.00), (-.92, -.60, 2.93), (-.97, -.56, 2.84)], [(-.90, -.50, 2.98), (-.97, -.46, 2.91), (-1.00, -.44, 2.83)]], "B", .05, .04, (0, 1, 0), 4), "scorched", (-.7, -.3, 2.7), t=.03, walls="LRB", back="dark", smooth=25)
    rag(b)


def rag_w(p):
    t = min(1, max(0, (3.10 - p.z) / .74))
    return {"turret": max(0, 1 - t * 6), "rag_1": min(t * 6, 1) * (1 - max(0, min(1, t * 1.8 - .5))), "rag_2": max(0, min(1, t * 1.8 - .5))}


def rag(b):
    """Oxblood cloth thrown over the right plate, torn at the hem."""
    g = rng("rag")
    xs = linspace(-1, 1, 8)
    rows = []
    for j, v in enumerate((-.10, 0, .10, .36, .66, 1.0)):
        row = []
        for i, x in enumerate(xs):
            fold = .5 + .5 * math.sin(x * 7.3 + .9 * math.sin(x * 3) + v * .7)
            z = 3.145 - .80 * max(0, v) * (1 - .10 * x) - .12 * max(0, -v) * 6 + (g.uniform(-.13, .10) if v == 1 else 0) - .09 * abs(x)
            y = -.80 - .030 - .145 * min(1, max(0, v) * 2.2) - .045 * fold * min(1, v * 3) if v > 0 else (-.80 if v == 0 else -.74)
            row.append(V((-.64 + x * (.215 - .03 * v) - .02 * v, y, z)))
        rows.append(row)
    pc = cloth(b, rows, "oxblood", w=rag_w, t=.006)
    soiled(b, pc, lambda p: ((3.1 - p.z) / .85, .3 * math.sin(p.x * 31)))


def turret(b, q):
    with b.bone("turret"):
        upper(b, q)
        handwheel(b, q)
        shield(b, q)


# ------------------------------------------------------------------ cradle
def cradle(b, q):
    """Sleeve with trunnions, two rails for the recoil, springs, toothed arc."""
    with b.bone("pitch"):
        xturn(b, 0, PZ, [(-.66, .085), (-.63, .105), (.63, .105), (.66, .085)], q.n(10, 6), "steel", mats=["brass", "steel", "brass"], bright=(0, 2), caps=(True, True))
        n = q.n(15, 9)
        rows = [(.18, .352), (.17, .422), (.11, .425), (-.11, .425), (-.17, .422), (-.18, .352)]
        yturn(b, 0, PZ, rows if not q.lo else rows[::2], n, "gun", mats=["gun", "brass", "gun", "brass", "gun"] if not q.lo else None, bright=(1, 3), smooth=32)
        if q.lo:
            beam(b, (0, -1.40, PZ - .33), (0, .88, PZ - .35), .56, .10, "gun")
            return
        yturn(b, 0, PZ, [(-.700, .368), (-.715, .470), (-.680, .470), (-.680, .368)], 15, "gun", bright=(1,), smooth=20)          # mantlet behind the slot
        top = sheet(b, [[(x, -.655 + .10 * abs(x), PZ + z - .25 * abs(x) * (z > .5)) for x in (-.37, -.13, .13, .37)] for z in (.60, .34)], "gun", (0, 0, PZ + .4), t=.03, rim=.035, rsides="T", walls="LRT", back="scorched", smooth=25)
        scorch(top, "mantlet", .6, 1.0)
        # bed, rails and front guide
        for s in sides(b):
            beam(b, (.25, -1.44, PZ - .330), (.25, .90, PZ - .345), .11, .095, "scorched", ch=.014)
            rod(b, (.30, -1.50, PZ - .30), (.30, .92, PZ - .32), .030, "steel", 6)
            with b.at(aim((.30, -1.34, PZ - .30), (.30, -.76, PZ - .305))):            # recoil spring in front of the shield
                turn_z(b, [(.58 * i / 11, .066 if i % 2 else .042) for i in range(12)], 4, "gun", smooth=12, bright=range(0, 11, 2))
            for y in (-1.42, .84):
                with b.at(T(.30, y, PZ - .31) @ R("X", 90)):
                    turn_z(b, [(-.04, .060), (.04, .060)], 6, "brass", bright=(0,), caps=(True, True))
            for y in (-.10, .45):
                stud(b, facing((.306, y, PZ - .335), (1, 0, 0)), .022, "steel")
            # shoes of the barrel ring
            beam(b, (.27, -.15, PZ - .30), (.27, .15, PZ - .30), .12, .12, "gun", ch=0)
        yturn(b, 0, PZ, [(-1.33, .300), (-1.335, .352), (-1.41, .352), (-1.415, .300)], 14, "gun", bright=(1,), smooth=25)
        for y, z in ((-1.38, -.335), (.30, -.455), (.86, -.455)):
            beam(b, (-.28, y, PZ + z), (.28, y, PZ + z), .09, .10, "scorched", ch=0, caps=(False, False))
        # toothed arc of the elevation gear
        pts = [(math.sin(t), -math.cos(t)) for t in (math.radians(a) for a in linspace(-34, 34, 7))]
        rows = [[V((x, p * r, PZ + z * r)) for p, z in pts] for x, r in ((.045, .50), (.045, .655), (-.045, .655), (-.045, .50))]
        sheet(b, rows, "brass", (0, 0, PZ), walls="LR", t=.0, smooth=20)
        for i in range(8):
            a = math.radians(-30 + 8.6 * i)
            with b.at(T(0, .655 * math.sin(a), PZ - .655 * math.cos(a)) @ R("X", math.degrees(a))):
                solid(b, [[V((x * .045, y * w, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((.004, .020), (-.026, .012))], "brass", caps=(False, True), bright=(0,), smooth=10)


def body(b, q=None):
    q = q or Detail()
    with b.bone("root"):
        body_root(b, q)
    turret(b, q)
    cradle(b, q)


def far(b):
    q = Detail(True)
    body(b, q)
    gun(b, q)
    maw(b, q)
    wheel_l(b, q)


PARTS = {"body": body, "gun": gun, "gun_broken": gun_broken, "maw": maw, "maw_broken": maw_broken, "tyre_l": wheel_l, "tyre_l_broken": wheel_l_broken}
