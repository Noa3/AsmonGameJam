"""Great boar (CRT-A), 1.2 m at the shoulder: a wild boar that has survived a war. Flesh, blood and bristles only.

What tells its story: naked cracked shield of hide on the shoulders with old claw marks, a burn without hair on the
right flank, one tusk broken, a torn ear, a splintered wooden shaft in the back, one wound still open on the left flank.
Comes in groups of three to six, so it is cheap: shells of short fur end at 25 m, then great_boar_lod1.

Files: greatboar_body.py (muscles), flesh.py (kit), this module (what is where). Materials creature_boar, creature_boar_fur.
Meshes   <name>_skin, <name>_fur, <name>_shells
Bones    as the old iron boar: root, hips, spine_1 .. spine_3, neck, head, jaw, ear, tail_1 .. tail_3, shoulder, upper,
         lower, hoof_F, thigh, shin, hock, hoof_B (.L/.R); new: crest_1 .. crest_3 (rump, hump, nape: turn all three
         about X by +20 degrees and the bristles stand up, -12 lays them flat), eye, lid (.L/.R), tongue_1, tongue_2
Faces -Y, origin on the ground. The jaw opens about X (+24 is a full scream). `wound` 0..1 opens the cuts of WOUNDS.
"""
import hashlib
import math
import os
from dataclasses import dataclass

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import flesh as FL
import greatboar_body as B
from aegis.assets import Asset
from flesh import FRESH, LINE, OLD, OPEN, Flesh, curve, horn, unit
from greatboar_body import CORNER, EYE, H, HR, HS, J, bell, burn, gape, mouth_line, ramp, shield, to_head
from sabrecat import flaps, lengthwise, mirrored

UVS = 10 / 3                  # the patterns of the shader are made for an animal of 4 m


@dataclass
class Level:
    quads: int = 2500
    cards: int = 1900
    wide: float = 1.0
    shells: int = 5
    shell_tris: int = 1700
    tris: int = 0                 # collapse the skin to this count (far version)
    small: bool = True
    sides: int = 7
    coat: float = .30


# ------------------------------------------------------------------ skeleton
CREST = ((.20, 1.05, "spine_1"), (-.25, 1.24, "spine_3"), (-.66, 1.06, "neck"))


def bone_table():
    f, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": (V((0, 0, 0)), V((0, 0, .25)), None, f), "hips": (J["sp1"], J["hips"], "root", up), "spine_1": (J["sp1"], J["sp2"], "hips", up), "spine_2": (J["sp2"], J["sp3"], "spine_1", up),
         "spine_3": (J["sp3"], J["nk"], "spine_2", up), "neck": (J["nk"], J["hd"], "spine_3", up), "head": (J["hd"], J["nose"], "neck", up), "jaw": (J["jaw0"], J["jaw1"], "head", up),
         "tongue_1": (J["tg0"], J["tg1"], "jaw", up), "tongue_2": (J["tg1"], J["tg2"], "tongue_1", up),
         "tail_1": (J["t0"], J["t1"], "hips", f), "tail_2": (J["t1"], J["t2"], "tail_1", f), "tail_3": (J["t2"], J["t3"], "tail_2", f)}
    for i, (y, z, parent) in enumerate(CREST):                            # pivot in front of and below the bristles: a turn lifts them up and forward
        b[f"crest_{i + 1}"] = (V((0, y - .26, z - .26)), V((0, y, z)), parent, up)
    look = V(HR @ np.array([.030, -.026, 0]))
    side = {"ear": (J["ear0"], J["ear1"], "head", f), "eye": (J["eye"], J["eye"] + look, "head", up), "lid": (J["eye"], J["eye"] + look * .8, "head", up),
            "shoulder": (J["sh0"], J["sh1"], "spine_3", f), "upper": (J["sh1"], J["el"], "shoulder", f), "lower": (J["el"], J["ca"], "upper", f), "hoof_F": (J["fe"], J["ft"], "lower", up),
            "thigh": (J["hp"], J["st"], "hips", f), "shin": (J["st"], J["ho"], "thigh", f), "hock": (J["ho"], J["fr"], "shin", f), "hoof_B": (J["fr"], J["fb"], "hock", up)}
    for s, m in (("L", 1), ("R", -1)):
        for n, (h, t, p, r) in side.items():
            b[f"{n}.{s}"] = (V((h.x * m, h.y, h.z)), V((t.x * m, t.y, t.z)), f"{p}.{s}" if p in side else p, r)
    return b


BONES = bone_table()


# ------------------------------------------------------------------ wounds: side, y, z, half length, kind, width : length, angle, onset
WOUNDS = [
    (1, .130, .800, .160, OPEN, .24, 148, 0), (1, -.345, .830, .115, OLD, .11, 55, 0), (-1, -.330, .760, .125, OLD, .11, 125, 0), (1, .520, .800, .100, OLD, .10, 30, 0),
    (-1, -.060, .880, .125, FRESH, .14, 35, .20), (1, -.600, .840, .095, FRESH, .15, 120, .35), (-1, .500, .790, .115, FRESH, .14, 140, .50), (-1, -.620, .800, .090, FRESH, .15, 60, .65),
    (1, .440, .640, .080, FRESH, .15, 50, .80)]
SHAFT = (.090, .060)          # place of the wooden shaft: x (on the right side), y


def on_side(F, s, y, z):
    x = np.linspace(.45, .01, 900)
    q = np.stack([x, 0 * x + y, 0 * x + z], 1)
    p = q[np.argmax(F(q, False) < 0)]
    n = F.grad(p[None], False)[0]
    return p * [s, 1, 1], n * [s, 1, 1]


def on_back(F, x, y):
    z = np.linspace(1.5, .6, 1200)
    q = np.stack([0 * z + x, 0 * z + y, z], 1)
    p = q[np.argmax(F(q) < 0)]
    return p, F.grad(p[None])[0]


