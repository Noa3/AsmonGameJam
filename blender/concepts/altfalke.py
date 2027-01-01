"""Falke (7 m, spear and winch, flying scout): three directions for an alternative armour set. Silhouette blockouts only.

A swift        stream-lined racer: two sickle feathers per shoulder that stand up, forked tail on the helm
B storm rigger weather gear of an airship rigger: brimmed hat, lapped mantle and long coat, no fins at all
C wasp loot    plates, lenses and wing blades of the army's wasp drones
The left forearm stays slim in all three: the winch of the standard set is clamped around it.
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, aim, bezier, body_surf, lerp
from altkit import BR, DK, G, GN, IR, IV, NAMES

NAMES["falke"] = {"A": "Swift", "B": "Storm rigger", "C": "Wasp loot"}


def tent(u, c=.5, w=.5):
    return max(0.0, 1 - abs(u - c) / w)


def eyes(q, b, z0, z1, a0=8, a1=50, off=0.0, rise=.03):
    for s in (-1, 1):
        q.skin(b, q.H, (s * a0, s * a1), [(0, z1), (1, z1 + rise)], [(0, z0), (1, z0 + rise)], off, us=3, vs=2, mat="glow", trim=0, t=.008)


def back(q, b, bot=4.86, mat=IV):
    for s in (-1, 1):
        q.skin(b, q.C, (s * 104, s * 178), [(0, 5.46), (1, 5.60)], [(0, 5.02), (1, bot)], .010, us=4, vs=3, mat=mat)


def belly_sides(q, b, mat=GN):
    with b.bone("spine_lower"):
        for s in (-1, 1):
            q.skin(b, q.W, (s * 60, s * 172), 4.86, 4.44, -.010, us=4, vs=2, sides="TB", mat=mat)


def seat_board(q, b, slot, pts, mat=IV, tmat=G, drop=-.020):
    """Plate below a trophy seat: rows (height, half width) in the frame of the mount."""
    p, n, up = q.seats[slot]
    m = aim(p, p + n, up=up)
    q.rows(b, [[m @ V((sx * w, yy, drop - (.02 if sx else 0))) for sx in (-1, 0, 1)] for yy, w in pts], out=n, back=True, mat=mat, tmat=tmat)


def heel(q, b, mat=DK):
    with b.bone("foot.L"):
        q.solid(b, [[V((-.055, .02, .50)), V((.055, .02, .50)), V((.055, .15, .54)), V((-.055, .15, .54))], [V((-.030, .10, .03)), V((.030, .10, .03)), V((.030, .17, .03)), V((-.030, .17, .03))],
                    [V((-.034, .09, 0)), V((.034, .09, 0)), V((.034, .18, 0)), V((-.034, .18, 0))]], mat, smooth=15)


# ================================================================== A  Swift
def a_helm(q, b):
    """Racing helm: beak that runs forward and down, smooth skull, forked tail of two long crests."""
    H = q.H
    q.skin(b, H, (74, 286), 6.455, [(0, 6.08), (.25, 5.98), (.5, 5.88), (.75, 5.98), (1, 6.08)], .004, us=7, vs=4, sides="B")
    q.skin(b, H, (-80, 80), 6.45, [(0, 6.17), (.5, 6.115), (1, 6.17)], lambda u, v: .010 + .085 * tent(u, .5, .4) * v, us=7, vs=4, sides="LRB", smooth=24)
    eyes(q, b, 6.110, 6.150, 10, 62, .006, .035)
    q.skin(b, H, (-72, 72), [(0, 6.13), (.5, 6.08), (1, 6.13)], [(0, 5.98), (.5, 5.80), (1, 5.98)], lambda u, v: .016 + .135 * tent(u, .5, .42) ** 1.2 * (1 - .30 * v), us=7, vs=3, sides="TB", smooth=22)
    for s in (-1, 1):
        o = [(s * .050, -.235, 6.38), (s * .075, -.05, 6.525), (s * .125, .22, 6.565), (s * .190, .52, 6.535), (s * .285, .86, 6.58)]
        i = [(s * .075, -.215, 6.33), (s * .125, -.03, 6.40), (s * .195, .20, 6.36), (s * .245, .48, 6.40), (s * .295, .84, 6.555)]
        q.crest(b, o, i, .018, rw=.25)
    q.crest(b, [(0, -.268, 6.34), (0, -.15, 6.50), (0, .08, 6.585), (0, .34, 6.59), (0, .62, 6.62)], [(0, -.250, 6.28), (0, -.11, 6.40), (0, .08, 6.44), (0, .26, 6.42), (0, .60, 6.59)], .020, mat=IV, rw=.3)


def a_torso(q, b):
    with b.bone("spine_upper"):
        back(q, b)
        for s in (-1, 1):           # two shells that close in a sharp keel above and below the crystal
            q.skin(b, q.C, (s * 2, s * 96), [(0, 5.60), (.5, 5.56), (1, 5.40)], [(0, 4.88), (.4, 5.00), (1, 5.16)], lambda u, v: .012 + .075 * (1 - u) ** 3 + .018 * math.sin(math.pi * v), us=5, vs=4)
            q.skin(b, q.C, (s * 34, s * 104), [(0, 5.02), (1, 5.17)], [(0, 4.82), (1, 5.00)], -.006, us=3, vs=2, sides="B")
            K = body_surf([(5.56, 5.56, .255, .215, .235, 0, .03), (5.86, 5.86, .215, .190, .215, 0, .03)], n=2.2)
            q.skin(b, K, (s * 34, s * 176), [(0, 5.66), (.45, 5.76), (1, 5.88)], 5.58, .0, us=4, vs=2, sides="TLR")
        q.rows(b, [[(-.10, -.190, 4.95), (0, -.225, 4.97), (.10, -.190, 4.95)], [(-.135, -.315, 4.90), (0, -.322, 4.90), (.135, -.315, 4.90)],
                   [(-.125, -.320, 4.64), (0, -.328, 4.62), (.125, -.320, 4.64)], [(-.05, -.235, 4.45), (0, -.245, 4.38), (.05, -.235, 4.45)]], sides="LRB")
    belly_sides(q, b)
    with b.bone("pelvis"):
        q.skin(b, q.Hp, (-178, 178), [(0, 4.50), (1, 4.50)], [(0, 4.24), (.28, 4.30), (.5, 4.16), (.72, 4.30), (1, 4.24)], .016, us=[0, .14, .28, .39, .5, .61, .72, .86, 1], vs=2, sides="B")
        q.rows(b, [[(-.13, -.245, 4.34), (0, -.275, 4.36), (.13, -.245, 4.34)], [(-.11, -.290, 4.02), (0, -.335, 4.00), (.11, -.290, 4.02)], [(-.012, -.300, 3.50), (0, -.315, 3.46), (.012, -.300, 3.50)]])


def a_shoulder(q, b, left):
    x, y = q.x, q.y
    b.cyl((.40, y, 5.52), (.50, y, 5.62), .055, segs=8, mat=GN, bevel=0)
    D = q.mod.shoulder_surf()
    q.skin(b, D, (-56, 236), .06, [(0, .55), (.25, .80), (.5, .92), (.72, .82), (1, .55)] if left else [(0, .55), (.25, .86), (.5, 1.20), (.72, .90), (1, .55)], lambda u, v: .03 * v * v, us=7, vs=4)
    if not left:
        q.skin(b, D, (18, 168), .88, [(0, 1.14), (.5, 1.52), (1, 1.14)], -.02, us=5, vs=2, sides="BLR")
    # two sickle feathers, standing up like the wings of a swift; the shoulder thruster sits at their root
    q.blade(b, [(.68, .33, 5.68), (1.04, .38, 5.92), (1.36, .46, 6.32), (1.47, .56, 6.72), (1.36, .68, 7.02)], [.07, .15, .16, .11, .005], [.09, .20, .20, .11, .005], (1, -.1, -.5), .045, n=3)
    q.blade(b, [(.70, .36, 5.62), (1.12, .42, 5.72), (1.52, .50, 5.98), (1.76, .60, 6.38)], [.06, .13, .11, .005], [.06, .15, .12, .005], (1, -.1, -.9), .035, n=2)
    seat_board(q, b, "l_shoulder", ((.20, .12), (.0, .20), (-.20, .12)))


def a_arm(q, b, left):
    x, y = q.x, q.y
    with b.bone("upper_arm.L"):
        U = body_surf([(5.20, 5.20, .106, .112, .115, x, y), (4.98, 4.98, .114, .122, .125, x, y), (4.70, 4.70, .094, .10, .105, x, y)], n=2.1)
        q.skin(b, U, (-40, 220), 5.14, [(0, 4.80), (.5, 4.70), (1, 4.80)], .0, us=6, vs=3)
        if left:
            q.arm_shield(b, w=.29, h=.36)
    with b.bone("forearm.L"):
        q.blade(b, [(x + .02, y + .10, 4.50), (x + .03, y + .25, 4.66), (x + .045, y + .40, 4.90), (x + .06, y + .50, 5.16)], [.10, .10, .07, .004], [.10, .10, .06, .004], (0, 1, -.6), .030, n=2)
        F = q.F
        if left:
            q.skin(b, F, (-10, 200), [(0, 4.56), (.5, 4.66), (1, 4.56)], [(0, 4.43), (.5, 4.40), (1, 4.43)], .012, us=5, vs=2)
            q.skin(b, F, (-10, 200), [(0, 4.00), (.5, 4.06), (1, 4.00)], [(0, 3.82), (.5, 3.70), (1, 3.82)], lambda u, v: .006 + .03 * v, us=5, vs=2)
        else:
            q.skin(b, F, (0, 200), [(0, 4.52), (.5, 4.64), (1, 4.52)], [(0, 3.86), (.5, 3.70), (1, 3.86)], lambda u, v: .010 + .02 * v ** 3, us=6, vs=4)
            q.skin(b, F, (210, 350), 4.46, 3.86, .0, us=3, vs=2, mat=GN)


def a_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        Q = body_surf([(3.90, 3.90, .175, .185, .185, hx, hy), (3.55, 3.55, .182, .200, .20, hx, hy), (3.10, 3.10, .158, .172, .165, hx, hy), (2.72, 2.72, .130, .14, .135, hx, hy)], n=2.1)
        q.skin(b, Q, (-95, 110), [(0, 3.72), (.5, 3.84), (1, 3.72)], [(0, 2.86), (.45, 2.74), (1, 2.86)], lambda u, v: .006 + .03 * tent(u, .46, .2), us=6, vs=4)
        q.skin(b, Q, (118, 258), 3.70, 2.88, -.006, us=4, vs=3)
        TS = body_surf([(4.42, 4.42, .235, .250, .24, hx - .02, hy), (4.05, 4.05, .250, .275, .26, hx, hy), (3.60, 3.60, .225, .255, .24, hx, hy)], n=2.1)
        q.skin(b, TS, ((-28, 0), (86, 62)), 4.36, [(0, 3.72), (.5, 3.52), (1, 3.72)], .0, us=5, vs=2)
        # long leaf-shaped hip blade that trails behind
        q.blade(b, [(hx + .17, hy - .02, 4.14), (hx + .265, hy + .03, 3.72), (hx + .30, hy + .12, 3.25), (hx + .31, hy + .26, 2.78)], [.08, .17, .13, .004], [.08, .19, .15, .004], (0, -1, 0), .030, n=2)
    with b.bone("shin.L"):
        K = body_surf([(2.80, 2.80, .140, .165, .12, hx, hy), (2.52, 2.52, .172, .195, .14, hx, hy), (2.25, 2.25, .165, .185, .15, hx, hy)], n=2.1)
        q.skin(b, K, (-76, 76), [(0, 2.58), (.5, 2.92), (1, 2.58)], [(0, 2.34), (.5, 2.16), (1, 2.34)], lambda u, v: .012 + .045 * tent(u, .5, .35), us=5, vs=4, smooth=24)
        N = q.N
        q.skin(b, N, (-110, 128), [(0, 2.28), (.46, 2.36), (1, 2.28)], [(0, .78), (.46, .66), (1, .78)], lambda u, v: .004 + .035 * tent(u, .46, .2) * (1 - v), us=6, vs=[0, .22, .45, .7, 1])
        q.skin(b, N, (136, 242), 2.26, .80, .0, us=3, vs=[0, .25, .5, .75, 1])
        q.blade(b, [(hx + .01, hy + .17, 1.60), (hx + .02, hy + .34, 1.90), (hx + .035, hy + .48, 2.26), (hx + .05, hy + .56, 2.66)], [.10, .12, .09, .004], [.10, .12, .08, .004], (0, 1, -.5), .030, n=2)


def a_foot(q, b, left):
    q.shoe(b, [(.10, .112, .74, .50), (-.04, .136, .72, .28), (-.20, .150, .50, .12), (-.36, .150, .30, .03), (-.56, .095, .15, .0), (-.80, .010, .06, .0)], toe=3, sole=.03, bands=(-.14, -.28))
    heel(q, b)


# ================================================================== B  Storm rigger
def b_helm(q, b):
    """Steel storm hat with a wide sloping brim, face guard and neck flap of lapped lames."""
    H = q.H
    def brim(u, v):                 # short peak in front, long flap over the nape
        a = 2 * math.pi * u
        f = .5 - .5 * math.cos(a)           # 0 in front, 1 behind
        r = lerp(.245, lerp(.395, .640, f ** 1.5), v)
        side = 1 - .16 * abs(math.sin(a)) * v
        z = 6.325 - v * lerp(.060, .300, f ** 1.3) - .05 * abs(math.sin(a)) * v
        return V((-r * side * math.sin(a) * .93, .01 - r * math.cos(a) * 1.02, z))
    q.sheet(b, brim, us=15, vs=3, sides="B", out=(0, 0, 1), back=True, trim=.045, smooth=50)
    with b.at(T(0, .01, 0) @ S(.93, 1.02, 1)):
        b.lathe([(.262, 6.315), (.262, 6.375), (.245, 6.38), (.232, 6.52), (.165, 6.64), (0, 6.69)], segs=14, mats=[G, G, IV, IV, IV], caps=(False, False), smooth=50)
    n = 6
    q.crest(b, [(0, .01 - .285 * math.cos(math.pi * i / (n - 1)), 6.42 + .315 * math.sin(math.pi * i / (n - 1)) ** .8) for i in range(n)],
            [(0, .01 - .225 * math.cos(math.pi * i / (n - 1)), 6.42 + .235 * math.sin(math.pi * i / (n - 1))) for i in range(n)], .022, rw=.5)
    # one short weather vane feather at the left side of the hat
    q.blade(b, [(.19, .02, 6.38), (.255, .08, 6.60), (.295, .19, 6.82), (.31, .36, 6.99)], [.02, .055, .055, .004], [.02, .055, .055, .004], (0, -1, .6), .012, mat=G, edge=G, n=3)
    q.turned(b, T(.225, .02, 6.37) @ R("Y", 75), [(.055, -.01), (.055, .03), (.03, .05), (0, .05)], [G, G, GN], segs=8)
    eyes(q, b, 6.115, 6.185, 8, 58, .010, .006)
    q.skin(b, H, (-74, 74), [(0, 6.10), (.5, 6.075), (1, 6.10)], [(0, 5.92), (.5, 5.80), (1, 5.92)], lambda u, v: .018 + .030 * tent(u, .5, .3) + .02 * v, us=7, vs=3, sides="TB", smooth=24)
    NK = body_surf([(6.24, 6.24, .215, .24, .255, 0, .0), (5.78, 5.78, .285, .25, .36, 0, .02)], n=2.2)
    for i in range(1, 3):
        q.skin(b, NK, (78, 282), 6.24 - .145 * i, 6.07 - .145 * i, lambda u, v: .028 * v, us=7, vs=2, sides="B")


def b_torso(q, b):
    with b.bone("spine_upper"):
        C = body_surf([(4.72, 4.72, .225, .205, .185), (5.00, 5.00, .295, .290, .225), (5.28, 5.28, .365, .340, .262), (5.46, 5.46, .360, .310, .266), (5.64, 5.64, .250, .200, .215)], n=2.3)
        for s in (-1, 1):           # strakes: every plank laps over the one below, like a ship's hull
            for i, (z0, z1) in enumerate(((5.62, 5.40), (5.44, 5.22), (5.26, 5.04), (5.08, 4.86))):
                q.skin(b, C, (s * 13, s * (112 - 4 * i)), z0, z1, lambda u, v: .004 + .034 * v, us=4, vs=2, sides="BL")
            q.skin(b, C, (s * 118, s * 178), 5.58, 4.90, .008, us=3, vs=3)
            K = body_surf([(5.56, 5.56, .285, .245, .255, 0, .03), (5.98, 5.98, .330, .300, .315, 0, .03)], n=2.2)
            q.skin(b, K, (s * 22, s * 178), [(0, 5.76), (.3, 5.90), (1, 5.96)], 5.58, .0, us=5, vs=2, sides="TL", back=True)
        q.skin(b, C, (-17, 17), 5.58, 4.92, .046, us=3, vs=3)
        seat_board(q, b, "torso", ((.19, .15), (-.20, .17)))
    belly_sides(q, b, IV)
    with b.bone("pelvis"):
        SK = body_surf([(4.56, 4.56, .255, .215, .21), (4.20, 4.20, .335, .300, .29), (3.60, 3.60, .43, .40, .40), (2.9, 2.9, .52, .49, .52)], n=2.3)
        q.skin(b, SK, (-178, 178), 4.56, 4.36, lambda u, v: .020 + .02 * v, us=9, vs=2, sides="B")
        for s in (-1, 1):
            q.turned(b, aim(SK(s * 24, 4.46, .03), SK(s * 24, 4.46, .2)), [(.034, 0), (.030, .016), (0, .022)], [G, G], segs=6)
        q.skin(b, SK, (-22, 22), 4.40, [(0, 3.66), (.5, 3.58), (1, 3.66)], .004, us=3, vs=3, sides="LRB")
        q.skin(b, SK, (154, 206), 4.40, [(0, 3.42), (.5, 3.34), (1, 3.42)], .0, us=3, vs=3, sides="LRB", back=True)


def b_shoulder(q, b, left):
    """Mantle of three lames that run from the collar down over the arm like roof shingles."""
    x, y = q.x, q.y
    b.cyl((.38, y, 5.50), (.46, y, 5.64), .055, segs=8, mat=GN, bevel=0)
    D = body_surf([(0, 5.83, .11, .15, .15, x - .135, y), (.25, 5.72, .215, .185, .225, x - .07, y), (.5, 5.58, .300, .225, .285, x - .02, y), (1, 5.28, .390, .320, .36, x + .03, y),
                   (1.5, 4.98, .450, .400, .42, x + .06, y)], n=2.15)
    # two broad capes like on a coachman's coat; the lower one is shorter on the left, above the seat of the upper arm
    q.skin(b, D, (-76, 244), .02, [(0, .80), (.25, .92), (.5, .98), (.75, .92), (1, .80)], lambda u, v: .020 + .045 * v, us=7, vs=3, sides="BLR", back=True)
    q.skin(b, D, (-66, 236), .60, [(0, 1.22), (.2, 1.28), (.42, .99), (.61, .96), (.8, .99), (1, 1.30)] if left else [(0, 1.38), (.25, 1.52), (.5, 1.62), (.75, 1.56), (1, 1.42)],
           lambda u, v: .004 + .045 * v, us=[0, .2, .42, .61, .8, 1], vs=3, sides="BLR", back=True)
    seat_board(q, b, "l_shoulder", ((.17, .17), (-.18, .19)))


def b_arm(q, b, left):
    x, y = q.x, q.y
    with b.bone("upper_arm.L"):
        U = body_surf([(5.16, 5.16, .125, .13, .135, x, y), (4.68, 4.68, .125, .13, .135, x, y)], n=2.1)
        for z0, z1 in ((5.16, 4.90), (4.94, 4.68)):
            q.skin(b, U, (-50, 230), z0, z1, lambda u, v: .004 + .025 * v, us=6, vs=2, sides="B")
        if left:
            q.arm_shield(b, w=.30, h=.34)
    with b.bone("forearm.L"):
        E = body_surf([(4.72, 4.72, .125, .13, .15, x, y), (4.40, 4.40, .150, .155, .165, x, y)], n=2.1)
        q.skin(b, E, (20, 240), [(0, 4.58), (.5, 4.72), (1, 4.58)], 4.42, .010, us=5, vs=2)
        F = q.F
        if not left:
            q.skin(b, F, (-20, 200), 4.44, 4.02, .000, us=6, vs=3, sides="TB")
        # three thick rope guards in front of the wrist
        for i in range(3):
            r = .132 + .012 * i
            q.turned(b, T(x, y, 3.97 - .072 * i), [(r - .03, .036), (r + .012, .026), (r + .012, -.026), (r - .03, -.036)], [G, BR, G] if i != 1 else [GN, IV, GN], segs=10)


def b_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        Q = body_surf([(3.90, 3.90, .175, .185, .185, hx, hy), (3.45, 3.45, .178, .19, .19, hx, hy), (2.72, 2.72, .145, .155, .15, hx, hy)], n=2.1)
        q.skin(b, Q, (-178, 178), 3.80, 2.74, .0, us=8, vs=3, sides="B")
        # coat panels: three long shingles, the middle one on top, open in front and behind
        SK = body_surf([(4.44, 4.44, .215, .245, .24, hx - .03, hy), (4.00, 4.00, .285, .305, .30, hx, hy), (3.40, 3.40, .345, .375, .38, hx + .02, hy), (2.66, 2.66, .420, .455, .49, hx + .03, hy)], n=2.3)
        for a0, a1, z1, o in ((2, 62, 2.92, .0), (104, 158, 2.74, .0), (46, 120, 2.66, .030)):
            q.skin(b, SK, ((a0, a0 - 6), (a1, a1 + 6)), 4.42, [(0, z1 + .05), (.5, z1), (1, z1 + .05)], o, us=4, vs=4, back=True)
    with b.bone("shin.L"):
        K = body_surf([(2.74, 2.74, .155, .175, .13, hx, hy), (2.52, 2.52, .180, .200, .14, hx, hy), (2.34, 2.34, .175, .19, .15, hx, hy)], n=2.1)
        q.skin(b, K, (-88, 88), [(0, 2.60), (.5, 2.70), (1, 2.60)], 2.36, .010, us=5, vs=3)
        # sea boot: turned-down top, lapped shaft
        B = body_surf([(2.42, 2.42, .188, .205, .205, hx, hy), (2.10, 2.10, .250, .275, .285, hx + .02, hy), (2.04, 2.04, .250, .275, .285, hx + .02, hy)], n=2.2)
        q.skin(b, B, (-180, 180), 2.42, [(0, 2.12), (.25, 2.15), (.5, 2.06), (.58, 2.10), (.65, 2.27), (.85, 2.27), (.92, 2.14), (1, 2.12)], .0, us=[0, .125, .25, .375, .5, .58, .65, .75, .85, .92, 1], vs=2, sides="B", back=True, trim=.045)
        N = body_surf([(2.20, 2.20, .168, .185, .205, hx, hy), (1.84, 1.84, .150, .180, .215, hx, hy), (1.40, 1.40, .138, .165, .185, hx, hy), (.95, .95, .150, .165, .165, hx, hy), (.66, .66, .165, .195, .18, hx, hy)], n=2.25)
        for z0, z1 in ((2.16, 1.52), (1.58, 1.10), (1.16, .62)):
            q.skin(b, N, (-180, 180), z0, z1, lambda u, v: .002 + .018 * v ** 2, us=9, vs=2, sides="B")


def b_foot(q, b, left):
    q.shoe(b, [(.24, .120, .42), (.10, .165, .68), (-.06, .176, .70), (-.24, .186, .42), (-.42, .182, .28), (-.58, .140, .20), (-.66, .070, .15)], toe=4, sole=.085, bands=(-.20, -.40), smoothing=45)


# ================================================================== C  Wasp loot
def bands(q, b, surf, a, zs, off=.0, flare=.022, mats=(IV, IR), us=6, **kw):
    """Lapped hoops in turn ivory and raw iron, like the abdomen of the drone."""
    for i, (z0, z1) in enumerate(zip(zs, zs[1:])):
        m = mats[i % len(mats)]
        d = .18 * (z1 - z0)
        q.skin(b, surf, a, z0, [(0, z1 + d - d), (.5, z1 + d * 1.6), (1, z1)], lambda u, v: off + flare * v, us=us, vs=2, sides="B", mat=m, tmat=G if m == IV else BR, **kw)


def c_helm(q, b):
    """Head of the wasp: two big lenses, banded skull, feelers swept back, mandibles instead of a visor."""
    H = q.H
    for s in (-1, 1):
        c, d = V((s * .150, -.150, 6.175)), V((s * .70, -.72, .10)).normalized()
        q.turned(b, aim(c, c + d), [(.085, -.10), (.126, .0), (.132, .028), (.100, .040)], [IR, BR, G], segs=10)
        q.turned(b, aim(c, c + d), [(.100, .034), (.070, .070), (0, .088)], ["crystal", "crystal"], segs=8)
        q.blade(b, [(s * .125, -.215, 6.02), (s * .150, -.330, 5.93), (s * .105, -.415, 5.83), (s * .028, -.435, 5.76)], [.055, .060, .045, .004], [.045, .045, .030, .004], (0, -.3, -1), .026, n=1)
        line = [(s * .065, -.190, 6.40), (s * .125, -.170, 6.60), (s * .220, .020, 6.78), (s * .320, .300, 6.84), (s * .400, .560, 6.78)]
        pts = bezier(line, 2)
        b.tube(pts, [lerp(.024, .010, i / (len(pts) - 1)) for i in range(len(pts))], segs=4, mat=BR)
    # skull: lames that lie across the head from the brow to the nape
    def lame(a0, a1, o):
        def P(u, v):
            t = math.radians(lerp(a0, a1, v))
            w = math.radians(lerp(-86, 86, u))
            r = .250 + o + .018 * v
            return V((r * .88 * math.sin(w), .02 - r * 1.10 * math.cos(w) * math.cos(t), 6.20 + r * 1.06 * math.cos(w) * math.sin(t)))
        return P
    for i, (a0, a1) in enumerate(((40, 74), (68, 104), (98, 136), (130, 172), (166, 205))):
        q.sheet(b, lame(a0, a1, .0), us=5, vs=2, sides="B", mat=(IV, IR)[i % 2], tmat=(G, BR)[i % 2], c=(0, .02, 6.20))
    q.skin(b, H, (-36, 36), [(0, 6.34), (.5, 6.38), (1, 6.34)], [(0, 6.00), (.5, 5.90), (1, 6.00)], lambda u, v: .030 + .040 * tent(u), us=3, vs=3, smooth=15)
    q.skin(b, H, (84, 276), 6.02, 5.84, .012, us=4, vs=2, mat=IR, tmat=BR, sides="B")


def c_torso(q, b):
    with b.bone("spine_upper"):
        C = body_surf([(4.80, 4.80, .225, .190, .180), (5.02, 5.02, .325, .290, .245), (5.28, 5.28, .385, .345, .285), (5.48, 5.48, .345, .290, .270), (5.64, 5.64, .225, .175, .200)], n=2.0)
        for s in (-1, 1):           # round thorax: two smooth shells over an iron one
            q.skin(b, C, (s * 12, s * 120), [(0, 5.60), (.5, 5.60), (1, 5.50)], [(0, 5.06), (.5, 5.00), (1, 5.14)], .012, us=5, vs=4)
            q.skin(b, C, (s * 126, s * 178), 5.56, 4.92, .0, us=3, vs=3, mat=IR, tmat=BR)
        q.skin(b, C, (-122, 122), 5.06, 4.88, -.002, us=5, vs=2, mat=IR, tmat=BR, sides="B")
        q.rows(b, [[(-.105, -.310, 5.52), (0, -.330, 5.56), (.105, -.310, 5.52)], [(-.165, -.385, 5.29), (0, -.400, 5.29), (.165, -.385, 5.29)], [(-.045, -.315, 5.02), (0, -.325, 4.97), (.045, -.315, 5.02)]], mat=IR, tmat=BR)
        K = body_surf([(5.56, 5.56, .245, .210, .230, 0, .03), (5.82, 5.82, .235, .205, .225, 0, .03)], n=2.0)
        q.skin(b, K, (-180, 180), 5.76, 5.58, lambda u, v: .03 * v, us=7, vs=2, mat=IR, tmat=BR, sides="TB")
        seat_board(q, b, "torso", ((.19, .11), (.02, .165), (-.19, .11)))
    with b.bone("spine_lower"):
        W = body_surf([(4.90, 4.90, .205, .185, .170), (4.66, 4.66, .190, .170, .155), (4.40, 4.40, .225, .200, .190)], n=2.0)
        bands(q, b, W, (-176, 176), (4.90, 4.72, 4.56, 4.42), us=6)
    with b.bone("pelvis"):
        P = body_surf([(4.50, 4.50, .235, .205, .20), (4.28, 4.28, .300, .260, .26), (4.00, 4.00, .300, .285, .30), (3.72, 3.72, .18, .20, .22), (3.55, 3.55, .05, .08, .08)], n=2.0)
        bands(q, b, P, (-66, 66), (4.50, 4.28, 4.06, 3.86), .012, us=5, mats=(IV, IR))
        bands(q, b, P, (116, 244), (4.50, 4.28, 4.06), .012, us=5, mats=(IV, IR))
        q.blade(b, [(0, -.285, 3.90), (0, -.300, 3.66), (0, -.265, 3.40)], [.11, .07, .003], [.11, .07, .003], (1, 0, 0), .030, mat=IV, n=2)


def c_shoulder(q, b, left):
    """Round banded cap and the two stiff wing blades of a drone, folded into an X behind the back."""
    x, y = q.x, q.y
    b.cyl((.40, y, 5.52), (.50, y, 5.62), .055, segs=8, mat=GN, bevel=0)
    D = body_surf([(0, 5.72, .03, .03, .03, x, y), (.2, 5.69, .15, .16, .16, x + .01, y), (.5, 5.57, .250, .250, .25, x + .02, y), (1, 5.33, .300, .290, .29, x + .03, y), (1.5, 5.04, .265, .26, .26, x + .03, y)], n=2.0)
    lam = ((.04, .66), (.56, 1.10)) if left else ((.04, .66), (.56, 1.10), (1.00, 1.48))
    for i, (s0, s1) in enumerate(lam):
        m = (IV, IR)[i % 2]
        q.skin(b, D, (-50, 230), s0, s1, lambda u, v: .020 * v, us=6, vs=2, sides="BLR", mat=m, tmat=G if m == IV else BR)
    for line, k in (([(.70, .38, 5.78), (1.06, .52, 6.10), (1.48, .66, 6.48), (1.84, .78, 6.82)], 1.0), ([(.72, .40, 5.72), (1.18, .56, 5.74), (1.66, .70, 5.66), (2.02, .80, 5.50)], .92)):
        q.blade(b, line, [.035, .07 * k, .115 * k, .045], [.035, .075 * k, .135 * k, .050], (.3, -.2, 1), .018, mat=GN, edge=G, n=2, e=.022)
        b.tube([V(p) + V((0, -.022, 0)) for p in line], [.022, .018, .013, .006], segs=4, mat=BR)
    seat_board(q, b, "l_shoulder", ((.19, .12), (.0, .19), (-.19, .12)), IV)


def c_arm(q, b, left):
    x, y = q.x, q.y
    with b.bone("upper_arm.L"):
        U = body_surf([(5.20, 5.20, .118, .12, .125, x, y), (4.94, 4.94, .126, .13, .135, x, y), (4.66, 4.66, .104, .11, .115, x, y)], n=2.0)
        bands(q, b, U, (-60, 240), (5.16, 4.92, 4.68), mats=(IR, IV), us=5)
        if left:
            q.arm_shield(b, w=.29, h=.34, mat=IR, tmat=BR)
    with b.bone("forearm.L"):
        # sting at the elbow
        q.blade(b, [(x, y + .06, 4.56), (x + .01, y + .24, 4.60), (x + .02, y + .46, 4.74)], [.085, .055, .003], [.085, .055, .003], (1, 0, 0), .060, mat=IV, n=2)
        F = q.F
        if left:
            q.skin(b, F, (-40, 220), 4.58, 4.41, .012, us=6, vs=2, mat=IR, tmat=BR)
            bands(q, b, F, (-40, 220), (4.05, 3.93, 3.80), .004, .02, us=6)
        else:
            q.skin(b, F, (0, 190), [(0, 4.52), (.5, 4.60), (1, 4.52)], [(0, 4.06), (.5, 3.98), (1, 4.06)], .012, us=5, vs=3)
            q.skin(b, F, (198, 352), 4.50, 4.06, .0, us=3, vs=2, mat=IR, tmat=BR)
            bands(q, b, F, (-60, 240), (4.06, 3.94, 3.80), .004, .024, us=5, mats=(IR, IV))


def c_leg(q, b, left):
    hx, hy = q.hx, q.hy
    with b.bone("thigh.L"):
        Q = body_surf([(3.94, 3.94, .185, .19, .19, hx, hy), (3.60, 3.60, .205, .215, .215, hx, hy), (3.15, 3.15, .165, .175, .175, hx, hy), (2.72, 2.72, .128, .135, .135, hx, hy)], n=2.0)
        bands(q, b, Q, (-150, 150), (3.92, 3.56, 3.18, 2.82), us=5)
        # wing case as hip plate
        q.blade(b, [(hx + .16, hy - .01, 4.24), (hx + .285, hy + .01, 3.92), (hx + .315, hy + .03, 3.56), (hx + .285, hy + .05, 3.26)], [.07, .17, .15, .02], [.07, .19, .17, .02], (0, -1, 0), .035, mat=IV, n=2)
    with b.bone("shin.L"):
        K = body_surf([(2.70, 2.70, .140, .155, .12, hx, hy), (2.50, 2.50, .175, .190, .14, hx, hy), (2.28, 2.28, .160, .175, .15, hx, hy)], n=2.0)
        q.skin(b, K, (-90, 90), 2.68, 2.32, .010, us=5, vs=3, mat=IR, tmat=BR)
        q.blade(b, [(hx, hy - .16, 2.44), (hx, hy - .27, 2.62), (hx, hy - .30, 2.92)], [.085, .060, .003], [.085, .060, .003], (1, 0, 0), .040, mat=IV, n=2)
        N = body_surf([(2.30, 2.30, .160, .168, .180, hx, hy), (1.90, 1.90, .168, .172, .195, hx, hy), (1.40, 1.40, .118, .128, .135, hx, hy), (1.00, 1.00, .100, .112, .110, hx, hy), (.74, .74, .125, .145, .135, hx, hy)], n=2.0)
        q.skin(b, N, (-112, 128), [(0, 2.28), (.5, 2.34), (1, 2.28)], [(0, 1.32), (.46, 1.16), (1, 1.32)], .004, us=6, vs=3)
        q.skin(b, N, (136, 240), 2.26, 1.30, -.004, us=3, vs=2, mat=IR, tmat=BR)
        bands(q, b, N, (-160, 160), (1.30, 1.00, .70), .002, .018, us=6, mats=(IR, IV))
        for z, l in ((1.94, .22), (1.60, .17)):       # barbs of the hind leg
            q.blade(b, [(hx, hy + .15, z), (hx, hy + .15 + l * .55, z + .03), (hx, hy + .15 + l, z + .12)], [.045, .03, .002], [.045, .03, .002], (0, 0, 1), .022, mat=IV, edge=IV, n=1)


def c_foot(q, b, left):
    q.shoe(b, [(.10, .108, .72, .50), (-.04, .130, .70, .28), (-.20, .142, .48, .12), (-.36, .140, .28, .03), (-.46, .120, .20, .0)], toe=3, sole=.03, bands=(-.16,), rim=BR)
    with b.bone("toe.L"):
        for s in (-1, 1):
            q.blade(b, [(s * .055, -.42, .10), (s * .085, -.58, .11), (s * .075, -.76, .015)], [.055, .045, .002], [.055, .045, .002], (1, 0, 0), .050, mat=IV, n=2)
    heel(q, b, IR)


DESIGNS = {"A": dict(helm=a_helm, torso=a_torso, shoulder=a_shoulder, arm=a_arm, leg=a_leg, foot=a_foot),
           "B": dict(helm=b_helm, torso=b_torso, shoulder=b_shoulder, arm=b_arm, leg=b_leg, foot=b_foot),
           "C": dict(helm=c_helm, torso=c_torso, shoulder=c_shoulder, arm=c_arm, leg=c_leg, foot=c_foot)}
