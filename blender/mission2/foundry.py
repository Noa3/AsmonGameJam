"""M2-FOUNDRY: modular kit of the brass foundry, a hall of 80 x 40 x 30 m on a 2 m grid.

Run: blender/run.sh blender/build_assets.py -- mission2/foundry [module ...]
Layout of an assembled hall: blender/mission2/layout.py writes game/scenes/test/FoundryReview.tscn.

ORIGINS. Every module has its origin in the middle of its footprint, on a grid line or grid point, foot at z = 0:
  walls           on the wall axis, running along X, outside towards -Y. Lower tier 12 m, upper tier 8 m.
  roof panels     middle of the low edge, rising towards +Y (10 m deep, 4 m up). Roof line starts at z = 0.
  truss           middle of the 40 m span (along Y), foot of the bottom chord at z = 0 (= wall top, 20 m)
  floors          centre of the 8 x 8 m field, walking surface at z = 0, plates hang below it
  catwalks        centre of the field, walking surface at z = 0
  stairs          centre of the 2 x 4 m footprint, rising 3 m towards +X; flights can be chained
  pipes           centre of the field, axis of the pipe at z = 0
  crane           middle of the bridge, rail top at z = 0 (runway: foot at z = 0, rail top at 1.2 m)
Turning parts are nodes: gate leaf_l, leaf_r; fan blades; valve wheel; crane trolley > hoist > ladle.
Materials: masonry = works_brick, panes = window_glass, everything else = machine. Nothing glows but melt and gas flames.

Construction follows works of the 19th century: plate girders with flange angles, trusses of double angles with gussets,
ties in tension and struts in compression, purlins on the panel points, rivet pitch 0.2 m (0.3 m high up).
"""
import math
import random

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, arch, around, band, bar, bezier, box, cells, channel, facing, flange, gear, glazing, ibeam, keep,
                   ladder, lantern, line, linspace, plate, railing, ring_frame, row, section, sheet, studs, tee, torus, wheel, works)

OUT, IN = -.30, .30             # brick faces
POUT, PIN = -.60, .45           # faces of the piers
TIER1, TIER2, BRICK = 12.0, 8.0, 11.5
SLOPE = .4


# ================================================================ masonry (material env)
def face_polys(x0, x1, z0, z1, ops):
    """Wall face with arched openings as polygons. All openings of one wall share sill and spring."""
    out, cur = [], x0
    zs = [z0] + ([ops[0][2], ops[0][3]] if ops else []) + [z1]
    for cx, w, sill, spring, rise, n in ops:
        out += cells([cur, cx - w / 2], zs)
        out.append([(cx - w / 2, z0), (cx + w / 2, z0), (cx + w / 2, sill), (cx - w / 2, sill)])
        top = [(x, z) for x, z in arch(w, sill, spring, rise, n, cx)[2:]][::-1]
        out += [[p, q, (q[0], z1), (p[0], z1)] for p, q in zip(top, top[1:])]
        cur = cx + w / 2
    return out + cells([cur, x1], zs)


def on_face(b, y, s, polys, mat):
    """Polygons (x, z) on the plane y; s = -1 looks outwards (-Y), +1 inwards."""
    sheet(b, facing((0, y, 0), (0, s, 0)), [[(-x * s, z) for x, z in p][::-s] for p in polys], mat)


def reveal(b, pts, y0, y1, mat="brick"):
    n = len(pts)
    vs = [(x, y, z) for y in (y0, y1) for x, z in pts]
    b.add(vs, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], mat, smooth=50)


def voussoirs(b, op, y, s, tw=.375, t=.03):
    """Rings of bricks on edge around an opening, with a stone key and springers. UV runs along the arch."""
    cx, w, sill, spring, rise, n = op
    a, e = w / 2, rise
    vs, puv = [], []
    for k, d in ((0, 0), (0, t), (tw, t), (tw, 0)):
        u = 0.0
        last = None
        for i in range(n + 1):
            c, q = math.cos(math.pi * i / n), math.sin(math.pi * i / n)
            m = V((cx + (a + tw / 2) * c, 0, spring + (e + tw / 2) * q))
            u += (m - last).length if last else 0
            last = m
            vs.append((cx + (a + k) * c, y + s * d, spring + (e + k) * q))
            puv.append((u, k - .0 + (d if k else -d)))
    N = n + 1
    fs = [[r * N + i, r * N + i + 1, (r + 1) * N + i + 1, (r + 1) * N + i] for r in range(3) for i in range(n)]
    b.add(vs, fs if s > 0 else [f[::-1] for f in fs], "terracotta", smooth=50, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))
    lo, hi = sorted((y - s * .02, y + s * .07))
    for x in (cx - a - tw / 2, cx + a + tw / 2):
        box(b, (x - tw / 2 - .03, lo, spring - .28), (x + tw / 2 + (.03 if x > cx else 0), hi, spring), "limestone", axis=0)
    z = spring + e
    k = [(cx - .11, z - .03), (cx + .11, z - .03), (cx + .17, z + tw + .08), (cx - .17, z + tw + .08)]
    ys = (y - s * .02, y + s * .10)
    b.add([(x, yy, zz) for yy in ys for x, zz in k], [f if s < 0 else f[::-1] for f in ([4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7])],
          "limestone")


def plinth(b, W, pier, s, h=1.2, over=.06):
    """Stone foot along the wall and around its half piers."""
    f, p = (OUT, POUT) if s < 0 else (IN, PIN)
    e = W / 2

    def path(o):
        return [(-e, p + s * o), (-e + pier + o, p + s * o), (-e + pier + o, f + s * o), (e - pier - o, f + s * o), (e - pier - o, p + s * o),
                (e, p + s * o)]
    rows = [(path(over), 0), (path(over), h - .07), (path(0), h)]
    vs = [(x, y, z) for pts, z in rows for x, y in pts]
    fs = [[r * 6 + k, r * 6 + k + 1, r * 6 + k + 7, r * 6 + k + 6] for r in range(2) for k in range(5)]
    pc = b.add(vs, fs if s < 0 else [q[::-1] for q in fs], "limestone", smooth=20)
    for k in range(5, 10):
        pc["edge"][k] = 1


def brick_wall(b, W, ops=(), niches=(), pier=.6, dentils=True):
    e = W / 2
    allops = list(ops) or list(niches)
    for s, f, p in ((-1, OUT, POUT), (1, IN, PIN)):
        on_face(b, f, s, face_polys(-e + pier, e - pier, 0, BRICK, allops), "brick")
        on_face(b, p, s, cells([-e, -e + pier], [0, 4, 8, BRICK]) + cells([e - pier, e], [0, 4, 8, BRICK]), "brick")
        for sx in (-1, 1):        # inner flank of the pier
            x = sx * (e - pier)
            lo, hi = sorted((f, p))
            sheet(b, facing((x, 0, 0), (-sx, 0, 0)), cells([-sx * v for v in ((lo, hi) if sx < 0 else (hi, lo))], [0, 4, 8, BRICK]), "brick")
        plinth(b, W, pier, s)
        for op in allops:
            voussoirs(b, op, f, s)
            lo, hi = sorted((f - s * .05, f + s * .12))
            box(b, (op[0] - op[1] / 2 - .16, lo, op[2] - .18), (op[0] + op[1] / 2 + .16, hi, op[2]), "limestone", .012)
        for op in niches:
            pts = arch(*op[1:5], op[5], op[0])
            reveal(b, pts, f, f - s * .18) if s < 0 else reveal(b, pts, f - s * .18, f)
            on_face(b, f - s * .18, s, [pts], "brick")
        # corbel course of header bricks under the girder, stone string on the piers
        lo, hi = sorted((f, f + s * .125))
        box(b, (-e + pier, lo, BRICK - .32), (e - pier, hi, BRICK), "brick", caps=False)
        if dentils and s < 0:
            n = round((W - 2 * pier) / .40)
            for k in range(n):
                x = -e + pier + (k + .5) * (W - 2 * pier) / n
                box(b, (x - .0667, lo, BRICK - .56), (x + .0667, hi, BRICK - .32), "brick", axis=1, caps=True)
        lo, hi = sorted((p - s * .02, p + s * .06))
        for x in (-e, e - pier):
            box(b, (x, lo, 8.0), (x + pier, hi, 8.16), "limestone", axis=0)
    for op in ops:
        reveal(b, arch(*op[1:5], op[5], op[0]), OUT, IN)
    for sx in (-1, 1):            # closed ends, hidden between two modules
        x = sx * e
        ys = [POUT, PIN] if sx > 0 else [-PIN, -POUT]
        sheet(b, facing((x, 0, 0), (sx, 0, 0)), cells(ys, [0, BRICK]), "brick")


# ================================================================ iron of the lower tier
def girder(b, W, y0=POUT - .05, y1=PIN + .05, z0=BRICK, z1=TIER1, pitch=.25):
    """Riveted box girder on top of the masonry: two webs, flange plates, flange angles, stiffeners. Carries the next tier."""
    e = W / 2
    t = .025
    box(b, (-e, y0, z0), (e, y1, z0 + t), "iron", axis=0)
    box(b, (-e, y0, z1 - t), (e, y1, z1), "iron", axis=0)
    n = round(W / 1.0)
    for s, y in ((-1, y0 + .11), (1, y1 - .11)):
        k = (0, s, 0)
        sheet(b, facing((0, y, 0), k), cells(linspace(-e, e, n + 1), [z0, z1]), "iron")
        ang(b, (-e, y, z0 + t), (e, y, z0 + t), .09, k, Z)
        ang(b, (-e, y, z1 - t), (e, y, z1 - t), .09, k, -Z)
        for i in range(n):
            x = -e + (i + .5) * W / n
            tee(b, (x, y + s * .075, z0 + .03), (x, y + s * .075, z1 - .03), .10, .075, "iron", .012, up=k, caps=False)
        ys = y + s * .0135
        studs(b, [q for z in (z0 + t + .055, z1 - t - .055) for q in line((-e, ys, z), (e, ys, z), k, pitch)])


def pattress(b, p, s, r=.30):
    """Cast tie plate with nut, the end of a tie rod through the wall."""
    with b.at(facing(p, (0, s, 0))):
        b.lathe([(r, 0), (r, .025), (r * .9, .035), (r * .35, .06), (r * .22, .06), (r * .22, .12), (0, .12)], segs=10, mat="iron", caps=(False, False), smooth=30)


def downpipe(b, x, y, z0, z1):
    """Cast-iron rainwater pipe with sockets and a shoe, wall towards +Y."""
    b.tube([(x, y - .18, z0 + .02), (x, y, z0 + .26), (x, y, z1)], .06, segs=6, mat="rust", caps=(True, False))
    for z in linspace(z0 + 1.6, z1 - .1, 5):
        with b.at(T(x, y, z)):
            b.lathe([(.06, -.06), (.082, -.06), (.082, .06), (.06, .06)], segs=6, mat="rust", caps=(False, False), smooth=20)
        box(b, (x - .12, y + .04, z - .03), (x + .12, y + .16, z + .03), "iron", axis=0)


def big_window(b, op, seed, nx=8, nz=8, heavy=4):
    """Cast-iron window in an arched opening: panes of about 0.6 m, every fourth bar is a mullion."""
    cx, w, sill, spring, rise, n = op
    f = .07
    ring_frame(b, arch(w, sill, spring, rise, n, cx), f, .14, "iron")
    xs = linspace(cx - w / 2 + f, cx + w / 2 - f, nx + 1)
    zs = linspace(sill + f, spring, nz + 1)
    glazing(b, xs, zs, 0, "glass", seed=seed, heavy=heavy)
    bar(b, (xs[0], 0, spring), (xs[-1], 0, spring), .11, .08, "iron", caps=False)
    a, e = w / 2 - f, rise - f
    fan = [(cx + a * math.cos(math.pi * i / n), spring + e * math.sin(math.pi * i / n)) for i in range(n + 1)]
    sheet(b, facing((0, 0, 0), (0, -1, 0)), [fan], "glass")
    for i in range(1, nx):       # the bars run on up to the arch
        x = xs[i]
        q = (x - cx) / a
        bar(b, (x, 0, spring), (x, 0, spring + e * math.sqrt(max(0, 1 - q * q))), .057 if i % heavy == 0 else .03, .05, "iron", up=(0, 1, 0), caps=False)
    step = (spring - sill) / nz
    for j in range(1, int(e / step) + 1):
        q = j * step / e
        if q < .97:
            d = a * math.sqrt(1 - q * q)
            bar(b, (cx - d, 0, spring + j * step), (cx + d, 0, spring + j * step), .05, .03, "iron", caps=False)


