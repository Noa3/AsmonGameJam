"""CHR-CREW: the two hangar hands, variant A of docs/concepts/npc_crew.jpg. Marshaller (1.78 m, crew_a.glb), line hand (1.71 m, crew_b.glb).

One idea: the same cream smock with the red band, worn by two people who stand at the two ends of a landing. He guides the mech in:
buttoned up, upright, ear protectors, paddles. She catches it: sleeves rolled, rope over the shoulder, boat hook planted beside her.

Run: blender/run.sh blender/characters/npc_crew.py [-- a] [b] [fast] [out=/abs/folder] [pieces]
  a = marshaller, b = line hand, default both. fast: no expressions, coarse occlusion.
  Without out= it writes game/assets/models/characters/, docs/reports/characters_crew.json and game/src/npc/CrewPoses.gd.
  With out= it also writes <file>.<pose>.json for game/scenes/test/CharacterSheet.gd.

Built with npckit in Kite's space, tools from npc_squad and npc_mechanic. Meshes: npc_head (face, all shape keys), npc_hair, npc_body,
npc_wear, npc_gear, and the things in the hands, which may be hidden: npc_paddle_l, npc_paddle_r (marshaller), npc_hook (line hand).
Further bones: skirt_*, socket_hand_l / socket_hand_r (Y towards the thumb, in the middle of a closed hand).
"""
import json
import os
import sys
import time
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import npckit as N
import charkit as K
import kite_gear as KG
import npc_squad as Q                                       # sets N.Head, therefore before the line below the head class
from charkit import (A, both, box, curve, face_normals, frame, frames, gauss, grid_faces, lathe, lerp, mirror, mix, piece, resample, rgb, spline, sstep, strip, tube,
                     unit)
from kite_jacket import Cloth
from npc_mechanic import decal, rewind, scatter_shape, sewn, soften, stitches, turned2, twisted
from npc_squad import scalp, seam
from npc_things import relaxed_arm, side_hand
from npckit import BRASS, BRASS_DK, CHARCOAL, IRON, LEATHER, LEATHER_DK, LEATHER_LT, STEEL, Build, Coif, Pose, Prop, Shell

CREAM, CREAM_DK, CREAM_LT = "#e9dcbf", "#a8946f", "#f4ead2"
RED, RED_DK, RED_LT = "#8c272b", "#561419", "#b4584c"
GOLD, THREAD, OIL = "#d6a53c", "#d8c49a", "#63390f"
BOOT, GLOVE = "#6b4329", "#5f3f2a"
HEMP, HEMP_DK, ASH = "#c79f62", "#7b5a31", "#a8763f"
BLACK = ("#100e11", "#1a181c", "#2f2b31", "#5f565c")
BROWN = ("#22130f", "#3c231a", "#63402d", "#94674a")
PLEATS = 4.9                                                # of half the skirt, per half turn
Z0, Z1 = 1.232, 1.318                                       # the signal band round the chest


# ================================================================== FACE NUMBERS
FACES = {
    "marshaller": dict(
        eyes="almond", deep=False, covered=True, laugh=.5, nick=True, skin="#e8b083", warm="#d47a55", lip="#bb6a5a", line="#6c3628", glow="#f4c89c", lid_col="#d6946a", shine=.25, full=.55, fold=.62, corner=.02,
        jaw=1.09, chin=1.07, chin_len=2., cheek=1.05, eye_w=1.0, eye_up=.90, eye_lo=.84, eye_tilt=3.5, lid=.14, iris="#7b4c2a", iris_size=1.0, columns=21,
        lash=.36, flick=0., lower=.45, brow="#1b171c", brow_t=1.75, brow_arch=.75, brow_z=1.5, nose=1.0, nose_w=1.25, nostril=.4, mouth=1.14, age=0., blush=.6, smile_lines=0.,
        lower_lip=.3, stubble=.15, stubble_col="#5a4640", rest=dict(smile=1.25, squint=.26, brow_in=1.6, brow_out=1.0), rest_r=dict(smile=.85, squint=.20, brow_in=3.0, brow_out=4.2)),
    "linehand": dict(
        deep=True, skin="#935a3e", warm="#b9574a", lip="#aa443d", line="#34140f", glow="#bd7c58", lid_col="#b26c4c", shine=.8, full=1.25, fold=1., corner=.015,
        jaw=1.03, chin=.98, chin_len=-2.5, cheek=1.09, eye_w=1.07, eye_up=1.0, eye_lo=.96, eye_tilt=-1., lid=.06, iris="#8c5324", iris_size=1.03, columns=21, ear_out=.34,
        lash=.82, flick=.6, lower=.9, brow="#24130f", brow_t=1.35, brow_arch=1.1, brow_z=2., nose=.94, nose_w=1.28, nostril=.45, mouth=1.18, blush=.8, freckles=7, smile_lines=0.,
        lower_lip=.5, rest=dict(smile=1.45, open=4.5, wide=3., squint=.34, brow_in=1.6, brow_out=1.8), rest_r=dict(smile=1.2, squint=.26, brow_in=3.4, brow_out=4.6)),
}


@dataclass
class CrewFace(Q.SquadFace):
    deep: bool = True               # ramp for dark skin (toon_skin_deep)
    covered: bool = False           # ears inside the ear protectors
    laugh: float = 0.               # fine lines beside the eyes of somebody who looks into the sun all day
    nick: bool = False              # old scar through his left brow
    fold: float = 1.                # height of the drawn lid fold; small = close to the lashes


class CrewHead(Q.SquadHead):
    def style(s, up, lo):
        super().style(up, lo)
        h, w = s.F.STYLE["crease"]
        s.F.STYLE["crease"] = (h * s.f.fold, w)

    def lines(s, rig, P):
        out, f = super().lines(rig, P), s.f
        if f.laugh:
            e, c, k = f.eye_x + 25 * f.eye_w, mix(f.skin, f.line, .36), .20 + .35 * f.laugh
            for pts in ([(e + 1, 4.5), (e + 6, 7.5), (e + 10, 12)], [(e + 2, .5), (e + 7.5, 1), (e + 12, 3)], [(f.eye_x - 12, -14.2), (f.eye_x - 2, -18), (f.eye_x + 9, -18.6)]):
                out.append(s.ink(rig, pts, k, c, mirror_=False))
        return out

    def build(s, rig, Pl, Pr):
        out = super().build(rig, Pl, Pr)
        if s.f.nick:
            z = s.F.STYLE["brow"][2] + 4.5 + Pl["brow_out"] * .6
            out.append(s.ink(rig, [(s.f.eye_x + 10.5, z + 6), (s.f.eye_x + 12.5, z), (s.f.eye_x + 13, z - 7)], .95, mix(s.f.skin, "#fff0e4", .35), 6.2, False))
        for p in out:
            if p["mat"] == "toon_skin_deep" and not s.f.deep:
                p["mat"] = "toon_skin"
        if s.f.covered:                                      # ears inside the ear protectors: nobody ever sees them
            del out[2]
        return out


N.Head = CrewHead
TOOLS = ("npc_paddle_l", "npc_paddle_r", "npc_hook")


class Hand(N.Figure):
    def __init__(s, name, build, face):
        super().__init__(name, build, face)
        for n, m, hand in (("l", 1, "LeftHand"), ("r", -1, "RightHand")):
            c, t, d, b = N.grip(m)
            s.base["socket_hand_" + n] = (tuple(c), tuple(c + t * .06), hand, tuple(d))
        s.keep = ("socket_hand_l", "socket_hand_r")
        s.rig = K.Rig(s.base)
        s.kit = K.Kit(s.rig)
        s.kit.bake_ao = lambda rays: K.Kit.bake_ao(s.kit, rays=rays, skip=TOOLS)      # the hands are often empty
        s.plain = N.Fit(build, s.rig.names, {n: s.base[n][2] for n in s.rig.names}, s.kind)


