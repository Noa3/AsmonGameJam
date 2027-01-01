"""Design studies of the people of AEGIS, built with npckit: captain, mechanic, squad pair, hangar crew.

Run: blender/run.sh blender/characters/npc_studies.py -- out=/abs/folder [id ...] [keys | speech] [rays=20] [pieces]
Writes <id>.glb and <id>.json (solved pose, triangles) per figure; nothing goes into the game folder.
Sheets: blender/characters/npc_sheets.py. Texts and recommendation: docs/concepts/README.md.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import npckit as N
import kite_gear as KG
from kite_jacket import Cloth
from charkit import A, both, curve, frame, lerp, mirror, mix, piece, unit
from npc_styles import *
from npc_things import *
from npckit import (BRASS, BRASS_DK, CHARCOAL, CHARCOAL_DK, GREEN, GREEN_DK, GREEN_LT, HIGH, IRON, IVORY, IVORY_DK, LEATHER, LEATHER_DK, LEATHER_LT,
                    OXBLOOD, OXBLOOD_DK, STAND, STEEL, TURNED, Build, Coif, Face, Figure, Pose, Prop, Shell)

CAST = {}


def person(fn):
    CAST[fn.__name__] = fn
    return fn


# ================================================================== captain
@person
def captain_a():
    """Aurelie Voss: coat over the shoulders, silver braid, brass speaking trumpet."""
    tail = [(22, -118, -34), (78, -92, -78), (110, -18, -102), (106, 66, -138), (98, 116, -205), (94, 128, -300), (92, 122, -380)]
    f = Figure("captain_a", Build(height=1.81, head=.95, legs=1.05, shoulder=1.05, chest=(1.04, 1.), waist=(1.05, 1.02), hip=(1.02, 1.), arm=.98, leg=.96, neck=.98, pinch=.55, bust=.55),
               Face(skin="#f0c6a8", warm="#d99478", lip="#b8605a", line="#7a4234", jaw=.98, chin=.92, chin_len=3, cheek=.98, eye_up=.84, eye_lo=.88, eye_tilt=3, lid=.55, iris="#5d8a78", iris_size=.94,
                    lash=.9, flick=.8, brow="#7d818f", brow_t=.95, brow_z=1.5, brow_arch=1.25, nose=1.1, nose_hook=1.6, nostril=.5, age=.62, blush=.5, lower_lip=.7,
                    rest=dict(smile=.25, brow_in=-1.2), rest_r=dict(brow_in=1.5, brow_out=4.2, smile=.55)),
               {**N.CAPE_CHAIN, **tail_chain(tail)})
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.02))
    f.add("body", N.boots(f, "#3a2a28", straps=0, cap=True), N.boot_top(f, "#3a2a28", OXBLOOD, .07))
    f.add("body", N.hands(f, "glove", "#33272a", plate=False))
    sh = Shell(f, .1, .006, 1.00, crease=.6)
    f.add("wear", sh.body(col=IVORY, resp=.25), sh.sleeve("shirt", "#f2ebda"), N.cuff(f, "band", "#f2ebda"))
    f.add("wear", sh.collar([(o, u * 1.15) for o, u in STAND], col=IVORY, resp=.1))
    C = sh.cloth
    f.add("gear", N.buttons(f, C, [(.036 + .010 * k, z) for k, z in zip((1.6, 1.1, .6, .2, 0), (1.375, 1.315, 1.255, 1.195, 1.135))], .0078, sym=True))
    f.add("wear", N.strap(f, C, [(.036 + .010 * 1.6 + .016, -.1, 1.385), (.058, -.12, 1.25), (.050, -.1, 1.08)], .005, GREEN, sym=True, thick=.0012, mat="toon_softleather"))
    f.add("gear", N.belt(f, C, 1.055, .046, OXBLOOD, mat="toon_softleather", buckle=None)[0])
    b, at = N.belt(f, C, 1.040, .030, LEATHER_DK, a_b=4, lift=.006)
    f.add("gear", b, N.hang(f, at, 62, (.050, .066, .028), LEATHER))
    f.add("wear", N.cape(f, .47, 46, GREEN, OXBLOOD, trim=BRASS, flare=1.0, wide=1.09))
    # the empty sleeves with their wide cuffs
    for pts in ([(.196, .004, 1.392), (.246, .0, 1.27), (.268, -.006, 1.10), (.276, -.030, .93), (.280, -.040, .875)],):
        from charkit import resample, spline, tube
        P = resample(spline(np.array(pts), 8), 12)
        r = np.interp(np.linspace(0, 1, 12), [0, .15, .74, .75, 1], [.046, .056, .052, .066, .072])
        v, q = tube(P, r, 12, (0, -1, 0), .62)
        t = np.repeat(np.linspace(0, 1, 12), 12)
        w = f.rig.chain(["cape_1", "cape_2", "cape_3"], t * 1.6) * .8 + f.rig.one("LeftShoulder") * .2
        f.add("wear", both(N.orient(piece(v, q, "toon_softleather", mix(GREEN, GREEN_DK, (t > .74) * 1.), w, ink=1, resp=.8, uv=np.stack([np.tile(np.abs(np.arange(12) - 6) * .03, 12), t * .5], 1))), f.rig))
        for i in (8, 11):
            v, q = tube(P[i:i + 1] + np.array([[0, 0, .004], [0, 0, -.004]]), r[i] + .0016, 12, (0, -1, 0), .62, caps=False)
            f.add("gear", both(N.orient(piece(v, q, "toon_metal", BRASS, w[i * 12:i * 12 + 1], ink=.3, resp=1)), f.rig))
    # shoulder boards
    # hair
    c = Coif(f, ("#8d90a0", "#a9acba", "#cdd0d9", "#eef0f4"), "toon_hair_pale", vol=.97)
    c.cap([(0, 72), (30, 66), (52, 52), (68, 30), (82, 2), (100, -30), (140, -66), (180, -74)], col="#9a9dab")
    side_part(c, 1, -22)
    wisps(c, [([(-14, 130, 8), (14, 98, 21), (40, 56, 23), (58, 6, 19), (64, -44, 13), (54, -88, 10)], 20), ([(-10, 128, 8), (22, 92, 22), (50, 46, 22), (66, 2, 17), (74, -36, 14), (70, -64, 13)], 9),
              ([(-26, 128, 5), (-48, 92, 15), (-66, 42, 16), (-72, -10, 12), (-64, -54, 9), (-56, -78, 10)], 15), ([(-27, 126, 5), (-42, 94, 14), (-58, 50, 17), (-68, 10, 16), (-72, -18, 15)], 7),
              ([(-8, 126, 6), (0, 104, 15), (10, 74, 15), (16, 52, 13)], 7)])
    c.braid(tail, 20, 11, chain="hair_tail")
    c.free([(92, 120, -376), (94, 120, -400), (92, 114, -430)], [16, 22, 0], chain=None, segs=6)
    c.rod([(80, 117, -372), (92, 138, -374), (104, 120, -372), (92, 104, -372)], 4, "toon_metal", BRASS, closed=True, n=12)
    # the speaking trumpet
    t = Prop(f, -1, shift=.02)
    t.turned([(.020, -.150), (.024, -.146), (.022, -.135), (.012, -.120), (.0125, -.05), (.0165, .06), (.024, .17), (.036, .27), (.056, .35), (.084, .40), (.104, .418), (.108, .424), (.102, .426),
              (.080, .408), (.052, .36), (.030, .27), (0, .20)], "toon_metal", [BRASS] * 13 + [BRASS_DK] * 2 + ["#4a3414"] * 2, 20)
    for z, r in ((-.055, .0165), (.055, .0205), (.265, .039)):
        t.turned([(r, z - .006), (r + .003, z), (r, z + .006)], "toon_metal", BRASS_DK, 16)
    t.rod([(.012, 0, -.045), (.040, 0, -.02), (.044, 0, .05), (.022, 0, .10)], .0045, "toon_metal", BRASS, n=12)

    def pose(p):
        p.shift = A(.03, -.012, 0)
        p.turn(Hips=(0, -6, 4), Spine=(-2, 2, -3), Chest=(-2, 2, -2), UpperChest=(-1, 2, -1), Neck=(2, 2, 0), Head=(-3, 8, -3))
        p.legs((.10, .0, 12), (-.13, .07, 26))
        side_hand(p, "Left", ("Hips", (.085, .125, 1.045)), (1, -.2, -.5), (-.85, -.25, -.1), (0, .9, .3), "relax")
        p.arm("Right", p.spot("Chest", (-.185, .20, 1.165)), A(-1, -.55, -.2), A(.55, .05, .8), A(-.42, .9, -.12), "grip")
    return f, pose


@person
def captain_b():
    """Bastien Okoro: broad, laughing, cocked hat, brass arm with the engine telegraph of his lost ship."""
    f = Figure("captain_b", Build(height=1.82, head=.98, legs=.97, trunk=1.04, shoulder=1.22, chest=(1.22, 1.16), waist=(1.24, 1.18), hip=(1.13, 1.08), arm=1.28, fore=1.25, leg=1.14, calf=1.12, hand=1.12,
                                  foot=1.08, neck=1.32, neck_len=.85, pinch=.0, belly=.55, pec=.4),
               Face(skin="#8a5638", warm="#a8553e", lip="#7a3a30", line="#3c1a14", jaw=1.14, chin=1.2, chin_len=2, cheek=1.06, eye_up=.84, eye_lo=.86, iris="#c8862a", iris_size=.9, lash=.55, flick=.25, lower=.5,
                    brow="#1c1416", brow_t=2.0, brow_z=.5, brow_arch=1.1, nose=1.12, nose_w=1.42, nostril=.9, mouth=1.1, age=.5, blush=.4, smile_lines=.8,
                    rest=dict(smile=.8, open=3.5, squint=.45, brow_in=1, brow_out=2)))
    f.add("wear", N.trousers(f, "#4a3a34", loose=1.06))
    f.add("body", N.boots(f, "#4a2f22", straps=0, cap=True), N.boot_top(f, "#4a2f22", LEATHER_LT, .10))
    f.add("body", N.hands(f, "glove", LEATHER, 1), N.hands(f, "brass", side=-1))
    sh = Shell(f, .1, .006, 1.00, crease=.5)
    f.add("wear", sh.body(col=IVORY, resp=.3))
    f.add("gear", N.buttons(f, sh.cloth, [(.0, z) for z in (1.355, 1.305, 1.255, 1.205, 1.155)], .0078))
    f.add("wear", N.scarf(f, "#f1e8d4", r=.021, wide=.92, z=1.447))
    s_, at = N.belt(f, sh.cloth, 1.060, .085, OXBLOOD, mat="toon_softleather", buckle=None, thick=.006)
    f.add("wear", s_)
    b, at = N.belt(f, sh.cloth, 1.058, .036, LEATHER_DK, a_b=0, lift=.010, size=1.6)
    f.add("gear", b)
    co = Shell(f, .55, .026, 1.02, [(1.02, .150), (1.12, .142), (1.25, .118), (1.36, .092), (1.48, .066)], crease=.9)
    f.add("wear", co.body(col=GREEN, lining=OXBLOOD_DK, mat="toon_drape", resp=.8))
    f.add("wear", [N.half(p, 1) for p in co.sleeve("coat", GREEN)], N.cuff(f, "deep", GREEN_DK, side=1), N.cuff(f, "band", "#f2ebda", side=1))
    f.add("wear", N.skirt(f, 1.03, .52, 52, 178, .13, .030, col=GREEN, trim=BRASS, hem=[(52, .10), (90, .02), (178, 0)], cols=12))
    C = co.cloth
    f.add("wear", N.patch(f, C, [(.070, 1.452), (.092, 1.38), (.114, 1.28), (.136, 1.14)], [(.112, 1.440), (.140, 1.375), (.142, 1.28), (.148, 1.14)], 9, 5, lift=.002, thick=.005, col=OXBLOOD, sym=True, trim=BRASS))
    f.add("gear", N.buttons(f, C, [(.126, 1.37), (.140, 1.31), (.146, 1.25), (.148, 1.19)], .0080, lift=.008, sym=True))
    f.add("wear", co.collar([(o * 1.15, u * 1.25) for o, u in TURNED], col=GREEN_DK, inside=OXBLOOD, turn=3))
    # brass arm: telegraph dial as the shoulder, sleeve ring, pistons
    T = lambda prof, mat, c, **k: f.add("gear", N.arm_tube(f, prof, mat, c, side=-1, **k))
    T([(-.02, .060), (.05, .0655), (.10, .0675), (.145, .0655), (.150, .058)], "toon_softleather", GREEN, segs=18)
    T([(.125, .0655), (.13, .0705), (.155, .0710), (.16, .066), (.155, .05)], "toon_metal", BRASS, segs=18)
    T([(.14, .046), (.20, .050), (.34, .047), (.44, .040), (.47, .036)], "toon_metal", BRASS, segs=14)
    T([(.44, .030), (.475, .044), (.53, .049), (.585, .046), (.62, .032)], "toon_metal", STEEL, segs=14)
    T([(.60, .034), (.625, .047), (.70, .051), (.80, .046), (.88, .038), (.90, .030)], "toon_metal", BRASS, segs=14)
    for t in (.235, .30, .665, .84):
        r = .0515 if t < .4 else .0515 if t < .7 else .0445
        T([(t - .008, r), (t, r + .003), (t + .008, r)], "toon_metal", BRASS_DK, segs=14, ink=.4)
    T([(.895, .036), (.90, .041), (.93, .039), (.935, .03)], "toon_metal", STEEL, segs=14)
    arm = N.Arm()
    m = A(-1, 1, 1)
    from charkit import tube
    for s2 in (1, -1):
        pts = [arm.at(t)[0] + arm.at(t)[2] * s2 * .046 + arm.at(t)[3] * .030 for t in (.40, .55, .70)]
        v, q = tube(np.array(pts), .0065, 6, (0, -1, 0))
        f.add("gear", mirror(N.orient(piece(v, q, "toon_metal", STEEL, N.arm_w(f.rig, v), ink=.6, resp=1)), f.rig))
    d = unit(A(.80, -.42, .40))                         # dial on the outside of the shoulder
    o = np.array([.186, .0, 1.400]) + d * .040
    W = f.rig.one("LeftUpperArm") * .5 + f.rig.one("LeftShoulder") * .5
    from charkit import lathe, place, box, prism
    M = frame(o, d)
    for prof, mat, c, sg in (([(.070, -.02), (.076, -.006), (.076, .012), (.070, .018), (.063, .016), (.062, .008)], "toon_metal", BRASS, 26), ([(.063, .009), (0, .009)], "toon_eye", IVORY, 26)):
        v, q = lathe(prof, sg, M)
        f.add("gear", mirror(piece(v, q, mat, c, W, ink=.8 if mat != "toon_eye" else 0, resp=1 if mat != "toon_eye" else .1, smooth=40), f.rig))
    for i, c in enumerate((OXBLOOD, "#2b2a30", "#2b2a30", GREEN, "#2b2a30", "#2b2a30", OXBLOOD, "#2b2a30")):
        k = np.radians(i * 45)
        v, q = prism([(-.004, 0), (.004, 0), (.007, .018), (-.007, .018)], .0010, M @ frame((np.sin(k) * .036, np.cos(k) * .036, .0095), (0, 0, 1), (np.sin(k), np.cos(k), 0)))
        f.add("gear", mirror(piece(v, q, "toon_eye", c, W, ink=0, resp=.1, ao=1), f.rig))
    k = np.radians(135)
    v, q = prism([(-.006, -.016), (.006, -.016), (.0035, .050), (0, .062), (-.0035, .050)], .004, M @ frame((0, 0, .0115), (0, 0, 1), (np.sin(k), np.cos(k), 0)), .001)
    f.add("gear", mirror(piece(v, q, "toon_metal", BRASS_DK, W, ink=.5, resp=1, smooth=30), f.rig))
    f.add("gear", mirror(KG.stud(place([(0, 0, .0145)], M)[0], d, .011, BRASS, W, segs=12), f.rig))
    # beard with two brass rings
    c = Coif(f, ("#141012", "#231a1b", "#372a29", "#54433e"), "toon_hair_warm", vol=.93)
    c.cap([(0, 66), (30, 62), (52, 50), (66, 30), (78, 0), (96, -34), (140, -62), (180, -72)])
    for a in (70, 84, 98, 114, 130, 148, 168):
        c.lock([(a, 74, 1), (a + 3, 30, 4), (a + 4, -20, 4), (a + 8, -66, 0)], 32, sym=True, thick=6, segs=7, tone=.1 * np.sin(a))
    c.beard(lift=5)
    c.jaw_locks([(74, -12, (2, -2, -44), 24), (72, -34, (-2, 2, -46), 26), (62, -56, (-6, 6, -48), 28), (48, -74, (-8, 10, -52), 28), (32, -86, (-8, 12, -56), 28), (14, -80, (-4, 14, -40), 24), (0, -76, (0, 16, -44), 22),
                 (40, -62, (-2, 8, -40), 22)])
    c.jaw_locks([(0, -88, (0, 14, -66), 26)], ramp=[(0, "#2a2021"), (.3, "#a9a3a4"), (1, "#d8d4d2")])
    for m2 in (1, -1):
        P = [(20 * m2, 84, -98), (26 * m2, 104, -120), (27 * m2, 110, -150), (24 * m2, 106, -182)]
        c.braid(P, 11, 8)
        c.rod([(13 * m2, 106, -170), (25 * m2, 117, -171), (37 * m2, 107, -170), (25 * m2, 96, -169)], 3.6, "toon_metal", BRASS, closed=True, n=12)
        c.free([(25 * m2, 107, -176), (25 * m2, 106, -196), (21 * m2, 102, -214)], [13, 15, 0], segs=5)
    c.moustache([(2, -43, 3), (14, -45, 7), (28, -52, 8), (40, -56, 9), (50, -50, 12)], [12, 15, 13, 8, 0], ramp=[(0, "#201718"), (1, "#4a3a36")])
    N.tricorne(c, GREEN_DK, BRASS, tilt=7, z=66, size=1.05)

    def pose(p):
        p.shift = A(-.02, -.02, 0)
        p.turn(Hips=(0, 6, -2), Spine=(-4, 2, 2), Chest=(-4, 0, 1), UpperChest=(-3, 0, 1), Neck=(2, -4, 0), Head=(-4, -10, 4))
        p.legs((.20, .05, 30), (-.19, -.02, 22))
        side_hand(p, "Right", ("Hips", (.205, .03, 1.03)), (1, .1, -.55), (-.55, -.55, .55), (.25, .55, .8), "fist")
        side_hand(p, "Left", ("Hips", (.115, .17, 1.055)), (1, -.1, -.3), (-.55, -.75, .1), (-.5, .55, .5), "relax")
    return f, pose


@person
def captain_c():
    """Matteo Serra, the Clock: tall, narrow, buttoned to the chin; brass telescope for an eye, ship's chronometer on his chest."""
    f = Figure("captain_c", Build(height=1.86, head=.93, legs=1.04, shoulder=1.0, chest=(.98, .96), waist=(.98, .96), hip=(.96, .96), arm=.92, leg=.92, neck=.95, neck_len=1.12, pinch=.35),
               Face(skin="#dba67c", warm="#bf7a58", lip="#a05a4a", line="#5c2e22", jaw=.92, chin=.86, chin_len=5, cheek=.94, eye_up=.74, eye_lo=.80, eye_tilt=2, lid=.75, iris="#6a7f92", iris_size=.88, lash=.62, flick=.35,
                    lower=.7, brow="#2b2630", brow_t=1.35, brow_arch=.55, brow_z=-1.5, nose=1.22, nose_w=1.05, nose_hook=2.6, nostril=.8, mouth=1.05, age=.5, blush=.15, hollow=.8, bags=.5, stubble=.0,
                    rest=dict(smile=-.35, brow_in=-2.4, brow_out=1)), N.CAPE_CHAIN)
    f.add("wear", N.trousers(f, CHARCOAL_DK, loose=.96, seams=False))
    f.add("body", N.boots(f, "#2f2523", straps=0, cap=False), N.boot_top(f, "#2f2523", "#3d2f2b", .05))
    f.add("body", N.hands(f, "glove", "#efe6d2", plate=False))
    co = Shell(f, .32, .013, 1.0, crease=.5)
    f.add("wear", co.body(col=GREEN_DK, mat="toon_drape", resp=.6), co.sleeve("coat", GREEN_DK, mat="toon_softleather"), N.cuff(f, "deep", GREEN))
    f.add("wear", co.collar([(o * .7, u * 1.15) for o, u in HIGH], col=GREEN_DK, inside=OXBLOOD, turn=3, front=(.9, .8)))
    C = co.cloth
    f.add("wear", N.skirt(f, 1.03, .36, 1, 178, .15, .018, col=GREEN_DK, trim=BRASS, cols=17, hem=[(1, 0), (90, .03), (178, 0)]))
    f.add("wear", N.cape(f, 1.13, 24, GREEN, OXBLOOD, trim=BRASS, cols=15, flare=1.0, wave=.010, wide=1.02))
    f.add("gear", N.buttons(f, C, [(.052, z) for z in (1.30, 1.235, 1.17, 1.105)], .0085, sym=True))
    b, at = N.belt(f, C, 1.045, .034, OXBLOOD, a_b=0, lift=.004, size=1.5)
    f.add("gear", b)
    chronometer(f, C, (-.004, 1.262))
    c = Coif(f, ("#1b1820", "#2a2630", "#413b48", "#6a6474"), vol=.95)
    c.cap([(0, 76), (26, 74), (48, 66), (64, 40), (78, 4), (98, -28), (140, -58), (180, -66)])
    swept_back(c, None, 8, 34)
    c.lock([(-20, 74, 2), (-24, 106, 12), (-34, 138, 12), (-120, 148, 9), (-160, 96, 7)], 22, thick=5, ramp=[(0, "#c9c6cf"), (.6, "#eceaf0"), (1, "#8d8896")], segs=9)
    c.lock([(22, 72, 2), (20, 98, 16), (4, 92, 24), (-4, 64, 22), (-2, 44, 17)], 11, thick=4, segs=8)
    c.jaw_locks([(0, -78, (0, 5, -30), 15)], ramp=[(0, "#2a2630"), (1, "#5a5462")])
    c.moustache([(2, -44, 2), (12, -46, 4), (24, -50, 5), (36, -48, 8)], [6, 7, 5, 0], ramp=[(0, "#26212b"), (1, "#4a4452")], segs=6, thick=3)
    telescope_eye(c, -1)

    def pose(p):
        p.shift = A(0, -.004, 0)
        p.turn(Hips=(0, -4, 0), Spine=(-1, 0, 0), Chest=(-2, 0, 0), UpperChest=(-2, 0, 0), Neck=(-1, 3, 0), Head=(5, 6, 0))
        p.legs((.075, .01, 14), (-.075, -.01, 14))
        side_hand(p, "Left", ("Chest", (.075, .195, 1.20)), (1, -.45, -.25), (-.75, .35, .30), (.1, .85, .5), "relax")
        side_hand(p, "Right", ("Hips", (.045, -.20, 1.05)), (1, -.1, -.6), (-.9, -.1, .1), (0, .5, -.9), "relax")
    return f, pose


