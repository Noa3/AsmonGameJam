"""Bastion (9 m, hammer and tower shield, siege armour): three directions for an alternative set. Silhouette blockouts only.

A glacis       star fortress: flat sloped faces, shoulders like the arrowheads of a bastion, hipped roof as helm
B bell founder everything is cast and turned: bell shoulders, bell skirt, bell greaves, round and smooth
C anvil loot   plates of the Forge Colossus: anvils with horns on the shoulders, press blocks, stepped pillar legs
The copper boilers of the standard shoulders are left out in all three.
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, body_surf, lerp
from altkit import BR, DK, G, GN, IR, IV, NAMES

NAMES["bastion"] = {"A": "Glacis", "B": "Bell founder", "C": "Anvil loot"}


def tent(u, c=.5, w=.5):
    return max(0.0, 1 - abs(u - c) / w)


def seat_board(q, b, slot, pts, mat=IV, tmat=G, drop=-.030, bow=.03):
    p, n, up = q.seats[slot]
    m = aim(p, p + n, up=up)
    q.rows(b, [[m @ V((sx * w, yy, drop - (bow if sx else 0))) for sx in (-1, 0, 1)] for yy, w in pts], out=n, back=True, mat=mat, tmat=tmat)


def board_arm(q, b, slot, mat=IV, tmat=G, w=.62, h=.66):
    """Flat board under the seat of the left upper arm, close to the armour (hanging pose)."""
    p, n, up = q.seats[slot]
    I = q.sp.arm_matrix().inverted()
    m = aim(I @ p, I @ (p + n), up=I.to_3x3() @ up)
    q.rows(b, [[m @ V((sx * w / 2, yy * h, -.030 - (.06 if sx else 0))) for sx in (-1, 0, 1)] for yy in (.5, -.38, -.56)], out=m.to_3x3() @ V((0, 0, 1)), mat=mat, tmat=tmat, smooth=10)


def slit(q, b, pts, z, h):
    """Glowing eye slit: points (x, y) of the left half from the nose outwards."""
    for s in (-1, 1):
        q.rows(b, [[(s * x, y, zz) for x, y in pts] for zz in (z + h, z)], us=len(pts), vs=2, mat="glow", trim=0, t=.012, c=(0, .5, 0), smooth=10)


def belly_sides(q, b, mat=GN, tmat=G):
    with b.bone("spine_lower"):
        for i, (z0, z1) in enumerate(((6.05, 5.72), (5.78, 5.42))):
            for s in (-1, 1):
                q.skin(b, q.W, (s * 42, s * 176), z0, z1, -.02 + .01 * i, us=5, vs=2, sides="B", mat=mat, tmat=tmat)


# ================================================================== A  Glacis
def a_helm(q, b):
    """Sconce helm: a six-sided turret under a hipped roof with deep eaves; the slit lies in the shade of the roof."""
    q.block(b, [(7.36, .26, -.34, .24), (7.52, .36, -.46, .36), (7.80, .41, -.50, .43)], IV, cut=.34, keel=.07, smooth=10)
    q.block(b, [(7.80, .36, -.45, .40), (7.95, .36, -.45, .40)], DK, cut=.34, keel=.06, smooth=10)
    slit(q, b, ((.025, -.522), (.205, -.466), (.350, -.190)), 7.835, .075)
    # brow like the foot of a rampart, above it the sloped wall, a parapet and merlons around a flat platform
    q.block(b, [(7.925, .495, -.61, .51), (7.985, .50, -.615, .515), (8.06, .435, -.54, .45), (8.34, .385, -.46, .41), (8.42, .415, -.495, .44)], IV, cut=.34, keel=.10, rmats=[G, IV, IV, G], smooth=10)
    for x, y, r in ((0, -.47, 0), (.27, -.355, 52), (.345, .0, 90), (.25, .355, 130), (0, .375, 0)):
        for s in ((1, -1) if x else (1,)):
            with b.at(T(s * x, y, 8.42) @ R("Z", s * r)):
                b.box((.20, .11, .17), mat=IV, bevel=0, center=False)
                with b.at(T(0, 0, .17)):
                    b.box((.23, .14, .035), mat=G, bevel=0, center=False)


def a_torso(q, b):
    with b.bone("spine_upper"):
        q.block(b, [(5.92, .66, -.56, .50), (6.10, .80, -.70, .56), (6.66, 1.04, -.86, .68), (6.94, 1.00, -.76, .68), (7.16, .60, -.44, .48)], IV, cut=.30, keel=.05, smooth=10)
        q.block(b, [(6.60, 1.055, -.872, .692), (6.68, 1.058, -.876, .694)], G, cut=.30, keel=.05)
        # salient of the chest: two planes that meet in a prow around the crystal
        q.rows(b, [[(-.52, -.66, 7.02), (0, -.80, 7.06), (.52, -.66, 7.02)], [(-.62, -.78, 6.64), (0, -.935, 6.62), (.62, -.78, 6.64)], [(-.30, -.72, 6.26), (0, -.84, 6.16), (.30, -.72, 6.26)]], smooth=10)
        # breast walls left and right of the neck
        for s in (-1, 1):
            q.rows(b, [[(s * .18, -.60, 7.30), (s * .52, -.50, 7.46), (s * .62, .02, 7.52), (s * .44, .50, 7.56), (s * .0, .56, 7.56)],
                       [(s * .20, -.56, 7.04), (s * .60, -.46, 7.04), (s * .72, .02, 7.06), (s * .50, .52, 7.06), (s * .0, .58, 7.06)]], sides="TL", back=True, smooth=10, c=(0, .05, 0))
        seat_board(q, b, "torso", ((.34, .30), (.27, .36), (-.27, .36), (-.44, .16)), drop=-.030)
        for s in (-1, 1):
            q.rows(b, [[(s * .37, -.80, 6.13), (s * .60, -.66, 6.10)], [(s * .37, -.81, 5.62), (s * .56, -.62, 5.66)]], us=3, vs=2, smooth=10)
    belly_sides(q, b)
    with b.bone("pelvis"):
        q.block(b, [(5.20, .86, -.70, .66), (5.42, .84, -.68, .64)], G, cut=.30)
        # ravelin: arrowhead apron in front, shorter one behind
        q.rows(b, [[(-.46, -.66, 5.34), (0, -.80, 5.36), (.46, -.66, 5.34)], [(-.56, -.80, 4.86), (0, -1.04, 4.86), (.56, -.80, 4.86)], [(-.05, -1.02, 3.90), (0, -1.06, 3.84), (.05, -1.02, 3.90)]], smooth=10, trim=.055)
        q.rows(b, [[(-.50, .64, 5.34), (0, .74, 5.36), (.50, .64, 5.34)], [(-.58, .84, 4.80), (0, .98, 4.80), (.58, .84, 4.80)], [(-.06, 1.00, 4.20), (0, 1.02, 4.14), (.06, 1.00, 4.20)]], smooth=10, trim=.055)


def arrow(z, tip, mid, W, w, x0=1.02, y=.04):
    """Plan of a bastion: gorge (inner side), two flanks, two faces that meet in the salient."""
    return [V((x0, y - w, z)), V((mid, y - W, z)), V((tip, y, z)), V((mid, y + W, z)), V((x0, y + w, z))]


def a_shoulder(q, b, left):
    b.cyl((1.05, q.y, 6.98), (1.30, q.y, 7.14), .12, segs=8, mat=GN, bevel=0)
    low = 6.66 if left else 6.30            # the left one ends above the trophy of the upper arm
    rings = [arrow(low, 2.96, 2.06, .84, .56), arrow(low + .09, 2.94, 2.05, .83, .55), arrow(7.04, 2.56, 1.90, .68, .46), arrow(7.30, 2.30, 1.80, .58, .40), arrow(7.37, 2.29, 1.795, .575, .395),
             arrow(7.37, 2.14, 1.74, .46, .30, 1.10), arrow(7.28, 2.12, 1.73, .45, .29, 1.11)]
    q.solid(b, rings, IV, rmats=[G, IV, IV, G, G, DK], smooth=8)
    for i in (1, 2, 3):             # gold quoins along the salient and the shoulders of the work
        b.tube([rings[j][i] for j in (1, 2, 3)], .030, segs=4, mat=G)
    # merlons along both faces of the work and on the salient
    top = [(2.15, .04, 0)] + [(px, .04 + e * py, e * r) for e in (-1, 1) for px, py, r in ((1.90, .31, 47), (1.60, .47, 82), (1.25, .39, 82))]
    for px, py, r in top:
        with b.at(T(px, py, 7.35) @ R("Z", r)):
            b.box((.12, .22, .19), mat=IV, bevel=0, center=False)
            with b.at(T(0, 0, .19)):
                b.box((.15, .25, .035), mat=G, bevel=0, center=False)
    if not left:                    # second work below the first
        q.solid(b, [arrow(5.80, 2.82, 2.08, .68, .48, 1.30), arrow(5.89, 2.81, 2.08, .68, .48, 1.30), arrow(6.40, 2.60, 1.98, .60, .44, 1.25)], IV, rmats=[G, IV], smooth=8)
    seat_board(q, b, "l_shoulder", ((.30, .22), (.16, .34), (-.20, .34), (-.36, .18)), bow=.05)


def a_arm(q, b, left):
    with b.at(T(q.x, q.y, 0)):
        with b.bone("upper_arm.L"):
            q.block(b, [(5.56, .30, -.31, .32), (5.70, .345, -.36, .37), (6.20, .345, -.36, .37), (6.38, .28, -.29, .30)], IV, cut=.30, smooth=10)
        with b.bone("forearm.L"):
            # gauntlet: wedge with a salient to the front and the back
            q.block(b, [(4.10, .44, -.46, .46), (4.18, .44, -.46, .46), (4.46, .385, -.40, .40), (5.04, .485, -.52, .54), (5.26, .47, -.50, .53), (5.34, .40, -.42, .45)], IV, cut=.34, keel=.10, rmats=[G, IV, IV, IV, G], smooth=10)
            q.solid(b, [[V((-.34, .34, 5.00)), V((.34, .34, 5.00)), V((.36, .30, 5.62)), V((-.36, .30, 5.62))], [V((-.03, .80, 5.26)), V((.03, .80, 5.26)), V((.03, .78, 5.66)), V((-.03, .78, 5.66))]], [IV, IV, G, IV], smooth=10)
            if not left:
                q.rows(b, [[(.47, -.32, 5.20), (.512, 0, 5.24), (.47, .32, 5.20)], [(.47, -.32, 4.52), (.512, 0, 4.44), (.47, .32, 4.52)]], us=3, vs=2, smooth=10, out=(1, 0, 0))
    if left:
        with b.bone("upper_arm.L"):
            board_arm(q, b, "l_arm")


def a_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        with b.at(T(hx, hy, 0)):
            q.block(b, [(3.20, .36, -.38, .36), (3.34, .41, -.44, .40), (4.10, .44, -.48, .44), (4.34, .36, -.38, .38)], IV, cut=.32, keel=.06, smooth=10)
        # counterscarp: pointed hip plate with a salient to the outside
        q.rows(b, [[(hx - .02, hy - .66, 5.14), (hx + .44, hy - .40, 5.18), (hx + .60, hy + .02, 5.20), (hx + .44, hy + .42, 5.18)],
                   [(hx - .04, hy - .84, 4.60), (hx + .56, hy - .54, 4.60), (hx + .82, hy + .02, 4.60), (hx + .56, hy + .56, 4.60)],
                   [(hx + .08, hy - .92, 4.16), (hx + .48, hy - .64, 3.92), (hx + .96, hy + .02, 3.70), (hx + .48, hy + .66, 3.92)]], smooth=10, trim=.055, back=True)
    with b.bone("shin.L"), b.at(T(hx, hy, 0)):
        # knee: arrowhead work
        q.solid(b, [[V((-.42, -.24, 2.50)), V((-.44, -.24, 3.12)), V((.44, -.24, 3.12)), V((.42, -.24, 2.50))], [V((-.36, -.44, 2.56)), V((-.40, -.44, 3.18)), V((.40, -.44, 3.18)), V((.36, -.44, 2.56))],
                    [V((-.03, -.78, 2.72)), V((-.04, -.76, 3.34)), V((.04, -.76, 3.34)), V((.03, -.78, 2.72))]], [IV, G, IV, G], smooth=8)
        # talus: the greave grows wider down to the foot
        q.block(b, [(.50, .60, -.66, .58), (.60, .60, -.66, .58), (1.24, .425, -.47, .47), (2.06, .430, -.47, .53), (2.40, .40, -.42, .46)], IV, cut=.32, keel=.09, rmats=[G, IV, IV, G], smooth=8)


def a_foot(q, b, left):
    k = q.k
    def ring(y, w, h):
        return [V((-w, y, .10)), V((-w * .66, y, h)), V((w * .66, y, h)), V((w, y, .10))]
    secs = [(.48, .42, .50), (.10, .52, .70), (-.46, .52, .46), (-.60, .50, .40), (-.92, .36, .26), (-1.16, .05, .16)]
    for part, bone in ((secs[:4], "foot.L"), (secs[3:], "toe.L")):
        with b.bone(bone):
            q.solid(b, [ring(*s) for s in part], [IV, IV, IV, DK], smooth=8)
            o = [(-w * 1.05, y) for y, w, h in part] + [(w * 1.05, y) for y, w, h in part[::-1]]
            q.solid(b, [[V((x, y, 0)) for x, y in o], [V((x, y, .13)) for x, y in o]], DK)
    with b.bone("foot.L"):
        q.solid(b, [[p * 1.0 + V((0, -.02, .022)) for p in ring(-.44, .53, .475)], [p + V((0, -.02, .022)) for p in ring(-.50, .53, .455)]], G, smooth=8)


# ================================================================== B  Bell founder
def bell(q, b, m, prof, mats, segs=14, lip=None):
    q.turned(b, m, prof, mats, segs=segs, smooth=50)


def b_helm(q, b):
    """A bell for a helm: cast dome, wide sounding lip over the eyes, the crown loops of the bell as crest."""
    H = q.H
    bell(q, b, T(0, -.02, 0) @ S(1, 1.10, 1), [(.43, 7.90), (.535, 7.845), (.560, 7.900), (.455, 8.00), (.385, 8.14), (.395, 8.17), (.345, 8.36), (.265, 8.52), (.10, 8.58), (0, 8.585)],
         [IR, G, IV, IV, G, IV, IV, IV, G], segs=16)
    slit(q, b, ((.030, -.432), (.190, -.395), (.315, -.250)), 7.765, .085)
    q.skin(b, H, (-78, 78), [(0, 7.76), (.5, 7.735), (1, 7.76)], [(0, 7.50), (.5, 7.36), (1, 7.50)], lambda u, v: .035 + .05 * tent(u, .5, .35), us=5, vs=3, sides="TB", smooth=40)
    q.skin(b, H, (84, 276), 7.95, 7.46, lambda u, v: .03 + .05 * v, us=6, vs=2, sides="B", smooth=45)
    for a in (0, 90):
        with b.at(T(0, 0, 0) @ R("Z", a)):
            b.tube(bezier([(-.13, 0, 8.54), (-.165, 0, 8.72), (0, 0, 8.90), (.165, 0, 8.72), (.13, 0, 8.54)], 2), .040, segs=5, mat=G)


def b_torso(q, b):
    C = body_surf([(5.90, 5.90, .70, .58, .50), (6.16, 6.16, .88, .76, .62), (6.60, 6.60, 1.00, .875, .69), (6.94, 6.94, .90, .74, .66), (7.18, 7.18, .58, .44, .48)], n=2.25)
    with b.bone("spine_upper"):
        for s in (-1, 1):           # cast breast in two halves, smooth as a bell, two raised bands
            q.skin(b, C, (s * 3, s * 181), [(0, 7.10), (.4, 7.14), (1, 7.14)], [(0, 6.16), (.35, 6.10), (1, 6.06)], .0, us=7, vs=4, sides="TBL", smooth=50)
            q.skin(b, C, (s * 24, s * 176), 6.975, 6.920, .022, us=6, vs=2, mat=G, trim=0, t=.02, smooth=50)
            q.skin(b, C, (s * 22, s * 176), 6.275, 6.205, .022, us=6, vs=2, mat=G, trim=0, t=.02, smooth=50)
        bell(q, b, T(0, .03, 0) @ S(1, .96, 1), [(.50, 7.10), (.455, 7.28), (.52, 7.44), (.555, 7.46), (.54, 7.50), (.43, 7.44)], [IV, IV, G, G, DK], segs=14)
        q.turned(b, T(0, -.80, 6.62) @ R("X", 90) @ S(1, 1.28, 1), [(.36, -.03), (.345, .05), (.30, .075), (.24, .07)], [G, G, IV], segs=14)
        seat_board(q, b, "torso", ((.36, .24), (.20, .40), (-.24, .40), (-.42, .22)), drop=-.030, bow=.10)
    belly_sides(q, b)
    with b.bone("pelvis"):
        SK = body_surf([(5.44, 5.44, .86, .70, .66), (5.14, 5.14, 1.06, .84, .80), (4.80, 4.80, 1.23, .96, .92), (4.42, 4.42, 1.31, 1.10, 1.06), (4.18, 4.18, 1.42, 1.26, 1.20), (4.04, 4.04, 1.54, 1.38, 1.30)], n=2.15)
        q.skin(b, SK, (-179, 179), 5.44, 5.22, .03, us=11, vs=2, sides="TB", smooth=50)
        q.skin(b, SK, (-27, 27), 5.26, 4.06, .0, us=4, vs=4, sides="LRB", trim=.06, smooth=50)
        q.skin(b, SK, (150, 210), 5.26, 4.06, .0, us=4, vs=4, sides="LRB", trim=.06, smooth=50)


def b_shoulder(q, b, left):
    """A church bell for each shoulder: narrow crown, hollow waist, thick sounding lip that hangs free over the arm."""
    b.cyl((1.05, q.y, 6.98), (1.35, q.y, 7.20), .12, segs=8, mat=GN, bevel=0)
    d, f = (.64, .86) if left else (0.0, 1.0)     # the left one is shorter and slimmer: trophy seat below, cape flap in front
    m = T(1.60, .04, 6.9) @ R("Y", 2 if left else 9) @ T(0, 0, -6.9)
    prof = [(.72 * f, 6.20 + d), (.90 * f, 6.02 + d), (.965 * f, 6.01 + d), (.975 * f, 6.09 + d), (.80 * f, 6.30 + d * .9), (.665 * f, 6.56 + d * .6), (.615, 6.60 + d * .6), (.560, 6.92 + d * .2), (.545, 7.12), (.555, 7.16), (.48, 7.34), (.30, 7.46), (0, 7.48)]
    bell(q, b, m, prof, [IR, G, G, IV, IV, G, IV, IV, G, IV, IV, IV], segs=14)
    with b.at(m, R("Z", 90)):
        b.tube(bezier([(-.20, 0, 7.42), (-.25, 0, 7.58), (0, 0, 7.76), (.25, 0, 7.58), (.20, 0, 7.42)], 2), .060, segs=5, mat=G)
    b.cyl((1.60, .04, 7.44), (1.63, .04, 7.66), .07, segs=6, mat=G, bevel=0)
    seat_board(q, b, "l_shoulder", ((.34, .18), (.18, .32), (-.18, .32), (-.34, .18)), bow=.05)


def b_arm(q, b, left):
    x, y = q.x, q.y
    with b.at(T(x, y, 0)):
        with b.bone("upper_arm.L"):
            bell(q, b, T(), [(.31, 5.58), (.35, 5.62), (.355, 5.74), (.335, 5.78), (.35, 6.14), (.28, 6.40)], [G, G, IV, IV, IV], segs=12)
        with b.bone("forearm.L"):
            # cuff bell: closed at the elbow, lip over the hand
            bell(q, b, T(), [(.46, 4.20), (.60, 4.06), (.645, 4.07), (.640, 4.13), (.525, 4.34), (.475, 4.62), (.492, 4.66), (.492, 4.74), (.480, 4.78), (.490, 5.16), (.42, 5.32), (.30, 5.36)],
                 [IR, G, G, IV, IV, G, G, G, IV, IV, IV], segs=14)
            q.turned(b, T(0, .20, 5.40) @ R("X", -68), [(.36, -.10), (.34, .08), (.22, .22), (0, .28)], [IV, IV, IV], segs=10)
    if left:
        with b.bone("upper_arm.L"):
            board_arm(q, b, "l_arm")
    else:
        with b.bone("forearm.L"):
            q.rows(b, [[(x + .445, y - .30, 5.20), (x + .512, y, 5.24), (x + .445, y + .30, 5.20)], [(x + .445, y - .30, 4.64), (x + .520, y, 4.58), (x + .445, y + .30, 4.64)]], us=3, vs=2)


def b_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        with b.at(T(hx, hy, 0)):
            bell(q, b, T(), [(.38, 3.16), (.43, 3.22), (.43, 3.34), (.41, 3.38), (.45, 4.05), (.38, 4.34)], [G, G, IV, IV, IV], segs=12)
        SK = body_surf([(5.44, 5.44, .86, .70, .66), (5.14, 5.14, 1.06, .84, .80), (4.80, 4.80, 1.23, .96, .92), (4.42, 4.42, 1.31, 1.10, 1.06), (4.18, 4.18, 1.42, 1.26, 1.20), (4.04, 4.04, 1.54, 1.38, 1.30)], n=2.15)
        q.skin(b, SK, (31, 146), 5.26, 4.06, .0, us=6, vs=5, sides="LRB", trim=.06, smooth=50)
    with b.bone("shin.L"), b.at(T(hx, hy, 0)):
        q.turned(b, T(0, -.16, 2.86) @ R("X", 90), [(.44, -.08), (.46, .10), (.40, .24), (.24, .36), (.10, .40), (0, .40)], [G, IV, IV, IV, G], segs=12)
        bell(q, b, T(0, .01, 0), [(.58, .62), (.66, .50), (.700, .50), (.700, .58), (.585, .80), (.460, 1.14), (.422, 1.36), (.430, 1.60), (.442, 1.64), (.442, 2.10), (.40, 2.46), (.32, 2.52)], [IR, G, G, IV, IV, IV, IV, G, IV, IV, G], segs=14)


def b_foot(q, b, left):
    k = q.k
    secs = [(.34, .24, .30), (.14, .30, .36), (-.14, .32, .30), (-.33, .315, .235), (-.50, .27, .185), (-.61, .16, .14)]
    q.shoe(b, [(y * k, w * k, h * k) for y, w, h in secs], toe=3, sole=.055, bands=(-.34 * k, -.50 * k), bw=.028, smoothing=50)


# ================================================================== C  Anvil loot
def c_helm(q, b):
    """Smith's mask: an iron box head behind a hinged ivory face plate; a hammer head lies across the crown."""
    q.block(b, [(7.38, .27, -.34, .26), (7.56, .36, -.42, .38), (8.06, .38, -.42, .41), (8.26, .27, -.30, .31)], IR, cut=.24, smooth=10)
    q.rows(b, [[(-.33, -.40, 8.10), (-.17, -.53, 8.12), (.17, -.53, 8.12), (.33, -.40, 8.10)], [(-.385, -.38, 7.84), (-.19, -.565, 7.84), (.19, -.565, 7.84), (.385, -.38, 7.84)],
               [(-.335, -.37, 7.56), (-.165, -.565, 7.54), (.165, -.565, 7.54), (.335, -.37, 7.56)], [(-.17, -.40, 7.36), (-.10, -.52, 7.32), (.10, -.52, 7.32), (.17, -.40, 7.36)]], smooth=10, back=True)
    with b.at(T(0, -.585, 7.855)):
        b.box((.37, .030, .125), mat=BR, bevel=0)
        with b.at(T(0, -.014, 0)):
            b.box((.30, .020, .060), mat="glow", bevel=0)
    for i in range(4):              # breathing holes
        with b.at(T(-.12 + .08 * i, -.572, 7.60)):
            b.box((.028, .020, .13), mat=DK, bevel=0)
    for s in (-1, 1):
        q.turned(b, T(s * .375, -.06, 7.95) @ R("Y", s * 90), [(.120, 0), (.120, .06), (.06, .09), (0, .09)], [BR, BR, GN], segs=6)
        b.cyl((s * .41, -.06, 7.95), (s * .37, -.40, 7.98), .035, segs=5, mat=GN, bevel=0)
    # hammer-head crest across the crown, flat face on the right, peen on the left
    b.cyl((0, .0, 8.22), (0, .0, 8.50), .11, .09, segs=8, mat=IR, bevel=0)
    sq = lambda x, h, d, z=8.60: [V((x, -d, z - h)), V((x, d, z - h)), V((x, d, z + h)), V((x, -d, z + h))]
    q.solid(b, [sq(-.47, .165, .165), sq(-.40, .175, .175), sq(-.30, .135, .135), sq(.12, .135, .135), sq(.50, .018, .140, 8.63)], IV, rmats=[G, IV, IR, IV], smooth=8)
    q.block(b, [(8.44, .15, -.155, .155), (8.755, .15, -.155, .155)], BR, cut=.1)


