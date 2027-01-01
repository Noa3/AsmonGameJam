"""SHP-REPAIRSTATION: repair station of the hangar, a jointed arm that sprays Aether gel on a mech (about 4 m tall).

Origin on the floor under the cabinet; the arm works towards -Y (Blender) = +Z (Godot), the operator's console is on the
other side. One rig, two meshes: `station` (material machine) and `tank_gel` (glass of the gel tank, material
repair_gel_tank, drawn by repair_gel.gdshader with the same turquoise as the cartridge; fill level = gel_fill).
Bones: root (fixed), base (turret, turns about Z), arm_1 (shoulder S to elbow E), arm_2 (elbow E to wrist W),
nozzle (wrist W to the tip T), hose_1..hose_6 (hose from the gel tank along the arm, soft blended; hose_1 stays at the
tank, the others follow the part that holds the hose, so a clip only needs base, arm_1, arm_2 and nozzle).
Rest pose = at work: with the origin 2.2 m in front of Klinge's cradle the tip ends 0.1 m in front of the chest crystal.
"""
import math

from mathutils import Matrix, Vector as V

from aegis import assets as AS
from aegis import ship as SH
from aegis.assets import Asset
from aegis.geo import Build, R, T, aim, bezier, lerp, linspace
from kit import TAU, board, border, circle, face, gear, panel, rect, rod, studs

FOOT = .11                         # free height under the cabinet
W, D, TOP = 1.00, .70, .84         # cabinet: outside of the frame, top edge
BX, BY, BZ = .15, -.08, TOP + .035 # turret axis and the plate it turns on
CX, CY, CR = -.315, .10, .145      # gel tank: axis and outside of the glass
TANK = (.965, 1.500)               # glass from, to
S0 = V((BX, BY, 2.06))             # shoulder
L1, L2 = 1.36, 1.15                # upper arm, forearm
NOZ = .33                          # wrist to nozzle tip
TIP = V((BX, -1.60, 3.84))         # Klinge's chest crystal
NDIR = V((0, -.955, -.297)).normalized()
W0 = TIP - NDIR * NOZ              # wrist


def elbow(s, w, l1, l2):
    """Elbow of a two-link arm in the YZ plane, above and behind the straight line."""
    d = V((0, w.y - s.y, w.z - s.z))
    dist = d.length
    assert dist < l1 + l2 - .02, "arm too short"
    u = d / dist
    a = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
    return s + u * a + V((0, u.z, -u.y)) * math.sqrt(l1 * l1 - a * a)


E0 = elbow(S0, W0, L1, L2)


# ------------------------------------------------------------------ small parts
def dial(b, r, val=.62, segs=16, red=True):
    """Round gauge facing +Z: brass bezel, ivory face, scale and needle. val 0..1 of a 270 degree scale."""
    b.lathe([(r * 1.20, 0), (r * 1.22, r * .22), (r * 1.09, r * .34), (r * .98, r * .14)], segs=segs,
            mats=["brass", "gold", "gold"], caps=(False, False), smooth=40)
    b.add([(*p, r * .15) for p in circle(r * .99, segs)], [list(range(segs))], "ivory")
    vs, fs, ms = [], [], []

    def quad(a, r0, r1, w, z, mat):
        c, s = math.cos(a), math.sin(a)
        k = len(vs)
        vs.extend([(r0 * c + w * s, r0 * s - w * c, z), (r1 * c + w * s, r1 * s - w * c, z), (r1 * c - w * s, r1 * s + w * c, z), (r0 * c - w * s, r0 * s + w * c, z)])
        fs.append([k, k + 1, k + 2, k + 3])
        ms.append(mat)
    at = lambda q: math.radians(225 - 270 * q)
    for i in range(11):
        quad(at(i / 10), r * (.66 if i % 5 == 0 else .76), r * .90, r * (.026 if i % 5 == 0 else .016), r * .165, "dark")
    for i in range(3 if red else 0):
        quad(at(.84 + .065 * i), r * .56, r * .63, r * .075, r * .162, "crimson")
    quad(at(val), -r * .22, r * .80, r * .030, r * .20, "gun")
    b.add(vs, fs, ms)
    b.lathe([(r * .11, r * .16), (r * .09, r * .25), (0, r * .26)], segs=6, mat="brass", caps=(False, False), smooth=40)


