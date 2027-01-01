"""Klinge (5 m, sword, duellist): three directions for an alternative armour set. Silhouette blockouts only.

A tiltmaster  asymmetric tournament armour: closed guard side on the left, free sword arm on the right
B grenadier   armour in the cut of a guard uniform: mitre, epaulettes, coat skirts, bucket-top boots
C lancer loot faceted plates and two round shields taken from the steam lancers of the army
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, aim, body_surf, lerp, linspace
from altkit import BR, DK, G, GN, IR, IV, NAMES, RED

NAMES["klinge"] = {"A": "Tiltmaster", "B": "Grenadier Guard", "C": "Lancer loot"}


def tent(u, c=.5, w=.5):
    return max(0.0, 1 - abs(u - c) / w)


def eyes(q, b, z0, z1, a0=9, a1=52, off=.0, rise=.02):
    for s in (-1, 1):
        q.skin(b, q.H, (s * a0, s * a1), [(0, z1), (1, z1 + rise)], [(0, z0), (1, z0 + rise)], off, us=3, vs=2, mat="glow", trim=0, t=.008)


def back(q, b, bot=3.40, ridge=True):
    """Smooth back: two plates and a spine ridge; the nozzle collars come from the frame."""
    for s in (-1, 1):
        q.skin(b, q.C, (s * 104, s * 178), [(0, 3.72), (1, 3.87)], [(0, 3.44), (1, bot)], .008, us=4, vs=3)
    if ridge:
        q.rows(b, [[(.06, .262, 3.88), (0, .300, 3.89), (-.06, .262, 3.88)], [(.085, .318, 3.68), (0, .360, 3.68), (-.085, .318, 3.68)],
                   [(.03, .262, 3.34), (0, .290, 3.28), (-.03, .262, 3.34)]])


def collar(q, b, z, a=(30, 176), flare=0.0, mat=IV, both=True):
    K = body_surf([(3.86, 3.86, .262, .225, .235, 0, .02), (4.15, 4.15, .245, .220, .230, 0, .02)], n=2.4)
    for s in (-1, 1) if both else (1,):
        q.skin(b, K, (s * a[0], s * a[1]), [(0, z - .09), (.4, z), (1, z - .01)], 3.86, lambda u, v: flare * (1 - v), us=5, vs=2, sides="TLR", mat=mat)


def belly(q, b, mat=IV):
    with b.bone("spine_lower"):
        q.skin(b, q.W, (-58, 58), 3.27, 3.02, -.026, us=5, vs=2, mat=mat)
        for s in (-1, 1):
            q.skin(b, q.W, (s * 64, s * 172), 3.22, 3.04, -.012, us=4, vs=2, sides="B", mat=GN, tmat=G)


# ================================================================== A  Tiltmaster
def a_helm(q, b):
    """Frog-mouth tilting helm: the eye slit lies between a smooth skull and a long prow; low comb instead of plumes."""
    H = q.H
    q.skin(b, H, (80, 280), 4.535, [(0, 4.24), (.25, 4.12), (.5, 4.06), (.75, 4.12), (1, 4.24)], .004, us=7, vs=4, sides="B")
    q.skin(b, H, (-84, 84), 4.53, [(0, 4.30), (.5, 4.335), (1, 4.30)], lambda u, v: .010 + .085 * tent(u, .5, .42) * v ** 1.3, us=7, vs=4, sides="LRB")
    q.skin(b, H, (-98, 98), [(0, 4.285), (.5, 4.275), (1, 4.285)], [(0, 4.07), (.25, 4.00), (.5, 3.955), (.75, 4.00), (1, 4.07)],
           lambda u, v: .030 + .150 * tent(u, .5, .46) ** 1.1 * (1 - .55 * v), us=[0, .15, .3, .42, .5, .58, .7, .85, 1], vs=3, sides="TB", smooth=24)
    eyes(q, b, 4.262, 4.300, 8, 60, .012, .004)
    n = 9
    outer, inner = [], []
    for i in range(n):
        a = math.radians(lerp(-26, 128, i / (n - 1)))
        r = .285 + .085 * math.sin(math.pi * min(1, (i + .6) / (n - .2)) ** .9)
        outer.append((0, math.sin(a) * r * .98 + .02, 4.33 + math.cos(a) * r * 1.38))
        inner.append((0, math.sin(a) * .235 + .01, 4.30 + math.cos(a) * .235))
    q.crest(b, outer, inner, .016, rw=.2)
    # one long steel plume, swept to the free side
    for pts, w in (([(0, .10, 4.60), (-.05, .15, 4.86), (-.24, .26, 4.985), (-.50, .40, 4.90), (-.70, .52, 4.66)], .078),
                   ([(0, .12, 4.58), (-.04, .22, 4.76), (-.18, .36, 4.83), (-.36, .50, 4.72), (-.48, .58, 4.52)], .060)):
        q.blade(b, pts, [.3 * w, w, w, .8 * w, .01], [.3 * w, .8 * w, w, .7 * w, .01], (0, -.5, 1), .014, mat=G, edge=G, n=3)
    for s in (-1, 1):
        q.turned(b, T(s * .215, .03, 4.27) @ R("Y", s * 90), [(.062, 0), (.062, .03), (.03, .045), (0, .045)], [G, G, GN], segs=10)


def a_torso(q, b):
    with b.bone("spine_upper"):
        back(q, b)
        # peascod breastplate with a keel; the left half laps over the right one
        q.skin(b, q.C, (-88, 12), [(0, 3.75), (.5, 3.85), (1, 3.80)], [(0, 3.46), (.55, 3.38), (1, 3.345)], lambda u, v: .008 + .050 * u ** 2 * math.sin(math.pi * min(1, .2 + v * .8)),
               us=6, vs=4, sides="LTB")
        q.skin(b, q.C, (88, -14), [(0, 3.75), (.5, 3.86), (1, 3.84)], [(0, 3.46), (.55, 3.37), (1, 3.335)], lambda u, v: .020 + .052 * u ** 2 * math.sin(math.pi * min(1, .2 + v * .8)),
               us=6, vs=4)
        collar(q, b, 4.06, (28, 176))
    belly(q, b)
    with b.bone("pelvis"):
        FS = body_surf([(3.05, 3.05, .262, .222, .215), (2.86, 2.86, .325, .285, .275), (2.66, 2.66, .385, .345, .340), (2.50, 2.50, .41, .37, .37)], n=2.4)
        for i, (z0, z1) in enumerate(((2.995, 2.85), (2.88, 2.72), (2.75, 2.575))):
            q.skin(b, FS, (-112, 112), z0 if i else [(0, z0), (.25, 2.93), (.75, 2.93), (1, z0)], [(0, z1 + .05), (.5, z1 - .035), (1, z1 + .05)], .012 * i, us=9, vs=2, sides="B")
        q.skin(b, FS, (146, 214), 3.0, [(0, 2.62), (.5, 2.44), (1, 2.62)], .0, us=3, vs=3)


def a_shoulder(q, b, left):
    x, y = q.x, q.y
    b.cyl((.43, y, 3.82), (.52, y, 3.95), .05, segs=8, mat=GN, bevel=0)
    if left:            # grand guard: one large plate from the neck to the elbow, a haute-piece beside the helm
        D = body_surf([(0, 4.10, .03, .03, .03, x, y), (.15, 4.07, .17, .18, .16, x, y), (.35, 3.97, .28, .275, .24, x + .01, y), (.65, 3.78, .355, .315, .29, x + .02, y),
                       (1, 3.52, .385, .335, .30, x + .02, y), (1.5, 3.20, .36, .33, .28, x + .01, y)], n=2.35)
        q.skin(b, D, (-74, 214), .05, [(0, .84), (.16, 1.30), (.28, 1.52), (.42, 1.14), (.56, .93), (.75, 1.06), (1, .80)], lambda u, v: .010 + .045 * v * v,
               us=[0, .14, .28, .42, .56, .72, .86, 1], vs=4)
        # haute-piece: collar segment that stands off the neck and covers the left side of the helm
        K = body_surf([(3.90, 3.90, .40, .315, .36, .02, .02), (4.20, 4.20, .435, .345, .38, .02, .02), (4.50, 4.50, .50, .40, .42, .02, .02)], n=2.2)
        q.skin(b, K, (16, 138), [(0, 4.12), (.25, 4.30), (.55, 4.50), (.8, 4.46), (1, 4.22)], [(0, 3.90), (1, 3.93)], .0, us=6, vs=3, back=True, smooth=40)
        ridge = [D(a, .40 + .0 * a, .03) for a in (-50, -10, 30, 70, 110, 150, 190)]
        b.tube(ridge, .012, segs=4, mat=G)
    else:               # sword side: four close lames and a round disc in front of the armpit
        D = body_surf([(0, 3.995, .03, .03, .03, x - .02, y), (.2, 3.97, .13, .15, .15, x - .02, y), (.5, 3.88, .205, .215, .21, x, y), (1, 3.68, .230, .235, .23, x + .01, y),
                       (1.5, 3.42, .205, .215, .21, x + .02, y)], n=2.2)
        for i, (s0, s1) in enumerate(((.04, .62), (.50, .92), (.82, 1.20), (1.10, 1.46))):
            q.skin(b, D, (-36 + 9 * i, 216 - 9 * i), s0, [(0, s1 - .10), (.5, s1 + .04), (1, s1 - .10)], lambda u, v, i=i: .014 * (4 - i) * .5 + .020 * v, us=7, vs=2, sides="BLR")
        q.turned(b, aim((x - .17, y - .245, 3.66), (x - .19, y - .6, 3.68)), [(.125, -.02), (.135, .0), (.118, .022), (.045, .035), (0, .075)], [G, G, IV, G], segs=14)


def a_arm(q, b, left):
    x, y = q.x, q.y
    with b.bone("upper_arm.L"):
        U = body_surf([(3.50, 3.50, .125, .13, .135, x, y), (3.20, 3.20, .112, .118, .125, x, y)], n=2.3)
        q.skin(b, U, (-30, 210), 3.50, [(0, 3.26), (.5, 3.19), (1, 3.26)], .0, us=6, vs=2)
        if left:
            q.arm_shield(b)
    with b.bone("forearm.L"):
        if left:        # manifer: big fluted elbow shell and one smooth gauntlet plate that runs over the hand
            E = body_surf([(3.22, 3.22, .13, .15, .25, x, y), (3.06, 3.06, .175, .20, .31, x, y), (2.90, 2.90, .165, .185, .24, x, y), (2.80, 2.80, .15, .165, .18, x, y)], n=2.2)
            q.skin(b, E, (40, 232), [(0, 3.10), (.35, 3.16), (.7, 3.30), (1, 3.12)], [(0, 2.96), (.6, 2.82), (1, 2.94)], lambda u, v: .03 + .03 * (1 - v), us=6, vs=3, back=True)
            F = body_surf([(3.0, 3.0, .148, .175, .175, x, y), (2.75, 2.75, .172, .205, .185, x, y), (2.50, 2.50, .186, .215, .185, x, y), (2.28, 2.28, .170, .175, .165, x, y)], n=2.5)
            q.skin(b, F, (-26, 192), 2.97, [(0, 2.52), (.2, 2.38), (.5, 2.24), (.8, 2.36), (1, 2.50)], .0, us=7, vs=4)
        else:
            F = body_surf([(3.0, 3.0, .135, .150, .160, x, y), (2.80, 2.80, .150, .160, .160, x, y), (2.53, 2.53, .112, .122, .120, x, y)], n=2.5)
            q.skin(b, F, (0, 190), [(0, 2.94), (.5, 2.99), (1, 2.94)], [(0, 2.60), (.5, 2.55), (1, 2.60)], .004, us=6, vs=3)
            q.skin(b, F, (200, 350), 2.93, 2.60, -.008, us=3, vs=2, mat=GN, tmat=G)
            q.turned(b, T(x + .12, y, 3.06) @ R("Y", 90), [(.135, -.01), (.145, .012), (.125, .030), (.045, .040), (0, .070)], [G, G, IV, G], segs=12)


def a_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        Q = body_surf([(2.50, 2.50, .175, .19, .185, hx, hy), (2.20, 2.20, .185, .20, .19, hx, hy), (1.80, 1.80, .165, .175, .17, hx, hy)], n=2.5)
        q.skin(b, Q, (-84, 110), 2.44, [(0, 1.98), (.5, 1.90), (1, 1.98)], .006, us=6, vs=3)
        q.skin(b, Q, (120, 266), 2.38, [(0, 1.98), (.5, 1.94), (1, 1.98)], -.010, us=4, vs=2)
        TS = body_surf([(2.72, 2.72, .28, .33, .28, hx, hy), (2.40, 2.40, .325, .375, .30, hx, hy), (1.95, 1.95, .33, .375, .29, hx, hy)], n=2.3)
        if left:        # one large tilt tasset over the whole thigh
            q.skin(b, TS, (-20, 118), [(0, 2.64), (.5, 2.72), (1, 2.64)], [(0, 2.20), (.3, 1.90), (.5, 1.82), (.75, 1.95), (1, 2.24)], lambda u, v: .02 + .03 * v, us=6, vs=3)
        else:           # free stepping leg: two short lames
            q.skin(b, TS, (0, 118), 2.70, [(0, 2.50), (.5, 2.42), (1, 2.50)], -.01, us=5, vs=2)
            q.skin(b, TS, (8, 110), 2.50, [(0, 2.36), (.5, 2.26), (1, 2.36)], -.03, us=5, vs=2)
    with b.bone("shin.L"):
        K = body_surf([(1.82, 1.82, .195, .205, .15, hx, hy), (1.62, 1.62, .215, .235, .16, hx, hy), (1.40, 1.40, .185, .20, .16, hx, hy)], n=2.4)
        q.skin(b, K, (-86, 86), [(0, 1.70), (.5, 1.81), (1, 1.70)], [(0, 1.50), (.5, 1.33), (1, 1.50)], lambda u, v: .01 + .05 * tent(u) * math.sin(math.pi * v), us=7, vs=4)
        # heart-shaped side wing of the knee
        o = [(-.05, .10), (-.16, .17), (-.235, .07), (-.20, -.07), (-.06, -.14), (.06, -.13), (.13, -.02), (.10, .08)]
        with b.at(T(hx + .195, hy, 1.62), R("Y", 84), R("Z", 90)):
            b.prism([(-px, pz) for px, pz in o], .030, mat=IV, side_mat=G, bevel=0)
        N = q.N
        q.skin(b, N, (-106, 124), [(0, 1.30), (.46, 1.40), (1, 1.28)], [(0, .40), (.46, .30), (1, .40)], lambda u, v: .004 + .034 * tent(u, .46, .25) + .035 * v ** 4, us=[0, .2, .46, .72, 1], vs=[0, .3, .6, .82, 1])
        q.skin(b, N, (134, 244), 1.28, .40, lambda u, v: .03 * v ** 4, us=3, vs=[0, .5, .8, 1])


def a_foot(q, b, left):
    q.shoe(b, [(.22, .115, .40), (.06, .165, .47), (-.12, .175, .36), (-.34, .170, .22), (-.54, .105, .145), (-.71, .012, .095)], toe=3, bands=(-.12, -.22, -.33, -.46))


# ================================================================== B  Grenadier Guard
def b_helm(q, b):
    """Grenadier's mitre: a tall steel front plate that leans back, a low bag behind it, a short peak over the eyes."""
    H = q.H
    q.skin(b, H, (76, 284), 4.50, [(0, 4.24), (.2, 4.14), (.5, 4.06), (.8, 4.14), (1, 4.24)], .004, us=7, vs=3, sides="B")
    rows = [(4.93, .062, -.045, -.062), (4.86, .118, -.055, -.088), (4.72, .158, -.078, -.130), (4.54, .188, -.105, -.190), (4.36, .238, -.085, -.262)]
    q.rows(b, [[(-w, e, z), (-w * .55, lerp(e, m, .72), z + .012), (0, m, z + .018), (w * .55, lerp(e, m, .72), z + .012), (w, e, z)] for z, w, e, m in rows], back=True, t=.022)
    # steel bag of three lames behind the plate, brush of gold on top
    for z0, z1, w, d, c in ((4.40, 4.60, .205, .200, .035), (4.56, 4.75, .160, .150, .050), (4.71, 4.87, .112, .100, .050)):
        b.loft([[V((w * f * math.sin(a), c + d * f * math.cos(a), z)) for a in [2 * math.pi * i / 8 for i in range(8)]] for z, f in ((z0, 1.0), (z1, .74))], mat=GN, smooth=50)
    q.turned(b, T(0, -.030, 4.90), [(.022, -.02), (.052, .035), (.036, .078), (0, .095)], [G, G, G], segs=8)
    q.turned(b, aim((0, -.178, 4.60), (0, -1.2, 4.85)), [(.070, 0), (.074, .014), (.050, .026), (0, .036)], [G, G, G], segs=10)
    for a in (-38, 0, 38):          # three short rays above the boss
        m = aim((0, -.172, 4.60), (0, -1.2, 4.85)) @ R("Z", a)
        with b.at(m):
            b.prism([(-.016, .09), (.016, .09), (0, .09 + (.17 if a == 0 else .12))], .010, mat=G, bevel=0)
    q.skin(b, H, (-88, 88), [(0, 4.34), (1, 4.34)], [(0, 4.30), (.5, 4.305), (1, 4.30)], lambda u, v: .012 + .085 * math.sin(math.pi * u) ** .6 * v, us=7, vs=2, sides="B", back=True)
    eyes(q, b, 4.240, 4.285, 9, 54, -.004)
    q.skin(b, H, (-62, 62), [(0, 4.250), (.5, 4.215), (1, 4.250)], [(0, 4.13), (.5, 4.00), (1, 4.13)], lambda u, v: .010 + .035 * tent(u, .5, .35), us=7, vs=3, sides="TB", smooth=24)
    for s in (-1, 1):               # cheek scales of the chin strap
        for i in range(3):
            q.skin(b, H, (s * (100 - 14 * i), s * (66 - 14 * i)), 4.32 - .082 * i, 4.235 - .082 * i, .030 + .006 * (2 - i), us=3, vs=2, sides="B")