W_BIG = (0, 4.8, 2.0, 6.9, 2.4, 14)
N_TWO = [(-1.65, 2.3, 2.0, 7.0, 1.15, 10), (1.65, 2.3, 2.0, 7.0, 1.15, 10)]
N_ONE = [(0, 1.5, 2.0, 7.0, .75, 8)]


def base8_iron(b):
    girder(b, 8)
    for s, y in ((-1, OUT), (1, IN)):
        pattress(b, (0, y, 9.3), s)
        for sx in (-1, 1):       # cast louvres in the blind bays
            x, yy = sx * 1.65, y - s * .18
            with b.at(T(0, yy + s * .03, 0)):
                ring_frame(b, [(x - .6, 4.4), (x + .6, 4.4), (x + .6, 6.2), (x - .6, 6.2)], .07, .07, "iron", outer=True)
            on_face(b, yy + s * .004, s, [[(x - .55, 4.45), (x + .55, 4.45), (x + .55, 6.15), (x - .55, 6.15)]], "dark")
            for i in range(9):
                z = 4.56 + i * .185
                bar(b, (x - .54, yy + s * .03, z), (x + .54, yy + s * .03, z), .012, .17, "rust" if i == 4 and sx > 0 else "iron", up=(0, -s * .75, 1), caps=False)
    downpipe(b, -3.25, OUT - .17, 0, BRICK)


def window8_iron(b):
    girder(b, 8)
    big_window(b, W_BIG, 3)


def base4_iron(b):
    girder(b, 4)
    big_window(b, N_ONE[0], 5, 3, 9, 9)


