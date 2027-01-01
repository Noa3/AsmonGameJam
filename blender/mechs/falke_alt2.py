"""Falke, armour set ALT2 "Wasp loot": a knight's harness refitted from shot down wasp drones (ENM-DRONE).

The one idea: you see at once whose armour this was. Two faceted amber lenses as visor, black hoops with a saw-toothed brass hem
from the abdomen, torn wing blades on forged brackets, the sting at the elbow. Ivory and gold plates of his own workshop sit
between the loot: brackets with odd bolts, straps, copper rivets, enemy numbers filed off, one lens cracked and stapled.

Loot keeps fixed colours (scorched, gun, brass, crystal_amber), ivory, gold and cloth follow the player. Design: docs/concepts/
alt_falke.jpg, C. Shapes of the loot: blender/enemies/drone.py. Skeleton, loops, trophy seats, hands, cape, spear and winch are
those of the standard set (falke.py). The silk of the wings is an opaque surface of the palette with holes as geometry: the game
sets one material_override on every part, a second surface would turn into metal.
Build: blender/run.sh blender/mechs/build_class.py -- falke:alt2 [slot]
"""
import math

import numpy as np
from mathutils import Matrix, Vector as V

import falke as F
from aegis import hull as HL
from aegis.geo import R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, wrap
from aegis.mech import ball_joint, nozzle
from aegis.rig import FALKE as SP, connector
from falke import (BR, DK, G, GUN, IV, bolt, frame_at, gauntlet, hinge, hit, host, joint, keep, latch, liner, near_seat, plate, ridge, seat,
                   strut, stud, tent, thruster)

IR, OLD, CU, ST, LE, RED, AMB, PAINT, TAR = "dark", "scorched", "copper", "steel", "harness", "cloth_red", "crystal_amber", "ochre", "rubber"
SILK = "ochre"            # waxed, amber: reads as oiled silk in front of sky and ground, pane and envelope did not
TAU = math.tau
mounts, cape, ATTACHMENTS, torso_arm_rings = F.mounts, F.cape, F.ATTACHMENTS, F.torso_arm_rings          # shared with the standard set (checks ask for them)


# ------------------------------------------------------------------ small helpers of this set
def torn(b, n):
    """Everything built since piece n tears like armour, although its surface is no player paint."""
    for p in b.pieces[n:]:
        p["armour"] = True


def iron(b, P, mat=IR, tmat=BR, rivet_mat=CU, **kw):
    """Plate of the drone: scorched iron with a dull brass border."""
    n = len(b.pieces)
    place = plate(b, P, mat=mat, tmat=tmat, rivet_mat=rivet_mat, inlay=False, **kw)
    torn(b, n)
    return place


def strap(b, *a, mat=LE, **kw):
    """falke.strap in the smooth leather of the workshop."""
    n = len(b.pieces)
    F.strap(b, *a, **kw)
    b.pieces[n]["mats"] = [b._mat(mat)] * len(b.pieces[n]["mats"])


def sheet(b, P, us=5, vs=4, mat=LE, t=.009, back=True, flip=False, armour=False, smooth=60):
    """Leather or cloth without a metal border."""
    b.plate(P, us=us, vs=vs, t=t, mat=mat, back_mat=mat, trim=0, bevel=0, back=back, flip=flip, inlay=False, smooth=smooth)
    b.pieces[-1]["armour"] = armour
    return b.pieces[-1]


def band(b, P, n=10, brass=.36, saw=.17, t=.014, mats=(IR, BR), flip=False, back=False, rise=.0045, studs=0, smooth=50, seed=0):
    """Hoop of the drone's abdomen: black iron in front, a brass hem behind a saw-toothed line. u along the hoop, v to the open edge."""
    V_, fs, fm, edge = [], [], [], []
    for i in range(n + 1):
        u = i / n
        c = 1 - brass + saw * (.5 if (i + seed) % 2 else -.5) * (1 + .25 * math.sin(i * 2.3 + seed))
        for v, o in ((0, 0), (c * .52, 0), (c, 0), (c, rise), (1, rise), (1, -t), (0, -t)):
            p, nr = frame_at(P, min(max(u, .002), .998), min(max(v, .002), .998), flip)
            V_.append(P(u, v) + nr * o)
    k = 7

    def add(ids, m, e=0):
        fs.append(ids[::-1] if flip else ids)
        fm.append(m)
        edge.append(e)
    for i in range(n):
        for j, m, e in ((0, mats[0], 0), (1, mats[0], 0), (2, mats[1], 1), (3, mats[1], 0), (4, mats[1], 1)) + (((5, DK, 0),) if back else ()):
            a, c = i * k + j, (i + 1) * k + j
            add([a, a + 1, c + 1, c], m, e)
    for i, rev in ((0, False), (n, True)):
        ids = [i * k + j for j in (0, 6, 5, 4, 3, 2, 1)]
        add(ids[::-1] if rev else ids, mats[0])
    q = len(b.pieces)
    p = b.add(V_, fs, fm, smooth=smooth)
    if len(p["f"]) == len(edge):
        p["edge"] = edge
    for i in range(studs):
        m, nr = frame_at(P, (i + .5) / studs, 1 - brass * .42, flip)
        stud(b, aim(m + nr * rise, m + nr), .0085, CU if (i * 7 + seed) % 5 else ST)
    torn(b, q)
    return P


def local(P, u, v, flip=False):
    """Metres on the plate P around (u, v), x to the left of the figure, y up: f(x, y, off)."""
    e = 1e-3
    lu, lv = (P(u + e, v) - P(u - e, v)).length / (2 * e), (P(u, v + e) - P(u, v - e)).length / (2 * e)
    sg = -1 if flip else 1

    def f(x, y, off=0.0):
        p, n = frame_at(P, u + sg * x / lu, v - y / lv, flip)
        return p + n * off
    return f


