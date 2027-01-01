"""Klinge, the 5 m duellist: default parts, cape, sword and scabbard.

Reference: art/mechs/mech-comparison-chart.png. Every function fills a Build with one slot.
Right-hand parts are mirrored from the left where the design is symmetric.
"""
import math

from mathutils import Vector as V

from aegis import emblems as E
from aegis import hull as HL
from aegis.geo import (MIRROR, R, S, T, Build, aim, bezier, body_surf, lerp, linspace, net, pl,
                       smooth_fn, wrap)
from aegis.hull import pad, pad_frame, mirror_mount
from aegis.mech import (ball_joint, cape_mesh, feather, hand, nozzle, pipe, sabaton, tank)
from aegis.rig import KLINGE as SP, connector

G, IV, DK = "gold", "ivory", "dark"


# ---------------------------------------------------------------- mount surfaces / points
def shoulder_surf(x, y):
    return body_surf([(0, 4.075, .020, .020, .020, x + .01, y), (.06, 4.060, .120, .150, .150, x + .01, y), (.2, 4.005, .215, .245, .240, x + .01, y),
                      (.45, 3.890, .290, .310, .305, x + .01, y), (.75, 3.740, .330, .335, .330, x + .01, y), (1, 3.600, .345, .340, .335, x + .01, y),
                      (1.3, 3.430, .325, .325, .320, x + .01, y), (1.6, 3.270, .290, .300, .295, x + .01, y)], n=2.35)


def upper_surf(x, y):
    return body_surf([(3.56, 3.56, .118, .125, .130, x, y), (3.38, 3.38, .136, .142, .146, x, y), (3.20, 3.20, .118, .122, .130, x, y)], n=2.7)


def shin_surf(hx, hy):
    return body_surf([(1.40, 1.40, .150, .165, .195, hx, hy), (1.20, 1.20, .160, .172, .215, hx, hy), (.95, .95, .145, .158, .190, hx, hy),
                      (.70, .70, .128, .140, .150, hx, hy), (.50, .50, .142, .156, .155, hx, hy)], n=2.9)


def arm_shield_surf(x, y):
    """Plate that hangs outside the left upper arm, just below the pauldron (carries the trophy)."""
    return body_surf([(3.45, 3.45, .322, .322, .322, x, y), (3.00, 3.00, .306, .306, .306, x, y)], n=2.0)


# mounting patch parameters (shared between the builders and mounts())
PAD_TORSO = ((-38, 38), 3.275, 3.015, .014)
PAD_SHOULDER = ((3, 53), .40, .83, .014)      # s values on the pauldron surface
PAD_UPPER = ((65, 115), 3.345, 3.085, 0)      # on the arm shield
PAD_RFOREARM = ((46, 138), 2.925, 2.665, .018)
PAD_LLEG = ((48, 129), 1.235, .965, .016)      # left calf
PAD_RLEG = ((48, 129), 1.075, .805, .016)      # right shin


def hit(b, surf, a, s, rx, ry, rot, late=None):
    """Large tear at (angle, height) on a body surface; rot 0 = lying, 90 = upright."""
    p = surf(a, s)
    b.wound(aim(p, surf(a, s, .05), up=(0, 0, 1)), rx, ry, rot=rot, late=late)


def _shoulder_xf():
    x, y, z = SP.shoulder
    return T(x, y, z) @ R("Y", -7) @ T(-x, -y, -z)


def mounts():
    """The six trophy mounting points: {slot: (point, outward normal, up)} on the model surface."""
    x, y, _ = SP.shoulder
    hx, hy, _ = SP.hip
    A, L = SP.arm_matrix(), SP.leg_matrix()
    out = {}
    a, top, bot, off = PAD_TORSO
    out["torso"] = pad_frame(wrap(waist_surf(), a, top, bot, off))
    a, top, bot, off = PAD_SHOULDER
    Sx = _shoulder_xf()
    out["l_shoulder"] = pad_frame(lambda u, v: Sx @ wrap(shoulder_surf(x, y), a, top, bot, off)(u, v))
    a, top, bot, off = PAD_UPPER
    out["l_arm"] = pad_frame(lambda u, v: A @ wrap(arm_shield_surf(x, y), a, top, bot, off)(u, v))
    a, top, bot, off = PAD_RFOREARM
    out["r_arm"] = mirror_mount(pad_frame(lambda u, v: A @ wrap(forearm_surf(x, y), a, top, bot, off)(u, v)))
    a, top, bot, off = PAD_LLEG
    out["l_leg"] = pad_frame(lambda u, v: L @ wrap(shin_surf(hx, hy), a, top, bot, off)(u, v))
    a, top, bot, off = PAD_RLEG
    out["r_leg"] = mirror_mount(pad_frame(lambda u, v: L @ wrap(shin_surf(hx, hy), a, top, bot, off)(u, v)))
    return out


def both(fn):
    """Run fn(side, suffix) for the character's left and mirrored for the right."""
    return fn


# ------------------------------------------------------------------ helm
def head_surf():
    return body_surf([
        (4.02, 4.02, .105, .190, .110, 0, -.01), (4.10, 4.10, .160, .228, .170, 0, -.01),
        (4.20, 4.20, .196, .246, .215, 0, -.01), (4.30, 4.30, .212, .246, .240, 0, -.01),
        (4.40, 4.40, .203, .222, .240, 0, -.01), (4.48, 4.48, .158, .165, .195, 0, -.005),
        (4.525, 4.525, .092, .090, .115, 0, 0), (4.545, 4.545, .012, .012, .012, 0, .01)], n=2.3)


