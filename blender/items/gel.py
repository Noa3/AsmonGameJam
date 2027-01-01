"""ITM-REPAIR and ITM-REPAIR-EMPTY: the Aether Gel cartridge (0.4 m).

Origin at the centre of the foot, +Z up. Nodes: `body` (material machine: brass foot, ivory collar, shoulder, bail
handle with a leather grip, bleed valve with handwheel, hose nozzle, cage, scale and emblem) and `gel` (the outside of
the glass, material repair_gel / repair_gel_empty). Everything inside the glass is drawn by repair_gel.gdshader: fill
level, surface, bubbles and the thickness of the wall. The level is a shader parameter (fill; per instance gel_fill),
so both files share one shape; the empty one has fewer sides. The ivory scale beside the glass reads 0, 1/4 .. full:
its marks stand at the levels of the shader (LEVEL). Material names are mapped in assets/import/assign_materials.gd.
"""
import math
import os
import sys

from mathutils import Vector as V

from aegis.assets import Asset, Node
from aegis.geo import R, T, aim, bezier, lerp, linspace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ship"))
from kit import circle  # noqa: E402

GLASS = .064                      # outside radius, same as `radius` in repair_gel.tres
LEVEL = (.050, .250)              # level_lo, level_hi in repair_gel.tres
ROD = .0690                       # axis of the cage rods, they stand 1 mm clear of the glass
SCALE = 225                       # the scale sits front left


def polar(r, a_deg, z):
    a = math.radians(a_deg)
    return V((r * math.cos(a), r * math.sin(a), z))


def strip(b, a0, a1, r0, r1, z0, z1, mat, n=3):
    """Bent bar on the cylinder, angles in degrees: outside, ends and flanks (its back is never seen)."""
    vs, fs = [], []
    for z in (z0, z1):
        vs += [polar(r1, a, z) for a in linspace(a0, a1, n)] + [polar(r0, a1, z), polar(r0, a0, z)]
    m = n + 2
    for k in range(n + 1):
        if k != n:
            fs.append([k, k + 1, m + k + 1, m + k])
    fs.append([m - 1, 0, m, 2 * m - 1])
    fs += [list(range(m))[::-1], [m + k for k in range(m)]]
    return b.add(vs, fs, mat, smooth=50)


def glass(b, n):
    b.lathe([(GLASS, .045), (GLASS, .255), (GLASS - .004, .268)], segs=n, mat="crystal", caps=(False, False), smooth=70)
    # the surface id is a placeholder: the material of the node (repair_gel / repair_gel_empty) is what exports


def foot(b, n):
    b.lathe([(.074, 0), (.0800, .0055), (.0800, .0165), (.0680, .0265), (.0675, .043), (GLASS - .002, .0475)], segs=n,
            mats=["brass", "brass", "brass", "ivory", "brass"], caps=(True, False), smooth=42)


def shoulder(b, n):
    b.lathe([(GLASS - .002, .2605), (.0705, .2655), (.0705, .279), (.060, .2885), (.035, .2985)], segs=n, mat="brass", caps=(False, False), smooth=46)


def cage(b, n, rods=5):
    for a in (45, 135, 315):
        p, q = polar(ROD, a, .0245), polar(ROD, a, .268)
        b.tube([p, q], .0044, segs=rods, mat="brass", caps=(False, False))
        b.pieces[-1]["smooth"] = 80
    b.lathe([(GLASS + .0006, .1485), (.0700, .1505), (.0700, .1635), (GLASS + .0006, .1655)], segs=n, mat="brass", caps=(False, False), smooth=30)


def scale(b):
    """Ivory scale in a brass holder: long marks at 0, 1/2 and full, short ones between, red below a tenth."""
    lo, hi = LEVEL
    strip(b, SCALE - 10.5, SCALE + 10.5, GLASS + .001, ROD + .0040, .027, .268, "brass", 3)
    strip(b, SCALE - 7, SCALE + 7, ROD, ROD + .0054, lo - .005, hi + .007, "ivory", 3)
    r = ROD + .0058
    vs, fs, ms = [], [], []

    def mark(a0, a1, z0, z1, mat):
        k = len(vs)
        vs.extend([polar(r, a0, z0), polar(r, a1, z0), polar(r, a1, z1), polar(r, a0, z1)])
        fs.append([k, k + 1, k + 2, k + 3])
        ms.append(mat)
    for i in range(9):
        z = lerp(lo, hi, i / 8)
        mark(SCALE - 6.3, SCALE + (4.6 if i % 4 == 0 else 1.2 if i % 2 == 0 else -2.4), z - .0011, z + .0011, "dark")
    mark(SCALE + 5.0, SCALE + 6.6, lo, lerp(lo, hi, .25), "crimson")
    b.add(vs, fs, ms)


