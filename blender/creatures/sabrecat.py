"""Sabre-toothed cat (CRT-B), 4 m at the shoulder: the apex predator of a battlefield that learned to open mechs.

The one idea: a scarred old alpha. One sabre whole, the other snapped; a torn ear; a milky eye with a scar through it,
the other amber; claw marks where no hair grows any more, two gashes that are still open. Flesh, blood and hair only.
After Smilodon populator: huge forequarters and neck, back that falls to the croup, tucked waist, bobbed tail.

Files: sabrecat_body.py (skeleton points and muscles in living size), flesh.py (fur, wounds, vertex data for any
creature), this module (what is where on the cat). Everything is built in living size and scaled by G at the end.

Meshes   <name>_skin (skin, teeth, claws, eyes; material creature), <name>_fur (locks; creature_fur),
         <name>_shells (layers of short fur; creature_fur, no shadow, may be hidden on weak machines)
Bones    root, hips, spine_1 .. spine_4, neck_1, neck_2, head, jaw, tongue_1, tongue_2, tail_1 .. tail_3,
         ear, eye, lid (.L/.R), front shoulder, upper, lower, paw_F, toe_F, claw_F, hind thigh, shin, hock, paw_B, claw_B
Faces -Y, origin on the ground below the middle of the trunk. The jaw is modelled 7 degrees open; turned by +83 about X
it gapes 90 degrees, by -5 it is shut. `wound` 0..1 (instance parameter) opens the cuts of WOUNDS with an onset.
"""
import hashlib
import math
import os
from dataclasses import dataclass

import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import flesh as FL
import sabrecat_body as B
import sculpt as SC
from aegis.assets import Asset
from flesh import FRESH, LINE, OLD, OPEN, Flesh, curve, horn, unit
from sabrecat_body import CORNER, EYE, G, H, HF, HS, HU, J, TOES_B, TOES_F, bell, lip_lo, lip_up, ramp, to_head


@dataclass
class Level:
    quads: int = 5600             # of the skin before the wounds are cut in
    cards: int = 3600             # locks of hair
    wide: float = 1.0             # width of the locks
    shells: int = 9              # layers of short fur, 0 = none
    shell_quads: int = 2300
    small: bool = True            # molars, whiskers, saliva, torn flaps
    sides: int = 7
    coat: float = .46             # height in the hair that the painted coat shows


# ------------------------------------------------------------------ skeleton
def bone_table():
    f, up = V((0, -1, 0)), V((0, 0, 1))
    b = {"root": ((0, 0, 0), (0, 0, .25), None, f), "hips": (J["sp0"], J["hips"], "root", up), "spine_1": (J["sp0"], J["sp1"], "hips", up), "spine_2": (J["sp1"], J["sp2"], "spine_1", up),
         "spine_3": (J["sp2"], J["sp3"], "spine_2", up), "spine_4": (J["sp3"], J["nk0"], "spine_3", up), "neck_1": (J["nk0"], J["nk1"], "spine_4", up), "neck_2": (J["nk1"], J["hd"], "neck_1", up),
         "head": (J["hd"], J["nose"], "neck_2", up), "jaw": (J["jaw0"], J["jaw1"], "head", up), "tongue_1": (J["tg0"], J["tg1"], "jaw", up), "tongue_2": (J["tg1"], J["tg2"], "tongue_1", up),
         "tail_1": (J["t0"], J["t1"], "hips", f), "tail_2": (J["t1"], J["t2"], "tail_1", f), "tail_3": (J["t2"], J["t3"], "tail_2", f)}
    look = V(HF) * .05
    side = {"ear": (J["ear0"], J["ear1"], "head", f), "eye": (J["eye"], J["eye"] + look, "head", up), "lid": (J["eye"], J["eye"] + look * .8, "head", up),
            "shoulder": (J["sh0"], J["sh1"], "spine_4", f), "upper": (J["sh1"], J["el"], "shoulder", f), "lower": (J["el"], J["wr"], "upper", f), "paw_F": (J["wr"], J["kn"], "lower", f),
            "toe_F": (J["kn"], J["tt"], "paw_F", up), "claw_F": (J["tt"], J["cl"], "toe_F", up),
            "thigh": (J["hp"], J["st"], "hips", f), "shin": (J["st"], J["ho"], "thigh", f), "hock": (J["ho"], J["bk"], "shin", f), "paw_B": (J["bk"], J["bt"], "hock", up), "claw_B": (J["bt"], J["bc"], "paw_B", up)}
    for s, m in (("L", 1), ("R", -1)):
        for n, (h, t, p, r) in side.items():
            b[f"{n}.{s}"] = (V((h.x * m, h.y, h.z)), V((t.x * m, t.y, t.z)), f"{p}.{s}" if p in side else p, r)
    return {n: (V(h) * G, V(t) * G, p, r) for n, (h, t, p, r) in b.items()}


BONES = bone_table()


# ------------------------------------------------------------------ wounds
# side (+1 left, -1 right), y, z, half length (living size), kind, width : length, angle (0 level, 90 upright), onset
WOUNDS = [
    (-1, .035, .850, .175, OPEN, .20, 152, 0), (1, -.455, .835, .135, OPEN, .22, 62, 0),
    (-1, -.205, .930, .105, OLD, .10, 35, 0), (1, .540, .800, .150, OLD, .10, 140, 0), (1, -.080, .960, .130, OLD, .09, 25, 0),
    (1, .100, .830, .160, FRESH, .13, 35, .20), (-1, .560, .800, .150, FRESH, .13, 50, .40), (-1, -.700, .900, .120, FRESH, .13, 120, .55), (1, -.740, .900, .115, FRESH, .13, 55, .70),
    (-1, -.400, .440, .075, FRESH, .15, 30, .30), (1, -.400, .400, .070, FRESH, .15, 150, .60)]


def on_side(F, s, y, z):
    x = np.linspace(.45, .01, 900)
    q = np.stack([x, 0 * x + y, 0 * x + z], 1)
    p = q[np.argmax(F(q, False) < 0)]
    n = F.grad(p[None], False)[0]
    return p * [s, 1, 1], n * [s, 1, 1]


def wound_table(F):
    rows = [(*on_side(F, s, y, z), size, k, a, ang, on) for s, y, z, size, k, a, ang, on in WOUNDS]
    e = H(-EYE[0] - .010, EYE[1] + .006, EYE[2] + .004)                       # the line through the blind eye
    rows.append((e, unit(HF * .55 - np.array([.8, 0, 0]) + HU * .25), .085, LINE, .075, 72, 0))
    return FL.Wounds(rows)


