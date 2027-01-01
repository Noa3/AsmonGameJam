"""Bastion, armour set "Anvil loot" (alt2): broken-off parts of the Forge Colossus, refitted by his own workshop.

The one idea: an anvil on each shoulder, its horn to the outside, bolted on an ivory shoulder plate. Black iron, slag and steel
are the loot and keep their colours; ivory slabs, gold fittings and cloth are the work of the mechanics and take the colours of
the player. The mounting tells the story: bolts that do not match, wedges, weld beads, straps, a mark filed off, chalk numbers,
one claw replaced. Shapes of the enemy come from `blender/enemies/colossus.py` (riveted border, furnace arch, knee wheel,
gusset webs, chain, hook). Skeleton, connector loops and the six trophy seats are those of `bastion.py`. Left-hand parts are
authored, the right side is mirrored. The polygon tools (`work`, `face`, `sheet`, `etch` ...) are those of `bastion_alt1.py`.
"""
import math
import os
import random
import sys

from mathutils import Vector as V

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "enemies"))
import bastion as BA
from aegis import emblems as E
from aegis.geo import MIRROR, R, S, T, aim, bezier, body_surf, lerp, linspace, net, pl, wrap
from aegis.mech import ball_joint, nozzle
from aegis.rig import BASTION as SP, connector
from bastion import (BR, DK, G, GN, IV, armour, bolt, clasp, duct, gauntlet, pad, ram, rib, shield_zone, strut, tear, twice)
from bastion_alt1 import (chip, dent, etch, face, flatten, hem, joint, keep, mould, on, sheet, step, strap, strip, work)
from colossus import chain, hook, rv
from colossus import rib as web

LE, RED, IRON, ST, CHALK, SLAG, TINT = "leather", "cloth_red", "iron", "steel", "bone", "scorched", "temper"
CAST = "gun"                 # solid castings, as on the Colossus; iron carries the rarity rim and turns their undersides blue


# ------------------------------------------------------------------ loot: plates of the Colossus
def loot(b, P, us, vs, studs="", sr=.026, **kw):
    """Plate broken off the Colossus: black iron, broad raised border of the same iron, dome rivets on the border.

    studs: rivet rows like "T5 B7". kw as for armour(); tmat=G is a cut edge that the workshop covered."""
    for k, v in dict(mat=IRON, tmat=IRON, trim=.098, t=.075, rise=.020, rivet_mat=GN, inlay=False).items():
        kw.setdefault(k, v)
    place = armour(b, P, us, vs, **kw)
    w, torn = kw["trim"] * .74, b.pieces[-1].get("armour", False)

    def length(fn):
        q = [fn(i / 10) for i in range(11)]
        return max(sum((p - o).length for o, p in zip(q, q[1:])), 1e-6)
    for row in studs.split():
        side, n = row[0], int(row[1:])
        for i in range(n):
            x = lerp(.05, .95, i / max(n - 1, 1))
            d = w * .5 / length((lambda s: P(x, s)) if side in "TB" else (lambda s: P(s, x)))
            m = place(*{"T": (x, d), "B": (x, 1 - d), "L": (d, x), "R": (1 - d, x)}[side], kw["rise"] if side in kw.get("sides", "LRTB") else 0)
            rv(b, m, sr, GN)
            b.pieces[-1]["armour"] = torn
    return place


def lsheet(b, grid, cols=(), more=(), **kw):
    """loot() on a control net."""
    nu, nv = len(grid[0]), len(grid)
    kw.setdefault("smooth", 12)
    us = sorted({i / (nu - 1) for i in range(nu)} | set(cols))
    vs = sorted({i / (nv - 1) for i in range(nv)} | set(more))
    return keep(b, loot, net(grid), us, vs if len(vs) > 2 else [0, .5, 1], **kw)


# ------------------------------------------------------------------ traces of the workshop
def ribbon(b, rows, nrm, mat, smooth=50, torn=True):
    """Open strip of equal point rows on a surface; faces look along nrm."""
    n = len(rows[0])
    vs = [p for r in rows for p in r]
    fs = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(rows) - 1) for j in range(n - 1)]
    k = len(fs) // 2
    a, c, d = (vs[fs[k][i]] for i in (0, 1, 3))
    if (c - a).cross(d - a).dot(nrm) < 0:
        fs = [f[::-1] for f in fs]
    p = b.add(vs, fs, mat, smooth=smooth)
    p["armour"] = torn
    return p


