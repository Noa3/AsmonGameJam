"""Aether core (ENM-AETHERCORE), 9 m: the last target of the game, and the last thing the player looks at.

Idea: an iron fist clenched around a stolen heart, and the heart is growing out between its fingers. Half cathedral
reliquary (lancet arches, thirteen strokes of a clock), half furnace (grate, soot, gauges, chains into the floor).
Design: variant B of docs/concepts/aethercore.jpg, chosen by Noa. Crystal in the style of Kite's pendant.

Parts      core (the crystal), cradle (its collar), drum, anchors (chains and
           cables to the floor), ring (turning beam ring), claw_1 .. claw_6
Damaged    claw_<n>_broken (stump), drum_broken (burnt out), same place, hidden until the part breaks
Shards     core_shard_01 .. 24.glb: origin in the middle of the piece, axes of the bone shard_<nn>. Under a BoneAttachment3D on
           that bone they make up the crystal exactly (the way of shield_shard_* on the Iron Paladin)
Surfaces   `machine` and `aether_core` (aether_core.gdshader: tell_color, charge, dying per instance)

Claw n stands at 30 + 60 * (n - 1) degrees: 0 is the front, 90 the left of the machine. The front stays open.
Claw 1 was mended with iron straps, claw 6 is overgrown, the drum is torn open between claws 5 and 6.

Bones
  root > crystal (rise along Y, turn about Y) > shard_01 .. shard_24
  root > ring_turn (turn about Y) > beam_1 .. beam_4    empty, +Y = direction of the beam; 1 is the large head in front
  root > claw_<n>_a > claw_<n>_b > claw_<n>_c > claw_<n>_tip       +X of each bone is its hinge, positive angles open
  root > ram_<n>_1a, claw_<n>_a > ram_<n>_1b and ram_<n>_2a, claw_<n>_b > ram_<n>_2b     cylinder and rod: aim each
      pair at each other (turn about X only). game/src/enemies/AetherCoreRig.gd does all of this.
  root > vent_1 .. vent_4    empty, steam, +Y = direction
"""
import math
import os
import random
import sys

import numpy as np
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aethercrystal as C
import fracture as FR
from aegis import ship as SH
from aegis.assets import Asset, skin
from aegis.geo import Build, R, S, T, aim, bezier, body_surf, lerp, linspace, wrap

if os.environ.get("AEGIS_DRAFT"):            # quick look: fewer occlusion rays
    _bake = SH.bake_ao
    SH.bake_ao = lambda ob, others=(), **k: _bake(ob, others, **{**k, "rays": 8})

TAU = 2 * math.pi
GN, DK, BR, OLD, TMP, CU, ST, IV = "gun", "dark", "brass", "old_iron", "temper", "copper", "steel", "ivory"
ANG = {n: 30 + 60 * (n - 1) for n in range(1, 7)}
MENDED, GROWN, TORN_BAY = 1, 6, 300


# ------------------------------------------------------------------ frames
def out(a, r, z):
    a = math.radians(a)
    return V((math.sin(a) * r, -math.cos(a) * r, z))


def face_out(r, z, tilt=0):
    """Frame on the front side whose +Z points outwards (tilt degrees upwards) and +Y up."""
    return T(0, -r, z) @ R("X", 90 - tilt)


def side(w):
    """Outline (x outwards, y up) extruded over the width w across the radial plane."""
    return Matrix(((0, 0, -1, w / 2), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def wave(a, seed=0.0):
    """Smooth noise -1..1 around the drum, a in degrees."""
    a = math.radians(a)
    return (math.sin(a * 5 + seed) + math.sin(a * 11 + seed * 2.3 + 1) * .7 + math.sin(a * 23 + seed * 1.7 + 2) * .5) / 2.2


def closed(b, vs, fs, mat, **k):
    """Adds a closed solid with its faces turned outwards."""
    vol = sum(vs[f[0]].dot(vs[f[i]].cross(vs[f[i + 1]])) for f in fs for i in range(1, len(f) - 1))
    return b.add(vs, fs if vol > 0 else [f[::-1] for f in fs], mat, **k)


def loop(b, path, r, sides=5, mat=GN, flat=1.0):
    """Closed wire along a flat closed path: chain links, eyes, hand wheels."""
    P = [V(p) for p in path]
    n = len(P)
    up = sum((P[i].cross(P[(i + 1) % n]) for i in range(n)), V()).normalized()
    vs = []
    for i, p in enumerate(P):
        t = (P[(i + 1) % n] - P[i - 1]).normalized()
        o = t.cross(up)
        vs += [p + (o * math.cos(TAU * k / sides) + up * math.sin(TAU * k / sides) * flat) * r for k in range(sides)]
    fs = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) % n * sides + (k + 1) % sides, (i + 1) % n * sides + k)
          for i in range(n) for k in range(sides)]
    return closed(b, vs, fs, mat, smooth=75)


def oval(L, w, n=7):
    """Stadium around the origin, long side along Z."""
    h = (L - w) / 2
    return [V((math.cos(t) * w / 2, 0, math.sin(t) * w / 2 + (h if math.sin(t) > 0 else -h))) for t in (TAU * (k + .5) / n for k in range(n))]