def wound_table(F):
    rows = [(*on_side(F, s, y, z), size, k, a, ang, on) for s, y, z, size, k, a, ang, on in WOUNDS]
    q = H(.10, -1.03, .74)
    for _ in range(12):
        q = q - F.grad(q[None])[0] * np.clip(F(q[None])[0], -.02, .02)
    rows.append((q, F.grad(q[None])[0], .075, LINE, .09, 68, 0))                     # across the left cheek
    return FL.Wounds(rows)


# ------------------------------------------------------------------ maps on the skin
def axis_z(y):
    return np.interp(y, [-1.35, -1.0, -.72, -.30, .10, .45, .72], [.47, .62, .80, .86, .82, .80, .82])


def girth(y):
    return np.interp(y, [-1.35, -1.0, -.75, -.30, .10, .50, .74], [.08, .13, .21, .30, .27, .19, .10])


def leg_axis(z, hind):
    k = [(0, -.40), (.12, -.345), (.30, -.32), (.54, -.28), (.72, -.42)] if not hind else [(0, .53), (.12, .602), (.38, .640), (.55, .345), (.76, .47)]
    return np.interp(z, [a for a, _ in k], [b for _, b in k])


def legs(p):
    """(front, hind) masks."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    fr = (z < .53) & (y > -.66) & (y < -.08) & ((np.hypot(x - .190, y - leg_axis(z, False)) < .112) | (z < .42))
    hd = (z < .56) & (y > .18) & ((np.hypot(x - .155, y - leg_axis(z, True)) < .125) | (z < .48)) & (x > .04) & (y < .75)
    return fr, hd


def mouth_inside(p):
    """Above 0 inside the mouth."""
    x, y, z = to_head(p)
    slot = np.minimum(gape(y) + .006 - np.abs(z - mouth_line(y) + .7 * x ** 2), CORNER - y)
    hole = .10 - (np.linalg.norm(np.stack([x / .042, (y + 1.062) / .092, (z - .609 - .27 * (y + 1.062)) / .026], 1), axis=1) - 1)
    return np.maximum(np.where((slot > 0) & (np.abs(x) < .052) & (y > -1.20), .01, -1), hole)


def region(P, N, Q):
    """Per face: 0/1 trunk left/right, 2..5 legs, 6/7 rump and tail, 8 mouth, 9 disc of the snout."""
    c = np.array([P[f].mean(0) for f in Q])
    n = unit(np.array([N[f].mean(0) for f in Q]))
    s = (c[:, 0] < 0).astype(int)
    fr, hd = legs(c)
    r = np.where(((n[:, 1] > .74) & (c[:, 1] > .45) & (c[:, 2] > .45)) | (c[:, 1] > .755), 6 + s, s)
    r = np.where(fr, 2 + s, r)
    r = np.where(hd, 4 + s, r)
    r = np.where(mouth_inside(c) > 0, 8, r)
    return np.where(to_head(c)[1] < -1.268, 9, r)


def leg_angle(P, hind):
    return np.arctan2(P[:, 1] - leg_axis(P[:, 2], hind), np.abs(P[:, 0]) - (.155 if hind else .188))


def hair_uv(P, r):
    """Metres with U along the hair, for the vertices of one region."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    if r < 2:
        a = np.arctan2(x, z - axis_z(y))
        uv = np.stack([y + .10 * a, a * girth(y)], 1)
    elif r < 6:
        a = leg_angle(P, r > 3)
        if (a.max() - a.min()) > math.pi:
            a = np.where(a < 0, a + 2 * math.pi, a)
        uv = np.stack([-z, a * .055], 1)
    elif r < 8:
        uv = np.stack([-z + .3 * y, x], 1)
    else:
        uv = np.stack([P[:, 0] if r == 9 else -y, z if r == 9 else P[:, 0] + .7 * z], 1)
    return uv + np.array([.31, 1.17]) * (r % 2)


def split_seams(P, Q, reg):
    out = []
    for r in range(10):
        fs = [f for f, k in zip(Q, reg) if k == r]
        if 2 <= r < 6 and fs:
            a = leg_angle(P, r > 3)
            over = [max(a[i] for i in f) - min(a[i] for i in f) > math.pi for f in fs]
            out.append((r, [f for f, o in zip(fs, over) if not o]))
            fs = [f for f, o in zip(fs, over) if o]
        if fs:
            out.append((r, fs))
    return [q for q in out if q[1]]


def comb(P, N):
    """Lie of the hair."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, hy, hz = to_head(P)
    d = np.stack([0 * y, 1 + 0 * y, -.50 * (1 - np.abs(N[:, 2])) - .25 * ramp(-N[:, 2], .2, .8)], 1)
    neck = (ramp(-y, .30, .55) * ramp(-N[:, 2], -.75, .1))[:, None]
    d = d * (1 - neck) + np.array([0, .70, -.95]) * neck
    fr, hd = legs(P)
    d[fr | hd] = [0, .14, -1]
    d[(N[:, 1] > .6) & (y > .45) & ~hd] = [0, .2, -1]
    d[y > .755] = [0, .1, -1]
    head = hy < -.80
    back = HR @ np.array([0, 1., .15])
    d = np.where(head[:, None], back - np.array([0, 0, .55]) * ((hz < .78) & (hx > .03))[:, None], d)
    d[:, 0] += .10 * np.sign(P[:, 0])
    return unit(d)


def naked(P):
    return np.maximum(shield(P), burn(P))


def length(P, N):
    """Length of the short fur: 0 on disc, lips, rims of the eyes, shield, burn and hooves."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, hy, hz = to_head(P)
    l = .022 - .009 * (1 - ramp(z, .30, .55)) - .012 * ramp(-hy, .88, 1.02) * (y < -.6)
    l = l * (1 - ramp(naked(P), .15, .60))
    lid = np.linalg.norm(np.stack([hx - EYE[0], hy - EYE[1], (hz - EYE[2]) * 1.2], 1), axis=1) < .025
    lips = (hy < CORNER + .01) & (np.abs(np.abs(hz - mouth_line(hy) + .7 * hx ** 2) - gape(hy)) < .010)
    return np.where(lid | lips | (hy < -1.225) | (z < .055) | (mouth_inside(P) > -.002), 0, np.maximum(l, 0))


