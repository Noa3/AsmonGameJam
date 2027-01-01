"""Steam lancer (ENM-GRUNT), 2.8 m. The idea: a jousting knight melted together with a locomotive.

The breast is the front of a small locomotive: smokebox ring, round fire door with a grate, coals behind it, cow-catcher
below. A horned frog-mouth helm sits low in the boiler; spoked driving wheels with coupling rods turn the hips. The lance is a
steam ram: its rear cylinder lies under the armpit, the striped shaft shoots out of the vamplate. One horn is broken off, the
right knee is patched with boiler plate and chain, the left shoulder carries the heavier jousting plate (grandguard).

steam_lancer.glb: skinned meshes on one rig, all of them can light up alone (`tell_color`)
  body                        everything but the weapons
  shield, shield_broken       hide both when the shield is lost and drop steam_lancer_shield.glb instead
  lance, lance_broken         lance with vamplate and pennant; the broken one ends in splinters
steam_lancer_lod1.glb: one mesh `lancer_far` on the same bones (shield and lance included; scale their sockets to 0 to hide them).
Bones carry the names of the player mechs: root, pelvis, spine_lower, spine_upper, neck, head, shoulder / upper_arm / forearm /
hand / thigh / shin / foot / toe .L .R, and
  hock.L .R          metatarsus between shin and foot, the extra joint of the digitigrade leg
  socket_lance_R     grip of the lance in the right fist: bone Y = thrust direction
  pile               sliding shaft of the lance (child of socket_lance_R). Bone Y = thrust: +PILE_STROKE to strike, -PILE_COCK to load
  socket_shield_L    shield mount: +Z of the shield model runs along the bone, its face looks along bone Z
  door               fire door, hinge on its right edge: turn it about bone Y, 0 to -110 degrees, to open the fire
  pennant_1, pennant_2, rag_L, rag_R, rag_B1, rag_B2, rag_F   cloth
  mantle_1, mantle_2  cloth on the crown of the helm
  socket_smoke       mouth of the stack: bone Y = direction of the smoke
Bind pose: symmetric, arms bent forward. The file shows the charge (`charge()`), only as a pose in the node transforms.
steam_lancer_shield.glb: origin at the grip plate, face towards -Y, upright along +Z.
"""
import math

import numpy as np
from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, superellipse
from lowpoly import limb, sides, socket_matrix, stud
from rigkit import Detail, Pose, chain, conrod, gash, ram, skinned, spokeless_hub, turn_z, wheel
from soldiers import arrow, bar, bellows, bent, cloth, facing, moved, oval, pipe, put, rivets, sheet, slab, soiled, solid, soot, stick, turn, weigh

IR, DK, GN, BR, ST, CU, LE = "old_plate", "dark", "gun", "brass", "steel", "copper", "harness"
PILE_STROKE, PILE_COCK = .42, .20

# ------------------------------------------------------------------ joints of the left side, frames, bones
HIP, KNEE, HOCK, FOOT = V((.275, .06, 1.40)), V((.375, -.33, .985)), V((.395, .285, .535)), V((.405, .03, .150))
SHO, ELB, WRI = V((.555, .03, 2.05)), V((.715, .19, 1.735)), V((.665, -.235, 1.655))
TL, SL, HL = (KNEE - HIP).length, (HOCK - KNEE).length, (FOOT - HOCK).length
UL, FL = (ELB - SHO).length, (WRI - ELB).length
TH, SH, HK = limb(HIP, KNEE), limb(KNEE, HOCK), limb(HOCK, FOOT)
UA, FA = limb(SHO, ELB), limb(ELB, WRI)
HF = FA @ T(0, 0, -FL)
GRIP = V((0, 0, -.100))                                       # middle of the closed fist in the frame of the hand
FT = T(FOOT.x, FOOT.y, 0) @ R("Z", 8) @ S(1.24, 1.20, 1)
TOE = FT @ V((0, -.10, .085))
LEAN = 8
BO = T(0, .07, 1.93) @ R("X", 90 + LEAN)                      # boiler: x = left, y = up, z = forward
HD = T(0, -.215, 2.275) @ R("X", 9) @ S(1.12)                 # helm, z = up
HINGE = V((-.262, 0, .385))                                   # fire door, in the boiler frame
AX = .535                                                     # the lance passes between boiler and arm
LG = V((AX, (HF @ GRIP).y, (HF @ GRIP).z))
LANCE = T(*LG) @ R("X", 90)                                   # +Z = thrust, +Y = up (written for the left, mirrored)
STACK0 = BO @ V((.215, .330, -.155))
STACK1 = STACK0 + V((.035, .075, .50))
FD = (WRI - ELB).normalized()
SHIELD_N = (V((1, 0, 0)) - FD * FD.x).normalized()
SHIELD_UP = (V((0, 0, 1)) - SHIELD_N * SHIELD_N.z).normalized()
SHIELD_C = ELB + FD * .30 + SHIELD_N * .165


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .3)), None, fwd),
         "pelvis": (V((0, .06, 1.40)), V((0, .06, 1.50)), "root", fwd),
         "spine_lower": (V((0, .06, 1.50)), V((0, .06, 1.66)), "pelvis", fwd),
         "spine_upper": (V((0, .06, 1.66)), HD @ V((0, .02, -.06)), "spine_lower", fwd),
         "neck": (HD @ V((0, .02, -.06)), HD @ V((0, .02, 0)), "spine_upper", fwd),
         "head": (HD @ V((0, .02, 0)), HD @ V((0, .02, .32)), "neck", fwd)}
    left = {"shoulder": (V((.36, .03, 2.06)), SHO, "spine_upper", fwd), "upper_arm": (SHO, ELB, "shoulder", fwd),
            "forearm": (ELB, WRI, "upper_arm", up), "hand": (WRI, WRI + FD * .14, "forearm", up),
            "thigh": (HIP, KNEE, "pelvis", fwd), "shin": (KNEE, HOCK, "thigh", fwd), "hock": (HOCK, FOOT, "shin", fwd),
            "foot": (FOOT, TOE, "hock", up), "toe": (TOE, FT @ V((0, -.34, .03)), "foot", up)}
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
        b[f"rag_{s}"] = (m @ V((.34, .20, 1.50)), m @ V((.46, .32, .98)), "pelvis", fwd)
    g = MIRROR @ LG
    b["socket_lance_R"] = (g, g + V((0, -.2, 0)), "hand.R", up)
    b["pile"] = (g + V((0, -.30, 0)), g + V((0, -1.9, 0)), "socket_lance_R", up)
    p = MIRROR @ LANCE
    b["pennant_1"] = (p @ V((0, -.04, 1.36)), p @ V((0, -.11, 1.02)), "pile", up)
    b["pennant_2"] = (p @ V((0, -.11, 1.02)), p @ V((0, -.20, .68)), "pennant_1", up)
    b["mantle_1"] = (HD @ V((0, .06, .30)), HD @ V((0, .30, .31)), "head", up)
    b["mantle_2"] = (HD @ V((0, .30, .31)), HD @ V((0, .62, .27)), "mantle_1", up)
    b["socket_shield_L"] = (SHIELD_C, SHIELD_C + SHIELD_UP * .2, "forearm.L", SHIELD_N)
    b["door"] = (BO @ (HINGE - V((0, .1, 0))), BO @ (HINGE + V((0, .1, 0))), "spine_upper", BO.to_3x3() @ V((0, 0, 1)))
    b["rag_B1"] = (V((0, .32, 1.50)), V((0, .44, 1.22)), "pelvis", fwd)
    b["rag_B2"] = (V((0, .44, 1.22)), V((0, .54, .86)), "rag_B1", fwd)
    b["rag_F"] = (V((0, -.52, 1.30)), V((0, -.50, .98)), "spine_upper", fwd)
    b["socket_smoke"] = (STACK1, STACK1 + (STACK1 - STACK0).normalized() * .15, "spine_upper", fwd)
    return b


BONES = bone_table()
SHIELD_AT = socket_matrix(BONES, "socket_shield_L")
LANCE_R = MIRROR @ LANCE


def outline(secs, n=2.3):
    """Plate surface around a limb: f(angle, z, off), 0 front, 90 outside. secs: (z, rx, front, back[, cx, cy])."""
    return body_surf([(s[0], *s) for s in secs], n=n)


def patch(f, angles, zs, off=0.0):
    """Net on `outline`: zs = rows, each a number or a function of the share across the plate."""
    n = len(angles) - 1
    return [[f(a, z(i / n) if callable(z) else z, off) for i, a in enumerate(angles)] for z in zs]


# ------------------------------------------------------------------ boiler
PROF = [(-.52, .09), (-.505, .215), (-.44, .325), (-.36, .374), (-.35, .398), (-.285, .398), (-.275, .380), (-.02, .402), (-.01, .425), (.055, .425),
        (.065, .403), (.265, .394), (.275, .434), (.372, .434), (.395, .410)]
PZ, PR = zip(*PROF)


def on(a, z, o=0.0):
    """Point of the boiler skin: a in degrees from the top towards its left, z forward."""
    r, a = float(np.interp(z, PZ, PR)) + o, math.radians(a)
    return V((r * math.sin(a), r * math.cos(a), z))


def out(a):
    return V((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))