# ================================================================== cloth
def cut(p, z):
    """Splits the faces of a piece at a height: a coloured band gets its own sharp edge without a second layer of cloth."""
    d = p["v"][:, 2] - z
    d[np.abs(d) < 1e-5] = 0
    keys = [k for k in ("v", "col", "w", "ink", "resp", "uv", "nk", "crease", "ao", "nrm") if p[k] is not None]
    new, at, fs = {k: [] for k in keys}, {}, []
    n = len(d)

    def mid(i, j):
        e = (min(i, j), max(i, j))
        if e not in at:
            at[e] = n + len(at)
            t = d[e[0]] / (d[e[0]] - d[e[1]])
            for k in keys:
                new[k].append(lerp(p[k][e[0]], p[k][e[1]], t))
        return at[e]
    for q in p["f"]:
        s = d[list(q)]
        if (s >= 0).all() or (s <= 0).all():
            fs.append(q)
            continue
        a, b = [], []
        for i, j in zip(q, q[1:] + q[:1]):
            (a if d[i] > 0 else b).append(i) if d[i] else (a.append(i), b.append(i))
            if d[i] * d[j] < 0:
                m = mid(i, j)
                a.append(m)
                b.append(m)
        fs += [tuple(a), tuple(b)]
    for k in keys:
        if new[k]:
            p[k] = np.concatenate([p[k], np.array(new[k])])
    p["f"] = fs
    return p


def part(p, keep):
    """Own piece out of the faces for which keep(centre) holds."""
    q = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in p.items()}
    fs = [f for f in p["f"] if keep(p["v"][list(f)].mean(0))]
    ids = sorted({i for f in fs for i in f})
    new = {i: k for k, i in enumerate(ids)}
    q["f"] = [tuple(new[i] for i in f) for f in fs]
    for k, x in q.items():
        if isinstance(x, np.ndarray) and len(x) == len(p["v"]):
            q[k] = x[ids]
    return q


def around(C, z, n, a0=0., a1=360., wave=0.):
    """Path round the body at a height: points and normals of the cloth, found from outside."""
    P, Nn = [], []
    for a in np.radians(np.linspace(a0, a1, n)):
        d = A(np.sin(a), -np.cos(a), 0)
        h, m = C.hit(d * .6 + A(0, 0, z + wave * np.sin(a * 3)), -d)
        P.append(h)
        Nn.append(m)
    return np.array(P), np.array(Nn)


def smock(f, sleeves, back_mark):
    """Hangar smock: soft canvas, red signal band sewn on all round, stand-up collar, side closing with toggles, pleated skirt with pockets."""
    sh = Shell(f, .55, .014, 1.0, crease=1.05)
    body = sh.body(col=CREAM, mat="toon_softleather", resp=.62)[0]
    C, rig = sh.cloth, f.rig
    shell = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in body.items()}
    cut(cut(shell, Z0), Z1)
    inside = lambda c: Z0 < c[2] < Z1
    cloth, band = part(shell, lambda c: not inside(c)), part(shell, inside)
    az = np.degrees(np.arctan2(band["v"][:, 0], -band["v"][:, 1]))
    fade = .22 + .16 * np.sin(az * .05 + 1) * np.sin(band["v"][:, 2] * 60)        # sun and washing took a little of the red
    band["col"] = mix(RED, RED_LT, np.clip(fade, 0, 1) * .55)
    nn = unit(band["v"] * A(1, 1, 0) - A(0, .003, 0))
    band["v"] = band["v"] + nn * .0016
    arm = sh.sleeve("coat", CREAM, resp=.85, **sleeves)
    soften(f, [cloth, band, arm[0]], lambda v: np.maximum(.15 + .60 * sstep(1.20, 1.32, v[:, 2]), .85 * np.maximum(gauss(v[:, 2] - Z0, .004), gauss(v[:, 2] - Z1, .004))))
    f.add("wear", cloth, band, arm)
    for z, s_ in ((Z0, 1), (Z1, -1)):                        # the band is sewn on: bound edge and a row of stitches
        P, Nn = around(C, z, 49)
        W = C.weights(P)
        v, q = tube(P + Nn * .0012, .0016, 4, Nn, caps=False)
        f.add("wear", N.orient(piece(v, q, "toon_softleather", RED_DK, np.repeat(W, 4, 0), ink=.2, resp=.1)))
        P, Nn = around(C, z + .0075 * s_, 90)
        f.add("gear", stitches(P, Nn, C.weights(P), THREAD, .0150, .0080, .0019, lift=.0026))
    # seams: shoulder pieces, sides, back
    dk = CREAM_DK
    seam(f, C, [(0, .14, 1.372), (.05, .14, 1.360), (.10, .12, 1.358), (.145, .08, 1.366)], dk, sym=True, n=12)
    seam(f, C, [(.060, -.13, 1.415), (.100, -.12, 1.385), (.140, -.08, 1.368)], dk, sym=True, n=10)
    seam(f, C, [(.165, .0, 1.225), (.158, .0, 1.15), (.155, .0, 1.05)], dk, sym=True, n=8)
    seam(f, C, [(0, .14, 1.225), (0, .13, 1.14), (0, .14, 1.05)], dk, n=8)
    # side closing: overlapping edge from the collar past the band down to the belt, wooden toggles in leather loops
    L = [(-.050, 1.408), (-.058, 1.36), (-.056, Z1 + .004)]
    L2 = [(-.055, Z0 - .004), (-.052, 1.16), (-.048, 1.066)]
    for q in (L, L2):
        f.add("wear", N.patch(f, C, q, [(x + .030, z) for x, z in q], 5, 3, lift=.0008, thick=.0034, col=CREAM_LT, resp=.15, ink=.5))
    for x, z in ((-.040, 1.378), (-.038, 1.205), (-.034, 1.130)):
        h, n = C.hit(A(x, -1, z), A(0, 1, 0))
        w = C.weights(h)
        v, q = tube(np.array([h + n * .0095 + A(s_ * .0165, 0, .0015 * s_) for s_ in (-1, -.55, .55, 1)]), [.0028, .0058, .0058, .0028], 7, n)
        f.add("gear", N.orient(piece(v, q, "toon_softleather", "#8a5a34", w, ink=.5, resp=.3)))
        f.add("gear", N.strap(f, C, [(x + .006, -.16, z), (x + .034, -.16, z - .002)], .0060, LEATHER_DK, n=4, thick=.0016, lift=.0046))
    # collar: thick, a little too wide, standing away from the neck
    f.add("wear", sh.collar([(0, -.002), (.007, .012), (.012, .034), (.015, .049), (.012, .054), (.007, .050), (.003, .020), (.000, .004)], col=RED, inside=RED_DK, turn=5, resp=.30, front=(1.1, .86), ink=.9))
    # skirt: pleats, dirty and worn along the hem
    sk = N.skirt(f, 1.03, .745, 3, 180, .066, .020, start=.012, col=CREAM, lining=CREAM_DK, mat="toon_drape", cols=25, rows=6, hem=[(3, .030), (30, .004), (90, -.004), (180, .006)], wave=.0175, nw=PLEATS, resp=.62)
    for q in sk:                                             # follows the thighs by itself, so every walk fits
        for sd, leg in (("l", "LeftUpperLeg"), ("r", "RightUpperLeg")):
            for w_, k in (("front", .65), ("back", .30)):
                for i in (1, 2):
                    b = rig.idx[f"skirt_{w_}_{sd}_{i}"]
                    q["w"][:, rig.idx[leg]] += q["w"][:, b] * k
                    q["w"][:, b] *= 1 - k
    v = sk[0]["v"]
    low = sstep(.815, .742, v[:, 2] + .012 * np.sin(v[:, 0] * 41 + 1) + .010 * np.sin(v[:, 1] * 57))
    az = np.abs(np.arctan2(v[:, 0], -v[:, 1]))
    valley = np.clip(-np.cos(az * 2 * PLEATS + .6) - .1, 0, 1) * sstep(1.02, .80, v[:, 2])      # the pleats are drawn as well: they read from ten metres
    sk[0]["col"] = mix(mix(rgb(CREAM), "#a98e66", .62 * low), "#b0905f", .75 * valley)
    f.add("wear", sk)
    S_ = Cloth([sk[0]])
    for m in (1, -1):                                        # one drawn stroke in every valley, each of another length
        for i in range(5):
            a = (np.pi * (2 * i + 1) - .6) / (2 * PLEATS)
            P, Nn = [], []
            for z in np.linspace((.985, .965, 1.0, .975, .99)[i], (.86, .80, .815, .79, .83)[i] + .012 * m, 7):
                h, n = S_.hit(A(np.sin(a) * m * .6, -np.cos(a) * .6, z), A(-np.sin(a) * m, np.cos(a), 0))
                P.append(h + n * .0012)
                Nn.append(n)
            P, Nn = np.array(P), np.array(Nn)
            v, q = strip(P, .0030 * np.interp(np.linspace(0, 1, 7), [0, .3, 1], [.15, 1, .1]), Nn)
            g = piece(v, q, "toon_cloth", "#a58a5e", np.repeat(S_.weights(P), 2, 0), ink=0, resp=.1)
            f.add("gear", K.flip(g) if (face_normals(v, q) * Nn[:-1]).sum() < 0 else g)
    for a0, a1 in ((9, 171), (189, 351)):                    # double seam of the hem
        P, Nn = [], []
        for a in np.radians(np.linspace(a0, a1, 50)):
            d = A(np.sin(a), -np.cos(a), 0)
            h, m = S_.hit(d * .6 + A(0, 0, .778), -d)
            P.append(h)
            Nn.append(m)
        f.add("gear", stitches(np.array(P), np.array(Nn), S_.weights(np.array(P)), "#9a8258", .0165, .0090, .0018))
    for m in (1, -1):                                        # patch pockets with a flap
        sewn(f, S_, (m * .112, -.4, .892), (0, 1, 0), [(-.038, .040), (.038, .040), (.040, -.030), (.030, -.040), (-.030, -.040), (-.040, -.030)], mix(CREAM, CREAM_DK, .22), "#8f774e", mat="toon_softleather", thick=.0030, resp=.15, step=.03,
             pitch=.0150)
        f.add("wear", N.patch(f, S_, [(m * .112 - .041, .941), (m * .112 - .041, .917), (m * .112 - .030, .905)], [(m * .112 + .041, .941), (m * .112 + .041, .917), (m * .112 + .030, .905)], 4, 5, lift=.0042, thick=.0040, col=CREAM, resp=.1, ink=.6))
        f.add("gear", N.buttons(f, S_, [(m * .112, .917)], .0064, GOLD, lift=.0082))
    back_mark(f, C)
    return sh, C, S_, arm