def b_torso(q, b):
    with b.bone("spine_upper"):
        back(q, b)
        q.skin(b, q.C, (-30, 30), 3.84, [(0, 3.365), (.5, 3.335), (1, 3.365)], lambda u, v: .030 + .020 * tent(u), us=5, vs=3, sides="LRB")
        for s in (-1, 1):           # turned-back lapels, wide at the shoulder and pointed at the waist
            q.skin(b, q.C, ((s * 27, s * 20), (s * 92, s * 50)), [(0, 3.83), (.55, 3.855), (1, 3.74)], [(0, 3.31), (1, 3.40)], lambda u, v: .034 + .060 * u ** 1.5 * (1 - .5 * v), us=4, vs=4, back=True)
            q.skin(b, q.C, (s * 56, s * 102), [(0, 3.66), (1, 3.70)], 3.34, .004, us=3, vs=3, sides="B")
        collar(q, b, 4.13, (24, 176), .035)
    belly(q, b)
    with b.bone("spine_lower"):
        for s in (-1, 1):
            q.skin(b, q.W, (s * 0, s * 180), 2.932, 2.835, .030, us=6, vs=2, mat=RED, trim=.014)
    with b.bone("pelvis"):
        q.turned(b, aim((.12, -.225, 2.875), (.16, -.6, 2.885)), [(.054, 0), (.058, .02), (.03, .035), (0, .035)], [G, G, G], segs=8)
        for s in (-1, 1):           # front corners of the coat, cut away in the middle
            q.rows(b, [[(s * .035, -.215, 2.93), (s * .14, -.225, 2.93), (s * .24, -.16, 2.93)], [(s * .06, -.285, 2.72), (s * .18, -.300, 2.70), (s * .30, -.22, 2.68)],
                       [(s * .13, -.330, 2.50), (s * .23, -.335, 2.46), (s * .34, -.25, 2.46)]])
            # long tails
            q.rows(b, [[(s * .02, .225, 2.95), (s * .14, .215, 2.95), (s * .24, .15, 2.95)], [(s * .035, .300, 2.50), (s * .20, .300, 2.50), (s * .36, .25, 2.50)],
                       [(s * .05, .385, 2.05), (s * .24, .390, 2.05), (s * .43, .32, 2.07)], [(s * .07, .440, 1.78), (s * .25, .450, 1.70), (s * .45, .37, 1.80)]])


