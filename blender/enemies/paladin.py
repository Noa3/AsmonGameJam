"""Iron Paladin, 6 m, boss of Mission 1 (ENM-PALADIN), its shield shards (ITM-SHARDS) and the armour
debris for every boss (CIN-SHATTER).

The idea: the crowned gatekeeper. A king's tomb figure, set on a boiler and sent to war. Behind a reliquary window in his
breastplate burns the furnace, the red heart hangs in a sunburst of bars; his shield is the leaf of the gate he guarded.
Design: docs/concepts/paladin.png, variant A (tower knight), chosen by Noa on 2027-01-01; army look of soldiers.py.

Parts (one skinned mesh each, so each can light up alone): torso, hips, head, arm_l, arm_r, leg_l, leg_r, cloak, mace,
shield_1 .. shield_7. Damaged: torso_broken (right breast burst open, half the window gone), head_broken (half the crown and one cheek gone).
A part whose name is also a bone is exported as <part>_part (head_part, shield_1_part ..), because Godot would
rename the bone otherwise.

Bones: the names of the player mechs, plus thumb/index/middle/ring _1 _2 .L .R, cape_1..5,
socket_weapon_R (grip, bone Y = towards the mace head), socket_shield_L (centre of the shield,
bone Y = outwards, bone Z = up) and its children shield_1..shield_7, one per fragment with the same axes;
socket_smoke_L/R (mouth of a stack, bone Y = direction of the smoke), surcoat_1..3, keys_1, trophy_1 (hanging things).

Mesh and bind pose stand straight; the stance is the pose in the node transforms (stance()), Godot takes it as the rest pose.

shield_shard_<i>.glb: origin and axes of the bone shield_<i>, so a shard under a BoneAttachment3D on that
bone covers the fragment exactly. Lying at identity its front faces up.

Files: paladin_base.py (landmarks, small shapes), paladin_shield.py (shield, shards), shatter.py (debris).
"""
import math
import os
import random
import sys

from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fracture as FR
from aegis import assets as AS
from aegis import ship as SH
from aegis.assets import Asset
from aegis.geo import MIRROR, Build, R, S, T, aim, bezier, body_surf, lerp, linspace, net, smooth_fn, wrap
from paladin_base import (ANK, BR, CAPE, DK, FA, FINGERS, FL, FPTS, FT, GN, GRIP, HAND, HIP, ID, KNEE, SF, SHC, SHO, SL, SN, TAU, TH, THUMB, TL, TOE, UA, UL, _n,
                          armour, band, bolt, cut, finger, hand, hose, leaf, petal, rivet, scar, strap, strap_around, two, weep)
from paladin_shield import frag_centre, shield, shard
from rigkit import Pose, blend, chain, gash
from shatter import SHATTER
from soldiers import arrow, bar, bent, moved, sheet, soiled, soot, turn, weigh

RAW, HOT = "old_iron", "temper"


def socket_smoke(s):
    """Foot and mouth of a chimney, s = 1 left (short, bent by a hit, behind the guard wall), -1 right."""
    return (V((.47, .50, 4.30)), V((.62, .86, 5.10))) if s > 0 else (V((-.47, .50, 4.30)), V((-.74, .90, 5.50)))


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {
        "root": (V((0, 0, 0)), V((0, 0, .6)), None, fwd),
        "pelvis": (V((0, 0, 2.84)), V((0, 0, 3.08)), "root", fwd),
        "spine_lower": (V((0, 0, 3.08)), V((0, 0, 3.42)), "pelvis", fwd),
        "spine_upper": (V((0, 0, 3.42)), V((0, 0, 4.56)), "spine_lower", fwd),
        "neck": (V((0, 0, 4.56)), V((0, 0, 4.76)), "spine_upper", fwd),
        "head": (V((0, 0, 4.76)), V((0, 0, 5.60)), "neck", fwd)}
    for i in range(5):
        b[f"cape_{i + 1}"] = (V(CAPE[i]), V(CAPE[i + 1]), "spine_upper" if i == 0 else f"cape_{i}", fwd)
    for s, m in (("L", ID), ("R", MIRROR)):
        H = HAND[s]
        left = {
            "shoulder": (V((.34, .02, 4.20)), SHO, "spine_upper", fwd),
            "upper_arm": (SHO, FA @ V(), "shoulder", fwd),
            "forearm": (FA @ V(), FA @ V((0, 0, -FL)), "upper_arm", fwd),
            "hand": (H @ V(), H @ V((0, 0, -.42)), "forearm", fwd),
            "thigh": (HIP, KNEE, "pelvis", fwd),
            "shin": (KNEE, ANK, "thigh", fwd),
            "foot": (ANK, FT @ V(TOE), "shin", up),
            "toe": (FT @ V(TOE), FT @ V((0, TOE[1] - .30, .06)), "foot", up)}
        for n, y in FINGERS.items():
            p = [H @ V((a, y, c)) for a, c in FPTS]
            left[n + "_1"] = (p[0], p[1], "hand", fwd)
            left[n + "_2"] = (p[1], p[2], n + "_1", fwd)
        p = [H @ V(q) for q in THUMB]
        left["thumb_1"] = (p[0], p[1], "hand", fwd)
        left["thumb_2"] = (p[1], p[2], "thumb_1", fwd)
        for n, (h, t, p, r) in left.items():
            b[f"{n}.{s}"] = (m @ h, m @ t, f"{p}.{s}" if p in left else p, r)
    M = MIRROR @ HAND["R"]
    b["socket_weapon_R"] = (M @ GRIP, M @ (GRIP + V((0, -.3, 0))), "hand.R", up)
    b["socket_shield_L"] = (SHC, SHC + _n * .3, "hand.L", up)
    for i in range(7):
        c = SF @ frag_centre(i)
        b[f"shield_{i + 1}"] = (c, c + _n * .2, "socket_shield_L", up)
    for s, k in (("L", 1), ("R", -1)):
        p, q = socket_smoke(k)
        b[f"socket_smoke_{s}"] = (q, q + (q - p).normalized() * .2, "spine_upper", fwd)
    for i in range(3):
        b[f"surcoat_{i + 1}"] = (SURCOAT[i], SURCOAT[i + 1], "pelvis" if i == 0 else f"surcoat_{i}", fwd)
    b["keys_1"] = (KEYS, KEYS + V((0, 0, -.3)), "pelvis", fwd)
    b["trophy_1"] = (TROPHY, TROPHY + V((0, 0, -.3)), "pelvis", fwd)
    return b


SURCOAT = [V((0, -.56, 2.84)), V((0, -.68, 2.30)), V((0, -.70, 1.72)), V((0, -.72, 1.10))]
KEYS, TROPHY = V((.30, -.62, 2.80)), V((-.60, -.60, 2.80))


# ------------------------------------------------------------------ head
def helm_surf():
    return body_surf([
        (4.50, 4.50, .235, .235, .235, 0, -.01, .105), (4.72, 4.72, .272, .275, .262, 0, -.01, .110), (5.00, 5.00, .294, .300, .290, 0, -.01, .100),
        (5.22, 5.22, .298, .302, .296, 0, -.01, .080), (5.40, 5.40, .288, .286, .288, 0, -.01, .050), (5.52, 5.52, .258, .252, .262, 0, -.01, .020),
        (5.60, 5.60, .170, .165, .175, 0, -.01, 0), (5.625, 5.625, .01, .01, .01, 0, -.01, 0)], n=2.7)


def head(b, broken=False):
    H = helm_surf()
    with b.bone("neck"):
        b.lathe([(.19, 4.46), (.17, 4.60), (.165, 4.84)], segs=16, mat=DK, caps=(False, False))
        for i in range(5):
            z = 4.50 + i * .055
            b.lathe([(.176, z), (.205, z + .010), (.205, z + .030), (.176, z + .042)], segs=16, mat=GN if i % 2 else "rubber", caps=(False, False))
        for s in (-1, 1):
            hose(b, [(s * .20, -.06, 4.44), (s * .245, -.07, 4.58), (s * .18, -.10, 4.74)], .026, ribs=.06, n=3)
            b.piston((s * .15, .19, 4.46), (s * .16, .17, 4.78), r=.026, segs=8)
    with b.bone("head"):
        # inner head: dark skull with jaw block, seen through the slits
        with b.hidden():
            rows = [[H(a, z, -.062) for a in range(0, 360, 20)] for z in (4.56, 4.72, 4.95, 5.10, 5.22, 5.40, 5.53)]
            b.loft(rows, mat=DK, smooth=50)
        # embers behind the breathing slits, smoke marks above them
        coals(sheet(b, [[H(a, z, -.044) for a in ((-60, -40, -20, 0, 20, 40, 60) if not broken else (-60, -40, -20, 0))] for z in (4.99, 4.85, 4.69)], "coal", (0, 0, 4.85), walls=""))
        for a in (-36, 36):
            soot(b, H(a, 5.01, .0), .13, .60)
        # skull: two halves over the brow, joined by the comb
        for s in two(b):
            P = wrap(H, (0, 176), [(0, 5.575), (1, 5.575)], [(0, 5.172), (.12, 5.190), (.35, 5.228), (.50, 5.232), (.56, 5.170), (1, 5.150)],
                     lambda u, v: .004 - .006 * (v > .5) * (u < .52))
            armour(b, P, us=[0, .06, .12, .22, .35, .50, .56, .70, .85, 1], vs=[0, .12, .32, .58, .80, 1], t=.030, trim=.026, sides="B", back=False,
                  rivets=[(.60, .88), (.78, .88), (.94, .88)], r=.013)
        b.loft([[H(a, z, o) for a in linspace(0, 360, 21)[:-1]] for z, o in ((5.57, .004), (5.60, .004), (5.622, .006))], mat=GN, caps=(False, True), smooth=30)
        line = [H(180 if y > 0 else 0, z, .0) for y, z in ((-1, 5.34), (-1, 5.46), (-1, 5.54), (-1, 5.60), (1, 5.60), (1, 5.53), (1, 5.42), (1, 5.25), (1, 5.05))]
        b.loft([[p + V((-.026, 0, 0)), p + V((-.010, o.x, o.y)), p + V((.010, o.x, o.y)), p + V((.026, 0, 0))] for p, o in
                zip(line, [V(q) for q in ((-.03, .005), (-.03, .012), (-.022, .022), (-.005, .03), (.005, .03), (.022, .022), (.03, .012), (.03, 0), (.03, 0))])],
               mat=BR, smooth=24, caps=(False, False), closed=False)
        # lower face: one pierced and riveted plate per side, folded along the keel
        W, Z0, HH = 1.02, 4.44, .76
        PF = wrap(H, (-98, 98), Z0 + HH, Z0, .004)
        face = FR.on(PF, W, HH)

        def A(a, z):
            return (a + 98) / 196 * W, z - Z0
        for s in (1, -1):
            o = [A(s * a, z) for a, z in ((0, 4.455), (16, 4.50), (36, 4.560), (62, 4.650), (97, 4.700), (97, 5.165), (62, 5.148), (30, 5.120), (0, 5.100))]
            holes = []
            for i in range(5):
                a, z0, z1, w = 21 + i * 8.2, 4.715 + .012 * i, 4.965 - .008 * i, .0125
                x0, y0 = A(s * (a - 1.5), z0)
                x1, y1 = A(s * a, z1)
                holes.append([(x0 - w, y0 + w), (x0, y0), (x0 + w, y0 + w), (x1 + w, y1 - w), (x1, y1), (x1 - w, y1 - w)])
            for i in range(3):
                x0, y0 = A(s * (22 + 10 * i), 4.640 + .016 * i)
                holes.append([(x0 + .015 * math.cos(TAU * k / 6), y0 + .015 * math.sin(TAU * k / 6)) for k in range(6)])
            if broken and s > 0:
                tear = FR.jag(A(30, 5.118), A(23, 4.86), .045, .020, 5)[:-1] + FR.jag(A(23, 4.86), A(37, 4.70), .045, .018, 6)[:-1] + FR.jag(A(37, 4.70), A(27, 4.535), .045, .014, 7)
                oo = [A(0, 4.455), A(12, 4.49)] + tear[::-1] + [A(0, 5.100)]
                FR.sheet(b, FR.torn(face, tear, .13, .085, 2), oo, step=.045, t=.022, mat=GN, wall="steel", bevel=.002, smooth=40)
                tear = FR.jag(A(74, 4.68), A(69, 5.15), .05, .022, 8)
                oo = [A(97, 4.70), A(97, 5.165)] + tear[::-1]
                FR.sheet(b, FR.torn(face, tear, .11, .07, 4), oo, step=.05, t=.022, mat=GN, wall="steel", bevel=.002, smooth=40)
                continue
            FR.sheet(b, face, o, holes, step=.085, t=.030, mat=GN, wall=DK, bevel=.0035)
            FR.border(b, face, o, .026, .011, mat=GN)
        for s in (1, -1):
            if broken and s > 0:
                continue
            for a, z in ((70, 4.73), (88, 4.76), (88, 5.06), (70, 4.95)):
                rivet(b, aim(H(s * a, z, .004), H(s * a, z, .2)), .014)
        # riveted cross: the eye slit is cut through its arms
        cz = FR.on(wrap(H, (-90, 90), 5.40, 4.96, .037), .94, .44)

        def B(a, z):
            return (a + 90) / 180 * .94, z - 4.96
        for s in (1, -1):
            if broken and s > 0:
                o = [B(4, 5.245), B(4, 5.185), B(30, 5.215), B(44, 5.235), B(50, 5.275), B(40, 5.285)]
                FR.sheet(b, cz, o, step=.09, t=.022, mat=BR, wall=GN, bevel=.003)
                continue
            o = [B(s * a, z) for a, z in ((4, 5.036), (56, 5.090), (74, 5.035), (82, 5.060), (82, 5.285), (74, 5.315), (56, 5.262), (4, 5.245))]
            slot = [B(s * a, z) for a, z in ((9, 5.098), (34, 5.116), (60, 5.142), (63, 5.182), (56, 5.206), (34, 5.186), (9, 5.158))]
            FR.sheet(b, cz, o, [slot], step=.09, t=.030, mat=BR, wall=BR, bevel=.004)
            for a, z in ((16, 5.215), (38, 5.235), (18, 5.066), (40, 5.085), (69, 5.235), (69, 5.085), (77, 5.16)):
                rivet(b, aim(H(s * a, z, .037), H(s * a, z, .2)), .012, "gold")
        rows = [(5.395, 15), (5.33, 8), (5.25, 7), (5.05, 7), (4.80, 8), (4.66, 9), (4.58, 17)]
        P = net([[H(-a, z, .041), H(0, z, .045), H(a, z, .041)] for z, a in rows])
        b.plate(P, us=[0, .5, 1], vs=linspace(0, 1, 7), t=.03, mat=BR, tmat=BR, bevel=.005, smooth=20)
        for z in (5.33, 5.13, 4.93, 4.76, 4.62):
            rivet(b, aim(H(0, z, .043), H(0, z, .2)), .013, "gold")
        # eyes: two angry slits in a dark recess
        for s in (-1,) if broken else (1, -1):
            P = wrap(H, (s * 14, s * 44), [(0, 5.137), (1, 5.166)], [(0, 5.121), (1, 5.152)], -.030)
            b.plate(P, us=5, vs=2, t=.01, mat="glow_red", bevel=0, back=False, flip=s < 0)
            P = wrap(H, (s * 20, s * 36), [(0, 5.136), (1, 5.156)], [(0, 5.128), (1, 5.148)], -.027)
            b.plate(P, us=3, vs=2, t=.01, mat="heat", bevel=0, back=False, flip=s < 0)
        # a bolted patch on one cheek, a sword cut from brow to chin on the other
        P = wrap(H, ((-90, -86), (-58, -66)), 5.02, 4.74, .018)
        armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.020, mat=RAW, trim=0, flip=False, rivets=[(.14, .12), (.86, .12), (.14, .88), (.86, .88)], r=.013, rmat="steel", weeps=[(.14, .2, .10), (.86, .2, .07)])
        if not broken:
            FR_ = FR.on(wrap(H, (0, 96), 5.50, 4.50, .008), .55, 1.0)
            scar(b, lambda x, y, k: FR_(x, y, k + (.030 if .53 < y < .80 else 0)), (.19, .93), (.33, .16), seed=8, w=.0095, n=9)
        # back of the head: shell, neck lames
        armour(b, wrap(H, (100, 260), 5.19, [(0, 4.72), (.5, 4.66), (1, 4.72)], .004), us=[0, .18, .36, .5, .64, .82, 1], vs=[0, .35, .7, 1], t=.030, trim=.026,
              rivets=[(.06, .15), (.06, .85), (.94, .15), (.94, .85), (.28, .9), (.72, .9)], r=.013)
        N_ = body_surf([(4.40, 4.40, .345, .30, .335, 0, .0), (4.72, 4.72, .276, .26, .272, 0, .0)], n=2.6)
        for i, (z0, z1) in enumerate(((4.740, 4.610), (4.640, 4.500))):
            armour(b, wrap(N_, (104 - 4 * i, 256 + 4 * i), z0, [(0, z1 + .03), (.5, z1), (1, z1 + .03)], .004 - .004 * i), us=[0, .25, .5, .75, 1], vs=2, t=.022,
                  trim=.022, sides="BLR", rivets=[(.05, .5), (.95, .5)], r=.012)
        # hinge discs carry the face plate
        for s in (1, -1):
            b.hub(T(s * .318, .012, 5.165) @ R("Y", 90), .062, .06, mat=GN, ring=BR, bolts=5, segs=14)
        if broken:      # machinery behind the missing cheek
            for z0, z1, o in ((4.60, 4.66, -.046), (5.02, 5.085, -.040)):
                band(b, H, z0, z1, o, mat=GN, n=8, angles=(4, 96), lip=.006, bevel=0)
            b.plate(wrap(H, (70, 98), 5.02, 4.66, -.040), us=3, vs=2, t=.02, mat=GN, bevel=.004, smooth=30)
            for i in range(4):
                z = 4.70 + i * .085
                b.tube([H(a, z, -.045) for a in (18, 34, 50, 66)], .016, segs=5, mat=(BR, "copper")[i % 2])
            b.piston(H(70, 4.62, -.04), H(60, 5.06, -.03), r=.020, segs=8)
            with b.at(aim(H(40, 5.14, -.05), H(40, 5.14, .2))):
                b.lathe([(.064, 0), (.064, .05), (.052, .058), (.046, .030), (.020, .022), (0, .026)], segs=14, mats=[GN, BR, DK, DK, "glow_red"], caps=(False, False), smooth=30)
        crown(b, broken)


