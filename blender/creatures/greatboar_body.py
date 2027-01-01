"""Anatomy of the great boar (CRT-A): skeleton points and muscles as a distance field, in metres (1.2 m at the shoulder).

A wild boar that has survived a war, after Sus scrofa: a wedge of a head, a third of the whole length, carried low on a
hump of muscle; narrow hips, short slim legs. Left side only, the field is mirrored at x = 0.
The head is written in its own upright frame (x, y, z) and moved into place by `H`; `to_head` goes back.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sculpt as SC

PIV, SHIFT, HS, HR = np.array([0, -.70, .86]), np.array([0, .020, -.050]), 1.10, SC.rot("x", 8)


def H(x, y, z):
    return PIV + SHIFT + HR @ ((np.array([x, y, z]) - PIV) * HS)


def to_head(p):
    """World points -> (x, y, z) in the frame of the head."""
    q = ((np.asarray(p) - PIV - SHIFT) @ HR) / HS + PIV
    return q[:, 0], q[:, 1], q[:, 2]


CORNER = -.985                                     # y of the corner of the mouth (frame of the head)
EYE = (.104, -.948, .842)                          # eyeball (frame of the head)
J = dict(
    hips=(0, .60, .850), sp1=(0, .36, .895), sp2=(0, .08, .935), sp3=(0, -.18, .965), nk=(0, -.46, .915), hd=H(0, -.76, .865), nose=H(0, -1.28, .615),
    jaw0=H(0, -.84, .745), jaw1=H(0, -1.20, .545), tg0=H(0, -.97, .610), tg1=H(0, -1.08, .580), tg2=H(0, -1.165, .556),
    sh0=(.100, -.24, 1.05), sh1=(.185, -.455, .700), el=(.198, -.270, .550), ca=(.188, -.318, .300), fe=(.186, -.340, .120), ft=(.186, -.420, .020),
    hp=(.115, .500, .810), st=(.170, .310, .545), ho=(.155, .640, .372), fr=(.153, .600, .125), fb=(.153, .520, .020),
    t0=(0, .725, .850), t1=(0, .800, .745), t2=(0, .830, .610), t3=(0, .822, .475), ear0=H(.094, -.790, .975), ear1=H(.190, -.740, 1.150), eye=H(*EYE))
J = {k: V(np.asarray(v, float)) for k, v in J.items()}


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, c, w):
    return np.exp(-((x - c) / w) ** 2)


def mouth_line(y):
    """Height of the gap between the lips along the snout (frame of the head)."""
    t = np.clip((CORNER - y) / .30, 0, 1)
    return .636 - .070 * t + .009 * np.sin(t * 8.5)


def gape(y):
    return .004 + .010 * np.clip((CORNER - y) / .28, 0, 1)


def shield(p):
    """The fighting shield of old boars: a plate of hard naked hide over the shoulder, 0 .. 1."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    q = np.hypot((y + .335 + .25 * (z - .8)) / .215, (z - .800) / .215) + .09 * np.sin(y * 31 + 2 * np.sin(z * 17)) + .07 * np.sin(z * 37 + y * 13)
    return (1 - ramp(q, .86, 1.02)) * ramp(x, .11, .16)