def c_torso(q, b):
    with b.bone("spine_upper"):
        q.block(b, [(5.90, .70, -.56, .50), (6.14, .86, -.72, .60), (6.72, 1.02, -.80, .68), (6.98, 1.00, -.74, .68), (7.16, .62, -.46, .50)], IR, cut=.20, smooth=10)
        # two bolted slabs beside the crystal, an arched frame like the furnace door of the Colossus around it
        for s in (-1, 1):
            q.rows(b, [[(s * .40, -.86, 7.02), (s * .84, -.80, 7.00)], [(s * .40, -.90, 6.68), (s * .92, -.83, 6.68)], [(s * .40, -.86, 6.24), (s * .76, -.80, 6.28)]], us=3, t=.10, smooth=10, trim=.05)
            for z, xx in ((6.94, .46), (6.94, .82), (6.34, .46), (6.34, .74)):
                q.turned(b, T(s * xx, -.865 + (.05 if xx > .6 else 0), z) @ R("X", 90), [(.045, -.02), (.040, .030), (0, .036)], [BR, BR], segs=6)
        arch = [(.36 * math.cos(a), .46 * math.sin(a)) for a in [math.pi * i / 8 for i in range(9)]]
        o = [(.36, -.38)] + arch + [(-.36, -.38)]
        inn = [(x * .74, z * .80 + .0) for x, z in o]
        rings = [[V((x, yy, 6.60 + z)) for x, z in pts] for pts, yy in ((o, -.76), (o, -.90), (inn, -.915), (inn, -.84))]
        q.solid(b, rings, BR, rmats=[BR, BR, IR], caps=False, smooth=25)
        q.rows(b, [[(-.28, -.855, 6.99), (.28, -.855, 6.99)], [(-.28, -.855, 6.24), (.28, -.855, 6.24)]], us=2, vs=2, mat=DK, trim=0)
        # collar plate
        q.block(b, [(7.10, .58, -.46, .52), (7.34, .54, -.42, .56)], IR, cut=.24)
        q.block(b, [(7.33, .56, -.44, .58), (7.39, .56, -.44, .58)], BR, cut=.24)
        seat_board(q, b, "torso", ((.30, .40), (-.26, .40), (-.40, .30)), bow=.0)
        q.block(b, [(5.56, .50, -.79, -.30), (6.14, .52, -.79, -.30)], IR, cut=.12)
    belly_sides(q, b, IR, BR)
    with b.bone("pelvis"):          # hips stepped like the foot of an anvil
        q.block(b, [(4.96, .98, -.80, .76), (5.16, .96, -.78, .74), (5.17, .84, -.68, .64), (5.42, .80, -.64, .60)], IR, cut=.16, rmats=[IV, IV, IR], smooth=10)
        q.block(b, [(4.90, .99, -.81, .77), (4.97, .99, -.81, .77)], BR, cut=.16)
        for y0, s, z1 in ((-.80, 1, 3.98), (.78, -1, 4.16)):
            q.rows(b, [[(-.36, y0, 5.00), (.36, y0, 5.00)], [(-.40, y0 - s * .16, z1 + .16), (.40, y0 - s * .16, z1 + .16)], [(-.28, y0 - s * .18, z1), (.28, y0 - s * .18, z1)]], us=3, smooth=10, mat=IV, trim=.06, back=True)


