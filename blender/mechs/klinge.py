"""Klinge, the 5 m duellist, worn like a suit: default parts, inside of the suit, cape, sword and scabbard.

Reference: art/mechs/mech-comparison-chart.png. Every function fills a Build with one slot.
Right-hand parts are mirrored from the left where the design is symmetric.

Kite stands in the trunk (pose "suit" in blender/concepts/realpilot.py): soles at 2.69 m between the hip bearings, eyes at
4.255 m behind the slit of the visor. From the slewing ring at 2.98 m to the helm the trunk is one stiff shell; the lean is
in the hips (MechModel.trunk_turns). She gets in from the front: `visor` swings up, `chest_door_L` takes the crystal plate
and half the collar along, `chest_door_R` the other half, `belly_door` turns to her right. Moves: game/src/player/KlingeSuit.gd.
`suit_inner` (lining, harness, follower sleeves, foot plates) is a mesh of its own, drawn only while the suit is open.
Brass is a seal, a wear strip or a badge; edges of plates are turned in their own ivory. Free space: suit_fit.py.
"""
import math

from mathutils import Vector as V

from aegis import emblems as E
from aegis import hull as HL
from aegis.geo import (MIRROR, R, S, T, Build, aim, bezier, body_surf, lerp, linspace, net, pl,
                       smooth_fn, wrap)
from aegis.hull import pad, pad_frame, mirror_mount
from aegis.mech import (ball_joint, cape_mesh, feather, hand, nozzle, pipe, sabaton, tank)
from aegis import suitkit as SK
from aegis.rig import KLINGE as SP, connector, ring_frames, ring_loop
from aegis.suitkit import bearing, sheet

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


def ap(b, P, **kw):
    """b.plate with the turned edge in the plate's own ivory; gold only where a call asks for it (seal, wear strip, badge)."""
    gold = kw.get("tmat") in (G, "brass")
    kw.setdefault("tmat", IV)
    kw.setdefault("inlay", gold)
    kw.setdefault("rivet_mat", "gun")
    if not gold and kw.get("trim"):
        kw["trim"] = min(kw["trim"], .014)
        kw.setdefault("rise", .0045)
    kw["rivet_r"] = min(kw.get("rivet_r", .0095), .0095)
    return b.plate(P, **kw)


def ang_at(surf, x, z, off=0.0):
    """Front angle at which a body surface reaches the half width x."""
    lo, hi = 0.0, 90.0
    for _ in range(26):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if surf(m, z, off).x < x else (lo, m)
    return lo


def loop_arc(b, name, scales, k0, k1, mat="dark"):
    """Piece of a connector band: rings (scale, height) of the shared loop from point k0 to point k1 (15 degrees each, 18 = front)."""
    n = SP.rings[name][2]
    with b.expose(0), b.at(ring_frames(SP)[name]):
        rows = [[ring_loop(SP, name, s, z)[k % n] for s, z in scales] for k in range(k0, k1 + 1)]
        b.loft(rows[::-1], mat=mat, caps=(False, False), closed=False)


# ------------------------------------------------------------------ surfaces shared with the other armour sets
def head_surf():
    return body_surf([
        (4.02, 4.02, .105, .190, .110, 0, -.01), (4.10, 4.10, .160, .228, .170, 0, -.01),
        (4.20, 4.20, .196, .246, .215, 0, -.01), (4.30, 4.30, .212, .246, .240, 0, -.01),
        (4.40, 4.40, .203, .222, .240, 0, -.01), (4.48, 4.48, .158, .165, .195, 0, -.005),
        (4.525, 4.525, .092, .090, .115, 0, 0), (4.545, 4.545, .012, .012, .012, 0, .01)], n=2.3)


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


# ------------------------------------------------------------------ helm
def helm_surf():
    """Helm with room for a head with headset: 2 cm wider than head_surf, same crown."""
    return body_surf([
        (4.02, 4.02, .150, .205, .170, 0, -.01), (4.10, 4.10, .212, .238, .232, 0, -.01),
        (4.20, 4.20, .232, .252, .274, 0, -.01), (4.30, 4.30, .234, .252, .275, 0, -.01),
        (4.40, 4.40, .222, .230, .252, 0, -.01), (4.48, 4.48, .174, .174, .203, 0, -.005),
        (4.535, 4.535, .100, .098, .122, 0, 0), (4.556, 4.556, .012, .012, .012, 0, .01)], n=2.45)


def helm(b):
    H = helm_surf()
    r = SP.rings["neck"][0]
    part = [(1 - .004 / r, -.004), (1, 0), (.985, .06 * r), (.965, .12 * r)]
    with b.bone("neck"):
        loop_arc(b, "neck", part, 21, 39)
        # bayonet ring under the skull: the helm turns on it
        with b.expose(0), b.at(T(0, .02, 0) @ R("Z", -45)):
            b.lathe([(.226, 4.160), (.241, 4.160), (.245, 4.165), (.245, 4.178), (.240, 4.183), (.226, 4.183)], segs=30, mats=[DK, "steel", "steel", "steel", DK], arc=270, caps=(False, False))
    with b.bone("head"):
        SK.liner(b, wrap(H, (60, 300), 4.50, [(0, 4.28), (.16, 4.21), (.5, 4.185), (.84, 4.21), (1, 4.28)], -.0165), us=13, vs=[0, .12, .28, .5, .75, 1])
        with b.expose(.1):
            HL.rib(b, H, 4.235, 74, 286, -.0095, w=.036, h=.003, n=8, mat="gun")
            HL.rib(b, H, 4.37, 74, 286, -.0095, w=.034, h=.003, n=8, mat="gun")
            HL.cable(b, H, [(200, 4.20), (208, 4.30), (200, 4.42)], .005, -.010, mat="brass")
            HL.cable(b, H, [(152, 4.20), (146, 4.30), (154, 4.42)], .005, -.010, mat="rubber")
        hit(b, H, 128, 4.33, .125, .075, -40)
        # skull shell
        sheet(b, wrap(H, (60, 300), 4.535, [(0, 4.30), (.10, 4.27), (.17, 4.205), (.5, 4.186), (.83, 4.205), (.90, 4.27), (1, 4.30)]),
              us=[0, .10, .17, .28, .40, .5, .60, .72, .83, .90, 1], vs=[0, .18, .4, .65, 1], t=.014, hem=.016, sides="B", rows="B", pitch=.085, r=.0065, bevel=.0025)
        # nape lame over the bayonet ring
        N_ = body_surf([(4.08, 4.08, .256, .25, .276, 0, .0), (4.24, 4.24, .242, .25, .262, 0, -.005)], n=2.3)
        sheet(b, wrap(N_, (104, 256), [(0, 4.215), (.5, 4.232), (1, 4.215)], [(0, 4.158), (.5, 4.126), (1, 4.158)], .006), us=7, vs=3, t=.014, hem=.014, strip="B", rows="T", pitch=.12, r=.006, bevel=.0025)
        for s in (-1, 1):       # pivot pins of the visor, carried by the skull
            b.cyl((s * .214, .035, 4.265), (s * .268, .035, 4.265), .020, segs=10, mat="steel", bevel=0)
    with b.bone("visor"):
        loop_arc(b, "neck", part, 15, 21)
        hit(b, H, -58, 4.40, .135, .070, 24)
        with b.expose(0), b.at(T(0, .02, 0) @ R("Z", 225)):
            b.lathe([(.226, 4.160), (.241, 4.160), (.245, 4.165), (.245, 4.178), (.240, 4.183), (.226, 4.183)], segs=10, mats=[DK, "steel", "steel", "steel", DK], arc=90, caps=(False, False))

        # brow visor, drawn down to the nose ridge
        def brow_off(u, v):
            return .024 + .018 * max(0, 1 - abs(u - .5) * 3.2) + .010 * v
        b.plate(wrap(H, (-84, 84), [(0, 4.475), (.5, 4.530), (1, 4.475)],
                     [(0, 4.305), (.16, 4.292), (.40, 4.300), (.5, 4.235), (.60, 4.300), (.84, 4.292), (1, 4.305)], brow_off),
                us=[0, .16, .28, .40, .5, .60, .72, .84, 1], vs=[0, .35, .7, 1], t=.016, trim=.013, bevel=.003, rise=.005, sides="B", smooth=32, inlay=False,
                rivets=[(.10, .30), (.90, .30), (.22, .74), (.78, .74)], rivet_r=.0075, rivet_mat="gun")
        SK.liner(b, wrap(H, (-80, 80), 4.50, 4.305, -.002), us=7, vs=3)
        # centre comb
        comb = [(0, -.268, 4.318), (0, -.264, 4.405), (0, -.212, 4.492), (0, -.10, 4.556), (0, .05, 4.580), (0, .165, 4.552)]
        line = bezier(comb, 4)
        b.loft([[p + V((-.015, 0, 0)), p + V((0, -.014 if i < 10 else 0, .018)), p + V((.015, 0, 0)), p + V((0, .01, -.02))] for i, p in enumerate(line)], mat=G, smooth=20)
        # eyes: two glass slits in a brass bezel, her own eyes behind them
        for s in (-1, 1):
            P = wrap(H, (s * 9, s * 52), [(0, 4.266), (1, 4.294)], [(0, 4.234), (.3, 4.230), (1, 4.258)], .002)
            b.plate(P, us=5, vs=2, t=.008, mat="glow", bevel=0, back=False, flip=s < 0)
        with b.hidden():
            b.plate(wrap(H, (-70, 70), 4.312, 4.205, -.008), us=9, vs=2, t=.006, mat="rubber", bevel=0)

        # face guard with beak ridge
        def face_off(u, v):
            k = max(0, 1 - abs(u - .5) * 3.0)
            return .014 + .040 * k * (1 - .35 * v) + .006 * math.sin(math.pi * v)
        b.plate(wrap(H, (-60, 60), [(0, 4.258), (.20, 4.236), (.40, 4.220), (.5, 4.192), (.60, 4.220), (.80, 4.236), (1, 4.258)],
                     [(0, 4.155), (.22, 4.085), (.40, 4.040), (.5, 4.010), (.60, 4.040), (.78, 4.085), (1, 4.155)], face_off),
                us=[0, .20, .32, .40, .5, .60, .68, .80, 1], vs=[0, .3, .65, 1], t=.016, trim=.011, bevel=.003, rise=.004, sides="T", smooth=28, inlay=False)
        for s in (-1, 1):
            for i in range(4):                   # breathing slots
                a = s * (22 + i * 7.5)
                p, q = H(a, 4.160 - .005 * i, .036 - .005 * i), H(a, 4.100 - .001 * i, .032 - .005 * i)
                with b.at(aim(p, q, up=p - V((0, 0, p.z)))):
                    b.box((.008, .012, (q - p).length), mat="rubber", bevel=0, center=False)
        # cheek guards on the pivots
        for s in (-1, 1):
            P = wrap(H, ((s * 50, s * 42), (s * 116, s * 98)), [(0, 4.285), (.5, 4.302), (1, 4.285)], [(0, 4.110), (.35, 4.085), (1, 4.150)], .030)
            sheet(b, P, us=[0, .35, .7, 1], vs=[0, .5, 1], t=.013, hem=.012, flip=s < 0, rows="B", pitch=.07, r=.0065, bevel=.0025)
            bearing(b, (s * .262, .035, 4.265), (s, 0, 0), .042, .024, bolts=5, nip=False, segs=16, ends=(0, 1))
            # finger tab: this is where she pushes the visor up
            with b.at(aim(H(s * 64, 4.318, .034), H(s * 64, 4.318, .2), up=(0, 0, 1))):
                b.box((.050, .012, .020), mat="steel", bevel=.002)
        # crest socket and plumes
        with b.at(T(0, -.085, 4.556) @ R("X", 20)):
            b.box((.058, .15, .052), mat="gun", bevel=.008, taper=(.62, .74))
            b.lathe([(.030, .01), (.034, .03), (.034, .052), (.026, .062)], segs=10, mat="brass")
        root = V((0, -.10, 4.585))
        plumes = [
            (0.0, [(0, -.085, 4.705), (0, -.01, 4.862), (0, .155, 4.998)], .060, (0, 1, 0)),
            (.018, [(.024, -.03, 4.685), (.055, .09, 4.80), (.100, .28, 4.900)], .056, (.55, .8, 0)),
            (-.018, [(-.024, -.03, 4.685), (-.055, .09, 4.80), (-.100, .28, 4.900)], .056, (-.55, .8, 0)),
            (.030, [(.040, .00, 4.650), (.090, .14, 4.708), (.160, .36, 4.740)], .050, (.9, .5, 0)),
            (-.030, [(-.040, .00, 4.650), (-.090, .14, 4.708), (-.160, .36, 4.740)], .050, (-.9, .5, 0))]
        for x, pts, w, sd in plumes:
            feather(b, [root + V((x * .5, 0, 0))] + pts, w, thick=.012, notches=6, n=6, side=sd)