def helm(b):
    H = head_surf()
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        b.lathe([(.143, 3.935), (.118, 3.965), (.112, 4.12)], segs=20, mat=DK, caps=(False, False))
        for i in range(4):
            z = 3.975 + i * .033
            with b.at(T(0, .018, 0)):
                b.lathe([(.116, z), (.134, z + .007), (.134, z + .017), (.116, z + .024)], segs=20,
                        mat="rubber", caps=(False, False))
        for s in (-1, 1):
            b.hose([(s * .125, -.03, 3.95), (s * .145, -.055, 4.02), (s * .115, -.10, 4.10)], .016,
                   segs=6, mat="brass", n=4)
            b.piston((s * .09, .135, 3.94), (s * .10, .12, 4.13), r=.017, segs=8)
    with b.bone("head"):
        # inner head and the mechanisms under the brow and cheek plates (seen through tears)
        with b.hidden():
            rows = [[H(a, s, -.030) for a in range(0, 360, 20)] for s in (4.05, 4.12, 4.22, 4.32, 4.42, 4.50)]
            b.loft(rows, mat=DK)
        with b.expose(.1):
            HL.rib(b, H, 4.14, 60, 300, -.036, w=.042, h=.011, n=8, mat="gun")
            HL.rib(b, H, 4.30, 70, 290, -.034, w=.036, h=.009, n=8, mat="gun")
            HL.cable(b, H, [(124, 4.02), (134, 4.10), (128, 4.20)], .010, -.012)
            HL.cable(b, H, [(236, 4.02), (226, 4.10), (232, 4.20)], .010, -.012)
            HL.pipe(b, H, [(168, 4.03), (174, 4.13), (168, 4.25)], .009, -.010, mat="brass")
            HL.cable(b, H, [(200, 4.06), (210, 4.18), (200, 4.30)], .008, -.008, mat="rubber")
        hit(b, H, -58, 4.40, .135, .070, 24)
        hit(b, H, 128, 4.33, .125, .075, -40)
        # skull shell
        b.plate(wrap(H, (58, 302), 4.535, [(0, 4.30), (.10, 4.28), (.16, 4.17), (.5, 4.09), (.84, 4.17), (.90, 4.28), (1, 4.30)]),
                us=[0, .10, .16, .28, .40, .5, .60, .72, .84, .90, 1], vs=[0, .18, .4, .65, 1],
                t=.022, trim=.016, sides="B", bevel=.003, rise=.005,
                rivets=[(.20, .86), (.80, .86), (.38, .90), (.62, .90)], rivet_r=.008)
        # brow visor, drawn down to the nose ridge
        def brow_off(u, v):
            return .014 + .020 * max(0, 1 - abs(u - .5) * 3.2) + .012 * v
        b.plate(wrap(H, (-84, 84), [(0, 4.47), (.5, 4.525), (1, 4.47)],
                     [(0, 4.305), (.16, 4.292), (.40, 4.300), (.5, 4.235), (.60, 4.300), (.84, 4.292), (1, 4.305)],
                     brow_off),
                us=[0, .16, .28, .40, .5, .60, .72, .84, 1], vs=[0, .35, .7, 1], t=.024, trim=.014,
                bevel=.003, rise=.005, sides="LRB", smooth=32,
                rivets=[(.09, .55), (.91, .55), (.22, .78), (.78, .78)], rivet_r=.008)
        # centre comb
        comb = [(0, -.262, 4.315), (0, -.258, 4.40), (0, -.205, 4.485), (0, -.10, 4.545),
                (0, .05, 4.566), (0, .16, 4.53)]
        line = bezier(comb, 4)
        b.loft([[p + V((-.016, 0, 0)), p + V((0, -.014 if i < 10 else 0, .018)), p + V((.016, 0, 0)),
                 p + V((0, .01, -.02))] for i, p in enumerate(line)], mat=G, smooth=20)
        # eyes
        for s in (-1, 1):
            P = wrap(H, (s * 9, s * 52), [(0, 4.262), (1, 4.290)], [(0, 4.240), (.3, 4.236), (1, 4.262)], -.004)
            b.plate(P, us=5, vs=2, t=.01, mat="glow", bevel=0, back=False, flip=s < 0)
        with b.hidden():
            b.plate(wrap(H, (-70, 70), 4.31, 4.21, -.016), us=9, vs=2, t=.008, mat="rubber", bevel=0,
                    back=False)
        # face guard with beak ridge
        def face_off(u, v):
            k = max(0, 1 - abs(u - .5) * 3.0)
            return .010 + .040 * k * (1 - .35 * v) + .006 * math.sin(math.pi * v)
        b.plate(wrap(H, (-60, 60), [(0, 4.262), (.20, 4.240), (.40, 4.224), (.5, 4.196), (.60, 4.224), (.80, 4.240), (1, 4.262)],
                     [(0, 4.150), (.22, 4.070), (.40, 4.030), (.5, 4.000), (.60, 4.030), (.78, 4.070), (1, 4.150)], face_off),
                us=[0, .20, .32, .40, .5, .60, .68, .80, 1], vs=[0, .3, .65, 1], t=.020, trim=.012,
                bevel=.003, rise=.004, sides="TB", smooth=28)
        for s in (-1, 1):
            for i in range(3):
                a = s * (26 + i * 8)
                p, q = H(a, 4.155 - .006 * i, .030 - .006 * i), H(a, 4.095 - .002 * i, .026 - .006 * i)
                with b.at(aim(p, q, up=p - V((0, 0, p.z)))):
                    b.box((.010, .012, (q - p).length), mat="rubber", bevel=.002, center=False)
        # cheek guards
        for s in (-1, 1):
            P = wrap(H, ((s * 50, s * 40), (s * 118, s * 96)), [(0, 4.285), (.5, 4.300), (1, 4.285)],
                     [(0, 4.085), (.35, 4.050), (1, 4.140)], .034)
            b.plate(P, us=[0, .35, .7, 1], vs=[0, .5, 1], t=.018, trim=.013, bevel=.003, rise=.005,
                    flip=s < 0, rivets=[(.80, .34), (.30, .72)], rivet_r=.008)
            b.hub(T(s * .238, .035, 4.265) @ R("Y", 90), .050, .05, mat="gun", bolts=5, segs=16)
        # crest socket and plumes
        with b.at(T(0, -.085, 4.545) @ R("X", 20)):
            b.box((.058, .15, .052), mat=G, bevel=.008, taper=(.62, .74))
            b.lathe([(.030, .01), (.034, .03), (.034, .052), (.026, .062)], segs=10, mat="brass")
        root = V((0, -.10, 4.575))
        plumes = [
            (0.0, [(0, -.085, 4.70), (0, -.01, 4.86), (0, .155, 4.998)], .060, (0, 1, 0)),
            (.018, [(.024, -.03, 4.68), (.055, .09, 4.80), (.100, .28, 4.900)], .056, (.55, .8, 0)),
            (-.018, [(-.024, -.03, 4.68), (-.055, .09, 4.80), (-.100, .28, 4.900)], .056, (-.55, .8, 0)),
            (.030, [(.040, .00, 4.645), (.090, .14, 4.705), (.160, .36, 4.740)], .050, (.9, .5, 0)),
            (-.030, [(-.040, .00, 4.645), (-.090, .14, 4.705), (-.160, .36, 4.740)], .050, (-.9, .5, 0))]
        for x, pts, w, sd in plumes:
            feather(b, [root + V((x * .5, 0, 0))] + pts, w, thick=.012, notches=6, n=6, side=sd)


# ------------------------------------------------------------------ torso
def chest_surf():
    return body_surf([
        (3.24, 3.24, .235, .200, .190), (3.34, 3.34, .320, .262, .235), (3.48, 3.48, .402, .330, .280),
        (3.62, 3.62, .436, .352, .300), (3.74, 3.74, .424, .318, .300), (3.84, 3.84, .350, .240, .265),
        (3.92, 3.92, .235, .170, .205)], n=2.9)


def waist_surf():
    return body_surf([
        (2.90, 2.90, .235, .190, .180), (3.00, 3.00, .215, .178, .165), (3.12, 3.12, .208, .176, .160),
        (3.24, 3.24, .235, .195, .180), (3.34, 3.34, .280, .225, .205)], n=2.5)


def hip_surf():
    return body_surf([
        (2.44, 2.44, .060, .090, .090), (2.58, 2.58, .130, .165, .165), (2.72, 2.72, .215, .200, .200),
        (2.86, 2.86, .262, .215, .205), (3.00, 3.00, .262, .215, .200), (3.06, 3.06, .250, .205, .190)], n=2.7)


def crystal_mount(b, c, w, h, d=.07, k=1.0):
    """Diamond Aether crystal in its gold frame, c = centre of the frame, facing -Y."""
    with b.at(T(*c) @ R("X", 90)):
        b.gem(w, h, d, frame=G, fw=.050 * k, fd=.050 * k)
        for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            b.rivet(T(sx * (w / 2 + .030 * k), sy * (h / 2 + .042 * k), .034 * k), .010 * k, "brass")