def b_shoulder(q, b, left):
    """Epaulette: a flat board from the collar to a crescent with hanging metal tabs."""
    x, y = q.x, q.y
    b.cyl((.43, y, 3.82), (.46, y, 3.95), .05, segs=8, mat=GN, bevel=0)
    cx, z = x + .225, 3.955
    q.rows(b, [[(.300, y - .115, 4.030), (.47, y - .150, 4.035), (.64, y - .185, 4.015), (cx, y - .20, 3.990)],
               [(.300, y, 4.060), (.47, y, 4.072), (.64, y, 4.058), (cx, y, 4.030)],
               [(.300, y + .115, 4.030), (.47, y + .150, 4.035), (.64, y + .185, 4.015), (cx, y + .20, 3.990)]], out=(0, 0, 1))
    with b.at(T(cx, y + .035, z) @ R("Y", 7) @ S(.98, 1.02, 1)):
        b.lathe([(0, .100), (.13, .088), (.235, .050), (.285, .010), (.300, -.030), (.262, -.045), (0, -.040)], segs=14, mats=[IV, IV, G, G, G, DK], caps=(False, False), smooth=40)
        n = 7
        for i in range(n):          # tabs around the outer half, the front stays free for the trophy seat
            a = math.radians(lerp(-38, 128, i / (n - 1)))
            with b.at(T(.255 * math.cos(a), .255 * math.sin(a), -.035) @ R("Z", math.degrees(a)) @ R("Y", 90) @ R("Z", 90)):
                with b.at(R("X", 7)):
                    b.prism([(-.054, .0), (.054, .0), (.048, -.225), (0, -.270), (-.048, -.225)], .018, mat=IV, side_mat=G, bevel=0)
    D = body_surf([(0, 3.93, .10, .12, .12, x, y), (.5, 3.80, .195, .205, .20, x, y), (1, 3.60, .200, .205, .20, x, y)], n=2.2)
    q.skin(b, D, (-40, 220), .1, [(0, .8), (.5, 1.0), (1, .8)], us=6, vs=2, sides="B")
    # broad front tab: the board of the trophy seat
    p, n, up = q.seats["l_shoulder"]
    m = aim(p, p + n, up=up)
    q.rows(b, [[m @ V((sx * w, yy, -.024)) for sx in (-1, 1)] for yy, w in ((.165, .165), (-.13, .165), (-.20, .09))], us=3, out=n, back=True)


