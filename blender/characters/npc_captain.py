"""AURELIE VOSS, captain of the airship (CHR-CAPTAIN, 1.81 m), and her speaking trumpet.

One idea: the green captain's coat hangs from her shoulders like a flag, held by one chain; out of it come a silver braid
and a brass speaking trumpet.

Run: blender/run.sh blender/characters/npc_captain.py [-- fast] [pieces] [out=/abs/folder]
     fast: no expressions, coarse occlusion. out: writes there instead of into the game folder.
Writes game/assets/models/characters/captain.glb and captain_trumpet.glb.

- Skeleton: Kite's bones (kite_rig) plus braid_1..4, coat_side_[lr]_1..3, coat_back_[lr]_1..3, coat_sleeve_[lr]_1..2 and
  socket_trumpet (child of RightHand). KitePose works on it; the arms are in front of the coat in every pose.
- Meshes: captain_head (shape keys as on Kite), _hair, _body, _wear, _coat, _gear, _trumpet (hide it to put the trumpet away;
  captain_trumpet.glb is the same thing with its origin in the socket).
- Clips in the GLB: stand-loop, talk-loop, point, walk-loop. They move the coat and the braid too. `clearance()` measures how far
  the body comes through the coat in every key of every clip and prints it.
"""
import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import npckit as N
import charkit as K
import kite_rig as RG
import kite_gear as KG
from aegis import review as RV
from aegis import ship as SH
from aegis.assets import armature
from charkit import (A, both, curve, face_normals, frame, frames, gauss, grid_faces, lathe, lerp, mirror, mix, piece, place, resample, rgb, spline, sstep,
                     strip, tube, unit)
from kite_body import buckle_at, torso_w
from kite_jacket import Cloth
from npc_styles import wisps
from npc_things import side_hand
from npc_mechanic import rewind
from npckit import BRASS, BRASS_DK, GREEN, GREEN_DK, IVORY, IVORY_DK, LEATHER, LEATHER_DK, OXBLOOD, OXBLOOD_DK, Build, Coif, Face, Pose, Prop, Shell, orient

OUT = f"{SH.GAME}/models/characters"
COAT, COAT_DK, COAT_LT = "#1f5a46", "#143f33", "#2b6d55"
LINING, LINING_DK = "#8a262c", "#55161c"
SHIRT, SHIRT_LT, SHIRT_DK = "#eadfc6", "#f6efdf", "#bfae8c"
TROUSER, BOOT, GLOVE = "#373846", "#3b2a27", "#35292c"
HAIR = ("#7a7e92", "#a0a4b4", "#d0d3dc", "#f5f6f8")
GOLD = "#d2a848"
LEVELS = 15


# ================================================================== HER FACE: every number of it is in this block
# After a change of the face kit (kite_face.py, npc_face.py) adjust this block only and build again.
HEAD_SIZE = .95                                       # factor of Kite's head
FACE = Face(skin="#f8d6c3", warm="#e2a18e", lip="#a24448", line="#7a4438", jaw=.95, chin=.92, chin_len=4.5, cheek=.96, eye_up=.88, eye_lo=.92, eye_tilt=-2.0, lid=.40, iris="#6f9a8b", iris_size=.98,
            lash=.60, flick=.45, lower=.7, ear_out=0.16, ear_top=1.0, brow="#747887", brow_t=1.25, brow_z=1.2, brow_arch=1.0, nose=1.14, nose_hook=1.8, nostril=.16, age=.62, blush=.45, lower_lip=.55, hollow=.18,
            rest=dict(smile=.20, brow_in=.4, brow_out=.8, squint=.14), rest_r=dict(brow_in=1.0, brow_out=1.8, smile=.30))
# age lines of one half, millimetres in the front view: (x counts from, points, half width, strength of the colour, widths of the ends).
# A point is (x, z[, x per smile, z per smile, z per brow_in]). FACE_LINES = None takes the lines of the kit instead.
FACE_LINES = [
    ("middle", [(15.5, -36.5), (19.5, -41, 0, 1), (23.2, -47.5, 1.8, 1.5), (24.2, -53, 2, 1.5)], .34, .34, (.20, .03)),       # beside the nose
    ("corner", [(1.5, 2.5), (6, 4.6), (10, 8.2)], .24, .36, (.20, .03)),                                                      # crow's feet
    ("corner", [(2, -2.2), (6.5, -3.2), (11, -2.6)], .22, .34, (.18, .03)),
    ("eye", [(-15, -14.2), (-6, -18.6), (5, -20.2), (15, -18.6)], .28, .28, (.10, .04)),                                      # below the eye
    ("middle", [(3.5, 47.5, 0, 0, .5), (17, 49.2, 0, 0, .5), (33, 46.5, 0, 0, .3)], .20, .24, (.10, .04)),                    # forehead
    ("middle", [(21.5, -65.5), (23.2, -70), (22.8, -75)], .20, .26, (.10, .04)),                                              # corner of the mouth
]
FROWN = ([(5.4, 27, 0, 0, .4), (4.4, 22, 0, 0, .4), (5.2, 17, 0, 0, .4)], .06, .40, .56)                                      # points, half width calm, more when she frowns, colour


class AgedHead(N.Head):
    """Kit face with her own age lines (FACE_LINES): few, thin, drawn where an older face really folds."""

    def lines(s, rig, P):
        if FACE_LINES is None:
            return super().lines(rig, P)
        f, out = s.f, []
        sm, bi = P["smile"], P["brow_in"]
        start = {"middle": 0., "eye": f.eye_x, "corner": f.eye_x + 26.5 * f.eye_w}

        def place_(pts, x0=0.):
            rows = [tuple(p) + (0,) * (5 - len(p)) for p in pts]
            return [(x0 + x + a * sm, z + b * sm + c * bi) for x, z, a, b, c in rows]
        for at, pts, half, tone, ends in FACE_LINES:
            out.append(s.ink(rig, place_(pts, start[at]), half, mix(f.skin, f.line, tone), mirror_=False, ends=ends))
        pts, calm, more, tone = FROWN
        k = float(sstep(-.8, -3., bi))                 # always there, sunk into the skin while the brow is calm: same topology in every expression
        out.append(s.ink(rig, place_(pts), calm + more * k, mix(f.skin, f.line, tone), mirror_=False, lift=-1.5 + 1.95 * k))
        return out


# ================================================================== figure on the kit
class Captain(N.Figure):
    def __init__(s, build, face, chains):
        super().__init__("captain", build, face, chains)
        s.head = AgedHead(face)
        s.F = s.head.F
        c, t, dd, bb = N.grip(-1)
        s.base["socket_trumpet"] = (tuple(c), tuple(c + t * .10), "RightHand", tuple(unit(dd - t * (dd @ t))))
        s.kind["socket_trumpet"] = "RightHand"
        s.rig = K.Rig(s.base)
        s.kit = K.Kit(s.rig)

    def add(s, mesh, *ps):
        n = len(s.kit.meshes.get("npc_" + mesh, []))
        super().add(mesh, *ps)
        for p in s.kit.meshes["npc_" + mesh][n:]:
            p["mesh"] = mesh

    def as_coat(s, *ps):
        """The coat counts as clothing when hidden cloth is removed, but becomes a mesh of its own."""
        for p in ps:
            for q in (p if isinstance(p, list) else [p]):
                s.add("wear", q)
                q["mesh"] = "coat"


# ================================================================== coat
def AR(d, deg, r=.074):
    """Point on a tube round her left upper arm in the A-pose: d metres from the shoulder, 0 = front, 90 = top, 180 = back; (x, f, z)."""
    t = np.radians(deg)
    return (.150 + .7071 * d + r * np.sin(t) * .7071, .012 + r * np.cos(t), 1.408 - .7071 * d + r * np.sin(t) * .7071)


# five guide lines from the collar to the hem, (x, forward, z): front edge, front, side, back, middle of the back
NET = [
    [(.050, .054, 1.440), (.073, .021, 1.467), (.081, -.022, 1.481), (.055, -.073, 1.481), (0, -.094, 1.479)],
    [(.068, .080, 1.409), (.106, .050, 1.446), (.122, -.020, 1.466), (.086, -.092, 1.461), (0, -.109, 1.452)],
    [(.088, .105, 1.362), (.145, .067, 1.424), (.166, -.019, 1.450), (.124, -.111, 1.431), (0, -.125, 1.414)],
    [(.122, .117, 1.318), (.186, .065, 1.409), (.206, -.022, 1.433), (.160, -.126, 1.391), (0, -.138, 1.366)],
    [(.174, .110, 1.302), (.226, .058, 1.392), (.240, -.026, 1.406), (.190, -.134, 1.342), (0, -.147, 1.314)],
    [AR(.104, 4, .083), AR(.105, 78, .078), AR(.115, 130, .078), (.216, -.133, 1.291), (0, -.151, 1.258)],
    [AR(.109, 76, .071), AR(.122, 114, .075), AR(.130, 160, .078), (.224, -.139, 1.246), (0, -.151, 1.205)],
    [AR(.122, 138, .069), AR(.135, 158, .076), (.258, -.088, 1.286), (.224, -.143, 1.196), (0, -.147, 1.150)],
    [(.268, -.082, 1.300), (.273, -.098, 1.280), (.256, -.108, 1.226), (.218, -.147, 1.146), (0, -.142, 1.096)],
    [(.288, -.086, 1.226), (.283, -.105, 1.206), (.260, -.121, 1.166), (.212, -.150, 1.091), (0, -.140, 1.046)],
    [(.293, -.076, 1.131), (.290, -.102, 1.116), (.270, -.128, 1.086), (.210, -.156, 1.021), (0, -.150, .981)],
    [(.302, -.060, 1.011), (.304, -.092, 1.001), (.286, -.130, .981), (.214, -.172, .931), (0, -.170, .901)],
    [(.306, -.042, .880), (.319, -.084, .872), (.304, -.131, .860), (.224, -.192, .826), (0, -.194, .801)],
    [(.306, -.006, .740), (.333, -.060, .735), (.322, -.127, .730), (.238, -.212, .706), (0, -.218, .691)],
    [(.304, .036, .600), (.347, -.027, .595), (.338, -.123, .590), (.252, -.232, .580), (0, -.242, .570)],
    [(.300, .068, .458), (.359, .000, .452), (.354, -.117, .447), (.266, -.252, .445), (0, -.264, .447)],
]