# ================================================================== mechanic
@person
def mechanic_a():
    """Hedda Amboss: stout grandmother of the hangar, bun held by two spanners, arms like a smith."""
    f = Figure("mechanic_a", Build(height=1.63, head=1.03, legs=.88, trunk=1.05, shoulder=1.16, chest=(1.24, 1.18), waist=(1.32, 1.22), hip=(1.32, 1.20), arm=1.25, fore=1.34, leg=1.24, calf=1.22, hand=1.10, foot=1.02,
                                   neck=1.18, neck_len=.72, pinch=.15, bust=.9, belly=.55),
               Face(skin="#f3c3a6", warm="#e08468", lip="#c46a5a", line="#82402f", jaw=1.16, chin=1.06, chin_len=-4, cheek=1.13, eye_up=.84, eye_lo=.86, lid=.25, iris="#4d7ea0", iris_size=.95, lash=.65, flick=.4, brow="#a9a6a8",
                    brow_t=1.5, brow_arch=1.2, nose=1.1, nose_w=1.45, nostril=.5, mouth=1.15, age=.8, blush=1, lower_lip=.6, soot=[(-44, -22, 13), (-30, 52, 9), (34, -80, 8)],
                    rest=dict(smile=.9, squint=.35, brow_in=1.5, brow_out=2), rest_r=dict(smile=1.1, squint=.45)))
    f.add("wear", N.trousers(f, "#4b3b33", loose=1.10, shin=1.06))
    f.add("body", N.boots(f, LEATHER, straps=0))
    f.add("body", N.chest(f))
    sh = Shell(f, .18, .008, 1.00, [(1.0, 0), (1.36, 0), (1.43, .030), (1.48, .055)], crease=.8)
    f.add("wear", sh.body(col=IVORY, lining=IVORY_DK, resp=.4), sh.collar(TURNED, col=IVORY, inside="#e0d3b6", turn=3))
    rolled(f, sh, IVORY, "#4a3024")
    over = apron(f, sh.cloth, "#66473a", .50, trim=LEATHER_LT, rag=OXBLOOD)
    belt_tools(f, over, LEATHER_DK, 1.045)
    c = Coif(f, ("#8f8a8e", "#aaa6a8", "#cbc8c8", "#e9e7e4"), "toon_hair_pale", vol=.98)
    c.cap([(0, 72), (30, 66), (52, 52), (68, 28), (82, 0), (100, -32), (140, -60), (180, -66)], col="#9b979a")
    swept_back(c, None, 9, 36)
    wisps(c, [([(50, 62, 1), (62, 48, 8), (70, 14, 11), (69, -26, 9), (62, -54, 11)], 14), ([(-46, 64, 1), (-60, 54, 9), (-71, 24, 11), (-74, -10, 9)], 10), ([(-60, 40, 2), (-70, 14, 9), (-72, -26, 9), (-64, -56, 11)], 11)])
    o = (0, -62, 150)
    bun(c, o, 42, 6)
    spanner_pin(c, (0, -62, 158), (.78, .25, .55), 190)
    spanner_pin(c, (0, -66, 150), (-.82, .2, .5), 176, IRON)
    N.spectacles(c, r=21, z=-4., out=13.)
    N.goggles(c, 100, 15, "#3f7f86", r=19, apart=21)

    def pose(p):
        p.shift = A(.02, -.01, 0)
        p.turn(Hips=(0, -5, 3), Spine=(-2, 2, -2), Chest=(-3, 1, -1), UpperChest=(-2, 0, -1), Neck=(3, 3, 1), Head=(2, 6, 5))
        p.legs((.17, .0, 22), (-.17, .04, 26))
        side_hand(p, "Left", ("Hips", (.200, .03, 1.02)), (1, .1, -.45), (-.55, -.55, .55), (.25, .55, .8), "fist")
        p.arm("Right", p.spot("Chest", (-.185, .27, 1.17)), A(-1, -.6, -.3), A(.75, .25, .6), A(-.16, .80, -.52), "grip")
    big_spanner(f, -1)
    return f, pose


