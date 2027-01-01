"""M3-FORTRESS bridges: span, end, pylon and the ramp up to the finale platform.

Run: blender/run.sh blender/build_assets.py -- mission3/bridge [asset ...]

  bridge_span      21 m long (Y), 10 m wide (X), origin in the middle of the walkway at its surface (z = 0).
                   Two riveted plate girders 1.65 m deep, cross joists, lateral bracing, guard rails, four lamps.
                   Covers the 19 to 20 m gaps of the mission and lies 0.5 to 1 m onto each platform edge.
  bridge_end       20 m with a stone pier at its -Y end (from 16 m below up to the walkway) and the girder span
                   to +Y. Origin as bridge_span, pier foot at -Y.
  bridge_pylon     support hanging under the middle of a span: braced steel legs, 15 m high below z = 0.
  bridge_approach  causeway 55 m long, 18 m wide, rising 8 m from -Y (z = 0) to +Y (z = 8); stone balustrade
                   kerbs, guard rails, traction cleats, plate girders under, two stone piers.
  bridge_span_lod1 far version of the span: plain bars, no rivets.
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from common import (TAU, X, Y, Z, R, T, SLATE, PAVE, KERB, ang, bar, block8, box, cells, chain, facing, flange, hatch, ibeam, kerb_run, line, linspace, pave, plate, slabs, ashlar_box, rail,
                    small_lamp, strips, studs, tee, torus)


def slab(s, L, W, mat=SLATE, strips_x=(), strips_y=()):
    nx, ny = max(2, round(W / 3.5)), max(2, round(L / 3.5))
    slabs(s, -W / 2, -1.5, -L / 2, L / 2, 0.0, mat, 1.0, 90, 1, ny, lambda x, y: .9 if x > -2 else .2)
    slabs(s, -1.5, 1.5, -L / 2, L / 2, 0.0, mat, 1.45, 0, 2, ny, lambda x, y: 1.0)
    slabs(s, 1.5, W / 2, -L / 2, L / 2, 0.0, mat, 1.0, 90, 1, ny, lambda x, y: .9 if x < 2 else .2)
    if strips_x or strips_y:
        strips(s, -W / 2 + .3, W / 2 - .3, -L / 2 + .3, L / 2 - .3, 0.0, "brass", .07, strips_x, strips_y, .010)


def plate_girder(m, x, y0, y1, z_top, depth, w=.5, t=.045, mat="iron", stiff=3.4, rivet_pitch=1.0, ribs=True, sides=(-1, 1)):
    """Vertical plate girder in the plane x = const, flange w, running from y0 to y1, top at z_top."""
    zt, zb = z_top - .02, z_top - depth
    box(m, (x - t, y0, zb + .04), (x + t, y1, zt - .04), mat, .010, axis=1)
    box(m, (x - w / 2, y0, zt - .05), (x + w / 2, y1, zt + .025), mat, .012, axis=1)        # top flange
    box(m, (x - w / 2 - .03, y0, zb - .03), (x + w / 2 + .03, y1, zb + .05), mat, .012, axis=1)  # bottom flange
    if ribs:
        n = max(1, round((y1 - y0) / stiff))
        for i in range(n + 1):
            y = y0 + .15 + (y1 - y0 - .3) * i / n
            for sx in sides:
                # stiffener angles on the web faces
                ang(m, (x + sx * (t + .012), y, zb + .07), (x + sx * (t + .012), y, zt - .07), .11, (0, 1, 0), (0, 0, 1), mat, .014)
        k = max(2, round((y1 - y0) / rivet_pitch))
        for sx in sides:
            for z in (zb + .17, zt - .17):
                studs(m, [((x + sx * (t + .012), y0 + (i + .5) * (y1 - y0) / k, z), (sx, 0, 0)) for i in range(k)], .03, "steel", 3)
    return zb


def cross_joists(m, xs, y0, y1, z, w=.26, h=.48, pitch=2.5, mat="iron", caps=False):
    n = max(1, round((y1 - y0) / pitch))
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        ibeam(m, (min(xs), y, z), (max(xs), y, z), w, h, mat, .035, up=Z, caps=caps)


def lateral(m, xs, ys, z, mat="iron", w=.10, t=.024, cross=False):
    """Flat-bar bracing in the horizontal plane between two girders."""
    for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
        for s in (-1, 1):
            if i % 2 or cross:
                bar(m, (s * xs[0], y0, z + .012 * s), (-s * xs[1], y1, z + .012 * s), t, w, mat, up=Z, caps=False)
            else:
                bar(m, (s * xs[1], y0, z + .012 * s), (-s * xs[0], y1, z + .012 * s), t, w, mat, up=Z, caps=False)


# ---------------------------------------------------------------- span
def span(lod=False):
    L, W = 21.0, 10.0
    half = L / 2

    def stone(s):
        slab(s, L, W, SLATE, strips_x=(-1.5, 1.5), strips_y=(-7.0, -3.5, 0.0, 3.5, 7.0))

    def metal(m):
        # deck slab edge and steel nosing, brass bead on the outside
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 4.62, sx * W / 2))
            box(m, (x0, -half, -.26), (x1, half, .01), "iron", .012, axis=1)
            box(m, (min(sx * 4.97, sx * 5.06), -half, -.08), (max(sx * 4.97, sx * 5.06), half, .06), "brass", .012, axis=1)
            box(m, (min(sx * 4.60, sx * 4.72), -half, 0.0), (max(sx * 4.60, sx * 4.72), half, .03), "steel", .006, axis=1)
        # two plate girders
        for sx in (-1, 1):
            plate_girder(m, sx * 4.58, -half, half, 0.0, 1.65, .52, ribs=not lod, rivet_pitch=1.3 if not lod else 99, sides=(sx,) if not lod else ())
            if not lod:
                # brass plate on the outer face with the builder's mark
                plate(m, facing((sx * 4.645, 0, -.62), (sx, 0, 0)), 1.6, .52, .02, .006, "brass", back=True)
        # cross joists under the slab
        cross_joists(m, (-4.4, 4.4), -half + .3, half - .3, -.44, .24, .44, 2.6 if not lod else 3.5)
        # bottom lateral bracing
        ys = linspace(-half + .5, half - .5, 9)
        if not lod:
            lateral(m, (4.1, 4.1), ys, -1.58)
            # portal frames at both ends between the girders, clear of the walkway
            for y in (-half + .35, half - .35):
                bar(m, (-4.3, y, -1.2), (4.3, y, -1.2), .16, .16, "iron", caps=False)
        # guard rails on the steel edge
        for sx in (-1, 1):
            rail(m, (sx * 4.8, -half + .12, .01), (sx * 4.8, half - .12, .01), 1.15, 5.2 if lod else 3.45, (True, True), not lod, "iron", "steel", "iron", w=.14 if lod else .09)
            if not lod:
                # warm lamps on the second and sixth post
                for y in (-3.42, 3.42):
                    with m.at(T(sx * 4.8, y, 1.17)):
                        m.lathe([(.05, 0), (.09, .10), (.16, .18), (.24, .22), (.2, .27)], segs=6, mat="iron", caps=(True, False), smooth=30)
                    small_lamp(m, (sx * 4.8, y, 1.46), .24, down=True)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


# ---------------------------------------------------------------- end with stone pier
def bridge_end():
    L, W = 20.0, 10.0
    half = L / 2
    PY0, PY1 = -half, -5.2

    def stone(s):
        slab(s, L, W, SLATE, strips_x=(-1.5, 1.5), strips_y=(-2.6, 1.2, 5.0))
        # pier: foot below, battered shaft, corbel and cap; its top is a landing of cut stone flush with the deck
        z_cap = -1.10
        ashlar_box(s, -4.2, 4.2, PY0 + .1, PY1 - .2, -13.5, z_cap - .5, batter=.55, top=None)
        for z, e in ((-13.5, .75), (-7.2, .42)):                                # footing course and string course
            box(s, (-4.2 - e - .2, PY0 - e, z - .3), (4.2 + e + .2, PY1 - .2 + e, z + .3), KERB, .03, axis=0)
        s.add([(x, y, -13.8) for x, y in ((-4.9, PY0 - .6), (4.9, PY0 - .6), (4.9, PY1 + .5), (-4.9, PY1 + .5))]
              + [(x, y, -19.5) for x, y in ((-2.2, PY0 - 2.4), (2.2, PY0 - 2.4), (2.2, PY0 - 1.0), (-2.2, PY0 - 1.0))],
              [[0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0], [7, 6, 5, 4]], PAVE, smooth=10)      # corbelled back to the rock
        box(s, (-4.65, PY0 - .1, z_cap - .5), (4.65, PY1 + .05, z_cap), KERB, .03, axis=0)
        box(s, (-4.95, PY0 - .2, z_cap), (4.95, PY1 + .12, -.10), KERB, .04, axis=0)
        pave(s, -4.62, 4.62, PY0 - .05, PY1 - .30, 0.0, SLATE, 3, 2)

    def metal(m):
        # slab edges either side
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 4.62, sx * W / 2))
            box(m, (x0, -half, -.26), (x1, half, .01), "iron", .012, axis=1)
            box(m, (min(sx * 4.97, sx * 5.06), -half, -.08), (max(sx * 4.97, sx * 5.06), half, .06), "brass", .012, axis=1)
            box(m, (min(sx * 4.60, sx * 4.72), -half, 0.0), (max(sx * 4.60, sx * 4.72), half, .03), "steel", .006, axis=1)
        # girders: from the pier face to the +Y end; on the pier the ends sit on cast shoes
        for sx in (-1, 1):
            plate_girder(m, sx * 4.58, PY1 - .1, half, 0.0, 1.65, .52)
            box(m, (sx * 4.58 - .62, PY1 - .35, -1.95), (sx * 4.58 + .62, PY1 + .75, -1.62), "iron", .02, axis=1)
            studs(m, [((sx * 4.58 + k * .42, PY1 + .2, -1.62), (0, 0, 1)) for k in (-1, 1)], .05, "steel", 5)
            # cast brass ring on the girder end at the pier, a tie point
            with m.at(facing((sx * 5.2, PY1 + .3, -0.9), (sx, 0, 0))):
                torus(m, T(0, 0, 0), .44, .07, 10, 4, "brass")
        cross_joists(m, (-4.4, 4.4), PY1 - .2, half - .3, -.44, .24, .44, 2.6)
        ys = linspace(PY1 + .2, half - .4, 6)
        lateral(m, (4.1, 4.1), ys, -1.58)
        # guard rails: on the pier and over the span
        for sx in (-1, 1):
            rail(m, (sx * 4.8, -half + .15, .01), (sx * 4.8, half - .12, .01), 1.15, 4.6, (True, True), True, "iron", "steel", "iron")
            for y in (-6.6, 2.2):
                with m.at(T(sx * 4.8, y, 1.17)):
                    m.lathe([(.05, 0), (.09, .10), (.16, .18), (.24, .22), (.2, .27)], segs=6, mat="iron", caps=(True, False), smooth=30)
                small_lamp(m, (sx * 4.8, y, 1.46), .24, down=True)
        # chain and a lamp under the corbel
        chain(m, (-2.4, PY1 + .2, -1.0), (-2.4, PY1 + .2, -4.4), .68, .15, .04, "iron")
        with m.at(T(-2.4, PY1 + .2, -1.0)):
            m.lathe([(.16, -.22), (.3, -.16), (.22, -.1), (.12, 0)], segs=8, mat="iron", caps=(False, True), smooth=30)
        small_lamp(m, (-2.4, PY1 + .2, -1.22), .28, down=True)
        # brass bands around the stone cap
        box(m, (-4.98, PY0 - .22, -0.30), (4.98, PY0 - .12, -0.14), "brass", .012, axis=0)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


# ---------------------------------------------------------------- pylon under a span
def bridge_pylon():
    """Hangs under the middle of a 21 m span: origin at deck centre, top frame at z = -1.7."""
    def metal(m):
        top, foot = -1.7, -16.0
        # four raking box legs, from 3.6 x 2.4 at the top to 0.9 x 0.7 at the foot
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = V((sx * 3.4, sy * 2.2, top))
                q = V((sx * .8, sy * .7, foot))
                bar(m, p, q, .42, .42, "iron", .025, up=(1, 0, 0), caps=True)
                studs(m, line(p + V((sx * .21, 0, 0)), q + V((sx * .21, 0, 0)), (sx, 0, 0), 1.4), .036, "steel", 3)
        # horizontal frames at three levels with X bracing on the four faces
        levels = [top - .1, top - 4.6, top - 9.0, foot + .4]
        def corner(i, z):
            t = (top - z) / (top - foot)
            sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
            return V((sx * (3.4 + (.8 - 3.4) * t), sy * (2.2 + (.7 - 2.2) * t), z))
        for f in range(4):
            for z0, z1 in zip(levels, levels[1:]):
                a0, c0, a1, c1 = corner(f, z0), corner(f + 1, z0), corner(f, z1), corner(f + 1, z1)
                n = ((a0 + c0) / 2)
                n.z = 0
                n = n.normalized()
                bar(m, a1, c1, .16, .14, "iron", up=n, caps=False)
                bar(m, a0.lerp(c0, .03), c1.lerp(a1, .06), .12, .08, "iron", up=n, caps=False)
                bar(m, c0.lerp(a0, .03), a1.lerp(c1, .06), .12, .08, "iron", up=n, caps=False)
        # cap frame that clasps the two girders and the cross joist
        for sx in (-1, 1):
            box(m, (sx * 4.58 - .42, -1.15, top - .12), (sx * 4.58 + .42, 1.15, top + .08), "iron", .02, axis=1)
            box(m, (sx * 4.58 - .62, -.22, top - 1.0), (sx * 4.58 + .62, .22, top + .3), "iron", .02, axis=2)
        box(m, (-4.6, -.24, top - .55), (4.6, .24, top - .12), "iron", .02, axis=0)
        # the span is a trussed beam: tie rods run from the foot of the post to both ends of the girders
        for sx in (-1, 1):
            for sy in (-1, 1):
                p, q = V((sx * .7, sy * .6, foot + .9)), V((sx * 4.58, sy * 10.1, -1.75))
                m.tube([p, q], .085, segs=5, mat="steel", caps=(False, False))
                t, d = p.lerp(q, .72), (q - p).normalized()
                m.tube([t - d * .5, t - d * .38, t + d * .38, t + d * .5], .15, segs=5, mat="brass", caps=(True, True))
                box(m, (q.x - .3, q.y - .35, q.z - .3), (q.x + .3, q.y + .35, q.z + .25), "iron", 0.0, axis=1)
        # foot: cast shoe, brass collar, warm lamp and a long chain with a ring
        with m.at(T(0, 0, foot + .4)):
            m.lathe([(1.25, 0), (1.25, .22), (1.05, .34), (.7, .42)], segs=12, mat="iron", caps=(True, False), smooth=30)
            m.lathe([(1.3, .10), (1.3, .26), (1.22, .28)], segs=12, mat="brass", caps=(False, False), smooth=30)
        with m.at(T(0, 0, foot + .0)):
            m.lathe([(.16, -.34), (.36, -.26), (.3, -.14), (.12, 0)], segs=8, mat="iron", caps=(False, True), smooth=30)
        small_lamp(m, (0, 0, foot - .26), .34, down=True)
        chain(m, (0, 0, foot + .02), (0, 0, foot - 4.6), .74, .16, .045, "iron")
        with m.at(T(0, 0, foot - 4.6)):
            torus(m, T(0, 0, -.32), .44, .09, 14, 6, "brass")
    return {"metal": Node(metal)}


# ---------------------------------------------------------------- approach (sloped causeway)
def bridge_approach():
    """55 m long, 18 m wide; top from z = 0 at y = -27.5 to z = 8 at y = +27.5."""
    L, W, RISE = 55.0, 18.0, 8.0
    half = L / 2
    sl = RISE / L

    def zt(y):
        return RISE * (y + half) / L

    def stone(s):
        # paved ramp: worn middle lane, side lanes in another bond
        for x0, x1, unit, rot in ((-W / 2 + 1.25, -4.2, 1.1, 90), (-4.2, 4.2, 1.7, 90), (4.2, W / 2 - 1.25, 1.1, 90)):
            slabs(s, x0, x1, -half, half, 0, SLATE, unit, rot, 2 if x0 == -4.2 else 1, 11, (lambda x, y: 1 - .5 * (abs(x) / 4.2) ** 2) if x0 == -4.2 else None,
                  lambda x, y: zt(y))
        for sx in (-1, 1):
            # stone balustrade kerb: blocks stepped along the slope, 0.9 m high
            nb = 14
            for i in range(nb):
                y0, y1 = -half + i * L / nb, -half + (i + 1) * L / nb
                za, zb = zt(y0), zt(y1)
                x0, x1 = sorted((sx * (W / 2 - 1.25), sx * (W / 2 - .05)))
                # wedge block following the ramp: bottom at slope, top parallel
                p = [(x0, y0 + .02, za - .12), (x1, y0 + .02, za - .12), (x1, y1 - .02, zb - .12), (x0, y1 - .02, zb - .12),
                     (x0, y0 + .02, za + .82), (x1, y0 + .02, za + .82), (x1, y1 - .02, zb + .82), (x0, y1 - .02, zb + .82)]
                block8(s, p, KERB, 15)
        # one stone pier in the middle; it stands on a small rock island (keel_c in the layout, top at z = -13)
        ztop = zt(0) - 2.1
        ashlar_box(s, -W / 2 + 1.0, W / 2 - 1.0, -2.0, 2.0, -13.6, ztop - 1.3, batter=.9, top=None)
        box(s, (-W / 2 + .3, -2.5, ztop - 1.3), (W / 2 - .3, 2.5, ztop - .6), KERB, .04, axis=0)
        box(s, (-W / 2 - .1, -3.0, ztop - .6), (W / 2 + .1, 3.0, ztop), KERB, .04, axis=0)
        box(s, (-W / 2 - .5, -3.6, -13.8), (W / 2 + .5, 3.6, -12.3), KERB, .04, axis=0)
        for sx in (-1, 0, 1):                                                   # cutwaters
            for sy in (-1, 1):
                x, y0, y1 = sx * 6.2, sy * 2.0, sy * 3.1
                v = [(x - 1.0, y0 + sy * .8, -12.4), (x + 1.0, y0 + sy * .8, -12.4), (x + .8, y1 + sy * .4, -12.4), (x - .8, y1 + sy * .4, -12.4),
                     (x - 1.0, y0, ztop - 3.4), (x + 1.0, y0, ztop - 3.4), (x + .8, y0 + sy * .1, ztop - 4.4), (x - .8, y0 + sy * .1, ztop - 4.4)]
                f = [[3, 2, 6, 7], [7, 6, 5, 4], [0, 3, 7, 4], [2, 1, 5, 6]]
                s.add(v, f if sy > 0 else [q[::-1] for q in f], PAVE, smooth=10)

    def metal(m):
        # deck edges, girders and the ramp plate under the paving
        for sx in (-1, 1):
            xo, xi = sx * (W / 2 - .02), sx * (W / 2 - 1.25)
            for i in range(11):
                y0, y1 = -half + i * L / 11, -half + (i + 1) * L / 11
                za, zb = zt(y0), zt(y1)
                xa, xb = min(xo, xi), max(xo, xi)
                p = [(xa, y0, za - .30), (xb, y0, za - .30), (xb, y1, zb - .30), (xa, y1, zb - .30),
                     (xa, y0, za + .02), (xb, y0, za + .02), (xb, y1, zb + .02), (xa, y1, zb + .02)]
                block8(m, p, "iron", 10)
                # brass bead on the outer face
                x = sx * (W / 2 + .02)
                q = [V((x, y0, za - .20)), V((x, y1, zb - .20)), V((x, y1, zb - .06)), V((x, y0, za - .06))]
                m.add(q, [[0, 1, 2, 3][::sx]], "brass", smooth=10)
        # ramp plate (soffit) and two plate girders raking with the slope, plus mid joists and braces
        for i in range(11):
            y0, y1 = -half + i * L / 11, -half + (i + 1) * L / 11
            za, zb = zt(y0), zt(y1)
            x0, x1 = -W / 2 + 1.25, W / 2 - 1.25
            m.add([V((x0, y0, za - .30)), V((x1, y0, za - .30)), V((x1, y1, zb - .30)), V((x0, y1, zb - .30))][::-1], [[0, 1, 2, 3]], "gun", smooth=10)
        for sx in (-1, 1):
            for i in range(0, 11, 2):
                y0, y1 = -half + i * L / 11, -half + min(i + 2, 11) * L / 11
                za, zb = zt(y0) - .30, zt(y1) - .30
                # plate girder as flat web below the slope
                x = sx * (W / 2 - 2.2)
                m.add([V((x - .025, y0, za)), V((x - .025, y1, zb)), V((x - .025, y1, zb - 1.5)), V((x - .025, y0, za - 1.5)),
                       V((x + .025, y0, za)), V((x + .025, y1, zb)), V((x + .025, y1, zb - 1.5)), V((x + .025, y0, za - 1.5))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2], [7, 4, 0, 3]], "iron", smooth=10)
                bar(m, (x, y0, za - 1.48), (x, y1, zb - 1.48), .46, .06, "iron", caps=False)
                bar(m, (x, y0, za + .0), (x, y1, zb + .0), .46, .06, "iron", caps=False)
        # traction cleats across the ramp every 2.75 m
        for i in range(1, 8):
            y = -half + i * L / 8
            z = zt(y)
            bar(m, (-W / 2 + 1.45, y, z + .015), (W / 2 - 1.45, y, z + .015), .12, .04, "steel", .01, caps=False)
        # guard rail on each balustrade
        for sx in (-1, 1):
            x = sx * (W / 2 - .65)
            post_at = []
            nb = 7
            pts = [V((x, -half + i * L / nb, zt(-half + i * L / nb) + .82)) for i in range(nb + 1)]
            for a, c in zip(pts, pts[1:]):
                m.tube([a + Z * 1.05, c + Z * 1.05], .032, segs=5, mat="steel", caps=(False, False))
                m.tube([a + Z * .56, c + Z * .56], .023, segs=4, mat="iron", caps=(False, False))
                bar(m, a + Z * .09, c + Z * .09, .012, .17, "iron", caps=False)
            for i in range(nb + 1):
                p = pts[i]
                bar(m, (p.x, p.y, p.z), (p.x, p.y, p.z + 1.0), .10, .10, "iron", .012, up=(0, 1, 0))
                with m.at(T(p.x, p.y, p.z + 1.0)):
                    m.lathe([(.09, 0), (.08, .07), (0, .15)], segs=4, mat="brass", caps=(False, False), smooth=40)
        # lamps at the piers and chains under the soffit
        for y in (-3.4, 3.4):
            z = zt(y) - 1.9
            for sx in (-1, 1):
                with m.at(T(sx * (W / 2 - 2.2), y, z - 1.6)):
                    m.lathe([(.16, -.34), (.34, -.26), (.26, -.14), (.12, 0)], segs=8, mat="iron", caps=(False, True), smooth=30)
                small_lamp(m, (sx * (W / 2 - 2.2), y, z - 1.86), .3, down=True)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


# ---------------------------------------------------------------- ramp (climbs 6 m)
def bridge_ramp():
    """21.5 m gap bridge that climbs 6 m: origin middle of the gap at the low end's level, top z = 0 at y = -11,
    z = 6 at y = +11. Sloped walkway with steel cleats, raking plate girders and rails that follow the slope."""
    L, W, RISE = 22.0, 10.0, 6.0
    half = L / 2
    sl = RISE / L

    def zt(y):
        return RISE * (y + half) / L

    def stone(s):
        slabs(s, -4.6, 4.6, -half, half, 0, SLATE, 1.2, 90, 3, 7, lambda x, y: 1 - .6 * (x / 4.6) ** 2, lambda x, y: zt(y))
        strips(s, -4.4, 4.4, -half + .4, half - .4, 0.0, "brass", .07, [-1.5, 1.5], [], .010)
        # raising the strips to the slope: replace by slope-following cleats in metal

    def metal(m):
        # edge beams along the slope
        for sx in (-1, 1):
            xa, xb = sorted((sx * 4.62, sx * 5.0))
            for i in range(8):
                y0, y1 = -half + i * L / 8, -half + (i + 1) * L / 8
                p = [(xa, y0, zt(y0) - .26), (xb, y0, zt(y0) - .26), (xb, y1, zt(y1) - .26), (xa, y1, zt(y1) - .26),
                     (xa, y0, zt(y0) + .01), (xb, y0, zt(y0) + .01), (xb, y1, zt(y1) + .01), (xa, y1, zt(y1) + .01)]
                block8(m, p, "iron", 10)
            # brass bead on the outer face
            n = 8
            pts = []
            for i in range(n + 1):
                y = -half + i * L / n
                pts.append((sx * 5.04, y, zt(y)))
            for a, c in zip(pts, pts[1:]):
                bar(m, (sx * 5.04, a[1], a[2] - .13), (sx * 5.04, c[1], c[2] - .13), .04, .14, "brass", 0.0, up=(1, 0, 0), caps=False)
            # steel nosing on the deck edge
            for a, c in zip(pts[::2], pts[1::2]):
                bar(m, (sx * 4.66, a[1], a[2] + .01), (sx * 4.66, c[1], c[2] + .01), .14, .03, "steel", 0.0, up=Z, caps=False)
        # raking plate girders under the walkway, 1.5 m deep, at x = +-4.58
        for sx in (-1, 1):
            x = sx * 4.58
            for i in range(0, 8, 2):
                y0, y1 = -half + i * L / 8, -half + min(i + 2, 8) * L / 8
                za, zb = zt(y0) - .02, zt(y1) - .02
                m.add([V((x - .025, y0, za)), V((x - .025, y1, zb)), V((x - .025, y1, zb - 1.55)), V((x - .025, y0, za - 1.55)),
                       V((x + .025, y0, za)), V((x + .025, y1, zb)), V((x + .025, y1, zb - 1.55)), V((x + .025, y0, za - 1.55))],
                      [[0, 1, 2, 3], [7, 6, 5, 4], [4, 5, 1, 0], [5, 6, 2, 1], [6, 7, 3, 2], [7, 4, 0, 3]], "iron", smooth=10)
                bar(m, (x, y0, za - 1.52), (x, y1, zb - 1.52), .5, .07, "iron", 0.0, caps=False)
                bar(m, (x, y0, za - .02), (x, y1, zb - .02), .5, .07, "iron", 0.0, caps=False)
                if not i % 4:
                    bar(m, (x + sx * .03, y0, za - .1), (x + sx * .03, y0, za - 1.45), .12, .12, "iron", up=(0, 1, 0), caps=False)
        # soffit of the slab as quads
        for i in range(8):
            y0, y1 = -half + i * L / 8, -half + (i + 1) * L / 8
            za, zb = zt(y0), zt(y1)
            m.add([V((-4.62, y0, za - .26)), V((-4.62, y1, zb - .26)), V((4.62, y1, zb - .26)), V((4.62, y0, za - .26))], [[0, 1, 2, 3]], "gun", smooth=10)
        for i in range(9):
            y = -half + i * L / 8
            ibeam(m, (-4.4, y, zt(y) - .5), (4.4, y, zt(y) - .5), .24, .44, "iron", .03, up=Z, caps=False)
        # traction cleats across the walkway every 1.0 m so that the climb reads
        for i in range(1, 16):
            y = -half + i * L / 16
            bar(m, (-4.5, y, zt(y) + .025), (4.5, y, zt(y) + .025), .09, .05, "steel", 0.0, up=Z, caps=False)
        # guard rails following the slope
        for sx in (-1, 1):
            x = sx * 4.8
            nb = 6
            pts = [V((x, -half + i * L / nb, zt(-half + i * L / nb) + .01)) for i in range(nb + 1)]
            for a, c in zip(pts, pts[1:]):
                m.tube([a + Z * 1.15, c + Z * 1.15], .028, segs=5, mat="steel", caps=(False, False))
                m.tube([a + Z * .61, c + Z * .61], .020, segs=4, mat="iron", caps=(False, False))
                bar(m, a + Z * .09, c + Z * .09, .012, .17, "iron", caps=False)
            for p in pts:
                bar(m, p, p + Z * 1.0, .10, .10, "iron", 0.0, up=(0, 1, 0))
                with m.at(T(p.x, p.y, p.z + 1.0)):
                    m.lathe([(.09, 0), (.08, .07), (0, .15)], segs=4, mat="brass", caps=(False, False), smooth=40)
            for i in (2, 4):
                p = pts[i]
                with m.at(T(p.x, p.y, p.z + 1.16)):
                    m.lathe([(.05, 0), (.10, .12), (.2, .24)], segs=6, mat="iron", caps=(True, False), smooth=30)
                small_lamp(m, (p.x, p.y, p.z + 1.42), .22, down=True)
        # cross bracing under the ramp, between the girders
        for i in (1, 4, 7):
            y = -half + i * L / 8 + .7
            bar(m, (-4.2, y, zt(y) - 1.35), (4.2, y, zt(y) - 1.35), .14, .14, "iron", caps=False)
    return {"stone": Node(stone, material="env", near=("metal",)), "metal": Node(metal, near=("stone",))}


ASSETS = {
    "bridge_span": Asset(nodes=span(), ao=.7, budget=2100),
    "bridge_span_lod1": Asset(nodes=span(lod=True), ao=.7, budget=1000),
    "bridge_end": Asset(nodes=bridge_end(), ao=.7, budget=2800),
    "bridge_pylon": Asset(nodes=bridge_pylon(), ao=.8, budget=1500),
    "bridge_ramp": Asset(nodes=bridge_ramp(), ao=.7, budget=2050),
    "bridge_approach": Asset(nodes=bridge_approach(), ao=.9, budget=2900),
}