def b_arm(q, b, left):
    x, y = q.x, q.y
    with b.bone("upper_arm.L"):
        U = body_surf([(3.52, 3.52, .130, .135, .14, x, y), (3.16, 3.16, .108, .115, .12, x, y)], n=2.2)
        q.skin(b, U, (-60, 240), 3.50, 3.17, .0, us=6, vs=2)
        if left:
            q.arm_shield(b)
    with b.bone("forearm.L"):
        F = body_surf([(3.02, 3.02, .120, .13, .14, x, y), (2.75, 2.75, .118, .126, .13, x, y), (2.50, 2.50, .104, .11, .11, x, y)], n=2.2)
        q.skin(b, F, (0, 352), 2.80, 2.50, .0, us=7, vs=2, sides="B")
        # broad turned-back cuff, open wide towards the elbow; on the right its outer side stays flat for the seat
        f = 1.0 if left else .10
        cs = body_surf([(2.56, 2.56, .125, .135, .135, x, y), (2.72, 2.72, .150 + .03 * f, .19, .19, x, y), (2.98, 2.98, .150 + .115 * f, .285, .275, x, y)], n=2.3 if left else 2.9)
        q.skin(b, cs, (-64, 244), [(0, 2.88), (.3, 2.99), (.7, 2.99), (1, 2.88)], 2.58, .0, us=7, vs=3, back=True)
        for s in (-1, 1):
            q.turned(b, aim(cs(s * 40 + (0 if s < 0 else 100), 2.80, .004), cs(s * 40 + (0 if s < 0 else 100), 2.80, .2)), [(.034, 0), (.030, .014), (0, .020)], [G, G], segs=8)
        E = body_surf([(3.20, 3.20, .13, .13, .165, x, y), (2.98, 2.98, .125, .13, .165, x, y)], n=2.2)
        q.skin(b, E, (100, 260), 3.17, [(0, 3.02), (.5, 2.96), (1, 3.02)], .0, us=4, vs=2)


