"""PRP-COCKPIT: the cockpit of the player mechs, a set for film shots with Kite in the saddle (2.1 x 2.8 x 2.2 m).

The one idea: an organ you ride. A horse saddle on springs in front of an organ manual: six levers and stop knobs in an
oak case, two ranks of tin pipes that follow the vault on both sides of the hatch, and behind the rider an Aether crystal
grown through its cage, the light of the room. Ivory enamel above, dark steel below, oak, oxblood leather, aged brass.

Blender axes: z up, the pilot looks to -Y, her left is +X. Origin on the floor under the saddle; Kite stands at the same
origin and takes the pose in game/scenes/test/CockpitReview.gd (PILOT, PILOT_SHIFT).
Parts that may be hidden for a camera: shell_front (with hatch_leaf), shell_left, shell_right, shell_back.
harness_open is for the empty saddle, harness_worn lies on Kite in the riding pose: show one of the two.
Bones: seat (springs, slides in z), ctrl_l_1..3 / ctrl_r_1..3 (shoulder, elbow, grip), ctrl_*_guard, lever_1..6,
lever_brake, pedal_l/_r, needle_1..5, bubble, compass_ring/_bowl/_card, hatch (-100 degrees about x = open),
hatch_wheel, periscope, lamp, charm, charm_bird, scarf_1/_2, socket_*.
Numbers of the rider (grips, soles, underside of the thighs, back) come from her skinned mesh in the riding pose.
Run: blender/run.sh blender/build_assets.py -- characters/cockpit
"""
import math
import os
import random
import sys
from dataclasses import replace

import numpy as np
from mathutils import Matrix
from mathutils import Vector as V

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ship"))

from aegis import assets as AS  # noqa: E402
from aegis import ship as SH  # noqa: E402
from aegis.assets import Asset  # noqa: E402
from aegis.geo import MIRROR, Build, R, S, T, aim, bezier, lerp, linspace, net, smooth_fn, superellipse  # noqa: E402
from kit import TAU, board, border, circle, face, rect  # noqa: E402

UV_SCALE = 2.1                       # surfaces are tuned for 5 m machines; here the camera is one metre away
IV, IV2, BR, GD, DK, GN, ST, CU = "ivory", "ivory2", "brass", "gold", "dark", "gun", "steel", "copper"
OAK, WD, OX, HA = "oak", "wood", "saddle", "harness"
UP, X, Y = V((0, 0, 1)), V((1, 0, 0)), V((0, 1, 0))

# ------------------------------------------------------------------ room
CZ, RB = 1.02, 1.25                  # height of the widest place, radius downwards
RIBS = (-1.28, -.64, .0, .62)
A_FLOOR = 139
_room = smooth_fn([(-1.28, .80, 1.06), (-.64, .92, 1.10), (0, .95, 1.11), (.62, .94, 1.08)])
AXIS = lambda y: V((0, y, 1.1))


def shell(a, y, off=0.0):
    """Inner face of the room; a = angle from the ridge in degrees, + to her left; off > 0 outwards."""
    rx, rt = _room(y)
    x, z = superellipse(a, rx + off, rt + off, RB + off, 2.6)
    return V((x, y, max(0.0, CZ - z)))


def normal_in(a, y):
    e = .5
    t = shell(a + e, y) - shell(a - e, y)
    n = V((t.z, 0, -t.x)).normalized()
    return n if n.dot(AXIS(y) - shell(a, y)) > 0 else -n


HC, HW, HH = V((0, -1.33, 1.46)), .47, .44             # hatch opening: centre, half width, half height


def opening(a, d=0.0, y=-1.33, k=1.0):
    x, z = superellipse(a, HW * k + d, HH * k + d, HH * k + d, 4)
    return V((x, y, HC.z - z))


# ------------------------------------------------------------------ rider (from her skinned mesh)
GRIP = V((.285, -.400, 1.030))
G_AX, G_FI, G_BK = V((-.176, -.192, .965)), V((-.262, -.936, -.234)), V((.949, -.294, .115))
HEEL, F_DIR, F_UP = V((.209, -.200, .1585)), V((.241, -.967, .087)), V((-.021, .085, .996))
PELVIS = V((0, .035, .900))

# ------------------------------------------------------------------ places
ARM_S, ARM_E = V((.425, .03, .720)), V((.480, -.190, .880))
ARM_W = GRIP - G_AX * .105
LEV = [(-.20 + .08 * i, a) for i, a in enumerate((-16, 9, -12, 17, 4, -18))]            # x, tilt towards the rider
LEV_Y, LEV_Z = -.700, .700
PANEL0, PANEL1 = V((0, -.790, .805)), V((0, -.868, 1.010))      # gauge panel: lower and upper edge
PANEL_N = V((0, .935, .355))
DIALS = [(.0, .100, .070, .58), (.160, .106, .054, .30), (-.160, .106, .054, .80), (.292, .100, .042, .45), (-.292, .100, .042, .15)]     # x, height on the panel, r, value
WHEEL = V((0, -1.392, 1.235))
LAMP = V((.37, -.80, 1.985))
CHARM = V((.215, -1.300, 1.870))
COMPASS = V((.300, -.930, 1.085))
PERI = V((-.300, -.600, 1.660))
BRAKE0, BRAKE1 = V((-.600, -.360, .06)), V((-.560, -.270, 1.10))


def panel_at(x, h, off=0.0):
    d = (PANEL1 - PANEL0).normalized()
    return PANEL0 + X * x + d * h + PANEL_N.normalized() * off


def needle_axis(i):
    x, h, r, _ = DIALS[i]
    p = panel_at(x, h, .012)
    return p, p + PANEL_N.normalized() * .05


CAM_F, CAM_FT = V((-.320, -1.170, 1.460)), V((.010, -.10, 1.270))          # fov 55
CAM_S, CAM_ST = V((.500, .300, 1.800)), V((.100, -.95, 1.140))            # fov 64


def cam_bone(p, t):
    d = (t - p).normalized()
    up = (UP - d * d.z).normalized()
    return p, p + up * .1, "root", -d


def side(v, s):
    return v if s == "l" else V((-v.x, v.y, v.z))


def bone_table():
    B = {"root": ((0, 0, 0), (0, 0, .2), None),
         "seat": ((0, .05, .56), (0, .05, .76), "root"),
         "lever_brake": (BRAKE0, BRAKE1, "root"),
         "bubble": (V((0, -.918, 1.047)), V((.05, -.918, 1.047)), "root"),
         "compass_ring": (COMPASS, COMPASS + X * .06, "root"), "compass_bowl": (COMPASS, COMPASS + Y * .05, "compass_ring"),
         "compass_card": (COMPASS, COMPASS + UP * .05, "compass_bowl"),
         "hatch": ((0, -1.520, 1.935), (0, -1.520, 1.735), "root"), "hatch_wheel": (WHEEL, WHEEL + Y * .08, "hatch"),
         "periscope": (V((PERI.x, PERI.y, 2.08)), PERI, "root"),
         "lamp": (LAMP, LAMP - UP * .15, "root"),
         "charm": (CHARM, CHARM - UP * .13, "root"), "charm_bird": (CHARM - UP * .13, CHARM - UP * .19, "charm"),
         "scarf_1": (BRAKE1 + V((-.02, .0, -.05)), BRAKE1 + V((-.03, .01, -.22)), "lever_brake"),
         "scarf_2": (BRAKE1 + V((-.03, .01, -.22)), BRAKE1 + V((-.03, .015, -.42)), "scarf_1")}
    for i, (x, a) in enumerate(LEV):
        d = R("X", -a) @ UP
        B[f"lever_{i + 1}"] = (V((x, LEV_Y, LEV_Z)), V((x, LEV_Y, LEV_Z)) + d * .24, "root")
    for i in range(5):
        B[f"needle_{i + 1}"] = (*needle_axis(i), "root", UP)
    for s in "lr":
        q = lambda v: side(v, s)
        L = s.upper()
        B[f"ctrl_{s}_1"] = (q(ARM_S), q(ARM_E), "root")
        B[f"ctrl_{s}_2"] = (q(ARM_E), q(ARM_W), f"ctrl_{s}_1")
        B[f"ctrl_{s}_3"] = (q(ARM_W), q(GRIP + G_AX * .09), f"ctrl_{s}_2")
        h = GRIP + G_FI * .05 + G_BK * .05
        B[f"ctrl_{s}_guard"] = (q(h - G_AX * .05), q(h + G_AX * .05), f"ctrl_{s}_3")
        B[f"pedal_{s}"] = (q(HEEL), q(HEEL + F_DIR * .28), "root", UP)
        B[f"socket_hand_{L}"] = (q(GRIP), q(GRIP + G_AX * .1), f"ctrl_{s}_3", q(G_BK))
        f = HEEL + F_DIR * .15 + F_UP * .006
        B[f"socket_foot_{L}"] = (q(f), q(f + F_DIR * .1), f"pedal_{s}", q(F_UP))
    B["socket_pilot"] = (PELVIS, PELVIS + UP * .1, "seat")
    B["socket_cam_front"] = cam_bone(CAM_F, CAM_FT)
    B["socket_cam_shoulder"] = cam_bone(CAM_S, CAM_ST)
    B["socket_lamp"] = (LAMP - UP * .125, LAMP - UP * .025, "lamp")
    B["socket_crystal"] = (V((0, .50, 1.45)), V((0, .50, 1.55)), "root")
    return {n: tuple(tuple(c) if isinstance(c, V) else c for c in row) for n, row in B.items()}