def decal(b, q, pts, mat, off):
    """Thin paint or ground spot: a fan on the plate, always facing outwards."""
    c = V((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    vs = [q(c.x, c.y, off)] + [q(x, y, off) for x, y in pts]
    k = len(pts)
    fs = [[0, 1 + i, 1 + (i + 1) % k] for i in range(k)]
    n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
    if n.dot(q(c.x, c.y, off + .1) - vs[0]) < 0:
        fs = [f[::-1] for f in fs]
    b.add(vs, fs, mat, smooth=60)
    b.pieces[-1]["armour"] = True


SIGNS = {"1": [(.10, .78), (.36, 1), (.36, 0)], "3": [(.02, 1), (.58, 1), (.28, .58), (.58, .36), (.46, .02), (0, .06)], "4": [(.46, 0), (.46, 1), (0, .32), (.66, .32)],
         "7": [(0, 1), (.60, 1), (.22, 0)], "W": [(0, 1), (.16, 0), (.36, .66), (.56, 0), (.72, 1)]}


def number(b, P, u, v, h, text, flip=False, filed=.55, off=.0016):
    """Stencilled number of the enemy army, ground off from its right half on; the strokes of the file stay bright."""
    q = local(P, u, v, flip)
    x0 = -.40 * h * len(text)
    for i, ch in enumerate(text):
        L = [((x + .84 * i) * h + x0, (y - .5) * h) for x, y in SIGNS[ch]]
        for a, c in zip(L, L[1:]):
            a, c = V(a), V(c)
            d = (c - a).normalized() * h * .075
            o = V((-d.y, d.x))
            decal(b, q, [(a - d + o)[:], (a - d - o)[:], (c + d - o)[:], (c + d + o)[:]], PAINT, off)
    w = .84 * h * len(text)
    cx = x0 + w * filed
    blob = [(cx + w * .30 * math.cos(a) * (1 + .22 * math.sin(3 * a + h * 40)), h * .44 * math.sin(a) * (1 + .18 * math.cos(2 * a))) for a in (TAU * k / 9 for k in range(9))]
    decal(b, q, blob, ST, off + .0012)
    for k in range(4):
        y = h * (-.42 + .27 * k)
        x1, x2 = cx - w * (.44 - .07 * (k % 2)), cx + w * (.42 - .10 * (k % 3))
        decal(b, q, [(x1, y), (x2, y + h * .16), (x2 - .01, y + h * .22), (x1 + .006, y + h * .045)], ST, off + .0008)


def odd_bolts(b, ms, r=.012):
    """Bolts of the workshop: whatever fits."""
    for i, m in enumerate(ms):
        k = (1, 1.25, .9, 1.1)[i % 4]
        bolt(b, m, r * k, (GUN, CU, ST, BR)[(i * 3 + 1) % 4])


def claw(b, pts, r, mat=GUN, tip=ST, flat=.62, n=2, spurs=(), up=(0, 0, 1)):
    """Hook of a drone leg: five-sided, ridge outside, ground tip, spurs [(0..1, length)] on its back."""
    line = bezier(pts, n)
    L = len(line) - 1
    rings, sd = [], V(up)
    for i, p in enumerate(line):
        t = (line[min(i + 1, L)] - line[max(i - 1, 0)]).normalized()
        o = (sd - t * sd.dot(t)).normalized()
        c = t.cross(o)
        w = r * pl([(0, .80), (.18, 1), (.55, .74), (.85, .36), (1, .05)])(i / L)
        rings.append([p + o * w, p + c * w * flat, p - o * w * .55 + c * w * flat * .6, p - o * w * .55 - c * w * flat * .6, p - c * w * flat][::-1])
    b.loft(rings, mat=mat, mats=[mat if i < L * .55 else tip for i in range(L)], smooth=28)
    for q, h in spurs:
        i = min(int(q * L), L - 1)
        p, t = line[i].lerp(line[i + 1], q * L - i), (line[i + 1] - line[i]).normalized()
        o = (sd - t * sd.dot(t)).normalized()
        c = t.cross(o) * r * .30
        b.loft([[p + t * r * .55, p + c, p - t * r * .55, p - c], [p + o * (h + r * .5) + t * h * .55 + x for x in (t * .001, c * .04, -t * .001, -c * .04)]], mat=tip, smooth=10)


def knuckle(b, p, d, r, w, mat=BR, segs=8):
    """Turned brass knuckle around p, axis d."""
    with b.at(aim(V(p) - V(d).normalized() * w / 2, V(p) + V(d))):
        b.lathe([(r * .55, 0), (r, w * .18), (r, w * .82), (r * .55, w)], segs=segs, mat=mat, smooth=45)


def ribbon(b, root, pts, w, shape):
    """Torn strip of cloth in the player's colour."""
    line = bezier([root] + [V(p) for p in pts], 3)
    L = len(line) - 1
    run = (line[-1] - line[0]).normalized()
    ref = V((.3, 1, .2)).normalized() if abs(run.z) > .6 else V((.25, 0, 1)).normalized()

    def P(u, v):
        x = v * L * pl(shape)(u)
        i = min(int(x), L - 1)
        p, d = line[i].lerp(line[i + 1], x - i), (line[i + 1] - line[i]).normalized()
        a = .6 * math.sin(4.0 * v + root.x * 9) + (1.1 if abs(run.z) <= .6 else 0)
        side = d.cross(ref).normalized() * math.cos(a) + d.cross(d.cross(ref)).normalized() * math.sin(a)
        return p + side * (2 * u - 1) * w * lerp(.5, 1, min(1, v * 4)) + V((0, .008 * math.sin(10 * v + 2 * u), 0))
    sheet(b, P, us=[0, .35, .6, 1], vs=7, mat=RED, t=.005)


# ------------------------------------------------------------------ pieces taken off the drone
def lens(b, rx, ry, d, cracked=False, n=12):
    """Compound eye in its brass bezel, +Z outwards, +Y up. cracked: a facet is gone, cracks run to the rim, three staples hold it."""
    e = lambda t, f, k=1.0: V((rx * math.sin(f) * math.cos(t) * k, ry * math.sin(f) * math.sin(t) * k, d * math.cos(f) * k))
    ff = (0, .46, .88, 1.28, 1.60)
    rings = [[e(TAU * (k + .5 * (j % 2)) / n, f) for k in range(n)] for j, f in enumerate(ff)]
    vs, fs = [e(0, 0)], []
    for r in rings[1:]:
        vs += r
    fs += [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]
    for j in range(len(ff) - 2):
        a, c = 1 + j * n, 1 + (j + 1) * n
        for k in range(n):
            k2 = (k + 1) % n
            fs += [[a + k, c + k, c + k2], [a + k, c + k2, a + k2]] if j % 2 else [[a + k, c + k, a + k2], [a + k2, c + k, c + k2]]
    with b.expose(0):
        if cracked:
            hole = e(2.45, .62)
            gone = [f for f in fs if (sum((vs[i] for i in f), V()) / 3 - hole).length < rx * .36]
            fs = [f for f in fs if f not in gone]
            b.loft([[e(t, 1.5, .80) * k + V((0, 0, h)) for t in (TAU * i / 8 for i in range(8))] for k, h in ((1, -.006), (.3, -.004))], mat=TAR, smooth=40)
            for p, q in ((e(2.1, .4, .6), e(2.9, .9, .96)), (e(2.6, .2, .4), e(2.2, .9, .96))):       # torn wires in the hole
                b.tube([p, q], .0032, segs=3, mat=CU)
        b.add(vs, fs, AMB, smooth=4)["rnd"] = .30            # both lenses in one tone
        if cracked:
            for path in ([(2.45, .92), (2.75, 1.25), (2.62, 1.60)], [(2.0, .60), (1.35, .80), (1.15, 1.15), (.85, 1.55)], [(2.7, .40), (3.9, .45), (4.5, .85), (4.35, 1.5)], [(4.5, .85), (5.2, 1.0), (5.5, 1.45)]):
                pts = [e(t, f, 1.012) for t, f in path]
                b.tube(pts, [.0026] * (len(pts) - 1) + [.0012], segs=3, mat=TAR)
            for t, f, a in ((1.15, 1.02, 30), (4.25, .70, 100), (5.25, 1.12, 20)):       # brass staples across the cracks
                p = e(t, f)
                nr = V((p.x / rx ** 2, p.y / ry ** 2, p.z / d ** 2)).normalized()
                with b.at(aim(p + nr * .003, p + nr) @ R("Z", a)):
                    b.box((.036, .009, .006), mat=BR, bevel=0, taper=(.9, .8))
    m = 18
    prof = ((.90, .016), (1.06, .020), (1.19, .010), (1.22, -.010), (1.10, -.030))
    b.loft([[V((rx * k * math.cos(TAU * i / m), (ry + rx * (k - 1)) * math.sin(TAU * i / m), h)) for i in range(m)] for k, h in prof[::-1]], mat=BR, mats=[GUN, BR, BR, BR], caps=(False, False), smooth=45)


def mandible(b, s, pts, W, broken=False):
    """Toothed shear of the drone; the broken one wears a gold ferrule."""
    P = [V((s * p[0], p[1], p[2])) for p in pts]
    if broken:
        P[-1], W = P[-2].lerp(P[-1], .35), W[:-1] + [(.012, .014)]
    rings = []
    for i, (p, (w, h)) in enumerate(zip(P, W)):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        x = V((-t.y, t.x, 0)).normalized() * s                   # outer side of the sickle
        rings.append([p + x * (w * c) + V((0, 0, h * z)) for c, z in ((-1, 0), (-.25, -.8), (.7, -.55), (1, .1), (.5, .9), (-.35, .7))])
    b.loft(rings, mat=IR, mats=[BR, IR, IR, ST, ST], smooth=40)
    for a, c, t, h in ((2, 3, .0, .030), (2, 3, .60, .036), (3, 4, .30, .030), (3, 4, .85, .026)):
        p = P[a].lerp(P[c], t)
        d = (P[c] - P[a]).normalized()
        x = V((-d.y, d.x, 0)).normalized() * -s              # teeth on the inner side
        b.loft([[p - d * .013, p + V((0, 0, .010)), p + d * .013, p - V((0, 0, .010))], [p + x * (h + .012) + d * .012 + V((k, 0, 0)) for k in (-.001, 0, .001, 0)]], mat=ST, smooth=10)
    if broken:
        knuckle(b, P[-1], P[-1] - P[-2], .020, .030, G, 8)


def sting(b, k=1.0, length=.34):
    """Venom bulb in its cage and the barbed needle, along +Z."""
    with b.at(S(k)):
        b.lathe([(.040, -.045), (.054, -.030), (.054, .006), (.044, .014)], segs=12, mats=[IR, BR, BR], smooth=40)
        with b.expose(0):
            b.lathe([(.030, .010), (.045, .034), (.048, .066), (.034, .098), (.020, .110)], segs=10, mat=AMB, caps=(False, False), smooth=60)
        for i in range(4):
            with b.at(R("Z", 45 + 90 * i)):
                b.loft([[V((x, y + w, z)) for x, w in ((r, -.007), (r + .010, -.007), (r + .010, .007), (r, .007))] for y, r, z in ((0, .046, .004), (0, .052, .046), (0, .048, .078), (0, .026, .116))], mat=BR, smooth=30)
        b.lathe([(.028, .104), (.036, .110), (.036, .126), (.022, .134), (.018, .158)], segs=8, mats=[BR, BR, BR, GUN], smooth=35)
        b.loft([[V((x * w, y * w * .72, z)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, w in ((.150, .0165), (length * .66, .0180), (length * .84, .0215), (length, .0012))], mat=ST, smooth=10)
        for z, h, w in ((length * .60, .045, .056), (length * .76, .040, .046)):
            for x in (-1, 1):
                b.loft([[V((x * .010, -.007, z)), V((x * .012, 0, z + .030)), V((x * .010, .007, z))], [V((x * w, y, z - h)) for y in (-.0006, 0, .0006)]], mat=ST, smooth=10)


LEAD = ((0, .15, .35, .55, .75, .88, .96, 1), (-.014, -.034, -.054, -.064, -.060, -.036, .002, .060))      # outline of drone.py
TRAIL = ((0, .15, .35, .55, .75, .88, .96, 1), (.016, .074, .145, .200, .222, .200, .150, .100))
VEINS = (0, .24, .56, 1)
COLS = (0, .20, .38, .56, .74, .89, 1)


def wing(b, root, tip, lead, wide=1.0, seed=0, lost=(), patch=()):
    """Wing blade of the drone: black spar with a brass wire, bent veins, oiled silk in rags. lost / patch: cells (column, row)."""
    root, tip = V(root), V(tip)
    L = (tip - root).length
    x = (tip - root).normalized()
    y = -(V(lead) - x * x.dot(V(lead))).normalized()
    M = Matrix((x, y, x.cross(y))).transposed().to_4x4()
    M.translation = root

    def at(u, v, o=0.0):
        yy = lerp(float(np.interp(u, *LEAD)), float(np.interp(u, *TRAIL)), v) * wide
        return V((u * L, yy * L, (.030 * math.sin(math.pi * v) * (1 - u * .5) + .070 * u * u - .020 * v * u) * L + o))
    rnd = [math.sin(i * 12.9898 + seed * 3.1) * .5 + .5 for i in range(80)]
    with b.at(M):
        fine = (0, .10, .20, .30, .38, .47, .56, .65, .74, .82, .89, .95, 1)
        sp = [at(u, 0) for u in fine]
        rings = []
        for u, p in zip(fine, sp):
            w, h = lerp(.030, .007, u ** .8), lerp(.016, .005, u)
            rings.append([p + V((0, w, 0)), p + V((0, 0, h)), p + V((0, -w * .55, 0)), p + V((0, 0, -h))])
        b.loft(rings, mat=IR, smooth=30)
        b.tube([p + V((0, -lerp(.018, .004, u), 0)) for u, p in zip(fine, sp)], [lerp(.0105, .0045, u) for u in fine], segs=5, mat=BR)
        b.pieces[-1]["smooth"] = 70
        for j, v in enumerate(VEINS[1:]):
            stop = len(COLS) - (1 if (j == 2 and seed % 2) else 0)
            b.tube([at(u, v) for u in COLS[:stop]], [lerp(.0105, .0050, u) for u in COLS[:stop]], segs=4 if v == 1 else 3, mat=BR if v == 1 else GUN)
            b.pieces[-1]["smooth"] = 70
        for i in range(1, len(COLS)):
            for j in range(3):
                if rnd[i * 3 + j] < .12 and i < len(COLS) - 1:
                    continue
                u0 = COLS[i] + (.040 * (rnd[i * 5 + j] - .5) if i < len(COLS) - 1 else 0)
                b.tube([at(u0, VEINS[j]), at(min(1, u0 + .040 * (1 - 2 * (j % 2)) * (i < len(COLS) - 1)), VEINS[j + 1])], .0066, segs=3, mat=GUN)
        for u in (.20, .56, .89):
            i = fine.index(u)
            knuckle(b, sp[i], sp[i] - sp[i - 1], lerp(.030, .012, u), .030, BR, 6)
        # silk: both sides of every cell, darker near the wires of the root, paler outside
        for i in range(len(COLS) - 1):
            for j in range(3):
                u0, u1, v0, v1 = COLS[i], COLS[i + 1], VEINS[j], VEINS[j + 1]
                h, mend = rnd[i * 7 + j * 3 + 1], (i, j) in patch
                if (i, j) in lost:
                    cells = [[(u0, v0), (lerp(u0, u1, .35 + .3 * h), v0), (lerp(u0, u1, .18), lerp(v0, v1, .45)), (u0, lerp(v0, v1, .85))],
                             [(u1, v1), (lerp(u0, u1, .55), v1), (lerp(u0, u1, .82), lerp(v0, v1, .55))]]
                else:
                    m = lerp(v0, v1, .5)
                    cells = [[(u0, m)] + [(u, v0) for u in (fine if j == 0 else (u0, u1)) if u0 <= u <= u1] + [(u1, m)], [(u0, m), (u1, m), (u1, v1), (u0, v1)]]
                mat = RED if mend else SILK
                vs, fs = [], []
                for side in (1, -1):
                    for c in cells:
                        o = len(vs)
                        vs += [at(u, v, side * .0016 - (.008 if v not in (v0, v1) else 0)) for u, v in c]
                        fs += [[o, o + k, o + k + 1][::side] for k in range(1, len(c) - 1)]
                pc = b.add(vs, fs, mat, smooth=70)
                pc["rnd"] = .15 + .5 * rnd[i * 3 + j * 11]
                if not mend:            # bleached towards the tip and the trailing wire: COLOR.g pales the surface
                    fade = [min(1.0, max(0.0, 1.15 * (p[0] / L) ** 1.6 + .5 * max(0.0, p[1] / L / wide) * 3 - .12)) * lerp(.6, 1, h) for p in vs]
                    pc["edge_loop"] = np.array([fade[i_] for f in pc["f"] for i_ in f], "f") if len(pc["v"]) == len(vs) else np.zeros(sum(len(f) for f in pc["f"]), "f")
                if mend:                # the patch is sewn to the wires
                    for t in (.2, .5, .8):
                        for v in (v0, v1):
                            p = at(lerp(u0, u1, t), v)
                            b.tube([p + V((-.006, -.012, .010)), p + V((.006, .012, .010))], .0035, segs=3, mat=LE)
        b.tube([at(1, 0), at(1, 0) + V((.030, -.004, .004)), at(1, 0) + V((.040, .026, .0))], [.0045, .004, .001], segs=3, mat=BR)
    return M


# ------------------------------------------------------------------ helm
def helm(b):
    H = F.head_surf()
    hit(b, H, 138, 6.28, .125, .070, 30, 0, dep=.08)
    hit(b, H, -104, 6.33, .110, .060, 12, 2, dep=.08)
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .028, 0)):
            b.lathe([(.153, 5.685), (.116, 5.725), (.108, 5.98)], segs=20, mat=DK, caps=(False, False))
            for i in range(5):
                z = 5.728 + i * .038
                b.lathe([(.112, z), (.131, z + .008), (.131, z + .019), (.112, z + .027)], segs=13, mat=LE if i % 2 else BR, caps=(False, False))
        for s in (-1, 1):
            b.piston((s * .100, .130, 5.69), (s * .105, .125, 5.96), r=.018, segs=8)
            b.hose([(s * .128, -.02, 5.69), (s * .146, -.05, 5.78), (s * .112, -.09, 5.90)], .016, segs=6, mat=CU, n=4)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, s, -.032) for a in range(0, 360, 20)] for s in (5.84, 5.92, 6.02, 6.14, 6.26, 6.36, 6.42)], mat=DK)
            plate(b, wrap(H, (-72, 72), 6.28, 6.02, -.014), us=9, vs=3, t=.008, mat=GUN, bevel=0, back=False)
        HL.rib(b, H, 6.16, 74, 286, -.034, w=.050, h=.012, n=8, mat=ST)
        HL.rib(b, H, 6.32, 46, 314, -.036, w=.044, h=.012, n=8, mat=ST)
        for s in (-1, 1):
            HL.cable(b, H, [(180 - s * 38, 6.10), (180 - s * 50, 6.20), (180 - s * 40, 6.34)], .012, -.028, mat=LE)
            HL.pipe(b, H, [(s * 92, 6.14), (s * 98, 6.24), (s * 92, 6.36)], .011, -.026, mat=CU)
        # the knight below the loot: ivory skull, brow with a long nose point, pointed bevor
        plate(b, wrap(H, ((10, 62), (350, 298)), 6.452, [(0, 6.25), (.10, 6.22), (.20, 6.13), (.5, 6.06), (.80, 6.13), (.90, 6.22), (1, 6.25)], lambda u, v: .004 + .010 * v),
              us=[0, .10, .20, .29, .38, .5, .62, .71, .80, .90, 1], vs=[0, .16, .36, .58, .8, 1], t=.022, trim=.017, sides="B", smooth=40, back=False,
              rivets=[(.16, .80), (.30, .84), (.70, .84), (.84, .80)], rivet_mat=CU)
        brow = wrap(H, (-92, 92), [(0, 6.36), (.5, 6.445), (1, 6.36)], [(0, 6.262), (.18, 6.270), (.36, 6.262), (.44, 6.190), (.5, 6.040), (.56, 6.190), (.64, 6.262), (.82, 6.270), (1, 6.262)],
                    lambda u, v: .014 + .014 * v + (.012 + .034 * v) * tent(u, .5, .15))
        plate(b, brow, us=[0, .18, .36, .44, .5, .56, .64, .82, 1], vs=[0, .33, .68, 1], t=.024, trim=.014, sides="LRB", smooth=28, back=False)
        face = wrap(H, (-66, 66), [(0, 6.090), (.20, 6.060), (.42, 6.045), (.5, 6.000), (.58, 6.045), (.80, 6.060), (1, 6.090)],
                    [(0, 5.985), (.20, 5.905), (.38, 5.835), (.5, 5.765), (.62, 5.835), (.80, 5.905), (1, 5.985)], lambda u, v: .012 + .044 * tent(u, .5, .30) * (1 - .25 * v))
        plate(b, face, us=[0, .20, .32, .42, .5, .58, .68, .80, 1], vs=[0, .3, .65, 1], t=.022, trim=.014, sides="TB", smooth=26)
        for s in (-1, 1):
            for i in range(3 if s < 0 else 4):
                a = s * (17 + i * 7.5)
                p, q = H(a, 6.020 + .004 * i, .040 - .007 * i), H(a, 5.925 + .014 * i, .035 - .006 * i)
                with b.at(aim(p, q, up=p - V((0, 0, p.z)))):
                    b.box((.0095, .012, (q - p).length), mat=DK, bevel=0, center=False)
        # crown: three lapped back plates of a drone under a low gold comb
        line = [H(0, 6.375, .034), H(0, 6.425, .032), V((0, -.055, 6.492)), V((0, .060, 6.492)), H(180, 6.420, .018), H(180, 6.330, .015), H(180, 6.215, .016), H(180, 6.125, .020)]
        crest = bezier(line, 3)
        L = len(crest) - 1

        def along(x):
            i = min(int(x * L), L - 1)
            p, d = crest[i].lerp(crest[i + 1], x * L - i), (crest[min(i + 2, L)] - crest[max(i - 1, 0)]).normalized()
            return p, V((1, 0, 0)).cross(d)

        def saddle(x0, x1, w, o):
            def P(u, v):
                q = 2 * u - 1
                p, n = along(min(max(lerp(x0, x1, v) + .035 * abs(q) ** 2 * v, 0), 1))
                return p + V((q * w * lerp(.86, 1, v), 0, 0)) + n * (o + .012 * v - .030 * (q * w / .085) ** 2)
            return P
        for x0, x1, w, o, k in ((.62, .985, .088, .000, 2), (.31, .68, .090, .003, 1), (.0, .37, .074, .006, 0)):
            band(b, saddle(x0, x1, w, o), n=8, brass=.30, saw=.14, flip=True, studs=2, seed=k)
        rings = []
        for i in range(13):
            q = i / 12
            p, n = along(lerp(.03, .97, q))
            h = .012 + .034 * math.sin(math.pi * min(1, q * 1.05)) ** .8
            rings.append([p + V((-.011, 0, 0)), p + n * (h * .6) + V((-.0065, 0, 0)), p + n * (h + .010), p + n * (h * .6) + V((.0065, 0, 0)), p + V((.011, 0, 0)), p - n * .006])
        b.loft(rings, mat=G, smooth=30)
        # nape: a black hoop, below it an ivory lame that flares
        band(b, wrap(H, (98, 262), [(0, 6.14), (.5, 6.100), (1, 6.14)], [(0, 6.000), (.5, 5.955), (1, 6.000)], lambda u, v: .006 + .014 * v), n=14, studs=5, seed=1)
        plate(b, wrap(H, (100, 260), 6.00, [(0, 5.90), (.5, 5.835), (1, 5.90)], lambda u, v: .006 + .034 * v), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.016, trim=.014, sides="LRB", smooth=45,
              rivets=[(.10, .45), (.90, .45)], rivet_mat=CU)
        for s in (-1, 1):
            f = s < 0
            # lens as visor, iron lid low over the nose, clamped with odd dogs
            c, d = V((s * .122, -.214, 6.158)), V((s * .60, -.80, .05)).normalized()
            m = aim(c, c + d, up=(0, 0, 1)) @ R("Z", s * 10)
            with b.at(m):
                b.lathe([(.070, -.085), (.100, -.040), (.106, -.014)], segs=14, mat=GUN, caps=(False, False))
                lens(b, .082, .096, .056, cracked=s < 0)
                for i, (a, mt) in enumerate(((-62, CU), (-118, BR), (196 if s > 0 else -16, GUN))):
                    with b.at(R("Z", a), T(.108, 0, .004)):
                        b.box((.034, .020, .020), mat=GUN if mt != GUN else BR, bevel=.002)
                        bolt(b, T(.004, 0, .010), .0075, mt)
            lid = net([[(s * .018, -.250, 6.345), (s * .075, -.228, 6.372), (s * .150, -.160, 6.374), (s * .212, -.040, 6.340)],
                       [(s * .014, -.322, 6.222), (s * .070, -.330, 6.262), (s * .160, -.262, 6.300), (s * .232, -.124, 6.288)]])
            iron(b, lid, us=[0, 1 / 3, 2 / 3, 1], vs=[0, .5, 1], t=.014, trim=.014, sides="BLR", flip=f, smooth=24, rivets=[(.16, .36), (.50, .30), (.84, .34)])
            # ivory cheek behind the lens, jaw joint with a forged bracket
            plate(b, wrap(H, ((s * 66, s * 58), (s * 122, s * 100)), [(0, 6.265), (.5, 6.262), (1, 6.225)], [(0, 5.985), (.4, 5.920), (1, 6.010)], .034), us=[0, .35, .7, 1], vs=[0, .5, 1],
                  t=.020, trim=.015, flip=f, row="B", pitch=.07, rivet_mat=CU)
            joint(b, T(s * .224, .030, 6.200) @ R("Y", 90 * s), .044, .050, bolts=0, segs=12, mat=GUN)
            j = V((s * .214, -.062, 6.008))
            joint(b, T(*j) @ R("Y", 90 * s), .036, .052, bolts=0, segs=10, mat=IR)
            strut(b, (s * .236, .026, 6.196), j + V((s * .016, .004, .012)), .026, .010, mat=GUN, up=(s, 0, 0), bevel=.002)
            strap(b, wrap(H, (s * 60, s * 112), 6.12, 5.98, .050), [(.0, .62), (.25, .52), (.5, .42), (.75, .30), (1, .18)], .024, flip=f, buckle=2 if s > 0 else None, t=.006)
            mandible(b, s, ((.212, -.055, 6.006), (.226, -.125, 5.984), (.222, -.212, 5.950), (.184, -.296, 5.914), (.118, -.350, 5.884), (.040, -.374, 5.866)),
                     [(.022, .027), (.023, .031), (.021, .029), (.018, .024), (.012, .016), (.0016, .0022)], broken=s < 0)
            # short feelers, the right one cut and capped
            P = [V((s * .078, -.196, 6.386)), V((s * .104, -.222, 6.520)), V((s * .160, -.150, 6.668)), V((s * .236, .020, 6.776)), V((s * .300, .210, 6.806)), V((s * .346, .385, 6.768))]
            if s < 0:
                P = P[:4] + [V((-.262, .090, 6.790))]
            n = len(P)
            knuckle(b, P[0], P[1] - P[0], .030, .044, BR, 8)
            b.tube(P[:2], [.0155, .0125], segs=6, mat=GUN)
            pts = bezier(P[1:], 3)
            b.tube(pts, [lerp(.0115, .0040 if s > 0 else .0085, i / (len(pts) - 1)) for i in range(len(pts))], segs=5, mat=DK)
            b.pieces[-1]["smooth"] = 75
            for p, q, r in zip(P[1:n - 1], P[2:], (.021, .0175, .015, .013)):
                knuckle(b, p, q - p, r, .020, BR, 6)
            if s < 0:
                knuckle(b, P[-1], P[-1] - P[-2], .016, .034, G, 7)
            else:                       # a favour of red cloth tied to the long one
                k = P[2].lerp(P[3], .35)
                with b.at(aim(k, P[3])):
                    b.lathe([(.016, -.022), (.026, -.014), (.026, .014), (.016, .022)], segs=7, mat=RED, smooth=40)
                ribbon(b, k, [k + V((.030, .16, -.02)), k + V((.012, .33, .035)), k + V((.050, .52, .005))], .030, [(0, .90), (.35, 1), (.6, .84), (1, .97)])
                ribbon(b, k, [k + V((.040, .12, -.07)), k + V((.060, .25, -.07)), k + V((.040, .38, -.12))], .025, [(0, .80), (.5, 1), (1, .86)])
        # face plate of the drone over the nose: split lower edge, dented, three small eyes on the brow
        nose = net([[(-.034, -.296, 6.318), (0, -.312, 6.334), (.034, -.296, 6.318)], [(-.040, -.326, 6.220), (0, -.350, 6.226), (.040, -.326, 6.220)],
                    [(-.036, -.322, 6.110), (0, -.352, 6.106), (.036, -.322, 6.110)], [(-.022, -.318, 6.030), (0, -.346, 6.000), (.022, -.318, 6.030)]])
        iron(b, nose, us=[0, .5, 1], vs=[0, .33, .67, 1], t=.014, trim=.010, smooth=20, back=False, rivets=[(.5, .20)], rivet_mat=BR)
        for x, z in ((0, 6.352), (-.030, 6.344), (.030, 6.344)):
            with b.expose(0):
                stud(b, aim((x, -.290 + .2 * abs(x), z), (x * 2, -.9, z + .35)), .0125, AMB)