# ------------------------------------------------------------------ torso
DOOR_A = 50.0                                   # angle of the split between chest doors and flanks
HINGE = V((.372, -.268, 0))                     # pin of the left chest door (bone chest_door_L)
BELLY = V((-.214, -.128, 0))                    # pin of the belly door


def suit_chest():
    """chest_surf with a fuller top: shoulders of a person fit below the collar."""
    return body_surf([
        (3.24, 3.24, .238, .200, .186), (3.34, 3.34, .322, .262, .235), (3.48, 3.48, .402, .330, .280),
        (3.62, 3.62, .436, .352, .300), (3.74, 3.74, .426, .318, .300), (3.84, 3.84, .385, .258, .276),
        (3.92, 3.92, .348, .225, .255)], n=2.9)


def collar_surf():
    return body_surf([(3.82, 3.82, .352, .268, .250, 0, .02), (3.92, 3.92, .340, .252, .240, 0, .02), (4.00, 4.00, .324, .240, .230, 0, .02),
                      (4.06, 4.06, .306, .232, .228, 0, .02), (4.14, 4.14, .276, .226, .226, 0, .02)], n=2.5)


def crystal_mount(b, c, w, h, d=.07, k=1.0):
    """Diamond Aether crystal in its gold frame, c = centre of the frame, facing -Y."""
    with b.at(T(*c) @ R("X", 90)):
        b.gem(w, h, d, frame=G, fw=.050 * k, fd=.050 * k)
        for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            b.rivet(T(sx * (w / 2 + .030 * k), sy * (h / 2 + .042 * k), .034 * k), .010 * k, "brass")


def neck_band(b, door=True):
    """Torso side of the neck connector with a narrow flange; its front quarter opens with the chest doors."""
    r = SP.rings["neck"][0]
    rows = [(1.085, -.030), (1.05, -.010), (1, 0), (1 + .004 / r, .004)]
    for bone, k0, k1 in (("chest_door_R", 15, 18), ("chest_door_L", 18, 21), ("spine_upper", 21, 39)) if door else ((None, 0, 24),):
        if bone:
            with b.bone(bone):
                loop_arc(b, "neck", rows, k0, k1)
        else:
            loop_arc(b, "neck", rows, k0, k1)


def throat(b):
    """Torso side of the neck for the other armour sets: bellows from their collar up to the shared ring."""
    neck_band(b, door=False)
    with b.expose(0), b.at(T(0, .02, 0)):
        b.lathe([(.196, 3.940), (.206, 3.985), (.200, 4.000), (.214, 4.030), (.207, 4.046), (.226, 4.078), (.243, 4.116), (.249, 4.122)], segs=26, mats=[DK, DK, "rubber", "rubber", "rubber", "rubber", "steel"], caps=(False, False), smooth=45)


def hang_skirts(b):
    """Front and rear skirt plates of the other armour sets go onto the hinge bones, so they give way to the legs when the hips lean."""
    for p in b.pieces:
        if p["bone"] != "pelvis":
            continue
        lo, hi = p["v"].min(0), p["v"].max(0)
        x, y, z = (lo + hi) / 2
        if abs(x) < .26 and lo[2] < 2.66 and z < 2.70 and abs(y) > .20 and max(abs(lo[0]), abs(hi[0])) < .36:
            p["bone"] = "skirt_front" if y < 0 else "skirt_back"


def neck_part(b):
    """Helm side of the neck for the other armour sets: bayonet ring and a leather seal that ends inside the skull."""
    r = SP.rings["neck"][0]
    with b.bone("neck"):
        loop_arc(b, "neck", [(1 - .004 / r, -.004), (1, 0), (.985, .06 * r), (.965, .12 * r)], 0, 24)
        with b.expose(0), b.at(T(0, .02, 0)):
            b.lathe([(.226, 4.160), (.241, 4.160), (.245, 4.165), (.245, 4.178), (.240, 4.183), (.208, 4.190), (.196, 4.206), (.180, 4.212), (.150, 4.250)], segs=26, mats=[DK, "steel", "steel", "steel", DK, "rubber", "rubber", "rubber"], caps=(False, False), smooth=40)


def bulge(a, v):
    """Pectoral plates swell like a breastplate; the same curve on both sides of the door gap."""
    u = min(1, max(0, (abs(a) - 17) / 63))
    return .006 + .034 * math.sin(math.pi * min(1, v * 1.1)) * math.sin(math.pi * u) ** .6


def span(a0, a1, f):
    """Edge function over the angle -> [(u, z)] for wrap."""
    g = pl(f)
    return [(i / 6, g(lerp(a0, a1, i / 6))) for i in range(7)]


PEC_T = [(0, 3.800), (17, 3.800), (45, 3.845), (80, 3.765)]
PEC_B = [(0, 3.425), (17, 3.420), (36, 3.395), (56, 3.470), (80, 3.560)]
RIB_T = [(0, 3.425), (24, 3.415), (47, 3.392), (69, 3.462), (92, 3.545)]
RIB_B = [(0, 3.335), (24, 3.330), (51, 3.288), (72, 3.330), (92, 3.420)]