def prong(b, m, h, k, kind="whole"):
    """One point of the crown. kind: whole, bowed (bent over by a blow), stump (broken off), melted."""
    if kind == "stump":
        with b.at(m):
            o = [(-.050 * k, -.02), (.050 * k, -.02), (.046 * k, .085), (.020 * k, .125), (.006 * k, .090), (-.014 * k, .150), (-.040 * k, .105)]
            b.prism(o, .030, mat="steel", side_mat=BR, bevel=.004)
        return
    if kind == "melted":
        with b.at(m):
            # slumped over the hoop like a candle, with two frozen runs
            b.tube([(0, -.02, 0), (.004, .09, .006), (.012, .165, .030), (.022, .170, .080), (.028, .110, .112), (.030, .020, .112), (.030, -.060, .092), (.030, -.110, .084)],
                   [.046, .040, .040, .038, .034, .026, .015, .020], segs=8, mat=BR, squash=.62)
            for x, L, r in ((-.040, .10, .012), (.066, .07, .010)):
                b.tube([(x * .5, .07, .020), (x, .02, .048), (x * 1.05, -.02 - L * .5, .044), (x * 1.05, -.02 - L, .042)], [r, r * .9, r * .8, r * 1.35], segs=6, mat=BR)
        return
    leaf(b, m, [(.036 * k, -.03), (.028 * k, .05), (.024 * k, h * .24), (.042 * k, h * .36), (.060 * k, h * .52), (.053 * k, h * .66), (.032 * k, h * .84), (.001, h)], .022,
         bend=.24 if kind == "bowed" else .03, mat=BR)
    with b.at(m):
        for s in two(b):
            if kind == "bowed" and s > 0:
                continue
            petal(b, [(.018 * k, h * .20), (.046 * k, h * .33), (.088 * k, h * .43), (.120 * k, h * .41), (.124 * k, h * .31), (.104 * k, h * .27)],
                  [.012 * k, .020 * k, .020 * k, .017 * k, .012 * k, .004], .013, BR)
        with b.at(T(0, h * .235, .004)):
            b.box((.074 * k, .032 * k, .050), mat=GN, bevel=.005)


PRONGS = [("whole", .47, -6, 0), ("bowed", .40, -16, -14), ("stump", .1, -6, 0), ("whole", .38, -10, 8), ("whole", .46, -4, -5), ("bowed", .42, -24, 16), ("melted", .2, -4, 0), ("whole", .40, -15, 12)]


def crown(b, broken=False):
    """Iron hoop with a brass band; points bent, one broken off, one melted. The broken head has lost its left half."""
    C = body_surf([(5.40, 5.40, .322, .352, .326, 0, -.012), (5.60, 5.60, .345, .372, .352, 0, -.012)], n=2.2, smooth=False)
    a0, a1 = (172, 378) if broken else (0, 360)
    n = 18 if broken else 32
    angles = linspace(a0, a1, n + 1)
    prof = [(5.425, .0), (5.420, .020), (5.440, .026), (5.446, .010), (5.538, .010), (5.544, .026), (5.566, .022), (5.566, -.008), (5.425, -.008)]
    r = random.Random(4)
    rings = []
    for i, a in enumerate(angles if broken else angles[:-1]):
        tear = broken and i in (0, n)
        rings.append([C(a + (r.uniform(-5, 5) if tear else 0), z + .010 * math.sin(math.radians(a * 2 + 40)), o + (.02 * r.random() if tear else 0)) for z, o in prof])
    rings = [[q[k] for q in rings] for k in range(len(prof))]
    b.loft(rings, mats=[BR, BR, BR, GN, BR, BR, BR, GN], caps=(False, False), closed=not broken, smooth=30, bevel=0)
    for i, (kind, h, lean, side) in enumerate(PRONGS):
        a = 45 * i
        if broken and 20 < a < 172:
            continue
        p, q = C(a, 5.53, .004), C(a, 5.53, .2)
        out = (q - p).normalized()
        m = Matrix((V((0, 0, 1)).cross(out), V((0, 0, 1)), out)).transposed().to_4x4()
        m.translation = p
        if broken and i in (0, 4):       # the two next to the break are bent
            kind, lean = "bowed", -26
        prong(b, m @ R("X", lean) @ R("Z", side), h, 1.10 if i % 2 == 0 else .92, kind)
        with b.at(aim(C(a, 5.492, .010), C(a, 5.492, .1), up=(0, 0, 1))):
            if i == 0:                   # one stone is left, the other settings are empty
                b.gem(.056, .078, .024, mat="crystal_red", frame=BR, fw=.013, fd=.014)
            elif i % 2 == 0:
                b.lathe([(.034, -.002), (.036, .016), (.026, .018), (.022, .004), (0, .003)], segs=8, mats=[BR, BR, DK, DK], caps=(False, False), smooth=30)
            else:
                rivet(b, ID, .020)
        a += 22.5
        if (broken and 20 < a < 172) or i in (1, 6):
            continue
        with b.at(T(*C(a, 5.55, .008)) @ R("X", 9 * math.sin(i * 2.1)) @ R("Y", 8 * math.cos(i * 1.7))):
            b.lathe([(.017, 0), (.010, .05), (.020, .075), (.024, .095), (.014, .115), (0, .150)], segs=6, mat=BR, caps=(False, False), smooth=50)
    for a, r_ in ((250, .24), (20, .16), (150, .20)):
        soot(b, C(a, 5.46, .03), r_, .55)


# ------------------------------------------------------------------ torso
def chest_surf():
    """Keeled like a ship's bow: one breastplate, no cushions."""
    return body_surf([
        (3.20, 3.20, .50, .40, .38, 0, 0, .02), (3.42, 3.42, .62, .48, .44, 0, 0, .07), (3.72, 3.72, .78, .57, .50, 0, 0, .13), (4.02, 4.02, .88, .62, .54, 0, 0, .16),
        (4.26, 4.26, .88, .58, .54, 0, 0, .12), (4.46, 4.46, .74, .46, .48, 0, 0, .05), (4.62, 4.62, .46, .32, .36, 0, 0, .0)], n=2.7)


def waist_surf():
    return body_surf([(2.94, 2.94, .465, .380, .34), (3.10, 3.10, .455, .385, .33), (3.28, 3.28, .495, .415, .35), (3.46, 3.46, .580, .470, .39)], n=2.7)


def hip_surf():
    return body_surf([(2.40, 2.40, .14, .18, .18), (2.60, 2.60, .34, .30, .30), (2.80, 2.80, .46, .36, .35), (3.00, 3.00, .50, .40, .38),
                      (3.12, 3.12, .46, .37, .35)], n=2.8)


KX = .0152                       # metres on the chest per degree, near the keel
WZ, WU, WD = 3.95, .48, .51      # window: height of its middle, reach upwards and downwards


def coals(pc, k=2.6):
    """Finer cracks for a bed of coals: the pattern is `k` times smaller than on machines."""
    p = pc["v"]
    pc["plate"] = [(float(p[i][0] + .6 * p[i][1]) * k, float(p[i][2]) * k, 0, 0) for f in pc["f"] for i in f]
    pc["has_uv"] = [1] * len(pc["f"])


def half_window(z):
    t = abs((z - WZ) / (WU if z > WZ else WD))
    return .375 * (1 - t ** 1.75) if t < 1 else 0.0


def window(n=14):
    """Almond outline of the reliquary window, counter-clockwise seen from the front (x to his left): [(x, z)]."""
    zs = [WZ + (WU if t > 0 else WD) * t for t in (math.cos(math.pi * i / n) for i in range(n + 1))]
    left = [(half_window(z), z) for z in zs]
    return left + [(-x, z) for x, z in left[::-1][1:-1]]


def breast(C, u, v, o=.030):
    zt = pl3(u, (0, 4.47), (.45, 4.545), (1, 4.34))
    zb = pl3(u, (0, 3.42), (.45, 3.55), (1, 3.80))
    z = lerp(zt, zb, v)
    w = half_window(z)
    return C(lerp((w + .012) / KX if w > 0 else 0, 92, u), z, o)


def pl3(u, a, b_, c):
    return lerp(a[1], b_[1], u / b_[0]) if u < b_[0] else lerp(b_[1], c[1], (u - b_[0]) / (c[0] - b_[0]))


def frame_point(C, x, z, h):
    return C(x / KX, z, h)


