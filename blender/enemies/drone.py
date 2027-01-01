"""Wasp drone (ENM-DRONE), about 2 m span. The idea: a clockwork hornet, nasty to look at and thin enough to be swatted.

A small boiler heart burns behind open ribs, two flywheels drive the wing roots through push rods. Triangular head with two
faceted amber lenses under angry brows, toothed mandibles, a needle gun as proboscis, long feelers. Black and brass bands,
embers between them, and at the end of the curled abdomen a glass venom bulb with a barbed harpoon.

Origin = centre of the thorax, not the ground: the drone always flies, so it is placed, turned and aimed about its own middle.

Meshes (each can light up alone with `tell_color`): `body_part`, `skull`, `sting`, `blade_fl` (front left wing), and the damaged
versions `skull_broken` (burst lens, lost mandible, kinked feeler) and `blade_fl_broken` (half a wing, silk in rags).
wasp_drone_lod1.glb: one mesh `drone_far` on the same bones. Silk is a second surface with the material `membrane`.

Bones (bone Y runs along the part). Rest = level flight; the file shows hovering (`hover()`) as a pose in the node transforms:
  body                          thorax, turn it to tilt the whole drone
  wing_FL wing_FR wing_BL wing_BR   blade root; beat about bone X, twist about Y, sweep about Z
  gear_L gear_R                 flywheels behind the wing roots, turn about bone Y
  head, mandible_L/R, antenna_L/R
  gun, gun_recoil               needle gun under the chin (aim), barrel slides along -Y of the bone
  tail_1 .. tail_5, stinger     abdomen, negative X curls it under
  jet_L jet_R                   exhaust pipes, bone Y = direction of the steam
  leg_FL leg_FR leg_ML leg_MR leg_BL leg_BR, hook_FL ...   upper and lower part of the six legs
"""
import math

import numpy as np
from mathutils import Matrix, Vector as V

from aegis.assets import Asset
from aegis.geo import MIRROR, R, T, aim, lerp
from lowpoly import sides, stud
from rigkit import Detail, Pose, skinned, stick, turn_z
from soldiers import bar, facing, oval, pipe, put, sheet, solid, soot

IR, DK, GN, BR, ST, CU, LE = "old_plate", "dark", "gun", "brass", "steel", "copper", "harness"

RX, RY, RZ = .195, .265, .205                                  # half axes of the thorax
HC = V((0, -.385, .035))                                       # middle of the head
GUN, GUN_D = HC + V((0, -.020, -.150)), V((0, -1, -.26)).normalized()
# wing: root, yaw (+ = backwards), lift, pitch (leading edge up), length
WINGS = {"F": (V((.120, -.070, .165)), -4, 24, 14, .93), "B": (V((.135, .060, .145)), 27, 13, 10, .66)}
# leg: hip, knee, ankle, tip
LEGS = {"F": (V((.085, -.150, -.135)), V((.225, -.245, -.185)), V((.215, -.335, -.375)), V((.165, -.420, -.455))),
        "M": (V((.100, .005, -.160)), V((.285, .010, -.215)), V((.320, .010, -.455)), V((.275, -.030, -.570))),
        "B": (V((.085, .140, -.135)), V((.250, .245, -.165)), V((.310, .380, -.415)), V((.285, .440, -.560)))}
# abdomen: length, radius in front, in the middle, behind, direction below the horizontal
TAIL = [(.095, .030, .024, .042, 20), (.120, .066, .118, .124, 2), (.130, .118, .152, .144, -15), (.118, .138, .147, .126, -31), (.104, .120, .122, .096, -46), (.088, .090, .088, .058, -59)]
STING_A, STING_L = -70, .47
JET, JET_D = V((.120, .170, .070)), V((.35, .85, .38)).normalized()
GEAR = V((.176, -.005, .075))


def tail_frames():
    """One matrix per segment: origin at its front, +Z backwards along it, +Y = its back."""
    p, out = V((0, RY * .88, .015)), []
    for L, _, _, _, a in TAIL + [(STING_L, 0, 0, 0, STING_A)]:
        a = math.radians(a)
        d = V((0, math.cos(a), math.sin(a)))
        out.append(aim(p, p + d, up=(0, -d.z, d.y)))
        p = p + d * L
    return out


TF = tail_frames()


def wing_frame(k):
    """+X along the blade, +Z up, -Y forward."""
    p, yaw, lift, pitch, _ = WINGS[k]
    return T(*p) @ R("Z", yaw) @ R("Y", -lift) @ R("X", -pitch)