def stain(C, o, d, r, seed, squash, k, up=(0, 0, 1)):
    """One spot of oil: darker in the middle, one layer, so that nothing shines through on a bend of the cloth."""
    o2 = scatter_shape(r, seed, 13, .34, squash)
    return decal(C, o, d, o2, lambda q: mix(CREAM, OIL, 1.25 * k * np.interp(np.hypot(q[:, 0], q[:, 1] / squash) / r, [0, .35, 1], [1.25, 1.1, .55])), .0013, up=up, step=r * .62)


def stains(f, C, rows):
    """Oil, grease and dirt: [(o, d, radius, seed, squash, strength), ...]."""
    for row in rows:
        f.add("gear", stain(C, *row))


def wide_belt(f, C, z, tilt=0., size=1.45):
    b, at = N.belt(f, C, z, .050, LEATHER_DK, tilt=tilt, a_b=0, size=size, lift=.0035, buckle=GOLD, n=28)
    f.add("gear", b)
    for a in (19, -19, 42, -42):                             # loops of the smock hold it
        o, n, w = at(a)
        v, q = box((.013, .058, .0055), frame(o, n), .0012)
        f.add("gear", piece(v, q, "toon_leather", LEATHER, w, ink=.5, resp=.8, smooth=30))
    for a in (-9, -13, 10, 14):
        o, n, w = at(a, -.0004)
        v, q = lathe([(.0034, 0), (.0034, .0010), (0, .0006)], 7, frame(o, n))
        f.add("gear", piece(v, q, "toon_metal", GOLD, w, ink=0, resp=1))
    return at


def legs(f, loose, patch_side):
    """Dark working trousers with seams and one mended knee, brown boots with brass toes and oil on them."""
    ps = N.trousers(f, CHARCOAL, loose=loose, shin=1.04, resp=.72)
    f.add("wear", ps)
    T = Cloth([ps[0]])
    sewn(f, T, (patch_side * .088, -.4, .505), (0, 1, 0), turned2([(-.036, -.050), (.034, -.048), (.036, .046), (0, .052), (-.034, .048)], 4 * patch_side), "#4d4a52", "#a39a86", mat="toon_twill", resp=.1, thick=.0026, step=.03)
    bs = [rewind(p) for p in N.boots(f, BOOT, straps=2, studs=False)]
    f.add("body", bs)
    shoe = {s_: Cloth([N.half(bs[0], s_)]) for s_ in (1, -1)}
    for x, z, d, r, seed_, sq, c in ((.112, .150, (-.3, 1, -.3), .016, 70, 1.2, "#2f1c15"), (-.118, .250, (.5, 1, 0), .012, 74, 1.3, "#2f1c15"), (-.118, .112, (.5, 1, -.5), .014, 80, .6, "#99704f"), (.070, .108, (.5, 1, -.5), .012, 78, .7, "#99704f")):
        f.add("gear", decal(shoe[int(np.sign(x))], (x, -.3, z - .25 * d[2]), d, scatter_shape(r, seed_, 12, .34, sq), c, .0009, mat="toon_leather", resp=.9, step=.03))


def on_arm(t, deg, side=1, r=.065):
    """Place and direction for decals on a sleeve: along the arm, angle from the front over the top."""
    p, T, fr, up = N.Arm().at(t)
    d = fr * np.cos(np.radians(deg)) + up * np.sin(np.radians(deg))
    m = A(side, 1, 1)
    return (p + d * r) * m, -d * m, -T * m


# ================================================================== marshaller
def ear_protectors(c):
    """Two deep brass shells on leather cushions, sprung steel band with a leather pad: a mech lands twenty metres away from him."""
    F, rig = c.F, c.fig.rig
    for m in (1, -1):
        p0, n = A(81 * m, -9, -3), (m, .03, -.06)
        c.solid([(25, 2), (33, -2), (38.5, 2), (39.5, 7), (37, 12), (31, 14)], p0, n, "toon_leather", ["#2c1c17", "#3d271e", "#54382a", "#5d4030", "#4a3025", "#2c1c17"], 18, oval=(.90, 1.06), smooth=70)
        c.solid([(33.5, 12), (36.5, 13), (37, 16.5), (34.5, 19), (32.5, 19.5), (31.5, 24), (27, 29), (23, 31), (22, 30), (20, 30.5), (18, 34), (9, 37), (7.5, 36.2), (0, 37.5)], p0, n, "toon_metal",
                [BRASS_DK, GOLD, GOLD, BRASS, "#6b4a1a", BRASS, GOLD, GOLD, "#6b4a1a", "#6b4a1a", BRASS, GOLD, "#6b4a1a", GOLD], 20, oval=(.90, 1.06), smooth=38)
        for a in np.radians((45, 135, 225, 315)):
            q = p0 + A(0, np.cos(a) * 30.5, np.sin(a) * 36) + A(*n) * 22
            c.solid([(2.6, 0), (2.6, 2), (0, 3.4)], q, n, "toon_metal", STEEL, 6, ink=0)
        # fork that holds the shell
        b = c.at(np.array([90. * m]), np.array([66.]), 15.)[0]
        for d in (-1, 1):
            c.rod([p0 + A(22 * m, 33 * d, 4), p0 + A(23 * m, 31 * d, 24), p0 + A(18 * m, 16 * d, 44), b + A(1 * m, 3 * d, 0)], 2.5, "toon_metal", STEEL, 5, n=8, ink=.35)
        c.solid([(0, -6), (6.5, -6), (7, -4), (7, 7), (5, 9), (0, 9)], b - A(0, 0, 3), (.12 * -m, 0, 1), "toon_metal", BRASS, 8, ink=.4)
    z = np.r_[np.linspace(66, 150, 7), 157]
    L = np.stack([c.at(np.full(8, 90.), z, 15.), c.at(np.full(8, -90.), z, 15.)])
    path = resample(spline(np.vstack([L[0][:-1], [[0, L[0][-2][1] - 2, 173.]], L[1][:-1][::-1]]), 6), 27)
    nn = unit(path - A(0, -14, 40)) * A(1, 0, 1)
    W = lambda P, half, th, mat, col, l0: N.orient(piece(*strip(F.world(P), half, np.stack([nn[:, 0], 0 * nn[:, 0], nn[:, 2]], 1)[:len(P)], l0, th), mat, col, rig.one("Head"), ink=.6, resp=.9, smooth=40))
    c.put(W(path, .0068, .0022, "toon_metal", STEEL, 0), "gear")
    k = slice(5, 22)
    p2, n2 = path[k], nn[k]
    v, q = strip(F.world(p2), np.interp(np.linspace(0, 1, 17), [0, .10, .90, 1], [.006, .0115, .0115, .006]), np.stack([n2[:, 0], 0 * n2[:, 0], n2[:, 2]], 1), -.0045, .0085)
    c.put(N.orient(piece(v, q, "toon_leather", "#5d4030", rig.one("Head"), ink=.7, resp=.8, smooth=40)), "gear")


