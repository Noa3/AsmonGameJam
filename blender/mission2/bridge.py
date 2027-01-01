"""M2-RAILBRIDGE: riveted Pratt through-truss railway bridge over the gorge, built from spans of 10 m. Joins M2-RAIL.

Run: blender/run.sh blender/build_assets.py -- mission2/bridge
The line runs along Y as in M2-RAIL, top of the rail at z = RT (0.55 m) everywhere, so track pieces join without a step.
  railbridge_span      10 m, two panels; origin in the middle of the span at ground level of the track (z = 0). Chains endlessly.
  railbridge_end       10 m with the raked end posts and the portal; the abutment is at its -Y side. Turn by 180 degrees for the far end.
  railbridge_pier      riveted iron tower on a stone base, 16 m high below the bearings; origin in the middle, TOP at the bearing:
                       it hangs down from z = 0 to -17.6 m, so place it at the same height as the spans
  railbridge_abutment  masonry end with wing walls, origin at the front edge of the bearing shelf, the land is at -Y
  railbridge_60        the whole bridge: end, 4 spans, end; 2 piers, 2 abutments, for the far view and quick placing
Forces: diagonals fall towards the middle of a 60 m girder and are ties (flat bars), posts are struts (laced), the top chord is a box.
Clear width 4.6 m, clear height 5.3 m above the rail.
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, bar, box, cells, channel, facing, ibeam, line, linspace, plate, railing, section, sheet, studs, tee, works)
from rail import RAIL, RAIL_MATS, RT, G, sweep

W = 2.65                        # half distance of the main girders
ZB, ZT = -.55, 5.95             # axes of the lower and upper chord
S = 10.0
LITE = False                    # railbridge_60: no small rivets, for the whole bridge in one piece


def gusset(b, x, y, z, pts, rows, r=.03):
    """Node plate on both sides of a girder."""
    for s in (-1, 1):
        sheet(b, facing((x + s * .135, 0, 0), (s, 0, 0)), [[(s * (y + u), z + v) for u, v in pts][::s]], "iron")
    o = 1 if x > 0 else -1       # rivets on the outside only, the inside is never closer than 2 m to a mech
    if not LITE:
        studs(b, [((x + o * .135, y + u, z + v), (o, 0, 0)) for u, v in rows], r)


LOW = [(-.55, -.17), (.55, -.17), (.55, .17), (.22, .62), (-.22, .62), (-.55, .17)]
LOWR = [(u, v) for u in (-.42, -.14, .14, .42) for v in (-.06, .08)] + [(-.12, .42), (.12, .42)]
HIGH = [(-u, -v) for u, v in LOW]
HIGHR = [(-u, -v) for u, v in LOWR]


def chord_low(b, x, y0, y1):
    for s in (-1, 1):
        channel(b, (x + s * .05, y0, ZB), (x + s * .05, y1, ZB), .08, .30, "iron", .016, out=(s, 0, 0), caps=True)


def chord_top(b, x, y0, y1):
    """Box of two webs with a cover plate, open below and laced."""
    box(b, (x - .12, y0, ZT - .15), (x + .12, y1, ZT + .14), "iron", axis=1)
    box(b, (x - .19, y0, ZT + .14), (x + .19, y1, ZT + .16), "iron", axis=1)
    box(b, (x - .17, y0, ZT - .165), (x + .17, y1, ZT - .15), "iron", axis=1)
    o = 1 if x > 0 else -1
    if not LITE:
        studs(b, line((x + o * .155, y0, ZT + .16), (x + o * .155, y1, ZT + .16), Z, .4), .026)


def post(b, x, y, z0=ZB, z1=ZT):
    """Strut of two channels, laced on the outside."""
    for s in (-1, 1):
        channel(b, (x, y + s * .09, z0), (x, y + s * .09, z1 - .16), .07, .20, "iron", .014, out=(0, s, 0), caps=False)
    o = 1 if x > 0 else -1
    zs = linspace(z0 + .7, z1 - .7, 11)
    for i, (a, c) in enumerate(zip(zs, zs[1:])):
        k = .1 if i % 2 else -.1
        bar(b, (x + o * .106, y - k, a), (x + o * .106, y + k, c), .012, .06, "iron", up=V((0, c - a, -2 * k)), caps=False)


def tie(b, x, a, c, w=.16):
    """Pair of flat bars from (y, z) to (y, z)."""
    d = V((0, c[0] - a[0], c[1] - a[1]))
    for s in (-1, 1):
        bar(b, (x + s * .10, *a), (x + s * .10, *c), .020, w, "iron", up=d.cross(X), caps=False)


def floor_beam(b, y):
    """Cross girder: plate girder with flange angles, a knee to the post."""
    box(b, (-W, y - .010, ZB - .10), (W, y + .010, ZB + .50), "iron", axis=0)
    for z, k in ((ZB - .10, 1), (ZB + .50, -1)):
        box(b, (-W, y - .13, z - .008), (W, y + .13, z + .008), "iron", axis=0)
    if not LITE:
        studs(b, [q for z in (ZB - .04, ZB + .44) for q in line((-W + .2, y - .012, z), (W - .2, y - .012, z), (0, -1, 0), .4)], .024)
    for s in (-1, 1):
        for k in (-1, 1):
            sheet(b, facing((0, y + k * .012, 0), (0, k, 0)), [[(-k * s * u, v) for u, v in ((W - .1, ZB + .5), (W - .1, ZB + 1.25), (W - .55, ZB + .5))][::-k * s]], "iron")


def track_deck(b, y0, y1):
    for s in (-1, 1):
        ibeam(b, (s * G, y0, .08), (s * G, y1, .08), .20, .36, "iron", .018, caps=True)
        sweep(b, [(s * G + a, RT - .15 + c) for a, c in RAIL], [(0, y0, 0), (0, y1, 0)], [X, X], mats=RAIL_MATS)
        sweep(b, [(s * (G - .22) + a * .8, RT - .14 + c * .85) for a, c in RAIL[2:5] + RAIL[6:9] + RAIL[10:13]], [(0, y0, 0), (0, y1, 0)], [X, X], "rust")      # guard rail
        # foot walk outside the track
        for i, x in enumerate((1.50, 1.72, 1.94)):
            bar(b, (s * x, y0 + .01, RT - .18), (s * x, y1 - .01, RT - .18), .20, .05, "wood")
        bar(b, (s * 1.42, y0, .255), (s * 1.42, y1, .255), .08, .08, "iron", caps=False)
    n = round((y1 - y0) / .8333)
    for i in range(n):           # bridge timbers
        y = y0 + (i + .5) * (y1 - y0) / n
        box(b, (-1.38, y - .125, .262), (1.38, y + .125, .375), "wood", axis=0)
        for s in (-1, 1):
            box(b, (s * G - .15, y - .08, .375), (s * G + .15, y + .08, RT - .148), "iron", axis=0, caps=False)


def wind(b, y0, y1, z, w=.10):
    """Lateral bracing of one panel."""
    for s in (-1, 1):
        ang(b, (-W * s, y0, z + .012 * s), (W * s, y1, z + .012 * s), w, (1, 1, 0), (0, 0, s), "iron", .012)


def sway(b, y):
    """Cross frame between the top chords: two struts with crosses, clear of the trains."""
    for z in (ZT + .02, ZT - .62):
        bar(b, (-W, y, z), (W, y, z), .12, .12, "iron", caps=False)
    xs = linspace(-W + .1, W - .1, 7)
    for i, (a, c) in enumerate(zip(xs, xs[1:])):
        k = i % 2
        bar(b, (a, y, ZT - .60 if k else ZT), (c, y, ZT if k else ZT - .60), .06, .08, "iron", up=Y, caps=False)
    for s in (-1, 1):            # knees
        bar(b, (s * (W - .1), y, ZT - 1.45), (s * (W - .95), y, ZT - .64), .09, .09, "iron", up=Y, caps=False)


def half_panels(b, ys):
    for s in (-1, 1):
        x = s * W
        for y in ys:
            gusset(b, x, y, ZB, LOW, LOWR)
            gusset(b, x, y, ZT, HIGH, HIGHR)


def span(b):
    """Two panels of 5 m. Each module owns the post at its -Y end and in its middle; the next one brings the post at +Y."""
    h = S / 2
    for s in (-1, 1):
        x = s * W
        chord_low(b, x, -h, h)
        chord_top(b, x, -h, h)
        for y in (-h, 0):
            post(b, x, y)
        # crossed ties: main tie and counter tie, as needed for moving loads
        for y in (-h, 0):
            tie(b, x, (y, ZT - .1), (y + 5, ZB + .1))
            bar(b, (x, y + 5, ZT - .1), (x, y, ZB + .1), .020, .09, "iron", up=V((0, ZT - ZB, 5)), caps=False)
    half_panels(b, (-h, 0))
    for y in (-h, 0):
        floor_beam(b, y)
        sway(b, y)
        wind(b, y, y + 5, ZT)
        wind(b, y, y + 5, ZB - .1)
    track_deck(b, -h, h)


def end(b):
    """End panels: raked end post, portal frame, bearings at y = -4.6."""
    h = S / 2
    e = -4.6
    for s in (-1, 1):
        x = s * W
        chord_low(b, x, e - .3, h)
        chord_top(b, x, 0, h)
        post(b, x, 0)
        # raked end post, closed box
        p, q = V((x, e, ZB)), V((x, 0, ZT))
        up = (q - p).cross(X).normalized() * -1
        bar(b, p, q, .24, .29, "iron", up=up)
        bar(b, p + up * .153, q + up * .153, .36, .016, "iron", up=up, caps=True)
        studs(b, line(p + up * .161 + X * s * .15, q + up * .161 + X * s * .15, up, .25), .024)
        tie(b, x, (0, ZT - .1), (h, ZB + .1))
        bar(b, (x, h, ZT - .1), (x, 0, ZB + .1), .020, .09, "iron", up=V((0, ZT - ZB, h)), caps=False)
        gusset(b, x, 0, ZB, LOW, LOWR)
        gusset(b, x, 0, ZT, [(-.62, -.45), (.22, -.62), (.55, -.17), (.55, .14), (-.05, .14)], [(-.3, -.25), (-.1, -.25), (.14, -.06), (.42, -.06), (.05, -.45), (.14, .06), (.42, .06)])
        gusset(b, x, e, ZB, [(-.45, -.18), (.65, -.18), (.65, .17), (.55, .62), (.18, .70), (-.45, .14)], [(-.3, -.06), (0, -.06), (.3, -.06), (.52, -.06), (.3, .35), (.12, .15), (.4, .5)])
        box(b, (x - .30, e - .32, ZB - .36), (x + .30, e + .32, ZB - .29), "iron", axis=1)
        b.add([(x + dx, e + dy, z) for z, k in ((ZB - .29, 1.0), (ZB - .15, .45)) for dx, dy in ((-.24 * k, -.27 * k), (.24 * k, -.27 * k), (.24 * k, .27 * k), (-.24 * k, .27 * k))],
              [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], "iron", smooth=10)
    floor_beam(b, e)
    floor_beam(b, 0)
    sway(b, 0)
    wind(b, 0, h, ZT)
    wind(b, e, 0, ZB - .1)
    wind(b, 0, h, ZB - .1)
    # portal between the end posts, in their plane
    def on(t, x, out=0.0):
        d = V((0, -e, ZT - ZB))
        return V((x, e, ZB)) + d * t + V((0, -(ZT - ZB), -e)).normalized() * out
    for t in (.985, .875):
        bar(b, on(t, -W), on(t, W), .14, .14, "iron", up=Y, caps=False)
    xs = linspace(-W + .1, W - .1, 9)
    for i, (a, c) in enumerate(zip(xs, xs[1:])):
        bar(b, on(.985 if i % 2 else .875, a), on(.875 if i % 2 else .985, c), .06, .08, "iron", up=Y, caps=False)
    for s in (-1, 1):
        bar(b, on(.74, s * (W - .1)), on(.872, s * (W - 1.0)), .10, .10, "iron", up=Y, caps=False)
    plate(b, facing(on(.93, 0, .10), V((0, -(ZT - ZB), -e)), up=(0, 0, 1)), 1.3, .42, .02, .004, "iron")       # maker's plate
    track_deck(b, -h, h)


# ---------------------------------------------------------------- pier and abutment
PZ = ZB - .36                   # top of pier and bearing shelf
PH = 16.0


def pier_iron(b):
    """Braced tower of four raking columns (riveted boxes), three storeys."""
    top, low = PZ - .45, PZ - PH

    def c(i, t):
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
        return V((sx * (W + 1.5 * t), sy * (.95 + 1.15 * t), top + (low - top) * t))
    for s in (-1, 1):            # cap girders along and across
        box(b, (s * W - .22, -1.35, PZ - .45), (s * W + .22, 1.35, PZ), "iron", axis=1)
        studs(b, [q for z in (PZ - .38, PZ - .07) for q in line((s * (W + .22), -1.3, z), (s * (W + .22), 1.3, z), (s, 0, 0), .2)], .026)
        ibeam(b, (-W, s * .95, PZ - .25), (W, s * .95, PZ - .25), .24, .40, "iron", .02, caps=False)
    for i in range(4):
        p, q = c(i, 0), c(i, 1)
        bar(b, p, q, .34, .34, "iron", up=Y, caps=False)
        for n in (X * (1 if p.x > 0 else -1), Y * (1 if p.y > 0 else -1)):
            e = Z.cross(n)
            studs(b, [v for k in (-.12, .12) for v in line(p + n * .17 + e * k, q + n * .17 + e * k, n, .8)], .032) if not LITE else None
        box(b, (q.x - .42, q.y - .42, low), (q.x + .42, q.y + .42, low + .07), "iron", axis=0)
        studs(b, [(q + V((kx * .32, ky * .32, .07)), (0, 0, 1)) for kx in (-1, 1) for ky in (-1, 1)], .05, "iron", 6, 1.1)
    ts = (0.02, .30, .62, .985)
    for f in range(4):
        n = (c(f, 0) + c(f + 1, 0)) * .5 - V((0, 0, top))
        n.normalize()
        w = .13 if f % 2 else .15
        for j, (t0, t1) in enumerate(zip(ts, ts[1:])):
            a0, c0, a1, c1 = c(f, t0), c(f + 1, t0), c(f, t1), c(f + 1, t1)
            tee(b, a0 + n * .05, c1 + n * .05, w, .09, "iron", .014, up=n, caps=False)
            tee(b, c0 - n * .05, a1 - n * .05, w, .09, "iron", .014, up=-n, caps=False)
            tee(b, a1, c1, .18, .12, "iron", .016, up=n, caps=False)
            plate(b, facing((a0 + c1) * .5 + n * .055, n), .44, .44, .014, .004, "iron")
            for q, d in ((a1, 1), (c1, -1)):
                e = (c1 - a1).normalized() * d
                m = facing(q + e * .30 + n * .16, n)
                with b.at(m):
                    sheet(b, T(0, 0, .012), [[(-.32, -.42), (.32, -.18), (.32, .18), (-.32, .42)] if (m.to_3x3() @ X).dot(e) > 0 else [(-.32, -.18), (.32, -.42), (.32, .42), (-.32, .18)]], "iron")
                    studs(b, [(((-.18 if (m.to_3x3() @ X).dot(e) > 0 else .18), v, .012), (0, 0, 1)) for v in (-.24, -.08, .08, .24)], .03)


def pier_stone(b):
    """Battered base with cutwater-free plain courses and a projecting cap."""
    low = PZ - PH
    for a, z0, z1, k0, k1, m in (((4.95, 2.9), low - 1.1, low - .42, 1.10, 1.0, "ashlar_"), ((4.95, 2.9), low - .42, low, 1.05, 1.05, "cap")):
        rings = [[V((sx * a[0] * k, sy * a[1] * k, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((k0, z0), (k1, z1))]
        b.loft(rings, mat="limestone", caps=(False, True), smooth=10, bevel=.02)


def abutment(b):
    """Brick and stone abutment: bearing shelf at the front, back wall up to the track, wing walls into the slope."""
    h, hw = -17.8, 3.9
    sh = PZ                      # shelf
    # front face, battered
    y0, y1 = .55, 1.75
    for z0, z1 in zip((h, -12.0, -6.5), (-12.0, -6.5, sh - .45)):
        ya, yc = y1 + (y0 - y1) * (z0 - h) / (sh - h), y1 + (y0 - y1) * (z1 - h) / (sh - h)
        b.add([(hw, ya, z0), (-hw, ya, z0), (-hw, yc, z1), (hw, yc, z1)], [[0, 1, 2, 3]], "brick")
    box(b, (-hw - .12, -1.6, sh - .45), (hw + .12, .72, sh), "limestone", .012, axis=0)          # bearing stone
    for s in (-1, 1):
        box(b, (s * W - .5, -.95, sh), (s * W + .5, .45, sh + .04), "limestone", axis=0)
    # back wall behind the girder ends
    box(b, (-hw, -1.75, sh), (hw, -.98, .12), "brick", axis=0)
    box(b, (-hw - .1, -1.85, .12), (hw + .1, -.9, .30), "limestone", .012, axis=0)
    # wing walls: run back 8 m and step down with the slope
    for s in (-1, 1):
        x = s * hw
        for k, xx in ((s, x), (-s, x - s * .8)):
            polys = [[(-1.75, h), (.55, h), (.55, sh - .45), (-1.75, sh - .45)], [(-5.5, h), (-1.75, h), (-1.75, .12), (-5.5, .12)], [(-9.5, h + 9.0), (-5.5, h), (-5.5, .12), (-9.5, .12)]]
            if k != s:
                polys = polys[1:]
            sheet(b, facing((xx, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in p][::k] for p in polys], "brick")
        b.add([(x, y1, h), (x, .55, h), (x, .55, sh - .45)], [[0, 1, 2][::-s]], "brick")
        sheet(b, facing((0, -9.5, 0), (0, -1, 0)), [[(min(x, x - s * .8), h + 9), (max(x, x - s * .8), h + 9), (max(x, x - s * .8), .12), (min(x, x - s * .8), .12)]], "brick")
        lo, hi = sorted((x + s * .1, x - s * .9))
        box(b, (lo, -9.6, .12), (hi, -1.85, .30), "limestone", .012, axis=1)
        box(b, (lo, -2.3, .30), (hi, -1.5, 1.35), "brick", axis=2)                                # end pillar
        box(b, (lo - .08, -2.38, 1.35), (hi + .08, -1.42, 1.55), "limestone", .012, axis=0)
        # quoins at the front edge
        for i in range(13):
            z = -17.2 + i * 1.28
            yf = y1 + (y0 - y1) * (z - h) / (sh - h)
            w = .75 if i % 2 else .45
            lo2, hi2 = sorted((x + s * .03, x - s * w))
            box(b, (lo2, yf - (.45 if i % 2 else .75), z), (hi2, yf + .03, z + .50), "limestone", .0, axis=0)
    # fill between the wing walls with ballast
    b.add([(-hw + .8, -9.5, .05), (hw - .8, -9.5, .05), (hw - .8, -1.75, .05), (-hw + .8, -1.75, .05)], [[0, 1, 2, 3]], "core")


def stone_all(b):
    for y in (-10.0, 10.0):
        with b.at(T(0, y, 0)):
            pier_stone(b)
    for y, r in ((-29.6, 0), (29.6, 180)):
        with b.at(T(0, y, 0), R("Z", r)):
            abutment(b)


def iron_all(b):
    global LITE
    LITE = True
    for y in (-15, -5, 5, 15):
        with b.at(T(0, y, 0)):
            span(b)
    for y, r in ((-25, 0), (25, 180)):
        with b.at(T(0, y, 0), R("Z", r)):
            end(b)
    for y in (-10.0, 10.0):
        with b.at(T(0, y, 0)):
            pier_iron(b)
    LITE = False


ASSETS = {
    "railbridge_span": Asset(build=span, size=(None, 10.6, None), ao=.5),
    "railbridge_end": Asset(build=end, size=(None, 10, None), ao=.5),
    "railbridge_pier": Asset(nodes={"stone": Node(pier_stone, material="env.works_brick", near=("iron",)), "iron": Node(pier_iron)}, ao=.6),
    "railbridge_abutment": Asset(build=abutment, material="env.works_brick", ao=.8),
    "railbridge_60": Asset(nodes={"stone": Node(stone_all, material="env.works_brick"), "iron": Node(iron_all)}, size=(None, 78, None), budget=15000, ao=.5),
}
works(ASSETS, ())
