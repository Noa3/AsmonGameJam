"""Blockout sketches for designs without a reference picture. Silhouette studies, not game assets.

usage: blender/run.sh blender/concepts/blockouts.py -- out_dir [group ...]
"""
import math
import os
import sys

import bpy
from mathutils import Vector as V

from aegis import emblems as E
from aegis import review as RV
from aegis.geo import MIRROR, R, S, T, Build, aim, bezier, body_surf, lerp, linspace, net, wrap
from aegis.mech import feather, nozzle, pipe, tank


def oct_ring(p, q, w, d, cut=.3):
    """Chamfered rectangle around point p across the direction q."""
    m = aim(p, V(p) + V(q), up=(0, -1, 0))
    pts = [(-w, -d * (1 - cut)), (-w * (1 - cut), -d), (w * (1 - cut), -d), (w, -d * (1 - cut)),
           (w, d * (1 - cut)), (w * (1 - cut), d), (-w * (1 - cut), d), (-w, d * (1 - cut))]
    return [m @ V((x, y, 0)) for x, y in pts]


def limb(b, a, c, w0, w1, mat="iron", d=1.0, bevel=.012, band="brass"):
    a, c = V(a), V(c)
    q = c - a
    rings = [oct_ring(a + q * s, q, w, w * d) for s, w in ((.06, w0 * .8), (.16, w0), (.78, w1), (.92, w1 * .8))]
    b.loft(rings, mat=mat, bevel=bevel, smooth=25)
    if band:
        rings = [oct_ring(a + q * s, q, w, w * d) for s, w in ((.70, w1 * 1.09), (.77, w1 * 1.12))]
        b.loft(rings, mat=band, bevel=bevel * .5, smooth=25)


def joint(b, p, r, axis=(1, 0, 0), w=None, mat="dark"):
    w = w or r * 2
    a = V(axis).normalized()
    b.hub(aim(V(p), V(p) + a), r, w, mat=mat, ring="brass", segs=16)


def block(b, secs, mat="iron", bevel=.02, n=8):
    """Loft of (z, half width, front y, back y[, x]) sections with chamfered corners."""
    rings = []
    for s in secs:
        z, w, f, k = s[:4]
        x = s[4] if len(s) > 4 else 0
        c = .28
        D = (k - f)
        rings.append([V((x - w, f + D * c, z)), V((x - w * (1 - c), f, z)), V((x + w * (1 - c), f, z)), V((x + w, f + D * c, z)),
                      V((x + w, k - D * c, z)), V((x + w * (1 - c), k, z)), V((x - w * (1 - c), k, z)), V((x - w, k - D * c, z))])
    b.loft(rings, mat=mat, bevel=bevel, smooth=25)


def eyes(b, y, z, x, w, h, mat="glow_red"):
    for s in (-1, 1):
        with b.at(T(s * x, y, z) @ R("Y", s * -12)):
            b.box((w, .03, h), mat=mat, bevel=0)


def foot(b, x, y, z, w, l, h, mat="iron"):
    with b.at(T(x, y - l * .18, 0)):
        b.box((w, l, h), mat=mat, bevel=h * .12, taper=(.72, .62), shear=(0, l * .10), center=False)
        b.box((w * 1.08, l * 1.04, h * .22), mat="dark", bevel=h * .05, center=False)


def human_legs(b, hip, knee, ankle, w, mat="iron", fl=1.0, kn=1.25):
    for s in (-1, 1):
        H, K, A = [V((p[0] * s, p[1], p[2])) for p in (hip, knee, ankle)]
        joint(b, H, w * .9)
        limb(b, H, K, w * 1.05, w * .85, mat)
        joint(b, K, w * .62)
        with b.at(aim(K + V((0, -w * .8, w * .1)), K + V((0, -w * 1.8, 0)))):
            b.prism([(-w * .8, w * .6), (-w * .5, -w * .5), (0, -w * 1.1), (w * .5, -w * .5), (w * .8, w * .6), (0, w * .9)], w * .22,
                    mat=mat, side_mat="brass", bevel=.012)
        limb(b, K, A, w * .8, w * .95, mat)
        foot(b, A.x, A.y, 0, w * 1.9, w * 3.1 * fl, A.z * 1.0, mat)


def cloak(b, x0, x1, z0, z1, y0, y1, n=7, mat="cloth_dark", ragged=.0):
    def P(u, v):
        x = lerp(lerp(-x0, x0, u), lerp(-x1, x1, u), v)
        f = math.sin(u * n * math.pi) * (.05 + .16 * v)
        z = lerp(z0, z1 + ragged * (math.sin(u * 23) + math.sin(u * 51)) * .5, v)
        return V((x, lerp(y0, y1, v) + f, z))
    b.plate(P, us=40, vs=8, t=.02, mat=mat, bevel=0, back_mat=mat, smooth=80, flip=True, inlay=False)


# ------------------------------------------------------------------ Iron Paladin, 6 m
def paladin(b, k):
    wide = (1.0, .86, 1.16)[k]
    hunch = (0, 0, -.28)[k]
    human_legs(b, (.46 * wide, 0, 2.75), (.60 * wide, -.10, 1.55), (.66 * wide, .05, .42), .26 * wide)
    block(b, [(2.55, .42 * wide, -.32, .32), (2.95, .58 * wide, -.42, .40), (3.15, .46 * wide, -.34, .32)], "dark")
    block(b, [(3.10, .46 * wide, -.36, .34), (3.55, .72 * wide, -.58 + hunch * .5, .48), (4.15, .92 * wide, -.62 + hunch, .52),
              (4.55, .74 * wide, -.42 + hunch, .46), (4.70, .36, -.26 + hunch, .30)])
    # furnace core
    with b.at(T(0, -.64 + hunch, 4.02) @ R("X", 90)):
        b.gem(.30, .46, .10, mat="crystal_red", frame="brass", fw=.07, fd=.07)
    # waist skirt
    for s in (-1, 1):
        P = net([[(s * .10, -.46, 3.0), (s * .42 * wide, -.42, 3.0), (s * .70 * wide, -.10, 3.0)],
                 [(s * .12, -.60, 2.1), (s * .55 * wide, -.52, 2.0), (s * .86 * wide, -.12, 2.15)]])
        b.plate(P, us=4, vs=3, t=.05, trim=.05, mat="iron", tmat="brass", flip=s < 0, bevel=.01)
    hz = 4.72
    hy = hunch * 1.1
    if k == 0:      # tower knight: crowned great helm, tower shield, mace
        block(b, [(hz, .22, hy - .24, hy + .24), (hz + .30, .27, hy - .34, hy + .27), (hz + .62, .27, hy - .31, hy + .27), (hz + .78, .22, hy - .24, hy + .22)])
        eyes(b, hy - .345, hz + .40, .11, .16, .035)
        with b.at(T(0, hy, hz + .78)):
            b.lathe([(.25, 0), (.27, .05), (.27, .10)], segs=12, mat="brass")
            for i in range(8):
                a = math.pi / 4 * i
                with b.at(T(.25 * math.cos(a), .25 * math.sin(a), .10)):
                    b.lathe([(.05, 0), (.03, .16), (0, .40)], segs=5, mat="brass")
        cloak(b, .62, 1.10, 4.55, .9, .52, 1.05)
    elif k == 1:    # crusader: tall cross-slit helm with wings, slimmer, greatsword and kite shield
        block(b, [(hz, .19, hy - .24, hy + .20), (hz + .34, .24, hy - .36, hy + .24), (hz + .70, .20, hy - .22, hy + .22), (hz + .92, .05, hy - .06, hy + .06)])
        eyes(b, hy - .34, hz + .44, .09, .13, .03)
        with b.at(T(0, hy - .375, hz + .30)):
            b.box((.05, .03, .55), mat="brass", bevel=.008)
        for s in (-1, 1):
            for i in range(4):
                feather(b, [(s * .24, hy, hz + .40 + i * .06), (s * (.42 + .05 * i), hy + .10, hz + .62 + i * .12), (s * (.50 + .10 * i), hy + .34, hz + .78 + i * .17)], .07, .02, mat="brass", side=(0, .4, 1))
        cloak(b, .5, .9, 4.5, .7, .50, 1.20, mat="cloth_red")
    else:           # siege bull: hunched, horned, wide, two weapons and a shield on the forearm
        block(b, [(hz - .30, .24, hy - .42, hy + .10), (hz - .02, .30, hy - .52, hy + .14), (hz + .22, .22, hy - .36, hy + .12)])
        eyes(b, hy - .53, hz - .04, .13, .17, .04)
        for s in (-1, 1):
            pts = bezier([(s * .26, hy - .10, hz + .08), (s * .62, hy - .14, hz + .16), (s * .86, hy - .42, hz + .44), (s * .74, hy - .72, hz + .78)], 5)
            b.tube(pts, [lerp(.11, .012, i / (len(pts) - 1)) for i in range(len(pts))], segs=8, mat="brass")
            b.cyl((s * .42, .44, 4.3), (s * .52, .74, 5.35), .15, .13, mat="copper", bevel=.02)
            b.cyl((s * .52, .74, 5.35), (s * .525, .755, 5.42), .17, mat="brass")
    # arms
    for s in (-1, 1):
        sh = V((s * 1.02 * wide, hunch * .6, 4.28))
        joint(b, sh, .26, w=.5)
        D = body_surf([(0, 4.86, .05, .05, .05, sh.x, sh.y), (.3, 4.78, .40, .42, .42, sh.x, sh.y), (.7, 4.50, .56, .55, .55, sh.x, sh.y), (1, 4.14, .60, .58, .58, sh.x, sh.y), (1.3, 3.86, .56, .54, .54, sh.x, sh.y)], n=2.6)
        a0, a1 = (-40, 220) if s > 0 else (-220, 40)
        b.plate(wrap(D, (a0, a1), .05, [(0, .8), (.5, 1.12), (1, .8)]), us=9, vs=4, t=.05, trim=.06, mat="iron", tmat="brass", bevel=.012)
        b.plate(wrap(D, (a0 + 30, a1 - 30), .95, [(0, 1.1), (.5, 1.36), (1, 1.1)], -.06), us=9, vs=3, t=.05, trim=.05, mat="iron", tmat="brass", bevel=.012)
        el = sh + V((s * .22, .02, -.95))
        wr = el + V((s * .04, -.42, -.72))
        limb(b, sh, el, .22 * wide, .19 * wide, "dark", band=None)
        joint(b, el, .19)
        limb(b, el, wr, .25 * wide, .29 * wide)
        with b.at(T(*(wr + V((0, -.08, -.14))))):
            b.box((.26, .34, .30), mat="dark", bevel=.04)
        g = wr + V((0, -.10, -.18))
        if s < 0:   # right hand weapon
            if k == 0:
                b.cyl(g + V((0, .5, -.5)), g + V((0, -1.5, 1.35)), .05, mat="dark")
                with b.at(aim(g + V((0, -1.3, 1.15)), g + V((0, -2.2, 2.0)))):
                    b.lathe([(.10, 0), (.24, .12), (.26, .42), (.12, .58), (.05, .74)], segs=8, mat="iron", bevel=.02, smooth=10)
                    for i in range(8):
                        with b.at(R("Z", 45 * i), T(.27, 0, .28)):
                            b.box((.16, .03, .38), mat="brass", bevel=.01, taper=(.4, 1))
            elif k == 1:
                with b.at(aim(g, g + V((0, -.72, -.70)))):
                    b.loft([[V((-.14, 0, z)), V((0, -.035, z)), V((.14, 0, z)), V((0, .035, z))] if z < 3.2 else [V((-.01, 0, z)), V((0, -.005, z)), V((.01, 0, z)), V((0, .005, z))] for z in (.34, 2.7, 3.3)], mat="steel", smooth=10)
                    b.box((.80, .10, .10), mat="brass", bevel=.02) if False else None
                    with b.at(T(0, 0, .30)):
                        b.box((.85, .10, .11), mat="brass", bevel=.02)
                    b.cyl((0, 0, -.5), (0, 0, .3), .045, mat="leather")
            else:
                b.cyl(g + V((0, .6, .0)), g + V((0, -1.7, .25)), .06, mat="dark")
                with b.at(T(*(g + V((0, -1.7, .25)))) @ R("X", 6)):
                    b.box((.46, .50, .95), mat="iron", bevel=.05)
                    b.box((.52, .30, .30), mat="brass", bevel=.03)
        else:       # shield
            c = wr + V((s * .30, -.25, .1))
            o = {0: [(-.75, 1.5), (.75, 1.5), (.82, 1.2), (.82, -1.5), (.5, -1.9), (-.5, -1.9), (-.82, -1.5), (-.82, 1.2)],
                 1: [(-.72, 1.25), (0, 1.45), (.72, 1.25), (.70, .1), (.45, -1.0), (0, -1.9), (-.45, -1.0), (-.70, .1)],
                 2: [(-.55, .95), (.55, .95), (.95, .3), (.80, -.6), (0, -1.1), (-.80, -.6), (-.95, .3)]}[k]
            with b.at(T(*c) @ R("Z", 28) @ R("X", 90)):
                b.prism(o, .12, mat="iron", side_mat="brass", bevel=.03)
                b.prism([(x * .86, y * .88) for x, y in o], .16, mat="iron", side_mat="brass", bevel=.02)
                with b.at(T(0, .1, .16)):
                    E.stamp(b, E.fleur_de_lis() if k != 2 else E.star4(.45), T(), 1.1, .05, mat="filigree", bevel=.008)
                # fracture lines: the seven pre-cut pieces
                for p, q in (((-.8, .5), (.8, .2)), ((-.1, 1.5), (.1, .35)), ((-.2, .4), (-.7, -1.4)), ((.25, .3), (.55, -1.5)), ((-.5, -.6), (.45, -.8))):
                    p, q = V((*p, .165)) * (1 if k != 2 else .6), V((*q, .165)) * (1 if k != 2 else .6)
                    p.z = q.z = .165
                    b.tube([p, q], .012, segs=4, mat="glow_red")