# ------------------------------------------------------------------ maps on the skin: all in living size
def axis_z(y):
    return np.interp(y, [-1.35, -.90, -.60, -.30, .10, .40, .70], [.84, .93, .90, .82, .85, .87, .88])


def girth(y):
    return np.interp(y, [-1.30, -1.05, -.85, -.55, -.25, .25, .55, .75], [.07, .11, .16, .24, .28, .19, .23, .12])


def leg_axis(z, hind):
    k = [(.0, -.54), (.07, -.50), (.20, -.428), (.57, -.345), (.80, -.47)] if not hind else [(.0, .52), (.07, .585), (.31, .69), (.55, .36), (.80, .50)]
    return np.interp(z, [a for a, _ in k], [b for _, b in k])


def mouth_inside(p):
    """Above 0 inside the mouth: palate, floor, throat."""
    x, f, u = to_head(p)
    slot = np.minimum(np.minimum(lip_up(f) - u, u - lip_lo(f)), f - CORNER) + .008
    pal = .10 - (np.linalg.norm(np.stack([x / .043, (f - .205) / .112, (u + .068) / .034], 1), axis=1) - 1)
    flo = .14 - (np.linalg.norm(np.stack([x / .032, (f - .212) / .092, (u + .106 + .12 * (f - .212)) / .024], 1), axis=1) - 1)
    thr = .046 - np.linalg.norm(np.stack([x, u + .099], 1), axis=1)
    thr = np.where((f > .05) & (f < .21), thr, -1)
    return np.maximum.reduce([np.where((slot > 0) & (np.abs(x) < .058), .01, -1), pal, flo, thr])


def region(P, N, Q):
    """Per face: 0/1 trunk left/right, 2..5 legs, 6/7 rump and tail, 8 mouth."""
    c = np.array([P[f].mean(0) for f in Q])
    n = unit(np.array([N[f].mean(0) for f in Q]))
    x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
    s = (c[:, 0] < 0).astype(int)
    r = s.copy()
    r = np.where(((n[:, 1] > .72) & (y > .45) & (z > .4)) | (y > .80), 6 + s, r)
    r = np.where((n[:, 1] < -.72) & (y > .20) & (z > .55) & (z < .80), 6 + s, r)                # front of the thigh
    r = np.where((z < .56) & (y < -.05) & (x > .10), 2 + s, r)
    r = np.where((z < .60) & (y > .26) & (x > .05), 4 + s, r)
    return np.where(mouth_inside(c) > 0, 8, r)


def hair_uv(P, r):
    """Metres (living size) with U along the hair, for the vertices of one region."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    odd = r % 2
    if r < 2:
        a = np.arctan2(x, z - axis_z(y))
        uv = np.stack([y + .10 * a, a * girth(y) - .30 * (y + .2) * np.sin(a)], 1)
    elif r < 6:
        hind = r > 3
        a = np.arctan2(y - leg_axis(z, hind), x - (.157 if hind else .195))
        if (a.max() - a.min()) > math.pi:
            a = np.where(a < 0, a + 2 * math.pi, a)
        uv = np.stack([-z - .8 * np.minimum(y - (.585 if hind else -.50), 0) * (z < .11), a * .075], 1)
    elif r < 8:
        uv = np.stack([-z + .3 * y, x], 1)
    else:
        uv = np.stack([-y, P[:, 0] + .7 * z], 1)
    return uv + np.array([.31, 1.17]) * odd


def split_seams(P, Q, reg):
    """Groups (region, faces) whose UV is continuous; faces over the seam of a leg go to their own group."""
    out = []
    for r in range(9):
        fs = [f for f, k in zip(Q, reg) if k == r]
        if 2 <= r < 6 and fs:
            hind = r > 3
            a = np.arctan2(P[:, 1] - leg_axis(P[:, 2], hind), np.abs(P[:, 0]) - (.157 if hind else .195))
            over = [max(a[i] for i in f) - min(a[i] for i in f) > math.pi for f in fs]
            out.append((r, [f for f, o in zip(fs, over) if not o]))
            fs = [f for f, o in zip(fs, over) if o]
        if fs:
            out.append((r, fs))
    return out


def comb(P, N):
    """Lie of the hair."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    sg = np.sign(P[:, 0])
    hx, f, u = to_head(P)
    d = np.stack([0 * y, 1 + 0 * y, -.55 * (1 - np.abs(N[:, 2])) - .25 * ramp(-N[:, 2], .2, .8)], 1)
    neck = (ramp(-y, .40, .55) * ramp(-N[:, 2], -.75, .1))[:, None]
    d = d * (1 - neck) + np.array([0, .75, -1.0]) * neck
    leg = ((z < .56) & (y < -.05) & (x > .10)) | ((z < .60) & (y > .26) & (x > .05))
    d[leg] = [0, .14, -1]
    d[leg & (z < .10)] = [0, -1, -.45]
    rump = (N[:, 1] > .6) & (y > .45) & ~leg
    d[rump] = [0, .2, -1]
    d[(N[:, 1] < -.66) & (y > .20) & (z > .5) & (z < .8)] = [0, .1, -1]
    d[y > .80] = [0, .45, -1]
    head = f > .02
    back = -HF + .25 * HU * (u > 0)[:, None] - .65 * HU * ((u < -.02) & (hx > .03) | (u < -.13))[:, None]
    d = np.where(head[:, None], back, d)
    d[:, 0] += .10 * sg * (head | (y < -.4)) + .38 * sg * ramp(N[:, 2], .2, .8) * ramp(-y, .34, .50) * ~head       # the mane falls to both sides
    return unit(d)