@person
def mechanic_b():
    """Tobias Krugg: bald barrel of a man; one half of the huge beard is burnt off, lens crane over the eye."""
    f = Figure("mechanic_b", Build(height=1.66, head=1.05, legs=.82, trunk=1.10, shoulder=1.28, chest=(1.30, 1.28), waist=(1.42, 1.30), hip=(1.26, 1.18), arm=1.36, fore=1.42, leg=1.24, calf=1.26, hand=1.20, foot=1.14,
                                   neck=1.45, neck_len=.62, pinch=.0, belly=1., pec=.4),
               Face(skin="#e9ac8c", warm="#d2694e", lip="#b0584a", line="#74362a", jaw=1.12, chin=1.1, cheek=1.12, skull=1.0, eye_up=.72, eye_lo=.78, lid=.45, iris="#3e6a58", iris_size=.84, lash=.5, flick=.1, lower=.5, brow="#5a4038",
                    brow_t=2.7, brow_arch=.7, brow_z=-1, brow_len=.95, nose=1.28, nose_w=1.75, nostril=.9, mouth=1.1, age=.85, blush=1, soot=[(38, -14, 16), (-20, 62, 12), (52, 30, 12)],
                    rest=dict(smile=.35, brow_in=-3.5, brow_out=1.5, squint=.25), rest_r=dict(brow_in=2.5, brow_out=5)))
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.10, shin=1.08, seams=False))
    f.add("body", N.boots(f, "#54382a", straps=1))
    sh = Shell(f, .22, .008, 1.00, crease=.7)
    f.add("wear", sh.body(col="#6f7f6c", resp=.5), sh.collar(STAND, col="#6f7f6c"))
    rolled(f, sh, "#6f7f6c", "#5b3b28", fore=1.05)
    over = apron(f, sh.cloth, "#3d3130", .42, trim=BRASS_DK, w=66, plate=True)
    belt_tools(f, over, LEATHER, 1.03, 1)
    RB = [(0, "#7a4630"), (.5, "#a8643e"), (1, "#c9855a")]
    c = Coif(f, ("#4a2a22", "#7a4630", "#a8643e", "#d09a70"), "toon_hair_warm", vol=.92)
    bald(c)
    for s_ in (1, -1):                                    # wreath of hair round the bald head
        for a, z, e, w in ((80, 26, -30, 30), (94, 30, -46, 36), (112, 32, -58, 38), (134, 30, -64, 40), (158, 28, -66, 40), (174, 28, -66, 36)):
            c.lock([(a * s_, z, 0), ((a + 3) * s_, z - 20, 8), ((a + 7) * s_, (z + e) / 2 - 8, 9), ((a + 15) * s_, e, 3)], w, thick=9, segs=7, root=.25, belly=.45)
    c.beard(lift=5, col="#7a4630")
    R = np.random.RandomState(3)
    # her left half: the full beard; right half: singed stubs with black ends
    for x, z, d, w in [(76, -4, (26, 2, -62), 34), (74, -28, (22, 8, -96), 38), (66, -50, (16, 18, -128), 40), (52, -70, (10, 28, -158), 44), (36, -82, (2, 32, -184), 46), (18, -78, (-4, 34, -196), 44), (44, -58, (14, 30, -130), 36), (26, -62, (4, 36, -146), 34),
                       (60, -30, (26, 18, -92), 32), (4, -80, (2, 32, -168), 36)]:
        jaw_lock(c, 1, x, z, d, w, RB)
    g = f.kit.meshes["npc_hair"][-11]                     # the ground of the beard: charred towards the edge on that side
    k = (f.F.world(np.array([[0, 0, 0.]]))[0][2] - g["v"][:, 2]) * 1000 / f.F.SCALE
    g["col"] = lerp(g["col"], np.array([.07, .055, .055]), (sstep(28, 78, k + 9 * np.sin(k * .9 + g["v"][:, 0] * 300)) * (g["v"][:, 0] < -.004))[:, None])
    for i, (x, z, d) in enumerate([(72, -16, (16, 0, -16)), (68, -40, (18, 6, -20)), (60, -60, (12, 12, -26)), (48, -76, (10, 16, -24)), (34, -86, (2, 18, -28)), (18, -88, (6, 18, -22)), (64, -50, (22, 4, -8)), (42, -82, (12, 8, -34))]):
        for q in range(2):                                # crinkled single hairs
            p0 = f.F.skin(np.array([x - 4. * q]), np.array([z + 3. * q]), 3.)[0]
            t_ = np.linspace(0, 1, 6)
            P = p0 + np.array(d, float) * t_[:, None] * (1 - .3 * q) + np.stack([4 * np.sin(t_ * 11 + i), 0 * t_, 3.5 * np.cos(t_ * 12 + i + q)], 1) * t_[:, None] ** .5
            c.free([tuple(r) for r in P * A(-1, 1, 1)], [5, 6, 6, 5, 4, 0], segs=6, thick=3, simple=True, ink=.5, ramp=[(0, "#5a3020"), (.4, "#1d1514"), (1, "#0e0a0a")])
    c.moustache([(2, -42, 4), (16, -46, 9), (34, -54, 12), (52, -60, 15), (66, -50, 18)], [16, 20, 18, 11, 0], ramp=RB, thick=7)
    lens_crane(c, 1)

    def pose(p):
        p.shift = A(0, -.01, 0)
        p.turn(Hips=(0, 6, 0), Spine=(-4, 0, 0), Chest=(-3, -2, 0), UpperChest=(-1, -2, 0), Neck=(4, 5, 0), Head=(5, 10, 3))
        p.legs((.19, .03, 28), (-.19, -.01, 26))
        p.arm("Left", A(.27, 1.10, .44), A(1, -.5, -.4), A(-.30, .25, .9), A(-.20, 1, -.1), "grip")
        side_hand(p, "Right", ("Hips", (.235, .04, 1.03)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
    valve(f, 1)
    return f, pose


@person
def mechanic_c():
    """Zola Nkemi: wiry and quick, two hair puffs over a kerchief, furnace gauntlets three sizes too big, home-made brass leg."""
    f = Figure("mechanic_c", Build(height=1.60, head=1.04, legs=1.0, shoulder=.94, chest=(.94, .94), waist=(.92, .94), hip=(.96, .96), arm=.90, fore=.94, leg=.94, calf=.94, hand=1.34, foot=1.0, neck=.92, pinch=.75, bust=.35),
               Face(skin="#70432f", warm="#9a4a38", lip="#8a3e36", line="#2e1512", jaw=.98, chin=.94, chin_len=-2, cheek=1.04, eye_w=1.05, eye_up=1.06, eye_lo=1.02, eye_tilt=2, iris="#c98a2e", iris_size=1.02, lash=.95, flick=.8, brow="#1a1214", brow_t=1.3,
                    brow_arch=1.1, nose=.95, nose_w=1.35, nostril=.45, mouth=1.18, blush=.7, lower_lip=.8, soot=[(40, -24, 11), (-26, 56, 8)],
                    rest=dict(smile=1.05, open=4.5, brow_in=2., brow_out=3.), rest_r=dict(brow_out=5.)))
    f.add("wear", N.trousers(f, "#6a4a38", loose=1.04, pads=True))
    f.add("body", [N.half(p, 1) for p in N.boots(f, LEATHER, straps=1)])
    brass_leg(f, -1)
    f.add("body", N.chest(f))
    sh = Shell(f, .05, .005, 1.00, [(1.0, 0), (1.30, 0), (1.38, .034), (1.48, .066)], crease=.8)
    f.add("wear", sh.body(col="#c6b48e", lining="#8b7a5a", resp=.4), sh.sleeve("shirt", "#c6b48e", end=.47), N.cuff(f, "roll", "#c6b48e"))
    f.add("body", N.forearm(f), N.hands(f, "glove", "#8c5a34"))
    f.add("wear", N.arm_tube(f, [(.60, .050), (.56, .076), (.565, .083), (.60, .080), (.70, .068), (.80, .056), (.885, .047), (.93, .046), (.95, .034)], "toon_leather", ["#5b3a24", "#8c5a34", "#b07a48", "#b07a48", "#8c5a34", "#8c5a34", "#8c5a34", "#5b3a24", "#5b3a24"], 18),
          N.arm_tube(f, [(.70, .0685), (.705, .0715), (.735, .0695), (.74, .066)], "toon_leather", OXBLOOD, 18), N.arm_tube(f, [(.575, .0835), (.58, .0855), (.592, .0845), (.597, .081)], "toon_metal", BRASS, 18, ink=.3))
    over = apron(f, sh.cloth, "#7a3b2c", .56, trim=LEATHER_DK, w=54)
    belt_tools(f, over, LEATHER_DK, 1.05, -1)
    c = Coif(f, ("#120d10", "#1f1619", "#33242a", "#50383c"), "toon_hair_warm", vol=.96)
    c.cap([(0, 70), (30, 66), (52, 54), (68, 30), (82, 4), (100, -30), (140, -56), (180, -62)])
    for s_ in (1, -1):
        cloud(c, (74 * s_, -32, 128), 50, 3 + s_)
    N.kerchief(c, OXBLOOD, front=86, lift=6.5)
    wisps(c, [([(20, 80, 3), (26, 92, 14), (38, 78, 19), (40, 58, 15)], 9), ([(-14, 82, 3), (-16, 94, 14), (-28, 84, 19), (-34, 62, 16)], 10), ([(4, 84, 3), (6, 96, 13), (14, 84, 18), (16, 66, 15)], 8)], tone=.05)
    N.goggles(c, 104, 16, "#b06a2a", r=20, apart=21)

    def pose(p):
        p.shift = A(-.03, -.015, 0)
        p.turn(Hips=(3, 8, -4), Spine=(3, 2, 2), Chest=(2, 2, 3), UpperChest=(0, 0, 2), Neck=(-3, -4, 1), Head=(-5, -8, 6))
        p.legs((.15, .07, 24), (-.09, -.03, 18))
        p.arm("Left", p.spot("UpperChest", (.28, .20, 1.50)), A(1, -.7, -.1), A(-.25, .95, .1), A(-1, -.2, .35), "thumb")
        side_hand(p, "Right", ("Hips", (.215, .05, 1.06)), (1, .05, -.5), (-.5, -.6, .5), (.3, .5, .8), "fist")
    return f, pose


# ================================================================== squad: three pairs
@person
def squad_a1():
    """Ragna Holt: broad, calm, never in a hurry; boarding pike with a piece of Jory's scarf as pennant."""
    f = Figure("squad_a1", Build(height=1.77, head=.97, legs=.98, shoulder=1.22, chest=(1.16, 1.08), waist=(1.18, 1.08), hip=(1.16, 1.08), arm=1.20, fore=1.18, leg=1.14, calf=1.14, hand=1.06, foot=1.04, neck=1.18, neck_len=.9, pinch=.45, bust=.7),
               Face(skin="#f5d0b8", warm="#e09a84", lip="#c9776a", line="#7e4236", jaw=1.10, chin=1.10, cheek=1.02, eye_up=.80, eye_lo=.84, lid=.8, iris="#5c86a8", iris_size=.94, lash=.75, flick=.45, brow="#b98f4e", brow_t=1.35, brow_arch=.6, brow_z=-.5,
                    nose=1.02, nose_w=1.15, nostril=.25, mouth=1.02, blush=.8, freckles=5, lower_lip=.5, scars=[([(-58, 12), (-52, -6), (-48, -24)], 1.1)], rest=dict(smile=.3, squint=.12)))
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.06, pads=True))
    f.add("body", N.boots(f, "#5a3a29", straps=1), N.hands(f, "fingerless", "#3a2a24"))
    sh = Shell(f, .30, .010, .99, crease=.6)
    f.add("wear", sh.body(col=OXBLOOD, resp=.5), sh.sleeve("big", OXBLOOD, end=.80, scale=.92), N.cuff(f, "fur", IVORY), N.forearm(f, t0=.78))
    f.add("wear", N.roll_collar(sh, .024, IVORY, out=.014, up=.010))
    C = sh.cloth
    quilt(f, C, OXBLOOD_DK)
    harness(f, C)
    b, at = N.belt(f, C, 1.045, .040, LEATHER_DK, a_b=0, size=1.5)
    f.add("gear", b, N.hang(f, at, 70, (.060, .070, .032), LEATHER), N.hang(f, at, 292, (.050, .060, .028), LEATHER))
    f.add("wear", N.skirt(f, 1.04, .78, 28, 176, .06, .016, col=OXBLOOD, lining=IVORY_DK, cols=12, rows=5, hem=[(28, .03), (100, -.04), (176, 0)]))
    c = Coif(f, ("#a07a3c", "#c29a52", "#e0c07a", "#f4e2ac"), "toon_hair_pale", vol=.94)
    c.cap([(0, 74), (30, 68), (52, 54), (68, 30), (82, 0), (100, -32), (140, -58), (180, -64)], col="#b18b48")
    crown_plait(c)

    def pose(p):
        p.shift = A(.02, -.008, 0)
        p.turn(Hips=(0, -3, 2), Spine=(-1, 0, -1), Chest=(-2, 0, -1), UpperChest=(-1, 0, 0), Neck=(1, 0, 0), Head=(1, -4, -2))
        p.legs((.14, .02, 16), (-.15, .03, 24))
        p.arm("Right", A(-.40, 1.14, .16), A(-1, -.5, -.6), A(.35, -.12, 1.), A(-.04, 1, .04), "grip")
        relaxed_arm(p, "Left")
    pike(f, -1, 1.14 / 1.06)
    return f, pose