def boiler(b, q):
    n = q.n(18, 9)
    with b.bone("spine_upper"), b.at(BO):
        rows = PROF + [(.395, .322), (.362, .310), (.356, .250), (.325, .244)]
        mats = [DK, IR, IR, BR, BR, BR, GN, BR, BR, BR, GN, DK, DK, BR, GN, DK, GN, DK]
        if q.lo:
            keep = (0, 2, 3, 7, 11, 12, 13, 14, 15, 18)
            rows, mats = [rows[i] for i in keep], [IR, IR, GN, GN, DK, DK, BR, GN, DK]
        solid(b, [oval(n, z, r, r) for z, r in rows], GN, mats=mats, bright=(4, 9, 13) if not q.lo else (5,), smooth=40)
        m = q.n(12, 6)
        b.add([V((.246 * math.cos(math.tau * k / m), .246 * math.sin(math.tau * k / m), .330)) for k in range(m)] + [V((0, 0, .345))], [[k, (k + 1) % m, m] for k in range(m)], "coal")
        if not q.lo:
            for i in range(14):                                         # bolts of the smokebox ring
                a = 360 / 14 * (i + .5)
                stud(b, aim(on(a, .395, -.044), on(a, .395, -.044) + V((0, 0, 1))), .0160, ST if i % 5 else BR, 5)
            for z in (-.318, .022):
                for i in range(9):
                    a = 40 * i + (12 if z > 0 else 30)
                    stud(b, facing(on(a, z), out(a)), .0115, GN, 5)
            # a plate from another boiler, bolted over a hole beside the neck
            A = (-82, -68, -54, -40)
            sheet(b, [[on(a + (2 if z < .1 else 0), z, .006) for a in A] for z in (.255, .165, .078)], CU, (0, 0, .16), t=.008, walls="LRTB", smooth=40)
            rivets(b, q, [facing(on(a, z, .006), out(a)) for a, z in ((-79, .24), (-60, .243), (-43, .24), (-79, .095), (-61, .092), (-42, .095))], .0095, GN)
        for s in sides(b):                                              # ember ribs in both flanks
            A = (66, 84, 102, 120)
            sheet(b, [[on(a, z, .003) for a in (A if not q.lo else A[::3])] for z in (-.035, -.262)], "coal", (0, 0, -.15), walls="")
            for i in range(q.n(5, 2)):
                z = -.045 - i * q.n(.052, .12)
                bar(b, [on(a + 5 * math.sin(i * 2.1), z + .010 * math.sin(a * .05 + i), .030 * max(0, math.sin(math.pi * k / 3)) ** .5 + .004) for k, a in enumerate((60, 82, 104, 126))][:: q.n(1, 3)],
                    lambda k: out((60, 82, 104, 126)[k * q.n(1, 3)]), .030, .016, IR if i % 2 else GN)
            bar(b, [on(a, z) for a, z in ((62, -.275), (93, -.275), (124, -.275))], lambda k: out((62, 93, 124)[k]), .022, .020, GN)
            # shoulder root: a flanged pipe that carries the arm
            m = T(.335, .03, 2.055) @ R("Y", 90)
            with b.at(BO.inverted(), m):
                turn_z(b, [(0, .150), (.060, .150), (.072, .128), (.072, .100), (.20, .092)], q.n(9, 6), GN, mats=[GN, BR, BR, DK], bright=(1,))
        fittings(b, q)
        soot(b, (0, .30, .40), .20, .55)
        soot(b, (0, .0, -.50), .26, .5)
        soot(b, (.22, .36, -.16), .20, .7)
    with b.bone("door"), b.at(BO):
        fire_door(b, q)
    with b.bone("spine_lower"):                                         # bearing ring and waist bellows
        if not q.lo:
            turn_z_at(b, (0, .06, 0), [(1.47, .175), (1.475, .235), (1.515, .240), (1.525, .200)], q.n(12, 7), GN)
    bellows(b, (0, .06, 1.42), (0, .06, 1.47), (0, .06, 1.53), .185, .185, q.n(12, 6), q.n(3, 1), ("pelvis", "spine_lower"), deep=.014)


def turn_z_at(b, p, rows, n, mat, **k):
    with b.at(T(*p)):
        return turn_z(b, rows, n, mat, **k)


def fire_door(b, q):
    """Round cast door: rim, bent grate bars like a row of teeth, hinge straps, latch."""
    n = q.n(16, 8)
    solid(b, [oval(n, z, r, r) for z, r in ((.366, .246), (.398, .246), (.406, .236), (.406, .190), (.398, .178), (.372, .172))][:: q.n(1, 2)], GN,
          mats=[GN, GN, GN, BR, DK] if not q.lo else None, bright=(1, 3), smooth=35)
    xs = (-.125, -.075, -.025, .030, .082, .130) if not q.lo else (-.09, .0, .09)
    for i, x in enumerate(xs):
        h = math.sqrt(.182 ** 2 - x * x)
        bow = (.0, .012, .004, -.020, .010, .0)[i] if not q.lo else 0           # the heat has bent two of them
        w = q.n(.0115, .018)
        pts = [(x, h, .382), (x + bow, h * .3, .392 + .006 * (i % 2)), (x + bow * .7, -h * .35, .394), (x, -h, .382)]
        solid(b, [[V((px + sx * w, py, pz + sz * w)) for sx, sz in ((-1, 0), (0, -1), (1, 0), (0, 1))] for px, py, pz in pts[:: q.n(1, 3)]], DK, bcols=(2, 3) if i % 2 else (3,), smooth=20)
    if q.lo:
        return
    bar(b, [(-.176, .012, .404), (0, .006, .412), (.176, .012, .404)], lambda i: V((0, 0, 1)), .026, .014, GN, bright=(0, 1))
    for y in (.125, -.125):                                             # hinge straps to the right edge
        pts = [(HINGE.x - .010, y, .402), (-.20, y * .98, .416), (-.10, y * .92, .412)]
        bar(b, pts, lambda i: V((0, 0, 1)), .040, .012, IR, bright=(0, 2))
        with b.at(T(HINGE.x, y - .032, .402) @ R("X", -90)):
            turn_z(b, [(0, .002), (0, .017), (.064, .017), (.064, .002)], 7, GN, bright=(1,))
        rivets(b, q, [T(x, y * .96, .416) for x in (-.155, -.115)], .010, ST)
    with b.at(T(.222, .0, .404) @ R("Z", -24)):                          # latch with a brass knob
        slab(b, T(0, 0, 0), .050, .070, .018, GN)
        stick(b, (0, 0, .016), (.0, .105, .030), .0095, ST, n=5, r2=.008)
        with b.at(T(0, .110, .030)):
            turn_z(b, [(-.020, .003), (-.012, .017), (.010, .017), (.020, .003)], 7, BR, smooth=70)
    for i in range(5):
        a = math.radians(50 + 32 * i) if i < 3 else math.radians(215 + 40 * (i - 3))
        stud(b, T(.213 * math.cos(a), .213 * math.sin(a), .406), .0105, GN, 5)


def fittings(b, q):
    """What stands on the boiler: brass steam dome, whistle, the crooked diamond stack, the hatch with the gauge behind."""
    with b.at(T(0, .385, -.175) @ R("X", -90)):
        rows = [(-.02, .128), (.015, .122), (.028, .102), (.085, .100), (.125, .082), (.150, .048), (.160, .001)]
        turn_z(b, rows if not q.lo else [rows[0], rows[3], rows[5], rows[6]], q.n(10, 6), BR, mats=[GN, BR, BR, BR, BR, BR] if not q.lo else None, bright=(1,), smooth=50)
    inv = BO.inverted()
    with b.at(inv @ aim(STACK0, STACK1, up=(0, -1, 0))):
        L = (STACK1 - STACK0).length
        rows = [(-.10, .092), (.010, .088), (.020, .066), (.24, .060), (.255, .078), (.275, .078), (.345, .125), (.385, .128), (L - .01, .092), (L, .080), (.40, .050)]
        mats = [GN, BR, DK, BR, BR, IR, IR, IR, GN, "rubber"]
        if q.lo:
            keep = (0, 3, 6, 7, 9)
            rows, mats = [rows[i] for i in keep] + [(.40, .02)], [DK, IR, IR, IR, "rubber"]
        # crushed on one side by an old hit
        rings = [[V((x * (1 - .20 * max(0, x / .13) * (.30 < z < .47)), y, z + (.016 * math.sin(3 * i) if z > .46 else 0))) for i, (x, y, _) in enumerate(oval(q.n(12, 6), z, r, r))] for z, r in rows]
        solid(b, rings, IR, mats=mats, bright=(4, 7, 8), smooth=35)
        soot(b, (0, 0, L), .20, .85)
        if not q.lo:
            for a in (30, 150, 270):                                     # stays that hold the patched crown
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                bar(b, [(.082 * c, .082 * s, .262), (.126 * c, .126 * s, .33), (.133 * c, .133 * s, .385), (.098 * c, .098 * s, L - .012)], lambda i, c=c, s=s: V((c, s, 0)), .018, .008, ST, bright=())
    if q.lo:
        sheet(b, [[(-.12, .10, -.500), (.12, .10, -.500)], [(-.12, -.06, -.500), (.12, -.06, -.500)]], "coal", (0, 0, 0), walls="")
        return
    # rear hatch: a small grate over the coals
    with b.at(T(0, .0, -.502) @ R("Y", 180)):
        solid(b, [oval(12, z, r, r) for z, r in ((-.03, .200), (.022, .194), (.026, .140), (.006, .134))], IR, bright=(1,), smooth=35)
        b.add([V((.136 * math.cos(math.tau * k / 9), .136 * math.sin(math.tau * k / 9), .008)) for k in range(9)], [list(range(9))], "coal")
        for i in range(4):
            y = -.084 + i * .056
            h = math.sqrt(.142 ** 2 - y * y)
            bar(b, [(-h, y, .024), (0, y + .006 * (-1) ** i, .030), (h, y, .024)], lambda k: V((0, 0, 1)), .026, .012, GN)
        for i in range(6):
            a = math.radians(60 * i + 20)
            stud(b, T(.166 * math.cos(a), .166 * math.sin(a), .026), .0095, ST, 5)
    for a in (28, 100, 172, 244, 316):                                  # seams of the rear dome, one strap is new
        P = [on(a, z, .003) for z in (-.492, -.44, -.362)]
        nr = [(out(a) * k + V((0, 0, -1))).normalized() for k in (.35, 1.1, 2.6)]
        bar(b, P, lambda i, nr=nr: nr[i], .040, .007, CU if a == 244 else IR, bright=(0, 2), smooth=40)
        stud(b, facing(P[1].lerp(P[2], .5) + (nr[1] + nr[2]).normalized() * .006, nr[1] + nr[2]), .0125, ST, 5)
    with b.at(T(.235, .235, -.452) @ R("Y", 196) @ R("X", 20)):          # pressure gauge, the needle in the red
        turn_z(b, [(-.06, .030), (-.005, .030), (0, .062), (.030, .062), (.036, .054), (.028, .050), (.028, .001)], 8, BR, mats=[GN, BR, BR, BR, BR, "glass"], bright=(3,))
        sheet(b, [[(-.004, -.01, .031), (.004, -.01, .031)], [(.026, .038, .031), (.030, .036, .031)]], DK, (0, 0, 0), walls="")
    with b.at(T(-.13, .375, -.235) @ R("X", -90)):                       # whistle with its lever
        turn_z(b, [(-.02, .022), (.050, .018), (.056, .030), (.066, .030), (.072, .020), (.084, .032), (.165, .032), (.180, .014), (.195, .001)], 6, BR, mats=[GN, BR, BR, BR, DK, BR, BR, BR], bright=(5,))
    hose_to_lance(b, q)


def hose_to_lance(b, q):
    """Steam hose from the boiler to the rear of the lance; it follows both ends."""
    inv = BO.inverted()
    a, e = BO @ on(-118, -.33, -.01), LANCE_R @ V((.0, .070, -.62))
    pts = bezier([a, a + V((-.10, .10, -.02)), (a + e) / 2 + V((-.06, .20, .0)), e + V((.0, .05, .09)), e], 2)
    w = {0: .0, 1: 1.0}
    pc = pipe(b, [inv @ p for p in pts], .026, "rubber", n=6, smooth=60)
    u, v = inv @ a, inv @ e
    weigh(b, pc, lambda p: {"spine_upper": 1 - w_(p, u, v), "socket_lance_R": w_(p, u, v)})
    for p, c in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        with b.bone("spine_upper" if p is pts[0] else "socket_lance_R"), b.at(aim(inv @ p, inv @ c)):
            turn_z(b, [(-.02, .036), (.030, .036), (.036, .027)], 6, BR, bright=(0,))