def chest_door(b, s):
    """One leaf of the breast: pectoral, lower rib, front of the collar, frame with its seal, hinges."""
    C, K, f = suit_chest(), collar_surf(), s < 0
    a0, a1 = 1.2, DOOR_A
    with b.bone("chest_door_L" if s > 0 else "chest_door_R"):
        sheet(b, wrap(C, (s * a0, s * a1), span(a0, a1, PEC_T), span(a0, a1, PEC_B), lambda u, v: bulge(lerp(a0, a1, u), v)),
              us=[0, .2, .4, .6, .8, 1], vs=[0, .22, .5, .78, 1], t=.026, hem=.014, flip=f, rows="R", pitch=.085)
        sheet(b, wrap(C, (s * a0, s * a1), span(a0, a1, RIB_T), span(a0, a1, RIB_B), -.006), us=[0, .33, .66, 1], vs=3, t=.022, hem=.014, flip=f, rows="R", pitch=.07)
        # inner pan with pressed ribs and lines, 46 mm behind the plates
        with b.expose(.1):
            b.plate(wrap(C, (s * .6, s * a1), 3.835, 3.300, -.045), us=5, vs=[0, .25, .5, .75, 1], t=.006, mat="gun", back_mat="gun", bevel=0, flip=f, smooth=50, inlay=False)
            for z_ in (3.40, 3.56, 3.72):
                HL.rib(b, C, z_, s * 4, s * 46, -.046, w=.044, h=.014, n=5, mat="gun")
            HL.pipe(b, C, [(s * 30, 3.34), (s * 33, 3.56), (s * 28, 3.78)], .011, -.036, mat="brass")
            HL.cable(b, C, [(s * 40, 3.34), (s * 44, 3.52), (s * 39, 3.76)], .010, -.038)
            # close-outs: folded flanges between plate and pan at the free edges
            zs = linspace(3.318, 3.818, 6)
            lo, hi = [C(s * 1.4, z_, -.012) for z_ in zs], [C(s * .8, z_, -.046) for z_ in zs]
            b.loft([[a_, b_, b_ + V((s * .004, 0, 0)), a_ + V((s * .004, 0, 0))] for a_, b_ in zip(lo, hi)], mat="steel", smooth=30)
            for z_, e_ in ((3.316, .004), (3.822, -.004)):
                b.loft([[C(s * a_, z_, -.014), C(s * a_, z_, -.046), C(s * a_, z_ + e_, -.046), C(s * a_, z_ + e_, -.014)] for a_ in linspace(1.4, 49, 5)], mat="gun", smooth=30)
        # seal: a brass strip all along the free edge of the leaf
        SK.ribbon(b, [C(s * (a1 - .6), z_, -.028) for z_ in linspace(3.315, 3.825, 7)], lambda p, i: (s, -.3, 0), .016, .006, "brass")
        # front of the collar
        k0, k1 = .8, 49.0
        sheet(b, wrap(K, (s * k0, s * k1), [(0, 4.040), (.5, 4.048), (1, 4.088)], [(0, 3.806), (.5, 3.830), (1, 3.862)], .004), us=[0, .33, .66, 1], vs=[0, .5, 1], t=.020, hem=.014,
              strip="T", flip=f, rows="B", pitch=.085)
        # two hinges on one pin line, their straps reach under the pauldron
        for z_ in (3.515, 3.755):
            c = V((s * HINGE.x, HINGE.y, z_))
            d = C(s * 38, z_, .030) - C(s * 46, z_, .030)
            SK.hinge(b, c - V((0, 0, .040)), c + V((0, 0, .040)), (s * .55, -1, 0), side=d, strap=.085)


