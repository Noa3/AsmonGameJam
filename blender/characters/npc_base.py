"""npckit: colours, private copies of Kite's modules, body sizes, fitting, trunk below the clothes."""
import importlib.util
import itertools
import json
import os
from dataclasses import dataclass, field

import numpy as np

import charkit as K
import kite_rig as RG                          # first: it loads Kite's other modules in their order
import kite_body as KB
import kite_gear as KG
from charkit import (A, both, box, curve, face_normals, folds, frame, frames, gauss, grid_faces, lathe, lerp, mirror, mix, piece, place, prism, relax,
                     resample, rgb, spline, sstep, strip, tube, unit)
from kite_body import arm_s, arm_w, buckle_at, fw, leg_w, orient, torso_w
from kite_jacket import Cloth

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ("blink", "smile", "angry", "surprised", "sad", "mouth_open")          # model list 5a, exactly these names

# colours of the world: brass, leather, oxblood, bottle green, ivory
BRASS, BRASS_DK, STEEL, IRON = "#c8a044", "#8a6628", "#b4b8c0", "#54565e"
GREEN, GREEN_DK, GREEN_LT = "#1f5a46", "#12382e", "#2f7a5e"
OXBLOOD, OXBLOOD_DK = "#7c2428", "#4c1419"
IVORY, IVORY_DK = "#ece2cb", "#c3b493"
LEATHER, LEATHER_DK, LEATHER_LT = "#6b4229", "#3f271d", "#9a6a42"
CHARCOAL, CHARCOAL_DK = "#3a3b47", "#24252e"



def hang_uv(s, z):
    """UV in metres for toon_drape: undoes the slant in the shader, so that its long folds hang straight down. s: round the body."""
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float))
    return np.stack([s - .45 * z, .55 * s + z], -1) / 1.2475


_serial = itertools.count()