def bone_table():
    fwd, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .2)), None, fwd), "body": (V((0, 0, 0)), V((0, -.25, 0)), "root", up),
         "head": (HC + V((0, .10, 0)), HC + V((0, -.10, 0)), "body", up),
         "gun": (GUN, GUN + GUN_D * .10, "head", up), "gun_recoil": (GUN + GUN_D * .10, GUN + GUN_D * .25, "gun", up)}
    names = ["tail_1", None, "tail_2", "tail_3", "tail_4", "tail_5", "stinger"]
    last = "body"
    for i, n in enumerate(names):
        if n:
            e = TF[2] if i == 0 else (TF[i + 1] if i + 1 < len(TF) else TF[i] @ T(0, 0, STING_L))
            b[n] = (TF[i].translation.copy(), e.translation.copy(), last, up)
            last = n
    for s, m in (("L", Matrix.Identity(4)), ("R", MIRROR)):
        for k in "FB":
            f = m @ wing_frame(k)
            b[f"wing_{k}{s}"] = (f @ V((0, 0, 0)), f @ V((WINGS[k][4], 0, 0)), "body", f.to_3x3() @ V((0, 0, 1)))
        for k, (h, kn, an, _) in LEGS.items():
            b[f"leg_{k}{s}"] = (m @ h, m @ kn, "body", fwd)
            b[f"hook_{k}{s}"] = (m @ kn, m @ an, f"leg_{k}{s}", fwd)
        b[f"jet_{s}"] = (m @ JET, m @ (JET + JET_D * .16), "body", up)
        b[f"gear_{s}"] = (m @ GEAR, m @ (GEAR + V((.09, 0, .02))), "body", up)
        b[f"antenna_{s}"] = (m @ (HC + V((.040, -.070, .105))), m @ (HC + V((.080, -.150, .220))), "head", fwd)
        b[f"mandible_{s}"] = (m @ (HC + V((.055, -.055, -.110))), m @ (HC + V((.095, -.150, -.165))), "head", up)
    return b


BONES = bone_table()


# ------------------------------------------------------------------ thorax
def th(a, y, o=0.0):
    """Point of the thorax: a in degrees from the top towards its left, y backwards."""
    k = math.sqrt(max(0, 1 - (y / RY) ** 2))
    a = math.radians(a)
    return V(((RX * k + o) * math.sin(a), y, (RZ * k + o) * math.cos(a)))


def outward(a):
    return V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))


def thorax(b, q):
    with b.bone("body"):
        # the heart: a fist full of coals in a copper cage
        ring = lambda n, z, r: oval(n, z, r, r * 1.25, r * 1.25, 0, -.005)
        st = [(-.158, .030), (-.118, .088), (-.108, .098), (-.048, .124), (-.036, .124), (.028, .117), (.040, .110), (.085, .070)]
        if q.lo:
            solid(b, [ring(6, *st[i]) for i in (0, 3, 5, 7)], "coal", mats=[CU, "coal", CU], caps=(True, True), smooth=60)
        else:                                                            # riveted copper kettle with small windows
            solid(b, [ring(14, *r) for r in st], CU, mats=[GN, CU, CU, GN, CU, CU, CU], caps=(True, True), bright=(3,), smooth=45)
            for z0, z1, o in ((-.100, -.058, 0), (-.026, .020, 1)):
                r0, r1 = (float(np.interp(z, *zip(*st))) * 1.010 for z in (z0, z1))
                for i in range(7):
                    a0, a1 = (math.tau * (i * 2 + o + e) / 14 for e in (-.33, .33))
                    b.add([V((r * math.cos(a), r * 1.25 * math.sin(a) - .005, z)) for a, r, z in ((a0, r0, z0), (a1, r0, z0), (a1, r1, z1), (a0, r1, z1))], [[0, 1, 2, 3]], "coal")
        # spine beam and keel, ribs between them
        bar(b, [th(0, y, -.012) for y in (-.22, 0, .22)], lambda i: V((0, 0, 1)), .070, .030, DK)
        bar(b, [th(180, y, .010) for y in ((-.215, -.10, .02, .13, .215) if not q.lo else (-.21, 0, .21))], lambda i: V((0, 0, -1)), .060, .030, GN, bright=(0, 2))
        for s in sides(b):
            for i, y in enumerate((-.175, -.095, -.012, .072, .152) if not q.lo else (-.13, .0, .13)):
                A = (52, 78, 104, 130, 156, 178) if not q.lo else (52, 104, 178)
                lean = .030 * (i - 2)
                P = [th(a, y + lean * (a - 50) / 130 * .5, .010) for a in A]
                bar(b, P, lambda k, A=A: outward(A[k]), q.n(.026, .040), .017, (IR, GN)[i % 2], bright=(0, 2), smooth=40)
            if not q.lo:
                for i, y in enumerate((-.175, -.012, .152)):
                    stud(b, facing(th(60, y, .012), outward(60)), .009, BR, 5)
            drive(b, q, s)
        # back shield: three overlapping plates, black paint with a brass chevron, worn through at the ridge
        plates = [(-.252, -.060, 62, GN, .016), (-.085, .105, 58, IR, .024), (.080, .235, 50, GN, .032)]
        for i, (y0, y1, a1, m, o) in enumerate(plates if not q.lo else [plates[0], plates[1]]):
            A = (-1, -.66, -.33, 0, .33, .66, 1) if not q.lo else (-1, -.4, .4, 1)
            rows = [[th(a * a1, lerp(y0, y1, v) + .035 * v * (1 - abs(a)), o + .010 * (a == 0) + .006 * v) for a in A] for v in ((0, .5, 1) if not q.lo else (0, 1))]
            sheet(b, rows, m, (0, lerp(y0, y1, .5), 0), t=.010, rim=q.n(.013, 0), rmat=BR if i else None, rsides="BLR", walls="BLR" if not q.lo else "", back=None if q.lo else DK, smooth=40)
            b.pieces[-1]["dirt"] = [(1, .72, .9, .6, .84)[(k * 3) % 5] for k in range(len(b.pieces[-1]["v"]))]
        if not q.lo:
            for sgn in (-1, 1):                                          # hornet chevron on the front plate
                bar(b, [th(sgn * 4, -.085, .036), th(sgn * 22, -.120, .031), th(sgn * 44, -.170, .024)], lambda i, sgn=sgn: outward(sgn * (4, 22, 44)[i]), .024, .004, BR, bright=(1,))
            for a, y in ((-50, -.19), (50, -.19), (-46, .07), (46, .07), (-38, .20), (38, .20), (-24, -.215), (24, -.215)):
                stud(b, facing(th(a, y, .032 if y > 0 else .020), outward(a)), .0085, ST, 5)
            with b.at(T(0, .012, RZ + .024) @ R("X", -14)):                 # relief valve, soot behind it
                turn_z(b, [(-.02, .026), (.010, .026), (.014, .017), (.034, .015), (.038, .024), (.048, .024), (.052, .008)], 8, BR, mats=[GN, GN, CU, BR, BR, GN], bright=(3,))
        # neck and waist rings
        with b.at(aim((0, -RY * .80, .0), HC + V((0, .05, .0)))):
            turn_z(b, [(0, .098), (.020, .104), (.030, .078), (.050, .060), (.066, .072), (.082, .058), (.100, .068), (.12, .050)][:: q.n(1, 3)], q.n(9, 5), LE, mats=[BR, BR] + [LE] * 5 if not q.lo else None, bright=(0,), smooth=40)
        with b.at(aim((0, RY * .74, .012), TF[0].translation + V((0, .03, .012)))):
            turn_z(b, [(-.02, .112), (.020, .100), (.050, .060), (.062, .040)][:: q.n(1, 3)], q.n(10, 5), GN, mats=[IR, GN, BR] if not q.lo else None, bright=(1,), smooth=45)
        soot(b, (0, .0, -.20), .12, .6)
        soot(b, (.15, .2, .10), .12, .6)
        soot(b, (-.15, .2, .10), .12, .6)