def burn(p):
    """Old burn on the right flank: hairless puckered skin, 0 .. 1."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    q = np.hypot((y - .215 - .3 * (z - .8)) / .190, (z - .800) / .135) + .13 * np.sin(y * 27 + 2.5 * np.sin(z * 21)) + .09 * np.sin(z * 43 + y * 19)
    return (1 - ramp(q, .80, 1.05)) * ramp(-x, .05, .10)


def anatomy():
    F = SC.Field()
    e, c, rx = F.ell, F.cap, lambda d: SC.rot("x", d)
    # ---- trunk: deep chest, hump over the shoulder blades, flank drawn up, falling narrow croup
    e((0, -.12, .790), (.245, .43, .325))
    e((0, .17, .765), (.225, .39, .262), .14)
    e((0, .44, .785), (.150, .29, .205), .13)
    e((0, -.27, 1.030), (.125, .34, .215), .12)
    e((0, -.45, .745), (.185, .23, .245), .12)                       # brisket
    c((.050, -.10, 1.070), (.048, .46, .930), .060, .046, .05)       # long back muscles
    # ---- front quarter
    c((.095, -.235, 1.100), (.175, -.440, .790), .050, .085, .040)   # shoulder blade
    e((.166, -.335, .825), (.104, .172, .250), .030, rx(-22))         # shoulder muscle
    e((.186, -.310, .640), (.074, .115, .135), .030, rx(20))         # triceps
    c((.190, -.390, .610), (.198, -.285, .520), .084, .066, .03)
    c((.200, -.285, .540), (.190, -.322, .335), .066, .037, .03)     # forearm
    e((.212, -.318, .455), (.030, .040, .080), .018, rx(8))
    e((.180, -.285, .450), (.028, .026, .080), .018, rx(8))
    e((.188, -.322, .296), (.041, .045, .046), .025)                 # wrist
    c((.187, -.318, .285), (.186, -.342, .140), .031, .030, .022)
    c((.186, -.342, .140), (.186, -.372, .062), .037, .040, .025)
    # ---- hind quarter
    e((.106, .485, .745), (.092, .185, .205), .028, rx(24))
    c((.122, .460, .710), (.168, .340, .560), .118, .076, .022)
    c((.108, .640, .740), (.150, .520, .500), .058, .036, .025)      # hamstring
    c((.170, .345, .555), (.157, .590, .400), .072, .035, .03)       # gaskin
    e((.160, .505, .475), (.040, .066, .060), .02, rx(-46))
    e((.155, .664, .398), (.021, .028, .038), .03)                   # point of the hock
    c((.155, .628, .365), (.153, .604, .140), .033, .028, .025)
    c((.153, .604, .140), (.153, .566, .062), .033, .037, .025)
    c((.100, .140, .610), (.150, .300, .590), .030, .038, .07)       # fold of the flank
    # ---- neck: one wedge with the head
    c((0, -.34, .900), (0, -.72, .800), .262, .205, .12, (.84, 1, 1.05))
    c((0, -.40, 1.080), (0, -.78, .960), .070, .050, .07)            # crest of the nape
    c((.095, -.46, .830), (.100, -.76, .800), .100, .078, .04)       # muscle along the side

    def he(p, r, k, tilt=0.0):
        e(H(*p), np.array(r) * HS, k, HR @ rx(tilt))

    def hc(a, b, ra, rb, k, squash=None):
        c(H(*a), H(*b), ra * HS, rb * HS, k, squash)
    he((0, -.800, .862), (.138, .205, .172), .08)                    # skull
    he((.060, -.760, .965), (.060, .100, .060), .05, 20)             # knobs at the back of the skull
    hc((0, -.780, .890), (0, -1.205, .680), .112, .068, .07)         # straight bridge of the nose
    hc((0, -.900, .770), (0, -1.205, .638), .128, .080, .06, (.86, 1, 1.0))         # upper jaw
    he((0, -1.282, .626), (.088, .017, .078), .014, 16)              # disc
    hc((0, -1.215, .650), (0, -1.262, .632), .068, .076, .018)       # cartilage behind it
    he((.092, -.805, .735), (.070, .145, .145), .05, 12)             # jowl
    hc((.032, -.84, .675), (.018, -1.170, .548), .094, .050, .04)    # lower jaw
    he((.084, -.930, .892), (.040, .085, .022), .022, 27)            # heavy brow
    he((.098, -.895, .785), (.034, .100, .030), .025, 22)            # cheek bone
    he((.088, -1.010, .765), (.022, .040, .026), .018, 20)           # wart below the eye
    he((.070, -1.125, .650), (.036, .058, .040), .020, 18)           # lip over the tusk
    he((.058, -1.125, .562), (.030, .048, .030), .018, 14)           # bulge of the lower tusk

    def mouth(p):
        x, y, z = to_head(p)
        return np.maximum(np.abs(z - mouth_line(y) + .7 * x ** 2) - gape(y), y - CORNER) * HS
    F.cut(mouth, .006)
    F.cut(lambda p: SC.ellipsoid(p, H(0, -1.062, .609), np.array([.042, .092, .026]) * HS, HR @ rx(15)), .008)
    F.cut(lambda p: SC.capsule(p, H(0, -1.02, .625), H(0, -.90, .665), .030, .014), .010)
    F.cut(lambda p: SC.ellipsoid(p, H(.034, -1.300, .628), np.array([.0180, .034, .0240]) * HS, HR @ rx(16)), .005)          # nostril
    ex, ey, ez = EYE
    F.cut(lambda p: SC.ellipsoid(p, H(ex + .012, ey - .004, ez), np.array([.022, .026, .0165]) * HS, HR), .012)

    # ---- creases and sinews
    def snout_wrinkles(p):
        x, y, z = to_head(p)
        m = ramp(-y, 1.05, 1.11) * (1 - ramp(-y, 1.205, 1.235)) * ramp(z - mouth_line(y), .025, .06)
        return .0034 * m * np.sin((y + 2.6 * x ** 2 + .35 * z) * 2 * math.pi / .036 + 1.6 * np.sin(x * 60 + z * 25)) * (.6 + .4 * np.sin(z * 70))

    def neck_folds(p):
        y = p[:, 1] - .55 * (p[:, 2] - .8)
        m = ramp(-y, .58, .64) * (1 - ramp(-y, .74, .80)) * (1 - ramp(p[:, 2], .84, .94)) * ramp(p[:, 0], .06, .14)
        return .0052 * m * np.sin(y * 2 * math.pi / .075 + 1.3 * np.sin(p[:, 2] * 19))

    def ribs(p):
        m = ramp(p[:, 1], -.06, .06) * (1 - ramp(p[:, 1], .28, .38)) * ramp(p[:, 2], .58, .66) * (1 - ramp(p[:, 2], .84, .94)) * ramp(p[:, 0], .12, .18)
        return .0042 * m * np.sin((p[:, 1] - .45 * (p[:, 2] - .7)) * 2 * math.pi / .095)

    def plate(p):
        m = shield(p)
        y, z = p[:, 1], p[:, 2]
        crack = np.abs(np.sin(y * 21 + 1.8 * np.sin(z * 15)) * np.sin(z * 24 + 1.5 * np.sin(y * 17)))
        return m * (.013 - .0045 * (1 - ramp(crack, .0, .30)))

    def flank(p):
        return -.024 * bell(p[:, 1], .345, .075) * bell(p[:, 2], .76, .085) * ramp(p[:, 0], .05, .10)

    def lumps(p):
        n = np.sin(p[:, 1] * 11 + 2.1 * np.sin(p[:, 2] * 7)) * np.sin(p[:, 2] * 13 + 1.7 * np.sin(p[:, 1] * 5)) + .5 * np.sin(p[:, 1] * 27 + p[:, 0] * 9) * np.sin(p[:, 2] * 23)
        return .0040 * n * ramp(p[:, 2], .35, .55) * (1 - ramp(-p[:, 1], .80, .95))
    def grooves(p):
        """Hollow behind the shoulder blade and in front of the ham, edge of the long back muscle."""
        x, y, z = p.T
        a = bell(y + .28 * (z - .8), -.105, .040) * ramp(z, .60, .70) * (1 - ramp(z, 1.00, 1.12))
        b = bell(y - .35 * (z - .75), .270, .038) * ramp(z, .62, .70) * (1 - ramp(z, .88, .98))
        c = bell(z + .22 * y, .985, .030) * ramp(y, -.02, .10) * (1 - ramp(y, .48, .60))
        return -(.016 * a + .016 * b + .009 * c) * ramp(x, .06, .12)
    F.warp += [grooves, snout_wrinkles, neck_folds, ribs, plate, flank, lumps]
    return F


def preview(path, h=.0105):
    """Grey pictures of the bare field: head from three sides, whole animal from three sides."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F = anatomy()
    P, Q = SC.surface_nets(F, np.array([-h / 2, -1.50, -.03]), np.array([.42, .96, 1.34]), h)
    P[np.abs(P[:, 0]) < 1e-6, 0] = 0
    half = SC.to_mesh("half", P, Q)
    P, Q = SC.whole(half)
    bpy.data.objects.remove(half)
    ob = SC.to_mesh("boar", P, Q)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.show_cavity, sh.cavity_type, sh.show_shadows, sh.single_color, sh.color_type = "STUDIO", True, "BOTH", True, (.62, .55, .47), "SINGLE"
    sc.render.resolution_x, sc.render.resolution_y = 1000, 760
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    at, hd = (0, -.25, .60), tuple(H(0, -1.05, .72))
    for n, to, yaw, pitch, dist in (("headf", hd, 0, 2, 1.7), ("headq", hd, 40, 6, 1.7), ("heads", hd, 89, 2, 1.7), ("side", at, 90, 3, 3.9), ("q", at, 38, 8, 3.7), ("back", at, 145, 14, 3.7)):
        y, t = math.radians(yaw), math.radians(pitch)
        d = V((math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)))
        cam.location = V(to) + d * dist
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        cam.data.lens = 50
        sc.render.filepath = f"{path}/b_{n}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    preview(sys.argv[sys.argv.index("--") + 1])