@person
def squad_a2():
    """Jory Finch: lanky joker, two metres of striped scarf, cap with flaps askew, always leaning on somebody."""
    chain = [(.06, .09, 1.45), (.17, .19, 1.38), (.30, .24, 1.24), (.46, .25, 1.18), (.60, .27, 1.26), (.74, .30, 1.20)]
    f = Figure("squad_a2", Build(height=1.86, head=.96, legs=1.07, trunk=.96, shoulder=1.0, chest=(.92, .92), waist=(.90, .92), hip=(.92, .94), arm=.86, fore=.88, arm_len=1.05, leg=.86, calf=.90, hand=1.06, foot=1.08, neck=.94, neck_len=1.2, pinch=.3),
               Face(skin="#e2a67c", warm="#c97a58", lip="#b5665a", line="#65321f", jaw=.90, chin=.84, chin_len=4, cheek=.94, eye_up=.94, eye_lo=.92, eye_tilt=-1, lid=.15, iris="#5f8f4a", iris_size=.96, lash=.72, flick=.45, brow="#6a3a22", brow_t=1.5,
                    brow_arch=1.35, brow_z=2.5, nose=1.25, nose_w=1.05, nose_hook=1.4, nostril=.3, mouth=1.3, blush=.8, freckles=9, smile_lines=.5, rest=dict(smile=1.0, open=5, brow_in=1, brow_out=1), rest_r=dict(smile=1.35, brow_out=6, brow_in=3)),
               {"scarf": (chain, "UpperChest", "UpperChest")})
    f.add("wear", N.trousers(f, "#5a4a3c", loose=1.10, pads=True))
    f.add("body", N.boots(f, "#4a3226", straps=1), N.hands(f, "fingerless", "#3a2a24"))
    sh = Shell(f, .05, .005, 1.0, crease=.6)
    f.add("wear", sh.body(col=IVORY, resp=.4))
    co = Shell(f, .40, .012, 1.05, [(1.05, .050), (1.20, .052), (1.38, .060), (1.48, .062)], crease=.9)
    f.add("wear", co.body(col=GREEN_LT, lining=IVORY, mat="toon_softleather", resp=.8), co.sleeve("coat", GREEN_LT, end=.86), N.cuff(f, "fur", IVORY_DK))
    f.add("wear", ribbed_hem(f, co, LEATHER_DK))
    C = co.cloth
    for z in (1.33, 1.24, 1.15):                          # toggles that are never closed
        f.add("gear", N.strap(f, C, [(.060, -.13, z), (.105, -.11, z)], .012, LEATHER_DK, n=6, sym=True))
    b, at = N.belt(f, sh.cloth, 1.035, .034, LEATHER_DK, tilt=.018, a_b=6)
    f.add("gear", b, N.hang(f, at, 75, (.046, .060, .026), OXBLOOD))
    f.add("wear", N.scarf(f, "#b5392f", IVORY, r=.030, wide=1.0, tails=[(chain, .115, "scarf"), ([(.05, -.10, 1.42), (.07, -.145, 1.33), (.065, -.15, 1.20), (.075, -.155, 1.06)], .095, None)]))
    c = Coif(f, ("#5b2f1c", "#7d4425", "#a86436", "#cf9058"), "toon_hair_warm")
    c.cap([(0, 72), (30, 66), (52, 50), (68, 26), (82, 0), (100, -34), (140, -62), (180, -70)])
    fringe(c, [(-34, 24, 30), (-18, 34, 32), (-3, 22, 30), (12, 36, 32), (27, 24, 30), (42, 30, 28), (56, 2, 26), (-50, 4, 26), (66, -30, 24), (-64, -36, 24)], lift=7, seed=4, root=66)
    nape(c, -88, 7, top=curve([(70, 0), (84, -58), (110, -50), (150, -56), (180, -60)]))
    N.flight_cap(c, "#6b4229", IVORY, lift=9.)
    N.goggles(c, 104, 17, "#3f7f86", r=21)

    def pose(p):
        p.shift = A(-.07, -.022, 0)
        p.turn(Hips=(0, 6, -6), Spine=(1, 2, -4), Chest=(0, 2, -3), UpperChest=(0, 2, 0), Neck=(2, 2, 6), Head=(0, 4, 9))
        p.legs((.11, .08, 24), (-.06, -.02, 10), lift=(0, 0))
        p.arm("Right", A(-.50, 1.255, .285), A(-.9, .9, -.1), A(.15, -1, .15), A(1, .1, .3), "relax")
        p.arm("Left", A(.37, 1.70, .20), A(1, -.9, -.2), A(.22, 1, .05), A(-1, .2, .25), "open")
    return f, pose