def chain(b, a, c, size=.27, wire=.036, mat=OLD, sag=.0):
    a, c = V(a), V(c)
    pitch = size - 2.1 * wire
    n = max(2, round((c - a).length / pitch))
    pts = [a.lerp(c, i / n) - V((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i in range(n):
        m = aim(pts[i], pts[i + 1], up=(0, 0, 1))
        with b.at(m @ T(0, 0, (pts[i + 1] - pts[i]).length / 2) @ R("Z", 90 * (i % 2) + 14 * wave(i * 40, 1))):
            loop(b, oval(size, size * .62), wire, 4, mat)


def hexbolt(b, m, r=.04, h=.04, mat=GN):
    with b.at(m):
        b.lathe([(r, 0), (r * .94, h * 1.1)], segs=6, mat=mat, caps=(False, True), smooth=20)


def stud(b, m, r=.022, mat=BR, segs=5):
    """Rivet head for places that are seen by the dozen: a third of the triangles of Build.rivet."""
    with b.at(m):
        b.lathe([(r, 0), (r * .62, r * .62)], segs=segs, mat=mat, caps=(False, True), smooth=75)


def braid(b, path, r=.075, n=5, mat=CU, strands=3, twist=5.2):
    """Rope of thick copper strands along control points."""
    P = bezier(path, n)
    acc = [0.0]
    for p, q in zip(P, P[1:]):
        acc.append(acc[-1] + (q - p).length)
    for s in range(strands):
        nrm, line = None, []
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            nrm = t.orthogonal().normalized() if nrm is None else (nrm - t * nrm.dot(t)).normalized()
            bi = t.cross(nrm)
            w = TAU * s / strands + acc[i] * twist / (r / .075)
            line.append(p + (nrm * math.cos(w) + bi * math.sin(w)) * r * .55)
        b.tube(line, r * .58, 4, mat, caps=(False, False))
        b.pieces[-1]["smooth"] = 80


def slab(b, rings, mat, smooth=35, bevel=0.0):
    return b.loft(rings, mat=mat, smooth=smooth, bevel=bevel)


# ------------------------------------------------------------------ the crystal and what holds it
def core(b):
    with b.bone("crystal"):
        C.add_body(b)


def cradle(b):
    """Brass collar under the crystal: a cup on a polished shaft, six prongs, young crystals between them."""
    with b.bone("crystal"):
        b.lathe([(.20, .95), (.20, 1.86), (.33, 1.90), (.33, 1.98), (.26, 2.02), (.42, 2.14), (.70, 2.32), (.80, 2.46), (.80, 2.53),
                 (.71, 2.57), (.56, 2.46), (.22, 2.28)], segs=24, mats=[ST, BR, BR, DK, BR, BR, "filigree", "filigree", BR, TMP, TMP], caps=(False, False))
        for k in range(18):
            with b.at(R("Z", 20 * k + 10)):
                stud(b, face_out(.80, 2.495), .027, "gold", 6)
        # prongs grip the edges of the prism; two stay short because a side crystal stands in their way
        for a, reach in ((38, .34), (98, .12), (158, None), (218, .46), (278, .24), (338, None)):
            o = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))

            def rho(y, planes=C.HULL):
                return min((d - n.y * y) / n.dot(o) for n, d in planes if n.dot(o) > .05)
            side_d = rho(0, C.HULL[:6])
            ys = next(y for y in linspace(-2.6, 0, 131) if rho(y) >= side_d - 1e-6)          # height of the shoulder
            if reach is None:
                pts = [(.64, -2.50, .33, .09), (max(rho(-2.25) + .12, .68), -2.25, .29, .09), (rho(-2.02) + .09, -2.02, .22, .08),
                       (rho(-1.90) + .05, -1.90, .16, .06), (rho(-1.80) + .03, -1.80, .10, .04), (rho(-1.72) + .01, -1.72, .03, .02)]
            else:
                pts = [(.64, -2.50, .33, .09), (max(rho(-2.15) + .14, .70), -2.15, .29, .09), (rho(-1.72) + .09, -1.72, .23, .08),
                       (side_d + .05, ys, .20, .07), (side_d + .055, ys + reach, .16, .06), (side_d - .012, ys + reach + .17, .04, .02)]
            rings = []
            for k, (r, y, w, t) in enumerate(pts):
                q, p = pts[min(k + 1, 5)], pts[max(k - 1, 0)]
                dr, dy = q[0] - p[0], q[1] - p[1]
                L = math.hypot(dr, dy)
                nx, nz = dy / L, -dr / L
                z = y + C.CENTRE.z
                rings.append([V((sx * w / 2, -(r + nx * o), z + nz * o)) for sx, o in ((-1, 0), (-.55, t), (.55, t), (1, 0), (.9, -.02), (-.9, -.02))])
            with b.at(R("Z", a)):
                slab(b, rings, BR, 30)
                for k in (1, 3):
                    r, y, w, t = pts[k]
                    stud(b, face_out(r + t * .9, y + C.CENTRE.z, 30 if k == 1 else 0), .044, ST, 6)
        r = random.Random(8)
        for k in range(15):           # young crystals in the cup
            a = 24 * k + r.uniform(-8, 8)
            L = r.uniform(.38, .88) * (1.3 if 200 < a % 360 < 340 else 1)
            C.grow(b, out(a, .54 + .10 * r.random(), 2.42), out(a, r.uniform(.8, 1.4), r.uniform(.6, 1.0)), L, r.uniform(.15, .21), seed=1 + k)


# ------------------------------------------------------------------ drum
R0, Z0, Z1 = 2.28, .36, 1.10         # wall of the gallery
LIFT = .74


def gallery(a0, a1):
    """pos(x, y, h) on the wall of one bay; x runs to the machine's left, y up from Z0."""
    W = R0 * math.radians(a1 - a0)
    return W, FR.on(lambda u, v: out(lerp(a0, a1, u), R0 - .05 * (1 - v), lerp(Z1, Z0, v)), W, LIFT)


def lancet(cx, w, y0, y1):
    k = w / 2
    s = y1 - w * .95
    return [(cx - k, y0), (cx + k, y0), (cx + k, s), (cx + k * .86, s + w * .36), (cx + k * .48, s + w * .70), (cx, y1),
            (cx - k * .48, s + w * .70), (cx - k * .86, s + w * .36), (cx - k, s)]


def bay(b, c, dead=False):
    """One sixth of the gallery between two buttresses, pierced by pointed arches."""
    a0, a1 = c - 27, c + 27
    W, pos = gallery(a0, a1)
    rect = [(W * k / 12, 0) for k in range(13)] + [(W * k / 12, LIFT) for k in range(12, -1, -1)]
    m = W / 2
    if c == TORN_BAY:
        hole, pts, bent = FR.petals(pos, (m + .06, .38), 8, .34, .17, seed=6, rho=.11)
        k0 = len(b.pieces)
        FR.sheet(b, bent, rect, [hole], pts=FR.grid(rect, .17, holes=[hole]) + pts, t=.05, mat=OLD, wall=GN, back=False, bevel=0)
        return
    if c == 0:
        holes = [lancet(m, .92, .05, .70), lancet(m - .68, .17, .10, .50), lancet(m + .68, .17, .10, .50), lancet(m - .92, .13, .10, .42), lancet(m + .92, .13, .10, .42)]
    else:
        holes = [lancet(m + .40 * k, .24, .08, .66 - .05 * abs(k)) for k in range(-2, 3)]
    FR.sheet(b, pos, rect, holes, step=.24, t=.07, mat=OLD, wall=TMP, back=False, bevel=0)
    for h in holes:
        FR.border(b, pos, h, w=-.026 if c else -.032, h=.022, mat=BR, bevel=0)
    if c == 0:                                  # furnace mouth: bars, a cross bar, a lintel with two hinges
        for k in range(-3, 4):
            top = .66 - .05 * k * k * .55
            bow = .05 * (k % 2) if not dead else .16 * wave(k * 50, 3)
            p = [pos(m + .125 * k, .03, -.06), pos(m + .125 * k + bow * .3, .30, -.05 + bow), pos(m + .125 * k, top, -.06)]
            b.tube(p if k % 2 or dead else [p[0], p[2]], .022, 6, GN, caps=(False, False))
        b.tube([pos(m + x, .27, -.02) for x in (-.46, -.15, .15, .46)], .026, 6, GN)
        r = random.Random(4)
        for k in range(7):                      # the fuel: broken Aether on the grate
            a = -9 + 3.0 * k + r.uniform(-1, 1)
            C.grow(b, out(a, 2.02, .36), out(a + r.uniform(-25, 25), r.uniform(.05, .35), 1), r.uniform(.18, .36), .24, seed=70 + k, dull=dead)


def buttress(b, chained=True):
    """Riveted rib between two bays, with the lug that takes the chain."""
    with b.at(side(.30)):
        b.prism([(2.15, .20), (2.60, .20), (2.60, .44), (2.50, .52), (2.47, .90), (2.38, 1.08), (2.15, 1.10)], .30, mat=GN, bevel=.010)
    with b.at(side(.38)):
        b.prism([(2.2, .88), (2.50, .88), (2.50, .95), (2.2, .97)], .38, mat=BR, bevel=.008)
        b.prism([(2.2, .44), (2.63, .44), (2.63, .50), (2.2, .52)], .38, mat=BR, bevel=.008)
    for sx in (-1, 1):
        for z in (.60, .69, .78):
            stud(b, face_out(2.485, z) @ T(sx * .105, 0, 0), .025, BR)
    with b.at(T(0, 0, 0)):
        for sx in (-1, 1):
            with b.at(T(sx * .062, 0, 0) @ side(.03)):
                b.prism([(2.44, .58), (2.62, .60), (2.68, .68), (2.62, .76), (2.44, .78)], .03, mat=OLD, bevel=0)
        b.cyl((-.10, -2.61, .68), (.10, -2.61, .68), .03, segs=6, mat=ST, bevel=0)


def gauge(b, m, r, needle=60, tilt=0):
    """Pressure gauge facing +Z, needle in degrees from straight up, red field on the right."""
    with b.at(m):
        b.lathe([(r * .7, -.10), (r, -.03), (r * 1.12, 0), (r * 1.12, .03), (r, .055), (r * .90, .035)], segs=14, mats=[GN, BR, BR, BR, BR], caps=(False, False))
        b.lathe([(r * .92, .034), (0, .035)], segs=14, mat="bone", caps=(False, False))
        for k in range(9):
            a = math.radians(-120 + 30 * k)
            o, t = V((math.sin(a), math.cos(a), 0)), V((math.cos(a), -math.sin(a), 0))
            w = .035 if k < 6 else .075
            q = [o * r * .62 - t * r * w, o * r * .62 + t * r * w, o * r * .84 + t * r * w, o * r * .84 - t * r * w]
            b.add([p + V((0, 0, .040)) for p in q], [(0, 1, 2, 3)], "crimson" if k > 5 else DK)
            n = (q[1] - q[0]).cross(q[2] - q[1]).z
            if n < 0:
                b.pieces[-1]["f"] = [f[::-1] for f in b.pieces[-1]["f"]]
        with b.at(R("Z", -needle)):
            b.prism([(-r * .05, -r * .18), (r * .05, -r * .18), (0, r * .74)], .012, mat=DK, bevel=0, back=False)
            b.pieces[-1]["v"] = b.pieces[-1]["v"] + np.array((b.matrix.to_3x3() @ V((0, 0, .042)))[:])
        b.lathe([(r * .11, .04), (r * .11, .065), (0, .07)], segs=8, mat=BR, caps=(False, False))


CROWN = [(2.06, 1.66, DK), (2.36, 1.67, BR), (2.43, 1.70, BR), (2.43, 1.73, GN), (2.38, 1.755, GN), (2.36, 1.93, BR), (2.41, 1.95, BR), (2.41, 1.99, BR),
         (2.34, 2.02, OLD), (2.24, 2.12, OLD), (2.08, 2.215, OLD), (2.02, 2.25, BR), (2.02, 2.32, "filigree"), (1.90, 2.385, BR), (1.76, 2.385, BR), (1.69, 2.32, TMP),
         (1.60, 2.18, TMP), (1.34, 1.94, TMP), (1.00, 1.76, GN), (.72, 1.64, DK), (.62, 1.45, DK), (.60, 1.10, DK)]


def crown(b, dead=False):
    """The upper half of the drum: clock band, dome, engraved rim and the scorched bowl under the crystal."""
    arcs = [(0, 360)] if not dead else [(17, 163), (196, 281), (318, 344)]
    for a0, a1 in arcs:
        full = a1 - a0 >= 360
        n = 54 if full else max(4, round((a1 - a0) / 5))
        prof, mats = [(r, z) for r, z, _ in CROWN], [m for _, _, m in CROWN[:-1]]
        if dead:
            mats = [{BR: OLD, "filigree": TMP, OLD: GN}.get(m, m) for m in mats]
        k0 = len(b.pieces)
        with b.at(R("Z", a0 - 90)):
            if full:
                b.lathe(prof[:16], segs=n, mats=mats[:15], caps=(False, False))
                b.lathe(prof[15:], segs=30, mats=mats[15:], caps=(False, False))
            else:
                b.lathe(prof, segs=n, mats=mats, caps=(False, False), arc=a1 - a0)
        if dead:                                # broken ends, glowing in places, and a rim that sagged in the heat
            for a, flip in ((a0, False), (a1, True)):
                P = [out(a, r, z) for r, z in prof]
                mid = [out(a + wave(a + 9 * i, 2) * 2, (r + 1.9) / 2 - .05, z * .6 + .76) for i, (r, z) in enumerate(prof)]
                for i in range(len(P) - 1):
                    f = [P[i], P[i + 1], mid[i + 1], mid[i]]
                    b.add(f if flip else f[::-1], [(0, 1, 2, 3)], "heat" if 9 < i < 15 and (i + int(a)) % 3 else GN)
            for p in b.pieces[k0:]:
                v = p["v"]
                r = np.hypot(v[:, 0], v[:, 1])
                a = np.degrees(np.arctan2(v[:, 0], -v[:, 1])) % 360
                near = np.minimum(np.abs(a - a0 % 360), np.abs(a - a1 % 360))
                end = np.exp(-(near / 9.0) ** 2) * np.clip((v[:, 2] - 1.75) / .5, 0, 1)
                sag = np.array([wave(x, 4) for x in a]) * np.clip((v[:, 2] - 1.9) / .4, 0, 1)
                k = 1 + (.16 * end + .035 * sag) / np.maximum(r, .5)
                v[:, 0] *= k
                v[:, 1] *= k
                v[:, 2] -= .13 * end + .06 * np.maximum(sag, 0)
    if not dead:                                # thirteen strokes of a clock: twelve of brass, the thirteenth is crystal
        for k in range(1, 13):
            with b.at(R("Z", 360 / 13 * k) @ face_out(2.368, 1.842, 6)):
                b.box((.042, .135, .026), "gold", bevel=0, taper=(.7, .9), center=False)
        with b.at(face_out(2.36, 1.846, 6)):
            b.gem(.13, .205, .05, frame="gold", fw=.030, fd=.030)
        for k in range(44):                     # engraved teeth on the rim
            with b.at(R("Z", 360 / 44 * k) @ T(0, -1.962, 2.3535) @ R("X", 28.4)):
                b.prism([(-.075, -.045), (.075, -.045), (0, .050)], .012, mat=DK if k % 11 else "gold", bevel=0, back=False)


def clevis(b, dead=False):
    """Two cheeks on the crown that carry the axle of a claw."""
    for sx in (-1, 1):
        with b.at(T(sx * .385, 0, 0) @ side(.085)):
            r, z = J[0]
            arc = [(r + .28 * math.cos(t), z + .28 * math.sin(t)) for t in linspace(-.5, math.pi + .1, 6)]
            b.prism([(1.80, 2.16), (2.38, 1.98)] + arc, .085, mat=GN, bevel=.009, side_mat=GN)
    with b.at(side(.94)):
        b.prism([(1.84, 2.20), (2.44, 1.94), (2.47, 2.01), (1.87, 2.275)], .94, mat=BR if not dead else OLD, bevel=0)
    for sx in (-1, 1):
        for r, z in ((2.34, 2.065), (2.02, 2.205)):
            hexbolt(b, T(sx * .455, -r, z) @ R("X", 24), .036, .035, ST)


def lower(b, dead=False):
    """Everything below the ring."""
    b.lathe([(2.62, 0), (2.62, .085), (2.56, .12), (2.56, .20), (2.42, .235)], segs=54, mat=GN, caps=(False, False))
    b.lathe([(2.42, .225), (2.48, .255), (2.48, .315), (2.40, .345), (2.26, .36)], segs=54, mat=BR if not dead else OLD, caps=(False, False))
    b.lathe([(2.20, 1.08), (2.44, 1.10), (2.44, 1.175), (2.34, 1.20), (2.02, 1.20)], segs=54, mats=[GN, GN, GN, BR], caps=(False, False))
    for k in range(30):
        if k % 5 != 2:
            with b.at(R("Z", 12 * k + 6)):
                hexbolt(b, T(0, -2.585, .10) @ R("X", 32), .040, .045, GN)
    for k in range(24):
        with b.at(R("Z", 15 * k + 7.5)):
            stud(b, face_out(2.44, 1.137), .026, BR)
    # hearth behind the arches: dark louvres, hot slits between them
    rows, mats = [], []
    for k in range(4):
        z = .40 + .175 * k
        rows += [(2.13, z), (2.02, z + .105)]
        mats += [DK, ("heat" if not dead else DK)]
    rows += [(2.10, .40 + .175 * 4), (2.0, 1.20)]
    mats += [DK, DK]
    b.lathe(rows, segs=32, mats=mats[:len(rows) - 1], caps=(False, False), smooth=20)
    for c in range(0, 360, 60):
        bay(b, c, dead)
    for a in ANG.values():
        with b.at(R("Z", a)):
            buttress(b)
    # crystals that broke through the wall and run down to the floor; below the ring nothing may stand higher than 1.1 m
    r = random.Random(21)
    for k in range(9):                          # out of the torn wall
        a = TORN_BAY + r.uniform(-10, 11)
        z = r.uniform(.50, .90)
        C.grow(b, out(a, 2.02, z), out(a + r.uniform(-40, 40), 1, r.uniform(-.75, -.05) if z > .62 else r.uniform(-.4, .2)), r.uniform(.45, .95), r.uniform(.14, .20),
               seed=20 + k, dull=dead)
    for k in range(13):                         # a bank on the base and the floor, largest in the middle
        q = (k - 6) / 6
        a, rad = TORN_BAY + 17 * q + r.uniform(-2, 2), (2.55, 2.86, 3.14)[k % 3]
        L = (1.05 - .55 * abs(q)) * (1, .82, .55)[k % 3] * r.uniform(.85, 1.1)
        C.grow(b, out(a, rad, .03 if k % 3 else .10), out(a + 38 * q + r.uniform(-15, 15), (.35, .75, 1.1)[k % 3], 1), L, r.uniform(.17, .23), seed=35 + k, dull=dead)


def upper(b, dead=False):
    """Everything above the ring that does not move."""
    crown(b, dead)
    for a in ANG.values():
        with b.at(R("Z", a)):
            clevis(b, dead)
    if not dead:                                # three gauges in front, needles in the red
        for a, r, nd in ((-11.5, .125, 82), (0, .185, 104), (11.5, .125, 47)):
            with b.at(R("Z", a)):
                gauge(b, face_out(2.33, 2.19 if a else 2.235, 30), r, nd)
        for a in (-5.6, 5.6):
            b.tube([out(a * 1.7, 2.25, 2.16), out(a, 2.20, 2.13), out(a * .5, 2.25, 2.15)], .022, 6, CU, caps=(False, False))
        with b.at(R("Z", 120)):
            gauge(b, face_out(2.33, 2.20, 30), .15, -20)
    for a in (60, 240):                         # relief valves
        with b.at(R("Z", a) @ T(0, -2.19, 2.10) @ R("X", 24)):
            b.lathe([(.13, 0), (.13, .05), (.085, .07), (.085, .20), (.12, .22), (.12, .27), (.07, .31), (.07, .42), (.105, .45), (.105, .50), (.06, .50), (.05, .40)],
                    segs=12, mats=[GN, GN, CU, CU, BR, BR, CU, CU, TMP, TMP, DK], caps=(False, False))
            if not dead:
                b.tube([(.085, 0, .14), (.20, 0, .15), (.27, .02, .04), (.27, .04, -.10)], .028, 6, CU, caps=(False, False))
    with b.at(R("Z", 180) @ T(0, -2.20, 2.12) @ R("X", 40)):       # hand wheel at the back
        b.lathe([(.11, 0), (.11, .04), (.045, .06), (.045, .22)], segs=10, mat=GN, caps=(False, True))
        loop(b, [V((.21 * math.cos(TAU * k / 14), .21 * math.sin(TAU * k / 14), .20)) for k in range(14)], .024, 5, "crimson" if not dead else OLD)
        for k in range(5):
            t = TAU * k / 5
            b.tube([(.03 * math.cos(t), .03 * math.sin(t), .20), (.21 * math.cos(t), .21 * math.sin(t), .20)], .015, 4, GN, caps=(False, False))
    r = random.Random(33)
    for k in range(9):                          # the growth climbs the crown towards claw 6
        a = TORN_BAY - 14 + 5.0 * k + r.uniform(-2, 2)
        q = r.uniform(0, 1)
        if dead and 281 < a < 318:
            continue
        C.grow(b, out(a, lerp(2.25, 1.80, q), lerp(2.02, 2.28, q)), out(a + r.uniform(-25, 25), r.uniform(.5, 1.2), r.uniform(.7, 1.2)),
               r.uniform(.35, .70) + .25 * (k in (3, 6)), r.uniform(.14, .19), seed=45 + k, dull=dead)
    if not dead:
        b.lathe([(.98, 1.735), (.74, 1.632)], segs=30, mat="crystal", caps=(False, False))
    else:                                       # what is left in the bowl: bent pipes, a few embers
        for k in range(7):
            a = 51 * k + 12
            b.tube([out(a, 1.1, 1.3), out(a + 8, 1.25, 1.85), out(a + 25 * wave(a, 1), 1.5 + .2 * wave(a, 2), 2.25 + .25 * wave(a, 5))], .045, 6, (CU, GN, OLD)[k % 3])
        for k in range(8):
            a = 45 * k + 20
            with b.at(T(*out(a, .9 + .2 * wave(a, 7), 1.74)) @ R("Z", 40 * k) @ R("X", 20 * wave(a, 3))):
                b.box((.20, .15, .10), "heat" if k % 4 == 0 else DK, bevel=.02)


def drum(b):
    lower(b)
    upper(b)


def drum_broken(b):
    lower(b, True)
    upper(b, True)


def anchors(b):
    """Chains below the claws, copper cables in the bays, cast blocks bolted to the floor."""
    for n, a in ANG.items():
        with b.at(R("Z", a + 3 * wave(a, 6))):
            with b.at(T(0, -3.42, 0)):
                b.box((.62, .56, .16), OLD, bevel=.018, center=False)
                with b.at(T(0, 0, .155)):
                    b.box((.40, .36, .14), GN, bevel=.018, taper=(.72, .72), center=False)
                with b.at(T(0, .02, .33) @ R("Z", 90)):
                    loop(b, oval(.24, .22), .036, 5, GN)
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        hexbolt(b, T(sx * .245, sy * .215, .16), .045, .05, ST)
            chain(b, (0, -2.635, .665), (0, -3.36, .385), .245, .034, OLD, sag=.05)
    for k, (a, da) in enumerate(((51, 4), (68, -3), (123, 5), (174, -4), (187, 5), (244, 3))):
        with b.at(R("Z", a)):
            p0, p1 = V((0, -2.24, .70)), V((math.sin(math.radians(da)) * 3, -3.28, .20))
            with b.at(face_out(2.27, .70, -18)):
                b.lathe([(.16, -.02), (.16, .03), (.115, .045), (.115, .15), (.09, .17)], segs=10, mats=[GN, BR, BR, BR], caps=(False, True))
            braid(b, [p0, p0 + V((0, -.34, -.10)), p1 + V((0, .28, -.02)), p1 + V((0, -.04, -.14))], .078 if k % 2 else .066, 5)
            with b.at(T(p1.x, p1.y, 0)):
                b.lathe([(.22, 0), (.22, .04), (.14, .07), (.13, .13)], segs=10, mats=[GN, GN, BR], caps=(False, True))


# ------------------------------------------------------------------ turning ring
def beam_head(b, k, big):
    """Lantern cannon: coil, scorched lip, three jaws around a crystal. Local +Z is the beam."""
    with b.at(S(k)):
        b.lathe([(.15, -.10), (.23, -.06), (.23, .10), (.17, .13), (.17, .17), (.215, .18), (.215, .22), (.17, .23), (.17, .27), (.215, .28), (.215, .32), (.17, .33),
                 (.17, .40), (.245, .44), (.265, .56), (.225, .62), (.185, .60), (.13, .44)], segs=14 if big else 10,
                mats=[GN, GN, GN, DK, CU, CU, CU, DK, CU, CU, CU, DK, BR, BR, TMP, TMP, DK], caps=(False, True))
        for j in range(3):
            with b.at(R("Z", 120 * j + 90)):
                pts = [(.20, .34, .085, .05), (.30, .46, .085, .055), (.31, .64, .07, .05), (.24, .80, .05, .04), (.15, .90, .012, .012)]
                slab(b, [[V((r, -w, z)), V((r + t, -w * .6, z + .01)), V((r + t, w * .6, z + .01)), V((r, w, z))] for r, z, w, t in pts], ST if big else GN, 30)
                stud(b, aim((.345, 0, .50), (1.2, 0, .55)), .030, BR)
        C.grow(b, (0, 0, .40), (0, 0, 1), .50, .22, seed=80 + big)
        b.pieces[-1]["glass"] = True


def ring(b):
    """Toothed turret ring with a scale of degrees and four beam heads; the large one is the lash."""
    with b.bone("ring_turn"):
        b.lathe([(2.16, 1.225), (2.46, 1.235), (2.50, 1.25), (2.50, 1.33), (2.44, 1.35), (2.42, 1.37), (2.42, 1.53), (2.46, 1.55), (2.46, 1.60), (2.38, 1.625), (2.10, 1.63)],
                segs=54, mats=[DK, GN, GN, BR, DK, DK, BR, BR, BR, GN], caps=(False, False))
        for k in range(54):                     # rack
            with b.at(R("Z", 360 / 54 * k) @ T(0, -2.50, 1.29)):
                b.box((.11, .09, .075), GN if k % 18 else ST, bevel=0, taper=(.62, 1))
        for k in range(48):
            a = 7.5 * k
            if min(abs((a - 90 * j + 180) % 360 - 180) for j in range(4)) < 9:
                continue
            long = k % 4 == 2
            with b.at(R("Z", a) @ face_out(2.42, 1.45 if long else 1.42)):
                h = .12 if long else .06
                b.prism([(-.011, 0), (.011, 0), (.011, h), (-.011, h)], .012, mat="gold", bevel=0, back=False)
        for j in range(4):
            big = j == 0
            k = 1.0 if big else .66
            with b.at(R("Z", 90 * j)):
                with b.at(T(0, -2.44, 1.43)):
                    b.box((.62 * k, .22, .36), GN, bevel=.02)
                    for sx in (-1, 1):
                        for sz in (-1, 1):
                            hexbolt(b, T(sx * .25 * k, -.11, sz * .125) @ R("X", 90), .030, .03, BR)
                with b.at(face_out(2.56, 1.43)):
                    beam_head(b, k, big)
                if big:                         # feed pipes of the large head
                    for sx in (-1, 1):
                        b.tube(bezier([(sx * .15, -2.95, 1.50), (sx * .33, -2.86, 1.52), (sx * .46, -2.62, 1.50), (sx * .62, -2.40, 1.47)], 3), .032, 6, CU)


# ------------------------------------------------------------------ claws
J = [(2.05, 2.40), (2.74, 4.25), (2.44, 6.50), (.84, 8.98)]          # axles and tip: distance from the axis, height
PT = [V((0, -r, z)) for r, z in J]


def seg_frame(p, q):
    """Frame of a segment in the plane of its claw: +Z along, -Y outwards, +X the hinge."""
    z = (q - p).normalized()
    m = Matrix((V((1, 0, 0)), z.cross(V((1, 0, 0))), z)).transposed().to_4x4()
    m.translation = p
    return m


FRAME = {s: seg_frame(PT[k], PT[k + 1]) for k, s in enumerate("abc")}
LEN = {s: (PT[k + 1] - PT[k]).length for k, s in enumerate("abc")}


def seg_surf(s):
    """Body of one segment: f(angle, 0..1 along, off); 0 degrees = outer side with a sharp keel, 180 = towards the crystal."""
    rows = {"a": ((0, .17, .18, .17, .0), (.12, .23, .25, .20, .03), (.35, .30, .33, .25, .055), (.62, .275, .30, .235, .055), (.86, .215, .23, .19, .04), (1, .17, .18, .16, .0)),
            "b": ((0, .17, .18, .16, .0), (.12, .21, .23, .18, .03), (.35, .25, .285, .215, .05), (.62, .23, .265, .20, .05), (.86, .18, .20, .165, .035), (1, .15, .16, .145, .0)),
            "c": ((0, .14, .16, .15, .0), (.10, .18, .205, .16, .03), (.28, .205, .25, .18, .05), (.50, .165, .20, .155, .045), (.75, .095, .135, .11, .035), (.92, .038, .060, .05, .02),
                  (1, .004, .006, .006, .002))}[s]
    bow = {"a": .11, "b": .09, "c": .30}[s]
    return body_surf([(t, t * LEN[s], rx, rf, rb, 0, -bow * 4 * t * (1 - t), keel) for t, rx, rf, rb, keel in rows], n=2.4)


SURF = {s: seg_surf(s) for s in "abc"}


def pin(b, r, hw, segs=10, bolts=3):
    """Hinge: one stepped drum along X with brass rings and bolts on both ends."""
    prof = [(r * .42, -hw - .03), (r * .50, -hw), (r * .78, -hw), (r, -hw + .04), (r, hw - .04), (r * .78, hw), (r * .50, hw), (r * .42, hw + .03)]
    with b.at(R("Y", 90)):
        b.lathe(prof, segs=segs, mats=[ST, BR, BR, GN, BR, BR, ST])
        for s in (-1, 1):
            for k in range(bolts):
                t = TAU * k / bolts + .3
                stud(b, T(r * .64 * math.cos(t), r * .64 * math.sin(t), s * hw) @ R("X", 0 if s > 0 else 180), r * .11, ST, 4)


def ram(b, A, B, na, nb, r, rod=True):
    """Hydraulic cylinder on bone `na` at A, its rod on bone `nb` at B."""
    A, B = V(A), V(B)
    L = (B - A).length
    with b.bone(na), b.at(aim(A, B, up=(1, 0, 0))):
        b.lathe([(r * .75, -r), (r * 1.15, -r * .4), (r, r * .5), (r, .50 * L), (r * 1.28, .51 * L), (r * 1.28, .58 * L), (r * .62, .585 * L)], segs=10,
                mats=[GN, GN, OLD, BR, BR, BR])
    if rod:
        with b.bone(nb), b.at(aim(B, A, up=(1, 0, 0))):
            b.lathe([(r * .7, -r * .9), (r * 1.05, -r * .3), (r * 1.05, r * .6), (r * .5, r * 1.1), (r * .5, .72 * L)], segs=8, mats=[GN, GN, GN, ST])


def lug(b, foot, eye, r):
    """Two ears with a pin that carry one end of a ram: from `foot` on the surface to the eye (both in the plane of the claw)."""
    foot, eye = V(foot), V(eye)
    o = (eye - foot).normalized()
    d = V((1, 0, 0)).cross(o)
    outline = [foot - d * .15, foot + d * .15, eye + d * r * 1.25, eye + o * r * 1.35, eye - d * r * 1.25]
    w = r * 1.32
    n = len(outline)
    for s in (-1, 1):
        x0, x1 = V((s * w, 0, 0)), V((s * (w + .034), 0, 0))
        vs = [p + x0 for p in outline] + [p + x1 for p in outline]
        closed(b, vs, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], GN, smooth=20)
    b.cyl(eye - V((w + .055, 0, 0)), eye + V((w + .055, 0, 0)), r * .55, segs=6, mat=ST, bevel=0)