def valve(b, lean):
    """Neck, valve body, handwheel and the hose nozzle towards the front."""
    n = 10 if lean else 12
    b.lathe([(.030, .296), (.030, .3135), (.0345, .3155), (.0345, .329), (.017, .3365)], segs=n,
            mats=["ivory", "brass", "brass", "brass"], caps=(False, False), smooth=35)
    b.lathe([(.0065, .334), (.0065, .349), (.0120, .3495), (.0105, .3575), (0, .3590)], segs=6, mats=["steel", "brass", "brass", "brass"],
            caps=(False, False), smooth=40)
    m = 12 if lean else 16                              # handwheel: round rim, three spokes
    c, r0, h = .0275, .0043, .3535
    b.lathe([(c - r0, h), (c, h - r0), (c + r0, h), (c, h + r0), (c - r0, h)], segs=m, mat="gold", caps=(False, False), smooth=95)
    for i in range(3):
        with b.at(R("Z", 120 * i + 30)):
            b.tube([(.009, 0, h), (c - .002, 0, h)], .0026, segs=4, mat="gold", caps=(False, False))
    with b.at(aim((0, -.026, .3215), (0, -.100, .3325))):
        b.lathe([(.0155, 0), (.0155, .0125)], segs=6, mat="brass", caps=(False, True), smooth=20)          # union nut
        b.lathe([(.0095, .012), (.0095, .032), (.0122, .034), (.0078, .052), (.0045, .0515), (.0045, .047)],
                segs=7 if lean else 8, mats=["steel", "brass", "brass", "brass", "dark"], caps=(False, True), smooth=40)


def handle(b, lean):
    """Bail on two trunnions with a leather grip that bulges in the middle."""
    k = 5 if lean else 6
    pts = bezier([(-.0735, 0, .272), (-.0765, 0, .318), (-.066, 0, .369), (-.036, 0, .3925)], 2)
    for s in (-1, 1):
        b.tube([V((s * -p.x, p.y, p.z)) for p in pts], .0052, segs=k, mat="steel", caps=(False, False))
        b.pieces[-1]["smooth"] = 80
        with b.at(aim((s * .067, 0, .272), (s * .090, 0, .272))):
            b.lathe([(.0115, 0), (.0115, .0110), (.0080, .0140)], segs=7 if lean else 8, mat="brass", caps=(False, True), smooth=30)
    with b.at(aim((-.041, 0, .3925), (.041, 0, .3925))):
        b.lathe([(.0098, 0), (.0106, .0095), (.0126, .041), (.0106, .0725), (.0098, .082)], segs=8 if lean else 10,
                mats=["brass", "leather", "leather", "brass"], caps=(True, True), smooth=50)


def emblem(b, lean):
    """Medallion on the middle band: brass rim, ivory ground, the crystal of the mechs."""
    with b.at(aim((0, -.0640, .157), (0, -1, .157), up=(0, 0, 1))):
        b.lathe([(.0270, 0), (.0270, .0095), (.0240, .0120), (.0208, .0100), (0, .0100)], segs=12 if lean else 16,
                mats=["brass", "gold", "gold", "ivory"], caps=(False, False), smooth=30)
        w, h, k = .0098, .0160, .45
        o = [(0, h), (-w, 0), (0, -h), (w, 0)]
        b.add([(x * 1.28, y * 1.24, .0100) for x, y in o] + [(x * 1.08, y * 1.06, .0135) for x, y in o],
              [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], "gold", smooth=5)
        b.add([(x, y, .0125) for x, y in o] + [(x * k, y * k, .0172) for x, y in o],
              [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], "crystal", smooth=5)


def body(b, n=20, lean=False):
    foot(b, n)
    shoulder(b, n)
    cage(b, n, 3 if lean else 5)
    scale(b)
    valve(b, lean)
    handle(b, lean)
    emblem(b, lean)


def asset(empty=False):
    n = 15 if empty else 20
    return Asset(nodes={
        "body": Node(lambda b: body(b, n, empty), material="machine"),
        "gel": Node(lambda b: glass(b, n), material="repair_gel_empty" if empty else "repair_gel", near=("body",)),
    }, budget=1200 if empty else 1500, size=(.16, .16, .40), tol=.15, ao=.045)


ASSETS = {
    "repair_gel": asset(False),
    "repair_gel_empty": asset(True),
}