def reliquary(b, C, broken=False):
    """Furnace behind the breastplate: bowl of coals, brass almond frame, sunburst of bars, the red heart in its middle."""
    o = window()
    n = len(o)
    fp = lambda x, z, h: frame_point(C, x, z, h)
    ctr = (0.0, WZ)

    def ring(d, h):
        q = FR.inset(FR.ccw(o), d)
        return [fp(x, z, h) for x, z in q]
    bowl = [ring(-.005, .0), ring(.0, -.10), ring(.02, -.20), ring(.10, -.27), [fp(x * .25, WZ + (z - WZ) * .25, -.30) for x, z in FR.ccw(o)], [fp(0, WZ, -.30)] * n]
    coals(front_loft(b, bowl, [DK, DK, "coal", "coal", "coal"]))
    for k in range(9):                   # fire bars at the back, and the hottest spots between them
        a = TAU * k / 9 + .3
        p, q = (.13 * math.cos(a), WZ + .17 * math.sin(a)), (.19 * math.cos(a + .2), WZ + .27 * math.sin(a + .2))
        b.tube([fp(*p, -.22), fp(*q, -.20)], [.020, .008], segs=5, mat="heat")
    # frame: heavy rolled moulding with an inner step
    prof = [(-.052, .022), (-.050, .050), (-.030, .070), (-.008, .062), (.006, .040), (.022, .036), (.026, .018), (.026, -.06)]
    if not broken:
        front_loft(b, [ring(d, h) for d, h in prof], [BR, BR, BR, GN, BR, BR, BR])
    else:                                # his left half still sits, its ends are bent outwards
        q = FR.ccw(o)
        keep = [i for i, (x, z) in enumerate(q) if x > .02 or (z < WZ and x > -.20)]
        start = next(i for i in range(n) if i in keep and (i - 1) % n not in keep)
        idx = [(start + k) % n for k in range(len(keep))]
        rows = []
        for d, h in prof:
            g = FR.inset(q, d)
            rows.append([fp(*g[i], h + (.085 if k == 0 or k == len(idx) - 1 else .025 if k in (1, len(idx) - 2) else 0)) for k, i in enumerate(idx)])
        front_loft(b, rows, [BR, BR, BR, GN, BR, BR, BR], closed=False)
    for i in range(0, n, 2):
        x, z = FR.inset(FR.ccw(o), -.030)[i]
        if not broken or x > .1:
            rivet(b, aim(fp(x, z, .066), fp(x, z, .2)), .0135, GN)
    # sunburst: long straight rays and short ones in turn, from the heart to the frame
    rx, rz = .135, .190
    q = FR.ccw(o)
    N = 16
    for i in range(N):
        a = TAU * i / N
        d = V((math.cos(a), math.sin(a)))
        if broken and d.x < -.25:
            if i % 3 == 1:
                continue
        r0 = 1 / math.hypot(d.x / rx, d.y / rz)
        r1 = next(r for r in linspace(r0, .7, 120) if not FR.inside((d.x * r, WZ + d.y * r), q))
        lift = 0.0
        if broken and d.x < .1:          # burst outwards
            r1, lift = lerp(r0, r1, .45 + .25 * (i % 2)), .20
        s = V((-d.y, d.x))
        long_ = i % 2 == 0
        w0, w1 = (.021, .013) if long_ else (.012, .018)
        rows = []
        for t, w in ((0, w0), (.5, (w0 + w1) / 2), (1, w1)):
            c = V((d.x, d.y)) * lerp(r0 - .01, r1, t)
            h = .010 + lift * t * t
            rows.append([fp(c.x + s.x * w, WZ + c.y + s.y * w, h - .012), fp(c.x, WZ + c.y, h + .016), fp(c.x - s.x * w, WZ + c.y - s.y * w, h - .012), fp(c.x, WZ + c.y, h - .034)])
        b.loft(rows, mat=GN, caps=(True, True), smooth=20)
    # ring around the heart
    oval = [(rx * math.cos(TAU * k / 20), WZ + rz * math.sin(TAU * k / 20)) for k in range(20)]
    grow = lambda d, h: [fp(x * (1 + d / rx), WZ + (z - WZ) * (1 + d / rz), h) for x, z in oval]
    front_loft(b, [grow(.030, -.02), grow(.030, .030), grow(.018, .046), grow(.0, .034), grow(-.004, -.04)], [BR] * 4)
    with b.at(T(*fp(0, WZ, -.085)) @ R("X", 90)):
        heart(b, broken)
    for x in (-.052, .0, .052) if not broken else (.052,):           # the bars in front of it
        h = rz * math.sqrt(1 - (x / rx) ** 2)
        b.tube([fp(x, WZ - h, .024), fp(x * 1.1, WZ, .052), fp(x, WZ + h, .024)], .0085, segs=5, mat=GN)
    soot(b, fp(0, WZ + WU + .05, .05), .26, .75)
    soot(b, fp(0, WZ + WU + .22, .05), .24, .55)


def heart(b, broken):
    """Cut red stone with a white-hot core, weak point of the boss."""
    k = 1.26 if broken else 1.13
    a = [(.030, -.155), (.088, -.050), (.100, .035), (.062, .120), (.018, .150)]
    o = [(x * k, y * k) for x, y in a] + [(-x * k, y * k) for x, y in a[::-1]]
    n = len(o)
    vs = [(x, y, 0) for x, y in o] + [(x * .62, y * .66, .070) for x, y in o] + [(x * .22, y * .30, .098) for x, y in o]
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i] for i in range(n)] + [list(range(2 * n, 3 * n))]
    b.add(vs, fs, ["crystal_red"] * n + ["crystal_red"] * n + ["glow_red"], smooth=5)
    b.add([(x * 1.20, y * 1.16, -.02) for x, y in o], [list(range(n))], "heat")
    if broken:                           # split from the tip
        for p, q in (((-.02, .16), (.015, .05)), ((.015, .05), (-.03, -.05)), ((-.03, -.05), (.01, -.14))):
            b.tube([V((*p, .088)), V((*q, .100))], .007, segs=4, mat="heat")


def front_loft(b, rings, mats, closed=True, smooth=34):
    """Skin of equal rings that faces the viewer (-Y), whatever the order of the points."""
    n = len(rings[0])
    vs = [V(p) for r in rings for p in r]
    fs, ms = [], []
    for q in range(len(rings) - 1):
        for k in range(n if closed else n - 1):
            k2 = (k + 1) % n
            fs.append([q * n + k, q * n + k2, (q + 1) * n + k2, (q + 1) * n + k])
            ms.append(mats[q])
    # every strip shows its upper side: compare with the turning sense of the outline
    a = sum(r.x * s.z - s.x * r.z for r, s in zip(rings[0], rings[0][1:] + rings[0][:1]))
    if closed:
        inner = sum(r.x * s.z - s.x * r.z for r, s in zip(rings[-2], rings[-2][1:] + rings[-2][:1]))
        shrink = abs(inner) < abs(a)
        if (a > 0) != shrink:
            fs = [f[::-1] for f in fs]
    else:
        m = (rings[2][n // 2] - rings[1][n // 2]).cross(rings[1][n // 2 + 1] - rings[1][n // 2])
        if m.y < 0:
            fs = [f[::-1] for f in fs]
    return b.add(vs, fs, ms, smooth=smooth)


def torso(b, broken=False):
    C = chest_surf()
    with b.bone("spine_upper"):
        def inner(a, z):
            aa = (a + 180) % 360 - 180
            o = -.055
            if abs(aa) < 32 and 3.44 < z < 4.48 or broken and -84 < aa < 32 and 3.5 < z < 4.5:
                o = -.34
            return C(a, z, o)
        with b.hidden():
            b.loft([[inner(a, z) for a in range(0, 360, 15)] for z in (3.24, 3.42, 3.50, 3.72, 4.02, 4.26, 4.42, 4.56)], mat=DK)
        reliquary(b, C, broken)
        for s in two(b):
            # shoulder yoke, its pistons and the mail of the arm hole
            b.cyl((.50, .02, 4.20), (.90, .02, 4.20), .19, segs=12, mat=DK, bevel=0)
            b.cyl((.80, .02, 4.20), (.86, .02, 4.20), .225, segs=16, mat=GN, bevel=.012)
            b.piston((.48, -.30, 3.98), (.86, -.17, 4.12), r=.042, segs=8)
            sheet(b, [[C(a, z, -.018) for a in (74, 90, 106, 122, 138)] for z in (4.24, 3.95, 3.66, 3.36)], "mail", (0, 0, 3.8), walls="")
            if broken and s < 0:
                burst(b, C)
            else:
                P = lambda u, v: breast(C, u, v)
                armour(b, P, us=[0, .10, .22, .36, .52, .68, .84, 1], vs=[0, .10, .20, .31, .42, .53, .64, .75, .86, 1], t=.045, trim=.036, sides="RTB", walls="RTB", bevel=.005, edge="steel" if s > 0 else None,
                       rivets=[(u, v) for u, v in ((.86, .12), (.90, .40), (.90, .68), (.86, .90), (.56, .90))], r=.020, weeps=[(.86, .15, .16), (.90, .43, .12), (.90, .71, .18)],
                       dents=[(.62, .62, .10, .045)] if s > 0 else [(.46, .30, .09, .040), (.74, .55, .10, .035)])
                bp = FR.on(P, .90, 1.0)
                for q0, q1, k in (((.50, .36), (.72, .14), 1),) if s > 0 else (((.34, .86), (.62, .70), 2), ((.42, .36), (.66, .22), 3), ((.50, .33), (.70, .17), 6)):
                    scar(b, bp, q0, q1, seed=k, w=.009)
            # back plate, smooth, one ridge
            P = net([[C(a, z, o) for a in (178, 158, 136, 116)][::-1] for z, o in ((4.52, .022), (4.20, .046), (3.78, .036), (3.38, .014))], smooth=True)
            armour(b, P, us=[0, .33, .66, 1], vs=[0, .25, .5, .75, 1], t=.040, trim=.034, sides="LTB", rivets=[(.10, .1), (.10, .9)])
            # shoulder slope between collar and pauldron
            P = net([[(.34, -.30, 4.64), (.37, .02, 4.70), (.33, .30, 4.66)], [(.54, -.36, 4.58), (.58, .02, 4.64), (.53, .36, 4.59)],
                     [(.72, -.34, 4.44), (.78, .02, 4.48), (.72, .34, 4.44)]], smooth=True)
            armour(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.030, mat=DK)
            # burning ribs between breastplate and belt, like those of his soldiers
            coals(sheet(b, [[C(a, z, -.040) for a in (22, 38, 54, 72, 90, 108, 122)] for z in (3.84, 3.66, 3.48, 3.28)], "coal", (0, 0, 3.6), walls=""))
            for i in range(4):
                an = (24, 40, 56, 74, 92, 110, 126)
                bar(b, [C(a, 3.310 + .105 * i + .13 * ((a - 24) / 102) ** 1.4, .024) for a in an], lambda k, an=an: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), .05)), .042, .036, GN if i % 2 else DK)
            soot(b, C(84, 3.92, .03), .22, .5)
        # second plate bolted on the shield side, a harness strap on the other
        armour(b, wrap(C, (30, 84), [(0, 4.50), (1, 4.34)], [(0, 4.16), (.5, 4.06), (1, 4.12)], .066), us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1], mat=RAW, t=.034, trim=.024, sides="LRTB", back=False, dents=[(.30, .55, .2, .030)])
        stain(b, .50)
        for u, v in ((.14, .16), (.86, .20), (.5, .80)):
            a, z = lerp(30, 84, u), lerp(4.46, 4.12, v)
            bolt(b, aim(C(a, z, .068), C(a, z, .3)), .034, .022, "steel")
        pts = [(-62, 4.42), (-52, 4.24), (-50, 4.05), (-54, 3.86), (-64, 3.70)]
        if not broken:
            strap(b, [C(a, z, .042) for a, z in pts], [C(a, z, .2) - C(a, z, 0) for a, z in pts], w=.042, buckle=1, mat="harness")
        plackart(b, C)
        gorget(b)
        for s in (1, -1):
            stack(b, s)
        # clasps of the cloak and the chain between them
        ends = []
        for s in (1, -1):
            p, q = C(s * 40, 4.45, .050), C(s * 40, 4.45, .3)
            with b.at(aim(p, q, up=(0, 0, 1))):
                b.lathe([(.100, -.02), (.108, .012), (.098, .030), (.082, .024), (.078, .014), (.050, .020), (.036, .044), (0, .052)], segs=16, mats=[BR, BR, BR, GN, GN, BR, BR], caps=(False, False), smooth=36)
                for k in range(8):
                    a = TAU * k / 8
                    rivet(b, T(.064 * math.cos(a), .064 * math.sin(a), .016), .0115, BR)
            ends.append(p + (q - p).normalized() * .02)
        e0, e1 = ends
        if not broken:
            for drop, y, w in ((.150, -.66, .030), (.255, -.76, .024)):
                chain(b, [e0 + V((-.06, -.02, -.04)), (e0.x * .55, y, e0.z - drop), (e1.x * .55, y, e1.z - drop), e1 + V((.06, -.02, -.04))], w=w, step=.078 * w / .030, mat=BR)
        else:
            chain(b, [e0 + V((-.02, -.02, -.06)), e0 + V((-.03, -.06, -.3)), e0 + V((-.01, -.10, -.5)), e0 + V((-.02, -.14, -.66))], w=.030, step=.078, mat=BR)


def plackart(b, C):
    """Fluted belly plate under the window."""
    an = [-31, -26, -20, -14, -8, -2.5, 2.5, 8, 14, 20, 26, 31]
    of = [.0, .016, -.006, .022, -.002, .030, .030, -.002, .022, -.006, .016, .0]
    P = net([[C(a, 3.64 - .12 * max(0, 1 - abs(a) / 26), .046 + o * .4) for a, o in zip(an, of)],
             [C(a, 3.46 + .0006 * abs(a), .052 + o) for a, o in zip(an, of)],
             [C(a, 3.22 + .0040 * abs(a), .058 + o) for a, o in zip(an, of)]])
    armour(b, P, us=linspace(0, 1, 12), vs=[0, .5, 1], mat=DK, t=.034, sides="TB", trim=.026, smooth=16, rivets=[(.03, .35), (.03, .8), (.97, .35), (.97, .8)], weeps=[(.97, .4, .08)])


def gorget(b):
    """Collar: two lames with heat colours from the furnace below, high wall behind, open under the chin."""
    K = body_surf([(4.40, 4.40, .60, .53, .47, 0, .0), (4.56, 4.56, .455, .44, .40, 0, .0), (4.70, 4.70, .395, .405, .375, 0, .01), (4.94, 4.94, .385, .40, .385, 0, .02)], n=2.4)
    armour(b, wrap(K, (-62, 62), [(0, 4.60), (.5, 4.55), (1, 4.60)], [(0, 4.47), (.3, 4.44), (.5, 4.38), (.7, 4.44), (1, 4.47)], .034), us=[0, .15, .3, .5, .7, .85, 1], vs=[0, .5, 1], mat=HOT, sides="B", trim=.024,
           rivets=[(.08, .5), (.3, .55), (.7, .55), (.92, .5)])
    armour(b, wrap(K, (-58, 58), [(0, 4.70), (.5, 4.60), (1, 4.70)], [(0, 4.55), (.5, 4.50), (1, 4.55)], .006), us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.03, mat=HOT, sides="T", trim=.022, edge=BR)
    armour(b, wrap(K, (46, 314), [(0, 4.74), (.12, 4.82), (.30, 4.93), (.5, 4.96), (.70, 4.93), (.88, 4.82), (1, 4.74)], 4.53, .012),
           us=[0, .12, .21, .30, .40, .5, .60, .70, .79, .88, 1], vs=[0, .55, 1], t=.034, sides="TLR", edge=HOT, back=True, rivets=[(.06, .5), (.21, .5), (.79, .5), (.94, .5)], weeps=[(.06, .55, .08), (.94, .55, .08)])