# ------------------------------------------------------------------ Foundry Colossus, 12 m
def weak_pipe(b, pts, r):
    pipe(b, pts, r, mat="copper", collars=(0, 1, -1), segs=12)
    b.tube(bezier(pts, 4)[3:6], r * 1.25, segs=12, mat="glow_gold")


def colossus(b, k):
    if k == 0:       # walking blast furnace
        human_legs(b, (1.5, 0, 4.6), (1.95, -.35, 2.6), (2.1, .1, .85), .78, fl=.9)
        block(b, [(4.2, 1.5, -1.1, 1.1), (5.0, 1.9, -1.4, 1.4), (5.5, 1.5, -1.1, 1.1)], "dark", bevel=.06)
        b.lathe([(1.5, 5.3), (2.35, 5.9), (2.45, 7.2), (2.1, 8.6), (1.35, 9.7), (1.15, 10.6), (1.35, 10.75), (1.35, 11.1)], segs=20, mat="iron", bevel=.05,
                mats=["iron", "brass", "iron", "iron", "gun", "brass", "brass"])
        b.lathe([(1.1, 11.0), (.9, 10.9), (0, 10.9)], segs=20, mat="heat", caps=(False, False))
        with b.at(T(0, -2.35, 6.9) @ R("X", 90)):
            b.lathe([(1.05, -.1), (1.15, .0), (1.15, .25), (.95, .32), (.85, .1)], segs=16, mat="brass")
            b.lathe([(.86, .1), (0, .12)], segs=16, mat="heat", caps=(False, False))
            for i in range(5):
                with b.at(T(-.7 + .35 * i, 0, .2)):
                    b.box((.09, 1.7, .12), mat="dark", bevel=.02)
        block(b, [(8.6, .5, -2.3, -1.2), (9.1, .62, -2.5, -1.2), (9.6, .45, -2.2, -1.1)], "iron", bevel=.05)
        eyes(b, -2.52, 9.15, .26, .34, .09, "glow_gold")
        arm = .85
    elif k == 1:     # crane smith: asymmetric, one press hammer, one crane claw
        human_legs(b, (1.35, 0, 4.9), (1.9, -.4, 2.8), (1.9, .2, .85), .68)
        block(b, [(4.5, 1.3, -1.0, 1.0), (5.4, 1.5, -1.2, 1.1), (5.9, 1.2, -1.0, 1.0)], "dark", bevel=.06)
        block(b, [(5.7, 1.3, -1.1, 1.1), (6.9, 2.2, -1.9, 1.5), (8.3, 2.7, -1.9, 1.6), (9.2, 2.0, -1.2, 1.3)], "iron", bevel=.08)
        with b.at(T(0, -1.95, 7.5) @ R("X", 90)):
            b.gem(1.3, 1.9, .3, mat="crystal_amber", frame="brass", fw=.22, fd=.22)
        block(b, [(9.0, .6, -2.0, -.6), (9.6, .75, -2.3, -.5), (10.2, .55, -1.9, -.5)], "iron", bevel=.05)
        eyes(b, -2.32, 9.65, .32, .40, .10, "glow_gold")
        for i, (x, h) in enumerate(((-.9, 12.0), (0, 11.4), (.9, 11.8))):
            b.cyl((x, 1.1, 8.6), (x, 1.3, h - .3), .36, .30, mat="gun", bevel=.03)
            b.cyl((x, 1.3, h - .3), (x, 1.3, h), .42, mat="brass", bevel=.03)
        arm = .72
    else:            # four-legged anvil beast
        for sx in (-1, 1):
            for sy in (-1, 1):
                H, K, A = V((sx * 1.7, sy * 2.3, 5.4)), V((sx * 3.1, sy * 3.5, 4.4)), V((sx * 3.3, sy * 3.9, .8))
                joint(b, H, .8, axis=(0, 1, 0))
                limb(b, H, K, .75, .62)
                joint(b, K, .62, axis=(0, 1, 0))
                limb(b, K, A, .62, .80)
                foot(b, A.x, A.y + .3, 0, 2.0, 2.2, .9)
                weak_pipe(b, [(sx * 1.5, sy * 1.5, 6.9), (sx * 2.6, sy * 2.2, 7.1), (sx * 3.2, sy * 3.0, 5.4)], .17)
        block(b, [(4.6, 1.5, -2.9, 2.9), (5.6, 2.2, -3.5, 3.4), (6.8, 2.3, -3.4, 3.3), (7.5, 1.6, -2.4, 2.6)], "iron", bevel=.08)
        block(b, [(7.3, .9, -2.6, -.6), (8.6, 1.5, -3.0, -.4), (9.8, 1.6, -2.8, -.3), (10.5, 1.0, -2.1, -.4)], "iron", bevel=.06)
        with b.at(T(0, -3.0, 9.0) @ R("X", 90)):
            b.gem(.9, 1.3, .2, mat="crystal_amber", frame="brass", fw=.16, fd=.16)
        block(b, [(10.4, .45, -2.5, -1.0), (11.0, .62, -2.8, -.9), (11.6, .40, -2.3, -.9)], "iron", bevel=.05)
        eyes(b, -2.82, 11.05, .26, .32, .09, "glow_gold")
        b.cyl((0, 1.2, 7.3), (0, 1.5, 11.9), .62, .5, mat="gun", bevel=.05)
        b.cyl((0, 1.5, 11.6), (0, 1.52, 12), .72, mat="brass", bevel=.04)
        arm = .55
    # arms with weak points
    for s in (-1, 1):
        sh = {0: V((s * 3.0, 0, 8.4)), 1: V((s * 3.15, -.1, 8.3)), 2: V((s * 2.1, -1.9, 9.5))}[k]
        joint(b, sh, arm * 1.15, w=arm * 2)
        D = body_surf([(0, sh.z + arm * 1.7, .1, .1, .1, sh.x, sh.y), (.4, sh.z + arm * 1.4, arm * 1.2, arm * 1.3, arm * 1.3, sh.x, sh.y), (1, sh.z + .1, arm * 1.8, arm * 1.8, arm * 1.8, sh.x, sh.y)], n=3)
        a0, a1 = (-40, 220) if s > 0 else (-220, 40)
        b.plate(wrap(D, (a0, a1), .1, [(0, .8), (.5, 1.1), (1, .8)]), us=9, vs=4, t=.12, trim=.16, mat="iron", tmat="brass", bevel=.03)
        L = {0: 2.5, 1: 2.3, 2: 1.9}[k]
        el = sh + V((s * .55, .1, -L))
        wr = el + V((s * .1, -1.1, -L * .85))
        limb(b, sh, el, arm * .8, arm * .7, "dark", band=None)
        joint(b, el, arm * .72)
        limb(b, el, wr, arm * 1.0, arm * 1.2)
        if k != 2:
            weak_pipe(b, [sh + V((-s * .6, 1.2, .1)), sh + V((s * .5, 1.7, -.9)), el + V((s * .3, 1.1, .2)), el + V((s * .2, .55, -.6))], .22)
        if (k == 1 and s > 0):      # crane claw
            b.cyl(wr, wr + V((0, -.3, -.8)), .5, .4, mat="brass")
            for i in range(3):
                a = 2 * math.pi * i / 3 + .5
                d = V((math.cos(a), math.sin(a), 0))
                c = wr + V((0, -.3, -.8))
                limb(b, c + d * .2, c + d * 1.3 + V((0, 0, -.7)), .22, .18, "gun", band=None)
                limb(b, c + d * 1.3 + V((0, 0, -.7)), c + d * .35 + V((0, 0, -2.0)), .18, .06, "steel", band=None)
        elif k == 1:                # press hammer
            b.cyl(wr + (el - wr) * .15, wr + V((0, -.2, -.9)), .62, .70, mat="dark", bevel=.05)
            block(b, [(wr.z - 2.6, 1.15, wr.y - 1.3, wr.y + .9, wr.x), (wr.z - 2.2, 1.3, wr.y - 1.5, wr.y + 1.1, wr.x), (wr.z - .9, 1.3, wr.y - 1.5, wr.y + 1.1, wr.x), (wr.z - .5, 1.0, wr.y - 1.1, wr.y + .8, wr.x)], "iron", bevel=.08)
            block(b, [(wr.z - 1.75, 1.36, wr.y - 1.56, wr.y + 1.16, wr.x), (wr.z - 1.45, 1.36, wr.y - 1.56, wr.y + 1.16, wr.x)], "brass", bevel=.04)
        else:                       # fists with glowing knuckles
            q = arm / .85
            block(b, [(wr.z - 1.5 * q, .62 * q, wr.y - .9 * q, wr.y + .5 * q, wr.x), (wr.z - .9 * q, .85 * q, wr.y - 1.1 * q, wr.y + .7 * q, wr.x), (wr.z - .1 * q, .7 * q, wr.y - .9 * q, wr.y + .6 * q, wr.x)], "gun", bevel=.08)
            block(b, [(wr.z - .85 * q, .9 * q, wr.y - 1.16 * q, wr.y - .7 * q, wr.x), (wr.z - .65 * q, .9 * q, wr.y - 1.16 * q, wr.y - .7 * q, wr.x)], "heat", bevel=.02)
    if k != 2:
        for s in (-1, 1):   # leg weak points
            x = {0: 1.95, 1: 1.9}[k]
            weak_pipe(b, [(s * 1.4, .9, 4.6), (s * (x + .5), 1.2, 3.6), (s * (x + .5), .9, 2.3), (s * x, .55, 1.5)], .17)