def c_shoulder(q, b, left):
    """An anvil on each shoulder: hardened face on top, horn to the outside, narrow waist, broad foot on the lames."""
    x0, y = 1.58, q.y
    b.cyl((1.05, y, 6.98), (1.35, y, 7.10), .12, segs=8, mat=GN, bevel=0)
    with b.at(T(0, y, 0)):
        f0, f1 = (6.60, 6.69) if left else (6.44, 6.58)
        q.block(b, [(f0, .56, -.54, .54, x0), (f1, .56, -.54, .54, x0), (6.76, .36, -.38, .38, x0), (6.92, .36, -.38, .38, x0), (7.08, .58, -.43, .43, x0), (7.37, .60, -.44, .44, x0)], IR, cut=.14, smooth=10)
        q.block(b, [(7.36, .62, -.46, .46, x0), (7.46, .62, -.46, .46, x0)], IV, cut=.14)
        q.block(b, [(7.325, .625, -.465, .465, x0), (7.37, .625, -.465, .465, x0)], G, cut=.14)
        # horn
        rings = []
        for x, hw, z0, z1 in ((2.14, .37, 7.04, 7.44), (2.42, .33, 7.10, 7.44), (2.70, .235, 7.20, 7.45), (2.92, .12, 7.32, 7.465), (3.06, .012, 7.44, 7.465)):
            rings.append([V((x, -hw, z1)), V((x, -hw * .92, lerp(z0, z1, .45))), V((x, 0, z0)), V((x, hw * .92, lerp(z0, z1, .45))), V((x, hw, z1)), V((x, 0, z1 + .015))])
        q.solid(b, rings, [IV, IV, IV, IV, IV, IV], smooth=40)
        q.solid(b, [[V((xx, p.y * 1.05, 7.27 + (p.z - 7.27) * 1.06)) for p in rings[0]] for xx in (2.17, 2.25)], G, smooth=40)
        # lames between the anvil and the arm
        D = body_surf([(6.60, 6.60, .74, .70, .68, x0 + .04, 0), (6.20, 6.20, .86, .74, .72, x0 + .08, 0), (5.72, 5.72, .88, .70, .68, x0 + .12, 0)], n=3.4)
        if not left:                # the left one stays open above the trophy of the upper arm
            q.skin(b, D, (-8, 188), 6.52, [(0, 6.28), (.5, 6.18), (1, 6.28)], lambda u, v: .05 * v, us=7, vs=2, sides="BLR", smooth=20)
            q.skin(b, D, (0, 180), 6.26, [(0, 5.94), (.5, 5.82), (1, 5.94)], lambda u, v: -.03 + .05 * v, us=7, vs=2, sides="BLR", smooth=20, mat=IR, tmat=BR)
    seat_board(q, b, "l_shoulder", ((.28, .36), (-.28, .36)), bow=.0, mat=IR, tmat=BR)
    p, n, up = q.seats["l_shoulder"]
    b.cyl(p - n * .30, p - n * .05, .14, segs=6, mat=GN, bevel=0)