def drive(b, q, s):
    """Flywheel, crank and push rods to both wing roots; exhaust pipe behind."""
    with b.bone(f"gear_{s}"), b.at(facing(GEAR, (1, 0, .22))):
        if q.lo:
            turn_z(b, [(0, .078), (.014, .078), (.018, .01)], 6, BR)
        else:
            o = []
            for i in range(9):
                for da, k in ((-.30, .84), (-.16, 1), (.16, 1), (.30, .84)):
                    a = math.tau * (i + da) / 9
                    o.append(V((.082 * k * math.cos(a), .082 * k * math.sin(a), 0)))
            inn = [p.normalized() * .050 for p in o]
            solid(b, [o, [p + V((0, 0, .014)) for p in o], [p + V((0, 0, .014)) for p in inn]], BR, bright=(0,), smooth=20)
            for a in (20, 80, 140):
                with b.at(R("Z", a)):
                    bar(b, [(-.054, 0, .011), (0, 0, .013), (.054, 0, .011)], lambda i: V((0, 0, 1)), .014, .008, BR)
            turn_z(b, [(0, .018), (.030, .018), (.036, .002)], 7, ST)
    with b.bone("body"):
        if not q.lo:
            for k in "FB":
                p, e = GEAR + V((.026, -.045 if k == "F" else .045, .012)), WINGS[k][0] + V((.030, 0, -.010))
                stick(b, p, e, .0085, ST, n=5)
                with b.at(facing(p, (1, 0, 0))):
                    turn_z(b, [(-.012, .016), (.008, .016), (.012, .003)], 6, BR)
        for k in "FB":                                                   # socket of the wing root
            p = WINGS[k][0]
            with b.at(aim(p * .62, p)):
                turn_z(b, [(0, .044), ((p * .38).length - .012, .040), ((p * .38).length + .004, .034)], q.n(8, 4), GN, mats=[DK, BR], bright=(1,), caps=(False, True))
    with b.bone(f"jet_{s}"), b.at(aim(JET - JET_D * .06, JET + JET_D)):
        rows = [(0, .026), (.070, .026), (.074, .034), (.092, .034), (.096, .025), (.150, .029), (.185, .042), (.14, .020)]
        turn_z(b, rows if not q.lo else [rows[0], rows[5], rows[6]], q.n(7, 4), CU, mats=[CU, BR, BR, BR, CU, CU, "rubber"] if not q.lo else None, bright=(2,), smooth=60)


# ------------------------------------------------------------------ head
EYE = T(.098, -.030, .030) @ R("Z", 38) @ R("Y", 14) @ R("X", -6)       # lens, outwards = -Y of this frame after the turn