# ------------------------------------------------------------------ steam war-walker, 2.8 m
def grunt(b, k):
    if k == 0:       # boiler strider: bird legs, barrel body, cannon arm
        for s in (-1, 1):
            H, K, A, F = V((s * .42, .10, 1.55)), V((s * .55, -.38, 1.10)), V((s * .55, .30, .55)), V((s * .55, -.05, .12))
            joint(b, H, .17)
            limb(b, H, K, .15, .12)
            joint(b, K, .12)
            limb(b, K, A, .12, .11, "dark")
            joint(b, A, .10)
            limb(b, A, F, .10, .10)
            foot(b, F.x, F.y, 0, .34, .62, .16)
        with b.at(T(0, .05, 2.02) @ R("X", 90)):
            b.lathe([(.30, -.62), (.52, -.52), (.56, -.2), (.56, .35), (.44, .56), (.30, .62)], segs=16, mat="iron", bevel=.02, mats=["brass", "iron", "iron", "brass", "iron"])
            b.lathe([(.30, .62), (.24, .60), (0, .58)], segs=16, mat="heat", caps=(False, False))
            for i in range(4):
                with b.at(T(-.18 + .12 * i, 0, .63)):
                    b.box((.03, .5, .03), mat="dark", bevel=0)
        eyes(b, -.50, 2.36, .16, .12, .04)
        for s in (-1, 1):
            b.cyl((s * .25, .45, 2.3), (s * .30, .62, 2.85), .09, .08, mat="copper")
        joint(b, (.66, -.05, 2.05), .16)
        b.cyl((.78, .25, 2.0), (.78, -1.05, 1.95), .15, .12, mat="gun", bevel=.01)
        b.cyl((.78, -1.05, 1.95), (.78, -1.2, 1.945), .16, mat="brass")
        joint(b, (-.66, -.05, 2.05), .16)
        limb(b, (-.72, -.05, 2.05), (-.84, -.35, 1.45), .13, .15)
        with b.at(T(-.84, -.35, 1.42)):
            b.box((.30, .22, .16), mat="gun", bevel=.02)
        for i in (-1, 0, 1):
            q = ((-.035, 0), (0, -.035), (.035, 0), (0, .035))
            b.loft([[V((-.84 + i * .10 + x * w, y0 + y * w, z)) for x, y in q]
                    for z, y0, w in ((1.38, -.36, 1), (1.16, -.44, .9), (.94, -.60, .1))], mat="steel", smooth=20)
    elif k == 1:     # coal breaker: gorilla, big arms, boiler on the back
        human_legs(b, (.30, .15, 1.15), (.44, -.05, .68), (.46, .15, .22), .15, fl=.9)
        block(b, [(1.05, .32, -.15, .40), (1.45, .55, -.50, .45), (1.95, .78, -.72, .40), (2.25, .58, -.55, .35)])
        block(b, [(1.72, .20, -1.02, -.6), (1.95, .25, -1.08, -.6), (2.12, .18, -.95, -.6)])
        eyes(b, -1.09, 1.96, .11, .12, .04)
        tank(b, (-.28, .50, 1.45), .20, .95)
        tank(b, (.28, .50, 1.45), .20, .95)
        with b.at(T(0, -.70, 1.55) @ R("X", 80)):
            b.lathe([(.20, 0), (.22, .05), (.17, .07)], segs=12, mat="brass")
            b.lathe([(.17, .04), (0, .05)], segs=12, mat="heat", caps=(False, False))
        for s in (-1, 1):
            sh = V((s * .86, -.25, 1.98))
            el, wr = sh + V((s * .22, .0, -.72)), sh + V((s * .16, -.38, -1.35))
            joint(b, sh, .24, w=.44)
            limb(b, sh, el, .20, .17, "dark", band=None)
            joint(b, el, .16)
            limb(b, el, wr, .22, .30)
            block(b, [(wr.z - .42, .24, wr.y - .26, wr.y + .22, wr.x), (wr.z - .2, .30, wr.y - .32, wr.y + .26, wr.x), (wr.z, .24, wr.y - .26, wr.y + .22, wr.x)], "gun", bevel=.03)
    else:            # lancer: slender digitigrade knight with pile bunker and round shield
        for s in (-1, 1):
            H, K, A, F = V((s * .26, .05, 1.50)), V((s * .36, -.30, 1.02)), V((s * .38, .22, .50)), V((s * .38, -.02, .10))
            joint(b, H, .13)
            limb(b, H, K, .13, .10)
            joint(b, K, .10)
            limb(b, K, A, .10, .09)
            limb(b, A, F, .08, .09, "dark", band=None)
            foot(b, F.x, F.y, 0, .26, .55, .13)
        block(b, [(1.42, .22, -.18, .20), (1.62, .27, -.22, .22), (1.72, .20, -.18, .18)], "dark")
        block(b, [(1.70, .24, -.22, .24), (2.00, .44, -.42, .34), (2.28, .46, -.36, .36), (2.42, .24, -.2, .24)])
        with b.at(T(0, -.43, 2.08) @ R("X", 90)):
            b.gem(.13, .20, .05, mat="crystal_amber", frame="brass", fw=.03, fd=.03)
        block(b, [(2.42, .11, -.26, .12), (2.58, .14, -.38, .14), (2.74, .09, -.16, .12), (2.84, .02, -.02, .04)])
        eyes(b, -.36, 2.60, .06, .08, .025)
        b.cyl((.0, .36, 1.9), (0, .55, 2.6), .12, .10, mat="copper")
        for s in (-1, 1):
            sh = V((s * .56, 0, 2.22))
            joint(b, sh, .14)
            el, wr = sh + V((s * .12, .05, -.46)), sh + V((s * .14, -.34, -.72))
            limb(b, sh, el, .11, .10)
            limb(b, el, wr, .11, .13)
            if s < 0:
                b.cyl(wr + V((0, .5, .12)), wr + V((0, -.55, -.08)), .11, mat="gun")
                b.cyl(wr + V((0, -.55, -.08)), wr + V((0, -1.5, -.28)), .05, .004, mat="steel")
            else:
                with b.at(T(*(wr + V((.14, -.10, 0)))) @ R("Z", 50) @ R("X", 90)):
                    b.lathe([(.46, 0), (.50, .03), (.46, .07), (.16, .14), (.10, .22), (0, .24)], segs=18, mat="iron", mats=["brass", "brass", "iron", "brass", "brass"])