RAM_AT = {"a": (.40, .70), "b": (.24,)}          # where the eyes sit along the segments
STAND = .17                                      # eye above the keel


def ram_points(n):
    """Eyes of the two rams: crown, segment a (two), segment b."""
    sa, sb = SURF["a"], SURF["b"]
    return V((0, -2.62, 2.08)), FRAME["a"] @ sa(0, RAM_AT["a"][0], STAND), FRAME["a"] @ sa(0, RAM_AT["a"][1], STAND), FRAME["b"] @ sb(0, RAM_AT["b"][0], STAND)


CREASE = (0, .13, .27, .5, .73, .87, 1)


def lame(b, s, t0, t1, half=108, off=.018, mat=IV, tmat=BR, tip=.045, cut=None, rng=None, trim=.032, top=False, chip=False):
    """One plate of the lobster tail: keeled, flared over the plate below, pointed at the lower end.

    chip: no brass border at the lower end but bites out of the ivory. cut: torn off at that height.
    """
    low = [(u, t0 + d) for u, d in zip(CREASE, (.012, .0, .012, -tip, .012, .0, .012))]
    high = [(u, t1 + (.5 * tip if u == .5 and top else 0)) for u in CREASE]
    us = list(CREASE)
    torn = cut is not None and t1 > cut
    if torn:
        if t0 > cut - .10:
            return
        us = [0, .14, .27, .40, .5, .60, .73, .86, 1]
        high = [(u, cut + rng.uniform(-.085, .035)) for u in us]
    elif chip:
        c = rng.choice((.19, .38, .64, .80))
        us = sorted(set(us + [c - .055, c, c + .07]))
        at = dict(low)
        f = lambda u: float(np.interp(u, CREASE, [d for _, d in low]))
        low = [(u, f(u) + {c: rng.uniform(.045, .07), c + .07: rng.uniform(.01, .025)}.get(u, 0)) for u in us]
        low[0] = (0, low[0][1] + rng.uniform(0, .06))
    place = b.plate(wrap(SURF[s], (-half, half), high, low, lambda u, v: off + .036 * v * v), us=us, vs=[0, .5, 1], t=.030, trim=trim, mat=mat, tmat=tmat, bevel=0, back=torn,
                    sides="LR" + ("B" if not chip else "") + ("T" if top and not torn else ""), smooth=34, back_mat=DK)
    for u in (.12, .88):
        stud(b, place(u, .70), .026, ST)