def w_(p, a, e):
    d = e - a
    t = min(1, max(0, (p - a).dot(d) / d.length_squared))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ cow-catcher, hips, cloth
def catcher(b, q):
    """Plough of iron slats below the door; two are bent, one is gone."""
    top = lambda u: V((.255 * u, -.352 - .030 * (1 - abs(u)), 1.625 + .030 * abs(u)))
    foot = lambda u: V((.315 * u, -.700 + .335 * abs(u) ** 1.15, 1.215 + .095 * abs(u)))
    us = [-1 + .2 * i for i in range(11)] if not q.lo else [-.66, 0, .66]
    nr = lambda u: V((.75 * u, -1, .35))
    with b.bone("spine_upper"):
        if not q.lo:
            sheet(b, [[top(u) + V((0, .055, -.005)) for u in (-1, 0, 1)], [foot(u) + V((0, .10, .03)) for u in (-1, 0, 1)]], "rubber", (0, .5, 1.4), walls="")
            sheet(b, [[top(u) + V((0, .030, -z)) for u in (-.8, 0, .8)] for z in (.050, .105)], "coal", (0, .5, 1.5), walls="")
        else:
            sheet(b, [[top(u) + V((0, .03, 0)) for u in (-1, 0, 1)], [foot(u) + V((0, .05, .01)) for u in (-1, 0, 1)]], DK, (0, .5, 1.4), walls="")
        for i, u in enumerate(us):
            if i == 7 and not q.lo:
                continue
            k = {3: .030, 8: -.026}.get(i, 0) if not q.lo else 0
            p = [top(u), top(u).lerp(foot(u), .5) + V((k, .030 + abs(k), -.012)), foot(u) + V((k * .6, .006, .010))]
            bar(b, p, lambda j, u=u: nr(u), q.n(.034, .060), .020, GN if i % 3 else IR, bright=(0, 1) if i % 2 else (1,), smooth=30)
        bar(b, [top(u) + V((0, -.006, .012)) for u in (-1.06, -.5, 0, .5, 1.06)], lambda j: nr((-1, -.5, 0, .5, 1)[j]), .050, .030, IR, bright=(0, 2), ends=True)
        bar(b, [foot(u) + V((0, -.012, 0)) for u in (-1.05, -.62, -.30, 0, .30, .62, 1.05)][:: q.n(1, 2)], lambda j: nr((-1, -.6, -.3, 0, .3, .6, 1)[j * q.n(1, 2)]) + V((0, 0, -.5)), .062, .040, GN, bright=(0, 2), ends=True, smooth=20)
        if not q.lo:
            for u in (-.95, -.45, .45, .95):
                stud(b, facing(top(u) + V((0, -.010, .012)), nr(u)), .0140, ST, 4)
            for u in (-.80, -.42, .42, .80):
                stud(b, facing(foot(u) + V((0, -.016, .004)), nr(u)), .0125, ST, 6)
            for s in (-1, 1):                                            # stays back to the boiler
                stick(b, foot(s * .9) + V((0, .03, 0)), V((s * .20, -.16, 1.47)), .016, DK, n=5)
            # coupling chain with its hook, the locomotive part that no knight has
            chain(b, [foot(0) + V((.012, -.040, .030)), foot(0) + V((.03, -.055, -.075)), foot(0) + V((.05, -.045, -.150))], .024, .056)
        soot(b, (0, -.36, 1.56), .16, .5)
    # torn strip of the caparison between the knees
    W = {"rag_F": 1}
    rows = [[foot(u * .44) + V((0, .035, .010)) for u in (-1, -.35, .3, 1)]]
    for z, k, bite in ((.16, .46, (0, .0, .01, 0)), (.32, .40, (.02, -.03, .05, -.02))):
        rows.append([V((.315 * u * k + .012 * math.sin(z * 20 + u * 3), -.650 + .10 * z + .025 * math.sin(u * 4 + z * 9), 1.215 - z + e)) for u, e in zip((-1, -.35, .3, 1), bite)])
    pc = cloth(b, rows, "oxblood", lambda p: W)
    soiled(b, pc, lambda p: ((1.24 - p.z) / .36, .5 + .5 * math.sin(p.x * 30)))


def hips(b, q):
    with b.bone("pelvis"):
        solid(b, [[V((x * w, .06 + y * d, z)) for x, y in ((-.7, -1), (.7, -1), (1, -.6), (1, .6), (.7, 1), (-.7, 1), (-1, .6), (-1, -.6))] for z, w, d in ((1.265, .10, .10), (1.31, .165, .15), (1.43, .175, .165), (1.455, .15, .14))], DK, caps=(True, True), bright=(1,), smooth=20)
        for s in sides(b):
            with b.at(T(.12, HIP.y, HIP.z) @ R("Y", 90)):
                turn_z(b, [(0, .118), (.050, .118), (.058, .100)], q.n(12, 6), GN, bright=(0,), caps=(False, True))
        # belt with a mail curtain behind it
        C = lambda a, z, r: V((*superellipse(a, r * 1.10, r, r, 2.1), z)) + V((0, .06, 0))
        A = (100, 125, 152, 180, 208, 235, 260) if not q.lo else (100, 150, 210, 260)
        sheet(b, [[C(a, z, .262) for a in A] for z in (1.512, 1.452)], LE, (0, .06, 1.5), t=.010, walls="B")
        mail = [[C(a, z - .030 * (i % 2) * (z < 1.3), r) for i, a in enumerate(A)] for z, r in ((1.478, .268), (1.37, .288), (1.25, .306))[:: q.n(1, 2)]]
        sheet(b, mail, "mail", (0, .06, 1.4), walls="", back="mail", smooth=75)
        if not q.lo:
            with b.at(facing(C(180, 1.482, .275), (0, 1, 0))):
                slab(b, T(0, 0, 0), .085, .075, .016, BR)
            for a in (118, 145, 215, 240):
                stud(b, facing(C(a, 1.482, .272), C(a, 0, 1) - V((0, .06, 0))), .012, BR, 5)
    caparison(b, q)


def caparison(b, q):
    """Horse cloth of oxblood wool: hangs from the belt around the back, torn to points, one side burnt short."""
    A = [84, 97, 112, 126, 142, 158, 172, 188, 203, 218, 233, 248, 262, 276] if not q.lo else [84, 125, 158, 188, 222, 276]
    low = [1.02, .86, .97, .80, .92, .74, .86, .70, .90, .84, 1.05, .96, 1.16, 1.10] if not q.lo else [.98, .84, .78, .74, .90, 1.12]
    rows = []
    for v in ((0, .22, .5, .78, 1) if not q.lo else (0, .5, 1)):
        r = []
        for i, a in enumerate(A):
            z = lerp(1.465, low[i], v)
            k = .285 + .215 * v ** 1.1 + .030 * math.sin(i * 2.4) * v
            x, y = superellipse(a, k * 1.12, k, k * 1.08, 2.0)
            r.append(V((x, y + .07, z)))
        rows.append(r)

    def w(p):
        a = math.degrees(math.atan2(p.x, p.y - .07))                     # 0 = back, + = left
        t = min(1, max(0, (1.45 - p.z) / .20))
        s = min(1, max(0, (abs(a) - 25) / 45))
        side = "rag_L" if a > 0 else "rag_R"
        d = min(1, max(0, (1.26 - p.z) / .22))
        return {"pelvis": 1 - t, side: t * s, "rag_B1": t * (1 - s) * (1 - d), "rag_B2": t * (1 - s) * d}
    pc = cloth(b, rows, "oxblood", w, t=.006)
    soiled(b, pc, lambda p: ((1.46 - p.z) / .74, .5 + .5 * math.cos(math.degrees(math.atan2(p.x, p.y - .07)) / 15 * 2.4)))
    if not q.lo:                                                         # brass hem bells are long gone, three rings hold the cloth
        for a in (100, 150, 205, 250):
            x, y = superellipse(a, .300 * 1.12, .300, .315, 2.0)
            with b.bone("pelvis"), b.at(facing(V((x, y + .07, 1.452)), (x, y, 0))):
                turn_z(b, [(0, .024), (.010, .024), (.012, .014), (.002, .013)], 7, BR, bright=(1,))


# ------------------------------------------------------------------ helm
def prow(n, z, rx, rf, rb):
    """Ring that comes to a keel in front and stays round behind."""
    o = []
    for i in range(n):
        a = 360 / n * i
        x, y = superellipse(a, rx, rf, rb, 1.38 if a < 90 or a > 270 else 2.1)
        o.append(V((x, y, z)))
    return o