def c_arm(q, b, left):
    with b.at(T(q.x, q.y, 0)):
        with b.bone("upper_arm.L"):
            for z in (5.62, 5.86, 6.10):       # stacked iron rings
                q.block(b, [(z, .33, -.34, .35), (z + .03, .355, -.37, .38), (z + .17, .355, -.37, .38), (z + .20, .33, -.34, .35)], IR, cut=.24)
        with b.bone("forearm.L"):
            # press block: square sleeve with bolted flanges
            q.block(b, [(4.16, .44, -.46, .46), (4.30, .48, -.50, .50), (5.10, .49, -.51, .52), (5.30, .41, -.43, .45)], IV, cut=.13, rmats=[IR, IV, IR], smooth=10)
            for z in (4.28, 5.06):
                q.block(b, [(z, .535, -.555, .565), (z + .085, .535, -.555, .565)], BR, cut=.13)
            q.block(b, [(4.02, .50, -.52, .52), (4.17, .50, -.52, .52)], IR, cut=.13)
            q.solid(b, [[V((-.26, .40, 4.70)), V((.26, .40, 4.70)), V((.26, .36, 5.62)), V((-.26, .36, 5.62))], [V((-.22, .62, 4.80)), V((.22, .62, 4.80)), V((.22, .66, 5.60)), V((-.22, .66, 5.60))]], IR, smooth=10)
    if left:
        with b.bone("upper_arm.L"):
            board_arm(q, b, "l_arm", IR, BR)