# ------------------------------------------------------------------ flying drone, 2 m
def drone(b, k):
    with b.at(T(0, 0, 1.6)):
        if k == 0:       # lantern rotor
            b.lathe([(.08, -.52), (.26, -.44), (.34, -.2), (.34, .2), (.24, .38), (.10, .5)], segs=12, mat="iron", mats=["brass", "iron", "iron", "iron", "brass"], bevel=.01)
            with b.at(T(0, -.30, -.02) @ R("X", 90)):
                b.lathe([(.20, 0), (.23, .06), (.18, .12)], segs=14, mat="brass")
                b.lathe([(.18, .08), (0, .13)], segs=14, mat="glow_red", caps=(False, False))
            for s in (-1, 1):
                b.cyl((s * .30, 0, .1), (s * .72, 0, .26), .05, mat="gun")
                with b.at(T(s * .95, 0, .30)):
                    b.lathe([(.44, -.07), (.47, 0), (.44, .07), (.40, 0), (.44, -.07)], segs=24, mat="brass", caps=(False, False))
                    b.lathe([(.07, -.1), (.07, .1)], segs=8, mat="dark")
                    for i in range(4):
                        with b.at(R("Z", 90 * i + 20), T(.22, 0, 0), R("X", 24)):
                            b.box((.36, .09, .012), mat="steel", bevel=0)
            for s in (-1, 1):
                b.cyl((s * .16, -.10, -.50), (s * .16, -.62, -.56), .045, mat="gun")
        elif k == 1:     # manta glider
            for s in (-1, 1):
                P = net([[(s * .10, -.62, .05), (s * .55, -.30, .12), (s * 1.05, .30, .02)],
                         [(s * .14, .0, .16), (s * .55, .15, .14), (s * 1.02, .48, .03)],
                         [(s * .10, .60, .05), (s * .45, .46, .08), (s * .95, .60, .03)]])
                b.plate(P, us=5, vs=5, t=.04, trim=.04, mat="iron", tmat="brass", flip=s > 0, bevel=.006)
                nozzle(b, aim((s * .34, .42, .0), (s * .36, 1.0, -.02)), .11, .24)
            block(b, [(-.16, .10, -.42, .40), (.02, .22, -.66, .62), (.20, .12, -.34, .42)], "iron", bevel=.015)
            with b.at(T(0, -.64, .02) @ R("X", 90)):
                b.gem(.16, .11, .05, mat="glow_red", frame="brass", fw=.03, fd=.03)
            pts = bezier([(0, .55, .02), (0, .95, .10), (0, 1.35, .0)], 5)
            b.tube(pts, [lerp(.06, .012, i / (len(pts) - 1)) for i in range(len(pts))], segs=6, mat="dark")
        else:            # wasp: ball body, four dragonfly blades, stinger gun
            b.lathe([(0, -.36), (.24, -.27), (.36, 0), (.24, .27), (0, .36)], segs=16, mat="iron")
            b.lathe([(.365, -.05), (.39, 0), (.365, .05)], segs=20, mat="brass", caps=(False, False))
            for s in (-1, 1):
                with b.at(T(s * .15, -.30, .08) @ R("X", 90)):
                    b.lathe([(.09, 0), (.10, .04), (.07, .06)], segs=10, mat="brass")
                    b.lathe([(.07, .03), (0, .07)], segs=10, mat="glow_red", caps=(False, False))
                for i, a in enumerate((18, -22)):
                    with b.at(T(s * .25, .05 + .12 * i, .24) @ R("Z", s * a) @ R("Y", -s * 14)):
                        P = net([[(s * 0, -.03, 0), (s * .5, -.13, 0), (s * 1.0, -.02, 0)], [(s * 0, .04, 0), (s * .5, .12, 0), (s * .98, .05, 0)]])
                        b.plate(P, us=6, vs=3, t=.012, trim=.02, mat="steel", tmat="brass", flip=s > 0, bevel=0)
            b.loft([[V((w * math.cos(t), y + 0, z + w * math.sin(t))) for t in [i * math.pi / 4 for i in range(8)][::-1]] for y, z, w in ((.28, -.05, .20), (.62, -.22, .17), (.85, -.48, .10))], mat="iron", smooth=20)
            b.cyl((0, .85, -.48), (0, .62, -.92), .05, .008, mat="steel")
            b.cyl((0, -.1, -.34), (0, -.75, -.42), .05, mat="gun")


# ------------------------------------------------------------------ creature A, 1.2 m at the shoulder
def beast(b, k):
    def body(rings, mat="fur", seg=10, smooth=50):
        out = []
        for (x, y, z), w, h in rings:
            out.append([V((x + w * math.cos(t), y, z + h * math.sin(t))) for t in [2 * math.pi * i / seg for i in range(seg)][::-1]])
        b.loft(out, mat=mat, smooth=smooth)
    W_ = (1.0, .82, 1.25)[k]
    H = (1.0, 1.05, .92)[k]
    spine = {0: [(1.05, .86, .10, .12), (.80, .92, .20, .24), (.35, .96, .22, .26), (-.20, 1.0, .27, .33), (-.62, 1.06, .26, .34), (-.86, 1.18, .18, .24), (-1.02, 1.30, .15, .19)],
             1: [(1.02, .95, .09, .11), (.78, .98, .17, .22), (.35, .96, .17, .20), (-.20, 1.0, .21, .29), (-.62, 1.06, .20, .29), (-.88, 1.22, .13, .19), (-1.04, 1.40, .11, .14)],
             2: [(1.0, .80, .16, .18), (.72, .88, .28, .30), (.25, .98, .33, .36), (-.25, 1.12, .38, .44), (-.66, 1.10, .34, .40), (-.95, .98, .25, .30), (-1.12, .90, .20, .24)]}[k]
    body([((0, y, z * H), w, h) for y, z, w, h in spine])
    hy, hz = spine[-1][0], spine[-1][1] * H
    if k == 2:
        body([((0, hy + .05, hz), .21, .24), ((0, hy - .18, hz - .03), .20, .21), ((0, hy - .42, hz - .12), .12, .13), ((0, hy - .58, hz - .16), .10, .10)])
    else:
        body([((0, hy + .04, hz), .13, .17), ((0, hy - .12, hz + .06), .15, .16), ((0, hy - .28, hz + .02), .11, .11), ((0, hy - .48, hz - .03), .065, .07)])
    hx = (.085, .08, .12)[k]
    eyes(b, hy - (.27, .27, .36)[k], hz + (.09, .09, .02)[k], hx, .05, .022, ("crystal", "glow_gold", "glow_red")[k])
    for s in (-1, 1):
        for front in (1, 0):
            y0 = -.60 if front else .78
            z0 = (.86 if front else .84) * H
            x = s * .20 * W_
            if front:
                pts = [(x, y0, z0), (x * 1.05, y0 + .10, .50), (x * 1.05, y0 + .02, .26), (x * 1.05, y0 - .02, .06)]
                rr = [.15, .085, .055, .055]
            else:
                pts = [(x, y0, z0), (x * 1.1, y0 - .10, .56), (x * 1.1, y0 + .18, .32), (x * 1.1, y0 + .10, .06)]
                rr = [.18, .10, .055, .055]
            line = bezier(pts, 5)
            n = len(line) - 1
            b.tube(line, [(lambda q: lerp(rr[min(int(q), 2)], rr[min(int(q), 2) + 1], q - min(int(q), 2)))(3 * i / n) * W_ ** .6 for i in range(n + 1)], segs=8, mat="fur")
            e = V(pts[-1])
            with b.at(T(e.x, e.y - .07, 0)):
                b.box((.15 * W_, .24, .09), mat="fur", bevel=.03, taper=(.7, .6), center=False)
                for i in (-1, 0, 1):
                    b.cyl((i * .045 * W_, -.10, .04), (i * .05 * W_, -.19, .01), .018, .002, segs=5, mat="bone")
    if k == 0:       # stone wolf: slate plates on neck and back, crystal spines
        for i in range(9):
            y = lerp(-.95, .75, i / 8)
            z = float(__import__("numpy").interp(y, [r[0] for r in spine][::-1], [(r[1] * H + r[3]) for r in spine][::-1]))
            L = .30 * math.sin(math.pi * min(1, .25 + i / 9)) + .05
            with b.at(T(0, y, z - .03) @ R("X", -38)):
                b.lathe([(.055, 0), (.045, L * .5), (0, L)], segs=5, mat="crystal" if i % 2 == 0 else "gun", smooth=5)
            for s in (-1, 1):
                with b.at(T(s * .14, y + .05, z - .07) @ R("Y", s * 42) @ R("X", -30)):
                    b.box((.17, .22, .05), mat="gun", bevel=.015, taper=(.6, .5))
        pts = [(0, 1.02, .88), (0, 1.35, .82), (0, 1.65, .62), (0, 1.85, .62)]
        b.tube(bezier(pts, 4), [.09, .11, .12, .13, .13, .12, .11, .09, .07, .05, .03, .02, .01], segs=8, mat="fur")
    elif k == 1:     # antlered lynx: bronze antlers, long ears, short tail
        for s in (-1, 1):
            m = bezier([(s * .07, hy - .05, hz + .20), (s * .24, hy + .08, hz + .42), (s * .34, hy + .02, hz + .72), (s * .28, hy - .14, hz + .95)], 5)
            b.tube(m, [lerp(.032, .006, i / (len(m) - 1)) for i in range(len(m))], segs=6, mat="brass")
            for i in (5, 9, 12):
                b.tube([m[i], m[i] + V((s * .08, -.14, .12)), m[i] + V((s * .09, -.20, .24))], [.018, .012, .003], segs=5, mat="brass")
            P = net([[(s * .07, hy + .02, hz + .14), (s * .14, hy + .06, hz + .14)], [(s * .13, hy + .06, hz + .42), (s * .14, hy + .07, hz + .42)]])
            b.plate(P, us=3, vs=4, t=.02, mat="fur", bevel=0)
        b.tube(bezier([(0, 1.0, .98), (0, 1.16, 1.02), (0, 1.26, .96)], 4), [.07, .08, .08, .08, .08, .07, .06, .05, .03], segs=8, mat="fur")
        for i in range(7):
            y = lerp(-.8, .7, i / 6)
            z = float(__import__("numpy").interp(y, [r[0] for r in spine][::-1], [(r[1] * H + r[3]) for r in spine][::-1]))
            with b.at(T(0, y, z - .02) @ R("X", -60)):
                b.loft([[V((w, 0, zz)), V((0, .02, zz)), V((-w, 0, zz)), V((0, -.02, zz))] for w, zz in ((.04, 0), (.07, .10), (.002, .26))], mat="brass", smooth=10)
    else:            # iron boar: remains of war gear grown into it, tusks, furnace vents
        for s in (-1, 1):
            m = bezier([(s * .12, hy - .46, hz - .16), (s * .26, hy - .60, hz - .12), (s * .27, hy - .68, hz + .08), (s * .18, hy - .66, hz + .24)], 5)
            b.tube(m, [lerp(.045, .004, i / (len(m) - 1)) for i in range(len(m))], segs=7, mat="bone")
            P = net([[(s * .02, -.95, 1.42), (s * .30, -.90, 1.28), (s * .42, -.75, 1.02)], [(s * .02, -.40, 1.60), (s * .36, -.38, 1.42), (s * .46, -.35, 1.05)], [(s * .02, .10, 1.44), (s * .32, .08, 1.28), (s * .40, .05, 1.0)]])
            b.plate(P, us=5, vs=5, t=.04, trim=.04, mat="iron", tmat="brass", flip=s > 0, bevel=.01, rivets=[(.3, .1), (.8, .1), (.3, .9), (.8, .9)], rivet_r=.02)
        for i in range(8):
            with b.at(T(0, lerp(-.75, .7, i / 7), 1.50 - .05 * abs(i - 2)) @ R("X", -35)):
                b.lathe([(.05, 0), (.03, .14), (0, .30)], segs=5, mat="dark", smooth=5)
        b.tube(bezier([(0, .98, .84), (0, 1.12, .78), (.03, 1.18, .60)], 4), [.04, .035, .03, .03, .025, .025, .02, .02, .03], segs=6, mat="fur")