def guard(b, r, hw, mat=IV, keel=.045):
    """Elbow plate over a hinge: pointed above and below, winged at the sides. Frame: hinge in the origin, +Z along the segment."""
    def P(u, v):
        a = math.radians(lerp(58, -62, v))
        w = float(np.interp(v, (0, .32, .62, 1), (.30, 1.16, 1.10, .16))) * hw
        q = r + keel * (1 - abs(2 * u - 1)) - .10 * r * abs(2 * u - 1) ** 2
        return V(((2 * u - 1) * w, -math.cos(a) * q, math.sin(a) * q))
    place = b.plate(P, us=[0, .25, .5, .75, 1], vs=[0, .32, .62, 1], t=.028, trim=.026, mat=mat, tmat=BR, bevel=0, back=False, smooth=30)
    for u in (.2, .8):
        stud(b, place(u, .46), .028, "gold")


def talon(b, f, rng):
    """Steel claw with a blood groove of engraved gold, two brass rings and an engraved sleeve at the root and a nicked back; the point is burnt blue."""
    ang = (0, 26, 58, 68, 94, 104, 142, 180, -142, -104, -94, -68, -58, -26)
    rows = ((.445, .030), (.465, .052), (.490, .036), (.500, .020), (.515, .036), (.532, .012), (.625, .006), (.70, 0), (.80, 0), (.91, 0), (1, 0))
    rings = []
    for i, (t, o) in enumerate(rows):
        deep = (0, 0, 0, 0, 0, .002, .024, .022, .016, .0, .0)[i]
        nick = rng.uniform(.006, .030) if i in (6, 7, 8) else 0
        rings.append([f(a, t + (.008 * rng.uniform(-1, 1) if a == 0 and 5 < i < 10 else 0),
                        o - (deep if abs(a) in (68, 94) else 0) - (nick if a == 0 else 0)) for a in ang])
    p = b.loft(rings, mats=[BR, BR, DK, BR, BR, "filigree", TMP, ST, ST, TMP], smooth=30)
    gold = b._mat("filigree")
    for i, face in enumerate(p["f"]):
        if len(face) == 4 and i // len(ang) in (6, 7) and i % len(ang) in (3, 10):
            p["mats"][i] = gold