def length(P, N):
    """Length of the short fur: 0 on nose, lips, rims of the eyes, pads and in the mouth."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, f, u = to_head(P)
    l = .0120 + .018 * ramp(-y, .36, .50) + .009 * ramp(-N[:, 2], .3, .8) * (z > .45)
    l = l - .0035 * (1 - ramp(z, .35, .62)) - .003 * (1 - ramp(z, .06, .16))
    l = np.where(f > .0, .024 - .017 * ramp(f, .02, .17) - .0035 * ramp(f, .22, .30), l)
    pad = (z < .034) & (N[:, 2] < -.35)
    nose = (f > .318) & (u > -.012) & (u < .047) & (np.abs(P[:, 0]) / HS < np.interp(u, [-.012, .004, .018, .034, .046], [.005, .011, .024, .033, .027]))     # triangle
    lid = np.linalg.norm(np.stack([hx - EYE[0], f - EYE[1] - .006, (u - EYE[2]) * 1.25], 1), axis=1) < .0290
    lips = (f > CORNER - .012) & ((np.abs(u - lip_up(f)) < .0085) | (np.abs(u - lip_lo(f)) < .0095)) & (f < .36)
    return np.where(pad | nose | lid | lips | (mouth_inside(P) > -.002), 0, l)


def tone(P, N):
    """Coat: pale belly, throat and chin, dark mane, ridge and legs. Bare skin: 0 black, 1 pink."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, f, u = to_head(P)
    t = .50 + .40 * ramp(-N[:, 2], .15, .75) * ramp(z, .42, .55) * (1 - .7 * ramp(x, .12, .20) * (y > .25))
    t = t - .30 * ramp(N[:, 2], .72, .95) * ramp(z, .9, 1.0)
    t = t - .16 * ramp(z, .80, 1.0) - .30 * ramp(-y, .34, .48) * (1 - ramp(-y, .86, .98)) * ramp(z, .62, .80)
    t = t - .26 * (1 - ramp(z, .12, .40))
    face = .50 - .24 * ramp(u, .06, .10) * (1 - ramp(f, .12, .22)) + .42 * ramp(f, .225, .275) * (u < .010) + .36 * ramp(-u, .09, .13)        # pale whisker pads and chin
    face = face - .34 * bell(f, .250, .016) * (u < .036) * (u > -.03) * (hx < .075) + .30 * bell(f, .218, .022) * bell(u, .084, .014) - .25 * bell(f, CORNER, .03) * bell(u, -.06, .02)
    t = np.where(f > .03, face, t)
    bare = length(P, N) <= 0
    return np.clip(np.where(bare, np.where(z < .05, .22, .04), t), 0, 1)


def soil(P, N):
    """+ blood on muzzle, chin, throat and forepaws, - mud on the lower legs."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    hx, f, u = to_head(P)
    b = .78 * ramp(f, .17, .28) * ramp(-u, -.005, .040) * (1 - .38 * ramp(-u, .09, .13)) + .28 * ramp(-u, .11, .15) * ramp(f, .08, .2)
    b = np.maximum(b, .52 * ramp(-y, .55, .70) * ramp(-N[:, 2], .25, .75) * (f < .1))
    b = np.maximum(b, .60 * (1 - ramp(z, .07, .30)) * (y < -.2))
    m = .74 * (1 - ramp(z, .10, .40)) * (y > .2) + .60 * bell(z, .27, .09) * (y < -.2) + .30 * (1 - ramp(z, .40, .60)) * ramp(-N[:, 2], .0, .6)
    return np.where(b > .12, b, -np.clip(m, 0, 1))


def rib_shade(P):
    """The skin sinks in between the ribs (same wave as `ribs` in sabrecat_body.py)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    m = ramp(y, -.20, -.06) * (1 - ramp(y, .20, .34)) * ramp(z, .60, .68) * (1 - ramp(z, .92, 1.0)) * ramp(x, .09, .15)
    return m * np.sin((y - .42 * (z - .75)) * 2 * math.pi / .105)


def jaw_weights(P, W):
    x, f, u = to_head(P)
    fj, uj = .060, -.062
    ang = np.degrees(np.arctan2(-(u - uj), f - fj))
    wrap = ramp(ang, -28, 46)
    k = wrap + ((u < (lip_up(f) + lip_lo(f)) / 2) - wrap) * ramp(f, CORNER - .004, CORNER + .030)
    k = k * ramp(f, -.05, .085) * (u < .03)
    near = sum(W[n] for n in ("head", "neck_2", "neck_1") if n in W)
    W["jaw"] = k * near
    for n in ("head", "neck_2", "neck_1"):
        W[n] = W[n] * (1 - k)
    return W


# ------------------------------------------------------------------ hard and wet parts
def mirrored(v, f, s):
    v = np.asarray(v, float)
    return (v, f) if s > 0 else (v * [-1, 1, 1], [q[::-1] for q in f])