def hair_marshaller(f):
    """Short black hair: pushed up and to his left over the forehead, held down by the band, clipped at temples and nape."""
    c = Coif(f, BLACK, "toon_hair_warm", vol=.915)
    scalp(c, [(0, 73), (24, 72), (44, 64), (56, 48), (66, 29), (73, 6), (79, -18), (86, -16), (97, -24), (112, -40), (140, -58), (180, -66)], 2.2, "#1a171b", "#8a604a", lambda a: lerp(9, 46, sstep(84, 130, a)), cols=21, rows=9)
    R = np.random.RandomState(7)
    line = curve([(0, 71), (24, 70), (44, 61), (56, 45), (66, 27), (76, 5)])
    # front: two uneven layers of broad locks that rise from the hairline and bend over
    for row, az in ((0, np.linspace(-60, 60, 8)), (1, np.linspace(-46, 44, 6))):
        for i, a in enumerate(az):
            j = R.rand(5) - .5
            h = float(line(abs(a))) + (7 * j[3] if row == 0 else 13 + 10 * j[4])
            k = float(np.interp(a, [-62, -25, 15, 62], [.45, 1., 1.05, .5]))
            c.lock([(a - 3, h, 0), (a - 4 + 3 * j[0], h + 11, 13 * k + 2 * row), (a + 5 + 6 * j[2], lerp(h, 146, .42), (24 + 5 * j[1]) * k + 2 * row), (a + 20 + 10 * j[2], 134 + 6 * j[3], 19 * k + 3 * row), (a + 44 + 20 * j[3], 150, 6 + 5 * j[0])],
                   (36 if row == 0 else 27) + 7 * j[4], thick=9, segs=7, root=.10, belly=.40, tone=.05 + .18 * j[1] + .06 * row)
    for pts, w in (([(-9, 96, 12), (-16, 96, 23), (-25, 76, 20), (-28, 50, 12)], 14), ([(-17, 92, 10), (-29, 88, 20), (-38, 66, 16), (-40, 44, 9)], 11), ([(10, 92, 12), (5, 90, 21), (0, 76, 19), (-5, 58, 13)], 9)):
        c.lock(pts, w, thick=4, segs=6, root=.3, belly=.4, tone=.10)      # strands that fell out
    for m in (1, -1):
        for a0, z0, a1, z1, w in ((60, 43, 110, 76, 25), (69, 22, 114, 50, 23)):        # temples, under the band to the back
            c.lock([(a0 * m, z0, 0), ((a0 + 9) * m, z0 + 13, 5), (lerp(a0, a1, .6) * m, lerp(z0, z1, .75), 6), (a1 * m, z1, 3)], w, thick=5, segs=5, root=.2, belly=.5, tone=.05 * m)
        c.lock([(79 * m, 30, 0), (80 * m, 12, 3), (79 * m, -8, 2.5), (77 * m, -25, .5)], 12, thick=3, segs=4, root=.4, belly=.4, shade=.1)
        for i, a in enumerate((98, 113, 128, 143, 158, 173)):
            j = R.rand(4) - .5
            q = .45 if i == 0 else 1.                        # pressed flat below the band
            c.lock([(a * .84 * m, 155, 2), ((a + 3 * j[0]) * m, 134, (8 + 4 * j[1]) * q), ((a + 8 * j[1]) * m, 102, (10 + 4 * j[3]) * q), ((a + 22 * abs(j[2])) * m, 64 + 30 * j[3], (11 + 6 * j[0]) * q)], 33 + 7 * j[0], thick=7, segs=5, root=.35, belly=.5, tone=.14 * j[1])
        for i, a in enumerate((101, 117, 133, 149, 165, 180) if m > 0 else (101, 117, 133, 149, 165)):
            j = R.rand(4) - .5
            c.lock([(a * m, 84 + 12 * j[2], 1), ((a + 4 * j[2]) * m, 60, 6), ((a + 5 * j[1]) * m, 30, 5), ((a + 18 * j[0]) * m, 2 - 16 * float(sstep(100, 170, a)) + 20 * j[2], .5)], 27 + 6 * j[3], thick=5, segs=5, root=.35, belly=.42, tone=.10 * j[3], shade=.04)
    ear_protectors(c)
    return c


def whistle(f, C):
    """Brass whistle on a red cord."""
    o, n = C.hit(A(.020, -1, 1.186), A(0, 1, 0))
    W = C.weights(o)
    for m in (1, -1):
        P, Nn = N.lay(C, [(.052 * m + .004, -.13, 1.424), (.046 * m + .010, -.16, 1.33), (.020 + .004 * m, -.18, 1.208)], 13, .0042)
        v, q = tube(P, .0021, 5, Nn)
        f.add("gear", N.orient(piece(v, q, "toon_softleather", "#3d1a18", np.repeat(C.weights(P), 5, 0), ink=.4, resp=.1)))
    M = frame(o + n * .011, unit(A(.25, 0, -1)), n)
    for prof, c_ in (([(0, -.014), (.0052, -.014), (.0062, -.010), (.0062, .018), (.0050, .021), (.0052, .040), (.0064, .042), (.0064, .047), (0, .047)], [GOLD, GOLD, GOLD, BRASS, BRASS_DK, BRASS, GOLD, GOLD, BRASS_DK]),):
        v, q = lathe(prof, 9, M)
        cc = np.concatenate([np.tile(rgb(x), (1 if r < 1e-7 else 9, 1)) for x, (r, _) in zip(c_, prof)])
        f.add("gear", N.orient(piece(v, q, "toon_metal", cc, W, ink=.5, resp=1, smooth=40)))
    k = np.linspace(0, 2 * np.pi, 9)
    v, q = tube(o + n * .010 + A(-.002, 0, .020) + np.stack([.0065 * np.cos(k), 0 * k, .0065 * np.sin(k)], 1), .0014, 4, (0, 1, 0), caps=False)
    f.add("gear", N.orient(piece(v, q, "toon_metal", STEEL, W, ink=.2, resp=1)))


def paddle(f, side):
    """Signal paddle: dished red disc, cream bar on both faces, riveted brass rim, handle bound with leather. Own mesh on the hand socket."""
    n = "l" if side > 0 else "r"
    t = Prop(f, side, mesh="paddle_" + n, bone="socket_hand_" + n)
    t.turned([(0, -.088), (.0135, -.088), (.0165, -.082), (.0150, -.066), (.0150, .060), (.0125, .066), (.0115, .150), (0, .150)], "toon_softleather", [ASH, ASH, mix(ASH, "#ffffff", .15), LEATHER_DK, LEATHER_DK, ASH, ASH, ASH], 9, resp=.3)
    for z in (-.045, -.012, .021, .054):
        t.turned([(.0152, z - .006), (.0172, z), (.0152, z + .006)], "toon_leather", LEATHER, 9, ink=.2)
    t.turned([(.0120, .138), (.0160, .140), (.0165, .152), (.0130, .166), (.0110, .172)], "toon_metal", [BRASS_DK, GOLD, GOLD, BRASS, BRASS_DK], 9, ink=.5)
    o = (0, 0, .290)
    t.turned([(.117, -.0075), (.126, -.0105), (.132, -.0060), (.132, .0060), (.126, .0105), (.117, .0075)], "toon_metal", [BRASS_DK, GOLD, GOLD, GOLD, GOLD, BRASS_DK], 26, o, (1, 0, 0), ink=.9, smooth=40)
    t.turned([(0, -.0085), (.085, -.0070), (.119, -.0040), (.119, .0040), (.085, .0070), (0, .0085)], "toon_softleather", [mix(RED, RED_LT, .35), RED, RED_DK, RED_DK, RED, mix(RED, RED_LT, .35)], 26, o, (1, 0, 0), ink=.2, resp=.15, smooth=50)
    for s_ in (1, -1):
        t.plate([(-.1105, -.027), (-.060, -.0285), (.060, -.0275), (.1105, -.027), (.1135, 0), (.1105, .027), (.040, .0285), (-.060, .0275), (-.1105, .027), (-.1135, 0)], .0040, "toon_softleather", CREAM_LT, (.0085 * s_, 0, .290), (1, 0, 0), bevel=.0008, ink=.2, resp=.1)
        for a in np.radians(np.arange(8) * 45 + 22.5):
            t.turned([(.0042, 0), (.0034, .0022), (0, .0030)], "toon_metal", "#8f6c2c", 5, (.0092 * s_, np.cos(a) * .1255, .290 + np.sin(a) * .1255), (s_, 0, 0), ink=0)