def c_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        with b.at(T(hx, hy, 0)):
            q.block(b, [(3.20, .38, -.40, .38), (3.30, .42, -.45, .42), (4.14, .43, -.46, .43), (4.34, .36, -.38, .38)], IR, cut=.18, smooth=10)
            q.block(b, [(3.20, .435, -.465, .435), (3.30, .435, -.465, .435)], BR, cut=.18)
            # front slab and square hip slab
            q.rows(b, [[(-.32, -.50, 4.10), (.32, -.50, 4.10)], [(-.32, -.53, 3.42), (.32, -.53, 3.42)]], us=2, vs=2, smooth=10)
            q.rows(b, [[(.46, -.48, 4.92), (.52, .0, 4.92), (.46, .46, 4.92)], [(.60, -.56, 4.02), (.68, .0, 4.02), (.60, .54, 4.02)], [(.60, -.40, 3.84), (.68, .0, 3.84), (.60, .38, 3.84)]], smooth=10, trim=.06, back=True, out=(1, 0, 0))
    with b.bone("shin.L"), b.at(T(hx, hy, 0)):
        q.turned(b, T(0, -.20, 2.88) @ R("X", 90) @ R("Z", 30), [(.44, -.10), (.46, .12), (.40, .22), (.22, .22), (.20, .32), (0, .32)], [IR, IR, BR, BR, BR], segs=6, smooth=8)
        # pillar: tapered column of staves on a stepped base
        q.block(b, [(1.02, .445, -.46, .48), (2.12, .405, -.42, .45), (2.40, .40, -.41, .44)], IV, cut=.24, smooth=10)
        for a in (-.27, 0, .27):
            q.solid(b, [[V((a - .035, -.47, 1.14)), V((a + .035, -.47, 1.14)), V((a + .035, -.40, 1.14)), V((a - .035, -.40, 1.14))],
                        [V((a * .9 - .032, -.437, 2.10)), V((a * .9 + .032, -.437, 2.10)), V((a * .9 + .032, -.38, 2.10)), V((a * .9 - .032, -.38, 2.10))]], IR, smooth=10)
        q.block(b, [(2.34, .44, -.455, .48), (2.48, .44, -.455, .48)], IR, cut=.24)
        q.block(b, [(1.00, .50, -.52, .54), (1.10, .50, -.52, .54)], BR, cut=.24)
        q.block(b, [(.56, .62, -.66, .62), (.78, .60, -.64, .60), (1.01, .50, -.52, .53)], IR, cut=.24, smooth=10)