def helm(b, q):
    """Frog-mouth helm: the lower plate juts out like a prow, the eyes burn in the gap above it. Ox horns, one broken."""
    n = q.n(18, 8)
    with b.bone("neck"), b.at(HD):
        turn_z(b, [(-.10, .150), (-.03, .160)], q.n(10, 6), LE)
    with b.bone("head"), b.at(HD):
        low = [(-.050, .160, .175, .165), (.030, .178, .222, .172), (.100, .175, .272, .167), (.146, .164, .300, .160), (.151, .150, .276, .147), (.110, .135, .22, .135)]
        solid(b, [prow(n, *r) for r in (low if not q.lo else [low[0], low[2], low[3], low[5]])], GN, mats=[GN, GN, IR, BR, DK] if not q.lo else [GN, GN, DK], bright=(3,), smooth=32)
        solid(b, [prow(n, *r) for r in ((.08, .130, .192, .132), (.200, .130, .196, .132))], "rubber", smooth=50)
        top = [(.186, .142, .216, .150), (.204, .146, .222, .153), (.250, .134, .188, .147), (.292, .100, .130, .116), (.318, .050, .060, .062), (.326, .002, .004, .004)]
        solid(b, [prow(n, *r) for r in (top if not q.lo else [top[0], top[2], top[3], top[5]])], GN, mats=[IR, GN, GN, GN, GN] if not q.lo else None, bright=(0,), smooth=40)
        for s in (-1, 1):                                                # eyes: hot slits, lower towards the keel
            A = (9, 24, 42, 62) if not q.lo else (8, 62)
            up = lambda a: V((*superellipse(a * s, .132, .200, .135, 1.38), 0))
            sheet(b, [[up(a) + V((0, 0, z + .010 * (a / 62))) for a in A] for z in (.180, .153)], "glow_red", (0, 0, .165), walls="")
        # comb from the brow to the nape, notched by a blow
        line = [(-.222, .206, .004), (-.196, .258, .020), (-.132, .306, .026), (-.065, .330, .010), (-.020, .336, .030), (.060, .318, .028), (.118, .270, .020), (.146, .205, .006)]
        solid(b, [[V((-.010, y, z - .012)), V((.010, y, z - .012)), V((.0045, y * 1.01, z + h)), V((-.0045, y * 1.01, z + h))] for y, z, h in line[:: q.n(1, 3)]], BR, bcols=(2,), caps=(True, True), smooth=25)
        if not q.lo:
            for i in range(5):                                           # breaths on the right cheek glow from inside
                a = -(28 + 9 * i)
                p = V((*superellipse(a, .177, .250, .17, 1.38), .070 - .004 * i))
                with b.at(facing(p, (math.sin(math.radians(a)) * 1.3, -math.cos(math.radians(a)), .25))):
                    b.add([V((-.0055, -.026, .002)), V((.0055, -.026, .002)), V((.0055, .024, .002)), V((-.0055, .024, .002))], [[0, 1, 2, 3]], "heat")
            # left cheek: bolted reinforcing plate of the tournament helm
            rows = [[V((*superellipse(a, rx + .008, rf + .010, rb + .008, 1.38), z)) for a in (14, 34, 56, 80)] for z, rx, rf, rb in ((.128, .168, .290, .163), (.060, .178, .244, .170), (-.010, .170, .195, .167))]
            sheet(b, rows, IR, (0, 0, .06), t=.009, walls="LRTB", smooth=30)
            rivets(b, q, [facing(rows[j][i] + V((.004 * (1 if i else 0), -.004, 0)), rows[j][i] - V((0, 0, .06))) for j, i in ((0, 0), (0, 2), (2, 1), (2, 3))], .010, ST)
            for a in (100, 140, 180, 220, 260):
                p = V((*superellipse(a, .177, .24, .171, 2.1), .020))
                stud(b, facing(p, (p.x, p.y, 0)), .010, GN, 5)
        horn = [((.128, .020, .190), .050), ((.205, .030, .205), .049), ((.295, .012, .245), .042), ((.362, -.045, .318), .031), ((.380, -.120, .412), .018), ((.355, -.195, .500), .002)]
        for s in (1, -1):
            pts = horn if s > 0 else horn[:3] + [((.322, -.006, .272), .038)]
            P = [V((x * s, y, z)) for (x, y, z), _ in pts]
            keep = range(len(pts)) if not q.lo else ((0, 2, 4, 5) if s > 0 else (0, 3))
            pc = pipe(b, [P[i] for i in keep], [pts[i][1] for i in keep], "ivory2", n=q.n(7, 4), caps=(False, True), smooth=65)
            pc["dirt"] = [min(1, .20 + max(0, abs((b.matrix.inverted() @ V(p)).x) - .17) * 3.6) for p in pc["v"]]       # dark at the root
            with b.at(aim(P[0] - (P[1] - P[0]) * .4, P[1])):
                if not q.lo:
                    turn_z(b, [(0, .066), (.022, .064), (.030, .052), (.052, .052), (.058, .046)], 10, GN, mats=[GN, GN, BR, BR], bright=(1, 2))
            if s < 0 and not q.lo:                                       # splintered end of the lost horn
                c, d = P[-1], (P[-1] - P[-2]).normalized()
                for a, h in ((20, .050), (110, .024), (200, .036), (290, .016)):
                    with b.at(aim(c, c + d), R("Z", a)):
                        solid(b, [[V((.030, -.016, -.004)), V((.030, .016, -.004)), V((.012, 0, -.004))], [V((.024, -.002, h)), V((.024, .002, h)), V((.021, 0, h))]], "ivory2", smooth=10)
        soot(b, (0, -.25, .17), .10, .4)


def mantle(b, q):
    """Mantling of a tournament helm: torn red cloth that streams from the crown over the boiler."""
    us = (0, .16, .34, .52, .70, .86, 1) if not q.lo else (0, .5, 1)
    vv = (-1, -.52, -.08, .42, 1) if not q.lo else (-1, 0, 1)
    rows = []
    for j, v in enumerate(vv):
        L = (.50, .68, .47, .62, .40)[j] if not q.lo else (.48, .60, .42)[j]
        r = []
        for i, u in enumerate(us):
            s = u * L
            w = .075 + .17 * u ** .7
            r.append(V((v * w + .030 * math.sin(s * 9 + 1) * u, .045 + s, .318 - .035 * abs(v) - .17 * abs(v) ** 1.6 * u ** .6 + .040 * math.sin(s * 12 + v * 2.2) * u - .05 * u)))
        rows.append(r)

    def wt(p):
        t, d = (min(1, max(0, (p.y - x) / .16)) for x in (.07, .28))
        return {"head": 1 - t, "mantle_1": t * (1 - d), "mantle_2": t * d}
    with b.bone("mantle_1"), b.at(HD):
        pc = cloth(b, rows, "oxblood", wt, t=.005)
        soiled(b, pc, lambda p: (min(1, p.y / .62), .5 + .5 * math.sin(p.y * 12 + 2)))


def collar(b, q):
    """Rolled neck ring, and on the left side the high guard plate of a jousting armour."""
    with b.bone("spine_upper"):
        m = T(0, -.195, 2.215) @ R("X", 7)
        with b.at(m):
            n = q.n(16, 8)
            solid(b, [oval(n, z, r, r * 1.10, r, 0, 0) for z, r in ((-.04, .262), (.018, .246), (.040, .262), (.060, .250), (.056, .228), (.0, .215))][:: q.n(1, 2)], GN, mats=[GN, BR, BR, BR, DK] if not q.lo else [GN, BR], bright=(2,), smooth=45)
            A = (38, 62, 86, 112, 140) if not q.lo else (38, 86, 140)
            zt = lambda t: .215 + .045 * math.sin(math.pi * t) - .03 * t
            rows = [[V((*superellipse(a, r, r * 1.14, r, 2.1), lerp(-.01, zt(i / (len(A) - 1)), v))) for i, a in enumerate(A)] for v, r in ((1, .318), (.5, .292), (0, .262))]
            sheet(b, rows, IR, (0, 0, .05), t=.012, rim=q.n(.018, 0), rmat=BR, rsides="TLR", walls="TLR" if not q.lo else "", back=DK, smooth=40)
            if not q.lo:
                rivets(b, q, [facing(rows[1][i] + (rows[1][i] - V((0, 0, rows[1][i].z))).normalized() * .002, (rows[1][i].x, rows[1][i].y, 0)) for i in (1, 2, 3)], .012, BR)