@person
def squad_b1():
    """Anselm Rook: the old wolf; eye patch, grey mane, coat with a bare patch where his badge was."""
    f = Figure("squad_b1", Build(height=1.84, head=.96, legs=1.0, shoulder=1.15, chest=(1.10, 1.06), waist=(1.06, 1.04), hip=(1.02, 1.02), arm=1.10, fore=1.08, leg=1.02, calf=1.02, hand=1.06, foot=1.05, neck=1.2, pinch=.15, pec=.6),
               Face(skin="#d8a07a", warm="#b87458", lip="#a0604e", line="#5a2c20", jaw=1.06, chin=1.08, chin_len=3, cheek=.98, eye_up=.74, eye_lo=.8, lid=.55, iris="#7a8a94", iris_size=.88, lash=.55, flick=.2, lower=.6, brow="#6d6a72", brow_t=2.0,
                    brow_arch=.6, brow_z=-1.5, nose=1.18, nose_w=1.2, nose_hook=1.6, nostril=.7, mouth=1.05, age=.7, blush=.2, bags=.45, stubble=.75, stubble_col="#6b6770", scars=[([(34, 46), (40, 28)], 1.2), ([(46, -22), (50, -40), (44, -56)], 1.3)],
                    rest=dict(smile=-.2, brow_in=-1.5), rest_r=dict(brow_in=-2., smile=.55, squint=.2)))
    f.add("wear", N.trousers(f, "#3b3634", loose=1.02, pads=True))
    f.add("body", N.boots(f, "#33251f", straps=1), N.hands(f, "glove", "#4a3226"))
    sh = Shell(f, .05, .005, 1.0, crease=.5)
    f.add("wear", sh.body(col=CHARCOAL, resp=.5), sh.collar([(o, u * 1.1) for o, u in STAND], col=CHARCOAL))
    b, at = N.belt(f, sh.cloth, 1.045, .042, LEATHER_DK, a_b=0, size=1.5)
    f.add("gear", b)
    co = Shell(f, .55, .023, 1.02, [(1.02, .086), (1.20, .080), (1.36, .078), (1.48, .064)], crease=.9)
    f.add("wear", co.body(col="#5d3626", lining=IVORY_DK, mat="toon_drape", resp=.7), co.sleeve("coat", "#5d3626"), N.cuff(f, "fur", "#8f8578"))
    f.add("wear", N.skirt(f, 1.03, .44, 36, 178, .10, .025, col="#5d3626", lining=IVORY_DK, mat="toon_drape", cols=13, hem=[(36, .03), (90, .0), (178, 0)]))
    f.add("wear", N.roll_collar(co, .034, "#8f8578", bump=.16, out=.016, up=.012))
    C = co.cloth
    f.add("wear", N.patch(f, C, [(.088, 1.345), (.088, 1.285)], [(.138, 1.345), (.138, 1.285)], 4, 4, thick=.0016, col="#8a5a40", mat="toon_softleather"))     # the paler place, still with its seam
    f.add("gear", N.strap(f, C, [(-.13, -.10, 1.40), (-.10, -.14, 1.28), (-.085, -.14, 1.13), (-.09, -.13, 1.04)], .030, LEATHER_DK), N.buttons(f, C, [(-.100, 1.27), (-.088, 1.16)], .0075, lift=.005))
    c = Coif(f, ("#5f5d68", "#84828e", "#aeacb6", "#dcdbe0"), "toon_hair_pale")
    c.cap([(0, 74), (28, 70), (50, 58), (66, 34), (80, 4), (98, -30), (140, -64), (180, -74)], col="#6d6b76")
    swept_back(c, None, 12, 38, thick=8)
    mane(c)
    N.eye_patch(c, 1, "#2a1d18")

    def pose(p):
        p.shift = A(.025, -.008, 0)
        p.turn(Hips=(0, -8, 3), Spine=(-1, -2, -2), Chest=(-2, -2, -1), UpperChest=(-1, -2, 0), Neck=(3, 8, 0), Head=(4, 16, -3))
        p.legs((.10, .0, 14), (-.14, .06, 30))
        relaxed_arm(p, "Right", .30)
        p.arm("Left", A(.500, 1.372, .055), A(.45, -.9, -.6), A(1, -.16, .10), A(.05, .05, 1), (10, 12, 8, 6), palm=(.05, -.022))
    return f, pose