# ------------------------------------------------------------------ torso
def thorax_surf():
    """Round shell of the drone, a little fuller than the chest of the standard set."""
    return body_surf([(4.80, 4.80, .226, .196, .180), (4.92, 4.92, .276, .250, .198), (5.06, 5.06, .338, .310, .228), (5.22, 5.22, .378, .343, .256), (5.38, 5.38, .380, .338, .268),
                      (5.50, 5.50, .344, .294, .262), (5.59, 5.59, .278, .228, .236), (5.65, 5.65, .222, .176, .198)], n=2.14)


def rib_bar(b, pts, out, w=.034, d=.024, mat=IR, cut=ST, smooth=45):
    """Rib of the cage along pts (first point = sawn end), out(i) = outward normal there."""
    P = [V(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        o = (V(out(i)) - t * t.dot(V(out(i)))).normalized()
        c = t.cross(o).normalized() * w / 2
        rings.append([p + c, p + c * .62 + o * d, p - c * .62 + o * d, p - c])
    b.loft(rings, mat=mat, smooth=smooth, caps=(False, False))
    r = rings[0]
    n = (r[1] - r[0]).cross(r[2] - r[0])
    b.add(r, [[0, 1, 2, 3] if n.dot(P[0] - P[1]) > 0 else [3, 2, 1, 0]], cut)


def chest_hull(b, C):
    """Dark inner shell, frames and lines below the loot, yoke of the shoulders (as in the standard set)."""
    with b.hidden():
        b.loft([[C(a, s, -.050) if not (-32 < ((a + 180) % 360 - 180) < 32 and s > 4.9) else C(a, s, -.15)
                 for a in range(0, 360, 15)] for s in (4.76, 4.88, 5.02, 5.16, 5.30, 5.44, 5.55, 5.62)], mat=DK)
        plate(b, wrap(C, (-28, 28), 5.54, 4.98, -.135), us=5, vs=[0, .33, .36, .66, .69, 1], t=.02, mat=LE, bevel=.004, back=False)
    for s in (-1, 1):
        for z_, a_ in ((5.11, 92), (5.30, 92), (5.44, 90)):
            HL.rib(b, C, z_, *sorted((s * 52, s * a_)), -.046, w=.054, h=.020, n=3, mat=ST)
        for z_ in (5.16, 5.36):
            HL.rib(b, C, z_, *sorted((s * 128, s * 176)), -.046, w=.054, h=.020, n=4, mat=ST)
        HL.cable(b, C, [(s * 63, 4.96), (s * 71, 5.20), (s * 62, 5.47)], .014, -.032, n=2, mat=LE)
        HL.cable(b, C, [(s * 146, 5.06), (s * 154, 5.26), (s * 148, 5.48)], .013, -.034, n=2, mat=LE)
        with b.expose(.1):
            b.piston(C(s * 66, 5.13, -.012), C(s * 62, 5.43, -.014), r=.021, segs=7)
        b.cyl((s * .18, .02, 5.40), (s * .45, .02, 5.40), .100, segs=14, mat=DK, bevel=0)
        b.cyl((s * .345, .02, 5.40), (s * .385, .02, 5.40), .128, segs=16, mat=GUN, bevel=0)
        b.piston((s * .17, -.16, 5.50), (s * .41, -.11, 5.44), r=.024, segs=7)
        b.piston((s * .17, .19, 5.50), (s * .41, .13, 5.44), r=.024, segs=6)
        b.cyl((s * .41, .02, 5.48), (s * .41, .02, 5.565), .062, segs=12, mat=GUN, bevel=0)
    with b.at(T(0, .028, 0)):
        b.lathe([(.250, 5.585), (.222, 5.625), (.206, 5.655)], segs=24, mat=GUN, caps=(False, False))


RIBS = (5.470, 5.340, 5.210, 5.085)


def torso(b):
    C, W_, Hp, Th = F.chest_surf(), F.waist_surf(), F.hip_surf(), thorax_surf()
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        keep(b, SP.core, (0, -1, 0), .25, .30)
        near_seat(b)
        hit(b, Th, -76, 5.39, .175, .095, 25, 0, off=.03)
        hit(b, C, 150, 5.45, .160, .090, 65, 1)
        hit(b, Th, 72, 5.06, .160, .075, 12, 2, off=.02)
        chest_hull(b, C)
        for s in (1, -1):
            f = s < 0
            # the cut cage: copper kettle sheet behind, four ribs with sawn ends beside the crystal
            with b.expose(.1):
                sheet(b, wrap(Th, (s * 20, s * 74), 5.53, 5.02, -.014), us=5, vs=3, mat=CU, t=.006, back=False, flip=f)
                for a in (34, 50):
                    b.tube([Th(s * a, z, -.008) for z in (5.52, 5.36, 5.20, 5.04)], .0085, segs=4, mat=BR)
            for i, z_ in enumerate(RIBS):
                A = (25, 34, 45, 58, 76)
                O = (.098, .070, .050, .038, .016)              # prised open: the sawn ends stand off
                rib_bar(b, [Th(s * a, z_ - .012 * k, O[k] - .018) for k, a in enumerate(A)], lambda k, z_=z_, s=s, A=A: Th(s * A[k], z_, .1) - Th(s * A[k], z_), w=.056, d=.032, mat=GUN if i % 2 else IR,
                        cut=ST if (i + (s > 0)) % 3 else CU)
                p, q = Th(s * 27.5, z_ - .003, .084), Th(s * 32, z_ - .008, .066)
                knuckle(b, p, q - p, .0285, .018, G if i == 1 else BR, 8)
            # breast: round ivory shells of the workshop, riveted over the cage, cut slanting in front
            br = wrap(Th, ((s * 36, s * 54), (s * 110, s * 108)), [(0, 5.525), (.35, 5.575), (.72, 5.545), (1, 5.470)], [(0, 5.215), (.5, 5.170), (1, 5.220)],
                      lambda u, v: .044 + .020 * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 1.1)))
            plate(b, br, us=[0, .17, .34, .5, .67, .84, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.020, flip=f, smooth=50, back=False, row="LTB", pitch=.082, rivet_mat=CU)
            # hoops of the abdomen close the shell below and slide under each other
            for i, (z0, z1, a0) in enumerate(((4.975, 4.850, 30), (5.105, 4.955, 33), (5.262, 5.085, 41))):
                P = wrap(Th, (s * a0, s * 128), [(0, z0 - .02), (.5, z0), (1, z0 + .02)], [(0, z1 - .012), (.5, z1), (1, z1 + .020)], lambda u, v: .010 + .022 * v)
                band(b, P, n=11, flip=f, studs=(0, 4, 5)[i], seed=i + (s > 0))
                if f and i == 2:
                    number(b, P, .40, .33, .070, "W7", flip=True)
            # flank straps with buckles hold breast and back plate together
            for v in (.20, .56):
                strap(b, wrap(Th, (s * 92, s * 142), 5.47, 5.13, .040), [(0, v), (.22, v), (.42, v), (.62, v), (.82, v), (1, v)], .038, f, buckle=2)
            # shoulder blades: smooth ivory, closed with the spine shield
            plate(b, wrap(C, (s * 112, s * 168), [(0, 5.470), (.45, 5.590), (1, 5.625)], [(0, 5.150), (.5, 5.075), (1, 5.110)], lambda u, v: .012 + .018 * math.sin(math.pi * u)),
                  us=[0, .2, .4, .6, .8, 1], vs=[0, .3, .65, 1], t=.026, trim=.020, flip=f, smooth=50, back=False, row="LB", pitch=.11, rivet_mat=CU)
            # trapezius: leather below the collar
            plate(b, net([[(s * .215, .115, 5.655), (s * .232, -.01, 5.655), (s * .200, -.120, 5.635)], [(s * .305, .130, 5.600), (s * .325, -.01, 5.605), (s * .295, -.160, 5.580)],
                          [(s * .375, .125, 5.535), (s * .395, -.01, 5.540), (s * .365, -.165, 5.515)]]), us=[0, .5, 1], vs=[0, .5, 1], t=.022, trim=.018, flip=not f)
        spine_shield(b, C)
        back_cowls(b)
        collar(b)
        # bracket and ivory leaf below the crystal: free field for a trophy
        seat(b, F.seat_torso(), pl([(-.27, .070), (-.13, .148), (.06, .182), (.21, .200)]), (.170, .212), (-.240, -.145), fl=.020, dep=.046, sag=.030)
        M = F.seat_torso()
        for s in (-1, 1):
            strut(b, W_(s * 30, 4.90, -.02), M @ V((s * .110, .090, -.034)), .050, .034, mat=GUN, up=(0, 0, 1), bevel=0)
            b.piston(W_(s * 42, 4.88, -.01), M @ V((s * .085, -.060, -.042)), r=.016, segs=7)
    # ---- door of the cage with the crystal: swings up with the hatch, its own rib stubs curl around the stone
    with b.bone("hatch"):
        iron(b, wrap(C, ((-19, -23), (19, 23)), [(0, 5.540), (.5, 5.560), (1, 5.540)], [(0, 5.090), (.25, 5.045), (.5, 5.025), (.75, 5.045), (1, 5.090)], .030), us=[0, .25, .5, .75, 1],
             vs=[0, .5, 1], t=.028, trim=.016, smooth=30, row="TB", pitch=.10)
        with b.at(aim((0, -.378, 5.290), (0, -1, 5.290), up=(0, 0, 1))):
            b.lathe([(.150, -.020), (.150, .016), (.138, .026), (.112, .026), (.104, .012), (.104, -.01)], segs=20, mats=[GUN, BR, BR, BR, GUN], caps=(False, False), smooth=35)
        F.diamond_mount(b, (0, -.428, 5.290), .176, .320, .072, .030, .040)
        for s in (-1, 1):
            for i, z_ in enumerate((5.440, 5.290, 5.142)):
                x1 = (.066, .124, .066)[i]
                P = [(s * x1, -.478 + .030 * (i == 1), z_), (s * lerp(x1, .168, .55), -.474 + .018 * (i == 1), z_ + .004), (s * .166, -.424, z_ + .002), (s * .158, -.345, z_ - .004)]
                O = [(s * .25, -1, 0), (s * .45, -1, 0), (s, -.7, 0), (s, -.1, 0)]
                rib_bar(b, P, lambda k, O=O: V(O[k]), w=.040, d=.026, mat=GUN, cut=ST)
                knuckle(b, (s * lerp(x1, .168, .28), -.468 + .022 * (i == 1), z_ + .002), (s, .05, 0), .027, .018, BR, 6)
            hinge(b, (s * .045, -.268, 5.572), (s * .145, -.256, 5.572), .016)
    waist(b, W_)
    hips(b, Hp)


def spine_shield(b, C):
    """Back shield of a drone as spine guard: three smooth lapped plates, brass chevron on the first, the number filed off."""
    zs = ((5.300, 4.930, 30, 24), (5.470, 5.215, 34, 30), (5.640, 5.395, 30, 34))
    for i, (z0, z1, a0, a1) in enumerate(zs):
        P = wrap(C, ((180 - a0, 180 - a1), (180 + a0, 180 + a1)), [(0, z0 - .03), (.5, z0), (1, z0 - .03)], [(0, z1 + .035), (.5, z1 - .015), (1, z1 + .035)], lambda u, v, i=i: .034 + .016 * v + .012 * tent(u) + .003 * i)
        band(b, P, n=12, brass=(.22, .24, .26)[i], saw=.10, studs=(3, 4, 4)[i], seed=i)
        if i == 2:
            q = local(P, .5, .36)
            for s in (-1, 1):
                decal(b, q, [(0, -.045), (0, -.012), (s * .105, .062), (s * .105, .030)], BR, .003)
        if i == 1:
            number(b, P, .5, .40, .080, "W13", filed=.60)


def back_cowls(b):
    """Two visible nozzles under smooth banded cowls; the edge above the flame is blue from the heat."""
    for s in (-1, 1):
        p, d = thruster("thruster_back_L", s)
        nozzle(b, aim(p - d * .17, p), .134, .31, k=1.3, segs=16)
        b.cyl(p - d * .48, p - d * .27, .070, .096, segs=14, mat=GUN, bevel=0)
        cowl = net([[(s * .066, .236, 5.440), (s * .130, .276, 5.480), (s * .258, .262, 5.480), (s * .326, .190, 5.405)],
                    [(s * .060, .340, 5.285), (s * .124, .434, 5.285), (s * .280, .414, 5.280), (s * .362, .264, 5.245)],
                    [(s * .064, .426, 5.100), (s * .126, .566, 5.090), (s * .306, .536, 5.088), (s * .392, .345, 5.085)],
                    [(s * .084, .462, 5.000), (s * .134, .602, 4.962), (s * .314, .570, 4.962), (s * .390, .385, 4.985)]], smooth=True)
        f = s > 0
        lap = lambda v0, v1, o0, o1: (lambda u, v: (lambda q: q[0] + q[1] * lerp(o0, o1, v))(frame_at(cowl, min(max(u, .003), .997), min(max(lerp(v0, v1, v), .003), .997), f)))
        us = [0, .12, .25, .38, .5, .62, .75, .88, 1]
        plate(b, lap(.68, 1.0, .0, .008), us=us, vs=[0, .5, 1], t=.018, trim=.016, sides="LRB", flip=f, smooth=50, tmat="temper")
        band(b, lap(.34, .76, .002, .020), n=12, flip=f, studs=5, seed=s, brass=.30)
        plate(b, lap(.0, .42, .006, .030), us=us, vs=[0, .5, 1], t=.018, trim=.016, sides="LRB", flip=f, smooth=50, back=False, row="B", pitch=.085, rivet_mat=CU)
        x_ = V((d.y, -d.x, 0)).normalized()
        for k in (-1, 1):
            q = p - d * .40 + x_ * .10 * k
            b.piston(q - V((0, .06, 0)), p + d * .045 + x_ * .116 * k, r=.0165, segs=7)


def collar(b):
    K = body_surf([(5.56, 5.56, .268, .232, .242, 0, .03), (5.72, 5.72, .248, .220, .236, 0, .03), (5.92, 5.92, .262, .236, .262, 0, .03)], n=2.15)
    for s in (-1, 1):
        f = s < 0
        plate(b, wrap(K, (s * 30, s * 178), [(0, 5.712), (.12, 5.768), (.35, 5.836), (.65, 5.880), (1, 5.872)], 5.650), us=[0, .12, .23, .35, .5, .65, .82, 1], vs=[0, .5, 1], t=.020, trim=.017, sides="TL",
              flip=f, smooth=50, back_mat=LE, rivets=[(x, .74) for x in (.12, .35, .58, .82)], rivet_mat=CU)
        band(b, wrap(K, (s * 34, s * 180), 5.668, 5.585, lambda u, v: .010 + .022 * v), n=12, flip=f, brass=.44, saw=.20, seed=s)
    strap(b, wrap(K, (116, 244), 5.80, 5.7, .008), [(x, 0) for x in linspace(0, 1, 11)], .036, buckle=6)
    K2 = body_surf([(5.52, 5.52, .275, .276, .2), (5.63, 5.63, .250, .238, .2), (5.76, 5.76, .238, .206, .2)], n=2.3)
    plate(b, wrap(K2, (-33, 33), [(0, 5.738), (.5, 5.690), (1, 5.738)], [(0, 5.605), (.5, 5.545), (1, 5.605)], ridge(.010, base=.014)), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, trim=.016, smooth=28,
          rivets=[(.12, .5), (.88, .5)], rivet_mat=CU)


def waist(b, W_):
    """Abdomen of the drone as plackart: four hoops that slide into each other, leather behind, open at the spine."""
    with b.bone("spine_lower"):
        b.loft([[W_(a, s, -.022) for a in range(0, 360, 18)] for s in (4.42, 4.54, 4.67, 4.80, 4.93)], mat=LE, smooth=45)
        for i, (z0, z1) in enumerate(((4.590, 4.430), (4.715, 4.565), (4.840, 4.690), (4.950, 4.815))):
            band(b, wrap(W_, (-152, 152), [(0, z0 + .03), (.5, z0), (1, z0 + .03)], [(0, z1 + .03), (.5, z1 - .012), (1, z1 + .03)], lambda u, v: .004 + .026 * v), n=18, seed=i, studs=(0, 6, 0, 6)[i], brass=.38)
        for s in (-1, 1):
            b.piston((s * .120, .150, 4.44), (s * .135, .165, 4.94), r=.017, segs=7)
        for i in range(5):
            with b.at(T(0, .165 + .012 * abs(i - 2), 4.475 + i * .092)):
                b.box((.094, .070, .070), mat=GUN if i % 2 else BR, bevel=.005, taper=(.8, .7))


def hips(b, Hp):
    with b.bone("pelvis"):
        connector(b, SP, "hip", "torso")
        with b.mirrored():
            connector(b, SP, "hip", "torso")
        with b.hidden():
            b.loft([[Hp(a, s, -.02) for a in range(0, 360, 18)] for s in (3.76, 3.88, 4.04, 4.22, 4.38, 4.50)], mat=DK)
        # red sash wound around the belt, knotted on the left
        BL = wrap(Hp, (-180, 180), 4.540, 4.440, lambda u, v: .034 + .012 * math.sin(math.pi * v) + .004 * math.sin(40 * u + 5 * v))
        sheet(b, BL, us=25, vs=[0, .3, .5, .7, 1], mat=RED, t=.012, back=False)
        for v in (.08, .92):
            strap(b, BL, [(x, v) for x in linspace(0, 1, 21)], .018, off=.000, t=.007)
        k = Hp(44, 4.475, .062)
        with b.at(T(*k) @ R("Z", 40) @ R("X", 12)):
            b.box((.074, .046, .066), mat=RED, bevel=.012, taper=(.82, .7))
        ribbon(b, k, [k + V((.030, -.050, -.13)), k + V((.060, -.060, -.30)), k + V((.050, -.085, -.47))], .044, [(0, .94), (.35, 1), (.6, .84), (1, .96)])
        ribbon(b, k, [k + V((.060, -.020, -.10)), k + V((.100, -.030, -.22)), k + V((.115, -.045, -.34))], .036, [(0, .82), (.5, 1), (1, .88)])
        for s in (-1, 1):
            f = s < 0
            # hip: ivory, black hoop, ivory; flares over the thigh
            plate(b, wrap(Hp, (s * 26, s * 126), [(0, 4.265), (1, 4.285)], [(0, 4.155), (.35, 4.110), (.7, 4.105), (1, 4.170)], lambda u, v: .020 + .040 * v), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.018, trim=.016,
                  sides="LRB", flip=f, smooth=45, row="B", pitch=.09, rivet_mat=CU)
            band(b, wrap(Hp, (s * 23, s * 128), [(0, 4.370), (1, 4.385)], [(0, 4.225), (1, 4.245)], lambda u, v: .020 + .046 * v), n=10, flip=f, studs=4, seed=s)
            plate(b, wrap(Hp, (s * 20, s * 130), [(0, 4.450), (1, 4.460)], [(0, 4.330), (.5, 4.318), (1, 4.345)], lambda u, v: .034 + .036 * v), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.018, trim=.015,
                  sides="LRB", flip=f, back=False, smooth=45, row="B", pitch=.11, rivet_mat=CU)
            plate(b, wrap(Hp, (s * 26, s * 66), 4.20, [(0, 4.00), (.5, 4.02), (1, 4.10)], .004), us=3, vs=3, t=.022, mat=LE, flip=f)
            b.piston((s * .215, -.235, 4.30), (s * .125, -.215, 3.98), r=.022, segs=8)
            # rear: ivory over a black hoop above the cloth, split in the middle for the flight
            x0, o = (-.012, 0) if s > 0 else (.004, .012)

            def rear(z0, z1, d0, d1):
                def P(u, v):
                    z = lerp(z0, z1, v) - .030 * math.sin(math.pi * min(1, u * 1.15)) * v
                    k = (4.50 - z) / .50
                    w = lerp(.335, .415, k)
                    x = lerp(x0, w, u)
                    return V((s * x, lerp(.262, .380, k ** .85) - lerp(.085, .118, k) * abs(x / w) ** 2.4 + lerp(d0, d1, v) + o, z))
                return P
            band(b, rear(4.300, 4.030, .004, .030), n=9, flip=s > 0, back=True, studs=4, seed=s + 1)
            plate(b, rear(4.480, 4.235, .018, .036), us=[0, .2, .4, .6, .8, 1], vs=[0, .5, 1], t=.018, trim=.016, sides="LRB", flip=s > 0, back=False, smooth=45, row="B", pitch=.10, rivet_mat=CU)
        # tasset: the tail of a drone hangs in front, ivory lames riveted between its hoops, cloth behind it
        cz = pl([(3.40, -.395), (3.70, -.395), (4.00, -.362), (4.30, -.318), (4.46, -.290)])
        tongue = lambda u, v: V(((2 * u - 1) * lerp(.150, .120, v) + .010 * math.sin(6 * v), cz(lerp(4.40, 3.40, v)) + .050 + .012 * math.sin(7 * v + 5 * u), lerp(4.40, 3.405 - .035 * (u < .4) + .03 * math.sin(9 * u), v)))
        sheet(b, tongue, us=[0, .2, .4, .6, .8, 1], vs=8, mat=RED, t=.010)

        def seg(z0, z1, w0, w1, o):
            def P(u, v):
                q, z = 2 * u - 1, lerp(z0, z1, v)
                w = lerp(w0, w1, v)
                return V((q * w, cz(z) - o - .016 * v + .30 * (q * w) ** 2 / .17 * 1.0, z - .016 * (1 - q * q) * v))
            return P
        rows = ((3.700, 3.440, .058, .004, 2), (3.860, 3.660, .088, .070, 1), (4.030, 3.820, .118, .100, 0), (4.200, 3.985, .142, .128, 1), (4.440, 4.155, .150, .152, 0))
        for i, (z0, z1, w0, w1, kind) in enumerate(rows):
            P = seg(z0, z1, w0, w1, .012 + .002 * i)
            if kind == 1:
                band(b, P, n=8, studs=2, seed=i, back=True)
            elif kind == 0:
                plate(b, P, us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.018, trim=.015, sides="LRB", smooth=40, rivets=[(.14, .30), (.86, .30)], rivet_mat=CU)
            else:
                plate(b, P, us=[0, .5, 1], vs=[0, .4, .8, 1], t=.020, trim=.012, mat=ST, tmat=G, inlay=False, smooth=20)
        knuckle(b, (0, -.292, 4.440), (1, 0, 0), .014, .200, BR, 8)


# ------------------------------------------------------------------ shoulder (left)
def shoulder_l(b):
    shoulder(b, True)


def shoulder_r(b):
    shoulder(b, False)


BLOCK = V((.745, .300, 5.925))                                  # forged block that carries both wing roots


def gear(b, r, t, teeth=8):
    """Flywheel of the wing drive, flat on XY."""
    o = []
    for i in range(teeth):
        for da, k in ((-.30, .84), (-.16, 1), (.16, 1), (.30, .84)):
            a = TAU * (i + da) / teeth
            o.append(V((r * k * math.cos(a), r * k * math.sin(a), 0)))
    inn = [p.normalized() * r * .62 for p in o]
    b.loft([inn, o, [p + V((0, 0, t)) for p in o], [p + V((0, 0, t)) for p in inn]], mat=BR, caps=(False, False), smooth=20)
    for a in (20, 80, 140):
        with b.at(R("Z", a), T(0, 0, t * .5)):
            b.box((r * 1.34, r * .18, t * .6), mat=BR, bevel=0)
    b.lathe([(r * .22, 0), (r * .22, t * 1.6), (r * .10, t * 2)], segs=7, mat=ST)


def shoulder(b, left=False):
    x, y, z = SP.shoulder
    D = F.shoulder_surf()
    with b.bone("shoulder.L"), b.at(F.shoulder_tilt()):
        b.cyl((.41, y, 5.555), (.41, y, 5.625), .052, segs=14, mat=GUN, bevel=.004)
        with b.at(T(.47, y, 5.615)):
            b.box((.18, .10, .045), mat=DK, bevel=.005)
        near_seat(b)
        if left:
            hit(b, D, 88, .62, .160, .095, 20, 1, off=.02)
        else:
            hit(b, D, 62, .56, .190, .110, 20, 0, off=.03)
            hit(b, D, 122, 1.04, .140, .080, 70, 3)
        with b.hidden():
            plate(b, wrap(D, (-20, 200), .10, [(0, .90), (.62, .90), (.72, .62), (1, .50)] if left else .92, -.046), us=[0, .17, .34, .5, .62, .72, .86, 1] if left else 7, vs=3, t=.012, mat=DK, bevel=0)
        for s_ in (.42, .74):
            HL.rib(b, D, s_, 4, 116 if left else 176, -.046, w=.058, h=.016, n=6, mat=ST)
        for a in (40, 130):
            HL.cable(b, D, [(a - 12, .34), (a + 6, .56), (a, .62 if left and a > 90 else .88)], .013, -.040, n=2, mat=LE)
        HL.pipe(b, D, [(84, .36), (84, .60), (84, .86)], .013, -.040, mat=CU)
        # two or three hoops of the drone below an ivory cap
        arc = lambda e, m: [(0, e), (.18, lerp(e, m, .55)), (.34, lerp(e, m, .88)), (.5, m), (.66, lerp(e, m, .88)), (.82, lerp(e, m, .55)), (1, e)]
        us = [0, .12, .25, .38, .5, .62, .75, .88, 1]
        if not left:
            band(b, wrap(D, (16, 166), 1.16, arc(1.34, 1.56), lambda u, v: -.024 + .016 * v), n=12, back=True, studs=4, seed=3)
            plate(b, wrap(D, (-8, 188), .86, arc(1.04, 1.24), lambda u, v: -.008 + .020 * v), us=us, vs=[0, .5, 1], t=.020, trim=.018, sides="LRB", smooth=48, row="B", pitch=.12, back=False, rivet_mat=CU)
            P = wrap(D, (-30, 210), .48, arc(.72, .96), lambda u, v: .006 + .020 * v)
            band(b, P, n=18, studs=7, seed=2)
            number(b, P, .44, .32, .080, "47", filed=.62)
            cap = wrap(D, (-34, 214), .0, arc(.40, .58), lambda u, v: .030 + .018 * v)
        else:
            band(b, wrap(D, (6, 132), .50, arc(.84, 1.10), lambda u, v: .002 + .020 * v), n=12, back=True, studs=4, seed=2)
            cap = wrap(D, (-34, 214), .0, arc(.42, .64), lambda u, v: .028 + .018 * v)
            seat(b, F.seat_shoulder(), pl([(-.24, .095), (-.09, .170), (.10, .172), (.19, .120)]), (.200, .150), (-.250, -.145), dep=.075, tree=host(D, (-90, 90), (.0, 1.2), .032), sag=.010, back=False)
        plate(b, cap, us=us, vs=[0, .33, .68, 1], t=.024, trim=.021, sides="LRB", smooth=48, rivet_mat=CU, back=False,
              rivets=[(u, .78) for u in ((.56, .70, .84) if left else (.08, .22, .36, .50, .64, .78, .92))])
        bolt(b, T(x + .025, y + (.03 if left else 0), 5.742), .030, BR)
        # leaf beside the neck
        N_ = body_surf([(0, 5.50, .255, .262, .262, x + .025, y), (1, 5.830, .262, .170, .170, x + .025, y)], n=2.1)
        plate(b, wrap(N_, (314, 226), [(0, .34), (.25, .74), (.5, .96), (.75, .74), (1, .34)], .012), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.022, trim=.018, sides="TLR", flip=True, smooth=45,
              rivets=[(.5, .30)], rivet_mat=CU)
    with b.bone("shoulder.L"):
        wings(b, left)


def wings(b, left):
    """Two blades of a wasp drone on a forged bracket; a push rod and a flywheel of the old drive still hang on them."""
    W = BLOCK
    foot = ((.590, .215, 5.700), (.735, .170, 5.655))
    # foot plate of the workshop on the cap, two flat bars bent by hand, a brace, odd bolts
    fp = net([[(.520, .245, 5.706), (.640, .230, 5.712), (.770, .190, 5.672)], [(.520, .310, 5.560), (.650, .296, 5.566), (.800, .246, 5.540)]])
    plate(b, fp, us=[0, .5, 1], vs=[0, .5, 1], t=.020, trim=.014, flip=True, smooth=30, back=False)
    for i, p in enumerate(foot):
        q = V(p)
        mid = q.lerp(W, .48) + V((0, .030, .030 if i else .010))
        line = [q + V((0, .065, -.085)), q + V((0, .020, .010)), mid, W + V((-.045 + .09 * i, -.010, -.030)), W + V((-.045 + .09 * i, -.006, .060))]
        rings = []
        for k, r in enumerate(line):
            t = (line[min(k + 1, 4)] - line[max(k - 1, 0)]).normalized()
            sd = (V((1, .2, 0)) - t * t.dot(V((1, .2, 0)))).normalized()
            n = sd.cross(t)
            w = lerp(.034, .020, k / 4)
            rings.append([r + sd * w + n * .010, r - sd * w + n * .010, r - sd * w - n * .010, r + sd * w - n * .010])
        b.loft(rings, mat=GUN if i else IR, smooth=25, bevel=.002)
        odd_bolts(b, [aim(line[0].lerp(line[1], t) + V((0, .010, .004)), line[0].lerp(line[1], t) + V((0, .8, .6))) for t in (.12, .58)][: 2 if i else 1 + (not left)], .0125 + .002 * i)
    b.cyl((.650, .262, 5.640), W + V((.02, .03, -.04)), .0125, segs=6, mat=ST, bevel=0)
    with b.at(aim(W - V((.06, .02, .0)), W + V((.9, .42, .24)))):
        b.box((.105, .085, .120), mat=DK, bevel=.008, taper=(.92, .9), center=False)
        with b.at(T(0, 0, .030)):
            b.lathe([(.066, 0), (.070, .006), (.070, .030), (.066, .036)], segs=8, mat=LE, smooth=30)      # leather lashing
        with b.at(T(0, .046, .084) @ R("X", -90)):
            bolt(b, T(0, 0, 0), .016, CU)
    up_, lo_ = ((1.760, .800, 6.800), (1.930, .790, 5.850)) if left else ((1.800, .790, 6.850), (1.970, .820, 5.800))
    for k, tip in enumerate((up_, lo_)):
        d = (V(tip) - W).normalized()
        r = W + d * .060
        with b.at(aim(r, r + d)):       # gold socket of the workshop, brass root ball of the drone
            b.lathe([(.034, -.010), (.041, .0), (.041, .088), (.046, .092), (.046, .108), (.030, .112), (.024, .126), (.036, .146), (.024, .168), (.019, .200)], segs=10,
                    mats=[G, G, G, G, G, GUN, BR, BR, BR], smooth=40)
            odd_bolts(b, [T(.041 * math.cos(a), .041 * math.sin(a), h) @ R("Z", math.degrees(a)) @ R("Y", 90) for a, h in ((2.2 + k, .026), (2.2 + k, .066), (5.3 + k, .046))], .0085)
        wing(b, W + d * .235, tip, (-.35, -.1, 1) if k else (.35, 0, 1), wide=1.0 if k == 0 else 1.10, seed=(3, 8)[k] + (0 if left else 5),
             lost=(((4, 2), (5, 2), (5, 1)) if not left else ((3, 2),)) if k == 0 else (((2, 1),) if not left else ((4, 2), (5, 2), (1, 1))),
             patch=(((2, 1),) if left else ((1, 2),)) if k == 0 else (((3, 2),) if left else ()))
    # drive: flywheel with crank, push rod to the upper root
    d = (V(up_) - W).normalized()
    g = V((.855, .225, 5.805)) if not left else V((.840, .235, 5.820))
    nrm = V((.45, -.85, .20))
    b.cyl(W + V((.02, -.02, -.03)), g, .018, segs=7, mat=GUN, bevel=0)
    with b.at(aim(g, g + nrm)):
        if not left:
            gear(b, .074, .014)
        else:
            b.lathe([(.040, 0), (.046, .004), (.046, .014), (.020, .018), (.016, .030)], segs=10, mats=[GUN, BR, BR, ST], smooth=35)
    a = g + nrm.normalized() * .026 + V((.030, 0, .030))
    b.cyl(a, W + d * .225 + V((0, -.022, 0)), .0085, segs=5, mat=ST, bevel=0)
    knuckle(b, a, nrm, .016, .020, BR, 6)
    # small manoeuvring nozzle on its own arm
    p, dn = thruster("thruster_shoulder_L", 1)
    b.cyl((.455, .170, 5.610), (.500, .300, 5.990), .034, .030, segs=8, mat=GUN, bevel=0)
    strut(b, (.560, .250, 5.640), (.545, .360, 5.930), .030, .018, mat=ST, bevel=0)
    nozzle(b, aim(p - dn * .12, p), .084, .20, segs=14)
    with b.at(aim(p - dn * .31, p)):
        b.lathe([(.040, -.030), (.058, -.028), (.064, -.014), (.064, .006), (.074, .010), (.082, .030), (.082, .066), (.089, .070), (.089, .090), (.084, .094), (.085, .126), (.070, .146)], segs=14,
                mats=[BR, BR, BR, GUN, IV, IV, BR, BR, BR, IR, GUN], smooth=30)
        for a in range(0, 360, 60):
            with b.at(R("Z", a), T(.046, 0, -.028), R("X", 180)):
                bolt(b, T(0, 0, 0), .0065, ST if a % 120 else CU)


# ------------------------------------------------------------------ arms
def sleeve(b, left=False):
    """Upper arm: ivory between two hoops, leather inside."""
    x, y, z = SP.shoulder
    ez = SP.elbow_z
    keep(b, SP.arm_matrix() @ V((x, y, ez)), (0, 1, 0), .13, .5)
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()), b.bone("upper_arm.L"):
        b.cyl((x, y, z - .08), (x, y, ez + .05), .078, .064, segs=16, mat=DK)
        for zz in (5.205, 5.160):
            with b.at(T(x, y, zz)):
                b.lathe([(.076, -.016), (.090, -.008), (.090, .008), (.076, .016)], segs=12, mat=LE, caps=(False, False))
        U = body_surf([(5.22, 5.22, .110, .116, .120, x, y), (5.02, 5.02, .122, .128, .132, x, y), (4.74, 4.74, .104, .108, .114, x, y)], n=2.2)
        hit(b, U, *((20, 4.92, .115, .060, 20, 2) if left else (66, 4.90, .140, .075, 35, 2)), dep=.09)
        band(b, wrap(U, (-34, 214), 4.840, 4.680, lambda u, v: .002 + .020 * v), n=14, back=True, studs=5, seed=1)
        plate(b, wrap(U, (-36, 216), 5.010, [(0, 4.830), (.5, 4.800), (1, 4.830)], lambda u, v: .006 + .020 * v), us=linspace(0, 1, 9), vs=[0, .5, 1], t=.018, trim=.015, sides="LRB", back=False, smooth=45,
              rivets=[(.06, .5), (.94, .5)], rivet_mat=CU)
        band(b, wrap(U, (-30, 210), 5.130, 4.975, lambda u, v: .006 + .022 * v), n=14, seed=0)
        liner(b, U, (-30, 210), 5.10, 4.72, -.036, us=9, vs=3)
        for z_ in (5.02, 4.85):
            HL.rib(b, U, z_, 0, 176, -.038, w=.040, h=.014, n=5, mat=ST)
        HL.pipe(b, U, [(62, 5.10), (66, 4.94), (74, 4.76)], .011, -.030, mat=CU)
        HL.cable(b, U, [(24, 5.10), (32, 4.94), (22, 4.78)], .011, -.030, n=2, mat=LE)
        if left:
            seat(b, F.seat_upper_arm(), pl([(-.22, .088), (-.09, .166), (.09, .176), (.20, .116)]), (.212, .145), (-.215, -.135), dep=.055, sag=.014)
            M = F.seat_upper_arm()
            for u in (-.075, .075):
                strut(b, M @ V((u * .8, .090, -.100)), M @ V((u, .110, -.016)), .040, .055, mat=GUN, up=(0, 0, 1), bevel=0)
        sheet(b, wrap(U, (208, 332), 5.07, [(0, 4.78), (.5, 4.74), (1, 4.78)], -.012), us=5, vs=3, t=.014, back=False)
        for z_ in (5.00, 4.84):
            strap(b, wrap(U, (196, 344), z_, z_ - .1, .006), [(q, 0) for q in (0, .2, .4, .6, .8, 1)], .030, buckle=2)
        for s in (-1, 1):
            b.piston((x + s * .050, y - .094, 4.90), (x + s * .050, y - .088, ez + .03), r=.020, segs=8)
            with b.at(T(x + s * .084, y, ez + .060)):
                b.box((.026, .100, .21), mat=GUN, bevel=.005, taper=(1, .8))
        b.hose([(x - .04, y + .10, 4.96), (x - .07, y + .130, 4.80), (x - .03, y + .115, 4.56)], .017, segs=6, mat=CU, n=3)