def stack(b, s):
    """Short chimney behind a shoulder: riveted iron, brass mouth, fire deep inside; the left one is bent."""
    p, q = socket_smoke(s)
    ax = (q - p).normalized()
    L = (q - p).length
    k = 1.0 if s < 0 else .92
    m = p + ax * L * .5 + (V((.035, .0, 0)) if s < 0 else V((-.055, -.02, 0)))
    path = bezier([p, m, q], 5)
    rows = []
    N = 14
    x = ax.orthogonal().normalized()
    y = ax.cross(x)
    for i, c in enumerate(path):
        t = i / (len(path) - 1)
        r = k * lerp(.150, .116, t)
        rows.append([c + (x * math.cos(TAU * j / N) + y * math.sin(TAU * j / N)) * r * (1 - (.22 * max(0, 1 - abs(j - 3) / 2.5) * max(0, 1 - abs(t - .55) * 4) if s > 0 else 0)) for j in range(N)])
    b.loft(rows, mat=RAW, caps=(False, False), smooth=50)["dirt"] = [.50] * (len(rows) * N)
    for t, h in ((.10, .020), (.52, .014)):
        c = path[round(t * (len(path) - 1))]
        with b.at(aim(c, c + ax)):
            r = k * lerp(.150, .116, t)
            b.lathe([(r - .01, -h * 1.5), (r + .018, -h), (r + .018, h), (r - .01, h * 1.5)], segs=N, mat=GN, caps=(False, False))
    with b.at(aim(q, q + ax)):
        r = .116 * k
        b.lathe([(r - .01, -.085), (r + .020, -.070), (r + .020, -.045), (r + .010, -.035), (r + .016, .020), (r + .034, .055), (r + .020, .062), (r - .008, .030), (r - .014, -.16), (0, -.17)], segs=N,
                mats=[BR if s < 0 else GN] * 6 + [DK, DK, "coal"], caps=(False, False), smooth=36)
    soot(b, q, .34, .80)
    soot(b, p + ax * L * .6, .22, .4)


def burst(b, C):
    """Right breast blown open from inside: tongues of sheet steel, and behind them burning ribs."""
    W, H = .92, .98
    P = lambda u, v: breast(C, u, v)
    pos = FR.on(P, W, H)
    o = [(.10, 0), (W * .55, 0), (W, 0), (W, H * .5), (W, H), (W * .55, H), (.10, H), (.13, H * .78), (.03, H * .62), (.10, H * .45), (.02, H * .30), (.12, H * .18)]
    c = (.42, .52)
    hole, near, bentf = FR.petals(pos, c, n=9, r1=.335, r0=.205, seed=12, rho=.075)
    far = [q for q in FR.grid(o, .12, .12, .4, holes=[hole]) if all(math.hypot(q[0] - s[0], q[1] - s[1]) > .05 for s in near)]
    FR.sheet(b, bentf, o, [hole], pts=near + far, mat=GN, t=.036, wall="steel", bevel=.003, smooth=40)
    for x, y in ((.30, .90), (.62, .90), (.82, .62), (.80, .30), (.60, .08)):
        rivet(b, aim(bentf(x, y, 0), bentf(x, y, .2)), .020, GN)
    # built in the mirrored frame of his right side: positive angles
    coals(sheet(b, [[C(a, z, -.17) for a in (88, 70, 52, 34, 16)] for z in (4.42, 4.16, 3.90, 3.66, 3.50)], "coal", (0, .1, 3.96), walls=""))
    for i, z in enumerate((3.66, 3.80, 3.94, 4.08, 4.22)):
        an = (86, 68, 48, 28)
        bar(b, [C(a, z + .02 * math.sin(i * 2 + k), -.060 - .03 * (i == 2)) for k, a in enumerate(an)], lambda k, an=an: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), .05)), .040, .030, GN if i % 2 else RAW)
    for q in ([(.30, -.40, 3.70), (.42, -.68, 3.72), (.44, -.80, 3.50)], [(.52, -.34, 4.30), (.52, -.66, 4.24), (.55, -.76, 4.00)]):
        hose(b, q, .026, ribs=.05)
        e = V(q[-1])
        with b.at(aim(e, e + (e - V(q[-2])))):
            b.lathe([(.028, -.01), (.036, .0), (.026, .012), (.012, .002), (0, .0)], segs=8, mats=[BR, BR, DK, DK], caps=(False, False))
    for p, r, k in ((C(44, 4.50, .03), .30, .6), (C(80, 4.1, .03), .28, .5)):
        soot(b, p, r, k)


# ------------------------------------------------------------------ hips
def hips(b):
    W_, Hp = waist_surf(), hip_surf()
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, z, -.05) for a in range(0, 360, 20)] for z in (2.96, 3.10, 3.28, 3.44)], mat="rubber")
        for i, (z0, z1) in enumerate(((3.42, 3.28), (3.31, 3.19), (3.21, 3.11))):
            armour(b, wrap(W_, (-40, 40), [(0, z0), (.5, z0 - .03), (1, z0)], [(0, z1), (.5, z1 - .045), (1, z1)], lambda u, v: .012 + .026 * v + .020 * max(0, 1 - abs(u - .5) * 5)),
                   us=[0, .25, .5, .75, 1], vs=2, t=.026, trim=.018, sides="B", mat=GN if i % 2 else DK, smooth=16)
        for s in two(b):                 # burning ribs in the flanks
            coals(sheet(b, [[W_(a, z, -.030) for a in (34, 52, 72, 94, 112)] for z in (3.44, 3.28, 3.12, 2.99)], "coal", (0, 0, 3.2), walls=""))
            for i in range(4):
                an = (36, 54, 76, 98, 116)
                bar(b, [W_(a, 3.055 + .108 * i + .030 * (a - 36) / 80, .030) for a in an], lambda k, an=an: V((math.sin(math.radians(an[k])), -math.cos(math.radians(an[k])), .05)), .056, .034, GN if i % 2 else DK)
            sheet(b, [[W_(a, z, -.008) for a in (112, 130, 150, 172)] for z in (3.46, 3.2, 2.98)], "mail", (0, 0, 3.2), walls="")
            b.piston((.44, .24, 3.04), (.54, .27, 3.46), r=.034, segs=8)
            soot(b, W_(80, 3.46, .02), .17, .6)
        for i in range(4):
            with b.at(T(0, .35 + .02 * abs(i - 1.3), 3.02 + i * .125)):
                b.box((.17, .11, .095), mat=GN, bevel=.014, taper=(.8, .7))
    with b.bone("pelvis"):
        with b.hidden():
            b.loft([[Hp(a, z, -.03) for a in range(0, 360, 24)] for z in (2.42, 2.60, 2.80, 3.00, 3.10)], mat=DK)
        for s in two(b):
            b.cyl((.26, 0, 2.77), (.42, 0, 2.77), .175, segs=12, mat=GN, bevel=0)
        # war belt, wide and worn; the big buckle is a plain brass ring with its tongue
        band(b, Hp, 2.965, 3.135, .046, mat="leather", n=28, lip=.008)
        for a in (30, 47, -30, -47, 84, 108, -84, -108, 150, -150):
            with b.at(aim(Hp(a, 3.050, .050), Hp(a, 3.050, .2), up=(0, 0, 1))):
                b.lathe([(.036, -.004), (.030, .012), (.010, .016), (0, .020)], segs=8, mat=GN if abs(a) > 60 else BR, caps=(False, False), smooth=40)
        with b.at(aim(Hp(0, 3.045, .050), Hp(0, 3.045, .3), up=(0, 0, 1))):
            b.lathe([(.150, -.010), (.160, .018), (.145, .040), (.112, .040), (.098, .018), (.098, -.010)], segs=18, mat=BR, caps=(False, False), smooth=34)
            b.lathe([(.098, .004), (0, .004)], segs=12, mat="leather", caps=(False, False))
            b.box((.034, .230, .030), mat="steel", bevel=.006)
            with b.at(T(-.175, 0, .006)):
                b.box((.08, .19, .024), mat=GN, bevel=.006)
        mail_skirt(b)
        fauld(b)
        for a, w, h in ((66, .15, .19), (-76, .17, .15)):        # pouches
            with b.at(aim(Hp(a, 2.93, .15), Hp(a, 2.93, .4), up=(0, 0, 1))):
                b.box((w, h, .09), mat="leather", bevel=.016, taper=(.86, .9))
                with b.at(T(0, h * .22, .050)):
                    b.box((w * .96, h * .52, .020), mat="harness", bevel=.006)
                rivet(b, T(0, h * .05, .060), .014, BR)
    surcoat(b)
    with b.bone("keys_1"):
        keys(b)
    with b.bone("trophy_1"):
        trophy(b)


def skirt_surf():
    return body_surf([(3.02, 3.02, .515, .420, .400), (2.80, 2.80, .665, .535, .490), (2.50, 2.50, .780, .580, .560), (2.16, 2.16, .800, .570, .580)], n=2.7)


def mail_skirt(b):
    F = skirt_surf()
    r = random.Random(7)
    N = 36
    rows = [[F(360 * i / N, z, -.045 + .016 * math.sin(i * 1.9) * k) for i in range(N + 1)] for z, k in ((2.94, 0), (2.74, .6), (2.54, 1))]
    rows.append([F(360 * (i % N) / N, 2.30 + .05 * math.sin(i * 1.7) + .05 * (i % 2), -.050 + .018 * math.sin(i * 1.9)) for i in range(N + 1)])
    pc = sheet(b, rows, "mail", (0, 0, 2.6), walls="", back="mail", t=.008, smooth=60)

    def w(p):
        k = .55 * min(1, max(0, (2.86 - p.z) / .5))
        x = min(1, max(-1, p.x / .30))
        return {"pelvis": 1 - k * abs(x), "thigh.L": k * max(0, x), "thigh.R": k * max(0, -x)}
    weigh(b, pc, w)


def fauld(b):
    """Two flared hoops over the mail; the lower right one hangs loose on its last rivet."""
    F = skirt_surf()
    for i, (z0, z1) in enumerate(((3.00, 2.84), (2.88, 2.70))):
        for s in two(b):
            loose = i == 1 and s < 0
            with b.at(T(-.02, -.03, .0) @ R("Y", 4) if loose else ID):
                armour(b, wrap(F, (17 if i else 11, 92), z0, [(0, z1 - .02), (.5, z1 + .01), (1, z1 + .02)], -.008 * i + .010), us=[0, .25, .5, .75, 1], vs=2, t=.030, sides="B", mat=DK if i else GN,
                       rivets=[(.10, .55), (.5, .6), (.9, .55)], weeps=[(.5, .7, .06)] if i else [])
            armour(b, wrap(F, (95, 178), z0, [(0, z1 + .02), (1, z1 - .02)], -.008 * i + .010), us=[0, .33, .66, 1], vs=2, t=.030, sides="B", mat=DK if i else GN)


def surcoat(b):
    """What is left of his coat: a long front panel, heavy folds, torn hem, soaked with mud and oil."""
    r = random.Random(21)
    NU = 20
    panels = [(-.015, .235, .400, 2.90, 1.02, -.50, "cloth_red", 1.0, 0), (.47, .13, .20, 2.86, 1.62, -.47, "cloth_wine", .6, 1), (-.49, .15, .24, 2.86, 1.42, -.47, "cloth_wine", .6, 2)]
    for cx, w0, w1, z0, z1, y0, m, k, n in panels:
        nu = NU if n == 0 else 9
        hem = [r.uniform(-.02, .16) + (.16 if i % 3 == 1 else 0) for i in range(nu + 1)]
        if n == 0:
            for i, h in ((4, .46), (5, .60), (6, .30), (13, .34), (14, .62), (15, .40), (18, .30)):
                hem[i] = h
        rows = []
        vv = (0, .12, .26, .42, .58, .74, .88, 1) if n == 0 else (0, .25, .55, .8, 1)
        for v in vv:
            row = []
            for i in range(nu + 1):
                u = 2 * i / nu - 1
                z = lerp(z0, z1 + hem[i], v)
                t = (z0 - z) / (z0 - z1)
                fold = (.048 * math.sin(u * 6.1 + .6 + .5 * t) + .026 * math.sin(u * 13 + 1.1)) * (.25 + 1.0 * t) * (1 if n == 0 else .8)
                y = y0 - .17 * min(1, t * 2.4) - .05 * t + .10 * abs(u) ** 2 * (1 - .4 * t) + fold
                if n:
                    y += .05 * abs(u)
                row.append(V((cx + u * lerp(w0, w1, t) + .035 * math.sin(t * 4 + n) * t, y, z)))
            rows.append(row)
        pc = sheet(b, rows, m, (cx, 5, 2), walls="", back=m, t=.010, smooth=75)

        def w(p, cx=cx, n=n):
            t = (2.84 - p.z) / 1.74
            if n:
                k = min(.85, max(0, t * 2.6))
                return {"pelvis": 1 - k, "thigh.L" if cx > 0 else "thigh.R": k}
            q = min(3, max(0, t * 3 + .35))
            i = min(2, int(q))
            f = q - i
            names = ["pelvis", "surcoat_1", "surcoat_2", "surcoat_3"]
            return {names[i]: 1 - f, names[i + 1]: f}
        weigh(b, pc, w)
        soiled(b, pc, lambda p, z0=z0, z1=z1: (min(1, max(0, (z0 - p.z) / (z0 - z1))), .9 + .5 * math.sin(p.x * 23)))
        pc["dirt"] = [q * .62 for q in pc["dirt"]]