def torn_end(b, s, c, rng):
    """Ragged end of the inner beam with a dark hollow, hot edges, snapped rods and frayed cable."""
    f = SURF[s]
    n = 14
    tops = [c + rng.uniform(-.05, .05) * (1 if k % 2 else -.6) for k in range(n)]
    ring = lambda off, dt: [f(360 * k / n, max(tops[k] + dt, .05), off) for k in range(n)]
    lower_ = [f(360 * k / n, max(c - .16, .03), -.035) for k in range(n)]
    p = b.loft([lower_, ring(-.02, -.03), ring(.006, .0), ring(-.030, .0), ring(-.055, -.05), [f(360 * k / n, max(c - .18, .02), -.06) for k in range(n)]], mat=GN,
               mats=[GN, GN, GN, DK, DK], caps=(False, False), smooth=40)
    hot = b._mat("heat")
    for i, q in enumerate(p["f"]):
        k = i % n
        if i // n == 2 and k % 7 not in (0, 3) or (i // n == 3 and k % 3 == 0):
            p["mats"][i] = hot
    base = f(0, c - .15, 0).lerp(f(180, c - .15, 0), .5)
    for k in range(5):
        t = TAU * k / 5 + rng.uniform(-.3, .3)
        o = V((math.cos(t) * .07, math.sin(t) * .07, 0))
        L = rng.uniform(.16, .40)
        bend = V((math.cos(t + 1), math.sin(t + 1), 0)) * rng.uniform(.03, .16)
        b.tube([base + o, base + o * 1.2 + V((0, 0, L * .6)), base + o * 1.5 + bend + V((0, 0, L))], (.022, .028, .018, .024, .016)[k], 5, (CU, ST, GN, CU, OLD)[k])