@person
def squad_b2():
    """Tilly Wren: the recruit, in Rook's old jacket with his badge on it, two sizes too big; salutes with the wrong hand."""
    f = Figure("squad_b2", Build(height=1.70, head=1.02, legs=1.04, shoulder=.96, chest=(.95, .96), waist=(.95, .96), hip=(.97, .97), arm=.90, fore=.92, leg=.93, calf=.95, hand=.98, foot=1.02, neck=.90, pinch=.5, bust=.3),
               Face(skin="#fbd9c4", warm="#ee9a80", lip="#d77e70", line="#8a4434", jaw=.98, chin=.94, chin_len=-4, cheek=1.08, eye_w=1.06, eye_up=1.12, eye_lo=1.05, eye_tilt=-1.5, iris="#4f9a78", iris_size=1.06, lash=.9, flick=.7, brow="#a8502a", brow_t=1.3,
                    brow_arch=1.2, brow_z=3, nose=.86, nose_w=.95, mouth=1.0, blush=1, freckles=14, rest=dict(smile=.55, open=2.5, brow_in=5.5, brow_out=-.5, lid_up=1.2), rest_r=dict(smile=.3)))
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.03, pads=True))
    f.add("body", N.boots(f, "#6a4630", straps=1), N.hands(f, "fingerless", "#5a3d2a"))
    sh = Shell(f, .05, .005, 1.0, crease=.5)
    f.add("wear", sh.body(col=IVORY, resp=.4), sh.collar(STAND, col=IVORY))
    b, at = N.belt(f, sh.cloth, 1.05, .034, LEATHER_DK, a_b=0)
    f.add("gear", b)
    co = Shell(f, .95, .024, .96, [(.96, .050), (1.2, .050), (1.38, .060), (1.48, .066)], crease=1.1)
    f.add("wear", co.body(col="#7c4a30", lining=IVORY_DK, resp=.9), co.sleeve("big", "#7c4a30", end=.905, scale=1.02), N.cuff(f, "fur", "#b5a890"))
    f.add("wear", ribbed_hem(f, co, "#4a2c1e", .958))
    f.add("wear", N.roll_collar(co, .036, "#b5a890", bump=.16, out=.018, up=.012))
    C = co.cloth
    f.add("wear", N.patch(f, C, [(.075, 1.345), (.075, 1.275)], [(.135, 1.345), (.135, 1.275)], 5, 5, thick=.003, col=OXBLOOD, trim=BRASS, lift=.0015))
    f.add("gear", N.patch(f, C, [(.103, 1.335), (.094, 1.312), (.097, 1.294), (.105, 1.285)], [(.106, 1.335), (.116, 1.312), (.113, 1.294), (.106, 1.285)], 5, 3, lift=.0045, thick=.002, col=BRASS, mat="toon_metal", resp=1))       # a plain flame
    f.add("wear", N.patch(f, C, [(-.15, 1.18), (-.15, 1.07)], [(-.075, 1.18), (-.075, 1.07)], 5, 5, thick=.003, col="#8a5639"))
    c = Coif(f, ("#7c2f16", "#a8481f", "#d2703a", "#f0a468"), "toon_hair_warm")
    c.cap([(0, 72), (30, 64), (52, 48), (68, 24), (82, -4), (100, -36), (140, -66), (180, -74)], col="#8e3a1a")
    mop(c, 7, 42, w=36)
    fringe(c, [(-38, 12, 32), (-24, 40, 30), (-10, 14, 34), (4, 46, 26), (16, 22, 36), (34, 44, 28), (46, 4, 32), (-52, -12, 28), (64, -46, 24), (-66, -56, 24), (26, 58, 18), (-2, 58, 18)], lift=8, seed=9)
    c.free([(8, -40, 156), (18, -52, 182), (40, -62, 196), (66, -58, 190)], [22, 24, 15, 0], segs=8, thick=6, tone=.2)
    c.free([(-8, -46, 156), (-20, -60, 178), (-44, -70, 184), (-64, -70, 170)], [22, 22, 13, 0], segs=8, thick=6, tone=.1)
    c.free([(0, -60, 154), (4, -84, 172), (18, -106, 176), (34, -120, 166)], [20, 20, 12, 0], segs=8, thick=6, tone=.0)

    def pose(p):
        p.shift = A(0, -.002, 0)
        p.turn(Hips=(0, 3, 0), Spine=(-3, 0, 0), Chest=(-5, 0, 0), UpperChest=(-3, 0, 0), Neck=(0, -3, 0), Head=(-3, -6, 2))
        p.legs((.055, .02, 12), (-.055, .0, 12))
        h = p.spot("Head", (.088, .07, 1.655))
        p.arm("Left", h, A(1, -.15, -.1), A(-.62, .72, .10), A(-.30, -.55, .9), "flat", palm=(.155, -.012))
        relaxed_arm(p, "Right", .25, curl="fist")
    return f, pose