def elbow(b, E, x, y, left):
    """Joint with the sting of a drone behind it, clamped into an ivory cop."""
    ez, wz = SP.elbow_z, SP.wrist_z
    for s in (-1, 1):
        joint(b, T(x + s * .060, y, ez) @ R("Y", 90 * s), .082, .118, bolts=0, segs=14)
    b.cyl((x, y, ez), (x, y, wz + .03), .070, .054, segs=14, mat=DK)
    cop = lambda u, v: .032 + .034 * math.sin(math.pi * u) * math.sin(math.pi * lerp(.18, .95, v))
    plate(b, wrap(E, (124, 254), [(0, 4.60), (.2, 4.665), (.5, 4.710), (.8, 4.665), (1, 4.60)], [(0, 4.48), (.2, 4.430), (.5, 4.395), (.8, 4.430), (1, 4.48)], cop), us=[0, .14, .32, .5, .68, .86, 1],
          vs=[0, .25, .5, .75, 1], t=.018, trim=.015, smooth=50, rivets=[(.10, .5), (.90, .5)], rivet_mat=CU)
    p = V((x + .012, y + .190, 4.565))
    d = V((.10, .80, .58 if not left else .50)).normalized()
    with b.at(aim(p, p + d, up=(0, -1, 1))):
        for a in (35, 155, 275):        # three forged ears hold the collar
            with b.at(R("Z", a), T(.060, 0, -.010), R("Y", -10)):
                b.box((.016, .034, .080), mat=GUN, bevel=.002)
                bolt(b, T(.008, 0, .014) @ R("Y", 90), .0085, (CU, ST, GUN)[a % 3])
        sting(b, 1.0, .315 if left else .345)