def lengthwise(v, t, L, n):
    """UV of a horn: along it, and around it."""
    return np.stack([np.asarray(t) * L, np.tile(np.linspace(0, .05, n), len(v) // n)], 1)


def teeth(fl, lv):
    def put(line, wide, flat, side, bone, s=1, sides=None, n=None, root=0.0, **k):
        sides = sides or lv.sides - 1
        line = curve(line, n or (5 if lv.small else 3))
        v, f, t = horn(line, wide * HS, flat * HS, side, sides, **k)
        L = float(np.linalg.norm(np.diff(line, axis=0), axis=1).sum())
        v, f = mirrored(v, f, s)
        red = .55 * ramp(t, .35, 1.0) if wide > .012 else .35 * (1 - t)
        fl.add(v, f, "tooth", uv=lengthwise(v, t, L, sides) + [s * .3, wide * 9], tone=np.clip(root + t * 1.3, 0, 1), stain=red, ao=.45 + .55 * ramp(t, 0, .35), w={bone: 1})
    side = (1, 0, 0)
    for s in (1, -1):                                                    # sabres; the left one is snapped off
        path = [H(.058, .288, -.035), H(.068, .297, -.115), H(.077, .281, -.208), H(.081, .243, -.305)]
        if s > 0:
            path = list(curve(path, 12)[:8])
            put(path, .0195, .0115, side, "head", s, 9, 6, point=False, blunt=(.010, -.004, .016, .002, -.012, .006, .013, -.006, .0))
        else:
            put(path, .0195, .0115, side, "head", s, 9, 9, power=2.1)
    for s in (1, -1):
        for i, (x, f) in enumerate(((.0065, .326), (.0195, .321), (.0325, .311))):
            u = lip_up(f) + .012
            put([H(x, f, u), H(x * 1.03, f + .006, u - .018), H(x * 1.05, f + .001, u - .036 - .004 * i)], .0060, .0058, side, "head", s)
            g = .306 - .005 * i * i
            u = lip_lo(g) - .010
            put([H(x * .80, g, u), H(x * .82, g + .005, u + .015), H(x * .84, g + .002, u + .029)], .0050, .0048, side, "jaw", s)
        u = lip_lo(.282) - .012
        put([H(.034, .283, u), H(.036, .292, u + .022), H(.036, .286, u + .046)], .0085, .0070, side, "jaw", s)
        if not lv.small:
            continue
        for f, h, w in ((.250, .016, .009), (.222, .027, .016), (.187, .018, .012)):       # shearing teeth
            u = lip_up(f) + .012
            put([H(.052, f, u), H(.053, f, u - h * .6), H(.053, f - .003, u - h - .010)], w, .0055, side, "head", s, 6, 4, power=1.3)
        for f, h, w in ((.255, .015, .009), (.226, .022, .013), (.190, .027, .016)):
            u = lip_lo(f) - .010
            put([H(.043, f, u), H(.043, f, u + h * .6), H(.043, f - .002, u + h + .008)], w, .0055, side, "jaw", s, 6, 4, power=1.3)


def gums(fl, lv):
    for arch, line, bone, dy in ((((.050, .150), (.051, .215), (.051, .255), (.050, .284), (.034, .302), (.012, .314)), lip_up, "head", .013), (((.043, .150), (.041, .215), (.037, .252), (.032, .282), (.018, .293), (.007, .297)), lip_lo, "jaw", -.008)):
        pts = [H(x, f, line(f) + dy) for x, f in arch]
        pts = pts + [p * [-1, 1, 1] for p in pts[::-1]]
        path = curve(pts, 25 if lv.small else 13)
        rings = []
        for i, p in enumerate(path):
            t = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            s = unit(np.cross(t, HU))
            k = .0105 * HS * (1 + .16 * math.sin(i * 2.1))
            rings.append([p + s * math.cos(a) * k + HU * math.sin(a) * k * 1.25 for a in np.linspace(0, 2 * math.pi, 7)[:-1]])
        v, f = FL.loft(rings, True, True)
        fl.add(v, f, "mucosa", ao=.72, tone=.64, stain=.30, w={bone: 1})


def tongue(fl, lv):
    path = curve([H(0, .110, -.106), J["tg0"], J["tg1"], J["tg2"], H(0, .318, -.104)], 10 if lv.small else 6)
    n, m = 10, len(path)
    rings, W = [], {k: [] for k in ("jaw", "tongue_1", "tongue_2")}
    for i, p in enumerate(path):
        t = i / (m - 1)
        w = HS * .0265 * (1 - .30 * t) * math.sqrt(max(1 - max(0, t - .80) ** 2 * 22, .05))
        r = []
        for j in range(n):
            a = 2 * math.pi * j / n
            x = math.cos(a)
            r.append(p + np.array([x * w, 0, 0]) + HU * HS * (.0085 * math.sin(a) + .008 * x * x - .002))
        rings.append(r)
        k1, k2 = float(ramp(t, .15, .40)), float(ramp(t, .50, .80))
        for b, x in (("jaw", 1 - k1), ("tongue_1", k1 * (1 - k2)), ("tongue_2", k1 * k2)):
            W[b] += [x] * n
    v, f = FL.loft(rings, True, True)
    fl.add(v, f, "tongue", tone=.95, ao=np.repeat(np.linspace(.40, .95, m), n), stain=.15, w=W)


def claws(fl, lv):
    for s, S in ((1, "L"), (-1, "R")):
        for toes, x0, y0, z0, bone, L in ((TOES_F, .192, -.606, .036, "claw_F", .062), (TOES_B, .157, .478, .031, "claw_B", .046)):
            for dx, dy, k in toes:
                x, y = x0 + dx * 1.16, y0 + dy
                d = np.array([dx * 2.2, -1, 0])
                p = np.array([x, y + .004, z0 + .004])
                line = [p, p + unit(d) * L * .45 + [0, 0, .012], p + unit(d) * L * .88 + [0, 0, -.004], p + unit(d) * L * 1.0 + [0, 0, -z0 + .002]]
                v, f, t = horn(curve(line, 6 if lv.small else 4), .0150 * k, .0090 * k, (1, 0, 0), lv.sides - 1, power=1.7)
                v, f = mirrored(v, f, s)
                fl.add(v, f, "claw", uv=lengthwise(v, t, L, lv.sides - 1) + [dx, 0], tone=t, ao=.5 + .5 * ramp(t, 0, .3), stain=(.55 if bone == "claw_F" else -.5) * (1 - .6 * t), w={f"{bone}.{S}": 1})
        if lv.small:                                                     # dew claw
            line = [np.array(q) for q in ((.122, -.452, .168), (.108, -.478, .158), (.104, -.494, .130), (.108, -.492, .108))]
            v, f, t = horn(curve(line, 5), .012, .008, (1, .3, 0), 6, power=1.7)
            v, f = mirrored(v, f, s)
            fl.add(v, f, "claw", uv=lengthwise(v, t, .07, 6), tone=t, stain=.3, w={f"paw_F.{S}": 1})


def eyes(fl, lv, wounds):
    r = .0222 * HS
    for s, S in ((1, "L"), (-1, "R")):
        c = H(EYE[0] - .0035, EYE[1] - .0045, EYE[2])
        z = unit(HF * .88 + np.array([.48, 0, 0]) + HU * .06)
        x = unit(np.cross(HU, z))
        y = np.cross(z, x)
        x, y = x * math.cos(.26) + y * math.sin(.26), y * math.cos(.26) - x * math.sin(.26)      # slanted: outer corner high
        at = lambda q, k=1.0: c + (x * q[0] + y * q[1] + z * q[2]) * r * k
        n = 14 if lv.small else 8
        rows, uv = [], []
        for a in np.linspace(.02, 1.75, 7 if lv.small else 4):
            ring = [(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a) * (1.0 + .10 * max(0, 1 - a / .7))) for b in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
            rows.append([at(q) for q in ring])
            uv += [(q[0], q[1]) for q in ring]
        v, f = FL.loft(rows, True, False)
        v, f = mirrored(v, f, s)
        fl.add(v, f, "eye", n=unit(v - c * [s, 1, 1]), uv=uv, tone=0 if s > 0 else 1, ao=.85, w={f"eye.{S}": 1})
        # lids: the upper one hangs low over the inner corner, lower still over the blind eye
        m = 9 if lv.small else 6
        for up in (1, -1):
            v, t, k_ = [], [], 4
            for i, q in enumerate(np.linspace(-.97, .97, m)):
                rho = math.sqrt(1 - q * q)
                e = (.34 + .28 * q - (.12 if s < 0 else 0)) if up > 0 else -.50 - .05 * q      # local x points outwards on both sides after mirroring
                b0 = math.asin(np.clip(e / max(rho, .2), -.95, .95))
                for j, (b, k) in enumerate(((b0, 1.0), (b0, 1.13), (b0 + up * .5, 1.20), (up * 1.75, 1.22))):
                    v.append(at((q, rho * math.sin(b), rho * math.cos(b)), k))
                    t.append(j)
            f = [[i * k_ + j, i * k_ + j + 1, (i + 1) * k_ + j + 1, (i + 1) * k_ + j] for i in range(m - 1) for j in range(k_ - 1)]
            v = np.array(v)
            if np.dot(np.cross(v[f[1][1]] - v[f[1][0]], v[f[1][2]] - v[f[1][0]]), v[f[1][0]] - c) < 0:
                f = [q[::-1] for q in f]
            t = np.array(t)
            v, f = mirrored(v, f, s)
            nn = unit(v - c * [s, 1, 1])
            fl.add(v, f, "hide", n=nn, uv=np.stack([t * .01, np.repeat(np.linspace(0, .05, m), k_)], 1), tone=np.where(t < 2, .03, .22), fur=np.where(t < 2, 0, .9), tip=.4, ao=np.where(t == 0, .5, .8),
                   wound=wounds(v, nn), w={f"lid.{S}" if up > 0 else "head": 1})


def ears(fl, fur, lv, rng):
    for s, S in ((1, "L"), (-1, "R")):
        a, tip = np.array(J["ear0"]) - HU * .012, np.array(J["ear1"])
        ax = unit(tip - a)
        fwd = np.array([.42, -.86, .20])
        fwd = unit(fwd - ax * (fwd @ ax))
        sd = np.cross(ax, fwd)
        th = np.linspace(-.18, math.pi + .18, 15 if lv.small else 9)
        L = .084
        rim = np.array([L * (1.0 + .0 * q) for q in th])
        if s < 0 and lv.small:                                           # bitten off long ago
            rim[3:9] *= [.86, .52, .40, .58, .47, .80]
        rs = (0, .38, .72, .93, 1.0)
        for off, out in ((0, True), (.0055, False)):
            v, t = [], []
            for q, R in zip(th, rim):
                for k in rs:
                    x, y = math.cos(q) * R * k * .78, max(math.sin(q), -.1) * R * k
                    cup = .030 * (abs(x) / (L * .78)) ** 1.8 - .016 * math.sin(min(k, 1) * math.pi * .5) + .010 * k * k
                    v.append(a + sd * x + ax * y + fwd * (cup + off * (1 - k ** 4)))
                    t.append(k)
            n, v, t = len(rs), np.array(v), np.array(t)
            f = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(th) - 1) for j in range(n - 1)]
            q = f[n + 1]
            if (np.dot(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]), fwd) > 0) == out:
                f = [g[::-1] for g in f]
            v, f = mirrored(v, f, s)
            fl.add(v, f, "hide", uv=np.stack([t * L, np.repeat(th, n) * .13], 1), tone=.30 if out else .10 + .32 * t ** 2, fur=.9 if out else .22 + .7 * t ** 2, tip=.5, ao=.95 if out else .22 + .55 * t ** 1.5, w={f"ear.{S}": 1})
        m = np.array([s, 1, 1])
        for i in range(14 if lv.small else 4):                           # the coat of the head runs up over the base of the ear
            q = rng.uniform(.1, math.pi - .1)
            p = a + sd * math.cos(q) * L * .66 + ax * rng.uniform(-.004, .018) - fwd * .010 * math.sin(q)
            FL.card(fur, p * m, unit(ax + sd * math.cos(q) * .3 - fwd * .1) * m, unit(-fwd + sd * math.cos(q) * .6) * m, rng.uniform(.030, .055), .020, rng, rng.uniform(0, 1, 2), .15, segs=2, tone=.34, ao=.9, w={f"ear.{S}": 1})
        for i in range((12 if s > 0 else 5) if lv.small else 0):         # pale hair in the shell of the ear
            p = a + sd * rng.uniform(-.03, .03) + ax * rng.uniform(.0, .04) + fwd * .004
            FL.card(fur, p * m, unit(ax * 1.0 + sd * rng.uniform(-.5, .5) + fwd * .3) * m, unit(fwd) * m, rng.uniform(.035, .055), .018, rng, rng.uniform(0, 1, 2), .2, segs=2, tone=.72, ao=.70, w={f"ear.{S}": 1})