def lens(b, q, burst=False):
    """Compound eye of flat amber facets in a brass bezel. burst: a hole with splinters, one spark inside."""
    n = q.n(10, 6)
    e = lambda t, f, k=1.0: V((.062 * math.sin(f) * math.cos(t) * k, -.076 * math.cos(f) * k, .102 * math.sin(f) * math.sin(t) * k))
    with b.at(EYE):
        ff = (.0, .48, .90, 1.30, 1.62) if not q.lo else (0, .8, 1.55)
        rings = [[e(math.tau * (k + .5 * (j % 2)) / n, f) for k in range(n)] for j, f in enumerate(ff)]
        vs, fs = [e(0, 0)], []
        for r in rings[1:]:
            vs += r
        fs += [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]
        for j in range(len(ff) - 2):
            a, c = 1 + j * n, 1 + (j + 1) * n
            for k in range(n):
                k2 = (k + 1) % n
                fs += [[a + k, c + k, c + k2], [a + k, c + k2, a + k2]] if j % 2 else [[a + k, c + k, a + k2], [a + k2, c + k, c + k2]]
        mid = sum(vs, V()) / len(vs) + V((0, .05, 0))
        fs = [f if (vs[f[0]] - mid).dot((vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])) > 0 else f[::-1] for f in fs]
        if burst:
            hole = V((-.006, -.070, .016))
            far = [f for f in fs if (sum((vs[i] for i in f), V()) / 3 - hole).length > .068]
            put(b, vs, far, "crystal_amber", smooth=4)
            solid(b, [[V((p.x * k, y, p.y * k)) for p in oval(8, 0, .058, .094)] for y, k in ((.004, 1), (-.012, .9), (-.006, .2))], "rubber", smooth=40)
            spark = [V((-.012, -.018, .012)), V((.014, -.018, .002)), V((.004, -.020, .036))]
            b.add(spark, [[0, 1, 2]], "heat")
            b.add(spark, [[2, 1, 0]], "heat")
            stick(b, (.020, -.010, .030), (-.024, -.066, -.034), .0035, CU, n=3)                       # torn wires
            stick(b, (.016, -.010, .020), (.034, -.078, -.052), .0030, CU, n=3)
            for a, w, h in ((20, .020, .034), (75, .016, .050), (128, .022, .030), (200, .018, .044), (262, .015, .026), (318, .020, .040)):      # splinters still in the bezel
                c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
                root = V((.060 * c, -.030, .098 * s_))
                side = V((-.060 * s_, 0, .098 * c)).normalized() * w
                solid(b, [[root - side, root + side, root + V((0, .010, 0))], [root + V((-c * h, -.022, -s_ * h))] * 3], "crystal_amber", smooth=5)
        else:
            put(b, vs, fs, "crystal_amber", smooth=4)
        # bezel
        m = q.n(14, 6)
        prof = ((.92, .012), (1.16, .006), (1.20, -.008), (1.08, -.020), (.98, -.012)) if not q.lo else ((1.0, .02), (1.18, -.006), (.98, -.014))
        solid(b, [[V((.062 * k * math.cos(math.tau * i / m), y, .102 * (k * .6 + .4) * math.sin(math.tau * i / m))) for i in range(m)] for k, y in prof], BR, bright=(2,), smooth=45)


def skull(b, q=None, burst=False):
    q = q or Detail()
    with b.bone("head"), b.at(T(*HC)):
        rows = [(-.150, .032, .050, .030), (-.105, .070, .082, .060), (-.030, .098, .100, .085), (.050, .106, .096, .092), (.105, .080, .070, .074), (.132, .030, .030, .030)]
        solid(b, [oval(q.n(12, 7), *r, sup=2.2) for r in (rows if not q.lo else [rows[0], rows[2], rows[3], rows[5]])], GN, mats=[DK, GN, IR, GN, GN] if not q.lo else None, caps=(True, True), smooth=45)
        # face plate: brass shield with a split lower edge, dented
        r = [[(-.040, -.088, .086), (0, -.104, .094), (.040, -.088, .086)], [(-.046, -.108, .020), (0, -.130, .024), (.046, -.108, .020)], [(-.058, -.108, -.050), (0, -.134, -.046), (.058, -.108, -.050)], [(-.044, -.082, -.120), (0, -.116, -.098), (.044, -.082, -.120)]]
        sheet(b, r if not q.lo else r[::3], IR, (0, 0, 0), t=.012, rim=q.n(.010, 0), rmat=BR, rsides="LRT", walls="LRTB" if not q.lo else "", bands=[IR, IR, BR] if not q.lo else [BR], smooth=24)
        if not q.lo:
            for x, z in ((-.030, -.070), (.030, -.070), (-.022, .048), (.022, .048)):
                stud(b, facing((x, -.116 + .05 * abs(x), z), (x * 4, -1, 0)), .0075, GN, 5)
            for x, y, z in ((0, -.060, .128), (-.026, -.040, .130), (.026, -.040, .130)):       # three small eyes on the crown
                stud(b, facing((x, y, z), (x, -.5, 1)), .0115, "crystal_amber", 6)
            for z in (-.020, -.036):                                     # breathing slits
                bar(b, [(-.030, -.120, z), (0, -.136, z), (.030, -.120, z)], lambda i: V((0, -1, 0)), .007, .002, "rubber", bright=())
        for s in sides(b):
            hurt = burst and s == "R"
            lens(b, q, hurt)
            # brow: a steep iron lid, low over the nose
            rows = [[(.012, -.150, .022), (.052, -.158, .072), (.112, -.128, .124), (.172, -.050, .140)], [(.012, -.112, .084), (.050, -.098, .130), (.098, -.060, .168), (.140, .004, .164)]]
            sheet(b, rows if not q.lo else [[w[0], w[2], w[3]] for w in rows], IR, (.06, .0, .0), t=.012, walls="LRTB" if not q.lo else "T", back=DK, smooth=20, bright=(0,))
            # jaw joint
            if not q.lo:
                with b.at(aim((.050, -.040, -.105), (.090, -.050, -.115))):
                    turn_z(b, [(0, .026), (.022, .026), (.028, .014), (.028, .002)], 7, BR, bright=(1,))
            feeler(b, q, s, hurt)
            if not hurt:
                mandible(b, q, s)
        if burst:                                                        # crack in the face plate, soot around the hole
            bar(b, [(-.006, -.136, .060), (-.022, -.126, .020), (-.014, -.136, -.010), (-.040, -.122, -.060)], lambda i: V((0, -1, 0)), .008, .002, "rubber", bright=())
            soot(b, (-.12, -.09, .04), .12, .8)
    needle(b, q)