def torso(b):
    C, W_, Hp = chest_surf(), waist_surf(), hip_surf()
    # ---- chest
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        with b.hidden():
            b.loft([[C(a, s, -.045) if not (-40 < ((a + 180) % 360 - 180) < 40 and s > 3.3)
                     else C(a, s, -.15) for a in range(0, 360, 15)]
                    for s in (3.26, 3.36, 3.48, 3.62, 3.76, 3.86, 3.91)], mat=DK)
            # cockpit pad behind the hatch
            b.plate(wrap(C, (-34, 34), 3.82, 3.38, -.135), us=5, vs=[0, .33, .36, .66, .69, 1], t=.02,
                    mat="leather", bevel=.004, back=False)
        hit(b, C, -44, 3.60, .200, .120, 28)
        hit(b, C, 58, 3.47, .155, .085, -35)
        hit(b, C, 152, 3.63, .160, .100, 50)
        # inner hull under the chest plates: ribs, pipes and cables seen through torn armour
        with b.expose(.1):
            for z_, a_ in ((3.38, 64), (3.53, 72), (3.68, 68), (3.82, 60)):
                HL.rib(b, C, z_, -a_, a_, -.036, w=.046, h=.015, n=8, mat="gun")
            for s in (-1, 1):
                HL.pipe(b, C, [(s * 29, 3.34), (s * 32, 3.56), (s * 27, 3.78)], .012, -.038, mat="brass")
                HL.cable(b, C, [(s * 56, 3.34), (s * 63, 3.52), (s * 54, 3.76)], .011, -.036)
                HL.pipe(b, C, [(s * 100, 3.36), (s * 104, 3.48), (s * 102, 3.62)], .016, -.030, mat="gun")
            HL.rib(b, C, 3.48, 132, 228, -.038, w=.048, h=.013, n=8, mat="gun")
            HL.rib(b, C, 3.68, 138, 222, -.038, w=.048, h=.013, n=8, mat="gun")
            HL.cable(b, C, [(164, 3.34), (172, 3.50), (166, 3.74)], .010, -.036)
            HL.cable(b, C, [(196, 3.34), (188, 3.50), (194, 3.74)], .010, -.036)
        # shoulder yoke
        for s in (-1, 1):
            b.cyl((s * .22, .02, 3.72), (s * .50, .02, 3.72), .105, segs=18, mat=DK)
            b.cyl((s * .36, .02, 3.72), (s * .41, .02, 3.72), .128, segs=18, mat="gun", bevel=.008)
            b.piston((s * .20, -.16, 3.58), (s * .45, -.10, 3.67), r=.026)
            b.piston((s * .20, .20, 3.58), (s * .45, .12, 3.67), r=.026)
            # pauldron bracket
            b.cyl((s * .44, .02, 3.80), (s * .44, .02, 3.875), .070, segs=14, mat="gun", bevel=.006)
        # throat ring
        with b.at(T(0, .02, 0)):
            b.lathe([(.245, 3.84), (.215, 3.88), (.196, 3.915)], segs=24, mat="gun", caps=(False, False))

        def left(s):
            f = s < 0
            # pectoral plate
            b.plate(wrap(C, (s * 17, s * 80), [(0, 3.800), (.45, 3.845), (1, 3.760)],
                         [(0, 3.420), (.30, 3.395), (.62, 3.470), (1, 3.560)],
                         lambda u, v: .006 + .034 * math.sin(math.pi * min(1, v * 1.1)) * math.sin(math.pi * u) ** .6),
                    us=[0, .15, .30, .46, .62, .8, 1], vs=[0, .22, .5, .78, 1], t=.030, trim=.022, bevel=.004,
                    flip=f, rivets=[(.16, .18), (.84, .24), (.26, .84), (.86, .78)], rivet_r=.011)
            # lower rib plate
            b.plate(wrap(C, (s * 24, s * 92), [(0, 3.415), (.34, 3.392), (.66, 3.462), (1, 3.545)],
                         [(0, 3.330), (.40, 3.285), (.70, 3.330), (1, 3.420)], -.004),
                    us=[0, .34, .66, 1], vs=[0, .5, 1], t=.026, trim=.018, bevel=.004, flip=f,
                    rivets=[(.15, .5), (.85, .5)], rivet_r=.010)
            # flank plate
            b.plate(wrap(C, (s * 92, s * 128), [(0, 3.60), (1, 3.66)], [(0, 3.44), (.5, 3.39), (1, 3.42)], -.004),
                    us=4, vs=3, t=.024, trim=.018, bevel=.004, flip=f)
            # trapezius plate between collar and shoulder
            P = net([[(s * .205, .10, 3.925), (s * .225, -.02, 3.925), (s * .19, -.125, 3.905)],
                     [(s * .315, .125, 3.895), (s * .335, -.01, 3.900), (s * .300, -.165, 3.870)],
                     [(s * .405, .125, 3.845), (s * .425, -.01, 3.850), (s * .395, -.165, 3.820)]])
            b.plate(P, us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, bevel=.004, flip=not f)
            # collar
            K = body_surf([(3.86, 3.86, .262, .225, .235, 0, .02), (4.05, 4.05, .238, .215, .225, 0, .02)], n=2.4)
            b.plate(wrap(K, (s * 32, s * 172), [(0, 3.965), (.22, 4.005), (.55, 4.062), (1, 4.045)], 3.87),
                    us=[0, .22, .4, .55, .78, 1], vs=3, t=.024, trim=.018, bevel=.004, sides="TLR", flip=f,
                    rivets=[(.10, .62), (.48, .62), (.88, .62)], rivet_r=.010)
            # back plates
            b.plate(wrap(C, (s * 130, s * 177), [(0, 3.79), (1, 3.865)], [(0, 3.50), (.55, 3.44), (1, 3.40)], .004),
                    us=[0, .28, .55, .8, 1], vs=[0, .33, .66, 1], t=.030, trim=.022, bevel=.004, flip=f,
                    rivets=[(.16, .2), (.84, .2), (.84, .8)], rivet_r=.011)
        for s in (1, -1):
            left(s)
        # gorget
        K = body_surf([(3.80, 3.80, .28, .275, .2), (3.90, 3.90, .25, .232, .2), (4.00, 4.00, .235, .205, .2)], n=2.3)
        b.plate(wrap(K, (-37, 37), [(0, 3.955), (.5, 3.925), (1, 3.955)], [(0, 3.865), (.5, 3.795), (1, 3.865)], .012),
                us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.024, trim=.018, bevel=.004, smooth=25)
        # spine ridge, cape yoke and the two main thrusters; no tanks or pipe bundles on the back
        spine = net([[(.060, .262, 3.88), (0, .300, 3.89), (-.060, .262, 3.88)],
                     [(.085, .318, 3.70), (0, .362, 3.70), (-.085, .318, 3.70)],
                     [(.060, .300, 3.48), (0, .345, 3.47), (-.060, .300, 3.48)],
                     [(.030, .262, 3.33), (0, .290, 3.28), (-.030, .262, 3.33)]])
        b.plate(spine, us=[0, .5, 1], vs=[0, .17, .3333, .5, .6667, .85, 1], t=.030, trim=.018, bevel=.004, smooth=20,
                rivets=[(.5, .12)], rivet_r=.011)
        yoke = net([[(.250, .262, 3.865), (.12, .318, 3.872), (0, .338, 3.875), (-.12, .318, 3.872), (-.250, .262, 3.865)],
                    [(.240, .285, 3.795), (.12, .342, 3.790), (0, .362, 3.775), (-.12, .342, 3.790), (-.240, .285, 3.795)]])
        b.plate(yoke, us=[0, .25, .5, .75, 1], vs=2, t=.026, mat=G, tmat=G, bevel=.005, smooth=20,
                rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_r=.012, rivet_mat="brass")
        for s in (-1, 1):
            p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
            p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
            nozzle(b, aim(p - d * .13, p), .112, .235)
            with b.at(aim(p - d * .32, p)):
                b.lathe([(.060, -.03), (.104, .02), (.110, .05), (.110, .12), (.086, .15)], segs=18, mat=IV,
                        mats=[G, G, IV, G], bevel=.004)
            # housing that grows out of the back plate
            H = net([[(s * .19, .270, 3.72), (s * .29, .285, 3.74), (s * .39, .200, 3.71)],
                     [(s * .20, .350, 3.61), (s * .31, .385, 3.63), (s * .41, .290, 3.60)],
                     [(s * .235, .405, 3.525), (s * .33, .430, 3.515), (s * .415, .350, 3.515)]])
            b.plate(H, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.016, bevel=.004, flip=s > 0, smooth=24)
        # cape clasp on the left collarbone
        with b.at(aim((.300, -.285, 3.805), (.330, -.45, 3.90))):
            b.lathe([(.070, -.03), (.078, 0), (.078, .012), (.066, .022), (.058, .012), (.030, .012), (.022, .030), (0, .034)],
                    segs=20, mat=G)
            for o in E.star4(.085):
                with b.at(T(0, 0, .012)):
                    b.prism(o, .008, mat="brass", bevel=.0015, back=False)
    # ---- hatch
    with b.bone("hatch"):
        b.plate(wrap(C, (-25, 25), [(0, 3.800), (.5, 3.775), (1, 3.800)], [(0, 3.470), (.25, 3.385), (.5, 3.290), (.75, 3.385), (1, 3.470)],
                     lambda u, v: .034 + .030 * max(0, 1 - abs(u - .5) * 2)),
                us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.034, trim=.020, bevel=.004, smooth=24,
                rivets=[(.10, .12), (.90, .12), (.22, .80), (.78, .80)], rivet_r=.011)
        crystal_mount(b, (0, -.425, 3.615), .150, .285)
        for s in (-1, 1):
            b.cyl((s * .06, -.275, 3.845), (s * .15, -.265, 3.845), .022, segs=10, mat=G)
    # ---- abdomen
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, s, -.022) for a in range(0, 360, 18)] for s in (2.93, 3.02, 3.12, 3.24, 3.34)], mat="rubber")
        # free mounting patch on the belly below the crystal diamond
        a, top, bot, off = PAD_TORSO
        b.plate(wrap(W_, (-54, 54), [(0, 3.235), (.16, 3.265), (.5, 3.275), (.84, 3.265), (1, 3.235)], [(0, 3.045), (.5, 3.00), (1, 3.045)], .004),
                us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .5, 1], t=.022, trim=.016, bevel=.004, smooth=26)
        pad(b, wrap(W_, a, top, bot, off), t=.016, trim=.018, smooth=26, back=False)
        for s in (-1, 1):
            rows = [(3.325, 3.235), (3.228, 3.135), (3.128, 3.035)]
            for i, (z0, z1) in enumerate(rows):
                b.plate(wrap(W_, (s * 51, s * 100), [(0, z0), (1, z0 + .035)], [(0, z1), (1, z1 + .035)], .002),
                        us=[0, .5, 1], vs=[0, .5, 1], t=.022, mat=DK, bevel=.007, flip=s < 0)
            b.piston((s * .195, -.120, 3.00), (s * .262, -.125, 3.32), r=.022)
            b.hose([(s * .16, .15, 2.99), (s * .215, .17, 3.13), (s * .19, .19, 3.32)], .022, segs=7, mat="rubber", ribs=.034)
        for i in range(4):
            with b.at(T(0, .168 + .012 * abs(i - 1.2), 3.005 + i * .088)):
                b.box((.10, .07, .066), mat="gun", bevel=.010, taper=(.8, .7))
    # ---- hips
    with b.bone("pelvis"):
        connector_sides(b)
        with b.hidden():
            b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (2.46, 2.58, 2.72, 2.86, 3.0, 3.04)], mat=DK)
        # belt
        with b.expose(.1):
            HL.rib(b, Hp, 2.78, 34, 146, -.018, w=.034, h=.008, n=6, mat="rubber")
            HL.rib(b, Hp, 2.78, 214, 326, -.018, w=.034, h=.008, n=6, mat="rubber")
        for s in (-1, 1):
            for a0, a1 in ((27, 66), (69, 112), (115, 172)):
                b.plate(wrap(Hp, (s * a0, s * a1), 3.045, [(0, 2.915), (.5, 2.900), (1, 2.915)], .022), us=[0, .5, 1], vs=[0, .5, 1],
                        t=.030, trim=.018, sides="TB", bevel=.004, flip=s < 0, rivets=[(.16, .5), (.84, .5)], rivet_r=.012)
            # groin plates
            b.plate(wrap(Hp, (s * 30, s * 62), 2.89, [(0, 2.66), (1, 2.76)], .010), us=3, vs=3, t=.024, trim=.018, bevel=.004, flip=s < 0)
            p, d = V(SP.thrusters["thruster_hip_L"][0]), V(SP.thrusters["thruster_hip_L"][1]).normalized()
            p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
            nozzle(b, aim(p - d * .07, p), .058, .13, segs=14)
            b.cyl((s * .22, .12, 2.90), p - d * .09, .036, segs=10, mat="gun")
        # buckle
        buckle = net([[(-.135, -.262, 3.065), (0, -.300, 3.050), (.135, -.262, 3.065)],
                      [(-.155, -.272, 2.930), (0, -.325, 2.930), (.155, -.272, 2.930)],
                      [(-.085, -.272, 2.800), (0, -.315, 2.690), (.085, -.272, 2.800)]])
        b.plate(buckle, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.030, trim=.020, bevel=.004, smooth=20,
                rivets=[(.14, .14), (.86, .14)], rivet_r=.011)
        # tabard plate with lily
        tab = net([[(-.120, -.255, 2.840), (0, -.285, 2.830), (.120, -.255, 2.840)],
                   [(-.155, -.290, 2.420), (0, -.325, 2.420), (.155, -.290, 2.420)],
                   [(-.190, -.315, 2.010), (0, -.350, 2.010), (.190, -.315, 2.010)],
                   [(-.095, -.318, 1.895), (0, -.345, 1.800), (.095, -.318, 1.895)]])
        b.plate(tab, us=[0, .25, .5, .75, 1], vs=[0, .18, .3333, .5, .6667, .85, 1], t=.024, trim=.024, bevel=.004, smooth=20)

        def proj(x, y):
            z = 2.175 + y
            hw = lerp(.155, .190, (2.42 - z) / .41)
            yy = lerp(-.325, -.350, (2.42 - z) / .41) + .035 * min(1, abs(x) / hw)
            n = V((.18 * (1 if x > 0 else -1 if x < 0 else 0), -1, -.06)).normalized()
            return V((x, yy, z)), n
        n0 = len(b.pieces)
        E.stamp(b, E.fleur_de_lis(), None, .34, .009, project=proj)
        E.stamp(b, E.star4(.05), None, 1.0, .008, project=lambda x, y: proj(x, y + .32))
        for p in b.pieces[n0:]:
            p["armour"] = True         # tears together with the tabard
        b.wound(aim((.115, -.318, 2.36), (.155, -.60, 2.36), up=(0, 0, 1)), .165, .090, rot=65, late=1)
        # rear skirt
        rear = net([[(.17, .225, 2.90), (0, .255, 2.90), (-.17, .225, 2.90)],
                    [(.215, .285, 2.56), (0, .325, 2.56), (-.215, .285, 2.56)],
                    [(.15, .315, 2.28), (0, .350, 2.18), (-.15, .315, 2.28)]])
        b.plate(rear, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.024, trim=.022, bevel=.004, smooth=20,
                rivets=[(.12, .12), (.88, .12)], rivet_r=.011)