def wheel(b, r, mat="gold", spokes=5, segs=16, stem=.05):
    """Handwheel facing +Z on its stem."""
    t = r * .13
    b.lathe([(r * .16, 0), (r * .16, stem + t), (r * .26, stem - t), (r * .26, stem + t), (0, stem + t * 1.4)], segs=6, mats=["steel", "brass", "brass", "brass"],
            caps=(False, False), smooth=30)
    b.lathe([(r - t, stem), (r, stem - t), (r + t, stem), (r, stem + t), (r - t, stem)], segs=segs, mat=mat, caps=(False, False), smooth=95)
    for i in range(spokes):
        with b.at(R("Z", 360 * i / spokes)):
            b.tube([(r * .2, 0, stem), (r - t * .6, 0, stem)], t * .55, segs=4, mat=mat, caps=(False, False))


def flange(b, p, n, r, mat="brass", segs=12, h=.018, bolts=6):
    with b.at(aim(p, V(p) + V(n))):
        b.lathe([(r, 0), (r, h), (r * .62, h * 1.1)], segs=segs, mat=mat, caps=(False, False), smooth=25)
        if bolts:
            studs(b, [((r * .82 * math.cos(TAU * i / bolts), r * .82 * math.sin(TAU * i / bolts), h), (0, 0, 1)) for i in range(bolts)], r * .11, "gold", segs=5)


def tube(b, pts, r, mat="copper", segs=8):
    b.tube(pts, r, segs=segs, mat=mat, caps=(False, False))
    b.pieces[-1]["smooth"] = 80


