"""CHR-SQUAD-A and CHR-SQUAD-B: Sanaa (1.84 m, navigator) and Dayo Adeyemi (1.68 m, signaller), the two of Kite's squad.

One idea: the siblings share everything in halves. One green cape was torn in two, she wears her half on the left
shoulder, he his on the right, the torn edge is stitched with yellow thread; one pair of brass bracers, one each.
Same uniform, she buttons it to the chin, he wears it open with rolled sleeves over the belly.

Run: blender/run.sh blender/characters/npc_squad.py [-- a] [b] [fast] [out=/abs/folder]
  a = Sanaa (squad_a.glb), b = Dayo (squad_b.glb), default both. fast: no expressions, coarse occlusion.
  Without out= it writes game/assets/models/characters/, the report and game/src/npc/SquadPoses.gd.
  With out= it also writes <file>.<pose>.json for game/scenes/test/CharacterSheet.gd.

Built with npckit in Kite's space. Meshes: npc_head (face, beard, all shape keys), npc_hair, npc_body, npc_wear, npc_gear,
npc_cape, npc_pistol (Dayo). Extra bones: cape_1..3 (back), cape_side_1..3 (over the arm), hair_tail_1..3 (Sanaa),
skirt_*, socket_hand_l / socket_hand_r (Y towards the thumb, in the middle of a closed hand).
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
import kite_body as KB
import kite_gear as KG
from kite_jacket import Cloth
from charkit import (A, both, box, curve, face_normals, frame, frames, gauss, grid_faces, lathe, lerp, mirror, mix, piece, place, prism, resample, rgb,
                     spline, sstep, strip, tube, unit)
from npc_things import dial, side_hand, relaxed_arm
from npckit import (BRASS, BRASS_DK, CHARCOAL, GREEN, GREEN_DK, LEATHER, LEATHER_DK, STAND, STEEL, Build, Coif, Pose, Prop, Shell)

SKIN, WARM, GLOW, DEEP_SKIN, LIP, LINE = "#8a5440", "#b0594a", "#b5785a", "#5c3128", "#b0423a", "#34130f"
CREAM, CREAM_DK, RED, RED_DK, GOLD, THREAD = "#eee2c8", "#b9a684", "#8a262b", "#561419", "#d6a53c", "#dfae4e"
HAIR = ("#140e11", "#211719", "#38272a", "#6a4a44")


# ================================================================== FACE NUMBERS: everything that shapes the two faces is in this block
# The face itself comes from the shared kit (npc_face.Face, kite_face). After a change of that kit: adjust the numbers here and rebuild.
# FACE_TWEAKS = False switches off what SquadHead adds to the kit (own ears, fuller lips, angle of the jaw, painted light, light on the lip);
# beard, hair, goggles and earrings stay and follow the skull of the kit (`Form`, `skin`, `mouth_ring`).
# Skin material: game/assets/materials/toon_skin_deep.tres (ramp for dark skin), colours: SKIN .. LINE above.
FACE_TWEAKS = True
FACE_NUMBERS = {
    "sanaa": dict(
        skin=SKIN, warm=WARM, lip=LIP, line=LINE, jaw=1.0, chin=1.04, chin_len=2.5, cheek=.99, corner=.035, eye_w=1.04, eye_up=.94, eye_lo=.92,
        eye_tilt=.5, lid=.10, iris="#d9922a", iris_size=1., lash=.80, flick=.8, brow="#1a0f10", brow_t=1.1, brow_arch=1.0, brow_z=0., nose=1.02,
        nose_w=1.22, nostril=.45, mouth=1.10, blush=.55, lower_lip=.7, full=1.1, lid_col="#b06a3c", rest=dict(smile=.02, brow_in=-1.4, brow_out=.6, squint=.10)),
    "dayo": dict(
        skin=SKIN, warm=WARM, lip=LIP, line=LINE, jaw=1.13, chin=1.10, chin_len=-3, cheek=1.11, corner=.03, eye_up=1.0, eye_lo=.94, eye_tilt=-1.5,
        iris="#d9922a", iris_size=1.04, columns=21, lash=.40, flick=0., lower=.5, brow="#1a0f10", brow_t=1.7, brow_arch=.75, brow_z=5.5, nose=1.0, nose_w=1.5,
        nostril=.65, mouth=1.22, blush=.7, smile_lines=.45, lower_lip=.3, full=1.1, rest=dict(smile=2.1, open=11., wide=8., squint=.85, brow_in=4.0, brow_out=3.4)),
}


# ================================================================== face
@dataclass
class SquadFace(N.Face):
    full: float = 1.0               # fuller lips
    corner: float = 0.              # width of the angle of the jaw
    glow: str = GLOW                # painted light on forehead, cheekbone, bridge, chin: keeps dark skin readable
    shine: float = 1.0              # light on the lower lip
    lid_col: str = ""               # eyelid paint


class SquadHead(N.Head):
    """Face for uncovered ears and dark skin: own ears, fuller lips, painted light; carries the beard through the expressions."""

    def __init__(s, f):
        super().__init__(f)
        F, feat = s.F, s.F.features
        s.extra = []
        F.DEEP = {**F.DEEP, "bridge": .45 * F.DEEP["bridge"]}              # the warm tone is strong on dark skin
        if FACE_TWEAKS:
            F.features = lambda x, z: feat(x, z) + f.full * (1.1 * gauss(x, 14) * gauss(np.asarray(z, float) + 52.2, 3.6) + 1.7 * gauss(x, 12.5) * gauss(np.asarray(z, float) + 62, 4.2))
            F.ear = lambda rig: ear(s, rig)
            F.fit_eye()
        weld = F.weld_face

        def middle_only(p):
            """Joins the two halves on the middle line only: lips that touch must not change the number of vertices."""
            v = p["v"].copy()
            p["v"] = v + np.where(np.abs(v[:, :1]) > 1e-7, 1., 0.) * np.arange(1, len(v) + 1)[:, None] * A(0, 0, 1)
            _, first = np.unique(np.round(p["v"] / 1e-5).astype(np.int64), axis=0, return_index=True)
            q = weld(p)
            q["v"] = v[np.sort(first)]
            return q
        F.weld_face = middle_only

    def warp(s, p):
        p = np.array(np.atleast_2d(p), float)
        q = super().warp(p)
        if not FACE_TWEAKS:
            return q
        q[:, 0] *= 1 + s.f.corner * gauss(p[:, 2] + 62, 18)
        return q

    def paint(s, v, col):
        f = s.f
        col = super().paint(v, col)
        if not FACE_TWEAKS:
            return col
        x, z = np.abs(v[:, 0]), v[:, 2]

        def to(c, k):
            nonlocal col
            col = col + (rgb(c) - col) * np.clip(k, 0, 1)[:, None]
        to(f.warm, .22 * sstep(50, 84, x) + .25 * sstep(-70, -104, z))
        to(f.glow, .50 * np.exp(-(x / 34) ** 2 - ((z - 50) / 20) ** 2))
        to(f.glow, .55 * np.exp(-((x - 52) / 15) ** 2 - ((z + 15) / 8) ** 2))
        to(f.glow, .60 * np.exp(-(x / 4.6) ** 2) * sstep(-36, -26, z) * sstep(18, 2, z))
        to(f.glow, .40 * np.exp(-(x / 13) ** 2 - ((z + 89) / 7) ** 2))
        to(f.lid_col or f.glow, .55 * np.exp(-((x - f.eye_x) / 25) ** 2 - ((z - 15) / 5.5) ** 2))
        to(f.glow, .35 * np.exp(-((x - f.eye_x) / 20) ** 2 - ((z + 15) / 3.5) ** 2))
        return col

    def mouth(s, rig, Pl, Pr):
        out = super().mouth(rig, Pl, Pr)
        if not FACE_TWEAKS:
            return out
        f, d = s.f, -Pl["open"] * .78
        out.append(s.ink(rig, [(-5.5, -61.4 + d), (0, -62.1 + d), (5.5, -61.4 + d)], .15 + .75 * f.shine, mix(f.lip, "#ffd9c0", .42), .55, False, bone="Jaw"))
        return out

    def pull(s, p, Pl, Pr):
        """Beard pieces follow the lips of an expression."""
        F = s.F
        R = [[], []]
        for P, P0, m in ((Pl, s.rest, 1), (Pr, s.rest_r, -1)):
            for k, q in enumerate((P0, P)):
                r = F.mouth_ring(q, 0)
                R[k].append(F.world(F.skin(r[:, 0], r[:, 1])) * A(m, 1, 1))
        a, b = np.concatenate(R[0]), np.concatenate(R[1])
        q = {k: (x.copy() if isinstance(x, np.ndarray) else x) for k, x in p.items()}
        if np.abs(b - a).max() > 1e-7:
            r = np.linalg.norm(q["v"][:, None] - a[None], axis=2)
            w = np.exp(-(r - r.min(1, keepdims=True)) / .003)
            q["v"] = q["v"] + (w @ (b - a)) / w.sum(1, keepdims=True) * np.exp(-r.min(1) / .012)[:, None]
        return q

    def build(s, rig, Pl, Pr):
        out = super().build(rig, Pl, Pr) + [s.pull(p, Pl, Pr) for p in s.extra]
        for p in out:
            p["mat"] = "toon_skin_deep" if p["mat"] == "toon_skin" else p["mat"]
        return out


def ear(h, rig):
    """Ear with rolled helix, inner fold, bowl and lobe (both stand free below short hair)."""
    f, K_ = h.f, .94
    o = [(-8, 6), (-6, 15), (0, 23), (8, 26), (15, 22), (19, 13), (19, 2), (15, -8), (10, -16), (6, -24), (0, -29), (-6, -27), (-8, -20), (-9, -11), (-9, -3)]
    o = resample(spline(o + o[:1], 4), 21)[:-1] * K_
    c, n = A(3, -1), len(o)
    fr = sstep(-10, 2, o[:, 0])                              # towards the cheek the rim sinks into the head
    lobe = sstep(-12, -24, o[:, 1])
    rows, cs = [], []
    for k, d, t in ((.74, -7, .6), (.97, 0., .45), (1.03, 3.6, .1), (.99, 6.2, -.3), (.86, 5.4, .1), (.74, 1.8, .8), (.58, 3.6, .1), (.44, 2.4, .5), (.34, -2.5, 1.), (.05, -4., 1.)):
        q = c + (o - c) * k
        dd = d * lerp(.45, 1, fr) * np.where(k < .9, lerp(1, .55, lobe), 1)
        back = q[:, 0]
        rows.append(np.stack([79.5 + (back + 9) * .44 + dd, -8 - back + .25 * dd - .10 * q[:, 1], q[:, 1] + 1], 1))
        cs.append(np.tile(mix(f.skin, f.glow, -t) if t < 0 else mix(f.skin, mix(f.warm, DEEP_SKIN, .7), t * .8), (n, 1)))
    v = np.concatenate(rows)
    fc = grid_faces(n, len(rows), True) + [tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return N.orient(piece(h.F.world(v), fc, "toon_skin", np.concatenate(cs), rig.one("Head"), ink=.6, smooth=70))


# ================================================================== figure
class Member(N.Figure):
    def __init__(s, name, build, face, chains, sg):
        super().__init__(name, build, face, chains)
        s.sg = sg                                            # shoulder of the cape: +1 her left, -1 his right
        for n, m, hand in (("l", 1, "LeftHand"), ("r", -1, "RightHand")):
            c, t, d, b = N.grip(m)
            s.base["socket_hand_" + n] = (tuple(c), tuple(c + t * .06), hand, tuple(d))
        s.keep = ("socket_hand_l", "socket_hand_r")
        s.rig = K.Rig(s.base)
        s.kit = K.Kit(s.rig)
        # the cape and the pistol move on their own: they cast no painted shade on the jacket
        s.kit.bake_ao = lambda rays: K.Kit.bake_ao(s.kit, rays=rays, skip=("npc_cape", "npc_pistol"))

    def own(s, p):
        """Piece built for her left side, turned to the side of this figure's cape."""
        return p if s.sg > 0 else mirror(p, s.rig)


