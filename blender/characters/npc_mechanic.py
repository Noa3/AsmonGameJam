"""CHR-MECHANIC: Tobias Krugg, workshop master, 1.66 m. Variant B of docs/concepts/npc_mechanic.jpg.

The idea: a boiler blew up on his right. Since then half of his huge red beard is gone, the other half hangs to the chest,
and the same flame took the corner of his apron, a hole out of his sleeve and the end of his moustache. He works on.

Run: blender/run.sh blender/characters/npc_mechanic.py [-- rays=40] [fast] [out=/abs/dir] [pieces]
Writes game/assets/models/characters/mechanic.glb, game/src/npc/MechanicPoses.gd, docs/reports/characters_mechanic.json.

Built with npckit on Kite's skeleton (same bone names). Further bones:
    beard_1..3              the long half, hangs on Jaw
    apron_l_1/2, apron_r_1/2  leather skirt, children of the thighs: it follows a raised knee without any script
    lens_arm                the whole crane, turns up to the forehead (x axis); lens_eye, lens_green, lens_amber: single lenses
    tool_hammer, tool_tongs, tool_oilcan, rag_1/2   hang from the belt
    socket_hand_l/_r        centre of the closed hand, bone Y = along the grip towards the thumb
Meshes: npc_head (expressions, also moustache and brows), npc_hair, npc_body, npc_wear, npc_gear, npc_valve (left hand), npc_spanner (right hand).
"""
import functools
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

import npckit as N
import charkit as K
import kite_gear as KG
import kite_rig as RG
from charkit import A, both, curve, face_normals, frame, gauss, grid_faces, lathe, lerp, mirror, mix, piece, place, resample, rgb, spline, sstep, strip, tube, unit
from kite_body import orient
from kite_jacket import Cloth
from npc_things import brass_ring, dial, rolled, side_hand
from npckit import (BRASS, BRASS_DK, CHARCOAL, IRON, IVORY, LEATHER, LEATHER_DK, LEATHER_LT, OXBLOOD, OXBLOOD_DK, STAND, STEEL, Build, Coif, Face, Figure, Head, Pose, Prop, Shell)

SHIRT, SHIRT_DK = "#71836f", "#4c5a4d"
HIDE, HIDE_LT, HIDE_DK = "#493733", "#7d5a46", "#2a1f20"                # the apron
CHAR, ASH, THREAD = "#171112", "#5d5452", "#c9a877"
SKIN, WARM = "#eab091", "#d4674c"
RED = [(0, "#6e3a28"), (.35, "#a35a36"), (.75, "#c0744a"), (1, "#cf8a5a")]
RED_DK = [(0, "#4f281f"), (.5, "#7f432c"), (1, "#a3603d")]
GREY = [(0, "#8a5a44"), (.45, "#b98a6c"), (1, "#d6b698")]
SINGED = [(0, "#6e3a28"), (.38, "#3a201b"), (.62, CHAR), (1, "#3b3230")]
RUBBED = "#b98a58"                                                      # wooden and leather grips, polished by the hand
GAUGE_RED = "#a8342f"


# ------------------------------------------------------------------ tools for cloth with a history
def scatter_shape(r, seed, n=16, rough=.28, squash=1.):
    """Outline of a stain: uneven, never a circle."""
    R = np.random.RandomState(seed)
    t = 2 * np.pi * np.arange(n) / n
    k = 1 + rough * (.6 * np.sin(2 * t + 6 * R.rand()) + .5 * np.sin(3 * t + 6 * R.rand())) + rough * .7 * (R.rand(n) - .5)
    return np.stack([r * k * np.cos(t), r * k * squash * np.sin(t)], 1)