CUT = {1: ("a", .66), 2: ("b", .36), 3: ("a", .50), 4: ("b", .62), 5: ("a", .78), 6: ("b", .22)}


def claw(b, n=2, broken=False):
    """Finger of an iron gauntlet: inner beam, overlapping ivory lames, scorched inner face with a crystal edge, engraved talon."""
    rng = random.Random(100 + n)
    cs, ct = CUT[n] if broken else ("z", 9)
    bone = lambda s: f"claw_{n}_{s}"
    A1, B1, A2, B2 = ram_points(n)
    with b.at(R("Z", ANG[n])):
        for si, s in enumerate("abc"):
            if s > cs:
                break
            cut = ct if s == cs else None
            f = SURF[s]
            hub_r, hub_w = ((.265, .33), (.220, .285), (.185, .235))[si]
            # ---- hinge at the lower end, held by the cheeks of the segment below
            with b.bone(bone(s if s == "a" else "ab"[si - 1])), b.at(T(*PT[si])):
                pin(b, hub_r, hub_w + (.11 if s == "a" else .035), segs=12 if s == "a" else 10)
            if s != "a":
                prev = "ab"[si - 1]
                with b.bone(bone(prev)), b.at(FRAME[prev]):
                    L = LEN[prev]
                    for sx in (-1, 1):
                        with b.at(T(sx * (hub_w - .005), 0, 0) @ side(.05)):
                            arc = [(hub_r * .86 * math.cos(t), L + hub_r * .86 * math.sin(t)) for t in linspace(-.35, math.pi + .35, 6)]
                            b.prism([(-.12, L - .46), (.15, L - .50)] + arc, .05, mat=BR if sx * (n % 2 * 2 - 1) > 0 else GN, bevel=0)
            with b.bone(bone(s)), b.at(FRAME[s]):
                if s != "a" and not (cut and cut < .3):
                    guard(b, hub_r * 1.12 + .02, hub_w, "ivory2" if (n + si) % 3 == 0 else IV, .045 if s == "c" else .015)
                top = cut if cut else (.95 if s != "c" else .50)
                ts = [t for t in (.03, .14, .34, .62, .86) if t < top - .05] + [top - (.14 if cut else 0)]
                b.loft([[f(360 * k / 8, t, -.035) for k in range(8)] for t in ts], mat=GN, smooth=50)
                if cut:
                    torn_end(b, s, cut, rng)
                lim = cut if cut else 9
                mended = n == MENDED and s == "b"
                # ---- armour on the outer side, from the root upwards; each plate hangs over the one below
                rows = {"a": ((.11, .40), (.36, .65), (.61, .88)), "b": ((.14, .41), (.37, .65), (.61, .88)), "c": ((.13, .32), (.28, .46))}[s]
                for k, (t0, t1) in enumerate(rows):
                    last = k == len(rows) - 1 and s != "c"
                    chip = (n * 7 + si * 3 + k * 5) % 11 in (0, 3, 7)
                    if mended and k > 0:        # the original plates are lost; a flat sheet in red lead replaced them
                        if k == 1:
                            lame(b, s, .44, .84, 84, .050, "oxide", GN, 0, cut, rng, trim=.022, top=True)
                        continue
                    lame(b, s, t0, t1, 108 - 5 * si - 4 * k, .018 + .004 * k, "ivory2" if (n * 5 + si + k * 3) % 7 == 0 else IV, BR, .050 - .008 * k, cut, rng, top=last, chip=chip)
                # ---- inner face: heat-tinted plate, broken crystal edge in brass clips
                a0, a1 = (.10, .90) if s != "c" else (.10, .56)
                if min(a1, lim - .1) > a0 + .15:
                    b.plate(wrap(f, (142, 218), min(a1, lim - .12), a0, .012), us=3, vs=5, t=.02, mat=TMP, bevel=0, back=False, smooth=50)
                edge = linspace(a0 + .03, a1 - .03 if s != "c" else .90, 4 if s != "c" else 5)
                for k, (t0, t1) in enumerate(zip(edge, edge[1:])):
                    if t1 > lim - .1:
                        break
                    t0, t1 = t0 + .012, t1 - .012
                    slim = 1 if s != "c" or t1 < .6 else .6
                    gl = []
                    for t, w, h in ((t0, .010, .012), (lerp(t0, t1, .22), .030, .060), (lerp(t0, t1, .70), .027, .050), (t1, .008, .010)):
                        p = f(180, t, .022)
                        gl.append([p + V((-w * slim, 0, 0)), p + V((w * slim, 0, 0)), p + V((0, h * slim, 0))])
                    with b.expose(0):
                        b.loft(gl, mat="crystal", smooth=8)
                    if k:
                        p = f(180, t0 - .012, .02)
                        with b.at(T(*p)):
                            b.box((.105 * slim, .075 * slim, .040), BR, bevel=0, taper=(.8, .8))
                if s == "c" and not cut:
                    talon(b, f, rng)
                # ---- oil line on one flank
                sx = 1 if n % 2 else -1
                if s != "c" and not cut:
                    b.tube([f(sx * 126, t, o) for t, o in ((.10, .0), (.16, .045), (.50, .05), (.84, .045), (.90, 0))], .022, 4, CU, caps=(False, False))
                    b.pieces[-1]["smooth"] = 95
                if mended:
                    straps(b, f, lim, rng)
                if n == GROWN:
                    overgrow(b, s, f, lim, broken)
        # ---- hydraulics: both rams stand on lugs
        inv = {s: FRAME[s].inverted() for s in "ab"}
        with b.bone("root"):
            lug(b, A1 + V((0, .30, .0)), A1, .080)
        sa = cs != "a" or ct > .55
        ram(b, A1, B1, f"ram_{n}_1a", f"ram_{n}_1b", .080, sa)
        two = cs > "b" or (cs == "b" and ct > .35)
        for s, t, eye, r, there in (("a", RAM_AT["a"][0], B1, .080, sa), ("a", RAM_AT["a"][1], A2, .062, cs != "a"), ("b", RAM_AT["b"][0], B2, .062, two)):
            if there:
                with b.bone(bone(s)), b.at(FRAME[s]):
                    lug(b, SURF[s](0, t, -.06), inv[s] @ eye, r)
        if two:
            ram(b, A2, B2, f"ram_{n}_2a", f"ram_{n}_2b", .062)