class CoatHalf:
    """Her left half of the coat as a surface: c = 0 front edge .. 1 middle of the back, s = 0 collar seam .. 15 hem."""
    NS, NC, VENT = 8, 65, 11.4

    def __init__(s, fig, seed=0):
        s.fig = fig
        G = np.array(NET, float)
        G = np.stack([G[..., 0], -G[..., 1], G[..., 2]], -1)
        D = np.stack([spline(G[:, k], s.NS) for k in range(5)], 1)
        D = np.array([resample(spline(r, 12), s.NC) for r in D])
        ns, nc = D.shape[:2]
        S, C = np.meshgrid(np.linspace(0, LEVELS, ns), np.linspace(0, 1, nc), indexing="ij")
        n = s._normals(D)
        D = D + n * (.0065 * sstep(.6, 2.2, S) * sstep(7.5, 6., S))[..., None] * A(1, 1, 1)
        D[:, -1, 0] = 0
        # hanging folds: broad pipes with narrow valleys, deeper to the hem, drifting a little on the way down
        w = C + .018 * np.sin(C * 9 + seed * 2.1)
        ph = 2 * np.pi * (4.6 * w + .10 * np.sin(S * .55 + seed) + .16 * seed + .02 * S)
        pipe = .62 * np.cos(ph) + .26 * np.cos(2 * ph + 1.1) - .12
        amp = np.interp(S, [0, 6.5, 8, 10, 12, 15], [0, 0, .0030, .0075, .0120, .0185]) * sstep(1., .90, C) * (.55 + .45 * sstep(0, .10, C))
        d = amp * pipe
        # cloth pulled together below the strap on the back, and two pulls from the blade to the strap
        gather = gauss(S - 10.9, 1.25) * sstep(.55, .68, C) * sstep(1., .93, C)
        d += .0058 * gather * np.cos(2 * np.pi * 17 * C + seed)
        L = np.cumsum(np.linalg.norm(np.diff(D, axis=1, prepend=D[:, :1]), axis=2), 1)
        at = np.stack([(L[:, -1:] - L).ravel(), D[..., 2].ravel()], 1)
        q, cr = K.folds(at, [((.20, 1.335), (.075, 1.13), .016, .0062), ((.235, 1.25), (.12, 1.07), .014, .0058), ((.13, 1.36), (.03, 1.22), .014, .0036), ((.26, 1.16), (.20, .98), .013, .0050)])
        d += q.reshape(ns, nc) * sstep(1., .93, C)
        s.cr = np.clip(.42 * np.clip(-pipe, 0, 1) * sstep(7, 11, S) + .40 * cr.reshape(ns, nc) + .25 * gather * np.clip(-np.cos(2 * np.pi * 17 * C + seed), 0, 1), 0, .6)
        D = D + n * d[..., None]
        D[:, -1, 0] = 0
        # slit from below the strap to the hem
        v = sstep(s.VENT, LEVELS, S) * sstep(.86, 1., C)
        D[..., 0] += .030 * v
        D[..., 1] -= .010 * v * seed
        s.D, s.S, s.C, s.n, s.len = D, S, C, s._normals(D), L[:, -1]

    def _normals(s, D):
        n = unit(np.cross(np.gradient(D, axis=1), np.gradient(D, axis=0)))
        o = D - np.stack([0 * D[..., 0], 0 * D[..., 0] + .02, np.minimum(D[..., 2] - .10, 1.25)], -1)
        return n * np.sign((n * o).sum(-1).mean())

    def at(s, c, q, X=None):
        """Interpolated point (or any field X) at c, s."""
        X = s.D if X is None else X
        c, q = np.broadcast_arrays(np.asarray(c, float), np.asarray(q, float))
        i, j = np.clip(q * s.NS, 0, X.shape[0] - 1.001), np.clip(c * (s.NC - 1), 0, s.NC - 1.001)
        a, b = i.astype(int), j.astype(int)
        u, v = (i - a), (j - b)
        if X.ndim == 3:
            u, v = u[..., None], v[..., None]
        return (X[a, b] * (1 - v) + X[a, b + 1] * v) * (1 - u) + (X[a + 1, b] * (1 - v) + X[a + 1, b + 1] * v) * u

    def metres(s, m, q):
        """c of a place m metres from the front edge at level q."""
        return np.asarray(m, float) / np.interp(q, np.linspace(0, LEVELS, len(s.len)), s.len)

    def weights(s, P, c, q, shirt):
        """Shoulders move with the shirt below, the rest hangs on its own chains."""
        rig = s.fig.rig
        c, q = (np.broadcast_to(np.asarray(x, float), (len(P),)) for x in (c, q))
        up = shirt.weights(s.at(c, np.minimum(q, 5.5)))           # below the shoulder the column keeps its weights and lets go slowly
        m = sstep(.18, .50, c)
        bone = {n: rig.idx[n] for n in ("LeftUpperArm", "LeftLowerArm", "LeftShoulder", "UpperChest")}
        arm = up[:, bone["LeftUpperArm"]] + up[:, bone["LeftLowerArm"]]
        keep = lerp(.96, .12, sstep(.20, .60, c)) * lerp(sstep(12.5, 5., q), sstep(9.5, 3.6, q), m)
        up[:, bone["LeftUpperArm"]] = arm * keep
        up[:, bone["LeftLowerArm"]] = 0
        up[:, bone["LeftShoulder"]] += arm * (1 - keep) * .6
        up[:, bone["UpperChest"]] += arm * (1 - keep) * .4
        low = [rig.idx[n] for n in ("Hips", "Spine", "Chest", "LeftUpperLeg", "RightUpperLeg", "Neck", "RightShoulder", "RightUpperArm", "RightLowerArm", "LeftHand")]
        up[:, bone["UpperChest"]] += up[:, low].sum(1)
        up[:, low] = 0
        t = np.clip((q - 6.) / 9., 0, 1) * 3
        side = sstep(.72, .30, c)[:, None]
        own = lerp(.5, 1., np.maximum(sstep(1., .84, c), sstep(s.VENT, s.VENT + 1.2, q)))[:, None]
        ch = lambda n: rig.chain([f"{n}_{i}" for i in (1, 2, 3)], t)
        hang = ch("coat_side_l") * side + (ch("coat_back_l") * own + ch("coat_back_r") * (1 - own)) * (1 - side)
        k = sstep(0, 1, (q + .8 * sstep(.4, .9, c) - lerp(5.5, 4.8, m)) / lerp(6.5, 3.8, m))[:, None]
        return up * (1 - k) + hang * k

    # ---- pieces
    def shell(s, shirt, cols=23):
        rows = np.concatenate([np.arange(0, 8.01, .5), np.linspace(8, LEVELS, 12)[1:]])
        c = np.linspace(0, 1, cols)
        q, cc = (x.ravel() for x in np.meshgrid(rows, c, indexing="ij"))
        v, n = s.at(cc, q), unit(s.at(cc, q, s.n))
        seam = (cc > .999) & (q <= s.VENT)
        v[seam, 0] = 0
        n[seam, 0] = 0
        W = s.weights(v, cc, q, shirt)
        W[seam] = (W[seam] + s.fig.rig.swap(W[seam])) / 2
        nr = len(rows)
        f = grid_faces(cols, nr)
        if (face_normals(v, f) * np.array([n[list(k)].mean(0) for k in f])).sum() < 0:
            f = [k[::-1] for k in f]
        arc = s.metres(1., q) ** -1 * (1 - cc)
        uv = N.hang_uv(arc, v[:, 2])
        resp = .62 * sstep(5, 9, q) * lerp(1, sstep(8.5, 10.5, q), sstep(.4, .6, cc)) + .06
        o = piece(v, f, "toon_drape", mix(COAT, COAT_DK, .35 * sstep(12.5, 15, q)), W, ink=1, resp=resp, uv=uv, crease=s.at(cc, q, s.cr))
        inn = v - unit(n) * .0055
        inn[seam, 0] = 0
        seen = [k for k in f if not (cc[list(k)].min() > .74 and q[list(k)].max() <= 6.5)]      # behind the trunk nobody sees the lining
        i_ = piece(inn, [k[::-1] for k in seen], "toon_drape", mix(LINING, LINING_DK, .5 * sstep(11, 4, q)), W, ink=0, resp=.35 * sstep(7, 10, q), uv=uv)
        edge = [j * cols for j in range(nr)] + [(nr - 1) * cols + i for i in range(1, cols)]
        vent = [j * cols + cols - 1 for j in range(nr - 1, -1, -1) if rows[j] > s.VENT - .5]
        rims, trims = [], []
        mid = s.at(.5, 9.)
        for ids in (edge, vent[:]):
            r = piece(np.stack([v[ids], inn[ids]], 1).reshape(-1, 3), grid_faces(2, len(ids)), "toon_drape", COAT_DK, np.repeat(W[ids], 2, 0), ink=0, resp=.1)
            fn = face_normals(r["v"], r["f"])
            out_ = np.array([r["v"][list(k)].mean(0) for k in r["f"]]) - (mid if ids is edge else s.at(.5, 13.))
            if (fn * out_).sum() < 0:
                K.flip(r)
            rims.append(r)
            e = ids[1:] if ids is edge else ids
            P, M = v[e] + n[e] * .0006, n[e]
            vv, ff = strip(P, .0052, M, 0, .0022)
            trims.append(orient(piece(vv, ff, "toon_metal", GOLD, np.repeat(W[e], 4, 0), ink=.25, resp=1, smooth=40)))
        s.out = o
        s.cloth = Cloth([o])
        return o, [i_] + rims, trims

    def lay(s, c, q, lift=0.):
        """Places on the finished mesh: points and outward normals."""
        P, M = s.at(c, q), unit(s.at(c, q, s.n))
        out, nn = [], []
        for p, m in zip(P.reshape(-1, 3), M.reshape(-1, 3)):
            h, k = s.cloth.near(p)
            k = k * np.sign(k @ m)
            g = unit(k + m)
            out.append(h + g * lift)
            nn.append(g)
        return np.array(out), np.array(nn)

    def panel(s, c, q, lift=.0008, thick=.003, col=COAT, mat="toon_softleather", resp=.15, trim=None, trim_on="all", rigid=False, r=.0017, ink=.7, back=None):
        """Cloth or metal laid on the coat. c, q: (n, m) arrays of places."""
        n, m = np.shape(c)
        P, M = s.lay(np.ravel(c), np.ravel(q))
        lf = np.broadcast_to(np.asarray(lift, float), (n, m)).ravel()[:, None]
        W = s.cloth.weights(P)
        if rigid:
            W[:] = W.mean(0)
        tp, bt = P + M * (lf + thick), P + M * (lf - .0035)
        v, f = np.concatenate([tp, bt]), grid_faces(m, n)
        if (face_normals(v, f) * np.array([M[list(k)].mean(0) for k in f])).sum() < 0:
            f = [k[::-1] for k in f]
        rim = list(range(m)) + [j * m + m - 1 for j in range(1, n)] + [(n - 1) * m + i for i in range(m - 2, -1, -1)] + [j * m for j in range(n - 2, 0, -1)]
        sd = [(rim[i], rim[i] + n * m, rim[(i + 1) % len(rim)] + n * m, rim[(i + 1) % len(rim)]) for i in range(len(rim))]
        cen = tp.mean(0)
        if sum(x @ (v[list(k)].mean(0) - cen) for k, x in zip(sd, face_normals(v, sd))) < 0:
            sd = [k[::-1] for k in sd]
        uv = np.stack([np.linalg.norm(v[:, :2], axis=1), v[:, 2]], 1)
        out = [piece(v, f + sd, mat, col, np.concatenate([W, W]), ink=ink, resp=resp, smooth=45, uv=uv)]
        if trim:
            ids = {"all": rim + rim[:1], "outer": [j * m + m - 1 for j in range(n)], "low": [j * m for j in range(n)] + [(n - 1) * m + i for i in range(1, m)] + [j * m + m - 1 for j in range(n - 2, -1, -1)],
                   "end": [(n - 1) * m + i for i in range(m)]}[trim_on]
            vv, ff = tube(tp[ids] + M[ids] * r * .35, r, 5, M[ids], caps=trim_on != "all")
            out.append(orient(piece(vv, ff, "toon_metal", trim, np.repeat(W[ids], 5, 0), ink=.25, resp=1, smooth=70)))
        return out

    def seam(s, c, q, n=36, w=.0012, col=None):
        """Dark stitched line."""
        t = np.linspace(0, 1, len(c))
        u = np.linspace(0, 1, n)
        P, M = s.lay(np.interp(u, t, c), np.interp(u, t, q), .0019)
        v, f = strip(P, w, M)
        p = piece(v, f, "toon_cloth", col or "#0b2a21", np.repeat(s.cloth.weights(P), 2, 0), ink=0, resp=0)
        if (face_normals(v, f) * np.repeat(M, 1, 0)[:-1]).sum() < 0:
            K.flip(p)
        return p


def button(p, n, r, w, col=GOLD, segs=9):
    """Domed button with a rolled rim and an eye in the middle."""
    v, f = lathe([(r * .96, 0), (r, r * .24), (r * .76, r * .30), (r * .48, r * .48), (0, r * .56)], segs, frame(p, n))
    return piece(v, f, "toon_metal", col, w, ink=.3, resp=1, smooth=45)