GROUPS = {"paladin": (paladin, 6.0, 4.6), "colossus": (colossus, 12.0, 10.5), "grunt": (grunt, 2.8, 2.9), "drone": (drone, 2.6, 2.9), "beast": (beast, 1.9, 2.4)}

args = sys.argv[sys.argv.index("--") + 1:]
out, only = args[0], args[1:]
os.makedirs(out, exist_ok=True)
for g, (fn, h, gap) in GROUPS.items():
    if only and g not in only:
        continue
    RV.reset()
    RV.use_gpu()
    RV.studio(h)
    from aegis import mats as M
    M.SCALE = max(.5, h / 5)
    for i in range(3):
        b = Build(f"{g}_{'ABC'[i]}")
        yaw = -28 if g != "beast" else -52
        with b.at(T((i - 1) * gap, 0, 0), R("Z", yaw)):
            fn(b, i)
        b.to_object()
        if g != "drone":
            pass
        print("BLOCKOUT", b.name, b.tris())
    RV.person(-1.5 * gap - .2, -.2)
    RV.shoot(f"{out}/{g}.png", (-.1 * gap, 0, h * .5), yaw=0, pitch=5, height=max(h * 1.06, 3.5 * gap * 900 / 1800), res=(1800, 900), samples=48, lens=85)


# ================================================================== Æther core, about 8 m
from mathutils import Matrix  # noqa: E402  (used by the claw hinges)
import numpy as np  # noqa: E402  (spine tables of the creatures)
# The crystal follows Kite's pendant: a double-terminated hexagonal crystal in rolled brass collars,
# blue-turquoise, with glowing pre-cut seams for the 20 to 30 fragments of the finale.
def collar(b, z, r, h=.24, g=.14, mat="brass"):
    """Rolled metal collar seated on the hexagonal crystal shaft."""
    b.lathe([(r + .025, z - h), (r + g, z - h * .62), (r + g, z + h * .62), (r + .025, z + h)], segs=6,
            mat=mat, bevel=.012, caps=(False, False))


def crystal(b, z0, z1, r, sh=.27, hot=False):
    """Double-terminated hexagonal crystal; glowing seams along six edges and three cut rings."""
    H = z1 - z0
    prof = [(0, 0), (r * .58, H * sh * .42), (r, H * sh), (r, H * (1 - sh)), (r * .58, H * (1 - sh * .42)), (0, H)]
    with b.at(T(0, 0, z0)):
        b.lathe(prof, segs=6, mat="crystal", angle=20)
        for f in ((.36, .50, .64) if hot else (.50,)):
            b.lathe([(r + .018, H * f - .03), (r + .018, H * f + .03)], segs=6, mat="glow", caps=(False, False))
        for i in range(6):
            a = math.pi / 3 * i
            c, s = math.cos(a), math.sin(a)
            b.tube([V(((r + .012) * c, (r + .012) * s, H * sh + .04)), V(((r + .012) * c, (r + .012) * s, H * (1 - sh) - .04))],
                   .042 if hot else .026, segs=4, mat="glow")


def hoop(b, R, w, t, mat="brass", segs=32, glow=False):
    """Ring in the local XY plane, rectangular section w radial x t axial."""
    prof = [(R - w, -t), (R + w, -t), (R + w, t), (R - w, t), (R - w, -t)]
    b.lathe(prof, segs=segs, mat="glow" if glow else mat, caps=(False, False), angle=30)


def core_a(b, hot=False):
    """A: armillary cradle. Vertical meridian ring on a lathe pedestal, gimbaled rings, crystal on the axis."""
    zc, R1, R2, R3 = 4.72, 2.72, 2.14, 1.58
    z0, z1, r = 2.24, 7.24, .95
    H = z1 - z0
    b.lathe([(1.96, 0), (1.96, .16), (1.64, .22), (1.56, .42), (1.16, .54), (1.08, .84), (1.12, .90), (.86, 1.04),
             (.66, 1.24), (.58, 1.46), (.44, 1.54)], segs=20, mat="iron", bevel=.015,
            mats=["dark", "brass", "iron", "iron", "brass", "iron", "brass", "iron", "dark", "brass"])
    b.lathe([(1.10, .58), (1.10, .64)], segs=24, mat="glow", caps=(False, False))
    for i in range(8):
        with b.at(R("Z", 22.5 + 45 * i), T(1.72, 0, .10)):
            b.box((.36, .28, .52), mat="brass", bevel=.03, center=False, taper=(.62, .66), shear=(-.13, 0))
    b.cyl((0, 0, 1.50), (0, 0, 2.08), .36, .24, segs=12, mat="dark")
    b.cyl((0, 0, 2.02), (0, 0, 2.44), .22, .60, segs=6, mat="brass")
    crystal(b, z0, z1, r, sh=.27, hot=hot)
    collar(b, z0 + H * .27, r, .30, .17)
    collar(b, z0 + H * .50, r, .20, .10)
    collar(b, z0 + H * .73, r, .30, .17)
    b.lathe([(.30, z1 - .58), (.36, z1 - .38), (.52, z1 - .16), (.44, z1 + .06), (.28, z1 + .24), (.22, z1 + .40)], segs=6,
            mat="brass", bevel=.012)
    b.lathe([(.22, z1 + .34), (.30, z1 + .52), (.18, z1 + .62), (.07, z1 + .80), (0, z1 + .86)], segs=8, mat="brass", bevel=.01)

    def ring(rad_, w, t, M, hub=True):
        with b.at(T(0, 0, zc) @ M):
            hoop(b, rad_, w, t)
            if hot:
                hoop(b, rad_ - w - .03, .04, t * .8, glow=True)
            for i in range(4):
                with b.at(R("Z", 45 + 90 * i), T(rad_, 0, 0)):
                    b.box((w * .9, t * 2.2, t * 2.4), mat="dark", bevel=.02)
            if hub:
                for s in (-1, 1):
                    b.cyl((s * (rad_ - w - .12), 0, 0), (s * (rad_ + w + .10), 0, 0), t * 1.5, segs=12, mat="dark")
                    b.cyl((s * (rad_ + w * .3), 0, 0), (s * (rad_ + w + .16), 0, 0), t * 1.8, segs=12, mat="brass")
    if hot:
        ring(R1, .24, .20, R("X", 90 - 46), hub=False)
        ring(R2, .19, .16, T(0, -.75, .15) @ R("X", 90 + 78) @ R("Z", 62), hub=True)
        ring(R3, .15, .13, T(0, .65, -.15) @ R("Z", 8) @ R("X", 90 - 70) @ R("Z", 30), hub=True)
        for rr in (1.26, 1.86):
            b.lathe([(rr, zc - .05), (rr, zc + .05)], segs=24, mat="glow", caps=(False, False))
    else:
        ring(R1, .24, .20, R("X", 90), hub=False)
        ring(R2, .19, .16, R("X", 90 + 52) @ R("Z", 20), hub=True)
        ring(R3, .15, .13, R("Z", 40) @ R("X", 90 - 26) @ R("Z", 30), hub=True)


def core_b(b, hot=False):
    """B: furnace reliquary. Squat vented drum with six claw prongs that hinge open like a bud."""
    z0, z1, r = 2.36, 7.26, 1.0
    H = z1 - z0
    b.lathe([(2.42, 0), (2.42, .22), (2.24, .30), (2.12, .86), (1.82, 1.20), (1.60, 1.42), (1.68, 1.66), (1.50, 1.74),
             (1.46, 1.92), (1.30, 1.92)], segs=20, mat="iron", bevel=.02,
            mats=["dark", "brass", "iron", "iron", "iron", "brass", "brass", "dark", "brass"])
    for z in (.48, .78):
        b.lathe([(2.13, z), (2.13, z + .05)], segs=24, mat="glow", caps=(False, False))
    for i in range(8):
        with b.at(R("Z", 22.5 + 45 * i), T(2.14, 0, .32)):
            b.box((.22, .19, .76), mat="dark", bevel=.03, center=False, taper=(.78, .8))
    b.cyl((0, 0, 1.86), (0, 0, 2.48), .30, .66, segs=6, mat="brass")
    crystal(b, z0, z1, r, sh=.28, hot=hot)
    collar(b, z0 + H * .28, r, .30, .17)
    collar(b, z0 + H * .50, r, .20, .10)
    collar(b, z0 + H * .72, r, .30, .17)
    b.lathe([(.26, z1 - .10), (.34, z1 + .10), (.22, z1 + .26), (0, z1 + .34)], segs=6, mat="brass", bevel=.012)
    ang = 17 if hot else 0
    for i in range(6):
        a = math.pi / 3 * i + math.pi / 6
        rad, tan = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        root = rad * 1.62 + V((0, 0, 1.86))
        b.cyl(root - tan * .48, root + tan * .48, .36, segs=10, mat="dark", bevel=0)
        b.cyl(root + tan * .34, root + tan * .54, .43, segs=10, mat="brass", bevel=0)
        b.cyl(root - tan * .54, root - tan * .34, .43, segs=10, mat="brass", bevel=0)
        with b.at(Matrix.Translation(root) @ Matrix.Rotation(math.radians(ang), 4, tan) @ Matrix.Translation(-root)):
            ctrl = [(1.62, 1.80), (2.18, 2.32), (2.46, 3.22), (2.38, 4.38), (2.00, 5.48), (1.40, 6.58), (.72, 7.58)]
            pts = bezier([rad * q + V((0, 0, z)) for q, z in ctrl], 2)
            n = len(pts)
            rings, hw, ht = [], [], []
            for i2, p in enumerate(pts):
                t = i2 / (n - 1)
                w_, t_ = lerp(.44, .05, t ** 1.2), lerp(.38, .045, t ** 1.1)
                hw.append(w_)
                ht.append(t_)
                rings.append([p + rad * (t_ * math.cos(q)) + tan * (w_ * math.sin(q)) for q in [2 * math.pi * k / 8 for k in range(8)]])
            b.loft(rings, mat="brass")
            for f, mat in ((.26, "dark"), (.55, "dark"), (.80, "copper")):
                i2 = int(f * (n - 1))
                sl = []
                for j in (i2, i2 + 1):
                    p = pts[j]
                    sl.append([p + rad * ((ht[j] + .05) * math.cos(q)) + tan * ((hw[j] + .05) * math.sin(q))
                               for q in [2 * math.pi * k / 8 for k in range(8)]])
                b.loft(sl, mat=mat, caps=(False, False))
    if hot:
        b.lathe([(1.36, 2.20), (1.36, 2.30)], segs=24, mat="glow", caps=(False, False))