def connector_sides(b):
    connector(b, SP, "hip", "torso")
    with b.mirrored():
        connector(b, SP, "hip", "torso")


def torso_arm_rings(b):
    with b.bone("spine_upper"):
        connector(b, SP, "arm", "torso")
        with b.mirrored():
            connector(b, SP, "arm", "torso")


# ------------------------------------------------------------------ shoulder (left)
def shoulder(b):
    x, y, z = SP.shoulder
    D = shoulder_surf(x, y)
    with b.bone("shoulder.L"), b.at(T(x, y, z), R("Y", -7), T(-x, -y, -z)):
        # bracket on the torso mount
        b.cyl((.44, y, 3.868), (.44, y, 3.93), .058, segs=14, mat="gun", bevel=.006)
        with b.at(T(.49, y, 3.925)):
            b.box((.20, .11, .045), mat=DK, bevel=.010)
        with b.hidden():
            b.plate(wrap(D, (-22, 202), .10, 1.0, -.080), us=9, vs=4, t=.012, mat="gun", bevel=0, back=True)
        with b.expose(.1):
            # frame ribs, two pipes and a cable between the shell and the plate
            for s_ in (.40, .60, .82):
                HL.rib(b, D, s_, 14, 172, -.074, w=.040, h=.036, n=8, mat="steel")
            HL.pipe(b, D, [(66, .30), (70, .55), (66, .92)], .013, -.040, mat="brass")
            HL.pipe(b, D, [(112, .30), (106, .55), (110, .92)], .011, -.042, mat="copper")
            HL.cable(b, D, [(44, .36), (86, .50), (98, .70), (140, .84)], .010, -.034, n=2)
        if b.matrix.determinant() > 0:
            hit(b, D, 84, .56, .215, .125, 32)
            hit(b, D, 150, 1.16, .150, .085, -15)
        else:
            hit(b, D, 88, .86, .235, .145, -24)
            hit(b, D, 22, 1.34, .130, .075, 20)
        # free mounting patch on the front of the shoulder plate
        a, top, bot, off = PAD_SHOULDER
        pad(b, wrap(D, a, top, bot, off), t=.020, trim=.018, smooth=28, back=False)
        # crown dome
        b.plate(wrap(D, ((-62, -24), (242, 204)), .09, [(0, .70), (.18, .88), (.36, .98), (.5, 1.06), (.64, .98), (.82, .88), (1, .70)]),
                us=[0, .09, .18, .27, .36, .5, .64, .73, .82, .91, 1], vs=[0, .2, .42, .68, 1], t=.030, trim=.026, bevel=.005,
                rivets=[(.10, .70), (.27, .82), (.42, .84), (.58, .84), (.73, .82), (.90, .70)], rivet_r=.013)
        # raised fan plate towards the neck
        N_ = body_surf([(0, 3.86, .30, .300, .300, x + .03, y), (1, 4.135, .275, .215, .215, x + .03, y)], n=2.2)
        b.plate(wrap(N_, (322, 218), [(0, .42), (.25, .80), (.5, 1.0), (.75, .80), (1, .42)], 0.02), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                vs=[0, .5, 1], t=.024, trim=.022, bevel=.004, sides="TLR", flip=True, rivets=[(.25, .55), (.75, .55)], rivet_r=.011)
        # centre ridge
        ridge = [D(90, s, .012) for s in (.12, .2, .32, .45, .6, .75, .9, 1.0)]
        b.loft([[p + V((0, -.030 * w, 0)), p + V((.016, 0, .012)), p + V((0, .030 * w, 0)), p + V((-.02, 0, -.01))]
                for p, w in zip(ridge, (.5, .8, 1, 1, 1, .9, .7, .15))], mat=G, smooth=20)
        b.pieces[-1]["armour"] = True
        # lames
        for i, (s0, s1, o) in enumerate(((.92, 1.30, -.030), (1.20, 1.58, -.048))):
            if i and b.matrix.determinant() > 0:
                continue               # left: one lame less, the trophy on the upper arm hangs below
            b.plate(wrap(D, (4 + 8 * i, 176 - 8 * i), s0, [(0, s1 - .14), (.25, s1 - .03), (.5, s1 + .05), (.75, s1 - .03), (1, s1 - .14)],
                         lambda u, v, o=o: o + .034 * v),
                    us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .4, .75, 1], t=.024, trim=.024, sides="BLR", bevel=.004,
                    rivets=[(.10, .62), (.37, .70), (.63, .70), (.90, .62)], rivet_r=.011)