def torso(b):
    C, K, W_, Hp = suit_chest(), collar_surf(), waist_surf(), hip_surf()
    neck_band(b)
    for s in (1, -1):
        chest_door(b, s)
    # ---- chest, fixed part
    with b.bone("spine_upper"):
        hit(b, C, 152, 3.63, .160, .100, 50)
        for s in (-1, 1):
            f = s < 0
            a0 = DOOR_A + 1.4
            # wall behind the plates, its door jamb with the counter seal
            SK.liner(b, wrap(C, (s * (a0 + .6), s * 181), 3.880, 3.270, -.042), us=[0, .12, .3, .5, .7, .85, 1], vs=5, flip=f)
            SK.ribbon(b, [C(s * (a0 + .8), z_, -.040) for z_ in linspace(3.300, 3.835, 7)], lambda p, i: (-s * .8, -.6, 0), .018, .007, "gun")
            with b.expose(.1):
                for z_, e_ in ((3.38, 96), (3.53, 88), (3.68, 84)):
                    HL.rib(b, C, z_, s * 54, s * e_, -.038, w=.046, h=.014, n=4, mat="gun")
                HL.pipe(b, C, [(s * 100, 3.34), (s * 106, 3.44), (s * 104, 3.56)], .014, -.030, mat="gun")
            # outer part of the pectoral, flank plate, lower rib
            sheet(b, wrap(C, (s * a0, s * 80), span(a0, 80, PEC_T), span(a0, 80, PEC_B), lambda u, v: bulge(lerp(a0, 80, u), v)), us=[0, .35, .7, 1], vs=[0, .22, .5, .78, 1], t=.026, hem=.014,
                  flip=f, rows="L", pitch=.085)
            sheet(b, wrap(C, (s * a0, s * 92), span(a0, 92, RIB_T), span(a0, 92, RIB_B), -.006), us=[0, .5, 1], vs=3, t=.022, hem=.014, flip=f, rows="L", pitch=.07)
            sheet(b, wrap(C, (s * 92.5, s * 129), [(0, 3.545), (1, 3.66)], [(0, 3.425), (.5, 3.39), (1, 3.42)], -.004), us=4, vs=3, t=.022, hem=.014, flip=f, rows="B", pitch=.08)
            # hinge leaves on the flank
            for z_ in (3.515, 3.755):
                c = V((s * HINGE.x, HINGE.y, z_))
                d = C(s * 62, z_, .030) - C(s * 53, z_, .030)
                SK.hinge(b, c - V((0, 0, .012)), c + V((0, 0, .012)), (s * .55, -1, 0), side=d, strap=.070, n=1, r=.0125)
            # shoulder roof between collar and arm, with the two bolted lugs of the pauldron
            P = net([[(s * .322, .135, 3.945), (s * .334, 0, 3.945), (s * .306, -.120, 3.930)],
                     [(s * .374, .140, 3.896), (s * .388, 0, 3.900), (s * .356, -.158, 3.880)],
                     [(s * .414, .135, 3.836), (s * .430, -.01, 3.842), (s * .394, -.170, 3.816)]])
            sheet(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.020, hem=.014, flip=not f, rows="LR", pitch=.08)
            b.cyl((s * .44, .02, 3.80), (s * .44, .02, 3.875), .070, segs=14, mat="gun", bevel=.006)
            SK.circle(b, T(s * .44, .02, 3.846) @ T(0, 0, 0), .060, 6, SK.B2, a0=30)
            # collar, side and back
            sheet(b, wrap(K, (s * 51, s * 178), [(0, 4.090), (.35, 4.124), (.7, 4.130), (1, 4.118)], [(0, 3.876), (.3, 3.908), (1, 3.885)], .004), us=[0, .18, .36, .55, .78, 1], vs=3, t=.020, hem=.014,
                  strip="T", flip=f, rows="B", pitch=.10)
            # back plates: calm and large
            sheet(b, wrap(C, (s * 130, s * 177), [(0, 3.79), (1, 3.865)], [(0, 3.50), (.55, 3.44), (1, 3.40)], .004), us=[0, .28, .55, .8, 1], vs=[0, .33, .66, 1], t=.028, hem=.014, flip=f,
                  rows="L", pitch=.085)
            with b.expose(.1):
                HL.rib(b, C, 3.48, s * 132, s * 178, -.036, w=.046, h=.012, n=5, mat="gun")
                HL.rib(b, C, 3.68, s * 138, s * 178, -.036, w=.046, h=.012, n=5, mat="gun")
                HL.cable(b, C, [(s * 164, 3.34), (s * 172, 3.50), (s * 166, 3.74)], .010, -.034)
        with b.expose(0):
            for s in (-1, 1):                    # slewing bearing of the arm: cast housing in the flank, machined race, bolts
                with b.at(T(0, .02, 3.72) @ R("Y", 90 * s)):
                    b.lathe([(0, .388), (.206, .388), (.210, .396), (.210, .418), (.198, .424), (.190, .424), (.190, .446), (.184, .452), (.177, .452), (.172, .470)], segs=24,
                            mats=[DK, "gun", "gun", "gun", "steel", "brass", "steel", "steel", "gun"], caps=(False, False), smooth=30)
                    SK.circle(b, T(0, 0, .424), .199, 10, SK.B2)
        # spine ridge, cape rail and the two main thrusters; no tanks or pipe bundles on the back
        spine = net([[(.060, .262, 3.88), (0, .300, 3.89), (-.060, .262, 3.88)], [(.085, .318, 3.70), (0, .362, 3.70), (-.085, .318, 3.70)],
                     [(.060, .300, 3.48), (0, .345, 3.47), (-.060, .300, 3.48)], [(.030, .262, 3.33), (0, .290, 3.28), (-.030, .262, 3.33)]])
        sheet(b, spine, us=[0, .5, 1], vs=[0, .17, .3333, .5, .6667, .85, 1], t=.028, hem=.014, smooth=20, rows="LR", pitch=.11)
        yoke = net([[(.250, .262, 3.865), (.12, .318, 3.872), (0, .338, 3.875), (-.12, .318, 3.872), (-.250, .262, 3.865)],
                    [(.240, .285, 3.795), (.12, .342, 3.790), (0, .362, 3.775), (-.12, .342, 3.790), (-.240, .285, 3.795)]])
        b.plate(yoke, us=[0, .25, .5, .75, 1], vs=2, t=.026, mat=G, tmat=G, bevel=.005, smooth=20,
                rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_r=.012, rivet_mat="steel")
        for s in (-1, 1):
            SK.eye(b, (s * .205, .292, 3.872), (0, .25, 1), r=.026)
            p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
            p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
            nozzle(b, aim(p - d * .13, p), .112, .235)
            with b.at(aim(p - d * .32, p)):
                b.lathe([(.060, -.03), (.104, .02), (.110, .05), (.110, .12), (.086, .15)], segs=18, mat=IV, mats=["gun", "gun", IV, "brass"], bevel=.004)
                SK.circle(b, T(0, 0, .02) @ R("X", 180), .096, 8, SK.B1)
            # housing that grows out of the back plate
            H = net([[(s * .19, .270, 3.72), (s * .29, .285, 3.74), (s * .39, .200, 3.71)], [(s * .20, .350, 3.61), (s * .31, .385, 3.63), (s * .41, .290, 3.60)],
                     [(s * .235, .405, 3.525), (s * .33, .430, 3.515), (s * .415, .350, 3.515)]])
            sheet(b, H, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.024, hem=.014, flip=s > 0, smooth=24, rows="T", pitch=.07)
        # cape clasp on the left shoulder, outside the door
        with b.at(aim((.404, -.212, 3.826), (.470, -.36, 3.92))):
            b.lathe([(.060, -.03), (.066, 0), (.066, .012), (.056, .022), (.049, .012), (.026, .012), (.019, .030), (0, .034)], segs=18, mat=G)
            for o in E.star4(.072):
                with b.at(T(0, 0, .012)):
                    b.prism(o, .008, mat="brass", bevel=.0015, back=False)
    # ---- plate with the crystal: closes the gap of the two leaves; fire wall and crystal stay in front of the door pan
    with b.bone("hatch"):
        sheet(b, wrap(C, (-25, 25), [(0, 3.800), (.5, 3.775), (1, 3.800)], [(0, 3.470), (.25, 3.385), (.5, 3.290), (.75, 3.385), (1, 3.470)], lambda u, v: .034 + .030 * max(0, 1 - abs(u - .5) * 2)),
              us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.030, hem=.016, rim=G, smooth=24)
        crystal_mount(b, (0, -.425, 3.615), .150, .285)
        for s in (-1, 1):
            SK.hinge(b, (s * .050, -.283, 3.842), (s * .135, -.272, 3.842), (0, -.5, 1), side=(0, -.35, -1), strap=.060)
        SK.rail(b, (-.030, -.372, 3.392), (.030, -.372, 3.392), (0, -1, -.2), stand=.028, r=.007)
    with b.bone("chest_door_R"):                 # latches: the lever holds the edge of the crystal plate
        for z_ in (3.52, 3.72):
            SK.dog(b, C(-28.5, z_, .040), C(-28.5, z_, .2) - C(-28.5, z_), C(-20, z_) - C(-30, z_), L=.070)
    with b.bone("chest_door_L"):                 # gorget: lap over the gap of the collar, with the lifting lug of the leaf
        sheet(b, wrap(K, (-31, 31), [(0, 4.018), (.5, 3.990), (1, 4.018)], [(0, 3.872), (.5, 3.780), (1, 3.872)], lambda u, v: .025 + .012 * max(0, 1 - abs(u - .5) * 2.6)), us=[0, .25, .5, .75, 1], vs=3, t=.018, hem=.014, smooth=22, rows="R", pitch=.07)
    # wounds of the breast lie on the leaves (wear .56 and later)
    hit(b, C, -40, 3.60, .190, .115, 28)
    hit(b, C, 62, 3.47, .150, .085, -35)
    # ---- waist: a riveted tube of three lapped strakes, dark as the soft waist was, but stiff
    with b.bone("spine_lower"):
        for s in (-1, 1):
            for i, (z0, z1) in enumerate(((3.345, 3.225), (3.238, 3.118), (3.131, 3.010))):
                b.plate(wrap(W_, (s * 56, s * 181), [(0, z0), (1, z0)], [(0, z1), (1, z1)], .002 + .004 * i), us=[0, .2, .4, .7, 1], vs=[0, .5, 1], t=.013, mat="gun" if i == 1 else DK, bevel=.004, flip=s < 0, inlay=False)
                SK.heads(b, [aim(W_(s * a, z1 + .018, .003 + .004 * i), W_(s * a, z1 + .018, .2)) for a in range(66, 175, 18)], .0075, "steel", True)
            # stanchion beside the belly door: the load path from the ring to the chest
            b.loft([[W_(s * a, z_, o) for a, o in ((54.5, .003), (54.5, .022), (66, .024), (66, .003))] for z_ in linspace(3.010, 3.345, 5)], mat="gun", bevel=.003, smooth=30)
        with b.expose(0):
            b.lathe([(.182, 2.981), (.198, 2.981), (.198, 2.990), (.194, 2.992), (.194, 2.997), (.198, 2.999), (.198, 3.012), (.182, 3.012)], segs=36,
                    mats=["gun", "steel", "gun", "brass", "gun", "steel", "gun"], caps=(False, False), smooth=30)
            SK.circle(b, T(0, 0, 3.012), .190, 16, .0065, a0=11)
        # flare of the tube onto the ring
        b.loft([[W_(a, 3.018, -.001), W_(a, 3.008, .002), V((.201 * math.sin(math.radians(a)), -.201 * math.cos(math.radians(a)), 3.003)), V((.190 * math.sin(math.radians(a)), -.190 * math.cos(math.radians(a)), 3.016))]
                for a in linspace(55, 305, 21)], mat=DK, smooth=50)
        for i in range(4):
            with b.at(T(0, .168 + .012 * abs(i - 1.2), 3.045 + i * .082)):
                b.box((.10, .07, .060), mat="gun", bevel=.010, taper=(.8, .7))
        for z_ in (3.085, 3.215):                # two latches on her left side of the belly door
            p = W_(57.5, z_, .026)
            SK.dog(b, p, p - V((0, 0, z_)), W_(40, z_) - W_(58, z_), L=.060)
    with b.bone("belly_door"):
        # free mounting patch on the belly below the crystal diamond
        a, top, bot, off = PAD_TORSO
        sheet(b, wrap(W_, (-53, 53), [(0, 3.235), (.16, 3.265), (.5, 3.275), (.84, 3.265), (1, 3.235)], [(0, 3.030), (.5, 3.018), (1, 3.030)], .008), us=[0, .16, .33, .5, .67, .84, 1], vs=[0, .5, 1], t=.018,
              hem=.013, smooth=26)
        pad(b, wrap(W_, a, top, bot, off), t=.012, trim=.018, smooth=26, back=False)
        for z_ in (3.075, 3.205):
            SK.hinge(b, (BELLY.x, BELLY.y, z_ - .030), (BELLY.x, BELLY.y, z_ + .030), (-1, -1, 0), side=W_(-43, z_, .02) - W_(-53, z_, .02), strap=.045)
    hips(b)