def core_c(b, hot=False):
    """C: suspended heart. Two brass pylons on a floor rail, crystal hanging on four chains, copper pipes into the caps."""
    rise = .30 if hot else 0.0
    z0, z1, r = 1.95 + rise, 6.35 + rise, .92
    H = z1 - z0
    PY = .40
    b.box((6.5, 2.2, .18), mat="iron", bevel=.03, center=False)
    with b.at(T(0, 0, .18)):
        b.box((6.0, 1.7, .12), mat="brass", bevel=.03, center=False)
    with b.at(T(0, 0, .30)):
        b.box((5.5, 1.3, .10), mat="dark", bevel=.03, center=False)
    for s in (-1, 1):
        x = s * 2.80
        with b.at(T(x, 0, PY)):
            b.lathe([(1.10, 0), (1.10, .28), (.94, .36), (.78, .64), (.66, .74)], segs=14, mat="iron", bevel=.015,
                    mats=["brass", "iron", "brass", "dark"])
            b.lathe([(.56, .72), (.50, 1.0), (.46, 2.4), (.40, 4.4), (.36, 5.30), (.52, 5.36)], segs=8, mat="brass", bevel=.0,
                    mats=["dark", "brass", "brass", "brass", "dark"])
            for z in (1.6, 2.55, 3.5):
                rr = {1.6: .49, 2.55: .46, 3.5: .43}[z]
                b.lathe([(rr + .06, z - .17), (rr + .06, z + .17)], segs=8, mat="copper", caps=(False, False), bevel=.01)
            b.lathe([(.52, 5.36), (.64, 5.42), (.64, 5.50), (.44, 5.58), (.60, 5.68), (.60, 5.76), (.42, 5.84),
                     (.56, 5.94), (.56, 6.02), (.36, 6.08), (.34, 6.22)], segs=10, mat="iron", bevel=.0,
                    mats=["dark", "brass", "iron", "brass", "iron", "iron", "brass", "iron", "brass", "dark"])
            if hot:
                b.lathe([(.16, 6.22), (.32, 6.40), (.34, 6.54), (.32, 6.68), (.16, 6.86), (0, 6.92)], segs=12, mat="glow")
            else:
                b.lathe([(.16, 6.22), (.30, 6.38), (.30, 6.62), (.16, 6.80), (0, 6.86)], segs=12, mat="copper")
            b.lathe([(.33, 6.46), (.36, 6.50), (.33, 6.54)], segs=12, mat="brass", caps=(False, False))
    with b.at(T(0, 0, rise)):
        crystal(b, z0, z1, r, sh=.30, hot=hot)
        collar(b, z0 + H * .30, r, .30, .17)
        collar(b, z0 + H * .50, r, .20, .10)
        collar(b, z0 + H * .70, r, .30, .17)
        b.lathe([(.26, z1 - .08), (.32, z1 + .12), (.18, z1 + .28), (0, z1 + .34)], segs=6, mat="brass", bevel=.012)
        b.lathe([(.30, z0 + .06), (.20, z0 - .12), (0, z0 - .2)], segs=6, mat="brass", bevel=.012)
        b.lathe([(.44, z0 + .38), (.52, z0 + .48), (.44, z0 + .58)], segs=6, mat="dark", bevel=.01)
    if hot:
        b.lathe([(1.30, z0 + H * .5 - .05), (1.30, z0 + H * .5 + .05)], segs=24, mat="glow", caps=(False, False))
    # four chains from the top collar to the pylon tops
    sag = .10 if hot else .42
    for s in (-1, 1):
        for sy in (-1, 1):
            a = V((s * .30, sy * .30, z1 + .16))
            e = V((s * 2.48, 0, 6.08 + PY))
            mid = a.lerp(e, .5)
            pts = bezier([a, a.lerp(e, .28) - V((0, 0, sag)), mid - V((0, 0, sag * 1.15)), e.lerp(a, .28) - V((0, 0, sag * .8)), e], 2)
            b.tube(pts, .07, segs=6, mat="gun")
            for k in (2, 4, 6):
                d = (pts[k + 1] - pts[k - 1]).normalized()
                p = pts[k]
                b.cyl(p - d * .04, p + d * .04, .115, segs=7, mat="brass", bevel=0)
    # copper pipes from the pylons to the lower collar
    for s in (-1, 1):
        pts = bezier([V((s * 2.55, 0, 1.92 + PY)), V((s * 2.15, 0, 1.85)), V((s * 1.65, 0, 2.55)), V((s * 1.08, 0, z0 + H * .30))], 3)
        b.tube(pts, .115, segs=8, mat="copper")
        for k in (2, 5):
            d = (pts[k + 1] - pts[k - 1]).normalized()
            b.cyl(pts[k] - d * .07, pts[k] + d * .07, .17, segs=10, mat="brass")
    if hot:
        for s in (-1, 1):
            off = [V((s * 2.80, 0, 6.86 + PY)), V((s * 2.62, 0, 7.62)), V((s * 2.20, 0, 7.18)), V((s * 1.85, 0, 7.66)),
                   V((s * 1.42, 0, 7.30)), V((s * 1.02, 0, 7.62)), V((s * .62, 0, 7.20)), V((s * .42, 0, z1 + .30))]
            b.tube(bezier(off, 2), .05, segs=5, mat="glow")
            pts = bezier([V((s * 2.70, 0, 6.3 + PY)), V((s * 2.25, 0, 5.75)), V((s * 1.75, 0, 5.30)), V((s * 1.35, 0, 4.90)), V((s * 1.02, 0, 4.52 + rise))], 2)
            b.tube(pts, .045, segs=5, mat="glow")