# ------------------------------------------------------------------ small tools
def skin(b, G, mat, seen, away=False, smooth=50, mats=None, uvs=1.0):
    """Open surface over a grid of points, turned towards the point `seen` (or away from it). mats: one per column."""
    G = [[V(p) for p in r] for r in G]
    nu, nv, seen = len(G), len(G[0]), V(seen)
    vs = [p for r in G for p in r]
    fs = [[i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1] for i in range(nu - 1) for j in range(nv - 1)]
    score = 0.0
    for f in fs:
        p = [vs[k] for k in f]
        score += (p[2] - p[0]).cross(p[3] - p[1]).dot(seen - sum(p, V((0, 0, 0))) / 4)
    if (score < 0) != away:
        fs = [f[::-1] for f in fs]
    lu, lv = [0.0], [0.0]
    for i in range(1, nu):
        lu.append(lu[-1] + (G[i][nv // 2] - G[i - 1][nv // 2]).length)
    for j in range(1, nv):
        lv.append(lv[-1] + (G[nu // 2][j] - G[nu // 2][j - 1]).length)
    n = len(fs)
    return b.add(vs, fs, mat if mats is None else [mats[j] for i in range(nu - 1) for j in range(nv - 1)], smooth=smooth,
                 puv=[(lu[i] * uvs, lv[j] * uvs) for i in range(nu) for j in range(nv)], psize=[None] * n, flat=[True] * n)


def plate(b, P, us, vs, seen, **k):
    """geo.plate that turns its face towards a point."""
    c, e = P(.5, .5), .01
    n = (P(.5, .5 + e) - P(.5, .5 - e)).cross(P(.5 + e, .5) - P(.5 - e, .5))
    k.setdefault("walls", "")
    k.setdefault("back", False)
    k.setdefault("bevel", 0)
    return b.plate(P, us, vs, flip=n.dot(V(seen) - c) < 0, **k)


def tb(b, path, r, segs=6, mat=BR, caps=(False, False), n=0, squash=1.0):
    p = b.tube(bezier(path, n) if n else path, r, segs=segs, mat=mat, caps=caps, squash=squash)
    p["smooth"] = 80
    return p


def flat(b, pts, w, t, mat, across=X, caps=True, smooth=40):
    """Flat bar along pts: w wide along `across`, t thick."""
    P, rings = [V(p) for p in pts], []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        x = (V(across) - d * V(across).dot(d)).normalized()
        n = d.cross(x)
        ww = w[i] if isinstance(w, (list, tuple)) else w
        rings.append([p + x * sx * ww / 2 + n * sn * t / 2 for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return b.loft(rings, mat=mat, caps=(caps, caps), smooth=smooth)


def ribbon(b, rows, mat, seen, t=.003, smooth=70):
    """Strap from pairs of edge points: outer face and both edges; the side that lies on the body is left out."""
    G = []
    for i, (p, q) in enumerate(rows):
        p, q = V(p), V(q)
        m = (V(rows[min(i + 1, len(rows) - 1)][0]) - V(rows[max(i - 1, 0)][0]))
        n = m.cross(q - p).normalized()
        if n.dot(V(seen(p)) - p if callable(seen) else V(seen) - p) < 0:
            n = -n
        G.append([p - n * t, p + n * t * .4, q + n * t * .4, q - n * t])
    return skin(b, G, mat, seen((V(rows[len(rows) // 2][0]))) if callable(seen) else seen, smooth=smooth)


def turned(b, m, rows, segs, mats, smooth=50, caps=(False, False)):
    with b.at(m):
        return b.lathe(rows, segs=segs, mats=mats if isinstance(mats, (list, tuple)) else None,
                       mat=mats if isinstance(mats, str) else DK, caps=caps, smooth=smooth)


def polish(p, k=1.0, every=1):
    """Hands have rubbed this piece bright."""
    p["edge"] = [1 if i % every == 0 else 0 for i in range(len(p["f"]))]
    return p


def studs(b, pts, r=.006, mat=ST, segs=4):
    """Rivets as low pyramids with round shading, one piece. pts: [(position, normal), ...]"""
    vs, fs = [], []
    for p, n in pts:
        p, n = V(p), V(n).normalized()
        u = n.orthogonal().normalized()
        w, k = n.cross(u), len(vs)
        vs += [p + (u * math.cos(TAU * i / segs) + w * math.sin(TAU * i / segs)) * r for i in range(segs)] + [p + n * r * .62]
        fs += [[k + i, k + (i + 1) % segs, k + segs] for i in range(segs)]
    return b.add(vs, fs, mat, smooth=85)


def rubbed(p, fn):
    """Smooth wear per corner of a piece: fn(point) -> 0..1 (leather turns paler where she sits)."""
    p["edge_loop"] = np.array([max(0.0, min(1.0, fn(p["v"][i]))) for f in p["f"] for i in f])


def strips(b, m, lines, w, mat, z=.0012):
    """Thin drawn strokes on a flat place: lines = [(x0, y0, x1, y1), ...]."""
    vs, fs = [], []
    for x0, y0, x1, y1 in lines:
        d = V((x1 - x0, y1 - y0, 0))
        n = V((-d.y, d.x, 0)).normalized() * w / 2
        k = len(vs)
        vs += [V((x0, y0, z)) - n, V((x1, y1, z)) - n * .7, V((x1, y1, z)) + n * .7, V((x0, y0, z)) + n]
        fs.append([k, k + 1, k + 2, k + 3])
    with b.at(m):
        return b.add(vs, fs, mat)


def soil(b, p, r, k=.6):
    """Dark hand marks and soot: less light within r of p (written into the occlusion after the bake)."""
    b.__dict__.setdefault("soils", []).append((b.matrix @ V(p), r, k))


def handwheel(b, m, r, mat=BR, spokes=4, segs=14, stem=.05):
    with b.at(m):
        t = r * .11
        b.lathe([(r * .15, 0), (r * .15, stem), (r * .27, stem + t * .2), (r * .20, stem + t * 1.7), (0, stem + t * 1.9)], segs=6, mats=[ST, BR, BR, BR], caps=(False, False))
        p = b.lathe([(r - t, stem), (r, stem - t), (r + t, stem), (r, stem + t), (r - t, stem)], segs=segs, mat=mat, caps=(False, False), smooth=95)
        polish(p, every=2)
        for i in range(spokes):
            with b.at(R("Z", 360 * i / spokes + 20)):
                tb(b, [(r * .2, 0, stem + t * .6), (r - t * .6, 0, stem)], t * .62, 4, mat)


def joint(b, p, axis, r, w, mat=GN, ring=BR, segs=9):
    """Pivot drum across two arms."""
    a = V(axis).normalized()
    with b.at(aim(V(p) - a * w / 2, V(p) + a * w / 2)):
        b.lathe([(r * .55, -.003), (r, .003), (r, w - .003), (r * .55, w + .003)], segs=segs, mats=[ring, mat, ring], caps=(True, True), smooth=35)


def bar8(b, p, q, rows, mat, up=UP, mats=None):
    """Arm with a chamfered box section: rows = (share of the length, width, height)."""
    with b.at(aim(p, q, up=up)):
        L = (V(q) - V(p)).length
        rings = []
        for s, w, h in rows:
            c = min(w, h) * .28
            rings.append([V((*xy, L * s)) for xy in rect(w, h, c)])
        b.loft(rings, mat=mat, mats=mats, caps=(True, True), smooth=30)


# ------------------------------------------------------------------ room: walls, front, back, floor
def rib(b, y, sg, a0, a1, n=10, w=.060, d=.050, nails=9):
    """Dark steel rib with a brass fillet and two rows of rivets; the side walls are cut in the middle of the ridge."""
    an = linspace(a0, a1, n)
    sec = ((-w / 2, .012), (-w / 2 + .009, -d), (w / 2 - .009, -d), (w / 2, .012))
    skin(b, [[shell(sg * a, y + dy, off) for dy, off in sec] for a in an], GN, AXIS(y), smooth=30)
    skin(b, [[shell(sg * a, y + dy, -d - .003) for dy in (-.009, .009)] for a in an], BR, AXIS(y), smooth=30)
    studs(b, [(shell(sg * a, y + dy, -d), normal_in(sg * a, y)) for a in linspace(a0 + 6, a1 - 6, nails) for dy in (-.0165, .0165)], .0062)


def bay_plate(b, sg, y0, y1, a0, a1, mat=IV, tmat=BR, trim=.014, vs=4, g=.040, off=-.012, us=2, **k):
    P = lambda u, v: shell(sg * lerp(a0, a1, v), lerp(y0 + g, y1 - g, u), off)
    return plate(b, P, us, vs, AXIS((y0 + y1) / 2), t=.012, trim=trim, mat=mat, tmat=tmat, smooth=40, **k)


def headliner(b, sg, y0, y1, a0=9, a1=46):
    """Oxblood leather above her head, stuffed in rolls across the roof, held by brass strips."""
    n = 4
    us = [i / n + d for i in range(n) for d in (0, .040, .125, .210)] + [1]
    P = lambda u, v: shell(sg * lerp(a0, a1, v), lerp(y0 + .034, y1 - .034, u), -.006 - .020 * abs(math.sin(math.pi * n * u)) ** .6)
    p = skin(b, [[P(u, v) for v in (0, .5, 1)] for u in us], OX, AXIS((y0 + y1) / 2), smooth=75)
    p["edge"] = [0] * len(p["f"])
    for v in (.0, 1.0):
        a = lerp(a0, a1, v)
        skin(b, [[shell(sg * (a + d), y, -.029) for d in (-.9, .9)] for y in (y0 + .03, y1 - .03)], BR, AXIS((y0 + y1) / 2))
    studs(b, [(shell(sg * a1, lerp(y0 + .034, y1 - .034, (i + .0) / n), -.029), normal_in(sg * a1, y0)) for i in range(1, n)], .0075, BR)


def wall(b, sg):
    """One half of the vault: dark lining, ivory plates above the stringer, steel below, ribs, half of the ridge beam."""
    for i, (y0, y1) in enumerate(zip(RIBS, RIBS[1:])):
        an = linspace(0, A_FLOOR, 8)
        skin(b, [[shell(sg * a, y, .030) for a in an] for y in (y0, y1)], DK, AXIS((y0 + y1) / 2))
        skin(b, [[shell(sg * a, y, .085) for a in an] for y in (y0, y1)], GN, AXIS((y0 + y1) / 2), away=True)
        headliner(b, sg, y0, y1)
        bay_plate(b, sg, y0, y1, 50, 98, IV, vs=4)
        bay_plate(b, sg, y0, y1, 107, A_FLOOR, GN, tmat=GN, trim=.02, vs=3, sides="TB")
        for a, w, mat in ((91.5, .0085, "crimson"), (88.6, .0020, GD)):
            G = []
            for y in (y0 + .058, y1 - .058):
                m = on_plate(sg * a, y, .0012)
                G.append([m @ V((0, w, 0)), m @ V((0, -w, 0))])
            skin(b, G, mat, AXIS((y0 + y1) / 2))
    for k, y in enumerate(RIBS):
        rib(b, y, sg, 4, A_FLOOR, nails=5)
    # stringer at the height of the elbows, brass on steel
    ys = linspace(RIBS[0], RIBS[-1], 7)
    z = 102.5
    skin(b, [[shell(sg * (z + da), y, off) for da, off in ((-3.2, .0), (-2.6, -.030), (2.6, -.030), (3.2, .0))] for y in ys], GN, AXIS(-.3), smooth=30)
    skin(b, [[shell(sg * (z + da), y, -.032) for da in (-.9, .9)] for y in ys], BR, AXIS(-.3))
    # half of the ridge beam, and the cut faces of the wall for the open set
    for off0, mat, xs in ((-.060, GN, ((0, -.060), (.048, -.060), (.060, .0))), (-.066, BR, ((0, -.066), (.012, -.061)))):
        skin(b, [[V((sg * x, y, shell(0, y, off).z)) for x, off in xs] for y in ys], mat, AXIS(-.3), smooth=30)
    an = linspace(0, A_FLOOR, 9)
    for y, w in ((RIBS[0], -1), (RIBS[-1], 1)):
        skin(b, [[shell(sg * a, y, o) for o in (-.045, .085)] for a in an], GN, V((0, y + w * 5, 1)))
    skin(b, [[V((0, y, shell(0, y, o).z)) for o in (-.06, .085)] for y in ys], GN, V((-sg * 5, 0, 2)))


def shell_left(b):
    wall(b, 1)
    shelf_left(b)
    lamp(b)


def shell_right(b):
    wall(b, -1)
    fittings_right(b)
    periscope(b)
    # the light conduit: a thin crystal rod under the ridge, held at every rib
    ys = linspace(-1.20, .62, 8)
    skin(b, [[V((x, y, shell(0, y, off).z)) for x, off in ((-.011, -.070), (-.006, -.086), (.006, -.086), (.011, -.070))] for y in ys], "crystal", AXIS(-.3), smooth=10)
    for y in RIBS[1:]:
        with b.at(T(0, y, shell(0, y).z - .082)):
            b.box((.050, .030, .030), mat=BR, bevel=0)


def shell_front(b):
    far = lambda a, off=0.0, y=-1.28: shell(a, y, off) if abs(a) <= A_FLOOR else V((lerp(shell(A_FLOOR, y, off).x, -shell(A_FLOOR, y, off).x, ((a % 360) - A_FLOOR) / (360 - 2 * A_FLOOR)), y, 0))
    ang = linspace(-180, 180, 31)
    wrap = lambda a: ((a + 180) % 360) - 180
    skin(b, [[opening(a, .06, -1.345), far(a if abs(a) <= A_FLOOR else (a % 360), .02)] for a in ang], DK, V((0, .5, 1.3)))
    skin(b, [[opening(a, .07, -1.505), lerp(opening(a, .07, -1.49), far(a if abs(a) <= A_FLOOR else (a % 360), .085), .75) + V((0, .06, 0)),
              far(a if abs(a) <= A_FLOOR else (a % 360), .085)] for a in ang], IV2, V((0, .5, 1.3)), away=True)
    for a0, a1, nu in ((-27, 27, 5), (30, 64, 4), (67, 103, 4)):
        for sg in ((1,) if a0 < 0 else (1, -1)):
            P = lambda u, v: lerp(opening(sg * lerp(a0, a1, u), .085, -1.332), shell(sg * lerp(a0, a1, u), -1.262, -.012), lerp(.0, .88, v))
            plate(b, P, nu, 2, V((0, .5, 1.3)), t=.012, trim=.012, mat=IV, tmat=BR, smooth=40)
    # ring of the hatch: jamb, seal, two brass beads
    rows = ((0, -1.520, GN), (0, -1.335, BR), (.010, -1.312, BR), (.020, -1.318, GN), (.052, -1.318, BR), (.066, -1.312, BR), (.078, -1.340, None))
    ang = linspace(0, 360, 33)
    skin(b, [[opening(a, d, y) for d, y, _ in rows] for a in ang], GN, V((0, .6, 1.46)), mats=[m for *_, m in rows[:-1]], smooth=50)
    skin(b, [[opening(a, d, y) for d, y in ((0, -1.520), (.065, -1.515))] for a in ang], BR, V((0, -4, 1.46)), smooth=50)
    studs(b, [(opening(a, .036, -1.318), Y) for a in linspace(0, 360, 17)[:-1]], .0085)
    for s in (-1, 1):                                                                  # hinge lugs above the opening
        with b.at(T(s * .24, -1.520, 1.935)):
            b.box((.05, .06, .05), mat=GN, bevel=.006)
    # wind chests with the two ranks of pipes
    for s in (1, -1):
        m = T(s * .675, -1.140, .860)
        with b.at(m):
            b.box((.330, .150, .070), mat=WD, bevel=0)
            for z in (-.037, .037):
                with b.at(T(0, .003, z)):
                    b.box((.338, .156, .010), mat=BR, bevel=0)
        tb(b, [(s * .60, -1.10, .83), (s * .60, -1.08, .66), (s * .52, -1.03, .50), (s * .40, -.97, .44)], .024, 6, CU, n=2)
        for i, (x, top) in enumerate(((.566, 1.835), (.626, 1.690), (.686, 1.525), (.746, 1.365))):
            organ_pipe(b, V((s * x, -1.140 - .012 * i, .900)), top, .0265 - .0012 * i, hurt=s < 0 and i == 1)
    charm(b)


def organ_pipe(b, p, top, r, hurt=False):
    """Tin pipe with a brass foot and a mouth that faces the rider."""
    h = top - p.z
    with b.at(T(*p)):
        foot = .085
        b.lathe([(r * .34, 0), (r, foot), (r, h)], segs=8, mats=[BR, ST], caps=(False, False), smooth=60)
        b.add([(x, y, h - .004) for x, y in circle(r * .97, 8)], [list(range(8))], DK)
        d = V((-.35 * (1 if p.x > 0 else -1), 1, 0)).normalized()
        with b.at(face(d * (r * .99) + UP * (foot + .004), d)):                       # mouth: dark cut, brass lips
            b.add([(-r * .62, .002, .002), (r * .62, .002, .002), (r * .62, .020, .001), (-r * .62, .020, .001)], [[0, 1, 2, 3]], DK)
            b.add([(-r * .72, .020, .004), (r * .72, .020, .004), (0, .020 + r * 2.3, .0015)], [[0, 1, 2]], BR)
            b.add([(-r * .72, -.012, .001), (r * .72, -.012, .001), (r * .66, .003, .0065), (-r * .66, .003, .0065)], [[0, 1, 2, 3]], BR)
        if hurt:                                                                       # mended: copper sleeve, two clips, leather
            z0 = h * .46
            p1 = b.lathe([(r * 1.02, z0), (r * 1.16, z0 + .006), (r * 1.16, z0 + .120), (r * 1.02, z0 + .126)], segs=8, mat=CU, caps=(False, False), smooth=60)
            p1["v"][:, 0] += .0015
            for z in (z0 + .016, z0 + .096):
                b.lathe([(r * 1.17, z), (r * 1.30, z + .005), (r * 1.17, z + .012)], segs=8, mat=ST, caps=(False, False), smooth=40)
                with b.at(T(*(d * r * 1.35 + UP * (z + .007)))):
                    b.box((.012, .018, .018), mat=ST, bevel=0)
            b.lathe([(r * 1.04, z0 - .05), (r * 1.15, z0 - .044), (r * 1.17, z0 - .002)], segs=8, mat=HA, caps=(False, False), smooth=60)


def shell_back(b):
    """Apse of ribs that meet behind the crystal; the column stands free in front of it."""
    C = V((0, .62, 1.16))

    def apse(a, s, off=0.0):
        f = math.radians(90 * s)
        if abs(a) <= A_FLOOR:
            p = shell(a, .62, off)
        else:                                                   # below the floor line: a flat cone closes the corner
            e = shell(A_FLOOR, .62, off).x
            p = V((lerp(e, -e, ((a % 360) - A_FLOOR) / (360 - 2 * A_FLOOR)), .62, -.03))
        q = C + (p - C) * math.cos(f)
        return V((q.x, .62 + (.44 + off) * math.sin(f), q.z))
    seen = V((0, .0, 1.1))
    an = linspace(-180, 180, 21)
    skin(b, [[apse(a, s, .050) for s in (0, .33, .66, .985)] for a in an], DK, seen)
    skin(b, [[apse(a, s, .100) for s in (0, .5, .985)] for a in linspace(-180, 180, 15)], GN, seen, away=True)
    edges = (-A_FLOOR, -104, -70, -33, 33, 70, 104, A_FLOOR)
    for a0, a1 in zip(edges, edges[1:]):
        low = max(abs(a0), abs(a1)) > 110
        P = lambda u, v: apse(lerp(a0 + 3.0, a1 - 3.0, u), lerp(.060, .60, v), -.010)
        plate(b, P, max(3, round((a1 - a0) / 13) + 1), [0, .42, 1], seen, t=.012, trim=.014, mat=GN if low else IV, tmat=GN if low else BR, smooth=45, sides="TB" if low else "LRTB")
    for a in edges[1:-1]:
        rows = []
        for s in linspace(.0, .74, 5):
            p = apse(a, s, .0)
            t = (apse(a + 2, s) - apse(a - 2, s)).normalized()
            n = (seen - p).normalized()
            n = (n - t * n.dot(t)).normalized()
            rows.append([p - t * .028 - n * .01, p - t * .020 + n * .045, p + t * .020 + n * .045, p + t * .028 - n * .01])
        skin(b, rows, GN, seen, smooth=30)
        skin(b, [[(r[1] * .7 + r[2] * .3) + (r[1] - r[0]) * .08, (r[1] * .3 + r[2] * .7) + (r[1] - r[0]) * .08] for r in rows], BR, seen)
        studs(b, [(r[1].lerp(r[2], .5) + (r[1] - r[0]).normalized() * .004, (r[1] - r[0])) for r in rows[:-1]], .008)
    with b.at(face((0, .62 + .405, 1.16), (0, -1, 0))):                                # boss where the ribs meet
        b.lathe([(.30, .0), (.30, .030), (.240, .040), (.225, .024), (0, .020)], segs=16, mats=[BR, BR, BR, GN], caps=(False, False), smooth=35)
        L = []                                                                         # a dial with thirteen strokes and no hands
        for k in range(13):
            a = TAU * k / 13 + TAU / 4
            r0 = .135 if k == 0 else .165
            L.append((r0 * math.cos(a), r0 * math.sin(a), .205 * math.cos(a), .205 * math.sin(a)))
        strips(b, T(0, 0, .0245), L[1:], .012, GD)
        strips(b, T(0, 0, .0245), L[:1], .022, "crimson")
    crystal_column(b)


LYRE = [V(p) for p in ((0, .800, .16), (0, .800, .88), (.215, .835, 1.060), (.440, .835, 1.330), (.500, .820, 1.620), (.390, .780, 1.930))]


def crystal_column(b):
    """Aether crystal behind the saddle in the shape of a lyre: one trunk, two arms that frame her head, brass at the bends."""
    rng = random.Random(5)

    def rod(p, q, r0, r1, n=6, point=False):
        p, q = V(p), V(q)
        L = (q - p).length
        with b.at(aim(p, q), R("Z", rng.uniform(0, 60))):
            k = [rng.uniform(.82, 1.12) for _ in range(n)]
            ring = lambda rr, z, sl=0.0: [V((rr * k[i] * math.cos(TAU * i / n), rr * k[i] * math.sin(TAU * i / n), z + sl * math.cos(TAU * i / n))) for i in range(n)]
            if point:
                b.loft([ring(r0 * .9, 0), ring(r0, L * .55, r0 * .6), ring(r0 * .08, L)], mat="crystal", caps=(False, True), smooth=5)
            else:
                b.loft([ring(r0, 0), ring((r0 + r1) * .54, L * rng.uniform(.4, .6), r0 * .5), ring(r1, L)], mat="crystal", caps=(False, False), smooth=5)

    def collar(p, d, r):
        turned(b, aim(V(p) - V(d).normalized() * .017, V(p) + V(d)), [(r * .92, 0), (r * 1.16, .016), (r * .92, .034)], 8, [BR, GD], smooth=60)
    rod(LYRE[0], LYRE[1], .060, .066)
    collar((0, .80, .52), UP, .068)
    with b.at(T(0, .803, .90)):                                                        # cast heart where the trunk forks
        b.lathe([(.070, -.060), (.088, -.045), (.092, .0), (.074, .040), (.030, .058), (0, .060)], segs=10, mats=[BR, GD, BR, GD, BR], caps=(False, False), smooth=45)
    for s in (-1, 1):
        q = [side(p, "l" if s > 0 else "r") for p in LYRE]
        for i, (r0, r1) in enumerate(((.044, .046), (.047, .044), (.043, .038), (.036, .028))):
            rod(q[i + 1], q[i + 2], r0, r1)
            d = q[i + 2] - q[i + 1]
            if i:
                collar(q[i + 1], d.normalized() + (q[i + 1] - q[i]).normalized(), (.0, .050, .049, .043)[i])
        for (i, f, d, r, L) in ((1, .55, (s * .8, -.35, .45), .020, .15), (2, .45, (s * .6, -.45, .75), .018, .13), (3, .35, (-s * .6, -.35, .80), .016, .12)):
            rod(q[i + 1].lerp(q[i + 2], f), q[i + 1].lerp(q[i + 2], f) + V(d).normalized() * L * (1 if s > 0 else .8), r, 0, 5, True)
        turned(b, aim(q[5] - V((0, 0, .02)), q[5] + (q[5] - q[4])), [(.036, 0), (.046, .010), (.046, .05), (.075, .07), (.075, .12)], 8, [BR, BR, BR, GN], smooth=40)
        rib_p, C = shell(s * 70, .62), V((0, .62, 1.16))                               # stay to the rib behind it, with its clamp
        w = V((0, .865, 0)) + (rib_p - C) * math.cos(math.asin(.245 / .44)) + V((0, 0, C.z))
        w -= V((w.x, .3, .15)).normalized() * .050
        tb(b, [q[3], w], .0085, 4, BR)
        with b.at(aim(w, w + V((s, .45, .1)))):
            b.box((.040, .040, .036), mat=BR, bevel=0)
        tb(b, [(s * .09, .72, .12), (s * .22, .50, .030), (s * .40, .30, .026)], .016, 5, HA, n=3)     # cable to the floor duct
    turned(b, T(0, .80, 0), [(.16, .02), (.16, .08), (.105, .12), (.095, .19), (.05, .20)], 10, [GN, BR, GN, BR], smooth=35)


def floor_deck(b):
    """Oak duckboards on a dark pan, a tread plate under the pedals, the lower hull."""
    ys = (-1.28, -.64, 0, .62)
    pan = lambda y, s, z=-.030: V((s * shell(A_FLOOR, y).x, y, z))
    skin(b, [[pan(y, -1), pan(y, 1)] for y in ys], DK, V((0, 0, 2)))
    skin(b, [[V((s * 1.10 * shell(A_FLOOR, y).x, y, -.010 - .075 * (1 - s * s))) for s in (-1, -.5, 0, .5, 1)] for y in ys], GN, V((0, 0, 2)), away=True)
    for s in (-1, 1):
        skin(b, [[pan(y, s), V((s * shell(A_FLOOR, y).x, y, .012)), V((s * (shell(A_FLOOR, y).x - .045), y, .012)), V((s * (shell(A_FLOOR, y).x - .050), y, -.03))] for y in ys], GN, V((0, 0, .8)), smooth=20)
    for y in (-1.28, .62):
        skin(b, [[V((s * .6, y + .0, z)) for z in (-.06, .0)] for s in (-1, 1)], GN, V((0, y * 9, 0)))
    rng = random.Random(3)
    w = .118
    for i in range(9):
        x = -.528 + .132 * i
        for y0, y1 in ((-.10, .60), (-1.24, -.72)):
            if i in (0, 8) and y1 < 0:
                continue
            e = rng.uniform(-.012, .012)
            with b.at(R("Z", 0)):
                board(b, T(x + rng.uniform(-.003, .003), (y0 + y1) / 2 + e, -.012 - rng.uniform(0, .004)) @ R("Z", 90), y1 - y0, w, .022, OAK, faces="yYZ")
    studs(b, [((-.528 + .132 * i + s * .035, y, -.002), UP) for i in range(9) for y in (-.06, .56) for s in (-1, 1)][::3], .008)
    # tread plate: raised diamonds rubbed bright where the boots slide
    with b.at(T(0, -.41, -.008)):
        b.box((1.12, .56, .016), mat=GN, bevel=0)
        pts = [(x * .14 + (.07 if j % 2 else 0), j * .095 - .238, j % 2) for j in range(6) for x in range(-4, 5) if abs(x * .14 + (.07 if j % 2 else 0)) < .50]
        vs, fs = [], []
        for x, y, f in pts:
            k, (dx, dy) = len(vs), ((.027, .011) if f else (.011, .027))
            vs += [(x - dx, y, .0085), (x, y - dy, .0085), (x + dx, y, .0085), (x, y + dy, .0085), (x, y, .0125)]
            fs += [[k, k + 1, k + 4], [k + 1, k + 2, k + 4], [k + 2, k + 3, k + 4], [k + 3, k, k + 4]]
        polish(b.add(vs, fs, ST, smooth=10), every=3)
    soil(b, (0, .05, 0), .34, .55)
    soil(b, (.3, -.2, 0), .20, .5)


# ------------------------------------------------------------------ hatch
def hatch_leaf(b):
    """Dished leaf with the vision slit, latch wheel, four rods and dogs; swings up and out."""
    ang = linspace(0, 360, 29)
    with b.bone("hatch"):
        rows = ((.962, -1.430, GN), (.962, -1.402, ST), (.915, -1.388, BR), (.885, -1.406, IV), (.55, -1.424, IV), (.01, -1.430, None))
        skin(b, [[opening(a, 0, y, k) for k, y, _ in rows] for a in ang], IV, V((0, .5, 1.46)), mats=[m for *_, m in rows[:-1]], smooth=40)
        rows = ((.962, -1.430, GN), (.962, -1.500, BR), (.915, -1.528, IV), (.10, -1.556, None))
        skin(b, [[opening(a, 0, y, k) for k, y, _ in rows] for a in ang], IV, V((0, -5, 1.46)), mats=[m for *_, m in rows[:-1]], smooth=40)
        for s in (-1, 1):
            flat(b, [(s * .24, -1.525, 1.940), (s * .24, -1.545, 1.86), (s * .24, -1.562, 1.66)], [.05, .05, .03], .014, GN)
            b.cyl((s * .24 - .05, -1.520, 1.935), (s * .24 + .05, -1.520, 1.935), .016, segs=6, mat=BR, bevel=0)
        # vision slit: thick glass with ground edges in a bolted brass casting
        m = face((0, -1.412, 1.520), Y)
        with b.at(m):
            b.prism(rect(.56, .185, .045), .014, mat=GN, bevel=0, back=False)
            border(b, rect(.52, .160, .040), .034, .046, BR, c=.010)
            o, q = rect(.452, .092, .018), rect(.424, .064, .010)
            b.add([(x, y, .018) for x, y in o] + [(x, y, .034) for x, y in q], [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)] + [list(range(8, 16))], ["crystal"] * 8 + ["daylight"], smooth=5)
            studs(b, [((x, y, .012), (0, 0, 1)) for x, y in ((-.262, .0), (.262, .0), (-.13, .086), (.0, .086), (.13, .086), (-.13, -.086), (.0, -.086), (.13, -.086))], .0095, ST, segs=5)
            strips(b, T(0, 0, .0345), [(0, -.031, 0, .031), (-.06, -.014, -.06, .014), (.06, -.014, .06, .014), (-.10, 0, .10, 0)], .0018, DK)
        tb(b, [(-.215, -1.352, 1.632), (-.10, -1.340, 1.640), (.10, -1.340, 1.640), (.215, -1.352, 1.632)], [.015, .021, .021, .015], 7, OX, caps=(True, True))
        for s in (-1, 1):
            b.cyl((s * .16, -1.41, 1.636), (s * .16, -1.345, 1.638), .008, segs=5, mat=BR, bevel=0)
        # outside: armoured brow over the slit
        with b.at(face((0, -1.548, 1.520), -Y)):
            b.prism(rect(.50, .13, .03), .022, mat=BR, bevel=0, back=False, taper=.94)
            b.prism(rect(.42, .060, .01), .024, mat="pane", bevel=0, back=False)
        # rods to the dogs
        for a in (52, 128, 232, 308):
            q = opening(a, -.045, -1.392)
            d = (q - WHEEL).normalized()
            tb(b, [WHEEL + d * .05 - Y * .012, q], .0080, 5, ST)
            with b.at(face(q, Y) @ R("Z", -a)):
                b.box((.060, .050, .034), mat=BR, bevel=0, taper=(.8, .8))
        turned(b, face(WHEEL - Y * .035, Y), [(.085, 0), (.085, .016), (.064, .030), (.022, .034)], 12, [GN, BR, GN], smooth=35)
        soil(b, WHEEL, .20, .62)
        strips(b, face((.13, -1.4215, 1.17), Y), [(0, 0, .05, .035), (.01, -.02, .075, .012), (-.02, .02, .01, .05), (.03, -.04, .07, -.018)], .0022, ST)
    with b.bone("hatch_wheel"):
        handwheel(b, face(WHEEL - Y * .005, Y), .112, BR, 4, 14, .050)


# ------------------------------------------------------------------ saddle
SADDLE = [  # y, then (x, z) from the middle outwards: 3 mm under her thighs and seat
    (-.265, (0, .775), (.040, .758), (.068, .690), (.085, .640), (.095, .600)),
    (-.225, (0, .806), (.046, .788), (.078, .705), (.104, .642), (.128, .588)),
    (-.170, (0, .782), (.050, .758), (.085, .693), (.130, .645), (.180, .600)),
    (-.100, (0, .752), (.052, .722), (.092, .690), (.145, .675), (.205, .630)),
    (-.020, (0, .742), (.052, .731), (.100, .705), (.152, .704), (.212, .660)),
    (.050, (0, .756), (.052, .745), (.100, .734), (.155, .766), (.214, .715)),
    (.110, (0, .792), (.058, .778), (.110, .792), (.160, .826), (.210, .765)),
    (.155, (0, .880), (.060, .874), (.112, .872), (.158, .856), (.196, .792)),
    (.185, (0, .872), (.060, .866), (.108, .860), (.150, .838), (.182, .770))]


def seat_saddle(b):
    with b.bone("seat"):
        rows = [[V((-x, y, z)) for x, z in r[::-1]] + [V((x, y, z)) for x, z in r[1:]] for y, *r in SADDLE]
        P = net(rows, smooth=True)
        vs = [0, .06, .125, .25, .375, .5, .625, .75, .82, .875, .94, 1]
        us = [0, .125, .25, .375, .44, .5, .56, .625, .75, .875, 1]
        p = plate(b, P, us, vs, V((0, 0, 3)), t=.026, mat=OX, walls="LRTB", smooth=75)
        pc = b.pieces[-1]
        rubbed(pc, lambda p: .55 * max(0, 1 - ((abs(p[0]) - .085) / .07) ** 2) * max(0, 1 - ((p[1] + .03) / .17) ** 2))
        seam = lambda u, a, c, n: [P(u, v) + UP * .0015 for v in linspace(a, c, n)]
        for u in (.335, .665):
            tb(b, seam(u, .03, .86, 9), .0042, 3, HA)
        tb(b, [P(u, .878) + V((0, -.002, .004)) for u in linspace(0.02, .98, 11)], .0062, 4, HA)
        tb(b, [P(u, .135) + V((0, 0, .003)) for u in linspace(.25, .75, 7)], .0050, 4, HA)
        nail = []
        for u, sg in ((.022, -1), (.978, 1)):
            nail += [(P(u, v), V((sg, 0, .35))) for v in linspace(.08, .92, 12)]
        nail += [(P(u, .985) + V((0, .002, -.006)), V((0, 1, .4))) for u in linspace(.12, .88, 9)]
        studs(b, nail, .0072, BR)
        with b.at(T(0, -.02, .652)):                                                   # wooden tree under the leather
            b.box((.104, .36, .070), mat=OAK, bevel=0)
        # brass rails, spring leaf of the back, cross plates
        for s in (-1, 1):
            flat(b, [(s * .060, -.262, .600), (s * .078, -.17, .618), (s * .088, -.02, .626), (s * .096, .13, .630), (s * .088, .215, .680), (s * .070, .238, .800), (s * .062, .222, .960), (s * .055, .192, 1.15)],
                 .026, .010, BR, across=X)
        for y in (-.17, .05):
            with b.at(T(0, y, .612)):
                b.box((.20, .050, .016), mat=GN, bevel=0)
        # back rest: four rolled channels in a brass frame
        yb = smooth_fn([(.960, .158), (1.06, .164), (1.16, .158), (1.285, .128)])
        half = smooth_fn([(.960, .118), (1.10, .140), (1.285, .128)])

        def Q(u, v, off=0.0):
            z = lerp(1.285, .960, v)
            q = 2 * u - 1
            return V((half(z) * q, yb(z) - .016 * q * q - .012 * abs(math.sin(math.pi * 4 * u)) ** .7 + off, z + .016 * (1 - q * q) * (1 - v)))
        us = [i / 4 + d for i in range(4) for d in (0, .045, .125, .205)] + [1]
        plate(b, Q, us, 5, V((0, -3, 1.1)), t=.026, mat=OX, walls="LRTB", smooth=75)
        rubbed(b.pieces[-1], lambda p: .5 * max(0, 1 - abs(p[2] - 1.20) / .08))
        ring = [Q(u, 0, .020) for u in linspace(0, 1, 6)] + [Q(1, v, .020) for v in (.33, .66)] + [Q(u, 1, .020) for u in linspace(1, 0, 6)] + [Q(0, v, .020) for v in (.66, .33)]
        cen = sum(ring, V((0, 0, 0))) / len(ring)
        tb(b, [cen + (p - cen) * 1.04 for p in ring + ring[:1]], .0085, 4, BR)
        skin(b, [[Q(u, v, .034) for v in (0, .5, 1)] for u in linspace(0, 1, 5)], HA, V((0, 3, 1.1)))
        # head rest on its own leaf
        flat(b, [(0, .206, 1.06), (0, .196, 1.24), (0, .206, 1.38), (0, .196, 1.50), (0, .176, 1.60)], .030, .009, BR)

        def H(u, v):
            q = 2 * u - 1
            return V((.098 * q * (1 - .10 * abs(2 * v - 1)), .134 - .020 * q * q - .012 * abs(math.sin(math.pi * 2 * u)) ** .6, lerp(1.655, 1.525, v)))
        plate(b, H, [0, .05, .25, .45, .5, .55, .75, .95, 1], 3, V((0, -3, 1.6)), t=.024, mat=OX, walls="LRTB", back=True, back_mat=HA, smooth=75)
        with b.at(face((0, .154, 1.59), Y)):
            b.prism(rect(.196, .128, .012), .006, mat=HA, bevel=0, back=False)
            b.prism(rect(.070, .060, .016), .016, mat=BR, bevel=0, back=False, taper=.8)
            studs(b, [((x, y, .006), (0, 0, 1)) for x, y in ((-.075, -.042), (.075, -.042), (.075, .042), (-.075, .042), (0, .049), (0, -.049))], .006, BR)
    # springs between column and saddle, telescopic pillar
    for s in (-1, 1):
        n, turns = 23, 3.6
        pts = [(s * .082 + .034 * math.cos(TAU * turns * i / (n - 1)), .050 + .034 * math.sin(TAU * turns * i / (n - 1)), lerp(.318, .598, i / (n - 1))) for i in range(n)]
        p = tb(b, pts, .0072, 3, ST)
        p["w"] = lambda q: {"seat": max(0, min(1, (q.z - .318) / .28)), "root": 1 - max(0, min(1, (q.z - .318) / .28))}
        turned(b, T(s * .082, .05, .300), [(.046, 0), (.046, .012), (.030, .020)], 8, BR, caps=(True, True))
    with b.at(T(0, .05, .292)):
        b.box((.27, .085, .022), mat=GN, bevel=0)
    turned(b, T(0, .05, 0), [(.185, 0), (.185, .018), (.150, .032), (.075, .055), (.050, .090), (.050, .285)], 12, [GN, BR, GN, GN, GN], smooth=40)
    studs(b, [((.167 * math.cos(a), .05 + .167 * math.sin(a), .024), UP) for a in linspace(0, TAU, 9)[:-1]], .010)
    turned(b, T(0, .05, .30), [(.024, 0), (.024, .30)], 8, ST, smooth=60)


def buckle(b, m, w=.052, h=.040, mat=BR):
    with b.at(m):
        border(b, rect(w, h), .009, .006, mat, seat=True)
        b.prism([(-.003, -h * .45), (.003, -h * .45), (.002, h * .45), (-.002, h * .45)], .007, mat=ST, bevel=0, back=False)


def harness_open(b):
    """Straps thrown over the back rest, lap belt hanging from the saddle."""
    with b.bone("seat"):
        for s, L in ((-1, .30), (1, .205)):
            c = [(.068, .190, 1.16), (.070, .188, 1.27), (.073, .160, 1.325), (.076, .118, 1.300), (.079, .125, 1.20), (.085, .128, 1.29 - L)]
            rows = [((s * x - .019, y, z), (s * x + .019, y, z)) for x, y, z in c]
            ribbon(b, rows, HA, lambda p: V((0, .0 if p.y < .16 else .5, 1.6 if p.z > 1.29 else 1.1)) if True else None)
            buckle(b, face((s * .0835, .122, 1.325 - L), (0, -1, .05)))
        for s, L in ((-1, .30), (1, .36)):
            rows = [((s * x, y - .018, z), (s * x, y + .018, z)) for x, y, z in ((.150, .130, .858), (.196, .125, .815), (.226, .118, .740), (.232, .112, .62), (.236, .108, .86 - L))]
            ribbon(b, rows, HA, V((s * 3, .1, .9)))
            buckle(b, face((s * .238, .108, .875 - L), (s, 0, .02), up=UP), .046, .044)


STRAP = [  # pairs of edge points, her left side, 7 mm above the clothes
    ((0.066, 0.112, 1.238), (0.104, 0.106, 1.235)), ((0.070, 0.106, 1.280), (0.108, 0.098, 1.270)), ((0.076, 0.084, 1.345), (0.114, 0.078, 1.330)),
    ((0.078, 0.054, 1.389), (0.116, 0.051, 1.376)), ((0.079, 0.008, 1.408), (0.117, 0.008, 1.398)), ((0.078, -0.034, 1.416), (0.116, -0.033, 1.405)),
    ((0.076, -0.080, 1.408), (0.114, -0.083, 1.400)), ((0.073, -0.118, 1.365), (0.111, -0.126, 1.366)), ((0.069, -0.136, 1.318), (0.107, -0.140, 1.318)),
    ((0.062, -0.143, 1.262), (0.100, -0.152, 1.264)), ((0.052, -0.147, 1.212), (0.090, -0.163, 1.216)), ((0.038, -0.142, 1.158), (0.076, -0.145, 1.164)),
    ((0.024, -0.118, 1.116), (0.062, -0.116, 1.121)), ((0.013, -0.103, 1.078), (0.051, -0.101, 1.083)),
]
WAIST = [
    ((0.150, 0.118, 0.900), (0.150, 0.124, 0.868)), ((0.164, 0.090, 0.960), (0.166, 0.090, 0.928)), ((0.152, 0.040, 0.985), (0.156, 0.042, 0.953)),
    ((0.140, 0.000, 1.000), (0.148, 0.000, 0.968)), ((0.126, -0.030, 1.010), (0.130, -0.032, 0.978)), ((0.108, -0.066, 1.018), (0.102, -0.058, 0.986)),
    ((0.064, -0.080, 1.026), (0.060, -0.074, 0.994)), ((0.013, -0.090, 1.036), (0.012, -0.084, 1.004)),
]


def harness_worn(b):
    """The same straps closed over Kite: laid on her jacket in the riding pose."""
    if not STRAP:
        return
    with b.bone("seat"):
        for s in (-1, 1):
            m = MIRROR if s < 0 else Matrix.Identity(4)
            with b.at(m):
                ribbon(b, STRAP, HA, lambda p: V((p.x, .01, 1.15)) + (p - V((p.x, .01, 1.15))) * 9)
                ribbon(b, WAIST, HA, lambda p: p + V((p.x, p.y, 0)) * 9)
                k = len(STRAP) * 2 // 3
                c = (V(STRAP[k][0]) + V(STRAP[k][1])) / 2
                n = (V(STRAP[k][1]) - V(STRAP[k][0])).cross(V(STRAP[k + 1][0]) - V(STRAP[k - 1][0])).normalized()
                n = n if n.y < 0 else -n
                buckle(b, face(c + n * .002, n), .052, .036)
        c = (V(STRAP[-1][0]) + V(WAIST[-1][0])) / 2
        turned(b, face((0, c.y - .006, c.z - .004), (0, -1, .10)), [(.040, 0), (.040, .007), (.034, .011), (.026, .008), (.010, .012), (0, .012)], 12, [BR, BR, BR, GN, GD], smooth=40)


# ------------------------------------------------------------------ control arms, pedals
def ctrl(b, s):
    """Jointed arm with a sword hilt as its end: leather grip, knuckle bow, three lames over the back of the hand."""
    with b.at(MIRROR if s == "r" else Matrix.Identity(4)):
        # pillar beside the saddle
        turned(b, T(ARM_S.x, ARM_S.y, 0), [(.080, 0), (.080, .016), (.034, .060), (.030, .56), (.044, .575), (.044, .655)], 8, [GN, BR, GN, GN, BR], smooth=40, caps=(False, True))
        for q in (-1, 1):
            with b.at(T(ARM_S.x + q * .034, ARM_S.y, .690)):
                b.box((.012, .060, .105), mat=GN, bevel=0)
        tb(b, [(ARM_S.x, ARM_S.y + .045, .12), (ARM_S.x + .005, ARM_S.y + .055, .35), (ARM_S.x, ARM_S.y + .050, .60)], .011, 5, HA, n=2)
        with b.bone(f"ctrl_{s}_1"):
            joint(b, ARM_S, X, .036, .050)
            bar8(b, ARM_S, ARM_E, ((.06, .030, .046), (.16, .036, .060), (.60, .034, .050), (.94, .028, .040)), IV, mats=[BR, IV, BR])
            tb(b, [ARM_S + V((0, .012, -.058)), ARM_S.lerp(ARM_E, .55) + V((0, 0, -.050))], .0125, 7, GN, caps=(True, True))
            tb(b, [ARM_S.lerp(ARM_E, .5) + V((0, 0, -.050)), ARM_E + V((0, .006, -.036))], .0070, 6, ST)
        ax = (ARM_W - ARM_E).cross(ARM_E - ARM_S).normalized()
        with b.bone(f"ctrl_{s}_2"):
            joint(b, ARM_E, ax, .031, .056)
            bar8(b, ARM_E, ARM_W, ((.08, .026, .040), (.20, .030, .044), (.72, .024, .032), (.93, .018, .022)), IV, mats=[BR, GN, BR])
            tb(b, [ARM_E.lerp(ARM_W, .14) + V((.006, 0, .022)), ARM_E.lerp(ARM_W, .86) + V((.006, 0, .014))], .0058, 5, CU)
        M = Matrix((G_FI, G_BK, G_AX)).transposed().to_4x4()
        M.translation = GRIP
        with b.at(M):
            with b.bone(f"ctrl_{s}_3"):
                turned(b, T(0, 0, -.105), [(.008, -.018), (.022, -.002), (.010, .017)], 8, BR, smooth=75, caps=(True, False))
                top = "crimson" if s == "r" else IV
                p = b.lathe([(.011, -.088), (.0215, -.084), (.0215, -.064), (.0205, -.060), (.0245, -.005), (.0210, .054), (.0220, .058), (.0220, .068), (.0125, .074), (.0165, .084), (.0, .096)],
                            segs=8, mats=[BR, BR, BR, HA, HA, BR, BR, BR, top, top], caps=(True, False), smooth=55)
                rubbed(p, lambda q: .9 if abs((q - np.array(GRIP[:])) @ np.array(G_AX[:])) < .055 else .6)
                polish(tb(b, [(.004, 0, .070), (.032, 0, .084), (.060, .002, .077), (.077, .004, .050), (.083, .006, .0), (.072, .004, -.052), (.040, 0, -.079), (.004, 0, -.078)], .0058, 5, BR), every=3)
                flat(b, [(.024, -.004, .040), (.050, -.006, .034), (.058, -.006, .016)], .012, .004, ST, across=(0, 1, 0))
                for z in (-.070, .066):
                    tb(b, [(.004, .016, z), (.020, .050, z * .80)], .0048, 4, BR)
            with b.bone(f"ctrl_{s}_guard"):
                for k, (a0, a1, r) in enumerate(((30, 62, .0690), (58, 92, .0655), (88, 128, .0620))):
                    w0, w1 = .052 - .003 * k, .050 - .006 * k                          # lames like those of a gauntlet
                    P = lambda u, v: V(((r + .005 * v - .010 * (2 * u - 1) ** 2) * math.cos(math.radians(lerp(a0, a1, v))), (r + .005 * v - .010 * (2 * u - 1) ** 2) * math.sin(math.radians(lerp(a0, a1, v))) + .002, lerp(-w0, w0, u) * lerp(1, w1 / w0, v)))
                    plate(b, P, 4, 2, V((.2, .9, 0)), t=.003, trim=.007, sides="B", mat=IV, tmat=GD, walls="LRB", back=True, smooth=60)


def controls(b):
    for s in "lr":
        ctrl(b, s)
        pedal(b, s)
    # brake lever on her right with the scarf over it
    with b.bone("lever_brake"):
        d = (BRAKE1 - BRAKE0).normalized()
        flat(b, [BRAKE0, BRAKE0.lerp(BRAKE1, .5), BRAKE0 + d * .78], [.040, .030, .022], .014, ST, across=Y)
        p = turned(b, aim(BRAKE0 + d * .76, BRAKE1), [(.012, 0), (.018, .006), (.0175, .020), (.020, .09), (.017, .150), (.021, .158), (.019, .178), (0, .186)], 8, [BR, BR, HA, HA, BR, BR, BR], smooth=60)
        polish(p, every=2)
        tb(b, [BRAKE0 + d * .70 + Y * -.022, BRAKE0 + d * .82 + Y * -.040, BRAKE0 + d * .90 + Y * -.042], .005, 4, BR)
    with b.at(T(BRAKE0.x, BRAKE0.y, .045)):                                            # toothed quadrant on the floor
        b.box((.060, .22, .09), mat=GN, bevel=0)
        with b.at(T(.033, 0, .03) @ R("Y", 90)):
            b.lathe([(.022, 0), (.022, .010), (.008, .014)], segs=6, mat=BR, caps=(False, True))
    scarf(b)


def scarf(b):
    """Her red scarf, slung once around the brake lever."""
    d = (BRAKE1 - BRAKE0).normalized()
    c = BRAKE0 + d * .815
    rng = random.Random(8)
    with b.bone("scarf_1"):
        for k, (z, r, tilt) in enumerate(((0, .034, 14), (.022, .031, -10))):
            with b.at(aim(c + d * z, c + d * (z + 1)), R("X", tilt)):
                p = b.lathe([(r * .62, -.018), (r * 1.10, -.010), (r * 1.14, .006), (r * .60, .020)], segs=8, mat="cloth_red", caps=(False, False), smooth=70)
                p["v"][:, 2] += [rng.uniform(-.004, .004) for _ in p["v"]]
        for s, L, w, dx in ((1, .36, .085, .012), (-1, .27, .078, -.014)):
            rows = []
            for i, t in enumerate(linspace(0, 1, 6)):
                row = []
                for j, u in enumerate(linspace(-1, 1, 5)):
                    f = .012 * math.sin(j * 2.3 + s + t * 1.5) * (1 - .3 * t)
                    row.append(c + V((-.036 * (1 if s > 0 else .4) - .012 * t + f + dx * .4, s * .024 + w * u * (.28 + .30 * t) + .02 * t * s, -.004 - L * t - .012 * (u * s) * t)))
                rows.append(row)
            wf = lambda q, top=c.z: {"scarf_1": 1 - max(0, min(1, (top - .10 - q.z) / .16)), "scarf_2": max(0, min(1, (top - .10 - q.z) / .16))}
            for away in (False, True):
                off = V((-.0025 if away else .0025, 0, 0))
                p = skin(b, [[q + off for q in r] for r in rows], "cloth_red", c + V((3, 0, -.2)), away=away, smooth=80)
                p["w"] = wf
            hem = [rows[-1][j] + V((0, 0, -.018 - .006 * (j % 2))) for j in range(5)]
            p = skin(b, [[rows[-1][j] + V((.003, 0, .004)), hem[j]] for j in range(5)], "canvas", c + V((3, 0, -.3)), smooth=80)
            p["w"] = wf
            p = skin(b, [[rows[-1][j] + V((-.003, 0, .004)), hem[j]] for j in range(5)], "canvas", c + V((-3, 0, -.3)), smooth=80)
            p["w"] = wf


def pedal(b, s):
    """Stirrup on a treadle: plate with ribs, heel cup, brass bow over the instep, push rod."""
    with b.at(MIRROR if s == "r" else Matrix.Identity(4)):
        x = F_DIR.cross(F_UP).normalized()
        M = Matrix((-x if x.x < 0 else x, F_DIR, F_UP)).transposed().to_4x4()
        if M.determinant() < 0:
            M = Matrix((x if x.x < 0 else -x, F_DIR, F_UP)).transposed().to_4x4()
        M.translation = HEEL
        with b.bone(f"pedal_{s}"), b.at(M):
            with b.at(T(0, 0, -.012)):
                b.prism([(-.040, -.030), (.040, -.030), (.050, .02), (.060, .16), (.056, .30), (.030, .325), (-.030, .325), (-.056, .30), (-.060, .16), (-.050, .02)], .012, mat=GN, bevel=0, side_mat=BR)
            for k in range(5):
                y0 = .094 + .042 * k
                polish(b.add([(-.047, y0, 0), (.047, y0, 0), (.047, y0 + .006, .0034), (-.047, y0 + .006, .0034), (.047, y0 + .014, 0), (-.047, y0 + .014, 0)], [[0, 1, 2, 3], [3, 2, 4, 5]], ST, smooth=10))
            skin(b, [[V((.046 * math.sin(a), .004 - .046 * math.cos(a) * .8, z)) for z in (-.004, .042)] for a in linspace(-1.45, 1.45, 7)], BR, V((0, .10, .02)))
            skin(b, [[V((.050 * math.sin(a), .004 - .050 * math.cos(a) * .8, z)) for z in (-.012, .042)] for a in linspace(-1.45, 1.45, 7)], BR, V((0, .10, .02)), away=True)
            arc = [V((.0725 * math.sin(a), .165 + .012 * math.cos(a), .150 * math.cos(a) ** .8 if math.cos(a) > 0 else 0)) for a in linspace(-math.pi / 2, math.pi / 2, 8)]
            arc = [V((-.064, .165, -.010))] + arc + [V((.064, .165, -.010))]
            polish(flat(b, arc, .030, .0065, BR, across=(0, 1, 0), caps=False, smooth=50), every=4)
            tb(b, [(0, .177, .150), (0, .177, .166)], .012, 6, BR, caps=(False, True))
        # hinge block, push rod into the floor
        with b.at(T(HEEL.x, HEEL.y + .01, .070)):
            b.box((.075, .050, .135), mat=GN, bevel=0, taper=(.75, .8))
        b.cyl(HEEL + V((-.050, .008, -.022)), HEEL + V((.050, .008, -.022)), .016, segs=7, mat=BR, bevel=0)
        q = HEEL + F_DIR * .22
        tb(b, [(q.x, q.y, .0), (q.x, q.y, .080)], .020, 7, GN, caps=(False, True))
        with b.bone(f"pedal_{s}"):
            tb(b, [(q.x, q.y, .070), (q.x, q.y, .170)], .0105, 6, ST)


# ------------------------------------------------------------------ organ console
def gauge(b, i):
    x, h, r, val = DIALS[i]
    m = face(panel_at(x, h), PANEL_N)
    at = lambda q: math.radians(225 - 270 * q)
    with b.at(m):
        n = 16 if r > .05 else 12
        b.lathe([(r * 1.16, 0), (r * 1.14, .017), (r * .97, .008)], segs=n, mats=[BR, GD], caps=(False, False), smooth=60)
        b.add([(*p, .009) for p in circle(r, n)] + [(0, 0, .009)], [[k, (k + 1) % n, n] for k in range(n)], IV, smooth=80)
        vs, fs, ms = [], [], []

        def mark(a, r0, r1, w, mat, z=.0102):
            c, s = math.cos(a), math.sin(a)
            k = len(vs)
            vs.extend([(r0 * c + w * s, r0 * s - w * c, z), (r1 * c + w * s, r1 * s - w * c, z), (r1 * c - w * s, r1 * s + w * c, z), (r0 * c - w * s, r0 * s + w * c, z)])
            fs.append([k, k + 1, k + 2, k + 3])
            ms.append(mat)
        for k in range(11):
            mark(at(k / 10), r * (.66 if k % 5 == 0 else .76), r * .90, r * (.030 if k % 5 == 0 else .016), DK)
        for k in range(3):
            mark(at(.82 + .07 * k), r * .54, r * .62, r * .078, "crimson")
        b.add(vs, fs, ms)
        with b.bone(f"needle_{i + 1}"), b.at(R("Z", math.degrees(at(val)))):
            b.prism([(-r * .26, -r * .045), (r * .62, -r * .030), (r * .84, 0), (r * .62, r * .030), (-r * .26, r * .045)], .0022, mat="gun" if i else "crimson", bevel=0, back=False)
            b.pieces[-1]["v"] += np.array((b.matrix.to_3x3() @ V((0, 0, .0122)))[:])
            b.lathe([(r * .11, .010), (r * .10, .0165), (0, .018)], segs=7, mat=BR, caps=(False, False), smooth=40)


CASE = [(-.600, .690), (-.600, .768), (-.785, .802), (-.872, 1.022), (-.975, 1.032), (-1.000, 1.010), (-1.000, .0), (-.880, .0), (-.820, .520)]       # side view (y, z)


def console(b):
    hw = .385
    G = [[V((x, y, z)) for y, z in CASE + CASE[:1]] for x in (-hw, hw)]
    skin(b, G, WD, V((0, -.85, .6)), away=True, smooth=20, mats=[WD, GN, GN, WD, WD, GN, WD, GN, WD])
    for s in (-1, 1):                                                                  # cheeks of the organ case, brass edge
        with b.at(T(hw if s > 0 else -hw - .030, 0, 0) @ R("Y", 90) @ R("Z", 90)):
            out = [(y, z) for y, z in CASE]
            big = [(y + (.016 if y > -.9 else -.010), z + (.016 if z > .6 else 0)) for y, z in out]
            b.prism(big, .030, mat=WD, bevel=0)
        edge = [V((s * (hw + .016), y + (.019 if y > -.9 else -.012), z + .019)) for y, z in CASE[:6]]
        polish(tb(b, edge, .0062, 4, BR), every=3)
        studs(b, [(V((s * (hw + .031), y, z)), (s, 0, 0)) for y, z in ((-.66, .72), (-.90, .96), (-.95, .60), (-.95, .25))], .012, BR, segs=5)
    with b.at(T(0, -.606, .735)):                                                      # brass rail where the hands rest
        polish(b.box((.70, .016, .030), mat=BR, bevel=.004))
    # lever table
    d = V((0, -.785, .802)) - V((0, -.600, .768))
    tab = lambda x, t, off=0.0: V((x, -.600, .768)) + d * t + d.normalized().cross(X).normalized() * (off if d.cross(X).z > 0 else -off)
    nt = (tab(0, 0, 1) - tab(0, 0, 0)).normalized()
    mt = face(tab(0, .5, .001), nt, up=-Y)
    with b.at(mt):
        b.prism(rect(.500, .164, .012), .004, mat=BR, bevel=0, back=False)
        L = []
        strips(b, T(0, 0, .0045), [(-x, -.064, -x, .058) for x, _ in LEV], .016, DK, z=.0004)
        for i, (x, _) in enumerate(LEV):                                               # pips instead of numbers
            for k in range(i + 1):
                L.append((-x + .019 + .006 * (k // 3), -.060 + .008 * (k % 3), -x + .019 + .006 * (k // 3), -.056 + .008 * (k % 3)))
        strips(b, T(0, 0, .0045), L, .004, DK, z=.0004)
        studs(b, [((x, y, .004), (0, 0, 1)) for x in (-.24, .24) for y in (-.07, .07)], .007, ST, segs=5)
    for i, (x, a) in enumerate(LEV):
        q = R("X", -a).to_3x3()
        o = V((x, LEV_Y, LEV_Z))
        with b.bone(f"lever_{i + 1}"):
            flat(b, [o + q @ V((0, 0, z)) for z in (.055, .12, .190)], [.016, .012, .010], .007, BR, caps=False)
            m = Matrix.Translation(o) @ q.to_4x4() @ T(0, 0, .186)
            knob = "crimson" if i == 5 else CU if i == 2 else IV
            p = turned(b, m, [(.011, 0), (.0080, .014), (.0185, .027), (.0160, .046), (0, .054)], 8, [BR, knob, knob, knob], smooth=80)
            polish(p, every=3)
    for s in (-1, 1):                                                                  # stop knobs, pulled to different lengths
        for k, (x, t, L) in enumerate(((.288, .24, .020), (.345, .48, .046), (.288, .74, .034))):
            L = L if s > 0 else .062 - L
            turned(b, face(tab(s * x, t), nt), [(.0055, 0), (.0055, L), (.0175, L + .005), (.0150, L + .015), (0, L + .014)], 7, [BR, BR, BR, IV], smooth=40)
    # gauge panel
    c = (PANEL0 + PANEL1) / 2
    with b.at(face(c, PANEL_N)):
        border(b, rect(.752, .216, .012), .012, .010, BR, seat=True)
        studs(b, [((x, y, .002), (0, 0, 1)) for x in (-.355, .355) for y in (-.088, .088)] + [((x, -.082, .002), (0, 0, 1)) for x in (-.225, -.075, .075, .225)], .0068)
    for i in range(5):
        gauge(b, i)
    # spirit level on top of the case
    with b.at(T(0, -.918, 1.032)):
        b.box((.150, .026, .010), mat=BR, bevel=0)
        for s in (-1, 1):
            with b.at(T(s * .062, 0, .014)):
                b.box((.014, .024, .024), mat=BR, bevel=0)
        tb(b, [(-.056, 0, .015), (.056, 0, .015)], .0080, 7, "glass")
        for s in (-1, 1):
            b.cyl((s * .016 - .001, 0, .015), (s * .016 + .001, 0, .015), .0086, segs=7, mat=DK, bevel=0, caps=(False, False))
        with b.bone("bubble"):
            tb(b, [(-.011, 0, .0185), (-.006, 0, .0200), (.006, 0, .0200), (.011, 0, .0185)], [.0015, .0055, .0055, .0015], 6, "daylight", caps=(True, True))
    compass(b)
    speaking_tube(b)
    photo(b)
    tb(b, [(-.25, -.86, .46), (-.27, -.80, .30), (-.33, -.70, .10), (-.36, -.62, .02)], .018, 6, HA, n=2)              # loom from the case to the floor
    tb(b, [(.20, -.86, .44), (.22, -.80, .25), (.30, -.72, .06), (.34, -.70, .01)], .014, 6, CU, n=2)
    soil(b, (0, -.60, .75), .16, .7)


def compass(b):
    """Dry compass in two gimbal rings on a fork."""
    c = COMPASS
    turned(b, T(c.x, c.y, 1.030), [(.034, 0), (.034, .006), (.014, .012), (.010, .020)], 10, BR, smooth=40)
    fork = [V((c.x + .062 * math.sin(a), c.y, c.z - .052 * math.cos(a) + .010)) for a in linspace(-1.75, 1.75, 7)]
    flat(b, fork, .012, .005, BR, across=Y, caps=True, smooth=50)
    with b.bone("compass_ring"), b.at(T(*c)):
        b.lathe([(.054, -.005), (.055, .005), (.049, .005), (.049, -.005)], segs=14, mat=GD, caps=(False, False), smooth=40)
        for s in (-1, 1):
            b.cyl((s * .053, 0, 0), (s * .063, 0, 0), .004, segs=5, mat=ST, bevel=0)
    with b.bone("compass_bowl"), b.at(T(*c)):
        b.lathe([(.014, -.034), (.036, -.014), (.042, .005), (.036, .003), (0, .002)], segs=12, mats=[BR, BR, GD, IV], caps=(False, False), smooth=50)
        for s in (-1, 1):
            b.cyl((0, s * .040, 0), (0, s * .050, 0), .0035, segs=5, mat=ST, bevel=0)
    with b.bone("compass_card"), b.at(T(*c)):
        star = [(.031 if i % 4 == 0 else .019 if i % 2 == 0 else .007, TAU * i / 16 + TAU / 4) for i in range(16)]
        b.add([(0, 0, .0062)] + [(r * math.cos(a), r * math.sin(a), .0045) for r, a in star], [[0, 1 + i, 1 + (i + 1) % 16] for i in range(16)], ["crimson" if i in (0, 15) else DK if i % 2 else GN for i in range(16)], smooth=5)


def speaking_tube(b):
    """Brass mouthpiece on a leather hose, in its hook on the left cheek; beside it the jack with the plug of her headset."""
    hook = V((.455, -.765, .905))
    with b.at(aim(hook, hook + V((-.25, .62, .74)))):
        b.lathe([(.011, -.05), (.014, .020), (.039, .076), (.034, .074), (.010, .030)], segs=10, mats=[BR, BR, GD, GN], caps=(False, False), smooth=50)
        b.lathe([(.013, -.012), (.019, -.009), (.019, .004), (.013, .007)], segs=8, mat=HA, caps=(False, False), smooth=50)
    e = hook - V((-.25, .62, .74)).normalized() * .05
    tb(b, [e, e + V((.03, -.05, -.10)), (.52, -.90, .62), (.50, -1.00, .58), (.54, -1.08, .68), (.560, -1.10, .825)], .0115, 5, HA, n=2)
    flat(b, [(.412, -.765, .870), (.440, -.765, .868), (.458, -.765, .880)], .020, .005, BR, across=Y)
    j = V((.415, -.680, .700))
    turned(b, face(j, X), [(.026, 0), (.026, .005), (.014, .008), (.014, .012), (0, .012)], 9, [BR, BR, GN, DK], smooth=40)
    turned(b, face(j + X * .010, X), [(.008, 0), (.011, .004), (.011, .030), (.006, .040)], 7, [BR, "bone", BR], smooth=50)
    tb(b, [j + X * .048, j + V((.085, .015, -.03)), j + V((.095, .07, -.18)), j + V((.060, .17, -.25)), j + V((.03, .30, -.20)), j + V((.05, .46, -.12)), j + V((.030, .64, -.10))], .0055, 3, HA, n=2)


def photo(b):
    """A sketch of two people in a small brass frame, no writing."""
    m = face((.152, -.926, 1.088), (-.12, 1, .22))
    with b.at(m):
        b.prism(rect(.078, .098), .004, mat=HA, bevel=0)
        b.add([(x, y, .0046) for x, y in rect(.066, .086)], [[0, 1, 2, 3]], "bone")
        border(b, rect(.080, .100), .0075, .009, BR, seat=True)
        for x, h, r in ((-.012, .012, .0095), (.014, .002, .0080)):
            b.add([(x + r * math.cos(t), h + r * 1.15 * math.sin(t), .0052) for t in linspace(0, TAU, 8)[:-1]], [list(range(7))], DK)
            b.add([(x - .018, -.036, .0050), (x + .018, -.036, .0050), (x + .012, h - .018, .0050), (x, h - .010, .0050), (x - .012, h - .018, .0050)], [[0, 1, 2, 3, 4]], GN)


# ------------------------------------------------------------------ fittings on the walls, things of hers
def on_plate(a, y, off=0.0, up=UP, rows=4, a0=50, a1=98):
    """Frame on an upper wall plate as it is built (flat between its rows), +Z into the room, +Y up."""
    sg, a = (1 if a > 0 else -1), abs(a)
    k = min(int((a - a0) / (a1 - a0) * (rows - 1)), rows - 2)
    b0, b1 = (a0 + (a1 - a0) * (k + i) / (rows - 1) for i in (0, 1))
    y0, y1 = next((c + .040, d - .040) for c, d in zip(RIBS, RIBS[1:]) if c <= y <= d)
    (p, q), (p1, q1) = ([shell(sg * e, c, -.012) for e in (b0, b1)] for c in (y0, y1))
    u, v = (y - y0) / (y1 - y0), (a - b0) / (b1 - b0)
    n = (q1 - p).cross(p1 - q).normalized()
    c = p.lerp(p1, u).lerp(q.lerp(q1, u), v)
    n = n if n.dot(AXIS(y) - c) > 0 else -n
    return face(c + n * (off + .0006), n, up=up)


def on_wall(a, y, off=-.02):
    """Frame on a side wall: +Z into the room, +Y up."""
    return face(shell(a, y, off), normal_in(a, y))


def inspection(b, m, w=.30, h=.20, mat=IV2):
    with b.at(m):
        b.prism(rect(w, h, .03), .010, mat=mat, bevel=0, back=False)
        studs(b, [((x, y, .010), (0, 0, 1)) for x in (-w / 2 + .022, 0, w / 2 - .022) for y in (-h / 2 + .020, h / 2 - .020)], .0095)
        flat(b, [(-.05, 0, .010), (-.045, 0, .034), (.045, 0, .034), (.05, 0, .010)], .014, .007, BR, across=(0, 1, 0), caps=False)
        soil(b, (0, 0, .01), .09, .6)


def shelf_left(b):
    """Map, tin mug, cable loom and inspection plates on her left."""
    a0, a1, y0, y1 = 61, 84, -.555, -.085
    fold = lambda u, v: .006 * (abs(((u * 4) % 2) - 1) + abs(((v * 3) % 2) - 1))
    P = lambda u, v, o=0.0: shell(lerp(a0, a1, v) + 1.5 * (u - .5), lerp(y0, y1, u), -.024 - fold(u, v) - .010 * (v > .99) - o)
    sheet_in(b, P, linspace(0, 1, 9), linspace(0, 1, 7), "bone")
    lines = [[(.10, .85), (.22, .70), (.30, .72), (.44, .52), (.58, .50), (.70, .30), (.86, .22)], [(.05, .35), (.20, .30), (.36, .38), (.52, .22), (.66, .18)], [(.45, .95), (.50, .80), (.66, .74), (.80, .60), (.95, .58)]]
    for k, ln in enumerate(lines):
        pts = [q for p, c in zip(ln, ln[1:]) for q in (p, ((p[0] + c[0]) / 2, (p[1] + c[1]) / 2))] + [ln[-1]]
        w = .008 if k == 0 else .0036
        skin(b, [[P(u, v - w / 2, .0016), P(u, v + w / 2, .0016)] for u, v in pts], "crimson" if k == 0 else GN, AXIS(-.3))
    for cu, cv, ru, rv in ((.24, .28, .10, .12), (.24, .28, .055, .06), (.72, .76, .13, .10)):
        ring = [(cu + ru * math.cos(x) * (1 + .18 * math.sin(3 * x)), cv + rv * math.sin(x)) for x in linspace(0, TAU, 12)]
        skin(b, [[P(u, v, .0016), P(cu + (u - cu) * .965, cv + (v - cv) * .965, .0016)] for u, v in ring], GN, AXIS(-.3))
    for u, v in ((.86, .22), (.30, .72)):                                              # where she crossed something out
        for s in (-1, 1):
            skin(b, [[P(u - .035, v - s * .06 - .008, .002), P(u - .035, v - s * .06 + .008, .002)], [P(u + .035, v + s * .06 - .008, .002), P(u + .035, v + s * .06 + .008, .002)]], "crimson", AXIS(-.3))
    for u, v in ((.03, .03), (.97, .03), (.50, .02)):
        m = face(P(u, v, .001), normal_in(70, -.3))
        with b.at(m):
            b.prism(rect(.022, .030, .004), .006, mat=BR, bevel=0, back=False)
    for k in range(3):
        m = on_plate(70, -.915 - .062 * (k - 1), .0)
        with b.at(m):
            b.lathe([(.013, -.070), (.015, -.060), (.015, -.052)], segs=6, mats=[BR, BR], caps=(True, False), smooth=60)
            b.lathe([(.0120, -.052), (.0125, .046)], segs=6, mat="crystal" if k < 2 else "pane", caps=(False, False), smooth=5)
            b.lathe([(.015, .046), (.015, .056), (.006, .070)], segs=6, mat=BR, caps=(False, True), smooth=60)
            for q in b.pieces[-3:]:
                q["v"] = (np.array(q["v"]) @ np.array(m.to_3x3()) - np.array(m.translation) @ np.array(m.to_3x3()))[:, [0, 1, 2]]
                q["v"] = np.stack([q["v"][:, 0], q["v"][:, 2], q["v"][:, 1] + .024], 1) @ np.array(m.to_3x3()).T + np.array(m.translation)
                q["f"] = [f[::-1] for f in q["f"]]
    for h in (-.036, .030):
        m = on_plate(70, -.915, .0)
        with b.at(m):
            flat(b, [(-.10, h, .004), (-.082, h, .041), (.082, h, .041), (.10, h, .004)], .012, .003, BR, across=(0, 1, 0), caps=False)
    # bracket with a ring, tin mug
    c = V((.800, -.330, 1.015))
    flat(b, [(.925, -.330, .985), (.880, -.330, .990), (.845, -.330, 1.000)], .022, .008, BR, across=Y)
    turned(b, T(*c), [(.045, -.012), (.051, -.012), (.051, -.002), (.045, -.002), (.045, -.012)], 12, BR, smooth=30)
    mug = [(.037, -.046), (.040, .036), (.0430, .043), (.038, .045), (.036, .020), (0, .020)]
    turned(b, T(*c), mug, 11, [IV2, ST, ST, ST, DK], smooth=40)
    tb(b, [(c.x - .030, c.y + .030, c.z + .028), (c.x - .052, c.y + .052, c.z + .022), (c.x - .052, c.y + .052, c.z - .012), (c.x - .030, c.y + .030, c.z - .024)], .0045, 4, ST)
    # loom wrapped in leather along the stringer
    pts = [shell(96.5, y, -.030 - .004 * (i % 2)) for i, y in enumerate(linspace(-1.16, .52, 8))]
    tb(b, pts, .021, 6, HA)
    tb(b, [p + V((-.012, 0, .030)) for p in pts], .0085, 4, CU)
    for y in (-.95, -.42, .38):
        p = shell(96.5, y, -.032)
        with b.at(aim(p - Y * .014, p + Y)):
            b.lathe([(.0215, -.002), (.0275, .006), (.0275, .022), (.0215, .030)], segs=6, mat=BR, caps=(False, False), smooth=40)
    tb(b, [shell(98, .05, -.03), (.80, .05, .66), (.62, .06, .40), (.50, .07, .20), (.445, .06, .10)], .0135, 6, HA, n=2)
    soil(b, P(.5, 1), .16, .45)
    soil(b, shell(88, -.10, -.01), .14, .55)
    inspection(b, on_plate(74, .31), .36, .24)
    strips(b, on_plate(59, .31), [(-.10, .02, -.03, .05), (-.05, -.03, .06, .01), (.05, .0, .11, .035)], .0022, DK)


def sheet_in(b, P, us, vs, mat):
    return skin(b, [[P(u, v) for v in vs] for u in us], mat, AXIS(-.3), smooth=4, uvs=3.2)


def fittings_right(b):
    """Pipes with a stop valve, tally marks, fuse box and inspection plate on her right."""
    for da, r, mat in ((96, .020, CU), (90.5, .014, BR)):
        pts = [shell(-da, y, -.034) for y in linspace(-1.05, .50, 8)]
        tb(b, [pts[0] + V((.0, -.03, -.10))] + pts, r, 6 if r > .015 else 4, mat)
    for y in (-.92, -.42, .08, .44):
        m = on_wall(-93.2, y, -.030)
        with b.at(m):
            b.box((.022, .125, .014), mat=GN, bevel=0)
            b.pieces[-1]["v"] += np.array((b.matrix.to_3x3() @ V((0, 0, .022)))[:])
    p = shell(-96, -.10, -.034)                                                        # mended place: leather, wire, a drop of solder
    with b.at(aim(p - Y * .075, p + Y)):
        b.lathe([(.021, 0), (.028, .010), (.027, .116), (.021, .126)], segs=7, mat=HA, caps=(False, False), smooth=60)
        for z in (.022, .096):
            b.lathe([(.0285, z), (.0315, z + .004), (.0285, z + .008)], segs=6, mat=ST, caps=(False, False), smooth=60)
    soil(b, p - UP * .07, .10, .45)
    soil(b, shell(-86, .27, -.01), .20, .55)
    soil(b, shell(-80, -.62, -.01), .22, .5)
    q = shell(-96, .27, -.034)
    turned(b, aim(q - Y * .040, q + Y), [(.021, 0), (.034, .004), (.034, .076), (.021, .080)], 8, BR, smooth=35)
    handwheel(b, face(q + V((.02, 0, 0)), normal_in(-90, .27)), .056, "crimson", 3, 9, .045)
    # tally strokes scratched into the enamel: fights she came back from
    m = on_plate(-73, -.335)
    L = []
    for g in range(4):
        x0 = -.135 + .070 * g
        n = 4 if g < 3 else 2
        L += [(x0 + .0115 * k, -.034 + .004 * (k % 2), x0 + .0115 * k + .002, .034 - .005 * (k % 3)) for k in range(n)]
        if g < 3:
            L.append((x0 - .009, -.018, x0 + .045, .022))
    strips(b, m, L, .0044, DK)
    inspection(b, on_plate(-74, .31), .34, .24)
    with b.at(on_wall(-117, -.32, -.016)):                                             # fuse box with a knife switch
        b.box((.30, .17, .030), mat=GN, bevel=0)
        for x in (-.10, -.05, .0):
            turned(b, T(x, .0, .014), [(.015, 0), (.015, .020), (.008, .030)], 6, [IV, BR], smooth=50, caps=(False, True))
        flat(b, [(.08, -.04, .018), (.08, .0, .040), (.08, .045, .060)], .014, .006, CU, across=(1, 0, 0))
        for x in (.05, .11):
            tb(b, [(x, -.05, .016), (x, .05, .016)], .006, 4, BR)


def lamp(b):
    """Small swinging lamp at the front rib of the roof on her left."""
    p = LAMP
    top = shell(24, -.80, -.01)
    flat(b, [top + V((.0, 0, .02)), top + V((-.005, 0, -.04)), p + V((.03, 0, .020)), p + V((0, 0, .008))], .018, .007, BR, across=Y)
    with b.bone("lamp"), b.at(T(*p)):
        tb(b, [(0, 0, .010), (0, 0, -.040)], .0045, 5, BR)
        b.lathe([(.062, -.088), (.064, -.082), (.040, -.055), (.014, -.040), (.012, -.030), (0, -.029)], segs=11, mats=[GD, GN, GN, BR, BR], caps=(False, False), smooth=45)
        skin(b, [[V((r * math.cos(t), r * math.sin(t), z)) for r, z in ((.061, -.087), (.036, -.058), (.0, -.056))] for t in linspace(0, TAU, 12)], GD, V((0, 0, -9)), smooth=60)
        b.lathe([(.006, -.186), (.030, -.180), (.033, -.172), (.018, -.164)], segs=9, mats=[BR, BR, BR], caps=(True, True), smooth=40)
        b.lathe([(.009, -.166), (.017, -.140), (.015, -.118), (0, -.090)], segs=7, mat="glow_gold", caps=(False, False), smooth=70)
        for i in range(5):
            a = TAU * i / 5 + .3
            tb(b, [(.030 * math.cos(a), .030 * math.sin(a), -.174), (.044 * math.cos(a), .044 * math.sin(a), -.130), (.050 * math.cos(a), .050 * math.sin(a), -.080)], .0026, 3, BR)


def charm(b):
    """Brass swallow on a red string at the hatch."""
    with b.bone("charm"):
        tb(b, [CHARM, CHARM - UP * .13], .0016, 3, "cloth_red")
        tb(b, [CHARM + V((0, -.012, .012)), CHARM + V((0, .006, .010)), CHARM + V((0, .006, -.006))], .004, 4, BR)
    c = CHARM - UP * .158
    with b.bone("charm_bird"), b.at(T(*c) @ R("Z", -28) @ R("X", 30) @ R("Y", 38), S(1.3)):
        body = [(-.030, .0015, .002), (-.022, .0075, .001), (-.008, .0110, 0), (.010, .0090, .001), (.026, .0040, .003)]
        b.loft([[V((r * math.cos(t), y, z + r * .9 * math.sin(t))) for t in linspace(0, TAU, 7)[:-1]] for y, r, z in body], mat=GD, caps=(True, True), smooth=70)
        for s in (-1, 1):
            b.prism([(s * x, y) for x, y in ((.006, -.012), (.030, -.016), (.062, .012), (.066, .030), (.040, .010), (.008, .012))], .0024, mat=BR, bevel=0)
            b.pieces[-1]["v"] += np.array((b.matrix.to_3x3() @ V((0, 0, .004)))[:])
            b.prism([(s * x, y) for x, y in ((.001, .018), (.005, .020), (.020, .060), (.014, .056), (.001, .034))], .0020, mat=BR, bevel=0)


def periscope(b):
    """Comes down from the roof on her right; two rubber cups, leather handles."""
    turned(b, T(PERI.x, PERI.y, shell(18, -.60).z - .085), [(.040, 0), (.052, .006), (.052, .030), (.046, .040), (.046, .100)], 10, [BR, GD, BR, GN], smooth=35)
    with b.bone("periscope"):
        turned(b, T(PERI.x, PERI.y, PERI.z + .03), [(.031, 0), (.031, .37)], 10, GN, smooth=60)
        turned(b, T(PERI.x, PERI.y, PERI.z + .045), [(.031, 0), (.040, .005), (.031, .026)], 10, BR, smooth=40)
        with b.at(T(*PERI)):
            b.box((.135, .085, .078), mat=GN, bevel=.008)
            with b.at(T(0, -.045, .0)):
                b.box((.100, .010, .055), mat=BR, bevel=0)
            for s in (-1, 1):
                with b.at(T(s * .033, .040, .0) @ R("X", -90)):
                    b.lathe([(.022, 0), (.027, .036), (.017, .022), (0, .018)], segs=9, mats=[HA, HA, "daylight"], caps=(False, False), smooth=45)
                turned(b, aim((s * .066, 0, -.008), (s * 1, 0, -.10)), [(.007, 0), (.0115, .018), (.0125, .092), (.0140, .096), (0, .104)], 6, [BR, HA, BR, BR], smooth=50)


# ------------------------------------------------------------------ delivery
def deliver(name, rig):
    """Like AS.make for `parts`, plus finer surfaces, hand marks and blended weights of springs and scarf."""
    a = ASSETS[name]
    by = {}
    for n, fn in a.parts.items():
        b = Build(n)
        fn(b)
        if b.pieces:
            by[n] = (b, b.to_object())
            print("PART %-14s %6d" % (n, b.tris()))
    for n, (b, ob) in by.items():
        me = ob.data
        for nm in ("UVMap", "UV2"):
            la = me.uv_layers[nm]
            uv = np.empty(len(me.loops) * 2, "f")
            la.data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)
            uv = np.stack([uv[:, 0] * UV_SCALE, 1 - (1 - uv[:, 1]) * UV_SCALE], 1)
            la.data.foreach_set("uv", uv.astype("f").ravel())
        SH.bake_ao(ob, [o for m, (_, o) in by.items() if m != n and not m.startswith("harness")], dist=a.ao, lift=.003)
        SH.smooth_ao(ob)
        if b.__dict__.get("soils"):
            ca = me.color_attributes["surf"]
            col = np.empty(len(me.loops) * 4, "f")
            ca.data.foreach_get("color", col)
            col = col.reshape(-1, 4)
            vi = np.empty(len(me.loops), "i")
            me.loops.foreach_get("vertex_index", vi)
            co = np.array([v.co[:] for v in me.vertices])[vi]
            for p, r, k in b.soils:
                d = np.linalg.norm(co - np.array(p[:]), axis=1) / r
                col[:, 0] *= 1 - k * np.clip(1 - d, 0, 1) ** .7
            ca.data.foreach_set("color", col.ravel())
        SH.single_material(ob, a.material)
        drop = unseen(ob)
        AS.skin(ob, replace(a, soft=None), rig, f"{name}/{n}")
        k = 0
        for p in b.pieces:
            if "w" in p:
                for i in range(k, k + len(p["v"])):
                    for g in list(ob.data.vertices[i].groups):
                        ob.vertex_groups[g.group].remove([i])
                    for bn, w in p["w"](ob.data.vertices[i].co).items():
                        if w > .002:
                            (ob.vertex_groups.get(bn) or ob.vertex_groups.new(name=bn)).add([i], w, "REPLACE")
            k += len(p["v"])
        cull(ob, drop)
    return [o for _, o in by.values()]


def eyes():
    """Places a camera can have: all over the room, and around the opened set."""
    out = [V((x, y, z)) for x in (-.72, -.40, 0, .40, .72) for y in (-1.20, -.85, -.50, -.15, .20, .50) for z in (.22, .60, 1.0, 1.35, 1.65, 1.92)]
    for e in (-8, 12, 35, 62):
        for k in range(14):
            a, c = TAU * (k + .5 * (e > 20)) / 14, math.cos(math.radians(e))
            out.append(V((3.2 * c * math.cos(a), 3.2 * c * math.sin(a), 1.05 + 3.2 * math.sin(math.radians(e)))))
    return out


def unseen(ob):
    """Faces that no camera can see because faces of the SAME part and bone cover them; moving parts never open a hole."""
    from mathutils.bvhtree import BVHTree
    me, look = ob.data, eyes()
    bone = [max(v.groups, key=lambda g: g.weight).group if v.groups else -1 for v in me.vertices]
    by = {}
    for p in me.polygons:
        by.setdefault(bone[p.vertices[0]], []).append(p.index)
    vs, drop = [v.co.copy() for v in me.vertices], []
    for faces in by.values():
        tree = BVHTree.FromPolygons(vs, [tuple(me.polygons[f].vertices) for f in faces])
        last = list(range(len(look)))

        def free(q, e, own):
            """Nothing between q and e; a twisted quad may hit itself, that does not count."""
            for _ in range(3):
                d = e - q
                h = tree.ray_cast(q, d, d.length)
                if h[0] is None:
                    return True
                if h[2] != own:
                    return False
                q = h[0] + d.normalized() * .0015
            return False
        for m, f in enumerate(faces):
            p = me.polygons[f]
            if p.area > .02:                                    # linings and floors: few triangles, and a hole there shows the sky
                continue
            n, c = p.normal, p.center
            pts = [c + n * .0008] + [c.lerp(vs[i], .86) + n * .0008 for i in p.vertices]
            ok = False
            for i, k in enumerate(last):
                d = look[k] - c
                if d.dot(n) <= .004 * d.length:
                    continue
                if any(free(q, look[k], m) for q in pts):
                    ok = True
                    last.insert(0, last.pop(i))
                    break
            if not ok:
                drop.append(f)
    return drop


def cull(ob, faces):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    n = sum(len(bm.faces[i].verts) - 2 for i in faces)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in faces], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    print("CULL %-14s %5d" % (ob.name, n))


PARTS = {"floor_deck": floor_deck, "shell_front": shell_front, "shell_left": shell_left, "shell_right": shell_right, "shell_back": shell_back,
         "hatch_leaf": hatch_leaf, "seat_saddle": seat_saddle, "harness_open": harness_open, "harness_worn": harness_worn, "controls": controls, "console_organ": console}

ASSETS = {"cockpit": Asset(custom=deliver, parts=PARTS, bones=bone_table(), soft={"blended": []}, budget=15000, ao=.30, size=(None, 2.7, 2.2), tol=.12)}