def hips(b):
    """Hip casting: her feet stand on its floor between the two hip bearings; race of the slewing ring, belt, hinged skirt plates."""
    Hp = hip_surf()
    hx, hy, hz = SP.hip
    with b.bone("pelvis"):
        connector_sides(b)
        core = body_surf([(2.46, 2.46, .070, .090, .090), (2.55, 2.55, .118, .145, .140), (2.63, 2.63, .146, .182, .160), (2.668, 2.668, .156, .200, .170)], n=5.0)
        with b.expose(0):                        # the casting carries everything: it stays when the plates are gone
            b.loft([[core(a, s) for a in range(0, 360, 20)] for s in (2.46, 2.55, 2.63, 2.668)], mat="gun", bevel=.005)
            walls = body_surf([(2.66, 2.66, .160, .200, .174), (2.80, 2.80, .180, .206, .180), (2.935, 2.935, .188, .208, .186)], n=4.4)
            b.loft([[walls(a, s) for a in range(0, 360, 18)] for s in (2.665, 2.80, 2.935)], mat=DK, caps=(False, False), smooth=50)
            for s in (-1, 1):                    # bearing housings on both sides of the floor, tied to the casting by a web
                with b.at(T(s * hx, hy, 0)):
                    b.lathe([(.137, 2.758), (.147, 2.762), (.147, 2.790), (.138, 2.797), (.124, 2.836), (.050, 2.858), (0, 2.858)], segs=22, mats=["gun", "steel", "gun", "gun", "gun", "gun"], caps=(False, False), smooth=35)
                with b.at(T(s * .232, 0, 2.825)):
                    b.box((.12, .20, .090), mat="gun", bevel=.014)
                HL.rib(b, Hp, 2.80, s * 40, s * 140, -.012, w=.030, h=.008, n=6, mat="gun")
        with b.expose(0):                        # lower race of the slewing ring
            b.lathe([(.184, 2.926), (.262, 2.912), (.262, 2.920), (.200, 2.932), (.200, 2.978), (.182, 2.978)], segs=36, mats=[DK, DK, DK, "steel", "steel"], caps=(False, False), smooth=30)
        for s in (-1, 1):
            for a0, a1, o in ((27, 66, .022), (69, 112, .022), (115, 172, .034)):
                sheet(b, wrap(Hp, (s * a0, s * a1), 2.984, [(0, 2.872), (.5, 2.858), (1, 2.872)], o), us=[0, .5, 1], vs=[0, .5, 1], t=.024, hem=.014, flip=s < 0, rows="LR", pitch=.06, r=.0095)
            # groin plates
            sheet(b, wrap(Hp, (s * 30, s * 62), 2.865, [(0, 2.66), (1, 2.76)], .026), us=3, vs=3, t=.018, hem=.014, flip=s < 0)
            p, d = V(SP.thrusters["thruster_hip_L"][0]), V(SP.thrusters["thruster_hip_L"][1]).normalized()
            p, d = V((p.x * s, p.y, p.z)), V((d.x * s, d.y, d.z))
            nozzle(b, aim(p - d * .07, p), .058, .13, segs=14)
            b.cyl((s * .24, .12, 2.90), p - d * .09, .036, segs=10, mat="gun")
        # buckle with the sill of the belly door: a tread, rubbed bright
        buckle = net([[(-.135, -.262, 2.990), (0, -.300, 2.984), (.135, -.262, 2.990)], [(-.155, -.272, 2.915), (0, -.325, 2.915), (.155, -.272, 2.915)],
                      [(-.085, -.272, 2.800), (0, -.315, 2.690), (.085, -.272, 2.800)]])
        sheet(b, buckle, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.014, hem=.018, rim=G, smooth=20)
        b.pieces[-1]["armour"] = True
        b.loft([[V((x_, y_, z_)) for y_, z_ in ((yf + .014, 2.984), (yf - .004, 2.984), (yf - .004, 2.994), (yf + .014, 2.994))] for x_, yf in ((-.128, -.262), (-.064, -.284), (0, -.302), (.064, -.284), (.128, -.262))], mat="steel", bevel=.002, smooth=20)
        c = Hp(43, 2.700, .030)                  # hip step: last one before the sill, a longer bracket past the groin plate
        SK.step(b, c, (.12, -1, 0), w=.125, deep=.125)
        for s in (-1, 1):                        # grab rails beside the sill, step in front of the left hip
            SK.rail(b, (s * .190, -.262, 2.965), (s * .190, -.262, 2.885), (s * .25, -1, 0), stand=.040, r=.009)
        for s in (-1, 1):                        # hinge lugs of the skirt plates
            with b.at(T(s * .060, -.272, 2.815)):
                b.box((.030, .050, .034), mat="gun", bevel=.004)
            with b.at(T(s * .070, .236, 2.885)):
                b.box((.030, .050, .034), mat="gun", bevel=.004)
    with b.bone("skirt_front"):
        SK.hinge(b, (-.105, -.287, 2.815), (.105, -.287, 2.815), (0, -1, 0), n=5, r=.011)
        # tabard plate with lily
        tab = net([[(-.120, -.270, 2.812), (0, -.300, 2.806), (.120, -.270, 2.812)], [(-.155, -.292, 2.420), (0, -.327, 2.420), (.155, -.292, 2.420)],
                   [(-.190, -.315, 2.010), (0, -.350, 2.010), (.190, -.315, 2.010)], [(-.095, -.318, 1.895), (0, -.345, 1.800), (.095, -.318, 1.895)]])
        sheet(b, tab, us=[0, .25, .5, .75, 1], vs=[0, .18, .3333, .5, .6667, .85, 1], t=.020, hem=.020, rim=G, smooth=20, inlay=True)

        def proj(x, y):
            z = 2.175 + y
            hw = lerp(.155, .190, (2.42 - z) / .41)
            yy = lerp(-.327, -.350, (2.42 - z) / .41) + .035 * min(1, abs(x) / hw)
            n = V((.18 * (1 if x > 0 else -1 if x < 0 else 0), -1, -.06)).normalized()
            return V((x, yy, z)), n
        n0 = len(b.pieces)
        E.stamp(b, E.fleur_de_lis(), None, .34, .009, project=proj)
        for p in b.pieces[n0:]:
            p["armour"] = True         # tears together with the tabard
        b.wound(aim((.115, -.318, 2.36), (.155, -.60, 2.36), up=(0, 0, 1)), .165, .090, rot=65, late=1)
    with b.bone("skirt_back"):
        SK.hinge(b, (-.115, .252, 2.885), (.115, .252, 2.885), (0, 1, 0), n=5, r=.011)
        rear = net([[(.17, .240, 2.878), (0, .268, 2.878), (-.17, .240, 2.878)], [(.215, .290, 2.56), (0, .328, 2.56), (-.215, .290, 2.56)], [(.15, .315, 2.28), (0, .350, 2.18), (-.15, .315, 2.28)]])
        sheet(b, rear, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .75, 1], t=.020, hem=.016, smooth=20, strip="B", rows="LR", pitch=.14)