def corner12(b):
    for s in range(4):
        with b.at(R("Z", 90 * s)):
            sheet(b, facing((0, -.75, 0), (0, -1, 0)), cells([-.75, .75], [1.13, 4, 8, BRICK]), "brick")
            for k in range(6):   # stone quoins, long and short
                w = .46 if k % 2 else .30
                z = 1.7 + k * 1.6
                box(b, (-.765, -.765, z), (-.75 + w, -.72, z + .32), "limestone", axis=0)
                w = .30 if k % 2 else .46
                box(b, (.75 - w, -.765, z), (.765, -.72, z + .32), "limestone", axis=0)
    rings = [[V((x * k, y * k, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((.82, 0), (.82, 1.12), (.75, 1.2))]
    b.loft(rings, "limestone", caps=(False, False), smooth=20)
    for z0, z1, k in ((BRICK - .5, BRICK - .25, .81), (BRICK - .25, BRICK, .87)):
        box(b, (-k, -k, z0), (k, k, z1), "limestone", .012, axis=0)


def corner12_iron(b):
    k = .92
    box(b, (-k + .1, -k + .1, BRICK), (k - .1, k - .1, TIER1), "iron", axis=0)
    for z in (BRICK, TIER1 - .025):
        box(b, (-k, -k, z), (k, k, z + .025), "iron", axis=0)
    for s in range(4):
        with b.at(R("Z", 90 * s)):
            studs(b, [q for z in (BRICK + .08, TIER1 - .08) for q in line((-.8, -k + .1, z), (.8, -k + .1, z), (0, -1, 0), .2)])
            pattress(b, (0, -.75, 6.2), -1)


# ================================================================ upper tier: iron and glass
def upper(W):
    """Iron framing: posts of rolled joists, a riveted plate apron and industrial glazing. Flat-bar wind bracing outside."""
    def fn(b):
        e, H, d = W / 2, TIER2, .22
        box(b, (-e, -d, 0), (e, d, .22), "iron", axis=0)
        box(b, (-e, -d, H - .36), (e, d, H), "iron", axis=0)
        for z in (.22, H - .385):
            box(b, (-e, -d - .05, z), (e, d + .05, z + .025), "iron", axis=0)
        for s in (-1, 1):
            studs(b, [q for z in (.11, H - .26, H - .08) for q in line((-e, s * d, z), (e, s * d, z), (0, s, 0), .25)])
        fields = [(-e, 0), (0, e)] if W > 4 else [(-e, e)]
        for sx in (-1, 1):
            channel(b, (sx * e, 0, .245), (sx * e, 0, H - .385), .10, 2 * d, "iron", .018, out=(-sx, 0, 0), caps=False)
        if W > 4:
            ibeam(b, (0, 0, .245), (0, 0, H - .385), .20, 2 * d, "iron", .02, up=(0, 1, 0), caps=False)
        za, zb = .245, 1.9
        for a, c in fields:
            lo, hi = a + (.10 if a == -e else .012), c - (.10 if c == e else .012)
            m = (lo + hi) / 2
            for s in (-1, 1):
                y, k = s * .05, (0, s, 0)
                for x in ((lo + m) / 2, (m + hi) / 2):
                    plate(b, facing((x, y, (za + zb) / 2), k), (hi - lo) / 2 - .004, zb - za, .01, .003, "iron")
                plate(b, facing((m, y + s * .01, (za + zb) / 2), k), .18, zb - za, .012, .003, "iron")
                y += s * .01
                p = .2 if s < 0 else .3
                studs(b, line((lo, y, za + .07), (hi, y, za + .07), k, p) + line((lo, y, zb - .07), (hi, y, zb - .07), k, p)
                      + line((m - .05, y + s * .012, za + .15), (m - .05, y + s * .012, zb - .15), k, p) + line((m + .05, y + s * .012, za + .15), (m + .05, y + s * .012, zb - .15), k, p))
            ibeam(b, (lo, 0, zb + .05), (hi, 0, zb + .05), .24, .12, "iron", .015, caps=False)
            z0, z1 = zb + .11, H - .385
            glazing(b, linspace(lo, hi, 9), linspace(z0, z1, 11), 0, "glass", seed=int(a * 7) + 40, heavy=4)
            for p, q in (((lo + .05, z0), (hi - .05, z1)), ((lo + .05, z1), (hi - .05, z0))):
                y = -d + (.012 if p[1] == z0 else .024)
                bar(b, (p[0], y, p[1]), (q[0], y, q[1]), .012, .09, "iron", up=V((-(q[1] - p[1]), 0, q[0] - p[0])), caps=False)
            plate(b, facing((m, -d, (z0 + z1) / 2), (0, -1, 0)), .30, .30, .012, .003, "iron")
            studs(b, [((m + x, -d - .012, (z0 + z1) / 2 + z), (0, -1, 0)) for x in (-.09, .09) for z in (-.09, .09)], .03)
            for x, z in ((lo + .14, z0 + .12), (hi - .14, z0 + .12), (lo + .14, z1 - .12), (hi - .14, z1 - .12)):
                plate(b, facing((x, -d + .03, z), (0, -1, 0)), .28, .24, .012, .003, "iron")
    return fn


def corner8(b):
    """Built-up corner post: plates and four angles."""
    H, k = TIER2, .36
    box(b, (-k, -k, 0), (k, k, H), "iron", caps=True)
    for z0, z1, q in ((0, .245, .44), (1.9, 2.0, .41), (H - .385, H, .43), (H, H + .05, .50)):
        box(b, (-q, -q, z0), (q, q, z1), "iron", axis=0)
    b.lathe([(.44, H + .05), (.30, H + .22), (.07, H + .34), (.05, H + .8), (.09, H + .86), (.05, H + .94), (0, H + 1.3)], segs=8, mat="iron", caps=(False, False), smooth=30)
    for s in range(4):
        with b.at(R("Z", 90 * s)):
            for x in (-1, 1):
                ang(b, (x * (k + .012), -k - .012, .25), (x * (k + .012), -k - .012, H - .39), .11, (-x, 0, 0), Y, "iron", .012)
            studs(b, line((-k + .06, -k - .012, .3), (-k + .06, -k - .012, H - .4), (0, -1, 0), .25) + line((k - .06, -k - .012, .3), (k - .06, -k - .012, H - .4), (0, -1, 0), .25))


# ================================================================ gate for the 9 m Bastion: clear 10 x 10.5 m
GW, GH = 5.0, 10.5


def gate_brick(b):
    for sx in (-1, 1):
        for s, f in ((-1, POUT), (1, PIN)):
            on_face(b, f, s, cells(sorted((sx * 6, sx * 8)), [1.2, 4, 8, BRICK]), "brick")
            lo, hi = sorted((f - s * .2, f + s * .06))
            xa, xb = sorted((sx * 6.0, sx * 8))
            box(b, (xa, lo, 0), (xb, hi, 1.2), "limestone", .012, axis=0)
            lo, hi = sorted((f - s * .02, f + s * .06))
            box(b, (xa, lo, 8.0), (xb, hi, 8.16), "limestone", axis=0)
        sheet(b, facing((sx * 8, 0, 0), (sx, 0, 0)), cells([POUT, PIN] if sx > 0 else [-PIN, -POUT], [0, BRICK]), "brick")


def gate_iron(b):
    y0, y1 = -.72, .56
    for sx in (-1, 1):           # portal posts: riveted boxes with corner angles
        lo, hi = sorted((sx * GW, sx * (GW + 1)))
        box(b, (lo + .012, y0 + .012, 0), (hi - .012, y1 - .012, GH), "iron", axis=2)
        for x, kx in ((lo, 1), (hi, -1)):
            for y, ky in ((y0, 1), (y1, -1)):
                ang(b, (x, y, .5), (x, y, GH), .13, (kx, 0, 0), (0, ky, 0), "iron", .014)
                studs(b, line((x + kx * .07, y, .6), (x + kx * .07, y, GH), (0, -ky, 0), .25 if y == y0 else .5))
        for s, y in ((-1, y0), (1, y1)):
            for z in (3.6, 7.1):
                plate(b, facing((sx * (GW + .5), y, z), (0, s, 0)), 1.0, .34, .014, .003, "iron")
                studs(b, [q for zz in (z - .1, z + .1) for q in line((lo, y + s * .014, zz), (hi, y + s * .014, zz), (0, s, 0), .2)])
        box(b, (lo - .06, y0 - .10, 0), (hi + .06, y1 + .10, .5), "iron", .012, axis=0)
        k = 1.1                  # gusset in the corner of the opening
        pts = [(sx * (GW - k), GH), (sx * (GW - k), GH - .12), (sx * (GW - .12), GH - k), (sx * GW, GH - k), (sx * GW, GH)]
        pts = pts if sx > 0 else pts[::-1]
        for s in (-1, 1):
            on_face(b, -.1 + s * .008, s, [pts], "iron")
            p, q = V((sx * (GW - k), -.1 + s * .01, GH - .12)), V((sx * (GW - .12), -.1 + s * .01, GH - k))
            ang(b, p, q, .10, (0, s, 0), (sx, 0, 1), "iron", .012)
    # lintel: plate girder, its flange plates run over the brick piers
    a, c = y0 + .10, y1 - .10
    box(b, (-8, a, GH), (8, c, TIER1), "iron", axis=0)
    for z in (GH, TIER1 - .03):
        box(b, (-8, y0, z), (8, y1, z + .03), "iron", axis=0)
    for s, y in ((-1, a), (1, c)):
        k = (0, s, 0)
        ang(b, (-8, y, GH + .03), (8, y, GH + .03), .10, k, Z)
        ang(b, (-8, y, TIER1 - .03), (8, y, TIER1 - .03), .10, k, -Z)
        for i in range(16):
            x = -7.5 + i
            tee(b, (x, y + s * .085, GH + .04), (x, y + s * .085, TIER1 - .04), .12, .085, "iron", .012, up=k, caps=False)
        studs(b, [q for z in (GH + .09, TIER1 - .09) for q in line((-8, y + s * .0145, z), (8, y + s * .0145, z), k, .2)])
    with b.at(facing((0, y0 - .02, GH + .74), (0, -1, 0))):       # cast works sign
        b.lathe([(.62, 0), (.62, .05), (.55, .07), (.55, .04), (0, .04)], segs=20, mats=["iron", "brass", "brass", "iron"], caps=(False, False), smooth=30)
        gear(b, T(0, 0, .035), .46, 12, .035, 5, "brass", .2, "brass")
    for sx in (-1, 1):           # gas lamps
        p = V((sx * 5.5, y0 - .8, 9.0))
        b.tube(bezier([(sx * 5.5, y0, 8.5), (sx * 5.5, y0 - .5, 8.75), p + Z * .18, p], 3), .024, segs=5, mat="iron", caps=(False, False))
        lantern(b, p, 1.0)
    box(b, (-GW, -1.05, 0), (GW, .5, .03), "gun", axis=0)
    for s in (-1, 1):            # pintles
        for z in (1.2, 5.3, 9.4):
            box(b, (min(s * 5.05, s * 5.6), -.95, z - .22), (max(s * 5.05, s * 5.6), -.72, z - .10), "iron", .012)


def leaf(s):
    """Gate leaf, 5 x 10.4 m: channel frame, riveted plates, glazed top row. s = +1 is the one at +X, hinge at x = 5.15, y = -0.9."""
    def fn(b):
        y, t = -.9, .09
        x0, x1, z0, z1 = .01, 5.0, .06, GH - .05

        def span(a, c):
            return sorted((s * a, s * c))
        for a, o in ((x0, 1), (x1, -1)):
            channel(b, (s * a, y, z0), (s * a, y, z1), .09, 2 * t, "iron", .014, out=(s * o, 0, 0))
        rails = [z0, 3.1, 6.3, 8.7, z1]
        for z, o in zip(rails, (1, 1, 1, 1, -1)):
            lo, hi = span(x0 + .01, x1 - .01)
            channel(b, (lo, y, z), (hi, y, z), .08, 2 * t, "iron", .014, out=(0, 0, o), caps=False)
        xs = linspace(x0, x1, 5)
        for za, zb in zip(rails[:3], rails[1:4]):
            for k in (-1, 1):
                yy = y + k * .02
                for a, c in zip(xs, xs[1:]):
                    plate(b, facing((s * (a + c) / 2, yy, (za + zb) / 2), (0, k, 0)), c - a - .006, zb - za - .02, .010, .003, "iron")
                p = .25 if k < 0 else .5
                studs(b, [q for z in (za + .12, zb - .06) for q in line((s * (x0 + .1), yy + k * .01, z), (s * (x1 - .1), yy + k * .01, z), (0, k, 0), p)])
        for x in xs[1:-1]:       # stiffeners over the joints
            for k in (-1, 1):
                tee(b, (s * x, y + k * .085, z0 + .1), (s * x, y + k * .085, 8.7), .11, .055, "iron", .012, up=(0, k, 0), caps=False)
        for k in (-1, 1):        # brace in compression: from the hinge foot up to the free edge
            bar(b, (s * (x1 - .25), y + k * .10, z0 + .3), (s * (x0 + .2), y + k * .10, 6.2), .014, .14, "iron", up=V((s * 5.9, 0, 4.5)), caps=False)
            for z in (1.2, 5.3, 9.4):
                lo, hi = span(x1, x1 - 1.7)
                box(b, (lo, y + min(k * .09, k * .115), z - .07), (hi, y + max(k * .09, k * .115), z + .07), "iron", .006, axis=0)
                studs(b, [((s * (x1 - .25 - .4 * i), y + k * .115, z), (0, k, 0)) for i in range(4)], .032)
        with b.at(T(0, y, 0)):
            glazing(b, linspace(*span(x0 + .09, x1 - .09), 11), linspace(8.78, z1 - .08, 4), 0, "glass", seed=11 + s, heavy=5)
        for z in (1.2, 5.3, 9.4):
            b.cyl((s * 5.15, y, z - .22), (s * 5.15, y, z + .22), .07, segs=8, mat="steel", bevel=0)
            box(b, (min(s * 4.98, s * 5.16), y - .05, z - .07), (max(s * 4.98, s * 5.16), y + .05, z + .07), "iron", axis=0)
        for k in (-1, 1):
            b.tube([(s * .35, y + k * .05, 1.2), (s * .35, y + k * .22, 1.25), (s * .35, y + k * .22, 1.75), (s * .35, y + k * .05, 1.8)], .016, segs=5, mat="steel", caps=(False, False))
    return fn


# ================================================================ gable, truss, roof
DROP = .20                      # purlins lie between the roof line and the top chord


def hroof(x, half=20.0):
    return max(0.0, SLOPE * (half - abs(x)))


def gable(b):
    """Triangle above the end wall: 40 m wide, 8 m high. Posts carry the glazing down to the girder, no truss needed."""
    box(b, (-20, -.27, 0), (20, .27, .22), "iron", axis=0)
    for s in (-1, 1):
        studs(b, line((-20, s * .27, .11), (20, s * .27, .11), (0, s, 0), .3), .03)
        p, q = V((s * 19.7, 0, .08)), V((0, 0, hroof(0) - .04))
        channel(b, p if s < 0 else q, q if s < 0 else p, .12, .5, "iron", .02, out=(0, 0, -1), caps=False)
    for x in range(-16, 17, 4):
        ibeam(b, (x, 0, .22), (x, 0, hroof(x) - .06), .18, .36, "iron", .018, up=(0, 1, 0), caps=False)
    rng = random.Random(8)
    panes, tin = {}, {}
    step = 2 / 3
    zz = [.24, 1.7] + [1.7 + .8 * k for k in range(1, 9)]
    for i in range(-29, 29):
        x0, x1 = i * step, (i + 1) * step
        top0, top1 = hroof(x0) - .06, hroof(x1) - .06
        zs = [z for z in zz if z < min(top0, top1) - .1]
        for j, z in enumerate(zs):
            zn = zs[j + 1] if j + 1 < len(zs) else None
            poly = [(x0, z), (x1, z), (x1, zn), (x0, zn)] if zn else [(x0, z), (x1, z), (x1, top1), (x0, top0)]
            if j == 0 or rng.random() < .015:
                tin.setdefault("iron", []).append(poly)
            elif (x0 + step / 2) ** 2 + (z + .4 - 4.6) ** 2 > 1.55 ** 2 and rng.random() > .03:
                panes.setdefault((i + 30) // 6 % 5, []).append(poly)
    for polys in panes.values():
        sheet(b, facing((0, 0, 0), (0, -1, 0)), polys, "glass")
    for k, polys in tin.items():
        for s in (-1, 1):
            on_face(b, s * .006, s, polys, k)
    for i in range(-26, 27):
        x = i * step
        if abs(x / 4 - round(x / 4)) > .01:
            bar(b, (x, 0, 1.7 if hroof(x) > 1.8 else .24), (x, 0, hroof(x) - .06), .034, .07, "iron", up=(0, 1, 0), caps=False)
    for z in zz[1:]:
        e = 20 - (z + .1) / SLOPE
        if e > .5:
            bar(b, (-e, 0, z), (e, 0, z), .08 if z == 1.7 else .045, .10 if z == 1.7 else .03, "iron", caps=False)
    for s in (-1, 1):            # works clock
        with b.at(facing((0, s * .03, 4.6), (0, s, 0))):
            b.lathe([(1.62, 0), (1.62, .16), (1.50, .18), (1.48, .08), (0, .08)], segs=28, mats=["iron", "iron", "iron", "bone"], caps=(False, False), smooth=30)
            for i in range(12):
                a = TAU * i / 12
                d = V((math.sin(a), math.cos(a), 0))
                bar(b, d * (1.10 if i % 3 else 1.0) + Z * .085, d * 1.36 + Z * .085, .07 if i % 3 else .12, .01, "dark", caps=False)
            for a, L, w in ((math.radians(305), .80, .11), (math.radians(60), 1.25, .075)):
                d = V((math.sin(a), math.cos(a), 0))
                bar(b, d * -.25 + Z * .11, d * L + Z * .11, w, .015, "dark")


def gusset(b, c, pts, rows, t=.007):
    """Plate in the plane x = 0 with rivets on both sides."""
    for s in (-1, 1):
        sheet(b, facing((s * t, 0, 0), (s, 0, 0)), [[(s * (c[0] + y), c[1] + z) for y, z in pts][::s]], "iron")
    studs(b, [((s * .03, c[0] + y, c[1] + z), (s, 0, 0)) for s in (-1, 1) for y, z in rows], .028)


def truss(b):
    """Pratt roof truss, 40 m along Y, panel points every 2.5 m under the purlins. Chords and struts are double angles, ties flat bars."""
    zb = .15                     # line of the bottom joints

    def zt(y):
        return hroof(y) - DROP - .02
    tee(b, (0, -19.45, .02), (0, 19.45, .02), .32, .17, "iron", .022, up=(0, 0, -1))
    for s in (-1, 1):
        tee(b, (0, s * 19.45, zt(19.45)), (0, 0, zt(0)), .32, .18, "iron", .022, caps=False)
        for i in range(1, 8):
            y, yn = 2.5 * i, 2.5 * (i - 1)
            w = .13 if i < 5 else .10
            tee(b, (.0, s * y, zb), (.0, s * y, zt(y) - .08), w, w * .6, "iron", .013, up=(1, 0, 0), caps=False)
            d = V((0, s * (yn - y), zb - zt(y) + .1))
            for k in (-.024, .024):
                bar(b, (k, s * y, zt(y) - .1), (k, s * yn, zb), .012, .09, "iron", up=d.cross(X), caps=False)
            gusset(b, (s * y, 0), [(-.34, .03), (.34, .03), (.20, .36), (-.20, .36)], [(-.22, .11), (0, .11), (.22, .11), (0, .27)])
            z = zt(y)
            g = [(-.26, .26 * SLOPE * s - .05), (-.20, -.36), (.20, -.36), (.26, -.26 * SLOPE * s - .05)]
            gusset(b, (s * y, z), g, [(-.15, -.11 + .15 * SLOPE * s), (.15, -.11 - .15 * SLOPE * s), (0, -.24)])
        # heel: plate and cast shoe on the wall
        heel = [(-.9, .03), (.6, .03), (.5, .12), (-.9, .30)] if s > 0 else [(-.6, .03), (.9, .03), (.9, .30), (-.5, .12)]
        gusset(b, (s * 19.0, 0), heel, [(-.6, .1), (-.3, .1), (0, .1), (.3, .1)])
        box(b, (-.24, s * 19.55 - .35, 0), (.24, s * 19.55 + .35, .045), "iron", axis=1)
    tee(b, (0, 0, zb), (0, 0, zt(0) - .1), .16, .10, "iron", .014, up=(1, 0, 0), caps=False)
    gusset(b, (0, 0), [(-.5, .03), (.5, .03), (.28, .45), (-.28, .45)], [(-.35, .11), (-.12, .11), (.12, .11), (.35, .11), (0, .3)])
    gusset(b, (0, zt(0)), [(-.42, -.2), (-.25, -.55), (.25, -.55), (.42, -.2), (0, -.02)], [(-.25, -.2), (.25, -.2), (0, -.2), (0, -.42)])


def slope_pt(x, y, up=0.0):
    k = math.hypot(1, SLOPE)
    return V((x, y - SLOPE / k * up, SLOPE * y + up / k))


NRM = V((0, -SLOPE, 1)).normalized()


def quad(b, pts, mat, sm=30):
    return b.add(pts, [[0, 1, 2, 3]], mat, smooth=sm)


def roof_sheets(b, xs, ys, seed=0, lining=True):
    """Iron sheets above, oak boarding below."""
    rng = random.Random(seed + 77)
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            quad(b, [slope_pt(x0, y0, .06), slope_pt(x1, y0, .06), slope_pt(x1, y1, .06), slope_pt(x0, y1, .06)], "rust" if rng.random() < .05 else "iron")
            if lining:
                p = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
                b.add([slope_pt(*q, .0) for q in p], [[0, 1, 2, 3]], "wood", puv=p, psize=[None], flat=[True])


def seams(b, y0, y1, xs=None, e=4.0):
    """Standing seams every 0.8 m; the ones on the border are half as wide."""
    for x in xs or [-4 + .8 * i for i in range(11)]:
        a, c = max(x - .016, -e), min(x + .016, e)
        vs = [slope_pt(u, y, h) for y in (y0, y1) for u, h in ((a, .06), (c, .06), (c, .105), (a, .105))]
        b.add(vs, [[1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], "iron", smooth=20)


def purlins(b, ys):
    for y in ys:
        channel(b, slope_pt(-4, y, -.10), slope_pt(4, y, -.10), .08, DROP - .01, "iron", .012, out=(0, 1, SLOPE), caps=False)


def rim(b, lo=-.0, hi=.06):
    for y, s in ((0, 1), (10, -1)):
        q = [slope_pt(-4, y, lo), slope_pt(4, y, lo), slope_pt(4, y, hi), slope_pt(-4, y, hi)]
        quad(b, q if s > 0 else q[::-1], "iron")
    for x, s in ((-4, 1), (4, -1)):
        q = [slope_pt(x, 10, lo), slope_pt(x, 0, lo), slope_pt(x, 0, hi), slope_pt(x, 10, hi)]
        quad(b, q if s > 0 else q[::-1], "iron")


def roof_panel(b):
    roof_sheets(b, [-4, -2.4, -.8, .8, 2.4, 4], [0, 5, 10])
    seams(b, 0, 10)
    purlins(b, (0, 2.5, 5, 7.5))
    rim(b)


def roof_skylight(b):
    """Roof panel with patent glazing, 5.6 x 7.5 m."""
    a, y0, y1 = 2.8, 1.25, 8.75
    roof_sheets(b, [-4, -a], [0, 5, 10], 1)
    roof_sheets(b, [a, 4], [0, 5, 10], 2)
    roof_sheets(b, [-a, 0, a], [0, y0], 3)
    roof_sheets(b, [-a, 0, a], [y1, 10], 4)
    seams(b, 0, 10, [-4, -3.2, 3.2, 4])
    for p in ((0, y0), (y1, 10)):
        seams(b, *p, [-2.4, -1.6, -.8, 0, .8, 1.6, 2.4])
    rim(b)
    purlins(b, (0, 2.5, 5, 7.5))
    for s in (-1, 1):
        bar(b, slope_pt(s * a, y0 - .03, .09), slope_pt(s * a, y1 + .03, .09), .06, .22, "iron", up=NRM)
    for y in (y0, y1):
        bar(b, slope_pt(-a, y, .09), slope_pt(a, y, .09), .06, .22, "iron", up=NRM)
    xs, ys = linspace(-a, a, 13), linspace(y0, y1, 5)
    for x in xs[1:-1]:
        bar(b, slope_pt(x, y0, .14), slope_pt(x, y1, .14), .03, .07, "iron", up=NRM, caps=False)
    rng = random.Random(4)
    groups = {}
    for p in cells(xs, ys):
        q = rng.random()
        if q > .04:
            groups.setdefault("iron" if q > .98 else f"glass{rng.randrange(4)}", []).append(p)
    for k, polys in groups.items():
        for s in (1, -1) if k == "iron" else (1,):
            vs = [slope_pt(x, y, .165 + s * .003) for p in polys for x, y in p]
            b.add(vs, [[4 * i + j for j in range(4)][::s] for i in range(len(polys))], k.rstrip("0123"), smooth=20)


def ridge_vent(b):
    """Louvred smoke vent on the ridge, 8 m long, top at 2 m: 20 m walls and the roof make a hall of 30 m."""
    w = 1.5
    for s in (-1, 1):
        for x in (-3.94, -2, 0, 2, 3.94):
            box(b, (x - .06, s * w - .06, -.58), (x + .06, s * w + .06, 1.05), "iron", caps=False)
        for k in range(7):
            z = -.42 + k * .215
            bar(b, (-4, s * w, z), (4, s * w, z), .02, .24, "iron", up=(0, -s * .9, 1), caps=True)
        box(b, (-4, s * w - .08, 1.04), (4, s * w + .08, 1.14), "iron", axis=0)
        p, q = V((0, s * 1.95, .98)), V((0, 0, 1.92))
        up = V((0, s * (q.z - p.z), abs(p.y))).normalized()
        for x in (-3.2, -1.6, 0, 1.6, 3.2):
            bar(b, p + X * x, q + X * x, 1.6, .03, "iron", up=up)
        for i in range(11):
            x = max(-3.985, min(3.985, -4 + .8 * i))
            bar(b, p + X * x + up * .035, q + X * x + up * .035, .03, .045, "iron", up=up, caps=False)
    b.tube([(-4, 0, 1.93), (4, 0, 1.93)], .07, segs=6, mat="iron")
    for x in (-3.9, 3.9):
        s = 1 if x > 0 else -1
        sheet(b, facing((x, 0, 0), (s, 0, 0)), [[(y * s, z) for y, z in ((-w, -.58), (w, -.58), (w, 1.1), (0, 1.9), (-w, 1.1))][::s]], "iron")
    sheet(b, facing((0, 0, -.45), (0, 0, 1)), [[(-4, -w), (4, -w), (4, w), (-4, w)]], "dark")


def gutter(b):
    """Eaves: rafter ends, overhang, fascia and a cast gutter on brackets. Origin on the eaves line, outside towards -Y."""
    box(b, (-4, -.32, -.20), (4, -.28, .14), "wood", axis=0)
    for x in (-3.2, -1.6, 0, 1.6, 3.2):
        bar(b, slope_pt(x, -.75, .03), slope_pt(x, 0, .03), 1.6, .06, "iron", up=NRM)
    for i in range(11):
        x = max(-3.992, min(3.992, -4 + .8 * i))
        bar(b, slope_pt(x, -.75, .08), slope_pt(x, 0, .08), .03, .05, "iron", up=NRM)
    for i in range(8):
        x = -3.5 + i
        bar(b, slope_pt(x, -.68, -.07), slope_pt(x, .1, -.07), .08, .12, "wood", up=NRM)
    c = V((0, -.80, -.30))
    o = [(math.cos(a) * .11, math.sin(a) * .11) for a in linspace(math.pi, TAU, 7)]
    section(b, o + [(y * .88, z * .88) for y, z in o[::-1]], c - X * 4, c + X * 4, mat="rust", caps=False, smooth=50)
    for x in (-3, -1, 1, 3):
        b.tube([(x, -.3, -.15), (x, -.67, -.28), (x, -.70, -.36), (x, -.80, -.42), (x, -.90, -.36), (x, -.915, -.28)], .012, segs=4, mat="iron", caps=(False, False))


def sawtooth(b):
    """Shed roof field 8 x 10 m: boarded slope and upright north glazing at the high side (towards +Y)."""
    roof_sheets(b, [-4, -2.4, -.8, .8, 2.4, 4], [0, 5, 10], 9)
    seams(b, 0, 10)
    purlins(b, (2.5, 5.0, 7.5))
    rim(b)
    for x in (-4, 4):            # half of the shed truss on both sides; two fields make a whole one
        k = (-1 if x > 0 else 1, 0, 0)
        cx = x + k[0] * .012
        ang(b, (cx, 0, .02), (cx, 10, .02), .15, k, Z, "iron", .02)
        ang(b, (cx, .55, 0), (cx, 9.95, 3.76), .15, k, (0, SLOPE, -1), "iron", .02)
        for y in (2.5, 5, 7.5):
            ang(b, (cx, y, .03), (cx, y, SLOPE * y - .24), .10, k, Y, "iron", .012)
            bar(b, (cx + k[0] * .02, y, SLOPE * y - .3), (cx + k[0] * .02, y + 2.45, .1), .012, .08, "iron", up=(0, 1, 1), caps=False)
            sheet(b, facing((x, 0, 0), k), [[(k[0] * (y + u), v) for u, v in ((-.25, .02), (.25, .02), (.18, .32), (-.18, .32))][::k[0]]], "iron")
            studs(b, [((x + k[0] * .024, y + u, .10), k) for u in (-.18, 0, .18)], .028)
    y = 9.9
    box(b, (-4, y - .11, 0), (4, y + .09, .32), "iron", axis=0)
    box(b, (-4, y - .11, 3.70), (4, y + .09, 3.94), "iron", axis=0)
    box(b, (-4, y - .11, 4.0), (4, y + .26, 4.07), "iron", axis=0)
    for x, k in ((-4, 1), (4, -1)):
        channel(b, (x, y, .32), (x, y, 3.70), .08, .18, "iron", .014, out=(k, 0, 0), caps=False)
    ibeam(b, (0, y, .32), (0, y, 3.70), .14, .18, "iron", .014, up=(0, 1, 0), caps=False)
    with b.at(T(0, y, 0)):
        for lo, hi, sd in ((-3.985, -.01, 21), (.01, 3.985, 22)):
            glazing(b, linspace(lo, hi, 8), linspace(.32, 3.70, 7), 0, "glass", seed=sd)
    studs(b, [q for z in (.07, .25, 3.82) for q in line((-4, y + .09, z), (4, y + .09, z), (0, 1, 0), .25)])


def sawtooth_side(b):
    """Boarded triangle that closes the end of a row of sawteeth. Stands at x = 0, either side can be outside."""
    for s in (-1, 1):
        for y0, y1 in ((0, 2.5), (2.5, 5), (5, 7.5), (7.5, 10)):
            p = [(y0, 0), (y1, 0), (y1, SLOPE * y1), (y0, SLOPE * y0)]
            p = p[1:] + p[:1] if y0 == 0 else p
            p = [q for i, q in enumerate(p) if q != p[i - 1]]
            b.add([(s * .04, y, z) for y, z in p], [list(range(len(p)))[::s]], "wood", puv=p, psize=[None], flat=[True])
        ang(b, (s * .04, 0, 0), (s * .04, 10, 0), .14, (s, 0, 0), Z, "iron", .018, caps=True)
        ang(b, (s * .04, .0, .0), (s * .04, 10, 4.0), .14, (s, 0, 0), (0, SLOPE, -1), "iron", .018, caps=True)
        for y in (2.5, 5, 7.5, 9.85):
            bar(b, (s * .06, y, .1), (s * .06, y, SLOPE * y - .12), .12, .04, "iron", up=(1, 0, 0), caps=False)


# ================================================================ columns, floor
def stanchion(H, bracket):
    """Built-up crane column: two rolled joists, laced on both faces, gusseted foot, bracket for the crane girder towards +Y."""
    def fn(b):
        a, d = .32, .46          # half distance of the joists (x), their depth (y)
        box(b, (-.75, -.65, 0), (.75, .65, .06), "iron", axis=0)
        studs(b, [((sx * .62, sy * .5, .06), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .06, "iron", 6, 1.1)
        for s in (-1, 1):
            ibeam(b, (s * a, 0, .06), (s * a, 0, H - .05), .22, d, "iron", .024, up=(0, 1, 0), caps=False)
            y = s * d / 2
            n = round((H - 2.0) / .62)
            zs = linspace(1.25, H - .75, n + 1)
            for i, (z0, z1) in enumerate(zip(zs, zs[1:])):       # single lacing
                x = a if i % 2 else -a
                bar(b, (x, y + s * .008, z0), (-x, y + s * .008, z1), .012, .08, "iron", up=V((-(z1 - z0), 0, -2 * x)), caps=False)
            studs(b, [((a if i % 2 else -a, y + s * .014, z), (0, s, 0)) for i, z in enumerate(zs)], .03)
            for z0, z1 in ((.06, 1.25), (H - .75, H - .05)):     # batten plates
                plate(b, facing((0, y, (z0 + z1) / 2), (0, s, 0)), 2 * a + .22, z1 - z0, .014, .004, "iron")
                studs(b, [q for x in (-a - .05, -a + .05, a - .05, a + .05) for q in line((x, y + s * .014, z0), (x, y + s * .014, z1), (0, s, 0), .2)])
            on_face(b, y + s * .02, s, [[(-.72, .06), (.72, .06), (.43, .75), (-.43, .75)]], "iron")
            on_face(b, y + s * .006, -s, [[(-.72, .06), (.72, .06), (.43, .75), (-.43, .75)]], "iron")
            ang(b, (-.72, y + s * .02, .06), (.72, y + s * .02, .06), .14, (0, s, 0), Z, "iron", .018, caps=True)
        box(b, (-.60, -.42, H - .05), (.60, .42, H), "iron", axis=0)
        z, y = bracket, d / 2
        for x in (-a, a):        # bracket webs with flange angles
            pts = [(y, z - 1.5), (y + .12, z - 1.5), (2.3, z - .38), (2.3, z - .02), (y, z - .02)]
            for k in (-1, 1):
                sheet(b, facing((x + k * .010, 0, 0), (k, 0, 0)), [[(k * u, v) for u, v in pts][::k]], "iron")
                ang(b, (x + k * .01, y + .1, z - 1.5), (x + k * .01, 2.3, z - .38), .09, (k, 0, 0), (0, -.5, 1), "iron", .012)
                ang(b, (x + k * .01, y, z - .02), (x + k * .01, 2.3, z - .02), .09, (k, 0, 0), (0, 0, -1), "iron", .012)
                studs(b, line((x + k * .023, y, z - .075), (x + k * .023, 2.3, z - .075), (k, 0, 0), .2)
                      + [((x + k * .01, y + .08, z - .3 - .25 * i), (k, 0, 0)) for i in range(5)])
        box(b, (-.45, y - .0, z - .02), (.45, 2.35, z), "iron", axis=1)
        for zz in (z - .2, z - 1.3):
            plate(b, facing((0, y, zz), (0, 1, 0)), .86, .3, .014, .004, "iron")
    return fn


def cast_column(H):
    """Slender cast-iron column of the casting shop, turned base and bell capital, head plate for the shed trusses."""
    def fn(b):
        box(b, (-.38, -.38, 0), (.38, .38, .10), "iron", .012, axis=0)
        prof = [(.30, .10), (.30, .20), (.24, .28), (.25, .36), (.20, .44), (.175, .9), (.17, 3.0), (.19, 3.03), (.19, 3.10), (.165, 3.13), (.135, H - 1.3),
                (.17, H - 1.26), (.17, H - 1.18), (.14, H - 1.1), (.16, H - .75), (.27, H - .32), (.29, H - .30), (.29, H - .16)]
        b.lathe(prof, segs=12, mat="iron", caps=(False, False), smooth=35)
        box(b, (-.34, -.9, H - .16), (.34, .9, H), "iron", .012, axis=1)
        studs(b, [((sx * .30, sy * .30, .10), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .035, "iron", 6, 1.1)
        for s in (-1, 1):        # cast brackets towards the trusses
            pts = [(.14, H - 1.05), (.20, H - 1.0), (.34, H - .62), (.60, H - .34), (.86, H - .24), (.86, H - .16), (.14, H - .16)]
            pts = [(s * u, v) for u, v in pts][::s]
            for k in (-1, 1):
                sheet(b, facing((k * .02, 0, 0), (k, 0, 0)), [[(k * u, v) for u, v in pts][::k]], "iron")
            low = [(s * u, v) for u, v in ((.14, H - 1.05), (.20, H - 1.0), (.34, H - .62), (.60, H - .34), (.86, H - .24))]
            for p, q in zip(low, low[1:]):
                bar(b, (0, *p), (0, *q), .10, .025, "iron", up=(0, s, -.6), caps=False)
    return fn


def setts(b, ys=(-4, -2, 0, 2, 4)):
    sheet(b, T(0, 0, 0), cells([-4, -2, 0, 2, 4], ys), "ashlar")


def floor_setts(b):
    """Works floor of granite setts."""
    setts(b)
    for s in range(4):
        with b.at(R("Z", 90 * s)):
            quad(b, [(-4, -4, -.24), (4, -4, -.24), (4, -4, 0), (-4, -4, 0)], "limestone")


def floor_half(b):
    """Half a field, 8 x 4 m, for halls whose depth is no multiple of 8 m."""
    sheet(b, T(0, 0, 0), cells([-4, -2, 0, 2, 4], [-2, 0, 2]), "ashlar")
    for y, s in ((-2, 1), (2, -1)):
        quad(b, [(-4 * s, y, -.24), (4 * s, y, -.24), (4 * s, y, 0), (-4 * s, y, 0)], "limestone")


def floor_plates(b):
    """Cast-iron floor plates 2 x 1 m in staggered rows, for places with hot metal and heavy loads."""
    rng = random.Random(5)
    for j in range(8):
        y = -3.5 + j
        xs = [-4, -2, 0, 2, 4] if j % 2 else [-4, -3, -1, 1, 3, 4]
        for x0, x1 in zip(xs, xs[1:]):
            plate(b, T((x0 + x1) / 2, y, -.03), x1 - x0 - .012, .988, .03, .008, "rust" if rng.random() < .15 else ("gun" if rng.random() < .25 else "iron"))
            studs(b, [((x, y + sy * .42, 0), (0, 0, 1)) for x in (x0 + .09, x1 - .09) for sy in (-1, 1)], .022, "steel", 5, .25)
    box(b, (-4, -4, -.24), (4, 4, -.03), "dark", axis=0)


def channel_setts(b):
    for s in (-1, 1):
        ys = sorted((s * 4, s * 2, s * 1.1))
        setts(b, ys)
        quad(b, [(-4 * -s, s * 4, -.24), (4 * -s, s * 4, -.24), (4 * -s, s * 4, 0), (-4 * -s, s * 4, 0)], "limestone")


def channel_iron(b):
    """Casting runner along X: iron side castings, rammed sand lining, melt 0.9 m wide and 0.35 m below the floor."""
    for s in (-1, 1):
        for i in range(4):
            lo, hi = sorted((s * .62, s * 1.1))
            box(b, (-4 + 2 * i + .006, lo, -.5), (-2 + 2 * i - .006, hi, .05), "iron", .012, axis=0)
            studs(b, [((-3 + 2 * i + k, s * .98, .05), (0, 0, 1)) for k in (-.85, .85)], .035, "iron", 6, .8)
        q = [(-4, s * .64, -.02), (4, s * .64, -.02), (4, s * .42, -.60), (-4, s * .42, -.60)]
        quad(b, q[::-1] if s < 0 else q, "dark")
    sheet(b, facing((0, 0, -.35), (0, 0, 1)), cells([-4, -2, 0, 2, 4], [-.51, .51]), "heat")
    for x in (-4, 4):
        s = 1 if x > 0 else -1
        sheet(b, facing((x, 0, 0), (s, 0, 0)), [[(-1.1, -.62), (1.1, -.62), (1.1, -.35), (-1.1, -.35)]], "dark")
    box(b, (-4, -1.1, -.62), (4, 1.1, -.58), "dark", axis=0)


# ================================================================ catwalks: 2 m wide, walking surface at z = 0
RAILH = 1.1


def deck(b, x0, x1, y0=-1, y1=1):
    """Grating of flat bars on cross joists between two channels."""
    n = round((x1 - x0) / .125)
    w = (x1 - x0) / n
    for i in range(n):
        x = x0 + (i + .5) * w
        bar(b, (x, y0 + .02, -.02), (x, y1 - .02, -.02), w * .55, .04, "gun", caps=False)
    for s, y in ((1, y0), (-1, y1)):
        channel(b, (x0, y, -.12), (x1, y, -.12), .08, .24, "iron", .014, out=(0, s, 0))
    for x in linspace(x0 + .25, x1 - .25, max(2, round((x1 - x0) / 1.3) + 1)):
        tee(b, (x, y0 + .02, -.041), (x, y1 - .02, -.041), .10, .12, "iron", .012, caps=False)


def edge_rivets(b, p, q, nrm):
    studs(b, line(p, q, nrm, .4), .026)


def cw_straight(L):
    def fn(b):
        deck(b, -L / 2, L / 2)
        for s in (-1, 1):
            railing(b, [(-L / 2, s * .95, 0), (L / 2, s * .95, 0)], RAILH, 1.33 if L > 2 else 1.0, ends=(True, False))
            edge_rivets(b, (-L / 2, s, -.12), (L / 2, s, -.12), (0, s, 0))
    return fn


def cw_mount(b):
    """Two metres of catwalk with a cast pivot plate for the gun turret, carried by two extra joists."""
    cw_straight(2)(b)
    b.lathe([(.78, -.04), (.78, .025), (.74, .04), (.60, .04), (.60, .03), (0, .03)], segs=20, mat="iron", caps=(False, False), smooth=30)
    studs(b, [((.68 * math.cos(a), .68 * math.sin(a), .04), (0, 0, 1)) for a in (TAU * i / 12 for i in range(12))], .032, "steel", 6, 1.0)
    for y in (-.5, .5):
        ibeam(b, (-.98, y, -.14), (.98, y, -.14), .12, .19, "iron", .014, caps=False)


def cw_corner(b):
    """Joins the sides -X and +Y."""
    deck(b, -1, 1)
    railing(b, [(-1, -.95, 0), (.95, -.95, 0), (.95, 1, 0)], RAILH, 1.0, ends=(True, False))
    edge_rivets(b, (-1, -1, -.12), (1, -1, -.12), (0, -1, 0))
    channel(b, (1, -1, -.12), (1, 1, -.12), .08, .24, "iron", .014, out=(-1, 0, 0))


def cw_tee(b):
    """Open to -X, +X and +Y."""
    deck(b, -1, 1)
    railing(b, [(-1, -.95, 0), (1, -.95, 0)], RAILH, 1.0, ends=(True, False))
    edge_rivets(b, (-1, -1, -.12), (1, -1, -.12), (0, -1, 0))


def cw_end(b):
    """Open to -X only."""
    deck(b, -1, 1)
    railing(b, [(-1, -.95, 0), (.95, -.95, 0), (.95, .95, 0), (-1, .95, 0)], RAILH, 1.0)
    channel(b, (1, -1, -.12), (1, 1, -.12), .08, .24, "iron", .014, out=(-1, 0, 0))
    for s in (-1, 1):
        edge_rivets(b, (-1, s, -.12), (1, s, -.12), (0, s, 0))


def cw_bracket(b):
    """Carries a catwalk on a wall whose axis is 2 m away towards +Y. Hangs under the deck: cantilever joist and strut."""
    ibeam(b, (0, -.98, -.34), (0, 1.56, -.34), .14, .20, "iron", .014)
    for k in (-1, 1):
        ang(b, (k * .012, -.75, -.44), (k * .012, 1.52, -1.85), .10, (k, 0, 0), (0, .5, 1), "iron", .012)
        sheet(b, facing((k * .010, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in ((-.95, -.43), (-.35, -.43), (-.42, -.72), (-.75, -.62))][::-k]], "iron")
    box(b, (-.18, 1.53, -2.05), (.18, 1.56, -.15), "iron", axis=2)
    studs(b, [((k * .12, 1.53, z), (0, -1, 0)) for k in (-1, 1) for z in (-.2, -.52, -1.35, -1.98)], .032, "iron", 6, .9)


def trestle(b):
    """Support for catwalks and landings, 3 m high, stackable. Stands across the walk (legs at y = +-0.85)."""
    for s in (-1, 1):
        ibeam(b, (0, s * .85, .02), (0, s * .85, 2.78), .16, .16, "iron", .014, caps=False)
        for z in (0, 2.76):
            box(b, (-.17, s * .85 - .17, z), (.17, s * .85 + .17, z + .02), "iron", axis=0)
        studs(b, [((kx * .12, s * .85 + ky * .12, .02), (0, 0, 1)) for kx in (-1, 1) for ky in (-1, 1)], .024, "iron", 5, .9)
        ang(b, (s * .03, -.85, .30), (s * .03, .85, 2.50), .08, (s, 0, 0), (0, -1, 1), "iron", .010) if s > 0 else \
            ang(b, (s * .03, .85, .30), (s * .03, -.85, 2.50), .08, (s, 0, 0), (0, 1, 1), "iron", .010)
    ibeam(b, (0, -1.0, 2.88), (0, 1.0, 2.88), .14, .20, "iron", .014)
    plate(b, facing((.035, 0, 1.4), (1, 0, 0)), .26, .26, .012, .003, "iron")


def stairs(b):
    """Flight of 3 m height on 4 m length: channel strings, grating treads, tube rails."""
    n = 12
    d = V((4, 0, 3)).normalized()
    up = V((-3, 0, 4)).normalized()
    for s in (-1, 1):
        y = s * .98
        pts = [(-2.0, 0), (-1.66, 0), (2.0, 2.745), (2.0, 3.0)]
        for k in (-1, 1):
            on_face(b, y + k * .007, k, [pts], "iron")
        for p, q, o in (((-2.0, y, 0), (2.0, y, 3.0), -1), ((-1.66, y, 0), (2.0, y, 2.745), 1)):
            bar(b, V(p) + V((0, -s * .03, 0)), V(q) + V((0, -s * .03, 0)), .075, .014, "iron", up=up, caps=False)
        p, q = V((-1.85, s * .95, .13)), V((1.9, s * .95, 2.94))
        for h, r, m in ((1.05, .022, "steel"), (.55, .018, "iron")):
            b.tube([p + Z * h, q + Z * h + d * .08], r, segs=5, mat=m, caps=(False, False))
        for i in range(4):
            c = p.lerp(q, i / 3) - Z * .08
            b.tube([c, c + Z * 1.13], .020, segs=5, mat="iron", caps=(False, False))
            studs(b, [(c + Z * 1.14, (0, 0, 1))], .032, "iron", 5)
    for i in range(n):           # treads of three flat bars with a nosing
        x, z = -2 + 4 / n * (i + .5), 3 / n * (i + 1)
        for k in range(4):
            bar(b, (x - .14 + .088 * k, -.97, z - .02), (x - .14 + .088 * k, .97, z - .02), .062, .035, "gun", caps=False)
        bar(b, (x - .17, -.97, z - .03), (x - .17, .97, z - .03), .012, .06, "steel", caps=False)


def ladder3(b):
    """Ladder of 3 m, stackable, in front of a wall (wall towards +Y, 0.5 m behind the rungs), with safety hoops."""
    ladder(b, (0, 0, 0), (0, 0, 3), .5, .30)
    for s in (-1, 1):
        for z in (.4, 1.9):
            bar(b, (s * .25, 0, z), (s * .25, .5, z), .05, .010, "iron")
    for z in (.75, 1.75, 2.75):
        pts = [(.25, 0), (.40, -.22), (.36, -.56), (0, -.74), (-.36, -.56), (-.40, -.22), (-.25, 0)]
        for p, q in zip(pts, pts[1:]):
            bar(b, (*p, z), (*q, z), .008, .05, "iron", caps=False)
    for x, y in ((-.36, -.56), (0, -.74), (.36, -.56)):
        bar(b, (x, y, 0), (x, y, 3), .04, .008, "iron", up=(x, y, 0), caps=False)


# ================================================================ pipes: gas and steam mains of 0.6 m, axis at z = 0
PR = .30


def joint(b, p, d):
    """Half a flange at the border of a module; its neighbour brings the other half."""
    flange(b, V(p) - V(d) * .024, d, PR, "iron", 14, .048, 10)


def main(b, pts, smooth_segs=14):
    b.tube(pts, PR, segs=smooth_segs, mat="iron", caps=(False, False))


def seam(b, x0, x1, a=.6):
    """Riveted lap joint along the pipe."""
    n = (0, math.cos(a), math.sin(a))
    studs(b, line((x0, PR * n[1], PR * n[2]), (x1, PR * n[1], PR * n[2]), n, .12), .016)


def pipe_straight(b):
    main(b, [(-2, 0, 0), (2, 0, 0)])
    for s in (-1, 1):
        joint(b, (s * 2, 0, 0), (s, 0, 0))
    for x in (-.7, .7):
        with b.at(T(x - .05, 0, 0) @ R("Y", 90)):
            band(b, PR, 0, .10, .012, 14, "iron")
        studs(b, [((x + k * .025, (PR + .012) * math.cos(a), (PR + .012) * math.sin(a)), (0, math.cos(a), math.sin(a))) for k in (-1, 1) for a in (TAU * i / 14 for i in range(14))], .013)
    seam(b, -1.9, 1.9)


def pipe_bend(b):
    """Segmental quarter bend between the sides -X and +Y of a 2 x 2 m field."""
    arc = [(-1 + math.sin(t), 1 - math.cos(t), 0) for t in linspace(0, math.pi / 2, 6)]
    main(b, arc)
    joint(b, (-1, 0, 0), (-1, 0, 0))
    joint(b, (0, 1, 0), (0, 1, 0))
    for i in range(1, 5):        # lap seams of the segments
        d = (V(arc[i + 1]) - V(arc[i - 1])).normalized()
        with b.at(aim(V(arc[i]) - d * .035, V(arc[i]) + d)):
            band(b, PR, 0, .07, .010, 14, "iron")


def pipe_tee(b):
    """Open to -X, +X and +Y."""
    main(b, [(-1, 0, 0), (1, 0, 0)])
    main(b, [(0, .1, 0), (0, 1, 0)])
    for s in (-1, 1):
        joint(b, (s, 0, 0), (s, 0, 0))
    joint(b, (0, 1, 0), (0, 1, 0))
    with b.at(aim((0, .30, 0), (0, 2, 0))):
        b.lathe([(.42, 0), (.35, .05), (PR + .005, .14)], segs=14, mat="iron", caps=(False, False))


def pipe_valve(b):
    """Gate valve with bonnet, yoke, steel spindle and a pressure gauge; the hand wheel is its own node."""
    for s in (-1, 1):
        main(b, [(s, 0, 0), (s * .2, 0, 0)])
        joint(b, (s, 0, 0), (s, 0, 0))
        flange(b, (s * .40, 0, 0), (s, 0, 0), PR, "iron", 14, .09, 10)
    with b.at(R("Z", 90)):
        b.lathe([(.0, -.42), (.24, -.40), (.34, -.25), (.36, .0), (.34, .22), (.26, .34), (.33, .35), (.33, .42), (.14, .43), (.11, .62), (.06, .64), (.06, .68)], segs=14,
                mats=["iron"] * 8 + ["brass", "brass", "brass"], caps=(False, True))
    studs(b, [((.29 * math.cos(a), .29 * math.sin(a), .42), (0, 0, 1)) for a in (TAU * i / 8 for i in range(8))], .024, "steel", 6, 1)
    for s in (-1, 1):
        box(b, (s * .20 - .02, -.035, .42), (s * .20 + .02, .035, .90), "iron", caps=False)
    box(b, (-.23, -.045, .88), (.23, .045, .94), "iron", .008)
    b.cyl((0, 0, .6), (0, 0, 1.12), .022, segs=6, mat="steel", bevel=0)
    b.tube([(.62, -.18, .22), (.62, -.24, .32), (.62, -.24, .46)], .014, segs=5, mat="copper", caps=(False, False))
    with b.at(facing((.62, -.22, .56), (0, -1, 0))):
        b.lathe([(.105, 0), (.115, .01), (.115, .055), (.10, .062), (.096, .050), (0, .050)], segs=14, mats=["brass", "brass", "brass", "brass", "bone"], caps=(True, False))
        bar(b, (-.02, -.03, .054), (.045, .06, .054), .010, .004, "dark", caps=False)


def pipe_hanger(b):
    """Wall bracket with a strap; the wall axis is 1 m away towards +Y."""
    with b.at(T(-.04, 0, 0) @ R("Y", 90)):
        band(b, PR, 0, .08, .014, 14, "iron")
    for s in (-1, 1):
        b.tube([(0, s * .34, -.38), (0, s * .33, 0)], .014, segs=5, mat="steel")
    ibeam(b, (0, -.42, -.42), (0, .58, -.42), .12, .12, "iron", .012)
    for k in (-1, 1):
        ang(b, (k * .01, -.25, -.48), (k * .01, .56, -1.05), .07, (k, 0, 0), (0, .5, 1), "iron", .010)
    box(b, (-.15, .55, -1.2), (.15, .58, -.25), "iron", axis=2)
    studs(b, [((k * .10, .55, z), (0, -1, 0)) for k in (-1, 1) for z in (-.30, -.62, -1.14)], .026, "iron", 6, .9)


# ================================================================ fan, lamps
def fan_frame(b):
    """Extractor fan 4 x 4 m, 0.9 m deep. Its back lies on the plane y = 0, middle of the lower edge is the origin; blows towards -Y."""
    r, n = 1.72, 24
    hole = [(r * math.cos(TAU * (i + .5) / n), 2 + r * math.sin(TAU * (i + .5) / n)) for i in range(n)]

    def sq(x, z):                # point on the square border in the same direction
        k = 2 / max(abs(x), abs(z - 2))
        return x * k, 2 + (z - 2) * k
    polys = []
    for p, q in zip(hole, hole[1:] + hole[:1]):
        a, c = sq(*p), sq(*q)
        poly = [p, a, c, q]
        if abs(a[0] - c[0]) > 1e-4 and abs(a[1] - c[1]) > 1e-4:
            poly = [p, a, (math.copysign(2, a[0] + c[0]), 2 + math.copysign(2, a[1] + c[1] - 4)), c, q]
        polys.append(poly)
    on_face(b, -.88, -1, polys, "iron")
    b.add([(x, y, z) for y in (-.88, 0) for x, z in hole], [[(i + 1) % n, i, n + i, n + (i + 1) % n][::-1] for i in range(n)], "iron", smooth=60)
    for a in range(4):
        with b.at(T(0, 0, 2), R("Y", 90 * a)):
            quad(b, [(-2, -.88, -2), (-2, 0, -2), (2, 0, -2), (2, -.88, -2)][::-1], "iron")
            ang(b, (-2, -.89, -2), (2, -.89, -2), .10, Z, Y, "iron", .012)
            studs(b, line((-2, -.89, -1.95), (2, -.89, -1.95), (0, -1, 0), .2))
    with b.at(T(0, -.88, 2) @ R("X", 90)):
        b.lathe([(r, -.01), (r + .09, 0), (r + .09, .014), (r, .014)], segs=n, mat="iron", caps=(False, False), smooth=20)
        studs(b, [(((r + .05) * math.cos(a), (r + .05) * math.sin(a), .014), (0, 0, 1)) for a in (TAU * i / 40 for i in range(40))])
        for q in (.35, .62, .88):                        # guard of round bars
            torus(b, T(0, 0, .05), r * q, .010, 18, 3, "steel")
        for i in range(8):
            t = TAU * (i + .5) / 8
            d = V((math.cos(t), math.sin(t), 0))
            bar(b, d * .2 + Z * .035, d * (r + .07) + Z * .035, .035, .012, "iron", caps=False)
    for s in (-1, 1):            # bearing beams behind the blades
        channel(b, (-r, -.18, 2 + s * .14), (r, -.18, 2 + s * .14), .07, .14, "iron", .012, out=(0, 1, 0), caps=False)
    b.cyl((0, -.05, 2), (0, -.30, 2), .16, segs=12, mat="iron", bevel=0)
    sheet(b, facing((0, -.02, 2), (0, -1, 0)), [[(x, z - 2) for x, z in hole]], "dark")


def fan_blades(b):
    with b.at(T(0, -.5, 2) @ R("X", 90)):
        b.lathe([(.24, -.16), (.27, -.12), (.27, .12), (.22, .17), (.10, .19), (.10, .26), (0, .27)], segs=14, mats=["iron"] * 4 + ["steel", "steel"], caps=(True, False))
        for i in range(6):
            with b.at(R("Z", 60 * i)):
                rows = [[V((x, w * k, z)) for x, w, z in ((.26, .14, k * .10), (.8, .30, k * .16), (1.35, .38, k * .14), (1.64, .34, k * .11))] for k in (-1, 1)]
                vs = [q for r0 in rows for q in r0]
                f = [[j, j + 1, 5 + j, 4 + j] for j in range(3)]
                b.add(vs, f, "iron", smooth=40)
                b.add([v - Z * .012 for v in vs], [g[::-1] for g in f], "iron", smooth=40)
                studs(b, [((.36 + .1 * j, k * .07, .06 * k + .012), (0, 0, 1)) for k in (-1, 1) for j in range(3)], .022)


def wall_lamp(b):
    """Gas bracket; wall plane at y = 0, lamp towards -Y, origin at the wall plate."""
    with b.at(facing((0, 0, 0), (0, -1, 0))):
        b.lathe([(.11, 0), (.11, .018), (.05, .03), (.03, .06)], segs=10, mat="iron", caps=(False, True), smooth=30)
    p = V((0, -.85, .30))
    b.tube(bezier([(0, -.04, 0), (0, -.45, .05), (0, -.72, .40), p + Z * .08, p], 4), .018, segs=6, mat="iron", caps=(False, False))
    b.tube(bezier([(0, -.04, -.06), (0, -.30, -.02), (0, -.48, .07)], 3), .012, segs=5, mat="iron", caps=(False, False))
    lantern(b, p, .95)


def hall_lamp(b):
    """Gas lamp under an enamelled reflector on a 4 m drop pipe, origin at the truss."""
    b.tube([(0, 0, 0), (0, 0, -4)], .017, segs=5, mat="iron", caps=(False, False))
    with b.at(T(0, 0, -4)):
        b.lathe([(.46, -.24), (.47, -.235), (.44, -.20), (.24, -.07), (.10, 0), (.08, .12), (.02, .14)], segs=16, mat="green", caps=(False, False))
        b.lathe([(.46, -.24), (.43, -.20), (.23, -.075), (.09, -.02)], segs=16, mat="bone", caps=(False, False))
        b.lathe([(0, -.24), (.045, -.20), (.055, -.13), (.03, -.05), (.025, 0)], segs=7, mat="glow_gold", caps=(False, False))


# ================================================================ crane
def runway(b):
    """Crane girder, 16 m, riveted plate girder on the column brackets. Foot at z = 0, rail top at 1.2 m."""
    t = .012
    for s in (-1, 1):
        k = (0, s, 0)
        sheet(b, facing((0, s * t, 0), k), cells(linspace(-8, 8, 5), [.02, 1.06]), "iron")
        ang(b, (-8, s * t, .02), (8, s * t, .02), .13, k, Z, "iron", .016)
        ang(b, (-8, s * t, 1.08), (8, s * t, 1.08), .13, k, -Z, "iron", .016)
        studs(b, [q for z in (.095, 1.005) for q in line((-8, s * (t + .016), z), (8, s * (t + .016), z), k, .3)])
        for i in range(16):
            x = -7.5 + i
            ang(b, (x, s * (t + .016), .04), (x, s * (t + .016), 1.06), .09, (1, 0, 0), k, "iron", .012)
    for z in (0, 1.08):
        box(b, (-8, -.20, z), (8, .20, z + .02), "iron", axis=0)
    section(b, [(-.07, 0), (.07, 0), (.02, .03), (.02, .055), (.04, .065), (.04, .10), (-.04, .10), (-.04, .065), (-.02, .055), (-.02, .03)],
            (-8, 0, 1.10), (8, 0, 1.10), mat="steel", smooth=20)


def box_girder(b, x, L, z0, z1, w, pitch=.25):
    """Box girder along Y with flange angles outside."""
    box(b, (x - w / 2, -L, z0 + .02), (x + w / 2, L, z1 - .02), "iron", axis=1)
    for z in (z0, z1 - .02):
        box(b, (x - w / 2 - .09, -L, z), (x + w / 2 + .09, L, z + .02), "iron", axis=1)
    for s in (-1, 1):
        xx, k = x + s * w / 2, (s, 0, 0)
        ang(b, (xx, -L, z0 + .02), (xx, L, z0 + .02), .09, k, Z, "iron", .012)
        ang(b, (xx, -L, z1 - .02), (xx, L, z1 - .02), .09, k, -Z, "iron", .012)
        if s * x > 0:            # the inner faces are seen from below only
            studs(b, [q for z in (z0 + .07, z1 - .07) for q in line((xx + s * .012, -L, z), (xx + s * .012, L, z), k, pitch)])
        n = round(2 * L) if s * x > 0 else 8
        for i in range(0, n):
            y = -L + (i + .5) * 2 * L / n
            tee(b, (xx + s * .07, y, z0 + .03), (xx + s * .07, y, z1 - .03), .09, .07, "iron", .012, up=k, caps=False)


def flanged_wheel(b, p, ax, r, w=.12, mat="steel", segs=16):
    """Crane wheel with flanges on both sides; p is its middle, ax the axle."""
    with b.at(aim(V(p) - V(ax) * w / 2, V(p) + V(ax))):
        b.lathe([(r * .25, -.01), (r * 1.16, 0), (r * 1.16, .015), (r, .025), (r, w - .025), (r * 1.16, w - .015), (r * 1.16, w), (r * .25, w + .01)], segs=segs, mat=mat,
                smooth=30)


def crane_bridge(b):
    """Overhead travelling crane, 16 m span: two box girders, end carriages, cross shaft, gallery and driver's cab."""
    for s in (-1, 1):
        x = s * 1.15
        box_girder(b, x, 8.35, .12, 1.25, .36)
        box(b, (x - .025, -7.9, 1.25), (x + .025, 7.9, 1.33), "steel", axis=1)
    for s in (-1, 1):            # end carriages
        y = s * 8
        for k in (-1, 1):
            channel(b, (-2.0, y + k * .18, .34), (2.0, y + k * .18, .34), .10, .44, "iron", .016, out=(0, k, 0))
            studs(b, line((-2.0, y + k * .198, .34), (2.0, y + k * .198, .34), (0, k, 0), .25))
        for z in (.12, .555):
            box(b, (-2.0, y - .28, z), (2.0, y + .28, z + .014), "iron", axis=0)
        for x in (-1.6, 1.6):
            flanged_wheel(b, (x, y, .30), (0, 1, 0), .30)
            for k in (-1, 1):
                with b.at(facing((x, y + k * .28, .30), (0, k, 0))):
                    b.lathe([(.15, 0), (.15, .04), (.09, .08), (0, .08)], segs=10, mat="iron", caps=(False, False), smooth=30)
        for x in (-1, 1):        # buffers
            with b.at(facing((x * 2.0, y, .34), (x, 0, 0))):
                b.lathe([(.06, 0), (.06, .14), (.13, .15), (.13, .19), (0, .20)], segs=10, mat="iron", caps=(False, False), smooth=30)
    b.tube([(-1.58, -7.9, .95), (-1.58, 7.9, .95)], .035, segs=6, mat="steel")      # cross shaft
    for y in (-7.4, -2.5, 2.5, 7.4):
        box(b, (-1.66, y - .07, .70), (-1.33, y + .07, 1.03), "iron", .01)
    gear(b, facing((-1.62, -6.9, .95), (-1, 0, 0)), .34, 18, .07, 4, "iron", .18, "iron")
    for i in range(32):          # gallery on the +X side
        y = -7.75 + i * .5
        box(b, (1.34, y - .23, 1.06), (2.08, y + .23, 1.09), "gun", axis=1, caps=False)
    channel(b, (2.10, -8, 1.02), (2.10, 8, 1.02), .07, .14, "iron", .012, out=(-1, 0, 0))
    for i in range(9):
        y = -7.9 + i * 1.975
        ang(b, (1.33, y, .45), (2.08, y, .96), .06, (0, 1, 0), (-.5, 0, 1), "iron", .01)
    railing(b, [(2.07, -8, 1.09), (2.07, 8, 1.09)], 1.0, 2.0, kick=False)
    # driver's cab under the +Y end
    x0, x1, y0, y1, z0, z1 = .5, 2.1, 4.9, 6.7, -2.1, .05
    box(b, (x0, y0, z0), (x1, y1, z0 + .08), "iron", axis=1)
    box(b, (x0 - .06, y0 - .06, z1 - .05), (x1 + .06, y1 + .06, z1), "iron", axis=1)
    for x in (x0 + .03, x1 - .03):
        for y in (y0 + .03, y1 - .03):
            box(b, (x - .03, y - .03, z0), (x + .03, y + .03, .2), "iron", caps=False)
    for q, n, w in (((1.3, y0, 0), (0, -1, 0), x1 - x0), ((1.3, y1, 0), (0, 1, 0), x1 - x0), ((x0, 5.8, 0), (-1, 0, 0), y1 - y0), ((x1, 5.8, 0), (1, 0, 0), y1 - y0)):
        with b.at(facing(q, n)):
            plate(b, T(0, z0 + .50, 0), w, .86, .012, .003, "green")
            studs(b, [v for z in (z0 + .12, z0 + .88) for v in line((-w / 2, z, .012), (w / 2, z, .012), Z, .2)], .018)
            quad(b, [(-w / 2, z0 + .07, -.01), (-w / 2, z0 + .93, -.01), (w / 2, z0 + .93, -.01), (w / 2, z0 + .07, -.01)], "iron")
        with b.at(facing(q, n) @ R("X", -90)):       # glazing() works in X/Z
            glazing(b, linspace(-w / 2, w / 2, 5), linspace(z0 + .95, z1 - .06, 4), 0, "glass", 0, 0, 7)
            bar(b, (-w / 2, 0, z0 + .95), (w / 2, 0, z0 + .95), .06, .05, "iron", caps=False)


def crane_trolley(b):
    """Crab: frame on four wheels, rope drum, gearing and a small steam engine."""
    for s in (-1, 1):
        channel(b, (s * 1.28, -1.3, 1.66), (s * 1.28, 1.3, 1.66), .09, .24, "iron", .014, out=(-s, 0, 0))
        for y in (-.9, .9):
            flanged_wheel(b, (s * 1.15, y, 1.53), (1, 0, 0), .20, .10)
        box(b, (s * .98 - .05, -.34, 1.78), (s * .98 + .05, .34, 1.84), "iron", axis=1)
        pts = [(-.30, 1.84), (.30, 1.84), (.12, 2.32), (-.12, 2.32)]
        for k in (-1, 1):
            sheet(b, facing((s * .98 + k * .035, 0, 0), (k, 0, 0)), [[(k * y, z) for y, z in pts][::k]], "iron")
        b.add([(s * .98 + kx, y, z) for kx in (-.035, .035) for y, z in pts], [[1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "iron")
    for y in (-1.25, 1.25):
        channel(b, (-1.27, y, 1.66), (1.27, y, 1.66), .09, .24, "iron", .014, out=(0, -1 if y > 0 else 1, 0))
    with b.at(T(-.9, 0, 2.15) @ R("Y", 90)):        # drum with rope
        g = [(.27 + (.02 if i % 2 else 0), .10 + .1 * i) for i in range(17)]
        b.lathe([(.42, 0), (.42, .05), (.27, .06)] + g + [(.27, 1.74), (.42, 1.75), (.42, 1.80)], segs=14, mats=["iron"] * 3 + ["steel"] * 16 + ["iron"] * 3, smooth=30)
    gear(b, facing((1.06, 0, 2.15), (1, 0, 0)), .50, 18, .07, 5, "iron", .14, "iron")
    gear(b, facing((1.06, -.58, 1.98), (1, 0, 0)), .12, 9, .07, 0, "iron", .5, "iron")
    for x in (-.45, .45):        # twin engine: cylinders, rods, valve chests
        b.cyl((x, 1.15, 1.95), (x, .78, 1.95), .13, segs=10, mat="iron", bevel=0)
        b.cyl((x, 1.18, 1.95), (x, 1.15, 1.95), .155, segs=10, mat="brass", bevel=0)
        b.cyl((x, .78, 1.95), (x, .75, 1.95), .155, segs=10, mat="brass", bevel=0)
        b.cyl((x, .78, 1.95), (x, .45, 2.0), .020, segs=5, mat="steel", bevel=0)
        box(b, (x - .07, .80, 2.06), (x + .07, 1.12, 2.18), "iron", .01)
    with b.at(T(0, -.95, 1.72)):                     # upright boiler
        b.lathe([(.32, 0), (.32, .95), (.26, 1.05), (.09, 1.10), (.09, 1.55), (.12, 1.56), (.12, 1.62), (.08, 1.62)], segs=14, mat="iron", caps=(True, False), smooth=35)
        for z in (.05, .5, .9):
            band(b, .32, z, .05, .010, 14)
            studs(b, around(.33, z + .025, 12), .014)


LZ = -5.0                       # trunnion axis of the ladle


def crane_hoist(b):
    """Ropes, sheave block and the ladle beam with its two laminated hooks."""
    z = LZ + 2.75
    for x in (-.5, -.3, .3, .5):
        b.tube([(x, -.24 if abs(x) > .4 else .24, 2.1), (x, -.14 if abs(x) > .4 else .14, z + .45)], .018, segs=4, mat="steel", caps=(False, False))
    for s in (-1, 1):
        box(b, (-1.95, s * .11 - .02, z - .24), (1.95, s * .11 + .02, z + .24), "iron", axis=0)
        studs(b, [((x, s * .13, z + dz), (0, s, 0)) for x in (-1.5, -1.1, -.7, .7, 1.1, 1.5) for dz in (-.15, .15)], .028)
        box(b, (-.28, s * .18 - .012, z - .15), (.28, s * .18 + .012, z + .62), "iron", .01, axis=2)
    for x in (-.4, .4):
        with b.at(T(x - .05, 0, z + .42) @ R("Y", 90)):
            b.lathe([(.06, 0), (.28, 0), (.28, .02), (.24, .04), (.24, .06), (.28, .08), (.28, .10), (.06, .10)], segs=16, mat="iron", caps=(True, True), smooth=30)
    b.cyl((-.5, 0, z + .42), (.5, 0, z + .42), .05, segs=8, mat="steel", bevel=0)
    for s in (-1, 1):
        x = s * 1.72
        hook_path = [(0, z + .15), (0, LZ + .9), (-.03, LZ + .55), (-.17, LZ + .25), (-.20, LZ - .0), (-.08, LZ - .20), (.10, LZ - .18), (.20, LZ + .02), (.21, LZ + .16)]
        b.tube([(x, y, zz) for y, zz in bezier_2d(hook_path)], [.11] * 12 + [.10] * 8 + [.085, .08, .07, .06, .05], segs=4, mat="iron", squash=.75)


def bezier_2d(pts):
    return [(p.x, p.y) for p in bezier([(a, c, 0) for a, c in pts], 3)]


def ladle(b):
    """Casting ladle: riveted shell with a trunnion band, brick lining and melt; turns about the X axis."""
    z = LZ - .1
    with b.at(T(0, 0, z)):
        b.lathe([(0, -1.55), (.96, -1.55), (1.02, -1.50), (1.26, .98), (1.30, .98), (1.30, 1.04), (1.13, 1.04), (1.10, .70)], segs=24,
                mats=["iron"] * 5 + ["rust", "dark"], caps=(False, False), smooth=30)
        b.lathe([(1.11, .72), (0, .72)], segs=24, mat="heat", caps=(False, False))
        def r(h):
            return 1.02 + (h + 1.5) * .24 / 2.48
        for h, w in ((-1.35, .12), (-.22, .40), (.72, .12)):
            band(b, r(h), h, w, .022, 24, "iron", r(h + w))
            for zz in ((h + .05, h + w - .05) if w > .2 else (h + w / 2,)):
                studs(b, around(r(zz) + .022, zz, 28), .024)
        for a in (.5, 2.6, 4.4):
            n = (math.cos(a), math.sin(a), 0)
            studs(b, [q for d in (-.05, .05) for q in line(((r(-1.2)) * math.cos(a + d), r(-1.2) * math.sin(a + d), -1.2), (r(.68) * math.cos(a + d), r(.68) * math.sin(a + d), .68), n, .16)], .020)
        o = [(-.26, -1.20, .80), (.26, -1.20, .80), (.14, -1.62, .98), (-.14, -1.62, .98), (-.40, -1.16, 1.06), (.40, -1.16, 1.06), (.22, -1.66, 1.12), (-.22, -1.66, 1.12)]
        b.add(o, [[3, 2, 1, 0], [1, 2, 6, 5], [3, 0, 4, 7], [0, 1, 2, 3], [5, 6, 2, 1], [7, 4, 0, 3]], "iron", smooth=10)
        for s in (-1, 1):
            b.cyl((s * 1.15, 0, .1), (s * 1.95, 0, .1), .13, segs=12, mat="steel", bevel=0)
            b.cyl((s * 1.15, 0, .1), (s * 1.32, 0, .1), .27, segs=12, mat="iron", bevel=0)
            studs(b, [((s * 1.32, .2 * math.cos(a), .1 + .2 * math.sin(a)), (s, 0, 0)) for a in (TAU * i / 8 for i in range(8))], .026)
        gear(b, facing((2.0, 0, .1), (1, 0, 0)), .46, 16, .07, 5, "iron", .15, "iron")


# ================================================================ assets
def masonry(brick, iron, **more):
    """Brick part, iron part and panes; the two solid parts darken each other."""
    out = {"masonry": Node(brick, material="env.works_brick", near=("iron",)), "iron": Node(keep(iron, False), near=("masonry",))}
    if more.get("glass", True):
        out["glass"] = Node(keep(iron, True), material="window_glass", near=("iron",))
    return out


def glazed(fn, name="iron"):
    return {name: Node(keep(fn, False)), "glass": Node(keep(fn, True), material="window_glass", near=(name,))}


def gate_nodes():
    out = masonry(gate_brick, gate_iron, glass=False)
    for s, n in ((1, "leaf_l"), (-1, "leaf_r")):
        p = (s * 5.15, -.9, 0)
        out[n] = Node(keep(leaf(s), False), pivot=p)
        out[n + "_glass"] = Node(keep(leaf(s), True), pivot=p, parent=n, material="window_glass", near=(n,))
    return out


AO = 1.1
ASSETS = {
    "foundry_wall_base": Asset(nodes=masonry(lambda b: brick_wall(b, 8, niches=N_TWO), base8_iron, glass=False), size=(8, None, 12), ao=AO),
    "foundry_wall_window": Asset(nodes=masonry(lambda b: brick_wall(b, 8, ops=[W_BIG]), window8_iron), size=(8, None, 12), ao=AO),
    "foundry_wall_narrow": Asset(nodes=masonry(lambda b: brick_wall(b, 4, ops=N_ONE), base4_iron), size=(4, None, 12), ao=AO),
    "foundry_wall_corner": Asset(nodes=masonry(corner12, corner12_iron, glass=False), size=(None, None, 12), ao=AO),
    "foundry_wall_gate": Asset(nodes=gate_nodes(), size=(16, None, 12), ao=AO),
    "foundry_upper_8": Asset(nodes=glazed(upper(8)), size=(8, None, 8), ao=.6),
    "foundry_upper_4": Asset(nodes=glazed(upper(4)), size=(4, None, 8), ao=.6),
    "foundry_upper_corner": Asset(build=corner8, ao=.6),
    "foundry_gable": Asset(nodes=glazed(gable), size=(40, None, 8), ao=.6),
    "foundry_truss": Asset(build=truss, size=(None, 39.8, 8), ao=.5),
    "foundry_roof_panel": Asset(build=roof_panel, size=(8, 10, None), ao=.6),
    "foundry_roof_skylight": Asset(nodes=glazed(roof_skylight), size=(8, 10, None), ao=.6),
    "foundry_roof_sawtooth": Asset(nodes=glazed(sawtooth), size=(8, 10, 4.2), ao=.6),
    "foundry_roof_sawtooth_side": Asset(build=sawtooth_side, size=(None, 10, None), ao=.6),
    "foundry_roof_vent": Asset(build=ridge_vent, size=(8, None, None), ao=.4),
    "foundry_roof_gutter": Asset(build=gutter, size=(8, None, None), ao=.4),
    "foundry_column_20": Asset(build=stanchion(20, 12.8), size=(None, None, 20), ao=.6),
    "foundry_column_12": Asset(build=cast_column(12), size=(None, None, 12), ao=.5),
    "foundry_floor": Asset(build=floor_setts, material="env.works_brick", size=(8, 8, None), ao=.5),
    "foundry_floor_half": Asset(build=floor_half, material="env.works_brick", size=(8, 4, None), ao=.5),
    "foundry_floor_plates": Asset(build=floor_plates, size=(8, 8, None), ao=.3),
    "foundry_floor_channel": Asset(nodes={"setts": Node(channel_setts, material="env.works_brick", near=("iron",)), "iron": Node(channel_iron)}, size=(8, 8, None), ao=.5),
    "foundry_catwalk_straight": Asset(build=cw_straight(4), size=(4, 2, None), ao=.4),
    "foundry_catwalk_mount": Asset(build=cw_mount, size=(2, 2, None), ao=.4),
    "foundry_catwalk_corner": Asset(build=cw_corner, size=(2, 2, None), ao=.4),
    "foundry_catwalk_tee": Asset(build=cw_tee, size=(2, 2, None), ao=.4),
    "foundry_catwalk_end": Asset(build=cw_end, size=(2, 2, None), ao=.4),
    "foundry_catwalk_bracket": Asset(build=cw_bracket, ao=.4),
    "foundry_catwalk_trestle": Asset(build=trestle, size=(None, 2, 3), ao=.4),
    "foundry_stairs": Asset(build=stairs, size=(4, 2, None), ao=.4),
    "foundry_ladder": Asset(build=ladder3, size=(None, None, 3), ao=.3),
    "foundry_pipe_straight": Asset(build=pipe_straight, size=(4, None, None), ao=.25),
    "foundry_pipe_bend": Asset(build=pipe_bend, ao=.25),
    "foundry_pipe_tee": Asset(build=pipe_tee, size=(2, None, None), ao=.25),
    "foundry_pipe_valve": Asset(nodes={"body": Node(pipe_valve), "wheel": Node(lambda b: wheel(b, T(0, 0, 1.06), .30, .018), pivot=(0, 0, 1.06))},
                                size=(2, None, None), ao=.25),
    "foundry_pipe_hanger": Asset(build=pipe_hanger, ao=.25),
    "foundry_fan": Asset(nodes={"frame": Node(fan_frame), "blades": Node(fan_blades, pivot=(0, -.5, 2))}, size=(4, None, 4), ao=.6),
    "foundry_lamp_wall": Asset(build=wall_lamp, ao=.15),
    "foundry_lamp_hall": Asset(build=hall_lamp, ao=.2),
    "foundry_crane_runway": Asset(build=runway, size=(16, None, 1.2), ao=.4),
    "foundry_crane": Asset(nodes={"bridge": Node(keep(crane_bridge, False)), "bridge_glass": Node(keep(crane_bridge, True), parent="bridge", material="window_glass"),
                                  "trolley": Node(crane_trolley, parent="bridge"), "hoist": Node(crane_hoist, pivot=(0, 0, 2.1), parent="trolley"),
                                  "ladle": Node(ladle, pivot=(0, 0, LZ), parent="hoist")}, ao=.5),
}
BUDGET = 60000                  # all modules together
works(ASSETS, ("foundry_crane", "foundry_fan", "leaf_l", "leaf_r", "wheel"))
