"""Hangar gate shared by the airship and the hangar interior.

Origin: middle of the threshold (floor level) on the outer wall plane. +X points out of the ship, Y along
the ship (-Y towards the bow), clear opening 12 m x 8 m. Put the node groups of both models on the same point.

Rotation 0 of every node = closed. Open: ramp about +Y by RAMP_OPEN degrees (Godot: rotation.z negative),
door_fore about +Z by up to +180, door_aft by up to -180 (Godot: rotation.y). The leaves swing inwards and lie
flat on the inner wall; the ramp folds up over the outside of the gate.
"""
import math

from mathutils import Vector as V

from aegis.geo import R, S, T, linspace
from kit import beam, board, border, circle, face, framed, gear, offset, panel, rect, studs

WIDTH, HEIGHT = 12.0, 8.0
WALL = .6                      # thickness of the gate wall, inwards from x = 0
SILL = 4.0                     # height of the threshold above the ground at the landed airship
RAMP_L, RAMP_W = 8.4, 13.2
RAMP_PIVOT = (.06, 0, 0)
RAMP_OPEN = 90 + math.degrees(math.asin((SILL - .12) / RAMP_L))
LEAF_X = -WALL - .25           # middle plane of the leaves
LEAF_Y = WIDTH / 2 + .15
LEAF_H, LEAF_T = HEIGHT + .12, .20


def ramp(b, lvl=0):
    """Closed = upright. The walking side looks inwards (-X)."""
    L, W, c = RAMP_L, RAMP_W, 1.15
    o = [(-W / 2, 0), (W / 2, 0), (W / 2, L - c), (W / 2 - c, L), (-W / 2 + c, L), (-W / 2, L - c)]
    inner = face((.06, 0, 0), (-1, 0, 0))          # local X = -Y, local Y = up
    outer = face((.36, 0, 0), (1, 0, 0))
    if lvl == 2:
        with b.at(inner, T(0, 0, -.3)):
            b.prism(o, .3, mat="wood", bevel=0)
        return
    with b.at(outer, T(0, 0, -.24)):
        b.prism(o, .20, mat="green", side_mat="brass", bevel=0)
        border(b, o, .34, .26, "gold", z=0)
    with b.at(inner, T(0, 0, -.06)):
        border(b, o, .42, .10, "gold", z=-.04)
        # four fields of planks between copper beams, as on the reference
        n, xs = (9, 4) if not lvl else (3, 4)
        fw = (W - .84) / xs
        for i in range(xs):
            x0 = -W / 2 + .42 + fw * (i + .5)
            for k in range(n):
                h = (L - .9) / n
                y = .44 + h * (k + .5)
                cut = max(0, y + h / 2 - (L - c - .25)) if i in (0, xs - 1) else 0
                side = -1 if i == 0 else 1
                board(b, T(x0 - side * cut / 2, y, 0), fw - .24 - cut, h - .035, .09, "wood", faces="xXyYZ")
            if i:
                board(b, T(-W / 2 + .42 + fw * i, L / 2, .03) @ R("Z", 90), L - .84, .26, .14, "copper", faces="yYZ")
        if not lvl:
            for k in range(1, 8):                   # grip battens for the mechs' feet
                y = .44 + (L - .9) / 8 * k
                board(b, T(0, y, .065), W - 2.2, .09, .05, "gun", faces="yYZ")
            studs(b, [((x, .22, .06), (0, 0, 1)) for x in linspace(-W / 2 + .5, W / 2 - .5, 13)]
                  + [((x, L - .22, .06), (0, 0, 1)) for x in linspace(-W / 2 + c + .3, W / 2 - c - .3, 9)]
                  + [((s * (W / 2 - .21), y, .06), (0, 0, 1)) for s in (-1, 1) for y in linspace(.9, L - c - .2, 7)], .065)
    if not lvl:
        with b.at(outer):
            for y in linspace(1.3, L - 1.2, 4):
                board(b, T(0, y, .02), W - .7, .30, .14, "brass", faces="yYZ")
            for x in (-4.4, -1.5, 1.5, 4.4):
                board(b, T(x, L / 2, .01) @ R("Z", 90), L - .7, .24, .10, "brass", faces="yYZ")
            studs(b, [((x, y, .09), (0, 0, 1)) for y in linspace(1.3, L - 1.2, 4) for x in linspace(-5.9, 5.9, 7)], .07)
    for y in linspace(-W / 2 + .9, W / 2 - .9, 5):  # hinge barrels
        b.cyl((.10, y - .45, -.02), (.10, y + .45, -.02), .15, segs=10 if not lvl else 6, mat="gun", bevel=0)