# ------------------------------------------------------------------ scale cues and labels
def flat(name, col, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (*col, 1)
    bs.inputs["Roughness"].default_value = .85
    bs.inputs["Emission Color"].default_value = (*col, 1)
    bs.inputs["Emission Strength"].default_value = emit


def label(txt, x, y, z, size=.9, align="CENTER", mat="letter"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = txt, size, align, "BOTTOM"
    ob = bpy.data.objects.new("t", cu)
    ob.location = (x, y, z)
    ob.rotation_euler = (math.radians(90), 0, 0)
    cu.materials.append(bpy.data.materials[mat])
    bpy.context.scene.collection.objects.link(ob)
    return ob


def klinge_sil(x, y=0.0):
    """Flat 5 m Klinge silhouette (player mech) as a second scale cue."""
    flat("silhouette", (.34, .35, .38))
    b = Build("klinge_scale")
    m = "gun"
    with b.at(T(x, y, 0)):
        for s in (-1, 1):
            with b.at(T(s * .36, -.05, 0)):
                b.box((.52, .86, .20), mat=m, bevel=.03, center=False, taper=(.9, .85))
            with b.at(T(s * .36, 0, .18)):
                b.box((.42, .46, 1.02), mat=m, bevel=.03, center=False, taper=(1.1, 1.05))
            with b.at(T(s * .36, 0, 1.12)):
                b.box((.54, .58, 1.06), mat=m, bevel=.03, center=False, taper=(.86, .86))
            with b.at(T(s * .96, 0, 3.42)):
                b.box((.56, .66, .56), mat=m, bevel=.04, center=False, taper=(.8, .8))
            with b.at(T(s * 1.06, 0, 1.95)):
                b.box((.36, .42, 1.55), mat=m, bevel=.03, center=False, taper=(1.12, 1.1))
        with b.at(T(0, 0, 2.02)):
            b.box((1.06, .64, .58), mat=m, bevel=.03, center=False, taper=(1.05, 1.02))
        with b.at(T(0, 0, 2.5)):
            b.box((1.0, .62, 1.4), mat=m, bevel=.03, center=False, taper=(1.32, 1.1))
        with b.at(T(0, 0, 3.88)):
            b.box((.34, .36, .22), mat=m, bevel=.02, center=False)
        with b.at(T(0, -.02, 4.08)):
            b.box((.48, .54, .56), mat=m, bevel=.03, center=False, taper=(.82, .86))
        with b.at(T(0, .02, 4.62)):
            b.box((.12, .5, .36), mat=m, bevel=.02, center=False, taper=(.5, .3))
        with b.at(T(.2, .52, 2.2) @ R("X", -16)):
            b.box((.12, .5, 2.5), mat=m, bevel=.02, center=False)
    ob = b.to_object()
    ob.data.materials.clear()
    ob.data.materials.append(bpy.data.materials["silhouette"])


def emission(name, k):
    """Scale the emission of a review material for the concept picture."""
    m = bpy.data.materials.get(name)
    if not m:
        return
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    inp = bs.inputs["Emission Strength"]
    if inp.is_linked:
        src = inp.links[0].from_node
        if src.type == "MATH" and not src.inputs[1].is_linked:
            src.inputs[1].default_value *= k
        return
    inp.default_value *= k


def sheet_core(out, hot):
    RV.reset()
    RV.use_gpu()
    RV.studio(9.0, 1.15)
    from aegis import mats as M
    M.SCALE = 1.6
    flat("silhouette", (.34, .35, .38))
    flat("letter", (.95, .93, .88), 3.0)
    gap = 6.2
    for i, fn in enumerate((core_a, core_b, core_c)):
        b = Build(f"core_{'ABC'[i]}{'_hot' if hot else ''}")
        with b.at(T((i - 1) * gap, 0, 0), R("Z", -20)):
            fn(b, hot)
        b.to_object()
        print("BLOCKOUT", b.name, b.tris())
    emission("crystal", .95 if hot else .5)
    emission("glow", 1.3 if hot else .85)
    RV.person(-9.95, .6, 1.80)
    klinge_sil(11.15, -.5)
    for i, L in enumerate("ABC"):
        label(L, (i - 1) * gap + .5, -3.2, 8.55, 1.0)
    label("1.80 m", -9.9, -1.2, 2.12, .32, align="LEFT")
    label("Klinge 5 m", 11.15, -1.3, 5.3, .32)
    label("AETHER CORE · MOMENT BEFORE THE PULSE" if hot else "AETHER CORE · THREE STUDIES", -11.0, 0, 10.62, .40, align="LEFT")
    RV.shoot(f"{out}/{'aethercore_pulse' if hot else 'aethercore'}.png", (0.75, 0, 5.32), yaw=0, pitch=3.5,
             height=10.8, res=(1400, 700), samples=64, lens=85)


# ================================================================== creature B, about 4 m
def spine_fn(st):
    ys = [s[0] for s in st][::-1]

    def col(i):
        vs = [s[i] for s in st][::-1]
        return lambda y: float(np.interp(y, ys, vs))
    return col(1), col(2), col(3)


def hide(b, st, seg=10, mat="fur"):
    rings = []
    for y, z, w, h in st:
        rings.append([V((w * math.cos(a), y, z + h * math.sin(a))) for a in [2 * math.pi * i / seg for i in range(seg)][::-1]])
    b.loft(rings, mat=mat, smooth=60)


def taper(rr, n):
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(rr) - 1)
        k = min(int(t), len(rr) - 2)
        out.append(lerp(rr[k], rr[k + 1], t - k))
    return out


def limb_tube(b, pts, radii, segs=7, mat="fur", n=3, squash=1.0):
    path = bezier(pts, n)
    b.tube(path, taper(radii, len(path)), segs=segs, mat=mat, squash=squash)


def paw(b, x, y, w, l, h, mat="fur", claws=4, cl=.22):
    with b.at(T(x, y, 0)):
        b.box((w, l, h), mat=mat, bevel=h * .34, taper=(.86, .8), center=False)
        for i in range(claws):
            xx = lerp(-w * .34, w * .34, i / max(claws - 1, 1))
            b.cyl((xx, -l * .34, h * .62), (xx * 1.12, -l * (.52 + .1 * cl), .015), .055, .006, segs=5, mat="bone", bevel=0)
            b.box((.14, .26, .18), mat=mat, bevel=.05, center=False) if False else None


def hoof(b, x, y, w, l, h):
    with b.at(T(x, y, 0)):
        for s in (-1, 1):
            with b.at(T(s * w * .25, 0, 0)):
                b.box((w * .42, l, h), mat="dark", bevel=.025, taper=(.68, .76), center=False)


def loop(b, center, rx, rz, r, mat="brass", segs=22, seg8=7):
    pts = [V((center[0] + rx * math.cos(a), center[1], center[2] + rz * math.sin(a)))
           for a in [2 * math.pi * i / segs for i in range(segs + 1)]]
    b.tube(pts, r, segs=seg8, mat=mat)


def back_shell(b, st, y_rear, y_front, fr=(-.82, -.42, 0, .42, .82), off=.07, mat="iron", tmat="brass", t=.06,
               us=4, vs=4, rivets=((.14, .16), (.86, .16), (.14, .84), (.86, .84)), flip=False, bevel=.018):
    zc, wf, hf = spine_fn(st)
    rows = []
    for f in fr:
        rows.append([V((f * (wf(y) + off), y, zc(y) + (hf(y) + off) * math.sqrt(max(0.0, 1 - f * f)))) for y in linspace(y_rear, y_front, 4)])
    b.plate(net(rows), us=us, vs=vs, t=t, trim=t * .85, mat=mat, tmat=tmat, bevel=bevel, flip=flip, rivets=rivets,
            rivet_r=.028, rivet_segs=5, inlay=False)


def side_shell(b, st, y_rear, y_front, fs=(.22, .56, .9), sign=1, off=.07, mat="iron", tmat="brass", t=.06,
               us=4, vs=3, rivets=((.15, .2), (.85, .2), (.15, .8), (.85, .8)), flip=False, bevel=.018):
    zc, wf, hf = spine_fn(st)
    rows = []
    for f in fs:
        rows.append([V((sign * f * (wf(y) + off), y, zc(y) + (hf(y) + off) * math.sqrt(max(0.0, 1 - f * f)))) for y in linspace(y_rear, y_front, 4)])
    b.plate(net(rows), us=us, vs=vs, t=t, trim=t * .85, mat=mat, tmat=tmat, bevel=bevel, flip=flip, rivets=rivets,
            rivet_r=.028, rivet_segs=5, inlay=False)


def spikes(b, center, rx, rz, n, a0, a1, L=.4, r=.09, mat="iron"):
    for i in range(n):
        a = math.radians(lerp(a0, a1, i / max(n - 1, 1)))
        d = V((math.cos(a), 0, math.sin(a)))
        p = V((center[0] + rx * d.x, center[1], center[2] + rz * d.z))
        b.cyl(p, p + d * L, r, .012, segs=5, mat=mat, bevel=0)


# A: war bear, rear to front: (y, centre z, half width, half height)
BEAR = [(2.30, 2.42, .40, .48), (1.92, 2.52, .80, .94), (1.40, 2.56, .98, 1.10), (.65, 2.56, .94, 1.02),
        (-.10, 2.60, 1.04, 1.10), (-.78, 2.70, 1.14, 1.18), (-1.36, 2.72, 1.14, 1.18), (-1.82, 2.62, .94, 1.00)]
BEAR_N = [(-2.02, 2.62, .74, .80), (-2.28, 2.64, .64, .66)]
BEAR_H = [(-2.42, 2.66, .62, .64), (-2.66, 2.64, .56, .54), (-2.90, 2.52, .42, .40), (-3.08, 2.42, .31, .28),
          (-3.18, 2.38, .22, .18)]


def bear(b):
    """A: war bear. High shoulder hump, short broad head, plantigrade paws; a torn iron back plate grown
    into the hide, a spiked brass collar with a broken chain. Attack: rears on the hind legs and slams both paws."""
    hide(b, BEAR)
    hide(b, BEAR_N, seg=8)
    hide(b, BEAR_H, seg=8)
    for s in (-1, 1):
        limb_tube(b, [(s * .72, -1.22, 2.30), (s * .90, -.98, 1.48), (s * .92, -1.18, .56), (s * .94, -1.26, .20)], [.50, .36, .25, .27])
        paw(b, s * .94, -1.40, .66, .86, .30, cl=.3)
        limb_tube(b, [(s * .74, 1.42, 2.20), (s * .90, 1.14, 1.16), (s * .92, 1.58, .48), (s * .94, 1.38, .20)], [.52, .38, .23, .26])
        paw(b, s * .94, 1.28, .64, .82, .28, cl=.28)
        b.cyl((s * .46, -2.36, 3.16), (s * .54, -2.32, 3.62), .22, .16, segs=8, mat="fur", bevel=0)   # round ear
    eyes(b, -2.76, 2.88, .36, .10, .05, "glow_gold")
    b.lathe([(0, 0), (.13, .08), (.17, .22), (.10, .34), (0, .38)], segs=7, mat="fur") if False else None
    b.cyl((0, 2.26, 2.58), (0, 2.74, 2.38), .14, .07, segs=7, mat="fur", bevel=0)                     # stub tail
    with b.at(T(0, -3.06, 2.36)):
        b.box((.30, .22, .22), mat="dark", bevel=.06)
    # grown-in war gear: cuirass over the hump, rump plate, spiked collar, torn chain
    back_shell(b, BEAR, -1.90, -.46, fr=(-.84, -.46, 0, .46, .84), off=.08, us=5, vs=5)
    back_shell(b, BEAR, 1.86, .88, fr=(-.76, -.38, 0, .38, .76), off=.07, us=3, vs=3, rivets=((.15, .2), (.85, .2)))
    loop(b, (0, -2.0, 2.64), .86, .92, .08, mat="brass")
    spikes(b, (0, -2.0, 2.64), .86, .92, 7, 25, 155, L=.40, r=.085)
    b.cyl((0, -2.0, 1.76), (0, -2.0, 1.96), .12, .14, segs=7, mat="iron", bevel=0)
    pts = bezier([(0, -2.0, 1.80), (.06, -2.14, 1.42), (.26, -2.26, 1.02), (.44, -2.2, .64)], 3)
    b.tube(pts, .055, segs=5, mat="gun")
    for k in (1, 3, 5):
        d = (pts[k + 1] - pts[k - 1]).normalized()
        b.cyl(pts[k] - d * .035, pts[k] + d * .035, .095, segs=6, mat="brass", bevel=0)


# B: aurochs, tall hump and low horned head
AUROCHS = [(2.50, 2.38, .32, .40), (2.15, 2.50, .60, .70), (1.70, 2.56, .78, .88), (1.00, 2.54, .86, .94),
           (.30, 2.56, .96, 1.06), (-.45, 2.64, 1.06, 1.16), (-1.10, 2.72, 1.10, 1.28), (-1.55, 2.68, .98, 1.24),
           (-2.00, 2.52, .78, .86)]
AUROCHS_N = [(-2.24, 2.38, .66, .70), (-2.58, 2.20, .58, .60), (-2.82, 2.10, .50, .52)]
AUROCHS_H = [(-2.95, 2.02, .48, .52), (-3.32, 1.86, .44, .44), (-3.66, 1.68, .30, .31), (-3.92, 1.55, .23, .21)]


def aurochs(b):
    """B: ram-harnessed aurochs. Tall shoulder hump, low head, long forward-swept horns; a ram beam strapped
    over the skull with a ram head between the horns, saddle plate and girth. Attack: straight charge."""
    hide(b, AUROCHS)
    hide(b, AUROCHS_N, seg=8)
    hide(b, AUROCHS_H, seg=8)
    for s in (-1, 1):
        limb_tube(b, [(s * .70, -.98, 2.10), (s * .82, -.84, 1.32), (s * .84, -1.02, .52), (s * .86, -1.06, .28)], [.44, .30, .20, .17])
        hoof(b, s * .86, -1.08, .38, .46, .24)
        limb_tube(b, [(s * .66, 1.55, 2.15), (s * .80, 1.26, 1.20), (s * .84, 1.76, .60), (s * .84, 1.61, .28)], [.46, .33, .21, .17])
        hoof(b, s * .84, 1.58, .36, .44, .24)
        hp = bezier([(s * .42, -3.00, 2.46), (s * .84, -3.06, 2.50), (s * 1.26, -3.20, 2.78), (s * 1.48, -3.42, 3.24), (s * 1.36, -3.62, 3.80)], 2)
        b.tube(hp, taper([.22, .18, .14, .09, .03], len(hp)), segs=7, mat="bone")
    eyes(b, -3.30, 2.08, .36, .075, .045, "glow_gold")
    with b.at(T(0, -3.90, 1.53)):
        b.box((.32, .20, .24), mat="dark", bevel=.06)
    tp = bezier([(0, 2.48, 2.36), (0, 2.86, 2.00), (0, 3.0, 1.25), (0, 2.94, .70)], 3)
    b.tube(tp, taper([.13, .10, .08, .07], len(tp)), segs=6, mat="fur")
    with b.at(T(0, 2.93, .58)):
        b.lathe([(0, -.24), (.11, -.16), (.16, 0), (.11, .16), (0, .24)], segs=7, mat="fur")
    # harness: yoke band behind the shoulders, ram beam over the skull, ram head, saddle plate, girth
    zc, wf, hf = spine_fn(AUROCHS)
    loop(b, (0, -1.72, zc(-1.72) + .02), wf(-1.72) + .03, hf(-1.72) + .03, .085, mat="iron")
    for a in (40, 90, 140):
        q = math.radians(a)
        p = V(((wf(-1.72) + .03) * math.cos(q), -1.72, zc(-1.72) + (hf(-1.72) + .03) * math.sin(q)))
        d = V((math.cos(q), 0, math.sin(q)))
        b.cyl(p - d * .06, p + d * .16, .17, segs=8, mat="brass", bevel=0)
    bp = bezier([(0, -1.98, zc(-1.98) + hf(-1.98) + .10), (0, -2.55, 3.46), (0, -3.05, 3.14), (0, -3.48, 2.72), (0, -3.76, 2.44)], 2)
    b.tube(bp, taper([.14, .14, .13, .13, .12], len(bp)), segs=7, mat="gun")
    for k in (1, 4):
        d = (bp[k + 1] - bp[k - 1]).normalized()
        b.cyl(bp[k] - d * .06, bp[k] + d * .06, .21, segs=8, mat="brass", bevel=0)
    with b.at(T(0, -3.84, 2.38)):
        b.box((.40, .62, .42), mat="gun", bevel=.06, taper=(.9, .8))
        with b.at(T(0, -.04, 0)):
            b.box((.48, .11, .50), mat="brass", bevel=.03)
        for s in (-1, 1):
            with b.at(T(s * .23, .12, .08) @ R("Y", s * 38)):
                b.box((.09, .22, .32), mat="brass", bevel=.04)
    back_shell(b, AUROCHS, -1.55, -.45, fr=(-.68, -.34, 0, .34, .68), off=.09, us=4, vs=4)
    loop(b, (0, -.95, zc(-.95)), wf(-.95) + .04, hf(-.95) + .04, .065, mat="leather")


# C: sabre-toothed cat, tucked waist and deep chest
CAT = [(1.95, 2.56, .36, .44), (1.65, 2.60, .62, .72), (1.25, 2.62, .70, .80), (.65, 2.66, .58, .58),
       (-.05, 2.56, .72, .86), (-.65, 2.50, .84, 1.02), (-1.15, 2.58, .86, .98), (-1.55, 2.70, .72, .80)]
CAT_N = [(-1.85, 2.84, .58, .62), (-2.15, 2.98, .50, .52)]
CAT_H = [(-2.28, 3.04, .46, .48), (-2.62, 3.02, .42, .42), (-2.92, 2.86, .28, .28), (-3.12, 2.78, .20, .18)]
CAT_J = [(-2.28, 2.80, .32, .20), (-2.70, 2.72, .26, .14), (-3.02, 2.64, .16, .09), (-3.14, 2.61, .10, .06)]


def sabre(b):
    """C: sabre-toothed cat. Deep chest, tucked waist, short tufted tail, two long sabres; a war collar with
    a torn chain, a chamfron and one shoulder plate grown into the left shoulder. Attack: pounce from a crouch."""
    hide(b, CAT)
    hide(b, CAT_N, seg=8)
    hide(b, CAT_H, seg=8)
    hide(b, CAT_J, seg=7)
    for s in (-1, 1):
        limb_tube(b, [(s * .58, -1.05, 2.24), (s * .68, -1.20, 1.34), (s * .70, -.94, .50), (s * .72, -1.02, .22)], [.34, .24, .16, .18])
        paw(b, s * .72, -1.12, .50, .64, .26, cl=.17)
        limb_tube(b, [(s * .52, 1.26, 2.24), (s * .64, .90, 1.24), (s * .70, 1.48, .64), (s * .72, 1.28, .22)], [.37, .26, .16, .18])
        paw(b, s * .72, 1.20, .46, .60, .24, cl=.16)
        sp = bezier([(s * .13, -2.98, 2.78), (s * .16, -3.07, 2.56), (s * .14, -3.10, 2.24), (s * .08, -3.02, 2.00)], 2)
        b.tube(sp, taper([.095, .085, .06, .012], len(sp)), segs=6, mat="bone")
        b.cyl((s * .33, -2.34, 3.36), (s * .42, -2.36, 3.72), .17, .10, segs=7, mat="fur", bevel=0)   # rounded ear
    eyes(b, -2.82, 3.12, .26, .085, .05, "glow_gold")
    with b.at(T(0, -3.10, 2.76)):
        b.box((.22, .18, .16), mat="dark", bevel=.05)
    tp = bezier([(0, 1.96, 2.56), (.06, 2.30, 2.46), (.16, 2.52, 2.24), (.20, 2.60, 1.98)], 2)
    b.tube(tp, taper([.16, .14, .11, .08], len(tp)), segs=7, mat="fur")
    with b.at(T(.20, 2.60, 1.94)):
        b.lathe([(0, -.20), (.10, -.12), (.14, 0), (.10, .12), (0, .20)], segs=7, mat="fur")
    # war gear: spiked collar, torn chain, chamfron, one shoulder plate on the left
    loop(b, (0, -1.72, 2.80), .74, .80, .062, mat="brass")
    spikes(b, (0, -1.72, 2.80), .74, .80, 5, 20, 160, L=.30, r=.07)
    b.cyl((0, -1.72, 1.99), (0, -1.72, 2.14), .10, .12, segs=6, mat="iron", bevel=0)
    pts = bezier([(0, -1.74, 2.0), (-.10, -1.92, 1.70), (-.28, -2.02, 1.34), (-.38, -1.96, 1.02)], 3)
    b.tube(pts, .05, segs=5, mat="gun")
    for k in (1, 3, 5):
        d = (pts[k + 1] - pts[k - 1]).normalized()
        b.cyl(pts[k] - d * .035, pts[k] + d * .035, .085, segs=6, mat="brass", bevel=0)
    back_shell(b, CAT_H, -2.44, -2.94, fr=(-.60, -.30, 0, .30, .60), off=.06, t=.05, us=3, vs=3,
               rivets=((.15, .5), (.85, .5)), bevel=.015)
    side_shell(b, CAT, -1.50, -.78, fs=(.14, .48, .82), sign=1, off=.08, us=4, vs=3)


def sheet_beastb(out):
    RV.reset()
    RV.use_gpu()
    RV.studio(8.0, 1.3)
    from aegis import mats as M
    M.SCALE = .8
    flat("silhouette", (.34, .35, .38))
    flat("letter", (.95, .93, .88), 3.0)
    gap = 6.2
    for i, fn in enumerate((bear, aurochs, sabre)):
        b = Build(f"beastb_{'ABC'[i]}")
        with b.at(T((i - 1) * gap, 0, 0), R("Z", -58)):
            fn(b)
        b.to_object()
        print("BLOCKOUT", b.name, b.tris())
    RV.person(-9.55, -1.6, 1.80)
    klinge_sil(9.85, -1.0)
    for i, L in enumerate("ABC"):
        label(L, (i - 1) * gap + (-0.9 if i == 0 else -0.1), -3.2, 4.9, .82)
    label("1.80 m", -9.35, -1.6, 1.95, .27, align="LEFT")
    label("Klinge 5 m", 9.85, -1.0, 5.32, .27)
    label("CREATURE B (CRT-B) · THREE STUDIES", -10.35, 0, 6.45, .32, align="LEFT")
    RV.shoot(f"{out}/beast_b.png", (0.35, 0, 3.45), yaw=0, pitch=3.5, height=10.1, res=(1400, 700), samples=64, lens=85)


if not only or "aethercore" in only:
    sheet_core(out, False)
if not only or "aetherpulse" in only:
    sheet_core(out, True)
if not only or "beastb" in only:
    sheet_beastb(out)


# ------------------------------------------------------------------ alternative armour sets of the player mechs
# altkit.py (frame, plates, pose, pictures), altklinge.py, altfalke.py, altbastion.py. Groups: altklinge, altfalke,
# altbastion (colour sheet and silhouettes each) and altmixed. They also write the JPEG files for docs/concepts.
def sheets_alt(groups):
    import importlib
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import altkit as AK
    designs = {c: importlib.import_module("alt" + c).DESIGNS for c in ("klinge", "falke", "bastion")}
    for c in designs:
        if "alt" + c in groups:
            AK.sheet(c, designs[c], out)
            AK.silhouettes(c, designs[c], out)
    if "altmixed" in groups:
        AK.mixed(designs, out)


sheets_alt([g for g in ("altklinge", "altfalke", "altbastion", "altmixed") if not only or g in only])