def wet_threads(fl, rng):
    """Saliva between the jaws (it stretches when the jaw opens) and drops from the chin."""
    def thread(a, b, sag, r, wa, wb):
        path = [a + (b - a) * t + np.array([0, 0, -sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, 7)]
        v, ww = [], []
        for i, p in enumerate(path):
            t = i / 6
            k = r * (1.0 - 1.3 * t * (1 - t) + .7 * bell(t, .72, .08))
            v += [p + k * np.array([math.cos(q), math.sin(q), 0]) for q in (0, 2.09, 4.19)]
            ww += [t] * 3
        f = [[i * 3 + j, i * 3 + (j + 1) % 3, i * 3 + 3 + (j + 1) % 3, i * 3 + 3 + j] for i in range(6) for j in range(3)]
        v, ww = np.array(v), np.array(ww)
        c = np.repeat(path, 3, 0)
        q = f[0]
        if np.dot(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]), v[q[0]] - c[q[0]]) < 0:
            f = [g[::-1] for g in f]
        w = {wa: 1.0} if wa == wb else {wa: 1 - ww, wb: ww}
        fl.add(v, f, "saliva", n=unit(v - c), w=w)
    for x, f in ((.053, .205), (-.052, .232), (.046, .255), (-.050, .178), (-.030, .300)):
        thread(H(x, f, lip_up(f) + .004), H(x * .86, f - .012, lip_lo(f) + .002), rng.uniform(.002, .010), rng.uniform(.0011, .0019), "head", "jaw")
    for x, f, L in ((.030, .312, .055), (-.018, .318, .090), (-.040, .285, .040)):
        p = H(x, f, lip_lo(f) - .030)
        thread(p, p + np.array([0, .004, -L]), 0, .0016, "jaw", "jaw")
    for L, x in ((.070, .083), (.045, -.084)):                           # from the sabres
        p = H(x, .285, -.20)
        thread(p, p + np.array([0, .002, -L]), 0, .0013, "head", "head")