def straps(b, f, lim, rng):
    """Crude repair of claw 1: three bent iron straps, two rails, bolts of every size, weld beads."""
    for t, w, rot in ((.34, .125, .05), (.53, .11, -.04), (.72, .14, .06)):
        if t > lim - .08:
            continue
        rings = []
        for k in range(13):
            a = 360 * k / 12
            tt = t + rot * .35 * math.sin(math.radians(a)) + .006 * wave(a, t * 9)
            o = .088 + .010 * wave(a * 1.3, t * 20)
            h = w / 2 / LEN["b"]
            rings.append([f(a, tt - h, .03), f(a, tt - h, o), f(a, tt + h, o), f(a, tt + h, .03)])
        rings[-1] = rings[0]
        b.loft(rings, mat=OLD, caps=(False, False), smooth=40)
        for sx, a in ((1, 62), (-1, -70), (1, 118)):
            p = f(a, t + rot * .35 * math.sin(math.radians(a)), .085)
            q = f(a, t + rot * .35 * math.sin(math.radians(a)), .30)
            hexbolt(b, aim(p, q, up=(0, 0, 1)), rng.uniform(.034, .052), .045, (GN, ST)[sx > 0])
    for a in (48, -56):
        t1 = min(.82, lim - .1)
        if t1 > .3:
            P = [f(a, t, .062) for t in linspace(.16, t1, 4)]
            rings = []
            for p, t in zip(P, linspace(.16, t1, 4)):
                o = (f(a, t, .2) - f(a, t, 0)).normalized()
                w = o.cross(V((0, 0, 1))).normalized() * .040
                rings.append([p - w, p + w, p + w + o * .030, p - w + o * .030])
            b.loft(rings, mat="rust", smooth=30)