# ------------------------------------------------------------------ arm (left)
def forearm_surf(x, y):
    return body_surf([(3.14, 3.14, .118, .130, .140, x, y), (3.02, 3.02, .140, .152, .162, x, y), (2.90, 2.90, .150, .162, .170, x, y),
                      (2.74, 2.74, .134, .142, .146, x, y), (2.60, 2.60, .112, .120, .120, x, y), (2.50, 2.50, .118, .126, .126, x, y)], n=2.9)


def arm(b, open_hand=0.0):
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    A = SP.arm_matrix()
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(A):
        with b.bone("upper_arm.L"):
            with b.expose(.1):
                b.cyl((x, y, z - .08), (x, y, ez + .05), .082, .070, segs=16, mat="gun")
            for zz in (3.52, 3.47, 3.42):
                with b.at(T(x, y, zz)):
                    b.lathe([(.080, -.016), (.094, -.008), (.094, .008), (.080, .016)], segs=16, mat="rubber", caps=(False, False))
            U = upper_surf(x, y)
            with b.expose(.1):
                HL.ring_lathe(b, x, y, 3.44, .088, .040, .010)
                HL.ring_lathe(b, x, y, 3.27, .080, .040, .010)
                for ang, m_, r_ in ((22, "brass", .011), (72, "rubber", .010)):
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    b.tube(bezier([(x + .094 * ca, y + .094 * sa, 3.52), (x + .100 * ca, y + .100 * sa, 3.34),
                                   (x + .094 * ca, y + .094 * sa, 3.16)], 2), r_, segs=6, mat=m_)
            b.plate(wrap(U, (18, 176), [(0, 3.50), (.5, 3.56), (1, 3.50)], [(0, 3.26), (.35, 3.22), (.6, 3.17), (1, 3.27)]),
                    us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.022, trim=.018, bevel=.004, rivets=[(.10, .5), (.90, .5)], rivet_r=.010)
            if not b.matrix.determinant() < 0:   # left arm: trophy seat on a shield outside the upper arm
                a, top, bot, off = PAD_UPPER
                pad(b, wrap(arm_shield_surf(x, y), a, top, bot, off), t=.026, trim=.018, smooth=26)
                with b.expose(0):
                    for s in (-1, 1):
                        b.cyl((x + .125, y + s * .050, 3.285), (x + .292, y + s * .070, 3.235), .020, segs=8, mat="gun", bevel=0)
                        b.cyl((x + .268, y + s * .067, 3.242), (x + .296, y + s * .070, 3.234), .032, segs=8, mat="brass", bevel=0)
                    with b.at(T(x + .140, y, 3.280)):
                        b.box((.034, .175, .085), mat="gun", bevel=.008)
            b.plate(wrap(U, (196, 340), [(0, 3.43), (1, 3.43)], [(0, 3.27), (.5, 3.24), (1, 3.27)], -.014), us=[0, .33, .66, 1], vs=3, t=.018,
                    mat="gun", bevel=.005)
            for s in (-1, 1):
                b.piston((x + s * .055, y - .105, 3.40), (x + s * .055, y - .100, ez + .03), r=.024)
            b.hose([(x - .05, y + .10, 3.40), (x - .09, y + .14, 3.22), (x - .04, y + .12, 3.02)], .018, segs=6, mat="rubber", ribs=.03)
            # fork
            for s in (-1, 1):
                with b.at(T(x + s * .088, y, ez + .055)):
                    b.box((.028, .110, .19), mat="gun", bevel=.008, taper=(1, .8))
        with b.bone("forearm.L"):
            b.hub(T(x, y, ez) @ R("Y", 90), .088, .245, mat=DK, bolts=6, segs=20)
            with b.expose(.1):
                b.cyl((x, y, ez), (x, y, wz + .03), .074, .058, segs=14, mat=DK)
            F = forearm_surf(x, y)
            with b.expose(.1):
                HL.ring_lathe(b, x, y, 2.94, .080, .040, .010)
                HL.ring_lathe(b, x, y, 2.74, .071, .040, .010)
                for ang, m_, r_ in ((24, "brass", .010), (70, "rubber", .010)):
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    b.tube(bezier([(x + .086 * ca, y + .086 * sa, 3.00), (x + .080 * ca, y + .080 * sa, 2.82),
                                   (x + .068 * ca, y + .068 * sa, 2.62)], 2), r_, segs=6, mat=m_)
            if b.matrix.determinant() < 0:      # right forearm: trophy mount
                a, top, bot, off = PAD_RFOREARM
                pad(b, wrap(F, a, top, bot, off), t=.020, trim=.018, smooth=28, back=False)
            # elbow cop, rises behind and outside the joint
            b.plate(wrap(F, (52, 214), [(0, 3.10), (.3, 3.20), (.55, 3.285), (.8, 3.20), (1, 3.10)], [(0, 2.99), (.55, 2.93), (1, 2.99)],
                         lambda u, v: .030 + .035 * (1 - v) * math.sin(math.pi * u)),
                    us=[0, .15, .3, .55, .8, .9, 1], vs=[0, .33, .66, 1], t=.024, trim=.020, bevel=.004, smooth=26,
                    rivets=[(.16, .72), (.55, .75), (.88, .72)], rivet_r=.011)
            # vambrace: outer shell and inner shell
            right = b.matrix.determinant() < 0
            b.plate(wrap(F, (6, 190), [(0, 3.005), (.3, 2.985), (.55, 2.955), (.8, 2.985), (1, 3.005)], [(0, 2.66), (.3, 2.635), (.5, 2.60), (.7, 2.635), (1, 2.66)], .010),
                    us=[0, .15, .3, .42, .55, .68, .8, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, bevel=.004,
                    rivets=[(.08, .2), (.08, .8), (.92, .2), (.92, .8), (.5, .84)], rivet_r=.011)
            b.plate(wrap(F, (196, 360), [(0, 2.985), (.5, 2.94), (1, 2.985)], [(0, 2.67), (.5, 2.65), (1, 2.67)], -.006),
                    us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1], t=.022, trim=.018, bevel=.004)
            # raised forearm blade (the right arm carries the trophy seat there)
            P = net([[F(70, 2.93, .030), F(92, 2.95, .050), F(114, 2.93, .030)], [F(66, 2.80, .030), F(92, 2.79, .056), F(118, 2.80, .030)],
                     [F(82, 2.67, .024), F(92, 2.62, .034), F(102, 2.67, .024)]])
            if not right:
                b.plate(P, us=[0, .5, 1], vs=[0, .5, 1], t=.020, trim=.014, bevel=.003, smooth=20, rise=.005)
            if right:
                hit(b, F, 4, 2.84, .165, .085, 62)
                hit(b, U, 60, 3.33, .130, .080, -30)
            else:
                hit(b, F, 48, 2.84, .175, .100, 40)
                hit(b, F, 150, 3.10, .110, .070, -20)
            # cuff
            b.plate(wrap(F, (-4, 352), 2.615, [(0, 2.52), (.27, 2.475), (.5, 2.52), (.77, 2.50), (1, 2.52)], lambda u, v: .004 + .022 * v), us=linspace(0, 1, 13), vs=3, t=.022,
                    trim=.018, sides="TB", bevel=.004, rivets=[(.02, .5), (.27, .5), (.52, .5), (.77, .5)], rivet_r=.010)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            hand(b, 1.22, grip=.034, open_=open_hand)