def b_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        Q = body_surf([(2.50, 2.50, .175, .19, .185, hx, hy), (2.15, 2.15, .178, .19, .18, hx, hy), (1.80, 1.80, .155, .165, .16, hx, hy)], n=2.3)
        q.skin(b, Q, (-100, 100), 2.44, 1.88, .0, us=6, vs=2)
        q.skin(b, Q, (108, 252), 2.38, 1.92, -.008, us=4, vs=2)
        # side skirt of the coat: falls from the hip and flares to the knee
        sk = body_surf([(2.94, 2.94, .215, .235, .22, hx - .02, hy), (2.60, 2.60, .290, .305, .28, hx, hy), (2.20, 2.20, .355, .370, .35, hx + .01, hy), (1.84, 1.84, .415, .425, .42, hx + .02, hy)], n=2.3)
        q.skin(b, sk, ((34, 22), (122, 128)), 2.92, [(0, 2.20), (.45, 2.02), (1, 1.84)], lambda u, v: .016 * math.sin(u * math.pi * 3) * v, us=6, vs=4)
        for z in (2.80, 2.62, 2.44):
            p, n = sk(44, z, .004), sk(44, z, .2)
            q.turned(b, aim(p, n), [(.028, 0), (.024, .012), (0, .018)], [G, G], segs=7)
    with b.bone("shin.L"):
        # bucket top: high in front of the knee, cut out behind it
        bt = body_surf([(1.96, 1.96, .310, .360, .30, hx + .035, hy), (1.80, 1.80, .268, .310, .265, hx + .022, hy), (1.58, 1.58, .196, .225, .20, hx, hy), (1.36, 1.36, .150, .165, .175, hx, hy)], n=2.3)
        q.skin(b, bt, (-180, 180), [(0, 1.54), (.18, 1.62), (.34, 1.88), (.5, 1.94), (.66, 1.88), (.82, 1.62), (1, 1.54)], 1.36, .0, us=[0, .18, .34, .5, .66, .82, 1], vs=3, sides="T", back=True, trim=.040)
        N = body_surf([(1.40, 1.40, .150, .162, .180, hx, hy), (1.15, 1.15, .158, .160, .205, hx, hy), (.80, .80, .132, .138, .15, hx, hy), (.52, .52, .124, .140, .14, hx, hy), (.34, .34, .150, .175, .17, hx, hy)], n=2.3)
        q.skin(b, N, (-180, 180), 1.40, .34, .0, us=9, vs=[0, .28, .55, .82, 1], sides="TB")


