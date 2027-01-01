"""M2-SMELTER: side building of the works, 16 x 16 m, 15 m high, open at the front: an optional room with loot.

Run: blender/run.sh blender/build_assets.py -- mission2/smelter
It is put together from the walls of M2-FOUNDRY and the new pieces below; blender/mission2/layout.py writes the finished
building as game/assets/models/mission2/smelter.tscn (origin in the middle on the ground, portal towards -Y).
  foundry_wall_portal  wall 8 m with an open arch, 4.8 m wide, 9.3 m high (fits every wall of the kit, same origin)
  smelter_roof         roof over 16 x 16 m with trusses, skylight and vent; origin in the middle at the wall top (12 m)
  smelter_furnaces     three crucible furnaces under a hood with a flue; origin in the middle of the back, back at +Y
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset, Node
from foundry import OUT, IN, brick_wall, girder, pattress
from parts import (TAU, R, T, X, Y, Z, ang, arch, around, band, bar, box, cells, channel, facing, ibeam, keep, line, linspace, plate, sheet, soft_rock,
                   studs, tee, works)

PORTAL = (0, 4.8, 0.0, 6.9, 2.4, 14)


def portal_brick(b):
    """Same wall as the window module, cut down to the ground."""
    brick_wall(b, 8, ops=[PORTAL])
    low = []
    for p in b.pieces:           # the plinth and the sill would close the way
        v = p["v"]
        if v[:, 2].max() < 1.25 and v[:, 0].min() < -2.4 and v[:, 0].max() > 2.4:
            continue
        low.append(p)
    b.pieces[:] = low
    for s, y0, y1 in ((-1, -.66, -.2), (1, .2, .51)):
        for x0, x1 in ((-4, -2.4), (2.4, 4)):
            box(b, (x0, y0, 0), (x1, y1, 1.15), "limestone", .012, axis=0)
    box(b, (-2.4, -.6, -.2), (2.4, .45, .04), "limestone", axis=0)


def portal_iron(b):
    girder(b, 8)
    for s, y in ((-1, OUT), (1, IN)):
        for x in (-3.0, 3.0):
            pattress(b, (x, y, 9.6), s, .24)
    for x in (-2.38, 2.38):      # iron fender against wagon wheels
        s = 1 if x > 0 else -1
        bar(b, (x, -.15, 0), (x, -.15, 2.2), .05, 1.0, "iron", up=Y)
    channel(b, (-3.4, -.50, 9.75), (3.4, -.50, 9.75), .1, .22, "iron", .016, out=(0, -1, 0))     # rail of a lost sliding door


SL, H = 3.0 / 8, 3.0


def roof(b):
    up = lambda s: V((0, s * SL, 1)).normalized()
    for x in (-4, 0, 4):         # three light trusses
        tee(b, (x, -7.9, .05), (x, 7.9, .05), .16, .12, "iron", .014, up=-Z)
        for s in (-1, 1):
            tee(b, (x, s * 7.9, .12), (x, 0, H - .1), .16, .12, "iron", .014, caps=False)
            for y in (2.7, 5.3):
                z = H - SL * y - .15
                tee(b, (x, s * y, .1), (x, s * y, z), .09, .06, "iron", .010, up=X, caps=False)
                bar(b, (x, s * y, z), (x, s * (y - 2.65), .12), .012, .07, "iron", up=Z, caps=False)
        bar(b, (x, 0, .1), (x, 0, H - .2), .08, .08, caps=False)
    for s in (-1, 1):
        n = up(s)
        p, q = V((0, s * 8.7, H - SL * 8.7 + .16)), V((0, s * .9, H - SL * .9 + .16))
        for i in range(10):
            x = -7.38 + 1.64 * i
            if i in (4, 5) and s < 0:                # broken skylight: glass and bars
                a, c = p.lerp(q, .25), p.lerp(q, .8)
                bar(b, p + X * x, a + X * x, 1.64, .05, "iron", up=n)
                bar(b, c + X * x, q + X * x, 1.64, .05, "iron", up=n)
                m = [V((x + k, *(a if j else c)[1:])) for j, k in ((1, -.82), (1, .82), (0, .82), (0, -.82))]
                b.add(m, [[0, 1, 2, 3]], "glass")
                for k in (-.4, 0, .4):
                    bar(b, a + X * (x + k), c + X * (x + k), .03, .06, up=n, caps=False)
                continue
            bar(b, p + X * x, q + X * x, 1.64, .05, "rust" if (i * 7 + s) % 11 == 0 else "iron", up=n)
            bar(b, p + X * (x + .8) + n * .05, q + X * (x + .8) + n * .05, .04, .05, up=n, caps=False)
        for y in (1.6, 4.0, 6.4):
            channel(b, (-8.1, s * y, H - SL * y + .02), (8.1, s * y, H - SL * y + .02), .07, .16, "iron", .012, out=(0, s, 0), caps=True)
        b.add([V((-8.2, s * .8, H + .1)), V((8.2, s * .8, H + .1)), V((8.2, s * .8, H + .55)), V((-8.2, s * .8, H + .55))], [[0, 1, 2, 3][::-s]], "dark")
        bar(b, (0, s * 1.15, H + .5), (0, 0, H + .95), 16.4, .05, "iron", up=V((0, s * .4, 1)))      # vent cap
        for x in (-8, 8):        # boarded gables
            k = 1 if x > 0 else -1
            for f in (k, -k):
                pts = [(0, 0), (s * 8.0, 0), (0, H)] if s > 0 else [(s * 8.0, 0), (0, 0), (0, H)]
                sheet(b, facing((x + f * .05, 0, 0), (f, 0, 0)), [[(f * y, z) for y, z in pts][::f]], "iron")
            for y in range(1, 8):
                bar(b, (x + k * .06, s * y, .02), (x + k * .06, s * y, H - SL * y), .05, .05, up=X, caps=False)
    for x in (-8, 8):
        channel(b, (x, -8.3, .08), (x, 8.3, .08), .08, .18, "iron", .014, out=(1 if x > 0 else -1, 0, 0))


def furnace_brick(b):
    box(b, (-4.5, -1.4, 0), (4.5, 1.0, .25), "limestone", .012, axis=0)
    for x in (-3, 0, 3):
        for s in (-1, 1):
            box(b, (x + s * .95 - .35, -1.1, .25), (x + s * .95 + .35, 1.0, 2.0), "brick", axis=2)
        box(b, (x - .6, .4, .25), (x + .6, 1.0, 2.0), "brick", axis=2)
        box(b, (x - .6, -1.1, 1.45), (x + .6, .4, 2.0), "brick", axis=0)
        box(b, (x - .6, -1.1, .25), (x + .6, .4, .75), "brick", axis=0)
    box(b, (-4.4, -1.2, 2.0), (4.4, 1.0, 2.14), "limestone", .012, axis=0)
    box(b, (-.75, .1, 2.14), (.75, 1.0, 12.0), "brick", axis=2)
    for z in (5.5, 9.0):
        box(b, (-.85, .0, z), (.85, 1.0, z + .2), "limestone", axis=0)


def furnace_iron(b):
    for x in (-3, 0, 3):
        for y in (-1.12,):       # cast door frame with a lifting door half open
            for s in (-1, 1):
                box(b, (x + s * .66 - .07, y - .05, .7), (x + s * .66 + .07, y + .03, 2.0), "iron", axis=2)
            box(b, (x - .73, y - .05, 1.42), (x + .73, y + .03, 1.56), "iron", axis=0)
            box(b, (x - .58, y - .03, 1.12), (x + .58, y + .02, 1.60), "iron", axis=0)
            studs(b, [((x + dx, y - .05, z), (0, -1, 0)) for dx in (-.66, .66) for z in (.85, 1.2, 1.8)], .03)
        sheet(b, facing((x, -.25, 0), (0, -1, 0)), [[(-.6, .78), (.6, .78), (.6, 1.2), (-.6, 1.2)]], "heat")
        soft_rock(b, [(x - .4 + .2 * i, -.45 - .12 * (i % 2), .80) for i in range(5)], .13, x + 9, "dark", glow="heat", glow_share=.45)
        for z in (.55, 1.75):    # buckstays
            bar(b, (x - 1.3, -1.14, z), (x + 1.3, -1.14, z), .05, .10, caps=True)
    for x in (-4.3, -1.5, 1.5, 4.3):
        ibeam(b, (x, -1.2, .25), (x, -1.2, 2.3), .12, .14, "iron", .014, up=Y)
    # hood
    o = [(-4.3, -1.3, 2.9), (4.3, -1.3, 2.9), (4.3, .95, 2.9), (-4.3, .95, 2.9), (-.8, -.1, 4.4), (.8, -.1, 4.4), (.8, .95, 4.4), (-.8, .95, 4.4)]
    f = [[0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7]]
    b.add(o, f, "rust", smooth=10)
    b.add([V(p) - Z * .03 for p in o], [q[::-1] for q in f], "iron", smooth=10)
    for p, q in zip(o[:4], o[1:4]):
        bar(b, p, q, .05, .12, caps=False)
    for x in (-4.25, 4.25):
        bar(b, (x, -1.25, 2.1), (x, -1.25, 2.9), .07, .07, caps=False)
    for i, x in enumerate((-3.6, -2.2, 2.4)):        # crucibles waiting on the floor
        with b.at(T(x, -2.3 - .3 * (i % 2), 0)):
            b.lathe([(.18, 0), (.30, .35), (.27, .62), (.23, .62), (.24, .4), (0, .3)], segs=10, mat="rust" if i else "dark", caps=(True, False), smooth=30)


ASSETS = {
    "foundry_wall_portal": Asset(nodes={"masonry": Node(portal_brick, material="env.works_brick", near=("iron",)), "iron": Node(portal_iron, near=("masonry",))}, size=(8, None, 12), ao=1.1),
    "smelter_roof": Asset(nodes={"iron": Node(keep(roof, False)), "glass": Node(keep(roof, True), material="window_glass")}, ao=.8),
    "smelter_furnaces": Asset(nodes={"masonry": Node(furnace_brick, material="env.works_brick", near=("iron",)), "iron": Node(furnace_iron, near=("masonry",))}, ao=.7),
}
works(ASSETS)