def mark_marshaller(f, C):
    """Two cream bars on the band between the shoulders: the senior hand of the deck."""
    for x in (-.020, .020):
        f.add("gear", decal(C, (x, .4, (Z0 + Z1) / 2), (0, -1, 0), turned2([(-.0085, -.025), (.0085, -.025), (.0085, .025), (-.0085, .025)], -14), CREAM_LT, .0026, step=.03))


def marshaller():
    f = Hand("crew_a", Build(height=1.78, head=.98, shoulder=1.16, chest=(1.15, 1.10), waist=(1.12, 1.08), hip=(1.06, 1.05), arm=1.12, fore=1.10, leg=1.04, hand=1.06, foot=1.03, neck=1.10, pinch=.15, belly=.28),
             CrewFace(**FACES["marshaller"]))
    legs(f, 1.10, 1)
    f.add("body", [rewind(p) for p in N.hands(f, "glove", GLOVE, plate=False)])
    sh, C, S_, arm = smock(f, {}, mark_marshaller)
    # turned-back red cuffs, worn pale along the edge
    worn = mix(RED, "#d8a98c", .55)
    f.add("wear", N.arm_tube(f, [(.850, .048), (.800, .0600), (.803, .0640), (.815, .0655), (.870, .0650), (.915, .0640), (.926, .0620), (.920, .0570), (.880, .046)], "toon_softleather", [RED_DK, RED_DK, worn, RED, RED, RED, worn, RED_DK, RED_DK], 16, resp=.45, smooth=50))
    S2 = Cloth([arm[0]])
    for side in (1, -1):                                      # leather on the elbows
        o, d, up = on_arm(.545, 200, side, .07)
        sewn(f, S2, o, d, scatter_shape(.036, 3, 12, .0, 1.35), LEATHER_LT, THREAD, up=up, lift=.0022, thick=.0030, resp=.5, step=.018, pitch=.0160)
    for t, deg, side, r, s_, k in ((.70, 30, 1, .020, 11, .42), (.74, 10, -1, .024, 15, .50), (.34, 40, -1, .014, 19, .34)):
        o, d, up = on_arm(t, deg, side)
        f.add("gear", stain(S2, o, d, r, s_, 1.3, k, up))
    stains(f, C, [((.085, -.4, 1.150), (0, 1, 0), .024, 31, .7, .40), ((.110, -.4, 1.115), (0, 1, 0), .010, 33, .9, .55), ((-.095, .4, 1.13), (0, -1, 0), .022, 37, .8, .32)])
    stains(f, S_, [((-.060, -.4, .815), (0, 1, 0), .026, 41, .8, .44), ((.150, -.3, .790), (-.5, 1, 0), .020, 43, .7, .36), ((.05, .4, .84), (0, -1, 0), .026, 47, .7, .32)])
    at = wide_belt(f, C, 1.048, .006)
    f.add("gear", N.hang(f, at, -70, (.062, .074, .034), LEATHER), N.hang(f, at, 112, (.054, .060, .030), LEATHER))
    # rolled signal flag in two loops at the back of the belt
    o, n, w = at(158, .016)
    t_ = unit(np.cross(n, A(0, 0, 1)) + A(0, 0, .10))
    v, q = tube(np.array([o + t_ * x for x in (-.098, -.088, -.030, .030, .088, .098)]), [.008, .0165, .0185, .0175, .0165, .008], 9, n)
    f.add("gear", N.orient(piece(v, q, "toon_softleather", np.repeat(np.array([rgb(c) for c in (CREAM_DK, RED, CREAM_LT, RED, CREAM_LT, CREAM_DK)]), 9, 0), w, ink=.7, resp=.3, smooth=60)))
    for x in (-.045, .045):
        v, q = lathe([(.0180, -.005), (.0205, -.004), (.0205, .004), (.0180, .005)], 9, frame(o + t_ * x, t_))
        f.add("gear", N.orient(piece(v, q, "toon_leather", LEATHER_DK, w, ink=.5, resp=.8)))
    whistle(f, C)
    hair_marshaller(f)
    for s_ in (1, -1):
        paddle(f, s_)
    return f


def poses_marshaller():
    def stand(p):                                             # waiting: one paddle on the shoulder, the other hangs
        p.shift = A(-.022, -.008, 0)
        p.turn(Hips=(0, 6, -3), Spine=(-1, 0, 2), Chest=(-3, 0, 2), UpperChest=(-2, -1, 0), Neck=(1, 2, 0), Head=(-1, 5, 2))
        p.legs((.155, .045, 26), (-.105, -.01, 12))
        p.arm("Left", p.spot("Chest", (.215, .215, 1.235)), A(1, -.9, -.2), A(-.25, .25, .93), A(.30, .92, -.20), "grip")
        p.arm("Right", p.spot("Hips", (-.325, .045, .840)), A(-.5, 0, -1), A(.22, -.72, .64), A(-.20, -.68, -.70), "grip")

    def signal(p):                                            # "this way": one paddle high, the other shows the direction
        p.shift = A(.012, -.018, 0)
        p.turn(Hips=(0, -4, 1), Spine=(-2, 1, -1), Chest=(-4, 2, -2), UpperChest=(-3, 2, -1), Neck=(-1, 2, 0), Head=(-4, 6, -1), LeftShoulder=(0, 0, 4), RightShoulder=(0, 0, -12))
        p.legs((.190, .02, 26), (-.185, .015, 24))
        p.arm("Left", A(.655, 1.415, .190), A(.1, -1, -.5), A(.42, .05, .90), A(.90, .10, -.42), "grip")
        p.arm("Right", A(-.345, 1.800, .215), A(-1, -.1, -.1), A(.05, .36, .93), A(-.10, .93, -.36), "grip")
    return dict(stand=stand, signal=signal)


# ================================================================== line hand
SCARF = curve([(0, 67), (22, 66), (45, 58), (66, 43), (82, 33), (98, 23), (114, 6), (140, -18), (180, -33)])