def tone(P, N):
    """Coat: dark back and legs, grey cheeks and belly. Bare skin: 0 black, 1 pink."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, hy, hz = to_head(P)
    t = .46 - .26 * ramp(N[:, 2], .35, .9) * ramp(z, .8, 1.0) + .22 * ramp(-N[:, 2], .1, .7) * ramp(z, .4, .5)
    t = t - .38 * (1 - ramp(z, .30, .52)) - .14 * ramp(-y, .30, .55) * (hy > -.82)
    face = .36 + .52 * bell(hy, -.900, .085) * (1 - ramp(hz, .76, .84)) + .22 * bell(hy, -1.11, .05) * ramp(hz, .66, .72) - .20 * ramp(hz, .86, .93)        # pale cheek and a band over the snout
    face = face - .42 * np.exp(-((hx - EYE[0]) ** 2 + (hy - EYE[1] + .012) ** 2 + (hz - EYE[2] + .012) ** 2) / .042 ** 2)          # dark hollow of the eye
    t = np.where(hy < -.82, face, t)
    bare = np.select([hy < -1.225, naked(P) > .3, z < .06], [.55, np.where(burn(P) > .3, .76, .58), .05], .30)
    return np.clip(np.where(length(P, N) <= .004, bare, t), 0, 1)


def soil(P, N):
    """+ blood on snout and lips, - mud on legs, belly and in patches where it rolled."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, hy, hz = to_head(P)
    gap = np.abs(hz - mouth_line(hy))
    b = .66 * ramp(-hy, 1.02, 1.12) * (1 - ramp(gap, .015, .060)) + .24 * ramp(-hy, 1.22, 1.26)
    wallow = .5 + .5 * np.sin(y * 9 + 1.7 * np.sin(z * 11) + P[:, 0] * 4)
    m = (.62 + .36 * wallow) * (1 - ramp(z, .22, .60)) + .25 * (1 - ramp(z, .05, .16)) + .80 * ramp(-N[:, 2], .0, .6) * (1 - ramp(z, .50, .72)) + .40 * wallow * (1 - ramp(z, .70, 1.0)) * (y > -.75)
    m = np.where(hy < -1.235, .62 * ramp(hz, .600, .660), m)                  # the disc has been in the ground
    b = np.where(hy < -1.235, .55 * (1 - ramp(hz, .575, .625)), b)
    return np.where(b > .10, b, -np.clip(m, 0, 1))


def jaw_weights(P, W):
    x, y, z = to_head(P)
    ang = np.degrees(np.arctan2(.745 - z, -.84 - y))
    wrap = ramp(ang, 0, 74)
    k = wrap + ((z < mouth_line(y) - .7 * x ** 2) - wrap) * ramp(-y, -CORNER - .004, -CORNER + .035)
    k = k * ramp(-y, .74, .87) * (z < .80)
    near = sum(W[n] for n in ("head", "neck") if n in W)
    W["jaw"] = k * near
    for n in ("head", "neck"):
        W[n] = W[n] * (1 - k)
    return W


# ------------------------------------------------------------------ hard and wet parts
def jaws(fl, lv):
    side = (1, 0, 0)

    def put(line, wide, flat, bone, s, sides, n, tone0=0.0, red=.0, **k):
        line = curve(line, n)
        v, f, t = horn(line, wide * HS, flat * HS, side, sides, **k)
        L = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        v, f = mirrored(v, f, s)
        fl.add(v, f, "tooth", uv=lengthwise(v, t, L, sides) + [s * .3, wide * 9], tone=np.clip(tone0 + t * 1.5, 0, 1), stain=red * (1 - .6 * t), ao=.5 + .5 * ramp(t, 0, .3), w={bone: 1})
    low = [H(.050, -1.120, .548), H(.082, -1.138, .590), H(.116, -1.130, .655), H(.128, -1.092, .728), H(.114, -1.040, .782), H(.090, -1.008, .808)]
    for s in (1, -1):
        if s > 0:
            put(low, .0165, .0120, "jaw", s, lv.sides, 9 if lv.small else 5, red=.5, power=2.2)
        else:                                                             # broken
            put(list(curve(low, 12)[:6]), .0165, .0120, "jaw", s, lv.sides, 5 if lv.small else 3, red=.7, point=False, blunt=(.006, -.004, .010, .001, -.008, .004, .007))
        put([H(.064, -1.088, .628), H(.098, -1.098, .636), H(.120, -1.096, .668), H(.118, -1.082, .700)], .0150, .0125, "head", s, lv.sides - 1, 5 if lv.small else 3, red=.4, power=2.0)
        if lv.small:
            for i, (x, y) in enumerate(((.008, -1.176), (.022, -1.172), (.034, -1.160))):       # incisors that point forwards
                z = mouth_line(y) - gape(y)
                put([H(x, y + .02, z - .010), H(x, y - .004, z + .002), H(x * .95, y - .022, z + .010)], .0062, .0045, "jaw", s, 5, 3, power=3)
            for y, h in ((-1.045, .012), (-1.010, .014)):
                z = mouth_line(y)
                put([H(.040, y, z + gape(y) + .010), H(.041, y, z - .002)], .0135, .0070, "head", s, 5, 2, .1, .3, power=5)
                put([H(.036, y - .012, z - gape(y) - .012), H(.037, y - .012, z + .002)], .0135, .0065, "jaw", s, 5, 2, .1, .3, power=5)
    n, m = (8, 8) if lv.small else (6, 4)
    path = curve([H(0, -.955, .612), J["tg0"], J["tg1"], H(0, -1.150, .5615)], m)
    rings, W = [], {k: [] for k in ("jaw", "tongue_1", "tongue_2")}
    for i, p in enumerate(path):
        t = i / (m - 1)
        w = HS * .026 * (1 - .25 * t) * math.sqrt(max(1 - max(0, t - .75) ** 2 * 15, .06))
        rings.append([p + np.array([math.cos(a) * w, 0, 0]) + HR @ np.array([0, 0, HS * (.008 * math.sin(a) + .006 * math.cos(a) ** 2)]) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]])
        k1, k2 = float(ramp(t, .15, .40)), float(ramp(t, .50, .80))
        for b, x in (("jaw", 1 - k1), ("tongue_1", k1 * (1 - k2)), ("tongue_2", k1 * k2)):
            W[b] += [x] * n
    v, f = FL.loft(rings, True, True)
    fl.add(v, f, "tongue", tone=.95, ao=np.repeat(np.linspace(.35, .9, m), n), stain=.2, w=W)