def b_foot(q, b, left):
    q.shoe(b, [(.20, .125, .36, .0), (.04, .160, .50), (-.12, .165, .36), (-.30, .172, .22), (-.50, .168, .175), (-.57, .150, .11)], toe=3, sole=.055, bands=(-.34, -.50))
    with b.bone("foot.L"):
        with b.at(T(0, -.155, .345) @ R("X", 40)):
            b.box((.20, .030, .135), mat=G, bevel=0)
        with b.at(T(0, .135, 0)):
            b.box((.22, .17, .075), mat=DK, bevel=0, center=False)


# ================================================================== C  Lancer loot
def c_helm(q, b):
    """Faceted bascinet of the steam lancer: pointed skull, pig-faced visor in raw iron."""
    o = []
    for z, w, f, r, y in ((4.24, .222, .215, .225, .0), (4.38, .228, .230, .240, .0), (4.51, .190, .195, .210, .02), (4.63, .115, .120, .125, .085), (4.735, .010, .010, .010, .165)):
        o.append((z, w, y - f, y + r))
    q.block(b, o, IV, cut=.30, keel=.018, smooth=12)
    for z, e in ((4.235, .012),):
        q.block(b, [(z, .222 + e, -.215 - e, .225 + e), (z + .055, .224 + e, -.220 - e, .228 + e)], G, cut=.30, keel=.018)
    q.blade(b, [(0, .085, 4.66), (0, .120, 4.76), (0, .185, 4.88), (0, .270, 4.985)], [.022, .060, .050, .002], [.022, .060, .050, .002], (1, 0, 0), .020, mat=BR, edge=G, n=2)
    q.turned(b, aim((0, .070, 4.615), (0, .125, 4.79)), [(.075, -.02), (.060, .03), (.030, .06), (.030, .09)], [IR, BR, BR], segs=8)
    for s in (-1, 1):
        q.rows(b, [[(s * .012, -.20, 4.52), (s * .055, -.195, 4.51)], [(s * .012, .03, 4.685), (s * .050, .03, 4.67)]], us=2, vs=2, mat=IR, trim=0, c=(0, 0, 4.3))
    # snout
    ring = lambda y, w, h0, h1: [V((-w, y, lerp(h0, h1, .62))), V((-w * .55, y - .012, h0)), V((w * .55, y - .012, h0)), V((w, y, lerp(h0, h1, .62))), V((w * .42, y - .02, h1)), V((-w * .42, y - .02, h1))]
    q.solid(b, [ring(-.13, .232, 4.02, 4.245), ring(-.24, .195, 4.03, 4.245), ring(-.36, .115, 4.06, 4.215), ring(-.475, .030, 4.105, 4.165)], IR, smooth=12)
    for s in (-1, 1):
        q.rows(b, [[(s * .030, -.262, 4.300), (s * .12, -.246, 4.312), (s * .205, -.165, 4.325)], [(s * .030, -.268, 4.262), (s * .12, -.252, 4.268), (s * .208, -.165, 4.285)]], mat="glow", trim=0, t=.01, c=(0, 0, 0))
        q.turned(b, T(s * .225, -.03, 4.245) @ R("Y", s * 90), [(.060, 0), (.060, .025), (.025, .05), (0, .05)], [BR, BR, GN], segs=8)
        with b.at(aim((s * .10, -.335, 4.125), (s * .6, -.60, 4.10))):
            b.box((.012, .09, .02), mat=DK, bevel=0)
    NK = body_surf([(4.24, 4.24, .222, .20, .225, 0, 0), (4.02, 4.02, .262, .24, .285, 0, 0)], n=3.2)
    for i in range(2):
        q.skin(b, NK, (84, 276), 4.235 - .10 * i, 4.115 - .10 * i, .012 * (1 - i), us=6, vs=2, mat=IR, tmat=BR, sides="B")


