"""Guns of the enemy army: siege cannon (ENM-CANNON) and catwalk turret (ENM-TURRET).

Style: brass and dark iron of art/concept/scale-reference-airship.png. Both aim towards -Y at rest.

siege_cannon    root (emplacement) > turret (turns about Z) > pitch (trunnion, turns about X)
                > recoil (barrel, slides back along its own -Y axis, 0.55 m) > socket_muzzle
                Pitch range free of collisions: -10 to +15 degrees, at any recoil.
catwalk_turret  root (clamp foot) > turret > pitch > recoil_L, recoil_R (0.16 m) > socket_muzzle_L/_R
Bones pitch and recoil point along the barrel (bone Y), so recoil = a move along bone -Y.
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset
from aegis.geo import R, S, T, aim, bezier, lerp, linspace, net
from lowpoly import RUNE, along, block, box4, core, disc, frame, rod, rune, shell, sides, stud, worn


def turn(cx, cz, pts):
    """(radius, y) profile of a barrel, listed front to back, for a lathe along the Y axis."""
    return pts


def barrel(b, x, z, prof, mats, segs=14, smooth=35, bevel=0.0):
    """Revolve [(radius, y), ...] about the line x, z; listed from the muzzle (-Y) to the breech."""
    with b.at(T(x, 0, z) @ R("X", -90)):
        return b.lathe(prof, segs=segs, mats=mats, caps=(False, True), smooth=smooth, bevel=bevel, angle=50)


# ------------------------------------------------------------------ siege cannon
TZ, PZ = .66, 2.30           # slewing ring, trunnion height


def cannon_base(b):
    # octagonal plinth with a brass rim
    def octa(r, z, c=.42):
        return [V((x, y, z)) for x, y in ((-r + c * r, -r), (r - c * r, -r), (r, -r + c * r), (r, r - c * r), (r - c * r, r), (-r + c * r, r), (-r, r - c * r), (-r, -r + c * r))]
    pc = b.loft([octa(1.30, .16), octa(1.34, .20), octa(1.34, .30), octa(1.24, .34), octa(1.16, .50), octa(1.10, .53), octa(.95, .53)], mats=["gun", "iron", "brass", "iron", "gun", "dark"],
                caps=(True, True), smooth=20)
    worn(pc, list(range(0, 8)) + list(range(16, 24)) + list(range(32, 40)))
    for k in range(8):
        a = math.radians(45 * k)
        q = V((math.sin(a), -math.cos(a), 0))
        d = 1.20 if k % 2 == 0 else 1.20 * .58 * math.sqrt(2) * 1.13
        for s in (-.34, .34):
            p = q * (1.205 if k % 2 == 0 else 1.345) + V((math.cos(a), math.sin(a), 0)) * s * .8 + V((0, 0, .42))
            stud(b, aim(p, p + q + V((0, 0, .5))), .030, "brass", 6)
    # four outriggers on round pads like the landing feet of the airship
    for k in range(4):
        with b.at(R("Z", 45 + 90 * k)):
            block(b, [(1.05, .17, .13, .15, .03), (1.72, .11, .08, .10, .025)][::1], "iron") if False else None
            secs = [(-1.10, [(-.18, .18), (.18, .18), (.18, .44), (-.18, .44)]), (-1.78, [(-.11, .20), (.11, .20), (.11, .34), (-.11, .34)])]
            pc = along(b, secs, "iron")
            rod(b, (0, -1.72, .12), (0, -1.72, .48), .060, "gun", 8)
            with b.at(T(0, -1.72, 0)):
                b.lathe([(.30, 0), (.30, .045), (.22, .085), (.12, .12), (.10, .17)], segs=12, mats=["brass", "brass", "gun", "brass"], caps=(False, True), smooth=25)
                b.lathe([(.085, .44), (.085, .50), (.05, .53)], segs=8, mats=["brass", "brass"], caps=(False, True))
                for s in (-1, 1):        # spindle handle
                    rod(b, (0, 0, .485), (s * .17, 0, .485), .016, "brass", 5)
            b.piston((0, -1.20, .46), (0, -1.60, .32), r=.045, segs=8)
    # slewing ring with teeth
    b.lathe([(.98, .52), (.98, .60), (.90, .62)], segs=28, mats=["brass", "brass"], caps=(False, False), smooth=20)
    for k in range(28):
        with b.at(R("Z", 360 / 28 * k) @ T(.99, 0, .56)):
            box4(b, [(-.036, .035, .032, .032), (.036, .035, .032, .032)], "brass", caps=(False, True))


def cannon_turret(b):
    b.lathe([(.90, .60), (.94, .64), (.94, .72), (.86, .76), (0, .78)], segs=20, mats=["dark", "iron", "gun", "iron"], caps=(False, False), smooth=25)
    for k in range(10):
        a = math.radians(36 * k + 18)
        stud(b, T(.78 * math.cos(a), .78 * math.sin(a), .762), .026, "brass", 5)
    for s in sides(b):
        # cheek: thick plate with a bright border, carries the trunnion
        o = [(-.66, .74), (.74, .74), (.80, 1.15), (.34, 2.12), (.24, 2.48), (-.24, 2.48), (-.34, 2.12), (-.60, 1.35)]
        face = frame((0, 0, 1), (1, 0, 0), (.50, 0, 0))       # local x = world y, local y = up
        with b.at(face):
            b.prism([(x, y) for x, y in o], .13, mat="iron", bevel=.012)
            b.prism([(x * .72, 1.42 + (y - 1.42) * .74) for x, y in o], .150, mat="gun", bevel=.006, back=False, side_mat="iron")
            with b.at(T(0, PZ, .13)):
                b.lathe([(.25, 0), (.25, .05), (.20, .08), (.13, .08), (.13, .13), (.08, .16)], segs=14, mats=["brass", "brass", "dark", "brass", "brass"], caps=(False, True), smooth=25)
                for k in range(6):
                    a = math.radians(60 * k)
                    stud(b, T(.17 * math.cos(a), .17 * math.sin(a), .08), .020, "brass", 5)
            for x, y in ((-.48, .88), (.58, .88), (.0, .88), (.0, 1.72)):
                stud(b, T(x, y, .149), .026, "brass", 6)
        # gun shield: two sloping plates, folded at the edge
        pts = [[(.30, -.78, 3.18), (.84, -.70, 3.06), (1.14, -.30, 2.92)], [(.33, -1.02, 2.30), (.94, -.94, 2.30), (1.26, -.44, 2.30)], [(.30, -.90, 1.46), (.84, -.82, 1.52), (1.10, -.38, 1.62)]]
        shell(b, pts, "iron", "brass", trim=.045, rise=.014, t=.05, sides="LRTB", back=True, back_mat="gun", bevel=0, smooth=18)
        P = net(pts)
        for u, v in ((.1, .1), (.44, .08), (.9, .1), (.1, .9), (.44, .92), (.9, .9), (.1, .5), (.9, .5)):
            p = P(u, v)
            stud(b, aim(p, p + V((.25, -1, .05))) if u < .6 else aim(p, p + V((.8, -.6, .05))), .028, "brass", 6)
        # view slit with a glowing eye
        m = aim((.60, -.935, 2.62), (.60 + .14, -1.935, 2.62 + .27), up=(0, 0, 1))
        with b.at(m):
            b.box((.34, .13, .05), mat="gun", bevel=.010)
            with b.at(T(0, 0, .020)):
                b.box((.25, .050, .014), mat="rubber", bevel=0)
                b.box((.17, .018, .02), mat="glow_red", bevel=0)
        for z in (1.72, 2.20, 2.90):          # struts from cheek to shield
            rod(b, (.56, -.18, min(z, 2.4)), (.66, -.77 if z > 2.5 else -.86, z), .035, "gun", 6, caps=(False, False))
        # foot plates of the crew
        box4(b, [(.80, .20, .60, .52, .82, .10), (.84, .20, .60, .52, .82, .10)], "gun")
        rod(b, (1.0, .58, .84), (1.0, .58, 1.55), .022, "brass", 6)
        rod(b, (1.0, -.42, .84), (1.0, -.42, 1.55), .022, "brass", 6)
        rod(b, (1.0, -.44, 1.55), (1.0, .60, 1.55), .024, "brass", 6)
        with b.at(T(.64, .30, .86) @ R("Z", 90)):        # elevation wheel
            pass
    # lintel over the barrel
    shell(b, [[(-.30, -.78, 3.18), (.30, -.78, 3.18)], [(-.305, -.86, 2.935), (.305, -.86, 2.935)]], "iron", "brass", trim=.045, rise=.014, t=.05, sides="TB", walls="TB", back=True, back_mat="gun")
    rune(b, .15, .014, place=aim((0, -.820, 3.058), (0, -1.77, 3.37), up=(0, 0, 1)), mat="brass")
    # low boiler at the rear: stays under the breech at +20 degrees and full recoil (checked with overlap test)
    with b.at(T(0, .86, .74)):
        b.lathe([(.26, 0), (.30, .04), (.30, .11), (.285, .12), (.285, .40), (.30, .41), (.30, .48), (.26, .52), (.10, .58), (.06, .60)], segs=16,
                mats=["brass", "brass", "brass", "iron", "brass", "brass", "brass", "iron", "brass"], caps=(False, True), smooth=30)
        with b.at(T(0, .27, .26) @ R("X", -90)):          # fire door
            b.lathe([(.135, 0), (.135, .05), (.108, .065), (.095, .04), (.055, .04), (0, .042)], segs=10, mats=["brass", "brass", "dark", "rubber", "glow_gold"], caps=(False, False), smooth=20)
            for k in (-1, 0, 1):
                with b.at(T(k * .05, 0, .055)):
                    b.box((.014, .19, .020), mat="dark", bevel=0)
        b.tube(bezier([(.24, -.10, .30), (.42, -.22, .32), (.44, -.36, .60), (.44, -.50, .98)], 4), .032, segs=6, mat="brass")
    # the flue leaves the boiler sideways and climbs behind the right cheek, clear of the breech
    b.tube(bezier([(-.20, .88, 1.10), (-.56, .90, 1.10), (-.78, .88, 1.24), (-.80, .86, 1.60)], 4), .085, segs=10, mat="dark")
    with b.at(T(-.80, .86, 0)):
        b.lathe([(.085, 1.58), (.105, 1.60), (.105, 1.67), (.085, 1.69), (.085, 3.56), (.122, 3.62), (.125, 3.84), (.100, 3.85), (.075, 3.74)], segs=10,
                mats=["brass", "brass", "brass", "dark", "brass", "brass", "brass", "rubber"], caps=(False, True), smooth=30)
        b.lathe([(.088, 2.30), (.100, 2.32), (.100, 2.38), (.088, 2.40)], segs=10, mat="brass", caps=(False, False))
    for z, y in ((1.63, .52), (2.34, .20)):               # stays to the cheek
        rod(b, (-.60, y, z), (-.80, .86, z), .028, "gun", 6, caps=(False, False))


def cannon_pitch(b):
    """Cradle with sleeve, recoil cylinders and elevation arc. Everything lies around the axis z = PZ."""
    rod(b, (-.62, 0, PZ), (.62, 0, PZ), .125, "dark", 12, caps=(False, False))
    with b.at(T(0, 0, PZ)):
        def sec(w, h, c=.10):
            return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
        pc = along(b, [(.56, sec(.32, .32)), (.52, sec(.36, .36)), (.30, sec(.36, .36)), (.28, sec(.39, .39)), (.10, sec(.39, .39)), (.08, sec(.35, .35)), (-.72, sec(.270, .32)), (-.74, sec(.286, .345)),
                       (-.90, sec(.286, .345)), (-.94, sec(.262, .30))], mats=["gun", "iron", "brass", "brass", "brass", "iron", "brass", "brass", "brass"], bright=(0, 2, 4, 6, 8), smooth=20)
        for s in (-1, 1):
            for z in (-.16, .16):
                stud(b, T(s * .395, .19, z) @ R("Y", 90 * s), .026, "gun", 5)
            # recoil cylinders above the sleeve
            b.piston((s * .17, .46, .44), (s * .17, -.64, .44), r=.085, segs=10, split=.80)
            for y in (.34, -.58):
                with b.at(T(s * .17, y, .40)):
                    b.box((.22, .12, .16), mat="gun", bevel=.01)
        # elevation arc below
        pts = []
        for a in linspace(-52, 46, 9):
            t = math.radians(a)
            pts.append((math.sin(t), -math.cos(t)))
        vs, fs = [], []
        for x in (-.05, .05):
            vs += [V((x, p * .74, q * .74)) for p, q in pts] + [V((x, p * .62, q * .62)) for p, q in pts]
        n = len(pts)
        for i in range(n - 1):
            fs += [[i, i + 1, 2 * n + i + 1, 2 * n + i], [i, n + i, n + i + 1, i + 1], [2 * n + i, 2 * n + i + 1, 3 * n + i + 1, 3 * n + i]]
        b.add(vs, fs, "brass", smooth=20)
        for i in range(12):
            a = math.radians(-50 + 8.5 * i)
            with b.at(T(0, .755 * math.sin(a), -.755 * math.cos(a)) @ R("X", math.degrees(a))):
                box4(b, [(-.030, .05, .020, .020), (.025, .05, .030, .030)], "brass", caps=(True, False))


def cannon_barrel(b):
    Y = [(.150, -3.02), (.168, -3.06), (.262, -3.04), (.285, -2.98), (.285, -2.80), (.250, -2.74), (.205, -2.70), (.212, -2.20), (.250, -2.19), (.250, -2.08), (.216, -2.07), (.232, -1.42), (.272, -1.41), (.272, -1.27),
         (.240, -1.26), (.250, -.80), (.255, .62), (.345, .66), (.345, .92), (.300, .97), (.20, 1.02)]
    m = ["brass", "brass", "brass", "brass", "brass", "gun", "iron", "brass", "brass", "brass", "iron", "brass", "brass", "brass", "iron", "iron", "gun", "gun", "brass", "dark"]
    barrel(b, 0, PZ, Y, m, segs=16, smooth=30)
    with b.at(T(0, -2.99, PZ) @ R("X", 90)):       # bore
        b.lathe([(.150, .03), (.145, -.35), (0, -.40)], segs=16, mats=["rubber", "rubber"], caps=(False, False))
    for k in range(8):                             # muzzle brake slots
        a = math.radians(45 * k + 22.5)
        p = V((math.cos(a), 0, math.sin(a)))
        with b.at(aim(V((0, -2.89, PZ)) + p * .276, V((0, -2.89, PZ)) + p, up=(0, -1, 0))):
            b.box((.060, .11, .022), mat="rubber", bevel=0)
    # breech block with glowing vents and handle
    with b.at(T(0, .78, PZ)):
        b.box((.50, .22, .50), mat="gun", bevel=.03)
        for s in (-1, 1):
            for z in (-.10, 0, .10):
                with b.at(T(s * .250, 0, z)):
                    b.box((.02, .10, .034), mat="rubber", bevel=0)
                    b.box((.024, .075, .012), mat="glow_gold", bevel=0)
    rod(b, (.20, 1.0, PZ + .08), (.42, 1.06, PZ + .20), .022, "brass", 6)
    with b.at(T(.43, 1.062, PZ + .206)):
        b.lathe([(0, -.045), (.045, 0), (0, .045)], segs=6, mat="brass", caps=(False, False))


def cannon(b):
    with b.bone("root"):
        cannon_base(b)
    with b.bone("turret"):
        cannon_turret(b)
    with b.bone("pitch"):
        cannon_pitch(b)
    with b.bone("recoil"):
        cannon_barrel(b)


FWD, UP = V((0, -1, 0)), V((0, 0, 1))
CANNON_BONES = {
    "root": (V((0, 0, 0)), V((0, 0, .4)), None, FWD),
    "turret": (V((0, 0, TZ)), V((0, 0, TZ + .6)), "root", FWD),
    "pitch": (V((0, 0, PZ)), V((0, -.6, PZ)), "turret", UP),
    "recoil": (V((0, -.9, PZ)), V((0, -1.5, PZ)), "pitch", UP),
    "socket_muzzle": (V((0, -3.06, PZ)), V((0, -3.3, PZ)), "recoil", UP)}


# ------------------------------------------------------------------ catwalk turret
CT, CP, BX = .78, 1.46, .405      # slewing height, trunnion height, barrel offset


def turret_foot(b):
    """Clamp foot: a cross beam whose four claws close on the grating, driven by screw spindles."""
    block(b, [(.085, .20, .24, .24, .05), (.10, .24, .28, .28, .06), (.20, .22, .26, .26, .06), (.24, .15, .17, .17, .05)], "iron", mats=["gun", "iron", "gun"], bright=(0, 2))
    for s in sides(b):
        for f in (-1, 1):
            with b.at(R("Z", 0), T(.0, 0, 0)):
                # arm runs out from the block and bends down into a claw
                d = V((.60, f * .36, 0)).normalized()
                with b.at(frame((-d.y, d.x, 0), (0, 0, 1), (0, 0, 0))):     # local +X along d
                    pts = [(.18, .155, .060, .055), (.44, .150, .050, .050), (.56, .115, .048, .050), (.615, .030, .040, .036), (.560, -.050, .030, .020)]
                    rings = []
                    for i, (x, z, w, h) in enumerate(pts):
                        a, c = V(pts[max(i - 1, 0)][:2]), V(pts[min(i + 1, len(pts) - 1)][:2])
                        t = (c - a).normalized()
                        n = V((-t.y, t.x))
                        rings.append([V((x - n.x * h, -w, z - n.y * h)), V((x - n.x * h, w, z - n.y * h)), V((x + n.x * h, w, z + n.y * h)), V((x + n.x * h, -w, z + n.y * h))][::-1])
                    b.loft(rings, mats=["iron", "iron", "gun", "steel"], bevel=.006, angle=50, smooth=20)
                    rod(b, (.43, 0, .10), (.43, 0, .36), .020, "brass", 6)           # spindle
                    with b.at(T(.43, 0, .22)):
                        b.lathe([(.040, -.02), (.052, -.01), (.052, .02), (.030, .035)], segs=6, mat="gun", caps=(False, False), smooth=20)
                        rod(b, (0, -.095, .125), (0, .095, .125), .013, "brass", 5)
                    rod(b, (.43, 0, -.0), (.43, 0, .09), .034, "rubber", 6)
    # column with steam pipes
    b.lathe([(.155, .22), (.125, .27), (.110, .30), (.110, .62), (.150, .66), (.190, .69), (.190, .745), (.165, .765)], segs=12, mats=["brass", "brass", "iron", "gun", "brass", "brass", "dark"], caps=(False, True),
            smooth=25)
    for k in range(3):
        with b.at(R("Z", 60 + 120 * k)):
            b.piston((.19, 0, .22), (.135, 0, .66), r=.030, segs=8)
    for k in range(4):
        with b.at(R("Z", 45 + 90 * k)):
            stud(b, T(.235, 0, .205), .018, "brass", 5)


def turret_yoke(b):
    b.lathe([(.18, .77), (.205, .785), (.205, .83), (.15, .86)], segs=12, mats=["gun", "iron", "gun"], caps=(False, True), smooth=20)
    block(b, [(.84, .30, .09, .09, .03), (.90, .30, .10, .10, .03), (.95, .26, .08, .08, .03)], "iron", bright=(1,))
    for s in sides(b):
        # fork arm with a bearing
        o = [(-.10, .86), (.10, .86), (.085, 1.30), (.12, 1.40), (.12, 1.52), (.06, 1.60), (-.06, 1.60), (-.12, 1.52), (-.12, 1.40), (-.085, 1.30)]
        with b.at(frame((0, 0, 1), (1, 0, 0), (.255, 0, 0))):
            b.prism(o, .060, mat="iron", bevel=.007)
            with b.at(T(0, CP, .06)):
                b.lathe([(.085, 0), (.085, .016), (.05, .024)], segs=10, mats=["brass", "gun"], caps=(False, True))
            stud(b, T(0, 1.10, .06), .016, "brass", 5)
            stud(b, T(0, .95, .06), .016, "brass", 5)
        # ammunition drum low on the fork
        with b.at(T(.325, .20, 1.02) @ R("Y", 90)):
            b.lathe([(.05, -.05), (.155, -.045), (.165, -.03), (.165, .07), (.155, .085), (.06, .09), (.045, .11)], segs=12, mats=["gun", "brass", "iron", "brass", "gun", "brass"], caps=(True, True), smooth=25)
        rod(b, (.24, .06, .92), (.33, .18, 1.0), .03, "gun", 6)


def turret_head(b):
    """Round armoured eye pod between the barrels, brass hemisphere ring, top hatch, rear exhaust."""
    with b.at(T(0, 0, CP) @ R("X", 90)):
        # pod: lathe along -Y from the rear
        b.lathe([(.0, -.30), (.10, -.295), (.165, -.25), (.215, -.14), (.228, -.03), (.245, -.025), (.245, .035), (.228, .04), (.215, .13), (.180, .20), (.150, .225), (.135, .285), (.108, .285), (.100, .215)], segs=14,
                mats=["gun", "gun", "iron", "iron", "brass", "brass", "brass", "iron", "iron", "gun", "brass", "brass", "rubber"], caps=(False, False), smooth=32)
        b.lathe([(.104, .218), (.085, .240), (.048, .250), (.042, .256), (0, .262)], segs=14, mats=["dark", "dark", "brass", "glow_red"], caps=(False, False), smooth=40)
        for k in range(4):          # lens guard
            with b.at(R("Z", 45 + 90 * k)):
                b.box((.012, .012, .02), mat="brass", bevel=0) if False else None
        for k in range(8):
            a = 45 * k + 22
            stud(b, R("Z", a) @ T(.237, 0, .005) @ R("Y", 90), .015, "gun", 5)
    for z in (-.055, .0, .055):     # bars before the lens
        w = math.sqrt(max(.0, .118 ** 2 - z * z))
        rod(b, (-w, -.288, CP + z), (w, -.288, CP + z), .0075, "dark", 5, caps=(False, False))
    # brow plate
    shell(b, [[(-.155, .06, CP + .225), (0, .06, CP + .262), (.155, .06, CP + .225)], [(-.185, -.17, CP + .165), (0, -.19, CP + .225), (.185, -.17, CP + .165)], [(-.165, -.34, CP + .125), (0, -.38, CP + .172), (.165, -.34, CP + .125)]],
          "iron", "brass", trim=.020, rise=.006, t=.022, sides="LRTB", back=True, smooth=20)
    with b.at(T(0, .10, CP + .20)):
        b.lathe([(.075, 0), (.075, .05), (.055, .065), (.022, .07), (.020, .14), (.034, .15), (.034, .175), (.010, .20)], segs=8, mats=["brass", "brass", "gun", "brass", "brass", "brass", "brass"], caps=(False, True))
    for s in sides(b):
        # trunnion and barrel cradle
        rod(b, (.20, 0, CP), (.345, 0, CP), .052, "dark", 10)
        sec = lambda w, h, c: [(BX - w + c, CP - h), (BX + w - c, CP - h), (BX + w, CP - h + c), (BX + w, CP + h - c), (BX + w - c, CP + h), (BX - w + c, CP + h), (BX - w, CP + h - c), (BX - w, CP - h + c)]
        along(b, [(.30, sec(.060, .070, .02)), (.285, sec(.078, .088, .024)), (-.10, sec(.078, .088, .024)), (-.115, sec(.088, .098, .026)), (-.165, sec(.088, .098, .026)), (-.18, sec(.066, .074, .02))],
              mats=["gun", "iron", "brass", "brass", "gun"], bright=(0, 2, 4), smooth=20)
        stud(b, T(BX + .078, .20, CP) @ R("Y", 90), .020, "brass", 6)
        stud(b, T(BX + .078, .02, CP) @ R("Y", 90), .020, "brass", 6)
        # ammunition belt from the drum
        line = bezier([(.335, .30, 1.13), (.37, .345, 1.25), (.40, .27, 1.38), (.405, .18, CP - .07)], 3)
        for p, q in zip(line, line[1:]):
            with b.at(aim(p, q, up=(1, 0, 0))):
                box4(b, [(0, .020, .040, .040), ((q - p).length * .82, .020, .040, .040)], "brass", caps=(False, False))
        # small exhaust
        p = V((.10, .24, CP + .08))
        with b.at(aim(p, p + V((.03, .09, .10)))):
            b.lathe([(.026, -.03), (.026, .07), (.036, .075), (.036, .11), (.024, .11), (.02, .06)], segs=6, mats=["dark", "brass", "brass", "brass", "rubber"], caps=(False, True))


def turret_gun(b):
    """Left barrel with cooling rings and muzzle brake."""
    Y = [(.026, -1.14), (.052, -1.15), (.060, -1.135), (.060, -1.02), (.040, -1.00), (.034, -.95), (.034, -.72), (.056, -.715), (.056, -.685), (.040, -.68), (.040, -.61), (.060, -.605), (.060, -.570), (.044, -.565),
         (.044, -.495), (.064, -.49), (.064, -.45), (.050, -.445), (.050, -.12), (.045, .33), (.062, .335), (.062, .40), (.03, .42)]
    m = ["brass", "brass", "brass", "brass", "gun", "gun", "brass", "brass", "brass", "gun", "brass", "brass", "brass", "gun", "brass", "brass", "brass", "iron", "gun", "brass", "brass", "gun"]
    barrel(b, BX, CP, Y, m, segs=10, smooth=30)
    with b.at(T(BX, -1.14, CP) @ R("X", 90)):
        b.lathe([(.026, .0), (.024, -.12), (0, -.13)], segs=10, mat="rubber", caps=(False, False))
    for s in (-1, 1):
        with b.at(T(BX + s * .054, -1.078, CP)):
            b.box((.02, .060, .034), mat="rubber", bevel=0)
    b.piston((BX, .10, CP + .112), (BX, -.44, CP + .088), r=.022, segs=8)


def turret(b):
    with b.bone("root"):
        turret_foot(b)
    with b.bone("turret"):
        turret_yoke(b)
    with b.bone("pitch"):
        turret_head(b)
    for s in sides(b):
        with b.bone(f"recoil_{s}"):
            turret_gun(b)


def _recoil(s):
    return (V((s * BX, 0, CP)), V((s * BX, -.3, CP)), "pitch", UP)


TURRET_BONES = {
    "root": (V((0, 0, 0)), V((0, 0, .3)), None, FWD),
    "turret": (V((0, 0, CT)), V((0, 0, CT + .3)), "root", FWD),
    "pitch": (V((0, 0, CP)), V((0, -.3, CP)), "turret", UP),
    "recoil_L": _recoil(1), "recoil_R": _recoil(-1),
    "socket_muzzle_L": (V((BX, -1.15, CP)), V((BX, -1.3, CP)), "recoil_L", UP),
    "socket_muzzle_R": (V((-BX, -1.15, CP)), V((-BX, -1.3, CP)), "recoil_R", UP)}

ASSETS = {
    "siege_cannon": Asset(build=cannon, bones=CANNON_BONES, budget=8000, size=(None, None, 4.0), tol=.1, ao=.6),
    "catwalk_turret": Asset(build=turret, bones=TURRET_BONES, budget=6000, size=(None, None, 1.85), tol=.1, ao=.3),
}