def mandible(b, q, s):
    """Curved shear with teeth; the right one has lost its point."""
    with b.bone(f"mandible_{s}"):
        P = [V(p) for p in ((.050, -.046, -.100), (.088, -.088, -.128), (.118, -.150, -.152), (.116, -.218, -.172), (.078, -.272, -.186), (.016, -.300, -.194))]
        W = [(.021, .024), (.023, .029), (.021, .027), (.017, .022), (.011, .015), (.0015, .002)]
        if s == "R":
            P[-1], W[-1] = P[4].lerp(P[5], .30), (.010, .012)
        if q.lo:
            P, W = [P[0], P[2], P[4], P[5]], [W[0], W[2], W[4], W[5]]
        rings = []
        for i, (p, (w, h)) in enumerate(zip(P, W)):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            x = V((-t.y, t.x, 0)).normalized()                           # outer side of the sickle
            rings.append([p + x * (w * c) + V((0, 0, h * z)) for c, z in ((-1, 0), (-.25, -.8), (.7, -.55), (1, .1), (.5, .9), (-.35, .7))])
        solid(b, rings, GN, mats=[BR, GN, GN, ST, ST][:len(P) - 1], bcols=(0, 5), caps=(True, True), smooth=40)
        if not q.lo:
            for a, c, t, h in ((2, 3, .0, .034), (2, 3, .62, .040), (3, 4, .35, .032), (4, 5, .0, .022)):       # teeth on the inner edge
                p = P[a].lerp(P[c], t) + V((-.010, .006, 0))
                e = V((-.9, -.10, .05)).normalized()
                solid(b, [[p + V((0, -.014, .0)), p + V((0, .012, .009)), p + V((0, .012, -.009))], [p + e * h + V((0, -.010, 0))] * 3], ST, smooth=10)


def feeler(b, q, s, kinked=False):
    with b.bone(f"antenna_{s}"):
        P = [V((.040, -.070, .105)), V((.072, -.135, .215)), V((.112, -.235, .275)), V((.160, -.345, .275)), V((.198, -.430, .215)), V((.212, -.475, .140))]
        if kinked:
            P = P[:3] + [V((.150, -.262, .200)), V((.160, -.285, .110))]
        rr = [.0115, .0095, .0068, .0060, .0050, .0028][:len(P)]
        pipe(b, P[:2], rr[:2], GN, n=q.n(6, 3))
        pipe(b, P[1:] if not q.lo else [P[1], P[3], P[-1]], [r * 1.0 for r in rr[1:]] if not q.lo else [.010, .008, .004], DK, n=q.n(4, 3), caps=(False, True), smooth=75)
        if not q.lo:
            with b.at(T(*P[0])):
                turn_z(b, [(-.012, .020), (.004, .020), (.012, .012)], 6, BR)
            for p, r in zip(P[1:4], (.016, .0125, .011)):
                with b.at(aim(p, p + V((0, -1, .2)))):
                    turn_z(b, [(-r * .8, .004), (0, r), (r * .8, .004)], 5, BR, smooth=75)


def needle(b, q):
    """Steam needle gun: small receiver below the chin, long thin barrel between the mandibles."""
    with b.bone("gun"), b.at(aim(GUN - GUN_D * .03, GUN + GUN_D, up=(0, 0, 1))):
        turn_z(b, [(-.030, .020), (-.022, .032), (.060, .034), (.066, .040), (.090, .040), (.096, .024)][:: q.n(1, 2)], q.n(8, 5), GN, mats=[BR, GN, BR, BR, BR] if not q.lo else None, caps=(True, False), bright=(3,), smooth=35)
        if not q.lo:
            stick(b, (0, .020, .020), (0, .075, .0), .013, DK, n=6)
            turn_z_side(b)
    with b.bone("gun_recoil"), b.at(aim(GUN + GUN_D * .05, GUN + GUN_D, up=(0, 0, 1))):
        rows = [(0, .016), (.080, .0145), (.082, .021), (.095, .021), (.097, .0115), (.165, .0095), (.168, .0145), (.190, .0145), (.212, .0070), (.180, .0045)]
        turn_z(b, rows if not q.lo else [rows[0], rows[6], rows[8]], q.n(6, 4), ST, mats=[GN, BR, BR, BR, ST, BR, BR, GN, "rubber"] if not q.lo else None, bright=(6,), smooth=40)


def turn_z_side(b):
    with b.at(T(.030, 0, .030) @ R("Y", 90)):                            # round needle magazine
        turn_z(b, [(0, .030), (.018, .030), (.022, .022), (.022, .002)], 9, BR, mats=[GN, BR, GN], bright=(1,))


# ------------------------------------------------------------------ wings
LEAD = ((0, .15, .35, .55, .75, .88, .96, 1), (-.014, -.034, -.054, -.064, -.060, -.036, .002, .060))
TRAIL = ((0, .15, .35, .55, .75, .88, .96, 1), (.016, .074, .145, .200, .222, .200, .150, .100))
VEINS = (0, .22, .52, 1)