def arm_r(b):
    """Right arm (authored left): ivory gauntlet, banded cuff, two hooks folded back along the forearm, closed fist."""
    x, y, _ = SP.shoulder
    near_seat(b)
    sleeve(b)
    E = F.forearm_surf(x, y)
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, E, x, y, False)
            hit(b, E, 158, 4.24, .140, .075, 72, 0, dep=.09)
            hit(b, E, 24, 4.32, .105, .055, 80, 1, dep=.09)
            plate(b, wrap(E, (10, 192), [(0, 4.47), (.5, 4.43), (1, 4.47)], [(0, 4.08), (.5, 4.05), (1, 4.08)], lambda u, v: .006 + .012 * v), us=linspace(0, 1, 9), vs=[0, .33, .66, 1], t=.020, trim=.016, smooth=45,
                  rivets=[(.07, .12), (.07, .88), (.93, .12), (.93, .88)], rivet_mat=CU, back=False)
            liner(b, E, (-2, 358), 4.43, 4.00, -.040, us=13, vs=3)
            for z_ in (4.34, 4.21, 4.08):
                HL.rib(b, E, z_, 14, 190, -.036, w=.044, h=.015, n=5, mat=ST)
            HL.pipe(b, E, [(34, 4.42), (40, 4.22), (34, 4.04)], .011, -.030, mat=CU)
            HL.cable(b, E, [(150, 4.42), (160, 4.22), (148, 4.04)], .011, -.030, n=2, mat=LE)
            sheet(b, wrap(E, (188, 374), 4.44, 4.03, -.006), us=8, vs=3, t=.014, back=False)
            seat(b, F.seat_forearm(), pl([(-.24, .092), (-.10, .172), (.10, .176), (.19, .132)]), (.200, .165), (-.235, -.165), dep=.060, tree=host(E, (-20, 200), (3.84, 4.46), .022), sag=.006)
            cuff(b, E)
            # hooks of the front legs: hinged at the cuff, points at the elbow, held by a buckled strap
            for a, L, k in ((-27, .44, 1), (214, .36, .9)):
                n = (E(a, 4.2, .2) - E(a, 4.2)).normalized()
                P = [E(a, 3.965, .052), E(a, 4.09, .060), E(a - 3, 4.24, .052), E(a - 4, 3.96 + L * .88, .046), E(a - 2, 3.96 + L, .022)]
                claw(b, P, .024 * k, spurs=((.30, .026), (.48, .024), (.64, .020)), up=n)
                joint(b, aim(P[0] - n * .012, P[0] + n.cross(V((0, 0, 1)))) @ T(0, 0, 0), .026, .044, bolts=0, segs=8, mat=GUN)
                strut(b, E(a, 3.965, .004), E(a, 3.965, .050), .034, .030, mat=BR, bevel=0, up=(0, 0, 1))
            strap(b, wrap(E, (196, 372), 4.34, 4.2, lambda u, v: .006 + .052 * (tent(u, .86, .16) + tent(u, .12, .14)) ** .7), [(q, 0) for q in (0, .06, .12, .2, .32, .5, .68, .78, .86, .94, 1)], .030, buckle=4)
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.058)