def foam(fl, F, rng):
    """White froth along the lips and threads of saliva."""
    x = np.linspace(.16, .005, 400)
    for s in (1, -1):
        for y0, y1, low, big in ((-.992, -1.105, 1, .0085), (-.995, -1.060, 0, .0060), (-1.140, -1.190, 1, .0070)):
            m, rings = 12 if y1 < -1.1 and y0 > -1.0 else 7, []
            for i, y in enumerate(np.linspace(y0, y1, m)):
                z = mouth_line(y) + (-1 if low else 1) * (gape(y) + .003)
                hit = int(np.argmax(F(np.array([H(j, y, z + (-.006 if low else .006) - .7 * j * j) for j in x])) < 0))
                r = big * HS * rng.uniform(.75, 1.15) * math.sqrt(max(1 - (2 * i / (m - 1) - 1) ** 2, .06))
                c = H(x[hit] - .001, y, z - .7 * x[hit] ** 2 + rng.uniform(-.002, .002))
                rings.append([c + HR @ np.array([math.cos(a) * r * .7, 0, math.sin(a) * r]) * rng.uniform(.80, 1.20) for a in np.linspace(0, 2 * math.pi, 6)[:-1]])
            v, f = FL.loft(rings, True, True)
            v, f = mirrored(v, f, s)
            fl.add(v, f, "saliva", uv=np.stack([v[:, 1], v[:, 2]], 1), tone=.95, w={"jaw" if low else "head": 1})
    for x0, y, L in ((.030, -1.172, .085), (-.046, -1.090, .060), (.050, -1.030, .045)):
        p = H(x0, y, mouth_line(y) - .060)
        path = [p + np.array([0, .004 * t, -L * t]) for t in np.linspace(0, 1, 5)]
        rings = [[q + .0019 * (1 - .6 * i / 4 + (1.0 if i == 3 else 0)) * np.array([math.cos(a), math.sin(a), 0]) for a in (0, 2.09, 4.19)] for i, q in enumerate(path)]
        v, f = FL.loft(rings, False, True)
        fl.add(v, f, "saliva", w={"jaw": 1})


def hooves(fl, lv):
    n = 8 if lv.small else 6
    for s, S in ((1, "L"), (-1, "R")):
        for x0, y0, bone, up in ((.186, -.378, "hoof_F", "lower"), (.153, .556, "hoof_B", "hock")):
            for g in (1, -1):
                rings = []
                for z, half, wide, dy in ((.082, .030, .0215, .004), (.040, .040, .0235, -.012), (.002, .047, .0250, -.022)) if lv.small else ((.082, .030, .0215, .004), (.002, .047, .0250, -.022)):
                    ring = []
                    for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]:
                        cx, cy = math.cos(a), math.sin(a)
                        nose = max(-cy, 0)
                        ring.append((x0 + g * (.0235 + (.35 if cx < 0 else 1) * cx * wide * (1 - .45 * nose ** 2)) * 1.0, y0 + dy + cy * half, z))
                    rings.append(ring)
                v, f = FL.loft(rings, True, True)
                v, f = mirrored(v, f, s)
                h = 1 - np.asarray(v)[:, 2] / .082
                fl.add(v, f, "claw", uv=np.stack([v[:, 2], v[:, 1]], 1), tone=.10 + .30 * h, stain=-.95, ao=.6, w={f"{bone}.{S}": 1})
                if lv.small:
                    line = [np.array(q) for q in ((x0 + g * .024, y0 + .034, .128), (x0 + g * .034, y0 + .060, .108), (x0 + g * .036, y0 + .062, .074))]
                    v, f, t = horn(curve(line, 4), .0135, .0110, (1, 0, 0), 5, power=2.5)
                    v, f = mirrored(v, f, s)
                    fl.add(v, f, "claw", uv=lengthwise(v, t, .06, 5), tone=t, stain=-.6, w={f"{bone}.{S}": 1})


def tail(fl, lv):
    """Thin tail; its root grows out of the croup."""
    n, m = (6, 9) if lv.small else (4, 4)
    path = curve([np.array(J["t0"]) + [0, -.060, .010], J["t0"], J["t1"], J["t2"], J["t3"]], m)
    rings, W = [], {k: [] for k in ("hips", "tail_1", "tail_2", "tail_3")}
    for i, p in enumerate(path):
        t = unit(path[min(i + 1, m - 1)] - path[max(i - 1, 0)])
        b = np.cross(t, (1, 0, 0))
        r = .030 * (1 - .68 * (i / (m - 1)) ** .7) * (1 + .06 * math.sin(i * 2.1))
        rings.append([p + np.array([math.cos(a) * r, 0, 0]) + b * math.sin(a) * r for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]])
        x = 4 * i / (m - 1)
        for j, k in enumerate(W):
            W[k] += [max(0, 1 - abs(x - .5 - j))] * n if j else [max(0, 1 - max(x - .5, 0))] * n
    v, f = FL.loft(rings, False, True)
    W["tail_3"] = [max(q, 1 - sum(W[k][i] for k in ("hips", "tail_1", "tail_2"))) for i, q in enumerate(W["tail_3"])]
    fl.add(v, f, "hide", uv=np.stack([np.repeat(np.linspace(0, .4, m), n), np.tile(np.linspace(0, .08, n), m)], 1), tone=.15, fur=.8, tip=lv.coat, ao=.85, stain=-.35, w=W)