@person
def squad_c1():
    """Sanaa Adeyemi: the long sister; her half of the shared cape hangs from the left shoulder."""
    tail = [(0, -112, 86), (0, -168, 74), (0, -198, 10), (0, -196, -90), (0, -186, -200), (0, -176, -300)]
    f = Figure("squad_c1", Build(height=1.84, head=.93, legs=1.08, shoulder=1.03, chest=(.96, .96), waist=(.90, .94), hip=(.98, .97), arm=.92, fore=.94, arm_len=1.02, leg=.94, calf=.96, neck=.92, neck_len=1.2, pinch=.8, bust=.5),
               Face(skin="#5f3a2a", warm="#8c4436", lip="#7e3c36", line="#26110f", jaw=.94, chin=.90, chin_len=2, cheek=1.0, eye_w=1.05, eye_up=.88, eye_lo=.9, eye_tilt=5, lid=.35, iris="#b8862e", iris_size=.94, lash=.95, flick=1., brow="#140d10", brow_t=1.15, brow_arch=1.1,
                    nose=1.05, nose_w=1.2, nostril=.35, mouth=1.1, blush=.4, lower_lip=.9, rest=dict(smile=.2, brow_in=-2, brow_out=2)),
               {**N.CAPE_CHAIN, **tail_chain(tail)})
    pair_suit(f, GREEN, 1)
    c = Coif(f, ("#0f0b0e", "#1b1417", "#2c2024", "#493638"), "toon_hair_warm", vol=.92)
    c.cap([(0, 74), (28, 70), (50, 58), (66, 36), (80, 8), (98, -26), (140, -56), (180, -62)], ink=.6)
    cornrows(c)
    c.braid(tail, 17, 8, chain="hair_tail", sides=6)
    c.rod([(-15, -124, 92), (0, -142, 98), (15, -124, 92), (0, -110, 84)], 5.5, "toon_metal", BRASS, closed=True, n=14)
    for s_ in (1, -1):
        c.rod([(84 * s_, -2, -34), (90 * s_, 2, -46), (84 * s_, 6, -58), (78 * s_, 2, -46)], 2.4, "toon_metal", BRASS, closed=True, n=12)

    def pose(p):
        p.shift = A(.02, -.006, 0)
        p.turn(Hips=(0, 10, 3), Spine=(-1, 2, -2), Chest=(-1, 2, -1), UpperChest=(-1, 2, 0), Neck=(1, -6, 0), Head=(-2, -10, 2))
        p.legs((.08, -.01, 8), (-.13, .06, 24))
        side_hand(p, "Right", ("Hips", (.190, .03, 1.03)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
        relaxed_arm(p, "Left", .27)
    return f, pose


@person
def squad_c2():
    """Dayo Adeyemi: the short, round, laughing brother; the other half of the cape, goggles and a signal pistol."""
    f = Figure("squad_c2", Build(height=1.68, head=1.03, legs=.92, trunk=1.04, shoulder=1.14, chest=(1.20, 1.14), waist=(1.28, 1.20), hip=(1.18, 1.12), arm=1.16, fore=1.16, leg=1.16, calf=1.14, hand=1.06, foot=1.05, neck=1.22, neck_len=.8, pinch=.0, belly=.7),
               Face(skin="#5f3a2a", warm="#8c4436", lip="#7e3c36", line="#26110f", jaw=1.16, chin=1.08, chin_len=-3, cheek=1.14, eye_up=.92, eye_lo=.9, iris="#b8862e", iris_size=.96, lash=.6, flick=.25, brow="#140d10", brow_t=1.9, brow_arch=1.2, brow_z=2,
                    nose=1.0, nose_w=1.5, nostril=.6, mouth=1.25, blush=.5, smile_lines=.5, rest=dict(smile=1.15, open=6, squint=.4, brow_in=2, brow_out=2)),
               N.CAPE_CHAIN)
    pair_suit(f, GREEN, -1)
    c = Coif(f, ("#0f0b0e", "#1b1417", "#2c2024", "#493638"), "toon_hair_warm", vol=.93)
    c.cap([(0, 74), (28, 72), (50, 62), (66, 36), (80, 2), (98, -28), (140, -52), (180, -56)], lift=6, col="#1b1417", ink=.8)
    R = np.random.RandomState(2)
    c.puffs([(a + 12 * R.rand() * s_, z + 5 * R.rand(), 2) for s_ in (1, -1) for z, n in ((84, 5), (108, 5), (130, 4), (148, 3)) for a in np.linspace(6, 174, n)], 21, .62, seed=5, segs=7)
    c.beard([(-104, 0), (-76, 0), (-74, 12), (-70, 26), (-62, 38), (-50, 50), (-34, 64), (-8, 75), (12, 78)], lift=2.6, col="#1b1417")
    N.goggles(c, 96, 17, "#3f7f86", r=22)
    signal_pistol(f, 1)

    def pose(p):
        p.shift = A(-.01, -.012, 0)
        p.turn(Hips=(0, -10, -2), Spine=(-2, -2, 2), Chest=(-3, -2, 1), UpperChest=(-2, -2, 1), Neck=(0, 6, 0), Head=(-4, 10, -6))
        p.legs((.17, .03, 26), (-.13, -.01, 14))
        p.arm("Left", p.spot("Chest", (.33, .17, 1.36)), A(.8, -1, -.1), A(.16, .96, .25), A(-.15, .25, -1), "grip")
        side_hand(p, "Right", ("Chest", (.06, .22, 1.10)), (1, -.2, -.4), (-.85, -.2, .2), (-.1, .8, .5), "relax")
    return f, pose


# ================================================================== crew: two pairs, one wardrobe each
def smock(f, col, band, hem=.74):
    """Hangar smock with a broad coloured band: the shared garment of crew A."""
    sh = Shell(f, .55, .014, 1.0, crease=.8)
    f.add("wear", sh.body(col=col, mat="toon_drape", resp=.7), sh.collar(TURNED, col=band, inside=band))
    f.add("wear", N.skirt(f, 1.02, hem, 2, 178, .05, .018, col=col, lining=IVORY_DK, cols=14, rows=5))
    f.add("wear", N.patch(f, sh.cloth, [(-.135, 1.315), (-.14, 1.235)], [(.135, 1.315), (.14, 1.235)], 4, 12, thick=.0015, col=band, mat="toon_softleather"))
    b, at = N.belt(f, sh.cloth, 1.045, .040, LEATHER_DK, a_b=0, lift=.003, size=1.5)
    f.add("gear", b, N.hang(f, at, 65, (.056, .066, .030), LEATHER))
    return sh, at


@person
def crew_a1():
    """Marshaller: ear cups against the noise of the mechs, two brass-framed signal paddles."""
    f = Figure("crew_a1", Build(height=1.78, head=.98, shoulder=1.12, chest=(1.10, 1.06), waist=(1.12, 1.06), hip=(1.05, 1.04), arm=1.08, fore=1.10, leg=1.04, hand=1.06, neck=1.12, pinch=.1, belly=.3),
               Face(skin="#eab68c", warm="#d08a66", lip="#b56a58", line="#6a3428", jaw=1.08, chin=1.0, cheek=1.02, eye_up=.80, eye_lo=.84, eye_tilt=3, lid=.2, iris="#4a3424", iris_size=.94, lash=.6, flick=.3, brow="#221c22", brow_t=1.8, brow_arch=.7, nose=1.0, nose_w=1.25,
                    nostril=.4, age=.25, blush=.5, rest=dict(smile=-.2, brow_in=-2.5, open=2.5)))
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.10, seams=False))
    f.add("body", N.boots(f, "#4f3526", straps=1, cap=True), N.hands(f, "glove", "#6a4a30", plate=False))
    sh, at = smock(f, IVORY, OXBLOOD)
    f.add("wear", sh.sleeve("coat", IVORY), N.cuff(f, "band", OXBLOOD))
    c = Coif(f, ("#17141a", "#26212a", "#3a3440", "#5c5464"))
    c.cap([(0, 74), (28, 70), (50, 56), (66, 30), (80, 2), (98, -30), (140, -58), (180, -66)])
    nape(c, -50, 5, w=34, seed=5)
    fringe(c, [(-44, 30, 32), (-28, 56, 30), (-34, 62, 26), (2, 44, 30), (14, 22, 34), (28, 30, 34), (44, 12, 32), (58, -6, 26), (-60, 2, 26)], lift=10, seed=12, root=138)
    ear_cups(c)
    for s_ in (1, -1):
        paddle(f, s_)

    def pose(p):
        p.turn(Hips=(0, 0, 0), Chest=(-3, 0, 0), UpperChest=(-2, 0, 0), Head=(-2, 4, 0))
        p.legs((.15, .01, 18), (-.15, .01, 18))
        p.arm("Left", A(.44, 1.52, .22), A(1, -.8, -.2), A(-.1, .3, 1), A(.22, 1, -.1), "grip")
        p.arm("Right", A(-.36, 1.06, .26), A(-1, -.3, -.5), A(.2, .1, 1), A(-.95, .30, .1), "grip")
    return f, pose


@person
def crew_a2():
    """Line hand: coil of hawser over the shoulder, kerchief, sleeves rolled, boathook."""
    f = Figure("crew_a2", Build(height=1.71, head=1.0, shoulder=1.04, chest=(1.04, 1.02), waist=(1.06, 1.03), hip=(1.10, 1.04), arm=1.02, fore=1.06, leg=1.04, neck=1.0, pinch=.35, bust=.7),
               Face(skin="#a06a45", warm="#a85a40", lip="#8f463c", line="#45201a", jaw=1.0, chin=.96, cheek=1.06, eye_up=.90, eye_lo=.92, eye_tilt=2, lid=.3, iris="#5a3a22", iris_size=.98, lash=.85, flick=.6, brow="#241818", brow_t=1.35, brow_arch=.9, nose=1.0, nose_w=1.2,
                    nostril=.3, mouth=1.1, blush=.6, lower_lip=.7, rest=dict(smile=.7, squint=.15), rest_r=dict(smile=1.1, brow_out=3)))
    f.add("wear", N.trousers(f, CHARCOAL, loose=1.10, seams=False))
    f.add("body", N.boots(f, "#4f3526", straps=1, cap=True))
    sh, at = smock(f, IVORY, OXBLOOD)
    rolled(f, sh, IVORY, "#6a4a30")
    hawser(f, sh.cloth)
    c = Coif(f, ("#1c1213", "#2e1d1c", "#4a2f2a", "#6f4a3e"), "toon_hair_warm")
    c.cap([(0, 72), (30, 64), (52, 48), (68, 24), (82, -4), (100, -36), (140, -66), (180, -74)])
    nape(c, -92, 8, w=40, top=curve([(70, 34), (95, 4), (130, -28), (180, -38)]))
    fringe(c, [(-30, 46, 26), (-44, 20, 30), (-58, -20, 30), (-68, -60, 28), (26, 50, 22), (40, 30, 28), (55, -8, 30), (67, -50, 28)], lift=8, seed=6, root=74)
    N.kerchief(c, OXBLOOD, front=72, lift=9.)

    def pose(p):
        p.shift = A(.03, -.01, 0)
        p.turn(Hips=(0, -6, 4), Spine=(0, 0, -2), Chest=(-2, 0, -2), UpperChest=(0, 0, -1), Neck=(0, 4, 1), Head=(-1, 8, 3))
        p.legs((.09, .0, 12), (-.15, .06, 28))
        p.arm("Right", A(-.36, 1.20, .18), A(-1, -.6, -.5), A(.4, -.1, 1), A(-.04, 1, .02), "grip")
        side_hand(p, "Left", ("Hips", (.190, .03, 1.03)), (1, .1, -.5), (-.55, -.55, .55), (.25, .55, .8), "fist")
    boathook(f, -1, 1.20)
    return f, pose