def c_torso(q, b):
    with b.bone("spine_upper"):
        # faceted barrel, open in the middle for the crystal plate
        secs = [(3.34, .318, -.272, .225), (3.48, .435, -.375, .275), (3.70, .455, -.385, .295), (3.83, .375, -.300, .265), (3.90, .255, -.215, .215)]
        q.block(b, secs, IV, cut=.30, rmats=[IV, IV, IV, IR], smooth=12)
        q.block(b, [(3.328, .322, -.276, .230), (3.385, .358, -.305, .252)], IR, cut=.30)
        q.block(b, [(3.500, .456, -.394, .292), (3.540, .462, -.398, .296)], G, cut=.30)
        # kite-shaped field that frames the crystal
        q.rows(b, [[(-.155, -.392, 3.80), (0, -.400, 3.84), (.155, -.392, 3.80)], [(-.205, -.420, 3.62), (0, -.432, 3.62), (.205, -.420, 3.62)], [(-.075, -.360, 3.37), (0, -.372, 3.30), (.075, -.360, 3.37)]], mat=IV)
        q.block(b, [(3.86, .285, -.245, .255), (4.00, .275, -.235, .250)], IR, cut=.34)
        q.block(b, [(3.995, .283, -.243, .258), (4.022, .280, -.240, .255)], BR, cut=.34)
    belly(q, b, IR)
    with b.bone("pelvis"):
        q.block(b, [(2.79, .300, -.245, .235), (2.918, .285, -.235, .225)], BR, cut=.30)
        for y0, s in ((-.245, 1), (.240, -1)):
            q.rows(b, [[(-.17, y0, 2.90), (.17, y0, 2.90)], [(-.205, y0 - s * .07, 2.62), (.205, y0 - s * .07, 2.62)], [(-.155, y0 - s * .095, 2.40), (.155, y0 - s * .095, 2.40)]], us=3, mat=IR, tmat=BR)
            q.rows(b, [[(-.14, y0 - s * .030, 2.89), (.14, y0 - s * .030, 2.89)], [(-.165, y0 - s * .090, 2.60), (.165, y0 - s * .090, 2.60)]], us=3, mat=IV)


def c_shoulder(q, b, left):
    """A lancer's round shield, hung over the shoulder like a roof, on a faceted cap."""
    x, y = q.x, q.y
    b.cyl((.43, y, 3.82), (.52, y, 3.96), .05, segs=8, mat=GN, bevel=0)
    with b.at(T(x, y, 0)):
        q.block(b, [(3.60, .215, -.225, .225), (3.80, .225, -.235, .235), (3.95, .150, -.160, .160), (3.985, .05, -.06, .06)], IR, cut=.30)
        q.block(b, [(3.575, .228, -.238, .238), (3.625, .228, -.238, .238)], BR, cut=.30)
    c, d = V((x + .250, y + .165, 3.955)), V((math.sin(math.radians(50)), .02, math.cos(math.radians(50))))
    m = aim(c, c + d, up=(0, -1, 0))
    b.cyl(c - d * .18, c - d * .01, .06, .09, segs=8, mat=GN, bevel=0)
    q.turned(b, m, [(.0, -.015), (.385, -.055), (.435, -.064), (.440, -.030), (.410, -.018), (.375, -.030), (.155, .032), (.150, .052), (.105, .060), (.085, .085), (.045, .115), (0, .125)],
             [DK, BR, BR, BR, G, IV, IR, IR, BR, BR, BR], segs=16, smooth=35)
    for i in range(3):              # straps of the shield rim
        with b.at(m, R("Z", 60 * i + 30), T(.262, 0, .008), R("Y", 14)):
            b.box((.23, .050, .020), mat=IR, bevel=0)
    p, n, up = q.seats["l_shoulder"]
    m = aim(p, p + n, up=up)
    q.rows(b, [[m @ V((sx * w, yy, -.024)) for sx in (-1, 1)] for yy, w in ((.16, .11), (.07, .175), (-.10, .175), (-.19, .11))], us=3, out=n, back=True, mat=IR, tmat=BR, smooth=10)