# ------------------------------------------------------------------ leg (left)
def leg(b):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    L = SP.leg_matrix()
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(L):
        with b.bone("thigh.L"):
            with b.expose(.1):
                b.cyl((hx, hy, hz - .10), (hx, hy, kz + .06), .105, .085, segs=16, mat="gun")
            with b.expose(.1):
                HL.ring_lathe(b, hx, hy, 2.40, .108, .044, .010)
                HL.ring_lathe(b, hx, hy, 2.16, .100, .044, .010)
                HL.ring_lathe(b, hx, hy, 1.92, .094, .044, .010)
                for ang, m_, r_ in ((18, "brass", .011), (66, "rubber", .011)):
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    b.tube(bezier([(hx + .112 * ca, hy + .112 * sa, 2.46), (hx + .102 * ca, hy + .102 * sa, 2.16),
                                   (hx + .094 * ca, hy + .094 * sa, 1.86)], 2), r_, segs=6, mat=m_)
            Q = body_surf([(2.52, 2.52, .175, .190, .185, hx, hy), (2.36, 2.36, .190, .212, .200, hx, hy), (2.10, 2.10, .180, .200, .190, hx, hy),
                           (1.90, 1.90, .172, .185, .175, hx, hy), (1.80, 1.80, .175, .185, .175, hx, hy)], n=3.0)
            # front cuisse
            b.plate(wrap(Q, (-78, 96), [(0, 2.40), (.35, 2.50), (1, 2.42)], [(0, 1.985), (.22, 1.93), (.45, 1.90), (.72, 1.94), (1, 1.90)],
                         lambda u, v: .008 + .012 * max(0, 1 - abs(u - .45) * 3)),
                    us=[0, .12, .28, .45, .60, .72, .86, 1], vs=[0, .25, .5, .75, 1], t=.030, trim=.024, bevel=.005, smooth=30,
                    rivets=[(.10, .86), (.90, .86), (.90, .2), (.45, .86)], rivet_r=.013)
            # rear cuisse
            b.plate(wrap(Q, (104, 262), [(0, 2.34), (.5, 2.30), (1, 2.34)], [(0, 1.98), (.5, 1.94), (1, 1.98)], -.012), us=[0, .2, .4, .6, .8, 1],
                    vs=[0, .33, .66, 1], t=.026, trim=.020, bevel=.004, rivets=[(.12, .5), (.88, .5)], rivet_r=.012)
            for s in (-1, 1):
                b.piston((hx + s * .078, hy - .125, 2.02), (hx + s * .078, hy - .115, kz + .05), r=.030)
                with b.at(T(hx + s * .108, hy, kz + .07)):
                    b.box((.034, .150, .26), mat="gun", bevel=.010, taper=(1, .8))
            b.hose([(hx, hy + .12, 2.02), (hx + .01, hy + .18, 1.86), (hx, hy + .15, 1.66)], .024, segs=7, mat="rubber", ribs=.036)
            # tassets: three overlapping hip plates at the outer front
            TS = body_surf([(2.96, 2.96, .245, .255, .250, hx - .02, hy), (2.70, 2.70, .285, .295, .285, hx - .01, hy),
                            (2.40, 2.40, .315, .325, .310, hx, hy), (2.04, 2.04, .325, .335, .315, hx, hy)], n=2.7)
            b.plate(wrap(TS, (14, 78), [(0, 2.64), (1, 2.66)], [(0, 2.20), (.42, 2.10), (1, 2.24)], .0), us=[0, .2, .42, .7, 1], vs=[0, .3, .65, 1],
                    t=.026, trim=.024, bevel=.005, rivets=[(.14, .84), (.86, .84)], rivet_r=.012)
            b.plate(wrap(TS, (62, 138), [(0, 2.68), (1, 2.66)], [(0, 2.26), (.5, 2.14), (1, 2.24)], .018), us=[0, .25, .5, .75, 1], vs=[0, .3, .65, 1],
                    t=.026, trim=.024, bevel=.005, rivets=[(.14, .84), (.86, .84)], rivet_r=.012)
            b.plate(wrap(TS, (8, 132), 2.88, [(0, 2.58), (.25, 2.50), (.5, 2.56), (.75, 2.50), (1, 2.58)], .036), us=[0, .12, .25, .38, .5, .62, .75, .88, 1],
                    vs=[0, .33, .66, 1], t=.028, trim=.024, bevel=.005, rivets=[(.08, .2), (.5, .2), (.92, .2), (.25, .72), (.75, .72)], rivet_r=.012)
            b.cyl((hx + .10, hy - .05, 2.80), (hx + .24, hy - .10, 2.80), .030, segs=10, mat="gun")
            b.cyl((hx + .10, hy + .08, 2.80), (hx + .25, hy + .10, 2.80), .030, segs=10, mat="gun")
        with b.bone("shin.L"):
            b.hub(T(hx, hy, kz) @ R("Y", 90), .118, .315, mat=DK, bolts=8, segs=24)
            with b.expose(.1):
                b.cyl((hx, hy, kz), (hx, hy, az + .04), .092, .070, segs=14, mat=DK)
            with b.expose(.1):
                HL.ring_lathe(b, hx, hy, 1.48, .090, .046, .011)
                HL.ring_lathe(b, hx, hy, 1.24, .083, .046, .011)
                HL.ring_lathe(b, hx, hy, 1.02, .076, .046, .011)
                HL.ring_lathe(b, hx, hy, .82, .072, .046, .011)
                for ang, m_, r_ in ((20, "brass", .011), (68, "rubber", .010)):
                    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                    b.tube(bezier([(hx + .100 * ca, hy + .100 * sa, 1.54), (hx + .086 * ca, hy + .086 * sa, 1.22),
                                   (hx + .078 * ca, hy + .078 * sa, .86)], 2), r_, segs=6, mat=m_)
            K = body_surf([(1.82, 1.82, .200, .210, .15, hx, hy), (1.62, 1.62, .222, .235, .16, hx, hy), (1.40, 1.40, .205, .225, .17, hx, hy),
                           (1.15, 1.15, .168, .190, .17, hx, hy)], n=3.0)
            # knee plate: notched top, long point
            b.plate(wrap(K, ((-88, -60), (88, 60)), [(0, 1.800), (.18, 1.790), (.36, 1.660), (.5, 1.635), (.64, 1.660), (.82, 1.790), (1, 1.800)],
                         [(0, 1.36), (.18, 1.33), (.36, 1.225), (.5, 1.120), (.64, 1.225), (.82, 1.33), (1, 1.36)],
                         lambda u, v: .012 + .042 * max(0, 1 - abs(u - .5) * 2.4) + .02 * (1 - v)),
                    us=[0, .09, .18, .27, .36, .5, .64, .73, .82, .91, 1], vs=[0, .25, .5, .75, 1], t=.032, trim=.024, bevel=.005, smooth=24,
                    rivets=[(.13, .14), (.87, .14), (.13, .78), (.87, .78)], rivet_r=.013)
            # shin plates
            N_ = shin_surf(hx, hy)
            # front and outer side are one plate that carries the trophy seat; the calf plate closes the back
            c = 72 / 210
            b.plate(wrap(N_, (-72, 138), [(0, 1.26), (c, 1.30), (.68, 1.275), (1, 1.25)], [(0, .68), (.17, .66), (c, .70), (.52, .66), (.80, .665), (1, .70)],
                         lambda u, v: .008 + .022 * max(0, 1 - abs(u - c) * 3.8)),
                    us=[0, .11, .227, c, .457, .56, .66, .77, .89, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, bevel=.004, smooth=24,
                    rivets=[(.07, .9), (.93, .9), (.93, .08)], rivet_r=.012)
            b.plate(wrap(N_, (146, 274), [(0, 1.235), (.28, 1.27), (.63, 1.24), (1, 1.16)], [(0, .68), (.28, .66), (1, .74)], .004), us=[0, .14, .28, .45, .63, .82, 1],
                    vs=[0, .25, .5, .75, 1], t=.024, trim=.020, bevel=.004, rivets=[(.13, .15), (.88, .2), (.13, .88), (.88, .85)], rivet_r=.012)
            if b.matrix.determinant() > 0:
                hit(b, N_, 8, 1.02, .200, .085, 72)
                hit(b, Q, 52, 2.06, .165, .105, -25)
                hit(b, TS, 30, 2.56, .150, .080, 18)
            else:
                hit(b, K, 24, 1.60, .190, .110, -18)
                hit(b, TS, 52, 2.50, .175, .110, 35)
                hit(b, N_, -34, .80, .130, .070, 60)
            # free mounting patch on the outer side: left calf (upper) or right shin (lower)
            a, top, bot, off = PAD_RLEG if b.matrix.determinant() < 0 else PAD_LLEG
            pad(b, wrap(N_, a, top, bot, off), t=.020, trim=.018, smooth=26, us=4, back=False)
            for s in (-1, 1):
                px = hx + (.116 if s > 0 else -.142)     # outer side: below the plate
                b.piston((px, hy + .005, 1.36), (px, hy + .005, .98), r=.021)
            # flared ankle lames
            for i, (z0, z1, o) in enumerate(((.715, .555, .004), (.585, .372, .022))):
                b.plate(wrap(N_, (-128, 128), z0, [(0, z1 + .05), (.25, z1 + .03), (.5, z1 - .035), (.75, z1 + .03), (1, z1 + .05)],
                             lambda u, v, o=o: o + .030 * v + .012 * max(0, 1 - abs(u - .5) * 4)),
                        us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .5, 1], t=.022, trim=.018, sides="BLR", bevel=.004, smooth=28,
                        rivets=[(.10, .5), (.90, .5)], rivet_r=.011)
    with b.at(SP.foot_matrix()):
        sabaton(b, 1.0, W=.188, heel=.215, toe=-.585, top=.480, lames=3)