def cuff(b, E):
    """Banded cuff: two hoops of the tail with an ivory ring between them."""
    band(b, wrap(E, (-180, 180), 3.895, 3.785, lambda u, v: .008 + .030 * v), n=18, seed=1, back=True, brass=.42)
    plate(b, wrap(E, (-180, 180), 3.985, 3.872, lambda u, v: .012 + .024 * v), us=13, vs=2, t=.014, trim=.014, sides="B", smooth=50, back=False, inlay=False, rivets=[(u, .42) for u in (.1, .3, .5, .7, .9)], rivet_mat=CU)
    band(b, wrap(E, (-180, 180), 4.080, 3.965, lambda u, v: .012 + .024 * v), n=18, seed=0, brass=.42)


def arm_l(b):
    """Left arm: room for the clamps of the winch, banded cuff, relaxed open hand."""
    x, y, _ = SP.shoulder
    sleeve(b, left=True)
    E = F.forearm_surf(x, y)
    mid = (SP.elbow_z + SP.wrist_z) / 2 + .04
    with b.at(SP.arm_matrix()):
        with b.bone("forearm.L"):
            elbow(b, E, x, y, True)
            with b.at(T(x, y, 0)):           # dark carrier sleeve, the clamps of the winch close around it
                b.lathe([(.082, mid - .30), (.100, mid - .28), (.104, mid - .10), (.096, mid - .08), (.096, mid + .08), (.104, mid + .10), (.108, mid + .26), (.092, mid + .28)], segs=18, mat=GUN, bevel=.004)
            sl = body_surf([(mid - .2, mid - .2, .118, .118, .118, x, y), (mid + .2, mid + .2, .118, .118, .118, x, y)], n=2.0)
            plate(b, wrap(sl, (80, 280), mid + .150, mid - .120, lambda u, v: .002 + .010 * math.sin(math.pi * u)), us=linspace(0, 1, 9), vs=3, t=.018, trim=.015, smooth=45, rivets=[(.06, .2), (.06, .8), (.94, .2), (.94, .8)], rivet_mat=CU)
            # guard over the winch: a hoop below an ivory lame
            grd = lambda u: .028 + .070 * max(0.0, math.sin(math.pi * min(1, u * 1.1))) ** .5
            band(b, wrap(E, (-58, 146), 4.505, [(0, 4.420), (.45, 4.400), (1, 4.405)], lambda u, v: .6 * grd(u) + .4 * grd(u) * v), n=14, studs=5, seed=1, back=True)
            plate(b, wrap(E, (-52, 142), 4.585, [(0, 4.485), (.45, 4.472), (1, 4.475)], lambda u, v: .35 * grd(u) + .45 * grd(u) * v), us=[0, .12, .25, .4, .55, .7, .85, 1], vs=2, t=.016, trim=.014, sides="LRB", smooth=45, back=False,
                  rivets=[(.10, .4), (.45, .4), (.88, .4)], rivet_mat=CU)
            hit(b, E, 22, 4.47, .130, .060, 8, 0, off=.05, dep=.09)
            HL.rib(b, E, 4.50, -46, 100, -.016, w=.036, h=.020, n=5, mat=ST)
            HL.pipe(b, E, [(0, 4.56), (30, 4.50), (60, 4.42)], .010, .002, mat=CU)
            cuff(b, E)
            for a in (-60, 228):             # two short hooks lie across the cuff, clear of the winch
                n = (E(a, 3.9, .2) - E(a, 3.9)).normalized()
                P = [E(a, 4.045, .044), E(a - 6, 3.975, .058), E(a - 12, 3.880, .060), E(a - 16, 3.785, .030)]
                claw(b, P, .022, spurs=((.35, .020),), up=n)
                joint(b, aim(P[0] - n * .010, P[0] + n.cross(V((0, 0, 1)))), .024, .040, bolts=0, segs=8, mat=GUN)
        with b.bone("hand.L"), b.at(T(x, y, SP.wrist_z)):
            gauntlet(b, 1.35, grip=.045, open_=1.0)