def eyes(fl, F, lv, wounds):
    """Small, deep below the brow, red rims."""
    r = .0245 * HS
    x0 = np.linspace(.20, .02, 500)
    hit = int(np.argmax(F(np.array([H(i, EYE[1], EYE[2]) for i in x0]), False) < 0))
    z = unit(HR @ np.array([.80, -.58, .06]))
    c = H(x0[hit], EYE[1], EYE[2]) - z * r * .52
    x = unit(np.cross(HR @ np.array([0, 0, 1.]), z))
    y = np.cross(z, x)
    x, y = x * math.cos(.30) + y * math.sin(.30), y * math.cos(.30) - x * math.sin(.30)
    for s, S in ((1, "L"), (-1, "R")):
        at = lambda q, k=1.0: c + (x * q[0] + y * q[1] + z * q[2]) * r * k
        n = 10 if lv.small else 6
        rows, uv, shade = [], [], []
        for a in np.linspace(.02, 1.6, 5 if lv.small else 3):
            ring = [(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)) for b in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
            rows.append([at(q) for q in ring])
            uv += [(q[0], q[1]) for q in ring]
            shade += [.95 - .6 * ramp(q[1], -.05, .4) for q in ring]
        v, f = FL.loft(rows, True, False)
        v, f = mirrored(v, f, s)
        fl.add(v, f, "eye", n=unit(v - c * [s, 1, 1]), uv=uv, tone=0, ao=shade, w={f"eye.{S}": 1})
        m = 9 if lv.small else 5
        for up in (1, -1):
            v, t = [], []
            rings = ((0, 1.0), (.10, 1.07), (.40, 1.10), (1.00, .98))
            for q in np.linspace(-1.2, 1.2, m):
                e = max(1 - abs(q) ** 2.0, 0) * (.46 if up > 0 else -.72)
                for j, (d, k) in enumerate(rings):
                    a, b = q * 1.10, np.clip(e + up * d, -1.45, 1.45)
                    v.append(at((math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)), k * (1.05 if up > 0 and j else 1)))
                    t.append(j)
            f = [[i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j] for i in range(m - 1) for j in range(3)]
            v, t = np.array(v), np.array(t)
            g = f[(m // 2) * 3 + 1]
            if np.dot(np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]), v[g[0]] - c) < 0:
                f = [q[::-1] for q in f]
            v, f = mirrored(v, f, s)
            fl.add(v, f, "hide", uv=np.stack([t * .008, np.repeat(np.linspace(0, .04, m), 4)], 1), tone=np.select([t == 0, t == 1], [1.0, .90], .05), fur=np.select([t < 2, t == 2], [0, .9], 1), tip=.35, ao=np.where(t == 0, .5, .8), w={f"lid.{S}" if up > 0 else "head": 1})


def ears(fl, fur, lv, rng):
    for s, S in ((1, "L"), (-1, "R")):
        a, tip = np.array(J["ear0"]), np.array(J["ear1"])
        L = np.linalg.norm(tip - a) * 1.10
        ax = unit(tip - a)
        fwd = unit(np.array([.74, -.66, .1]))
        fwd = unit(fwd - ax * (fwd @ ax))
        sd = np.cross(ax, fwd)
        ts, us = np.linspace(-.12, 1, 8 if lv.small else 4), np.linspace(-1, 1, 5 if lv.small else 3)
        torn = s < 0
        for off, out in ((0, True), (.0045, False)):
            v, tt = [], []
            for t in ts:
                w = .072 * math.sin(math.pi * (.24 + .76 * max(t, 0))) ** .85 + .002
                for u in us:
                    k, tl = 1.0, t
                    if torn and lv.small:                                # a dog took the tip and a strip of the rear edge
                        k = 1 - .62 * bell(t, .55, .13) * (u > .2) - .35 * bell(t, .86, .08) * (u > .2)
                        tl = t * (.80 + .10 * u)
                    v.append(a + ax * L * tl + sd * u * w * k + fwd * (.058 * (u * k) ** 2 * (1 - .5 * t) - .020 + .022 * t * t + off * (1 - abs(u) ** 3)))
                    tt.append(t)
            n, v, tt = len(us), np.array(v), np.array(tt)
            f = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(ts) - 1) for j in range(n - 1)]
            q = f[n]
            if (np.dot(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]), fwd) > 0) == out:
                f = [g[::-1] for g in f]
            v, f = mirrored(v, f, s)
            fl.add(v, f, "hide", uv=np.stack([tt * L, np.tile(us, len(ts)) * .05], 1), tone=.34 if out else .58, fur=.9 if out else .62, tip=.5, ao=.95 if out else .30 + .6 * np.clip(tt, 0, 1), stain=.25 if torn else 0, w={f"ear.{S}": 1})
        m = np.array([s, 1, 1])
        for i in range(22 if lv.small else 6):                           # bristles along the edge and on the back
            t, e = rng.uniform(.0, .72 if torn else .95), rng.choice((-1, .1, .2) if torn else (-1, 1, .3))
            w = .072 * math.sin(math.pi * (.24 + .76 * t)) ** .85
            p = a + ax * L * t + sd * e * w * .92 + fwd * (.058 * e * e * (1 - .5 * t) - .020 + .022 * t * t)
            FL.card(fur, p * m, unit(ax * .8 + sd * e * .7 - fwd * .2) * m, unit(-fwd + sd * e * .4) * m, rng.uniform(.030, .055), .018, rng, rng.uniform(0, .3, 2), .25, segs=2, tone=rng.uniform(.05, .35), ao=.9, w={f"ear.{S}": 1})


def shaft(fl, F, W, near, rng):
    """Splintered wooden shaft that stuck in the back and healed in."""
    p, n = on_back(F, SHAFT[0], SHAFT[1])
    p, n = p * [-1, 1, 1], n * [-1, 1, 1]
    d = unit(n * .9 + np.array([-.10, .62, .05]))
    line = [p - d * .05, p + d * .08, p + d * .17 + [0, 0, .002], p + d * .245 + [.003, 0, .004]]
    v, f, t = horn(curve(line, 5), .0125, .0120, (1, 0, 0), 7, point=False, blunt=(.030, -.004, .046, .006, -.010, .020, .002))
    k = near(p)[0]
    w = {b: x[k] for b, x in W.items() if x[k] > .01}
    fl.add(v, f, "tooth", uv=lengthwise(v, t, .30, 7) * [1, .6], tone=.10 + .16 * t, stain=np.where(t < .3, .9, .0), ao=.9, w=w)