def link(b, L, r0, r1, mid, x, t, mat, side="brass", n=4):
    """Side plate of an arm, its face towards the sign of x: round eyes at 0 and L (along local Z), `mid` wide between them."""
    o = [(r0 * math.cos(a), r0 * math.sin(a)) for a in linspace(math.pi * 1.06, math.pi * 1.94, n)]
    o += [(mid, L * .22), (mid * .92, L * .60)]
    o += [(r1 * math.cos(a), L + r1 * math.sin(a)) for a in linspace(math.pi * .06, math.pi * .94, n)]
    o += [(-mid * .92, L * .60), (-mid, L * .22)]
    k = 1 if x > 0 else -1                                            # outline (y, z), thickness outwards from |x|
    with b.at(Matrix(((0, 0, k, x), (k, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        b.prism(o, t, mat=mat, side_mat=side, bevel=.006)


# ------------------------------------------------------------------ cabinet
def cabinet(b):
    z0, z1 = FOOT, TOP
    for sx in (-1, 1):                                            # turned feet on floor plates
        for sy in (-1, 1):
            with b.at(T(sx * (W / 2 - .055), sy * (D / 2 - .055), 0)):
                b.lathe([(.078, 0), (.076, .014), (.036, .030), (.038, .078), (.058, FOOT + .004)], segs=8,
                        mats=["gun", "gun", "gun", "brass"], caps=(False, False), smooth=45)
    c = .035
    b_ = rect(W + .05, D + .05, c)
    with b.at(T(0, 0, z0)):                                       # base and top frame, cast
        b.prism(b_, .060, mat="gun", bevel=.009)
    with b.at(T(0, 0, z1 - .050)):
        b.prism(b_, .050, mat="gun", bevel=.009)
    with b.at(T(0, 0, z1)):                                       # worn steel deck with a brass edge
        b.prism(rect(W + .01, D + .01, c), .010, mat="gun", bevel=0, back=False)
        border(b, rect(W + .05, D + .05, c), .022, .022, "brass", seat=True)
    for sx in (-1, 1):                                            # corner posts with brass shoes
        for sy in (-1, 1):
            with b.at(T(sx * (W / 2 - .035), sy * (D / 2 - .035), (z0 + z1) / 2)):
                b.box((.070, .070, z1 - z0 - .10), mat="gun", bevel=.008)
                for s in (-1, 1):
                    with b.at(T(0, 0, s * ((z1 - z0) / 2 - .080))):
                        b.box((.080, .080, .034), mat="brass", bevel=0)
    h, zc = z1 - z0 - .11, (z0 + z1) / 2 + .005
    walls = ((face((0, -D / 2 + .030, zc), (0, -1, 0)), W - .14), (face((0, D / 2 - .030, zc), (0, 1, 0)), W - .14),
             (face((W / 2 - .030, 0, zc), (1, 0, 0)), D - .14), (face((-W / 2 + .030, 0, zc), (-1, 0, 0)), D - .14))
    for m, w in walls:                                            # enamelled sheet set 3 cm back behind the frame
        with b.at(m):
            panel(b, rect(w, h), 0, "enamel", .05)
            border(b, rect(w, h), .013, .014, "brass", seat=True)
    front, back, right, left = [m for m, _ in walls]
    # --- front (mech side): door with a pressed field, hinges, latch and plate; louvres
    with b.at(front):
        with b.at(T(-.17, 0, 0)):
            b.prism(rect(.44, h - .07, .03), .016, mat="enamel", bevel=.005, back=False)
            border(b, rect(.37, h - .14, .025), .012, .010, "brass", z=.015, seat=True)
            for y in (-.18, .18):
                b.cyl((-.232, y - .035, .014), (-.232, y + .035, .014), .0125, segs=8, mat="brass", bevel=0)
                board(b, T(-.195, y, .018), .075, .036, .008, "brass", faces="xXyYZ")
            with b.at(T(.175, .01, .016)):
                b.lathe([(.026, 0), (.026, .008), (.012, .012), (.010, .034)], segs=10, mat="brass", caps=(False, True), smooth=30)
                b.tube([(0, -.050, .036), (0, .050, .036)], .0090, segs=6, mat="steel")
            with b.at(T(0, .13, .015)):
                plate_text(b, .20, .075, 3)
        for i in range(7):
            board(b, T(.235, -.205 + .050 * i, .010) @ R("X", 32), .28, .046, .006, "enamel", faces="yZ")
        board(b, T(.235, -.055, .001), .29, .37, .002, "dark", faces="Z")
        border(b, rect(.30, .385, x=.235, y=-.055), .014, .016, "brass", seat=True)
        with b.at(T(.235, .205, 0)):
            dial(b, .050, .35, 12, False)
    # --- sides: pipes on the right, grating and lifting eye on the left
    with b.at(left):
        for i in range(5):
            board(b, T(0, -.17 + .050 * i, .010) @ R("X", 32), .39, .046, .006, "enamel", faces="yZ")
        board(b, T(0, -.07, .001), .40, .27, .002, "dark", faces="Z")
        border(b, rect(.41, .28, y=-.07), .014, .016, "brass", seat=True)
        with b.at(T(0, .185, 0)):
            plate_text(b, .26, .085, 2)
    xs = W / 2 + .045
    y, r = -.09, .026                                             # copper main from the pump to the turret
    tube(b, [(W / 2 - .05, y, .27), (W / 2 + .020, y, .27), (xs - .006, y, .29), (xs, y, .33), (xs, y, TOP + .04), (xs - .008, y, TOP + .080),
             (xs - .045, y, TOP + .10), (BX + .16, y, TOP + .10)], r, "copper")
    flange(b, (W / 2 - .031, y, .27), (1, 0, 0), .058, bolts=0, segs=10)
    for z in (.42, .68):
        with b.at(T(xs, y, z)):
            b.lathe([(r, -.016), (r * 1.35, -.013), (r * 1.35, .013), (r, .016)], segs=8, mat="gold", caps=(False, False), smooth=25)
        board(b, T(W / 2 + .008, y, z), .055, .034, .022, "gun", faces="yYzZ")
    with b.at(right, T(.13, .02, 0)):
        b.prism(rect(.25, h - .16, .025), .012, mat="enamel", bevel=.005, back=False)
        border(b, rect(.19, h - .22, .02), .010, .009, "brass", z=.011, seat=True)
    # --- operator's console on the back: ivory enamel, three gauges, valve wheel, levers, signal lamp
    with b.at(back):
        with b.at(T(0, .105, 0)):
            b.prism(rect(W - .20, .29, .03), .022, mat="ivory2", side_mat="gun", bevel=.004, back=False)
            border(b, rect(W - .18, .31, .035), .016, .032, "brass", seat=True)
            with b.at(T(-.215, 0, .022)):
                dial(b, .096, .66, 18)
            for x, v in ((.015, .40), (.175, .72)):
                with b.at(T(x, .050, .022)):
                    dial(b, .050, v, 12)
            for i, x in enumerate((.010, .085, .160)):           # switches: ball levers in brass plates
                with b.at(T(x, -.075, .022)):
                    b.lathe([(.020, 0), (.016, .009), (.006, .010)], segs=7, mat="brass", caps=(False, False), smooth=30)
                    e = V((0, .030 if i != 1 else -.030, .046))
                    b.tube([(0, 0, .004), e], .0042, segs=4, mat="steel", caps=(False, False))
                    with b.at(T(*(e - V((0, 0, .009))))):
                        b.lathe([(0, 0), (.0105, .006), (.0105, .013), (0, .019)], segs=6, mat="gun", caps=(False, False), smooth=80)
            with b.at(T(.300, .055, .022)):                             # signal lamp: small jewel
                b.lathe([(.030, 0), (.030, .010), (.021, .014)], segs=12, mat="brass", caps=(False, False), smooth=30)
                b.lathe([(.021, .010), (.015, .022), (0, .027)], segs=10, mat="crystal", caps=(False, False), smooth=60)
            with b.at(T(.300, -.070, .022)):
                plate_text(b, .095, .055, 2)
            studs(b, [((x, y, .022), (0, 0, 1)) for x in (-.375, .375) for y in (-.120, .120)], .010, "gold", segs=6)
        with b.at(T(-.215, -.165, 0)):
            b.lathe([(.055, 0), (.055, .014), (.030, .022), (.030, .040)], segs=8, mat="brass", caps=(False, True), smooth=30)
            wheel(b, .105, "gold", 4, 14, .065)
        with b.at(T(.165, -.165, 0)):                                   # drawer for cartridges and tools
            b.prism(rect(.42, .17, .012), .016, mat="enamel", bevel=.005, back=False)
            for x in (-.05, .05):
                b.cyl((x, 0, .012), (x, 0, .042), .008, segs=6, mat="brass", bevel=0)
            b.tube([(-.068, 0, .042), (.068, 0, .042)], .0085, segs=7, mat="brass")


def plate_text(b, w, h, lines):
    """Small ivory enamel sign with brass rim and lines of lettering."""
    b.prism(rect(w, h, .008), .006, mat="brass", bevel=0, back=False)
    b.prism(rect(w - .012, h - .012, .006), .008, mat="ivory", bevel=0, back=False)
    vs, fs = [], []
    for i in range(lines):
        y = h * (.5 - (i + 1) / (lines + 1)) * 1.02
        x = -w * .40
        for k, q in enumerate((.20, .11, .24, .09, .16) if i % 2 else (.13, .25, .09, .21, .10)):
            e = len(vs)
            hh = h / (lines + 1) * (.27 if i else .36)
            vs += [(x, y - hh, .0086), (x + w * q * .84, y - hh, .0086), (x + w * q * .84, y + hh, .0086), (x, y + hh, .0086)]
            fs.append([e, e + 1, e + 2, e + 3])
            x += w * q * (1.0 if i != lines - 1 or k < 2 else .8)
    b.add(vs, fs, "dark")


# ------------------------------------------------------------------ tank
def tank(b):
    z0, z1 = TANK
    with b.at(T(CX, CY, 0)):
        b.lathe([(CR + .050, TOP + .008), (CR + .046, TOP + .030), (CR + .016, TOP + .040), (CR + .014, z0 - .026), (CR + .022, z0 - .020), (CR + .020, z0 + .006), (CR - .006, z0 + .008)],
                segs=16, mats=["brass", "brass", "ivory2", "brass", "brass", "brass"], caps=(False, False), smooth=32)
        b.lathe([(CR - .006, z1 - .010), (CR + .022, z1 - .004), (CR + .022, z1 + .024), (CR * .92, z1 + .052), (CR * .60, z1 + .088), (.040, z1 + .104), (.040, z1 + .150)],
                segs=16, mats=["brass"] * 6, caps=(False, True), smooth=36)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            x, y = (CR + .012) * math.cos(a), (CR + .012) * math.sin(a)
            tube(b, [(x, y, z0), (x, y, z1)], .0085, "brass", 6)
            with b.at(T(x, y, z0 + .004)):
                b.lathe([(.016, 0), (.016, .018), (.009, .022)], segs=6, mat="gold", caps=(False, False), smooth=20)
        zm = (z0 + z1) / 2
        b.lathe([(CR + .002, zm - .018), (CR + .012, zm - .015), (CR + .012, zm + .015), (CR + .002, zm + .018)], segs=16, mat="brass", caps=(False, False), smooth=25)
        with b.at(T(0, 0, z1 + .148)):
            wheel(b, .060, "gold", 4, 10, .040)
        # level scale towards the operator: ivory strip with marks between two rods
        with b.at(R("Z", 90), T(CR + .010, 0, zm) @ R("Y", 90)):
            b.prism(rect(z1 - z0 - .03, .034), .006, mat="ivory", side_mat="brass", bevel=0, back=False)
            vs, fs = [], []
            for i in range(13):
                x, w = lerp(-.235, .235, i / 12), (.012 if i % 3 == 0 else .006)
                k = len(vs)
                vs += [(x - .0018, -.014, .0066), (x + .0018, -.014, .0066), (x + .0018, -.014 + 2 * w, .0066), (x - .0018, -.014 + 2 * w, .0066)]
                fs.append([k, k + 1, k + 2, k + 3])
            b.add(vs, fs, "dark")
    # outlet on the shoulder of the cap towards the operator, the hose screws on here
    p0, p1 = V((CX, CY + CR * .62, z1 + .066)), HOSE0
    flange(b, p0 - (p1 - p0).normalized() * .012, p1 - p0, .046, "brass", 10, .016, 0)
    tube(b, [p0, p1], .024, "copper", 10)


def tank_glass(b):
    with b.at(T(CX, CY, 0)):
        b.lathe([(CR, TANK[0]), (CR, TANK[1])], segs=22, mat="crystal", caps=(False, False), smooth=70)


HOSE0 = V((CX, CY + CR * .62 + .075, TANK[1] + .120))


# ------------------------------------------------------------------ turret and arm
def turret(b):
    with b.at(T(BX, BY, 0)):
        gear(b, T(0, 0, BZ - .010), .262, 14, .034, 0, "gun", hub=False, rim=.16)
        b.lathe([(.222, BZ - .012), (.222, BZ + .050), (.200, BZ + .064), (.170, BZ + .074), (.146, BZ + .120), (.134, BZ + .205)],
                segs=14, mat="gun", caps=(False, False), smooth=38)
        studs(b, [((.187 * math.cos(TAU * i / 6), .187 * math.sin(TAU * i / 6), BZ + .066), (0, 0, 1)) for i in range(6)], .014, "gold", segs=5)
        b.lathe([(.140, BZ + .200), (.148, BZ + .208), (.148, BZ + .240), (.122, BZ + .250), (.112, 1.54), (.120, 1.60), (.148, 1.612), (.148, 1.644), (.130, 1.655)],
                segs=14, mats=["brass", "brass", "brass", "enamel", "enamel", "brass", "brass", "brass"], caps=(False, False), smooth=34)
        with b.at(T(0, 0, 1.36)):
            b.lathe([(.112, -.040), (.123, -.034), (.123, .034), (.112, .040)], segs=16, mats=["brass", "ivory2", "brass"], caps=(False, False), smooth=30)
        # fork: cast block and two cheeks around the shoulder axle
        with b.at(T(0, 0, 1.700)):
            b.box((.330, .230, .100), mat="gun", bevel=.014)
        z = S0.z
        o = [(-.112, 1.655), (.112, 1.655), (.128, 1.80)] + [(.124 * math.cos(a), z + .124 * math.sin(a)) for a in linspace(0, math.pi, 6)] + [(-.128, 1.80)]
        for s in (-1, 1):
            with b.at(Matrix(((0, 0, 1, s * .150 - .017), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
                b.prism(o, .034, mat="gun", side_mat="gun", bevel=.007)
            with b.at(T(s * .167, 0, S0.z) @ R("Y", 90 * s)):           # bearing caps
                b.lathe([(.080, 0), (.080, .018), (.060, .026), (.034, .026)], segs=12, mat="brass", caps=(False, False), smooth=30)
                b.lathe([(.036, .010), (.036, .044), (0, .048)], segs=6, mat="gold", caps=(False, False), smooth=20)


def knuckle(b, p, r, w, segs=12, nuts=True):
    """Axle drum between the plates, brass washers and nuts outside."""
    with b.at(T(*p) @ R("Y", 90)):
        b.lathe([(r * .70, -w / 2), (r * .70, w / 2)], segs=segs, mat="gun", caps=(False, False), smooth=40)
        for s in (0, 180) if nuts else ():
            with b.at(R("X", s)):
                b.lathe([(r * .76, w / 2), (r * .76, w / 2 + .014), (r * .34, w / 2 + .020)], segs=segs, mat="brass", caps=(False, False), smooth=28)
                b.lathe([(r * .36, w / 2 + .010), (r * .36, w / 2 + .034), (0, w / 2 + .036)], segs=6, mat="gold", caps=(False, False), smooth=20)


def arm(b, p, q, r0, r1, mid, half, t, ram):
    """Box girder: two enamelled plates with brass edges on a cast web, and the ram that moves the next joint."""
    L = (q - p).length
    with b.at(aim(p, q, up=(0, 1, 0))):
        for s in (-1, 1):
            link(b, L, r0, r1, mid, s * half, t, "enamel")
            for z in (.20, .80):                                       # through bolts
                with b.at(T(s * (half + t), 0, L * z) @ R("Y", 90 * s)):
                    b.lathe([(.020, 0), (.020, .010), (0, .012)], segs=6, mat="gold", caps=(False, False), smooth=20)
        with b.at(T(0, 0, L * .50)):                                   # web, set back from the edges
            b.box((half * 2 + .002, mid * 1.45, L - r0 - r1 - .06), mat="gun", bevel=0)
        with b.at(T(half + t, 0, L * .50) @ R("Y", 90) @ R("Z", 90)):
            plate_text(b, .20, mid * .85, 1)
        with b.at(T(-half - t, 0, L * .50) @ R("Y", -90) @ R("Z", 90)):
            plate_text(b, .20, mid * .85, 1)
        # ram under the girder: clevis, cylinder, polished rod to the horn of the next joint
        b.piston((0, -ram, L * .20), (0, -ram, L * .985), half * .46, .60, "gun", "steel", 8)
        with b.at(T(0, -ram * .78, L * .20)):
            b.box((half * 1.5, ram * .62, .060), mat="gun", bevel=.006)
        b.cyl((-half * .9, -ram, L * .985), (half * .9, -ram, L * .985), .015, segs=7, mat="brass", bevel=0)


def arm_upper(b):
    arm(b, S0, E0, .112, .096, .106, .082, .020, .158)
    knuckle(b, S0, .112, .262, nuts=False)


def arm_fore(b):
    arm(b, E0, W0, .084, .066, .082, .058, .016, .122)
    knuckle(b, E0, .104, .250)
    for t in (.36, .64):                                               # saddles that hold the hose on the left plate
        with b.at(aim(E0, W0, up=(0, 1, 0)), T(HX, 0, t * L2)):
            b.lathe([(.032, -.018), (.039, -.014), (.039, .014), (.032, .018)], segs=8, mat="brass", caps=(False, False), smooth=30)
    a = aim(S0, E0, up=(0, 1, 0)) @ V((0, -.158, (E0 - S0).length * .985))   # lever of the elbow that the ram pushes
    for s in (-1, 1):
        b.cyl((BX + s * .050, E0.y, E0.z), (BX + s * .050, a.y, a.z), .034, .024, segs=8, mat="gun", bevel=0)


def nozzle(b):
    w = W0
    knuckle(b, w, .086, .158, 12)
    with b.at(aim(w, TIP, up=(0, 0, 1))):
        L = NOZ
        b.lathe([(.040, .020), (.058, .050), (.058, .100), (.068, .106), (.068, .130), (.054, .138), (.046, .185), (.074, .224), (.077, .246), (.060, .256),
                 (.036, .248), (.030, .224)], segs=12,
                mats=["gun", "ivory2", "brass", "brass", "brass", "brass", "brass", "gold", "gold", "brass", "dark"], caps=(False, False), smooth=34)
        b.lathe([(.031, .234), (.016, .241), (0, .243)], segs=10, mat="glow", caps=(False, False), smooth=60)
        for i in range(3):                                             # three spreader fingers around the mouth
            with b.at(R("Z", 120 * i + 90)):
                b.tube([(.071, 0, .222), (.082, 0, .258), (.066, 0, .298), (.040, 0, L)], [.011, .011, .009, .005], segs=4, mat="steel")
                b.pieces[-1]["smooth"] = 80
        with b.at(aim((UX * .050, 0, .075), (UX * .12, 0, .050))):     # union where the hose arrives
            b.lathe([(.032, 0), (.032, .026), (.024, .034)], segs=8, mat="brass", caps=(False, True), smooth=20)


# ------------------------------------------------------------------ hose (bone chain)
HX = -.108 if (aim(E0, W0, up=(0, 1, 0)).to_3x3() @ V((1, 0, 0))).x > 0 else .108      # hose line beside the forearm, on the tank's side
UX = -1 if (aim(W0, TIP, up=(0, 0, 1)).to_3x3() @ V((1, 0, 0))).x > 0 else 1


def hose_path():
    m, n = aim(E0, W0, up=(0, 1, 0)), aim(W0, TIP, up=(0, 0, 1))
    d = (HOSE0 - V((CX, CY + CR * .62, TANK[1] + .066))).normalized()
    pts = [HOSE0 - d * .01, HOSE0 + d * .10, V((CX + .01, .34, 1.98)), V((CX + .07, .36, 2.55)), V((BX - .26, .20, 3.12)), V((BX - .20, E0.y + .10, E0.z + .13)),
           m @ V((HX, 0, L2 * .36)), m @ V((HX, 0, L2 * .64)), m @ V((HX * 1.32, 0, L2 * .92)), n @ V((UX * .135, 0, .040)), n @ V((UX * .088, 0, .061))]
    return bezier(pts, 3)


def hose_bones():
    pts = hose_path()
    idx = [round(i * (len(pts) - 1) / 6) for i in range(7)]
    q = [pts[i] for i in idx]
    # each bone hangs on what holds the hose there, so the hose follows the arm by itself: tank, free arc, upper arm,
    # the two saddles of the forearm, nozzle; the soft weights stretch the free arc between them
    hold = ("root", "hose_1", "arm_1", "arm_2", "arm_2", "nozzle")
    out = {"hose_%d" % (i + 1): (q[i], q[i + 1], hold[i], (0, 0, 1)) for i in range(6)}
    return out


def hose(b):
    pts = hose_path()
    with b.bone("hose_1"):
        b.tube(pts, .030, segs=7, mat="leather")
        b.pieces[-1]["smooth"] = 80
        for a, c in ((pts[0], pts[1]), (pts[-1], pts[-2])):            # crimped ferrules
            with b.at(aim(a, c)):
                b.lathe([(.033, -.004), (.039, .002), (.037, .056), (.031, .062)], segs=8, mat="brass", caps=(False, False), smooth=30)


def stand(b):
    with b.bone("root"):
        cabinet(b)
        tank(b)
    with b.bone("base"):
        turret(b)
    with b.bone("arm_1"):
        arm_upper(b)
    with b.bone("arm_2"):
        arm_fore(b)
    with b.bone("nozzle"):
        nozzle(b)
    hose(b)


def glass(b):
    with b.bone("root"):
        tank_glass(b)


def bones():
    d = {"root": ((0, 0, 0), (0, 0, .4), None, (0, -1, 0)),
         "base": ((BX, BY, BZ), (BX, BY, BZ + .35), "root", (0, -1, 0)),
         "arm_1": (tuple(S0), tuple(E0), "base", (1, 0, 0)),
         "arm_2": (tuple(E0), tuple(W0), "arm_1", (1, 0, 0)),
         "nozzle": (tuple(W0), tuple(TIP), "arm_2", (1, 0, 0))}
    d.update(hose_bones())
    return d


def meshes(name, rig):
    """Two meshes on one rig, because the gel needs its own material (Asset.parts knows only one)."""
    a = ASSETS["repair_station"]
    out = []
    for n, fn, mat in (("station", stand, "machine"), ("tank_gel", glass, "repair_gel_tank")):
        b = Build(n)
        fn(b)
        ob = b.to_object()
        if mat == "machine":
            SH.bake_ao(ob, (), dist=a.ao)
        SH.single_material(ob, mat)
        AS.skin(ob, a if mat == "machine" else AS.replace(a, soft=None), rig, f"{name}/{n}")
        out.append(ob)
    return out


ASSETS = {
    "repair_station": Asset(custom=meshes, bones=bones(), soft={"hose": ["hose_%d" % i for i in range(1, 7)]}, budget=8000,
                            size=(None, None, 4.1), tol=.10, ao=.30, out="ship"),
}