def blade(b, q, k, s, torn=False):
    """Brass frame of bent wire and oiled silk. torn: the outer half is gone."""
    L = WINGS[k][4]
    wide = 1.0 if k == "F" else 1.18
    bone = f"wing_{k}{s}"

    def at(u, v, o=0.0):
        """u along the blade, v 0 leading .. 1 trailing; the silk sags between the wires."""
        y = lerp(float(np.interp(u, *LEAD)), float(np.interp(u, *TRAIL)), v) * wide
        z = .030 * math.sin(math.pi * v) * (1 - u * .5) + .060 * u * u - .020 * v * u + o
        return V(((.055 + .945 * u) * L, y * L, z * L))
    us = (0, .20, .38, .56, .74, .89, 1) if not q.lo else (0, .5, 1)
    end = 4 if torn else len(us) - 1                                     # last column that is left
    with b.bone(bone), b.at(wing_frame(k)):
        if not q.lo:
            turn_z(b, [(-.030, .006), (-.020, .026), (0, .034), (.020, .026), (.030, .006)], 8, ST, smooth=60)        # root ball
        with b.at(R("Y", 90)):
            turn_z(b, [(.010, .022), (.016, .027), (.040, .024), (.062, .012), (.110, .007)][:: q.n(1, 2)], q.n(7, 4), BR, mats=[GN, BR, BR, GN] if not q.lo else None, bright=(1,))
        spar = [at(u, 0) for u in us[:end + 1]]
        pipe(b, spar, [lerp(.0115, .0045, u) for u in us[:end + 1]], BR, n=q.n(5, 3), caps=(False, True), smooth=70)
        b.pieces[-1]["dirt"] = [(.9, .6, .75, .5)[i % 4] for i in range(len(b.pieces[-1]["v"]))]
        rnd = [math.sin(i * 12.9898 + ord(k) * 3.1 + ord(s) * 1.7) * .5 + .5 for i in range(60)]
        if not q.lo:
            for j, v in enumerate(VEINS[1:]):
                n = end + 1 - (0 if not torn else j % 2)
                if k == "F" and s == "R" and j == 2:
                    n -= 1                                               # trailing wire broken near the tip
                pts = [at(u, v) for u in us[:n]]
                if torn:                                                 # bent ends of the broken wires
                    pts[-1] = pts[-1] + V((.02, .01 * j, -.05 - .02 * j))
                pipe(b, pts, [lerp(.0058, .0032, u) for u in us[:n]], GN if v < 1 else BR, n=3, caps=(False, True), smooth=70)
            for i in range(1, end + (not torn)):                         # cross wires, staggered like the veins of an insect
                for j in range(3):
                    if rnd[i * 3 + j] < .16:
                        continue
                    u0 = us[i] + (.050 * (rnd[i * 5 + j] - .5) if i < len(us) - 1 else 0)
                    c = V((u0, 0, 0))
                    a, e = at(c.x, VEINS[j]), at(min(1, c.x + .045 * (1 - 2 * (j % 2)) * (i < len(us) - 1)), VEINS[j + 1])
                    stick(b, a, e, .0034, GN, n=3)
        elif end == len(us) - 1:
            pipe(b, [at(1, 0), at(1, 1), at(.5, 1), at(0, 1)], .0045, BR, n=3)
        # silk: one cell per field, some are torn or gone
        vs, fs = [], []

        def cell(p):
            o = len(vs)
            vs.extend(p)
            fs.extend([[o, o + i, o + i + 1] for i in range(1, len(p) - 1)])
        cols = end if not torn else end
        for i in range(cols):
            for j in range(3) if not q.lo else (0, 2):
                v0, v1 = (VEINS[j], VEINS[j + 1]) if not q.lo else ((0, .5) if j == 0 else (.5, 1))
                u0, u1 = us[i], us[i + 1]
                hole = rnd[i * 7 + j * 3 + 1]
                lost = torn and i >= end - 1
                if not q.lo and (lost or (hole > .86 and i > 0) or (k == "F" and s == "R" and (i, j) in ((5, 2), (4, 2)))):
                    m = lerp(u0, u1, .30 + .30 * hole)                   # rags that still hang on the wires
                    cell([at(u0, v0), at(m, v0), at(lerp(u0, u1, .16), lerp(v0, v1, .45)), at(u0, lerp(v0, v1, .8))])
                    cell([at(u0, v1), at(u0, lerp(v0, v1, .82)), at(lerp(u0, u1, .36 + .2 * hole), v1, -.012 if lost else 0)])
                    if not lost:
                        cell([at(u1, v0), at(u1, lerp(v0, v1, .55)), at(lerp(u0, u1, .80), lerp(v0, v1, .25)), at(lerp(u0, u1, .70), v0)])
                    continue
                n = 2 if not q.lo else 1
                for t in range(n):
                    a0, a1 = lerp(v0, v1, t / n), lerp(v0, v1, (t + 1) / n)
                    sag = lambda t_: -.010 if 0 < t_ < 1 else 0
                    cell([at(u0, a0, sag(t / n)), at(u1, a0, sag(t / n)), at(u1, a1, sag((t + 1) / n)), at(u0, a1, sag((t + 1) / n))])
        pc = put(b, vs, fs, "glass", smooth=70)
        pc["film"] = True


# ------------------------------------------------------------------ abdomen and sting
SEG = ("tail_1", "tail_1", "tail_2", "tail_3", "tail_4", "tail_5")