# ------------------------------------------------------------------ shoulders and arms
def pauldron(b, q, s):
    """Left: large grandguard in oxide red with a rolled brass rim. Right: three narrow iron lames with rail spikes."""
    x, y, z = SHO
    k = 1.13 if s == "L" else .97
    D = outline([(z - .28 * k, .155 * k, .165 * k, .165 * k, x + .03, y), (z - .17 * k, .188 * k, .198 * k, .195 * k, x + .025, y), (z - .03 * k, .205 * k, .218 * k, .212 * k, x + .010, y),
                 (z + .085 * k, .180 * k, .190 * k, .190 * k, x - .010, y), (z + .150 * k, .115 * k, .125 * k, .125 * k, x - .030, y), (z + .178 * k, .030, .032, .032, x - .045, y)], n=2.2)
    A = [-52, -18, 16, 52, 90, 128, 165, 202, 238] if not q.lo else [-52, 20, 90, 160, 238]
    inn = (x, y, z - .05)
    with b.bone(f"shoulder.{s}"):
        if s == "L":
            low = lambda t: z - .105 * k + .055 * abs(2 * t - 1) ** 2 - .05 * math.exp(-((t - .30) / .16) ** 2)
            sheet(b, patch(D, A, [z + .178 * k, z + .145 * k, z + .070 * k, z - .02 * k, low][:: q.n(1, 2)], .012), "oxide", inn, t=.016, rim=q.n(.022, 0), rmat=BR, rsides="BLR", walls="BLR", back=DK, smooth=50)
            b.pieces[-1]["dirt"] = [(1, .72, .9, .55, .82)[i % 5] for i in range(len(b.pieces[-1]["v"]))]
            for i, o in enumerate((-.004, -.016) if not q.lo else (-.010,)):
                z0, z1 = z - (.085 + .085 * i) * k, z - (.195 + .080 * i) * k
                sheet(b, patch(D, A[1 + i:-1 - i], [z0, lambda t, z1=z1: z1 + .03 * abs(2 * t - 1) ** 2], o), GN if i == 0 else IR, inn, t=.012, walls="B", rim=q.n(.014, 0), rsides="B", smooth=50)
            if not q.lo:
                with b.at(facing(D(38, z + .03, .014), D(38, z + .03, 1) - D(38, z + .03, 0), up=(.15, 0, 1))):        # patch over an old lance hit
                    slab(b, T(0, 0, 0), .120, .095, .012, GN)
                    rivets(b, q, [T(u * .046, v * .034, .010) for u in (-1, 1) for v in (-1, 1)], .0095, ST)
                for a in (-35, 5, 65, 125, 185, 225):
                    stud(b, facing(D(a, z + .10 * k, .014), D(a, z + .1, 1) - D(a, z + .1, 0)), .0135, BR, 6)
                for zz in (.066, .036, .008):                            # claw marks across the paint
                    gash(b, [(54, zz + .022), (72, zz), (88, zz - .030)], lambda a, h: (D(a, z + h * k, .013), D(a, z + h * k, 1) - D(a, z + h * k, 0)), .0075, n=3)
        else:
            spans = [(z + .178 * k, z + .150 * k, z + .020 * k, .010), (z + .030 * k, None, z - .095 * k, -.002), (z - .080 * k, None, z - .200 * k, -.014)] if not q.lo else [(z + .178 * k, None, z - .03, .006), (z - .02, None, z - .19 * k, -.010)]
            for i, (z0, zm, z1, o) in enumerate(spans):
                zz = [z0] + ([zm, (zm + z1) / 2 + .02] if zm else []) + [lambda t, z1=z1: z1 + .045 * abs(2 * t - 1) ** 2]
                sheet(b, patch(D, A[i:len(A) - i], zz, o), (GN, IR, GN)[i], inn, t=.013, rim=q.n(.016, 0), rsides="B", walls="BLR", back=DK if i == 2 else None, smooth=50)
            for i, a in enumerate((18, 62, 106, 150) if not q.lo else (62,)):                     # rail spikes, driven through from inside; one is snapped off
                p, d = D(a, z + .095 * k, .004), (D(a, z + .095 * k, 1) - D(a, z + .095 * k, 0)).normalized()
                d = (d + V((0, 0, .75))).normalized()
                h = .145 if i != 2 else .050
                with b.at(aim(p - d * .02, p + d)):
                    w = .019
                    solid(b, [[V((x_ * w * f, y_ * w * f, h_)) for x_, y_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h_, f in ((0, 1), (h * .55, .90), (h, .10 if i != 2 else .8))], IR, bright=(1,), caps=(False, True), smooth=10)
                    if not q.lo:
                        turn_z(b, [(.012, .036), (.026, .032), (.028, .020)], 6, GN, bright=(0,))


def arm(b, q, s):
    with b.bone(f"upper_arm.{s}"), b.at(UA):
        spokeless_hub(b, q, R("Y", 90), .098, -.10, .085)
        stick(b, (0, 0, -.04), (0, 0, -UL + .03), .060, DK, n=q.n(8, 5), r2=.052)
        C = outline([(-.34, .080, .084, .084), (-.24, .092, .098, .096), (-.10, .088, .094, .094)])
        sheet(b, patch(C, (-50, -10, 35, 85, 135, 180) if not q.lo else (-50, 30, 100, 180), (-.17, -.24, lambda t: -.325 + .03 * abs(2 * t - 1))[:: q.n(1, 2)]), GN if s == "R" else IR, (0, 0, -.24), t=.010, rim=q.n(.012, 0), rsides="TB", walls="TB", smooth=50)
        if not q.lo:
            ram(b, q, (-.035, .078, -.08), (-.025, .074, -UL + .01), .021, n=6)
    bellows(b, UA @ V((0, 0, -UL + .06)), ELB, FA @ V((0, 0, -.06)), .070, .070, q.n(9, 5), q.n(2, 1), (f"upper_arm.{s}", f"forearm.{s}"), mat=LE)
    with b.bone(f"forearm.{s}"), b.at(FA):
        if not q.lo:                                                     # elbow cop: cup and a fan to the outside
            with b.at(aim((0, .030, .012), (0, .20, .070))):
                turn_z(b, [(.0, .088), (.040, .084), (.070, .058), (.078, .030), (.150, .003)], 8, IR, mats=[IR, GN, BR, ST], bright=(0, 2, 3), smooth=30)
        L = FL
        st = [(-.050, .064), (-.075, .080), (-.20, .088), (-L + .085, .076), (-L + .060, .074), (-L + .015, .104), (-L - .010, .110), (-L - .006, .094), (-L + .04, .066)]
        rows = st if not q.lo else [st[1], st[3], st[6], st[8]]
        solid(b, [oval(q.n(10, 5), z, r, r * 1.05) for z, r in rows], GN, mats=[DK, GN, IR, LE, GN, BR, BR, DK] if not q.lo else [GN, GN, DK], bright=(1, 5), smooth=45)
        if not q.lo:
            bar(b, [(.052, -.082, -.085), (.056, -.094, -.20), (.048, -.082, -L + .095)], lambda i: V((.5, -1, 0)), .046, .016, IR, bright=(0, 2), ends=True)
            for z in (-.13, -.27):                                       # buckled straps
                solid(b, [oval(10, z + d, .0915 - .0035 * (z < -.2), .096 - .004 * (z < -.2)) for d in (-.014, .014)], LE)
                with b.at(facing((.084, .030, z), (1, .3, 0))):
                    slab(b, T(0, 0, .002), .030, .036, .010, BR)
        if s == "L" and not q.lo:                                        # trunnion that carries the shield
            a, e = V((0, 0, -.30)), FA.inverted() @ (SHIELD_C + SHIELD_N * .012)
            with b.at(aim(a.lerp(e, .45), e)):
                h = (e - a).length * .55
                turn_z(b, [(0, .056), (h * .48, .052), (h * .5, .064), (h * .74, .064), (h * .76, .050)], 8, GN, mats=[GN, BR, BR, BR], bright=(1,))
            solid(b, [oval(10, z, .099, .104) for z in (-.335, -.265)], IR, bright=(0,))
    with b.bone(f"hand.{s}"), b.at(HF):
        with b.at(R("Z", 90 if s == "L" else 0)):
            fist(b, q if s == "R" else Detail(True))                     # the left one hides behind the shield


def fist(b, q):
    """Iron gauntlet closed around a bar along local X."""
    with b.at(S(1.16)):
        solid(b, [[V((x * w, y * d - .002, z)) for x, y in ((-.7, -1), (.7, -1), (1, -.5), (1, .6), (.7, 1), (-.7, 1), (-1, .6), (-1, -.5))] for z, w, d in ((.010, .036, .034), (-.030, .046, .038), (-.074, .047, .036), (-.088, .040, .028))[:: q.n(1, 3)]], DK, caps=(False, True), bright=(1,), smooth=25)
        if q.lo:
            solid(b, [[V((x * .044, y, z)) for x, y, z in ((-1, -.045, -.06), (1, -.045, -.06), (1, .02, -.06), (-1, .02, -.06))], [V((x * .044, y, z)) for x, y, z in ((-1, -.035, -.135), (1, -.035, -.135), (1, .025, -.125), (-1, .025, -.125))]], DK, caps=(False, True))
            return
        for i in range(4):
            x, w = -.0345 + i * .023, .0105
            o = [(-.036, -.066), (-.046, -.104), (-.022, -.136), (.018, -.132), (.034, -.100)]
            inn = [(-.014, -.070), (-.020, -.100), (-.010, -.112), (.006, -.110), (.014, -.098)]
            solid(b, [[V((x + w, oy, oz)), V((x - w, oy, oz)), V((x - w, iy, iz)), V((x + w, iy, iz))] for (oy, oz), (iy, iz) in zip(o, inn)], GN, caps=(False, True), bcols=(0,) if i % 2 else (), smooth=20)
        solid(b, [[V((-.046 + x * .013, y + dy * .013, z)) for x, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, z in ((.022, -.040), (.030, -.080), (.008, -.118))], GN, caps=(True, True), smooth=20)
        bar(b, [(-.040, -.040, -.030), (0, -.046, -.034), (.040, -.040, -.030)], lambda i: V((0, -1, 0)), .046, .010, IR, bright=(0, 2))


# ------------------------------------------------------------------ legs
def leg(b, q, s):
    X = R("Y", 90)
    with b.bone(f"thigh.{s}"), b.at(TH):
        with b.at(X):
            turn_z(b, [(-.105, .116), (.080, .116), (.098, .092), (.098, .01)], q.n(10, 6), DK, bright=(1,), smooth=35)
        solid(b, [[V((x * w, y * d, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((-.05, .052, .066), (-.30, .058, .070), (-TL + .05, .044, .050))], DK, smooth=20)
        with b.at(T(.150, 0, 0), X):                                     # driving wheel on the hip
            wheel(b, q, .158, .036, 5, GN, ST, crank=-2.25)
        C = outline([(-.44, .100, .112, .100), (-.30, .116, .138, .116), (-.16, .124, .152, .128), (-.04, .118, .140, .128)], n=2.4)
        A = (-78, -45, -14, 14, 42, 66) if not q.lo else (-78, -14, 14, 66)
        sheet(b, patch(C, A, [lambda t: -.045 - .02 * abs(2 * t - 1), -.17, -.30, lambda t: -.385 - .050 * (1 - abs(2 * t - 1))][:: q.n(1, 3)], .004), GN if s == "L" else IR, (0, 0, -.22), t=.014, rim=q.n(.017, 0), rmat=BR if s == "L" else None, rsides="TB", walls="TBLR" if not q.lo else "", smooth=45)
        rivets(b, q, [facing(C(a, z, .006), C(a, z, 1) - C(a, z, 0)) for a, z in ((-64, -.105), (52, -.105), (-64, -.335), (52, -.335))], .0125, ST)
        # exposed pistons: two in front below the plate, one behind
        for x in (-.040, .040) if not q.lo else (0,):
            ram(b, q, (x, -.118, -.24), (x * .9, -.092, -TL + .005), q.n(.030, .040), split=.50, n=7)
        if not q.lo:
            p = V((.150 + .024, .098 * math.sin(-2.25), -.098 * math.cos(-2.25)))
            conrod(b, p, (.172, .004, -TL), (1, 0, 0), .046, .018)
            for z in (-.145, -.265):                                     # straps of the plate around the back
                sheet(b, [[C(a, z + d, .003) for a in (66, 110, 180, 250, 282)] for d in (.016, -.016)], LE, (0, 0, z), walls="", smooth=70)
        else:
            stick(b, (.175, -.07, .05), (.172, 0, -TL), .026, ST, n=3)
        spokeless_hub(b, q, T(0, 0, -TL) @ X, .078, .060, .150)
    bellows(b, TH @ V((0, .012, -TL + .135)), KNEE + V((0, -.020, 0)), SH @ V((0, .012, -.135)), .092, .088, q.n(10, 5), q.n(2, 1), (f"thigh.{s}", f"shin.{s}"), mat=LE, deep=.012)
    with b.bone(f"shin.{s}"), b.at(SH):
        knee(b, q, s)
        solid(b, [[V((x * w, y * d, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((-.10, .050, .056), (-.40, .044, .050), (-SL + .03, .034, .040))], DK, smooth=20)
        G = outline([(-.64, .084, .100, .084), (-.48, .100, .122, .096), (-.26, .114, .142, .110), (-.10, .104, .126, .106)], n=2.4)
        A = (-96, -62, -28, -7, 7, 28, 62, 96) if not q.lo else (-96, -25, 25, 96)
        keel = lambda P: [[p + V((0, -.020 * (abs(A[i]) < 10), 0)) for i, p in enumerate(r)] for r in P]
        sheet(b, keel(patch(G, A, [-.105, -.26, -.44, lambda t: -.560 - .060 * (1 - abs(2 * t - 1))][:: q.n(1, 3)], .004)), IR if s == "L" else GN, (0, 0, -.35), t=.014, rim=q.n(.017, 0), rmat=BR if s == "L" else None, rsides="TB", walls="TBLR" if not q.lo else "", smooth=40)
        rivets(b, q, [facing(G(a, z, .006), G(a, z, 1) - G(a, z, 0)) for a, z in ((-76, -.155), (76, -.155), (-76, -.50), (76, -.50))], .0115, ST)
        ram(b, q, (0, .112, -.13), (0, .100, -SL - .030), q.n(.036, .040), split=.55, n=7)      # tendon ram to the heel
        if not q.lo:
            for z in (-.215, -.415):
                sheet(b, [[G(a, z + d, .002) for a in (96, 125, 180, 235, 264)] for d in (.015, -.015)], LE, (0, 0, z), walls="", smooth=70)
            with b.at(facing(G(104, -.215, .006), (1, .2, 0))):
                slab(b, T(0, 0, 0), .034, .042, .010, BR)
            pipe(b, bezier([(.070, .060, -.10), (.118, .085, -.26), (.108, .080, -.42), (.062, .050, -.56)], 2), .0135, CU, n=5)
    with b.bone(f"hock.{s}"), b.at(HK):
        if not q.lo:
            spokeless_hub(b, q, X, .084, -.094, .110)
        solid(b, [[V((x * w, y, z * h)) for x, z, y in ((-1, -1, y), (1, -1, y), (1, 1, y), (-1, 1, y))] for y, w, h in ((.02, .036, .050), (.085, .026, .034), (.135, .015, .018))], GN, caps=(False, True), bcols=(0, 2), smooth=10)     # heel lever
        for x in (-.032, .032) if not q.lo else (0,):
            stick(b, (x, .004, -.03), (x, 0, -HL + .05), q.n(.024, .045), ST if not q.lo else DK, n=q.n(7, 4))
        M = outline([(-.36, .102, .122, .090), (-.20, .086, .102, .086), (-.05, .092, .106, .096)], n=2.4)
        sheet(b, patch(M, (-100, -60, -18, 18, 60, 100) if not q.lo else (-90, 0, 90), (-.070, -.20, lambda t: -.300 - .045 * (1 - abs(2 * t - 1)))[:: q.n(1, 2)], .002), GN if s == "R" else IR, (0, 0, -.2), t=.012, rim=q.n(.015, 0), rmat=BR if s == "L" else None, rsides="TB", walls="TB" if not q.lo else "", smooth=40)
        rivets(b, q, [facing(M(a, z, .004), M(a, z, 1) - M(a, z, 0)) for a, z in ((-72, -.115), (72, -.115), (-72, -.275), (72, -.275))], .011, ST)
    bellows(b, HK @ V((0, 0, -HL + .150)), HK @ V((0, 0, -HL + .06)), FT @ V((0, 0, FOOT.z - .03)), .072, .080, q.n(9, 5), q.n(2, 1), (f"hock.{s}", f"foot.{s}"), mat=LE)
    with b.at(FT):
        foot(b, q, s)


def knee(b, q, s):
    if s == "L":                                                         # proud pointed cop with a brass rim
        r = [[(-.098, .010, .090), (-.066, -.092, .125), (0, -.128, .172), (.066, -.092, .125), (.098, .010, .090)], [(-.112, -.012, 0), (-.078, -.126, .004), (0, -.190, .004), (.078, -.126, .004), (.112, -.012, 0)],
             [(-.088, .0, -.100), (-.058, -.108, -.124), (0, -.146, -.165), (.058, -.108, -.124), (.088, .0, -.100)]]
        sheet(b, r if not q.lo else [[w[i] for i in (0, 2, 4)] for w in r], GN, (0, .05, 0), t=.015, rim=q.n(.016, 0), rmat=BR, rsides="TB", walls="TB", back=DK, smooth=22)
        if not q.lo:
            with b.at(aim((0, -.178, .004), (0, -.30, .030))):
                turn_z(b, [(0, .030), (.016, .028), (.020, .018), (.062, .002)], 6, ST, mats=[BR, BR, ST], bright=(1,), smooth=25)
        return
    # the repaired knee: a flat piece of boiler plate, still red from its old owner, held by bolts and two turns of chain
    r = [[(-.104, .0, .112), (-.055, -.118, .118), (.060, -.116, .104), (.104, .0, .096)], [(-.112, -.006, 0), (-.060, -.142, .0), (.062, -.142, .0), (.112, -.006, 0)], [(-.098, .0, -.112), (-.054, -.122, -.128), (.050, -.122, -.116), (.096, .0, -.104)]]
    sheet(b, r if not q.lo else r[::2], "oxide", (0, .05, 0), t=.018, walls="LRTB", back=DK, smooth=12)
    b.pieces[-1]["dirt"] = [(.95, .6, .8, .5)[i % 4] for i in range(len(b.pieces[-1]["v"]))]
    if not q.lo:
        with b.at(facing((.008, -.143, .012), (0, -1, 0), up=(.22, 0, 1))):
            slab(b, T(0, 0, 0), .088, .120, .012, CU)
            rivets(b, q, [T(u * .032, v * .046, .010) for u in (-1, 1) for v in (-1, 1)], .0115, GN)
        chain(b, [(-.108, .040, .066), (-.116, -.022, .060), (-.066, -.150, .050), (.0, -.160, .040), (.068, -.150, .050), (.116, -.022, .066), (.108, .040, .070)], .018, .050)
        P = [V(p) for p in ((-.112, .045, -.060), (-.118, -.015, -.066), (-.064, -.147, -.078), (.0, -.150, -.084), (.062, -.147, -.080), (.116, -.015, -.066), (.110, .045, -.060))]
        sheet(b, [[p + V((0, 0, d)) for p in P] for d in (.016, -.016)], LE, (0, .05, -.07), walls="B", t=.008, smooth=70)
    rivets(b, q, [facing((x, -.128, z), (0, -1, 0)) for x, z in ((-.050, .095), (.054, .086), (-.048, -.105), (.044, -.098))], .0135, ST)


def talon(b, q, yaw, L, w, x=0.0, y=0.0, h=.098):
    """Broad iron toe: two links, a knuckle and a worn claw that bites into the ground."""
    with b.at(T(x, y, 0) @ R("Z", yaw)):
        st = [(.03, w * .95, .020, h), (-.42 * L, w, .014, h * .90), (-.46 * L, w * 1.10, .010, h * .96), (-L, w * .92, .010, h * .70)]
        ring = lambda yy, ww, z0, z1: [V((-ww, yy, z0)), V((ww, yy, z0)), V((ww, yy, z1 * .62)), V((ww * .5, yy, z1)), V((-ww * .5, yy, z1)), V((-ww, yy, z1 * .62))]
        solid(b, [ring(*r) for r in (st if not q.lo else st[::3])], GN, mats=[DK, IR, IR] if not q.lo else None, caps=(False, True), bright=(1,), smooth=25)
        cl = [(-L + .01, w * .72, .012, h * .62), (-L - .070, w * .55, .008, h * .46), (-L - .150, .003, .000, .006)]
        solid(b, [[V((-ww, yy, z0)), V((ww, yy, z0)), V((ww * .45, yy, z1)), V((-ww * .45, yy, z1))] for yy, ww, z0, z1 in cl[:: q.n(1, 2)]], ST, smooth=25, caps=(True, False))


def foot(b, q, s):
    with b.bone(f"foot.{s}"):
        spokeless_hub(b, q, T(0, 0, FOOT.z) @ R("Y", 90), .068, -.085, .092, n=10)
        ring = lambda z, w, f, k: [V((x * w, (-f if y < 0 else k) * abs(y), z)) for x, y in ((-.65, -1), (.65, -1), (1, -.55), (1, .55), (.65, 1), (-.65, 1), (-1, .55), (-1, -.55))]
        solid(b, [ring(*r) for r in ((.008, .092, .125, .080), (.030, .098, .130, .088), (.085, .088, .110, .075), (.150, .056, .050, .050))[:: q.n(1, 3)]], IR, mats=[DK, IR, GN] if not q.lo else None, caps=(True, True), bright=(0,), smooth=25)
        if not q.lo:                                                     # instep plate
            sheet(b, [[(-.060, -.030, .196), (0, -.058, .214), (.060, -.030, .196)], [(-.088, -.096, .128), (0, -.124, .142), (.088, -.096, .128)], [(-.100, -.150, .084), (0, -.182, .100), (.100, -.150, .084)]], GN, (0, 0, .05), t=.011, rim=.012, rsides="B", walls="BLR", smooth=25)
        if not q.lo:
            with b.at(T(0, .065, 0) @ R("Z", 180)):
                talon(b, q, 0, .060, .036, h=.085)
    with b.bone(f"toe.{s}"):
        for x, a, L in ((-.070, -16, .135), (0, 0, .175), (.070, 16, .135)):
            talon(b, q, a, L, .037, x, -.110)


# ------------------------------------------------------------------ shield
RR = .565


def dome(r):
    return .030 + .082 * (1 - (r / RR) ** 2)


def shield(b, q=None, torn=False):
    """Round boss shield, face towards -Y: bound rim with two bites, faded bend, a struck out number, claw scars, arrow stumps."""
    q = q or Detail()
    n = q.n(24, 12)
    gap = lambda a: torn and 18 <= a % 360 <= 118                         # the quarter that is gone in the broken version
    bite = lambda a: 1 - .115 * math.exp(-(((a - 52) % 360) / 9) ** 2) - .06 * math.exp(-(((a - 214 + 180) % 360 - 180) / 11) ** 2) + .010 * math.sin(a * .21)
    AA = [360 / n * i for i in range(n)]

    def at(r, a, o=0.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k = r * bite(a) if r > .8 * RR else r
        return V((k * c, k * s, dome(r) + o + (.010 * math.sin(a * .13 + 1) * (r / RR) ** 3)))
    place = lambda x, y: (V((x, y, dome(math.hypot(x, y)) + .003)), V((x * .35, y * .35, 1)))
    with b.at(R("X", 90)):                                               # +Z outwards, +Y up
        rr = [.16, .33, RR - .052] if not q.lo else [.12, RR - .05]
        vs, fs, ms, ed = [], [], [], []

        def quad(p, m, e=0):
            o = len(vs)
            vs.extend(p)
            fs.append(list(range(o, o + 4)))
            ms.append(m)
            ed.append(e)
        for i, a in enumerate(AA):
            a2 = a + 360 / n
            rows = list(rr)
            cut = gap((a + a2) / 2)
            if cut:
                jag = lambda w: .225 + .085 * math.sin(w * .31) + .045 * math.sin(w * .83)
                f = [at(.16, a), at(jag(a), a), at(jag(a2), a2), at(.16, a2)]
                quad([f[0], f[1], f[2], f[3]], "oxide")
                quad([f[3] - V((0, 0, .022)), f[2] - V((0, 0, .022)), f[1] - V((0, 0, .022)), f[0] - V((0, 0, .022))], "wood")
                quad([f[1], f[1] - V((0, 0, .022)), f[2] - V((0, 0, .022)), f[2]], ST, 1)
                continue
            m0 = "oxide" if (i * 4 // n) % 2 == 0 else IR             # quartered field: old red lead and scorched iron
            for r0, r1 in zip(rows, rows[1:]):
                quad([at(r0, a), at(r1, a), at(r1, a2), at(r0, a2)], m0)
            e, R_ = RR - .052, RR                                     # rim: inner lip, rolled edge, back
            prof = [(e, .0), (e, .011), (R_ - .008, .015), (R_ + .004, .002), (R_, -.020), (R_ - .03, -.020)] if not q.lo else [(e, .010), (R_, .010), (R_, -.020)]
            for k, ((r0, o0), (r1, o1)) in enumerate(zip(prof, prof[1:])):
                quad([at(r0, a, o0), at(r1, a, o1), at(r1, a2, o1), at(r0, a2, o0)], BR if (i // 2) % 7 != 3 else GN, k in (2, 3))
            quad([at(.10, a2, -.020), at(RR - .03, a2, -.020), at(RR - .03, a, -.020), at(.10, a, -.020)], "wood")
            for w, f in ((a, gap(a - 180 / n)), (a2, gap(a2 + 180 / n))):
                if f:                                                # torn edge
                    p = [at(.16, w), at(RR, w, .010), at(RR, w, -.020), at(.16, w, -.020)]
                    quad(p if w == a else p[::-1], ST, 1)
        put(b, vs, fs, ms, ed, smooth=35)
        b.pieces[-1]["dirt"] = [(1, .7, .88, .55, .95, .78, .62)[(i * 5) % 7] for i in range(len(b.pieces[-1]["v"]))]

        def stripe(x0, y0, x1, y1, w, mat, k=4, o=.0035):
            d = V((x1 - x0, y1 - y0, 0)).normalized()
            p = V((-d.y, d.x, 0)) * w / 2
            rows = []
            for j in range(k + 1):
                c = V((lerp(x0, x1, j / k), lerp(y0, y1, j / k), 0))
                rows.append([V((v.x, v.y, dome(min(v.xy.length, RR)) + o)) for v in (c + p, c - p)])
            sheet(b, rows, mat, (0, 0, -1), walls="")
            b.pieces[-1]["dirt"] = [(.62, .30, .50, .74, .24)[(i * 3) % 5] for i in range(len(b.pieces[-1]["v"]))]
        k = q.n(4, 2)
        if not torn:
            stripe(.375, .300, .150, .120, .115, "ivory2", k)               # faded bend, interrupted by the boss
        stripe(-.155, -.124, -.375, -.300, .115, "ivory2", k)
        if not q.lo:
            for x0, y0, x1, y1 in ((-.345, .255, -.300, .125), (-.262, .262, -.300, .125), (-.215, .270, -.215, .135), (-.165, .275, -.165, .140)):
                stripe(x0, y0, x1, y1, .019, "ivory2", 2)                   # number VII
            for c in ((.335, -.030, .245, -.180, .060, -.395), (.395, -.110, .290, -.250, .130, -.430), (.255, -.005, .190, -.110, .060, -.255)):
                gash(b, [c[:2], c[2:4], c[4:]], place, .0115)
            gash(b, [(-.42, .03), (-.33, .05), (-.215, .02)], place, .008, n=3)
            for i in range(12):
                a = 30 * i + 8
                if not gap(a) and not gap(a + 6) and not gap(a - 6):
                    stud(b, T(*at(RR - .022, a, .012)), .0125, GN, 5)
            for x, y, d in ((-.11, -.335, V((.25, .35, 1))), (-.19, -.255, V((-.20, .55, 1)))):
                arrow(b, place(x, y)[0], d.normalized(), L=.24)
        # boss: iron flange, brass dome with a dent, four-edged spike
        m = q.n(16, 8)
        st = [(.088, .175), (.118, .172), (.124, .132), (.148, .124), (.190, .098), (.216, .052), (.222, .030)]
        rings = [[p + V((0, 0, -.018 * math.exp(-((p.x + .07) ** 2 + (p.y - .05) ** 2) / .0022))) for p in oval(m, z, r, r)] for z, r in (st if not q.lo else [st[0], st[3], st[5]])]
        solid(b, rings, BR, mats=[GN, GN, IR, BR, BR, BR] if not q.lo else [GN, BR], bright=(0, 3), smooth=45)
        solid(b, [[V((x * w, y * w, z)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, w in ((.205, .036), (.235, .030), (.345, .002))][:: q.n(1, 2)], ST, bright=(1,), smooth=10)
        if not q.lo:
            for i in range(6):
                a = math.radians(60 * i + 15)
                stud(b, T(.153 * math.cos(a), .153 * math.sin(a), .120), .0125, ST, 5)
        soot(b, (-.30, -.34, .05), .22, .55)
    if not q.lo:                                                         # grip plate, arm sleeve and straps on the inside
        with b.at(R("X", -90)):
            turn_z(b, [(-.078, .105), (-.030, .105), (-.024, .095), (-.020, .055), (.040, .050), (.040, .002)], 9, GN, mats=[GN, GN, GN, DK, DK], smooth=32)
        inv = SHIELD_AT.inverted()                                       # grip bar through the left fist, two stays to the shield
        c, ax = inv @ HF @ GRIP, ((inv @ HF).to_3x3() @ V((0, 1, 0))).normalized()
        stick(b, c - ax * .100, c + ax * .100, .024, LE, n=6, caps=(True, True))
        for k in (-.090, .090):
            p = c + ax * k
            bar(b, [p, V((p.x * 1.08, (p.y - .05) * .5, p.z * 1.1)), V((p.x * 1.15, -.055, p.z * 1.2))], lambda i: V((1, 0, .2)), .030, .014, GN, bright=(0,))
        if torn:                                                         # a hanging strip of the rim
            with b.at(R("X", 90)):
                P = [at(RR - .02, 20, 0), at(RR - .01, 27, .03), at(RR - .04, 34, .09), at(RR - .10, 38, .12)]
                bar(b, P, lambda i: V((1, .5, .2)), .040, .012, BR, bright=(0, 2), ends=True)


def worn_shield(torn=False, lo=False):
    def fn(b):
        with b.bone("socket_shield_L"), b.at(SHIELD_AT):
            shield(b, Detail(lo), torn)
    return fn


# ------------------------------------------------------------------ lance
def lance(b, q=None, snapped=False):
    """Steam ram: breech and cylinder under the armpit, trumpet-shaped vamplate, twisted shaft in old stripes, hot tip."""
    q = q or Detail()
    with b.bone("socket_lance_R"), b.at(LANCE_R):
        rows = [(-.88, .012), (-.872, .050), (-.84, .078), (-.80, .084), (-.795, .100), (-.745, .100), (-.74, .084), (-.36, .084), (-.355, .096), (-.315, .096), (-.31, .082), (.02, .078), (.03, .094), (.075, .094)]
        mats = [GN, GN, GN, BR, BR, BR, GN, BR, BR, BR, IR, BR, BR]
        if q.lo:
            rows, mats = [rows[i] for i in (0, 2, 7, 13)], [GN, GN, IR]
        turn_z(b, rows, q.n(9, 5), GN, mats=mats, bright=(4, 8), caps=(True, False), smooth=45)
        # vamplate: widest behind, drawn out to the shaft
        n = q.n(15, 8)
        st = [(.045, .300), (.060, .302), (.072, .288), (.115, .212), (.175, .142), (.245, .098), (.300, .080), (.322, .084), (.330, .054)]
        ring = lambda z, r, i: [V((r * k * math.cos(math.tau * j / n), r * k * math.sin(math.tau * j / n), z)) for j in range(n) for k in (1 + (.050 if j % 3 == 0 else -.010) * (.08 < z < .28),)]
        use = range(len(st)) if not q.lo else (1, 3, 5, 7)
        solid(b, [ring(*st[i], i) for i in use], GN, mats=[BR, BR, IR, IR, GN, GN, BR, BR] if not q.lo else [IR, IR, GN], bright=(0, 1, 6), smooth=30)
        solid(b, [oval(n, z, r, r) for z, r in ((.048, .298), (.085, .205), (.105, .080))], DK, smooth=50, inward=True)
        if not q.lo:
            for i in range(5):                                           # embossed studs on the cone
                a = math.tau * (i + .25) / 5
                stud(b, aim((.252 * math.cos(a), .252 * math.sin(a), .092), (1.0 * math.cos(a), 1.0 * math.sin(a), 1.0)), .016, BR, 6)
            gash(b, [(-.9, .0), (0, .0), (.9, .0)], lambda x, y: (V((.235 * math.cos(2.0 + x * .22 + y), .235 * math.sin(2.0 + x * .22 + y), .103 + .03 * x)), V((math.cos(2.0), math.sin(2.0), 1.0)).normalized()), .030, n=4)
            for x in (-.045, .045):                                      # side handle that the fist closes around
                stick(b, (.07, 0, x + .0), (.085 if x < 0 else .085, 0, x), .016, GN, n=5)
            stick(b, (.070, 0, 0), (.185, 0, 0), .019, LE, n=7, caps=(True, True))
            stick(b, (.180, 0, .0), (.235, 0, .065), .013, GN, n=5)
            # valve wheel on the breech, exhaust slits above, rest hook towards the breast
            with b.at(T(0, .0, -.885) @ R("X", 180)):
                turn_z(b, [(-.02, .018), (.040, .016), (.046, .002)], 6, ST)
                solid(b, [oval(8, z, r, r) for z, r in ((.016, .056), (.024, .066), (.032, .056), (.024, .048), (.016, .056))], BR, smooth=60)
                for a in (0, 60, 120):
                    with b.at(R("Z", a)):
                        stick(b, (-.054, 0, .024), (.054, 0, .024), .006, BR, n=4)
            for i in range(3):
                with b.at(T(0, .083, -.55 + i * .060) @ R("X", -90)):
                    b.add([V((-.030, -.010, .003)), V((.030, -.010, .003)), V((.030, .010, .003)), V((-.030, .010, .003))], [[0, 1, 2, 3]], "heat")
                    bar(b, [(-.040, .017, .010), (0, .017, .014), (.040, .017, .010)], lambda k: V((0, .2, 1)), .012, .010, GN)
            for a in (35, 155, 275):                                     # tie rods along the cylinder
                c, s = .102 * math.cos(math.radians(a)), .102 * math.sin(math.radians(a))
                stick(b, (c, s, -.77), (c * .96, s * .96, -.33), .0115, ST, n=5)
        soot(b, (0, .09, -.47), .16, .7)
    with b.bone("pile"), b.at(LANCE_R):
        # fluted shaft: ridges wind around it, three faded stripes
        stop = 1.58 if not snapped else .86
        zz = [-.34, .24, .33, .42, .56, .74, .94, 1.14, 1.36, 1.58] if not q.lo else [.24, .45, .95, 1.58]
        rad = lambda z: float(np.interp(z, [-.34, .30, .42, .54, .70, 1.58], [.050, .052, .070, .074, .068, .040]))
        m = q.n(12, 6)
        rings = []
        for z in [z for z in zz if z < stop - .01] + [stop]:
            tw = max(0, z - .24) * 2.5
            rings.append([V((rad(z) * (1.05 if j % 2 == 0 else .88 if not q.lo else 1) * math.cos(math.tau * j / m + tw), rad(z) * (1.05 if j % 2 == 0 else .88 if not q.lo else 1) * math.sin(math.tau * j / m + tw), z)) for j in range(m)])
        pc = solid(b, rings, "oxide", cols=(["oxide", "oxide", "ivory2", "ivory2"] * 3)[:m] if not q.lo else ["oxide", "ivory2"] * 3, smooth=25, caps=(False, snapped))
        pc["dirt"] = [(.62, .44, .36, .56, .40)[(i * 3) % 5] for i in range(len(pc["v"]))]
        if snapped:
            for i, h in enumerate((.20, .07, .30, .11, .24, .05, .15)):  # long splinters of the ash core
                a = math.tau * i / 7
                c, s = math.cos(a), math.sin(a)
                solid(b, [[V((c * r - s * w, s * r + c * w, stop - .02)) for r, w in ((.060, -.022), (.060, .022), (.020, 0))], [V((c * (.052 + .05 * h) - s * w, s * (.052 + .05 * h) + c * w, stop + h)) for w in (-.002, .002)] + [V((c * .044, s * .044, stop + h * .96))]], "wood", smooth=10)
            turn_z(b, [(.62, .070), (.63, .082), (.67, .082), (.68, .066)], 10, GN, bright=(1,))
            return
        for z, r in ((.60, .084), (1.24, .063)) if not q.lo else ():     # iron hoops
            turn_z(b, [(z - .022, r - .014), (z - .018, r), (z + .018, r), (z + .022, r - .014)], 10, GN, bright=(1,))
        # tip: socket, fire cage with coals, quadrangular point in heat colours
        n = q.n(10, 5)
        turn_z(b, [(1.545, .040), (1.555, .066), (1.595, .066), (1.605, .050)][:: q.n(1, 3)], n, BR if not q.lo else IR, bright=(1,))
        turn_z(b, [(1.600, .026), (1.650, .044), (1.720, .044), (1.765, .026)][:: q.n(1, 1)], q.n(8, 5), "coal", smooth=60)
        for i in range(q.n(5, 0)):
            a = math.tau * i / 5
            c, s = math.cos(a), math.sin(a)
            bar(b, [(c * .050, s * .050, 1.598), (c * .067, s * .067, 1.66), (c * .066, s * .066, 1.72), (c * .046, s * .046, 1.775)], lambda k, c=c, s=s: V((c, s, 0)), .017, .012, GN, bright=(0, 2))
        sq = lambda z, w, k=.42: [V((x * w, y * w, z)) for x, y in ((1, 0), (k, k), (0, 1), (-k, k), (-1, 0), (-k, -k), (0, -1), (k, -k))]
        st = [(1.755, .046), (1.770, .070), (1.800, .074), (1.90, .052), (2.02, .026), (2.14, .0015)]
        pc = solid(b, [sq(*r) for r in (st if not q.lo else [st[0], st[2], st[5]])], ST, mats=[GN, GN, "temper", "temper", ST] if not q.lo else ["temper", ST], bright=(3, 4), smooth=12)
        if not q.lo:
            for i in range(4):                                           # the grooves near the cage still glow
                with b.at(T(0, 0, 0), R("Z", 90 * i + 45)):
                    b.add([V((.0435, -.0065, 1.800)), V((.0435, .0065, 1.800)), V((.0265, 0, 1.915))], [[0, 1, 2]], "heat")
        pennant(b, q)


def pennant(b, q):
    """Torn swallow-tail that streams back from the lance."""
    us = (0, .14, .28, .42, .56, .70, .85, 1) if not q.lo else (0, .45, 1)
    vv = (0, .28, .5, .72, 1) if not q.lo else (0, .5, 1)
    rows = []
    for j, v in enumerate(vv):
        r = []
        for i, u in enumerate(us):
            w = .245 * (1 - .18 * u)
            L = (.80, .74, .44, .70, .62)[j] if not q.lo else (.80, .46, .64)[j]           # two tails, the lower one torn shorter
            s = u * L
            fray = .020 * math.sin(i * 5.1 + j * 2.3) * (v in (0, 1)) * (i > 1)
            x = .050 * math.sin(s * 11.0 + v * 1.3) * min(1, s * 2.6)
            r.append(V((x, -.040 - v * w - .11 * (s / .8) ** 1.5 + .020 * math.sin(s * 9) + fray, 1.435 - s)))
        rows.append(r)

    def wt(p):
        t = min(1, max(0, (1.40 - p.z) / .18))
        d = min(1, max(0, (1.12 - p.z) / .30))
        return {"pile": 1 - t, "pennant_1": t * (1 - d), "pennant_2": t * d}
    pc = cloth(b, rows, "cloth_red", wt, t=.004)
    soiled(b, pc, lambda p: ((1.43 - p.z) / .80, .5 + .5 * math.sin((1.43 - p.z) * 11)))
    if not q.lo:
        for z in (1.415, 1.15):
            turn_z(b, [(z - .010, .050), (z - .006, .058), (z + .006, .058), (z + .010, .050)], 8, LE)


# ------------------------------------------------------------------ one lancer
def body(b, q=None):
    q = q or Detail()
    boiler(b, q)
    catcher(b, q)
    hips(b, q)
    collar(b, q)
    helm(b, q)
    mantle(b, q)
    for s in sides(b):
        pauldron(b, q, s)
        arm(b, q, s)
        leg(b, q, s)
    if not q.lo:
        trophies(b, q)


def trophies(b, q):
    """Chain over the breast, an oxblood favour on the right arm, arrow stumps in the boiler."""
    with b.bone("spine_upper"):
        p = [BO @ on(50, .30, .035), BO @ on(74, .385, .050), BO @ on(100, .410, .060), BO @ on(128, .385, .055)]
        chain(b, p, .022, .064)
        for q_, d in ((BO @ on(-28, .15, 0), V((-.35, -.35, 1))), (BO @ on(-16, .02, 0), V((-.1, .1, 1)))):
            arrow(b, q_, d.normalized(), L=.22)
    with b.bone("upper_arm.R"), b.at(MIRROR, UA):
        solid(b, [oval(10, z, r, r * 1.03) for z, r in ((-.165, .098), (-.150, .106), (-.120, .104), (-.108, .095))], "oxblood", smooth=70)
        for x, k in ((.10, 1), (.085, .72)):
            pc = cloth(b, [[(x, -.02, -.13), (x + .012, .03, -.13)], [(x + .03, -.02, -.24 * k), (x + .035, .045, -.23 * k)], [(x + .02, .0, -.36 * k), (x + .045, .035, -.33 * k)]], "oxblood")
            soiled(b, pc, lambda p: ((-.13 - p.z) / .25, .3))


def far(b):
    q = Detail(True)
    body(b, q)
    worn_shield(False, True)(b)
    lance(b, q)


# ------------------------------------------------------------------ stance: the moment before the impact
CHARGE = dict(hip=(0, -.10, -.110), pelvis=(9, 0, -12), lower=(4, 0, -5), chest=(5, 4, -10), head=(-13, -3, 24),
              # foot: shift x, y, yaw, lift of the heel, tilt of the metatarsus (+ = upright)
              L=(.05, -.46, 6, 0, 8), R=(-.07, .50, -16, 38, 16),
              lance=(V((-.02, -.02, -.02)), V((.10, -1, .30)), V((-.75, .55, -.35))),
              shield=(V((.60, -.80, .10)), V((-.10, .08, 1)), V((.92, -.34, -.42))))


def charge():
    st, B = CHARGE, BONES
    p = Pose(B)
    D = p.D
    p.about("pelvis", *st["pelvis"], shift=st["hip"])
    p.about("spine_lower", *st["lower"])
    p.about("spine_upper", *st["chest"])
    p.about("neck", *(x * .4 for x in st["head"]))
    p.about("head", *(x * .6 for x in st["head"]))
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        hip, kne, hok, ank, toe = (m @ x for x in (HIP, KNEE, HOCK, FOOT, TOE))
        dx, dy, yaw, lift, tilt = st[s]
        D[f"toe.{s}"] = T(dx, dy, 0) @ T(*toe) @ R("Z", yaw) @ T(*-toe)
        D[f"foot.{s}"] = T(dx, dy, 0) @ T(*toe) @ R("Z", yaw) @ R("X", lift) @ T(*-toe)
        a1 = D[f"foot.{s}"] @ ank
        h1 = D["pelvis"] @ hip
        rot = R("Z", yaw) @ R("X", tilt)
        D[f"hock.{s}"] = moved(rot.to_3x3(), ank, a1)
        k1 = D[f"hock.{s}"] @ hok
        pole = R("Z", yaw * .6).to_3x3() @ (kne - (hip + hok) / 2)
        n1, e1, used = bent(h1, k1, TL, SL, pole)
        p.say.append(f"leg.{s} {used:.2f} gap {(e1 - k1).length:.3f}")
        p0 = kne - (hip + hok) / 2
        D[f"thigh.{s}"] = moved(turn(kne - hip, p0, n1 - h1, pole), hip, h1)
        D[f"shin.{s}"] = moved(turn(hok - kne, p0, k1 - n1, pole), kne, n1)
        sw, el, wr = m @ SHO, m @ ELB, m @ WRI
        p.about(f"shoulder.{s}", 0, 6 if s == "R" else -4, 0)
        s1 = D[f"shoulder.{s}"] @ sw
        e0 = el - (sw + wr) / 2
        if s == "L":
            n, top, o = st["shield"]
            f = turn(SHIELD_N, SHIELD_UP, n, top)
            x = s1 + o.normalized() * UL
            D["forearm.L"] = D["hand.L"] = moved(f, el, x)
            D["upper_arm.L"] = moved(turn(el - sw, e0, x - s1, f @ e0), sw, s1)
            p.say.append("shield (%.2f %.2f %.2f) fist (%.2f %.2f %.2f)" % (*(D["forearm.L"] @ SHIELD_C), *(D["hand.L"] @ HF @ GRIP)))
            continue
        shift, d, pole = st["lance"]
        g0 = MIRROR @ LG
        g1 = D["spine_upper"] @ g0 + shift
        h = turn(V((0, -1, 0)), V((0, 0, 1)), d, V((0, 0, 1)))
        w1 = g1 + h @ (wr - g0)
        x, w2, used = bent(s1, w1, UL, FL, pole)
        D["hand.R"] = moved(h, wr, w1)
        D["upper_arm.R"] = moved(turn(el - sw, e0, x - s1, pole), sw, s1)
        D["forearm.R"] = moved(turn(wr - el, e0, w1 - x, pole), el, x)
        p.say.append("arm.R %.2f gap %.3f grip (%.2f %.2f %.2f)" % (used, (w2 - w1).length, *g1))
    # cloth streams back
    p.about("rag_L", 14, 0, 0)
    p.about("rag_R", 30, 0, 0)
    p.about("rag_B1", 22, 0, 3)
    p.about("rag_B2", 16, 0, 4)
    p.about("rag_F", 8, 0, 0)
    for n in ("pile", "socket_lance_R"):
        D[n] = D["hand.R"]
    p.about("mantle_1", -7, 8, 16)
    p.about("mantle_2", -7, 6, 14)
    p.about("pennant_1", 4, 0, 4)
    p.about("pennant_2", 6, 0, -8)
    return p


SOFT = {"cloth": ["rag_B1", "rag_B2"]}                            # blended weights are allowed
MOVING = ("pile", "door", "pennant_1", "pennant_2")
ASSETS = {
    "steam_lancer": Asset(parts={"body": body, "shield": worn_shield(), "shield_broken": worn_shield(True), "lance": lance, "lance_broken": lambda b: lance(b, None, True)},
                          bones=BONES, budget=14000, ao=.34, soft=SOFT, custom=skinned(lambda: ASSETS, charge, MOVING)),
    "steam_lancer_lod1": Asset(parts={"lancer_far": far}, bones=BONES, budget=2600, ao=.34, soft=SOFT, custom=skinned(lambda: ASSETS, charge, MOVING)),
    "steam_lancer_shield": Asset(build=shield, parts={"shield": shield}, budget=1400, ao=.25, custom=skinned(lambda: ASSETS)),
}