def scarf(c):
    """Head cloth: its folds run together in the knot at the back, a rolled edge over the forehead. The valleys are drawn as well."""
    knot = c.at(np.array([180.]), np.array([-20.]), 0.)[0]
    LIFT, WAVES = 8.0, 11.

    def polar(a, z):
        arc, up = (180 - np.abs(a)) / 180 * 330, z - knot[2] + 8
        return np.arctan2(np.sign(a) * arc, np.maximum(up, -10) + 1e-3), np.hypot(arc, up)

    def strength(dist):
        return (np.exp(-dist / 230) + .12) * sstep(5, 55, dist)

    def fold(a, z):
        th, dist = polar(a, z)
        r = .5 + .5 * np.cos(WAVES * th)
        k = strength(dist)
        return 9.5 * k * (r ** .6 - .6), np.clip((1 - r) ** 2.2 * k * .95, 0, 1)
    n = 48
    a = np.linspace(-180, 180, n, endpoint=False)
    rows, cols = [], []
    for t in np.linspace(0, .94, 11):
        z = lerp(150., SCARF(np.abs(a)), (1 - t) ** 1.12)
        d, v = fold(a, z)
        d = d * sstep(154, 120, z)
        rows.append((lambda q, z=z: z, lambda q, d=d: LIFT + d))
        cols.append(mix(mix(RED, RED_LT, .12), RED_DK, v * .8))
    rows.append((156, 1.5))
    cols.append(np.tile(rgb(RED), (n, 1)))
    top = c.F.world(np.array([[0., 0, 112]]))[0][2]

    def flat(w):                                              # the cloth presses the crown down: a head, not a dome
        w = np.array(w)
        w[:, 2] = np.where(w[:, 2] > top, top + (w[:, 2] - top) * .84, w[:, 2])
        return w

    def stroke(aa, zz, w):
        P = c.at(aa, zz, LIFT + fold(aa, zz)[0] + 1.2)
        m, nn = len(P), c.H.to_world_dir(c.normal(P))
        v, q = strip(flat(c.F.world(P)), w * np.interp(np.linspace(0, 1, m), [0, .25, 1], [.5, 1, .06]), nn)
        g = piece(v, q, "toon_cloth", mix(RED_DK, "#2c070b", .35), c.fig.rig.one("Head"), ink=0, resp=.1)
        if (face_normals(v, q) @ nn[m // 2]).sum() < 0:
            K.flip(g)
        c.put(g, "gear")
    g = c.shell(rows, "toon_cloth", np.concatenate(cols), cols=n, resp=.25, smooth=180)
    k_ = np.concatenate([c.at(a, np.full(n, float(np.clip(z(a)[0] if callable(z) else z, -40, 157))) if not callable(z) else z(a), 0.) for z, _ in rows])
    g["nrm"], g["nk"] = c.H.to_world_dir(c.normal(k_)), np.full(len(k_), .62)               # one clean border between light and shade
    g["v"] = flat(g["v"])
    lid = tuple(range(len(rows) * n - n, len(rows) * n))      # closed on top: the crew is mostly seen from above
    g["f"].append(lid if face_normals(g["v"], [lid])[0][2] > 0 else lid[::-1])
    for i, k in enumerate(np.arange(-5, 5)):                  # one stroke in every valley, each of another length
        th = (2 * k + 1) * np.pi / WAVES
        d = np.linspace(26, 26 + (84, 150, 110, 170, 128)[i % 5], 9)
        arc, up = np.abs(d * np.sin(th)), d * np.cos(th)
        aa, zz = np.sign(np.sin(th)) * (180 - arc / 330 * 180), up + knot[2] - 8
        ok = (zz > SCARF(np.abs(aa)) + 5) & (zz < 140)
        if ok.sum() < 4:
            continue
        aa, zz = aa[ok], zz[ok]
        stroke(aa, zz, .0032)
    for pts in ([(-26, 73), (-36, 88), (-58, 102), (-86, 108)], [(12, 73), (22, 90), (44, 107), (76, 116)], [(40, 66), (56, 79), (80, 86), (106, 84)], [(-50, 62), (-66, 73), (-90, 76)], [(-4, 75), (-2, 90), (8, 106)]):
        Q_ = resample(spline(np.array(pts, float), 6), 8)      # pulls from the edge over the forehead to the knot
        stroke(Q_[:, 0], Q_[:, 1], .0024)
    b = np.linspace(-180, 180, 33)
    P = c.at(b, SCARF(np.abs(b)) + 1.5 * np.sin(np.radians(b) * 3), 9.4)
    P[-1] = P[0]
    c.rod(P, 4.6 + .9 * np.sin(np.arange(33) * 1.3), "toon_cloth", mix(RED, RED_DK, .35), 5, ink=.5, closed=True)
    # knot and two ends
    k = c.at(np.array([180.]), np.array([-36.]), 13.)[0]
    c.solid([(0, -13), (10, -9), (14.5, 0), (10.5, 9), (0, 12)], k, (1, 0, .12), "toon_cloth", mix(RED, RED_DK, .2), 9, ink=.8, smooth=70, resp=.2)
    F = c.F
    for m, pts, w in ((1, [(6, -6, -2), (28, -17, -4), (46, -22, -24), (52, -16, -54), (62, -18, -78)], (9, 17, 22, 21, 15)), (-1, [(-5, -7, -3), (-20, -20, -12), (-26, -26, -42), (-20, -24, -74), (-28, -30, -102)], (9, 16, 21, 21, 14))):
        P = resample(spline(k + np.array(pts, float), 6), 9)
        ww = np.interp(np.linspace(0, 1, 9), np.linspace(0, 1, 5), w)
        T, S, Nr = frames(P, A(0, -1, .1))
        sec = [(-1, 0), (-.45, 2.6), (.1, -.6), (.6, 2.4), (1, 0), (.55, -1.6), (.05, -4.2), (-.5, -1.4)]
        v = np.stack([P + S * (ww * .5 * x)[:, None] + Nr * (y * np.interp(np.arange(9), [0, 2, 8], [1.5, 1, .8]))[:, None] for x, y in sec], 1).reshape(-1, 3)
        q = grid_faces(8, 9, True) + [tuple(range(8))[::-1], tuple(range(64, 72))]
        c.put(N.orient(piece(F.world(v), q, "toon_cloth", mix(rgb(RED), RED_DK, np.tile([.1, 0, .7, 0, .1, .6, .4, .6], 9)), c.fig.rig.one("Head"), ink=.8, resp=.2, smooth=50)), "gear")


def hair_linehand(f):
    """Thick brown waves under the scarf: loose on her left, tucked behind the ear on her right."""
    c = Coif(f, BROWN, "toon_hair_warm", vol=.945)
    scalp(c, [(0, 70), (26, 68), (46, 58), (60, 40), (70, 22), (78, 4), (86, -10), (97, -24), (112, -44), (140, -66), (180, -72)], 2.0, BROWN[0], BROWN[1], 8., cols=17, rows=7)
    R = np.random.RandomState(12)
    edge = lambda a: float(SCARF(min(abs(a), 180.)))

    def wave(a, z, w, lift=9., amp=4.5, turns=2.2, ph=0., segs=9, root=3., tone=0., thick=8.):
        """One wavy lock from under the edge of the scarf down to z."""
        t = np.linspace(0, 1, 7)
        h = edge(a) + root
        q = np.sin(t * turns * 2 * np.pi + ph)
        pts = [(a + amp * x * sstep(.05, .4, u), lerp(h, z, u), lift * float(sstep(0, .28, u)) + 2.6 * np.cos(u * turns * 2 * np.pi + ph) * float(sstep(.1, .4, u)) + (5 * u if z < -60 else 0)) for u, x in zip(t, q)]
        c.lock(pts, w, thick=thick, segs=segs, root=.62, belly=.55, tone=tone)
    # back: two layers
    for i, a in enumerate(np.linspace(112, 248, 7)):
        j = R.rand(4) - .5
        wave(a - 360 * (a > 180), -72 + 10 * j[0], 42, 6, 3.5, 1.6, 6 * j[1], 7, tone=-.06, thick=7)
    for i, a in enumerate(np.linspace(104, 256, 8)):
        j = R.rand(4) - .5
        wave(a + 6 * j[0] - 360 * (a > 180), -98 + 14 * j[1], 32 + 6 * j[2], 12, 5.5, 2.1, 6 * j[3], 9, tone=.10 * j[0] + .05)
    # her left: falls beside the cheek to the jaw
    for a, z, w, l in ((94, -92, 36, 9), (80, -84, 32, 12), (69, -66, 25, 13), (100, -106, 26, 15), (75, -98, 18, 17)):
        wave(a, z, w, l, 4.5, 2.0, a * .37, 9, tone=.06 * np.sin(a))
    c.lock([(38, 66, 1), (48, 56, 8), (59, 36, 11), (66, 10, 10), (69, -14, 9)], 24, thick=6, segs=7, root=.5, belly=.4, tone=.03)
    wave(61, -34, 20, 8, 4., 1.5, .9, 8, tone=.02, thick=6)     # closes the temple below the large wave
    # her right: behind the ear, one curl in front of it
    for a, z, w, l in ((-112, -96, 30, 10), (-121, -84, 30, 8)):
        wave(a, z, w, l, 4., 2.0, a * .21, 8, tone=.04)
    wave(-70, -58, 15, 6, 3.6, 1.5, .6, 10, tone=.14, thick=5)
    wave(-63, -20, 12, 7, 3., 1.1, 2.1, 7, tone=.05, thick=4)
    # forehead: parted on her right, the large wave goes to her left
    for pts, w, t_ in (([(-12, 70, 1), (2, 63, 10), (21, 48, 14), (40, 31, 14), (55, 10, 12), (63, -14, 13), (62, -36, 11)], 25, .10), ([(-4, 70, 1), (16, 65, 9), (36, 50, 13), (54, 28, 13), (66, 2, 12), (70, -24, 13)], 24, .0),
                       ([(-14, 70, 1), (-8, 58, 9), (6, 45, 12), (20, 37, 11), (30, 24, 9)], 15, .18), ([(-16, 70, 1), (-28, 60, 9), (-43, 43, 12), (-56, 20, 11), (-62, -4, 9)], 20, .06),
                       ([(-18, 70, 1), (-25, 55, 9), (-34, 43, 10), (-38, 30, 7)], 11, .16)):
        c.lock(pts, w, thick=6, segs=8, root=.5, belly=.45, tone=t_)
    scarf(c)
    for m in (1, -1):                                         # brass rings in the ears
        k = np.linspace(0, 2 * np.pi, 13)
        c.rod(A(84.5 * m, -9, -35) + np.stack([1.5 * np.sin(k), 8 * np.sin(k), 8 * np.cos(k)], 1), 1.7, "toon_metal", GOLD, 6, closed=True, ink=.3)
    return c


def rope(f, P, Nn, W, r, mesh="gear", turn=40., col=HEMP, dk=HEMP_DK, ends=False):
    """Laid rope: three strands that wind round each other, in geometry and colour."""
    n = len(P)
    T, S, M = frames(P, Nn)
    a = 2 * np.pi * np.arange(6) / 6 + np.radians(turn) * np.arange(n)[:, None]
    rr = r * np.where(np.arange(6) % 2, .78, 1.10)
    v = (P[:, None] + S[:, None] * (np.cos(a) * rr)[..., None] + M[:, None] * (np.sin(a) * rr)[..., None]).reshape(-1, 3)
    q = grid_faces(6, n, True) + ([tuple(range(6))[::-1], tuple(range(n * 6 - 6, n * 6))] if ends else [])
    c = mix(rgb(col), dk, np.tile([0., .85], 3 * n))
    f.add(mesh, N.orient(piece(v, q, "toon_softleather", c, W if len(W) == 1 else np.repeat(W, 6, 0), ink=.55, resp=.1, smooth=70)))


def hawser(f, C):
    """Coil of hemp over the left shoulder, bound with red cord on the chest; one end hangs out of it."""
    R = np.random.RandomState(2)
    mid = []
    for i, (d, l, drop) in enumerate(((-.030, .013, .00), (-.010, .024, .012), (.012, .014, .026), (.031, .023, .040))):
        pts = [(.112 - d * .7, .00, 1.47), (.084 - d, -.13, 1.38), (.012 - d, -.17, 1.25), (-.095 - d * .6, -.16, 1.13 - d * .8 - drop * .5), (-.178, -.07, 1.045 - 1.2 * d - drop), (-.172, .06, 1.045 - 1.2 * d - drop), (-.085 - d, .14, 1.13 - d - drop * .5), (.015 - d, .15, 1.265), (.083 - d, .11, 1.39)]
        P, Nn = N.lay(C, pts + pts[:1], 41, l)
        P = P + Nn * (.007 * sstep(1.11, 1.06, P[:, 2]))[:, None]          # over the belt
        P[-1], Nn[-1] = P[0], Nn[0]
        rope(f, P, Nn, C.weights(P), .0112, turn=45.)
        mid.append((P, Nn))
    k = int(np.argmin(np.linalg.norm(mid[1][0] - A(-.030, -.17, 1.20), axis=1)))
    o = np.mean([P[k] for P, _ in mid], 0)
    t, n = unit(mid[1][0][k + 1] - mid[1][0][k - 1]), unit(np.mean([m[k] for _, m in mid], 0))
    M = frame(o, t, n)
    prof = [(1.02, -.024), (1.12, -.021), (1.02, -.016), (1.14, -.010), (1.03, -.005), (1.14, .001), (1.03, .006), (1.14, .012), (1.02, .017), (1.0, .020)]
    v, q = lathe([(r, z) for r, z in prof], 14)
    v = v * A(.0420, .0205, 1)
    f.add("gear", N.orient(piece(K.place(v, M), q, "toon_softleather", np.repeat(np.array([rgb(RED_DK if i % 2 == 0 else RED) for i in range(10)]), 14, 0), C.weights(o), ink=.6, resp=.2, smooth=40)))
    P, Nn = N.lay(C, [tuple(o + t * .015 + A(.02, 0, 0)), (.020, -.17, 1.165), (.034, -.17, 1.105), (.030, -.17, 1.072)], 9, .012)
    rope(f, P, Nn, C.weights(P), .0098, turn=52, ends=True)
    v, q = lathe([(.0108, -.006), (.0118, 0), (.0108, .008), (0, .010)], 7, frame(P[-1], unit(P[-1] - P[-2])))
    f.add("gear", N.orient(piece(v, q, "toon_softleather", RED, C.weights(P[-1]), ink=.4, resp=.2)))


def spike(f, at):
    """Marlinspike and sheath knife of a rigger on the belt."""
    o, n, w = at(54, .012)
    d = unit(A(.05, 0, -1) + n * .10)
    for prof, mat, c_, seg in (([(0, .060), (.0095, .056), (.0120, .046), (.0090, .032), (.0070, .026)], "toon_softleather", "#8f5a30", 9), ([(.0078, .028), (.0092, .025), (.0092, .018), (.0070, .014), (.0062, -.03), (.0040, -.085), (0, -.125)], "toon_metal", STEEL, 8)):
        v, q = lathe([(r, -z) for r, z in prof], seg, frame(o, d, n))
        f.add("gear", N.orient(piece(v, q, mat, c_, w, ink=.6, resp=.9, smooth=45)))
    v, q = lathe([(.0105, -.016), (.0125, -.012), (.0125, .012), (.0105, .016)], 9, frame(o, d, n))
    f.add("gear", N.orient(piece(v, q, "toon_leather", LEATHER, w, ink=.5, resp=.8)))


def boathook(f, h=1.16):
    """Boat hook: ash pole with leather grip, red and cream rings near the head, forged spike and hook. Own mesh on the right socket."""
    t = Prop(f, -1, mesh="hook", bone="socket_hand_r")
    k = 1 / f.b.hand
    h, top, r = h * k, .86 * k, .0142 * k
    t.turned([(0, -h + .02), (r * 1.02, -h + .02), (r * 1.08, -.45), (r, -.105), (r, .105), (r * 1.08, .40), (r, top - .20), (r, top - .16), (r, top - .12), (r, top - .08), (r, top)], "toon_softleather",
             [ASH, mix(ASH, "#4a2c14", .5), ASH, mix(ASH, "#4a2c14", .35), mix(ASH, "#4a2c14", .35), ASH, ASH, ASH, ASH, ASH, ASH], 10, resp=.25)
    for z, c_ in ((top - .215, RED), (top - .165, CREAM_LT), (top - .115, RED)):
        t.turned([(r * 1.01, z - .024), (r * 1.06, z - .022), (r * 1.06, z + .022), (r * 1.01, z + .024)], "toon_softleather", c_, 10, ink=.2, resp=.2)
    t.turned([(r, -.098), (r * 1.16, -.094), (r * 1.20, 0), (r * 1.16, .094), (r, .098)], "toon_leather", ["#4a1216", RED, mix(RED, RED_LT, .5), RED, "#4a1216"], 10, resp=.7, ink=.5)
    t.turned([(0, -h), (r * .8, -h), (r * 1.25, -h + .016), (r * 1.3, -h + .070), (r * 1.08, -h + .085)], "toon_metal", IRON, 10, ink=.6)
    t.turned([(r * 1.05, top - .050), (r * 1.45, top - .046), (r * 1.50, top - .020), (r * 1.25, top - .014), (r * 1.20, top + .060), (r * 1.45, top + .068), (r * 1.45, top + .088), (r * 1.0, top + .100), (r * .85, top + .170), (r * .62, top + .215), (r * .95, top + .228), (r * .95, top + .240), (0, top + .258)],
             "toon_metal", [BRASS_DK, GOLD, GOLD, BRASS_DK, IRON, IRON, mix(IRON, "#ffffff", .2), IRON, IRON, IRON, IRON, mix(IRON, "#ffffff", .25), mix(IRON, "#ffffff", .35)], 10, smooth=40)
    a = np.radians(np.linspace(-70, 175, 11))
    o, R_ = A(0, .052, top + .088), .046
    P = np.array([A(0, .006, top + .020)] + [o + A(0, -np.cos(q) * R_, np.sin(q) * R_) for q in a])
    t.rod(P, np.interp(np.arange(12), [0, 2, 7, 11], [.0095, .0105, .0085, .0022]), "toon_metal", mix(IRON, "#ffffff", .08), 7, smooth=60)
    t.rod([(0, .002, top + .030), (0, .018, top + .012)], .0120, "toon_metal", IRON, 7, ink=.3)


def mark_linehand(f, C):
    """One cream bar on the band at the back."""
    f.add("gear", decal(C, (0, .4, (Z0 + Z1) / 2), (0, -1, 0), turned2([(-.0085, -.025), (.0085, -.025), (.0085, .025), (-.0085, .025)], -14), CREAM_LT, .0026, step=.03))


def linehand():
    f = Hand("crew_b", Build(height=1.71, head=1.0, shoulder=1.03, chest=(1.02, 1.02), waist=(.98, .98), hip=(1.09, 1.04), arm=1.03, fore=1.08, leg=1.05, calf=1.03, hand=1.0, neck=.96, pinch=.50, bust=.70),
             CrewFace(**FACES["linehand"]))
    legs(f, 1.08, -1)
    f.add("body", N.forearm(f, k=1.05), [rewind(p) for p in N.hands(f, "fingerless", "#6a4630")])
    sh, C, S_, arm = smock(f, dict(end=.47, scale=1.02), mark_linehand)
    # sleeves rolled up above the elbow, the red lining of the cuff shows
    dk = CREAM_DK
    f.add("wear", N.arm_tube(f, [(.415, .050), (.415, .0630), (.430, .0662), (.452, .0655), (.458, .0628), (.462, .0668), (.482, .0692), (.504, .0678), (.516, .0632), (.510, .0540), (.48, .045)], "toon_softleather", [dk, CREAM, CREAM, CREAM, RED_DK, RED, mix(RED, RED_LT, .3), RED, RED_DK, RED_DK, RED_DK], 16, 0, .5, smooth=50))
    S2 = Cloth([arm[0]])
    o, d, up = on_arm(.25, 38, -1)
    sewn(f, S2, o, d, turned2([(-.026, -.030), (.024, -.032), (.028, .028), (-.024, .030)], 12), "#cbb382", "#7d5a34", up=up, mat="toon_softleather", resp=.2, step=.03, pitch=.0150)
    o, d, up = on_arm(.33, 20, 1)
    f.add("gear", stain(S2, o, d, .018, 19, 1.2, .40, up))
    stains(f, C, [((-.100, -.4, 1.345), (0, 1, 0), .017, 51, .8, .36), ((.100, -.4, 1.125), (0, 1, 0), .022, 53, .8, .42), ((.085, .4, 1.11), (0, -1, 0), .024, 57, .8, .34)])
    stains(f, S_, [((.050, -.4, .812), (0, 1, 0), .026, 61, .8, .46), ((-.155, -.3, .800), (.5, 1, 0), .022, 63, .7, .38), ((-.06, .4, .83), (0, -1, 0), .024, 67, .7, .34)])
    at = wide_belt(f, C, 1.044, -.010, 1.4)
    f.add("gear", N.hang(f, at, 138, (.060, .070, .034), LEATHER))
    spike(f, at)
    hawser(f, Cloth([C.src, S_.src] if hasattr(S_, "src") else [sh.cloth_piece]))
    hair_linehand(f)
    boathook(f)
    return f


def poses_linehand():
    def stand(p):
        p.shift = A(.030, -.012, 0)
        p.turn(Hips=(0, -6, 4), Spine=(0, 0, -2), Chest=(-2, 0, -2.5), UpperChest=(-1, 0, -1), Neck=(0, 4, 1), Head=(-1, 8, 4))
        p.legs((.090, .0, 12), (-.150, .06, 28))
        p.arm("Right", A(-.370, 1.16, .17), A(-1, -.6, -.5), A(.4, -.1, 1), A(-.030, 1, .02), "grip")
        side_hand(p, "Left", ("Hips", (.190, .03, 1.03)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")

    def hook(p):                                              # lunge: the hook reaches up for a line, both hands on the pole
        p.shift = A(.020, -.105, .030)
        p.turn(Hips=(4, -26, 0), Spine=(2, -4, 0), Chest=(-2, -6, 2), UpperChest=(-3, -4, 2), Neck=(-6, 12, 0), Head=(-10, 16, -3))
        p.legs((.150, .330, 6), (-.170, -.330, 46), lift=(0, 20))
        along = unit(A(.56, .52, .64))                        # towards the head of the hook: past her left cheek, never across the face
        R0 = A(-.265, .985, .085)
        side = unit(np.cross(along, A(0, 1, 0)))
        fr = unit(np.cross(side, along))
        p.arm("Right", R0, A(-1, -.5, -.6), unit(fr * -.35 - side * .9), along, "grip")
        p.arm("Left", R0 + along * .52, A(.8, -1, .1), unit(fr * .30 + side * .95), along, "grip")
    return dict(stand=stand, hook=hook)


# ================================================================== delivery
CAST = {"a": (marshaller, poses_marshaller, "crew_a", "MARSHALLER"), "b": (linehand, poses_linehand, "crew_b", "LINEHAND")}


def write_poses(table, path):
    L = ["class_name CrewPoses", "extends RefCounted", "## Poses of the hangar crew, written by blender/characters/npc_crew.py: do not edit. Marshaller = crew_a.glb, line hand = crew_b.glb.",
         "## Turns as in KitePose: degrees about the model axes, parents first. Both soles are on the floor at y = 0.",
         "##   CrewPoses.apply(skeleton, CrewPoses.MARSHALLER_SIGNAL)            # with paddles / boat hook", "##   CrewPoses.apply(skeleton, CrewPoses.LINEHAND_STAND, false)           # empty hands", "",
         "const TOOLS: Array[String] = [%s]" % ", ".join(f'"{t}"' for t in TOOLS), ""]
    for who, ps in table.items():
        for name, p in ps.items():
            L += [f"const {who}_{name.upper()} := {{", "\t\"shift\": Vector3(%.4f, %.4f, %.4f)," % tuple(p["shift"]), "\t\"turns\": {"]
            row = ["\"%s\": Vector3(%.2f, %.2f, %.2f)" % ((n,) + tuple(Q.euler(q))) for n, q in p["turns"].items()]
            L += ["\t\t" + ", ".join(row[i:i + 3]) + "," for i in range(0, len(row), 3)]
            L += ["\t},", "}", ""]
    L += ["static func apply(sk: Skeleton3D, pose: Dictionary, tools: bool = true) -> void:", "\tKitePose.reset(sk)", "\tKitePose.apply(sk, pose[\"turns\"])", "\tvar hips := sk.find_bone(\"Hips\")",
          "\tvar turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis", "\tsk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * (pose[\"shift\"] as Vector3))", "\tshow_tools(sk, tools)", "",
          "## Paddles and boat hook are meshes of their own on the hand sockets.", "static func show_tools(sk: Skeleton3D, on: bool) -> void:", "\tfor mi: MeshInstance3D in sk.find_children(\"*\", \"MeshInstance3D\", true, false):",
          "\t\tif String(mi.name) in TOOLS:", "\t\t\tmi.visible = on", ""]
    open(path, "w").write("\n".join(L))


def main():
    from aegis import review as RV
    from aegis import ship as SH
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    fast = "fast" in args
    out = opt.get("out") or f"{SH.GAME}/models/characters"
    os.makedirs(out, exist_ok=True)
    reps, table = [], {}
    for k in [a for a in args if a in CAST] or list(CAST):
        t0 = time.time()
        make, poses, name, who = CAST[k]
        RV.reset()
        f = make()
        if f.face.deep:
            for ps in f.kit.meshes.values():
                for p in ps:
                    p["mat"] = "toon_skin_deep" if p["mat"] == "toon_skin" else p["mat"]
        rep = f.finish(f"{out}/{name}.glb", rays=10 if fast else 40, keys=False if fast else "speech")
        table[who] = {}
        for n, fn in poses().items():
            p = Pose(f)
            fn(p)
            table[who][n] = p.json()
            if "out" in opt:
                N.write_pose(f"{out}/{name}.{n}.json", p.json())
        rep["budget"], rep["crown"] = 25000, round(float(f.fit.one("Head", f.F.world((0, -8, 146))[0])[2]), 3)
        rep["tris_without_tools"] = rep["tris"] - sum(rep["parts"].get(t, 0) for t in TOOLS)
        reps.append(rep)
        print("ASSET", name, rep["tris"], "tris", "without tools", rep["tris_without_tools"], "culled", rep["culled"], rep["parts"], "crown", rep["crown"], rep["bytes"] // 1024, "KB", len(rep["bones"]), "bones", round(time.time() - t0, 1), "s", flush=True)
        for m, ps in f.kit.meshes.items():
            bad = [(i, p["mat"], len(twisted(p))) for i, p in enumerate(ps) if twisted(p)]
            if bad:
                print("TWISTED", m, bad)
        if "pieces" in args:
            for m, ps in f.kit.meshes.items():
                print("   ", m, sorted(((sum(len(q) - 2 for q in p["f"]), p["mat"], i) for i, p in enumerate(ps)), reverse=True)[:14])
    if "out" not in opt and not fast and len(table) == len(CAST):
        assert all(r["tris"] <= 30000 for r in reps), [r["tris"] for r in reps]
        json.dump(reps, open(f"{SH.ROOT}/docs/reports/characters_crew.json", "w"), indent=1)
        write_poses(table, f"{SH.ROOT}/game/src/npc/CrewPoses.gd")


if __name__ == "__main__":
    main()