def keys(b):
    """The keys of the gate on an iron ring."""
    with b.at(T(*KEYS)):
        b.tube([(0, -.02, .10), (0, -.05, .02), (0, -.06, -.02)], .016, segs=6, mat="leather")
        with b.at(T(0, -.065, -.090) @ R("Z", 14)):
            b.tube([(.085 * math.cos(TAU * k / 14), 0, .085 * math.sin(TAU * k / 14)) for k in range(15)], .011, segs=5, mat="steel", caps=(False, False))
            for a, L, m, y in ((-17, .40, "steel", -.012), (4, .47, GN, .010), (24, .36, BR, -.004)):
                with b.at(R("Y", a), T(0, y, -.085)):
                    b.tube([(.045 * math.cos(TAU * k / 10), 0, -.045 + .045 * math.sin(TAU * k / 10)) for k in range(11)], .0125, segs=5, mat=m, caps=(False, False))
                    b.cyl((0, 0, -.088), (0, 0, -L), .0155, segs=7, mat=m, bevel=0)
                    b.cyl((0, 0, -.105), (0, 0, -.130), .024, segs=7, mat=m, bevel=0)
                    for z, w in ((-L + .020, .070), (-L + .070, .052), (-L + .105, .064)):
                        with b.at(T(w / 2, 0, z)):
                            b.box((w, .018, .026), mat=m, bevel=0)


def trophy(b):
    """Plate of a fallen player mech, ivory enamel with its gold border, hung up by a chain through a shot hole."""
    with b.at(T(*TROPHY)):
        chain(b, [(.06, .10, .16), (.02, -.03, .10), (-.02, -.09, .0), (-.03, -.10, -.12)], w=.030, step=.076, mat="steel")
        W, H = .60, .74
        P = lambda u, v: V(((u - .5) * W * (1 + .12 * (1 - v)) - .02, -.120 + .20 * (2 * u - 1) ** 2 + .05 * v * v - .05 * math.sin(3 * v) - .060 * max(0, 1 - abs(u - .46) * 3.2), -.10 - H * v))
        pos = FR.on(P, W, H)
        edge = [(.05, H), (W - .05, H), (W, H - .10), (W - .01, .40)]
        tear = FR.jag((W - .01, .40), (.30, .0), .08, .040, 4)[1:] + [(.26, .02)]
        rest = [(.0, .26), (.0, H - .10)]
        o = edge + tear + rest
        hole = [(W * .46 + .028 * math.cos(TAU * k / 8) * (1 + .2 * (k % 2)), H - .085 + .028 * math.sin(TAU * k / 8)) for k in range(8)]
        FR.sheet(b, FR.torn(pos, tear, .09, .050, 5), o, [hole], step=.085, t=.030, mat="ivory", wall="steel", back_mat=DK, bevel=.003, smooth=40)
        FR.border(b, pos, (rest + edge)[::-1], .046, .016, mat="gold", closed=False)
        scar(b, pos, (.36, .60), (.53, .44), seed=9, w=.010)
        with b.at(aim(pos(W * .46, H * .50, .012), pos(W * .46, H * .50, .3), up=(0, 0, 1))):     # its Aether crystal, dull and cracked
            b.gem(.110, .170, .036, mat="crystal", frame="gold", fw=.026, fd=.026)
            for p, q in (((-.03, .05), (.01, .005)), ((.01, .005), (-.012, -.055))):
                b.tube([(*p, .030), (*q, .038)], .0045, segs=3, mat="rubber")
        for x, y in ((.09, .62), (.50, .62), (.09, .34)):
            rivet(b, aim(pos(x, y), pos(x, y, .2)), .014, "gold")
        for q, r_ in (((.30, .10), .20), ((W * .46, H - .085), .10)):
            soot(b, pos(*q, .0), r_, .7)


# ------------------------------------------------------------------ arms
def pauldron_surf():
    x, y = SHO.x + .05, SHO.y
    return body_surf([(0, 4.90, .03, .03, .03, x - .06, y), (.10, 4.885, .20, .23, .23, x - .05, y), (.30, 4.79, .40, .42, .42, x - .02, y), (.60, 4.58, .545, .55, .55, x, y),
                      (1.0, 4.30, .600, .59, .59, x, y), (1.4, 4.00, .610, .595, .595, x, y), (1.8, 3.72, .600, .59, .59, x, y), (2.2, 3.46, .570, .56, .56, x, y)], n=2.35)


def shoulder_post(b):
    x, y = SHO.x, SHO.y
    b.cyl((x - .16, y, 4.50), (x - .16, y, 4.74), .10, segs=10, mat=GN, bevel=0)
    with b.at(T(x - .05, y, 4.70)):
        b.box((.40, .22, .08), mat=DK, bevel=0)


def big_pauldron(b):
    """Shield side: double dome, four lames, and the raised guard wall that covers the neck. Took a cannon ball and a claw."""
    shoulder_post(b)
    with b.at(T(SHO.x + .02, SHO.y, SHO.z + .02) @ S(1.10, 1.10, 1.05) @ T(*-SHO)):
        D = pauldron_surf()
        with b.hidden():
            b.plate(wrap(D, (-20, 200), .12, 1.5, -.075), us=9, vs=4, t=.012, mat=DK, bevel=0)
        bot = [(0, .80), (.14, .94), (.32, 1.04), (.5, 1.12), (.68, 1.04), (.86, .94), (1, .80)]
        dome = wrap(D, ((-70, -32), (250, 212)), .05, bot)
        armour(b, dome, us=linspace(0, 1, 17), vs=[0, .14, .28, .42, .56, .70, .84, 1], t=.046, trim=.040, rise=.014, smooth=65, sides="LRB", edge=BR, rivets=[(u, .87) for u in (.07, .19, .42, .58, .68, .81, .93)], r=.021,
               dents=[(.72, .50, .11, .055), (.95, 1.0, .09, -.040)], weeps=[(.58, .90, .07), (.68, .90, .09)])
        # second skin over the front, with the ball that never got through
        over = wrap(D, ((-18, -22), (78, 84)), [(0, .30), (.5, .20), (1, .30)], [(0, .84), (.5, .96), (1, .86)], .040)
        dents = [(.40, .56, .15, .100)]
        place = armour(b, over, us=linspace(0, 1, 11), vs=linspace(0, 1, 9), t=.034, trim=.030, mat=GN, edge="steel", smooth=65, sides="LRTB", dents=dents, back=False)
        for u, v in ((.08, .14), (.92, .14), (.08, .86), (.92, .86), (.5, .93)):
            bolt(b, place(u, v, .004), .032, .022, "steel")
        m = place(.40, .56, -.015)
        with b.at(m):
            b.lathe([(.100, -.05), (.128, .02), (.120, .075), (.085, .120), (.045, .141), (0, .147)], segs=14, mat=DK, caps=(False, False), smooth=80)
            r = random.Random(2)
            n = 22                        # torn lip thrown up around it
            rows = [[(q * (1 + e * r.uniform(-.10, .10)) * math.cos(TAU * k / n), q * (1 + e * r.uniform(-.10, .10)) * math.sin(TAU * k / n), z + e * r.uniform(-.022, .024)) for k in range(n)] for q, z, e in ((.126, .02, 0), (.146, .062, 1.3), (.172, .078, 1.6), (.240, .030, 1.2))]
            b.loft([x[::-1] for x in rows], mats=["rubber", GN, GN], caps=(False, False), smooth=25)
            for k in range(6):
                a = TAU * k / 6 + .4
                L = .24 + .08 * (k % 3)
                L += 0
            soot(b, (0, 0, .1), .27, .6)
        with b.at(T(*D(0, 0)) @ T(0, 0, -.045)):
            b.lathe([(.215, 0), (.225, .025), (.190, .052), (.120, .070), (.105, .098), (.060, .120), (0, .128)], segs=14, mats=[GN, "steel", GN, GN, GN, GN], caps=(False, False), smooth=36)
        for k in range(3):               # claw marks down the side
            P = FR.on(wrap(D, (84, 160), .30, 1.02, .004), 1.0, .62)
            gash(b, [(.10 + .13 * k, .56), (.20 + .13 * k, .34), (.24 + .12 * k, .05 + .03 * k)], lambda x, y, P=P: (P(x, y, .001), (P(x, y, .1) - P(x, y, 0)).normalized()), .015, n=6)
        with b.at(T(*D(128, .58, .0)) @ S(2.0)):
            arrow(b, V(), V((.72, .46, .50)).normalized(), .30)
        for i, (s0, s1, o) in enumerate(((.98, 1.32, -.014), (1.24, 1.58, -.006), (1.50, 1.84, .004), (1.76, 2.12, .016))):
            a = -14 + 8 * i
            armour(b, wrap(D, (a, 184 - a), s0, [(0, s1 - .12), (.25, s1 - .02), (.5, s1 + .07), (.75, s1 - .02), (1, s1 - .12)], lambda u, v, o=o: o + .042 * v),
                   us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .5, 1], t=.034, sides="BLR", smooth=40, mat=DK if i % 2 else GN, edge="steel" if i == 3 else None,
                   rivets=[(.07, .60), (.30, .70), (.70, .70), (.93, .60)], weeps=[(.30, .75, .07)] if i % 2 else [(.70, .75, .06)])
    # guard wall: a piece of battlement that stands on the dome and curls around the neck, one merlon shot away
    plan = [(1.36, -.27), (1.13, -.42), (.85, -.35), (.69, -.11), (.68, .16), (.80, .38)]
    top = [5.06, 5.15, 5.27, 5.37, 5.36, 5.22]
    MH = .165
    P = net([[(x + .06 * k, y - .05 * k * (i < 3), z + e) for i, (x, y) in enumerate(plan) for z, e in ((lerp(4.66 if i else 4.56, top[i], min(k, 1)), MH if k > 1 else 0),)] for k in (1.3, 1, .5, 0)], smooth=True)      # v = 1/3: foot of the merlons

    def coping(u0, u1, v, n, w=.052, h=.040, mat=BR):       # capstone of brass along an edge
        rows = []
        for k in range(n + 1):
            u = lerp(u0, u1, k / n)
            d = P(min(u + .02, 1), v) - P(max(u - .02, 0), v)
            o = V((d.y, -d.x, 0)).normalized()
            c = P(u, v) - o * .024
            rows.append([c - o * w, c + o * w, c + o * w * .72 + V((0, 0, h)), c - o * w * .72 + V((0, 0, h))])
        b.loft(rows, mat=mat, smooth=20, bevel=.005)
    armour(b, lambda u, v: P(u, lerp(1 / 3, 1, v)), us=[0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1], vs=[0, .33, .66, 1], t=.050, trim=.030, sides="LR", back=True, back_mat=GN, smooth=40,
           rivets=[(u, .55) for u in (.06, .24, .42, .60, .78, .94)], r=.022, rmat="steel", weeps=[(.24, .60, .10), (.60, .60, .08), (.42, .60, .12)])
    coping(0, 1, .335, 12, .046, .020, GN)
    for i, (u0, u1) in enumerate(((.0, .17), (.277, .447), (.553, .723), (.83, 1.0))):
        shot = i == 2
        jag = (lambda u: .42 + .34 * abs(math.sin(u * 7 + 1)) + .15 * u) if shot else (lambda u: 0)
        armour(b, lambda u, v, u0=u0, u1=u1, jag=jag: P(lerp(u0, u1, u), lerp(jag(u) / 3, .345, v)), us=3 if not shot else 6, vs=2, t=.050, trim=0, back=True, back_mat=GN, smooth=40)
        if not shot:
            coping(u0, u1, 0, 2)
    for u in (.16, .5, .84):
        p, q = P(u, .95), P(u, .62)
        b.loft([[c + V((dx * .030, dy * .030, 0)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c in (p, q)], mat=GN, caps=(False, True), smooth=10)


def raw_pauldron(b):
    """Mace side: light, patched up in the field with two sheets of raw riveted iron; mail and straps show below."""
    shoulder_post(b)
    with b.at(T(SHO.x - .03, SHO.y, SHO.z) @ S(.88, .92, .90) @ T(*-SHO)):
        D = pauldron_surf()
        with b.hidden():
            b.plate(wrap(D, (-20, 200), .12, 1.3, -.060), us=9, vs=4, t=.012, mat=DK, bevel=0)
        for a0, a1, o, bot, dn in (((-60, -28), (98, 100), .030, [(0, .84), (.3, 1.02), (.62, .96), (1, 1.10)], [(.42, .55, .15, .060)]), ((90, 92), (240, 208), .0, [(0, 1.06), (.5, 1.0), (1, .80)], [(.5, .6, .14, .045)])):
            P = wrap(D, (a0, a1), .06, bot, lambda u, v, o=o: o + .012 * math.sin(7 * u + 3 * v))
            armour(b, P, us=linspace(0, 1, 9), vs=[0, .2, .4, .6, .8, 1], t=.040, trim=0, mat=RAW, smooth=45, bevel=.006, dents=dn, rivets=[(u, .90) for u in (.08, .30, .52, .74, .93)], r=.026, rmat="steel",
                   weeps=[(.30, .2, .1)] if o else [])
            stain(b, .52)
        for s in (.20, .36, .52, .68, .84, .98):     # seam with hammered bolts
            bolt(b, aim(D(95, s, .030), D(95, s, .3)), .030, .022, "steel")
        with b.at(T(*D(0, 0)) @ T(0, 0, -.03)):
            b.lathe([(.130, 0), (.140, .020), (.105, .050), (.050, .075), (0, .085)], segs=10, mat=GN, caps=(False, False), smooth=40)
        for i, (s0, s1, o) in enumerate(((.98, 1.34, -.022), (1.24, 1.62, -.026))):
            a = -6 + 12 * i
            armour(b, wrap(D, (a, 180 - a), s0, [(0, s1 - .12), (.25, s1 - .02), (.5, s1 + .07), (.75, s1 - .02), (1, s1 - .12)], lambda u, v, o=o: o + .040 * v),
                   us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .5, 1], t=.034, sides="BLR", smooth=40, mat=DK if i % 2 else GN, rivets=[(.07, .60), (.30, .70), (.70, .70), (.93, .60)], weeps=[(.30, .75, .08)])
        for a in (24, 150):
            pts = [(s, .050 - .02 * abs(s - .9)) for s in (.55, .80, 1.05, 1.30, 1.52)]
            strap(b, [D(a, s, o) for s, o in pts], [D(a, s, .3) - D(a, s, 0) for s, o in pts], w=.040, buckle=2, mat="harness")


def stain(b, k, mat=RAW):
    """Oil and soot on everything of one surface that was built in this frame so far."""
    m = b._mat(mat)
    for pc in b.pieces:
        if "dirt" not in pc and m in pc["mats"]:
            pc["dirt"] = [k * (1 + .22 * math.sin(p[0] * 9 + p[2] * 13) * math.cos(p[1] * 11)) for p in pc["v"]]


def sleeve(b, U, zs, N=14, seed=1):
    """Mail sleeve in soft folds."""
    r = random.Random(seed)
    b.loft([[U(360 * k / N, z, .018 * math.sin(k * 1.7 + i * 2.1) + (.020 if i % 2 else 0)) for k in range(N)] for i, z in enumerate(zs)][::-1], mat="mail", caps=(False, False), smooth=60)


def arm(side):
    def fn(b):
        L = side == "L"
        with b.at(ID if L else MIRROR):
            with b.bone(f"shoulder.{side}"):
                (big_pauldron if L else raw_pauldron)(b)
            with b.bone(f"upper_arm.{side}"), b.at(UA):
                b.lathe([(0, -.25), (.13, -.21), (.215, -.11), (.235, 0), (.215, .11), (.12, .21), (0, .24)], segs=12, mat=DK, caps=(False, False))
                b.cyl((0, 0, -.10), (0, 0, -UL + .06), .125, .110, segs=10, mat=DK, bevel=0)
                U = body_surf([(-.12, -.12, .225, .225, .225), (-.26, -.26, .205, .210, .215), (-.50, -.50, .215, .225, .228), (-.80, -.80, .182, .188, .194)], n=2.6)
                sleeve(b, U, (-.14, -.26, -.38, -.50, -.62, -.72, -.79), seed=3 if L else 4)
                if L:
                    armour(b, wrap(U, (10, 176), [(0, -.36), (1, -.36)], [(0, -.68), (.35, -.74), (.6, -.78), (1, -.68)], .030), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], rivets=[(.10, .2), (.10, .84), (.90, .2), (.90, .84)])
                else:
                    for z, k in ((-.42, 2), (-.62, 5)):
                        strap_around(b, U, z, 0, 180, .034, n=9, w=.036, buckle=k, mat="harness")
                    armour(b, wrap(U, (52, 128), [(0, -.36), (.5, -.32), (1, -.36)], [(0, -.66), (.5, -.74), (1, -.66)], .050), us=[0, .5, 1], vs=[0, .5, 1], mat=DK, rivets=[(.5, .2), (.5, .8)])
                for s in (-1, 1):
                    b.piston((s * .085, -.155, -.66), (s * .085, -.150, -UL + .03), r=.038, segs=8)
                    with b.at(T(s * .138, 0, -UL + .09)):
                        b.box((.042, .17, .30), mat=GN, bevel=.010, taper=(1, .8))
            with b.bone(f"forearm.{side}"), b.at(FA):
                forearm(b, L)
            with b.at(HAND[side]):
                hand(b, side)
    return fn


