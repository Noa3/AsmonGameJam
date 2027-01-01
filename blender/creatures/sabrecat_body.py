"""Anatomy of the sabre-toothed cat (CRT-B): skeleton points, muscles as a distance field, lie of the hair.

Written in the size of the living animal (Smilodon populator, 1.2 m at the shoulder); sabrecat.py scales everything
by G to 4 m. That keeps every blend radius comparable with the boar. Left side only, the field is mirrored at x = 0.

The head has its own axes: f runs from the back of the skull to the nose, u points up through the crown.
`H(x, f, u)` gives the point in the world.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sculpt as SC

G = 10 / 3                                              # living size -> delivered size
PITCH = math.radians(15)                                # the head hangs low and looks ahead
O = np.array([0, -.895, .880])                          # back of the skull
HF, HU = np.array([0, -math.cos(PITCH), -math.sin(PITCH)]), np.array([0, -math.sin(PITCH), math.cos(PITCH)])
HS = 1.20                                               # the head is a little larger than life
HM = np.stack([[1, 0, 0], HF, HU], 1)                   # columns: x, f, u


def H(x, f, u):
    return O + (np.array([x, 0, 0]) + HF * f + HU * u) * HS


def to_head(p):
    """World points -> (x, f, u)."""
    q = (np.asarray(p) - O) / HS
    return q[:, 0], q @ HF, q @ HU


# ------------------------------------------------------------------ skeleton, left side
EYE = (.0585, .226, .046)                          # place of the eyeball (x, f, u)
J = dict(
    hips=(0, .60, .900), sp0=(0, .42, .940), sp1=(0, .20, .965), sp2=(0, -.04, .985), sp3=(0, -.27, 1.000), nk0=(0, -.48, .985), nk1=(0, -.70, .920),
    hd=H(0, .03, -.005), nose=H(0, .345, .005), jaw0=H(0, .060, -.062), jaw1=H(0, .315, -.140),
    tg0=H(0, .145, -.104), tg1=H(0, .222, -.106), tg2=H(0, .292, -.108),
    sh0=(.080, -.300, 1.130), sh1=(.180, -.515, .790), el=(.200, -.345, .570), wr=(.193, -.428, .205), kn=(.192, -.500, .070), tt=(.192, -.610, .030), cl=(.192, -.655, .018),
    hp=(.125, .560, .850), st=(.176, .345, .560), ho=(.158, .692, .310), bk=(.157, .585, .068), bt=(.157, .490, .028), bc=(.157, .450, .018),
    t0=(0, .740, .915), t1=(0, .835, .850), t2=(0, .895, .760), t3=(0, .925, .655),
    ear0=H(.076, .070, .096), ear1=H(.116, .052, .156), eye=H(*EYE))
J = {k: V(np.asarray(v, float)) for k, v in J.items()}
JAW_REST = 7.0                                         # degrees the modelled jaw already stands open
CORNER = .158                                           # f of the corner of the mouth


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, c, w):
    return np.exp(-((x - c) / w) ** 2)


def lip_up(f):
    t = np.clip((f - CORNER) / .185, 0, 1)
    return -.076 + .020 * t - .018 * bell(f, .282, .042) + .005 * ramp(f, .318, .345)


def lip_lo(f):
    t = np.clip((f - CORNER) / .185, 0, 1)
    return -.083 - .017 * t + .004 * bell(f, .31, .02)


TOES_F = ((-.072, .006, 1.04), (-.025, -.006, 1.14), (.025, -.006, 1.14), (.072, .010, 1.04))      # x, extra y, size
TOES_B = ((-.057, .006, 1.04), (-.019, -.005, 1.14), (.019, -.005, 1.14), (.057, .008, 1.04))


def anatomy():
    F = SC.Field()
    e, c, rx = F.ell, F.cap, lambda d: SC.rot("x", d)

    # ---- trunk: barrel chest, back that falls from the withers to the croup, tucked waist
    e((0, -.22, .795), (.232, .37, .300))
    e((0, .235, .872), (.142, .40, .146), .12)
    e((0, .575, .862), (.140, .20, .160), .10)
    e((0, -.36, .995), (.120, .28, .130), .09)
    e((0, -.49, .735), (.140, .165, .165), .08)                           # brisket
    c((.045, -.10, 1.035), (.050, .48, .955), .052, .046, .05)            # long back muscles, the spine lies between them
    c((0, -.02, .610), (0, .30, .775), .090, .064, .10)                   # belly line
    # ---- front quarter: blades above the back line, huge arms
    c((.090, -.275, 1.150), (.172, -.485, .860), .052, .086, .05)
    e((.092, -.285, 1.155), (.032, .105, .062), .045, rx(-16))            # upper edge of the blade, above the back line        # shoulder blade
    e((.135, -.335, 1.000), (.075, .105, .150), .030, rx(-26))             # muscle behind the blade
    e((.192, -.492, .800), (.092, .120, .175), .028, rx(-24))              # point of the shoulder
    e((.208, -.350, .705), (.072, .112, .150), .020, rx(24))              # triceps
    c((.196, -.500, .760), (.205, -.372, .570), .108, .084, .028)
    e((.206, -.312, .580), (.032, .038, .048), .016)                       # elbow
    c((.206, -.372, .550), (.195, -.425, .235), .088, .060, .04)          # forearm
    e((.238, -.412, .455), (.044, .054, .125), .012, rx(8))
    e((.182, -.336, .440), (.044, .040, .115), .012, rx(8))
    e((.193, -.428, .205), (.064, .058, .052), .035)                      # wrist
    e((.205, -.372, .190), (.020, .018, .024), .02)                       # pad behind the wrist
    c((.192, -.436, .180), (.192, -.492, .082), .056, .062, .035, (1.28, 1, .95))
    for dx, dy, k in TOES_F:
        x = .192 + dx
        c((x * 1.0, -.480 + dy, .078), (x + dx * .12, -.560 + dy, .062), .033 * k, .034 * k, .014)
        c((x + dx * .12, -.560 + dy, .060), (x + dx * .16, -.606 + dy, .034), .033 * k, .029 * k, .012)
    e((.192, -.480, .034), (.072, .055, .034), .03)
    c((.140, -.432, .200), (.116, -.462, .150), .022, .018, .02)          # dew claw
    # ---- hind quarter
    e((.104, .560, .868), (.104, .195, .150), .040, rx(14))
    e((.144, .510, .715), (.104, .190, .215), .032, rx(22))
    c((.138, .470, .760), (.180, .352, .580), .126, .080, .026)
    e((.184, .322, .556), (.046, .044, .058), .016)                        # knee
    c((.110, .715, .800), (.168, .560, .500), .078, .050, .018)            # hamstring
    c((.180, .372, .535), (.160, .655, .330), .080, .042, .020)           # gaskin
    e((.170, .482, .480), (.052, .100, .064), .014, rx(-38))
    c((.162, .585, .470), (.158, .702, .345), .020, .018, .022)           # Achilles tendon
    e((.158, .704, .318), (.026, .032, .042), .022)
    c((.158, .686, .300), (.157, .612, .090), .043, .047, .03)
    c((.157, .612, .082), (.157, .560, .060), .046, .048, .03, (1.25, 1, .9))
    for dx, dy, k in TOES_B:
        x = .157 + dx
        c((x, .575 + dy, .064), (x + dx * .12, .515 + dy, .050), .027 * k, .028 * k, .012)
        c((x + dx * .12, .515 + dy, .048), (x + dx * .16, .478 + dy, .030), .027 * k, .024 * k, .010)
    e((.157, .560, .030), (.060, .050, .030), .025)
    c((.110, .190, .745), (.166, .320, .625), .034, .040, .07)            # fold of skin from knee to belly
    # ---- bobbed tail
    c((0, .700, .925), (0, .835, .850), .048, .034, .05)
    c((0, .835, .850), (0, .895, .760), .034, .029, .02)
    c((0, .895, .760), (0, .925, .655), .029, .020, .02)
    # ---- neck
    c((0, -.42, .965), (0, -.895, .826), .200, .122, .09, (.92, 1, 1.03))
    c((0, -.48, .800), (0, -.905, .775), .150, .100, .08)
    c((.070, -.50, .905), (.070, -.885, .832), .090, .062, .04)            # muscle along the side of the neck
    c((.0, -.50, 1.040), (0, -.86, .905), .050, .030, .06)               # crest of the nape

    # ---- head
    def he(c_, r, k, tilt=0.0):
        e(H(*c_), np.array(r) * HS, k, HM @ rx(tilt))

    def hc(a, b, ra, rb, k, squash=None):
        c(H(*a), H(*b), ra * HS, rb * HS, k, squash)
    # a big cat: short, deep, broad muzzle (a third of the head), straight bridge, step at the brow, wide cheekbones
    he((0, .100, .050), (.090, .120, .092), .05)                          # skull, domed towards the brow
    he((.046, .055, .060), (.050, .090, .052), .03, -8)                   # temple muscle
    he((.100, .150, -.006), (.040, .070, .030), .026, 14)                 # cheek bone
    he((.084, .092, -.062), (.050, .080, .086), .035)                     # jaw muscle
    hc((0, .180, .052), (0, .318, .024), .042, .033, .020, (1.12, 1, 1))  # bridge of the nose, straight and wide
    hc((.036, .185, -.004), (.036, .285, -.008), .064, .054, .028)        # upper jaw, deep
    he((.046, .290, -.030), (.045, .048, .046), .013, -4)                 # whisker pad over the sabre
    he((.054, .202, .062), (.042, .040, .022), .034, 22)                  # heavy brow
    he((.082, .184, .048), (.024, .036, .020), .028, 10)                  # its outer end, behind the eye
    hc((.032, .262, .026), (.074, .222, .012), .019, .020, .012)          # rim below the eye
    he((0, .327, .027), (.028, .016, .017), .010)                         # nose
    hc((.058, .075, -.100), (.024, .282, -.118), .046, .029, .030)        # branch of the lower jaw, narrow towards the chin
    hc((0, .205, -.122), (0, .285, -.122), .040, .030, .025)
    hc((.019, .300, -.106), (.021, .292, -.146), .017, .015, .012)        # flat chin with an edge on both sides: the flange that guards the sabres
    he((0, .300, -.124), (.024, .016, .028), .010)
    hc((0, .02, -.085), (0, .18, -.128), .078, .056, .05)                 # throat

    # ---- openings
    def mouth(p):
        x, f, u = to_head(p)
        bow = .9 * x * x
        return np.maximum(np.maximum(u + bow - lip_up(f), lip_lo(f) - u - bow), CORNER - f) * HS

    def hollow(c_, r, tilt=0.0):
        return lambda p: SC.ellipsoid(p, H(*c_), np.array(r) * HS, HM @ rx(tilt))
    F.cut(mouth, .007)
    F.cut(hollow((0, .205, -.068), (.043, .112, .034), 3), .010)          # palate
    F.cut(hollow((0, .196, -.103), (.031, .080, .022), -6), .010)        # floor of the mouth
    F.cut(lambda p: SC.capsule(p, H(0, .20, -.100), H(0, .065, -.098), .042, .022), .012)        # throat
    F.cut(hollow((.0165, .341, .019), (.0085, .016, .0062), 0), .004)     # nostril
    ex, ef, eu = EYE
    F.cut(hollow((ex + .008, ef + .012, eu), (.025, .027, .0195), 4), .009)     # eye socket

    # ---- creases, sinews, bones below the skin
    def ribs(p):
        x, y, z = p.T
        q = y - .42 * (z - .75)
        m = ramp(y, -.20, -.06) * (1 - ramp(y, .20, .34)) * ramp(z, .60, .68) * (1 - ramp(z, .92, 1.0)) * ramp(x, .09, .15)
        return .0074 * m * np.sin(q * 2 * math.pi / .105)

    def hollow_flank(p):
        x, y, z = p.T
        return -.030 * bell(y, .315, .085) * bell(z, .84, .075) * ramp(x, .05, .10)

    def spine(p):
        x, y, z = p.T
        m = (1 - ramp(x, .012, .030)) * ramp(z, .90, .97) * ramp(y, -.20, -.10) * (1 - ramp(y, .62, .72))
        return .0070 * m * (.5 + .5 * np.sin(y * 2 * math.pi / .066))

    def snarl(p):
        x, f, u = to_head(p)
        m = ramp(f, .232, .256) * (1 - ramp(f, .300, .318)) * ramp(u - lip_up(f), .030, .048) * ramp(x, .006, .018)
        return .0030 * m * np.sin((f + .55 * (u - .01) + 1.5 * x) * 2 * math.pi / .0235)

    def sinews(p):
        x, y, z = p.T
        front = ramp(z, .085, .12) * (1 - ramp(z, .22, .30)) * (y < -.44) * (y > -.56)
        back = ramp(z, .075, .11) * (1 - ramp(z, .22, .28)) * (y > .5) * (y < .66)
        return .0042 * (front * np.cos((x - .192) * 2 * math.pi / .043) + back * np.cos((x - .157) * 2 * math.pi / .034))

    def folds(p):
        x, y, z = p.T
        q = y - .9 * (z - .8)
        m = ramp(-y, .55, .62) * (1 - ramp(-y, .76, .84)) * (1 - ramp(z, .82, .90))
        belly = bell(y, .20, .10) * ramp(x, .06, .12) * (1 - ramp(z, .74, .80)) * ramp(z, .58, .64)
        return .0028 * m * np.sin(q * 2 * math.pi / .062) + .004 * belly * np.sin((y + .8 * z) * 2 * math.pi / .045)

    def lumps(p):
        x, y, z = p.T
        n = np.sin(y * 11 + 2.1 * np.sin(z * 7)) * np.sin(z * 13 + 1.7 * np.sin(y * 5)) + .5 * np.sin(y * 27 + x * 9) * np.sin(z * 23)
        return .0028 * n * ramp(z, .30, .5) * (1 - ramp(-y, .80, .92))
    F.warp += [ribs, hollow_flank, spine, snarl, sinews, folds, lumps]
    return F


def preview(path, h=.0125):
    """Grey picture of the bare field from four sides."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F = anatomy()
    lo, hi = np.array([-.42, -1.42, -.03]), np.array([.42, 1.02, 1.30])
    a = lo.copy()
    a[0] = -h / 2
    P, Q = SC.surface_nets(F, a, hi, h)
    P[np.abs(P[:, 0]) < 1e-6, 0] = 0
    ob = SC.to_mesh("half", P, Q)
    P, Q = SC.whole(ob)
    bpy.data.objects.remove(ob)
    ob = SC.to_mesh("cat", P, Q)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.show_cavity, sh.cavity_type = "STUDIO", True, "BOTH"
    sh.show_shadows, sh.single_color = True, (.62, .55, .47)
    sh.color_type = "SINGLE"
    sc.render.resolution_x, sc.render.resolution_y = 1000, 760
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for n, at, yaw, pitch, dist in (("side", (0, -.2, .62), 90, 3, 3.7), ("q", (0, -.2, .62), 35, 8, 3.3), ("front", (0, -.2, .62), 0, 4, 2.9), ("back", (0, 0, .62), 150, 14, 3.3), ("headq", tuple(H(0, .20, -.05)), 38, 4, 1.05), ("heads", tuple(H(0, .17, -.02)), 89, 2, 1.15), ("headf", tuple(H(0, .20, -.02)), 0, 0, 1.15)):
        y, t = math.radians(yaw), math.radians(pitch)
        d = V((math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)))
        cam.location = V(at) + d * dist
        cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        cam.data.lens = 50
        sc.render.filepath = f"{path}/b_{n}.png"
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    preview(sys.argv[sys.argv.index("--") + 1])