# ------------------------------------------------------------------ bristles
def crest(fur, F, lv, W, near, rng):
    """Bristles along the spine: the roots follow the back, the tips hang on the crest bones."""
    ys = np.linspace(-.84, .56, 58 if lv.small else 30)
    cy = [c[0] for c in CREST]
    for y0 in ys:
        for x0 in ((-.055, -.030, -.010, .010, .030, .055) if lv.small else (0,)):
            y, x = y0 + rng.uniform(-.010, .010), x0 + rng.uniform(-.008, .008)
            p, n = on_back(F, x, y)
            L = (.085 + .150 * bell(y, -.34, .36)) * rng.choice((.70, 1.0, 1.25)) * rng.uniform(.9, 1.1) * (.55 if abs(x0) > .05 else 1)
            k = near(p)[0]
            segs = 3 if lv.small else 2
            tip = np.repeat(np.linspace(0, 1, segs + 1), 2) ** .8 * (1 - ramp(-y, .76, .90) * .5)
            w = {b: q[k] * (1 - tip) for b, q in W.items() if q[k] > .02}
            hat = {"crest_1": np.interp(y, [cy[1], cy[0]], [0, 1]), "crest_2": np.interp(y, [cy[2], cy[1], cy[0]], [0, 1, 0]), "crest_3": np.interp(y, [cy[2], cy[1]], [1, 0])}
            w.update({b: tip * q for b, q in hat.items() if q > 0})
            FL.card(fur, p, unit(np.array([x * 5 + rng.normal(0, .10), 1, 0])), n, L, lv.wide * (.022 + .05 * L), rng, hair_uv(p[None], int(x < 0))[0], .95 + rng.normal(0, .14), curl=.35, sag=.02, segs=segs,
                    tone=rng.choice((.02, .12, .62), p=(.50, .30, .20)), ao=.95, w=w)