def connector_sides(b):
    """Hip connectors with a narrow flange: her boots stand between them."""
    r = SP.rings["hip"][0]
    rows = [(1.10, -.030), (1.05, -.010), (1, 0), (1 + .004 / r, .004)]
    loop_arc(b, "hip", rows, 0, 24)
    with b.mirrored():
        loop_arc(b, "hip", rows, 0, 24)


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
        SK.circle(b, T(.44, y, 3.930), .040, 4, SK.B2, a0=45)
        with b.at(T(.49, y, 3.925)):
            b.box((.20, .11, .045), mat=DK, bevel=.010)
        with b.hidden():
            ap(b, wrap(D, (-22, 202), .10, 1.0, -.080), us=9, vs=4, t=.012, mat="gun", bevel=0, back=True)
        with b.expose(.1):
            # frame ribs, two pipes and a cable between the shell and the plate
            for s_ in (.40, .60, .82):
                HL.rib(b, D, s_, 14, 172, -.074, w=.040, h=.036, n=5, mat="steel")
            HL.pipe(b, D, [(66, .30), (70, .55), (66, .92)], .013, -.040, mat="brass")
            HL.pipe(b, D, [(112, .30), (106, .55), (110, .92)], .011, -.042, mat="copper")
            HL.cable(b, D, [(44, .36), (86, .50), (98, .70), (140, .84)], .010, -.034, n=1)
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
        ap(b, wrap(D, ((-62, -24), (242, 204)), .09, [(0, .70), (.18, .88), (.36, .98), (.5, 1.06), (.64, .98), (.82, .88), (1, .70)]),
                us=[0, .09, .18, .27, .36, .5, .64, .73, .82, .91, 1], vs=[0, .2, .42, .68, 1], t=.030, trim=.026, bevel=.005,
                rivets=[(.10, .70), (.27, .82), (.42, .84), (.58, .84), (.73, .82), (.90, .70)], rivet_r=.013)
        # raised fan plate towards the neck
        N_ = body_surf([(0, 3.86, .272, .290, .290, x + .035, y), (1, 4.130, .250, .210, .210, x + .035, y)], n=2.2)
        ap(b, wrap(N_, (322, 218), [(0, .42), (.25, .80), (.5, 1.0), (.75, .80), (1, .42)], 0.02), us=[0, .125, .25, .375, .5, .625, .75, .875, 1],
                vs=[0, .5, 1], t=.024, trim=.022, bevel=.004, sides="TLR", flip=True, rivets=[(.25, .55), (.75, .55)], rivet_r=.011)
        # centre ridge
        ridge = [D(90, s, .012) for s in (.12, .2, .32, .45, .6, .75, .9, 1.0)]
        b.loft([[p + V((0, -.030 * w, 0)), p + V((.016, 0, .012)), p + V((0, .030 * w, 0)), p + V((-.02, 0, -.01))]
                for p, w in zip(ridge, (.5, .8, 1, 1, 1, .9, .7, .15))], mat=IV, smooth=20)
        b.pieces[-1]["armour"] = True
        SK.eye(b, D(64, .17, .010), D(64, .17, .2) - D(64, .17), (0, 1, 0))          # lifting eye: the shoulder comes off with the crane
        # lames
        for i, (s0, s1, o) in enumerate(((.92, 1.30, -.030), (1.20, 1.58, -.048))):
            if i and b.matrix.determinant() > 0:
                continue               # left: one lame less, the trophy on the upper arm hangs below
            ap(b, wrap(D, (4 + 8 * i, 176 - 8 * i), s0, [(0, s1 - .14), (.25, s1 - .03), (.5, s1 + .05), (.75, s1 - .03), (1, s1 - .14)],
                         lambda u, v, o=o: o + .034 * v),
                    us=[0, .125, .25, .375, .5, .625, .75, .875, 1], vs=[0, .4, .75, 1], t=.024, trim=.016, tmat="brass", inlay=False, sides="B", bevel=.004,
                    rivets=[(.10, .40), (.37, .46), (.63, .46), (.90, .40)], rivet_r=.011)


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
            ap(b, wrap(U, (18, 176), [(0, 3.50), (.5, 3.56), (1, 3.50)], [(0, 3.26), (.35, 3.22), (.6, 3.17), (1, 3.27)]),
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
            ap(b, wrap(U, (196, 340), [(0, 3.43), (1, 3.43)], [(0, 3.27), (.5, 3.24), (1, 3.27)], -.014), us=[0, .33, .66, 1], vs=3, t=.018,
                    mat="gun", bevel=.005)
            # biceps ram: barrel in a bracket of the upper arm, rod on the crank of the forearm
            p_, q_ = V(SP.rams["elbow"][1]), V(SP.rams["elbow"][2])
            SK.clevis(b, p_, (1, 0, 0), (x, y - .060, p_.z + .010), .026, .040)
            b.hose([(x - .05, y + .10, 3.40), (x - .09, y + .14, 3.22), (x - .04, y + .12, 3.02)], .018, segs=6, mat="rubber", ribs=.03)
            # fork
            for s in (-1, 1):
                with b.at(T(x + s * .088, y, ez + .055)):
                    b.box((.028, .110, .19), mat="gun", bevel=.008, taper=(1, .8))
        with b.bone("forearm.L"):
            bearing(b, (x, y, ez), (1, 0, 0), .088, .236, mat=DK, bolts=6, segs=20)
            SK.clevis(b, q_, (1, 0, 0), (x, y - .050, q_.z), .024, .040)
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
            ap(b, wrap(F, (52, 214), [(0, 3.10), (.3, 3.20), (.55, 3.285), (.8, 3.20), (1, 3.10)], [(0, 2.99), (.55, 2.93), (1, 2.99)],
                         lambda u, v: .030 + .035 * (1 - v) * math.sin(math.pi * u)),
                    us=[0, .15, .3, .55, .8, .9, 1], vs=[0, .33, .66, 1], t=.024, trim=.020, bevel=.004, smooth=26,
                    rivets=[(.16, .72), (.55, .75), (.88, .72)], rivet_r=.011)
            # vambrace: outer shell and inner shell
            right = b.matrix.determinant() < 0
            ap(b, wrap(F, (6, 190), [(0, 3.005), (.3, 2.985), (.55, 2.955), (.8, 2.985), (1, 3.005)], [(0, 2.66), (.3, 2.635), (.5, 2.60), (.7, 2.635), (1, 2.66)], .010),
                    us=[0, .15, .3, .42, .55, .68, .8, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, bevel=.004,
                    rivets=[(.08, .2), (.08, .8), (.92, .2), (.92, .8), (.5, .84)], rivet_r=.011)
            ap(b, wrap(F, (196, 360), [(0, 2.985), (.5, 2.94), (1, 2.985)], [(0, 2.67), (.5, 2.65), (1, 2.67)], -.006),
                    us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1], t=.022, trim=.018, bevel=.004)
            # raised forearm blade (the right arm carries the trophy seat there)
            P = net([[F(70, 2.93, .030), F(92, 2.95, .050), F(114, 2.93, .030)], [F(66, 2.80, .030), F(92, 2.79, .056), F(118, 2.80, .030)],
                     [F(82, 2.67, .024), F(92, 2.62, .034), F(102, 2.67, .024)]])
            if not right:
                ap(b, P, us=[0, .5, 1], vs=[0, .5, 1], t=.020, trim=.014, bevel=.003, smooth=20, rise=.005)
            if right:
                hit(b, F, 4, 2.84, .165, .085, 62)
                hit(b, U, 60, 3.33, .130, .080, -30)
            else:
                hit(b, F, 48, 2.84, .175, .100, 40)
                hit(b, F, 150, 3.10, .110, .070, -20)
            # cuff
            ap(b, wrap(F, (-4, 352), 2.615, [(0, 2.52), (.27, 2.475), (.5, 2.52), (.77, 2.50), (1, 2.52)], lambda u, v: .004 + .022 * v), us=linspace(0, 1, 13), vs=3, t=.022,
                    trim=.014, tmat="brass", inlay=False, sides="B", bevel=.004, rivets=[(.02, .4), (.27, .4), (.52, .4), (.77, .4)], rivet_r=.010)
        with b.bone("ram_elbow.L"):
            SK.ram_barrel(b, p_, q_, .030)
        with b.bone("rod_elbow.L"):
            SK.ram_rod(b, q_, p_, .030)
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
            ap(b, wrap(Q, (-78, 96), [(0, 2.40), (.35, 2.50), (1, 2.42)], [(0, 1.985), (.22, 1.93), (.45, 1.90), (.72, 1.94), (1, 1.90)],
                         lambda u, v: .008 + .012 * max(0, 1 - abs(u - .45) * 3)),
                    us=[0, .12, .28, .45, .60, .72, .86, 1], vs=[0, .25, .5, .75, 1], t=.030, trim=.024, bevel=.005, smooth=30,
                    rivets=[(.10, .86), (.90, .86), (.90, .2), (.45, .86)], rivet_r=.013)
            # rear cuisse
            ap(b, wrap(Q, (104, 262), [(0, 2.34), (.5, 2.30), (1, 2.34)], [(0, 1.98), (.5, 1.94), (1, 1.98)], -.012), us=[0, .2, .4, .6, .8, 1],
                    vs=[0, .33, .66, 1], t=.026, trim=.020, bevel=.004, rivets=[(.12, .5), (.88, .5)], rivet_r=.012)
            for s in (-1, 1):
                with b.at(T(hx + s * .108, hy, kz + .07)):
                    b.box((.034, .150, .26), mat="gun", bevel=.010, taper=(1, .8))
            # knee ram behind the joint: barrel on the thigh, rod on the crank of the shin; hose with slack beside it
            p_, q_ = V(SP.rams["knee"][1]), V(SP.rams["knee"][2])
            SK.clevis(b, p_, (1, 0, 0), (hx, hy + .070, p_.z + .012), .032, .050)
            b.hose([(hx - .070, hy + .085, 2.06), (hx - .085, hy + .16, 1.90), (hx - .075, hy + .15, 1.74), (hx - .060, hy + .075, 1.66)], .015, segs=6, mat="rubber", ribs=.045, n=4)
            # tassets: three overlapping hip plates at the outer front
            TS = body_surf([(2.96, 2.96, .245, .255, .250, hx - .062, hy), (2.70, 2.70, .285, .295, .285, hx - .052, hy),
                            (2.40, 2.40, .315, .325, .310, hx - .038, hy), (2.04, 2.04, .325, .335, .315, hx - .026, hy)], n=2.7)
            ap(b, wrap(TS, (14, 78), [(0, 2.64), (1, 2.66)], [(0, 2.20), (.42, 2.10), (1, 2.24)], .0), us=[0, .2, .42, .7, 1], vs=[0, .3, .65, 1],
                    t=.026, trim=.024, bevel=.005, rivets=[(.14, .84), (.86, .84)], rivet_r=.012)
            ap(b, wrap(TS, (62, 138), [(0, 2.68), (1, 2.66)], [(0, 2.26), (.5, 2.14), (1, 2.24)], .018), us=[0, .25, .5, .75, 1], vs=[0, .3, .65, 1],
                    t=.026, trim=.024, bevel=.005, rivets=[(.14, .84), (.86, .84)], rivet_r=.012)
            ap(b, wrap(TS, (8, 132), 2.88, [(0, 2.59), (.30, 2.53), (.52, 2.75), (.64, 2.76), (.84, 2.53), (1, 2.59)], .036), us=[0, .15, .30, .42, .52, .64, .74, .84, 1],
                    vs=[0, .33, .66, 1], t=.028, trim=.024, bevel=.005, rivets=[(.08, .2), (.30, .2), (.58, .25), (.84, .2), (.30, .74), (.84, .74)], rivet_r=.012)
            # hip pin: runs through the ball and carries the hip plates on its outer end
            b.cyl((hx + .10, hy, 2.66), (hx + .235, hy, 2.66), .048, segs=12, mat="steel", bevel=0)
            bearing(b, (hx + .252, hy, 2.66), (1, 0, 0), .070, .050, bolts=6, segs=18, ends=(0, 1))
            b.cyl((hx + .08, hy - .05, 2.56), (hx + .225, hy - .09, 2.78), .020, segs=8, mat="gun", bevel=0)
            b.cyl((hx + .08, hy + .06, 2.56), (hx + .225, hy + .10, 2.78), .020, segs=8, mat="gun", bevel=0)
        with b.bone("shin.L"):
            bearing(b, (hx, hy, kz), (1, 0, 0), .116, .312, mat=DK, bolts=8, segs=24)
            SK.clevis(b, q_, (1, 0, 0), (hx, hy + .060, q_.z - .006), .030, .050)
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
            ap(b, wrap(K, ((-88, -60), (88, 60)), [(0, 1.800), (.18, 1.790), (.36, 1.660), (.5, 1.635), (.64, 1.660), (.82, 1.790), (1, 1.800)],
                         [(0, 1.36), (.18, 1.33), (.36, 1.225), (.5, 1.120), (.64, 1.225), (.82, 1.33), (1, 1.36)],
                         lambda u, v: .012 + .042 * max(0, 1 - abs(u - .5) * 2.4) + .02 * (1 - v)),
                    us=[0, .09, .18, .27, .36, .5, .64, .73, .82, .91, 1], vs=[0, .25, .5, .75, 1], t=.032, trim=.024, bevel=.005, smooth=24,
                    rivets=[(.13, .14), (.87, .14), (.13, .78), (.87, .78)], rivet_r=.013)
            # shin plates
            N_ = shin_surf(hx, hy)
            # front and outer side are one plate that carries the trophy seat; the calf plate closes the back
            c = 72 / 210
            ap(b, wrap(N_, (-72, 138), [(0, 1.26), (c, 1.30), (.68, 1.275), (1, 1.25)], [(0, .68), (.17, .66), (c, .70), (.52, .66), (.80, .665), (1, .70)],
                         lambda u, v: .008 + .022 * max(0, 1 - abs(u - c) * 3.8)),
                    us=[0, .11, .227, c, .457, .56, .66, .77, .89, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, bevel=.004, smooth=24,
                    rivets=[(.07, .9), (.93, .9), (.93, .08)], rivet_r=.012)
            ap(b, wrap(N_, (146, 274), [(0, 1.235), (.28, 1.27), (.63, 1.24), (1, 1.16)], [(0, .68), (.28, .66), (1, .74)], .004), us=[0, .14, .28, .45, .63, .82, 1],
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
                z_ = 1.155 if s > 0 else .775        # calf plate: hinged on the outer side, two clasps on the inner side
                c = N_(141.5, z_, .012)
                SK.hinge(b, c - V((0, 0, .032)), c + V((0, 0, .032)), c - V((hx, hy, c.z)), side=N_(152, z_, .012) - c, strap=.050)
                c = N_(-79, z_ - .02, .014)
                SK.dog(b, c, c - V((hx, hy, c.z)), N_(-92, z_ - .02, .014) - c, L=.060)
            # flared ankle lames
            for i, (z0, z1, o) in enumerate(((.715, .555, .004), (.585, .372, .022))):
                ap(b, wrap(N_, (-128, 128), z0, [(0, z1 + .05), (.25, z1 + .03), (.5, z1 - .035), (.75, z1 + .03), (1, z1 + .05)],
                             lambda u, v, o=o: o + .030 * v + .012 * max(0, 1 - abs(u - .5) * 4)),
                        us=[0, .12, .25, .38, .5, .62, .75, .88, 1], vs=[0, .5, 1], t=.022, trim=.014, tmat="brass" if i else IV, inlay=False, sides="B", bevel=.004, smooth=28,
                        rivets=[(.10, .4), (.90, .4)], rivet_r=.011)
            if b.matrix.determinant() > 0:       # way up: one-foot steps beside the tabard, .31 to .37 m apart, then the hip step and the sill
                for z_ in (.640, .950, 1.260):
                    c = N_(-17, z_, .026 if z_ > .7 else .040)
                    SK.step(b, c, c - V((hx, hy, c.z)), w=.125, deep=.090)
                c = K(-17, 1.580, .056)
                SK.step(b, c, c - V((hx, hy, c.z)), w=.125, deep=.090)
        with b.bone("thigh.L"):
            if b.matrix.determinant() > 0:
                c = Q(-20, 1.955, .020)
                SK.step(b, c, c - V((hx, hy, c.z)), w=.125, deep=.090)
                c = Q(-20, 2.325, .020)
                SK.step(b, c, c - V((hx, hy, c.z)), w=.125, deep=.090)
        with b.bone("ram_knee.L"):
            SK.ram_barrel(b, p_, q_, .036)
        with b.bone("rod_knee.L"):
            SK.ram_rod(b, q_, p_, .036)
    with b.at(SP.foot_matrix()):
        sabaton(b, 1.0, W=.188, heel=.215, toe=-.585, top=.480, lames=3)


# ------------------------------------------------------------------ inside of the suit
def suit_inner(b):
    """What is seen when the suit stands open: lining, padded back, harness, follower sleeves, foot plates, gauges, lamp.

    A mesh of its own that the game hides while the suit is closed. Everything that holds her (pad, harness, cuffs, grips,
    foot plates) is built with `touch`; only the rest has to keep its distance (suit_fit.py).
    """
    C, K, W_, H = suit_chest(), collar_surf(), waist_surf(), helm_surf()
    UP = V((0, 0, 1))

    def touch(n0):
        for p in b.pieces[n0:]:
            p["touch"] = True

    def lining(P, us, vs, mat="harness", flip=False):
        b.plate(P, us=us, vs=vs, t=.003, mat=mat, bevel=0, back=False, walls="", flip=flip, smooth=60, inlay=False)

    def dial(p, n, r, needle):
        with b.at(aim(p, V(p) + V(n), up=(0, 0, 1))):
            b.lathe([(r * 1.16, -.012), (r * 1.16, .008), (r * .96, .012), (r * .94, .004), (0, .004)], segs=14, mats=["gun", "brass", "brass", "bone"], caps=(False, False), smooth=40)
            with b.at(R("Z", needle), T(0, r * .30, .0062)):
                b.box((.004, r * 1.1, .002), mat="dark", bevel=0)
    with b.expose(0):
        for s in (-1, 1):
            f = s < 0
            # ---- leaves: quilted leather between brass seals
            with b.bone("chest_door_L" if s > 0 else "chest_door_R"):
                P = wrap(C, (s * 3, s * 47.5), 3.815, 3.325, -.049)
                lining(P, 5, 5, "harness", flip=not f)
                for i in range(5):
                    z0 = 3.515 + i * .060
                    if i == 0:
                        continue
                    b.loft([[C(s * a, z0 + dz, o) for dz, o in ((-.027, -.048), (-.018, -.057), (.018, -.057), (.027, -.048))] for a in linspace(6, 44, 5)][::1 if s > 0 else -1], mat="saddle", smooth=75)
                for z_ in (3.330, 3.810):
                    SK.ribbon(b, [C(s * a, z_, -.050) for a in linspace(3, 47, 6)], lambda p, i: (0, 1, 0), .008, .004, "brass")
                lining(wrap(K, (s * 2, s * 48), [(0, 4.030), (1, 4.075)], 3.835, -.019), 4, 2, "saddle", flip=not f)
            # ---- fixed lining of the trunk with ribs
            with b.bone("spine_upper"):
                lining(wrap(C, (s * 53, s * 150), 3.870, 3.300, -.046), 6, 5, "harness", flip=not f)
                for a in (57, 104):
                    SK.ribbon(b, [C(s * a, z_, -.047) for z_ in linspace(3.32, 3.85, 6)], lambda p, i: (-p.x, -p.y * .6, 0), .014, .006, "gun")
                lining(wrap(K, (s * 52, s * 178), [(0, 4.080), (.4, 4.118), (1, 4.110)], 3.885, -.0172), 6, 2, "saddle", flip=not f)
            with b.bone("spine_lower"):
                lining(wrap(W_, (s * 57, s * 180), 3.335, 3.020, -.014), 6, 3, "harness", flip=not f)
                for z_ in (3.07, 3.28):
                    SK.ribbon(b, [W_(s * a, z_, -.015) for a in linspace(58, 180, 7)], lambda p, i: (-p.x, -p.y, 0), .010, .004, "gun")
            with b.bone("pelvis"):
                S_ = body_surf([(2.66, 2.66, .158, .198, .172), (2.80, 2.80, .178, .204, .178), (2.935, 2.935, .186, .206, .184)], n=4.4)
                lining(wrap(S_, (s * 0, s * 180), 2.934, 2.800, 0), [0, .12, .2, .26, .36, .5, .64, .74, .8, .88, 1], 2, "harness", flip=not f)
                lining(wrap(S_, (s * 0, s * 180), 2.800, 2.672, 0), [0, .12, .2, .26, .36, .5, .64, .74, .8, .88, 1], 2, "gun", flip=not f)
        with b.bone("head"):
            lining(wrap(H, (63, 297), 4.50, [(0, 4.285), (.17, 4.215), (.5, 4.195), (.83, 4.215), (1, 4.285)], -.0175), 13, [0, .12, .28, .5, .75, 1], "saddle", flip=True)
        with b.bone("visor"):
            lining(wrap(H, (-74, 74), 4.49, 4.310, -.006), 7, 3, "harness", flip=True)
            lining(wrap(H, (-54, 54), 4.215, [(0, 4.16), (.3, 4.09), (.5, 4.06), (.7, 4.09), (1, 4.16)], -.002), 7, 2, "harness", flip=True)
            b.tube([H(a, 4.415, -.012) for a in linspace(-66, 66, 8)], .010, segs=6, mat="saddle")
            b.pieces[-1]["smooth"] = 80
        # ---- padded back: six channels that follow her spine
        by = smooth_fn([(3.34, .098), (3.47, .128), (3.58, .157), (3.70, .136), (3.84, .164), (3.94, .163), (4.03, .158)])
        n0 = len(b.pieces)
        with b.bone("spine_upper"):
            zs = linspace(3.345, 4.025, 8)
            lining(lambda u, v: V((lerp(-.185, .185, u), by(lerp(4.035, 3.335, v)) + .030, lerp(4.035, 3.335, v))), 2, 8, "harness")
            for i in range(6):
                x = -.1475 + i * .059
                o = .010 * (abs(i - 2.5) > 2)
                b.loft([[V((x + dx, by(z) + .030 - d * (.5 if z in (zs[0], zs[-1]) else 1) - (o if d else 0), z)) for dx, d in ((-.028, 0), (-.020, .016), (0, .023), (.020, .016), (.028, 0))] for z in zs], mat="saddle", smooth=70)
            for z in (3.36, 4.01):
                SK.ribbon(b, [(x, by(z) + .006, z) for x in linspace(-.188, .188, 5)], lambda p, i: (0, -1, 0), .010, .004, "brass")
        # ---- shoulder bars with buckle: swing up with the bone `harness`
        with b.bone("harness"):
            for s in (-1, 1):
                line = bezier([(s * .118, .168, 4.030), (s * .138, .130, 4.128), (s * .152, .040, 4.158), (s * .146, -.050, 4.128), (s * .122, -.128, 4.020), (s * .094, -.160, 3.915), (s * .034, -.172, 3.820)], 3)
                c = V((0, 0, 3.98))
                SK.ribbon(b, line, lambda p, i: p - c, .017, .013, "saddle", smooth=40)
                SK.ribbon(b, [p + (p - c).normalized() * .0135 for p in line], lambda p, i: p - c, .008, .004, "steel", smooth=40)
            b.cyl((-.150, .168, 4.030), (.150, .168, 4.030), .010, segs=8, mat="steel", bevel=0)
            with b.at(aim((0, -.172, 3.812), (0, -.3, 3.812), up=(0, 0, 1))):
                b.lathe([(.040, -.006), (.040, .008), (.031, .013), (.028, .008), (0, .008)], segs=12, mats=["gun", "brass", "brass", "steel"], caps=(True, False), smooth=40)
                with b.at(T(0, 0, .010)):
                    b.box((.014, .050, .006), mat="crimson", bevel=0)
        # ---- follower sleeves: light frames that take over the movement of arms and legs
        grip, axis = V((.229, -.147, 3.579)), V((-.387, -.441, .81)).normalized()
        elbow, wrist = V((.214, -.036, 3.829)), V((.264, -.106, 3.617))
        knee, foot, sole = V((.078, -.050, 3.183)), V((.066, .042, 2.784)), V((.068, -.018, 2.692))

        def side():
            fore = (wrist - elbow).normalized()
            with b.bone("spine_upper"):
                disc = V((.352, -.045, 3.770))
                bearing(b, (.366, .050, 3.842), (1, 0, 0), .024, .022, bolts=0, nip=False, segs=12, ends=(1, 0))
                SK.ribbon(b, [(.354, .050, 3.842), (.354, .010, 3.800), disc], lambda p, i: (1, 0, 0), .011, .007, "steel")
                bearing(b, disc, (1, 0, 0), .020, .020, bolts=0, nip=False, segs=12, ends=(1, 0))
                end = V((.338, -.118, 3.640))
                SK.ribbon(b, [disc, (.352, -.085, 3.700), end], lambda p, i: (1, 0, 0), .011, .007, "steel")
                SK.cuff(b, elbow.lerp(wrist, .60), fore, .080, (-.2, -1, .3), w=.050)
                SK.cuff(b, wrist - fore * .006, fore, .034, (-.2, -1, .3), w=.034, pad=.007)
                a, e = grip - axis * .066, grip + axis * .060
                b.tube(bezier([end, (.322, -.140, 3.560), (.285, -.132, 3.516), a], 4), .0075, segs=6, mat="steel")
                b.pieces[-1]["smooth"] = 80
                b.cyl(a, e, .0145, segs=8, mat="leather", bevel=0)
                b.cyl(e, e + axis * .014, .018, segs=8, mat="brass", bevel=0)
                b.cyl(a - axis * .006, a, .019, segs=8, mat="brass", bevel=0)
            with b.bone("pelvis"):                # foot plate between two rails, toe strap, shin bar with a cuff round the boot
                with b.at(T(sole.x, -.026, 2.682)):
                    b.box((.108, .290, .012), mat="gun", bevel=.003)
                    for i in range(6):
                        with b.at(T(0, -.120 + i * .048, .0075)):
                            b.box((.088, .012, .004), mat="steel", bevel=0)
                for x in (-.056, .056):
                    b.cyl((sole.x + x, -.168, 2.696), (sole.x + x, .112, 2.696), .006, segs=6, mat="brass", bevel=0)
                SK.ribbon(b, [(sole.x - .056, -.085, 2.700), (sole.x - .050, -.082, 2.760), (sole.x - .018, -.078, 2.795), (sole.x + .020, -.078, 2.795), (sole.x + .052, -.082, 2.760), (sole.x + .056, -.085, 2.700)],
                          lambda p, i: (p.x - sole.x, 0, p.z - 2.72), .016, .004, "harness")
                bearing(b, (.140, .036, 2.800), (1, 0, 0), .017, .014, bolts=0, nip=False, segs=10, ends=(1, 0))
                SK.ribbon(b, [(sole.x + .060, .036, 2.696), (.136, .036, 2.750), (.138, .036, 2.800), (.146, -.005, 2.960), (.152, -.045, 3.170)], lambda p, i: (1, 0, 0), .010, .006, "steel")
                SK.cuff(b, knee.lerp(foot, .36), (foot - knee).normalized(), .066, (-.45, -1, 0), w=.056, gap=120, pad=.008)
            with b.bone("spine_lower"):
                bearing(b, (.158, -.045, 3.180), (1, 0, 0), .018, .016, bolts=0, nip=False, segs=10, ends=(1, 0))
                SK.ribbon(b, [(.158, -.045, 3.180), (.172, -.020, 3.260), (.205, .010, 3.330)], lambda p, i: (1, 0, 0), .010, .006, "steel")
        side()
        with b.mirrored():
            side()
        touch(n0)
        # ---- three gauges on the left leaf, lamp on the right one
        with b.bone("chest_door_L"):
            for a, r, nd in ((14, .027, 40), (26, .027, -25), (37.5, .024, 75)):
                p = C(a, 3.452, -.052)
                dial(p, C(a, 3.452, -.2) - p + V((0, 0, .05)), r, nd)
        with b.bone("chest_door_R"):
            p = C(-34, 3.415, -.052)
            with b.at(aim(p, V((-.02, -.02, 3.60)))):
                b.lathe([(.016, -.004), (.030, .012), (.034, .030), (.034, .036), (.028, .036)], segs=12, mats=["gun", "gun", "brass", "brass"], caps=(True, False), smooth=40)
                b.lathe([(.028, .032), (.018, .040), (0, .043)], segs=10, mat="glass", caps=(False, False), smooth=70)


EXTRAS = {"torso/default_inner": (suit_inner, False)}


# ------------------------------------------------------------------ cape
def cape(b):
    """Cape from the clasp on the left collarbone, gathered between the thrusters, wide below them."""
    top = smooth_fn([(0, -.150, .392, 3.845), (.25, -.02, .408, 3.862), (.50, .12, .400, 3.885), (.70, .250, .330, 3.945),
                     (.85, .318, .285, 3.938), (1, .376, .216, 3.908)])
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
    # end of the cloth over the left shoulder to the clasp: a folded band outside the shell, clear of the chest door
    mid_ = smooth_fn([(0, .352, .262, 3.925), (.35, .378, .110, 3.945), (.7, .396, -.070, 3.912), (1, .406, -.206, 3.842)])

    def S(u, v):
        p = V(mid_(v))
        w = lerp(.052, .030, v)
        return p + V((lerp(-w, w, u), 0, lerp(.022, -.020, u) + .008 * math.sin(u * 9.4) * (1 - .5 * v)))
    b.plate(S, us=7, vs=8, t=.008, trim=.010, rise=.002, mat="cloth_red", tmat=G, back_mat="cloth_red", sides="LR", bevel=0, smooth=80, flip=True)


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
