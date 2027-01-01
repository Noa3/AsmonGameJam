"""M3-FORTRESS decks and undersides. The rock keels are in keels.py.

Run: blender/run.sh blender/build_assets.py -- mission3/deck [asset ...]

Grid: cells of 20 m and 10 m. Origin in the middle of the cell on the walking surface (z = 0); the outer
edge of an edge or corner module is on the -Y side (rotate about Z to face another side).
Inner fields, all 20 x 20 m with a steel expansion joint around them:
  deck_20            slate in two bays with different bond, drain, repair plate, manhole
  deck_lane_20       main road along Y: 11 m of big worn slabs between pale kerb lines
  deck_rail_20       crane track along Y (gauge 5.2 m) in stone sets
  deck_hatch_20      cargo hatch 9 x 9 m with two riveted leaves
  deck_steel_20      riveted steel plating with tie-down rings (landing deck, under the towers)
  deck_trench_20     pipe trench along X under open grating, ventilator and valve stand
  deck_yard_20       pale court paving, two slab sizes, border of small sets
  deck_10            slate field
Edges:
  deck_edge_10, deck_edge_20     limestone kerb, riveted frieze with brass line, guard rail 1.6 m, lamp pier, mooring cleat
  deck_edge_open_10 / _20        edge without kerb or rail: landing of a bridge or joint between decks
  deck_lane_open_20              the main road where a bridge lands
  deck_corner_10, deck_corner_20 two outer sides (-Y, +X) with a corner pier and its warm lamp
  deck_round_edge (_open)        ring piece r = 30..65 m, 18 degrees wide, origin at the platform centre
  finale_floor                   seat of the duel court (arena.py), 60 m across, top at z = -0.035
Undersides, never turned: the joists run along X, the main girders along Y in every cell:
  under_bay_20       one per 20 m cell: stone jack arches, joists, two plate girders, pipes, hatch, lamps
  under_bay_20_b     the same bay with an inspection gangway
  under_bay_10       arches and joists of a 10 m cell
  under_edge_20      below an edge: box girder, knee brackets, pipes, chain, lamp (turned like the edge)
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from common import (TAU, X, Y, Z, R, T, SLATE, PAVE, KERB, bar, block8, box, chain, channel_drain, facing, flange, flat_frame, flat_strip, grate, hatch,
                    ibeam, kerb_arc, kerb_run, line, linspace, plate, rail, rail_arc, small_lamp, sector_stone, sheet, slabs, studs, torus, vaults, wheel, ashlar_box)

W_KERB = 1.25
RAIL_H = 1.15


# ---------------------------------------------------------------- helpers
def sides_tf(side):
    """Rotation that brings the -Y edge of a module onto `side`."""
    return {"-Y": 0, "+X": 90, "+Y": 180, "-X": -90}[side]


def frieze(m, L, half, h0=-.95, h1=-.02, edge=-1):
    """Riveted steel frieze below the slab edge, running along X on the y = edge * half side."""
    y_out = edge * half
    y_in = y_out - edge * .26
    lo, hi = sorted((y_out, y_in))
    box(m, (-half, lo, h0), (half, hi, h1), "iron", .012, axis=0)
    # brass bead under the kerb, the warm line that reads against the sky
    lo2, hi2 = sorted((y_out - edge * .05, y_out + edge * .035))
    box(m, (-half, lo2, -.26), (half, hi2, -.09), "brass", .012, axis=0)
    # rivets in two rows
    n = max(2, round(L / 1.4))
    ys = y_out + edge * .014
    for z in (h0 + .17, h1 - .26):
        studs(m, [((-half + (i + .5) * L / n, ys, z), (0, edge, 0)) for i in range(n)], .03, "steel", segs=3)


def joint(m, x0, x1, y0, y1):
    """Expansion joint around a cell: open gap and a steel angle."""
    flat_frame(m, x0, x1, y0, y1, .05, .004, "dark")
    flat_frame(m, x0 + .05, x1 - .05, y0 + .05, y1 - .05, .15, .012, "steel")


def soffit(s, L):
    """Closes the cell from below where no under_bay hangs."""
    sheet(s, facing((0, 0, -.30), (0, 0, -1)), [[(-L / 2, -L / 2), (L / 2, -L / 2), (L / 2, L / 2), (-L / 2, L / 2)]], KERB)


def manhole(m, x, y, r=.55):
    with m.at(T(x, y, 0)):
        m.lathe([(r + .12, .004), (r + .12, .02), (r, .02), (r, .008), (r * .9, .016), (0, .016)], segs=10, mats=["steel", "steel", "dark", "iron", "iron"], caps=(False, False), smooth=20)


def ringbolt(m, x, y, z=0.0, r=.20, a=0):
    with m.at(T(x, y, z) @ R("Z", a)):
        plate(m, T(0, 0, 0), .62, .62, .03, .01, "iron")
        torus(m, T(0, .16, .07) @ R("X", 12), r, .035, 8, 3, "steel")


def cleat(m, x, y, z=0.0, a=0.0):
    """Cast double bollard for mooring ropes, 1.9 m long, 0.95 m high."""
    with m.at(T(x, y, z) @ R("Z", a)):
        plate(m, T(0, 0, 0), 2.1, .85, .09, .02, "iron")
        for k in (-.62, .62):
            with m.at(T(k, 0, .08)):
                m.lathe([(.27, 0), (.21, .12), (.21, .62), (.32, .70), (.30, .84), (0, .90)], segs=8, mats=["iron", "steel", "iron", "iron", "iron"], caps=(False, False), smooth=40)


def nodes(st, me, ao=1.0, budget=0):
    return Asset(nodes={"stone": Node(st, material="env", near=("metal",)), "metal": Node(me, near=("stone",))}, ao=ao, budget=budget)


# ---------------------------------------------------------------- inner fields
H = 10.0


def deck_20():
    def stone(s):
        slabs(s, -H, 0, -H, H, 0, SLATE, 1.30, 0, 2, 4)
        slabs(s, 0, H, -H, 2.5, 0, SLATE, 1.05, 90, 2, 3)
        slabs(s, 0, H, 2.5, H, 0, SLATE, 1.55, 0, 2, 2)
        soffit(s, 20)

    def metal(m):
        joint(m, -H, H, -H, H)
        channel_drain(m, (0, -H + .2), (0, H - .2))
        flat_strip(m, (.3, 2.5), (H - .2, 2.5), .10, .010, "steel")
        plate(m, T(-5.6, 4.4, 0) @ R("Z", 2), 2.5, 3.4, .025, .008, "gun")
        studs(m, [((-5.6 + x, 4.4 + y, .025), (0, 0, 1)) for x in (-1.1, 0, 1.1) for y in (-1.5, -.5, .5, 1.5)], .05, "steel", 4)
        manhole(m, 5.2, -4.0)
    return nodes(stone, metal, budget=260)


def deck_10():
    def stone(s):
        slabs(s, -5, 5, -5, 5, 0, SLATE, 1.2, 90, 2, 2)
        soffit(s, 10)

    def metal(m):
        joint(m, -5, 5, -5, 5)
        grate(m, 1.6, -1.2, 0.0, 1.4, .8, "gun")
        manhole(m, -2.4, 1.8)
    return nodes(stone, metal, budget=200)


def deck_lane():
    w = 5.5

    def stone(s):
        worn = lambda x, y: max(0.0, 1 - (abs(x) / 5.2) ** 2)  # noqa: E731
        slabs(s, -w, w, -H, H, 0, SLATE, 1.90, 90, 6, 4, worn)
        for k in (-1, 1):
            a, c = sorted((k * (w + .55), k * H))
            slabs(s, a, c, -H, H, 0, SLATE, 1.05 if k > 0 else 1.3, 0, 1, 4)
            box(s, (min(k * w, k * (w + .55)), -H, -.2), (max(k * w, k * (w + .55)), H, .035), KERB, 0.0, axis=1, caps=False)

    def metal(m):
        joint(m, -H, H, -H, H)
        for k in (-1, 1):
            channel_drain(m, (k * (w + .84), -H + .2), (k * (w + .84), H - .2), .36)
            flat_strip(m, (k * (w - .09), -H + .2), (k * (w - .09), H - .2), .10, .016, "brass")
        manhole(m, 8.0, 3.0)
    st = lambda s: (stone(s), soffit(s, 20))  # noqa: E731
    return nodes(st, metal, budget=330)


def deck_rail():
    g = 2.6

    def stone(s):
        worn = lambda x, y: .8 if abs(x) < 2 else 0.0  # noqa: E731
        slabs(s, -g + .22, g - .22, -H, H, 0, SLATE, .80, 90, 2, 4, worn)
        for k in (-1, 1):
            a, c = sorted((k * (g + .22), k * (g + 1.9)))
            slabs(s, a, c, -H, H, 0, SLATE, .80, 90, 1, 4)
            a, c = sorted((k * (g + 1.9), k * H))
            slabs(s, a, c, -H, H, 0, SLATE, 1.25, 0 if k > 0 else 90, 1, 4)
        soffit(s, 20)

    def metal(m):
        joint(m, -H, H, -H, H)
        for k in (-1, 1):
            flat_strip(m, (k * g, -H), (k * g, H), .46, -.05, "dark")
            bar(m, (k * g, -H, .0), (k * g, H, .0), .17, .09, "steel", .01, caps=False)
            for d in (-.26, .26):
                flat_strip(m, (k * g + d, -H), (k * g + d, H), .09, .012, "gun")
            flat_strip(m, (k * (g + 1.9), -H), (k * (g + 1.9), H), .10, .010, "steel")
            for i in range(8):                               # chairs and bolts
                y = -H + 1.25 + 2.5 * i
                plate(m, T(k * (g + .52), y, 0), .5, .42, .05, .008, "iron")
        manhole(m, 0, 4.0, .5)
    return nodes(stone, metal, budget=500)


def deck_hatch():
    w = 4.5

    def stone(s):
        for a, c, e, f, u, r in ((-H, H, -H, -w - .6, 1.3, 0), (-H, H, w + .6, H, 1.3, 0), (-H, -w - .6, -w - .6, w + .6, 1.05, 90), (w + .6, H, -w - .6, w + .6, 1.05, 90)):
            slabs(s, a, c, e, f, 0, SLATE, u, r, 2, 2)
        for i in range(4):
            with s.at(R("Z", 90 * i)):
                box(s, (-w - .6, -w - .6, -.2), (w + .05, -w - .05, .05), KERB, 0.0, axis=0)
        soffit(s, 20)

    def metal(m):
        joint(m, -H, H, -H, H)
        for i in range(4):
            with m.at(R("Z", 90 * i)):
                box(m, (-w - .05, -w - .05, 0), (w - .25, -w + .25, .34), "iron", .012, axis=0)
        rng = random.Random(4)
        for k in (-1, 1):
            a, c = sorted((k * .03, k * (w - .25)))
            for j in range(3):                               # each leaf: three plates, frame bars, hinge straps
                y0 = -w + .25 + j * (2 * w - .5) / 3
                sheet(m, T(0, 0, .17), [[(a, y0), (c, y0), (c, y0 + (2 * w - .5) / 3), (a, y0 + (2 * w - .5) / 3)]], rng.choice(["gun", "iron"]))
            for y in (-w + .5, -1.45, 1.45, w - .5):
                bar(m, (a + .05, y, .21), (c - .05, y, .21), .22, .09, "iron", 0.0, caps=False)
            for x in (a + .12, c - .12):
                bar(m, (x, -w + .3, .22), (x, w - .3, .22), .22, .10, "iron", 0.0, caps=False)
            for y in (-3.0, 0.0, 3.0):
                m.cyl((k * (w - .1), y - .45, .36), (k * (w - .1), y + .45, .36), .13, segs=7, mat="brass", bevel=0)
            ringbolt(m, k * .9, 0, .20, .24, 90)
            studs(m, [((x, y, .26), (0, 0, 1)) for y in (-1.45, 1.45) for x in linspace(a + .5, c - .5, 3)], .06, "steel", 4)
        for x in (-7.2, 7.2):
            ringbolt(m, x, 7.2)
    return nodes(stone, metal, budget=800)


def deck_steel():
    def stone(s):
        soffit(s, 20)
        for k in range(4):                                    # pale kerb stones around the plating
            with s.at(R("Z", 90 * k)):
                sheet(s, T(0, 0, 0), [[(-H, -H), (H, -H), (H - .8, -H + .8), (-H + .8, -H + .8)]], KERB)

    def metal(m):
        joint(m, -H, H, -H, H)
        rng = random.Random(12)
        w = H - .8
        xs = linspace(-w, w, 5)
        for i in range(4):
            off = (i % 2) * 1.15
            ys = [-w] + [y for y in (-w + 2.3 * j + off for j in range(1, 9)) if y < w - .6] + [w]
            for y0, y1 in zip(ys, ys[1:]):
                sheet(m, T(0, 0, .0), [[(xs[i], y0), (xs[i + 1], y0), (xs[i + 1], y1), (xs[i], y1)]], rng.choice(["gun", "iron", "iron"]))
                if y1 < w:
                    flat_strip(m, (xs[i] + .1, y1), (xs[i + 1] - .1, y1), .22, .014, "steel")
        for x in xs[1:-1]:
            bar(m, (x, -w, .008), (x, w, .008), .30, .028, "iron", 0.0, caps=False)
            studs(m, [((x + d, -w + .5 + i * 1.5, .022), (0, 0, 1)) for i in range(13) for d in (-.10, .10)], .04, "steel", 3)
        for x in (-4.6, 4.6):
            for y in (-4.6, 4.6):
                ringbolt(m, x * 1.5, y * 1.5)
    return nodes(stone, metal, budget=700)


def deck_trench():
    def stone(s):
        slabs(s, -H, H, -H, -1.3, 0, SLATE, 1.25, 0, 3, 2)
        slabs(s, -H, 2, 1.3, H, 0, SLATE, 1.05, 90, 2, 2)
        slabs(s, 2, H, 1.3, H, 0, SLATE, 1.45, 0, 2, 2)
        for y in (-1.3, 1.3):                                 # kerbs of the trench
            box(s, (-H, min(y, y * .78), -.28), (H, max(y, y * .78), .04), KERB, 0.0, axis=0, caps=False)
        soffit(s, 20)

    def metal(m):
        joint(m, -H, H, -H, H)
        sheet(m, T(0, 0, -.27), [[(-H, -1.1), (H, -1.1), (H, 1.1), (-H, 1.1)]], "dark")
        for y, r, mat in ((-.62, .15, "iron"), (-.08, .12, "copper"), (.50, .17, "steel")):
            m.tube([(-H, y, -.14), (H, y, -.14)], r, segs=6, mat=mat, caps=(False, False))
            for x in (-6.5, 0.6, 7.0):
                flange(m, (x, y, -.14), (1, 0, 0), r, "iron", 6, .10, 0)
        for i in range(26):                                   # grating bars, left out where a cover plate lies
            x = -H + .4 + i * .77
            if -4.4 < x < -.6 or 5.0 < x < 7.4:
                continue
            bar(m, (x, -1.04, .0), (x, 1.04, .0), .09, .05, "gun", 0.0, caps=False)
        for x, w, mat in ((-2.5, 3.9, "iron"), (6.2, 2.4, "rust")):
            plate(m, T(x, 0, .02), w, 2.15, .03, .01, mat)
        with m.at(T(7.2, 6.6, 0)):                            # mushroom ventilator, 1.9 m
            m.lathe([(.62, 0), (.62, .14), (.44, .20), (.44, 1.20), (.95, 1.32), (.95, 1.48), (.55, 1.78), (0, 1.90)], segs=10,
                    mats=["iron", "iron", "iron", "dark", "brass", "brass", "brass"], caps=(False, False), smooth=40)
        with m.at(T(-2.5, 1.9, 0)):                           # valve stand
            m.lathe([(.24, 0), (.20, .10), (.09, .16), (.09, .92), (0, .95)], segs=6, mat="iron", caps=(False, False), smooth=40)
            wheel(m, T(0, 0, .98), .34, .03, 4, "brass")
    return nodes(stone, metal, budget=1000)


def deck_yard():
    def stone(s):
        b = .8                                                # a quiet border of small pale sets, two fields of different size
        slabs(s, -H + b, 1.9, -H + b, H - b, 0, PAVE, 1.75, 0, 2, 4)
        slabs(s, 1.9, H - b, -H + b, H - b, 0, PAVE, 1.30, 0, 2, 4)
        for a, c, e, f, r in ((-H, H, -H, -H + b, 0), (-H, H, H - b, H, 0), (-H, -H + b, -H + b, H - b, 90), (H - b, H, -H + b, H - b, 90)):
            slabs(s, a, c, e, f, 0, PAVE, b, r, 2 if r == 0 else 1, 1 if r == 0 else 2)
        soffit(s, 20)

    def metal(m):
        joint(m, -H, H, -H, H)
        for y in (-6.0, 6.0):
            grate(m, 1.9, y, 0.01, .8, .8, "gun")
    return nodes(stone, metal, budget=200)


# ---------------------------------------------------------------- edges
def deck_edge(L, edges, corner=False, seed=1, budget=0):
    w, h = W_KERB, L / 2
    x0, x1, y0, y1 = -h, h, -h, h
    if "-Y" in edges:
        y0 += w
    if "+X" in edges:
        x1 -= w

    def stone(s):
        n = 2 if L > 12 else 1
        slabs(s, x0, x1, y0 + 3.0, y1, 0, SLATE, 1.25, 0, 2, n + 1)
        slabs(s, x0, x1, y0, y0 + 3.0, 0, SLATE, 1.0, 90, 3, 1)           # border course along the kerb
        soffit(s, L)
        for side in edges:
            with s.at(R("Z", sides_tf(side))):
                kerb_run(s, -h, h, -h, w, .46, 3.4 if L > 12 else 2.6, KERB, .06, random.Random(seed + 3))
        if corner:
            px, py = h - w * .5, -h + w * .5
            ashlar_box(s, px - .78, px + .78, py - .78, py + .78, 0, 2.5, top=None)
            box(s, (px - .95, py - .95, 2.5), (px + .95, py + .95, 2.86), KERB, .03, axis=0)
            box(s, (px - .7, py - .7, 2.86), (px + .7, py + .7, 3.0), KERB, .02, axis=2)
        elif L > 12:                                                       # lamp pier on the joint
            box(s, (-h + .02, -h - .10, 0), (-h + 1.0, -h + w + .10, 1.45), KERB, .03, axis=2)
            box(s, (-h - .06, -h - .18, 1.45), (-h + 1.08, -h + w + .18, 1.66), KERB, .03, axis=0)

    def metal(m):
        joint(m, x0, x1, y0, y1)
        for side in edges:
            with m.at(R("Z", sides_tf(side))):
                frieze(m, L, h, edge=-1)
                y = -h + w * .5
                nb = max(2, round(L / 3.6))
                xs = [-h + i * L / nb for i in range(1, nb)]
                a = -h + (1.0 if L > 12 and not corner else 0)
                if corner and side == "-Y":
                    xs = [x for x in xs if x < h - 1.2]
                if corner and side == "+X":
                    xs = [x for x in xs if x > -h + 1.2]
                rail(m, (a, y, .46), (h, y, .46), RAIL_H, 3.6, (False, False), True, "iron", "steel", "iron", at=[x - a for x in xs if x > a + .5], w=.10)
                channel_drain(m, (-h + w + .3, -h + w + .32), (h - w - .3, -h + w + .32), .34)
        if corner:
            px, py = h - w * .5, -h + w * .5
            with m.at(T(px, py, 3.0)):
                m.lathe([(.34, 0), (.34, .10), (.26, .18), (.10, .22), (.10, .34), (0, .36)], segs=8, mat="brass", caps=(False, True), smooth=35)
            small_lamp(m, (px, py, 3.36), .34, mat="iron")
        elif L > 12:
            small_lamp(m, (-h + .5, -h + w * .5, 1.66), .36, mat="iron")
            cleat(m, 3.2, -h + w + 1.5)
    return nodes(stone, metal, .9, budget)


def deck_open(L, budget, road=False):
    """Bridge landing or joint between two decks: flat edge, no kerb and no rail, steel nosing and brass threshold."""
    h = L / 2

    def stone(s):
        slabs(s, -h, h, -h + .44, -h + 3.4, 0, SLATE, .98, 90, 2, 1, lambda x, y: .6)
        if road:
            slabs(s, -5.5, 5.5, -h + 3.4, h, 0, SLATE, 1.90, 90, 6, 3, lambda x, y: max(0.0, 1 - (abs(x) / 5.2) ** 2))
            for k in (-1, 1):
                slabs(s, *sorted((k * 6.05, k * h)), -h + 3.4, h, 0, SLATE, 1.15, 0, 1, 3)
                box(s, (min(k * 5.5, k * 6.05), -h + .44, -.2), (max(k * 5.5, k * 6.05), h, .035), KERB, 0.0, axis=1, caps=False)
        else:
            slabs(s, -h, h, -h + 3.4, h, 0, SLATE, 1.25, 0, 2, 2)
        soffit(s, L)

    def metal(m):
        frieze(m, L, h, edge=-1)
        box(m, (-h + .02, -h - .02, -.04), (h - .02, -h + .28, .03), "steel", .008, axis=0)
        box(m, (-h + .02, -h + .28, -.02), (h - .02, -h + .44, .02), "brass", .006, axis=0)
        flat_strip(m, (-h + .1, -h + 3.4), (h - .1, -h + 3.4), .10, .010, "steel")
        if road:
            for k in (-1, 1):
                flat_strip(m, (k * 5.41, -h + .5), (k * 5.41, h - .2), .10, .016, "brass")
                channel_drain(m, (k * 6.34, -h + 3.6), (k * 6.34, h - .2), .36)
        flat_strip(m, (-h + .07, -h + .5), (-h + .07, h), .14, .012, "steel")
        flat_strip(m, (h - .07, -h + .5), (h - .07, h), .14, .012, "steel")
    return nodes(stone, metal, .9, budget)


# ---------------------------------------------------------------- round finale platform
R_OUT, R_IN, SECT = 65.0, 30.0, 18.0
SEAT = -.035                    # the marble of arena.py is 32 mm thick and ends flush with the ring


def ring_face(b, rs, angs, z, mat, unit, rc=None, down=False, lane=None):
    """Paving of an annulus; courses follow the circle. rc: radius at which the slab length is true."""
    rc = rc or (rs[0] + rs[-1]) / 2
    vs = [(r * math.cos(t), r * math.sin(t), z) for r in rs for t in angs]
    puv = [(t * rc / unit, r / unit) for r in rs for t in angs]
    n = len(angs)
    fs = [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(rs) - 1) for j in range(n - 1)]
    b.add(vs, [f[::-1] for f in fs] if down else fs, mat, smooth=10, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))


def round_edge(open_=False):
    """Ring piece of the finale platform: r 30..65 m, 18 degrees, origin at the centre, top at z = 0.
    open_: the piece where the approach ramp lands: no kerb and no rail, steel nosing, two bollards."""
    a0, a1 = math.radians(-SECT / 2), math.radians(SECT / 2)
    angs = linspace(a0, a1, 7)                               # 3 degree steps in every ring: no wedges between them

    def stone(b):
        ring_face(b, [R_IN, R_IN + .45], angs, 0, KERB, 1.0)              # clean ring joint around the court
        ring_face(b, [R_IN + .55, 38.6, 46.8], angs, 0, PAVE, 1.64)
        ring_face(b, [47.0, 48.2], angs, 0, KERB, 1.0)
        ring_face(b, [48.4, 56.0, R_OUT - (1.2 if not open_ else .75)], angs, 0, SLATE, 1.36)
        lip = [(R_IN * math.cos(t), R_IN * math.sin(t), z) for z in (SEAT - .05, 0.0) for t in angs]
        b.add(lip, [[j + 1, j, j + 7, j + 8] for j in range(6)], KERB, smooth=20)
        if not open_:
            kerb_arc(b, R_OUT, a0, a1, 1.3, .46, KERB, 0.0, 6)
        else:
            for ta, tb in ((-SECT / 2 + 1.0, -SECT / 2 + 2.4), (SECT / 2 - 2.4, SECT / 2 - 1.0)):
                for t in (math.radians(ta), math.radians(tb)):
                    x, y = (R_OUT - .95) * math.cos(t), (R_OUT - .95) * math.sin(t)
                    bar(b, (x, y, 0.0), (x, y, 1.25), .62, .62, KERB, 0.0, up=(0, 1, 0))
                    box(b, (x - .42, y - .42, 1.25), (x + .42, y + .42, 1.42), KERB, 0.0, axis=0)
        # underside: pale stone vault plates between the radial beams
        ring_face(b, linspace(R_IN, R_OUT, 5), angs, -.34, PAVE, .5, down=True)

    def metal(b):
        ring_face(b, [R_IN + .45, R_IN + .55], angs, .012, "brass", 1)
        for r0, r1 in ((46.8, 47.0), (48.2, 48.4)):
            ring_face(b, [r0, r1], angs, .012, "steel", 1)
        for t in (a0, a1):                                    # radial expansion joints, half on each piece
            e = .075 if t == a0 else -.075
            p = lambda r: (r * math.cos(t) - e * math.sin(t), r * math.sin(t) + e * math.cos(t))  # noqa: E731
            flat_strip(b, p(R_IN + .6), p(R_OUT - 1.3), .15, .012, "steel")
        for r in (39.5, 55.5):
            ringbolt(b, r, 0, 0, .22, 90)
        # outer frieze, brass bead and rivets along the arc
        n = 8
        ts = linspace(a0, a1, n + 1)
        for r_o, r_i, z0, z1, mat, stud in ((R_OUT + .01, R_OUT - .24, -.95, -.02, "iron", True), (R_OUT + .04, R_OUT - .02, -.26, -.09, "brass", False)):
            vs, fs = [], []
            for t in ts:
                for r, z in ((r_o, z0), (r_o, z1), (r_i, z1), (r_i, z0)):
                    vs.append((r * math.cos(t), r * math.sin(t), z))
            for k in range(n):
                a, c = k * 4, (k + 1) * 4
                fs += [[a, c, c + 1, a + 1], [a + 1, c + 1, c + 2, a + 2], [a + 3, c + 3, c, a]]
            b.add(vs, fs, mat, smooth=20)
            if stud:
                for z in (z0 + .16, z1 - .22):
                    studs(b, [(((r_o + .012) * math.cos(t), (r_o + .012) * math.sin(t), z), (math.cos(t), math.sin(t), 0)) for t in linspace(a0 + .01, a1 - .01, 10)], .03, "steel", segs=3)
        if not open_:
            rail_arc(b, R_OUT - .8, a0, a1, RAIL_H, 4, "iron", "steel", z=.46)
        else:
            ring_face(b, [R_OUT - .75, R_OUT - .45], angs, .014, "brass", 1)
            ring_face(b, [R_OUT - .45, R_OUT + .03], angs, .02, "steel", 1)
        # ring girders and radial beams
        for rr, w, h in ((61.5, .55, 1.9), (47.6, .42, 1.3), (35.0, .42, 1.3)):
            for t0, t1 in zip(ts[::2], ts[2::2]):
                p, q = (V((rr * math.cos(t), rr * math.sin(t), -1.15 - h * .5)) for t in (t0, t1))
                ibeam(b, p, q, w, h, "iron", .05, up=Z, caps=False)
        for t in [a0 + (a1 - a0) * (k + .5) / 6 for k in range(6)]:
            p, q = (V((r * math.cos(t), r * math.sin(t), -.74)) for r in (R_IN + .3, R_OUT - .3))
            ibeam(b, p, q, .30, .82, "iron", .04, up=Z, caps=False)
        tm = (a0 + a1) / 2
        p = V(((R_OUT - 3.0) * math.cos(tm), (R_OUT - 3.0) * math.sin(tm), -1.15))
        chain(b, p, p - Z * 3.4, .70, .15, .04, "iron")
        under_lamp(b, p - Z * 3.4, .34)
    return nodes(stone, metal, 1.4, 1900)


def under_lamp(b, p, r=.34):
    """Enamelled shade with a warm bulb, hanging from p. Only the inside is modelled: it is seen from below."""
    with b.at(T(*p)):
        b.lathe([(0, .06), (r * .35, 0), (r * 1.1, -r * .45), (r * 2.1, -r * 1.25)], segs=8, mat="steel", caps=(False, False), smooth=40)
        b.lathe([(0, -r * 1.55), (r * .75, -r * 1.25), (r * .75, -r * .7)], segs=8, mat="glow_gold", caps=(False, False), smooth=60)


def finale_floor():
    """Seat of the duel court: plain fine stone, 60 m across, 35 mm below the surrounding ring."""
    def stone(b):
        k = 24
        vs = [(0, 0, SEAT)] + [(8 * math.cos(TAU * i / k), 8 * math.sin(TAU * i / k), SEAT) for i in range(k)]
        b.add(vs, [[0, 1 + i, 1 + (i + 1) % k] for i in range(k)], PAVE, smooth=10, puv=[(p[0] / 1.5, p[1] / 1.5) for p in vs], psize=[None] * k, flat=[True] * k)
        ring_face(b, [8, 18.5], linspace(0, TAU, 25), SEAT, PAVE, 1.75)
        ring_face(b, [18.5, R_IN + .02], linspace(0, TAU, 121), SEAT, PAVE, 1.64)
        ring_face(b, [2.0, 16.0, R_IN], linspace(0, TAU, 41), -.36, PAVE, .5, down=True)

    def metal(b):
        for i in range(14):
            a = TAU * (i + .5) / 14
            ibeam(b, (2.0 * math.cos(a), 2.0 * math.sin(a), -.76), (29.9 * math.cos(a), 29.9 * math.sin(a), -.76), .30, .80, "iron", .04, up=Z, caps=False)
        b.lathe([(2.1, -.36), (2.4, -.9), (1.6, -1.5), (0.5, -1.8), (0, -1.9)], segs=12, mat="iron", caps=(False, False), smooth=30)
    return nodes(stone, metal, 1.4, 1300)


# ---------------------------------------------------------------- undersides
def girder(b, x, y0, y1, zt=-.98, zb=-2.45, w=.62, stiff=2.5, rivets=True):
    """Riveted plate girder along Y with stiffeners."""
    zc = (zt + zb) / 2
    ibeam(b, (x, y0, zc), (x, y1, zc), w, zt - zb, "iron", .07, up=Z, caps=False)
    n = round((y1 - y0) / stiff)
    for i in range(n):
        y = y0 + (i + .5) * (y1 - y0) / n
        for s in (-1, 1):
            e = [(x + s * .03, y, zb + .07), (x + s * w * .46, y, zb + .07), (x + s * w * .46, y, zt - .07), (x + s * .03, y, zt - .07)]
            b.add(e + e, [[0, 1, 2, 3], [7, 6, 5, 4]], "iron", smooth=10)
    if rivets:
        for s in (-1, 1):
            studs(b, [q for z in (zb + .22, zt - .22) for q in line((x + s * .045, y0, z), (x + s * .045, y1, z), (s, 0, 0), 1.25)], .05, "steel", 3)


def under_bay_20(gangway=False):
    """20 x 20 m bay, origin in the middle of the cell. Arches from z = -0.34, joists to -1.0, girders to -2.45."""
    def stone(s):
        vaults(s, -H, H, -H, H, 2.5)

    def metal(b):
        for i in range(8):
            y = -H + 1.25 + 2.5 * i
            ibeam(b, (-H, y, -.70), (H, y, -.70), .34, .62, "iron", .04, up=Z, caps=False)
        for x in (-5.0, 5.0):
            girder(b, x, -H, H)
        for y in (0.0,):                                      # cross frame between the girders
            bar(b, (-5, y, -1.25), (5, y, -1.25), .24, .24, "iron", 0.0, caps=False)
            bar(b, (-5, y, -2.2), (5, y, -2.2), .24, .24, "iron", 0.0, caps=False)
            bar(b, (-4.9, y, -2.15), (0, y, -1.3), .18, .18, "iron", 0.0, caps=False)
            bar(b, (4.9, y, -2.15), (0, y, -1.3), .18, .18, "iron", 0.0, caps=False)
            for k in (-1, 1):                                 # runs on in the next cell, ends at the edge of the deck
                bar(b, (k * 5, y, -1.6), (k * H, y, -1.6), .30, .50, "iron", 0.0, caps=False)
        for sx in (-1, 1):                                    # wind braces in the plane of the lower flange
            bar(b, (sx * 5, -H, -2.34), (-sx * 5, 0, -2.34), .20, .05, "iron", 0.0, caps=False)
            bar(b, (sx * 5, 0, -2.34), (-sx * 5, H, -2.34), .20, .05, "iron", 0.0, caps=False)
        pipes = ((7.2, .22, "copper"), (7.9, .16, "iron")) if not gangway else ((-7.4, .26, "iron"),)
        for x, r, mat in pipes:
            b.tube([(x, -H, -1.42), (x, H, -1.42)], r, segs=7, mat=mat, caps=(False, False))
            for y in (-6.3, 3.7):
                flange(b, (x, y, -1.42), (0, 1, 0), r, "iron", 7, .16, 0)
        if gangway:
            for x in (-.62, .62):
                bar(b, (x, -H, -3.3), (x, H, -3.3), .10, .22, "iron", 0.0, caps=False)
                b.tube([(x, -H, -2.25), (x, H, -2.25)], .035, segs=4, mat="steel", caps=(False, False))
                for y in (-7.5, -2.5, 2.5, 7.5):
                    bar(b, (x, y, -3.3), (x, y, -1.0), .09, .09, "iron", 0.0, caps=False)
            for i in range(14):
                y = -H + 20 * (i + .5) / 14
                bar(b, (-.58, y, -3.2), (.58, y, -3.2), .95, .05, "gun", 0.0, caps=False)
        else:
            hatch(b, (0.0, 5.0, -2.05), 2.2, 2.2, "gun", (0, 0, -1), "iron")
            for sx in (-1, 1):
                bar(b, (sx * 1.25, 3.7, -1.5), (sx * 1.25, 6.3, -1.5), .16, 1.0, "iron", 0.0)
        under_lamp(b, (0, -5.0, -1.9 if gangway else -2.3), .42)
        bar(b, (0, -5.0, -1.0), (0, -5.0, -1.9 if gangway else -2.3), .07, .07, "iron", 0.0, caps=False)
    return nodes(stone, metal, 1.6, 1250)


def under_bay_10():
    def stone(s):
        vaults(s, -5, 5, -5, 5, 2.5)

    def metal(b):
        for i in range(4):
            y = -5 + 1.25 + 2.5 * i
            ibeam(b, (-5, y, -.70), (5, y, -.70), .34, .62, "iron", .04, up=Z, caps=False)
        girder(b, 0, -5, 5)
    return nodes(stone, metal, 1.6, 420)


def under_edge_20():
    """Hung below deck_edge_20 (same origin and turn): edge box girder, knee brackets, pipes, chain, lamps."""
    def metal(b):
        box(b, (-H, -H + .06, -2.30), (H, -H + .80, -.95), "iron", .012, axis=0)
        box(b, (-H, -H + .0, -2.42), (H, -H + .92, -2.28), "iron", .012, axis=0)
        studs(b, [q for z in (-2.1, -1.15) for q in line((-H, -H + .05, z), (H, -H + .05, z), (0, -1, 0), 1.0)], .045, "steel", 3)
        for x in (-7.5, -2.5, 2.5, 7.5):                      # stiffener pilasters outside, knee brackets inside
            bar(b, (x, -H + .03, -2.28), (x, -H + .03, -.97), .30, .08, "iron", .01, up=(0, 1, 0), caps=False)
            e = [(x, -H + .80, -2.28), (x, -H + 3.6, -1.02), (x, -H + .80, -1.02)]
            b.add(e + e, [[0, 1, 2], [5, 4, 3]], "iron", smooth=10)
            bar(b, (x, -H + .80, -2.28), (x, -H + 3.6, -1.06), .26, .06, "iron", 0.0, caps=False)
        for y, z, r, mat in ((-H + 1.35, -1.5, .13, "copper"), (-H + 1.75, -1.35, .10, "iron")):
            b.tube([(-H, y, z), (H, y, z)], r, segs=6, mat=mat, caps=(False, False))
            for x in (-5.4, 4.6):
                flange(b, (x, y, z), (1, 0, 0), r, "iron", 6, .12, 0)
        p = V((3.6, -H + .45, -2.40))
        chain(b, p, p - Z * 4.2, .70, .15, .04, "iron")
        torus(b, T(*p - Z * 4.55) @ R("X", 90), .30, .06, 10, 4, "brass")
        for x in (-7.6, 7.6):                                 # wash lights on the stone behind them
            bar(b, (x, -H + .8, -1.9), (x, -H + 1.9, -2.1), .07, .07, "iron", 0.0, caps=False)
            under_lamp(b, (x, -H + 1.9, -2.06), .30)
    return Asset(build=metal, ao=1.2, budget=1000)


# ---------------------------------------------------------------- assets
ASSETS = {
    "deck_20": deck_20(),
    "deck_10": deck_10(),
    "deck_lane_20": deck_lane(),
    "deck_rail_20": deck_rail(),
    "deck_hatch_20": deck_hatch(),
    "deck_steel_20": deck_steel(),
    "deck_trench_20": deck_trench(),
    "deck_yard_20": deck_yard(),
    "deck_edge_20": deck_edge(20, {"-Y"}, seed=3, budget=900),
    "deck_edge_10": deck_edge(10, {"-Y"}, seed=4, budget=460),
    "deck_corner_20": deck_edge(20, {"-Y", "+X"}, True, 5, 1150),
    "deck_corner_10": deck_edge(10, {"-Y", "+X"}, True, 6, 800),
    "deck_edge_open_10": deck_open(10, 200),
    "deck_edge_open_20": deck_open(20, 250),
    "deck_lane_open_20": deck_open(20, 400, True),
    "deck_round_edge": round_edge(),
    "deck_round_edge_open": round_edge(True),
    "finale_floor": finale_floor(),
    "under_bay_20": under_bay_20(),
    "under_bay_20_b": under_bay_20(True),
    "under_bay_10": under_bay_10(),
    "under_edge_20": under_edge_20(),
}