def flaps(fl, F, wounds, near, W, rng):
    """Shreds of hide that hang from the rims of the open gashes, hair outside, wet inside."""
    for c, wn, lvl, down, size, code, kind, aspect, a in wounds.rows:
        if kind != OPEN:
            continue
        ca, sa = math.cos(a), math.sin(a)
        for i, u in enumerate((-.50, .30, -.15)):
            sg = 1 if i < 2 else -1
            sg = sg if ca > 0 else -sg
            u += rng.uniform(-.10, .10)
            vv = sg * aspect * math.sqrt(1 - u * u) * 1.06
            g = lambda uu, ww: c + (lvl * (uu * ca - ww * sa) + down * (uu * sa + ww * ca)) * size
            p = g(u, vv)
            p = p - F.grad(p[None])[0] * F(p[None])[0]
            n = F.grad(p[None])[0]
            along = unit(lvl * ca + down * sa)
            out = unit((down * ca - lvl * sa) * sg + np.array([0, 0, -.5]))
            hw, L = rng.uniform(.030, .055), rng.uniform(.018, .034)
            v, t = [], []
            for j in range(4):
                k = j / 3
                q = p - out * .006 + out * L * (k - .25 * k * k) + n * (.003 + .009 * math.sin(k * 2.2))
                h = hw * (1 - .8 * k ** 1.3)
                skew = along * hw * .55 * k * (1 if i % 2 else -1)
                v += [q - along * h * rng.uniform(.8, 1.1) + skew, q + n * .004 * (1 - k) + skew, q + along * h * rng.uniform(.7, 1.1) + skew]
                t += [k] * 3
            v, t = np.array(v), np.array(t)
            f = [[j * 3 + m, j * 3 + m + 1, j * 3 + m + 4, j * 3 + m + 3] for j in range(3) for m in range(2)]
            if np.dot(np.cross(v[1] - v[0], v[3] - v[0]), n) < 0:
                f = [q[::-1] for q in f]
            k = near(p)[0]
            w = {b: x[k] for b, x in W.items() if x[k] > .01}
            fl.add(v, f, "hide", uv=np.stack([t * L, np.tile([-hw, 0, hw], 4)], 1) + [i * .2, .1], tone=.4, fur=.8, tip=.45, stain=.75, ao=.9, w=w)
            fl.add(v - vertex_offset(v, f, .0016), [q[::-1] for q in f], "mucosa", tone=.9, stain=.8, ao=.7, w=w)


def matted(fur, F, wounds, near, W, N, rng):
    """Short locks, wet with blood, that hang over the rims of the open gashes."""
    for c, wn, lvl, down, size, code, kind, aspect, a in wounds.rows:
        if kind != OPEN:
            continue
        ca, sa = math.cos(a), math.sin(a)
        for i in range(46):
            u, sg = rng.uniform(-1.02, 1.02), 1 if i % 2 else -1
            vv = sg * aspect * (math.sqrt(max(1 - u * u, .02)) * rng.uniform(1.14, 1.40) + .06)
            p = c + (lvl * (u * ca - vv * sa) + down * (u * sa + vv * ca)) * size
            p = p - F.grad(p[None])[0] * F(p[None])[0]
            n = F.grad(p[None])[0]
            k = near(p)[0]
            d = comb(p[None], n[None])[0] + np.array([0, 0, -.5]) + rng.normal(0, .35, 3)
            FL.card(fur, p, unit(d), n, rng.uniform(.022, .046), rng.uniform(.010, .018), rng, hair_uv(p[None], int(p[0] < 0))[0], .22, segs=2, tone=.35, ao=.8, stain=rng.uniform(.55, 1.0),
                    wound=(0, 0, 8, 0), w={b: x[k] for b, x in W.items() if x[k] > .02})


def vertex_offset(v, f, d):
    return FL.vertex_normals(v, f) * d