def abdomen(b, q):
    n = q.n(14, 8)
    for i, ((L, r0, rm, r1, _), m, bone) in enumerate(zip(TAIL, TF, SEG)):
        with b.bone(bone), b.at(m):
            if i == 0:                                                   # wasp waist: a knuckled steel pin with two rods
                turn_z(b, [(-.03, .034), (.010, .030), (.030, .020), (.045, .030), (.062, .020), (L + .02, .040)][:: q.n(1, 5)], q.n(8, 4), DK, mats=[GN, GN, BR, BR, GN] if not q.lo else None, smooth=45)
                if not q.lo:
                    for x in (-.034, .034):
                        stick(b, (x, .012, -.025), (x * .9, .016, L + .03), .007, ST, n=5)
                continue
            saw = lambda j, k, p: p + V((0, 0, .017 * (1 if k % 2 else -1))) if j == 3 and not q.lo else p
            rows = [(-.022, r0 * .92), (L * .06, r0 * 1.02), (L * .34, rm * 1.0), (L * .56, rm * 1.015), (L * .92, r1 * 1.045), (L * 1.04, r1 * 1.045), (L * 1.03, r1 * .90)]
            mats = [GN, IR, GN, BR, BR, DK]
            if q.lo:
                rows, mats = [rows[1], rows[3], rows[5]], [GN, BR]
            rings = [[saw(j, k, V((p.x, p.y * .94, p.z))) for k, p in enumerate(oval(n, z, r, r, off=0))] for j, (z, r) in enumerate(rows)]
            pc = solid(b, rings, GN, mats=mats, bright=(0, 4) if not q.lo else (), smooth=40)
            pc["dirt"] = [(1, .55, .85, .7, .95, .45, .8)[(k * 3 + i) % 7] for k in range(len(pc["v"]))]
            # embers in the gap to the next ring
            turn_z(b, [(L * 1.00, r1 * .93), (L * 1.10, r1 * .92), (L * 1.34, r1 * .80)], q.n(12, 6), LE, mats=["coal", "rubber"], smooth=60)
            if q.lo:
                continue
            for s in sides(b):                                           # side vents with a hooded lip
                if i in (2, 3, 4):
                    a = math.radians(-12)
                    for z in (L * .22, L * .40):
                        r = rm * 1.01
                        with b.at(facing((r * math.cos(a), r * math.sin(a) * .94, z), (math.cos(a), math.sin(a), -.1), up=(0, 1, 0))):
                            b.add([V((-.006, -.030, .0015)), V((.006, -.030, .0015)), V((.006, .030, .0015)), V((-.006, .030, .0015))], [[0, 1, 2, 3]], "heat")
                            bar(b, [(-.010, -.036, .002), (-.011, 0, .009), (-.010, .036, .002)], lambda k: V((-.3, 0, 1)), .010, .006, BR)
            for x in (-.42, 0, .42):                                     # thorns on the rear edge of the back
                a = math.pi / 2 - x
                p = V((r1 * 1.04 * math.cos(a), r1 * .98 * math.sin(a), L * .97))
                o = V((math.cos(a), math.sin(a), 0))
                t = V((-math.sin(a), math.cos(a), 0)) * .012
                h = .040 if x == 0 else .028
                solid(b, [[p - t - V((0, 0, .018)), p + t - V((0, 0, .018)), p + V((0, 0, .008)) - o * .006], [p + o * h + V((0, 0, h * .9))] * 3], ST if x == 0 else GN, smooth=10)
            if i in (1, 3):
                for a in (40, 140, 215, 325):
                    a = math.radians(a)
                    stud(b, facing((r1 * 1.05 * math.cos(a), r1 * .99 * math.sin(a), L * .78), (math.cos(a), math.sin(a), 0)), .008, GN, 5)
    soot(b, TF[3] @ V((0, 0, .05)), .10, .35)