def leaf(b, side, lvl=0):
    """side -1: towards the bow (door_fore), +1: door_aft."""
    w, h, t = LEAF_Y - .01, LEAF_H, LEAF_T
    yc = side * (LEAF_Y - w / 2)
    if lvl == 2:
        with b.at(T(LEAF_X, yc, h / 2 + .01)):
            b.box((t, w, h), mat="green", bevel=0)
        return
    with b.at(T(LEAF_X, yc, h / 2 + .01)):
        b.box((t * .5, w, h), mat="green", bevel=0)
    for sx in (-1, 1):
        m = face((LEAF_X + sx * t * .25, yc, h / 2 + .01), (sx, 0, 0))
        k = side * sx                                # local x = +k towards the hinge
        with b.at(m):
            panel(b, rect(w, h), .004)
            border(b, rect(w, h), .26, t * .25 + .05, "brass")
            for y in (-h * .22, h * .22):
                board(b, T(0, y, .05), w - .5, .24, .11, "brass", faces="yYZ")
            if lvl:
                continue
            for y, dh in ((-h * .36, h * .28 - .50), (h * .36, h * .28 - .50)):
                for x in (-w * .25, w * .25):
                    border(b, circle(.50, 10, 0, x, y), .11, .09, "brass", seat=True)
                    b.prism(circle(.42, 10, 0, x, y), .05, mat="pane", bevel=0, back=False)
            # half of the gear emblem: both halves meet when the gate is shut
            z0, r = .03, 1.34
            for a0, a1, q, d in ((90, 270, r, .10), (90, 270, r * .60, .12)):
                arc = [math.radians(a) for a in linspace(a0, a1, 7)]
                cx = -k * w / 2
                sx2 = -k
                out = [(cx + sx2 * q * math.cos(a), q * math.sin(a)) for a in arc]
                inn = [(cx + sx2 * q * (.80 if q == r else .72) * math.cos(a), q * (.80 if q == r else .72) * math.sin(a)) for a in arc]
                for i in range(6):
                    b.prism([out[i], out[i + 1], inn[i + 1], inn[i]], z0 + d, mat="gold", bevel=0, back=False)
                if q == r:
                    for a in linspace(100, 260, 6):
                        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                        with b.at(T(cx + sx2 * q * 1.07 * ca, q * 1.07 * sa, .05), R("Z", math.degrees(math.atan2(sa, sx2 * ca)))):
                            b.box((.26, .34, .12), mat="gold", bevel=0)
                else:
                    for a in (120, 180, 240):
                        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                        beam(b, (cx + sx2 * q * ca, q * sa, .06), (cx + sx2 * r * .85 * ca, r * .85 * sa, .06), .16, .10, "gold", up=(0, 0, 1), faces="yYZ")
            studs(b, [((x, s * (h / 2 - .15), t * .25 + .05), (0, 0, 1)) for s in (-1, 1) for x in linspace(-w / 2 + .3, w / 2 - .3, 5)]
                  + [((s * (w / 2 - .15), y, t * .25 + .05), (0, 0, 1)) for s in (-1, 1) for y in linspace(-h / 2 + .9, h / 2 - .9, 4)], .055)
    for z in (.9, h * .5, h - .9):
        b.cyl((LEAF_X, side * LEAF_Y, z - .32), (LEAF_X, side * LEAF_Y, z + .32), .15, segs=10 if not lvl else 6, mat="gun", bevel=0)


def nodes(Node, at=(0, 0, 0), lvl=0, open_=False, leaf_lvl=None):
    """Node table of the moving parts; `at` is the threshold in the model."""
    def put(fn, *a):
        def run(b):
            with b.at(T(*at)):
                fn(b, *a)
        return run

    def piv(p):
        return tuple(V(at) + V(p))
    o = 1 if open_ else 0
    ll = lvl if leaf_lvl is None else leaf_lvl
    return {
        "ramp": Node(put(ramp, lvl), pivot=piv(RAMP_PIVOT), turn=(0, RAMP_OPEN * o, 0)),
        "door_fore": Node(put(leaf, -1, ll), pivot=piv((LEAF_X, -LEAF_Y, 0)), turn=(0, 0, 180 * o)),
        "door_aft": Node(put(leaf, 1, ll), pivot=piv((LEAF_X, LEAF_Y, 0)), turn=(0, 0, -180 * o)),
    }