def coat(f, shirt):
    """Everything of the coat: shell, lining, collar, lapels, boards, strap, pockets, empty sleeves, chain."""
    rig = f.rig
    halves, outer, rest = [], [], []
    for side, seed in ((1, 0), (-1, 1)):
        h = CoatHalf(f, seed)
        o, inn, trims = h.shell(shirt)
        mine = [x for x in inn]
        metal = list(trims)
        # lapel: the lining turned over the front edge, notch at the collar
        q = np.linspace(.9, 6.9, 13)
        w = np.interp(q, [.9, 1.5, 2.0, 2.6, 4.2, 5.6, 6.9], [.030, .052, .058, .050, .040, .022, .005])
        c = np.stack([h.metres(w * k + .004, q) for k in np.linspace(0, 1, 5)], 1)
        a, b = h.panel(c, np.repeat(q[:, None], 5, 1), .0012, .0034, LINING, resp=.12, trim=GOLD, trim_on="outer")
        mine.append(a)
        metal.append(b)
        # shoulder board with brass border, button and a crescent with a short fringe
        q = np.linspace(1.5, 4.55, 9)
        cen = np.interp(q, [1.5, 4.55], [.475, .455])
        half = np.interp(q, [1.5, 1.8, 4.2, 4.55], [.018, .0225, .027, .0285])
        c = np.stack([cen + h.metres(half * k, q) for k in np.linspace(-1, 1, 5)], 1)
        a, b = h.panel(c, np.repeat(q[:, None], 5, 1) - .22 * (1 - np.linspace(-1, 1, 5) ** 2) * (np.arange(9)[:, None] == 0), .004, .0042, COAT_DK, trim=GOLD, r=.0024, rigid=False)
        mine.append(a)
        metal.append(b)
        for k in (-.34, .34):
            P, M = h.lay(cen + h.metres(half * k, q), q, .0086)
            vv, ff = strip(P, .0014, M, 0, .0010)
            metal.append(orient(piece(vv, ff, "toon_metal", GOLD, np.repeat(h.cloth.weights(P), 4, 0), ink=0, resp=1)))
        P, M = h.lay(cen[1:2], q[1:2], .0084)
        metal.append(button(P[0], M[0], .0085, h.cloth.weights(P)))
        P, M = h.lay(np.array([.455, .455]), np.array([4.45, 5.3]), .007)
        W = h.cloth.weights(P[:1])
        X, Z = unit(P[1] - P[0]), unit(M[0])
        Y = np.cross(Z, X)
        an = np.radians(np.linspace(-82, 82, 13))
        arc = P[0] + X * (.030 * np.cos(an) - .004)[:, None] + Y * (.034 * np.sin(an))[:, None] - Z * (.010 * np.cos(an))[:, None]
        vv, ff = tube(arc, .0062 * (.55 + .45 * np.cos(an) ** .5), 7, Z)
        metal.append(orient(piece(vv, ff, "toon_metal", GOLD, W, ink=.5, resp=1)))
        vv, ff = tube(lerp(arc, P[0], .26), .0030, 5, Z)
        metal.append(orient(piece(vv, ff, "toon_metal", BRASS_DK, W, ink=.2, resp=1)))
        for i, t in enumerate(np.radians(np.linspace(-78, 78, 13))):
            d = X * np.cos(t) + Y * np.sin(t)
            p0 = P[0] + X * (.031 * np.cos(t) - .004) + Y * (.035 * np.sin(t)) - Z * .010 * np.cos(t)
            g = A(0, 0, -1.)
            L = .030 + .003 * np.sin(i * 2.3)
            vv, ff = tube(np.array([p0, p0 + d * .007 + g * .009, p0 + d * .009 + g * L]), [.0030, .0034, .0038], 5, d)
            metal.append(orient(piece(vv, ff, "toon_metal", mix(GOLD, BRASS_DK, .45 * (i % 2)), W, ink=.35, resp=1)))
        # seams: shoulder, side, yoke on the back, second braid along the hem
        mine += [h.seam([.47, .47, .48, .50, .53, .56], [4.9, 6.4, 8, 10, 12, 14.6], 30), h.seam([1., .86, .72, .58], [3.5, 3.55, 3.9, 4.9], 16), h.seam([.80, .79, .80, .82], [3.7, 5.5, 7.5, 9.3], 16)]
        if side > 0:
            mine.append(h.seam([1., 1.], [1.2, h.VENT - .1], 24))
        u = np.linspace(.035, .965, 34)
        P, M = h.lay(u, np.full(34, 14.62), .0007)
        vv, ff = strip(P, .0024, M, 0, .0010)
        metal.append(orient(piece(vv, ff, "toon_metal", GOLD, np.repeat(h.cloth.weights(P), 4, 0), ink=0, resp=1)))
        # pocket flap with two buttons
        q = np.linspace(11.15, 11.72, 4)
        c0 = np.linspace(.30, .52, 7)
        c, qq = np.meshgrid(c0, q)
        qq = qq + .16 * np.cos((c0 - .41) / .11 * np.pi / 2)[None] * np.linspace(0, 1, 4)[:, None] - .25 * (c0 - .30)[None]
        a, b = h.panel(c, qq, .0022, .0040, COAT, trim=GOLD, trim_on="low")
        mine.append(a)
        metal.append(b)
        P, M = h.lay(np.array([.345, .475]), np.array([11.50, 11.47]), .0070)
        metal += [button(p, m, .0070, h.cloth.weights(p)) for p, m in zip(P, M)]
        # half belt across the back
        u = np.linspace(.585, 1., 12)
        q0 = 9.30 - .35 * (1 - u)
        c, qq = np.stack([u] * 3, 1), np.stack([q0, q0 + .30, q0 + .60], 1)
        a, b = h.panel(c, qq, .0035, .0046, COAT_DK, trim=GOLD, trim_on="low", r=.0015)
        mine.append(a)
        metal.append(b)
        P, M = h.lay(np.array([.64, .88]), np.array([9.47, 9.56]), .0084)
        metal += [button(p, m, .0095, h.cloth.weights(p)) for p, m in zip(P, M)]
        s_, m_ = empty_sleeve(f, h)
        mine += s_
        metal += m_
        co, cm = collar(f, h)
        mine += co
        metal += cm
        P, M = h.lay(np.array([h.metres(.031, 2.15)]), np.array([2.15]), .0050)
        clasp = (P[0] * A(side, 1, 1), M[0] * A(side, 1, 1), h.cloth.weights(P) if side > 0 else rig.swap(h.cloth.weights(P)))
        metal.append(button(P[0], M[0], .0115, h.cloth.weights(P), segs=14))
        if side < 0:
            o, mine, metal = mirror(o, rig), [mirror(x, rig) for x in mine], [mirror(x, rig) for x in metal]
        outer.append(o)
        rest += mine
        halves.append((h, clasp, metal))
    shell = K.weld(K.join(*outer))
    lin = K.weld(K.join(rest[0], [x for x in rest[1:] if x["mat"] == "toon_drape" and len(x["v"]) == len(rest[0]["v"])][0]))
    rest = [x for x in rest if not (x["mat"] == "toon_drape" and len(x["v"]) == len(outer[0]["v"]))]
    f.as_coat(shell, lin, rest)
    for _, _, metal in halves:
        f.add("gold", metal)
    return halves, shell