def sting(b, q=None):
    q = q or Detail()
    with b.bone("stinger"), b.at(TF[6]):
        rows = [(-.040, .048), (.004, .054), (.016, .054), (.022, .040)]
        turn_z(b, rows[:: q.n(1, 3)], q.n(10, 5), BR, mats=[IR, BR, BR] if not q.lo else None, bright=(1,), smooth=40)
        turn_z(b, [(.018, .030), (.040, .047), (.075, .050), (.108, .034), (.120, .022)][:: q.n(1, 2)], q.n(10, 5), "crystal_amber", smooth=60)
        if q.lo:
            solid(b, [[V((x * w, y * w * .6, z)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, w in ((.115, .022), (STING_L, .002))], ST, smooth=10)
            for x in (-1, 1):
                solid(b, [[V((x * .012, -.006, .34)), V((x * .012, .006, .34)), V((x * .010, 0, .385))], [V((x * .052, 0, .285))] * 3], ST, smooth=10)
            return
        for i in range(4):                                               # brass cage around the glass
            a = math.tau * (i + .5) / 4
            c, s = math.cos(a), math.sin(a)
            bar(b, [(c * .046, s * .046, .014), (c * .057, s * .057, .050), (c * .056, s * .056, .082), (c * .034, s * .034, .124)], lambda k, c=c, s=s: V((c, s, 0)), .012, .008, BR, bright=(0, 2))
        turn_z(b, [(.114, .030), (.120, .037), (.136, .037), (.142, .024), (.165, .020)], 8, GN, mats=[BR, BR, BR, GN], bright=(1,))
        # harpoon: ground needle with three pairs of barbs, the last one bent
        solid(b, [[V((x * w, y * w * .72, z)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, w in ((.150, .016), (.200, .0185), (.335, .0165), (.400, .0230), (.430, .0140), (STING_L, .0012))], ST, bright=(1, 3, 4), smooth=10)
        for z, h, w in ((.300, .050, .060), (.352, .046, .052), (.400, .038, .042)):
            for x in (-1, 1):
                k = .55 if (x > 0 and z == .300) else 1
                solid(b, [[V((x * .010, -.007, z)), V((x * .010, .007, z)), V((x * .008, 0, z + .034))], [V((x * w * k, .0, z - h + (.03 if k < 1 else 0)))] * 3], ST, smooth=10)
        for a in (0, 180):                                               # venom line along the needle
            with b.at(R("Z", a)):
                stick(b, (0, .020, .140), (0, .0125, .300), .0045, CU, n=4)


# ------------------------------------------------------------------ legs
def leg(b, q, k, s):
    h, kn, an, tip = LEGS[k]
    with b.bone(f"leg_{k}{s}"):
        d = kn - h
        pipe(b, [h - d * .08, h.lerp(kn, .30), h.lerp(kn, .62), kn] if not q.lo else [h, h.lerp(kn, .45), kn], [.015, .0245, .0215, .0125] if not q.lo else [.014, .024, .012], IR if k != "M" else GN, n=q.n(5, 3), smooth=70)
        if not q.lo:
            with b.at(aim(h, kn)):
                turn_z(b, [(-.014, .024), (.008, .024), (.014, .016)], 6, BR, bright=(1,))
            stick(b, h + V((0, 0, .030)), h.lerp(kn, .80) + V((0, 0, .022)), .006, ST, n=4)
            with b.at(aim(kn, kn + V((0, 1, 0)))):
                turn_z(b, [(-.020, .006), (-.014, .018), (.014, .018), (.020, .006)], 5, BR, smooth=50)
    with b.bone(f"hook_{k}{s}"):
        pipe(b, [kn, kn.lerp(an, .5) + V((.006, 0, 0)), an], [.0130, .0115, .0075] if not q.lo else [.012, .010, .008], GN, n=q.n(4, 3), smooth=75)
        c = (an - kn).normalized()
        m = an.lerp(tip, .55) + V((.018, .0, .0))
        pipe(b, [an, m, tip, tip + V((-.030, .045, .010))] if not q.lo else [an, tip], [.0078, .0062, .0040, .0008] if not q.lo else [.008, .002], ST, n=3, smooth=60)
        if q.lo:
            return
        pipe(b, [an, an + V((.012, -.040, -.012)), an + V((-.006, -.066, -.046))], [.0060, .0045, .0008], ST, n=3, smooth=60)        # second claw
        with b.at(aim(an - c * .012, an + c)):
            turn_z(b, [(0, .006), (.008, .012), (.022, .006)], 5, BR, smooth=60)
        o = V((.5, -.85 if k != "B" else .85, 0)).normalized()
        for t in (.35, .58, .80):                                        # spurs on the shin
            p = kn.lerp(an, t)
            solid(b, [[p + V((0, 0, .010)), p - V((0, 0, .010)), p + V((.006, .006, 0))], [p + o * .038 + c * .018] * 3], GN, smooth=10)


# ------------------------------------------------------------------ one drone
def body(b, q=None):
    q = q or Detail()
    thorax(b, q)
    abdomen(b, q)
    for s in sides(b):
        for k in LEGS:
            leg(b, q, k, s)
        blade(b, q, "B", s)
        if s == "R" or q.lo:
            blade(b, q, "F", s)


def far(b):
    q = Detail(True)
    body(b, q)
    skull(b, q)
    sting(b, q)


# ------------------------------------------------------------------ hovering, ready to strike
def hover():
    p = Pose(BONES)
    p.about("body", -16, 5, 4)
    p.about("head", 20, -6, -5)
    for n, x, z in (("tail_1", -6, 2), ("tail_2", -9, 2), ("tail_3", -11, 1), ("tail_4", -13, 0), ("tail_5", -13, 0), ("stinger", -8, 0)):
        p.about(n, x, 0, z)
    for n, e in {"wing_FL": (-16, -10, 6), "wing_FR": (-16, 2, 2), "wing_BL": (-20, 4, 0), "wing_BR": (-20, -8, 4), "leg_FL": (-22, 0, 6), "leg_FR": (-4, 0, 0), "leg_ML": (10, -6, 0), "leg_MR": (18, 4, 0), "leg_BL": (20, 0, 0),
                 "leg_BR": (8, 6, 0), "hook_FL": (-20, 0, 0), "hook_FR": (16, 0, 0), "hook_ML": (-10, 0, 0), "hook_BL": (-14, 0, 0), "hook_BR": (10, 0, 0), "mandible_L": (0, 0, 10), "mandible_R": (0, 0, -16),
                 "antenna_L": (-10, 8, 6), "antenna_R": (8, -4, 0)}.items():
        p.about(n, *e)
    return p


SOFT = {"none": ["tail_1", "tail_2"]}
ASSETS = {
    "wasp_drone": Asset(parts={"body": body, "skull": skull, "skull_broken": lambda b: skull(b, None, True), "sting": sting, "blade_fl": lambda b: blade(b, Detail(), "F", "L"), "blade_fl_broken": lambda b: blade(b, Detail(), "F", "L", True)},
                        bones=BONES, budget=8000, size=(2.0, None, None), ao=.20, soft=SOFT, custom=skinned(lambda: ASSETS, hover, ("gun_recoil",))),
    "wasp_drone_lod1": Asset(parts={"drone_far": far}, bones=BONES, budget=1500, ao=.20, soft=SOFT, custom=skinned(lambda: ASSETS, hover, ("gun_recoil",))),
}