N.Head = SquadHead


# ================================================================== hair
def on_skull(F, beta, theta, lift=0.):
    """Point on the bare skull: beta degrees sideways, theta from the front (0) over the crown (90) to the back (180)."""
    b, t = np.radians(np.broadcast_arrays(np.asarray(beta, float), np.asarray(theta, float)))
    d = np.stack([np.sin(b), np.cos(b) * np.cos(t), np.cos(b) * np.sin(t)], -1)
    o, lo, hi = A(0, -12, 28), np.zeros(b.shape), np.full(b.shape, 190.)
    G = F.Form
    for _ in range(26):
        r = (lo + hi) / 2
        p = o + d * r[..., None]
        z = np.clip(p[..., 2], -104, 145.9)
        w, f0, c, n, bk = G.W(z), G.F(z), G.C(z), G.N(z), G.B(z)
        fr = p[..., 1] >= c
        e = np.where(fr, n, 2.15)
        k = np.where(fr, (p[..., 1] - c) / np.maximum(f0 - c, 1), (c - p[..., 1]) / np.maximum(c - bk, 1))
        ins = ((np.abs(p[..., 0]) / np.maximum(w, .1)) ** e + np.clip(k, 0, 9) ** e < 1) & (p[..., 2] < 145.9) & (p[..., 2] > -104)
        lo, hi = np.where(ins, r, lo), np.where(ins, hi, r)
    return o + d * (lo + lift)[..., None], d


def scalp(c, edge, lift, inner, border, fade=16., cols=25, rows=10):
    """Cropped ground on the skull; the colour runs out into the skin over `fade` millimetres at the hairline."""
    F, az = c.F, np.linspace(0, 180, cols)
    e = curve(edge)(az)
    R, k = [], []
    for t in np.r_[np.linspace(0, .9, rows - 2), .96, 1.]:
        z = lerp(145.5, e, t ** 1.2)
        x, f = F.Form.section(z)
        deg = np.degrees(F.Form.PHI)
        p = np.stack([np.array([np.interp(a, deg, q) for a, q in zip(az, x)]), np.array([np.interp(a, deg, q) for a, q in zip(az, f)]), z], 1)
        R.append(p + c.normal(p) * (lift * min(1, (1 - t) * 9 + .25)))
        k.append(np.clip((z - e) / (fade(az) if callable(fade) else fade), 0, 1))
    v, k = np.concatenate(R), np.concatenate(k)
    v[:cols] = A(0, -10, 146 + lift)
    v[np.tile(np.arange(cols) % (cols - 1) == 0, rows), 0] = 0
    nr = c.normal(v)
    p = piece(F.world(v), [q[::-1] for q in grid_faces(cols, rows)], "toon_hair", mix(border, inner, sstep(0, 1, k)), c.fig.rig.one("Head"), ink=0, uv=(0, 0),
              nrm=c.H.to_world_dir(nr), nk=1, ao=.9)
    c.put(both(p, c.fig.rig, seam=True))


def row_plait(c, P, Nn, w, h, tone=0., m=34, thin=(.10, .62)):
    """Cornrow: a low ridge whose two halves swell in turn. Open below, it lies on the scalp."""
    P = resample(P, m)
    Nn = unit(np.stack([np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(Nn)), Nn[:, k]) for k in range(3)], 1))
    T, S, Nr = frames(P, Nn)
    t, e = np.linspace(0, 1, m), np.arange(m) % 2 * 2 - 1.
    k = lerp(thin[0], 1, sstep(0, .17, t) ** .8) * lerp(1, thin[1], sstep(.72, 1, t))
    sec = [(-1. - .10 * e, 0 * e - .15), (-.60 - .06 * e, .78 - .09 * e), (.20 * e, .56 + 0 * e), (.60 - .06 * e, .78 + .09 * e), (1. - .10 * e, 0 * e - .15)]
    v = np.stack([P + S * (w / 2 * a * k)[:, None] + Nr * (h * b * k)[:, None] for a, b in sec], 1).reshape(-1, 3)
    lit = np.stack([0 * e, .55 - .40 * e, 0 * e + .05, .55 + .40 * e, 0 * e], 1).ravel()
    col = mix(mix(c.pal[0], c.pal[1], .5), mix(c.pal[2], c.pal[3], .35 + tone), np.clip(lit, 0, 1))
    c.L.count += 1
    uv = np.stack([c.L.count + np.tile([.06, .27, .5, .73, .94], m), c.H.ring_v(v)], 1)
    p = piece(c.F.world(v), grid_faces(5, m), "toon_hair", col, c.fig.rig.one("Head"), ink=.35, uv=uv, nrm=c.H.to_world_dir(unit(np.repeat(Nr, 5, 0))), nk=.35)
    if (face_normals(p["v"], p["f"]) * np.repeat(c.H.to_world_dir(Nr), 4, 0)[:len(p["f"])]).sum() < 0:
        K.flip(p)
    return c.put(p)


def plait(c, pts, r0, r1, m=18, sides=6, tone=0., chain=None, face=None, swell=.24):
    """Free plait or twist: tube that swells left and right in turn and ends in a point."""
    P = resample(spline(np.array(pts, float), 8), m)
    Nn = np.broadcast_to(A(*face), P.shape) if face is not None else c.normal(P)
    T, S, Nr = frames(P, Nn)
    t, e = np.linspace(0, 1, m), np.arange(m) % 2 * 2 - 1.
    r = lerp(r0, r1, t) * lerp(.8, 1, sstep(0, .1, t)) * np.sqrt(np.clip((1 - t) / .08, 0, 1))
    a = 2 * np.pi * (np.arange(sides) + .5) / sides
    g = 1 + swell * e[:, None] * np.cos(a)[None]
    v = (P[:, None] + S[:, None] * (np.cos(a)[None] * r[:, None] * g)[..., None] + Nr[:, None] * (np.sin(a)[None] * r[:, None] * .92)[..., None]).reshape(-1, 3)
    lit = np.clip(.40 + .45 * e[:, None] * np.cos(a)[None] + .35 * np.sin(a)[None], 0, 1).ravel()
    c.L.count += 1
    uv = np.stack([c.L.count + np.tile(.5 + .42 * np.cos(a), m), 0 * lit], 1)
    p = N.orient(piece(c.F.world(v), grid_faces(sides, m, True) + [tuple(range(sides))[::-1]], "toon_hair", mix(mix(c.pal[0], c.pal[1], .5), mix(c.pal[2], c.pal[3], .30 + tone), lit),
                       c.fig.rig.one("Head"), ink=.6, uv=uv))
    if chain:
        c.hang(p, pts, chain)
    return c.put(p)