def overgrow(b, s, f, lim, dead):
    """Crystal climbs claw 6 from its hinge; large below, needles above."""
    r = random.Random({"a": 51, "b": 52, "c": 53}[s])
    for k in range({"a": 9, "b": 7, "c": 2}[s]):
        t = {"a": .06 + .105 * k, "b": .08 + .11 * k, "c": .12 + .12 * k}[s] + r.uniform(-.03, .03)
        a = r.choice((95, 120, 150, -150, -120, -95, -70)) + r.uniform(-14, 14)
        L = {"a": r.uniform(.45, .95), "b": r.uniform(.28, .62), "c": r.uniform(.2, .32)}[s] * (1.25 if k % 4 == 1 else 1)
        if t > lim - .06:
            continue
        p = f(a, t, -.05)
        o = (f(a, t, .2) - f(a, t, 0)).normalized()
        C.grow(b, p, o + V((r.uniform(-.4, .4), r.uniform(-.3, .3), r.uniform(.35, 1.3))), L, r.uniform(.14, .20), seed=52 + k + {"a": 0, "b": 10, "c": 20}[s], dull=False)


# ------------------------------------------------------------------ skeleton
def _bones():
    up = V((0, 0, .5))
    B = {"root": (V((0, 0, 0)), up, None), "crystal": (C.CENTRE, C.CENTRE + up, "root"), "ring_turn": (V((0, 0, 1.43)), V((0, 0, 1.93)), "root")}
    for j in range(4):
        p = out(90 * j, 3.45 if j == 0 else 3.15, 1.43)
        B[f"beam_{j + 1}"] = (p, p + out(90 * j, .4, 0), "ring_turn", (0, 0, 1))
    for n, a in ANG.items():
        W = R("Z", a)
        x = W.to_3x3() @ V((1, 0, 0))

        def row(p, q, parent):
            p, q = W @ p, W @ q
            return p, q, parent, x.cross((q - p).normalized())           # Z = X x Y, so +X is the hinge
        par = "root"
        for k, s in enumerate("abc"):
            B[f"claw_{n}_{s}"] = row(PT[k], PT[k + 1], par)
            par = f"claw_{n}_{s}"
        d = (PT[3] - PT[2]).normalized()
        B[f"claw_{n}_tip"] = row(PT[3], PT[3] + d * .2, par)
        A1, B1, A2, B2 = ram_points(n)
        for nm, p, q, parent in (("1a", A1, B1, "root"), ("1b", B1, A1, f"claw_{n}_a"), ("2a", A2, B2, f"claw_{n}_a"), ("2b", B2, A2, f"claw_{n}_b")):
            B[f"ram_{n}_{nm}"] = row(p, p + (q - p) * .4, parent)
    for k, (a, r, z, e) in enumerate(((60, 2.40, 2.58, .45), (240, 2.40, 2.58, .45), (180, 1.2, 2.2, 0), (0, 2.35, .75, 1)), 1):
        p = out(a, r, z)
        B[f"vent_{k}"] = (p, p + out(a, e, 1 - e * .6) * .3, "root", tuple(-out(a, 1, 0)))
    return B


BONES = _bones()
PARTS = {"core": core, "cradle": cradle, "drum": drum, "anchors": anchors, "ring": ring}
for _n in ANG:
    PARTS[f"claw_{_n}"] = lambda b, n=_n: claw(b, n)
for _n in ANG:
    PARTS[f"claw_{_n}_broken"] = lambda b, n=_n: claw(b, n, True)
PARTS["drum_broken"] = drum_broken


def soot(x, y, z):
    """Factor on the occlusion: smoke above the arches and out of the bowl."""
    r = math.hypot(x, y)
    a = math.degrees(math.atan2(x, -y))
    k = 1.0
    if .85 < z < 1.24 and 2.1 < r < 2.52:
        k *= 1 - .55 * (.5 + .5 * wave(a * 1.9, 2)) * min(1, (z - .85) / .2)
    if 1.95 < z < 2.45 and r < 2.36:
        k *= 1 - (.55 if r < 1.72 else .42 * (.5 + .5 * wave(a * 1.4, 5)))
    return k


def scorch(x, y, z):
    """Factor on the occlusion of a claw: smoke and heat eat the ivory on the side of the crystal and above the crown."""
    a = math.degrees(math.atan2(x, -y)) % 360
    n = min(ANG, key=lambda k: abs((ANG[k] - a + 180) % 360 - 180))
    w = math.radians(ANG[n])
    r, off = x * math.sin(w) - y * math.cos(w), x * math.cos(w) + y * math.sin(w)
    zs, rs = [h for _, h in J], [q for q, _ in J]
    mid = float(np.interp(z, zs, rs)) + .10
    grain = wave(z * 47 + off * 260, n * 1.7)
    inner = min(1, max(0, (mid - r + .22 + .09 * grain) / .30))
    low = min(1, max(0, (3.3 + .3 * grain - z) / .9))
    return (1 - .90 * inner) * (1 - .60 * low)


def deliver(name, rig):
    """Parts with two surfaces: the same steps as assets.make, but crystal faces get the material aether_core."""
    C.tables()
    made, obs = {}, {}
    for s in range(24):
        B = C.shards()[s][0]
        p = C.BODY.inverted() @ B
        assert (rig.data.bones[f"shard_{s + 1:02d}"].head_local - p).length < 1e-5
    for n, fn in PARTS.items():
        b = Build(n)
        fn(b)
        made[n], obs[n] = b, b.to_object()
    for n, ob in obs.items():
        base = n.removesuffix("_broken")
        near = [o for m, o in obs.items() if m != base and m != n and not m.endswith("_broken")]
        C.finish(ob, made[n], near, dist=.50, shade=soot if base in ("drum", "ring") else scorch if base.startswith("claw") else None)
        skin(ob, ASSETS[name], rig, n)
    return list(obs.values())


def shard(i):
    def fn(name, rig):
        b = Build(name)
        C.add_shard(b, i)
        ob = b.to_object()
        C.finish(ob, b, dist=.05)
        ob.vertex_groups.clear()
        return [ob]
    return fn


def _shard_bones():
    from aegis import review as RV
    RV.reset()
    for i, s in enumerate(C.shards()):
        p = C.BODY.inverted() @ s[0]
        BONES[f"shard_{i + 1:02d}"] = (p, p + V((0, 0, .2)), "crystal")


if "check_insideout.py" not in " ".join(sys.argv):
    _shard_bones()
ASSETS = {"aether_core_boss": Asset(parts=PARTS, custom=deliver, bones=BONES, budget=50000, size=(None, None, 9.0), tol=.02, ao=.5)}
ASSETS.update({f"core_shard_{i + 1:02d}": Asset(custom=shard(i), material="aether_core", budget=900) for i in range(C.N_SHARDS)})