def turned2(o, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.asarray(o, float) @ np.array([[c, s], [-s, c]])


def on_cloth(C, o, d, up, pts):
    """Flat points (x to the right as seen, y up; metres) thrown onto the cloth along d. o: middle, on or outside the cloth."""
    d = unit(A(*d))
    rt = unit(np.cross(d, A(*up)))
    u = np.cross(rt, d)
    P, Q = [], []
    for x, y in np.atleast_2d(pts):
        q = A(*o) + rt * x + u * y
        h = C.tree.ray_cast(Vector(q - d * .12), Vector(d), .60)
        if h[0] is None:
            h = C.tree.find_nearest(Vector(q))
        n = np.array(h[1])
        P.append(np.array(h[0]))
        Q.append(n if n @ d < 0 else -n)
    return np.array(P), np.array(Q)


def decal(C, o, d, outline, col, lift=.0010, up=(0, 0, 1), mat="toon_softleather", step=.016, thick=0., ink=0., resp=.1, w=None, ao=None):
    """Drawn shape that follows the cloth: stains, scorch marks, patches, emblems. thick: raised piece with side walls."""
    o2 = np.asarray(outline, float)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o2, np.roll(o2, -1, 0))) < 0:
        o2 = o2[::-1]
    lo, hi = o2.min(0), o2.max(0)
    inner = []
    for x in np.arange(lo[0] + step * .5, hi[0], step):
        for y in np.arange(lo[1] + step * .5, hi[1], step):
            e = np.roll(o2, -1, 0) - o2
            k = np.clip(((A(x, y) - o2) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
            if np.linalg.norm(o2 + e * k[:, None] - A(x, y), axis=1).min() > step * .35:
                inner.append((x, y))
    n = len(o2)
    pts = [Vector(p) for p in o2.tolist() + inner]
    v2, _, f, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-7)
    v2 = np.array([tuple(p) for p in v2])
    P, Q = on_cloth(C, o, d, up, v2)
    W = C.weights(P) if w is None else w
    v = P + Q * (lift + thick)
    f = [tuple(q) for q in f]
    if face_normals(v, f).sum(0) @ unit(A(*d)) > 0:
        f = [q[::-1] for q in f]
    c = col(v2) if callable(col) else col
    if thick:
        k = len(v)
        v = np.concatenate([v, P[:n] + Q[:n] * (lift - .001)])
        sd = [(i, i + k, (i + 1) % n + k, (i + 1) % n) for i in range(n)]
        m = v[:k].mean(0)
        if sum(x @ (v[list(q)].mean(0) - m) for q, x in zip(sd, face_normals(v, sd))) < 0:
            sd = [q[::-1] for q in sd]
        f = f + sd
        W = np.concatenate([W, W[:n]]) if len(W) > 1 else W
        c = c if isinstance(c, str) or np.ndim(c) == 1 else np.concatenate([c, c[:n]])
    return piece(v, f, mat, c, W, ink=ink, resp=resp, smooth=50, ao=ao, uv=np.stack([v[:, 0], v[:, 2]], 1))


def stitches(P, Q, W, col=THREAD, pitch=.0125, L=.0070, w=.0019, lift=.0011):
    """Seam of single stitches along a dense path with normals Q and weights W."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    m = max(2, int(s[-1] / pitch))
    at = (np.arange(m) + .5) * s[-1] / m
    get = lambda X: np.stack([np.interp(at, s, X[:, k]) for k in range(X.shape[1])], 1)
    p, n, ww = get(P), unit(get(Q)), get(W)
    e = np.stack([np.interp(at + 1e-3, s, P[:, k]) - np.interp(at - 1e-3, s, P[:, k]) for k in range(3)], 1)
    t = unit(e)
    sd = unit(np.cross(n, t))
    v = np.stack([p + n * lift - t * L / 2 - sd * w / 2, p + n * lift + t * L / 2 - sd * w / 2, p + n * lift + t * L / 2 + sd * w / 2, p + n * lift - t * L / 2 + sd * w / 2], 1).reshape(-1, 3)
    f = [tuple(range(i * 4, i * 4 + 4)) for i in range(m)]
    return piece(v, f, "toon_cloth", col, np.repeat(ww, 4, 0), ink=0, resp=.1, nrm=np.repeat(n, 4, 0), nk=1, ao=1)


def soften(f, ps, share, it=4):
    """Quiet normals over pieces that meet (shirt and sleeves): a coarse shoulder otherwise shows its triangles at the toon step."""
    v = np.concatenate([p["v"] for p in ps])
    _, inv = np.unique(np.round(v / 2e-4).astype(np.int64), axis=0, return_inverse=True)
    inv, fs, b = inv.ravel(), [], 0
    for p in ps:
        fs += [[inv[i + b] for i in q] for q in p["f"]]
        b += len(p["v"])
    n = np.zeros((inv.max() + 1, 3))
    first = np.zeros_like(n)
    first[inv] = v
    for q, x in zip(fs, face_normals(first, fs)):
        for i in q:
            n[i] += x
    n = unit(n)
    for _ in range(it):
        m = n.copy()
        for q in fs:
            c = n[q].sum(0)
            for i in q:
                m[i] += c * .5
        n = unit(m)
    S = np.diag(f.plain.M["UpperChest"][0])              # the body is stretched later, normals go the other way
    n, b = unit(n / S)[inv], 0
    for p in ps:
        k = len(p["v"])
        p["nrm"], p["nk"] = n[b:b + k], share(p["v"])
        b += k


def twisted(p):
    """Edges that two faces run through in the same direction: one of the two faces looks the wrong way."""
    seen, bad = {}, []
    for k, q in enumerate(p["f"]):
        for e in zip(q, q[1:] + q[:1]):
            if e in seen:
                bad.append((seen[e], k))
            seen[e] = k
    return bad


def rewind(p):
    """Turns single faces so that every connected part runs one way round, outwards. Kite's finger tips, soles and toe caps need it:
    their wrongly wound faces show as dark spots, because the engine draws the ink hull there."""
    F_, at = p["f"], {}
    for k, q in enumerate(F_):
        for a, b in zip(q, q[1:] + q[:1]):
            at.setdefault((min(a, b), max(a, b)), []).append((k, a < b))
    nb = [[] for _ in F_]
    for e in at.values():
        if len(e) == 2:
            (j, x), (k, y) = e
            nb[j].append((k, x == y))
            nb[k].append((j, x == y))
    turn, n = {}, face_normals(p["v"], F_)
    for s0 in range(len(F_)):
        if s0 in turn:
            continue
        turn[s0], part = False, [s0]
        for j in part:
            for k, same in nb[j]:
                if k not in turn:
                    turn[k] = turn[j] != same
                    part.append(k)
        before = sum(np.linalg.norm(n[k]) for k in part if turn[k])
        if before > .5 * sum(np.linalg.norm(n[k]) for k in part):                      # the larger share was right
            for k in part:
                turn[k] = not turn[k]
    p["f"] = [q[::-1] if turn[k] else q for k, q in enumerate(F_)]
    return p


def sewn(f, C, o, d, outline, col, thread=THREAD, lift=.0008, thick=.0022, up=(0, 0, 1), mat="toon_leather", ink=.5, inset=.0055, resp=.5, pitch=.0115, **kw):
    """Patch with a visible seam."""
    o2 = np.asarray(outline, float)
    f.add("gear", decal(C, o, d, o2, col, lift, up, mat, thick=thick, ink=ink, resp=resp, **kw))
    c = o2.mean(0)
    L = np.linalg.norm(o2 - c, axis=1)[:, None]
    q = resample(np.vstack([c + (o2 - c) * (1 - inset / L), (c + (o2 - c) * (1 - inset / L))[:1]]), 40)
    P, Q = on_cloth(C, o, d, up, q)
    f.add("gear", stitches(P, Q, C.weights(P), thread, pitch, lift=lift + thick + .0006))


def scorch(f, C, o, d, r, seed, up=(0, 0, 1), hole=True, squash=1.):
    """Burn mark: brown edge, black middle, and the hole if the cloth is gone."""
    f.add("gear", decal(C, o, d, scatter_shape(r, seed, 18, .30, squash), mix(SHIRT, "#4a3324", .55) if C.kind == "shirt" else "#221819", .0009, up))
    f.add("gear", decal(C, o, d, scatter_shape(r * .66, seed + 1, 14, .34, squash), CHAR, .0016, up))
    if hole:
        f.add("gear", decal(C, o, d, scatter_shape(r * .36, seed + 2, 10, .30, squash), SKIN if C.kind == "shirt" else HIDE_LT, .0022, up, mat="toon_skin" if C.kind == "shirt" else "toon_leather", resp=0))


# ------------------------------------------------------------------ the head
class OldHead(Head):
    """Broad nose with wings, heavy brows, bags and deep lines. Brows and moustache belong to the face and move with it."""
    coif = None

    def __init__(s, f):
        super().__init__(f)
        F = s.F
        feat, ear = F.features, F.ear

        def features(x, z):
            x, z = np.abs(np.asarray(x, float)), np.asarray(z, float)
            return feat(x, z) + 4.2 * gauss(x, 9.5) * gauss(z + 30.5, 6.2) + 2.2 * gauss(x, 8) * gauss(z + 12, 7) + 3.8 * gauss(x - 10.5, 4.6) * gauss(z + 33.5, 4.6) + 2.2 * gauss(z - 25, 7.5) * gauss(x - 26, 24) \
                + 2.0 * gauss(x - 47, 14) * gauss(z + 27, 11) - 1.5 * gauss(x - 30 - .35 * (-38 - z), 5) * gauss(z + 46, 12)
        F.features = features

        def big_ear(rig):
            p = ear(rig)
            c = F.world(np.array([[79., -9, 0]]))[0]
            p["v"] = c + (p["v"] - c) * A(1.35, 1.22, 1.26) + A(.001, .002, -.002)
            p["col"] = mix(rgb(f.skin), rgb(f.warm), np.clip(np.repeat([0, .1, .30, .35, .55, .75], len(p["v"]) // 6), 0, 1))
            return p
        F.ear = big_ear
        F.fit_eye()

    def paint(s, v, col):
        col = super().paint(v, col)
        x, z = v[:, 0], v[:, 2]
        for k, c in ((.62 * np.exp(-(x / 13) ** 2 - ((z + 32) / 8) ** 2), s.f.warm), (.35 * np.exp(-((x - 46) / 17) ** 2 - ((z + 30) / 12) ** 2), s.f.warm),
                     (.28 * np.exp(-((x - 42) / 24) ** 2 - ((z + 6) / 15) ** 2), mix(s.f.skin, "#8a4a4a", .6))):
            col = col + (rgb(c) - col) * np.clip(k, 0, 1)[:, None]
        return col

    def lashes(s, rig, P):
        """Brow as a bush: overlapping tufts over the drawn one, rooted on the same curve."""
        out = super().lashes(rig, P)
        F, f = s.F, s.f
        R = np.random.RandomState(11)
        bz = curve([(0, 0), (.3, 3.2), (.62, 5.7), (.82, 5.5), (1, 2.6)])
        for i, q in enumerate(np.concatenate([np.linspace(.0, .80, 9), np.linspace(.04, .70, 7), np.linspace(.0, .62, 5)])):
            row = 0 if i < 9 else 1 if i < 16 else 2       # below, above, in front
            x0 = lerp(11.5, 11.5 + 52.5 * f.brow_len, q) + (f.eye_x - 42.5)
            z0 = 22.2 + bz(np.array(q)) * f.brow_arch + f.brow_z + P["brow_in"] * (1 - q) ** 1.3 + P["brow_out"] * q ** .8 + (-2.0, 1.6, -.2)[row]
            a = np.radians(lerp(30, -24, q ** .9) + (0, 13, 5)[row] + 22 * (R.rand() - .5))
            L = (17 + 7 * R.rand()) * (1. - .25 * q)
            t = np.linspace(0, 1, 5)
            c = A(float(x0), float(z0)) + np.stack([np.cos(a) * t, np.sin(a) * t - .16 * t ** 2], 1) * L
            sd = A(-np.sin(a), np.cos(a))
            h = ((2.1 + .9 * R.rand()) * np.interp(t, [0, .25, .65, 1], [.45, 1, .8, .02]))[:, None]
            l = np.interp(t, [0, .5, 1], [1.0, 3.2, 4.2]) + .7 * row
            v, fc = F.band(c - sd * h, c + sd * h, l, l, l + 1.2)
            tone = .10 + .22 * row * R.rand() + .10 * R.rand()
            k = np.concatenate([tone * .4 + 0 * t, tone + .10 * t, tone + .22 * t])
            out.append(piece(F.world(v), fc, "toon_eye", mix(mix(f.brow, "#1c0f0e", .18), "#b98565", np.clip(k, 0, 1)), rig.one("Head"), ink=0, ao=1))
        return out

    def lines(s, rig, P):
        out = super().lines(rig, P)
        f = s.f
        soft, deep = mix(f.skin, f.line, .40), mix(f.skin, f.line, .62)
        put = lambda pts, h, c=soft, **k: out.append(s.ink(rig, pts, h, c, mirror_=False, **k))
        sm, up, e = P["smile"], P["brow_in"] * .45, f.eye_x
        put([(e - 17, -11.5), (e - 6, -19 - sm), (e + 8, -20.5 - sm), (e + 20, -14)], .62)                     # bag under the eye, two folds
        put([(e - 9, -24 + sm), (e + 4, -27 + sm), (e + 17, -24 + sm)], .42)
        put([(2, 39 + up), (18, 41.5 + up), (38, 38 + up)], .45)                                                 # brow folds
        put([(0, 15.5 + up * .5), (5.5, 13.5 + up * .5), (9, 10)], .36)                                           # across the root of the nose
        put([(13.2, -27.5), (15.8, -31.5), (14.6, -37.2), (10.2, -39.2)], .62, deep)                             # wing of the nose
        put([(0, -40.6), (4.2, -40.4), (7.6, -38.6)], .55, deep)                                                  # tip
        put([(50, -44 + 2 * sm), (53.5, -53 + 2 * sm), (52, -63 + sm)], .42)                                     # cheek
        return out

    def moustache(s, rig, P, side):
        """Her left: whole, turned up. Her right: shorter, the end burnt to a brush. Corners follow the smile."""
        c = s.coif
        c.L.count = 900 + 20 * side
        sm, dr = P["smile"] - .35, .10 * P["open"]
        k = lambda x: sstep(6, 46, x)
        mv = lambda p: (p[0] * side + side * 2.2 * sm * k(p[0]), p[1], p[2] + 8. * sm * k(p[0]) + dr)
        if side > 0:
            rows = [([(1, 97, -40.5), (15, 101, -43), (33, 97, -51), (51, 86, -58), (69, 74, -53), (80, 68, -36), (75, 69, -22), (66, 74, -24)], [11, 17, 19, 16, 11, 8, 5, 0], RED, 8, 13),
                    ([(3, 99, -38.5), (17, 104, -40.5), (34, 101, -47), (51, 91, -53), (67, 80, -46), (74, 75, -31)], [6, 10, 11, 9, 6, 0], [(0, "#a35a36"), (.6, "#d48d5e"), (1, "#eebb8c")], 5, 9),
                    ([(8, 95, -45), (24, 96, -51), (42, 88, -61), (58, 77, -68), (72, 70, -66)], [8, 12, 11, 8, 0], RED_DK, 6, 8)]
        else:
            rows = [([(1, 97, -40.5), (15, 101, -43), (31, 97, -50), (45, 89, -56), (55, 84, -54), (60, 83, -49)], [11, 17, 18, 14, 9, 0], [(0, "#6e3a28"), (.35, "#a35a36"), (.55, "#5a2f22"), (.70, CHAR), (1, CHAR)], 8, 10),
                    ([(4, 99, -38.5), (17, 104, -41), (31, 101, -47), (42, 95, -50)], [6, 10, 9, 0], [(0, "#a35a36"), (.4, "#c67b4e"), (.66, "#4a2a20"), (.85, CHAR), (1, CHAR)], 5, 7),
                    ([(34, 94, -54), (44, 92, -61), (50, 93, -62), (52, 95, -66)], [5, 6, 4, 0], SINGED, 4, 5), ([(38, 95, -50), (50, 92, -48), (54, 93, -43), (59, 92, -44)], [5, 5, 4, 0], SINGED, 4, 5)]
        out = []
        for pts, w, ramp, th, segs in rows:
            p = c.L.lock(None, 0, world_pts=np.array([mv(q) for q in pts], float), widths=w, wine=0, segs=segs, thick=th, ramp=ramp, free=True)
            p["mat"] = c.mat
            out.append(p)
        return out

    def build(s, rig, Pl, Pr):
        # half of the mouth is under hair: brows and lids have to play the larger part
        louder = lambda P, rest: {**P, **{k: rest[k] + (P[k] - rest[k]) * q for k, q in (("brow_in", 1.5), ("brow_out", 1.5), ("lid_up", 1.35))}}
        Pl, Pr = louder(Pl, s.rest), louder(Pr, s.rest_r)
        out = super().build(rig, Pl, Pr)
        sooty = lambda k: mix(s.f.skin, "#2e2628", k)
        F = s.F
        for (x, z), r, seed, sq, turn, k in (((-50, -27), 11.5, 5, .55, 24, .30), ((-53, -28), 6.5, 9, .50, 30, .52), ((-40, -36), 4.0, 2, .6, 10, .40), ((23, 60), 9.0, 7, .45, -14, .34), ((-20, 50), 5.5, 21, .5, 20, .30)):
            o = turned2(scatter_shape(r, seed, 18, .36, sq), turn) + A(x, z)
            v = np.concatenate([F.skin(c_[:, 0], c_[:, 1], .55) for c_ in (o, (o - A(x, z)) * .5 + A(x, z), A(x, z)[None])])
            n = len(o)
            p = piece(F.world(v), grid_faces(n, 2, True) + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)], "toon_eye", sooty(k), rig.one("Head"), ink=0, ao=1)
            out.append(p if face_normals(p["v"], p["f"]).sum(0)[1] < 0 else K.flip(p))
        out += s.moustache(rig, Pl, 1) + s.moustache(rig, Pr, -1)
        return out


# ------------------------------------------------------------------ figure with plain names for single bones
class Krugg(Figure):
    def _chain(s, B, name, P, parent, kind):
        """A chain of one bone keeps its name without a number."""
        super()._chain(B, name, P, parent, kind)
        if len(P) == 2 and not name.startswith("skirt"):
            B[name] = B.pop(name + "_1")
            s.kind[name] = s.kind.pop(name + "_1")


class Hung(Prop):
    """Thing in real metres on a bone of the trunk or head: undoes the stretch that the body gives to everything on it."""

    def __init__(s, f, M, bone, like="Hips", mesh="gear"):
        s.fig, s.mesh = f, mesh
        S = f.plain.M[like][0]
        s.M = M.copy()
        s.M[:3, :3] = np.linalg.inv(S) @ M[:3, :3]
        s.w = f.rig.one(bone)


# ------------------------------------------------------------------ hair
def skull(f, cols=21, rows=12):
    """Bald head: even rows over the crown, lit by the same egg as the face, so that one shadow runs over both."""
    F = f.F
    az = np.linspace(0, 180, cols)
    e = curve([(0, 69), (40, 66), (64, 50), (80, 26), (100, -6), (130, -50), (180, -72)])(az)
    o, R = A(0, -12, 30), []
    zz = np.linspace(-80, 145.9, 400)
    for a, ez in zip(az, e):                              # one meridian after the other, points at equal arc length
        x, d = F.Form.section(zz)
        deg = np.degrees(F.Form.PHI)
        q = np.stack([[np.interp(a, deg, x[i]) for i in range(400)], [np.interp(a, deg, d[i]) for i in range(400)], zz], 1)
        i = np.searchsorted(zz, 92.)                     # above this height a round dome instead of the narrow top under hair
        dome = np.linspace(0, 1, 60)[1:] * np.pi / 2
        q = np.vstack([q[:i][zz[:i] >= ez], np.stack([q[i, 0] * np.cos(dome) ** 1.22, -10 + (q[i, 1] + 10) * np.cos(dome) ** 1.18, zz[i] + 56. * np.sin(dome)], 1)])
        R.append(resample(q, rows)[::-1])
    v = np.stack(R, 1).reshape(-1, 3)
    n = F.head_normal(v)
    v = v + n * np.repeat(np.where(np.arange(rows) < rows - 1, .5, .1), cols)[:, None]
    v[np.tile(np.arange(cols) % (cols - 1) == 0, rows), 0] = 0
    k = .34 * sstep(70, 145, v[:, 2]) + .10 * np.sin(v[:, 0] * .09 + 1) * np.sin(v[:, 1] * .07)
    nw = np.stack([n[:, 0], -n[:, 1], n[:, 2]], 1)
    p = piece(F.world(v), [q[::-1] for q in grid_faces(cols, rows)], "toon_skin", mix(SKIN, WARM, np.clip(k, 0, 1)), f.rig.one("Head"), ink=.9, nrm=nw, nk=1, ao=1, uv=np.stack([v[:, 0], v[:, 2]], 1) / 1000, face=F.face_code(v))
    # both halves with the data of a face: the drawn shade of the face runs on over the skull
    q = mirror(p, f.rig)
    q["face"], q["uv"] = q["face"] * A(-1, 1, 1), q["uv"] * A(-1, 1)
    whole = K.join(p, q)
    whole["face"] = np.concatenate([p["face"], q["face"]])
    f.add("hair", F.weld_face(whole))


def hair(f):
    c = f.head.coif = Coif(f, ("#4a2a22", "#7a4630", "#a8643e", "#d09a70"), "toon_hair_warm", vol=.92)
    F, rig = f.F, f.rig
    skull(f)
    R = np.random.RandomState(5)
    # wreath: lower row in the neck, upper row that starts in fine points and stands off behind the ears
    for s_ in (1, -1):
        for i, a in enumerate(np.linspace(101, 176, 6)):
            j = R.rand(4) - .5
            e = -66 + 14 * j[0]
            c.lock([(a * s_, 10 + 8 * j[1], 1), ((a + 3) * s_, -12, 9), ((a + 5 + 6 * j[2]) * s_, -40, 11), ((a + 12 + 14 * j[3]) * s_, e, 17 + 8 * j[2])], 36 + 8 * j[1], thick=9, segs=5, root=.35, belly=.45, shade=.10, ramp=RED_DK)
        for i, a in enumerate(np.concatenate([np.linspace(97, 177, 10)])):
            j = R.rand(5) - .5
            h = curve([(95, 30), (110, 40), (140, 44), (180, 42)])(np.array(a)) + 9 * j[0]
            out = 15 + 16 * np.abs(j[1])
            grey = i in (1, 5)
            c.lock([((a - 7) * s_, h, 0), ((a - 1) * s_, h - 10, 8), ((a + 5) * s_, h - 30, 12), ((a + 10 + 9 * j[2]) * s_, h - 58 - 14 * j[4], 14), ((a + 20 + 24 * j[3]) * s_, h - 78 + 26 * j[4], out + 6)], 25 + 9 * j[1], thick=8, segs=8, root=.10, belly=.45,
                   ramp=GREY if grey else RED)
        # sideburn in front of the ear runs into the beard
        for a, z0, z1, w in ((80, 31, -34, 15), (84, 24, -26, 14), (76, 22, -40, 13)):
            burnt = s_ < 0
            c.lock([(a * s_, z0, 0), ((a + 1) * s_, z0 - 14, 3), ((a - 1) * s_, lerp(z0, z1, .6), 4), ((a - 2) * s_, z1 + (22 if burnt else 0), 3)], w, thick=5, segs=6, root=.2, belly=.5, ramp=GREY if a == 80 and not burnt else (SINGED if burnt else RED))
    beard(f, c)
    return c


def beard_w(f, v):
    """Head at the ear, jaw at the chin, then down the chain."""
    z = (v[:, 2] - 1.587) * 1000 / f.F.SCALE
    j = sstep(2, -48, z)[:, None]
    k = sstep(-92, -132, z)[:, None]
    return (f.rig.one("Head") * (1 - j) + f.rig.one("Jaw") * j) * (1 - k) + f.rig.chain(["beard_1", "beard_2", "beard_3"], (-100 - z) / 205 * 3) * k


def beard(f, c):
    F = f.F
    c.beard([(-104, 0), (-76, 0), (-72, 9), (-66, 21), (-58, 29), (-47, 41), (-32, 59), (-14, 74), (0, 81), (12, 82.5)], lift=5, col="#7a4630")
    g = f.kit.meshes["npc_hair"][-1]
    x = g["v"][:, 0]
    k = (1.587 - g["v"][:, 2]) * 1000 / F.SCALE
    g["col"] = lerp(g["col"], rgb(CHAR), (sstep(20, 62, k + 9 * np.sin(k * .9 + x * 300)) * (x < -.006))[:, None])
    R = np.random.RandomState(4)

    def put(P, w, **kw):
        p = c.L.lock(None, 0, world_pts=np.array(P, float), widths=w, wine=0, free=True, **kw)
        p["w"] = beard_w(f, p["v"])
        return c.put(p)
    # ---- her left: rows from the inside out, all strands swing in one long S and gather into a point
    root = {0: [(78, 4), (77, -16), (73, -38), (66, -56), (55, -71), (42, -83), (27, -92), (11, -97), (-2, -98)],
            1: [(75, -8), (71, -30), (63, -47), (52, -59), (41, -68), (29, -76), (16, -80), (4, -82)]}
    tip = curve([(0, 88, 62, -148), (.18, 92, 84, -172), (.36, 88, 106, -200), (.54, 76, 128, -232), (.72, 60, 142, -268), (.88, 38, 148, -296), (1, 22, 142, -262)])
    for row, lift, n, w0, ramp in ((0, 4, 9, 42, RED_DK), (0, 10, 12, 30, RED), (1, 15, 11, 27, RED)):
        Rz = np.array(root[row], float)
        for i in range(n):
            s_ = i / (n - 1)
            q = resample(Rz, 60)[int(round(s_ * 59))]
            j = R.rand(6) - .5
            x0, z0 = q
            p0 = F.skin(np.array([x0]), np.array([z0]), 1.)[0] if x0 < 66 else F.Form.at_u(F.Form.u_of_phi(86., np.array([z0])), np.array([z0]))[0]
            e = tip(np.array(np.clip(s_ + .10 * j[0], 0, 1))) * A(1, 1, lerp(1, .86, row) * (1 + .12 * j[1]))
            e = e + A(10 * j[2], lift - 6, 0)
            t = np.array([0, .16, .36, .58, .78, .92, 1.])
            P = p0 + (e - p0) * np.stack([t ** 1.15, t ** .62, t], 1)
            amp = 17 * (.45 + .55 * s_)
            P[:, 0] += amp * np.sin(2 * np.pi * (.92 * t + (.06, .17)[row] * j[3])) * t ** .5 + (17 if s_ > .3 else 5) * sstep(.78, 1, t) * (1 if j[4] > -.2 else -.8)
            P[:, 1] += lift * np.sin(np.pi * np.clip(t * 1.15, 0, 1)) + 7 * sstep(.82, 1, t)
            grey = row == 1 and i in (4, 8) or (row == 0 and lift == 10 and i in (2, 9))
            ww = (w0 + 9 * j[5]) * np.array([.55, .95, 1, .88, .62, .34, 0])
            put(P, ww, segs=9 if lift > 5 else 6, thick=9, ramp=GREY if grey else [(q_, rgb(h_) * (1 + .26 * j[0])) for q_, h_ in ramp], tilt=16 * j[2])
    for x0, z0, pts in ((20, -80, [(16, 122, -112), (34, 142, -160), (18, 156, -206), (38, 166, -252), (24, 162, -282)]), (46, -64, [(56, 110, -98), (48, 128, -146), (70, 140, -190), (58, 150, -236), (74, 152, -262)]),
                        (34, -72, [(40, 120, -104), (52, 137, -150), (40, 150, -200), (54, 158, -250), (46, 164, -306)]), (62, -42, [(74, 88, -74), (72, 106, -120), (90, 112, -160), (84, 120, -204), (100, 118, -228)])):        # loose ones
        put([tuple(F.skin(np.array([float(x0)]), np.array([float(z0)]), 5.)[0])] + pts, [7, 12, 12, 10, 6, 0], segs=9, thick=5, ramp=[(0, "#a35a36"), (.5, "#cf8a5a"), (1, "#e2ab7c")])
    # plait with a steel nut as a bead
    P = [(33, 103, -72), (36, 116, -100), (30, 130, -138), (22, 143, -178), (27, 152, -214), (34, 156, -240)]
    k0 = len(f.kit.meshes["npc_hair"])
    c.braid(P, 9.5, 6.5, sides=6, col="#b5693f")
    c.free([(34, 156, -246), (35, 157, -262), (32, 159, -280), (39, 162, -296)], [9, 13, 9, 0], segs=5, thick=5, free=True, ramp=GREY)
    for p in f.kit.meshes["npc_hair"][k0:]:
        p["w"] = beard_w(f, p["v"])
    q = c.solid([(5.5, -6), (12.5, -6), (13.5, -4.5), (13.5, 4.5), (12.5, 6), (5.5, 6), (5.5, -6)], (34, 156, -243), (.05, .1, 1), "toon_metal", STEEL, 6, smooth=20)
    q["w"] = beard_w(f, q["v"])
    # ---- her right: what the flame left
    spots = [(77, 0, 15), (75, -18, 16), (71, -35, 19), (65, -50, 21), (57, -63, 20), (48, -74, 22), (37, -84, 22), (25, -91, 24), (13, -95, 21), (66, -28, 15), (57, -44, 16), (47, -56, 17), (36, -66, 18), (23, -74, 17), (10, -78, 16),
             (72, -8, 12), (67, -16, 13), (60, -33, 14), (76, 6, 11), (70, -24, 14), (50, -50, 13)]
    for i, (x, z, L) in enumerate(spots):
        p0 = F.skin(np.array([x]), np.array([z]), 1.)[0] if x < 66 else F.Form.at_u(F.Form.u_of_phi(86., np.array([z])), np.array([z]))[0]
        n = F.head_normal(p0[None])[0]
        j = R.rand(4) - .5
        d = unit(n * .55 + A(.25 + .7 * j[0], .1, -.9 + .5 * j[1]))
        sd = unit(np.cross(d, n))
        P = np.array([p0, p0 + d * L * .45 + n * 3, p0 + d * L * .85 + sd * 5 * j[2] + n * 5, p0 + d * L + sd * 11 * np.sign(j[2]) + n * 6, p0 + d * L * .88 + sd * 15 * np.sign(j[2]) + n * 9]) * A(-1, 1, 1)
        put(P, np.array([11, 15, 11, 6, 0]) * (1 + .3 * j[3]), segs=6, thick=6, ramp=SINGED)
    for i, (x, z, L) in enumerate([(77, -6, 13), (72, -18, 15), (64, -28, 14), (56, -36, 15), (47, -43, 13), (37, -50, 12)]):        # ragged upper edge on the cheek
        p0 = F.skin(np.array([x - 1.]), np.array([z - 3.]), 1.5)[0] if x < 70 else F.Form.at_u(F.Form.u_of_phi(80., np.array([z - 3.])), np.array([z - 3.]))[0]
        d = unit(A(-.75, .5, .10 + .35 * np.sin(i * 2.3)))
        put(np.array([p0 - d * L * .4, p0 + d * L * .1 + A(0, 2, 0), p0 + d * L * .6 + A(0, 2, 2.5)]) * A(-1, 1, 1), [9, 9, 0], segs=4, thick=4, ramp=SINGED)
    for i, (x, z, L) in enumerate([(74, -26, 25), (66, -46, 30), (52, -70, 28), (40, -82, 34), (26, -90, 30), (12, -96, 33), (58, -56, 24), (32, -78, 26)]):
        p0 = F.skin(np.array([x]), np.array([z]), 2.)[0]
        n = F.head_normal(p0[None])[0]
        t = np.linspace(0, 1, 7)
        d = unit(n * .5 + A(.35 * np.sin(i * 2.), 0, -.8))
        P = (p0 + d * L * t[:, None] + np.stack([4.5 * np.sin(t * 12 + i), 0 * t, 3.5 * np.cos(t * 12 + i)], 1) * t[:, None] ** .6) * A(-1, 1, 1)
        p = c.L.lock(None, 0, world_pts=P, widths=[4, 5, 5, 5, 4, 3, 0], wine=0, simple=True, segs=7, thick=3, ink=.5, ramp=SINGED)
        p["w"] = beard_w(f, p["v"])
        c.put(p)


# ------------------------------------------------------------------ the lens crane
LENS = dict(pivot=(78, 24, 62), elbow=(77, 104, 27))


def lens_points(F):
    e = F.skin(np.array([F.EYE_X]), np.array([0.]))[0]
    return dict(eye=e + A(0, 27, 0), green=e + A(17, 44, 53), amber=e + A(46, 33, 41))


def lens_crane(f, c):
    """Magnifiers of a watchmaker, built for boilers: band, geared joint, arm, three lenses. Everything moves."""
    F, rig, z = f.F, f.rig, 72
    az = np.linspace(-180, 180, 45)
    zz = z - 34 * sstep(30, 150, np.abs(az))
    P = c.at(az, zz, -5.)
    M = c.normal(P)
    Nw = np.stack([M[:, 0], -M[:, 1], M[:, 2]], 1)
    v, g = strip(F.world(P), .0125, Nw, 0, .0042)
    c.put(orient(piece(v, g, "toon_leather", LEATHER_DK, rig.one("Head"), ink=.7, resp=.8, smooth=40, uv=np.stack([np.repeat(np.linspace(0, .6, 45), 4), np.tile([0, .005, .025, .03], 45)], 1))), "gear")
    for s_ in (-1, 1):
        Q = F.world(P) + np.array([0, 0, .0090 * s_])
        f.add("gear", stitches(Q, Nw, np.repeat(rig.one("Head"), 45, 0), THREAD, .0105, .006, .0017, lift=.0050))
    for a in (-38, -62, 30):                              # rivets and a small plate
        c.solid([(3.6, 0), (3.6, 1.5), (2, 3), (0, 3.2)], c.at(np.array([float(a)]), np.array([z - 34 * float(sstep(30, 150, abs(a)))]), -1.)[0], c.normal(c.at(a, z)), "toon_metal", BRASS, 8, ink=.3)
    b = c.at(np.array([180.]), np.array([z - 34.]), -.5)[0]
    for q in N.KB.buckle_at(rig, frame(F.world(b[None])[0], (0, 1, 0)), .030, .036, BRASS, rig.one("Head"), bar=.0034, depth=.004):
        f.add("gear", q)
    pv, el = A(*LENS["pivot"]), A(*LENS["elbow"])
    L = lens_points(F)

    def on(bone, k):
        for p in f.kit.meshes["npc_gear"][k:]:
            p["w"] = np.repeat(rig.one(bone), len(p["v"]), 0)
    gear = lambda r, t, n: [(r + (t if i % 2 else 0)) * np.array([np.cos(i * np.pi / n), np.sin(i * np.pi / n)]) for i in range(2 * n)]
    # foot on the band (head)
    h = c.at(np.array([66.]), np.array([62.]), 1.)[0]
    c.solid([(17, -6), (18, -1), (18, 3), (14, 5.5), (0, 6)], h, (1, .28, .05), "toon_metal", BRASS_DK, 18)
    k = len(f.kit.meshes["npc_gear"])
    # geared wheel, arm, knob (lens_arm)
    from charkit import prism
    sc = F.SCALE / 1000
    wv, wf = prism(np.array(gear(12.5, 3.4, 12)) * sc, 5 * sc, frame(F.world((h + A(6, 2, 0))[None])[0], (1, -.28, .05)))
    f.add("gear", orient(piece(wv, wf, "toon_metal", BRASS, rig.one("Head"), ink=.6, resp=1, smooth=25)))
    c.solid([(6, 0), (6, 9), (8.5, 10), (8.5, 15), (6, 17), (0, 17.5)], h + A(8, 2.5, 0), (1, .28, .05), "toon_metal", STEEL, 10, smooth=30)
    c.rod([h + A(12, 6, 0), (91, 58, 60), (92, 84, 45), el + A(3, 0, 0)], 3.5, "toon_metal", BRASS, 8, n=9)
    c.rod([h + A(12, 4, 7), (90, 62, 69), (90, 90, 52), el + A(1, 2, 5)], 1.7, "toon_metal", STEEL, 6, n=8)     # second rod of the parallel arm
    c.solid([(7.5, -7), (7.5, 7), (5, 9), (0, 9.5)], el + A(2, 0, 0), (1, 0, 0), "toon_metal", BRASS_DK, 12)
    c.solid([(9.5, 0), (9.5, 4), (0, 5)], el + A(11, 0, 0), (1, 0, 0), "toon_metal", STEEL, 8, smooth=20)
    on("lens_arm", k)

    def holder(bone, o, n, r, glass, rod=2.2, rim=3.):
        k = len(f.kit.meshes["npc_gear"])
        n = unit(A(*n))
        d = el - o
        d = unit(d - n * (d @ n))
        c.rod([el, lerp(el, o + d * r, .55) + n * 2, o + d * (r + 1)], rod, "toon_metal", BRASS_DK, 6, n=5)
        brass_ring(c, tuple(o), tuple(n), r, rim, glass, 20)
        u = unit(np.cross(n, A(0, 0, 1.)))
        t = np.linspace(0, 2 * np.pi, 19)
        W_ = np.cross(n, u)
        if glass is None:
            c.rod(o + n * 2.4 + np.cos(t)[:, None] * u * (r - 1.6) + np.sin(t)[:, None] * W_ * (r - 1.6), 1.1, "toon_metal", STEEL, 4, ink=0)
        for a in (0., 2.1, 4.2):                          # three screws in the rim
            q = o + (u * np.cos(a) + W_ * np.sin(a)) * (r + rim * .9)
            c.solid([(1.9, -1), (1.9, 2), (0, 2.6)], q, unit(q - o), "toon_metal", STEEL, 6, ink=0)
        on(bone, k)
    holder("lens_eye", L["eye"], (.05, 1, 0), 23.5, None, 2.6, 3.2)
    k = len(f.kit.meshes["npc_gear"])
    o1 = L["eye"]                                         # glint on the clear glass
    t = np.radians([116, 130, 144, 158])
    for a, b in ((.66, .86), (.52, .58)):
        v = np.array([o1 + A(np.cos(q) * 23 * m, 1, np.sin(q) * 23 * m) for m in (a, b) for q in t])
        p = piece(F.world(v), grid_faces(4, 2), "toon_eye", "#ffffff", rig.one("Head"), ink=0, ao=1, resp=.6)
        c.put(p if face_normals(p["v"], p["f"]).sum(0)[1] < 0 else K.flip(p), "gear")
    on("lens_eye", k)
    holder("lens_green", L["green"], (.1, .55, .85), 19.5, "#4f9a8a")
    holder("lens_amber", L["amber"], (.75, .6, .35), 15.5, "#b0702c")


# ------------------------------------------------------------------ clothes
APRON_W, APRON_TOP, APRON_HEM = 72., 1.046, .425


def burnt_hem(u):
    """What the flame took from the lower edge on his right."""
    k = np.exp(-((u + .60) / .20) ** 4)
    return k * (.072 + .016 * np.sin(u * 46) + .010 * np.sin(u * 83 + 1))


def apron_at(f, u, v, lift=0.):
    """Point of the leather skirt: u -1..1 across (+ her left), v 0..1 down."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    a = u * APRON_W
    hem = APRON_HEM + .075 * np.abs(u) ** 5 + burnt_hem(u) + .006 * np.sin(u * 5)
    z = APRON_TOP + (hem - APRON_TOP) * v
    b = f.torso.at(a, np.maximum(z, .935), .020)
    d = unit(b * A(1, 1, 0))
    big = np.cos(u * 8.2 + .9) * .021 * sstep(.10, .95, v) + .009 * np.sin(u * 15 + 1.5 + 1.6 * v) * sstep(.25, 1, v)
    thigh = .020 * gauss(np.abs(u) - .40, .20) * gauss(z - .74, .15)
    press = -.008 * gauss(u - .05 - .3 * (v - .3), .10) * gauss(v - .28, .16)
    curl = .030 * sstep(.72, 1, np.abs(u)) * sstep(.72, 1, v) + .020 * np.exp(-((u + .60) / .24) ** 2) * sstep(.80, 1, v)
    k = .060 * v ** 1.1 + big + thigh + press + curl + lift
    q = b + d * k[..., None]
    q[..., 2] = z
    return q


def apron_normal(f, u, v):
    e = 1e-3
    n = np.cross(apron_at(f, u + e, v) - apron_at(f, u - e, v), apron_at(f, u, v + e) - apron_at(f, u, v - e))
    n = unit(n)
    return n * np.sign((n * apron_at(f, u, v) * A(1, 1, 0)).sum(-1))[..., None]


def apron_w(f, p, v):
    rig = f.rig
    hips = N.torso_w(rig, p * A(1, 1, 0) + A(0, 0, 1) * np.maximum(p[:, 2:3], .99), 0)
    k, lf = sstep(.06, .36, v)[:, None], sstep(-.075, .075, p[:, 0])[:, None]
    b = sstep(.655, .525, p[:, 2])[:, None]               # the second bone begins at the knee: there the leather bends when he sits
    low = (rig.one("apron_l_1") * (1 - b) + rig.one("apron_l_2") * b) * lf + (rig.one("apron_r_1") * (1 - b) + rig.one("apron_r_2") * b) * (1 - lf)
    return hips * (1 - k) + low * k


def apron(f, C):
    """Leather apron of a smith: bib with brass plate, skirt on its own bones, repairs, oil, and the burnt corner."""
    rig = f.rig
    nc, nr = 33, 15
    u = np.linspace(-1, 1, nc)
    vs = np.linspace(0, 1, nr) ** .92
    U, Vv = [x.ravel() for x in np.meshgrid(u, vs)]
    p = apron_at(f, U, Vv)
    n = apron_normal(f, U, np.clip(Vv, 1e-3, 1 - 1e-3))
    inn = p - n * .0046
    W = apron_w(f, p, Vv)
    dist = (p[:, 2] - (APRON_HEM + .075 * np.abs(U) ** 5)) / .1                    # height over the whole hem in decimetres
    worn = .55 * gauss(np.abs(U) - .40, .17) * gauss(p[:, 2] - .74, .13) + .35 * gauss(U, .5) * gauss(p[:, 2] - .93, .05)
    col = mix(HIDE, HIDE_LT, np.clip(worn + .10 * np.sin(U * 9 + Vv * 7), 0, 1))
    col = lerp(col, rgb(HIDE_DK), (.55 * sstep(.75, 1, Vv))[:, None])
    fire = np.exp(-((U + .60) / .34) ** 4) * sstep(2.2, .75, dist)
    col = lerp(col, rgb(CHAR), np.clip(fire, 0, 1)[:, None])
    g = grid_faces(nc, nr)
    if sum(x @ n[list(q)].mean(0) for q, x in zip(g, face_normals(p, g))) < 0:
        g = [q[::-1] for q in g]
    uv = np.stack([np.radians(U * APRON_W) * .20, p[:, 2]], 1)
    crease = .30 * sstep(.15, .9, Vv) * np.clip(-np.cos(U * 8.2 + .9), 0, 1) ** 2
    skin = piece(p, g, "toon_leather", col, W, ink=1, resp=.55 + .35 * worn, uv=uv, crease=crease)
    half_ = np.concatenate([np.arange(nc) + j * nc for j in range(0, nr, 2)])              # the inside needs only every second row
    gi = grid_faces(nc, nr // 2 + 1)
    gi = gi if g[0] != grid_faces(nc, nr)[0] else [q[::-1] for q in gi]
    f.add("wear", skin, piece(inn[half_], gi, "toon_leather", mix(HIDE_DK, CHAR, np.clip(fire, 0, 1))[half_], W[half_], ink=0, resp=.2, uv=uv[half_]))
    rim = list(range(nc)) + [j * nc + nc - 1 for j in range(1, nr)] + [(nr - 1) * nc + i for i in range(nc - 2, -1, -1)] + [j * nc for j in range(nr - 2, 0, -1)]
    N_, m = len(p), len(rim)
    vv = np.concatenate([p, inn])
    sd = [(rim[i], rim[i] + N_, rim[(i + 1) % m] + N_, rim[(i + 1) % m]) for i in range(m)]
    out = unit(vv * A(1, 1, 0) * 0 + np.concatenate([np.stack([np.sign(U) * (np.abs(U) > .99), 0 * U, (Vv < .01) * 1. - (Vv > .99)], 1)] * 2) + 1e-9)
    sd = [q if x @ out[list(q)].mean(0) > 0 else q[::-1] for q, x in zip(sd, face_normals(vv, sd))]
    f.add("wear", rewind(piece(vv, sd, "toon_leather", mix(HIDE_LT, CHAR, np.concatenate([np.clip(fire * 1.3, 0, 1)] * 2)), np.concatenate([W, W]), ink=0, resp=.2)))
    S_ = Cloth([skin])
    S_.kind, S_.src = "apron", skin
    # brass-coloured binding left and right, double seam; the burnt part has lost both
    for lo, hi in ((-.30, 1.), (-1., -.90)):
        ids = [i for i in range(nc) if lo <= u[i] <= hi]
        P = [(nr - 1) * nc + i for i in ids]
        side = [j * nc + (nc - 1 if hi > 0 else 0) for j in range(nr)]
        P = P + side[::-1][1:] if hi > 0 else side[:-1] + P
        a, b = strip(p[P] + n[P] * .0006, .0060, n[P], 0, .0020)
        f.add("gear", orient(piece(a, b, "toon_leather", "#8a5f36", np.repeat(W[P], 4, 0), ink=.25, resp=.6, smooth=40)))
    t = np.linspace(0, 1, 60)
    for uu, v_ in ((.955 + 0 * t, t * .95), (lerp(.955, -.36, t), .955 + 0 * t), (-.955 + 0 * t, t * .95)):
        q, m_ = apron_at(f, uu, v_), apron_normal(f, uu, np.clip(v_, .002, .998))
        f.add("gear", stitches(q, m_, apron_w(f, q, v_)))
    out_ = A(0, 1, 0)
    # ---- bib
    bib = N.patch(f, C, [(-.088, 1.338), (-.098, 1.26), (-.118, 1.16), (-.150, 1.035)], [(.088, 1.338), (.098, 1.26), (.118, 1.16), (.150, 1.035)], 13, 13, lift=.003, thick=.0045, col=HIDE, mat="toon_leather", resp=.5, trim="#8a5f36")
    f.add("wear", bib)
    v = bib[0]["v"]
    bib[0]["col"] = mix(HIDE, HIDE_LT, np.clip(.55 * gauss(v[:, 2] - 1.10, .05) * gauss(v[:, 0] - .01, .09) + .08 * np.sin(v[:, 0] * 60 + v[:, 2] * 40), 0, 1))
    B = Cloth([bib[0]])
    B.kind = "apron"
    for s_ in (1, -1):
        q = np.stack([np.interp(t, [0, .25, .6, 1], [.079, .089, .109, .139]) * s_, np.interp(t, [0, .25, .6, 1], [1.330, 1.26, 1.16, 1.06])], 1)
        P, Q = on_cloth(B, (0, -.3, 0), out_, (0, 0, 1), q)
        f.add("gear", stitches(P, Q, B.weights(P)))
    P, Q = on_cloth(B, (0, -.3, 0), out_, (0, 0, 1), np.stack([lerp(-.079, .079, t), 0 * t + 1.329], 1))
    f.add("gear", stitches(P, Q, B.weights(P)))
    # plate with the anvil, bent and scratched
    plate = N.patch(f, B, [(-.066, 1.302), (-.074, 1.225), (-.050, 1.165)], [(.066, 1.302), (.074, 1.225), (.050, 1.165)], 8, 8, lift=.002, thick=.0045, col=BRASS, mat="toon_metal", resp=1, swell=.005, trim=BRASS_DK)
    f.add("gear", plate)
    v = plate[0]["v"]
    plate[0]["col"] = mix(BRASS, BRASS_DK, np.clip(.25 + .5 * np.sin(v[:, 0] * 75 + 2) * np.sin(v[:, 2] * 60) + .6 * sstep(1.20, 1.165, v[:, 2]), 0, 1))
    Pl = Cloth([plate[0]])
    f.add("gear", N.buttons(f, Pl, [(.056, 1.291), (.064, 1.228), (.043, 1.175)], .0060, IRON, lift=.0005, sym=True))
    anvil = np.array([(-.040, .020), (-.030, .020), (-.030, .024), (.030, .024), (.030, .012), (.014, .006), (.010, -.006), (.022, -.016), (.022, -.024), (-.022, -.024), (-.022, -.016), (-.010, -.006), (-.014, .006), (-.028, .010)]) * 1.12
    f.add("gear", decal(Pl, (0, -.3, 1.236), out_, anvil, "#5f4420", .0004, mat="toon_metal", thick=.0024, ink=.35, resp=1, step=.014))
    for a, b in (((-.058, 1.262), (-.020, 1.286)), ((.030, 1.190), (.052, 1.214)), ((.036, 1.196), (.050, 1.208))):      # scratches
        q = np.linspace(a, b, 5)
        P, Q = on_cloth(Pl, (0, -.3, 0), out_, (0, 0, 1), q)
        v, g_ = strip(P, .0007, Q, .0006)
        f.add("gear", piece(v, g_, "toon_metal", "#f0d890", Pl.weights(P).repeat(2, 0), ink=0, resp=1, ao=1, nrm=np.repeat(Q, 2, 0), nk=1))
    # ---- pockets of the skirt with what he always needs
    for x0, x1, full in ((.040, .140, "drivers"), (-.140, -.040, "rag")):
        dk = mix(HIDE, "#000000", .16)
        f.add("wear", N.patch(f, S_, [(x0, .905), (x0 - .003, .765)], [(x1, .905), (x1 + .003, .765)], 5, 6, lift=.002, thick=.008, col=dk, mat="toon_leather", resp=.5, swell=.006))
        for a, b in (((x0 + .006, .890), (x0 + .003, .772)), ((x1 - .006, .890), (x1 - .003, .772)), ((x0 + .003, .771), (x1 - .003, .771))):
            P, Q = on_cloth(S_, (0, -.3, 0), out_, (0, 0, 1), np.linspace(a, b, 20))
            f.add("gear", stitches(P, Q, S_.weights(P), lift=.0125))
        f.add("wear", N.patch(f, S_, [(x0 - .004, .918), (x0 - .004, .890), (x0 + .016, .868)], [(x1 + .004, .918), (x1 + .004, .890), (x1 - .016, .868)], 5, 6, lift=.011, thick=.004, col=HIDE, mat="toon_leather", resp=.7))
        f.add("gear", N.buttons(f, S_, [((x0 + x1) / 2, .880)], .0078, lift=.0165))
    for x, c_, L, r in ((.066, OXBLOOD, .050, .0085), (.086, RUBBED, .060, .0095), (.108, "#2e3a3c", .044, .0075)):            # handles of screwdrivers
        h, m_ = S_.hit(A(x, -1, .915), A(0, 1, 0))
        o = h + m_ * .0085 - A(0, 0, .012)
        w = S_.weights(h)
        v, g_ = lathe([(r * .55, -.004), (r * .6, .010), (r, .018), (r * 1.05, L * .6), (r * .85, L * .92), (r * .4, L), (0, L)], 9, frame(o, (.10 * (x - .085) * 20, -.08, 1)))
        f.add("gear", orient(piece(v, g_, "toon_leather", mix(c_, "#ffe6c0", np.concatenate([np.repeat([0, 0, .1, .28, .18, 0], 9), [0]])), w, ink=.7, resp=1)))
        v, g_ = lathe([(r * .75, .006), (r * .85, .010), (r * .75, .015)], 9, frame(o, (.10 * (x - .085) * 20, -.08, 1)))
        f.add("gear", orient(piece(v, g_, "toon_metal", BRASS, w, ink=.2, resp=1)))
    # ---- repairs, oil, fire
    sewn(f, S_, (.165, -.3, .600), (-.55, 1, 0), turned2([(-.046, -.040), (.040, -.044), (.046, .034), (-.040, .042)], 9), mix(LEATHER_LT, "#8a6a50", .4))
    sewn(f, S_, (-.030, -.3, .640), out_, turned2([(-.030, -.036), (.028, -.040), (.032, .038), (-.028, .040)], 8), mix(HIDE_LT, "#5a3a30", .4))
    for x, z, r, sd_, sq in ((.060, .690, .026, 3, 1.4), (.100, .655, .012, 8, 1.), (-.105, .735, .020, 12, 1.2), (.020, .520, .030, 15, .7), (-.010, .965, .016, 19, .8)):
        f.add("gear", decal(S_, (x, -.3, z), out_, scatter_shape(r, sd_, 16, .34, sq), "#1d1718", .0009, mat="toon_leather", resp=1.))
    f.add("gear", decal(S_, (.064, -.3, .640), out_, [(-.003, .035), (.003, .035), (.0045, -.020), (.005, -.030), (0, -.036), (-.005, -.030), (-.0045, -.020)], "#1d1718", .0009, mat="toon_leather", resp=1.))
    scorch(f, S_, (-.190, -.3, .665), (.6, 1, 0), .027, 30)
    scorch(f, S_, (-.120, -.3, .610), (.3, 1, 0), .014, 33, hole=False)
    f.add("gear", decal(B, (.085, -.3, 1.130), (-.3, 1, 0), scatter_shape(.018, 40, 16, .34, 1.3), "#1d1718", .0009, mat="toon_leather", resp=1.))
    # ---- straps: over the shoulders, crossed on the back, brass rings at the bib
    dk = mix(HIDE, "#000000", .12)
    C2 = Cloth([C.src, bib[0]])
    path = [(.072, -.13, 1.315), (.090, -.07, 1.42), (.086, .03, 1.45), (.045, .12, 1.34), (-.02, .13, 1.22), (-.085, .13, 1.06)]
    f.add("gear", N.strap(f, C2, path, .026, dk, lift=.004, sym=True, n=24, thick=.0042))
    P, Q = N.lay(C2, path, 70, .0088)
    for s_ in (-1, 1):
        sd_ = unit(np.cross(unit(np.gradient(P, axis=0)), Q)) * .0095 * s_
        f.add("gear", both(stitches(P + sd_, Q, C2.weights(P), lift=.0002, pitch=.014), rig))
    h, m_ = C2.hit(A(.073, -1, 1.318), A(0, 1, 0))
    w = C2.weights(h)
    for q in N.KB.buckle_at(rig, frame(h + m_ * .008, m_), .042, .034, BRASS, w, bar=.0045, depth=.0048):
        f.add("gear", both(q, rig))
    h, m_ = C2.hit(A(0, 1, 1.262), A(0, -1, 0))                                     # ring where they cross
    f.add("gear", orient(piece(*lathe([(.013, 0), (.022, .001), (.024, .006), (.022, .010), (.013, .010), (.011, .005), (.013, 0)], 18, frame(h + m_ * .012, m_)), "toon_metal", BRASS, C2.weights(h), ink=.6, resp=1)))
    return S_, B


# ------------------------------------------------------------------ belt and what hangs on it
def hips_frame(at, deg, lift=.0):
    """Frame on the belt: z out of the body, y up; with the belt's weights."""
    o, n, w = at(deg, lift)
    return frame(o, unit(n * A(1, 1, 0)), (0, 0, 1)), w


def belt(f, C):
    rig = f.rig
    parts, at = N.belt(f, C, 1.026, .052, LEATHER, a_b=-7, lift=.002, thick=.006, size=1.55, n=36)
    f.add("gear", parts)
    a = np.linspace(0, 360, 145)
    for s_ in (-1, 1):
        q = [at(x, .0008) for x in a]
        P = np.array([o for o, _, _ in q]) + A(0, 0, .0205 * s_)
        f.add("gear", stitches(P, np.array([n for _, n, _ in q]), np.concatenate([w for *_, w in q]), lift=-.0002, pitch=.014))
    for x in (8, 14, 20):                                 # holes of the belt
        o, n, w = at(x, .0008)
        f.add("gear", piece(*lathe([(.0028, 0), (0, .0002)], 7, frame(o, n)), "toon_leather", "#1b1213", w, ink=0, resp=0, ao=1))

    def loop(deg, width, col=LEATHER_DK, out=.016, drop=.0):
        """Leather loop under the belt that carries a tool, with two studs."""
        M, w = hips_frame(at, deg)
        t = np.linspace(-1, 1, 9)
        P = place(np.stack([t * width, 0 * t - .030 - drop, out * (1 - t ** 4) + .001], 1), M)
        v, g = strip(P, .011, np.repeat((place([(0, 0, 1)], M) - M[:3, 3]), 9, 0), 0, .0034)
        f.add("gear", orient(piece(v, g, "toon_leather", col, w, ink=.7, resp=.8, smooth=40)))
        for s_ in (-1, 1):
            f.add("gear", KG.stud(place([(s_ * width, -.030 - drop, .004)], M)[0], M[:3, 2], .0055, BRASS, w, segs=8))
        v, g = K.box((width * 1.1, .075, .004), frame(place([(0, -.012, .0015)], M)[0], M[:3, 2], (0, 0, 1)), .001)
        f.add("gear", orient(piece(v, g, "toon_leather", col, w, ink=.6, resp=.7, smooth=30)))
        return M

    def tool(name, deg, drop=.030, lift=.010, tilt=0.):
        M = hips_frame(at, deg, lift)[0]
        o = place([(0, -drop, 0)], M)[0]
        return Hung(f, frame(o, M[:3, 2], (np.sin(np.radians(tilt)) * M[0, 0], np.sin(np.radians(tilt)) * M[1, 0], np.cos(np.radians(tilt)))), name)
    up = dict(up=(0, 1, 0))
    # hammer: hangs head up, ash handle dark from oil and bright where the hand sits
    loop(97, .024)
    t = tool("tool_hammer", 97)
    prof = [(.0095, .052), (.0100, .0), (.0092, -.08), (.0120, -.17), (.0145, -.225), (.0125, -.252), (0, -.256)]
    t.turned([(r, -z) for r, z in prof], "toon_leather", ["#6b4426", "#7d5230", RUBBED, "#d8ae78", "#cf9f66", "#8a5c36", "#8a5c36"], 10, (0, 0, .004), (0, -1, 0), resp=1)
    t.turned([(0, -.060), (.021, -.060), (.0235, -.056), (.0235, -.040), (.017, -.032), (.0165, -.016), (.0205, -.008), (.0205, .014), (.015, .022), (.0175, .034), (.0170, .046), (.011, .056), (0, .060)], "toon_metal",
             ["#c9ccd2", "#d6d9de", "#9a9da6", IRON, IRON, IRON, IRON, IRON, IRON, "#8d909a", "#b9bcc4", "#d0d3d9", "#d6d9de"], 12, (0, .062, .004), (1, 0, 0), smooth=35)
    # tongs: two forged arms, hang by the rivet
    loop(-98, .026)
    t = tool("tool_tongs", -98, tilt=4)
    for s_ in (1, -1):
        t.rod([(.020 * s_, .075, .004), (.016 * s_, .045, .004), (-.002 * s_, .012, .004 + .004 * s_), (-.018 * s_, -.035, .004), (-.019 * s_, -.12, .004), (-.011 * s_, -.235, .004)], [.0055, .0062, .0078, .0066, .0060, .0052, .0052, .0052, .0052, .0052, .0056, .0066], "toon_metal", "#4a4b53", 7, n=12)
        t.rod([(.020 * s_, .073, .004), (.006 * s_, .090, .004), (.002 * s_, .104, .004)], [.0058, .0066, .0050], "toon_metal", "#6a5a56", 6)
    t.turned([(.010, -.011), (.011, -.007), (.011, .010), (.007, .014), (0, .015)], "toon_metal", "#8d909a", 9, (0, .010, .004), (0, 0, 1))
    # oil can: brass, long spout, dented
    loop(52, .030, out=.020)
    t = tool("tool_oilcan", 52, lift=.020, drop=.058)
    t.turned([(0, -.046), (.033, -.046), (.035, -.042), (.035, -.034), (.033, -.030), (.033, .010), (.029, .022), (.014, .046), (.010, .052), (.012, .055), (.012, .063), (.007, .066)], "toon_metal", [BRASS_DK] * 3 + [BRASS, BRASS_DK, BRASS, BRASS, BRASS, BRASS_DK, BRASS, BRASS, BRASS_DK], 16, (0, -.018, .016), (0, 1, 0))
    t.rod([(0, .046, .016), (.004, .078, .018), (.020, .112, .024), (.046, .135, .030)], [.0068, .0058, .0048, .0042, .0036, .0032, .0030], "toon_metal", BRASS, 8, n=7)
    t.rod([(-.030, .000, .016), (-.055, .006, .016), (-.060, -.022, .016), (-.050, -.050, .016), (-.032, -.052, .016)], .0036, "toon_metal", BRASS_DK, 6, n=10)
    t.turned([(.0355, -.004), (.0362, 0), (.0355, .004)], "toon_metal", OXBLOOD, 16, (0, -.030, .016), (0, 1, 0), ink=0)
    # pouch with spanners, small oxblood pouch
    f.add("gear", N.hang(f, at, -52, (.066, .078, .034), LEATHER_LT), N.hang(f, at, 142, (.060, .070, .034), OXBLOOD), N.hang(f, at, -146, (.050, .062, .030), LEATHER))
    t = Hung(f, hips_frame(at, -52, .010)[0], "Hips")
    for x, L, sz, c_ in ((-.017, .070, .0105, STEEL), (.002, .085, .0125, "#9a9da6"), (.019, .060, .0090, STEEL)):        # open ends look out of it
        t.plate([(-.004, -.03), (.004, -.03), (.0045, L - .012), (sz, L), (sz * .95, L + .014), (sz * .45, L + .015), (sz * .40, L + .004), (-sz * .40, L + .004), (-sz * .45, L + .015), (-sz * .95, L + .014), (-sz, L), (-.0045, L - .012)],
                .0045, "toon_metal", c_, (x, 0, .012 + .003 * x * 50), (0, 0, 1), (x * 3, 1, 0), bevel=.001, smooth=20)
    # tool roll on the back
    M, w = hips_frame(at, 180, .0)
    t = Hung(f, M, "Hips")
    o = (0, -.046, .034)
    t.turned([(0, -.115), (.029, -.115), (.034, -.108), (.034, .108), (.029, .115), (0, .115)], "toon_leather", ["#7d5a3c", "#8f6844", LEATHER, LEATHER, "#8f6844", "#7d5a3c"], 16, o, (1, 0, 0), resp=.7)
    for z_, q in ((-.118, 1), (.118, -1)):                                          # the rolled layers at the ends
        k = np.linspace(0, 4.2 * np.pi, 20)
        t.rod(np.stack([0 * k + z_, o[1] + np.cos(k) * (.005 + .0018 * k), o[2] + np.sin(k) * (.005 + .0018 * k)], 1), .0017, "toon_leather", LEATHER_DK, 3, ink=0)
    for x in (-.062, .062):
        t.turned([(.0345, -.009), (.0375, -.008), (.0375, .008), (.0345, .009)], "toon_leather", LEATHER_DK, 16, (x, *o[1:]), (1, 0, 0), resp=.8)
        t.turned([(.007, -.002), (.009, 0), (.009, .003), (.005, .005), (0, .005)], "toon_metal", BRASS, 9, (x, o[1], o[2] + .037), (0, 0, 1))
        t.rod([(x, o[1] + .030, .050), (x, .004, .030), (x, .030, .008), (x, .026, -.002)], .0050, "toon_leather", LEATHER_DK, 6, n=7)
    for y, zz, L, s_ in ((.010, .006, .036, 1), (-.010, -.004, .028, 1), (.002, -.010, .032, -1)):       # ends of files and punches
        t.turned([(.0048, 0), (.0048, L * .5), (.0072, L * .55), (.0072, L), (0, L + .003)], "toon_metal", [STEEL, STEEL, BRASS_DK, BRASS, BRASS], 7, (.112 * s_, o[1] + y, o[2] + zz), (s_, 0, 0))
    rag(f, at)
    return at


def rag(f, at):
    """Oily rag tucked behind the belt on his right, on two bones."""
    M, w = hips_frame(at, -29, .002)
    n, m = 8, 7
    u, v = [x.ravel() for x in np.meshgrid(np.linspace(-1, 1, m), np.linspace(0, 1, n))]
    wide = .017 + .020 * sstep(0, .8, v)
    x = u * wide + .006 * np.sin(v * 5)
    y = .012 - (.165 - .050 * u - .020 * np.abs(np.sin(u * 3.5))) * v
    z = .006 + .0085 * np.cos(u * 7.5 + .8 * v) * (.5 + .5 * v) + .010 * v
    top = np.stack([x, y, z], 1)
    bot = top - A(0, 0, .0038)
    P = place(np.concatenate([top, bot]), M)
    g = grid_faces(m, n)
    k = m * n
    rim = list(range(m)) + [j * m + m - 1 for j in range(1, n)] + [(n - 1) * m + i for i in range(m - 2, -1, -1)] + [j * m for j in range(n - 2, 0, -1)]
    fs = g + [tuple(i + k for i in q[::-1]) for q in g] + [(rim[i], rim[i] + k, rim[(i + 1) % len(rim)] + k, rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    s = sstep(0, .25, v)[:, None]
    W = w * (1 - s) + f.rig.chain(["rag_1", "rag_2"], v * 2) * s
    dirt = np.clip(.9 * gauss(u - .3, .4) * gauss(v - .75, .18) + .8 * gauss(u + .6, .35) * gauss(v - .35, .12), 0, 1)
    c = mix("#b9ab90", "#4a3d33", dirt)
    c = lerp(c, rgb("#9a3a34"), ((np.abs(v - .90) < .05) * .8)[:, None])
    f.add("gear", orient(piece(P, fs, "toon_drape", np.concatenate([c, c * .8]), np.concatenate([W, W]), ink=.9, resp=.5, uv=N.hang_uv(np.concatenate([x, x]), np.concatenate([y, y])))))


# ------------------------------------------------------------------ things in the hands
def valve(f):
    """The steam valve he has just saved: red hand wheel, worn to the brass where hands turn it, body with gauge."""
    t = Prop(f, 1, shift=.03, mesh="valve", bone="socket_hand_l")
    t.M[:3, :3] /= f.b.hand
    R, o = .096, A(.088, 0, 0)
    n = 32
    k = np.linspace(0, 2 * np.pi, n + 1)
    grip = .0115 * (1 + .09 * np.cos(k * 10))
    v, g = tube(o + np.stack([R * np.cos(k), 0 * k, R * np.sin(k)], 1), grip, 8, (0, 1, 0), caps=False)
    wear = np.clip(.5 * np.sin(np.repeat(k, 8) * 3 + 1) + .2, 0, 1) * np.tile([1, .6, 0, 0, 0, 0, 0, .6], n + 1)
    t.put(v, g, "toon_metal", mix(GAUGE_RED, "#d9a860", np.clip(wear, 0, .8)))
    for q in np.radians([18, 90, 162, 234, 306]):
        d = A(np.cos(q), 0, np.sin(q))
        e = A(-np.sin(q), 0, np.cos(q))
        t.rod([o + d * .016 + A(0, .006, 0), o + d * .050 + e * .006 + A(0, .007, 0), o + d * (R - .004)], [.0085, .0066, .0078], "toon_metal", GAUGE_RED, 7)
    ax = (0, 1, 0)
    t.turned([(0, -.020), (.010, -.020), (.011, -.016), (.016, -.014), (.022, -.010), (.023, .010), (.018, .016), (.010, .018), (.010, .034)], "toon_metal", [STEEL, STEEL, STEEL, GAUGE_RED, GAUGE_RED, GAUGE_RED, BRASS_DK, STEEL, STEEL], 14, tuple(o), ax)
    for z in np.arange(.022, .040, .0045):                                          # thread of the spindle
        t.turned([(.0095, z - .0018), (.0115, z), (.0095, z + .0018)], "toon_metal", STEEL, 10, tuple(o), ax, ink=0)
    t.turned([(.010, .040), (.021, .040), (.0225, .043), (.0225, .057), (.021, .060), (.014, .060)], "toon_metal", BRASS, 6, tuple(o), ax, smooth=20)                 # gland nut: the place for the spanner
    t.turned([(.014, .058), (.017, .064), (.024, .072), (.036, .076), (.036, .086), (.030, .088), (.029, .104), (.034, .112), (.034, .132), (.029, .142), (.018, .146), (.016, .142)], "toon_metal",
             [BRASS_DK, BRASS, BRASS, BRASS, BRASS, BRASS_DK, BRASS, BRASS, BRASS, BRASS, BRASS_DK, "#1f1712"], 18, tuple(o), ax)
    for q in np.radians(np.arange(6) * 60 + 30):
        t.turned([(.0045, .0), (.0045, .004), (.003, .0055), (0, .006)], "toon_metal", STEEL, 6, tuple(o + A(np.cos(q) * .0305, .070, np.sin(q) * .0305)), (0, -1, 0), ink=0, smooth=25)
    for s_ in (1, -1):                                                              # pipe ends, one with a flange torn off
        t.turned([(.020, .020), (.020, .046), (.029, .048), (.029, .057), (.018, .058), (.016, .050)] if s_ > 0 else [(.020, .020), (.020, .050), (.0165, .052), (.0150, .044)], "toon_metal", [BRASS] * 4 + [BRASS_DK, "#1f1712"] if s_ > 0 else [BRASS, BRASS, "#c98a5a", "#1f1712"], 14, tuple(o + A(0, .121, 0)), (s_, 0, 0))
    # gauge on a short pipe
    p0 = o + A(0, .121, .030)
    t.rod([p0, p0 + A(0, -.004, .024)], .0060, "toon_metal", BRASS_DK, 8)
    M = t.M @ frame(p0 + A(0, -.014, .046), (0, -1, .10), (0, 0, 1))
    k0 = len(f.kit.meshes["npc_valve"])
    dial(f, M, .0235, t.w, "valve", (215, 30), ticks=8)
    assert len(f.kit.meshes["npc_valve"]) > k0
    f.nut = (o + A(0, .050, 0), A(0, 1, 0), t.M.copy())


def spanner(f):
    """Adjustable spanner of his own making, grip wound with leather and polished by twenty years."""
    t = Prop(f, -1, mesh="spanner", bone="socket_hand_r")
    t.M[:3, :3] /= f.b.hand
    ax = (0, 1, 0)
    t.plate([(-.0125, -.150), (.0125, -.150), (.0105, .02), (.0125, .175), (-.0125, .175), (-.0105, .02)], .013, "toon_metal", "#9da1aa", ax=ax, bevel=.0025, smooth=30)
    t.turned([(.0105, -.0075), (.021, -.0075), (.0225, 0), (.021, .0075), (.0105, .0075), (.0095, 0), (.0105, -.0075)], "toon_metal", "#b9bdc6", 14, (0, 0, -.162), ax)
    k = np.linspace(-.095, .075, 19)
    prof = [(.0150 + .0020 * (i % 2) + .0022 * np.sin(np.pi * i / 18), z) for i, z in enumerate(k)]
    t.turned([(.013, k[0] - .004)] + prof + [(.013, k[-1] + .004)], "toon_leather", [LEATHER_DK] + [mix(LEATHER, RUBBED, .75 * np.sin(np.pi * i / 18) * (.6 + .4 * (i % 2))) for i in range(19)] + [LEATHER_DK], 10, resp=1)
    t.turned([(.0165, .080), (.0180, .084), (.0165, .092)], "toon_metal", BRASS, 12)
    # head: fixed jaw (x+), sliding jaw (x-), worm between them; opening .040
    t.plate([(-.018, .160), (.030, .165), (.052, .200), (.056, .262), (.040, .288), (.024, .284), (.021, .228), (-.034, .220), (-.036, .190)], .024, "toon_metal", "#a9adb6", ax=ax, bevel=.003, smooth=30)
    t.plate([(-.058, .196), (-.022, .224), (-.019, .276), (-.032, .284), (-.052, .262), (-.066, .222)], .021, "toon_metal", "#8f939d", ax=ax, bevel=.003, smooth=30)
    for z in np.linspace(-.014, .014, 5):
        t.turned([(.0085, z - .0035), (.0115, z), (.0085, z + .0035)], "toon_metal", BRASS, 12, (-.004, 0, .200), (1, 0, 0), ink=.3)
    t.turned([(.0060, -.013), (.0062, .013), (0, .0135)], "toon_metal", BRASS_DK, 8, (.036, 0, .225), ax)
    f.jaw = A(.001, 0, .254), t.M.copy()


# ------------------------------------------------------------------ everything
def mechanic():
    build = Build(height=1.66, head=1.07, legs=.82, trunk=1.10, shoulder=1.28, chest=(1.30, 1.28), waist=(1.42, 1.32), hip=(1.28, 1.20), arm=1.36, fore=1.44, leg=1.24, calf=1.26, hand=1.20, foot=1.14, neck=1.45, neck_len=.62, pinch=.0, belly=1.1, pec=.4)
    face = Face(skin=SKIN, warm=WARM, lip="#b0584a", line="#6b3026", jaw=1.13, chin=1.1, cheek=1.13, skull=1.0, eye_up=.86, eye_lo=.86, eye_tilt=-2.5, lid=.30, iris="#4b8f76", iris_size=.96, columns=21, lash=.34, flick=0, lower=.5, brow="#6a4030",
                brow_t=2.1, brow_arch=.75, brow_z=.5, brow_len=.98, nose=1.52, nose_w=1.7, nostril=.9, mouth=1.1, age=1., blush=1, rest=dict(smile=.75, brow_in=-1.2, brow_out=1.0, squint=.34), rest_r=dict(brow_in=1.8, brow_out=3.6))
    probe = OldHead(face)
    w = lambda q: tuple(probe.F.world(np.array([q], float))[0])
    L = lens_points(probe.F)
    grip = {s: N.grip(s) for s in (1, -1)}
    zb = 1.026
    chains = {
        "beard": ([w((22, 92, -98)), w((30, 118, -165)), w((34, 136, -232)), w((34, 146, -300))], "Jaw", "Head"),
        "apron_l": ([(.085, -.125, .935), (.100, -.160, .590), (.108, -.170, .430)], "LeftUpperLeg", "skirt"),
        "apron_r": ([(-.085, -.125, .935), (-.100, -.160, .590), (-.108, -.170, .430)], "RightUpperLeg", "skirt"),
        "lens_arm": ([w(LENS["pivot"]), w(LENS["elbow"])], "Head", "Head"),
        "lens_eye": ([w(LENS["elbow"]), w(L["eye"])], "lens_arm", "Head"),
        "lens_green": ([w(LENS["elbow"]), w(L["green"])], "lens_arm", "Head"),
        "lens_amber": ([w(LENS["elbow"]), w(L["amber"])], "lens_arm", "Head"),
        "socket_hand_l": ([grip[1][0], grip[1][0] + grip[1][1] * .06], "LeftHand", "LeftHand"),
        "socket_hand_r": ([grip[-1][0], grip[-1][0] + grip[-1][1] * .06], "RightHand", "RightHand"),
    }
    for n, deg, drop in (("tool_hammer", 97, .16), ("tool_tongs", -98, .16), ("tool_oilcan", 52, .08)):
        a = np.radians(deg)
        p = A(.185 * np.sin(a), -.150 * np.cos(a), zb - .015)
        chains[n] = ([p, p - A(0, 0, drop)], "Hips", "Hips")
    a = np.radians(-29)
    p = A(.200 * np.sin(a), -.185 * np.cos(a), zb)
    chains["rag"] = ([p, p - A(0, 0, .09), p - A(0, 0, .18)], "Hips", "Hips")
    f = Krugg("mechanic", build, face, chains)
    f.head = probe
    f.F = probe.F
    f.plain = N.Fit(build, f.rig.names, {n: f.base[n][2] for n in f.rig.names}, f.kind)
    f.kit.bake_ao = functools.partial(f.kit.bake_ao, skip=("npc_valve", "npc_spanner"))         # the hands are often empty

    f.add("wear", N.trousers(f, "#4f4d55", loose=1.10, shin=1.08, top=1.030, seams=True))
    f.add("body", [rewind(p) for p in N.boots(f, "#5e3f2e", straps=2, studs=True)])
    shoe = {s_: Cloth([N.half(f.kit.meshes["npc_body"][0], s_)]) for s_ in (1, -1)}      # one by one: a ray beside the left boot must not find the right one
    for x, z, d, r, seed, sq, c_ in ((.118, .135, (-.3, 1, -.3), .017, 70, 1.2, "#2a1a16"), (.085, .190, (.1, 1, 0), .011, 72, 1.3, "#2a1a16"), (-.072, .120, (.2, 1, -.5), .016, 74, 1.4, "#2a1a16"), (-.125, .235, (.5, 1, 0), .013, 76, .8, "#8a6248"),
                                     (.066, .105, (.5, 1, -.5), .013, 78, .7, "#8a6248"), (-.120, .105, (.6, 1, -.5), .015, 80, .6, "#8a6248")):       # oil, and leather worn pale
        f.add("gear", decal(shoe[int(np.sign(x))], (x, -.3, z - .25 * d[2]), d, scatter_shape(r, seed, 14, .34, sq), c_, .0009, mat="toon_leather", resp=.9))
    sewn(f, shoe[-1], (-.30, -.01, .185), (1, .1, 0), turned2([(-.022, -.020), (.020, -.024), (.024, .020), (-.020, .024)], 6), LEATHER_LT)
    T_ = Cloth(f.kit.meshes["npc_wear"][:1] + f.kit.meshes["npc_wear"][-1:])
    T_.kind = "trousers"
    for s_ in (1, -1):                                    # two pockets, one patch, a worn knee
        sewn(f, T_, (.078 * s_, .3, .885), (0, -1, 0), [(-.036, .036), (.036, .036), (.036, -.026), (0, -.042), (-.036, -.026)], "#45434b", "#a09a90", mat="toon_twill", resp=.1, thick=.0026)
    sewn(f, T_, (.085, .3, .640), (0, -1, 0), turned2([(-.030, -.040), (.032, -.036), (.030, .040), (-.032, .036)], 7), "#5d4c42", "#b59b78", mat="toon_softleather", resp=.1)
    sh = Shell(f, .22, .008, 1.00, crease=.9)
    f.add("wear", sh.body(col=SHIRT, resp=.55), sh.collar(STAND, col=SHIRT))
    sh.cloth.kind = "shirt"
    sleeves = sh.sleeve("shirt", SHIRT, end=.47, resp=.62)
    f.add("wear", sleeves, N.cuff(f, "roll", SHIRT))
    soften(f, [sh.cloth_piece, sleeves[0]], lambda v: .15 + .70 * sstep(1.20, 1.32, v[:, 2]))
    skin = N.arm_tube(f, [(.42, .0462), (.52, .0446), (.59, .0450), (.66, .0468), (.74, .0432), (.82, .0368), (.90, .0310), (.96, .0270)], "toon_skin", f.skin, 18, 0, resp=0., ink=.9)
    f.add("body", skin, [rewind(p) for p in N.hands(f, "fingerless", "#5b3b28")])
    C = sh.cloth
    shirt_marks(f, C, sleeves[0])
    arm_marks(f, skin)
    S_, B = apron(f, C)
    full = Cloth([C.src, S_.src])
    belt(f, full)
    c = hair(f)
    lens_crane(f, c)
    valve(f)
    spanner(f)
    return f


def shirt_marks(f, C, sleeve):
    """Seams, a repair and the hole in the sleeve."""
    SL = Cloth([sleeve])
    SL.kind = "shirt"
    for pts in ([(.0, .13, 1.372), (.040, .13, 1.370), (.085, .13, 1.366), (.140, .08, 1.352)], [(.150, .012, 1.30), (.150, .012, 1.20), (.152, .010, 1.08)]):          # yoke, side seam
        f.add("gear", N.strap(f, C, pts, .0030, SHIRT_DK, n=10, thick=.0009, sym=True, mat="toon_cloth", resp=.1))
    P, Q = N.lay(C, [(.0, .13, 1.365), (.040, .13, 1.363), (.085, .13, 1.359), (.138, .08, 1.345)], 40, .0006)
    f.add("gear", both(stitches(P, Q, C.weights(P), "#a9b59f", .011, .006, .0016), f.rig))
    arm = N.Arm()

    def spot(t, deg, side=1):
        p, T, fr, up = arm.at(t)
        r = fr * np.cos(np.radians(deg)) + up * np.sin(np.radians(deg))
        m = A(side, 1, 1)
        return (p + r * .065) * m, -r * m, -T * m
    o, d, up = spot(.27, 35)
    sewn(f, SL, o, d, turned2([(-.026, -.030), (.024, -.032), (.028, .028), (-.024, .030)], 10), "#8a6a4c", "#d8c7a0", up=up, mat="toon_softleather", resp=.2)
    o, d, up = spot(.24, 30, -1)
    scorch(f, SL, o, d, .030, 50, up)
    o, d, up = spot(.36, 5, -1)
    scorch(f, SL, o, d, .011, 54, up, hole=False)
    o, d, up = spot(.15, 60, -1)
    scorch(f, SL, o, d, .013, 57, up, hole=False)
    for o, d, r, s_ in (((.10, .3, 1.16), (0, -1, 0), .022, 60), ((-.11, .3, 1.11), (0, -1, 0), .030, 63), ((.145, -.3, 1.19), (-.5, 1, 0), .016, 66)):
        f.add("gear", decal(C, o, d, scatter_shape(r, s_, 16, .34, .8), mix(SHIRT, "#26241f", .55), .0009))


def arm_marks(f, skin):
    """Anvil tattoo on the right forearm, burn scars on both."""
    S_ = Cloth([skin])
    arm = N.Arm()

    def spot(t, deg, side):
        p, T, fr, up = arm.at(t)
        r = fr * np.cos(np.radians(deg)) + up * np.sin(np.radians(deg))
        m = A(side, 1, 1)
        return (p + r * .045) * m, -r * m, -T * m
    o, d, up = spot(.69, 28, -1)
    ink = mix(SKIN, "#22384a", .72)
    anvil = np.array([(-.040, .020), (-.030, .020), (-.030, .024), (.030, .024), (.030, .012), (.014, .006), (.010, -.006), (.022, -.016), (.022, -.024), (-.022, -.024), (-.022, -.016), (-.010, -.006), (-.014, .006), (-.028, .010)]) * .86
    f.add("gear", decal(S_, o, d, anvil, ink, .0007, up, "toon_skin", step=.008, resp=0))
    for k in (-1, 0, 1):                                  # three sparks above it
        f.add("gear", decal(S_, o, d, turned2([(-.0022, 0), (.0022, 0), (.0009, .013), (-.0009, .013)], -26 * k) + A(.014 * k, .027 + .004 * (k == 0)), ink, .0007, up, "toon_skin", step=.02, resp=0))
    for t, deg, side, a, L in ((.74, 20, 1, 15, .017), (.66, 50, 1, -25, .013), (.80, 50, -1, 20, .012)):
        o, d, up = spot(t, deg, side)
        f.add("gear", decal(S_, o, d, turned2([(-L, -.0015), (-L * .3, -.0030), (L * .5, -.0026), (L, 0), (L * .4, .0030), (-L * .5, .0026)], a), mix(SKIN, "#c0584a", .55), .0007, up, "toon_skin", step=.02, resp=0))


# ------------------------------------------------------------------ poses
class Stand(Pose):
    def legs(s, left, right, lift=(0, 0), hang=.55):
        """The apron bones sit on the thighs: here they give back a part of the turn, so that the leather hangs."""
        super().legs(left, right, lift)
        for side, c in (("Left", "l"), ("Right", "r")):
            q = s.q[side + "UpperLeg"]
            s.q[f"apron_{c}_1"] = q.T @ N.blend(q, 1 - hang)
        return s


def lens(p, arm=0., eye=0., green=0., amber=0.):
    """Degrees: arm folds the crane up to the forehead, single lenses swing at the elbow (+ = up)."""
    for n, a in (("lens_arm", -arm), ("lens_eye", -eye), ("lens_green", -green), ("lens_amber", -amber)):
        p.q[n] = N.axis_rot((1, 0, 0), a)


def poses(f):
    out = {}

    def done(name, p, hide=(), keys=None):
        j = p.json()
        j["hide"], j["keys"] = list(hide), keys or {}
        out[name] = j
    # relaxed: weight on his left leg, thumbs at the belt, empty hands
    p = Stand(f)
    p.shift = A(.03, -.012, -.01)
    p.turn(Hips=(0, -5, 3), Spine=(-3, 2, -2), Chest=(-3, 1, -1.5), UpperChest=(-1, 1, -1), Neck=(3, 2, 0), Head=(3, 4, -2))
    p.legs((.165, .00, 20), (-.175, .05, 30))
    side_hand(p, "Left", ("Hips", (.150, .185, .985)), (1, -.1, -.55), (-.50, -.80, .15), (-.55, .55, .55), (38, 46, 24, 10))
    side_hand(p, "Right", ("Hips", (.150, .185, .985)), (1, -.1, -.55), (-.50, -.80, .15), (-.55, .55, .55), (38, 46, 24, 10))
    lens(p, arm=54, eye=14, green=-8)
    done("relaxed", p, ("npc_valve", "npc_spanner"))
    # proud: the concept picture, shows the valve
    p = Stand(f)
    p.shift = A(0, -.012, 0)
    p.turn(Hips=(0, 6, 0), Spine=(-4, 0, 0), Chest=(-3, -2, 0), UpperChest=(-1, -2, 0), Neck=(4, 5, 0), Head=(4, 8, 3))
    p.legs((.19, .03, 28), (-.19, -.01, 26))
    p.arm("Left", A(.29, 1.08, .46), A(1, -.5, -.4), A(-.30, .25, .9), A(-.20, 1, -.1), "grip")
    side_hand(p, "Right", ("Hips", (.235, .04, 1.02)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
    done("proud", p, ("npc_spanner",))
    # talk: explains, open right hand, left thumb at the belt
    p = Stand(f)
    p.shift = A(.025, -.012, .01)
    p.turn(Hips=(0, 4, 2), Spine=(1, -2, -1), Chest=(0, -4, -1), UpperChest=(0, -4, 0), Neck=(1, 4, -2), Head=(-2, 6, -7))
    p.legs((.16, .02, 22), (-.18, .05, 30))
    d, n = unit(A(-.72, .42, .55)), A(.30, .80, .50)
    n = unit(n - d * (n @ d))
    p.arm("Right", A(-.43, 1.12, .33), A(-.6, -1, -.2), d, np.cross(d, n), (-4, 2, 2, -10))
    side_hand(p, "Left", ("Hips", (.235, .04, 1.02)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
    lens(p, arm=54, eye=14, green=-8)
    done("talk", p, ("npc_valve", "npc_spanner"), dict(mouth_open=.55, smile=.35))
    # work: valve in front of the chest, spanner on its nut, lens before the eye
    p = Stand(f)
    p.shift = A(0, -.022, -.01)
    p.turn(Hips=(2, 0, 0), Spine=(5, 0, 0), Chest=(5, -2, 0), UpperChest=(4, -2, 0), Neck=(5, -2, 0), Head=(8, 2, 5), LeftEye=(9, -3, 0), RightEye=(9, -3, 0), beard_1=(-12, 6, 4), beard_2=(-4, 4, 3))
    p.legs((.17, .07, 24), (-.18, -.02, 30))
    y_ = unit(A(-.42, .72, .30))                          # the valve stands on its wheel, tilted to his right
    x_ = A(-1, 0, .30)
    x_ = unit(x_ - y_ * (x_ @ y_))
    p.arm("Left", A(.170, 1.085, .365), A(1, -.35, -.3), x_, np.cross(x_, y_), "grip")
    nut, ax, M = f.nut
    Rh, oh = p.glob("LeftHand")

    def hand(side, q):
        R_, o_ = p.glob(side + "Hand")
        return o_ + R_ @ (N.g3(f.fit.one(side + "Hand", q)) - p.B[side + "Hand"][0])
    T = hand("Left", place([nut], M)[0])
    a_ = unit(hand("Left", place([nut + ax * .05], M)[0]) - T)
    # the spanner lies across the axis of the nut, its grip low on his right
    low = A(-.80, -.40, -.05)
    along = unit(-(low - a_ * (low @ a_)))               # from the grip to the jaw
    jaw, Mj = f.jaw
    reach = np.linalg.norm(N.g3(f.fit.one("RightHand", place([jaw], Mj)[0])) - N.g3(f.fit.one("RightHand", N.grip(-1)[0])))
    fing = unit(np.cross(a_, along)) * 1.
    fing = fing if fing @ A(.2, .1, 1) > 0 else -fing
    p.arm("Right", T - along * reach, A(-1, -.55, -.3), fing, along, "grip")
    done("work", p, (), dict(angry=.25))
    p.marks = {}
    print("WORK nut", T.round(3), "jaw", hand("Right", place([jaw], Mj)[0]).round(3))
    return out


GD = '''class_name MechanicPoses
extends RefCounted
## Poses of the workshop master (mechanic.glb), written by blender/characters/npc_mechanic.py: do not edit by hand.
## Turns about the model axes as in KitePose, here as quaternions (x, y, z, w), solved for his body: soles flat, spanner on the nut.
## MechanicPoses.apply(skeleton, &"talk") also hides the tools that the pose does not use. KitePose works on him as well.

const POSES := %s


static func apply(sk: Skeleton3D, pose: StringName) -> void:
	sk.reset_bone_poses()
	var p: Dictionary = POSES[pose]
	for n: String in p["turns"]:
		var i := sk.find_bone(n)
		if i < 0:
			continue
		var t: Array = p["turns"][n]
		var g := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i) * (g.inverse() * Quaternion(t[0], t[1], t[2], t[3]).normalized() * g))
	var hips := sk.find_bone("Hips")
	var s: Array = p["shift"]
	var turn := sk.get_bone_global_rest(sk.get_bone_parent(hips)).basis
	sk.set_bone_pose_position(hips, sk.get_bone_rest(hips).origin + turn.inverse() * Vector3(s[0], s[1], s[2]))
	for mi: MeshInstance3D in sk.find_children("*", "MeshInstance3D", true, false):
		if String(mi.name) in ["npc_valve", "npc_spanner"]:
			mi.visible = not String(mi.name) in p["hide"]
'''


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    from aegis import review as RV
    from aegis import ship as SH
    t0 = time.time()
    RV.reset()
    f = mechanic()
    path = (opt["out"] + "/mechanic.glb") if "out" in opt else f"{SH.GAME}/models/characters/mechanic.glb"
    rep = f.finish(path, rays=int(opt.get("rays", 12 if "fast" in args else 40)), keys=False if "fast" in args else "speech")
    crown = f.fit.one("Head", f.F.world((0, -8, 146))[0])[2]
    rep["height"], rep["budget"] = round(float(crown), 3), 40000
    P = poses(f)
    if "poses" in opt:
        json.dump(P, open(opt["poses"], "w"))
    for m, ps in f.kit.meshes.items():
        bad = [(i, p["mat"], len(twisted(p))) for i, p in enumerate(ps) if twisted(p)]
        if bad:
            print("TWISTED", m, bad)
    if "pieces" in args:
        for m, ps in f.kit.meshes.items():
            print("   ", m, rep["parts"][m], sorted(((sum(len(q) - 2 for q in p["f"]), p["mat"], i) for i, p in enumerate(ps)), reverse=True)[:12])
    print("MECHANIC", rep["tris"], "tris", rep["parts"], "culled", rep["culled"], "height", rep["height"], rep["bytes"] // 1024, "KB", len(rep["bones"]), "bones", "size", rep["size"], round(time.time() - t0, 1), "s", flush=True)
    if "fast" in args or "out" in opt:
        return
    assert rep["tris"] <= 48000, rep["tris"]
    assert abs(rep["height"] - 1.66) < .01
    SH.save_blend("characters/mechanic")
    json.dump(rep, open(f"{SH.ROOT}/docs/reports/characters_mechanic.json", "w"), indent=1)
    rows = []
    for n, p in P.items():
        t = ", ".join(f'"{b}": [{", ".join(f"{x:.4f}" for x in q)}]' for b, q in p["turns"].items())
        rows.append(f'\t&"{n}": {{"shift": [{", ".join(f"{x:.4f}" for x in p["shift"])}], "hide": {json.dumps(p["hide"])}, "keys": {json.dumps(p["keys"])},\n\t\t"turns": {{{t}}}}}')
    gd = f"{SH.ROOT}/game/src/npc/MechanicPoses.gd"
    os.makedirs(os.path.dirname(gd), exist_ok=True)
    open(gd, "w").write(GD % ("{\n" + ",\n".join(rows) + ",\n}"))


if __name__ == "__main__":
    main()