def overalls(f, col, shirt):
    """Bib overalls with brass buckles: the shared garment of crew B."""
    dk = mix(col, "#000000", .22)
    f.add("body", N.chest(f))
    sh = Shell(f, .30, .009, 1.03, [(1.03, 0), (1.34, 0), (1.42, .030), (1.48, .058)], crease=.9)
    f.add("wear", N.trousers(f, col, loose=1.14, shin=1.08, seams=True))
    f.add("wear", sh.body(col=shirt, lining=mix(shirt, "#000000", .3), resp=.5), sh.collar(TURNED, col=shirt))
    lo = Shell(f, .30, .013, .905, crease=.25)
    p = lo.body(col=col, mat="toon_twill", resp=.25)[0]
    p["f"] = [q for q in p["f"] if p["v"][list(q), 2].max() < 1.145]
    f.add("wear", p)
    C = Cloth([sh.cloth_piece, p])
    s_ = sh.cloth_piece
    s_["f"] = [q for q in s_["f"] if s_["v"][list(q), 2].max() > 1.10]      # no shirt below the bib
    f.add("wear", N.belt(f, C, 1.118, .026, dk, buckle=None, mat="toon_twill", lift=.0)[0])
    f.add("wear", N.patch(f, C, [(-.084, 1.320), (-.098, 1.22), (-.125, 1.112)], [(.084, 1.320), (.098, 1.22), (.125, 1.112)], 8, 9, thick=.005, lift=.003, col=col, mat="toon_twill", resp=.1, trim=dk))
    f.add("wear", N.patch(f, C, [(-.045, 1.275), (-.045, 1.195)], [(.045, 1.275), (.045, 1.195)], 4, 5, thick=.003, lift=.009, col=mix(col, "#ffffff", .07), mat="toon_twill", resp=.1, trim=dk))
    f.add("wear", N.strap(f, C, [(.070, -.14, 1.312), (.090, -.08, 1.42), (.086, .02, 1.45), (.060, .11, 1.36), (.030, .13, 1.22), (.02, .13, 1.11)], .026, dk, lift=.003, mat="toon_twill", resp=.1, sym=True))
    f.add("gear", N.buttons(f, C, [(.070, 1.303)], .0100, lift=.010, sym=True))
    return sh


@person
def crew_b1():
    """Loader: a mountain with a small moustache and a flat cap, oil keg on the shoulder as if it were a pillow."""
    f = Figure("crew_b1", Build(height=1.80, head=.96, legs=.94, trunk=1.04, shoulder=1.34, chest=(1.32, 1.24), waist=(1.34, 1.24), hip=(1.20, 1.14), arm=1.42, fore=1.40, leg=1.22, calf=1.20, hand=1.18, foot=1.1, neck=1.5, neck_len=.68, pinch=0, belly=.65, pec=.8),
               Face(skin="#f0c0a2", warm="#dc8468", lip="#bf6c5c", line="#7a3c2e", jaw=1.2, chin=1.16, cheek=1.08, eye_up=.74, eye_lo=.78, lid=.6, eye_tilt=-3, iris="#6a8aa0", iris_size=.86, lash=.5, flick=.1, lower=.5, brow="#8a5a32", brow_t=1.9, brow_arch=.9, brow_z=1,
                    nose=1.05, nose_w=1.5, nostril=.6, mouth=1.0, age=.35, blush=1, rest=dict(smile=.5, brow_in=4)))
    sh = overalls(f, "#4a5a52", "#b04a3a")
    f.add("body", N.boots(f, LEATHER, straps=1))
    rolled(f, sh, "#b04a3a", "#7a5638", fore=1.06)
    keg(f)
    c = Coif(f, ("#6b4020", "#8f5a2e", "#b88048", "#dcb078"), "toon_hair_warm", vol=.94)
    c.cap([(0, 74), (30, 68), (52, 52), (68, 22), (80, 2), (98, -26), (140, -48), (180, -54)], lift=4, col="#8f5a2e", ink=.6)
    nape(c, -56, 8, w=34, top=lambda a: 62.)
    c.moustache([(2, -44, 3), (12, -47, 6), (24, -52, 7), (34, -46, 9)], [11, 13, 9, 0], thick=5)
    N.flat_cap(c, "#4d4038", tilt=-5)

    def pose(p):
        p.shift = A(-.03, -.012, 0)
        p.turn(Hips=(0, 4, -3), Spine=(0, 0, 2), Chest=(-1, 0, 3), UpperChest=(0, 0, 1), Neck=(1, -3, -3), Head=(1, -6, -6))
        p.legs((.19, .03, 24), (-.17, .0, 20))
        p.arm("Left", p.spot("UpperChest", (.245, .225, 1.555)), A(1, -.8, .3), A(-.35, .55, -.55), A(-.8, -.3, .3), "relax")
        relaxed_arm(p, "Right", .36)
    return f, pose


@person
def crew_b2():
    """Lamp trimmer: thin old woman with a pipe stem jaw, lantern pole, cap too big, sees everything."""
    f = Figure("crew_b2", Build(height=1.70, head=1.0, legs=1.0, shoulder=.94, chest=(.94, .94), waist=(.98, .98), hip=(.98, .98), arm=.88, fore=.92, leg=.92, calf=.92, hand=1.04, neck=.88, neck_len=.9, pinch=.2, bust=.3),
               Face(skin="#c98d62", warm="#b56c4c", lip="#9c5446", line="#54281e", jaw=.94, chin=.92, chin_len=3, cheek=.96, eye_up=.74, eye_lo=.8, lid=.5, eye_tilt=1, iris="#4a3a2a", iris_size=.9, lash=.6, flick=.4, brow="#c9c4bd", brow_t=1.5, brow_arch=1.2, brow_z=1,
                    nose=1.2, nose_w=1.15, nose_hook=1.8, nostril=.5, mouth=1.08, age=1., blush=.3, hollow=.6, rest=dict(smile=.45, squint=.35), rest_r=dict(smile=.9, squint=.7, brow_in=-1)))
    sh = overalls(f, "#4a5a52", IVORY)
    f.add("body", N.boots(f, LEATHER, straps=1), N.hands(f, "fingerless", "#7a5638"))
    f.add("wear", sh.sleeve("shirt", IVORY), N.cuff(f, "band", IVORY))
    f.add("wear", N.scarf(f, "#c08a34", r=.022, wide=.95))
    c = Coif(f, ("#9c968e", "#b8b2a8", "#d8d3ca", "#f0ede6"), "toon_hair_pale")
    c.cap([(0, 74), (30, 66), (52, 50), (68, 24), (82, -4), (100, -36), (140, -66), (180, -74)], col="#aaa49a")
    nape(c, -84, 8, w=38, top=lambda a: 62.)
    fringe(c, [(-26, 40, 22), (-42, 26, 28), (-56, -10, 30), (-68, -48, 28), (24, 44, 22), (40, 22, 28), (56, -16, 30), (68, -54, 28)], lift=8, seed=8, root=64)
    N.flat_cap(c, "#6a3a2c", tilt=7, puff=1.25)
    lantern_pole(f, -1, 1.16)

    def pose(p):
        p.shift = A(.02, -.006, 0)
        p.turn(Hips=(2, -4, 3), Spine=(5, 0, -1), Chest=(5, 0, -1), UpperChest=(3, 0, 0), Neck=(-4, 2, 0), Head=(-7, 6, -6))
        p.legs((.08, .0, 12), (-.12, .05, 24))
        p.arm("Right", A(-.32, 1.16, .22), A(-1, -.6, -.5), A(.5, -.1, .9), A(-.03, 1, .05), "grip")
        side_hand(p, "Left", ("Hips", (.07, -.17, 1.05)), (1, -.1, -.6), (-.9, -.1, .1), (0, .5, -.9), "relax")
    return f, pose


# ------------------------------------------------------------------ run
def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    names = [a for a in args if "=" not in a and a not in ("keys", "speech", "pieces")] or list(CAST)
    from aegis import review as RV
    os.makedirs(opt["out"], exist_ok=True)
    for n in names:
        t0 = time.time()
        RV.reset()
        f, pose = CAST[n]()
        rep = f.finish(f"{opt['out']}/{n}.glb", rays=int(opt.get("rays", 16)), keys="speech" if "speech" in args else "keys" in args)
        p = Pose(f)
        pose(p)
        crown = f.fit.one("Head", f.F.world((0, -8, 146))[0])[2]
        N.write_pose(f"{opt['out']}/{n}.json", dict(p.json(), tris=rep["tris"], parts=rep["parts"], height=round(float(crown), 3), bytes=rep["bytes"], bones=len(rep["bones"])))
        if "pieces" in args:
            for m, ps in f.kit.meshes.items():
                big = sorted(((sum(len(q) - 2 for q in p["f"]), p["mat"], i) for i, p in enumerate(ps)), reverse=True)[:9]
                print("   ", m, big)
        print("NPC", n, rep["tris"], "tris", "culled", rep["culled"], rep["parts"], "height", round(float(crown), 3), rep["bytes"] // 1024, "KB", len(rep["bones"]), "bones", round(time.time() - t0, 1), "s", flush=True)


main()