# ------------------------------------------------------------------ cape
def cape(b):
    """Cape from the clasp on the left collarbone, gathered between the thrusters, wide below them."""
    top = smooth_fn([(0, -.150, .392, 3.845), (.25, -.02, .408, 3.862), (.50, .12, .400, 3.885), (.70, .250, .330, 3.945),
                     (.85, .325, .060, 4.005), (1, .300, -.300, 3.850)])
    gath = smooth_fn([(0, -.165, .455, 3.50), (.25, -.06, .480, 3.50), (.50, .06, .480, 3.50), (.70, .140, .470, 3.51),
                      (.85, .190, .455, 3.53), (1, .225, .440, 3.55)])
    loose = smooth_fn([(0, -.250, .560, 3.02), (.25, -.10, .610, 3.00), (.50, .06, .620, 3.00), (.70, .190, .600, 3.01),
                       (.85, .290, .570, 3.03), (1, .360, .530, 3.06)])
    mid = smooth_fn([(0, -.460, .670, 2.20), (.25, -.19, .760, 2.16), (.50, .09, .780, 2.15), (.70, .340, .750, 2.18),
                     (.85, .540, .690, 2.24), (1, .700, .600, 2.32)])
    low = smooth_fn([(0, -.600, .780, 1.06), (.25, -.24, .920, .88), (.50, .12, .950, .78), (.70, .450, .910, .84),
                     (.85, .720, .830, .98), (1, .930, .720, 1.20)])

    def P(u, v):
        q = smooth_fn([(0, *top(u)), (.13, *gath(u)), (.30, *loose(u)), (.60, *mid(u)), (1, *low(u))])
        p = V(q(v))
        # pleats: narrow ridges, wide valleys, deeper towards the hem
        w = u * 8.5 + .25 * math.sin(v * 3 + u * 5)
        ridge = abs(math.sin(math.pi * w)) ** .7
        amp = .020 + .105 * v ** .9 * (.75 + .25 * math.sin(u * 23))
        e = .01
        t = V(mid(min(u + e, 1))) - V(mid(max(u - e, 0)))
        out = V((-t.y, t.x, 0)).normalized()
        return p + out * (ridge - .6) * amp + V((0, 0, -.03 * ridge * v))
    cape_mesh(b, SP, P, nu=linspace(0, 1, 50), nv=[0, .045, .09, .14, .20, .28, .38, .50, .64, .78, .9, 1], t=.010, hem_w=.040, flip=True)


# ------------------------------------------------------------------ sword and scabbard
def sword(b):
    """Grip centre at the origin, blade along +Z, flats face +-X, edges +-Y. 3.2 m over all."""
    with b.bone("root"):
        # blade
        L0, L1 = .30, 2.87
        rings = []
        for s in (0, .04, .12, .5, .86, .95, 1.0):
            z = lerp(L0, L1, s)
            w = {0: .100, .04: .112, .12: .108, .5: .098, .86: .084, .95: .050, 1.0: .001}[s]
            t = {0: .024, .04: .024, .12: .023, .5: .020, .86: .015, .95: .010, 1.0: .001}[s]
            f = min(w * .28, .030)
            rings.append([V((0, -w, z)), V((t, -f, z)), V((t * .62, 0, z)), V((t, f, z)), V((0, w, z)), V((-t, f, z)), V((-t * .62, 0, z)), V((-t, -f, z))])
        b.loft(rings, mat="steel", smooth=12, angle=12)
        b.loft([[V((x, y, z)) for x, y in ((.016, -.012), (.0175, 0), (.016, .012), (-.016, .012), (-.0175, 0), (-.016, -.012))] for z in (L0, 1.7, 1.9)], mat="filigree", smooth=20)
        # guard: four-armed star with crystal
        for s in (-1, 1):
            b.loft([[V((x, s * y, z + dz)) for x, dz in ((-h, 0), (0, h * 1.25), (h, 0), (0, -h * 1.25))] for y, z, h in
                    ((.05, .215, .050), (.16, .225, .046), (.27, .265, .036), (.315, .31, .030), (.335, .345, .010))], mat=G, smooth=20)
            b.cyl((0, s * .255, .262), (0, s * .285, .272), .050, segs=10, mat="brass")
        with b.at(T(0, 0, .225)):
            b.box((.115, .17, .17), mat=G, bevel=.018, taper=(.8, .9))
        b.loft([[V((x * k, y * k, z)) for x, y in ((-.045, -.085), (.045, -.085), (.045, .085), (-.045, .085))] for z, k in ((.28, 1.05), (.36, 1.0), (.44, .55), (.50, .36))], mat=G, bevel=.006)
        for s in (-1, 1):
            with b.at(T(s * .052, 0, .225) @ R("Y", 90 * s) @ R("Z", 90)):
                b.gem(.085, .125, .030, frame="brass", fw=.018, fd=.016)
        # grip
        b.lathe([(.034, -.20), (.038, -.12), (.034, 0), (.038, .12), (.036, .16)], segs=14, mat="leather", caps=(False, False))
        for i in range(9):
            with b.at(T(0, 0, -.175 + i * .039) @ R("X", 10)):
                b.lathe([(.0365, -.007), (.0415, 0), (.0365, .007)], segs=14, mat="brass" if i % 4 == 0 else "leather", caps=(False, False))
        b.lathe([(.040, -.235), (.052, -.225), (.052, -.205), (.040, -.195)], segs=14, mat=G)
        b.lathe([(0, -.335), (.030, -.328), (.058, -.295), (.058, -.270), (.036, -.240), (.030, -.232)], segs=16, mat=G, caps=(False, False))
        b.lathe([(.060, -.292), (.066, -.286), (.066, -.278), (.060, -.272)], segs=16, mat="brass", caps=(False, False))