def locks(p, n):
    """Length, lift and distance of the bristles."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    hx, hy, hz = to_head(p)
    L, lift, gap = np.full(len(p), .058), np.full(len(p), .24), np.full(len(p), .0385)

    def zone(m, l, a, g):
        nonlocal L, lift, gap
        L, lift, gap = np.where(m, l, L), np.where(m, a, lift), np.where(m, g, gap)
    zone((z > .92) & (y > -.80) & (y < .5), .076, .34, .038)                                   # upper back, towards the crest
    zone((y < -.42) & (hy > -.83), .088, .38, .0365)                                              # neck
    zone((n[:, 2] < -.30) & (z > .42) & (z < .72) & (y > -.60) & (y < .42), .078, .36, .040)     # brisket and belly
    zone((n[:, 1] > .45) & (y > .42) & (z > .46), .060, .34, .038)                               # back of the thighs
    fr, hd = legs(p)
    zone((fr | hd) & (z > .30), .038, .26, .043)
    zone((hy < -.80) & (hy > -.97) & (hz < .80) & (hx > .05), .072, .46, .031)                   # whiskers of the cheek
    zone((hy < -.80) & (hy > -1.00) & (hz >= .80), .030, .14, .036)
    zone((hy <= -.97) & (hy > -1.14) & (hz < mouth_line(hy) - .045), .045, .40, .034)            # beard
    edge = naked(p)
    zone((edge > .02) & (edge < .55), .062, .20, .030)                                            # thick rim that hangs over the naked hide
    zone(edge >= .55, .034, .24, .080)                                                      # a few left on the naked hide
    bare = ((hy < -1.00) & ~((hy > -1.14) & (hz < mouth_line(hy) - .045))) | (z < .26) | (mouth_inside(p) > -.012) | ((length(p, n) <= 0) & (naked(p) < .02)) | ((np.abs(x) < .03) & (n[:, 2] > .5) & (z > .8))
    eyes_ = np.linalg.norm(np.stack([hx - EYE[0], hy - EYE[1], hz - EYE[2]], 1), axis=1) < .036
    return L, lift, np.where(bare | eyes_, 99, gap)


def coat(fur, lv, P, Q, N, W, ao, wounds, rng):
    near = FL.Near(P)
    p, n, _ = FL.scatter(P, Q, N, rng, lv.cards, lambda q: locks(q, N[near(q)])[2] * (1 if lv.small else 2.4), None, 48000 if lv.small else 5000)
    L, lift, _ = locks(p, n)
    d, i = comb(p, n), near(p)
    tn, st, wd, cut = tone(p, n), soil(p, n), wounds(p, n), wounds.gash(p, n)
    tn = np.where(naked(p) > .02, .25, tn)
    reg = {r: hair_uv(p, r) for r in range(8)}
    fr, hd = legs(p)
    for j in range(len(p)):
        if cut[j] < 1.25:
            continue
        s = int(p[j, 0] < 0)
        r = 2 + s if fr[j] else 4 + s if hd[j] else 6 + s if p[j, 1] > .755 else s
        l = L[j] * rng.choice((.65, 1.0, 1.40), p=(.40, .38, .22)) * rng.uniform(.88, 1.12) * (1 if lv.small else 1.3)
        a = rng.normal(0, .20)
        dj = unit(d[j] - n[j] * (d[j] @ n[j]))
        dj = dj * math.cos(a) + np.cross(n[j], dj) * math.sin(a)
        ww = {b: x[i[j]] for b, x in W.items() if x[i[j]] > .02}
        FL.card(fur, p[j], dj, n[j], l, lv.wide * (.015 + .20 * l) * rng.uniform(.8, 1.2), rng, reg[r][j], lift[j] + rng.normal(0, .06), curl=.50, sag=.05, segs=2 if l > .034 or not lv.small else 1,
                tone=np.clip(tn[j] + rng.choice((-.22, 0, .18)) + rng.normal(0, .05), 0, .86), ao=max(ao[i[j]], .45), stain=st[j], wound=wd[j], w=ww)
    k = near(np.array(J["t3"]))[0]
    for q in range(12 if lv.small else 3):                               # tuft of the tail
        t = rng.uniform(.55, 1.0)
        c = np.array(J["t2"]) * (1 - t) + np.array(J["t3"]) * t
        o = unit(np.array([rng.normal(), rng.normal(), 0]))
        FL.card(fur, c + o * .010, unit(np.array([0, .05, -1]) + o * .25), o, rng.uniform(.08, .14), .020 * lv.wide, rng, (rng.random(), rng.random()), .12, curl=.5, sag=0, segs=2, tone=.05, ao=.9, stain=-.3, w={"tail_3": 1})
    print("LOCKS", len(p))


def matted(fur, F, wounds, near, W, rng):
    """Short bristles, wet with blood, over the rims of the open gash."""
    for c, wn, lvl, down, size, code, kind, aspect, a in wounds.rows:
        if kind != OPEN:
            continue
        ca, sa = math.cos(a), math.sin(a)
        for i in range(34):
            u, sg = rng.uniform(-1.02, 1.02), 1 if i % 2 else -1
            vv = sg * aspect * (math.sqrt(max(1 - u * u, .02)) * rng.uniform(1.14, 1.40) + .06)
            p = c + (lvl * (u * ca - vv * sa) + down * (u * sa + vv * ca)) * size
            p = p - F.grad(p[None])[0] * F(p[None])[0]
            n = F.grad(p[None])[0]
            k = near(p)[0]
            d = comb(p[None], n[None])[0] + np.array([0, 0, -.4]) + rng.normal(0, .3, 3)
            FL.card(fur, p, unit(d), n, rng.uniform(.022, .042), rng.uniform(.009, .016), rng, hair_uv(p[None], int(p[0] < 0))[0], .24, segs=1, tone=.25, ao=.8, stain=rng.uniform(.55, 1.0), wound=(0, 0, 8, 0), w={b: x[k] for b, x in W.items() if x[k] > .02})


# ------------------------------------------------------------------ assembly
def quads(F, n):
    src = open(B.__file__).read()
    key = hashlib.md5((src[:src.find("def preview")] + str(n) + open(FL.__file__).read().split("def skin(")[1].split("# ---")[0]).encode()).hexdigest()[:12]
    store = os.environ.get("CREATURE_CACHE")
    path = f"{store}/boar_{key}.npz" if store else None
    if path and os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        return z["P"], [list(f) for f in z["Q"]]
    dense = lambda y: 1 + .75 * (1 - float(ramp(y, -1.02, -.82))) + .35 * float(ramp(y, .68, .76))
    must = [(s * v[0], v[1], v[2]) for v in ((.186, -.372, .025), (.153, .566, .025), (.155, .69, .398)) for s in (1, -1)]
    P, Q = FL.skin(F, (-.42, -1.50, -.03), (.42, .96, 1.34), .0115, n, dense=dense, relax=5, must=must)
    if path:
        q = np.empty(len(Q), object)
        q[:] = [list(f) for f in Q]
        np.savez(path, P=P, Q=q)
    return P, Q


def build(name, rig):
    lv = LEVELS[name]
    rng = np.random.default_rng(23)
    F = B.anatomy()
    wounds = wound_table(F)
    P0, Q0 = quads(F, lv.quads)
    full = (P0, Q0)
    if lv.tris:
        P0, Q0 = FL.coarse(F, P0, Q0, lv.tris)
    P, Q = FL.refine(P0, Q0, wounds.gash(P0, F.grad(P0)) < 1.6, 2 if lv.small else 1)
    for _ in range(2):
        P = P - F.grad(P) * np.clip(F(P), -.01, .01)[:, None]
    N = F.grad(P)
    W = FL.heat(P, Q, rig, ("root", "ear", "jaw", "eye", "lid", "tongue", "crest"))
    hy = to_head(P)[1]
    W = FL.smooth(W, Q, 4 if lv.small else 2, len(P), ramp(P[:, 2], .08, .22) * (1 - ramp(-hy, .86, .94)))
    W = jaw_weights(P, W)
    W = FL.smooth(W, Q, 2, len(P), (hy < -.74) * (1 - ramp(-hy, -CORNER - .01, -CORNER + .012)))
    g = wounds.gash(P, N)
    P = P - N * (.020 * np.sqrt(np.clip(1 - g * g, 0, 1)) - .0045 * bell(g, 1.25, .22))[:, None]
    k = ((g < 2.0) * 1.0)[:, None]
    shade = unit(N * (1 - k) + FL.vertex_normals(P, Q) * k)
    near = FL.Near(P)

    skin, fur, shell = Flesh(), Flesh(), Flesh()
    jaws(skin, lv)
    hooves(skin, lv)
    tail(skin, lv)
    eyes(skin, F, lv, wounds)
    ears(skin, fur, lv, rng)
    shaft(skin, F, W, near, rng)
    if lv.small:
        foam(skin, F, rng)
        flaps(skin, F, wounds, near, W, rng)
        matted(fur, F, wounds, near, W, rng)
    vs, fs = [V(q) for q in P], [list(q) for q in Q]
    for p in skin.p:
        fs += [[i + len(vs) for i in q] for q in p["f"]]
        vs += [V(q) for q in p["v"]]
    ao = FL.occlusion(P, shade, BVHTree.FromPolygons(vs, fs), .26)
    ao = ao * np.where(N[:, 2] < .3, .62 + .38 * ramp(P[:, 2], .0, .45), 1)
    crease = FL.hollows(F, P, N)
    ao = np.clip(ao * (1 + .85 * np.minimum(crease, 0) + .14 * np.maximum(crease, 0)), .05, 1)
    ln = length(P, N)
    ao = np.where(naked(P) > .3, np.maximum(ao, .62 * ao + .30), ao)                # hide is hard and smooth: no deep creases
    tn, st, wd = np.clip(tone(P, N) + .26 * crease * (ln > 0) - (.12 if not lv.small else 0), 0, 1), soil(P, N), wounds(P, N)
    solid = len(skin.p)
    for r, fs in split_seams(P, Q, region(P, N, Q)):
        used = np.unique(np.concatenate([np.array(q) for q in fs]))
        new = dict(zip(used.tolist(), range(len(used))))
        wet = r >= 8
        skin.add(P[used], [[new[i] for i in q] for q in fs], "mucosa" if wet else "hide", n=shade[used], uv=hair_uv(P[used], r), ao=ao[used] * (.75 if r == 8 else 1), tone=.60 if r == 8 else .66 if r == 9 else tn[used], tip=lv.coat,
                 fur=0 if wet else np.clip(ln / .006, 0, 1)[used], stain=.25 if r == 8 else st[used], w={b: x[used] for b, x in W.items() if x[used].max() > .004}, wound=wd[used])
    crest(fur, F, lv, W, near, rng)
    coat(fur, lv, P, Q, N, W, ao, wounds, rng)
    if lv.shells:
        Ps, Qs = FL.coarse(F, *full, lv.shell_tris)
        Ns = F.grad(Ps)
        i, ls = near(Ps), length(Ps, Ns)
        data = dict(ao=np.maximum(ao[i], .25), tone=np.clip(tone(Ps, Ns) + .26 * crease[i], 0, 1), fur=np.clip(ls / .006, 0, 1), stain=soil(Ps, Ns), wound=wounds(Ps, Ns), w={b: x[i] for b, x in W.items()})
        groups = []
        for r, fs in split_seams(Ps, Qs, region(Ps, Ns, Qs)):
            uv, used = np.zeros((len(Ps), 2)), np.unique(np.concatenate([np.array(q) for q in fs]))
            uv[used] = hair_uv(Ps[used], r)
            groups.append((r, fs, uv))
        for layer in range(lv.shells, 0, -1):
            for r, fs, uv in groups:
                if r < 8:
                    one = Flesh()
                    FL.shells(one, Ps, fs, Ns, comb(Ps, Ns), ls * layer / lv.shells, 1, uv, data, lean=1.0, fade=True)
                    for q in one.p:
                        q["tip"][:] = layer / lv.shells
                    shell.p += one.p
    print("TRIS", name, "skin", sum(len(q) - 2 for p in skin.p[solid:] for q in p["f"]), "solids", sum(len(q) - 2 for p in skin.p[:solid] for q in p["f"]), "locks", fur.tris(), "shells", shell.tris())
    out = []
    for fl, part, mat in ((skin, "_skin", "creature_boar"), (fur, "_fur", "creature_boar_fur"), (shell, "_shells", "creature_boar_fur")):
        if fl.p:
            for p in fl.p:
                if p["kind"] != FL.KIND["eye"]:
                    p["uv"] = p["uv"] * UVS
            out.append(fl.to_object(name + part, mat, rig))
    return out


# Checked poses, for review.sh turns=... (degrees about the model's axes, parents first) and lift=...
CREST_UP = "crest_1:20;0;0,crest_2:20;0;0,crest_3:20;0;0"
POSES = {
    "stretch": (0.1, "hips:-4;0;0,spine_2:-3;0;0,neck:4;0;0,head:-8;0;0,jaw:10;0;0,shoulder.L:-14;0;0,shoulder.R:-8;0;0,upper.L:-40;0;0,upper.R:-26;0;0,lower.L:6;0;0,lower.R:-4;0;0,hoof_F.L:18;0;0,hoof_F.R:10;0;0,thigh.L:40;0;0,thigh.R:28;0;0,shin.L:-12;0;0,shin.R:-6;0;0,hock.L:16;0;0,hock.R:12;0;0,tail_1:40;0;0" + "," + CREST_UP),
    "gather": (0.06, "hips:8;0;0,spine_1:6;0;0,spine_3:4;0;0,neck:-6;0;0,head:-8;0;0,jaw:6;0;0,upper.L:36;0;0,lower.L:-62;0;0,hoof_F.L:34;0;0,upper.R:20;0;0,lower.R:-44;0;0,hoof_F.R:26;0;0,thigh.L:-46;0;0,thigh.R:-34;0;0,shin.L:26;0;0,shin.R:18;0;0,hock.L:-14;0;0,hock.R:-10;0;0,tail_1:30;0;0" + "," + CREST_UP),
    "swing": (0, "spine_2:0;6;0,spine_3:0;10;0,neck:-8;24;0,head:-24;22;20,jaw:12;0;0,ear.L:20;0;0,ear.R:20;0;0" + "," + CREST_UP),
    "scrape": (0, "hips:-2;0;0,spine_3:3;0;0,neck:12;-6;0,head:-4;-6;0,jaw:8;0;0,shoulder.R:-8;0;0,upper.R:-26;0;0,lower.R:6;0;0,hoof_F.R:24;0;0,ear.L:24;0;0,ear.R:24;0;0,tail_1:20;8;0" + "," + CREST_UP),
    "hit": (0, "hips:3;0;5,spine_2:-5;0;4,neck:-16;-18;0,head:-14;-18;-12,jaw:24;0;0,upper.L:12;0;0,lower.L:-26;0;0,hoof_F.L:14;0;0,thigh.R:-10;0;0,shin.R:16;0;0,lid.L:-20;0;0,lid.R:-20;0;0,tail_1:0;20;0"),
}

LEVELS = {"great_boar": Level(), "great_boar_lod1": Level(tris=900, cards=150, wide=2.4, shells=0, small=False, sides=5, coat=.54)}
ASSETS = {"great_boar": Asset(custom=build, bones=BONES, soft={"all": ["hips"]}, budget=28000, size=(None, None, None)),          # 15,000 (+20 %) without the shells
          "great_boar_lod1": Asset(custom=build, bones=BONES, soft={"all": ["hips"]}, budget=2700, size=(None, None, None))}