def forearm(b, L):
    b.hub(R("Y", 90), .150, .40, mat=DK, ring=GN, bolts=6, segs=16)
    b.cyl((0, 0, 0), (0, 0, -FL + .04), .120, .100, segs=10, mat=DK, bevel=0)
    F = body_surf([(.06, .06, .180, .190, .210), (-.12, -.12, .220, .225, .240), (-.40, -.40, .245, .250, .255), (-.62, -.62, .275, .280, .280), (-.80, -.80, .245, .250, .248)], n=3.0)
    cop = net([[(.215, .02, .16), (.16, .17, .22), (0, .235, .25), (-.16, .17, .22), (-.215, .02, .16)],
               [(.262, -.06, .02), (.215, .235, .03), (0, .375, .05), (-.215, .235, .03), (-.262, -.06, .02)],
               [(.235, .0, -.16), (.18, .225, -.17), (0, .290, -.20), (-.18, .225, -.17), (-.235, .0, -.16)]], smooth=True)
    armour(b, cop, us=linspace(0, 1, 9), vs=[0, .25, .5, .75, 1], rivets=[(.10, .5), (.90, .5)], mat=GN)
    fan = net([[(.285, .20, .21), (.330, .02, .27), (.285, -.15, .17)], [(.300, .27, .02), (.372, .02, .02), (.300, -.23, .01)], [(.280, .17, -.16), (.330, .01, -.27), (.280, -.14, -.15)]], smooth=True)
    armour(b, fan, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.032, flip=True, mat=DK, edge=BR if not L else None, back=True, rivets=[(.5, .5)], r=.034, rmat="steel")
    # vambrace: outer shell with a keel, inner shell of the other metal, one strap
    armour(b, wrap(F, (4, 184), [(0, -.16), (.5, -.22), (1, -.16)], [(0, -.585), (.5, -.60), (1, -.585)], lambda u, v: .006 + .030 * max(0, 1 - abs(u - .48) * 4)),
           us=[0, .14, .3, .48, .66, .84, 1], vs=[0, .33, .66, 1], t=.038, edge=None if L else "steel", rivets=[(.07, .14), (.07, .86), (.93, .14), (.93, .86)], weeps=[(.07, .2, .09), (.93, .2, .12)], dents=[(.30, .55, .16, .030)])
    armour(b, wrap(F, (190, 358), [(0, -.20), (.5, -.25), (1, -.20)], -.585, -.006), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.032, mat=DK)
    strap_around(b, F, -.43, 178, 366, .016, n=9, w=.040, buckle=6, mat="harness")
    if not L:
        P = FR.on(wrap(F, (100, 176), -.20, -.58, .010), .36, .38)
        scar(b, P, (.04, .30), (.30, .10), seed=12, w=.010)
    band(b, F, -.605, -.685, .012, n=18, mat=GN if L else BR)
    for k in range(8):
        rivet(b, aim(F(45 * k + 22, -.645, .012), F(45 * k + 22, -.645, .2)), .015, "steel")
    armour(b, wrap(F, (-6, 350), -.680, [(0, -.80), (.27, -.845), (.5, -.80), (.77, -.825), (1, -.80)], lambda u, v: -.012 + .050 * v), us=linspace(0, 1, 15), vs=2, t=.032, sides="B", mat=DK)


# ------------------------------------------------------------------ legs
def leg(side):
    def fn(b):
        with b.at(ID if side == "L" else MIRROR):
            with b.bone(f"thigh.{side}"):
                tassets(b, side)
                with b.at(TH):
                    thigh(b, side)
            with b.bone(f"shin.{side}"), b.at(SN):
                shin(b, side)
            with b.at(FT):
                foot(b, side)
    return fn


def tassets(b, side):
    """Hip plates on buckled straps. Left: whole. Right: shorter, its corner is torn off."""
    Q = body_surf([(2.92, 2.92, .25, .30, .30, .33, 0), (2.68, 2.68, .330, .430, .38, .345, 0), (2.44, 2.44, .490, .550, .49, .37, 0), (1.94, 1.94, .575, .60, .54, .41, 0)], n=2.8)
    L = side == "L"
    bot = [(0, 2.16), (.22, 2.04), (.5, 1.95), (.78, 2.04), (1, 2.18)] if L else [(0, 2.16), (.22, 2.06), (.42, 2.02), (.55, 2.16), (.70, 2.13), (.84, 2.30), (1, 2.34)]
    armour(b, wrap(Q, (-10, 50), 2.80, bot, lambda u, v: .004 + .020 * max(0, 1 - abs(u - .5) * 3) - .075 * max(0, 1 - v * 4.5)),
           us=[0, .17, .33, .42, .55, .70, .84, 1], vs=[0, .20, .36, .52, .68, .84, 1], t=.040, trim=.034, sides="LRB", edge="steel" if L else None, back=True, rivets=[(.15, .82), (.85, .82)], r=.020, weeps=[(.15, .45, .2), (.85, .4, .15)],
           dents=[(.70, .55, .16, .034), (.02, .95, .16, -.030)] if L else [(.30, .62, .17, .038), (.60, .95, .2, -.055)])
    armour(b, wrap(Q, (44, 112), 2.80, [(0, 2.20), (.5, 2.02), (1, 2.20)], lambda u, v: .034 - .085 * max(0, 1 - v * 4.2)), us=[0, .25, .5, .75, 1], vs=[0, .25, .45, .65, .83, 1], t=.040, trim=.034, mat=DK, sides="LRB", back=True,
           rivets=[(.15, .80), (.85, .80)], r=.020, dents=[(.55, .62, .17, .032)] if L else [(.35, .75, .16, .030), (.95, .95, .2, -.03)], weeps=[(.5, .35, .18)])
    armour(b, wrap(Q, (108, 160), 2.80, [(0, 2.26), (.5, 2.14), (1, 2.24)], lambda u, v: .010 - .060 * max(0, 1 - v * 4.5)), us=[0, .33, .66, 1], vs=[0, .22, .6, 1], t=.036, trim=.030, sides="LRB", mat=GN)
    tq = FR.on(wrap(Q, (-10, 50), 2.50, 2.10, .024), .64, .40)
    scar(b, tq, (.14, .34) if L else (.40, .36), (.42, .10) if L else (.14, .14), seed=6, w=.0095)
    for a, o in ((4, .012), (34, .012), (78, .040)):
        zs = (2.72, 2.64, 2.56, 2.48, 2.41)
        P = [Q(a, z, o + .010 * max(0, 1 - abs(i - 1))) for i, z in enumerate(zs)]
        strap(b, P, [Q(a, z, o + .1) - Q(a, z, o) for z in zs], w=.042, buckle=2, mat="leather")


def thigh(b, side):
    b.lathe([(0, -.20), (.13, -.16), (.185, -.07), (.190, .01), (.14, .12), (0, .17)], segs=12, mat=DK, caps=(False, False))
    b.cyl((0, 0, -.10), (0, 0, -TL + .08), .165, .140, segs=10, mat=DK, bevel=0)
    Q = body_surf([(-.20, -.20, .265, .270, .265), (-.50, -.50, .300, .310, .290), (-.85, -.85, .268, .285, .265), (-1.02, -1.02, .262, .280, .260)], n=2.9)
    armour(b, wrap(Q, (-82, 100), -.36, [(0, -.90), (.25, -.96), (.45, -1.00), (.72, -.96), (1, -.92)], lambda u, v: .008 + .030 * max(0, 1 - abs(u - .45) * 3.2)),
           us=[0, .14, .30, .45, .60, .80, 1], vs=[0, .33, .66, 1], t=.042, mat=GN, rivets=[(.09, .86), (.91, .86), (.25, .88), (.66, .88)], r=.019)
    sleeve(b, lambda a, z, o=0: Q(a, z, o * .8 - .035), (-.40, -.55, -.70, -.85, -.98, -1.06), N=14)
    strap_around(b, Q, -.80, 92, 282, .006, n=9, w=.040, buckle=1, mat="harness")
    for s in (-1, 1):
        b.piston((s * .125, -.190, -.90), (s * .125, -.170, -TL + .05), r=.044, segs=8)
        with b.at(T(s * .172, 0, -TL + .10)):
            b.box((.052, .22, .36), mat=GN, bevel=.012, taper=(1, .8))


def shin(b, side):
    b.hub(R("Y", 90), .185, .50, mat=DK, ring=GN, bolts=8, segs=18)
    b.cyl((0, 0, 0), (0, 0, -SL + .04), .145, .110, segs=10, mat=DK, bevel=0)
    # poleyn: keeled knee over two lames, fan on the outside
    for dz, o in ((.13, -.030), (-.24, -.040)):
        z = dz
        P = net([[(-.215, -.120, z + .16), (-.12, -.265, z + .175), (0, -.325, z + .15), (.12, -.265, z + .175), (.215, -.120, z + .16)], [(-.245, -.100, z - .02), (-.135, -.300, z - .03), (0, -.370, z - .06), (.135, -.300, z - .03), (.245, -.100, z - .02)]])
        armour(b, P, us=linspace(0, 1, 7), vs=2, t=.030, mat=DK, sides="TB", trim=.022)
    kn = net([[(-.195, -.165, .22), (-.11, -.265, .255), (0, -.315, .215), (.11, -.265, .255), (.195, -.165, .22)],
              [(-.275, -.110, .06), (-.155, -.335, .08), (0, -.430, .07), (.155, -.335, .08), (.275, -.110, .06)],
              [(-.268, -.120, -.08), (-.150, -.330, -.11), (0, -.445, -.12), (.150, -.330, -.11), (.268, -.120, -.08)],
              [(-.180, -.200, -.22), (-.090, -.285, -.32), (0, -.335, -.42), (.090, -.285, -.32), (.180, -.200, -.22)]], smooth=True)
    armour(b, kn, us=linspace(0, 1, 9), vs=[0, .17, .3333, .5, .6667, .84, 1], t=.042, trim=.034, edge="steel", rivets=[(.10, .18), (.90, .18), (.14, .80), (.86, .80)], r=.019, back=True, dents=[(.72, .50, .14, .035)] if side == "R" else [(.25, .35, .12, .03)])
    with b.at(aim((0, -.440, -.03), (0, -.60, -.02), up=(0, 0, 1))):
        b.loft([[V((x * w, y * w, z)) for x, y in ((0, 1.5), (-1, 0), (0, -1.5), (1, 0))] for w, z in ((.075, -.03), (.066, .018), (.030, .052), (.004, .115 if side == "L" else .066))], mat="steel", caps=(False, True), smooth=10)
    fan = net([[(.290, .18, .19), (.345, -.01, .29), (.290, -.17, .18)], [(.305, .27, .0), (.400, .0, .0), (.305, -.24, .0)], [(.290, .16, -.19), (.345, -.02, -.30), (.290, -.16, -.18)]], smooth=True)
    armour(b, fan, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.034, flip=True, back=True, rivets=[(.5, .5)], r=.036, rmat=BR)
    N_ = body_surf([(-.08, -.08, .215, .215, .235), (-.40, -.40, .245, .245, .300), (-.75, -.75, .212, .215, .235), (-.95, -.95, .195, .205, .195), (-1.14, -1.14, .230, .255, .225)], n=2.8)
    armour(b, wrap(N_, (-84, 84), [(0, -.20), (.5, -.28), (1, -.20)], -.855, lambda u, v: .010 + .058 * max(0, 1 - abs(u - .5) * 3) * (1 - .4 * v)),
           us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .17, .34, .5, .66, .83, 1], t=.040, dents=[(.66, .45, .12, .030)] if side == "L" else [(.38, .70, .12, .034)], rivets=[(.08, .30), (.92, .30), (.08, .88), (.92, .88)], weeps=[(.08, .35, .2), (.92, .35, .14)])
    if side == "R":                      # splint riveted over a crack
        P = wrap(N_, (14, 58), -.38, -.72, .050)
        armour(b, P, us=3, vs=3, t=.03, trim=0, mat=RAW, rivets=[(.15, .1), (.85, .1), (.15, .9), (.85, .9)], rmat="steel")
    else:
        P = FR.on(wrap(N_, (10, 70), -.32, -.80, .040), .30, .48)
        scar(b, P, (.03, .36), (.26, .14), seed=14, w=.010)
    for z in (-.34, -.70):
        strap_around(b, N_, z, 78, 250, .024, n=8, w=.038, buckle=1, mat="harness")
    armour(b, wrap(N_, (90, 270), [(0, -.20), (.25, -.15), (.5, -.13), (.75, -.15), (1, -.20)], -.855, .004), us=[0, .14, .32, .5, .68, .86, 1], vs=[0, .33, .66, 1], t=.036, mat=DK, rivets=[(.07, .15), (.07, .85), (.93, .15), (.93, .85)])
    band(b, N_, -.850, -.935, .022, n=18, mat=GN)
    for i, (z0, z1, o) in enumerate(((-.930, -1.05, .0), (-1.03, -1.17, .008))):
        armour(b, wrap(N_, (-140, 140), z0, [(0, z1 + .04), (.5, z1 - .02), (1, z1 + .04)], lambda u, v, o=o: o + .030 * v), us=linspace(0, 1, 9), vs=2, t=.030, sides="BLR", mat=DK if i else GN, rivets=[(.06, .5), (.94, .5)], r=.015)
    for p, r_, k in ((N_(0, -.95, .05), .35, .35), (N_(180, -.95, .05), .35, .45)):
        soot(b, p, r_, k)