# ------------------------------------------------------------------ leg (left)
def foot(b):
    """Heeled sabaton of the class with lames and hoops in turn and three claws that grip; origin under the ankle."""
    A = F.foot_surf()
    az = SP.ankle_z
    quad = lambda w, y, d, z: [V((sx * w, y + sy * d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    with b.bone("foot.L"):
        rows = [(.215, .300, .078), (.120, .292, .100), (-.010, .225, .112), (-.140, .120, .132), (-.262, .052, .146)]
        b.loft([[V((-w, y, z)), V((w, y, z)), V((w, y - .010, z - .042)), V((-w, y - .010, z - .042))] for y, z, w in rows], mat=TAR, bevel=.004)
        # heel: shin of a drone leg with a brass knuckle and a spur that hooks backwards
        b.loft([quad(.040, .172, .042, 0), quad(.040, .172, .042, .030)], mat=TAR, bevel=.004)
        b.loft([quad(.034, .172, .036, .030), quad(.040, .162, .046, .150), quad(.082, .135, .090, .285)], mat=IR, bevel=.005)
        b.loft([quad(.046, .172, .048, .030), quad(.046, .170, .050, .062)], mat=BR, bevel=.005)
        claw(b, [(0, .205, .200), (0, .262, .195), (0, .306, .130), (0, .312, .040)], .026, up=(0, 1, .2), flat=.8)
        knuckle(b, (0, .214, .200), (1, 0, 0), .030, .060, BR, 8)
        b.cyl((-.118, 0, az), (.118, 0, az), .080, segs=18, mat=GUN, bevel=0)
        b.cyl((-.130, 0, az), (.130, 0, az), .044, segs=14, mat=BR, bevel=.004)
        with b.at(T(0, .045, .42)):
            b.box((.190, .190, .28), mat=DK, bevel=.005, taper=(.85, .75))
        for s in (-1, 1):
            b.piston((s * .062, .185, .350), (s * .050, .120, .700), r=.018, segs=8)
        us = [0, .12, .25, .5, .75, .88, 1]
        for i, (t0, t1, o) in enumerate(((.02, .36, .004), (.24, .54, .014), (.42, .70, .026))):
            P = wrap(A, (-96, 96), [(0, t0 + .20), (.25, t0 + .12), (.5, t0), (.75, t0 + .12), (1, t0 + .20)], [(0, t1 + .02), (.5, t1 + .01), (1, t1 + .02)], lambda u, v, o=o: o + .014 * tent(u, .5, .3) + .010 * v)
            if i == 1:
                band(b, P, n=12, studs=4, seed=1, brass=.34)
            else:
                plate(b, P, us=us, vs=[0, .5, 1], t=.020, trim=.017, sides="LRB", smooth=30, rivets=[(.10, .55), (.90, .55)], rivet_mat=CU, back=i == 0)
        strap(b, wrap(A, (-98, 98), [(0, .30), (.5, .14), (1, .30)], 1.0, lambda u, v: .012 + .016 * tent(u, .5, .25)), [(x, 0) for x in (0, .13, .25, .38, .5, .62, .75, .87, 1)], .040, buckle=6)
        hs = body_surf([(0, .290, .108, .1, .150, 0, .085), (1, .440, .118, .1, .142, 0, .085), (2, .680, .104, .1, .110, 0, .070)], n=2.3)
        plate(b, wrap(hs, (84, 276), [(0, .95), (.25, 1.25), (.5, 1.95), (.75, 1.25), (1, .95)], 0, ridge(.014, .5, .2)), us=[0, .13, .25, .38, .5, .62, .75, .87, 1], vs=[0, .5, 1], t=.018, trim=.017, sides="TLR", back=False)
    with b.bone("toe.L"):
        o = [(.150, -.285), (.160, -.380), (.130, -.500), (.060, -.580), (-.060, -.580), (-.130, -.500), (-.160, -.380), (-.150, -.285)]
        b.prism(o, .046, mat=TAR, bevel=.006)
        b.cyl((-.130, SP.toe_y, .110), (.130, SP.toe_y, .110), .030, segs=10, mat=GUN)
        cap = wrap(A, (-96, 96), [(0, .76), (.25, .70), (.5, .58), (.75, .70), (1, .76)], [(0, .90), (.25, .87), (.5, .87), (.75, .87), (1, .90)], lambda u, v: .040 - .014 * v + .014 * tent(u, .5, .25) * (1 - v))
        plate(b, cap, us=[0, .13, .25, .38, .5, .62, .75, .87, 1], vs=[0, .5, 1], t=.020, trim=.017, sides="TLRB", smooth=30, rivets=[(.10, .22), (.90, .22)], rivet_mat=CU)
        for x, y0, L, r in ((-.098, -.475, .24, .034), (0, -.520, .29, .040), (.098, -.475, .24, .034)):
            k = x * 1.35
            claw(b, [(x * .9, y0 + .070, .070), (x, y0, .115), (k, y0 - L * .48, .122), (k * 1.08, y0 - L * .86, .062), (k * 1.10, y0 - L, .004)], r, flat=.80, up=(0, -.2, 1), spurs=((.34, .022),) if x == 0 else ())
            knuckle(b, (x, y0 - .012, .112), (1, 0, 0), r * .98, r * 1.9, BR, 8)


def leg_l(b):
    leg(b, False)


def leg_r(b):
    leg(b, True)


def elytron_surf():
    hx, hy, _ = SP.hip
    return body_surf([(4.40, 4.40, .130, .180, .190, hx, hy), (4.28, 4.28, .190, .215, .225, hx, hy), (4.05, 4.05, .262, .262, .272, hx, hy), (3.70, 3.70, .305, .292, .305, hx, hy), (3.20, 3.20, .318, .300, .318, hx, hy)], n=2.2)


def leg(b, right):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    LM = SP.leg_matrix()
    near_seat(b)
    keep(b, LM @ V((hx, hy, kz)), (1, 0, 0), .15, .5)
    keep(b, (SP.stance, hy, az), (1, 0, 0), .14, .5)
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(LM):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .10), (hx, hy, kz + .06), .115, .088, segs=16, mat=DK)
            Q = body_surf([(3.98, 3.98, .182, .196, .188, hx, hy), (3.72, 3.72, .212, .226, .208, hx, hy), (3.40, 3.40, .200, .212, .198, hx, hy), (3.08, 3.08, .166, .178, .167, hx, hy),
                           (2.88, 2.88, .160, .174, .160, hx, hy)], n=2.15)
            hit(b, Q, *((-34, 3.62, .180, .095, 65, 2) if right else (30, 3.64, .190, .100, 70, 0)))
            hit(b, Q, *((26, 3.20, .150, .075, 15, 3) if right else (-40, 3.22, .140, .070, 10, 3)))
            # four hoops in turn, ivory of the workshop and black of the loot
            us = linspace(0, 1, 9)
            P4 = wrap(Q, (-108, 112), 3.160, [(0, 2.985), (.5, 2.950), (1, 2.985)], lambda u, v: .002 + .022 * v)
            band(b, P4, n=14, studs=5, seed=1, back=True)
            plate(b, wrap(Q, (-106, 110), 3.370, [(0, 3.150), (.5, 3.115), (1, 3.150)], lambda u, v: .004 + .022 * v), us=us, vs=[0, .5, 1], t=.022, trim=.018, sides="LRB", smooth=45, back=False, row="B", pitch=.11, rivet_mat=CU)
            P2 = wrap(Q, (-108, 112), 3.590, [(0, 3.365), (.5, 3.325), (1, 3.365)], lambda u, v: .004 + .024 * v)
            band(b, P2, n=14, studs=6, seed=0)
            number(b, P2, .62 if right else .34, .34, .095, "13" if right else "W4", filed=.64 if right else .58)
            plate(b, wrap(Q, (-104, 108), [(0, 3.74), (.22, 3.84), (.5, 3.975), (.78, 3.84), (1, 3.74)], [(0, 3.575), (.5, 3.525), (1, 3.575)], lambda u, v: .006 + .026 * v), us=us, vs=[0, .33, .67, 1], t=.024, trim=.020, smooth=45,
                  back=False, row="B", pitch=.10, rivet_mat=CU)
            liner(b, Q, (-106, 254), 3.84, 2.98, -.040, us=13, vs=3)
            for z_ in (3.70, 3.44, 3.16):
                HL.rib(b, Q, z_, -92, 98, -.040, w=.054, h=.016, n=6, mat=ST)
            for a, mat, r in ((-38, CU, .013), (40, GUN, .016)):
                HL.pipe(b, Q, [(a, 3.84), (a * 1.15, 3.42), (a, 2.98)], r, -.026, mat=mat)
            HL.cable(b, Q, [(70, 3.84), (80, 3.42), (68, 3.00)], .014, -.028, n=2, mat=LE)
            plate(b, wrap(Q, (116, 248), [(0, 3.66), (.5, 3.76), (1, 3.66)], [(0, 3.06), (.5, 2.98), (1, 3.06)], .0), us=[0, .25, .5, .75, 1], vs=[0, .33, .66, 1], t=.022, trim=.017, back=False, smooth=45, rivet_mat=CU, row="B", pitch=.10)
            QS = wrap(Q, (98, 266), 3.60, 3.16, .020)
            for v in (0, 1):
                strap(b, QS, [(q, v) for q in linspace(0, 1, 8)], .044, buckle=1)
            for s in (-1, 1):
                b.piston((hx + s * .070, hy - .118, 3.06), (hx + s * .070, hy - .108, kz + .06), r=.026, segs=8)
                with b.at(T(hx + s * .100, hy, kz + .10)):
                    b.box((.032, .140, .32), mat=GUN, bevel=.005, taper=(1, .8))
            b.hose([(hx, hy + .115, 3.06), (hx + .01, hy + .175, 2.84), (hx, hy + .140, 2.56)], .023, segs=6, mat=LE, ribs=.14, rib_mat=BR, n=3)
            K2 = body_surf([(3.06, 3.06, .150, .166, .150, hx, hy), (2.66, 2.66, .158, .190, .150, hx, hy)], n=2.3)
            plate(b, wrap(K2, (-88, 88), [(0, 3.02), (.5, 3.08), (1, 3.02)], [(0, 2.84), (.5, 2.88), (1, 2.84)]), us=[0, .25, .5, .75, 1], vs=2, t=.018, mat=GUN, rivets=[(.10, .5), (.90, .5)], rivet_mat=BR, smooth=45)
            # ---- hip plate: a wing case, black below, ivory above, cloth lining that hangs out
            K = elytron_surf()
            leaf = lambda w0, w1, w2: lambda u, v: (lambda a: a)(lerp(-1, 1, u) * pl([(0, w0), (.45, w1), (.85, w2 * 2.2), (1, w2)])(v))

            def case(c0, c1, z0, z1, ws, off, drop):
                g = leaf(*ws)
                return lambda u, v: K(lerp(c0, c1, v) + g(u, v), lerp(z0, z1, v) - drop * math.cos(math.pi * (u - .5)) * v, off + .016 * v + .014 * tent(u, .5, .5))
            lin = case(80, 90, 4.25, 3.24, (24, 44, 31), -.030, .0)
            fold = lambda u, v: V((.020 * v * math.sin(15 * u + 1.1 * v), .012 * v * math.cos(13 * u), v ** 4 * (.045 * math.sin(11 * u + .6) - .05 * (1 - abs(2 * u - 1)))))
            sheet(b, lambda u, v: lin(u, v) + fold(u, v), us=linspace(0, 1, 11), vs=7, mat=RED, t=.009, smooth=75)
            iron(b, case(108, 120, 4.28, 3.42, (18, 32, 7), -.014, .02), us=[0, .25, .5, .75, 1], vs=[0, .3, .6, .85, 1], t=.018, trim=.016, smooth=40, rivets=[(.5, .18)])
            CS = case(66, 76, 4.33, 3.40, (25, 37, 7), .014, .03)
            hit(b, K, 74, 3.80 if right else 3.94, .165, .085, 62 if right else 80, 1, off=.03)
            plate(b, CS, us=[0, .25, .5, .75, 1], vs=[0, .2, .45, .7, .88, 1], t=.024, trim=.020, smooth=40, row="LR", pitch=.15, rivet_mat=CU)
            for a in (62, 92):
                p = K(a, 4.19, .002)
                strut(b, V((hx + .06, hy + (-.05 if a < 80 else .03), 4.06)), p, .046, .028, mat=GUN, bevel=0)
            for u in (.28, .72):
                strap(b, CS, [(u, -.07), (u, .0), (u, .09), (u, .18)], .040, buckle=1)
        with b.bone("shin.L"):
            shin(b, right)
    with b.at(SP.foot_matrix()):
        foot(b)


def shin(b, right):
    hx, hy, _ = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    for s in (-1, 1):
        joint(b, T(hx + s * .076, hy, kz) @ R("Y", 90 * s), .112, .150, bolts=5 if s > 0 else 0, segs=14)
    b.cyl((hx, hy, kz), (hx, hy, az + .04), .090, .062, segs=14, mat=DK)
    # knee: iron dome of the drone, an ivory thorn bolted on
    K = body_surf([(2.86, 2.86, .150, .176, .12, hx, hy), (2.64, 2.64, .174, .210, .14, hx, hy), (2.50, 2.50, .182, .222, .15, hx, hy), (2.34, 2.34, .176, .206, .15, hx, hy), (2.16, 2.16, .168, .186, .15, hx, hy)], n=2.1)
    band(b, wrap(K, (-80, 80), [(0, 2.44), (.5, 2.40), (1, 2.44)], [(0, 2.30), (.5, 2.225), (1, 2.30)], lambda u, v: .006 + .010 * v), n=10, seed=1, back=True)
    dome = lambda u, v: .012 + .050 * math.sin(math.pi * u) ** .9 * math.sin(math.pi * lerp(.14, .90, v))
    iron(b, wrap(K, (-84, 84), [(0, 2.620), (.2, 2.700), (.5, 2.755), (.8, 2.700), (1, 2.620)], [(0, 2.440), (.2, 2.375), (.5, 2.335), (.8, 2.375), (1, 2.440)], dome), us=linspace(0, 1, 9), vs=[0, .25, .5, .75, 1],
         t=.022, trim=.018, smooth=50, rivets=[(.07, .5), (.93, .5)])
    wk = pl([(0, .004), (.45, .060), (.72, .088), (1, .030)])
    fy = pl([(0, -.302), (.30, -.318), (.60, -.302), (1, -.262)])

    def thorn(u, v):
        q = 2 * u - 1
        return V((hx + q * wk(v), hy + fy(v) + .30 * abs(q) * wk(v) + (.014 if right else 0) * v, lerp(3.010, 2.315, v)))
    plate(b, thorn, us=[0, .25, .5, .75, 1], vs=[0, .25, .5, .72, 1], t=.024, trim=.016, smooth=20)
    odd_bolts(b, [aim(thorn(u, v) + V((0, -.002, 0)), thorn(u, v) + V((0, -1, .1))) for u, v in ((.30, .70), (.70, .70), (.5, .88))], .0125)
    # greave: long ivory shell, flat on the outer flank for the trophy, then three hoops down to the ankle
    N = F.shin_surf()
    ua = lambda a: (a + 98) / 238
    gre = wrap(N, (-98, 140), [(0, 2.30), (ua(-67), 2.40), (ua(0), 2.06), (ua(67), 2.40), (ua(108), 2.36), (1, 2.22)], [(0, 1.390), (ua(0), 1.330), (ua(104), 1.375), (1, 1.390)], ridge(.020, ua(0), .206, .008))
    hit(b, N, *((20, 1.56, .210, .100, 78, 0) if right else (-36, 1.64, .220, .105, 82, 1)))
    hit(b, N, *((206, 1.72, .180, .090, 75, 1) if right else (30, 1.10, .140, .070, 15, 2)))
    low = ((.985, .715, .002, 1), (1.190, .940, .004, 0), (1.400, 1.150, .006, 1))
    for i, (z0, z1, o, iron_) in enumerate(low):
        P = wrap(N, (-138, 146), z0, [(0, z1 + .02), (.25, z1 + .005), (.486, z1 - .015), (.75, z1 + .005), (1, z1 + .02)], lambda u, v, o=o, i=i: o + (.030 if i == 0 else .018) * v ** 1.5)
        if iron_:
            band(b, P, n=16, studs=6, seed=i, back=i == 0)
        else:
            plate(b, P, us=linspace(0, 1, 11), vs=[0, .5, 1], t=.020, trim=.016, sides="LRB", smooth=45, back=False, row="B", pitch=.12, rivet_mat=CU)
    plate(b, gre, us=[ua(a) for a in (-98, -67, -33, 0, 33, 67, 104, 140)], vs=[0, .25, .5, .75, 1], t=.026, trim=.021, smooth=30, row="LRB", pitch=.16, back=False, rivet_mat=CU)
    seat(b, F.seat_leg(), pl([(-.24, .104), (-.13, .158), (.13, .166), (.24, .110)]), (.235, .175), (-.260, -.180), fl=.024, dep=.070, tree=host(N, (10, 170), (1.40, 2.24), .010), sag=.002, back=False, t=.012)
    liner(b, N, (-106, 254), [(0, 2.18), (.108, 2.33), (.294, 2.00), (.48, 2.33), (.60, 2.28), (.78, 2.24), (1, 2.18)], 1.00, -.040, us=[0, .108, .20, .294, .39, .48, .60, .70, .78, .89, 1], vs=3)
    for z_ in (1.93, 1.62, 1.30):
        HL.rib(b, N, z_, -92, 132, -.040, w=.052, h=.015, n=7, mat=ST)
    for a, mat, r in ((-44, CU, .012), (34, GUN, .015)):
        HL.pipe(b, N, [(a, 2.03), (a * 1.1, 1.60), (a, 1.08)], r, -.026, mat=mat)
    HL.cable(b, N, [(-14, 2.05), (-22, 1.66), (-12, 1.14)], .013, -.030, n=2, mat=LE)
    # shin of a drone leg riveted on the ridge, its spurs look down and out: nobody kicks this leg twice
    keel = wrap(N, ((-5.5, -3), (5.5, 3)), 2.02, 1.43, lambda u, v: .040 + .012 * tent(u))
    iron(b, keel, us=[0, .5, 1], vs=[0, .33, .66, 1], t=.020, trim=.010, smooth=20, back=False, rivets=[(.5, .05), (.5, .95)])
    for i, v in enumerate((.20, .45, .70)):
        for k in (-1, 1):
            if right and (i, k) == (1, 1):
                continue
            p = keel(.5 + .34 * k, v)
            claw(b, [p + V((0, .012, 0)), p + V((k * .030, -.022, -.006)), p + V((k * .058, -.036, -.048))], .017 - .002 * i, mat=GUN, up=(0, 0, 1), flat=.6)
    # calf: hind leg of a drone with its barbs, laced to the greave
    iron(b, wrap(N, (146, 256), [(0, 2.20), (.31, 2.32), (1, 2.20)], [(0, 1.36), (.31, 1.30), (1, 1.36)], ridge(.016, .31, .25, .004)), us=[0, .15, .31, .5, .75, 1], vs=[0, .33, .67, 1], t=.024, trim=.018, smooth=35, back=False)
    for i, (z_, L) in enumerate(((2.06, .150), (1.84, .165), (1.62, .140), (1.42, .110))):
        if right and i == 2:                # one barb has gone, its stump is filed flat
            p, q = N(180, z_, .018), N(180, z_, .2)
            knuckle(b, p, q - p, .020, .026, ST, 6)
            continue
        a = 180 + (3 if i % 2 else -3)
        p, n = N(a, z_, .012), (N(a, z_, .2) - N(a, z_)).normalized()
        claw(b, [p - n * .010, p + n * L * .55 + V((0, 0, -.014)), p + n * L + V((0, 0, -.085))], .027, up=(0, 0, 1), flat=.55, mat=IR, n=3)
        knuckle(b, p + n * .006, n, .029, .022, BR, 7)
    GL = wrap(N, (0, 360), 2.3, 1.1, .030)
    for a, v in ((143, .22), (143, .70), (259, .22), (259, .62)):
        latch(b, GL, a / 360, v)
    for z_ in (1.96, 1.50):
        strap(b, wrap(N, (136, 264), z_, z_ - .1, .022), [(q, 0) for q in linspace(0, 1, 7)], .034, buckle=4)