def weld(b, pts, nrm, r=.019, mat=TINT, gap=.036):
    """Hand-laid weld bead: lumps along pts."""
    pts, nrm = [V(p) for p in pts], [V(n).normalized() for n in nrm]
    L = [0.0]
    for p, q in zip(pts, pts[1:]):
        L.append(L[-1] + (q - p).length)
    n = max(3, round(L[-1] / gap))
    rows = []
    for i in range(n + 1):
        s = L[-1] * i / n
        k = min(next((j for j in range(len(L) - 1) if L[j + 1] >= s - 1e-9), len(L) - 2), len(L) - 2)
        w = (s - L[k]) / max(L[k + 1] - L[k], 1e-9)
        p, nn, d = pts[k].lerp(pts[k + 1], w), nrm[k].lerp(nrm[k + 1], w).normalized(), (pts[k + 1] - pts[k]).normalized()
        sd = nn.cross(d).normalized()
        e = r * (.35 if i in (0, n) else 1.18 if i % 2 else .78)
        rows.append([p - sd * e - nn * .004, p - sd * e * .5 + nn * e * .75, p + sd * e * .5 + nn * e * .75, p + sd * e - nn * .004])
    ribbon(b, rows, nrm[len(nrm) // 2], mat, smooth=35)


def weld_on(b, pl_, uvs, r=.017, mat=TINT):
    weld(b, *on(pl_, uvs), r=r, mat=mat)


def chalk(b, pl_, *strokes, half=.0085):
    """Marks of the mechanics in chalk: each stroke a list of (u, v) on the plate."""
    for s in strokes:
        etch(b, pl_, s, half, mat=CHALK, ridge=False, lift=.0022)


def numerals(b, m, text, h, half=.008, mat=CHALK):
    """Roman figures in the frame m (+Y up, +Z outwards), centred."""
    form = {"I": (.34, [[(0, 0), (0, 1)]]), "V": (.78, [[(-.27, 1), (0, 0), (.27, 1)]]), "X": (.78, [[(-.27, 1), (.27, 0)], [(-.27, 0), (.27, 1)]]), ".": (.3, [[(0, .42), (0, .56)]])}
    if b.matrix.determinant() < 0:                       # readable on the mirrored side as well
        m = m @ MIRROR
    x = -sum(form[c][0] for c in text) * h / 2
    n = m.col[2].xyz
    for c in text:
        w, lines = form[c]
        x += w * h / 2
        for ln in lines:
            strip(b, [m @ V((x + px * h, (py - .5) * h, 0)) for px, py in ln], [n] * len(ln), half, mat=mat, ridge=False, lift=.0022)
        x += w * h / 2


def filed(b, m, rx, ry, seed=0):
    """Place where the mark of the old owner was ground off: bright steel with file strokes, on a flat field."""
    rng = random.Random(seed)
    n = 16
    o = [((rx * rng.uniform(.86, 1.06)) * math.cos(2 * math.pi * i / n), (ry * rng.uniform(.82, 1.08)) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    with b.at(m):
        b.add([(0, 0, .0020)] + [(x, y, .0020) for x, y in o], [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], ST)["armour"] = True
        for i in range(9):
            y = lerp(-.80, .80, i / 8) * ry + rng.uniform(-.06, .06) * ry
            e = rx * math.sqrt(max(0, 1 - (y / ry) ** 2)) * rng.uniform(.45, .85)
            a, k = .22 + rng.uniform(-.05, .05), rng.uniform(-.15, .15) * rx
            strip(b, [V((k - e, y - a * e, 0)), V((k + e, y + a * e, 0))], [V((0, 0, 1))] * 2, .0019, mat=GN, ridge=False, lift=.0032)
        for x, y in ((-.62, .0), (.62, .05), (0, .70)):          # stubs of its rivets
            rv(b, T(x * rx, y * ry, .002), .016, GN)
            b.pieces[-1]["armour"] = True


def odd(b, m, i, k=1.0):
    """Whatever bolt was at hand: hexagon, square, dome, washer and nut, slotted screw."""
    i %= 5
    with b.at(m):
        if i == 0:
            b.lathe([(.036 * k, 0), (.033 * k, .026 * k)], segs=6, mat=G, caps=(False, True), smooth=10)
        elif i == 1:
            b.lathe([(.042 * k, 0), (.038 * k, .030 * k)], segs=4, mat=GN, caps=(False, True), smooth=10)
        elif i == 2:
            b.lathe([(.034 * k, 0), (.029 * k, .014 * k), (0, .022 * k)], segs=7, mat=BR, caps=(False, False), smooth=60)
        elif i == 3:
            b.lathe([(.048 * k, 0), (.046 * k, .008 * k), (.030 * k, .009 * k), (.028 * k, .034 * k)], segs=6, mats=[ST, ST, GN], caps=(False, True), smooth=10)
        else:
            b.lathe([(.034 * k, 0), (.031 * k, .012 * k)], segs=8, mat=ST, caps=(False, True), smooth=10)
            with b.at(R("Z", 37), T(0, 0, .0125 * k)):
                b.box((.056 * k, .009 * k, .003), mat=DK, bevel=0)
    b.pieces[-1]["armour"] = True


def slag(b, pl_, uvs, w, seed=0, hot=False):
    """Cooled run of slag over a plate: a crusty tongue with a thick end, the root may still be warm."""
    rng = random.Random(seed + 11)
    f = pl([(i / (len(uvs) - 1), p[0]) for i, p in enumerate(uvs)]), pl([(i / (len(uvs) - 1), p[1]) for i, p in enumerate(uvs)])
    n = 8
    ms = [pl_(f[0](i / n), f[1](i / n)) for i in range(n + 1)]
    rows, mid = [], []
    for i, m in enumerate(ms):
        nn = m.col[2].xyz
        d = (ms[min(i + 1, n)].translation - ms[max(i - 1, 0)].translation).normalized()
        sd = nn.cross(d).normalized()
        e = w * (1.25, 1.2, .95, .78, .70, .66, .84, .96, .30)[i] * rng.uniform(.88, 1.12)
        h = e * (.45, .55, .55, .5, .55, .65, .85, .85, .3)[i]
        p = m.translation + sd * rng.uniform(-.25, .25) * w
        rows.append([p - sd * e - nn * .004, p - sd * e * .66 + nn * h * .8, p + sd * e * rng.uniform(-.1, .1) + nn * h, p + sd * e * .62 + nn * h * .75, p + sd * e - nn * .004])
        mid.append((rows[-1][2] + nn * .002, sd, nn))
    ribbon(b, rows, ms[n // 2].col[2].xyz, SLAG, smooth=55)
    if hot:
        ribbon(b, [[p - sd * w * k, p + sd * w * k] for (p, sd, nn), k in zip(mid[:5], (.30, .22, .26, .14, .02))], mid[2][2], "coal")


def drip(b, p, L, r, seed=0):
    """Hanging drop of slag below an edge."""
    k = random.Random(seed).uniform(.85, 1.15)
    with b.at(T(*p)):
        b.lathe([(0, -L), (r * .62 * k, -L * .90), (r * .42, -L * .66), (r * .60 * k, -L * .30), (r * 1.25, .012)], segs=6, mat=SLAG, caps=(False, True), smooth=60)


def wedge(b, m, L=.20, w=.10, h=.060, mat=ST):
    """Steel wedge: driven along +X of m, thick end outside, +Z up."""
    with b.at(m, T(0, w / 2, 0), R("X", 90)):
        b.prism([(0, 0), (L, 0), (L, h), (0, .010)], w, mat=mat, bevel=.004)


def tongue(b, pts, half=.060, t=.020, mat=GN, bolts=(), seed=0):
    """Hand-made bracket: flat iron bent along [(point, normal)], odd bolts at the listed indices."""
    strap(b, [p for p, _ in pts], [n for _, n in pts], half, t, mat=mat)
    for j, i in enumerate(bolts):
        p, n = V(pts[i][0]), V(pts[i][1]).normalized()
        odd(b, aim(p + n * t, p + n * (t + 1), up=(.1, .2, 1)), seed + j, .82)


def hoop(b, surf, a0, a1, prof, mat=G, n=16, smooth=30):
    """Moulding round a body surface; prof [(z, off)] from top to bottom."""
    k = len(prof) - 1
    at = lambda u, v: surf(lerp(a0, a1, u), *[pl([(i / k, p[q]) for i, p in enumerate(prof)])(v) for q in (0, 1)])
    b.plate(at, us=n + 1, vs=[i / k for i in range(k + 1)], t=.012, mat=mat, bevel=0, back=False, walls="LR", smooth=smooth)
    b.pieces[-1]["armour"] = True


def cast(b):
    """The last piece is a solid casting: worn like a plate, never torn."""
    if b.pieces:                  # check_insideout.py calls every one-argument function on an empty Build
        b.pieces[-1]["expose"] = .99


def block(b, surf, n, rows, mats, bevel=.007, caps=(True, True), smooth=12):
    """Solid over the plan of a work with n corners: rows [(z, offset), ...] from bottom to top."""
    b.loft([[surf(t, z, o) for t in range(n)] for z, o in rows], mats=mats, bevel=bevel, caps=caps, smooth=smooth)
    cast(b)


def mud(b, pts, h=.05, seed=0):
    """Dried earth on a vertical edge: closed plan pts [(x, y)], jagged upper rim."""
    rng = random.Random(seed)
    rows = []
    P = [V(p) for p in pts]
    for a, c in zip(P, P[1:] + P[:1]):
        k = max(1, round((c - a).length / .11))
        for i in range(k):
            p = a.lerp(c, i / k)
            rows.append([V((p.x, p.y, .004)), V((p.x, p.y, h * rng.uniform(.25, 1.0)))])
    rows.append(rows[0])
    c = sum(P, V((0, 0))) / len(P)
    ribbon(b, rows, (rows[len(rows) // 2][0] - V((c.x, c.y, 0))), "mud", smooth=60)


def knee_wheel(b, m, r, broken=False):
    """Wheel of the knee of the Colossus, now a boss: brass tyre, dark spokes, hub with its nut. +Z of m outwards."""
    with b.at(m):
        b.lathe([(r * .98, -.06), (r, .020), (r * .95, .042), (r * .77, .042), (r * .73, .012)], segs=20, mats=[GN, BR, BR, BR], caps=(False, False), smooth=30)
        b.lathe([(r * .75, .010), (0, .010)], segs=14, mat=DK, caps=(False, False))
        for i in range(6):
            if broken and i == 4:
                continue
            with b.at(R("Z", 60 * i + 12), T(r * .50, 0, .022)):
                b.box((r * .56, r * .20, .030), mat=GN, bevel=0, taper=(1, .7))
        b.lathe([(r * .36, .012), (r * .36, .058), (r * .28, .072), (r * .20, .072)], segs=12, mat=BR, caps=(False, True), smooth=25)
        b.lathe([(r * .20, .070), (r * .18, .112)], segs=6, mat=ST, caps=(False, True), smooth=10)
        for i in range(6):
            a = math.radians(60 * i + 42)
            rv(b, T(r * .86 * math.cos(a), r * .86 * math.sin(a), .042), .017, GN)
        if broken:                                   # the tyre was cracked: a clamp of the workshop holds it
            with b.at(R("Z", 252), T(r * .87, 0, .020)):
                b.box((r * .40, .085, .070), mat=G, bevel=.006)
                for s in (-1, 1):
                    bolt(b, T(s * r * .11, 0, .035), .014, BR)


# ------------------------------------------------------------------ helm
def helm(b):
    H = body_surf([(7.42, 7.42, .285, .32, .31), (7.66, 7.66, .345, .37, .38), (7.90, 7.90, .355, .375, .405), (8.08, 8.08, .325, .340, .375), (8.20, 8.20, .250, .265, .295),
                   (8.262, 8.262, .140, .145, .170), (8.278, 8.278, .02, .02, .02)], n=2.9)
    sy = lambda o: [(-x, y) for x, y in o] + [(x, y) for x, y in reversed(o)]
    M = work([(8.13, sy([(.395, -.05), (.345, -.33), (.155, -.475)])), (7.92, sy([(.435, -.05), (.388, -.37), (.180, -.548)])), (7.70, sy([(.430, -.05), (.388, -.378), (.185, -.580)])),
              (7.50, sy([(.360, -.09), (.312, -.335), (.150, -.520)])), (7.36, sy([(.270, -.15), (.235, -.285), (.108, -.430)]))], closed=False)
    with b.bone("neck"):
        connector(b, SP, "neck", "part")
        with b.at(T(0, .036, 0)):
            b.lathe([(.266, 7.15), (.225, 7.21), (.210, 7.58)], segs=18, mat=DK, caps=(False, False))
            for i in range(4):
                z = 7.225 + i * .066
                b.lathe([(.216, z), (.250, z + .014), (.250, z + .034), (.216, z + .048)], segs=18, mat="rubber", caps=(False, False))

        def side():
            b.hose([(.235, -.05, 7.17), (.272, -.10, 7.32), (.215, -.19, 7.48)], .028, segs=7, mat=BR, n=5)
            b.piston((.17, .25, 7.16), (.185, .22, 7.52), r=.032, segs=10)
        twice(b, side)
    with b.bone("head"):
        with b.hidden():
            b.loft([[H(a, z, -.055) for a in range(0, 360, 20)] for z in (7.44, 7.66, 7.90, 8.08, 8.20)], mat=DK)
        rib(b, H, 7.76, 62, 298, -.054, w=.06, h=.018, n=8)
        rib(b, H, 8.05, 64, 296, -.054, w=.05, h=.018, n=8)
        for a in (70, 118, 242, 290):
            duct(b, H, [(a, 7.62), (a + 8, 7.86), (a - 4, 8.14)], .016, -.048, mat=BR, segs=5)
        for a in (94, 148, 205, 268):
            duct(b, H, [(a, 7.60), (a + 6, 7.86), (a, 8.15)], .014, -.046, segs=5)
        tear(b, H, 240, 7.96, .20, .13, 35, 1)
        tear(b, H, 104, 8.06, .19, .12, -25, 3)

        # skull of the Colossus: two riveted halves and the strap between them
        def side():
            keep(b, loot, wrap(H, (40, 178), 8.262, [(0, 7.74), (.35, 7.62), (1, 7.58)], .004), [0, .17, .34, .5, .67, .84, 1], [0, .22, .5, 1], studs="B8 R5", sr=.018, t=.045, trim=.064, rise=.012,
                 sides="LRB", smooth=42, back=False)
        twice(b, side)
        z_ = (8.24, 8.12, 7.96, 7.78, 7.60)
        strap(b, [H(180, z, .010) for z in z_], [H(180, z, .1) - H(180, z, 0) for z in z_], .046, .016, mat=GN)
        for z in (8.05, 7.87, 7.68):
            rv(b, aim(H(180, z, .026), H(180, z, 1)), .017, BR)

        # a hole at the back of the skull, closed by the workshop
        sk = keep(b, armour, wrap(H, (192, 246), [(0, 8.10), (1, 8.07)], [(0, 7.80), (1, 7.84)], .020), [0, .33, .67, 1], [0, .5, 1], t=.030, trim=.030, smooth=40, back=False)
        for i, uv in enumerate(((.12, .16), (.88, .16), (.12, .84), (.88, .84), (.5, .15), (.5, .85))):
            odd(b, sk(*uv), i + 1, .52)

        # smith's mask: brow, slit, face plate; flat facets, hinged at the temples
        b.plate(lambda u, v: M(lerp(.05, 4.95, u), lerp(7.94, 7.77, v), -.050), us=[0, .194, .398, .602, .806, 1], vs=2, t=.01, mat="rubber", bevel=0, back=False)
        br = face(b, M, .05, 4.95, [(0, 8.03), (.194, 8.125), (.806, 8.125), (1, 8.03)], 7.902, t=.046, trim=.030, bevel=.006, rivets=[(.06, .52), (.94, .52), (.245, .30), (.755, .30)], rivet_r=.014)
        lo = face(b, M, .05, 4.95, 7.812, [(0, 7.66), (.194, 7.535), (.398, 7.385), (.602, 7.385), (.806, 7.535), (1, 7.66)], zs=(7.70,), t=.046, trim=.032, bevel=.006,
                  rivets=[(.05, .32), (.95, .32), (.225, .78), (.775, .78)], rivet_r=.014)
        mould(b, M, .05, 4.95, [(7.936, .004), (7.930, .026), (7.892, .028), (7.884, -.030)])
        mould(b, M, .05, 4.95, [(7.830, -.030), (7.822, .028), (7.786, .026), (7.780, .004)])
        for s in (-1, 1):                         # eyes: two hot strips in the slit, lower at the nose
            t_ = lambda u, s=s: 2.5 + s * lerp(.15, 1.18, u if s > 0 else 1 - u)
            b.plate(lambda u, v, s=s: M(t_(u), lerp(lerp(7.868, 7.886, abs(t_(u) - 2.5)), lerp(7.832, 7.842, abs(t_(u) - 2.5)), v), -.030),
                    us=[0, .34 if s > 0 else .66, 1], vs=2, t=.01, mat="glow", bevel=0, back=False)
            with b.at(aim(M(2.5 + s * .5, 7.857, -.02), M(2.5 + s * .5, 7.857, .5), up=(0, 0, 1))):
                b.box((.022, .085, .050), mat=GN, bevel=.004)
        for i in range(5):                        # breath: slots like the mouth of the Colossus
            with b.at(lo(.5 + (i - 2) * .036, .42 + .03 * abs(i - 2), .001)):
                b.box((.034, .190 - .024 * abs(i - 2), .010), mat=GN, bevel=0)
                with b.at(T(0, 0, .004)):
                    b.box((.019, .168 - .024 * abs(i - 2), .006), mat="rubber", bevel=0)
        for s in (-1, 1):
            joint(b, lo, [(.5 + s * .31, .12), (.5 + s * .31, .84)], .0045)
        weld_on(b, lo, [(.262, .965), (.300, .74), (.268, .52), (.300, .30)], .013)       # crack, closed by hand
        chalk(b, br, [(.455, .76), (.475, .30)], [(.495, .76), (.515, .30)], half=.006)

        def side():
            # hinge drum with its thumb nut, the arm that carries the mask
            with b.at(T(.350, -.015, 7.925) @ R("Y", 90)):
                b.lathe([(.125, -.03), (.125, .072), (.108, .090), (.082, .090), (.078, .070), (.050, .070), (.044, .104)], segs=16, mats=[GN, G, G, G, DK, BR], caps=(False, True), smooth=25)
                with b.at(R("Z", 24), T(0, 0, .112)):
                    b.box((.130, .026, .030), mat=BR, bevel=.005, taper=(.8, 1))
            strap(b, [(.452, -.05, 7.925), (.458, -.20, 7.930), (.420, -.345, 7.935)], [(1, 0, 0), (1, -.1, 0), (.9, -.4, 0)], .030, .016, mat=GN)
        twice(b, side)
        # leather neck guard: three lames, studs, stitched hem; it runs inside the collar
        K = body_surf([(7.70, 7.70, .372, .36, .412), (7.56, 7.56, .384, .37, .416), (7.41, 7.41, .392, .37, .420)], n=2.7)
        for z0, z1, o in ((7.70, 7.580, .000), (7.62, 7.505, .006), (7.545, 7.430, .012)):
            b.plate(wrap(K, (74, 286), z0, [(0, z1 + .03), (.5, z1), (1, z1 + .03)], lambda u, v, o=o: o + .010 * v), us=13, vs=2, t=.018, mat=LE, back_mat=LE, bevel=0, smooth=60)
            b.tube([K(a, z1 + .012 + .03 * abs(a - 180) / 106, o + .014) for a in range(78, 283, 12)], .010, segs=4, mat=LE)
            for a in range(88, 273, 23):
                rv(b, aim(K(a, z1 + .050, o + .010), K(a, z1 + .050, 1)), .014, BR)

        # hammer head across the crown: flat face on the right, cross peen on the left, strapped to the skull
        zc = 8.430
        og = lambda x, h, d, c: [V((x, yy, zc + zz)) for yy, zz in ((-d, -h + c), (-d + c, -h), (d - c, -h), (d, -h + c), (d, h - c), (d - c, h), (-d + c, h), (-d, h - c))]
        b.loft([og(-.640, .150, .150, .050), og(-.615, .178, .178, .060), og(-.500, .178, .178, .060), og(-.440, .132, .135, .045), og(-.185, .130, .135, .045), og(-.140, .168, .180, .045),
                og(.140, .168, .180, .045), og(.185, .130, .135, .045), og(.390, .100, .150, .030), og(.590, .030, .168, .012), og(.625, .012, .160, .005)],
               mats=[ST, ST, IRON, IRON, IRON, IRON, IRON, IRON, IRON, ST], bevel=.007, smooth=16)
        with b.at(T(0, .005, 8.255)):
            b.box((.33, .40, .050), mat=LE, bevel=.010)
        for s in (-1, 1):
            p = [((s * .300, -.262, 8.045), (0, -1, .15)), ((s * .300, -.205, 8.235), (0, -1, .35)), ((s * .300, -.150, 8.380), (0, -1, .1)), ((s * .300, -.140, 8.505), (0, -1, .5)), ((s * .300, -.085, 8.568), (0, -.4, 1)),
                 ((s * .300, .085, 8.568), (0, .4, 1)), ((s * .300, .140, 8.505), (0, 1, .5)), ((s * .300, .150, 8.380), (0, 1, .1)), ((s * .300, .235, 8.235), (0, 1, .35)), ((s * .300, .295, 8.045), (0, 1, .15))]
            tongue(b, p, .034, .016, mat=G, bolts=(0, 9), seed=1 + s)
            with b.at(T(s * .300, -.162, 8.440)):
                b.box((.090, .030, .070), mat=BR, bevel=.005)
        # eye with the broken handle, its wedge and a favour of red cloth
        rng = random.Random(4)
        n = 10
        top = [8.850 + .060 * math.cos(2 * math.pi * i / n) + rng.uniform(-.050, .075) for i in range(n)]

        def shaft(u, v, k=1.0):                   # u runs along the grain
            a, i = 2 * math.pi * v, v * n
            z = lerp(8.590, lerp(top[int(i) % n], top[(int(i) + 1) % n], i % 1), u)
            return V((lerp(.078, .070, u) * k * math.cos(a), lerp(.104, .096, u) * k * math.sin(a), z))
        b.plate(shaft, us=[0, .45, 1], vs=n + 1, t=.030, mat="wood", back_mat="wood", bevel=0, walls="R", smooth=40)
        b.add([shaft(.62, i / n, .9) for i in range(n)], [list(range(n))], "wood")
        b.lathe([(.100, 8.586), (.112, 8.592), (.108, 8.616), (.084, 8.622)], segs=10, mat=GN, caps=(False, False), smooth=20)
        b.lathe([(.082, 8.640), (.106, 8.650), (.110, 8.685), (.080, 8.700)], segs=9, mat=RED, caps=(False, False), smooth=70)
        with b.at(T(-.02, .100, 8.668)):
            b.box((.060, .050, .060), mat=RED, bevel=.012)
        for s, L, dz in ((-1, .62, -.20), (1, .48, -.30)):
            f = lambda u, s=s, L=L, dz=dz: V((-.02 + s * .05 + s * .16 * u + .05 * math.sin(u * 7 + s), .115 + L * u, 8.668 + .05 * math.sin(u * 5.5 + s) + dz * u * u))
            b.plate(lambda u, v, f=f: f(v) + V((lerp(-.5, .5, u) * (.055 + .07 * v), 0, .012 * math.sin(u * 3 + v * 9))), us=3, vs=[0, .17, .34, .5, .67, .84, 1], t=.007, mat=RED, back_mat=RED, bevel=0, smooth=70, inlay=False)
        for x, y0, y1 in ((-.560, -.10, .03), (-.545, .02, .12), (-.07, -.10, .05)):      # scars of the anvil on the hammer
            strip(b, [V((x, y0, zc + (.178 if x < -.5 else .168))), V((x + .05, y1, zc + (.178 if x < -.5 else .168)))], [V((0, 0, 1))] * 2, .006, mat=GN, ridge=False, lift=.0025)
        numerals(b, aim((0, -.180, zc), (0, -1, zc), up=(0, 0, 1)), "XIII", .085, .0055, mat=ST)


# ------------------------------------------------------------------ torso
def furnace_arch(b, hw, rise, zc, z0, w, n=10):
    """Arch of the furnace door of the Colossus as a gold frame: legs and a low arc, bolts on the crest."""
    fy = pl([(z0, -.872), (zc, -.925), (zc + rise + w, -.800)])
    path = [(-1, 0, z0), (-1, 0, lerp(z0, zc, .5))] + [(-math.cos(math.pi * i / n), math.sin(math.pi * i / n), zc) for i in range(n + 1)] + [(1, 0, lerp(z0, zc, .5)), (1, 0, z0)]
    rings, crest = [], []
    for c, s, z in path:
        at = lambda k, dy: V(((hw + k) * c, fy(z + (rise + k) * s) + dy, z + (rise + k) * s))
        rings.append([at(0, .17), at(0, .012), at(w * .22, -.016), at(w * .78, -.016), at(w, .012), at(w, .17)])
        crest.append(at(w * .5, -.016))
    b.loft(rings[::-1], mat=G, caps=(False, False), smooth=18)
    for i, p in enumerate(crest):
        if i not in (1, len(crest) - 2):
            rv(b, aim(p, p + V((0, -1, 0))), .021, GN)


def tongs(b, x, y0, y1, z0, z1):
    """Fire tongs on a hook of the belt, lying on the leather apron."""
    L = z0 - z1
    at = lambda px, k, dy=0.0: V((x + px, lerp(y0, y1, k) - .030 + dy, z0 - L * k))
    for s in (-1, 1):
        d = -.012 * s
        b.tube([at(s * .018, .00, d), at(s * .062, .07, d), at(s * .060, .17, d), at(0, .27, d), at(-s * .055, .55, d), at(-s * .085, 1.0, d)], [.013, .018, .020, .022, .016, .014], segs=6, mat=ST)
    p = at(0, .27, -.030)

    rv(b, aim(p, p + V((0, -1, 0))), .026, BR)


def torso(b):
    C, W_, Hp = BA.chest_surf(), BA.waist_surf(), BA.hip_surf()
    # ---- chest
    with b.bone("spine_upper"):
        connector(b, SP, "neck", "torso")
        with b.hidden():
            b.loft([[C(a, s, -.08) if not (-40 < ((a + 180) % 360 - 180) < 40 and s > 6.1) else C(a, s, -.34)
                     for a in range(0, 360, 15)] for s in (5.95, 6.12, 6.35, 6.6, 6.85, 7.05, 7.17)], mat=DK)
        for z_, a0, a1 in ((6.20, 26, 86), (6.48, 24, 90), (6.72, 24, 88), (6.95, 22, 80)):
            for s in (-1, 1):
                rib(b, C, z_, s * a0, s * a1, -.072, w=.085, h=.030, n=5)
        for s in (-1, 1):
            duct(b, C, [(s * 33, 6.46), (s * 35, 6.70), (s * 31, 7.02)], .030, -.058, mat=BR)
            duct(b, C, [(s * 47, 6.10), (s * 52, 6.50), (s * 45, 7.00)], .024, -.052)
            ram(b, C(s * 68, 6.14, -.060), C(s * 66, 6.66, -.056), .034)
            duct(b, C, [(s * 78, 6.24), (s * 76, 6.55), (s * 79, 6.92)], .026, -.056, mat="copper")
            duct(b, C, [(s * 100, 6.22), (s * 104, 6.50), (s * 100, 6.80)], .028, -.058, mat=BR)
            for z_ in (6.42, 6.72):
                rib(b, C, z_, s * 94, s * 174, -.072, w=.080, h=.028, n=6)
            duct(b, C, [(s * 140, 6.30), (s * 144, 6.60), (s * 138, 6.96)], .030, -.060, mat=BR)
            duct(b, C, [(s * 154, 6.28), (s * 158, 6.60), (s * 152, 7.00)], .022, -.054)
        b.wound(aim((-.70, -.86, 6.46), (-.92, -1.5, 6.40), up=(0, 0, 1)), .27, .16, rot=48, late=0)
        tear(b, C, -152, 6.66, .28, .17, -35, 1)
        b.wound(aim((.86, -.72, 6.40), (1.25, -1.3, 6.3), up=(0, 0, 1)), .21, .13, rot=-55, late=2)
        # the two slabs beside the furnace: an ivory one of the workshop on the right, a torn iron one of the Colossus on the left
        grid = flatten([[(.500, -.735, 7.060), (.745, -.650, 7.035), (.965, -.430, 6.930)], [(.500, -.895, 6.660), (.775, -.825, 6.650), (1.080, -.520, 6.600)],
                        [(.500, -.850, 6.235), (.735, -.775, 6.170), (.965, -.480, 6.200)]], 1, 1)
        flip = [[V((-p.x, p.y, p.z)) for p in reversed(r)] for r in grid]
        iv = sheet(b, flip, more=(.25, .75), t=.095, trim=.056, rise=.026, rows="T3 B4", rivet_r=.022, back=False, bevel=.006)
        for i, uv in enumerate(((.11, .28), (.11, .74), (.89, .30), (.89, .70))):
            odd(b, iv(*uv), i, 1.1)
        ir = lsheet(b, grid, more=(.25, .75), t=.095, trim=.120, studs="T4 B4 R4", sr=.030, back=False, bevel=.006)
        filed(b, ir(.27, .30), .115, .085, 3)
        # the iron slab was torn on its outer side: an ivory plate closes it, riveted and welded
        pt = step(b, ir, .42, 1.03, [(0, .60), (1, .47)], [(0, 1.02), (1, 1.02)], off=.034, t=.045, trim=.036)
        for i, uv in enumerate(((.10, .18), (.44, .18), (.90, .18), (.10, .84), (.46, .84), (.90, .84))):
            odd(b, pt(*uv), i + 1, .72)
        weld_on(b, ir, [(.395, .97), (.395, .72), (.41, .585), (.70, .52), (.96, .45)], .017)
        chalk(b, iv, [(.36, .20), (.40, .34)], [(.40, .20), (.36, .34)], [(.44, .20), (.44, .34)], [(.48, .20), (.48, .34)])
        chalk(b, ir, [(.14, .58), (.14, .76)], [(.10, .70), (.14, .77), (.18, .70)])
        dent(b, iv, .30, .72, .085, depth=.024, seed=3, cracks=6)
        chip(b, iv, "B", .36, .12, 2)
        chip(b, iv, "L", .62, .10, 4)
        slag(b, iv, [(.985, .16), (.90, .24), (.86, .42), (.80, .55)], .050, 2)
        slag(b, ir, [(.02, .06), (.07, .18), (.09, .36), (.12, .47)], .046, 5, hot=True)

        def side():
            # shoulder yoke: drum, ribbed seat and a strut
            b.cyl((.62, .04, 6.70), (1.25, .04, 6.70), .285, segs=20, mat=DK)
            with b.at(T(0, .04, 6.70) @ R("Y", 90)):
                b.lathe([(.30, .88), (.43, .90), (.46, .93), (.46, .99), (.37, 1.00), (.37, 1.04), (.45, 1.05), (.45, 1.11), (.36, 1.13)], segs=18,
                        mats=[DK, DK, GN, DK, DK, GN, GN, DK], caps=(False, False))
            b.piston((.60, -.38, 6.36), (1.20, -.20, 6.56), r=.048)
            b.cyl((1.10, .04, 6.98), (1.10, .04, 7.10), .135, segs=10, mat=GN, bevel=0)
            # cheek of the furnace: iron between arch and slab
            b.plate(net([[(.43, -.640, 7.10), (.52, -.690, 7.07)], [(.43, -.800, 6.66), (.52, -.865, 6.66)], [(.43, -.760, 6.20), (.52, -.815, 6.22)]]), us=2, vs=3, t=.03, mat=GN, bevel=0, back=False, smooth=12)
            # flank: lames of the Colossus
            for i, (zt, zb, o) in enumerate(((6.86, 6.60, .016), (6.64, 6.38, .002), (6.42, 6.12, -.012))):
                keep(b, loot, wrap(C, (82, 127), zt, zb, o), [0, .33, .67, 1], [0, .5, 1], studs="B4", sr=.020, t=.045, trim=.070, rise=.014, sides="B", back=False, smooth=30)
            # plate between collar and shoulder
            lsheet(b, [[(.46, -.24, 7.200), (.49, .04, 7.255), (.46, .28, 7.230)], [(.70, -.30, 7.110), (.74, .04, 7.150), (.70, .31, 7.130)], [(.91, -.28, 7.010), (.95, .04, 7.040), (.91, .29, 7.030)]],
                   t=.044, trim=.070, studs="L3 R3", sr=.020, back=False)
            # collar: low enough that the mask turns above it
            K = body_surf([(7.10, 7.10, .47, .42, .43, 0, .04), (7.56, 7.56, .53, .47, .50, 0, .05)], n=2.6)
            keep(b, armour, wrap(K, (31, 174), [(0, 7.31), (.16, 7.37), (.50, 7.43), (.8, 7.45), (1, 7.42)], [(0, 7.14), (1, 7.11)]), [0, .16, .33, .5, .66, .82, 1], [0, .5, 1],
                 t=.050, trim=.036, sides="TLR", rivets=[(.09, .58), (.30, .58), (.50, .58), (.70, .58), (.90, .58)], rivet_r=.018, smooth=28)
            # shelf between collar and back slab: nobody looks into the chest from above
            b.plate(net([[(.52, .27, 7.150), (.36, .46, 7.150), (.01, .54, 7.150)], [(.915, .42, 7.000), (.56, .69, 7.080), (.01, .72, 7.125)]]), us=3, vs=2, t=.03, mat=IRON, bevel=0, back=False, walls="", smooth=12)
            # back: one ivory slab on each side, smooth, two bolt rows
            bp = sheet(b, [[(.930, .500, 6.95), (.560, .700, 7.06), (.100, .700, 7.11)], [(1.010, .520, 6.56), (.600, .795, 6.60), (.120, .790, 6.62)],
                           [(.800, .520, 6.24), (.480, .700, 6.14), (.090, .705, 6.06)]], t=.050, trim=.044, rows="T4 B4", back=False)
            step(b, bp, .10, .46, [(0, .20), (.5, .14), (1, .14)], [(0, .78), (1, .84)], off=.014)
            joint(b, bp, [(.55, .08), (.55, .5), (.55, .92)], .006)
            # chest exhaust below the slab, pointing down
            p, d = V(SP.thrusters["thruster_chest_L"][0]), V(SP.thrusters["thruster_chest_L"][1]).normalized()
            with b.at(T(*p), S(1.35)):
                nozzle(b, aim(d * -.155, (0, 0, 0)), .098, .155, segs=12)
            b.cyl(p - d * .24, p - d * .42, .105, .15, segs=12, mat=GN, bevel=0)
            # main nozzle on the back: a cast iron housing with a gold lip, heat colours round the bell
            p, d = V(SP.thrusters["thruster_back_L"][0]), V(SP.thrusters["thruster_back_L"][1]).normalized()
            with b.at(T(*p), S(2.15)):
                o = V((0, 0, 0))
                nozzle(b, aim(d * -.13, o), .112, .235, segs=14)
                with b.at(aim(d * -.13, o)):
                    b.lathe([(.080, -.050), (.097, -.045), (.097, -.020), (.080, -.015)], segs=14, mat=TINT, caps=(False, False), smooth=20)
                    for q in (-1, 1):
                        b.piston((q * .108, .01, -.17), (q * .116, .01, .085), r=.0135, segs=6)
                hs = net([[(-.190, -.205, .345), (-.060, -.165, .375), (.085, -.255, .335)], [(-.188, -.040, .235), (-.050, .030, .260), (.098, -.085, .225)], [(-.140, .030, .120), (-.022, .070, .095), (.100, -.020, .110)]])
                h_ = b.plate(hs, us=[0, .5, 1], vs=[0, .25, .5, .75, 1], t=.026, trim=.019, bevel=.004, flip=True, smooth=12, rivets=[(.16, .14), (.84, .14), (.16, .5), (.84, .5)], rivet_r=.010, rivet_mat=GN)
                for q in (-1, 1):
                    for v in (.70, .80):
                        with b.at(h_(.5 + q * .24, v)):
                            b.box((.070, .009, .010), mat="rubber", bevel=0)
                b.plate(lambda u, v: hs(lerp(.10, .90, u), lerp(.885, 1.05, v)) + V((0, .004, 0)), us=[0, .5, 1], vs=2, t=.012, mat=TINT, bevel=0, flip=True, back=False, smooth=12)
        twice(b, side)
        # furnace arch round the crystal, its sill with the last drops
        furnace_arch(b, .392, .345, 6.700, 6.250, .100)
        with b.at(T(0, -.825, 6.232)):
            b.box((1.02, .200, .066), mat=GN, bevel=.010)
        for x in (-.455, .455):
            with b.at(T(x, -.850, 6.235)):
                b.box((.090, .210, .110), mat=G, bevel=.008)
                odd(b, T(0, -.105, 0) @ R("X", 90), 1 if x < 0 else 3, .8)
        for x, L, r, s in ((-.525, .20, .034, 1), (-.575, .11, .024, 2), (.530, .15, .030, 3)):
            drip(b, (x, -.840, 6.240), L, r, s)
        # throat plate
        th = sheet(b, [[(-.325, -.485, 7.325), (0, -.530, 7.285), (.325, -.485, 7.325)], [(-.335, -.590, 7.115), (0, -.630, 7.060), (.335, -.590, 7.115)]], more=(.5,), t=.044, trim=.032,
                   rivets=[(.10, .5), (.90, .5)])
        joint(b, th, [(.25, .12), (.25, .88)], .005)
        joint(b, th, [(.75, .12), (.75, .88)], .005)
        # spine: guide rail of the press over the joint of the two slabs; cape yoke; the back stays free of tanks and pipes
        lsheet(b, [[(.120, .690, 7.15), (0, .740, 7.17), (-.120, .690, 7.15)], [(.185, .795, 6.72), (0, .860, 6.72), (-.185, .795, 6.72)],
                   [(.150, .760, 6.36), (0, .825, 6.36), (-.150, .760, 6.36)], [(.090, .665, 5.99), (0, .700, 5.97), (-.090, .665, 5.99)]], t=.050, trim=.064, studs="L6 R6", sr=.022, back=False)
        yoke = net([[(.50, .60, 7.125), (.24, .735, 7.135), (0, .785, 7.14), (-.24, .735, 7.135), (-.50, .60, 7.125)],
                    [(.48, .665, 6.975), (.24, .800, 6.965), (0, .850, 6.935), (-.24, .800, 6.965), (-.48, .665, 6.975)]])
        armour(b, yoke, us=[0, .25, .5, .75, 1], vs=2, trim=0, mat=G, rivets=[(.06, .5), (.25, .5), (.75, .5), (.94, .5)], rivet_mat=BR)
        # cape clasp on the left collarbone: a disc with a small anvil
        with b.at(aim((.735, -.590, 7.050), (.79, -.94, 7.22)), S(2.25)):
            b.lathe([(.070, -.05), (.078, 0), (.078, .012), (.066, .022), (.058, .012), (0, .012)], segs=18, mat=G, caps=(False, False))
            b.prism([(-.022, -.030), (.022, -.030), (.022, -.020), (.011, -.012), (.011, .004), (.020, .010), (.052, .020), (.024, .026), (-.034, .026), (-.034, .012), (-.011, .004), (-.011, -.012), (-.022, -.020)],
                    .018, mat=BR, bevel=.0012, back=False)
    # ---- hatch with the Aether crystal: the old furnace door
    with b.bone("hatch"):
        lsheet(b, [[(-.370, -.700, 7.03), (0, -.720, 7.05), (.370, -.700, 7.03)], [(-.385, -.800, 6.645), (0, -.815, 6.645), (.385, -.800, 6.645)], [(-.385, -.770, 6.262), (0, -.785, 6.262), (.385, -.770, 6.262)]],
               t=.05, trim=.060, studs="L4 R4", sr=.018, back=False)
        pts = lambda x, zt, zb, ys, yt, yb: [V((0, yt, zt)), V((-x, ys, 6.64)), V((0, yb, zb)), V((x, ys, 6.64))]
        BA.kite(b, pts(.200, 6.970, 6.350, -.915, -.850, -.880), pts(.290, 7.075, 6.245, -.870, -.700, -.765), pts(.245, 7.030, 6.295, -.915, -.790, -.850), .050)
        with b.at(T(0, -.880, 6.66) @ R("X", 87)):
            b.gem(.39, .615, .115)

        def side():
            b.cyl((.10, -.545, 7.105), (.27, -.520, 7.105), .042, segs=10, mat=G, bevel=.008)
            for z_, x0 in ((6.80, .215), (6.48, .205)):            # bars of the grate hold the frame
                b.cyl((x0, -.868, z_), (.400, -.868, z_ + .02 * (1 if z_ > 6.6 else -1)), .022, segs=6, mat=GN, bevel=0)
        twice(b, side)
    # ---- plackart: the free seat on the belly, on a slab of loot, carried by the chest
    with b.bone("spine_upper"):
        shield_zone(b, (0, -.80, 5.86), (0, -1, 0), .36, .30)
        shield_zone(b, (0, -.90, 6.62), (0, -1, 0), .34, .40)
        be = lsheet(b, [[(-.440, -.600, 6.195), (-.300, -.740, 6.195), (.300, -.740, 6.195), (.440, -.600, 6.195)], [(-.560, -.655, 6.040), (-.335, -.811, 6.080), (.335, -.811, 6.080), (.560, -.655, 6.040)],
                        [(-.540, -.690, 5.640), (-.335, -.831, 5.580), (.335, -.831, 5.580), (.540, -.690, 5.640)], [(-.36, -.690, 5.490), (-.260, -.775, 5.470), (.260, -.775, 5.470), (.36, -.690, 5.490)]],
                    t=.056, trim=.050, tmat=G, rise=.014, back=False)
        for i, uv in enumerate(((.17, .28), (.83, .28), (.17, .66), (.83, .66))):
            odd(b, be(*uv), i + 2, .85)
        pad(b, BA.torso_field(), t=.040, trim=.026, back=False)
        for s in (-1, 1):
            b.cyl((s * .30, -.50, 6.16), (s * .33, -.66, 6.06), .040, segs=8, mat=GN, bevel=0)
    # ---- abdomen: padded leather, belly lames of the Colossus on the flanks
    with b.bone("spine_lower"):
        with b.hidden():
            b.loft([[W_(a, s, -.045) for a in range(0, 360, 20)] for s in (5.24, 5.70, 6.13)], mat="rubber")
        b.loft([[W_(a, s, o) for a in range(0, 360, 15)] for s, o in ((5.44, .0), (5.52, .022), (5.60, .0), (5.68, .022), (5.76, .0), (5.84, .022), (5.92, .0), (6.00, .022), (6.10, .0))], mat=LE, caps=(False, False), smooth=70)

        def side():
            b.piston((.435, -.470, 5.50), (.545, -.520, 6.05), r=.040)
            b.hose([(.50, .36, 5.40), (.64, .42, 5.72), (.56, .46, 6.06)], .046, segs=7, mat="rubber", ribs=.115, n=5)
            for i, (zt, zb, o) in enumerate(((6.12, 5.90, .046), (5.94, 5.70, .038), (5.74, 5.50, .030))):
                mine = i == 1                                          # one lame on each side is new
                keep(b, armour if mine else loot, wrap(W_, (48, 104), [(0, zt - .02), (1, zt + .03)], [(0, zb - .02), (1, zb + .03)], o), [0, .33, .67, 1], [0, .5, 1], t=.045, trim=.034 if mine else .066, back=False, smooth=26,
                     **(dict(rivets=[(.10, .5), (.5, .5), (.90, .5)]) if mine else dict(studs="B5", sr=.019, rise=.014, sides="LRB")))
            armour(b, wrap(W_, (114, 150), [(0, 6.00), (1, 6.03)], [(0, 5.64), (1, 5.60)], .050), us=[0, .5, 1], vs=[0, .5, 1], t=.044, trim=.034, rivets=[(.16, .22), (.84, .22), (.16, .78), (.84, .78)], back=False, smooth=12)
        twice(b, side)
        b.loft([[Hp(a, 5.565, .005) for a in range(0, 360, 18)], [W_(a, 5.66, .050) for a in range(0, 360, 18)], [W_(a, 5.72, -.01) for a in range(0, 360, 18)]], mat="rubber", caps=(False, False))
        for i in range(4):
            with b.at(T(0, .455 + .022 * abs(i - 1.2), 5.46 + i * .172)):
                b.box((.22, .15, .135), mat=GN, bevel=.008, taper=(.8, .7))
    # ---- hips
    with b.bone("pelvis"):
        connector(b, SP, "hip", "torso")
        with b.mirrored():
            connector(b, SP, "hip", "torso")
        with b.hidden():
            b.loft([[Hp(a, s, -.04) for a in range(0, 360, 18)] for s in (4.24, 4.45, 4.75, 5.05, 5.35, 5.62)], mat=DK)
        for s in (-1, 1):
            rib(b, Hp, 5.10, s * 28, s * 174, -.034, w=.11, h=.026, n=9)
            for a, r, m in ((36, .028, BR), (47, .022, "rubber"), (126, .028, BR), (139, .022, "rubber")):
                duct(b, Hp, [(s * a, 4.90), (s * (a + 2), 5.08), (s * a, 5.25)], r, -.030, mat=m, n=1)
        tear(b, Hp, 44, 5.06, .18, .12, 20, 3)
        # belt: broad leather with gold edges, the crane chain of the Colossus hangs on hooks round it
        b.plate(lambda u, v: Hp(lerp(-180, 180, u), lerp(5.655, 5.285, v), .018), us=25, vs=2, t=.02, mat=LE, bevel=0, back=False, smooth=60)
        for e in (5.640, 5.300):
            hoop(b, Hp, 18, 342, [(e + .024, .022), (e + .018, .040), (e - .018, .040), (e - .024, .022)], n=20)
        posts = (26, 62, 98, 134, 180, 226, 262, 298, 334)
        P = []
        for a, c in zip(posts, posts[1:]):
            P += [Hp(lerp(a, c, i / 3), 5.520 - (.085 if i else 0), .078) for i in range(3)]
        chain(b, P + [Hp(posts[-1], 5.520, .078)], link=.255, r=.027, mat=ST)
        for i, a in enumerate(posts):
            with b.at(aim(Hp(a, 5.535, .036), Hp(a, 5.535, 1), up=(0, 0, 1))):
                b.box((.070, .190, .040), mat=G if i % 2 else BR, bevel=.006)
                with b.at(T(0, .010, .050)):
                    b.box((.044, .050, .100), mat=GN, bevel=.006)

        def side():
            keep(b, loot, wrap(Hp, (29, 62), 5.25, [(0, 4.78), (1, 4.98)], .018), [0, .5, 1], [0, .5, 1], t=.046, trim=.060, studs="B4", sr=.018, back=False)
            keep(b, loot, wrap(Hp, (118, 150), 5.25, [(0, 4.94), (1, 4.84)], .018), [0, .5, 1], [0, .5, 1], t=.046, trim=.060, studs="B4", sr=.018, back=False)
        twice(b, side)
        # smith's apron: leather, burned at the hem, in front of it two ivory slabs on hinges
        w, y = [(5.36, .44), (4.6, .535), (3.95, .52)], [(5.36, -.690), (4.86, -.800), (3.95, -.905)]
        low = [(0, 4.10), (.10, 4.03), (.18, 4.07), (.30, 3.97), (.44, 4.02), (.58, 3.96), (.70, 4.03), (.80, 3.98), (.91, 4.06), (1, 4.05)]
        ap = BA.front(w, [(0, 5.34), (1, 5.34)], low, y, .055)
        b.plate(ap, us=[u for u, _ in low] + [], vs=[0, .33, .66, 1], t=.024, mat=LE, back_mat=LE, bevel=0, smooth=60)
        for u in (.035, .965):
            b.tube([ap(u, v) + V((0, -.006, 0)) for v in (.02, .33, .66, .97)], .011, segs=4, mat=LE)
        w, y = [(5.52, .335), (4.74, .350)], [(5.52, -.765), (4.74, -.885)]
        a1 = keep(b, armour, BA.front(w, [(0, 5.335), (.5, 5.315), (1, 5.335)], [(0, 4.765), (1, 4.765)], y, .050), us=[0, .25, .5, .75, 1], vs=[0, .5, 1], t=.075, trim=.050, rise=.022, smooth=12)
        w, y = [(4.72, .275), (4.02, .285)], [(4.72, -.888), (4.02, -.975)]
        a2 = keep(b, armour, BA.front(w, [(0, 4.715), (1, 4.715)], [(0, 4.10), (.26, 4.00), (.74, 4.00), (1, 4.10)], y, .050), us=[0, .26, .5, .74, 1], vs=[0, .5, 1], t=.070, trim=.046, rise=.020, smooth=12)
        for i, uv in enumerate(((.12, .16), (.88, .16), (.12, .82), (.88, .82))):
            odd(b, a1(*uv), i, 1.05)
            odd(b, a2(*uv), i + 3, .9)
        # buckle: a shackle of the crane closes the belt
        with b.at(aim((0, -.700, 5.470), (0, -1.7, 5.440), up=(0, 0, 1))):
            fr_ = lambda w_, h_, c_, zz: [V((px, py, zz)) for px, py in ((-w_ + c_, -h_), (w_ - c_, -h_), (w_, -h_ + c_), (w_, h_ - c_), (w_ - c_, h_), (-w_ + c_, h_), (-w_, h_ - c_), (-w_, -h_ + c_))]
            b.loft([fr_(.235, .135, .05, 0), fr_(.235, .135, .05, .050), fr_(.215, .115, .045, .062), fr_(.160, .068, .030, .062), fr_(.150, .060, .030, .020)], mat=G, caps=(False, False), smooth=18)
            b.loft([fr_(.150, .060, .030, .024), fr_(.02, .01, .005, .024)], mat=DK, caps=(False, True), smooth=18)
            b.cyl((-.02, -.100, .060), (-.02, .100, .060), .020, segs=6, mat=ST, bevel=0)
            for px in (-.188, .188):
                odd(b, T(px, 0, .062), 1 if px < 0 else 3, .8)
        for x in (-.18, .18):
            b.cyl((x - .065, -.958, 4.740), (x + .065, -.958, 4.740), .034, segs=8, mat=GN, bevel=0)
            with b.at(T(x, -.925, 4.740)):
                b.box((.100, .040, .150), mat=BR, bevel=.005)
        E.stamp(b, E.fleur_de_lis(), None, .36, .015, project=BA.front_project([(5.52, .335), (4.74, .350)], [(5.52, -.765), (4.74, -.885)], .050, 5.035), bevel=.003)
        weld_on(b, a2, [(.06, .44), (.24, .50), (.40, .41), (.49, .48)], .014)
        chalk(b, a2, [(.64, .36), (.64, .62)], [(.72, .36), (.72, .62)], [(.60, .36), (.76, .36)], [(.60, .62), (.76, .62)], half=.007)
        chip(b, a2, "B", .66, .09, 6)
        chip(b, a1, "R", .40, .08, 7)
        # tongs and crane hook on both sides of the slabs
        tongs(b, -.420, -.745, -.880, 5.23, 4.30)
        with b.at(T(-.420, -.735, 5.25)):
            b.box((.090, .070, .060), mat=GN, bevel=.006)
        chain(b, [(.425, -.800, 5.36), (.428, -.815, 5.12), (.430, -.835, 4.92)], link=.150, r=.017, mat=ST)
        hook(b, (.430, -.862, 4.93), .62)
        # rear: a short ivory slab between two iron ones

        def side():
            RS = body_surf([(5.25, 5.25, .86, .6, .66), (4.5, 4.5, .96, .6, .86), (4.0, 4.0, .98, .6, .94)], n=2.7)
            armour(b, wrap(RS, (136, 169), 5.22, [(0, 4.48), (1, 4.36)]), us=[0, .5, 1], vs=[0, .33, .66, 1], t=.055, trim=.044, rows="B3", rivets=[(.16, .14), (.84, .14)], smooth=12)
        twice(b, side)
        lsheet(b, [[(.34, .665, 5.24), (0, .755, 5.24), (-.34, .665, 5.24)], [(.41, .860, 4.66), (0, .950, 4.66), (-.41, .860, 4.66)], [(.36, .965, 4.06), (0, 1.030, 4.02), (-.36, .965, 4.06)]],
                   cols=(.25, .75), more=(.25, .75), t=.060, trim=.090, studs="L5 R5 B4", sr=.024)


# ------------------------------------------------------------------ shoulders
def anvil(b, seed=0, tool=False):
    """Anvil with its foot on z = 0, heel towards -X, horn towards +X: cast iron body, hardened steel face with the scars of its
    first life. 1.98 m long, 0.65 m high."""
    rng = random.Random(seed)
    ring = lambda hx, hy, c, z: [V((x, y, z)) for x, y in ((-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c))]
    b.loft([ring(*r) for r in ((.50, .42, .09, 0), (.50, .42, .09, .070), (.455, .370, .09, .100), (.360, .265, .10, .145), (.315, .220, .10, .225), (.340, .240, .10, .315), (.430, .315, .10, .360), (.50, .36, .08, .390))],
           mat=CAST, bevel=.006, smooth=34)
    cast(b)
    with b.at(T(0, 0, .055)):
        bar = lambda x, ht, hb, z0, z1: [V((x, y, z)) for y, z in ((-hb, z0), (hb, z0), (ht, z0 + .065), (ht, z1), (-ht, z1), (-ht, z0 + .065))]
        b.loft([bar(-.645, .385, .330, .415, .540), bar(-.600, .400, .345, .395, .548), bar(-.350, .400, .350, .300, .548), bar(.462, .400, .350, .300, .548), bar(.464, .400, .355, .300, .498), bar(.600, .375, .335, .300, .498)],
               mat=IRON, bevel=.008, smooth=14)
        # hardened face: a separate steel plate, its edges broken by blows
        o = []
        for (x0, y0), (x1, y1) in (((-.650, -.412), (.458, -.412)), ((.458, -.412), (.458, .412)), ((.458, .412), (-.650, .412)), ((-.650, .412), (-.650, -.412))):
            k = 7 if abs(x1 - x0) > .5 else 3
            o.append((x0, y0))
            nx, ny = -(y1 - y0), (x1 - x0)
            q = math.hypot(nx, ny)
            for i in range(1, k):
                f = (i + rng.uniform(-.25, .25)) / k
                d = rng.choice((0, 0, .010, .022, .036)) / q
                o.append((lerp(x0, x1, f) + nx * d, lerp(y0, y1, f) + ny * d))
        with b.at(T(0, 0, .545)):
            b.prism(o, .046, mat=GN, side_mat=ST, bevel=.007, back=False)
        up = V((0, 0, 1))
        for i in range(7):                                   # cuts of chisel and hammer on the face
            x, y, a, L = rng.uniform(-.42, .30), rng.uniform(-.27, .27), rng.uniform(-70, 70), rng.uniform(.10, .24)
            d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * L / 2
            q = V((x, y, .591))
            strip(b, [q - d, q + V((-d.y, d.x, 0)) * .06, q + d], [up] * 3, [.0012, .0080, .0012], mat=ST, ridge=False, lift=.0012)
        for x, y, s, n in ((-.515, .17, .046, 4), (-.520, -.17, .030, 8)):   # hardy hole and pritchel hole
            with b.at(T(x, y, .592), R("Z", 45 if n == 4 else 0)):
                b.lathe([(s * 1.05, 0), (0, .0005)], segs=n, mat="rubber", caps=(False, False))
        if tool:                                             # a hot chisel still stands in its hole
            with b.at(T(-.515, .17, .590)):
                b.box((.088, .088, .030), mat=GN, bevel=.005, center=False)
                b.loft([[V((sx * .036, sy * .038, .03)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [V((sx * .004, sy * .052, .130)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], mat=ST, smooth=10)
        # horn: bright where it was used, black below
        n, secs = 14, ((.560, .330, .498, .285), (.700, .318, .506, .288), (.860, .283, .516, .312), (1.020, .228, .526, .350), (1.170, .160, .535, .398), (1.290, .096, .541, .448), (1.360, .046, .544, .492), (1.392, .010, .540, .525))
        vs, fs, ms = [], [], []
        for x, hw, z1, z0 in secs:
            zm = lerp(z0, z1, .62)
            for i in range(n):
                a = 2 * math.pi * i / n
                c, s = math.cos(a), math.sin(a)
                vs.append(V((x, hw * c, zm + (z1 - zm if s > 0 else zm - z0) * (abs(s) ** .8) * (1 if s > 0 else -1))))
        for r in range(len(secs) - 1):
            for i in range(n):
                j = (i + 1) % n
                fs.append([r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i])
                ms.append(ST if (i <= 7 or i >= 12) and r > 0 else CAST)
        fs.append([(len(secs) - 1) * n + i for i in range(n)])
        ms.append(ST)
        a, c, d = (vs[i] for i in fs[3][:3])
        if (c - a).cross(d - a).z < 0:
            fs = [f[::-1] for f in fs]
        b.add(vs, fs, ms, smooth=40)
        # gold collar at the root of the horn, two halves with lugs: here it was cracked
        rg = lambda x, k: [V((x, v.y * k, .400 + (v.z - .400) * k)) for v in vs[n:2 * n]]
        b.loft([rg(.630, 1.0), rg(.632, 1.065), rg(.722, 1.055), rg(.726, .99)], mat=G, caps=(False, False), smooth=40)
        for s in (-1, 1):
            with b.at(T(.678, s * .345, .435)):
                b.box((.075, .060, .120), mat=G, bevel=.006)
                odd(b, T(0, s * .030, 0) @ R("X", -90 * s), 2 + s, .7)
        for s in (-1, 1):                                    # weight stamped into the side, the smith's way
            numerals(b, aim((-.02, s * .400, .445), (-.02, s * 1.4, .445), up=(0, 0, 1)), "I.II.XIV" if s < 0 else "XIV.II.I", .085, .0060, mat=ST)


def anvil_mount(b, O, D, left):
    """What holds the anvil: bent flat iron over the foot, wedges, welds. O: matrix of the anvil, D: plan of the shoulder plate."""
    f = lambda x, y, z: O @ V((x, y, z))
    up, front, back, out = V((0, 0, 1)), V((0, -1, 0)), V((0, 1, 0)), V((1, 0, 0))
    sides = [(back, 1)] if left else [(front, -1), (back, 1)]
    for n, s in sides:
        for j, x in enumerate((-.30, .30)):
            px = O.translation.x + x
            e = lambda z, o: V((px, (D(.5, z, o) if s < 0 else D(4.5, z, o)).y, z))
            z0 = O.translation.z
            pts = [(f(x, s * .300, .118), (up + n * .45)), (f(x, s * .385, .098), up), (f(x, s * .430, .060), (n + up * .6)), (f(x, s * .440, .010), n + up * .5), (e(z0 - .035, .014), n + up * .5), (e(z0 - .140, .012), n + up * .5), (e(z0 - .255, .012), n + up * .5)]
            tongue(b, pts, (.062, .050)[j], .022, mat=(GN, ST)[j], bolts=(1, 5, 6)[:3 if j else 2], seed=2 * j + (3 if s > 0 else 0))
    pts = [(f(.34, 0, .150), (out * .5 + up)), (f(.445, 0, .100), up), (f(.505, 0, .050), out + up * .5), (f(.515, 0, .005), out + up * .4)]
    z0 = O.translation.z
    for z, o in ((z0 - .035, .014), (z0 - .16, .012), (z0 - .28, .012)):
        p = D(2.5, z, o)
        pts.append((V((p.x, O.translation.y, z)), out + up * .5))
    tongue(b, pts, .075, .024, mat=GN, bolts=(1, 5, 6), seed=1)
    for x, y, a in ((.44, -.30, 20), (.44, .30, -20), (-.18, -.400, -90)) if not left else ((.44, .30, -20), (.44, -.28, 20)):
        wedge(b, O @ T(x, y, -.006) @ R("Z", a), .165, .085, .050)
    corner = [(.50, -.330), (.50, .330)], [(-.41, .42), (-.05, .42)], [(.05, -.42), (.22, -.42)]
    for i, ((x0, y0), (x1, y1)) in enumerate(corner[:2 if left else 3]):
        n = V((1, 0, .7)) if i == 0 else V((0, 1 if y0 > 0 else -1, .7))
        for g in ((0, .28), (.72, 1)) if i == 0 else ((0, 1),):
            weld(b, [f(lerp(x0, x1, q), lerp(y0, y1, q), .004) for q in g], [n] * 2, .022)


def shoulder_r(b):
    """Anvil on a four-sided ivory plate, a lame of the Colossus and a new one below it."""
    x, y, z = SP.shoulder
    D = work([(7.170, [(.96, -.54), (2.06, -.54), (2.28, -.32), (2.28, .40), (2.06, .62), (.96, .62)]), (6.960, [(.93, -.745), (2.15, -.745), (2.46, -.43), (2.46, .51), (2.15, .825), (.93, .825)]),
              (6.700, [(.91, -.875), (2.24, -.875), (2.62, -.50), (2.62, .58), (2.24, .955), (.91, .955)])], closed=False)
    L1 = work([(6.84, [(1.28, -.720), (2.10, -.720), (2.44, -.40), (2.44, .48), (2.10, .800), (1.28, .800)]), (6.22, [(1.28, -.780), (2.19, -.780), (2.58, -.43), (2.58, .51), (2.19, .860), (1.28, .860)])], closed=False)
    L2 = work([(6.50, [(1.34, -.670), (2.08, -.670), (2.42, -.37), (2.42, .45), (2.08, .750), (1.34, .750)]), (5.84, [(1.34, -.730), (2.16, -.730), (2.53, -.40), (2.53, .48), (2.16, .810), (1.34, .810)])], closed=False)
    O = T(1.60, .04, 7.190)
    with b.bone("shoulder.L"), b.at(BA.shoulder_xf()):
        b.cyl((1.10, y, 6.98), (1.10, y, 7.16), .112, segs=10, mat=GN, bevel=0)
        with b.hidden():
            b.plate(lambda u, v: D(lerp(0, 5, u), lerp(7.10, 6.78, v), -.085), us=6, vs=3, t=.02, mat=DK, bevel=0)
            b.plate(lambda u, v: L2(lerp(.4, 4.6, u), lerp(6.78, 6.20, v), -.050), us=[0, .143, .381, .619, .857, 1], vs=2, t=.02, mat=DK, bevel=0)
        rib(b, D, 6.94, .15, 4.85, -.080, w=.085, h=.030, n=10)
        for t, r_, m in ((.35, .026, BR), (.80, .020, "rubber"), (1.5, .026, "copper"), (2.2, .020, "rubber"), (2.8, .026, BR), (3.5, .020, "rubber"), (4.2, .026, BR)):
            duct(b, D, [(t, 7.10), (t + .05, 6.96), (t, 6.78)], r_, -.062, mat=m, segs=5)
        # shoulder plate: three ivory slabs, corner irons, a flat deck
        f = face(b, D, .02, 1.985, 7.165, [(0, 6.735), (.498, 6.705), (1, 6.665)], zs=(6.960,), t=.062, trim=.052, rows="B9")
        o = face(b, D, 2.015, 2.985, 7.165, 6.665, zs=(6.960,), cols=(.5,), t=.062, trim=.052, rows="B6", rivets=[(.12, .26), (.88, .26)])
        r = face(b, D, 3.015, 4.98, 7.165, [(0, 6.665), (.502, 6.705), (1, 6.735)], zs=(6.960,), t=.062, trim=.052, rows="B9")
        with b.at(T(0, 0, 7.150)):
            b.prism([tuple(D(t, 7.17, -.006).xy) for t in range(6)], .026, mat=IV, bevel=0, back=False)
            b.pieces[-1]["armour"] = True
        mould(b, D, 0, 5, [(7.186, -.055), (7.192, -.030), (7.186, .014), (7.150, .020)])
        for t in (1.0, 2.0, 3.0, 4.0):
            for z_ in (7.04, 6.84):
                odd(b, aim(D(t - .06 if t < 3 else t + .06, z_, .012), D(t - .06 if t < 3 else t + .06, z_, 1)), int(t * 3 + z_ * 5), .72)
        lsheet(b, [[(.955, .62, 7.165), (.920, .25, 7.26), (.920, -.17, 7.26), (.955, -.54, 7.165)], [(.915, .93, 6.80), (.900, .25, 6.98), (.900, -.17, 6.98), (.915, -.85, 6.80)]], more=(.5,), t=.045, trim=.060, tmat=G, rise=.012, sides="TLR")
        chalk(b, f, [(.16, .24), (.20, .44)], [(.20, .24), (.16, .44)], [(.235, .24), (.235, .44)], [(.265, .24), (.265, .44)], [(.295, .24), (.295, .44)], half=.0085)
        dent(b, f, .80, .74, .100, depth=.028, seed=5, cracks=7)
        dent(b, r, .30, .72, .085, depth=.024, seed=6, cracks=5)
        for q, sd, x_, w_ in ((f, "B", .36, .14), (f, "B", .70, .10), (o, "B", .30, .12), (r, "B", .22, .14)):
            chip(b, q, sd, x_, w_, int(x_ * 100))
        b.wound(f(.60, .74), .24, .15, rot=-28, late=1)
        with b.at(O):
            anvil(b, 7, tool=True)
        anvil_mount(b, O, D, False)
        # lames: the upper one came with the anvil, the lower one is new
        la = keep(b, loot, lambda u, v: L1(lerp(.28, 4.72, u), lerp(6.80, pl([(0, 6.47), (.162, 6.345), (.838, 6.345), (1, 6.47)])(u), v), .010 + .030 * v), [0, .162, .387, .5, .613, .838, 1], [0, .5, 1],
                  studs="B11", sr=.028, t=.055, trim=.100, sides="BLR", smooth=12)
        lb = face(b, L2, .40, 4.60, 6.46, [(0, 6.20), (.143, 6.05), (.857, 6.05), (1, 6.20)], off=lambda u, v: .01 + .03 * v, t=.052, trim=.048, sides="BLR", rows="B11", cols=(.5,))
        hem(b, L2, .50, 4.50, 6.26, [(0, 6.18), (.143, 6.08), (.857, 6.08), (1, 6.18)], -.035, 12, .120)
        filed(b, la(.27, .46), .105, .075, 9)
        weld_on(b, la, [(.60, .80), (.545, .55), (.575, .30), (.53, .08)], .018)
        joint(b, lb, [(.5, .20), (.5, .84)], .006)
        for u in (.35, .65):
            odd(b, lb(u, .32), int(u * 10), .9)
        chip(b, lb, "B", .30, .13, 30)
        chip(b, lb, "B", .74, .11, 31)
        for u in (.07, .93):
            clasp(b, la(u, .80, .01), w=.08, h=.17)
        b.wound(la(.76, .52), .22, .13, rot=20, late=3)
        b.wound(lb(.22, .50), .21, .13, rot=-20, late=2)


def shoulder_l(b):
    """The same anvil, strapped down with leather; the front slab rises above the deck and carries the free seat. The mantle hangs below."""
    x, y, z = SP.shoulder
    I = (-.673, 1.839, 7.113)
    fy = lambda x_, z_: I[0] + (.046 + .182 * (x_ - I[1]) + .358 * (z_ - I[2])) / .916       # plane 46 mm below the seat

    def row(z_, xi, xc, xo, yo, ry, yb):
        return [(xi, fy(xi, z_)), (xc, fy(xc, z_)), (xo, yo), (xo, ry), (xc, yb), (xi, yb)]
    D = work([(7.170, row(7.170, .965, 2.09, 2.29, -.33, .40, .62)), (6.960, row(6.960, .935, 2.17, 2.45, -.38, .51, .825)), (6.835, row(6.835, .925, 2.21, 2.53, -.41, .54, .905))], closed=False)
    O = T(1.60, .04, 7.190) @ R("Z", 11)         # turned to the rear: room for the raised shield
    with b.bone("shoulder.L"), b.at(BA.shoulder_xf()):
        b.cyl((1.10, y, 6.98), (1.10, y, 7.16), .112, segs=10, mat=GN, bevel=0)
        with b.hidden():
            b.plate(lambda u, v: D(lerp(0, 5, u), lerp(7.10, 6.87, v), -.085), us=6, vs=3, t=.02, mat=DK, bevel=0)
        rib(b, D, 6.98, .15, 4.85, -.080, w=.085, h=.030, n=10)
        for t, r_, m in ((1.5, .024, BR), (2.2, .020, "rubber"), (2.8, .024, BR), (3.5, .020, "rubber"), (4.2, .024, "copper")):
            duct(b, D, [(t, 7.10), (t + .05, 7.00), (t, 6.90)], r_, -.062, mat=m, segs=5)
        top, bot = pl([(0, 7.17), (.33, 7.17), (.39, 7.405), (.96, 7.405), (1, 7.365)]), pl([(0, 6.865), (1, 6.815)])

        def front(u, v):
            z_ = lerp(top(u), bot(u), v)
            x_ = lerp(lerp(.965, .925, v), lerp(2.10, 2.215, v), u)
            return V((x_, fy(x_, z_), z_))
        f = keep(b, armour, front, [0, .33, .39, .68, .96, 1], [0, .5, 1], t=.062, trim=.048, rows="B9", smooth=12)
        co = face(b, D, 1.02, 1.985, [(0, 7.30), (1, 7.165)], [(0, 6.855), (1, 6.875)], t=.060, trim=.046, rows="B3", back=False)
        o = face(b, D, 2.015, 2.985, 7.165, 6.875, t=.062, trim=.048, rows="B6", cols=(.5,))
        r = face(b, D, 3.015, 4.98, 7.165, [(0, 6.875), (1, 6.865)], t=.062, trim=.048, rows="B9")
        with b.at(T(0, 0, 7.150)):
            b.prism([tuple(D(t, 7.17, -.006).xy) for t in range(6)], .026, mat=IV, bevel=0, back=False)
            b.pieces[-1]["armour"] = True
        mould(b, D, 1.1, 5, [(7.186, -.055), (7.192, -.030), (7.186, .014), (7.150, .020)])
        pad(b, BA.seat_shoulder(), t=.050, trim=.026, back=False)
        for i, (u, v) in enumerate(((.10, .36), (.26, .36), (.10, .70), (.26, .70))):
            odd(b, f(u, v), i + 1, .95)
        lsheet(b, [[(.955, .62, 7.165), (.920, .25, 7.26), (.920, -.17, 7.26), (.955, -.54, 7.165)], [(.915, .88, 6.87), (.900, .25, 6.98), (.900, -.17, 6.98), (.915, -.80, 6.87)]], more=(.5,), t=.045, trim=.060, tmat=G, rise=.012, sides="TLR")
        for q, sd, x_, w_ in ((f, "B", .18, .12), (o, "B", .60, .12), (r, "B", .60, .13)):
            chip(b, q, sd, x_, w_, int(x_ * 100))
        dent(b, r, .72, .46, .070, depth=.022, seed=16, cracks=5)
        b.wound(r(.30, .55), .23, .14, rot=30, late=2)
        with b.at(O):
            anvil(b, 12)
        anvil_mount(b, O, D, True)
        # leather over heel and waist, tightened with a buckle on the rear side
        q = [((-.30, -.380, .380), (0, -1, 0)), ((-.30, -.420, .505), (0, -1, 0)), ((-.30, -.422, .615), (0, -1, .4)), ((-.30, -.380, .653), (0, -.3, 1)), ((-.30, 0, .655), (0, 0, 1)), ((-.30, .380, .653), (0, .3, 1)), ((-.30, .422, .615), (0, 1, .4)),
             ((-.30, .420, .505), (0, 1, 0)), ((-.30, .370, .375), (0, 1, 0)), ((-.30, .420, .100), (0, 1, .1))]
        for dx in (0, .165):
            strap(b, [O @ V((p[0] + dx, p[1], p[2])) for p, _ in q], [n for _, n in q], .055, .018, buckle=.80)


# ------------------------------------------------------------------ arms (left)
def arm(b, left=True):
    x, y, z = SP.shoulder
    ez, wz = SP.elbow_z, SP.wrist_z
    limb = lambda half, zs: work([(zz, [(x + px * k, y + py * k) for px, py in half]) for zz, k in zs])
    U = limb([(0, -.400), (.225, -.395), (.358, -.255), (.358, .285), (.225, .415), (0, .420), (-.225, .400), (-.335, .250), (-.335, -.240), (-.225, -.380)], ((6.46, .88), (6.10, 1.0), (5.40, .965)))
    F = limb([(-.270, -.500), (.305, -.500), (.487, -.300), (.487, .330), (.305, .540), (-.270, .540), (-.455, .320), (-.455, -.285)], ((5.34, .96), (5.15, 1.0), (4.55, .965)))
    Pl = limb([(-.330, -.545), (.380, -.545), (.474, -.425), (.474, .475), (.380, .610), (-.330, .610), (-.520, .440), (-.520, -.400)], ((5.34, 1.0), (4.40, 1.0)))
    Cf = limb([(-.270, -.455), (.285, -.455), (.450, -.280), (.450, .300), (.285, .485), (-.270, .485), (-.430, .290), (-.430, -.260)], ((4.42, .98), (4.28, 1.02), (4.03, 1.19)))
    with b.bone("upper_arm.L"):
        ball_joint(b, SP, "arm")
    with b.at(SP.arm_matrix()):
        with b.bone("upper_arm.L"):
            b.cyl((x, y, z - .18), (x, y, ez + .12), .195, .165, segs=18, mat=DK)
            for zz in (6.30, 6.19, 6.08):
                with b.at(T(x, y, zz)):
                    b.lathe([(.19, -.036), (.225, -.018), (.225, .018), (.19, .036)], segs=16, mat="rubber", caps=(False, False))
            if left:       # cap on the shoulder ball: this side has no lames that hide it
                with b.at(T(x + .345, y, z) @ R("Y", 90)):
                    b.lathe([(.255, -.10), (.255, .010), (.235, .030), (.190, .030), (.180, .012), (.085, .012), (.075, .040), (0, .046)], segs=12,
                            mats=[GN, GN, G, G, DK, DK, BR], caps=(False, False), smooth=25)
                    for i in range(5):
                        a = math.radians(72 * i)
                        odd(b, T(.132 * math.cos(a), .132 * math.sin(a), .012), i, .5)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            for z_ in (5.98, 5.76):
                rib(b, U, z_, .4, 9.6, -.088, w=.055, h=.022, n=10)
            duct(b, U, [(1.1, 6.24), (1.0, 6.04), (1.15, 5.84)], .028, -.078, mat=BR)
            duct(b, U, [(2.3, 6.28), (2.5, 6.06), (2.3, 5.80)], .024, -.078)
            duct(b, U, [(4.0, 6.24), (3.9, 6.04), (4.1, 5.84)], .028, -.078, mat="copper")
            duct(b, U, [(7.4, 6.10), (7.6, 5.94), (7.4, 5.78)], .024, -.084)
            zb = 5.49 if left else 5.66
            # jacket of the Colossus: cast flanges, riveted front and rear, an ivory plate outside
            for z_, h in ((6.300, .075), (zb - .035, .080)):
                hi = z_ > 6
                b.loft([[U(t, zz, oo) for t in (linspace(.4, 4.6, 8) if hi else range(10))] for zz, oo in ((z_ - .01, -.06), (z_, .034), (z_ + h - .01, .034), (z_ + h, -.06))], mat=IRON, closed=not hi, caps=(False, False), bevel=.006 if not hi else 0, smooth=14)
                for t in (.5, 1.0, 1.9, 3.1, 4.0, 4.5) + (() if hi else (5.5, 6.5, 8.5, 9.5)):
                    rv(b, aim(U(t, z_ + h / 2, .034), U(t, z_ + h / 2, 1)), .019, GN)
            up = face(b, U, 1.62, 3.38, [(0, 6.28), (1, 6.28)], zb + .050, off=.012, t=.050, trim=.038, rivets=[(.06, .09), (.94, .09), (.06, .91), (.94, .91)])
            for t0, t1 in ((.10, 1.54), (3.46, 4.90)):
                face(b, U, t0, t1, 6.28, zb + .052, off=.004, make=loot, studs="L4 R4", sr=.019, t=.045, trim=.064, rise=.013)
            if left:
                pad(b, BA.seat_upper(), t=.046, trim=.026, back=False)
            else:
                st = step(b, up, .27, .73, .16, .84, off=.022, t=.04, trim=.028)
                for i, uv in enumerate(((.20, .14), (.80, .14), (.20, .86), (.80, .86))):
                    odd(b, st(*uv), i + 2, .72)
                chalk(b, st, [(.36, .36), (.50, .62), (.64, .36)], [(.78, .36), (.78, .62)], half=.007)
            b.wound(up(.24, .62), .17, .11, rot=40, late=1)
            # inner side: leather under two straps
            b.plate(lambda u, v: U(lerp(5.0, 10.0, u), lerp(6.20, zb + .03, v), -.030), us=linspace(0, 1, 9), vs=[0, .5, 1], t=.02, mat=LE, bevel=0, back=False, smooth=60)
            for zz in (6.08, 5.84):
                A = linspace(4.8, 10.2, 7)
                strap(b, [U(a, zz, .008) for a in A], [U(a, zz, .1) - U(a, zz, 0) for a in A], .040, .018, buckle=.5)

            def side():
                strut(b, (x + .100, y - .275, 6.02), (x + .100, y - .245, ez + .06), .056, segs=8)
                with b.at(T(x + .215, y, ez + .10)):
                    b.box((.062, .26, .44), mat=GN, bevel=.006, taper=(1, .8))
            twice(b, side, x)
            b.hose([(x - .10, y + .24, 6.02), (x - .15, y + .34, 5.72), (x - .08, y + .30, 5.34)], .040, segs=7, mat="rubber", ribs=.10, n=5)
        with b.bone("forearm.L"):
            b.hub(T(x, y, ez) @ R("Y", 90), .205, .60, mat=DK, bolts=6, segs=14)
            b.cyl((x, y, ez), (x, y, wz + .05), .185, .150, segs=14, mat=DK)
            shield_zone(b, (x, y, ez), (1, 0, 0), .24, 1.0)
            for z_ in (5.02, 4.76):
                rib(b, F, z_, 0, 8, -.075, w=.075, h=.026, n=8)
            for t in (.5, 4.5):
                ram(b, F(t, 5.04, -.105), F(t, 4.66, -.100), .040)
            for t, r_, m in ((2.3, .030, "copper"), (.2, .026, BR), (2.8, .024, "rubber"), (4.8, .026, "rubber"), (6.3, .028, BR), (6.7, .024, "rubber")):
                duct(b, F, [(t, 5.06), (t + .08, 4.88), (t, 4.66)], r_, -.078, mat=m)
            # elbow guard of the Colossus behind the joint, its crown capped in gold
            cu = lsheet(b, [[(x + .300, y + .300, 5.610), (x, y + .470, 5.850), (x - .300, y + .300, 5.610)], [(x + .400, y + .420, 5.400), (x, y + .780, 5.440), (x - .380, y + .420, 5.400)],
                            [(x + .345, y + .450, 5.140), (x, y + .670, 5.100), (x - .330, y + .450, 5.140)]], more=(.25, .75), t=.052, trim=.064, studs="B7", sr=.022)
            etch(b, cu, [(.10, .035), (.5, .035), (.90, .035)], .022, h=.020, mat=G)
            cs = step(b, cu, .13, .87, [(0, .30), (.5, .22), (1, .30)], [(0, .78), (.5, .80), (1, .78)], off=.026, t=.04, trim=.030)     # new plate over the old guard
            for i, uv in enumerate(((.12, .22), (.88, .22), (.12, .80), (.88, .80))):
                odd(b, cs(*uv), i + left, .8)
            top = [(x + .345, y - .215, 5.350), (x + .372, y + .02, 5.420), (x + .345, y + .170, 5.350)] if left else [(x + .345, y - .255, 5.500), (x + .372, y + .02, 5.690), (x + .345, y + .305, 5.500)]
            ry, bw = (.190, .215) if left else (.330, .300)
            fan = sheet(b, [top, [(x + .395, y - bw, 5.240), (x + .440, y + .02, 5.240), (x + .395, y + ry, 5.240)]], more=(.5,), t=.046, trim=.036)
            odd(b, fan(.5, .45), 3, 1.1 if left else 1.5)
            # press block: two platens, four guide rails, ivory slabs between them
            tilt = lambda p: V((p.x, p.y, p.z + .205 * (p.y - y)))
            b.loft([[tilt(Pl(t, 5.180 + dz, o)) for t in range(8)] for dz, o in ((0, 0), (.100, 0))], mat=CAST, bevel=.010, smooth=12)
            cast(b)
            b.loft([[Pl(t, 4.490 + dz, o) for t in range(8)] for dz, o in ((0, 0), (.100, 0))], mat=CAST, bevel=.010, smooth=12)
            cast(b)
            for px, py in ((.405, -.440), (.405, .480), (-.400, -.425), (-.400, .470)):
                zt = 5.280 + .205 * py
                b.cyl((x + px, y + py, 4.33), (x + px, y + py, zt + .05), .040, segs=9, mat=ST, bevel=0)
                for z_, r_, h in ((zt - .004, .066, .046), (4.590, .060, .040), (4.452, .060, .040)):
                    with b.at(T(x + px, y + py, z_)):
                        b.lathe([(r_, 0), (r_, h * .8), (r_ * .8, h)], segs=6, mat=G if z_ > 5 else BR, caps=(True, True), smooth=10)
            zt = lambda py: 5.160 + .205 * py
            out = [(0, zt(-.28)), (1, zt(.32))]
            g1 = face(b, F, .05, .95, zt(-.50), 4.606, off=.006, t=.060, trim=.044, rivets=[(.10, .12), (.90, .12), (.10, .88), (.90, .88)], more=(.5,), cols=(.5,))
            g2 = face(b, F, 2.05, 2.95, out, 4.606, off=.0, t=.060, trim=.044, more=(.5,), cols=(.5,))
            g3 = face(b, F, 4.05, 4.95, zt(.54), 4.606, off=.006, t=.060, trim=.044, rivets=[(.10, .12), (.90, .12), (.10, .88), (.90, .88)], more=(.5,), cols=(.5,))
            g4 = face(b, F, 6.05, 6.95, [(0, zt(.30)), (1, zt(-.27))], 4.606, off=.0, t=.060, trim=.044, rivets=[(.10, .12), (.90, .12), (.10, .88), (.90, .88)], more=(.5,), back=False)
            for t in (1, 3, 5, 7):          # dark iron behind the rails
                c = {1: -.40, 3: .43, 5: .43, 7: -.40}[t]
                b.plate(lambda u, v, t=t, c=c: F(lerp(t + .02, t + .98, u), lerp(zt(c) + .01, 4.60, v), -.030), us=2, vs=2, t=.03, mat=GN, bevel=0, back=False)
            if left:
                s2 = step(b, g2, .16, .84, [(0, .22), (.5, .16), (1, .16)], .84, off=.030, t=.05, trim=.032)
                for i, uv in enumerate(((.16, .16), (.84, .16), (.16, .84), (.84, .84))):
                    odd(b, s2(*uv), i, .8)
                chalk(b, s2, [(.30, .36), (.46, .66)], [(.46, .36), (.30, .66)], [(.57, .36), (.57, .66)], [(.69, .36), (.69, .66)], half=.0075)
            else:
                pad(b, BA.seat_forearm(), t=.046, trim=.026, back=False)
            dent(b, g1, .40, .46, .080, depth=.024, seed=33 + left, cracks=6)
            weld_on(b, g3, [(.08, .36), (.32, .46), (.55, .34), (.80, .44)], .015)
            b.wound(g1(.72, .62), .18, .12, rot=-35, late=0)
            b.wound(g3(.50, .62), .18, .11, rot=25, late=2)
            # bellows below the lower platen, cuff that rides on the rails
            with b.at(T(x, y, 0)):
                b.lathe([(.30, 4.34), (.36, 4.375), (.30, 4.41), (.36, 4.445), (.30, 4.49)], segs=12, mat="rubber", caps=(False, False), smooth=30)
            cf = face(b, Cf, -.02, 4.98, 4.400, [(0, 4.17), (.20, 4.11), (.40, 4.05), (.60, 4.05), (.80, 4.11), (1, 4.17)], zs=(4.28,), t=.050, trim=.040, rows="B9", sides="TBLR")
            face(b, Cf, 5.02, 7.94, 4.400, [(0, 4.21), (1, 4.21)], zs=(4.28,), t=.046, trim=.036, rivets=[(.10, .6), (.90, .6)], sides="TBLR")
            block(b, Cf, 8, [(4.395, -.03), (4.395, .030), (4.435, .030), (4.435, -.03)], [IRON] * 3, caps=(False, False))
            chip(b, cf, "B", .36 if left else .62, .11, 12)

            def side():
                b.piston((x + .25, y - .30, 5.34), (x + .22, y - .36, 5.02), r=.038, segs=8)
            twice(b, side, x)
        with b.bone("hand.L"), b.at(T(x, y, wz)):
            gauntlet(b, 3.20, .100)
            b.lathe([(.205, -.150), (.245, -.120), (.245, -.075), (.215, -.060), (.215, -.035), (.250, -.020), (.250, .030), (.215, .050), (.150, .085)], segs=14,
                    mats=[DK, GN, DK, "rubber", DK, G, DK, DK], caps=(False, False))
            # stamping die across the knuckles: the workshop cut the lily of Bastion into it, every blow leaves the mark
            with b.at(aim((.225, 0, -.462), (1.0, 0, -.590), up=(0, 0, 1))):
                q = lambda w, h, c, zz: [V((px, py, zz)) for px, py in ((-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c))]
                b.loft([q(.325, .135, .03, -.02), q(.350, .155, .04, .04), q(.350, .155, .04, .105), q(.325, .132, .035, .125)], mats=[GN, IRON, ST], bevel=.005, smooth=12)
                b.loft([q(.318, .125, .035, .1245), q(.318, .125, .035, .140), q(.295, .103, .030, .140), q(.292, .100, .030, .1255)], mat=ST, caps=(False, False), smooth=12)
                E.stamp(b, E.fleur_de_lis(), T(0, 0, .1235), .185, .016, mat=G, bevel=0)
                for s in (-1, 1):
                    strip(b, [V((s * .195, -.075, .125)), V((s * .195, .075, .125))], [V((0, 0, 1))] * 2, .010, h=.014, mat=ST)
                    strip(b, [V((s * .240, -.055, .125)), V((s * .240, .055, .125))], [V((0, 0, 1))] * 2, .007, h=.012, mat=ST)
                    with b.at(T(s * .345, 0, .035)):
                        b.box((.060, .250, .130), mat=G, bevel=.007)
                        odd(b, T(s * .030, .065, 0) @ R("Y", 90 * s), 1, .6)
                        odd(b, T(s * .030, -.065, 0) @ R("Y", 90 * s), 3, .6)


def arm_l(b):
    arm(b, left=True)


def arm_r(b):
    arm(b, left=False)


# ------------------------------------------------------------------ leg (left)
def leg(b):
    hx, hy, hz = SP.hip
    kz, az = SP.knee_z, SP.ankle_z
    right = b.matrix.determinant() < 0
    plan = lambda half, back=1: [(hx + px, hy + py) for px, py in half] + [(hx - px * back, hy + py) for px, py in reversed(half) if abs(px) > 1e-5]
    hp = lambda o: [(hx + px, hy + py) for px, py in o]
    with b.bone("thigh.L"):
        ball_joint(b, SP, "hip")
    with b.at(SP.leg_matrix()):
        with b.bone("thigh.L"):
            b.cyl((hx, hy, hz - .24), (hx, hy, kz + .12), .270, .215, segs=16, mat=DK)
            cz = lambda k: plan([(0, -.560 * k), (.300 * k, -.550 * k), (.490 * k, -.330 * k), (.478 * k, .230 * k), (.280 * k, .440 * k), (0, .470 * k)])
            Q = work([(4.44, cz(.87)), (4.06, cz(1.0)), (3.20, cz(.95))])
            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)
            t_ = .62 if right else 9.30
            b.wound(aim(Q(t_, 3.84, .02), Q(t_, 3.78, .3), up=(0, 0, 1)), .30, .18, rot=58 if right else -42, late=1 if right else 0)
            for z_ in (3.98, 3.72, 3.50):
                rib(b, Q, z_, .2, 9.8, -.076, w=.085, h=.030, n=10)
            for a, r, m in ((.5, .034, BR), (1.3, .026, "rubber"), (1.8, .034, "copper"), (3.6, .034, BR), (4.5, .026, "rubber"), (6.2, .030, "rubber"), (8.2, .034, BR), (8.8, .026, "rubber"), (9.5, .030, BR)):
                duct(b, Q, [(a, 4.04), (a + .12, 3.78), (a, 3.50)], r, -.074, mat=m, segs=5)
            # cuisse: ivory slab over the front, two bent straps of flat iron carry it
            cu = face(b, Q, -1.94, 1.94, [(0, 4.17), (.242, 4.35), (.758, 4.35), (1, 4.17)], [(0, 3.44), (.242, 3.28), (.36, 3.43), (.5, 3.56), (.64, 3.43), (.758, 3.28), (1, 3.44)],
                      off=.014, t=.068, trim=.050, rows="L4 R4")
            for z_, j in ((4.10, 0), (3.74, 1)):
                A = linspace(-1.99, 1.99, 9)
                A = sorted(set([a for a in A if abs(abs(a) - 1) > .1] + [-1, 1]))
                strap(b, [Q(a, z_ + (.02 * a if right else -.014 * a), .030) for a in A], [Q(a, z_, .1) - Q(a, z_, 0) for a in A], .046 + .012 * j, .020, mat=(G, IRON)[j])
                for i, a in enumerate((-1.65, -.62, .62, 1.65)):
                    p = z_ + (.02 * a if right else -.014 * a)
                    odd(b, aim(Q(a, p, .050), Q(a, p, 1), up=(0, 0, 1)), i + 2 * j + right, .85)
            for s in (-1, 1):
                st = step(b, cu, *sorted((.5 + s * .030, .5 + s * .205)), .345, .525, off=.016, t=.03)
            if right:
                weld_on(b, cu, [(.415, .98), (.44, .84), (.405, .74), (.43, .66)], .018)
            else:
                chalk(b, cu, [(.62, .66), (.62, .78)], [(.66, .66), (.66, .78)], [(.70, .66), (.70, .78)], [(.60, .74), (.73, .69)])
            chip(b, cu, "B", .20 if right else .80, .11, 5 + right)
            # sides and rear: boiler plate of the Colossus
            face(b, Q, 2.06, 4.02, 4.13, [(0, 3.44), (1, 3.40)], off=.006, make=loot, studs="L4 B5", sr=.024, back=False)
            face(b, Q, 5.98, 7.94, 4.13, [(0, 3.40), (1, 3.44)], off=.006, make=loot, studs="R4 B5", sr=.024, back=False)
            face(b, Q, 4.10, 5.90, [(0, 4.10), (.5, 4.04), (1, 4.10)], 3.40, off=.010, cols=(.5,), t=.055, trim=.044, rows="T3 B3", back=False)
            strut(b, (hx, hy - .330, 3.86), (hx, hy - .320, kz + .02), .098)
            strut(b, (hx - .02, hy - .40, 4.94), (hx - .01, hy - .43, 4.24), .085, segs=10)
            J = body_surf([(4.95, 4.95, .40, .41, .40, hx, hy), (4.62, 4.62, .455, .46, .45, hx, hy), (4.35, 4.35, .43, .44, .43, hx, hy)], n=2.6)
            for a0, a1 in ((-86, -46), (-40, -12), (12, 52), (125, 176), (184, 235)):
                b.plate(wrap(J, (a0, a1), 4.84, 4.38), us=3, vs=[0, .5, 1], t=.05, mat=GN, bevel=.006, back=False)

            def side():
                b.piston((hx + .225, hy - .25, 3.70), (hx + .235, hy - .235, kz + .12), r=.046, segs=8)
                with b.at(T(hx + .290, hy, kz + .16)):
                    b.box((.075, .34, .58), mat=GN, bevel=.007, taper=(1, .8))
            twice(b, side, hx)
            b.hose([(hx, hy + .27, 3.66), (hx + .02, hy + .38, 3.34), (hx, hy + .32, 2.98)], .050, segs=7, mat="rubber", ribs=.12, n=5)
            # hip slabs: ivory outside, iron below and in front, red cloth under the hem
            TS = work([(5.16, hp([(-.02, -.600), (.400, -.490), (.600, -.230), (.600, .280), (.400, .530), (.02, .600)])), (4.72, hp([(-.04, -.775), (.500, -.610), (.800, -.280), (.800, .330), (.500, .650), (.04, .775)])),
                       (3.70, hp([(-.04, -.890), (.580, -.700), (.960, -.320), (.960, .380), (.600, .740), (.06, .900)]))], closed=False)
            lo = face(b, TS, 1.12, 3.90, 4.62, [(0, 4.06), (.15, 3.90), (.317, 3.74), (.676, 3.74), (.84, 3.92), (1, 4.08)], off=lambda u, v: -.060 + .034 * v, make=loot, studs="B9", sr=.027, trim=.100, sides="BLR")
            hem(b, TS, 1.26, 3.76, 4.36, [(0, 4.05), (.15, 3.93), (.33, 3.78), (.67, 3.78), (.84, 3.95), (1, 4.06)], -.100, 9)
            hi = face(b, TS, 1.04, 3.98, [(0, 5.20), (.327, 5.25), (.667, 5.25), (1, 5.18)], [(0, 4.48), (.20, 4.44), (.327, 4.27), (.667, 4.27), (.80, 4.46), (1, 4.50)], zs=(4.72,), off=.014, cols=(.5,), t=.075, trim=.056, rise=.024, rows="B9")
            fr = face(b, TS, .14, .98, [(0, 5.14), (1, 5.19)], [(0, 4.40), (1, 4.46)], zs=(4.72,), off=.006, cols=(.5,), t=.062, trim=.046, rows="B3")
            for i, uv in enumerate(((.20, .10), (.78, .10))):
                odd(b, fr(*uv), i + 3, .95)
            for i, (u, v) in enumerate(((.07, .13), (.36, .12), (.64, .12), (.93, .13), (.36, .80), (.64, .80))):
                odd(b, hi(u, v), i + right, 1.0)
            st = step(b, hi, .375, .625, .50, .74, off=.018, t=.035, trim=.030)
            chalk(b, hi, [(.245, .58), (.245, .74)], [(.215, .69), (.245, .75), (.275, .69)], half=.0085)
            chip(b, hi, "B", .58 if right else .44, .14, 9 + right)
            chip(b, hi, "R", .30, .09, 12)
            dent(b, hi, .42 if right else .58, .30, .090, depth=.026, seed=51 + right, cracks=6)
            b.wound(hi(.20 if right else .80, .62), .22, .14, rot=25, late=2)
            for t in (1.55, 3.45):       # the slab hangs on straps over the joint
                n = (TS(t, 5.0, .2) - TS(t, 5.0, 0)).normalized()
                P = [(5.10, -.075, -n), (5.245, -.060, -n), (5.300, -.015, V((0, 0, 1))), (5.262, .045, n), (5.12, .056, n), (4.93, .058, n)]
                strap(b, [TS(t, zz, o) for zz, o, _ in P], [q for _, _, q in P], .056, .020, buckle=.80)
            for dy in (-.14, .14):
                b.cyl((hx + .22, hy + dy, 5.02), (hx + .56, hy + dy * 1.2, 5.02), .055, segs=8, mat=GN, bevel=0)
        with b.bone("shin.L"):
            b.hub(T(hx, hy, kz) @ R("Y", 90), .275, .78, mat=DK, bolts=6, segs=16)
            b.cyl((hx, hy, kz), (hx, hy, az + .06), .215, .170, segs=14, mat=DK)
            shield_zone(b, (hx, hy, kz), (1, 0, 0), .34, 1.2)
            # knee: ivory cop with the wheel of the Colossus as its boss
            K = work([(3.26, hp([(-.520, -.06), (-.400, -.390), (-.215, -.570), (.215, -.570), (.400, -.390), (.520, -.06)])), (2.84, hp([(-.560, -.06), (-.430, -.450), (-.235, -.680), (.235, -.680), (.430, -.450), (.560, -.06)])),
                      (2.06, hp([(-.470, -.06), (-.330, -.390), (-.170, -.530), (.170, -.530), (.330, -.390), (.470, -.06)]))], closed=False)
            kp = face(b, K, .45, 4.55, [(0, 2.96), (.134, 3.24), (.378, 3.15), (.622, 3.15), (.866, 3.24), (1, 2.96)], [(0, 2.50), (.134, 2.38), (.378, 2.13), (.622, 2.13), (.866, 2.38), (1, 2.50)],
                      zs=(2.84,), t=.068, trim=.052, rows="B7 T4", bevel=.008)
            q = K(2.5, 2.83, .016)
            with b.at(T(q.x, q.y, q.z) @ R("X", 90 - 4)):
                b.lathe([(.290, -.02), (.280, .030), (.262, .034)], segs=20, mat=IRON, caps=(False, True), smooth=20)
            knee_wheel(b, T(q.x, q.y - .088, q.z) @ R("X", 90 - 4), .250, broken=right)
            for s in (.05, .95):
                clasp(b, kp(s, .5, .01), w=.09, h=.20, d=.07)
            chip(b, kp, "B", .33 if right else .66, .11, 9 + right)
            # wings beside the knee; the outer one ends above the seat
            for s, zlow in ((1, 2.44), (-1, 2.16)):
                rows = [[(.535, -.30, 2.90), (.575, .02, 3.04), (.535, .30, 2.92)], [(.560, -.34, 2.62 if s > 0 else 2.50), (.610, .02, 2.62 if s > 0 else 2.50), (.560, .36, 2.62 if s > 0 else 2.50)],
                        [(.510, -.24, zlow + .02), (.545, .02, zlow), (.510, .26, zlow + .02)]]
                with b.at(*((T(hx, 0, 0), MIRROR, T(-hx, 0, 0)) if s < 0 else ())):
                    lsheet(b, [[(hx + px, hy + py, pz) for px, py, pz in r] for r in rows], t=.050, trim=.066, tmat=G, rise=.014, rivets=[(.5, .18), (.5, .78)], rivet_r=.026)
            # shin: fluted pillar
            N_ = BA.shin_surf(hx, hy)
            C_ = body_surf([(2.52, 2.52, .425, .455, .46, hx, hy), (2.05, 2.05, .442, .462, .48, hx, hy), (1.60, 1.60, .425, .435, .45, hx, hy), (1.22, 1.22, .405, .415, .43, hx, hy)], n=2.35)
            tear(b, C_, -38 if right else 22, 1.92, .25 if right else .20, .15, 70, 0 if right else 2)
            tear(b, N_, 170 if right else 205, 2.02, .27, .16, -50, 2 if right else 1)
            for z_ in (2.12, 1.84, 1.58):
                rib(b, C_, z_, 24, 336, -.080, w=.080, h=.028, n=10)
            for s in (1, -1):
                ram(b, N_(s * 62, 2.20, -.100), N_(s * 62, 1.58, -.095), .044)
                duct(b, C_, [(s * 26, 2.16), (s * 30, 1.86), (s * 26, 1.56)], .030, -.084, mat=BR)
                duct(b, C_, [(s * 44, 2.16), (s * 48, 1.86), (s * 44, 1.56)], .026, -.082)
                duct(b, N_, [(s * 84, 2.24), (s * 90, 1.92), (s * 84, 1.62)], .034, -.078, mat="copper")
                duct(b, N_, [(s * 138, 2.30), (s * 142, 1.96), (s * 136, 1.68)], .030, -.060, mat=BR, n=1)
                duct(b, N_, [(s * 160, 2.32), (s * 164, 1.96), (s * 160, 1.62)], .026, -.056, n=1)
            k, a0, a1 = 11, -113, 45
            with b.hidden():
                b.plate(wrap(C_, (a0, a1), 2.42, 1.28, -.120), us=9, vs=2, t=.01, mat=DK, bevel=0, back=False, smooth=60)
            us, dp = [], []
            for i in range(k):
                us += [(i + e) / k for e in (0, .24, .40, .84)]
                dp += [0, 0, -1, -1]
            us, dp = us + [1.0], dp + [0]
            deep = pl(list(zip(us, dp)))
            fl = pl([(0, 0), (.055, 0), (.10, 1), (.90, 1), (.945, 0), (1, 0)])
            col = keep(b, b_plate, lambda u, v: C_(lerp(a0, a1, u), lerp(2.46, 1.24, v), .006 + .036 * deep(u) * fl(v)), us, [0, .055, .10, .5, .90, .945, 1], t=.045, mat=IRON, bevel=0, back=False, smooth=24)
            hoop(b, C_, a0 - 2, a1 + 2, [(2.500, .010), (2.490, .050), (2.430, .056), (2.405, .018)], n=14)
            hoop(b, C_, a0 - 2, a1 + 2, [(2.395, .018), (2.380, .032), (2.350, .030), (2.345, .008)], mat=IRON, n=14)
            hoop(b, C_, a0 - 2, a1 + 2, [(1.345, .008), (1.335, .034), (1.300, .036), (1.285, .014)], mat=IRON, n=14)
            hoop(b, C_, a0 - 2, a1 + 2, [(1.290, .016), (1.276, .056), (1.226, .060), (1.210, .012)], n=14)
            # patch on the pillar: the left one is closed with a riveted plate, the right one still has the mechanics' number
            m = aim(C_(-32, 1.92, .010), C_(-32, 1.92, 1), up=(0, 0, 1))
            if right:
                numerals(b, aim(C_(-3, 2.03, .012), C_(-3, 2.03, 1), up=(0, 0, 1)), "II", .15, .010)
            else:
                P = lambda u, v: C_(lerp(-58, -10, u), lerp(2.12, 1.72, v) + .03 * (u - .5), .034)
                pt = keep(b, armour, P, [0, .5, 1], [0, .5, 1], t=.045, trim=.034, back=False, smooth=12)
                for i, uv in enumerate(((.13, .14), (.87, .14), (.13, .86), (.87, .86), (.5, .14), (.5, .86))):
                    odd(b, pt(*uv), i, .7)
            # outer side: ivory shell with the free seat; rear shell; both strapped to the pillar
            ow = armour(b, wrap(N_, (49, 136), [(0, 2.34), (.45, 2.38), (1, 2.40)], [(0, 1.38), (.18, 1.33), (.84, 1.33), (1, 1.44)], .016), us=[0, .18, .5, .84, 1], vs=[0, .33, .66, 1], t=.055, trim=.042,
                        rivets=[(.10, .07), (.90, .07), (.10, .92), (.88, .90)])
            pad(b, BA.seat_shin(), t=.046, trim=.026, back=False)
            cb = keep(b, armour, wrap(N_, (142, 242), [(0, 2.40), (.5, 2.48), (1, 2.38)], [(0, 1.44), (.16, 1.34), (.84, 1.34), (1, 1.44)], .024), [0, .16, .5, .84, 1], [0, .33, .66, 1], t=.055, trim=.044, rivets=[(.10, .5), (.90, .5)], smooth=12)
            for zz in (2.16, 1.60):
                for t0, t1 in ((128, 156), (228, 254)):
                    A = linspace(t0, t1, 4)
                    strap(b, [N_(a, zz, .034) for a in A], [N_(a, zz, .1) - N_(a, zz, 0) for a in A], .040, .020, buckle=.5)
            joint(b, cb, [(.5, .10), (.5, .5), (.5, .92)], .006)

            def side():
                b.piston((hx + .30, hy + .06, 1.52), (hx + .30, hy + .06, 1.04), r=.046, segs=7)
            twice(b, side, hx)
            # stepped base: three courses, the middle one is new
            tp = lambda k, w, f_, r_: plan([(0, -f_), (.270 * k, -f_), (w, -.270 * k), (w, .300 * k), (.260 * k, r_), (0, r_)])
            E1, E2, E3 = work([(1, tp(1.0, .440, .475, .485))]), work([(1, tp(1.16, .530, .585, .545))]), work([(1, tp(1.34, .635, .700, .615))])
            at = lambda S_: (lambda t, z_, o=0.0: V((*S_(t, 1, o).xy, z_)))
            block(b, at(E1), 10, [(1.00, 0), (1.190, 0), (1.222, -.035)], [CAST, CAST], caps=(False, True))
            E2s = lambda t, z_, o=0.0: at(E2)(t, z_, o + .05 * (1.03 - z_))
            ta = face(b, E2s, -2.48, 2.48, 1.030, .790, off=.0, t=.055, trim=.040, rows="L2 R2", rivets=[(.145, .5), (.345, .5), (.655, .5), (.855, .5)], rivet_r=.024, back=False)
            tb = face(b, E2s, 2.52, 7.48, 1.030, .790, off=.0, t=.055, trim=.040, rivets=[(.145, .5), (.345, .5), (.655, .5), (.855, .5)], rivet_r=.024, back=False)
            block(b, at(E2), 10, [(1.000, -.060), (1.032, -.010), (1.034, -.16)], [IV, IV], caps=(False, False), bevel=0)
            block(b, at(E3), 10, [(.700, -.10), (.560, -.085), (.560, 0), (.770, 0), (.803, -.035), (.803, -.16)], [DK, CAST, CAST, CAST, CAST], caps=(False, False))
            for i, t in enumerate((-2.5, -1.5, -.5, .5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5)):
                odd(b, aim(at(E3)(t, .672), at(E3)(t, .672, 1), up=(0, 0, 1)), i + 3 * right, 1.0)
            for t in (-1.0, 1.0):            # wedges driven between the courses
                p = at(E2)(t, 1.034, -.045)
                wedge(b, T(*p) @ R("Z", -90), .12, .10, .040)
            chip(b, ta, "B", .30 if right else .68, .12, 15 + right)
    with b.at(SP.foot_matrix()):
        foot(b, right)


def b_plate(b, P, us, vs, **kw):
    return b.plate(P, us=us, vs=vs, **kw)


def claw(b, x0, x1, y1, w, mode, seed=0):
    """One claw on the toe hinge. mode: iron = loot with a worn steel point, new = ivory with a gold ferrule."""
    Y = SP.toe_y
    f = lambda y: lerp(x0, x1, (y - Y) / (y1 - Y))
    secs = [(Y + .02, 1.0, .030, .330), (Y - .12, 1.04, .020, .415), (Y - .27, .96, .012, .385), (lerp(Y, y1, .70), .78, .004, .262), (lerp(Y, y1, .87), .54, 0, .140), (y1, .20, 0, .030)]
    ring = lambda y, k, z0, z1: [V((f(y) + px * w * k, y, z)) for px, z in ((-.96, z0), (.96, z0), (1, lerp(z0, z1, .55)), (.58, z1), (-.58, z1), (-1, lerp(z0, z1, .55)))]
    IRN = IV if mode == "new" else IRON
    b.loft([ring(*s) for s in secs], mats=[IRN, IRN, IRN, IRN, ST], bevel=.009, smooth=14)
    if mode == "new":
        b.pieces[-1]["armour"] = True
        y = lerp(Y, y1, .87)
        g = lambda y, e: [V((f(y) + (v.x - f(y)) * (1 + e), y, v.z * (1 + e))) for v in ring(y, .54, .0, .140)]
        b.loft([g(y + .050, .16), g(y + .050, .46), g(y - .030, .16), g(y - .030, .0)], mat=G, caps=(False, False), smooth=12)
        p = V((f(Y - .20), Y - .20, .404))
        odd(b, aim(p, p + V((0, -.15, 1))), 0, 1.0)
    else:
        for s in (-1, 1):                     # casting seam and a bolt through the knuckle
            p = V((f(Y - .13) + s * w * 1.02, Y - .13, .215))
            odd(b, aim(p, p + V((s, 0, .1)), up=(0, 0, 1)), seed + s, .9)


def foot(b, right=False):
    """Stepped base plate of the Colossus with gusset webs; three claws on the toe hinge. The outer claw of the right foot is new."""
    Y = SP.toe_y
    oc = lambda w, y0, y1, c: [(-w + c, y0), (w - c, y0), (w, y0 + c), (w, y1 - c), (w - c, y1), (-w + c, y1), (-w, y1 - c), (-w, y0 + c)]
    ring = lambda w, y0, y1, c, z: [V((px, py, z)) for px, py in oc(w, y0, y1, c)]
    with b.bone("foot.L"):
        b.prism(oc(.560, Y + .030, .490, .11), .060, mat="rubber", bevel=0)
        b.loft([ring(.590, Y + .010, .520, .13, .045), ring(.610, Y, .540, .135, .065), ring(.610, Y, .540, .135, .175), ring(.580, Y + .025, .515, .13, .205)], mat=CAST, bevel=.007, smooth=12)
        cast(b)
        b.loft([ring(.520, Y + .070, .460, .12, .200), ring(.520, Y + .070, .460, .12, .330), ring(.495, Y + .092, .436, .115, .362)], mat=IV, bevel=.006, smooth=12)
        b.pieces[-1]["armour"] = True
        b.loft([ring(.528, Y + .062, .468, .122, .205), ring(.542, Y + .050, .480, .126, .212), ring(.540, Y + .052, .478, .126, .238), ring(.521, Y + .069, .461, .12, .250)], mat=G, caps=(False, False), smooth=12)
        b.loft([ring(.410, -.360, .330, .10, .350), ring(.360, -.290, .270, .09, .470), ring(.330, -.240, .220, .08, .640)], mat=CAST, bevel=.007, smooth=12)
        cast(b)
        b.cyl((-.37, 0, SP.ankle_z), (.37, 0, SP.ankle_z), .130, segs=14, mat=GN, bevel=0)
        b.cyl((-.41, 0, SP.ankle_z), (.41, 0, SP.ankle_z), .070, segs=10, mat=G, bevel=0)
        with b.at(T(0, 0, .56)):
            b.box((.60, .36, .46), mat=DK, bevel=0, taper=(.8, .8))
        for a, n, r0, r1 in ((0, (-.24, 0, .24), .27, .50), (180, (-.22, .22), .25, .42), (90, (-.18, .14), .34, .50), (270, (-.14, .18), .34, .50)):      # webs, as on the foot of the Colossus
            for px in n:
                with b.at(R("Z", a), T(px, 0, 0), R("Z", -90)):
                    web(b, [(r0 - .05, .345), (r1, .345), (r1, .385), (r1 - .06, .410), (r0 + .01, .560), (r0 - .05, .560)], .052)
        for i, (px, py) in enumerate(((-.545, -.30), (-.545, .20), (.545, -.30), (.545, .20), (-.30, .485), (.30, .485))):
            odd(b, T(px, py, .204), i + right, .95)
        for s in (-1, 1):
            odd(b, aim((s * .520, -.06, .290), (s * 2, -.06, .290), up=(0, 0, 1)), 1, .9)
        mud(b, oc(.614, Y - .004, .544, .137), .095, 3 + right)
    with b.bone("toe.L"):
        b.cyl((-.545, Y - .010, .205), (.545, Y - .010, .205), .082, segs=12, mat=GN, bevel=0)
        for s in (-1, 1):
            b.cyl((s * .535, Y - .010, .205), (s * .600, Y - .010, .205), .060, .052, segs=6, mat=G, bevel=0)
        b.prism([(-.500, Y + .0), (.500, Y + .0), (.470, Y - .26), (-.470, Y - .26)], .070, mat="rubber", bevel=0)
        for i, (x0, x1, y1, w) in enumerate(((-.370, -.455, -1.105, .158), (0, 0, -1.235, .165), (.370, .455, -1.105, .158))):
            claw(b, x0, x1, y1, w, "new" if right and i == 2 else "iron", seed=i)