def private(name):
    """Own copy of one of Kite's modules: its numbers can be changed for one figure, hers stay as they are."""
    spec = importlib.util.spec_from_file_location(f"{name}_{next(_serial)}", os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ body sizes
@dataclass
class Build:
    """Body of a figure as factors of Kite's. Pairs are (width, depth)."""
    height: float = 1.75            # crown, without hat
    head: float = 1.0
    legs: float = 1.0               # share of the legs in the height
    trunk: float = 1.0
    neck: float = 1.0               # thickness
    neck_len: float = 1.0
    shoulder: float = 1.0
    chest: tuple = (1., 1.)
    waist: tuple = (1., 1.)
    hip: tuple = (1., 1.)
    arm: float = 1.0                # thickness
    fore: float = 1.0
    arm_len: float = 1.0
    leg: float = 1.0
    calf: float = 1.0
    hand: float = 1.0
    foot: float = 1.0
    # shape of the trunk below the clothes
    pinch: float = .4               # 1 = Kite's waist, 0 = straight
    bust: float = 0.
    belly: float = 0.
    pec: float = 0.


class Fit:
    """One affine map per bone from Kite's body to the figure's."""

    def __init__(s, b, names, parents, kinds):
        k = (b.height - .092 * b.foot - .253 * b.head) / (.833 * b.legs + (.505 + .067 * b.neck_len) * b.trunk)
        zl, zt = k * b.legs, k * b.trunk
        zn = zt * b.neck_len
        ank = .092 * b.foot
        knee = ank + .408 * zl
        hip = knee + .425 * zl
        zm = lambda z: hip + (z - .925) * zt
        s.zm, s.k = zm, k
        M = {"Root": (np.eye(3), np.zeros(3))}

        def put(n, S, h, h2):
            S = np.diag(S) if np.ndim(S) == 1 else S
            M[n] = (S, np.asarray(h2, float) - S @ np.asarray(h, float))
        for n, (sx, sy) in (("Hips", b.hip), ("Spine", b.waist), ("Chest", b.chest), ("UpperChest", b.chest)):
            put(n, (sx, sy, zt), (0, 0, .925), (0, 0, hip))
        put("Neck", (b.neck, b.neck, zn), (0, .012, 1.430), (0, .012, zm(1.430)))
        put("Head", (b.head,) * 3, RG.HEAD, (0, .004, zm(1.430) + .067 * zn))
        M["Jaw"] = M["LeftEye"] = M["RightEye"] = M["Head"]
        al = b.arm_len * k
        for side, m in (("Left", A(1, 1, 1)), ("Right", A(-1, 1, 1))):
            put(side + "Shoulder", (b.shoulder, b.chest[1], zt), (0, 0, .925), (0, 0, hip))
            S0 = RG.SHOULDER * A(b.shoulder, 1, 0) + A(0, 0, zm(RG.SHOULDER[2]))
            E0 = S0 + RG.ARM * RG.L_UP * al
            W0 = E0 + RG.FORE * RG.L_LOW * al
            for n, d, r, a, c in (("UpperArm", RG.ARM, b.arm, RG.SHOULDER, S0), ("LowerArm", RG.FORE, b.fore, RG.ELBOW, E0)):
                d = d * m
                put(side + n, r * np.eye(3) + (al - r) * np.outer(d, d), a * m, c * m)
            put(side + "Hand", (b.hand,) * 3, RG.WRIST * m, W0 * m)
            dx = .082 * (b.hip[0] - 1)
            put(side + "UpperLeg", (b.leg, b.leg, zl), A(.082, .006, .925) * m, A(.082 + dx, .006, hip) * m)
            put(side + "LowerLeg", (b.calf, b.calf, zl), A(.089, -.002, .5) * m, A(.089 + dx, -.002, knee) * m)
            put(side + "Foot", (b.foot,) * 3, A(.094, .020, .092) * m, A(.094 + dx, .020, ank) * m)
        for n in names:
            if n in M:
                continue
            kind = kinds.get(n)
            if kind == "skirt":
                put(n, (b.hip[0], b.hip[1], zl), (0, 0, .965), (0, 0, zm(.965)))
            elif kind == "cape":
                put(n, ((b.chest[0] + b.shoulder) / 2, b.chest[1], k), (0, 0, 1.445), (0, 0, zm(1.445)))
            else:
                M[n] = M[kind or parents[n]]
        s.M = M
        s.S = np.array([M[n][0] for n in names])
        s.t = np.array([M[n][1] for n in names])

    def points(s, v, w):
        out = np.zeros_like(v)
        for b in np.nonzero(w.max(0) > 0)[0]:
            out += w[:, b:b + 1] * (v @ s.S[b].T + s.t[b])
        return out

    def one(s, bone, p):
        S, t = s.M[bone]
        return S @ np.asarray(p, float) + t


class Torso:
    """Trunk below the clothes, in Kite's space: where every garment gets its section from."""
    Z = np.array([.84, .88, .93, .98, 1.03, 1.075, 1.11, 1.15, 1.20, 1.25, 1.30, 1.35, 1.39, 1.42, 1.436, 1.45, 1.49, 1.51])
    STRAIGHT = np.array([.150, .160, .163, .160, .155, .151, .149, .148, .148, .148, .147, .143, .128, .095, .066, .0575, .056, .056])

    def __init__(s, b):
        S = KB.SUIT_SEC(s.Z).copy()
        S[:, 0] = lerp(s.STRAIGHT, S[:, 0], b.pinch)
        g = (1 - b.pinch) * gauss(s.Z - 1.12, .09)
        S[:, 1] += .010 * g
        S[:, 2] += .012 * g
        S[:, 0] += b.belly * .032 * gauss(s.Z - 1.06, .11)
        s.sec = curve(np.c_[s.Z, S])
        s.b = b

    def at(s, a, z, off=0.):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        rx, rf, rb, c = np.moveaxis(s.sec(z), -1, 0)
        t = np.radians(a)
        sn, k = np.sin(t), np.cos(t)
        n = np.where(z > 1.44, 2., 2.25)
        q = (np.abs(sn) ** n + np.abs(k) ** n) ** (-1 / n)
        r = np.where(k >= 0, rf, rb)
        x, f = rx * sn * q, c + r * k * q
        ax, kp = np.abs(x), np.clip(k, 0, 1)
        f = f + s.b.bust * .034 * np.exp(-((ax - .064) / .052) ** 2 - ((z - 1.272) / np.where(z < 1.272, .05, .07)) ** 2) * np.clip(k * 1.6, 0, 1)
        f = f + s.b.pec * .016 * np.exp(-((ax - .060) / .06) ** 4 - ((z - 1.285) / .055) ** 2) * np.clip(k * 1.6, 0, 1)
        f = f + s.b.belly * .105 * np.exp(-((z - 1.085) / np.where(z < 1.085, .085, .115)) ** 2) * kp ** .8
        f = f - np.where(k < 0, .010 * np.exp(-((ax - .075) / .05) ** 2 - ((z - .915) / .055) ** 2), 0)
        p = fw(x, f, z)
        if np.any(off):
            p = p + unit(np.stack([x / rx ** 2, -(f - c) / r ** 2, 0 * x], -1)) * np.asarray(off, float)[..., None]
        return p
