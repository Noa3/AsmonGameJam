"""SHP-PROPS: loose workshop furniture, and SHP-CARGO: the stern bay that takes the 9 m Bastion.

Props stand on z = 0 with their working side towards -Y. Hanging props (chain hoist, banner) have their origin at
the eye or rod they hang from. cargo_bay.glb: origin = threshold of the stern gate, room towards -Y, ramp node with
the hinge at the threshold (rotation 0 = closed, opens about X; Godot rotation.x = -BAY_RAMP degrees).
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from aegis.geo import R, S, T, aim, bezier, lerp, linspace
from kit import (TAU, barrel, beam, board, border, circle, crate, face, gear, ladder, lantern, offset, pendant, pipe, rail, rect, rod,
                 sheet, studs)


def legs4(b, w, d, h, t=.09, mat="wood"):
    for x in (-w / 2 + t, w / 2 - t):
        for y in (-d / 2 + t, d / 2 - t):
            beam(b, (x, y, 0), (x, y, h), t, t, mat, bevel=.006, faces="yYzZx")


def hammer(b, m, s=1.0):
    with b.at(m, S(s)):
        b.cyl((0, 0, 0), (0, 0, .30), .014, .011, segs=6, mat="wood", bevel=0)
        with b.at(T(0, 0, .31)):
            b.box((.12, .035, .035), mat="iron", bevel=.005)


def spanner(b, m, s=1.0):
    with b.at(m, S(s)):
        o = [(-.014, 0), (.014, 0), (.011, .20), (.032, .23), (.034, .27), (.014, .285), (.012, .25), (-.012, .25), (-.014, .285), (-.034, .27), (-.032, .23), (-.011, .20)]
        b.prism(o, .012, mat="steel", bevel=.002)


def workbench(b):
    w, d, h = 2.4, .80, .92
    legs4(b, w, d, h - .07, .11)
    for i in range(4):
        board(b, T(0, -d / 2 + .1 + .2 * i, h - .035), w, .194, .07, "wood", bevel=.006)
    for y in (-d / 2 + .09, d / 2 - .09):
        board(b, T(0, y, h - .14), w - .2, .04, .13, "wood", faces="yYz")
        board(b, T(0, y, .20), w - .2, .05, .09, "wood", faces="yYzZ")
    for i in range(3):
        board(b, T(0, -.24 + .24 * i, .26), w - .12, .22, .025, "wood", faces="xXyYzZ")
    for x in (-.55, .05):                                   # drawers
        with b.at(T(x, -d / 2 - .002, h - .145)):
            b.box((.52, .04, .13), mat="wood", bevel=.006)
            b.cyl((-.06, -.045, 0), (.06, -.045, 0), .010, segs=6, mat="brass", bevel=0)
            for s in (-1, 1):
                b.cyl((s * .06, -.045, 0), (s * .06, -.01, 0), .008, segs=5, mat="brass", bevel=0)
    # vise
    with b.at(T(.88, -d / 2 + .05, h)):
        b.cyl((0, .04, 0), (0, .04, .05), .09, segs=12, mat="iron", bevel=.006)
        with b.at(T(0, .05, .12)):
            b.box((.10, .16, .14), mat="iron", bevel=.012)
        for y in (-.05, -.13):
            with b.at(T(0, y, .17)):
                b.box((.20, .045, .10), mat="iron", bevel=.01)
        b.cyl((0, -.24, .12), (0, .0, .12), .020, segs=8, mat="steel", bevel=0)
        b.cyl((-.11, -.23, .12), (.11, -.23, .12), .009, segs=6, mat="steel", bevel=0)
    # back board with tools, lamp, small parts
    board(b, T(0, d / 2 - .02, h + .38) , w, .03, .72, "wood", bevel=.006)
    for i, x in enumerate((-.95, -.78, -.60)):
        spanner(b, T(x, d / 2 - .045, h + .20) @ R("X", 90), 1.25 - .15 * i)
    for x in (-.32, -.12):
        hammer(b, T(x, d / 2 - .07, h + .24), 1.0)
    gear(b, T(.22, d / 2 - .04, h + .46) @ R("X", 90), .14, 12, .03, 4, "brass")
    gear(b, T(.52, d / 2 - .04, h + .40) @ R("X", 90), .09, 10, .03, 4, "iron")
    spanner(b, T(-.25, -.15, h + .002) @ R("Z", 62))
    with b.at(T(-.75, .05, h)):
        for k, r in enumerate((.10, .07, .045)):
            gear(b, T(0, 0, .03 * k), r, 10, .03, 4, "brass")
    with b.at(T(.35, .08, h)):
        b.box((.36, .22, .12), mat="green", bevel=.008, center=False)
        b.cyl((-.08, 0, .16), (.08, 0, .16), .009, segs=5, mat="brass", bevel=0)


def shelf(b):
    w, d, h = 2.0, .55, 2.5
    for x in (-w / 2, w / 2):
        for y in (-d / 2 + .04, d / 2 - .04):
            beam(b, (x, y, 0), (x, y, h), .07, .07, "iron", faces="yYzZX")
        beam(b, (x, -d / 2 + .04, .35), (x, d / 2 - .04, 1.1), .03, .05, "iron", up=(1, 0, 0), faces="yYzZ")
    beam(b, (-w / 2, d / 2 - .03, .3), (w / 2, d / 2 - .03, 2.2), .02, .05, "iron", up=(0, 1, 0), faces="yYzZ")
    zs = (.18, .80, 1.42, 2.04)
    for z in zs:
        for i in range(2):
            board(b, T(0, -d / 4 + d / 2 * i, z), w + .04, d / 2 - .01, .035, "wood", bevel=.004)
        for s in (-1, 1):
            board(b, T(0, s * (d / 2 - .03), z - .04), w, .03, .05, "iron", faces="yYz")
    rng = random.Random(4)
    for z, items in zip(zs, ("ccb", "ttc", "gtc", "bct")):
        x = -w / 2 + .28
        for k in items:
            with b.at(T(x, rng.uniform(-.04, .03), z + .018)):
                if k == "c":
                    crate(b, R("Z", rng.uniform(-6, 6)), (.40, .36, rng.uniform(.26, .36)), lvl=1)
                elif k == "b":
                    barrel(b, T(), .15, .40, lvl=1)
                elif k == "t":
                    r = rng.uniform(.07, .10)
                    hh = rng.uniform(.2, .32)
                    b.lathe([(r, 0), (r, hh), (r * 1.06, hh), (r * 1.06, hh + .03), (r * .3, hh + .05), (r * .3, hh + .08)], segs=10,
                            mats=[rng.choice(("green", "copper", "ivory2")), "brass", "brass", "brass", "brass"])
                else:
                    gear(b, T(0, .02, .15) @ R("X", 78), .15, 12, .04, 5, "brass")
            x += .50


def crate_small(b):
    crate(b, T(), (.8, .8, .8))


def crate_large(b):
    crate(b, T(), (1.6, 1.2, 1.2))
    studs(b, [((sx * .74, -.605, z), (0, -1, 0)) for sx in (-1, 1) for z in (.06, 1.14)], .018, "iron")


def crate_open(b):
    """Open crate with straw-packed cylinders."""
    w, d, h = 1.2, .8, .6
    for s in (-1, 1):
        for i in range(3):
            board(b, T(0, s * (d / 2 - .012), .1 + .2 * i), w, .024, .19, "wood", faces="xXyYzZ")
            board(b, T(s * (w / 2 - .012), 0, .1 + .2 * i) @ R("Z", 90), d - .05, .024, .19, "wood", faces="yYzZ")
        for t in (-1, 1):
            board(b, T(s * (w / 2 - .06), t * (d / 2 + .012), h / 2) @ R("Y", 90), h, .025, .08, "wood", faces="xXyYzZ")
    sheet(b, lambda u, v: V((lerp(-w / 2, w / 2, u), lerp(-d / 2, d / 2, v), .36 + .05 * math.sin(u * 9) * math.cos(v * 7))), 9, 6, "canvas")
    for x in (-.36, 0, .36):
        with b.at(T(x, 0, .44) @ R("X", 90)):
            b.lathe([(.06, -.28), (.13, -.27), (.13, .18), (.10, .20), (.10, .27), (.03, .28)], segs=12, mats=["copper", "copper", "brass", "brass", "brass"])


def barrel_wood(b):
    barrel(b, T(), .36, .98, hoop="iron")
    with b.at(T(0, -.355, .5) @ R("X", 90)):
        b.lathe([(.035, 0), (.035, .03), (.02, .04)], segs=8, mat="brass")


def drum(b):
    """Riveted oil drum with a tap."""
    r, h = .32, .92
    b.lathe([(r * 1.03, 0), (r * 1.03, .03), (r, .035), (r, h * .33), (r * 1.03, h * .34), (r * 1.03, h * .36), (r, h * .37), (r, h * .66), (r * 1.03, h * .67),
             (r * 1.03, h * .69), (r, h * .70), (r, h - .035), (r * 1.03, h - .03), (r * 1.03, h), (r * .95, h), (r * .95, h - .02), (0, h - .02)], segs=20, mat="green",
            caps=(True, False), smooth=30)
    b.cyl((.15, 0, h - .02), (.15, 0, h + .03), .04, segs=8, mat="brass", bevel=.005)
    b.cyl((0, -r, .12), (0, -r - .10, .12), .016, segs=7, mat="brass", bevel=0)
    b.cyl((0, -r - .07, .12), (0, -r - .07, .19), .009, segs=5, mat="brass", bevel=0)
    studs(b, [((r * 1.0 * math.cos(a), r * 1.0 * math.sin(a), z), (math.cos(a), math.sin(a), 0)) for z in (.07, h - .07) for a in (TAU * i / 14 for i in range(14))], .010, "iron")


def pipe_rack(b):
    """Stand with lengths of pipe and bar stock."""
    for y in (-.9, .9):
        beam(b, (-.55, y, .05), (.55, y, .05), .12, .10, "wood")
        for x in (-.5, .5):
            beam(b, (x, y, .1), (x, y, 1.25), .08, .08, "iron", faces="yYzZX")
        for z in (.38, .78, 1.15):
            beam(b, (-.5, y, z), (.5, y, z), .05, .06, "iron", faces="yYzZ")
    rng = random.Random(2)
    for z0, r, mats in ((.41, .070, ("copper", "iron", "copper")), (.81, .050, ("brass", "iron", "copper")), (1.18, .032, ("steel", "brass", "iron"))):
        n = int(.84 / (2.1 * r))
        for i in range(n):
            x = -.42 + 2.1 * r * (i + .5)
            e = rng.uniform(-.25, .25)
            m = rng.choice(mats)
            a, q = V((x, -1.4 + e, z0 + r)), V((x, 1.4 + e, z0 + r))
            with b.at(aim(a, q)):
                b.lathe([(r * .72, .12), (r * .72, 0), (r, 0), (r, 2.8), (r * .72, 2.8), (r * .72, 2.68)], segs=8, mat=m, caps=(False, False), smooth=30)
                b.lathe([(r * .72, .12), (0, .12)][::-1], segs=8, mat="dark", caps=(False, False))
                b.lathe([(r * .72, 2.68), (0, 2.68)], segs=8, mat="dark", caps=(False, False))


def lamp_floor(b):
    """Movable work lamp on a cast foot."""
    b.lathe([(.26, 0), (.26, .03), (.20, .06), (.06, .10), (.03, .16), (.022, .2), (.022, 1.75), (.035, 1.76), (.035, 1.82), (0, 1.83)], segs=14,
            mats=["iron", "iron", "iron", "iron", "brass", "brass", "brass", "brass", "brass"])
    b.tube(bezier([(0, 0, 1.78), (0, -.15, 1.98), (0, -.42, 1.96), (0, -.5, 1.80)], 5), .014, segs=6, mat="brass")
    with b.at(T(0, -.5, 1.82) @ R("X", -14)):
        pendant(b, (0, 0, 0), .02, .20)
    b.cyl((-.05, 0, 1.45), (.05, 0, 1.45), .03, segs=8, mat="brass", bevel=.004)


def banner(b):
    """Squad banner 1.6 x 3.2 m; origin at the middle of the rod."""
    b.cyl((-.95, 0, 0), (.95, 0, 0), .03, segs=8, mat="wood", bevel=0)
    for s in (-1, 1):
        with b.at(T(s * .95, 0, 0) @ R("Y", 90 * s)):
            b.lathe([(.03, 0), (.05, .02), (.05, .05), (.02, .08), (.035, .12), (0, .18)], segs=8, mat="brass", caps=(False, False))
        b.tube([(s * .6, 0, .03), (0, 0, .42)], .008, segs=4, mat="leather", caps=(False, False))

    def P(u, v, off=0.0):
        x = lerp(-.8, .8, u)
        low = 2.75 + .45 * (1 - abs(2 * u - 1)) * -1 + .45
        y = .035 * math.sin(u * 15.7) * (.25 + .75 * v) - off - .03
        return V((x, y, -.02 - low * v))
    us = linspace(0, 1, 21)
    sheet(b, lambda u, v: P(u, v), us, 10, "green", flip=True, smooth=80)
    sheet(b, lambda u, v: P(u, v, -.008), us, 10, "cloth_dark", smooth=80)
    for a, c in ((.03, .075), (.925, .97)):
        sheet(b, lambda u, v: P(lerp(a, c, u), v, .004), 2, 10, "canvas", flip=True, smooth=80)
    sheet(b, lambda u, v: P(u, lerp(.955, .985, v), .004), us, 2, "canvas", flip=True, smooth=80)
    for x in linspace(-.7, .7, 6):
        b.tube([(x, 0, -.06), (x, -.04, 0), (x, 0, .035), (x, .04, 0), (x, 0, -.06)], .012, segs=4, mat="leather", caps=(False, False))
    gear(b, T(), .48, 12, .012, 6, "gold", project=lambda x, y, z: P(.5 + x / 1.6, (1.25 - y) / 2.9, z + .006))


def tool_cart(b):
    w, d = .95, .55
    for z in (.28, .82):
        with b.at(T(0, 0, z)):
            b.box((w, d, .03), mat="green", bevel=.005)
        for s in (-1, 1):
            board(b, T(0, s * d / 2, z + .04), w, .015, .09, "green", faces="xXyYzZ")
            board(b, T(s * w / 2, 0, z + .04) @ R("Z", 90), d, .015, .09, "green", faces="xXyYzZ")
    for x in (-w / 2 + .02, w / 2 - .02):
        for y in (-d / 2 + .02, d / 2 - .02):
            beam(b, (x, y, .14), (x, y, .92), .035, .035, "iron", faces="yYzZxX")
            b.cyl((x, y - .018, .075), (x, y + .018, .075), .075, segs=12, mat="iron", bevel=.005)
            b.cyl((x, y - .024, .075), (x, y + .024, .075), .03, segs=8, mat="brass", bevel=0)
    b.tube([(w / 2 - .02, -d / 2 + .03, .90), (w / 2 + .14, -d / 2 + .03, 1.0), (w / 2 + .14, d / 2 - .03, 1.0), (w / 2 - .02, d / 2 - .03, .90)], .014, segs=6, mat="brass")
    for i in range(4):
        spanner(b, T(-.34 + .11 * i, -.14, .84) @ R("Z", 4 * i - 6), 1.1)
    hammer(b, T(.18, -.14, .87) @ R("Z", 15) @ R("X", -90) @ R("Z", 90), .9)
    oil_can(b, T(.30, .12, .835))
    crate(b, T(-.2, 0, .295), (.38, .34, .22), lvl=1)
    barrel(b, T(.25, 0, .295), .12, .28, lvl=1)


def anvil(b):
    barrel(b, T(), .30, .52, mat="wood", hoop="iron")
    rows = []
    for z, hx0, hx1, hy in ((.52, -.20, .20, .13), (.57, -.19, .19, .12), (.62, -.10, .10, .07), (.70, -.09, .09, .065), (.75, -.20, .16, .075), (.84, -.24, .17, .08)):
        rows.append([V((hx0, -hy, z)), V((hx1, -hy, z)), V((hx1, hy, z)), V((hx0, hy, z))])
    b.loft(rows, mat="iron", bevel=.006, smooth=25)
    with b.at(aim((.16, 0, .785), (.5, 0, .80))):
        b.lathe([(.055, 0), (.05, .08), (.035, .18), (.008, .29)], segs=10, mat="iron")
    board(b, T(-.03, 0, .845), .38, .155, .012, "steel", bevel=.003)
    hammer(b, T(-.10, -.02, .87) @ R("Z", 20) @ R("X", -90) @ R("Z", 90), 1.1)


def gear_stack(b):
    gear(b, T(0, 0, 0), .52, 20, .11, 6, "iron")
    gear(b, T(.06, .03, .125), .38, 16, .09, 6, "brass")
    gear(b, T(-.05, .0, .23), .24, 12, .07, 5, "copper")
    with b.at(T(.66, -.12, .42) @ R("Z", 12) @ R("X", 80)):
        gear(b, T(), .42, 18, .09, 6, "brass")


def oil_can(b, m=None):
    with b.at(m or T()):
        b.lathe([(.060, 0), (.066, .01), (.066, .055), (.030, .105), (.014, .12), (.014, .135), (.0, .137)], segs=12, mat="copper", caps=(True, False))
        b.tube([(0, 0, .13), (-.03, 0, .19), (-.12, 0, .235)], [.008, .006, .003], segs=5, mat="brass")
        b.tube(bezier([(.060, 0, .03), (.11, 0, .05), (.10, 0, .11), (.035, 0, .105)], 4), .005, segs=4, mat="brass")


def oil_cans(b):
    oil_can(b)
    with b.at(T(.26, .05, 0)):
        b.box((.20, .13, .26), mat="green", bevel=.01, center=False)
        b.cyl((.05, 0, .26), (.05, 0, .30), .022, segs=8, mat="brass", bevel=.003)
        b.tube([(-.08, 0, .26), (-.08, 0, .305), (.0, 0, .305), (.0, 0, .26)], .008, segs=5, mat="iron")
    with b.at(T(-.25, .06, 0)):
        b.lathe([(.10, 0), (.13, .24), (.14, .245), (.14, .26), (.125, .26), (.10, .05), (0, .05)], segs=14, mats=["iron", "iron", "iron", "iron", "iron", "dark"], caps=(True, False))
        b.tube([(.135 * math.cos(a), 0, .25 + .16 * math.sin(a)) for a in linspace(0, math.pi, 9)], .006, segs=4, mat="iron")


def chain(b, p, L, r=.035, mat="iron"):
    """Links hanging down from p."""
    n = int(L / (r * 2.5))
    for i in range(n):
        z = p[2] - r * 2.5 * (i + .5)
        ring = [(r * .62 * math.cos(a), r * 1.7 * math.sin(a)) for a in (TAU * (k + .5) / 4 for k in range(4))]
        pts = [V((p[0] + (x if i % 2 else 0), p[1] + (0 if i % 2 else x), z + y)) for x, y in ring]
        b.tube(pts + pts[:1], r * .24, segs=3, mat=mat, caps=(False, False))


def hook(b, p, s=1.0):
    with b.at(T(*p), S(s)):
        b.lathe([(.03, 0), (.07, -.02), (.07, -.10), (.03, -.13)][::-1], segs=8, mat="brass")
        pts = [(0, 0, -.12), (0, 0, -.20), (.09, 0, -.27), (.10, 0, -.38), (0, 0, -.45), (-.10, 0, -.39), (-.11, 0, -.32)]
        b.tube(bezier(pts, 3), [.024] * 4 + [.032] * 11 + [.026, .018, .012, .008], segs=6, mat="iron")


def chain_hoist(b):
    """Hand hoist; origin at the eye it hangs from."""
    b.tube([(.05 * math.cos(a), 0, -.05 + .05 * math.sin(a)) for a in (TAU * i / 8 for i in range(9))], .012, segs=5, mat="iron", caps=(False, False))
    with b.at(T(0, 0, -.28) @ R("X", 90)):
        b.lathe([(.05, -.12), (.17, -.10), (.19, -.07), (.19, .07), (.17, .10), (.05, .12)], segs=18, mats=["brass", "green", "green", "green", "brass"])
        studs(b, [((.13 * math.cos(a), .13 * math.sin(a), .108), (0, 0, 1)) for a in (TAU * i / 8 for i in range(8))], .012, "iron")
        gear(b, T(0, 0, .12), .09, 10, .02, 4, "brass")
    chain(b, (-.10, 0, -.42), 1.1)
    chain(b, (.11, .0, -.40), 1.7, .030)
    chain(b, (.17, .0, -.40), 1.7, .030)
    hook(b, (-.10, 0, -1.5), .8)


def ladder_prop(b):
    ladder(b, (0, 0, 0), (0, 0, 3.6), .48, mat="wood", step=.30)
    for s in (-1, 1):
        with b.at(T(s * .24, 0, .03)):
            b.box((.06, .10, .06), mat="iron", bevel=.006)


def stool(b):
    b.lathe([(.16, .46), (.18, .47), (.18, .50), (.165, .52), (0, .525)], segs=16, mats=["wood", "wood", "leather", "leather"])
    for i in range(3):
        a = TAU * i / 3
        b.cyl((.20 * math.cos(a), .20 * math.sin(a), 0), (.10 * math.cos(a), .10 * math.sin(a), .47), .016, .020, segs=7, mat="wood", bevel=0)
    pts = [(.165 * math.cos(TAU * i / 3), .165 * math.sin(TAU * i / 3), .17) for i in range(3)]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        b.cyl(p, q, .009, segs=5, mat="iron", bevel=0)


def blueprint_table(b):
    """Drawing table with plans of a mech."""
    w, d = 1.7, 1.0
    for s in (-1, 1):
        beam(b, (s * .65, -.38, .04), (s * .65, .38, .04), .08, .08, "wood", bevel=.006)
        beam(b, (s * .65, 0, .08), (s * .65, 0, .84), .08, .10, "wood", bevel=.006)
        beam(b, (s * .65, -.30, .08), (s * .65, 0, .5), .04, .06, "wood", up=(1, 0, 0))
    beam(b, (-.65, 0, .32), (.65, 0, .32), .05, .09, "wood")
    with b.at(T(0, 0, .92) @ R("X", 14)):
        b.box((w, d, .04), mat="wood", bevel=.006)
        board(b, T(0, -d / 2 - .01, .025), w, .03, .07, "wood", bevel=.004)
        sheet(b, lambda u, v: V((lerp(-.62, .30, u), lerp(-.38, .34, v), .023 + .012 * (2 * u - 1) ** 6)), 9, 2, "navy")
        sheet(b, lambda u, v: V((lerp(.26, .74, u), lerp(-.30, .30, v) + .05 * u, .026)), 2, 2, "bone")
        z = .030                                                # white lines: outline of a mech with dimension lines
        half = [(.0, .30), (.05, .28), (.05, .21), (.16, .20), (.19, .12), (.17, -.06), (.13, -.06), (.12, .08), (.09, .02), (.10, -.12), (.08, -.32), (.02, -.32), (.02, -.06), (0, -.05)]
        for s in (-1, 1):
            pts = [(-.16 + s * x, y) for x, y in half]
            for p, q in zip(pts, pts[1:]):
                beam(b, (*p, z), (*q, z), .006, .002, "ivory", faces="Z")
        for p, q in (((-.50, -.32), (-.50, .30)), ((-.53, .30), (-.20, .30)), ((-.53, -.32), (-.24, -.32)), ((.08, .22), (.26, .22)), ((.08, .18), (.26, .18)), ((.08, .14), (.20, .14))):
            beam(b, (*p, z), (*q, z), .004, .002, "ivory", faces="Z")
        for x, y in ((.34, .18), (.34, .12), (.34, .06), (.34, .0), (.34, -.06)):
            beam(b, (x, y, .029), (x + .30, y, .029), .006, .002, "dark", faces="Z")
        b.cyl((-.55, .41, .045), (.45, .41, .045), .022, segs=8, mat="bone", bevel=0)
        for x in (-.60, .28):
            with b.at(T(x, -.33, .025)):
                b.lathe([(.03, 0), (.03, .02), (.012, .03), (.012, .045), (0, .05)], segs=10, mat="brass", caps=(False, False))
    lantern(b, (.72, .36, 1.03), .24)


def gas_bottles(b):
    """Trolley with two pressure bottles."""
    for x, m in ((-.15, "copper"), (.15, "green")):
        with b.at(T(x, 0, .12)):
            b.lathe([(.12, 0), (.125, .03), (.125, 1.05), (.10, 1.14), (.04, 1.19), (.04, 1.24), (.025, 1.25), (.025, 1.32), (0, 1.33)], segs=14,
                    mats=[m, m, m, m, "brass", "brass", "brass", "brass"])
            b.cyl((-.06, 0, 1.28), (.06, 0, 1.28), .012, segs=6, mat="brass", bevel=0)
    for z in (.45, 1.0):
        board(b, T(0, -.135, z), .58, .012, .05, "iron", faces="xXyYzZ")
        board(b, T(0, .135, z), .58, .02, .05, "iron", faces="xXyYzZ")
    board(b, T(0, 0, .10), .60, .34, .03, "iron", bevel=.004)
    for s in (-1, 1):
        b.tube(bezier([(s * .29, .14, .10), (s * .29, .14, 1.15), (s * .22, .32, 1.28)], 4), .014, segs=6, mat="iron")
        b.cyl((s * .32, .10, .13), (s * .37, .10, .13), .13, segs=14, mat="iron", bevel=.006)
        b.cyl((s * .31, .10, .13), (s * .385, .10, .13), .035, segs=8, mat="brass", bevel=0)
    b.hose([(.15, -.03, 1.40), (.32, -.22, 1.2), (.34, -.24, .7), (.10, -.24, .5), (-.18, -.22, .8), (-.15, -.03, 1.40)], .011, segs=5, mat="rubber", n=5)


def rope_coil(b):
    line = []
    for i in range(0, 5 * 14 + 1):
        a = TAU * i / 14
        line.append((.26 * math.cos(a) + .01 * math.sin(a * 3), .26 * math.sin(a), .03 + .05 * i / 14))
    line += [(.36, .05, .25), (.42, .0, .05), (.60, -.10, .025), (.78, -.02, .025)]
    b.tube(line, .028, segs=5, mat="canvas")


# ---------------------------------------------------------------- crane on rails
CR_L, CR_H = 12.0, 8.6


def crane_bridge(b):
    """Gantry bridge: two girders along X between end carriages; origin below the middle on the floor."""
    for y in (-.45, .45):
        for z, h in ((CR_H, .10), (CR_H + .70, .10)):
            beam(b, (-CR_L / 2, y, z), (CR_L / 2, y, z), .24, h, "iron", faces="xXyYzZ")
        beam(b, (-CR_L / 2, y, CR_H + .35), (CR_L / 2, y, CR_H + .35), .04, .62, "green", faces="yY")
        s = 1 if y > 0 else -1
        for x in linspace(-CR_L / 2 + .2, CR_L / 2 - .2, 13):
            beam(b, (x, y + s * .05, CR_H + .05), (x, y + s * .05, CR_H + .65), .08, .08, "green", up=(0, s, 0), faces="yYZ")
        studs(b, [((x, y + s * .12, z), (0, s, 0)) for z in (CR_H, CR_H + .70) for x in linspace(-CR_L / 2 + .2, CR_L / 2 - .2, 13)], .026, "iron")
        beam(b, (-CR_L / 2 + .3, y, CR_H + .78), (CR_L / 2 - .3, y, CR_H + .78), .06, .06, "steel", faces="yYZ")
    for s in (-1, 1):
        with b.at(T(s * (CR_L / 2 + .05), 0, CR_H + .30)):
            b.box((.34, 2.3, .46), mat="green", bevel=.02)
            for y in (-.85, .85):
                b.cyl((-.12, y, -.28), (.12, y, -.28), .22, segs=16, mat="iron", bevel=.012)
                b.cyl((-.19, y, -.28), (.19, y, -.28), .08, segs=10, mat="brass", bevel=.008)


def crane_trolley(b):
    z = CR_H + .81
    for s in (-1, 1):
        board(b, T(0, s * .45, z + .16), 1.3, .12, .16, "green", bevel=.01)
        for x in (-.45, .45):
            b.cyl((x, s * .45 - .06, z + .09), (x, s * .45 + .06, z + .09), .10, segs=12, mat="iron", bevel=.006)
    for x in (-.5, .5):
        board(b, T(x, 0, z + .20) @ R("Z", 90), .95, .12, .12, "iron")
    b.cyl((0, -.36, z + .34), (0, .36, z + .34), .17, segs=16, mat="iron", bevel=.008)      # rope drum
    b.cyl((0, -.27, z + .34), (0, .27, z + .34), .19, segs=16, mat="canvas", bevel=0)
    gear(b, T(0, .40, z + .34) @ R("X", -90), .34, 20, .05, 6, "brass")
    gear(b, T(.42, .40, z + .34) @ R("X", -90), .11, 10, .05, 4, "iron")
    with b.at(T(.45, 0, z + .42)):
        b.lathe([(.17, -.16), (.19, -.14), (.19, .22), (.12, .30), (.05, .32), (.05, .42)], segs=14, mats=["copper", "copper", "copper", "brass", "brass"])


def crane_hook(b):
    """Lower block, 3 m below the girders; origin of the node on the drum axis, scale y of the ropes at run time."""
    z = CR_H - 2.4
    for x, y in ((-.14, -.1), (.14, -.1), (-.14, .1), (.14, .1)):
        b.tube([(x, y, z), (x, y, CR_H + 1.1)], .014, segs=4, mat="iron", caps=(False, False))
    with b.at(T(0, 0, z - .1)):
        for y in (-.12, .12):
            with b.at(T(0, y, 0) @ R("X", 90)):
                b.prism([(-.24, .14), (-.20, -.22), (.20, -.22), (.24, .14), (.12, .22), (-.12, .22)], .03, mat="green", bevel=.005)
        b.cyl((0, -.09, .04), (0, .09, .04), .16, segs=16, mat="iron", bevel=.01)
        b.cyl((0, -.17, .04), (0, .17, .04), .045, segs=8, mat="brass", bevel=0)
    hook(b, (0, 0, z - .28), 1.9)


# ---------------------------------------------------------------- cargo bay
BX, BL, BH = 6.0, 15.0, 12.2            # half width, depth, height
OW, OH = 8.0, 10.6                      # gate opening: Bastion is 9 m high and about 6 m wide with its shield
BAY_RAMP = 116.0


def bay_room(b):
    rng = random.Random(9)
    # closed dark shell
    x, y0, y1, z0, z1 = BX + .25, -BL - .25, 0, -.25, BH + .5
    q = lambda P, flip: sheet(b, P, 2, 2, "dark", flip=flip)
    for s in (-1, 1):
        q(lambda u, v: V((s * x, lerp(y0, y1, u), lerp(z0, z1, v))), s < 0)
        q(lambda u, v: V((s * (BX + .06), lerp(y0, y1, u), lerp(0, BH, v))), s > 0)
    q(lambda u, v: V((lerp(-x, x, u), y0, lerp(z0, z1, v))), False)
    q(lambda u, v: V((lerp(-x, x, u), -BL - .06, lerp(0, BH, v))), True)
    q(lambda u, v: V((lerp(-x, x, u), lerp(y0, y1, v), z1)), False)
    q(lambda u, v: V((lerp(-x, x, u), lerp(y0, y1, v), BH + .06)), True)
    q(lambda u, v: V((lerp(-x, x, u), lerp(y0, y1, v), z0)), True)
    q(lambda u, v: V((lerp(-x, x, u), lerp(y0, y1, v), -.05)), False)
    h = OW / 2
    for a, c, za, zc in ((-x, -h, z0, z1), (h, x, z0, z1), (-h, h, z0, 0), (-h, h, OH, z1)):
        q(lambda u, v: V((lerp(a, c, u), y1, lerp(za, zc, v))), True)
        q(lambda u, v: V((lerp(a, c, u), y1 - .45, lerp(za, zc, v))), False)
    # timber floor with two iron tracks for the heavy feet
    n = 48
    for i in range(n):
        xx = -BX + 2 * BX / n * (i + .5)
        if 1.0 < abs(xx) < 2.2:
            continue
        c = rng.uniform(.3, .7) * BL
        for a, d in ((-BL, -BL + c), (-BL + c, 0)):
            board(b, T(xx, (a + d) / 2, -.03) @ R("Z", 90), d - a - .01, 2 * BX / n - .008, .06, "wood", faces="xXyYZ")
    for s in (-1, 1):
        for i in range(7):
            yy = -BL + BL / 7 * (i + .5)
            with b.at(T(s * 1.625, yy, -.05)):
                b.prism(rect(1.23, BL / 7 - .012, .03), .055, mat="iron", bevel=0, back=False)
                studs(b, [((sx * .53, t, .055), (0, 0, 1)) for sx in (-1, 1) for t in (-.9, -.3, .3, .9)], .04, "iron", segs=4)
                for t in (-.6, 0, .6):
                    board(b, T(0, t, .06), .8, .05, .02, "iron", faces="yYZ")
    # walls: riveted plates below, planks above, iron ribs with knees
    for s in (-1, 1):
        wall = lambda yy, zz, d=0.0: face((s * (BX - d), yy, zz), (-s, 0, 0))
        for i in range(5):
            yc = -BL + BL / 5 * (i + .5)
            with b.at(wall(yc, 1.55)):
                b.prism(rect(BL / 5 - .02, 3.1), .03, mat="green", bevel=0, back=False)
                studs(b, [((t, e, .03), (0, 0, 1)) for e in (-1.4, 1.4) for t in linspace(-1.1, 1.1, 6)], .035, "iron", segs=4)
            for k in range(20):
                yy = -BL + BL / 5 * i + BL / 100 * (k + .5)
                board(b, wall(yy, (3.2 + BH) / 2) @ R("Z", 90), BH - 3.2, .142, .05, "wood", faces="yYZ")
        for z in (3.15, 7.6):
            beam(b, (s * (BX - .10), -BL, z), (s * (BX - .10), -.45, z), .2, .26, "wood", faces="yYzZ")
        for yy in linspace(-BL + .3, -1.0, 6):
            beam(b, (s * (BX - .2), yy, 0), (s * (BX - .2), yy, BH), .30, .36, "iron", up=(1, 0, 0), faces="yYzZ")
            studs(b, [((s * (BX - .385), yy + d, z), (-s, 0, 0)) for d in (-.1, .1) for z in linspace(.5, BH - 2.2, 9)], .03, "iron", segs=4)
            pts = [V((s * (BX - 2.1 + 1.8 * math.sin(a)), yy, BH - 2.3 + 1.9 * math.cos(a))) for a in linspace(0, math.pi / 2, 5)]
            for p, r in zip(pts, pts[1:]):
                beam(b, p, r, .24, .18, "iron", up=(s, 0, 1), faces="yYzZ")
        pipe(b, [(s * (BX - .32), -BL + .1, 8.3), (s * (BX - .32), -.5, 8.3)], .11, "copper", segs=7, straight=True)
        for yy in (-12.7, -9.9, -7.1, -4.3):                 # lashing rings with chains
            with b.at(T(s * (BX - .8), yy, .02)):
                b.prism(rect(.3, .3, .05), .03, mat="iron", bevel=0, back=False)
                b.tube([(.10 * math.cos(a), 0, .10 + .10 * math.sin(a)) for a in (TAU * i / 8 for i in range(9))], .018, segs=4, mat="iron", caps=(False, False))
        lantern(b, (s * (BX - .75), -4.2, 4.6), .9, hang=True, arm=(s * (BX - .35), -4.2, 4.8))
        lantern(b, (s * (BX - .75), -9.6, 4.6), .9, hang=True, arm=(s * (BX - .35), -9.6, 4.8))
    for yy in linspace(-BL + .3, -1.0, 6):
        beam(b, (-BX, yy, BH - .2), (BX, yy, BH - .2), .30, .40, "iron", faces="yYz")
    for i in range(24):
        board(b, T(-BX + .25 + .5 * i, -BL / 2, BH + .03) @ R("Z", 90), BL, .485, .06, "wood", faces="yYz")
    # front wall with a door for the crew
    for i in range(48):
        xx = -BX + .25 * (i + .5)
        z = 2.35 if abs(xx) < .6 else 0
        board(b, face((xx, -BL, (z + BH) / 2), (0, 1, 0)) @ R("Z", 90), BH - z, .238, .05, "wood", faces="yYZ")
    with b.at(face((0, -BL + .01, 0), (0, 1, 0))):
        b.prism(rect(1.16, 2.3, 0, 0, 1.15), .05, mat="green", bevel=0, back=False)
        border(b, rect(1.4, 2.42, 0, 0, 1.21), .14, .14, "wood")
        studs(b, [((sx * .48, z, .05), (0, 0, 1)) for sx in (-1, 1) for z in linspace(.15, 2.15, 9)], .02, "iron")
        b.cyl((.36, 1.05, .12), (.36, 1.25, .12), .014, segs=6, mat="brass", bevel=0)
    for z in (4.6, 8.6):
        beam(b, (-BX, -BL + .12, z), (BX, -BL + .12, z), .24, .30, "wood", faces="yYzZ")
    # gate posts and lintel, green sheet with a brass edge
    for s in (-1, 1):
        beam(b, (s * (h + .28), -.5, 0), (s * (h + .28), -.5, OH), .22, .56, "green", up=(1, 0, 0), faces="yYzZ")
        beam(b, (s * (h + .02), -.38, 0), (s * (h + .02), -.38, OH), .78, .05, "brass", up=(1, 0, 0), faces="yYzZ")
        studs(b, [((s * (h + .28 + d), -.615, z), (0, -1, 0)) for d in (-.18, .18) for z in linspace(.4, OH - .3, 15)], .035, "iron", segs=4)
        # winch that lowers the ramp
        with b.at(T(s * (BX - .85), -1.9, 0)):
            for d in (-.34, .34):
                with b.at(T(0, d, 0)):
                    b.box((.62, .06, 1.0), mat="iron", bevel=.01, center=False, taper=(.55, 1))
            b.cyl((0, -.31, .78), (0, .31, .78), .22, segs=14, mat="iron", bevel=0)
            b.cyl((0, -.27, .78), (0, .27, .78), .25, segs=14, mat="canvas", bevel=0)
            gear(b, T(0, -.38, .78) @ R("X", 90), .40, 20, .05, 6, "brass")
            b.tube([(0, 0, 1.0), (s * .2, .9, OH + .3)], .02, segs=4, mat="iron", caps=(False, False))
        with b.at(T(s * (BX - .65), -1.0, OH + .3) @ R("Y", 90)):
            b.lathe([(.05, -.07), (.20, -.07), (.16, 0), (.20, .07), (.05, .07)], segs=14, mat="brass")
    beam(b, (-h - .56, -.5, OH + .28), (h + .56, -.5, OH + .28), .22, .56, "green", faces="xXyYzZ")
    studs(b, [((t, -.615, OH + .28 + d), (0, -1, 0)) for d in (-.18, .18) for t in linspace(-h, h, 15)], .035, "iron", segs=4)
    gear(b, T(0, -.62, OH + .85) @ R("X", 90), .55, 12, .10, 6, "brass")
    for yy in (-3.0, -7.5, -12.0):
        for s in (-1, 1):
            pendant(b, (s * 2.6, yy, BH), 1.5, .5)
    crate(b, T(-4.5, -13.6, 0) @ R("Z", 5), (1.5, 1.3, 1.3))
    crate(b, T(-4.6, -11.9, 0) @ R("Z", -8), (1.1, 1.1, 1.0), lvl=1)
    crate(b, T(-4.4, -13.5, 1.3) @ R("Z", -12), (.9, .8, .8), lvl=1)
    barrel(b, T(4.9, -13.9, 0), .40, 1.05)
    barrel(b, T(4.1, -14.2, 0), .40, 1.05, lvl=1)


def bay_ramp(b):
    """Closed = upright in the opening, walking side to the room."""
    L, W = OH - .08, OW - .08
    with b.at(face((0, -.05, .02), (0, -1, 0))):
        for i in range(3):
            x = -W / 2 + W / 3 * (i + .5)
            n = 30
            for k in range(n):
                board(b, T(x, L / n * (k + .5), -.05), W / 3 - .22, L / n - .012, .10, "wood", faces="xXyYZz")
        for i in range(4):
            x = lerp(-W / 2 + .11, W / 2 - .11, i / 3)
            board(b, T(x, L / 2, -.06) @ R("Z", 90), L, .22, .18, "iron", faces="xXyYZz")
            studs(b, [((x, y, .03), (0, 0, 1)) for y in linspace(.3, L - .3, 14)], .035, "iron", segs=4)
        for k in range(1, 11):
            board(b, T(0, L / 11 * k, .02), W - .9, .08, .05, "iron", faces="yYZ")
        for y in (.15, L * .36, L * .68, L - .15):
            board(b, T(0, y, -.17), W, .26, .14, "green", faces="xXyYz")
    for x in linspace(-W / 2 + .6, W / 2 - .6, 4):
        b.cyl((x - .35, 0, 0), (x + .35, 0, 0), .10, segs=10, mat="iron", bevel=0)


PROPS = {"workbench": workbench, "shelf": shelf, "crate_small": crate_small, "crate_large": crate_large, "crate_open": crate_open, "barrel": barrel_wood, "drum": drum,
         "pipe_rack": pipe_rack, "lamp_floor": lamp_floor, "banner": banner, "tool_cart": tool_cart, "anvil": anvil, "gears": gear_stack, "oil_cans": oil_cans,
         "chain_hoist": chain_hoist, "ladder": ladder_prop, "stool": stool, "blueprint_table": blueprint_table, "gas_bottles": gas_bottles, "rope_coil": rope_coil}
ASSETS = {"prop_" + n: Asset(build=f, budget=3300, ao=.3) for n, f in PROPS.items()}
ASSETS["prop_crane"] = Asset(nodes={
    "bridge": Node(crane_bridge),
    "trolley": Node(crane_trolley, pivot=(0, 0, CR_H + .81), parent="bridge"),
    "hook": Node(crane_hook, pivot=(0, 0, CR_H + 1.1), parent="trolley")}, budget=4500, ao=.4)
ASSETS["cargo_bay"] = Asset(nodes={"room": Node(bay_room), "ramp": Node(bay_ramp)}, budget=20000, ao=1.2)