TAIL = [(0, -106, 20), (0, -126, 14), (0, -138, -22), (0, -137, -72), (0, -130, -128), (0, -124, -172)]


def hair_sanaa(f):
    c = Coif(f, HAIR, "toon_hair_warm", vol=.92)
    F = c.F
    scalp(c, [(0, 71), (26, 69), (46, 60), (60, 42), (70, 26), (79, 8), (86, -10), (97, -22), (112, -38), (140, -58), (180, -64)], 1.2, "#3a2420", "#6b3f31", 13)
    line = curve([(0, 24.5), (22, 24), (40, 25), (54, 30), (66, 46), (78, 74)])              # hairline: where a row begins, by its distance from the middle
    for i in range(8):
        b0 = i * 10.6
        for m in ((1, -1) if i else (1,)):
            th = np.linspace(float(line(b0)) - 1.2 + 2.6 * (i % 2), 190 - 1.5 * i, 24)
            t = np.linspace(0, 1, 24)
            be = b0 * (1 - .84 * sstep(.60 - .012 * i, 1.0, t) ** 1.15)
            P, Nn = on_skull(F, be * m, th, 1.0 + 3.0 * sstep(.82, 1, t))
            row_plait(c, P, Nn, 15.5, 7.2, .16 * (i % 2), m=34 if i < 6 else 28)
    for b0, th0 in ((9, 229), (24, 228), (39, 224), (54, 216), (67, 202), (74, 186)):                                          # the nape is plaited upwards
        for m in (1, -1):
            t = np.linspace(0, 1, 14)
            P, Nn = on_skull(F, lerp(b0, 6, t ** 1.5) * m, lerp(th0, 190, t ** 1.1), 1. + 3 * sstep(.7, 1, t))
            row_plait(c, P, Nn, 14, 7.5, .16 * (b0 % 2), m=10 + b0 // 9)
    # gathered in a brass ring, the ends hang to the shoulder
    k = np.linspace(0, 2 * np.pi, 17)
    o, ax = A(0, -116, 17), unit(A(0, -1, -.35))
    u, w = A(1, 0, 0), np.cross(ax, A(1, 0, 0))
    for d, r, tr in ((-5, 16.5, 2.6), (0, 18, 3.8), (5, 16.5, 2.6)):
        c.rod(o + ax * d + np.cos(k)[:, None] * u * r + np.sin(k)[:, None] * w * r, tr, "toon_metal", BRASS, 7, closed=True, ink=.4)
    R = np.random.RandomState(4)
    for i, (x, y, L) in enumerate(((0, -5, 1.), (-9, -1, .93), (9, -1, .97), (-4, 6, .84), (5, 6, .88), (-15, 3, .74), (15, 3, .79))):
        q = np.array(TAIL) * 1.
        s_ = np.linspace(0, 1, len(q))
        q[:, 2] = q[0, 2] + (q[:, 2] - q[0, 2]) * L
        q[:, 0] += x * lerp(.75, 1.25 + .3 * R.rand(), s_)
        q[:, 1] += y * sstep(.1, .4, s_) + 4 * np.sin(s_ * 5 + i)
        plait(c, q, 6.6, 5.0, 20, 6, .08 * (i % 3), "hair_tail", face=(0, -1, .1))
        e = q[-1] * .75 + q[-2] * .25
        c.rod([e + A(0, 0, 5), e - A(0, 0, 5)], 6.6, "toon_metal", BRASS, 7, ink=.3, mesh="hair")
        c.hang(f.kit.meshes["npc_hair"][-1], q, "hair_tail")
    # earrings: square ring on a stud
    for m in (1, -1):
        e = A(84.5 * m, -10, -28)
        c.solid([(3.4, -2), (3.4, 1.5), (0, 2.6)], e, (m, .25, 0), "toon_metal", GOLD, 9, ink=.3)
        o = e + A(1.5 * m, .5, -13)
        d = [o + A(0, 7.6 * np.sin(a), 11.5 * np.cos(a)) * (.78 / max(abs(np.cos(a)) + abs(np.sin(a)), 1e-3) + .22) for a in np.linspace(0, 2 * np.pi, 13)]
        c.rod(d, 1.9, "toon_metal", GOLD, 6, closed=True, ink=.35)
    return c


def hair_dayo(f):
    c = Coif(f, HAIR, "toon_hair_warm", vol=.93)
    F = c.F
    # temples clipped short, twists on top
    scalp(c, [(0, 70), (26, 69), (46, 60), (58, 44), (66, 30), (72, 12), (78, -14), (86, -20), (97, -22), (112, -36), (140, -50), (180, -56)], 2.4, "#33231f", "#7a4a3a", lambda a: lerp(14, 52, sstep(56, 100, a)))
    R = np.random.RandomState(11)
    n, g = 150, np.pi * (3 - np.sqrt(5))
    for i in range(n):                                       # evenly spread roots on the upper skull
        u = 1 - (i + .5) / n * .93
        q = np.sqrt(1 - u * u)
        d = unit(A(q * np.cos(g * i), q * np.sin(g * i) - .16, u))
        beta, th = np.degrees(np.arcsin(d[0])), np.degrees(np.arctan2(d[2], d[1]))
        if abs(beta) > 62 or th > 196 or th < max(32, 24 + .3 * abs(beta)):
            continue
        P, Nn = on_skull(F, np.array([beta]), np.array([th]), 1.)
        p0, nn = P[0], unit(Nn[0] + A(0, 0, .15))
        az = abs(np.degrees(np.arctan2(p0[0], p0[1] + 12)))
        if p0[2] < 102 - 16 * sstep(30, 150, az):            # the strap of the goggles lies below
            continue
        side = unit(p0 * A(1, 1, 0) + A(0, 12, 0))
        fall = A(0, .55, .05) if p0[1] > 30 else side * .8 + A(0, 0, -.25)
        j = (R.rand(3) - .5) * .55
        L = (27 + 11 * R.rand()) * lerp(.85, 1, sstep(85, 115, p0[2]))
        q1 = p0 + unit(nn + j * .5) * L * .45
        q2 = q1 + unit(nn * .75 + fall * .8 + j) * L * .38
        q3 = q2 + unit(nn * .15 + fall * 1.2 + j * 1.4 - A(0, 0, .45)) * L * .32
        plait(c, [p0 - nn * 2, q1, q2, q3], 6.8, 5.4, 7, 5, .30 * R.rand() - .05, face=tuple(unit(fall + A(.01, 0, .3))), swell=.17)
    start = len(f.kit.meshes["npc_hair"])
    c.beard([(-104, 0), (-79, 0), (-76.5, 9), (-72, 20), (-65, 30), (-54, 42), (-40, 56), (-20, 70), (0, 76), (12, 78)], lift=3.0, col="#271b1e")
    beard = [(75, -4, (-5, -3, -25), 17), (73, -22, (-9, 0, -26), 19), (68, -40, (-13, 4, -25), 21), (60, -56, (-13, 7, -24), 22), (50, -68, (-11, 9, -25), 22), (38, -78, (-7, 9, -26), 21), (25, -84, (-6, 10, -25), 20), (12, -87, (-3, 11, -25), 18),
             (70, -12, (-5, 0, -25), 15), (63, -34, (-8, 4, -24), 16), (54, -52, (-9, 6, -22), 16), (43, -65, (-7, 7, -21), 16), (31, -74, (-6, 8, -20), 16), (17, -79, (-5, 9, -19), 15)]
    c.jaw_locks(beard, tone=.22)
    c.jaw_locks([(0, -88, (0, 12, -27), 18), (0, -75, (0, 7, -17), 12)], tone=.34)
    c.moustache([(1.5, -42.5, 2.6), (10, -43.5, 4.6), (20, -46.5, 5.4), (30.5, -49.5, 5), (41, -47.5, 4)], [6, 8.5, 8, 6, 1.5], ramp=[(0, HAIR[1]), (.5, HAIR[2]), (1, "#4a3430")], thick=3.6, segs=8)
    f.head.extra = f.kit.meshes["npc_hair"][start:]
    del f.kit.meshes["npc_hair"][start:]
    N.goggles(Coif(f, HAIR, "toon_hair_warm", vol=.865), 92, 10, "#3f8f96", r=21, apart=22)      # a tighter form: the strap lies on the skull
    k = np.linspace(0, 2 * np.pi, 13)                        # one gold ring in an ear
    c.rod(A(-85, -10, -33) + np.stack([1.5 * np.sin(k), 6 * np.cos(k), 6 * np.sin(k)], 1), 1.7, "toon_metal", GOLD, 6, closed=True, ink=.3)
    return c


# ================================================================== clothes
def seam(f, C, pts, col, half=.0012, n=14, sym=False, lift=.0010, mesh="wear", mat="toon_softleather"):
    """Sewn line on the cloth."""
    P, Nn = N.lay(C, pts, n, lift)
    v, q = strip(P, half, Nn)
    p = piece(v, q, mat, col, np.repeat(C.weights(P), 2, 0), ink=0, resp=.1)
    if (face_normals(v, q) * Nn[:-1]).sum() < 0:
        K.flip(p)
    f.add(mesh, both(p, f.rig) if sym else p)


def cord(f, C, pts, r, col, n=26, lift=.003, twist=.28, segs=6):
    """Laid cord: thickness swells in turn, light and dark strands."""
    P, Nn = N.lay(C, pts, n, lift)
    i = np.arange(n)
    v, q = tube(P, r * (1 + twist * (i % 2 - .5)), segs, Nn)
    f.add("gear", N.orient(piece(v, q, "toon_softleather", mix(col, "#6e4a14", .55 * (np.repeat(i, segs) % 2)), np.repeat(C.weights(P), segs, 0), ink=.5, resp=.3)))


def neck_line(sh, o, u, front=(1., 1.)):
    """Path along a collar of `sh`, (o, u) as in the collar profile. Returns points, outward normals, weights."""
    nc = sh.nc
    ids = [sh.idx(i, sh.nr - 1) for i in range(nc)]
    base, k = sh.v[ids], np.linspace(0, 1, nc)
    r = unit((base - A(0, .010, 0)) * A(1, 1, 0))
    fo, fu = (lerp(q, 1., sstep(0, .45, k))[:, None] for q in front)
    P = base + r * o * fo + A(0, 0, u) * fu
    w = sh.w[ids] * (1 - .35) + sh.fig.rig.one("Neck") * .35
    j = slice(-2, None, -1)
    return np.vstack([P, P[j] * A(-1, 1, 1)]), np.vstack([r, r[j] * A(-1, 1, 1)]), np.vstack([w, sh.fig.rig.swap(w[j])])


def piping(f, P, Nn, W, r, col, mat="toon_metal", mesh="wear", segs=5):
    v, q = tube(P, r, segs, Nn)
    f.add(mesh, N.orient(piece(v, q, mat, col, np.repeat(W, segs, 0), ink=.3, resp=1)))


def half_belt(f, C, z, w):
    """Strap with two buttons across the back of the waist."""
    f.add("wear", N.patch(f, C, [(-w, z + .014), (-w - .004, z), (-w, z - .014)], [(w, z + .014), (w + .004, z), (w, z - .014)], 5, 9, lift=.0015, thick=.0045, col=CREAM, back=True, trim=CREAM_DK, resp=.1))
    f.add("gear", N.buttons(f, C, [(w - .010, z)], .0078, GOLD, lift=.006, sym=True, back=True))


def mend(f, C, cx, cz, w, h, turn, col, back=True):
    """Patch sewn on with the yellow thread of the cape."""
    k = np.radians(turn)
    at = lambda a, b: (cx + a * w / 2 * np.cos(k) - b * h / 2 * np.sin(k), cz + a * w / 2 * np.sin(k) + b * h / 2 * np.cos(k))
    f.add("wear", N.patch(f, C, [at(-1, 1), at(-1.06, 0), at(-1, -1)], [at(1, 1), at(1.04, 0), at(1, -1)], 5, 5, lift=.0008, thick=.0028, col=col, back=back, resp=.2))
    y = 1 if back else -1
    for a0, b0, a1, b1 in ((-1, 1, 1, 1), (1, 1, 1, -1), (1, -1, -1, -1), (-1, -1, -1, 1)):
        for t in np.linspace(.08, .92, 6):
            a, b = lerp(a0, a1, t), lerp(b0, b1, t)
            pts = []
            for q, l in ((.82, .0042), (1., .0052), (1.17, .0012)):
                aa, bb = (a * q, b) if abs(a0 - a1) < .1 else (a, b * q)
                x, z = at(aa, bb)
                h_, n_ = C.hit(A(x, y, z), A(0, -y, 0))
                pts.append(h_ + n_ * l)
            v, q = tube(np.array(pts), .0015, 4, n_)
            f.add("gear", N.orient(piece(v, q, "toon_softleather", THREAD, C.weights(pts[1]), ink=.15, resp=.1)))


def spyglass(f, at, deg):
    """Brass spyglass in a leather sleeve, hung from two rings on the belt."""
    o, n, w = at(deg, .026)
    d = unit(n * A(1, 1, 0) * .40 + A(0, .08, -1))
    M = frame(o + A(0, 0, .026), d, n)
    for prof, mat, c in (([(0, -.004), (.0125, -.004), (.0150, 0), (.0150, .012), (.0122, .014), (.0122, .058), (.0155, .060), (.0155, .068), (.0148, .070), (.0148, .150), (.0195, .156), (.0200, .186), (.0228, .189), (.0228, .199), (.0195, .200), (.0170, .194), (0, .192)],
                          "toon_metal", [BRASS_DK, BRASS, GOLD, GOLD, BRASS_DK, BRASS, GOLD, GOLD, BRASS_DK, BRASS, BRASS, BRASS, GOLD, GOLD, GOLD, BRASS_DK, "#2a4a50"]),
                         ([(.0150, .074), (.0168, .076), (.0172, .142), (.0150, .144)], "toon_leather", LEATHER), ([(.0160, .020), (.0190, .022), (.0190, .034), (.0160, .036)], "toon_leather", LEATHER_DK),
                         ([(.0172, .096), (.0200, .098), (.0200, .110), (.0172, .112)], "toon_leather", LEATHER_DK)):
        v, q = lathe(prof, 14, M)
        cc = np.concatenate([np.tile(rgb(x), (1 if r < 1e-7 else 14, 1)) for x, (r, _) in zip(c, prof)]) if isinstance(c, list) else c
        f.add("gear", N.orient(piece(v, q, mat, cc, w, ink=.7, resp=1, smooth=40)))


def legs(f, loose, boot_col, straps=2):
    """Uniform trousers with a red stripe down the outside, riveted knee pads, buckled boots with brass toes."""
    ps = N.trousers(f, CHARCOAL, loose=loose, pads=True, resp=.62)
    ps[2]["col"][:] = rgb("#98303a")
    f.add("wear", ps)
    for z in (.566, .444):
        for a in (-47, 47):
            P, Nn = KB.leg_at(np.array([a * 1.]), np.array([z]), .0052)
            o = A(.0885, -.002, z)
            p0 = o + (P[0] - o) * lerp(1, loose, .7)
            f.add("gear", both(KG.stud(p0, Nn[0], .0046, BRASS, KB.leg_w(f.rig, p0[None])), f.rig))
    f.add("body", N.boots(f, boot_col, straps=straps, studs=True))


def bracer(f, side):
    """One half of the pair of brass bracers, strapped over the forearm, with a small compass let into it."""
    T = lambda prof, mat, c, **k: f.add("gear", N.arm_tube(f, prof, mat, c, side=side, **k))
    T([(.600, .044), (.598, .0595), (.604, .0650), (.622, .0660), (.630, .0632), (.700, .0608), (.800, .0565), (.868, .0525), (.876, .0552), (.892, .0555), (.899, .0520), (.898, .036)], "toon_metal",
      [BRASS_DK, BRASS, GOLD, GOLD, BRASS_DK, BRASS, BRASS, BRASS_DK, GOLD, GOLD, BRASS, BRASS_DK], segs=18, smooth=38)
    turn = (lambda q: q) if side > 0 else (lambda q: mirror(q, f.rig))
    for t, r in ((.655, .0640), (.838, .0565)):
        T([(t - .011, r - .001), (t - .009, r + .0035), (t + .009, r + .0035), (t + .011, r - .001)], "toon_leather", LEATHER_DK, segs=18, ink=.5)
        p, tn, fr, up = N.Arm().at(t)
        d = unit(fr * .75 + up * .6)
        for q in KB.buckle_at(f.rig, frame(p + d * (r + .0035), d, tn), .020, .017, GOLD, lambda v: N.arm_w(f.rig, v), bar=.0022, depth=.0030):
            f.add("gear", turn(q))
    p, tn, fr, up = N.Arm().at(.748)
    d = unit(up + fr * .30)
    n0 = len(f.kit.meshes["npc_gear"])
    dial(f, frame(p + d * .0605, d, tn), .0165, N.arm_w(f.rig, (p + d * .06)[None]), face="#f1e6cc", ticks=4, hands_=(35, 215))
    f.kit.meshes["npc_gear"][n0:] = [turn(q) for q in f.kit.meshes["npc_gear"][n0:]]


def epaulette(f, C, side):
    """Shoulder board: red cloth, gold border, button, crescent and short fringe."""
    ps = N.patch(f, C, [(.083, -.022), (.120, -.026), (.158, -.030)], [(.083, .022), (.120, .028), (.158, .034)], 7, 4, lift=.0015, thick=.0045, col=RED, top=True, trim=GOLD)
    h, n = C.hit(A(.094, .0, 2), A(0, 0, -1))
    ps.append(KG.stud(h + n * .006, n, .0078, GOLD, C.weights(h), segs=10))
    pts, nn = [], []
    for q in np.radians(np.linspace(-82, 82, 11)):
        h, n = C.hit(A(.151 + .030 * np.cos(q) ** .8, .002 + .036 * np.sin(q), 2), A(0, 0, -1))
        pts.append(h + n * .004)
        nn.append(n)
    P, Nn = np.array(pts), np.array(nn)
    v, q = tube(P, np.interp(np.linspace(0, 1, 11), [0, .5, 1], [.0032, .0075, .0032]), 7, Nn)
    ps.append(N.orient(piece(v, q, "toon_metal", GOLD, np.repeat(C.weights(P), 7, 0), ink=.6, resp=1)))
    for i, t in enumerate(np.linspace(.04, .96, 13)):
        p = np.array([np.interp(t, np.linspace(0, 1, 11), P[:, k]) for k in range(3)])
        o = unit((p - A(.145, .002, p[2])) * A(1, 1, 0))
        v, q = tube(np.array([p + o * .003, p + o * .0095 - A(0, 0, .012), p + o * .0105 - A(0, 0, .034)]), [.0030, .0036, .0042], 5, o)
        ps.append(N.orient(piece(v, q, "toon_softleather", mix(GOLD, "#8f6420", .45 * (i % 2)), C.weights(p), ink=.35, resp=.2)))
    f.add("gear", [p if side > 0 else mirror(p, f.rig) for p in ps])


def half_cape(f, over, z1=.60, lift=.30, wide=1.08):
    """Half of the torn cape: clasp in front, over the shoulder, behind the arm to the torn edge at the middle of the back.

    over: cloth of her left side on which its upper part lies.
    """
    rig, R = f.rig, np.random.RandomState(6)
    zs = np.concatenate([[1.476, 1.464, 1.450, 1.432, 1.408, 1.376, 1.335], np.linspace(1.28, z1, 11)])
    nu, nz = 27, len(zs)
    u = np.linspace(0, 1, nu)
    a0 = curve([(.5, 106), (1.0, 103), (1.14, 99), (1.24, 88), (1.31, 72), (1.36, 54), (1.40, 40), (1.44, 33), (1.48, 30)])
    jag = 3.2 * (R.rand(nz) - .5) * sstep(1.42, 1.25, zs) + 2.2 * np.sin(np.arange(nz) * 2.4) * sstep(1.35, 1.1, zs)
    hem = curve([(0, lift), (.10, lift * .62), (.28, lift * .22), (.5, .02), (.8, -.03), (1, -.015)])(u)
    rows, cr, aa, ridge = [], [], [], []
    for j, z in enumerate(zs):
        dn = float(sstep(1.36, z1, z))
        zz = z + hem * sstep(1.30, z1, z)
        a = lerp(float(a0(z)), 184 + jag[j], u ** lerp(.85, 1., dn))
        S = N.CAPE_SEC(zz)
        t = np.radians(a)
        sn, k = np.sin(t), np.cos(t)
        q = (np.abs(sn) ** 2.3 + np.abs(k) ** 2.3) ** (-1 / 2.3)
        # folds fall from the shoulder: few and deep, sharper in the valleys, each a little different
        ph = 2 * np.pi * (4.3 * u + .18 * np.sin(5 * u + 1)) + .5 * dn
        wv = .72 * np.cos(ph) + .28 * np.cos(2 * ph + .6)
        amp = (.040 * dn + .007 * float(sstep(1.40, 1.25, z))) * (1 + .35 * np.sin(7 * u + 2)) * sstep(0, .07, u) ** .5
        fl = 1 + .30 * dn
        w = amp * wv + .006
        cr.append(.42 * dn ** .7 * np.clip(-wv - .15, 0, 1))
        ridge.append(dn ** .6 * np.clip(wv, 0, 1))
        x, fo = (S[:, 0] * fl * wide + w) * sn * q, S[:, 3] + (np.where(k > 0, S[:, 1], S[:, 2]) * fl + w) * k * q
        drop = sstep(1.38, 1.48, zz) * (.050 * np.clip(k, 0, 1) ** .8) + .014 * sstep(.08, .18, np.abs(x)) * sstep(1.36, 1.45, zz)
        rows.append(KB.fw(x, fo, zz - drop))
        aa.append(a)
    v, aa, cr, ridge = (np.concatenate(q) for q in (rows, aa, cr, ridge))
    fc = grid_faces(nu, nz)
    lies = (v[:, 2] > 1.335) & (aa < 176)
    for _ in range(4):                                       # laid on shoulder and sleeve
        for i in np.nonzero(lies)[0]:
            h, m = over.near(v[i])
            e = (v[i] - h) @ m
            if e < .011:
                v[i] = h + m * .011
        v = K.relax(v, fc, ~lies | (np.arange(len(v)) % nu == nu - 1), 2, .35)
    if (face_normals(v, fc) * np.array([v[list(q)].mean(0) for q in fc]) * A(1, 1, 0)).sum() < 0:
        fc = [q[::-1] for q in fc]
    n = np.zeros_like(v)
    for q, x in zip(fc, face_normals(v, fc)):
        for i in q:
            n[i] += x
    n = unit(n)
    inn = v - n * .0055
    d = np.clip((1.40 - v[:, 2]) / (1.40 - z1), 0, 1)
    top = sstep(0, .14, d)[:, None]
    side = sstep(152, 112, aa)[:, None]
    sh = (sstep(.07, .16, np.abs(v[:, 0])) * sstep(1.24, 1.38, v[:, 2]))[:, None]
    W = (rig.one("UpperChest") * (1 - .6 * sh) + rig.one("LeftShoulder") * .6 * sh) * (1 - top) \
        + (rig.chain(["cape_1", "cape_2", "cape_3"], d * 3) * (1 - side) + rig.chain(["cape_side_1", "cape_side_2", "cape_side_3"], d * 3) * side) * top
    uv = N.hang_uv(np.radians(aa - 180) * .22, v[:, 2])
    out = [piece(v, fc, "toon_drape", mix(mix(GREEN, "#2f7a5e", .35), GREEN_DK, np.clip(.30 + 1.5 * cr - .9 * ridge, 0, 1)), W, ink=1, resp=.10 + .55 * sstep(1.36, 1.05, v[:, 2]), uv=uv, crease=cr),
           piece(inn, [q[::-1] for q in fc], "toon_drape", mix(RED, RED_DK, .45), W, ink=0, resp=.35, uv=uv, ao=.95)]
    front, low, torn = [j * nu for j in range(nz)], [(nz - 1) * nu + i for i in range(nu)], [j * nu + nu - 1 for j in range(nz)]
    mid = v[(nz // 2) * nu + nu // 2]
    for ids, c_ in ((front, GREEN_DK), (low, GREEN_DK), (torn, "#0c2a22"), (list(range(nu)), GREEN_DK)):
        r = piece(np.stack([v[ids], inn[ids]], 1).reshape(-1, 3), grid_faces(2, len(ids)), "toon_drape", c_, np.repeat(W[ids], 2, 0), ink=0, resp=.1)
        if sum(x @ (r["v"][list(q)].mean(0) - mid) for q, x in zip(r["f"], face_normals(r["v"], r["f"]))) < 0:
            K.flip(r)
        out.append(r)
    # gold braid: a broad band on the edge and a thin one further in, on front and hem only
    G, Gn, Gw = v.reshape(nz, nu, 3), n.reshape(nz, nu, 3), W.reshape(nz, nu, -1)
    path = [(j, 0) for j in range(2, nz)] + [(nz - 1, i) for i in range(1, nu)]
    for off, half, thick in ((.0075, .0070, .0022), (.0235, .0017, .0012)):
        P, Nn, Wt = [], [], []
        for j, i in path:
            du = unit(G[j, min(i + 1, nu - 1)] - G[j, max(i - 1, 0)])
            dv = unit(G[max(j - 1, 0), i] - G[min(j + 1, nz - 1), i])
            P.append(G[j, i] + (du * off if i == 0 else 0) + (dv * off if j == nz - 1 else 0) + Gn[j, i] * .0009)
            Nn.append(Gn[j, i])
            Wt.append(Gw[j, i])
        vv, ff = strip(np.array(P), half, np.array(Nn), 0, thick)
        out.append(N.orient(piece(vv, ff, "toon_metal", GOLD, np.repeat(np.array(Wt), 4, 0), ink=.25, resp=1, smooth=40)))
    # the torn edge, whipped with coarse yellow thread
    for j in range(5, nz - 1):
        for t in (.0, .33, .66):
            at = lambda k: lerp(lerp(G[j, nu - 1], G[j, nu - 2], k), lerp(G[j + 1, nu - 1], G[j + 1, nu - 2], k), t)
            nn, ww = unit(lerp(Gn[j, nu - 1], Gn[j + 1, nu - 1], t)), lerp(Gw[j, nu - 1], Gw[j + 1, nu - 1], t)
            a_, b_ = at(.02), at(.62 + .15 * np.sin(j * 3 + t * 9)) - A(0, 0, .010)
            vv, ff = tube(np.array([a_ + nn * .0004, (a_ + b_) / 2 + nn * .0028, b_ + nn * .0004]), [.0012, .0021, .0012], 4, nn)
            out.append(N.orient(piece(vv, ff, "toon_softleather", THREAD, ww[None], ink=.2, resp=.1)))
    # rolled neck edge from the clasp to the back
    ids = [nu + i for i in range(nu)]
    vv, ff = tube(v[ids] + n[ids] * .003, np.interp(u, [0, .1, .9, 1], [.006, .0085, .0085, .006]), 7, n[ids])
    out.append(N.orient(piece(vv, ff, "toon_drape", GREEN_DK, np.repeat(W[ids], 7, 0), ink=.7, resp=.2)))
    f.add("cape", [f.own(p) for p in out])


CAPE_BACK = [(.100, .130, 1.40), (.115, .160, 1.12), (.125, .185, .84), (.130, .205, .58)]
CAPE_SIDE = [(.205, .045, 1.38), (.245, .060, 1.12), (.262, .075, .88), (.275, .085, .66)]


def cape_chains(sg):
    m = A(sg, 1, 1)
    return {"cape": (np.array(CAPE_BACK) * m, "UpperChest", "cape"), "cape_side": (np.array(CAPE_SIDE) * m, "UpperChest", "cape")}


def clasp(f, C):
    """Brooch that holds the half cape: gold ring, red enamel, eight rays."""
    h, n = C.hit(A(.098 * f.sg, -1, 1.382), A(0, 1, 0))
    n = unit(n + A(0, 0, .25))
    W = C.weights(h)
    M = frame(h + n * .016, n)
    for prof, c, seg, ink in (([(.026, -.008), (.0300, -.002), (.0305, .003), (.0275, .0065), (.0240, .0065), (.0225, .0035)], GOLD, 24, .7), ([(.0228, .0035), (.012, .0060), (0, .0068)], "#8d1f26", 20, 0)):
        v, q = lathe(prof, seg, M)
        f.add("gear", piece(v, q, "toon_metal", c, W, ink=ink, resp=1, smooth=40))
    for i in range(8):
        k = i * np.pi / 4
        v, q = prism([(-.0022, .004), (.0022, .004), (0, .0195 if i % 2 == 0 else .0135)], .0030, M @ frame((0, 0, .0052), (0, 0, 1), (np.sin(k), np.cos(k), 0)), .0008)
        f.add("gear", piece(v, q, "toon_metal", GOLD, W, ink=0, resp=1, smooth=20))
    f.add("gear", KG.stud(place([(0, 0, .0066)], M)[0], n, .0062, GOLD, W, segs=10))


def belt_set(f, C, z, tilt=0., size=1.6):
    b, at = N.belt(f, C, z, .042, LEATHER_DK, tilt=tilt, a_b=0, size=size, lift=.0035, buckle=GOLD)
    f.add("gear", b)
    for a in (17, -17, 38, -38):                             # loops and eyelets
        o, n, w = at(a)
        v, q = box((.011 if abs(a) < 30 else .016, .047, .0055), frame(o, n), .0012)
        f.add("gear", piece(v, q, "toon_leather", LEATHER, w, ink=.5, resp=.8, smooth=30))
    for a in (-8, -11.5, 9, 12.5):
        o, n, w = at(a, -.0004)
        v, q = lathe([(.0032, 0), (.0032, .0010), (.0018, .0012), (0, .0004)], 7, frame(o, n))
        f.add("gear", piece(v, q, "toon_metal", GOLD, w, ink=0, resp=1))
    return at


# ================================================================== Sanaa
def sanaa():
    f = Member("squad_a", Build(height=1.84, head=.945, legs=1.075, shoulder=1.0, chest=(.95, .96), waist=(.84, .90), hip=(.94, .96), arm=.90, fore=.92, arm_len=1.03, leg=.92, calf=.93, hand=.98, neck=.90,
                                neck_len=1.18, pinch=.95, bust=.55),
               SquadFace(**FACE_NUMBERS["sanaa"]),
               {**cape_chains(1), "hair_tail": (N.private("kite_face").world(resample(spline(np.array(TAIL, float), 8), 4)), "Head", "Head")}, 1)
    legs(f, 1.02, "#7d4b2e")
    f.add("body", N.hands(f, "fingerless", "#5a3826"))
    sh = Shell(f, .16, .009, 1.016, crease=.9)
    arm = sh.sleeve("coat", CREAM, resp=.85)
    f.add("wear", sh.body(col=CREAM, resp=.55), [N.half(q, 1) for q in arm])
    f.add("wear", [N.half(q, -1) for q in sh.sleeve("coat", CREAM, end=.66, resp=.85)])      # her right sleeve ends inside the bracer
    C, dk = sh.cloth, CREAM_DK
    # seams: shoulder pieces, waist darts, side and back panels, yoke
    for pts in ([(.108, -.12, 1.375), (.112, -.13, 1.30), (.104, -.14, 1.20), (.092, -.13, 1.10), (.096, -.13, 1.0)], [(.150, .0, 1.27), (.140, .0, 1.15), (.138, .0, 1.0)],
                [(.075, .13, 1.345), (.080, .13, 1.24), (.060, .13, 1.12), (.066, .13, 1.0)], [(.0, .14, 1.365), (.05, .14, 1.352), (.10, .12, 1.352), (.135, .08, 1.362)]):
        seam(f, C, pts, dk, sym=True, n=18)
    seam(f, C, [(0, .14, 1.36), (0, .14, 1.25), (0, .13, 1.12), (0, .14, 1.0)], dk, n=16)
    # red front with gold piping, two rows of buttons and the corded buttonholes between them
    L = [(-.052, 1.404), (-.086, 1.335), (-.082, 1.25), (-.060, 1.15), (-.052, 1.06)]
    f.add("wear", N.patch(f, C, L, [(-x, z) for x, z in L], 13, 9, thick=.0042, lift=.0012, col=RED, trim=GOLD, resp=.35))
    spots = [(.058, 1.372), (.072, 1.318), (.066, 1.258), (.054, 1.198), (.043, 1.138), (.039, 1.084)]
    for x, z in spots:
        f.add("gear", N.strap(f, C, [(-x, -.15, z), (0, -.16, z - .007), (x, -.15, z)], .0036, RED_DK, n=10, thick=.0014, lift=.0052, mat="toon_softleather", resp=.1))
    f.add("gear", N.buttons(f, C, spots, .0082, GOLD, lift=.0052, sym=True))
    f.add("wear", sh.collar([(o, u * 1.35) for o, u in STAND], col=RED, resp=.25, front=(1., .92)))
    piping(f, *neck_line(sh, .0012, .037 * 1.35, (1., .92)), .0021, GOLD)
    piping(f, *neck_line(sh, .0040, .0015, (1., .92)), .0019, GOLD)
    # coat tails
    sk = N.skirt(f, 1.03, .73, 9, 177, .070, .019, start=.010, col=CREAM, lining=RED, mat="toon_drape", cols=18, rows=7, hem=[(9, .10), (40, .035), (110, 0), (177, -.02)], wave=.009, nw=3.2, resp=.55, trim=RED)
    for q in sk:                                             # the tails follow the thighs by themselves, so Kite's animations fit
        for sd, leg in (("l", "LeftUpperLeg"), ("r", "RightUpperLeg")):
            for w_, k in (("front", .65), ("back", .30)):
                for i in (1, 2):
                    b = f.rig.idx[f"skirt_{w_}_{sd}_{i}"]
                    q["w"][:, f.rig.idx[leg]] += q["w"][:, b] * k
                    q["w"][:, b] *= 1 - k
    f.add("wear", sk)
    S_ = Cloth([sk[0]])
    for a in (72, 128):
        q = np.radians(a)
        seam(f, S_, [(r * np.sin(q), -r * np.cos(q), z) for r, z in ((.165, 1.0), (.195, .90), (.225, .775))], dk, sym=True, n=12)
    half_belt(f, C, 1.098, .046)
    for m in (1, -1):                                        # pocket flaps with a button
        f.add("wear", N.patch(f, S_, [(m * .082, .965), (m * .080, .930), (m * .088, .918)], [(m * .142, .955), (m * .146, .922), (m * .140, .908)], 4, 5, lift=.0015, thick=.0045, col=CREAM, resp=.15, trim=dk))
        f.add("gear", N.buttons(f, S_, [(m * .114, .925)], .0068, GOLD, lift=.006))
    at = belt_set(f, C, 1.045, .010)
    spyglass(f, at, -106)
    f.add("gear", N.hang(f, at, -74, (.058, .072, .032), LEATHER), N.hang(f, at, 150, (.064, .060, .030), LEATHER))
    # cuffs, bracer, epaulette, cords
    f.add("wear", N.cuff(f, "deep", RED, GOLD, side=1))
    f.add("wear", N.cuff(f, "band", RED, side=-1))
    bracer(f, -1)
    epaulette(f, C, -1)
    for dz, x1 in ((0., -.066), (.030, -.060)):
        cord(f, C, [(-.128, -.07, 1.415), (-.136, -.12, 1.345 - dz), (-.118, -.14, 1.285 - dz * 1.1), (-.088, -.15, 1.285 - dz * .6), (x1, -.15, 1.318)], .0034, GOLD)
    cord(f, C, [(.090, -.12, 1.380), (.045, -.15, 1.352), (0, -.16, 1.343), (-.045, -.15, 1.352), (-.088, -.12, 1.385), (-.112, -.06, 1.425)], .0036, GOLD, n=34, lift=.0075)
    clasp(f, C)
    half_cape(f, Cloth([sh.cloth_piece, arm[0]]), .60)
    hair_sanaa(f)
    return f


def poses_sanaa():
    def stand(p):
        p.shift = A(.022, -.006, 0)
        p.turn(Hips=(0, 8, 3), Spine=(-1, 2, -2), Chest=(-1, 2, -1.5), UpperChest=(-1, 2, 0), Neck=(1, -6, 0), Head=(-1, -8, 2))
        p.legs((.085, -.01, 10), (-.125, .055, 24))
        side_hand(p, "Right", ("Hips", (.190, .03, 1.03)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
        relaxed_arm(p, "Left", .27)

    def talk(p):
        p.shift = A(-.02, -.006, 0)
        p.turn(Hips=(0, -5, -3), Spine=(0, 2, 2), Chest=(1, 4, 1), UpperChest=(1, 3, 0), Neck=(1, 3, 0), Head=(2, 6, -4))
        p.legs((.14, .05, 24), (-.075, -.01, 8))
        p.arm("Right", p.spot("Chest", (-.25, .30, 1.20)), A(-.7, -1, -.2), A(-.35, .25, .9), A(-.9, .1, -.35), (10, 14, 8, 2))
        side_hand(p, "Left", ("Hips", (.10, .155, 1.05)), (1, -.1, -.3), (-.75, -.6, .15), (-.4, .6, .5), "relax")

    def action(p):
        p.shift = A(.0, -.11, .05)
        p.turn(Hips=(6, 24, 0), Spine=(3, -4, 0), Chest=(3, -8, 2), UpperChest=(1, -10, 2), Neck=(-4, -4, 0), Head=(-5, -6, -3))
        p.legs((.17, .33, 6), (-.16, -.36, 40), lift=(0, 24))
        p.arm("Right", p.spot("UpperChest", (-.24, .62, 1.50)), A(-.5, -1, -.2), A(-.06, .10, 1), A(.25, 1, 0), "point")
        p.arm("Left", p.spot("Hips", (.36, -.06, 1.02)), A(.6, .2, -1), A(.35, -.9, .1), A(.2, .1, 1), "fist")
        p.turn(cape_1=(16, 0, -2), cape_2=(20, 0, 2), cape_3=(14, 0, 4), cape_side_1=(14, 0, 8), cape_side_2=(20, 0, 8), cape_side_3=(16, 0, 6), hair_tail_1=(18, 0, 6), hair_tail_2=(16, 0, 8), hair_tail_3=(10, 0, 6))
    return dict(stand=stand, talk=talk, action=action)


# ================================================================== Dayo
def dayo():
    f = Member("squad_b", Build(height=1.68, head=1.05, legs=.90, trunk=1.05, shoulder=1.19, chest=(1.22, 1.15), waist=(1.30, 1.22), hip=(1.20, 1.13), arm=1.22, fore=1.24, leg=1.17, calf=1.13, hand=1.10, foot=1.06, neck=1.25,
                                neck_len=.78, pinch=.0, belly=.78),
               SquadFace(**FACE_NUMBERS["dayo"]),
               cape_chains(-1), -1)
    legs(f, 1.05, "#6b3f24")
    f.add("wear", N.round_leg(f, [(.056, .390), (.0655, .384), (.0700, .372), (.0705, .358), (.0655, .346), (.0560, .338)], "toon_softleather", [CREAM_DK, CREAM, CREAM, CREAM, CREAM, CREAM_DK], segs=16, wave=.0022, resp=.2))      # thick socks over the boots
    f.add("body", N.forearm(f, k=1.04), N.hands(f, "fingerless", "#6a4028"))
    # the red front of the uniform, here as the waistcoat below the open jacket
    f.add("body", N.chest(f))
    sh = Shell(f, .10, .006, .99, [(.99, 0), (1.35, 0), (1.42, .026), (1.48, .052)], crease=.7)
    vest = sh.body(col=RED, lining=RED_DK, resp=.35)
    for i, q in enumerate(vest):                             # nothing of it is ever seen below the back of the jacket
        az, z = np.abs(np.degrees(np.arctan2(q["v"][:, 0], -q["v"][:, 1]))), q["v"][:, 2]
        hid = (az > 82) & (z > 1.06) & (z < 1.42) if i == 0 else z < 1.33
        q["f"] = [c for c in q["f"] if not hid[list(c)].all()]
    f.add("wear", vest)
    f.add("wear", sh.collar([(o, u * .9) for o, u in STAND], col=RED, resp=.2))
    piping(f, *neck_line(sh, .0012, .037 * .9), .0021, GOLD)
    C = sh.cloth
    spots = [(.046, 1.350), (.056, 1.292), (.062, 1.232), (.064, 1.170), (.062, 1.108)]
    for x, z in spots:
        f.add("gear", N.strap(f, C, [(-x, -.15, z), (0, -.16, z - .006), (x, -.15, z)], .0036, RED_DK, n=10, thick=.0014, lift=.0012, mat="toon_softleather", resp=.1))
    f.add("gear", N.buttons(f, C, spots, .0080, GOLD, lift=.0015, sym=True))
    at = belt_set(f, C, 1.030, -.008, 1.75)
    # jacket: open, sleeves rolled above the elbow so that the red lining shows
    E = [(1.005, .142), (1.10, .136), (1.22, .120), (1.34, .096), (1.42, .074), (1.48, .062)]
    co = Shell(f, .55, .022, 1.005, E, crease=1.1)
    arm = co.sleeve("coat", CREAM, end=.47, scale=1.05)
    f.add("wear", co.body(col=CREAM, lining=RED_DK, resp=.7), arm)
    J, dk = co.cloth, CREAM_DK
    f.add("wear", N.arm_tube(f, [(.425, .052), (.425, .0655), (.440, .0685), (.462, .0680), (.468, .0650), (.472, .0690), (.492, .0715), (.514, .0700), (.526, .0655), (.520, .0560), (.49, .047)], "toon_softleather",
                             [dk, CREAM, CREAM, CREAM, RED_DK, RED, RED, RED, RED_DK, RED_DK, RED_DK], 18, 0, .5, smooth=50))
    ex = curve(E)
    zz = np.linspace(1.04, 1.43, 8)
    f.add("wear", N.patch(f, J, [(float(ex(z)) + .003, z) for z in zz], [(float(ex(z)) + .003 + w, z) for z, w in zip(zz, (.016, .024, .032, .040, .046, .048, .044, .030))], 12, 5, lift=.0015, thick=.0050, col=RED, trim=GOLD, sym=True, resp=.3))
    f.add("gear", N.buttons(f, J, [(float(ex(z)) + w, z) for z, w in ((1.36, .030), (1.29, .029), (1.22, .025), (1.15, .020), (1.085, .016))], .0078, GOLD, lift=.0062, sym=True))
    f.add("wear", co.collar([(o * 1.1, u * 1.1) for o, u in N.TURNED], col=RED, inside=RED, turn=3, resp=.25))
    for pts in ([(.172, .0, 1.27), (.170, .0, 1.15), (.168, .0, 1.02)], [(.088, .13, 1.345), (.094, .13, 1.24), (.088, .13, 1.12), (.090, .13, 1.02)], [(.0, .14, 1.365), (.05, .14, 1.352), (.10, .12, 1.352), (.15, .08, 1.362)]):
        seam(f, J, pts, dk, sym=True, n=18)
    seam(f, J, [(0, .14, 1.36), (0, .14, 1.25), (0, .14, 1.12), (0, .14, 1.02)], dk, n=16)
    f.add("wear", N.skirt(f, 1.020, .885, 50, 177, .030, .026, col=CREAM, lining=RED_DK, mat="toon_drape", cols=14, rows=5, hem=[(50, .03), (90, 0), (177, -.01)], wave=.006, nw=3.2, resp=.4, soft=False, trim=RED))
    a0 = float(np.degrees(np.arctan2(co.v[0][0], -co.v[0][1]))) + 2.5
    a = np.radians(np.linspace(a0, 360 - a0, 17))                # waistband over the join of jacket and tail
    f.add("wear", N.strap(f, J, np.stack([.24 * np.sin(a), -.24 * np.cos(a), 0 * a + 1.022], 1), .026, CREAM, n=24, thick=.0048, lift=.001, mat="toon_softleather", resp=.15))
    half_belt(f, J, 1.105, .058)
    mend(f, J, .098, 1.215, .056, .062, 11, "#cfae78")
    # signal cartridges in loops on the belt, pouches
    for i, a in enumerate((26, 31.5, 37, 42.5, 48, 53.5)):
        o, n, w = at(a, .0095)
        c_ = ("#b3262c", "#2f8a5c", "#efe3c6")[i % 3]
        v, q = lathe([(0, 0), (.0098, 0), (.0098, .004), (.0086, .005), (.0086, .046), (.0080, .050), (.0076, .058), (0, .059)], 9, frame(o - A(0, 0, .030), A(0, 0, 1)))
        cc = np.array([rgb(BRASS_DK)] + [rgb(GOLD)] * 9 * 4 + [rgb(c_)] * 9 * 2 + [rgb(c_)])
        f.add("gear", piece(v, q, "toon_metal", cc, w, ink=.5, resp=1, smooth=40))
    P = np.array([at(k, .0195 if i % 2 else .0125)[0] for i, k in enumerate(np.linspace(22.5, 57, 15))])
    v, q = strip(P, .0085, unit(P * A(1, 1, 0)), 0, .0022)
    f.add("gear", N.orient(piece(v, q, "toon_leather", LEATHER, at(39.75)[2], ink=.5, resp=.8, smooth=40)))
    f.add("gear", N.hang(f, at, -74, (.064, .076, .034), LEATHER), N.hang(f, at, 150, (.064, .060, .030), LEATHER))
    bracer(f, 1)
    epaulette(f, J, 1)
    clasp(f, J)
    cord(f, J, [(-.100, -.12, 1.380), (-.118, -.08, 1.405), (-.108, .0, 1.45)], .0036, GOLD, n=12, lift=.006)
    half_cape(f, Cloth([co.cloth_piece, arm[0]]), .66, .26, 1.10)
    hair_dayo(f)
    pistol(f)
    return f


def pistol(f):
    """Flared brass signal pistol on socket_hand_l, its own mesh: z along the grip to the thumb, x out of the knuckles."""
    t = Prop(f, 1, mesh="pistol", bone="socket_hand_l")
    t.plate([(-.020, -.082), (.010, -.092), (.018, -.070), (.016, -.030), (.024, .012), (.032, .044), (-.020, .050), (-.019, .022), (-.012, -.020), (-.018, -.055)], .027, "toon_softleather", "#8a4f2c", (0, 0, 0), (0, 1, 0), bevel=.005, resp=.2,
            smooth=50)
    t.plate([(-.0225, -.080), (.0125, -.092), (.0135, -.104), (-.020, -.094)], .0295, "toon_metal", BRASS, (0, 0, 0), (0, 1, 0), bevel=.003)
    for y in (.0145, -.0145):                                # side plates with screws
        t.plate([(-.018, .018), (.030, .020), (.062, .040), (.062, .076), (-.018, .074), (-.026, .050)], .004, "toon_metal", BRASS_DK, (0, y, 0), (0, 1, 0), bevel=.0012)
        for x, z in ((-.010, .030), (.046, .050)):
            t.turned([(.0045, 0), (.0045, .0015), (0, .0026)], "toon_metal", STEEL, 7, (x, y * 1.14, z), (0, np.sign(y), 0), ink=0)
    t.turned([(0, -.036), (.0165, -.036), (.0200, -.028), (.0200, .030), (.0175, .036), (.0170, .092), (.0205, .094), (.0205, .104), (.0165, .106), (.0160, .150), (.0190, .190), (.0265, .222), (.0375, .246), (.0400, .250), (.0400, .255), (.0365, .2555),
              (.0250, .228), (.0150, .190), (0, .170)], "toon_metal", [BRASS_DK, BRASS_DK, GOLD, GOLD, BRASS_DK, BRASS, BRASS_DK, GOLD, BRASS_DK, BRASS, BRASS, BRASS, GOLD, GOLD, GOLD, BRASS, "#6e2a1c", "#3a1712", "#1c0d0b"], 18,
             (.006, 0, .066), (1, 0, .07), smooth=38)
    t.rod([(.040, 0, .018), (.066, 0, .006), (.070, 0, -.020), (.048, 0, -.036), (.018, 0, -.034)], .0034, "toon_metal", BRASS, n=11, segs=6)
    t.rod([(.036, 0, .016), (.044, 0, -.002), (.040, 0, -.016)], .0028, "toon_metal", STEEL, n=6, segs=5)
    t.plate([(-.004, 0), (.010, 0), (.004, .022), (-.010, .036), (-.022, .034), (-.010, .020)], .008, "toon_metal", STEEL, (-.030, 0, .070), (0, 1, 0), bevel=.0012)
    t.plate([(-.004, 0), (.006, 0), (.004, .010), (-.004, .006)], .005, "toon_metal", STEEL, (.222, 0, .104), (0, 1, 0), bevel=.0008)
    k = np.linspace(0, 2 * np.pi, 11)
    t.rod(A(-.006, 0, -.112) + np.stack([.009 * np.cos(k), 0 * k, .010 * np.sin(k)], 1), .0020, "toon_metal", STEEL, segs=5)


def poses_dayo():
    def stand(p):
        p.shift = A(-.012, -.012, 0)
        p.turn(Hips=(0, -8, -2), Spine=(-2, -2, 2), Chest=(-3, -2, 1), UpperChest=(-2, -2, 1), Neck=(0, 6, 0), Head=(-3, 8, -5))
        p.legs((.17, .03, 26), (-.14, -.01, 14))
        p.arm("Left", p.spot("Chest", (.33, .17, 1.36)), A(.8, -1, -.1), A(.16, .96, .25), A(-.15, .25, -1), "grip")
        side_hand(p, "Right", ("Chest", (.06, .25, 1.09)), (1, -.2, -.4), (-.85, -.2, .2), (-.1, .8, .5), "relax")

    def talk(p):
        p.shift = A(.02, -.012, 0)
        p.turn(Hips=(0, 6, 3), Spine=(-3, 2, -2), Chest=(-4, 2, -2), UpperChest=(-2, 2, -1), Neck=(1, -2, 2), Head=(-3, -6, 6))
        p.legs((.13, -.01, 14), (-.18, .05, 30))
        p.arm("Right", p.spot("Chest", (-.40, .24, 1.28)), A(-.5, -1, -.2), A(-.75, .35, .55), A(-.45, .2, -.85), (4, 8, 6, 0))
        p.arm("Left", p.spot("Hips", (.30, .14, .96)), A(.9, -.4, -.6), A(.1, -.75, .65), A(-.1, .65, .75), "grip")

    def action(p):
        p.shift = A(0, -.055, -.01)
        p.turn(Hips=(-2, -14, 0), Spine=(-4, -3, 2), Chest=(-6, -3, 3), UpperChest=(-4, -2, 3), Neck=(-4, 4, 2), Head=(-10, 8, 4))
        p.legs((.25, .06, 30), (-.25, -.04, 34))
        p.arm("Left", p.spot("UpperChest", (.27, .10, 1.93)), A(1, -.2, -.1), A(.14, .97, .16), A(-.35, .2, -.92), "grip")
        p.arm("Right", p.spot("Hips", (-.42, .10, 1.06)), A(-.4, -.2, -1), A(-.5, -.5, .6), A(.2, .5, .7), "fist")
        p.turn(cape_1=(12, 0, 4), cape_2=(14, 0, 2), cape_3=(10, 0, -3), cape_side_1=(8, 0, -10), cape_side_2=(12, 0, -8), cape_side_3=(10, 0, -5))
    return dict(stand=stand, talk=talk, action=action)


# ================================================================== delivery
CAST = {"a": (sanaa, poses_sanaa, "squad_a", "SANAA"), "b": (dayo, poses_dayo, "squad_b", "DAYO")}


def euler(q):
    """Quaternion -> degrees about x, y, z in Godot's order (YXZ), as KitePose reads them."""
    x, y, z, w = q
    m = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return np.degrees([np.arcsin(np.clip(-m[1, 2], -1, 1)), np.arctan2(m[0, 2], m[2, 2]), np.arctan2(m[1, 0], m[1, 1])])


def write_poses(table, path):
    """Solved poses as a script, so that a cutscene can use them with KitePose."""
    L = ["class_name SquadPoses", "extends RefCounted", "## Poses of Sanaa (squad_a.glb) and Dayo (squad_b.glb), written by blender/characters/npc_squad.py: do not edit.",
         "## Turns as in KitePose: degrees about the model axes, parents first. Both soles are on the floor at y = 0.", "##   SquadPoses.apply(skeleton, SquadPoses.SANAA_TALK)", ""]
    for who, ps in table.items():
        for name, p in ps.items():
            L += [f"const {who}_{name.upper()} := {{", "\t\"shift\": Vector3(%.4f, %.4f, %.4f)," % tuple(p["shift"]), "\t\"turns\": {"]
            row = ["\"%s\": Vector3(%.1f, %.1f, %.1f)" % ((n,) + tuple(euler(q))) for n, q in p["turns"].items()]
            L += ["\t\t" + ", ".join(row[i:i + 3]) + "," for i in range(0, len(row), 3)]
            L += ["\t},", "}", ""]
    L += ["static func apply(sk: Skeleton3D, pose: Dictionary) -> void:", "\tKitePose.reset(sk)", "\tKitePose.apply(sk, pose[\"turns\"])", "\tvar hips := sk.find_bone(\"Hips\")",
          "\tvar turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis", "\tsk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * (pose[\"shift\"] as Vector3))", ""]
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
        rep["budget"], rep["crown"] = 35000, round(float(f.fit.one("Head", f.F.world((0, -8, 146))[0])[2]), 3)
        rep["tris_without_pistol"] = rep["tris"] - rep["parts"].get("npc_pistol", 0)
        reps.append(rep)
        print("ASSET", name, rep["tris"], "tris", "without pistol", rep["tris_without_pistol"], "culled", rep["culled"], rep["parts"], "crown", rep["crown"], rep["bytes"] // 1024, "KB", len(rep["bones"]), "bones",
              round(time.time() - t0, 1), "s", flush=True)
        if "pieces" in args:
            for m, ps in f.kit.meshes.items():
                print("   ", m, sorted(((sum(len(q) - 2 for q in p["f"]), p["mat"], i) for i, p in enumerate(ps)), reverse=True)[:12])
    if "out" not in opt and not fast and len(table) == len(CAST):
        json.dump(reps, open(f"{SH.ROOT}/docs/reports/characters_squad.json", "w"), indent=1)
        write_poses(table, f"{SH.ROOT}/game/src/npc/SquadPoses.gd")


if __name__ == "__main__":
    main()