def scabbard(b):
    """Scabbard for the sword: same origin and axes as the sword when sheathed."""
    with b.bone("root"):
        rings = []
        for s in (0, .3, .7, .93, 1.0):
            z = lerp(.50, 2.93, s)
            w = lerp(.140, .105, s) if s < .95 else .060
            t = lerp(.050, .036, s) if s < .95 else .024
            rings.append([V((0, -w, z)), V((t, -w * .55, z)), V((t, w * .55, z)), V((0, w, z)), V((-t, w * .55, z)), V((-t, -w * .55, z))])
        b.loft(rings, mat="leather", bevel=.005, smooth=20)

        def band(z0, z1, g, mat=G):
            def ring(z, g):
                s = (z - .5) / 2.43
                w, t = lerp(.140, .105, s) + g, lerp(.050, .036, s) + g
                return [V((0, -w, z)), V((t, -w * .55, z)), V((t, w * .55, z)), V((0, w, z)), V((-t, w * .55, z)), V((-t, -w * .55, z))]
            b.loft([ring(z0, g * .3), ring(z0, g), ring(z1, g), ring(z1, g * .3)], mat=mat, bevel=.003, smooth=20)
        band(.47, .66, .014)
        band(.68, .70, .010, "brass")
        band(1.02, 1.10, .012)
        band(2.20, 2.26, .010, "brass")
        # chape
        tip = []
        for z, w, t in ((2.52, .130, .050), (2.80, .122, .046), (2.92, .080, .036), (3.02, .010, .010)):
            tip.append([V((0, -w, z)), V((t, -w * .55, z)), V((t, w * .55, z)), V((0, w, z)), V((-t, w * .55, z)), V((-t, -w * .55, z))])
        b.loft(tip, mat=G, bevel=.004, smooth=20)
        for s in (-1, 1):
            for z, sz in ((1.55, .34),):
                with b.at(T(s * (lerp(.050, .036, (z - .5) / 2.43) - .002), 0, z) @ R("Y", 90 * s) @ R("Z", 90 if s > 0 else -90)):
                    E.stamp(b, E.fleur_de_lis(), T(), sz, .006)
        # hanger towards the hip (+X)
        b.cyl((.03, 0, 1.06), (.11, 0, 1.06), .035, segs=12, mat="gun")
        with b.at(T(.125, 0, 1.06)):
            b.box((.045, .14, .12), mat=G, bevel=.012)


ATTACHMENTS = {"sword": sword, "scabbard": scabbard}


# ------------------------------------------------------------------ loose plates (MECH-KLINGE-PLATES)
def shard(b, outline, bend, t=.022, trim=(), rivets=(), torn=(), inset=.022, blow=None):
    """Torn off piece of armour, origin in its centre, outer face towards +Z.

    outline: (x, y) counter-clockwise in metres. bend(x, y) -> height. trim: numbers of the outline edges that still
    carry the gold border; torn: edges with a bent, bright tear (default: all without border).
    """
    n = len(outline)
    c = V((sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n))
    o = [V(p) - c for p in outline]
    torn = torn or [i for i in range(n) if i not in trim]
    curl = [.5 * ((i in torn) + ((i - 1) % n in torn)) * (.007 + .010 * ((i * 7) % 5) / 4) for i in range(n)]
    f = lambda p: bend(p.x, p.y)
    zs = [f(p) for p in o] + [f(V((0, 0)))]
    z0 = (min(zs) + max(zs)) / 2
    lay = lambda p, dz: V((p.x, p.y, f(p) + dz - z0))
    ins = [p * max(0, 1 - inset / max(p.length, .01)) for p in o]
    top = [lay(p, curl[i]) for i, p in enumerate(o)]
    rim = [lay(p, 0) for p in ins]
    mid = [lay(p * .5, 0) for p in ins]
    low = [lay(p, curl[i] - t) for i, p in enumerate(o)]
    lmid = [lay(p * .5, -t) for p in ins]
    verts = top + rim + mid + [lay(V((0, 0)), 0)] + low + lmid + [lay(V((0, 0)), -t)]
    L, M_ = 3 * n + 1, 4 * n + 1
    fs, ms = [], []
    for i in range(n):
        j = (i + 1) % n
        bright = "steel" if i in torn else IV
        fs += [[i, j, n + j, n + i], [n + i, n + j, 2 * n + j, 2 * n + i], [2 * n + i, 2 * n + j, 3 * n],
               [L + i, L + j, j, i], [L + j, L + i, M_ + i, M_ + j], [M_ + j, M_ + i, M_ + n]]
        ms += [bright, IV, IV, "steel" if i in torn else IV, "gun", "gun"]
    b.add(verts, fs, ms, smooth=32)
    b.pieces[-1]["armour"] = True
    w = o[blow if blow is not None else n * 2 // 3] * 1.12   # the hit that tore it off: soot, temper colours, a bite
    size = .30 * max(p.length for p in o)
    b.wound(T(*lay(w, 0)), size, size * .75, rot=30 * n, depth=.25, late=0)
    for i in trim:                     # rest of the gold border
        p, q = o[i], o[(i + 1) % n]
        d = (q - p).normalized()
        m = V((-d.y, d.x))
        row = []
        for s in (0, .5, 1):
            e = p.lerp(q, .02 + .96 * s)
            row.append([lay(e - m * .004, -.006), lay(e - m * .002, .010), lay(e + m * .017, .010), lay(e + m * .020, -.002)])
        b.loft(row[::-1], mat=G, smooth=40)
    for x, y in rivets:
        p = V((x, y)) - c
        b.rivet(T(*lay(p, 0)), .012, G)


def _bend(r=.35, twist=0.0, dent=(0, 0, 0, .1), fold=None):
    """Curved plate (radius r about Y), twisted, with one dent and one sharp fold (x, angle factor)."""
    def f(x, y):
        z = -x * x / (2 * r) + twist * x * y
        dx, dy, d, w = dent
        z -= d * math.exp(-((x - dx) ** 2 + (y - dy) ** 2) / (w * w))
        if fold:
            z += fold[1] * max(0, x * math.cos(fold[2]) + y * math.sin(fold[2]) - fold[0])
        return z
    return f


def plate_1(b):
    """Front half of a pauldron lame with its gold lower edge, 0.78 m."""
    shard(b, [(-.39, -.09), (-.16, -.135), (.05, -.16), (.26, -.13), (.335, -.04), (.27, .00), (.315, .085), (.17, .06), (.10, .125), (-.03, .085),
              (-.13, .14), (-.25, .09), (-.33, .11), (-.345, .01)], _bend(.34, .25, (-.05, 0, .030, .10), (.17, .55, .3)), trim=(0, 1, 2), rivets=[(-.24, -.06), (.03, -.10)])


def plate_2(b):
    """Corner of the cuisse, folded over at the tear, 0.55 m."""
    shard(b, [(-.20, -.25), (.07, -.27), (.15, -.16), (.10, -.10), (.215, -.02), (.16, .07), (.20, .17), (.07, .145), (.02, .26), (-.06, .17), (-.14, .23), (-.215, .15)],
          _bend(.30, -.3, (.0, .02, .034, .09), (.07, -.75, .8)), trim=(0, 11), rivets=[(-.145, -.19)])


def plate_3(b):
    """Long splinter of the shin ridge, 0.62 m."""
    shard(b, [(-.075, -.31), (.02, -.24), (.085, -.27), (.10, -.10), (.065, -.02), (.105, .09), (.05, .17), (.045, .30), (-.02, .20), (-.07, .22), (-.06, .05), (-.11, -.06), (-.07, -.17)],
          lambda x, y: -.55 * abs(x) + .35 * y * y - .25 * max(0, y - .12), t=.024, rivets=[(.045, -.19)])


def plate_4(b):
    """Small triangular scrap with a fold, 0.3 m."""
    shard(b, [(-.14, -.08), (-.02, -.115), (.15, -.06), (.085, .00), (.06, .10), (-.01, .065), (-.05, .15), (-.10, .04)],
          _bend(.22, .6, (.02, 0, .016, .05), (.03, .8, -.4)), t=.020, trim=(0,), rivets=[(-.07, -.035)], inset=.016)


def plate_5(b):
    """Piece of a tasset with two gold edges, 0.45 m."""
    shard(b, [(-.16, -.16), (.02, -.215), (.20, -.15), (.205, .03), (.13, .01), (.145, .11), (.05, .09), (.0, .19), (-.065, .10), (-.15, .135), (-.12, .01)],
          _bend(.42, .35, (.07, -.05, .030, .08), (.10, .45, 1.2)), trim=(0, 1, 2), rivets=[(-.09, -.12), (.14, -.10)])


def plate_6(b):
    """Small bent chip, 0.22 m."""
    shard(b, [(-.10, -.05), (.00, -.085), (.07, -.05), (.11, .03), (.03, .03), (.01, .10), (-.05, .05)], _bend(.16, -.9, (0, 0, .012, .04)), t=.020, inset=.014)


PLATES = [plate_1, plate_2, plate_3, plate_4, plate_5, plate_6]