def whiskers(fur, rng):
    for s in (1, -1):
        for i in range(9):
            f, u = .304 - .015 * (i % 4), -.016 - .013 * (i // 4)
            p = H(.084, f, u) * [s, 1, 1]
            d = unit(np.array([s * 1.0, .25, 0]) - HF * rng.uniform(-.35, .5) + HU * rng.uniform(-.25, .30))
            L = rng.uniform(.10, .19)
            path = [p + d * L * t + np.array([0, .25, -.55]) * L * .5 * t * t for t in np.linspace(0, 1, 5)]
            v, t = [], []
            for j, q in enumerate(path):
                k = .0010 * (1 - j / 4.6)
                v += [q + HU * k, q - HU * k]
                t += [j / 4] * 2
            fl = [[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(4)]
            fur.add(v, fl, "whisker", n=np.tile(unit(np.array([0, -.2, 1.])), (10, 1)), uv=np.stack([np.array(t) * L, np.tile([0, .002], 5)], 1), tip=t, w={"head": 1})


# ------------------------------------------------------------------ long hair
def locks(p, n):
    """Length, lift and distance of the locks at points of the skin."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    hx, f, u = to_head(p)
    L = np.where(z > .60, .040, .026)
    lift = np.full(len(p), .17)
    gap = np.where(z > .60, .072, .056)

    near_head = ramp(-y, .26, .62)                                       # 0 at the shoulder (short, lies flat) .. 1 at the neck

    def zone(m, l, a, g):
        nonlocal L, lift, gap
        L, lift, gap = np.where(m, l, L), np.where(m, a, lift), np.where(m, g, gap)
    zone((z > .74) & (y < -.16) & (y > -.60), .036 + .050 * near_head, .22, .034)                       # shoulders: grows out of the coat
    zone((n[:, 2] < -.35) & (z > .50) & (z < .84) & (y > -.30) & (y < .45), .072, .40, .030)            # belly
    zone((n[:, 1] > .35) & (z < .66) & (z > .28) & (y < -.10), .062, .42, .029)                         # elbows, back of the forearm
    zone((n[:, 1] > .45) & (y > .50) & (z > .48), .058, .38, .036)                                      # back of the thighs
    zone((n[:, 1] > .35) & (z < .40) & (z > .12) & (y > .55), .040, .40, .030)
    zone(y > .78, .095, .34, .022)                                                                      # tail
    neck = (y < -.40) & (f < .035) & (z > .55)
    zone(neck, .080 + near_head * (.065 + .070 * ramp(-n[:, 2], -.5, .6)), .56, .0228)                  # ruff, longest at the throat
    zone((x < .070) & (n[:, 2] > .4) & (y < .05) & (f < .06), .045 + .105 * near_head, .85, .0185)      # mane line
    zone((f >= .035) & (f < .130) & (hx > .070) & (u < .03), .098, .58, .0205)                           # cheeks
    zone((f >= .035) & (f < .165) & (u < -.120), .088, .45, .025)                                       # under the jaw
    zone((f >= .035) & (f < .165) & (u > .02), .034, .25, .030)
    zone((f > .225) & (u < -.178), .040, .35, .020)                                                     # chin
    bare = ((f > .165) & ~((f > .225) & (u < -.178))) | (z < .11) | (length(p, n) <= 0) | (mouth_inside(p) > -.01)
    eared = np.linalg.norm(np.stack([hx - .090, f - .060, u - .125], 1), axis=1) < .034
    return L, lift, np.where(bare | eared, 99, gap)


def coat(fur, lv, P, Q, N, W, ao, wounds, rng):
    k = 1 if lv.small else 2.05
    heavy = lambda c: 1 + 2.5 * (c[:, 1] < -.38) + 2 * (c[:, 1] > .78) + 2.0 * ((c[:, 2] < .66) & (c[:, 1] < -.1))
    jitter = {}

    def gap(p):
        q = F_near(p)
        jitter["n"] = N[q]
        return locks(p, N[q])[2] * k
    F_near = FL.Near(P)
    p, n, i = FL.scatter(P, Q, N, rng, lv.cards, gap, heavy, 42000 if lv.small else 9000)
    L, lift, _ = locks(p, n)
    d = comb(p, n)
    near = F_near(p)
    tn, st, wd = tone(p, n), soil(p, n), wounds(p, n)
    cut = wounds.gash(p, n)
    reg = {r: hair_uv(p, r) for r in range(8)}
    leg = (p[:, 2] < .56) & (p[:, 1] < -.05) & (np.abs(p[:, 0]) > .10)
    hind = (p[:, 2] < .60) & (p[:, 1] > .26)
    made = 0
    for j in range(len(p)):
        if cut[j] < 1.25:
            continue
        s = int(p[j, 0] < 0)
        r = 2 + s if leg[j] else 4 + s if hind[j] else 6 + s if p[j, 1] > .8 else s
        l = L[j] * rng.choice((.60, .95, 1.40), p=(.42, .36, .22)) * rng.uniform(.88, 1.12)      # three sizes that overlap
        a = rng.normal(0, .24)
        dj = unit(d[j] - n[j] * (d[j] @ n[j]))
        dj = dj * math.cos(a) + np.cross(n[j], dj) * math.sin(a)
        ww = {b: x[near[j]] for b, x in W.items() if x[near[j]] > .02}
        long = l > .050
        FL.card(fur, p[j], dj, n[j], l * (1.15 if not lv.small else 1), lv.wide * (.018 + .24 * l) * rng.uniform(.8, 1.2), rng, reg[r][j], lift[j] + rng.normal(0, .07), curl=.60,
                sag=.34 * ramp(l, .050, .16), segs=(4 if l > .085 else 3 if long else 2) if lv.small else 2, tone=np.clip(tn[j] + rng.normal(0, .07), 0, 1), ao=max(ao[near[j]], .45), stain=st[j], wound=wd[j], w=ww)
        made += 1
    print("LOCKS", made, "of", len(p))


# ------------------------------------------------------------------ assembly
def quads(F, n):
    """The skin in living size; the result of QuadriFlow is kept when CREATURE_CACHE names a folder."""
    src = open(B.__file__).read()
    key = hashlib.md5((src[:src.find("def preview")] + str(n) + open(FL.__file__).read().split("def skin(")[1].split("# ---")[0] + "closed").encode()).hexdigest()[:12]
    store = os.environ.get("CREATURE_CACHE")
    path = f"{store}/skin_{key}.npz" if store else None
    if path and os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        return z["P"], [list(f) for f in z["Q"]]
    dense = lambda y: 1 + .80 * (1 - float(ramp(y, -1.02, -.84))) + .22 * (1 - float(ramp(y, -.62, -.40))) + .45 * float(ramp(y, .74, .82))
    must = [(s * v[0], v[1], v[2]) for v in ((.192, -.60, .03), (.157, .48, .03), (.158, .70, .32)) for s in (1, -1)] + [tuple(J["t3"])]
    P, Q = FL.skin(F, (-.44, -1.42, -.03), (.44, 1.02, 1.32), .0115, n, dense=dense, relax=5, must=must)
    if path:
        q = np.empty(len(Q), object)
        q[:] = [list(f) for f in Q]
        np.savez(path, P=P, Q=q)
    return P, Q


def scale(fl):
    for p in fl.p:
        p["v"] = p["v"] * G
        if p["kind"] != FL.KIND["eye"]:
            p["uv"] = p["uv"] * G


def build(name, rig):
    lv = LEVELS[name]
    rng = np.random.default_rng(41)
    F = B.anatomy()
    wounds = wound_table(F)
    P0, Q0 = quads(F, lv.quads)
    N0 = F.grad(P0)
    # the open gashes are cut into the mesh: finer faces there, then pushed into the flesh
    hot = wounds.gash(P0, N0) < 1.75
    P, Q = FL.refine(P0, Q0, hot, 3 if lv.small else 1)
    for _ in range(2):
        P = P - F.grad(P) * np.clip(F(P), -.01, .01)[:, None]
    N = F.grad(P)
    W = FL.heat(P * G, Q, rig, ("root", "ear", "jaw", "eye", "lid", "tongue", "claw"))
    x, f, u = to_head(P)
    soft = ramp(P[:, 2], .08, .22) * (1 - ramp(f, .05, .12))
    W = FL.smooth(W, Q, 5 if lv.small else 2, len(P), soft)
    W = jaw_weights(P, W)
    W = FL.smooth(W, Q, 2, len(P), (f > -.05) * (1 - ramp(f, CORNER - .01, CORNER + .012)))
    g = wounds.gash(P, N)
    deep = np.sqrt(np.clip(1 - g * g, 0, 1))
    P = P - N * (.030 * deep - .0050 * bell(g, 1.25, .22))[:, None]
    cutN = FL.vertex_normals(P, Q)
    k = ((g < 2.0) * 1.0)[:, None]
    shade = unit(N * (1 - k) + cutN * k)

    skin, fur, shell = Flesh(), Flesh(), Flesh()
    teeth(skin, lv)
    gums(skin, lv)
    tongue(skin, lv)
    claws(skin, lv)
    eyes(skin, lv, wounds)
    ears(skin, fur, lv, rng)
    near = FL.Near(P)
    if lv.small:
        wet_threads(skin, rng)
        flaps(skin, F, wounds, near, W, rng)
        matted(fur, F, wounds, near, W, N, rng)
        whiskers(fur, rng)
    # light: how much of the sky every point sees, teeth and ears included
    vs, fs = [V(q) for q in P], [list(q) for q in Q]
    for p in skin.p:
        fs += [[i + len(vs) for i in q] for q in p["f"]]
        vs += [V(q) for q in p["v"]]
    tree = BVHTree.FromPolygons(vs, fs)
    ao = FL.occlusion(P, shade, tree, .26)
    ground = .62 + .38 * ramp(P[:, 2], .0, .45)                          # the body shades its own feet and belly
    ao = ao * np.where(N[:, 2] < .3, ground, 1)
    crease = FL.hollows(F, P, N)
    ao = np.clip(ao * (1 + .85 * np.minimum(crease, 0) + .14 * np.maximum(crease, 0)) * (1 + .30 * np.minimum(rib_shade(P), 0)), .05, 1)
    ln, tn, st, wd, cb = length(P, N), np.clip(tone(P, N) + (.10 * crease + .07 * rib_shade(P)) * (length(P, N) > 0), 0, 1), soil(P, N), wounds(P, N), comb(P, N)
    fuzz = np.clip(ln / .006, 0, 1)
    throat = mouth_inside(P) > 0
    solid = len(skin.p)
    for r, fs in split_seams(P, Q, region(P, N, Q)):
        used = np.unique(np.concatenate([np.array(q) for q in fs]))
        new = dict(zip(used.tolist(), range(len(used))))
        sub = {b: x[used] for b, x in W.items() if x[used].max() > .004}
        inside = r == 8
        skin.add(P[used], [[new[i] for i in q] for q in fs], "mucosa" if inside else "hide", n=shade[used], uv=hair_uv(P[used], r), ao=ao[used] * (.75 if inside else 1), tone=.62 if inside else tn[used], tip=lv.coat,
                 fur=0 if inside else fuzz[used], stain=.25 if inside else st[used], w=sub, wound=wd[used])
    coat(fur, lv, P, Q, N, W, ao, wounds, rng)
    if lv.shells:
        Ps, Qs = quads(F, lv.shell_quads)
        Ns = F.grad(Ps)
        i = near(Ps)
        reg = region(Ps, Ns, Qs)
        ls = length(Ps, Ns)
        data = dict(ao=np.maximum(ao[i], .25), tone=np.clip(tone(Ps, Ns) + .10 * crease[i] + .07 * rib_shade(Ps), 0, 1), fur=np.clip(ls / .006, 0, 1), stain=soil(Ps, Ns), wound=wounds(Ps, Ns), w={b: x[i] for b, x in W.items()})
        groups = []
        for r, fs in split_seams(Ps, Qs, reg):
            uv, used = np.zeros((len(Ps), 2)), np.unique(np.concatenate([np.array(q) for q in fs]))
            uv[used] = hair_uv(Ps[used], r)
            groups.append((r, fs, uv))
        for layer in range(lv.shells, 0, -1):
            for r, fs, uv in groups:
                if r == 8:
                    continue
                one = Flesh()
                FL.shells(one, Ps, fs, Ns, comb(Ps, Ns), ls * layer / lv.shells, 1, uv, data, lean=.95)
                for q in one.p:
                    q["tip"][:] = layer / lv.shells
                shell.p += one.p
    print("TRIS", name, "skin", sum(len(q) - 2 for p in skin.p[solid:] for q in p["f"]), "solids", sum(len(q) - 2 for p in skin.p[:solid] for q in p["f"]), "locks", fur.tris(), "shells", shell.tris())
    out = []
    for fl, part, mat in ((skin, "_skin", "creature"), (fur, "_fur", "creature_fur"), (shell, "_shells", "creature_fur")):
        if fl.p:
            scale(fl)
            out.append(fl.to_object(name + part, mat, rig))
    return out


# Checked poses, for review.sh turns=... (degrees about the model's axes, parents first) and lift=...
POSES = {
    "crouch": (-0.85, "hips:-6;0;0,spine_2:4;0;0,spine_4:9;0;0,neck_1:8;0;0,head:-14;0;0,jaw:8;0;0,shoulder.L:-14;0;0,shoulder.R:-14;0;0,upper.L:48;0;0,upper.R:48;0;0,lower.L:-62;0;0,lower.R:-62;0;0,paw_F.L:30;0;0,paw_F.R:30;0;0,thigh.L:-34;0;0,thigh.R:-34;0;0,shin.L:44;0;0,shin.R:44;0;0,hock.L:-30;0;0,hock.R:-30;0;0"),
    "pounce": (1.6, "hips:-16;0;0,spine_2:-4;0;0,spine_4:-2;0;0,neck_1:6;0;0,neck_2:4;0;0,head:-14;0;0,jaw:83;0;0,tongue_1:-10;0;0,shoulder.L:-22;0;0,shoulder.R:-16;0;0,upper.L:-48;0;0,upper.R:-34;0;0,lower.L:10;0;0,lower.R:-8;0;0,toe_F.L:-16;0;0,toe_F.R:-16;0;0,claw_F.L:28;0;0,claw_F.R:28;0;0,thigh.L:48;0;0,thigh.R:36;0;0,shin.L:-26;0;0,shin.R:-18;0;0,hock.L:34;0;0,hock.R:28;0;0"),
    "walk": (0, "neck_1:5;6;0,head:-4;4;0,shoulder.L:-12;0;0,upper.L:-20;0;0,lower.L:6;0;0,shoulder.R:10;0;0,upper.R:22;0;0,lower.R:-30;0;0,paw_F.R:34;0;0,thigh.L:18;0;0,shin.L:4;0;0,hock.L:4;0;0,thigh.R:-22;0;0,shin.R:20;0;0,hock.R:-10;0;0,tail_1:0;10;0"),
}

LEVELS = {"sabre_cat": Level(), "sabre_cat_lod1": Level(quads=1420, cards=360, wide=2.3, shells=0, small=False, sides=5, coat=.48)}
ASSETS = {"sabre_cat": Asset(custom=build, bones=BONES, soft={"all": ["hips"]}, budget=62000, size=(None, None, None)),        # 35,000 without the shells
          "sabre_cat_lod1": Asset(custom=build, bones=BONES, soft={"all": ["hips"]}, budget=6000, size=(None, None, None))}