def c_arm(q, b, left):
    x, y = q.x, q.y
    if left:
        with b.bone("upper_arm.L"):
            q.arm_shield(b, mat=IR, tmat=BR, bow=.05)
    with b.at(T(x, y, 0)):
        with b.bone("upper_arm.L"):
            q.block(b, [(3.17, .105, -.11, .115), (3.22, .128, -.135, .14), (3.44, .128, -.135, .14), (3.49, .105, -.11, .115)], IR)
            q.block(b, [(3.30, .137, -.144, .149), (3.355, .137, -.144, .149)], BR)
        with b.bone("forearm.L"):
            q.block(b, [(2.50, .118, -.125, .125), (2.56, .145, -.160, .160), (2.90, .150, -.170, .175), (2.99, .125, -.135, .14)], IV, rmats=[IR, IV, IR], smooth=12)
            q.block(b, [(2.512, .134, -.145, .145), (2.556, .152, -.166, .166)], BR)
            # elbow beak pointing back
            q.solid(b, [[V((-.10, .09, 2.96)), V((.10, .09, 2.96)), V((.11, .10, 3.17)), V((-.11, .10, 3.17))], [V((-.07, .21, 2.98)), V((.07, .21, 2.98)), V((.075, .21, 3.17)), V((-.075, .21, 3.17))],
                        [V((-.012, .345, 3.13)), V((.012, .345, 3.13)), V((.012, .345, 3.16)), V((-.012, .345, 3.16))]], IV, smooth=10)
            with b.at(T(0, .175, 2.76)):
                b.box((.10, .05, .30), mat=IR, bevel=0, taper=(1, .5))


def c_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.at(T(hx, hy, 0)):
        with b.bone("thigh.L"):
            q.block(b, [(1.86, .145, -.155, .15), (1.96, .178, -.195, .18), (2.36, .195, -.215, .20), (2.48, .160, -.175, .17)], IV, rmats=[IR, IV, IV], smooth=12)
            q.block(b, [(1.955, .188, -.205, .19), (2.000, .189, -.206, .191)], BR)
            # box tassets: an iron slab and an ivory one on top
            for z0, z1, o, mat in ((2.72, 2.10, 0, IR), (2.80, 2.40, .032, IV)):
                e = .06 * (z0 - z1) / .6
                q.rows(b, [[(.10, -.285 - o, z0), (.235 + o, -.20 - o, z0), (.250 + o, .12, z0)], [(.11, -.325 - o - e, z1 + .06), (.265 + o + e, -.225 - o - e, z1), (.285 + o + e, .14, z1 + .06)]], vs=2, mat=mat, tmat=BR if mat == IR else G, smooth=12, out=(1, -1, 0))
        with b.bone("shin.L"):
            # knee pyramid
            q.solid(b, [[V((-.185, -.12, 1.43)), V((.185, -.12, 1.43)), V((.190, -.12, 1.80)), V((-.190, -.12, 1.80))], [V((-.155, -.225, 1.46)), V((.155, -.225, 1.46)), V((.160, -.225, 1.77)), V((-.160, -.225, 1.77))],
                        [V((-.010, -.365, 1.64)), V((.010, -.365, 1.64)), V((.010, -.365, 1.67)), V((-.010, -.365, 1.67))]], IR, smooth=10)
            q.block(b, [(.33, .190, -.215, .20), (.56, .145, -.155, .16), (.95, .150, -.160, .18), (1.24, .168, -.180, .205), (1.38, .145, -.155, .175)], IV, rmats=[IR, IV, IV, IR], keel=.025, smooth=12)
            q.block(b, [(1.235, .177, -.190, .214), (1.285, .172, -.186, .210)], BR, keel=.025)
            q.block(b, [(.600, .156, -.168, .170), (.645, .154, -.166, .170)], BR, keel=.025)
            b.piston((0, .225, 1.40), (0, .215, .66), r=.030, segs=8)


def c_foot(q, b, left):
    """Three-toed iron shoe with a spur, like the feet of the walker."""
    q.shoe(b, [(.18, .130, .36), (.03, .165, .46), (-.16, .170, .30), (-.32, .165, .19)], toe=3, bands=(-.14, -.25), rim=BR)
    with b.bone("toe.L"):
        for s in (-1, 0, 1):
            x0, x1, y1 = s * .112, s * .165, -.64 if s == 0 else -.57
            q.solid(b, [[V((x0 - .052, -.30, .01)), V((x0 + .052, -.30, .01)), V((x0 + .046, -.30, .17)), V((x0 - .046, -.30, .17))],
                        [V((lerp(x0, x1, .6) - .046, -.46, .01)), V((lerp(x0, x1, .6) + .046, -.46, .01)), V((lerp(x0, x1, .6) + .036, -.46, .135)), V((lerp(x0, x1, .6) - .036, -.46, .135))],
                        [V((x1 - .008, y1, .01)), V((x1 + .008, y1, .01)), V((x1 + .008, y1, .03)), V((x1 - .008, y1, .03))]], IR, smooth=10)
    with b.bone("foot.L"):
        q.solid(b, [[V((-.05, .14, .10)), V((.05, .14, .10)), V((.05, .14, .24)), V((-.05, .14, .24))], [V((-.008, .345, .24)), V((.008, .345, .24)), V((.008, .345, .27)), V((-.008, .345, .27))]], IR, smooth=10)


DESIGNS = {"A": dict(helm=a_helm, torso=a_torso, shoulder=a_shoulder, arm=a_arm, leg=a_leg, foot=a_foot),
           "B": dict(helm=b_helm, torso=b_torso, shoulder=b_shoulder, arm=b_arm, leg=b_leg, foot=b_foot),
           "C": dict(helm=c_helm, torso=c_torso, shoulder=c_shoulder, arm=c_arm, leg=c_leg, foot=c_foot)}