def foot(b, side):
    """Siege boot: iron-shod sole with cleats, lames, blunt toe cap with a ridge, mud of the whole road."""
    fb, tb = f"foot.{side}", f"toe.{side}"
    W, yh, yt, yb = .275, TOE[1], -.90, .33
    r = random.Random(5 if side == "L" else 9)
    sole = [(-W * .74, yb), (W * .74, yb), (W * .96, yb * .35), (W * 1.06, yh), (-W * 1.06, yh), (-W * .96, yb * .35)]
    toe = [(W * 1.06, yh), (W * 1.05, lerp(yh, yt, .45)), (W * .66, lerp(yh, yt, .88)), (W * .25, yt - .03), (-W * .25, yt - .03), (-W * .66, lerp(yh, yt, .88)), (-W * 1.05, lerp(yh, yt, .45)), (-W * 1.06, yh)]

    def mud(line, seed):
        """Crust that clings to the edge of the sole and climbs the plates here and there."""
        q = random.Random(seed)
        pts = [(lerp(p[0], e[0], k / 4), lerp(p[1], e[1], k / 4)) for p, e in zip(line, line[1:]) for k in range(4)] + [line[-1]]
        low, mid, top = [], [], []
        for i, (x, y) in enumerate(pts):
            h = .085 + .045 * math.sin(i * .83 + seed) + .030 * math.sin(i * 2.3) + q.uniform(0, .02)
            k = 1 + q.uniform(.03, .07) / .3
            low.append((x * k, y + .03 * (1 if y > 0 else -1) * q.random(), .004))
            mid.append((x * (k + .02), y * 1.02, h * .5))
            top.append((x * (.99 if h < .14 else .965), y, h))
        pc = sheet(b, [top, mid, low], "mud", (0, -.25, .1), walls="", smooth=70)
        pc["dirt"] = [.34 + .12 * math.sin(i * 1.3) for i in range(len(pc["v"]))]
    with b.bone(fb):
        with b.at(T(0, 0, .030)):
            b.prism(sole, .070, mat=DK, bevel=0, side_mat="rubber")
        with b.at(T(0, 0, .100)):
            b.prism([(x * 1.02, y * 1.01) for x, y in sole], .030, mat=GN, bevel=.008)
        for y in (.24, .06, -.14, -.34):
            with b.at(T(0, y, .016)):
                b.box((W * 1.7, .085, .034), mat="old_iron", bevel=0)
        b.cyl((-W * .86, 0, .46), (W * .86, 0, .46), .105, segs=12, mat=GN, bevel=.010)
        b.cyl((-W * .94, 0, .46), (W * .94, 0, .46), .052, segs=8, mat="steel", bevel=.008)
        with b.at(T(0, .01, .29)):
            b.box((W * 1.3, .32, .34), mat="harness", bevel=.025, taper=(.74, .62))
        for s in (-1, 1):
            b.piston((s * W * .66, .22, .14), (s * W * .52, .09, .46), r=.030, segs=8)

        def arch(y0, y1, w0, w1, h0, h1, dip=.06, ridge=.040, zb=.120):
            def P(u, v):
                a = math.radians(lerp(-90, 90, u))
                s, c = math.sin(a), math.cos(a)
                q = (abs(s) ** 2.7 + abs(c) ** 2.7) ** (-1 / 2.7)
                w, h = lerp(w0, w1, v), lerp(h0, h1, v)
                k = max(0, 1 - abs(u - .5) * 4)
                return V((w * s * q, lerp(y0, y1, v) - dip * abs(c) ** 1.5 * v, zb + (h - zb) * c * q + ridge * k))
            return P
        us = [0, .12, .30, .5, .70, .88, 1]
        for i, (y0, y1, h0, h1, o) in enumerate(((.08, -.15, .50, .435, .030), (-.12, -.31, .455, .370, .016), (-.28, -.45, .385, .310, .004))):
            armour(b, arch(y0, y1, W * 1.02 + o, W * 1.05 + o, h0 + o, h1 + o), us=us, vs=2, t=.032, sides="B", trim=.028, mat=DK if i % 2 else GN, rivets=[(.10, .5), (.90, .5)], r=.018, weeps=[(.90, .55, .05)])
        hs = body_surf([(0, .12, W * 1.02, .1, yb * 1.08), (1, .33, W * .96, .1, yb * .98), (2, .53, W * .80, .1, yb * .76)], n=3.0)
        armour(b, wrap(hs, (94, 266), [(0, 1.3), (.5, 2), (1, 1.3)], 0), us=[0, .2, .5, .8, 1], vs=[0, .5, 1], t=.032, trim=.030, sides="TLR", mat=GN, rivets=[(.10, .6), (.90, .6)], r=.016)
        mud([(x, y) for x, y in (sole[3], sole[2], sole[1], sole[0], sole[5], sole[4])], 31 + (side == "L"))
    with b.bone(tb):
        with b.at(T(0, 0, .030)):
            b.prism(toe, .070, mat=DK, bevel=0, side_mat="rubber")
        with b.at(T(0, 0, .100)):
            b.prism([(x * 1.02, y * 1.01) for x, y in toe], .030, mat=GN, bevel=.008)
        for y, w in ((-.56, 1.75), (-.74, 1.35)):
            with b.at(T(0, y, .016)):
                b.box((W * w, .085, .034), mat="old_iron", bevel=0)
        b.cyl((-W * .97, yh, .130), (W * .97, yh, .130), .050, segs=8, mat=GN, bevel=0)

        def cap(u, v):
            a = math.radians(lerp(-90, 90, u))
            s, c = math.sin(a), math.cos(a)
            q = (abs(s) ** 2.7 + abs(c) ** 2.7) ** (-1 / 2.7)
            w = W * (1.09 * max(0, 1 - v ** 2.9) ** .62 + .03)
            h = lerp(.320, .185, v ** 1.6)
            return V((w * s * q, lerp(yh + .03, yt, v) - .03 * abs(c) * v, .115 + (h - .115) * c * q + .040 * max(0, 1 - abs(u - .5) * 4) * (1 - v * .7)))
        armour(b, cap, us=us, vs=[0, .22, .45, .68, .86, 1], t=.032, trim=.032, sides="TB", mat=GN, edge="steel", rivets=[(.12, .28), (.88, .28), (.30, .20), (.70, .20)], r=.019)
        mud(toe, 41 + (side == "L"))
    for p, k in (((.0, -.30, .10), .45), ((0, -.80, .10), .45), ((0, .25, .10), .40)):
        soot(b, p, .30, k)


# ------------------------------------------------------------------ cloak
def cloak(b):
    """Heavy campaign cloak: a thick roll of cloth around the collar, deep folds, torn hem, longer on the mace side."""
    with b.bone("spine_upper"):
        for s in two(b):
            path = bezier([(.43, -.50, 4.46), (.50, -.38, 4.62), (.545, -.14, 4.74), (.53, .14, 4.78), (.36, .36, 4.78), (.0, .47, 4.76)], 3)
            rings = []
            N = 9
            for i, p in enumerate(path):
                d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
                x = d.cross(V((0, 0, 1))).normalized()
                y = x.cross(d)
                r = (.050 + .060 * min(1, i / 4)) * (1 + .10 * math.sin(i * 1.9 + s))
                rings.append([p + (x * math.cos(a) * 1.10 + y * math.sin(a) * .85) * r * (1 + .22 * math.sin(3 * a + i * .55)) for a in (TAU * k / N for k in range(N))])
            b.loft(rings, mat="cloth_wine", caps=(True, True), smooth=70)
    NU, NV = 44, 13
    r = random.Random(11)
    path = smooth_fn([(0, .50, 4.74, .50), (.07, .66, 4.44, .62), (.28, .82, 3.60, .90), (.58, .98, 2.35, 1.20), (.83, 1.10, 1.30, 1.42), (1, 1.20, .55, 1.56)])

    def pos(x, y, h=0.0):
        u, v = x / NU, max(0, min(1, -y / NV))
        yy, z, w = path(v)
        c = (u - .5) * 2
        q = u + .035 * math.sin(v * 4 + u * 5)
        fold = math.sin(q * 7.5 * math.pi + .8 * math.sin(v * 2.5)) + .38 * math.sin(q * 17 * math.pi + 1.3)
        fold = fold + .25 * math.sin(q * 15 * math.pi + .6)        # crests roll to one side
        amp = .016 + .125 * v ** .75
        hem = -.14 * math.sin(u * 5.1 + .6) * v ** 3 - .22 * max(0, c) * v ** 2
        return V((-c * w - .16 * v ** 1.5, yy - .22 * c * c * (1 - .45 * v) + fold * amp + h, z + hem + .03 * c * c * (1 - v)))
    top = [(NU * i / 22, 0) for i in range(23)]
    left = [(NU + .5 * r.uniform(-1, .2), -NV * i / 10) for i in range(1, 9)]
    rite = [(.5 * r.uniform(-.2, 1), -NV * i / 10) for i in range(8, 0, -1)]
    hem = []
    x = NU - .2
    deep = {4: 4.4, 9: 2.2, 15: 5.8, 20: 2.6, 26: 4.6}
    i = 0
    while x > .8:
        hem.append((x, -NV + r.uniform(.0, .9)))
        w = r.uniform(.6, 1.5)
        if i in deep:
            hem += [(x - .45, -NV + deep[i] * .55), (x - .60, -NV + deep[i]), (x - .90, -NV + deep[i] * .5)]
            x -= 1.05
        x -= w
        i += 1
    hem.append((.3, -NV + .9))
    o = top + left + hem + rite
    holes = []
    for cx, cy, w, h in ((11.5, -8.4, 1.5, .55), (30.5, -9.6, 2.2, .40), (36.5, -6.7, .9, .50)):
        holes.append([(cx + x * w * r.uniform(.7, 1.3), cy + y * h * r.uniform(.7, 1.3)) for x, y in
                      ((-1, .1), (-.55, -.5), (-.1, -.35), (.2, -1), (.6, -.5), (1, -.2), (.7, .4), (.25, .3), (-.1, .9), (-.5, .45))])
    oc = FR.ccw(o)
    pts = [p for p in ((i * 1.0, -j * 1.0) for i in range(1, NU) for j in range(1, NV)) if FR.inside(p, oc) and FR.dist(p, o) > .42 and all(not FR.inside(p, h) and FR.dist(p, h) > .35 for h in holes)]
    with b.bone("cape_1"):
        pc = FR.sheet(b, pos, o, holes, pts=pts, t=.018, mat="cloth_wine", wall="cloth_wine", back_mat="cloth_dark", bevel=0, smooth=80)
    soiled(b, pc, lambda p: (min(1, max(0, (4.4 - p.z) / 4.0)), .5 + .5 * math.sin(p.x * 11 + p.z)))
    # short second layer over the shoulders, held by the clasps
    N2 = 22
    rows = []
    for v in (0, .28, .55, .80, 1):
        rows.append([])
        for i in range(N2 + 1):
            x, y = NU * i / N2, -NV * v * (.215 + .05 * math.sin(i * 2.4) + (.05 if i % 4 == 1 else 0))
            rows[-1].append(pos(x, y, .035 + .050 * v) + V((.10 * (i / N2 - .5) * -2 * v, .020 * math.sin(i * 1.7) * v, 0)))
    with b.bone("cape_1"):
        pc = sheet(b, rows, "cloth_wine", (0, -1, 4.2), walls="", back="cloth_dark", t=.012, smooth=80)
    pc["dirt"] = [.58 + .20 * math.sin(p[0] * 9) for p in pc["v"]]
    for s in (1, -1):
        soot(b, socket_smoke(s)[0] + V((0, .25, .1)), .40, .6)