def collar(f, h):
    """Falling collar of her left half: stands up behind the neck, falls over the shoulders, long points in front."""
    n = 15
    c = np.linspace(0, 1, n)
    base = h.at(c, 0.)
    base[-1, 0] = 0
    r = unit((base - A(0, .012, 0)) * A(1, 1, 0))
    fr = sstep(.34, 0., c)[:, None]
    up = lerp(.041, .020, fr[:, 0])[:, None] * A(0, 0, 1)
    over = lambda q, lift: h.lay(c, q, lift)[0]
    q1, q2 = lerp(.62, .55, fr[:, 0]), lerp(1.52, 1.86, fr[:, 0] ** 1.4)
    a = over(q1, .0135)
    e = over(q2, .0082)
    e[0] = e[0] + A(.006, 0, -.004)
    for x in (a, e):
        x[-1, 0] = 0
    rows = [base + A(0, 0, -.004) - r * .003, base + up * .55 - r * .001, base + up * .96 + r * .003, base + up * 1.06 + r * .010, base + up * .80 + r * .019, lerp(base + up * .5 + r * .024, a, .55) + A(0, 0, .002), a,
            lerp(a, e, .5), e, e - h.lay(c, q2)[1] * .0050]
    rows[7] = np.maximum(rows[7], -9) + h.lay(c, (q1 + q2) / 2)[1] * .0012
    v = np.concatenate(rows)
    mid = np.tile(np.arange(n) == n - 1, len(rows))
    v[mid, 0] = 0
    fc = grid_faces(n, len(rows))
    fn = face_normals(v, fc)
    k = 7 * (n - 1) + n // 2
    if fn[k] @ h.lay(c[n // 2:n // 2 + 1], np.array([1.2]))[1][0] < 0:
        fc = [q[::-1] for q in fc]
    W = h.cloth.weights(base)
    Wn = f.rig.one("UpperChest")
    w = np.concatenate([W * .5 + Wn * .5 if j < 6 else h.cloth.weights(x) for j, x in enumerate(rows)])
    w[mid] = (w[mid] + f.rig.swap(w[mid])) / 2
    col = np.concatenate([np.tile(rgb(LINING if j < 3 else COAT_DK), (n, 1)) for j in range(len(rows))])
    uv = np.stack([np.tile(c * .24, len(rows)), np.repeat(np.arange(len(rows)) * .012, n)], 1)
    end = tuple(j * n for j in range(len(rows)))
    p = piece(v, fc, "toon_softleather", col, w, ink=.9, resp=.12, uv=uv, smooth=70)
    q = piece(v[list(end)], [tuple(range(len(rows)))], "toon_softleather", COAT_DK, w[list(end)], ink=0, resp=.1)
    if face_normals(q["v"], q["f"])[0][1] > 0:
        K.flip(q)
    P = np.vstack([rows[j][0] for j in (6, 7)] + [rows[8]])
    ids = [6 * n, 7 * n] + [8 * n + i for i in range(n)]
    vv, ff = tube(P + A(0, 0, .0008), .0021, 5, A(0, 0, 1), caps=False)
    t = orient(piece(vv, ff, "toon_metal", GOLD, np.repeat(w[ids], 5, 0), ink=.25, resp=1, smooth=70))
    return [p, q], [t]


def empty_sleeve(f, h):
    """The sleeve nobody is in: flat, two bends, deep cuff with brass lines and buttons."""
    n, m = 15, 12
    P = np.array([(.226, -.024, 1.392), (.262, -.070, 1.345), (.278, -.118, 1.255), (.284, -.144, 1.15), (.296, -.157, 1.05), (.311, -.167, .95), (.321, -.175, .872)]) * A(1, -1, 1)
    P = resample(spline(P, 8), n)
    t = np.linspace(0, 1, n)
    out = unit(A(.74, .67, 0))                       # flat side: away from the coat
    T, S, M = frames(P, out)
    r = np.interp(t, [0, .10, .30, .62, .74, .745, .86, 1], [.036, .049, .0520, .049, .0475, .0585, .0620, .0660])
    sq = np.interp(t, [0, .2, .5, 1], [.72, .50, .42, .50])
    a = 2 * np.pi * np.arange(m) / m
    k2 = np.stack([np.repeat(t * .54, m), np.tile(np.degrees((a + np.pi) % (2 * np.pi) - np.pi) * .0009, n)], 1)
    d, cr = K.folds(k2, [((.09, -.04), (.17, .05), .012, .0060), ((.16, .06), (.25, -.03), .012, .0070), ((.20, -.06), (.27, .03), .011, .0060), ((.30, .05), (.37, -.05), .011, .0050), ((.05, .05), (.12, -.05), .011, .0045)])
    d = d.reshape(n, m) * np.where(t < .74, 1, 0)[:, None]
    rings = [P[i] + S[i] * ((r[i] + d[i]) * np.cos(a))[:, None] + M[i] * ((r[i] * sq[i] + d[i]) * np.sin(a))[:, None] for i in range(n)]
    for up, k in ((.000, .90), (.030, .84), (.060, .70)):                                 # inside of the cuff
        rings.append(P[-1] - T[-1] * up + S[-1] * (r[-1] * k * np.cos(a))[:, None] + M[-1] * (r[-1] * k * sq[-1] * np.sin(a))[:, None])
    v = np.concatenate(rings)
    nr = len(rings)
    fc = [q[::-1] for q in grid_faces(m, nr, True)] + [tuple((nr - 1) * m + i for i in range(m))[::-1]]
    if (face_normals(v, fc[:m * 5]) * (np.array([v[list(q)].mean(0) for q in fc[:m * 5]]) - np.repeat(P[:5] + np.diff(P[:6], axis=0) / 2, m, 0))).sum() < 0:
        fc = [q[::-1] for q in fc]
    tt = np.append(np.repeat(t, m), np.full(3 * m, 1.))
    i_ = np.repeat(np.arange(nr), m)
    col = np.where((i_ >= n)[:, None], rgb(LINING_DK), np.where((tt > .742)[:, None], rgb(COAT_DK), rgb(COAT)))
    rig = f.rig
    top = h.cloth.weights(P[:1])
    k = sstep(0, .28, tt)[:, None]
    W = top * (1 - k) + rig.chain(["coat_sleeve_l_1", "coat_sleeve_l_2"], np.clip((tt - .05) / .95, 0, 1) * 2) * k
    uv = np.stack([np.tile(np.abs(a - np.pi) * .05, nr), tt * .55], 1)
    cre = np.append(.4 * cr, np.zeros(3 * m))
    p = piece(v, fc, "toon_softleather", col, W, ink=1, resp=.55 * sstep(.1, .25, tt) * sstep(.76, .72, tt), uv=uv, crease=cre, smooth=70)
    metal = []
    for i in (11, 14):
        ring = np.vstack([rings[i], rings[i][:1]])
        vv, ff = tube(ring + (T[i] * .003 if i == 11 else -T[i] * .002), .0022, 5, T[i], caps=False)
        metal.append(orient(piece(vv, ff, "toon_metal", GOLD, W[i * m:i * m + 1], ink=.25, resp=1)))
    for i, q in ((11.6, 0), (12.5, 0), (13.4, 0)):
        j = int(i)
        g = i - j
        c = lerp(P[j], P[j + 1], g) + S[j] * lerp(r[j], r[j + 1], g) * .30
        b = c + M[j] * lerp(r[j] * sq[j], r[j + 1] * sq[j + 1], g) * .96
        metal.append(button(b, M[j], .0070, W[j * m:j * m + 1], segs=10))
    vv, ff = tube(np.array([rings[0][i] for i in list(range(m)) + [0]]) + T[0] * .012, .0026, 4, T[0], caps=False)
    return [p], metal


def chain(f, halves, front):
    """Two rows of links from clasp to clasp: they hold the coat."""
    (a, na, wa), (b, nb, wb) = halves[0][1], halves[1][1]
    for sag, lift in ((.050, .007), (.078, .009)):
        t = np.linspace(0, 1, 45)
        P = lerp(a + na * .008, b + nb * .008, t[:, None]) - A(0, 0, 1) * (sag * 4 * t * (1 - t))[:, None]
        for i in range(len(P)):
            h, n = front.hit(A(P[i][0], -1, P[i][2]), A(0, 1, 0))
            n = n * np.sign(-n[1])
            P[i] = P[i] + A(0, 1, 0) * min(0, (h[1] + n[1] * lift) - P[i][1]) if P[i][1] > h[1] - lift else P[i] + A(0, 1, 0) * ((h[1] - lift - P[i][1]) * np.sin(np.pi * t[i]) ** .5)
        r = .0017 + .0013 * (np.arange(45) % 2)
        v, q = tube(P, r, 4, (0, -1, .3))
        W = lerp(np.repeat(wa, 45, 0), np.repeat(wb, 45, 0), t[:, None])
        f.add("gold", orient(piece(v, q, "toon_metal", mix(GOLD, BRASS_DK, .5 * (np.repeat(np.arange(45), 4) % 2)), np.repeat(W, 4, 0), ink=.3, resp=1)))


# ================================================================== clothes below the coat
def boot_cuff(f):
    """Red turned-over top of the boot: higher in front, thick edge, brass line, pull strap."""
    m = 24
    a = 2 * np.pi * np.arange(m) / m
    top = .418 + .016 * np.cos(a) - .010 * np.cos(2 * a)
    low = .338 - .012 * np.cos(a)
    rows = [(.0585, low - .012, LINING_DK), (.0665, low + .004, LINING_DK), (.0715, low, LINING), (.0735, lerp(low, top, .35), LINING), (.0790, lerp(low, top, .8), LINING), (.0810, top, LINING), (.0785, top + .0035, LINING),
            (.0735, top - .004, LINING_DK), (.0640, lerp(low, top, .55), LINING_DK)]
    v = np.concatenate([np.stack([.0935 + r * np.sin(a), .016 - r * 1.12 * np.cos(a), z], 1) for r, z, _ in rows])
    fc = [q[::-1] for q in grid_faces(m, len(rows), True)]
    c = np.repeat(np.array([rgb(x) for _, _, x in rows]), m, 0)
    W = f.rig.one("LeftLowerLeg")
    p = piece(v, fc, "toon_leather", c, W, ink=.9, resp=.55, smooth=60, uv=np.stack([np.tile(np.abs(a - np.pi) * .07, len(rows)), v[:, 2]], 1))
    i = 2 * m
    ring = np.vstack([v[i:i + m], v[i:i + 1]]) + A(0, 0, .010)
    ring = ring + unit((ring - A(.0935, .016, 0)) * A(1, 1, 0)) * .0012
    vv, ff = tube(ring, .0017, 5, (0, 0, 1), caps=False)
    g = orient(piece(vv, ff, "toon_metal", GOLD, W, ink=.2, resp=1))
    b = button(A(.0935 + .0775 * .98, .016, .378), A(1, 0, .1), .0075, W)
    return [both(x, f.rig) for x in (p, g, b)]


def spyglass(f, C):
    """Brass spyglass in two leather straps on her right thigh. Built on the left leg, mirrored."""
    rig, out = f.rig, []
    n = 18
    a = 2 * np.pi * np.arange(n) / n

    def ring(z):
        o = A(.0865, .0, z)
        d = np.stack([np.sin(a), -np.cos(a), 0 * a], 1)
        h = [C.tree.ray_cast(tuple(o), tuple(x)) for x in d]
        r = np.array([np.linalg.norm(np.array(k[0]) - o) if k[0] is not None else .08 for k in h])
        return o, d, np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
    for z in (.775, .690):
        P, w = [], .021
        for dz, lift in ((-.5, .0), (-.42, .0035), (.42, .0035), (.5, .0)):
            o, d, r = ring(z + dz * w)
            P.append(o + d * (r + lift)[:, None] - A(0, 0, .010) * d[:, :1])
        v = np.concatenate(P)
        out.append(orient(piece(v, grid_faces(n, 4, True), "toon_leather", LEATHER, rig.one("LeftUpperLeg"), ink=.7, resp=.8, smooth=40, uv=np.stack([np.tile(np.abs(a - np.pi) * .08, 4), v[:, 2]], 1))))
        k = 2
        q, e = (P[1][k] + P[2][k]) / 2, unit(d[k])
        out += buckle_at(rig, frame(q, e), .024, .028, GOLD, lambda x: np.repeat(rig.one("LeftUpperLeg"), len(x), 0), bar=.003, depth=.0035, prong=False)
    o, d, r = ring(.73)
    k = 5
    c = o + unit(d[k] + d[k - 1]) * (r[k] + .0215)
    W = rig.one("LeftUpperLeg")
    for prof, mat, col in (([(0, -.098), (.0140, -.098), (.0165, -.092), (.0165, -.078), (.0150, -.074)], "toon_metal", GOLD), ([(.0150, -.074), (.0155, .030)], "toon_leather", "#5b3526"),
                           ([(.0155, .030), (.0180, .034), (.0180, .042), (.0135, .046), (.0135, .074), (.0158, .078), (.0158, .090), (.0110, .094), (0, .090)], "toon_metal", GOLD)):
        v, q = lathe(prof, 10, frame(c, (.02, 0, 1), (0, -1, 0)))
        out.append(orient(piece(v, q, mat, col, W, ink=.6, resp=1, smooth=45)))
    for z in (.040, -.045):
        v, q = lathe([(.0160, -.009), (.0190, -.008), (.0190, .008), (.0160, .009)], 10, frame(c + A(0, 0, z), (.02, 0, 1), (0, -1, 0)))
        out.append(orient(piece(v, q, "toon_leather", LEATHER, W, ink=.5, resp=.8, smooth=45)))
    f.add("gear", [mirror(x, rig) for x in out])


def clothes(f):
    rig = f.rig
    tr = N.trousers(f, TROUSER, loose=1.02)
    for p in (tr[0], tr[-1]):                         # calm cloth at the groin: small folds turn into shards there
        p["resp"] *= 1 - .85 * gauss(p["v"][:, 2] - .875, .075)
    f.add("wear", tr)
    f.add("wear", N.strap(f, Cloth(tr[:1]), [(.20, .0, .90), (.19, .0, .72), (.16, .0, .52), (.155, .0, .43)], .011, OXBLOOD, n=20, thick=.0012, mat="toon_softleather", sym=True, resp=.1))
    f.add("body", [rewind(p) for p in N.boots(f, BOOT, straps=2, cap=True, metal=GOLD, studs=True)], boot_cuff(f))
    f.add("body", [rewind(p) for p in N.hands(f, "glove", GLOVE, plate=False)])
    f.add("body", N.arm_tube(f, [(.915, .0325), (.920, .0375), (.945, .0375), (.950, .0325)], "toon_leather", "#5a3a30", 14))

    class Fine(Shell):
        CF, CA, CB = 9, 6, 7
    sh = Fine(f, .1, .006, 1.024, crease=.9)
    body = sh.body(col=SHIRT, resp=.55)
    sl = sh.sleeve("shirt", SHIRT, fold=1.15, resp=.95)
    f.add("wear", body, sl, N.cuff(f, "band", SHIRT_LT))
    f.add("wear", N.arm_tube(f, [(.882, .0375), (.886, .0425), (.892, .0425), (.896, .0405)], "toon_softleather", GREEN, 14))
    # sleeve garters
    f.add("gear", N.arm_tube(f, [(.395, .0520), (.400, .0585), (.432, .0585), (.437, .0520)], "toon_leather", LEATHER, 16))
    arm = N.Arm()
    p, T, fr, up = arm.at(.416)
    f.add("gear", [both(x, rig) for x in buckle_at(rig, frame(p + unit(fr + up * .5) * .0590, unit(fr + up * .5), T), .020, .026, GOLD, lambda q: np.repeat(N.arm_w(rig, p[None]), len(q), 0), bar=.0025, depth=.003)])
    # standing collar: thick, brass edge, closed with a clasp
    prof = [(0, -.002), (.0035, .012), (.0040, .034), (.0030, .0425), (-.001, .0435), (-.0045, .039), (-.0060, .010)]
    f.add("wear", sh.collar(prof, col=SHIRT_LT, resp=.1))
    C = sh.cloth
    base = np.array([sh.v[sh.idx(i, sh.nr - 1)] for i in range(sh.nc)])
    r = unit((base - A(0, .010, 0)) * A(1, 1, 0))
    W = sh.w[[sh.idx(i, sh.nr - 1) for i in range(sh.nc)]] * .65 + rig.one("Neck") * .35
    for u, o, rad, col, mat in ((.0345, .0052, .0019, GOLD, "toon_metal"), (.0075, .0046, .0016, GREEN, "toon_softleather")):
        P = base + r * o + A(0, 0, u)
        P[0, 0] = P[-1, 0] = 0
        vv, ff = tube(P, rad, 5, (0, 0, 1), caps=False)
        f.add("gear", both(orient(piece(vv, ff, mat, col, np.repeat(W, 5, 0), ink=.2, resp=1)), rig))
    o = base[0] + A(0, -.0060, .021)
    f.add("gear", button(o, A(0, -1, .12), .0098, W[:1], segs=14))
    f.add("gear", piece(*lathe([(.0045, .0035), (.0038, .0062), (0, .0072)], 10, frame(o, A(0, -1, .12))), "toon_crystal", "#2f8f9a", W[:1], ink=0, resp=1))
    # double-breasted front: a panel with a green edge, two rows of five buttons
    L = [(-.071, 1.392), (-.066, 1.32), (-.060, 1.24), (-.050, 1.16), (-.046, 1.078)]
    f.add("wear", N.patch(f, C, L, [(-x, z) for x, z in L], 13, 11, lift=.0016, thick=.0034, col=SHIRT_LT, resp=.25, trim=GREEN))
    f.add("wear", [x for z in (1.335, 1.275, 1.215, 1.155) for x in N.strap(f, C, [(-.046, -.14, z + .002), (0, -.15, z - .003), (.046, -.14, z + .002)], .0016, SHIRT_DK, n=12, thick=.0006, mat="toon_softleather", lift=.0046, resp=.1)])
    for x, z in ((.0515, 1.365), (.0480, 1.305), (.0440, 1.245), (.0390, 1.185), (.0355, 1.125)):
        h, n = C.hit(A(x, -1, z), A(0, 1, 0))
        f.add("gear", both(button(h + n * .0048, n, .0086, C.weights(h)), rig))
    spyglass(f, Cloth(tr[:1]))
    # belt, sash, pouch, watch chain
    f.add("gear", N.belt(f, C, 1.055, .052, OXBLOOD, mat="toon_softleather", buckle=None, thick=.0050)[0])
    b, at = N.belt(f, C, 1.040, .034, LEATHER, a_b=0, lift=.0068, size=1.65, buckle=GOLD, n=36)
    f.add("gear", b)
    for d in (28, 36, 44, -24, -32, -40):
        o, n, w = at(d)
        f.add("gear", KG.stud(o, n, .0034, BRASS_DK, w, segs=7))
    f.add("gear", N.hang(f, at, -66, (.054, .066, .028), LEATHER_DK, trim=GOLD))
    o0, n0, w0 = at(-20, .003)
    o1, n1, w1 = at(-52, .003)
    t = np.linspace(0, 1, 25)[:, None]
    P = lerp(o0, o1, t) + unit(lerp(n0, n1, t)) * (.006 + .012 * np.sin(np.pi * t)) - A(0, 0, 1) * .052 * np.sin(np.pi * t) ** .9
    vv, ff = tube(P, .0015 + .0011 * (np.arange(25) % 2), 5, n0)
    f.add("gear", orient(piece(vv, ff, "toon_metal", GOLD, w0, ink=.3, resp=1)))
    return sh


# ================================================================== hair
def braid_path(fig, covers):
    """From the nape over her left shoulder down the front, pushed out of everything it lies on."""
    P = resample(spline(np.array([(.020, .112, 1.566), (.058, .104, 1.540), (.098, .066, 1.512), (.121, .010, 1.497), (.126, -.050, 1.468), (.117, -.103, 1.406), (.103, -.137, 1.320),
                                  (.090, -.145, 1.250), (.084, -.140, 1.195), (.080, -.134, 1.158)]), 10), 90)
    t = np.linspace(0, 1, 90)
    r = np.interp(t, [0, .06, .25, .8, 1], [.0200, .0235, .0235, .0180, .0140])
    C = Cloth(covers)
    for _ in range(6):
        for i in range(8, 90):
            h, n = C.near(P[i])
            d = P[i] - h
            L = np.linalg.norm(d)
            n = n * np.sign(n @ (P[i] - A(.02, .0, P[i][2] - .05)))
            inside = d @ n < 0
            need = r[i] * .80
            if inside:
                P[i] = h + n * need
            elif L < need:
                P[i] = h + unit(d) * need if L > 1e-5 else h + n * need
        for _ in range(3):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P, r, t


def braid(f, covers):
    """Plait of three strands that really cross."""
    P, r, t = braid_path(f, covers)
    rig = f.rig
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    # outward direction along the path: away from neck and trunk, carried along without twisting
    out_ = unit(P - np.stack([0 * t + .0, 0 * t + .01, np.minimum(P[:, 2] - .03, 1.40)], 1))
    for _ in range(8):
        out_[1:-1] = unit(out_[:-2] + 2 * out_[1:-1] + out_[2:])
    T, S, M = frames(P, out_)
    n, m = 80, 9
    u = np.linspace(0, 1, n)
    g = lambda X: np.stack([np.interp(u, t, X[:, k]) for k in range(3)], 1)
    Pn, Sn, Mn, rn, Ln = g(P), unit(g(S)), unit(g(M)), np.interp(u, t, r), np.interp(u, t, L)
    ph = 2 * np.pi * Ln / .098
    names = ["braid_1", "braid_2", "braid_3", "braid_4"]
    for k in range(3):
        q = ph + k * 2 * np.pi / 3
        c = Pn + Sn * (rn * .56 * np.sin(q))[:, None] + Mn * (rn * .30 * np.sin(2 * q))[:, None]
        th, sd, nn = frames(c, Mn)
        a = 2 * np.pi * np.arange(m) / m
        fade = np.minimum(1, np.minimum(sstep(-.02, .05, u) + .35, 1))
        v = (c[:, None] + sd[:, None] * (np.cos(a)[None, :, None] * (rn * .56 * fade)[:, None, None]) + nn[:, None] * (np.sin(a)[None, :, None] * (rn * .44 * fade)[:, None, None])).reshape(-1, 3)
        rn_ = unit((sd[:, None] * (np.cos(a) / .56)[None, :, None] + nn[:, None] * (np.sin(a) / .44)[None, :, None]).reshape(-1, 3))
        h = ((v - np.repeat(Pn, m, 0)) * np.repeat(Mn, m, 0)).sum(1) / np.repeat(rn, m)
        edge = np.tile(np.abs(np.cos(a)), n)
        col = mix(mix(HAIR[1], HAIR[2], .30 + .45 * sstep(-.8, .9, h)), HAIR[0], .55 * edge ** 6)
        col = lerp(col, rgb(HAIR[1]), (.35 * sstep(.10, 0, np.repeat(u, m)))[:, None])
        uv = np.stack([700 + k * 3 + .5 + .46 * np.tile(np.cos(a), n), 0 * h], 1)
        lv = np.repeat(Ln, m)
        k0, k1 = sstep(.02, .13, lv)[:, None], sstep(.10, .20, lv)[:, None]
        W = (rig.one("Head") * (1 - k0) + rig.one("UpperChest") * k0) * (1 - k1) + rig.chain(names, np.clip((lv - .14) / (L[-1] - .14), 0, 1) * 4) * k1
        f.add("hair", orient(piece(v, [x[::-1] for x in grid_faces(m, n, True)], "toon_hair_pale", col, W, ink=.6, uv=uv, nrm=rn_, nk=.85, ao=.52 + .48 * sstep(-.55, .45, h))))      # drawn occlusion: rays give patches where strands cross
    # tie: oxblood ribbon between two brass rings, loose brush of hair below
    w = rig.one("braid_4")
    e, d, s_, o_ = P[-1], unit(P[-1] - P[-4]), S[-1], M[-1]
    R = frame(e, d, o_)
    f.add("gold", piece(*lathe([(.0135, -.004), (.0165, -.002), (.0165, .004), (.0135, .006)], 12, R), "toon_metal", GOLD, w, ink=.4, resp=1))
    f.add("gold", piece(*lathe([(.0125, .018), (.0150, .020), (.0150, .025), (.0120, .027)], 12, R), "toon_metal", GOLD, w, ink=.4, resp=1))
    f.add("wear", piece(*lathe([(.0120, .004), (.0142, .006), (.0142, .017), (.0120, .020)], 12, R), "toon_softleather", LINING, w, ink=.4, resp=.1))
    for sg, L_ in ((1, .070), (-1, .088)):
        Q = np.array([e + d * .012 + o_ * .012, e + d * .020 + o_ * .019 + s_ * sg * .012, e + d * .048 + o_ * .016 + s_ * sg * .017, e + d * L_ + o_ * .010 + s_ * sg * .024])
        Q = resample(spline(Q, 6), 8)
        vv, ff = strip(Q, np.array([.003, .005, .006, .0065, .007, .007, .0075, .008]), o_, 0, .0014)
        f.add("wear", orient(piece(vv, ff, "toon_softleather", LINING, w, ink=.5, resp=.2, smooth=40)))
    return P, e, d, s_, o_, w


# combed hair as one surface: lanes from the hairline to the knot of the braid, (azimuth, z, lift); the first lane is the parting
LEFT = [[(-20, 68, 1), (-22, 94, 5), (-28, 140, 7), (170, 151, 6), (172, 82, 7), (167, -24, 8)], [(0, 66, 1), (3, 94, 7), (16, 142, 10), (160, 149, 8), (168, 82, 8), (166, -25, 9)],
        [(18, 68, 1), (23, 93, 8), (46, 134, 10), (140, 137, 9), (163, 70, 9), (165, -27, 9)], [(35, 65, 1), (41, 87, 8), (66, 119, 10), (124, 117, 9), (154, 52, 9), (164, -30, 9)],
        [(50, 55, 1), (57, 73, 7), (78, 97, 9), (118, 91, 9), (148, 30, 8), (163, -33, 9)], [(61, 40, 1), (69, 54, 6), (88, 72, 8), (120, 63, 9), (146, 10, 8), (162, -37, 8)],
        [(70, 22, 1), (80, 35, 5), (100, 44, 7), (126, 30, 8), (148, -10, 8), (162, -42, 8)], [(80, 19, 1), (91, 30, 7), (108, 30, 8), (130, 8, 8), (150, -24, 7), (162, -47, 8)],
        # close behind the ear down to the nape, so that the end of the face skin never shows
        [(106, 12, 1), (113, 9, 5), (126, -7, 6), (141, -28, 7), (153, -43, 7), (162, -52, 7)], [(108, -42, 1), (116, -47, 0), (129, -52, -1), (143, -56, 2), (154, -58, 5), (162, -58, 6)]]
RIGHT = [LEFT[0], [(-35, 63, 1), (-41, 85, 8), (-64, 126, 11), (-150, 129, 10), (-176, 64, 10), (-193, -26, 9)], [(-50, 55, 1), (-57, 73, 7), (-80, 99, 9), (-128, 95, 10), (-160, 36, 10), (-192, -30, 10)],
         [(-61, 40, 1), (-69, 54, 6), (-90, 72, 8), (-126, 63, 9), (-156, 12, 9), (-191, -34, 10)], [(-70, 22, 1), (-80, 34, 5), (-102, 42, 7), (-132, 30, 9), (-158, -8, 9), (-190, -39, 10)],
         [(-80, 19, 1), (-91, 28, 7), (-108, 29, 8), (-136, 7, 8), (-164, -24, 8), (-190, -45, 9)], [(-104, 13, 1), (-112, 10, 6), (-129, -8, 7), (-151, -30, 7), (-172, -45, 8), (-190, -50, 8)],
         [(-108, -42, 1), (-116, -47, 0), (-133, -52, 0), (-154, -56, 2), (-175, -57, 6), (-190, -55, 7)]]


def on_skull(c, a, z, lift=0.):
    """Point on the skin of head and neck itself, not on the form of the hair."""
    F, w = c.F, abs((a + 180) % 360 - 180)
    x, f = F.Form.section(np.array([float(z)]))
    deg = np.degrees(F.Form.PHI)
    p = A(np.interp(w, deg, x[0]) * (1 if (a + 180) % 360 >= 180 else -1), np.interp(w, deg, f[0]), z)
    return p + c.normal(p) * lift


def combed(c, lanes, n, R, nv=13):
    """Sheet of n locks that lie side by side without a gap, each one rounded, with fine points at the hairline."""
    paths = []
    for L in lanes:
        q = np.array(L, float)
        P = c.at(q[:, 0], q[:, 1], q[:, 2])
        P[0] = on_skull(c, q[0, 0], q[0, 1], .8)
        paths.append(resample(spline(P, 8), 41))
    G = np.array(paths)                                                # lanes x 41 x 3
    k = np.linspace(0, 1, 41)
    fine = np.stack([spline(G[:, i], 10) for i in range(41)], 1)        # across
    w = R.rand(n) ** 1.6 * 1.9 + .42
    edge = np.concatenate([[0], np.cumsum(w)]) / w.sum() * (len(fine) - 1)
    v_ = np.linspace(0, 1, nv) ** 1.25
    at = lambda u, v: np.stack([np.interp(u, np.arange(len(fine)), [np.interp(v, k, fine[j][:, a]) for j in range(len(fine))]) for a in range(3)], -1)
    x = np.array([0, .2, .5, .8, 1.])
    for i in range(n):
        tone, hi = .34 * (R.rand() - .5) + (.10 if i % 2 else 0), 2.2 + 2.6 * np.clip(w[i], .4, 1.6) * (.7 + .5 * R.rand())
        P = np.array([at(lerp(edge[i], edge[i + 1], x), v) for v in v_])
        nr = c.normal(P)
        up = np.minimum(1, v_ / .22) ** .7
        bulge = np.array([0, .72, 1, .72, 0])
        P = P + nr * (up[:, None] * bulge[None] * hi - (1 - bulge[None]) * 1.1 * up[:, None])[..., None]
        P[0] += (np.array([.0, -.35, -1, -.5, .0]) * (1.5 + 4 * R.rand()))[:, None] * A(0, 0, 1)      # points at the hairline
        P[0] = P[0] - nr[0] * .6
        v = P.reshape(-1, 3)
        fc = grid_faces(5, nv)
        vn = face_normals(v, fc)
        if (vn * np.array([nr.reshape(-1, 3)[list(q)].mean(0) for q in fc])).sum() < 0:
            fc = [q[::-1] for q in fc]
        W = c.F.world(v)
        tt, xx = np.repeat(v_, 5), np.tile(np.abs(x - .5) * 2, nv)
        col = mix(mix(HAIR[1], HAIR[2], np.clip(.55 + tone + .45 * sstep(0, .3, tt), 0, 1)), HAIR[3], np.clip(.22 + tone - .25 * xx, 0, 1))
        col = col + (rgb(HAIR[0]) - col) * np.clip(.72 * xx ** 4 * sstep(.0, .10, tt) + .35 * sstep(.90, 1, tt), 0, 1)[:, None]
        c.L.count += 1
        uv = np.stack([c.L.count + np.tile(x * .9 + .05, nv), c.H.ring_v(v)], 1)
        nn = unit(c.H.to_world_dir(c.normal(v)))
        c.put(piece(W, [q[::-1] for q in fc], "toon_hair", col, c.fig.rig.one("Head"), ink=.55, uv=uv, nrm=nn, nk=.45, ao=None, smooth=180))


def hair(f, br):
    c = Coif(f, HAIR, "toon_hair_pale", vol=.945)
    c.cap([(0, 70), (20, 69), (38, 64), (54, 51), (68, 27), (80, 16), (98, 2), (114, -40), (126, -74), (145, -84), (180, -88)], col=HAIR[1], lift=1.4, cols=17, rows=9)
    R = np.random.RandomState(11)
    combed(c, LEFT, 12, R)
    combed(c, RIGHT, 10, R)

    def L(pts, w, tone=.3, **kw):
        c.lock(pts, w, **{**dict(thick=5, segs=11, root=.05, belly=.40, tone=tone, ink=.30), **kw})
    # single locks on top: they break the rows and lift the silhouette
    L([(27, 72, 2), (33, 90, 10), (58, 126, 14), (130, 127, 12), (160, 58, 12), (165, -26, 10)], 19, .10)
    L([(57, 52, 1), (64, 64, 9), (84, 84, 13), (120, 77, 12), (148, 16, 11), (163, -34, 10)], 18, .48)
    L([(80, 26, 2), (92, 30, 9), (110, 27, 11), (132, 12, 11), (150, -22, 10), (163, -44, 9)], 15, .20)
    L([(-43, 64, 1), (-49, 80, 10), (-72, 113, 14), (-140, 112, 13), (-170, 48, 13), (-193, -28, 11)], 20, .46)
    L([(-66, 36, 1), (-76, 48, 9), (-96, 58, 12), (-130, 46, 12), (-160, -2, 12), (-191, -38, 11)], 17, .14)
    # strands that came loose
    wisps(c, [([(-50, 62, -2), (-57, 50, 7), (-64, 30, 11), (-70, 0, 13), (-70, -30, 12), (-62, -66, 11), (-58, -92, 15)], 16), ([(-57, 50, -2), (-63, 38, 7), (-71, 16, 11), (-74, -6, 13), (-75, -36, 12)], 8),
              ([(53, 58, -2), (60, 45, 7), (67, 24, 11), (72, -10, 13), (71, -44, 11), (64, -78, 13)], 13), ([(60, 46, -2), (68, 32, 7), (74, 8, 11), (78, -14, 12), (77, -40, 12)], 7)], tone=.34)
    # brass ring in each ear
    ear = f.F.ear(f.rig)["v"]
    o = ear[np.argmin(ear[:, 2] - .25 * np.abs(ear[:, 0]))] + A(.0012, 0, .0035)
    a_ = np.linspace(0, 2 * np.pi, 15)
    vv, ff = tube(o + np.stack([0 * a_ + .001, .0066 * np.sin(a_), -.0066 + .0066 * np.cos(a_)], 1), .0011, 5, (1, 0, 0), caps=False)
    f.add("gold", both(orient(piece(vv, ff, "toon_metal", GOLD, f.rig.one("Head"), ink=.25, resp=1)), f.rig))
    # brush at the end of the braid
    P, e, d, s_, o_, w = br
    for i, (x, L_, k) in enumerate(((-.5, .066, .011), (.5, .072, .011), (0, .092, .013), (.1, .060, .012))):
        Q = np.array([e + d * .020, e + d * .040 + s_ * x * .010 + o_ * (.006 if i == 2 else .001), e + d * (.02 + L_ * .7) + s_ * x * .016, e + d * (.02 + L_) + s_ * (x * .006 + .006)])
        Q = resample(spline(Q, 6), 8)
        vv, ff = tube(Q, np.interp(np.linspace(0, 1, 8), [0, .35, 1], [.006, k, .0006]), 6, o_, .7)
        f.add("hair", orient(piece(vv, ff, "toon_hair_pale", mix(HAIR[1], HAIR[3], np.repeat(np.linspace(.1, .8, 8), 6)), w, ink=.7, uv=np.stack([730 + i + .5 + .4 * np.tile(np.cos(2 * np.pi * np.arange(6) / 6), 8), 0 * vv[:, 0]], 1))))
    return c


# ================================================================== trumpet
def trumpet(f):
    """Brass speaking trumpet: mouthpiece, leather grip, three engraved bands, rolled bell, handle, cord with tassel."""
    t = Prop(f, -1, shift=.02, mesh="trumpet", bone="socket_trumpet")
    B, D = GOLD, BRASS_DK
    prof = [(.018, -.152), (.0240, -.156), (.0262, -.150), (.0235, -.141), (.0150, -.128), (.0118, -.112), (.0125, -.060), (.0165, .060), (.0235, .165), (.0345, .262), (.0505, .338), (.0720, .386), (.0935, .410), (.1085, .420), (.1125, .4245),
            (.1105, .4290), (.1060, .4270), (.0900, .4130), (.0690, .3850), (.0470, .3360), (.0300, .2600), (0, .2000)]
    t.turned(prof, "toon_metal", [B] * 15 + [B, D, D, D, "#6d4c1e", "#4a3414", "#35250f"], 20, smooth=50)
    for z, r in ((.128, .0222), (.262, .0358), (.322, .0478)):
        t.turned([(r - .002, z - .010), (r + .0016, z - .0085), (r + .0030, z - .004), (r + .0012, z), (r + .0042, z + .004), (r + .0030, z + .0085), (r - .001, z + .011)], "toon_metal", D, 16)
    z = np.linspace(-.066, .058, 12)
    r = np.interp(z, [-.112, -.06, .06], [.0118, .0125, .0165]) + .0030 + .0011 * (np.arange(12) % 2)
    t.turned([(r[0] - .003, z[0])] + list(zip(r, z)) + [(r[-1] - .003, z[-1])], "toon_leather", "#5b3526", 14, resp=.8, smooth=60)
    for z, r in ((-.072, .0150), (.064, .0200)):
        t.turned([(r - .003, z - .006), (r + .0016, z - .003), (r + .0016, z + .003), (r - .002, z + .006)], "toon_metal", B, 16)
    t.rod([(.018, 0, .070), (.040, 0, .084), (.054, 0, .124), (.052, 0, .170), (.034, 0, .190), (.024, 0, .186)], .0042, "toon_metal", B, n=14)
    # cord and tassel from the handle
    t.rod([(.052, 0, .150), (.060, .012, .120), (.066, .016, .070), (.062, .020, .010), (.060, .020, -.040)], .0030, "toon_softleather", LINING, 6, n=12, resp=.2)
    t.turned([(0, .010), (.006, .008), (.0085, .002), (.0070, -.004), (.0055, -.006)], "toon_metal", B, 10, at=(.060, .020, -.046))
    t.turned([(.0050, -.004), (.0085, -.014), (.0100, -.034), (.0105, -.052), (0, -.050)], "toon_softleather", [LINING, LINING, LINING, LINING_DK, LINING_DK], 10, at=(.060, .020, -.046), smooth=80)
    return t


# ================================================================== figure
CHAINS = {
    "braid": ([(.126, -.030, 1.478), (.112, -.118, 1.380), (.100, -.140, 1.275), (.084, -.138, 1.200), (.080, -.130, 1.090)], "UpperChest", "cape"),
    "coat_side_l": ([(.262, .060, 1.330), (.288, .078, 1.060), (.320, .050, .760), (.345, .020, .450)], "UpperChest", "cape"),
    "coat_side_r": ([(-.262, .060, 1.330), (-.288, .078, 1.060), (-.320, .050, .760), (-.345, .020, .450)], "UpperChest", "cape"),
    "coat_back_l": ([(.100, .145, 1.330), (.105, .150, 1.040), (.115, .200, .750), (.130, .250, .450)], "UpperChest", "cape"),
    "coat_back_r": ([(-.100, .145, 1.330), (-.105, .150, 1.040), (-.115, .200, .750), (-.130, .250, .450)], "UpperChest", "cape"),
    "coat_sleeve_l": ([(.240, .040, 1.370), (.284, .144, 1.150), (.321, .175, .870)], "UpperChest", "cape"),
    "coat_sleeve_r": ([(-.240, .040, 1.370), (-.284, .144, 1.150), (-.321, .175, .870)], "UpperChest", "cape"),
}
BUILD = Build(height=1.81, head=HEAD_SIZE, legs=1.05, shoulder=1.05, chest=(1.04, 1.), waist=(1.02, 1.0), hip=(1.02, 1.), arm=.98, leg=.96, neck=.94, neck_len=1.06, pinch=.62, bust=.55)


def figure():
    f = Captain(BUILD, FACE, CHAINS)
    sh = clothes(f)
    shirt = Cloth([p for p in f.kit.meshes["npc_wear"] if p["mat"] == "toon_softleather" and len(p["v"]) > 300])
    halves, shell = coat(f, shirt)
    chain(f, halves, sh.cloth)
    coats = [p for p in f.kit.meshes["npc_wear"] if p["mesh"] == "coat" and p["ink"].max() > .6]
    br = braid(f, [sh.cloth_piece] + coats)
    hair(f, br)
    trumpet(f)
    return f


# ================================================================== delivery
def under_coat(f):
    """Removes the shirt on shoulders and back that no pose ever shows: it lies below the coat in all of them."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    ps = f.kit.meshes["npc_wear"]
    shell = max((p for p in ps if p.get("mesh") == "coat" and p["mat"] == "toon_drape" and p["ink"].max() > .9), key=lambda p: len(p["v"]))
    rim = rim_of(shell["f"])
    acts = [solve(f, fn, t) for fn, t in ((act_stand, 0), (act_talk, 0), (act_talk, .5), (act_point, .15), (act_point, .8), (act_walk, 0), (act_walk, .5))] + [Act(f).turn(**KITE_RELAXED)]
    trees = [BVHTree.FromPolygons([tuple(x) for x in skinned(f, p, shell["v"], shell["w"])], shell["f"]) for p in acts]
    gone = 0
    for p in ps:
        if p.get("mesh") == "coat" or p["mat"] != "toon_softleather" or len(p["v"]) < 200:
            continue
        hid = p["v"][:, 2] > f.fit.zm(1.30)
        for a, tree in zip(acts, trees):
            X = skinned(f, a, p["v"], p["w"])
            for i in np.nonzero(hid)[0]:
                h = tree.find_nearest(Vector(X[i]), .06)
                d = (Vector(X[i]) - h[0]).dot(h[1]) if h[0] is not None else 1
                hid[i] = d < .022 and not rim & set(shell["f"][h[2]])
        keep = [q for q in p["f"] if not hid[list(q)].all()]
        gone += sum(len(q) - 2 for q in p["f"]) - sum(len(q) - 2 for q in keep)
        p["f"] = keep
    return gone


def rim_of(faces):
    """Vertices on open borders."""
    e = {}
    for q in faces:
        for a, b in zip(q, q[1:] + q[:1]):
            e[tuple(sorted((a, b)))] = e.get(tuple(sorted((a, b))), 0) + 1
    return {i for k, n in e.items() if n == 1 for i in k}


def deliver(f, path, rays=24, keys=True):
    """As npckit.Figure.finish, with her mesh names, the clips and the trumpet as a file of its own."""
    rig, h = f.rig, f.head
    names = rig.names
    fit = f.fit = N.Fit(f.b, names, {n: f.base[n][2] for n in names}, f.kind)
    rest = h.build(rig, h.rest, h.rest_r)
    for p in rest:
        f.kit.add("npc_head", p)
    raw = [p["v"].copy() for p in rest]
    morphs = {}
    for k in (N.KEYS + N.SPEECH if keys else ()):
        if k in ("blink_l", "blink_r"):
            l, r = (N.expression(q, N.MORPH["blink"]) if k[-1] == s_ else q for s_, q in (("l", h.rest), ("r", h.rest_r)))
        else:
            c = N.MORPH.get(k) or h.F.MORPHS[k]
            l, r = N.expression(h.rest, c), N.expression(h.rest_r, c)
        offs = []
        for p, a, q in zip(rest, raw, h.build(rig, l, r)):
            assert len(a) == len(q["v"]), "expression changed the topology"
            d = fit.points(q["v"], p["w"]) - fit.points(a, p["w"])
            offs.append(d if np.abs(d).max() > 1e-6 else None)
        morphs[k] = offs
    used = np.zeros(len(names))
    for ps in f.kit.meshes.values():
        for p in ps:
            p["v"] = fit.points(p["v"], p["w"])
            used = np.maximum(used, p["w"].max(0))
    f.bones = {n: (tuple(fit.one(n, f.base[n][0])), tuple(fit.one(n, f.base[n][1]))) + tuple(f.base[n][2:]) for n in names}
    culled = f.cull() + under_coat(f)
    f.kit.bake_ao(rays=rays, skip=("npc_trumpet",))
    M, new = f.kit.meshes, {}
    for m, ps in M.items():
        for p in ps:
            k = "captain_" + {"npc_gold": "gear"}.get(m, p.get("mesh", m[4:]) if m == "npc_wear" else m[4:])
            new.setdefault(k, []).append(p)
    f.kit.meshes = new
    need = {n for n in names if n[0].isupper()} | {"socket_trumpet"}
    for n, u in zip(names, used):
        while u > 0 and n not in need:
            need.add(n)
            n = f.base[n][2]
    f.bones = {}
    for n in names:
        if n in need:
            r = f.base[n]
            f.bones[n] = (tuple(fit.one(n, r[0])), tuple(fit.one(n, r[1]))) + tuple(r[2:])
    arm = armature("captain_rig", f.bones)
    obs = f.kit.objects(arm, {"captain_head": morphs} if morphs else None)
    K.export(path, obs, arm, morph=bool(morphs))
    assert K.write_face_frame(path) == 1
    return culled, obs, arm


def trumpet_file(path, src, obs):
    """captain_trumpet.glb: the mesh in the space of socket_trumpet, without a skin."""
    import bpy
    g = SH.read_glb(src)
    G = globals_of(g)["socket_trumpet"]
    o = [x for x in obs if x.name == "captain_trumpet"][0]
    me = o.data.copy()
    o2 = bpy.data.objects.new("captain_trumpet_loose", me)
    bpy.context.scene.collection.objects.link(o2)
    o.name, o2.name = "captain_trumpet_worn", "captain_trumpet"
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    nr = np.array([tuple(c.vector) for c in me.corner_normals])
    E = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])                 # Blender -> engine axes
    I = np.linalg.inv(G)
    v = (co.reshape(-1, 3) @ E.T) @ I[:3, :3].T + I[:3, 3]
    me.vertices.foreach_set("co", (v @ E).ravel())
    me.normals_split_custom_set((nr @ E.T @ I[:3, :3].T @ E).tolist())
    bpy.ops.object.select_all(action="DESELECT")
    o2.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_morph=False, export_skins=False, export_vertex_color="NAME",
                              export_vertex_color_name="surf", export_image_format="NONE", export_tangents=False, export_texcoords=True, export_normals=True, export_materials="EXPORT")
    bpy.data.objects.remove(o2)
    o.name = "captain_trumpet"


# ------------------------------------------------------------------ clips
def quat_m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def globals_of(g):
    """Global rest matrices of all named nodes."""
    out = {}

    def go(i, M):
        n = g["nodes"][i]
        m = np.eye(4)
        m[:3, :3] = quat_m(n.get("rotation", (0, 0, 0, 1))) * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        M = M @ m
        out[n["name"]] = M
        for c in n.get("children", []):
            go(c, M)
    for r in g["scenes"][0]["nodes"]:
        go(r, np.eye(4))
    return out


class Act(Pose):
    """Kit pose with feet that leave the floor and the loose parts of her coat."""

    def feet(s, **sides):
        """Left/Right = (x, forward, turn outwards, heel height angle +/toe up -, metres above the floor)."""
        for side, (x, fz, yaw, pitch, up) in sides.items():
            sg = 1 if side == "Left" else -1
            an, toe = s.B[side + "Foot"][0], s.B[side + "Toes"][0]
            Ry = N.axis_rot((0, 1, 0), yaw * sg)
            Rf = Ry @ N.axis_rot((1, 0, 0), pitch)
            T = A(x, an[1] + up, fz)
            piv = toe - an if pitch > 0 else A(0, -an[1], -.05)
            T = T + Ry @ piv - Rf @ piv
            R2 = s._limb(side + "UpperLeg", side + "LowerLeg", side + "Foot", T, Ry @ A(0, 0, 1) + A(0, .1, 0), A(1., 0, 0))
            s.q[side + "Foot"] = R2.T @ Rf
            s.q[side + "Toes"] = N.axis_rot((1, 0, 0), -max(pitch, 0) * .9)
        return s

    def upright(s, k=1.):
        """Coat, sleeves and braid hang down although the chest leans. k: share of the lean that is taken back."""
        R = s.glob("UpperChest")[0]
        ax = N.blend(R.T, 1)
        tw = np.arctan2(R[0, 2], R[2, 2])                 # the turn about the vertical stays
        Y = N.axis_rot((0, 1, 0), np.degrees(tw))
        back = R.T @ Y
        for n in ("coat_side_l_1", "coat_side_r_1", "coat_back_l_1", "coat_back_r_1", "coat_sleeve_l_1", "coat_sleeve_r_1", "braid_1"):
            s.q[n] = N.blend(back, k * (.5 if n == "braid_1" else 1)) @ s.q[n]
        return s


# left hand at the side of the belt: place, elbow, fingers, thumb, curl
REST_HAND = (("Hips", (.168, .098, 1.034)), (1, -.50, -.05), (-.50, -.80, .12), (-.42, .40, .80), (24, 34, 20, 6))


def hold(p, **kw):
    """Right hand with the trumpet upright before her shoulder; left hand resting on the belt."""
    o = {**dict(rx=-.222, rf=.215, rz=1.085, lean=.0, left=True), **kw}
    p.arm("Right", p.spot("Chest", (o["rx"], o["rf"], o["rz"])), A(-1, -.75, .05), A(.50, .10, .85), A(-.43 + o["lean"], .90, .02), "grip")
    if o["left"]:
        side_hand(p, "Left", REST_HAND[0], REST_HAND[1], REST_HAND[2], REST_HAND[3], REST_HAND[4])


def breeze(p, t, k=1.):
    """Light wind on deck from her right: the coat opens on her left side and swings a little."""
    b, c = np.sin(2 * np.pi * t), np.sin(2 * np.pi * t - 1.)
    p.turn(coat_side_l_1=(1.2 * k, 0, (2.6 + .8 * b) * k), coat_side_l_2=(1.0 * b * k, 0, (3.4 + 1.2 * b) * k), coat_side_l_3=(-1.5 * k, 0, (4.0 + 2. * c) * k),
           coat_back_l_1=(.8 * k, 0, (1.4 + .5 * b) * k), coat_back_l_2=(1.0 * b * k, 0, (2.2 + .9 * b) * k), coat_back_l_3=((1 + c) * k, 0, (3.0 + 1.6 * c) * k),
           coat_back_r_2=(1.0 * b * k, 0, (1.2 + .6 * b) * k), coat_back_r_3=((1 + c) * k, 0, (1.8 + 1.2 * c) * k), coat_side_r_2=(.6 * b * k, 0, -.6 * k), coat_side_r_3=(.8 * c * k, 0, (.8 * c) * k),
           coat_sleeve_l_1=(0, 0, (1.6 + .6 * b) * k), coat_sleeve_l_2=(0, 0, (3.0 + 1.5 * c) * k), coat_sleeve_r_2=(0, 0, (.8 + .8 * c) * k), braid_3=(0, 0, .8 * b * k), braid_4=(0, 0, (1.5 + 1.5 * c) * k))


def act_stand(p, t):
    b = np.sin(2 * np.pi * t)
    p.shift = A(.030, -.012 - .0015 * b, 0)
    p.turn(Hips=(0, -6, 4), Spine=(-2 - .5 * b, 2, -3), Chest=(-2 - .7 * b, 2, -2), UpperChest=(-1, 2, -1), Neck=(2 + .4 * b, 2, 0), Head=(-2 + .6 * b, 6 + 1.5 * np.sin(2 * np.pi * t + 1), -2), LeftShoulder=(0, 0, .8 * b), RightShoulder=(0, 0, -.8 * b))
    p.feet(Left=(.10, .0, 12, 0, 0), Right=(-.13, .07, 26, 0, 0))
    hold(p)
    breeze(p, t)


def act_talk(p, t):
    """Explains: the open hand goes out on the stressed word, comes back, the head goes along."""
    w = 2 * np.pi * t
    a, b = .5 - .5 * np.cos(w), np.sin(2 * w)
    p.shift = A(.022, -.012, .008 * a)
    p.turn(Hips=(0, -5, 3), Spine=(-1 + 1.5 * a, 2 + 2 * a, -2), Chest=(-1 + a, 2 + 2 * a, -2), UpperChest=(0, 2 + a, -1), Neck=(2 + b, 2, 0), Head=(-2 + 2.5 * b + 2 * a, 2 + 6 * a, -3 + 4 * a), LeftShoulder=(0, 0, 3 * a))
    p.feet(Left=(.10, .0, 12, 0, 0), Right=(-.13, .07, 26, 0, 0))
    hold(p, left=False, lean=-.04 * a, rz=1.085 + .012 * b)
    T = p.spot("Chest", (.235 + .085 * a, .300 + .045 * a + .012 * b, 1.170 + .050 * a + .018 * b))
    p.arm("Left", T, A(1, -.80, .05), A(.30 + .35 * a, .30 + .10 * b, .90), A(.90, .28 + .1 * a, -.30), (6, 10 + 6 * b, 6, 2))
    breeze(p, t)


def act_point(p, t):
    """From the stand to the place on the map: arm out, one finger, the eyes follow. Last third: held."""
    k = float(sstep(0, .30, t))
    o = float(gauss(t - .30, .07)) * .06
    b = np.sin(2 * np.pi * t) * .5
    p.shift = A(lerp(.030, .045, k), -.012, .022 * k)
    p.turn(Hips=(0, lerp(-6, 4, k), lerp(4, 3, k)), Spine=(lerp(-2, 1, k), lerp(2, 4, k), -3), Chest=(lerp(-2, 0, k) - b, lerp(2, 5, k), -2), UpperChest=(-1, lerp(2, 5, k), -1), Neck=(2, lerp(2, 5, k), 0), Head=(lerp(-2, 1, k), lerp(6, 14, k), -2),
           LeftShoulder=(0, -6 * k, 2 * k))
    p.feet(Left=(.10, .0, 12, 0, 0), Right=(-.13, .07, 26, 0, 0))
    hold(p, left=False, lean=-.06 * k)
    S = p.glob("LeftUpperArm")[1]
    q0 = p.spot("Hips", REST_HAND[0][1])
    d = unit(A(.50, -.27 + o, .85))                # a little down, to the chart table: the shoulder of the coat stays closed
    end = S + d * .54
    mid = S + A(.16, -.16, .30)
    T = lerp(lerp(q0, mid, k), lerp(mid, end, k), k)
    fi = unit(lerp(A(*REST_HAND[2]), d + A(0, .02, 0), sstep(.1, .9, k)))
    th = unit(lerp(A(*REST_HAND[3]), A(-.25, .95, .1), k))
    c = [lerp(x, y, k) for x, y in zip(REST_HAND[4], (82, 96, 52, 46))]
    p.arm("Left", T, unit(lerp(A(1, -.2, -.45), A(.75, -.9, -.1), k)), fi, th, c)
    ax = np.cross(N.g3(RG.H_D), -N.g3(RG.H_B))
    for j, n in enumerate(("Proximal", "Intermediate", "Distal")):
        p.q["LeftIndex" + n] = N.axis_rot(ax, lerp(REST_HAND[4][j], (2, 4, 3)[j], k))
    breeze(p, 0.)


def act_walk(p, t):
    """Walking on the spot: a stride of 1.3 m in 1.1 s, trumpet carried low, coat behind the legs."""
    w = 2 * np.pi * t
    s_, c_ = np.sin(w), np.cos(w)
    p.shift = A(.014 * s_, -.030 - .014 * np.cos(2 * w), 0)

    def foot(u):
        u = u % 1
        if u < .60:                                           # on the floor, moving back
            k = u / .60
            return lerp(.30, -.33, k), float(np.interp(k, [0, .14, .62, 1], [-16, 0, 0, 34])), 0.
        k = (u - .60) / .40
        return lerp(-.33, .30, float(sstep(-.1, 1.05, k))), float(np.interp(k, [0, .35, .8, 1], [34, 22, -12, -16])), .075 * np.sin(np.pi * k) ** 1.2
    (lf, lp, lu), (rf, rp, ru) = foot(t), foot(t + .5)
    p.turn(Hips=(2, -7 * c_, 3 * s_), Spine=(1, 3 * c_, -2 * s_), Chest=(1, 5 * c_, -1 * s_), UpperChest=(1, 4 * c_, 0), Neck=(-1, -2 * c_, 0), Head=(-3, -3 * c_, 0))
    p.feet(Left=(.088, lf, 7, lp, lu), Right=(-.088, rf, 7, rp, ru))
    # arms against the legs; the trumpet hangs from her right hand, bell to the front
    p.arm("Left", p.spot("UpperChest", (.285, .060 - .150 * c_, .905 + .030 * abs(c_))), A(.55, .0, -1), A(.02, -1, .16 - .30 * c_), A(-.30, .12, 1), "relax", wrist=True)
    p.arm("Right", p.spot("UpperChest", (-.300, .100 + .075 * c_, .955)), A(-.55, 0, -1), A(.05, -1, .22), A(.10, .24, 1), "grip", wrist=True)
    sw = lambda a: 6 * np.cos(w - a)
    p.turn(coat_side_l_1=(3.5 + 5 * max(c_, 0), 0, 2), coat_side_r_1=(3.5 + 2 * max(-c_, 0), 0, -2), coat_side_l_2=(2 + sw(.5) * .5, 0, 1.5), coat_side_r_2=(2 - sw(.5) * .5, 0, -1.5), coat_side_l_3=(3 + sw(1.) * .6, 0, 0), coat_side_r_3=(3 - sw(1.) * .6, 0, 0),
           coat_back_l_1=(5.5 - 1.5 * c_, 0, 0), coat_back_r_1=(5.5 + 1.5 * c_, 0, 0), coat_back_l_2=(5 - sw(.3) * .8, 0, 0), coat_back_r_2=(5 + sw(.3) * .8, 0, 0), coat_back_l_3=(4 - sw(.8), 0, 0), coat_back_r_3=(4 + sw(.8), 0, 0),
           coat_sleeve_l_1=(5 + sw(.4) * .6, 0, 1), coat_sleeve_r_1=(5 - sw(.4) * .6, 0, -1), coat_sleeve_l_2=(3 + sw(1.), 0, 0), coat_sleeve_r_2=(3 - sw(1.), 0, 0),
           braid_1=(0, 0, 1.2 * s_), braid_2=(-2 - 1.5 * np.cos(2 * w), 0, 2 * s_), braid_3=(-2 - 2 * np.cos(2 * w - .6), 0, 2 * s_))


CLIPS = {"stand-loop": (act_stand, 4.0, 9), "talk-loop": (act_talk, 3.6, 17), "point": (act_point, 2.4, 19), "walk-loop": (act_walk, 1.1, 17)}


def solve(f, fn, t):
    p = Act(f)
    fn(p, t)
    return p.upright()


def write_clips(f, path):
    """Appends the clips to the GLB: node rotations (bone pose of Godot) and the place of the hips."""
    g = SH.read_glb(path)
    data = bytearray(g.pop("_bin"))
    g.pop("_bytes")
    G = globals_of(g)
    idx = {n["name"]: i for i, n in enumerate(g["nodes"])}
    acts = {c: [solve(f, fn, t) for t in np.linspace(0, 1, n)] for c, (fn, _, n) in CLIPS.items()}
    moved = [n for n in f.bones if any(np.abs(p.q[n] - np.eye(3)).max() > 1e-5 for ps in acts.values() for p in ps)]

    def store(x, kind, **kw):
        while len(data) % 4:
            data.append(0)
        x = np.asarray(x, "<f4")
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=x.nbytes))
        data.extend(x.tobytes())
        g["accessors"].append(dict(bufferView=len(g["bufferViews"]) - 1, componentType=5126, count=len(x), type=kind, **kw))
        return len(g["accessors"]) - 1
    g["animations"] = []
    hp = g["nodes"][idx["Hips"]]
    for c, (fn, T, n) in CLIPS.items():
        tt = np.linspace(0, T, n)
        ti = store(tt, "SCALAR", min=[0.], max=[float(T)])
        an = dict(name=c, channels=[], samplers=[])
        for b in moved:
            r, R = quat_m(g["nodes"][idx[b]].get("rotation", (0, 0, 0, 1))), G[b][:3, :3]
            q = np.array([N.quat(r @ R.T @ p.q[b] @ R) for p in acts[c]])
            for i in range(1, n):
                if q[i] @ q[i - 1] < 0:
                    q[i] *= -1
            an["samplers"].append(dict(input=ti, output=store(q, "VEC4"), interpolation="LINEAR"))
            an["channels"].append(dict(sampler=len(an["samplers"]) - 1, target=dict(node=idx[b], path="rotation")))
        parent = G["Root"][:3, :3]
        pos = np.array([np.array(hp["translation"]) + parent.T @ p.shift for p in acts[c]])
        an["samplers"].append(dict(input=ti, output=store(pos, "VEC3"), interpolation="LINEAR"))
        an["channels"].append(dict(sampler=len(an["samplers"]) - 1, target=dict(node=idx["Hips"], path="translation")))
        g["animations"].append(an)
    while len(data) % 4:
        data.append(0)
    g["buffers"][0]["byteLength"] = len(data)
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as h:
        h.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(data)))
        h.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        h.write(struct.pack("<II", len(data), 0x004E4942) + bytes(data))
    return acts


KITE_RELAXED = {  # KitePose.RELAXED, only for the measurement
    "Hips": (1.5, -8.0, 7.5), "Spine": (-1, 2, -5), "Chest": (-1, 3, -4.5), "UpperChest": (0, 4, -2.5), "Neck": (3, -2, 1), "Head": (1, -5, -5), "LeftShoulder": (0, 0, -6), "RightShoulder": (0, 0, 7),
    "LeftUpperLeg": (-.9, 18.4, -13.2), "LeftLowerLeg": (3.9, .1, .2), "LeftFoot": (-2.1, 0, 5.4), "RightUpperLeg": (-22.7, -20.4, -9.3), "RightLowerLeg": (12.5, -.2, -.3), "RightFoot": (6., -.1, 2.5),
    "LeftUpperArm": (5, 0, -16), "LeftLowerArm": (-10, 0, 3), "LeftHand": (0, 0, -4), "RightUpperArm": (-5, 0, 20), "RightLowerArm": (-22, 0, -4), "RightHand": (0, 0, 5)}


def skinned(f, p, v, w):
    """Vertices of the fitted figure in a pose, engine axes, four bones per vertex as exported."""
    top = np.sort(w, 1)[:, -4][:, None]
    w = np.where((w >= top) & (w > .004), w, 0)
    w = w / w.sum(1, keepdims=True)
    x, out = N.g3(v), np.zeros((len(v), 3))
    for b in np.nonzero(w.max(0) > 0)[0]:
        n = f.rig.names[b]
        R, o = p.glob(n)
        out += w[:, b:b + 1] * ((x - p.B[n][0]) @ R.T + o)
    return out


def clearance(f, acts):
    """Depth in millimetres to which body, shirt, trousers, hands and trumpet come through the cloth of the coat."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    M = f.kit.meshes
    shell = max((p for p in M["captain_coat"] if p["mat"] == "toon_drape" and p["ink"].max() > .9), key=lambda p: len(p["v"]))
    rim = rim_of(shell["f"])
    things = {"shirt": [p for p in M["captain_wear"] if p["mat"] == "toon_softleather"], "trousers": [p for p in M["captain_wear"] if p["mat"] == "toon_twill"], "body": M["captain_body"], "trumpet": M["captain_trumpet"],
              "sleeves": [p for p in M["captain_coat"] if p["mat"] == "toon_softleather" and len(p["v"]) == 216]}
    k = Act(f).turn(**KITE_RELAXED)
    k.shift = A(.05, -.0154, -.012)
    poses = {"KitePose.RELAXED": [k], "A-pose": [Act(f)], **acts}
    rows = {}
    for name, ps in poses.items():
        worst = {}
        for i, p in enumerate(ps):
            V = skinned(f, p, shell["v"], shell["w"])
            tree = BVHTree.FromPolygons([tuple(x) for x in V], shell["f"])
            E = V[sorted(rim)]
            for t, pcs in things.items():
                for q in pcs:
                    ids = sorted({a for x in q["f"] for a in x if t != "sleeves" or a >= 48})
                    X = skinned(f, p, q["v"][ids], q["w"][ids])
                    for x in X:
                        h = tree.find_nearest(Vector(x), .06)
                        if h[0] is None or rim & set(shell["f"][h[2]]) or np.linalg.norm(E - np.array(h[0]), axis=1).min() < .03:
                            continue
                        d = (Vector(x) - h[0]).dot(h[1])
                        d = -d if t == "sleeves" else d          # the empty sleeves belong outside
                        if d > .001:
                            n, m, at, w_ = worst.get(t, (0, 0, None, 0))
                            worst[t] = (n + 1, max(m, d), tuple(round(float(c), 2) for c in x) if d > m else at, i if d > m else w_)
        rows[name] = {t: f"{n} verts, {m * 1000:.0f} mm at {at} key {w_}" for t, (n, m, at, w_) in worst.items()}
        print("CLEAR", name, rows[name] or "nothing comes through", flush=True)
    return rows


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    fast, out = "fast" in args, opt.get("out", OUT)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    RV.reset()
    f = figure()
    path = f"{out}/captain.glb"
    culled, obs, arm = deliver(f, path, rays=int(opt.get("rays", 8 if fast else 40)), keys=not fast)
    trumpet_file(f"{out}/captain_trumpet.glb", path, obs)
    acts = write_clips(f, path)
    poses = {"stand": solve(f, act_stand, .25), "talk": solve(f, act_talk, .5), "point": solve(f, act_point, .8), "walk1": solve(f, act_walk, .0), "walk2": solve(f, act_walk, .30), "walk3": solve(f, act_walk, .55), "walk4": solve(f, act_walk, .8)}
    for n, p in poses.items():
        if "out" in opt:
            N.write_pose(f"{out}/captain_{n}.json", p.json())
    rep = SH.report(path, rigid=False)
    rep.update(budget=40000, parts={m: f.kit.tris(m) for m in f.kit.meshes}, culled=culled, clips={c: v[1] for c, v in CLIPS.items()})
    crown = f.fit.one("Head", f.F.world((0, -8, 146))[0])[2]
    small = SH.report(f"{out}/captain_trumpet.glb", rigid=False)
    if "noclear" not in args:
        rep["clearance"] = clearance(f, acts)
    if "pieces" in args:
        for m, ps in f.kit.meshes.items():
            print("   ", m, sorted(((sum(len(q) - 2 for q in p["f"]), p["mat"], i) for i, p in enumerate(ps)), reverse=True)[:10])
    if not fast and "out" not in opt:
        json.dump([rep, small], open(f"{SH.ROOT}/docs/reports/characters_captain.json", "w"), indent=1)
        SH.save_blend("characters/captain")
    print("ASSET captain", rep["tris"], "tris of 40000 (48000 allowed), crown", round(float(crown), 3), rep["bytes"] // 1024, "KB", len(rep["bones"]), "bones", rep["surfaces"], "surfaces, culled", culled, rep["parts"])
    print("ASSET captain_trumpet", small["tris"], "tris", small["min"], small["max"], round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