def c_foot(q, b, left):
    """Stepped base plate of the Colossus with three blunt claws on the toe hinge."""
    with b.bone("foot.L"):
        q.block(b, [(0, .64, -.66, .62), (.20, .64, -.66, .62)], IR, cut=.22)
        q.block(b, [(.20, .655, -.675, .635), (.27, .655, -.675, .635)], BR, cut=.22)
        q.block(b, [(.27, .58, -.60, .56), (.58, .54, -.56, .52)], IV, cut=.22, smooth=10)
    with b.bone("toe.L"):
        for s in (-1, 0, 1):
            x0, x1, y1 = s * .40, s * .48, -1.16 if s == 0 else -1.06
            q.solid(b, [[V((x0 - .17, -.60, 0)), V((x0 + .17, -.60, 0)), V((x0 + .15, -.60, .36)), V((x0 - .15, -.60, .36))], [V((lerp(x0, x1, .6) - .15, -.90, 0)), V((lerp(x0, x1, .6) + .15, -.90, 0)), V((lerp(x0, x1, .6) + .12, -.90, .28)), V((lerp(x0, x1, .6) - .12, -.90, .28))],
                        [V((x1 - .09, y1, 0)), V((x1 + .09, y1, 0)), V((x1 + .07, y1, .08)), V((x1 - .07, y1, .08))]], IV if s == 0 else IR, smooth=10)


DESIGNS = {"A": dict(helm=a_helm, torso=a_torso, shoulder=a_shoulder, arm=a_arm, leg=a_leg, foot=a_foot),
           "B": dict(core=-.13, helm=b_helm, torso=b_torso, shoulder=b_shoulder, arm=b_arm, leg=b_leg, foot=b_foot),
           "C": dict(helm=c_helm, torso=c_torso, shoulder=c_shoulder, arm=c_arm, leg=c_leg, foot=c_foot)}