# ------------------------------------------------------------------ mace
def mace(b):
    """Flanged mace with a furnace in its head; grip centre at the origin of the socket, head along the bone."""
    with b.at(MIRROR @ HAND["R"] @ T(*GRIP) @ R("X", 90)), b.bone("socket_weapon_R"):
        b.lathe([(0, -.80), (.060, -.78), (.100, -.70), (.100, -.64), (.060, -.58), (.066, -.55), (.066, -.52), (.046, -.50)], segs=12, mat=BR, caps=(False, False))
        b.lathe([(.050, -.50), (.050, -.34)], segs=10, mat=DK, caps=(False, False))
        b.lathe([(.054, -.34), (.062, -.10), (.062, .10), (.054, .36)], segs=12, mat="leather", caps=(False, False))
        for i in range(8):
            with b.at(T(0, 0, -.29 + i * .085) @ R("X", 9)):
                b.lathe([(.058, -.014), (.069, 0), (.058, .014)], segs=10, mat="harness", caps=(False, False))
        for z, m in ((-.37, GN), (.39, BR), (1.02, GN)):
            b.lathe([(.050, z - .05), (.078, z - .032), (.078, z - .014), (.066, z), (.078, z + .014), (.078, z + .032), (.050, z + .05)], segs=12, mat=m, caps=(False, False))
        b.lathe([(.052, .42), (.055, 1.30), (.090, 1.46)], segs=10, mat=DK, caps=(False, False))
        for q in (0, math.pi):
            b.tube([(.055 * math.cos(q + 7 * t), .055 * math.sin(q + 7 * t), .46 + .50 * t) for t in linspace(0, 1, 13)], .0095, segs=4, mat=GN, caps=(False, False))
        with b.at(T(0, 0, 1.42) @ S(1.20) @ T(0, 0, -1.70)):
            b.lathe([(.075, 1.70), (.155, 1.755), (.178, 1.80), (.178, 1.85), (.150, 1.885), (.120, 1.89)], segs=16, mat=BR, caps=(False, False))
            b.lathe([(.120, 1.87), (.132, 1.90), (.132, 2.36), (.120, 2.40)], segs=14, mats=[DK, "coal", DK], caps=(False, False))
            b.lathe([(.120, 2.365), (.150, 2.37), (.182, 2.41), (.182, 2.46), (.140, 2.51), (.085, 2.54), (.092, 2.57), (.070, 2.60), (.045, 2.68), (0, 2.80)], segs=12, caps=(False, False),
                    mats=[GN, BR, BR, BR, GN, GN, GN, "steel", "steel"])
            soot(b, (0, 0, 2.47), .22, .55)
            for i in range(7):
                with b.at(R("Z", 360 / 7 * i)):
                    with b.at(R("X", 90)):
                        prof = [(.125, 1.83), (.205, 1.83), (.225, 1.90), (.300, 1.985), (.385, 2.05), (.485, 2.15), (.385, 2.205), (.315, 2.275), (.240, 2.35), (.215, 2.42), (.125, 2.42)]
                        if i == 2:           # chipped by a mech's blade
                            prof[5], prof[6] = (.415, 2.11), (.365, 2.19)
                        mid = [(x * .86 + .010, lerp(y, 2.13, .10)) for x, y in prof]
                        n = len(prof)
                        vs = [(x, y, 0) for x, y in prof] + [(x, y, z) for z in (.030, -.030) for x, y in mid]
                        fs = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n - 1)] + [[(k + 1) % n, k, 2 * n + k, 2 * n + (k + 1) % n] for k in range(n - 1)]
                        ms = ["steel" if 1 <= k <= 8 else GN for k in range(n - 1)] * 2 + [DK, DK]
                        fs += [list(range(n, 2 * n)), list(range(2 * n, 3 * n))[::-1]]
                        b.add(vs, fs, ms, smooth=12)
                        for z in (.030, -.030):
                            rivet(b, T(.250, 2.13, z) @ R("X", 0 if z > 0 else 180), .026, BR)
                with b.at(R("Z", 360 / 7 * (i + .5)), T(.140, 0, 2.13)):
                    b.box((.022, .022, .50), mat=GN, bevel=0)
                    b.add([(-.004, y, z) for y, z in ((-.045, -.17), (-.016, -.19), (-.016, .19), (-.045, .17))] + [(-.004, -y, z) for y, z in ((-.045, -.17), (-.016, -.19), (-.016, .19), (-.045, .17))],
                          [[0, 1, 2, 3], [7, 6, 5, 4]], "heat")


# ------------------------------------------------------------------ stance
STANCE = dict(hip=(-.07, -.02, -.17), pelvis=(3, 1.5, -9), lower=(3, 1, -4), chest=(4, 2, -7), neck=(4, 0, 6), head=(5, -3, 11),
              L=(.16, -.52, 6, 0), R=(-.12, .34, -22, 0), lift=6, mace=((-1.26, -.62, 2.66), (-.62, -.46, -.64), (.55, -.75, .1), (-.75, .65, .0)),
              shield=((.10, -.99, .08), (.03, .08, 1), (.46, -.34, -.82)))


def stance():
    """Weight on the right leg, the gate in front of the left side, the mace low, head down. Deformation of every bone in model space."""
    p = Pose(BONES)
    st, D = STANCE, p.D
    p.about("pelvis", *st["pelvis"], shift=st["hip"])
    p.about("spine_lower", *st["lower"])
    p.about("spine_upper", *st["chest"])
    p.about("neck", *st["neck"])
    p.about("head", *st["head"])
    for s_, m in (("L", ID), ("R", MIRROR)):
        hip, knee, ank = m @ HIP, m @ KNEE, m @ ANK
        dx, dy, yaw, lift = st[s_]
        g = V((ank.x, ank.y, 0))
        D[f"foot.{s_}"] = T(dx, dy, 0) @ T(*g) @ R("Z", yaw) @ T(*-g)
        h1, a1 = D["pelvis"] @ hip, D[f"foot.{s_}"] @ ank
        fwd = R("Z", yaw * .7).to_3x3() @ V((.25 if s_ == "L" else -.25, -1, 0))
        k1, a1, used = bent(h1, a1, TL, SL, fwd)
        p.say.append(f"leg.{s_} {used:.3f}")
        D[f"thigh.{s_}"] = moved(turn(knee - hip, V((0, -1, 0)), k1 - h1, fwd), hip, h1)
        D[f"shin.{s_}"] = moved(turn(ank - knee, V((0, -1, 0)), a1 - k1, fwd), knee, k1)
        sw, el, wr, hf = m @ SHO, m @ (FA @ V()), m @ (FA @ V((0, 0, -FL))), m @ HAND[s_]
        p.about(f"shoulder.{s_}", 0, 0 if s_ == "L" else st["lift"], 0)
        s1 = D[f"shoulder.{s_}"] @ sw
        e0 = el - (sw + wr) / 2
        if s_ == "L":
            n, top, out = st["shield"]
            f = turn(_n, (0, 0, 1), n, top)
            e1 = s1 + V(out).normalized() * UL
            D["forearm.L"] = moved(f, el, e1)
            D["upper_arm.L"] = moved(turn(el - sw, e0, e1 - s1, V((.5, .8, -.3))), sw, s1)
            p.say.append("shield at (%.2f %.2f %.2f)" % tuple(D["forearm.L"] @ SHC))
            continue
        g0, d0, k0 = hf @ GRIP, hf.to_3x3() @ V((0, -1, 0)), hf.to_3x3() @ V((0, 0, -1))
        g1, d1, edge, pole = (V(x) for x in st["mace"])
        h = turn(d0, k0, d1.normalized(), edge)
        e1, w1, used = bent(s1, g1 - h @ (g0 - wr), UL, FL, pole)
        D["hand.R"] = moved(h, wr, w1)
        pole = e1 - (s1 + w1) / 2
        D["upper_arm.R"] = moved(turn(el - sw, e0, e1 - s1, pole), sw, s1)
        D["forearm.R"] = moved(turn(wr - el, e0, w1 - e1, pole), el, e1)
        p.say.append("arm.R %.3f wrist %d deg, mace head (%.2f %.2f %.2f)" % (used, math.degrees((h @ k0).angle(w1 - e1)), *(g1 + d1.normalized() * 1.95)))
    # cloth and loose things hang again, the cloak blows to his right
    up = D["spine_upper"].to_euler()
    x = -math.degrees(up.x)
    p.about("cape_1", x * .7, 0, 2)
    p.about("cape_2", 2, 3, 1)
    p.about("cape_3", 4, 4, 1)
    p.about("cape_4", 5, 4, 0)
    p.about("cape_5", 6, 4, 0)
    x = -math.degrees(D["pelvis"].to_euler().x)
    p.about("surcoat_1", x - 4, 0, 2)
    p.about("surcoat_2", -4, 2, 0)
    p.about("surcoat_3", 8, 2, 0)
    p.about("keys_1", x - 2, 3, 0)
    p.about("trophy_1", x - 6, -2, 0)
    return p


# ------------------------------------------------------------------ build
def finish(ob, b, a, others, rays):
    """Occlusion, soot around fire and powder, dirt of cloth and wood; one material."""
    import numpy as np
    SH.bake_ao(ob, others, dist=a.ao, rays=rays)
    me = ob.data
    n = len(me.loops)
    vi, co, col = np.empty(n, "i"), np.empty(len(me.vertices) * 3, "f"), np.empty(n * 4, "f")
    me.loops.foreach_get("vertex_index", vi)
    me.vertices.foreach_get("co", co)
    at = co.reshape(-1, 3)[vi]
    ca = me.color_attributes["surf"]
    ca.data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    for p, r, k in b.__dict__.get("soots", ()):
        d = np.linalg.norm(at - np.array(p[:], "f"), axis=1) / r
        col[:, 0] *= 1 - k * np.clip(1.25 - d * 1.25, 0, 1)
    dirt = np.concatenate([np.array(p.get("dirt") or [1.0] * len(p["v"]), "f") for p in b.pieces])
    col[:, 0] *= dirt[vi]
    ca.data.foreach_set("color", col.ravel())
    SH.single_material(ob, a.material)


def slim(b, rays=150):
    """Leaves out faces that can never be seen: whatever the pose, geometry on the same bone covers them on all sides."""
    from mathutils.bvhtree import BVHTree
    R_ = [V(r) for r in SH._rays(rays)]
    R_ = [R_[(i * 61) % rays] for i in range(rays)]       # spread, so that open faces are found with the first rays
    glow = {b.mats.index(m) for m in ("coal", "heat", "crystal_red", "glow_red", "crystal") if m in b.mats}
    lost = total = 0
    for bone in {p["bone"] for p in b.pieces}:
        mine = [p for p in b.pieces if p["bone"] == bone and "w" not in p and not bone.startswith("cape")]
        vs, fs = [], []
        for p in mine:
            o = len(vs)
            vs += [V(q) for q in p["v"]]
            fs += [[i + o for i in f] for f in p["f"]]
        if not fs:
            continue
        tree = BVHTree.FromPolygons(vs, fs)

        def open_(p, n):
            t = n.orthogonal().normalized()
            u = n.cross(t)
            for x, y, z in R_:
                d = t * x + u * y + n * z
                q = p
                for _ in range(8):
                    hit = tree.ray_cast(q, d)
                    if hit[0] is None:
                        return True
                    if hit[1].dot(d) > 0:       # the side a viewer out there would look at
                        break
                    q = hit[0] + d * .0008
            return False
        k = 0
        for p in mine:
            keep = []
            for f, m in zip(p["f"], p["mats"]):
                q = [vs[i] for i in fs[k]]
                k += 1
                n = sum(((q[i] - q[0]).cross(q[i + 1] - q[0]) for i in range(1, len(q) - 1)), V())
                if n.length < 1e-12:
                    keep.append(False)
                    continue
                n.normalize()
                c = sum(q, V()) / len(q)
                keep.append(m in glow or any(open_(c.lerp(e, .8) + n * .002, n) for e in [c, *q]))
            total += len(keep)
            lost += keep.count(False)
            o, plate = 0, []
            for f, on in zip(p["f"], keep):
                plate += p["plate"][o:o + len(f)] if on else []
                o += len(f)
            p["plate"] = plate
            for key in ("f", "mats", "hidden", "has_uv", "edge"):
                p[key] = [x for x, on in zip(p[key], keep) if on]
    b.pieces = [p for p in b.pieces if p["f"]]
    return f"{b.name} {lost}/{total}"


def build(name, rig):
    """All parts on one rig, blended cloth, stance in the node transforms. PALADIN_RAYS=8 builds a quick draft."""
    import bpy
    import numpy as np
    a = ASSETS[name]
    rays = int(os.environ.get("PALADIN_RAYS", "40"))
    made = {}
    for n, fn in a.parts.items():
        b = Build(n)
        fn(b)
        print("SLIM", slim(b))
        made[n] = (b, b.to_object())
    for n, (b, ob) in made.items():
        base = n.removesuffix("_broken")
        apart = SHIELD if base in SHIELD else ()     # fragments that touch but fly apart do not darken each other
        finish(ob, b, a, [o for m, (_, o) in made.items() if not m.endswith("_broken") and m != base and m not in apart], rays)
    for n, (b, ob) in made.items():
        AS.skin(ob, a, rig, f"{name}/{n}")
        blend(ob, b)
        if n in a.bones:
            ob.name = n + "_part"
    obs = [ob for _, ob in made.values()]
    p = stance()
    D = p.fill()
    for n in a.bones:
        rig.pose.bones[n].matrix = D[n] @ rig.data.bones[n].matrix_local
        bpy.context.view_layer.update()
    rig["stance"] = name
    low = {}
    for ob in obs:
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        co = np.empty(len(ev.vertices) * 3, "f")
        ev.vertices.foreach_get("co", co)
        low[ob.name] = (co.reshape(-1, 3).min(0), co.reshape(-1, 3).max(0))
    lo, hi = np.min([q[0] for q in low.values()], 0), np.max([q[1] for q in low.values()], 0)
    print("STANCE x %.2f..%.2f y %.2f..%.2f z %.3f..%.2f |" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), ", ".join(p.say), "| lowest:", {k: round(float(v[0][2]), 2) for k, v in low.items() if v[0][2] < .5})
    return obs


BONES = bone_table()
PARTS = {"torso": torso, "hips": hips, "head": head, "arm_l": arm("L"), "arm_r": arm("R"), "leg_l": leg("L"), "leg_r": leg("R"), "cloak": cloak, "mace": mace}
PARTS.update({f"shield_{i + 1}": shield(i) for i in range(7)})
PARTS.update({"torso_broken": lambda b: torso(b, True), "head_broken": lambda b: head(b, True)})
SHIELD = {f"shield_{i + 1}" for i in range(7)}

ASSETS = {"iron_paladin": Asset(custom=build, parts=PARTS, bones=BONES, soft={"cape": [f"cape_{i + 1}" for i in range(5)]}, budget=90000, size=(None, None, 6.0), tol=.02, ao=.55)}
ASSETS.update({f"shield_shard_{i + 1}": Asset(build=shard(i), budget=300) for i in range(7)})
ASSETS.update({f"shatter_{i + 1:02d}": Asset(build=f, budget=400, ao=.25) for i, f in enumerate(SHATTER)})
