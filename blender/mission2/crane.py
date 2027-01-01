"""M2-CRANE: tower crane of the works, 40 m high, hammerhead type of about 1900. Trains and a 9 m mech pass under its portal.

Run: blender/run.sh blender/build_assets.py -- mission2/crane
Origin: middle of the tower on the ground. The jib points to -Y (the front) and reaches 26 m, the tail 12 m.
Nodes: tower > jib (turn about the vertical axis) > trolley (slide along the jib, y -24 .. -5) > rope (scale its height) and hook.
anchor_1 .. anchor_10: empty nodes in the middle of the big bronze rings, the grip points for Falke's hook;
1-4 portal corners at 12 m, 5-6 tower at 24 m, 7-10 under the jib (they turn with it).
crane_lod1.glb has the same nodes with plain bars.
"""
import math

from mathutils import Vector as V

from aegis.assets import Asset, Node
from parts import (TAU, R, T, X, Y, Z, aim, ang, bar, box, cells, channel, facing, glazing, ibeam, keep, ladder, line, linspace, plate, railing, section,
                   sheet, studs, tee, torus, works)

PORTAL, TOP = 11.0, 31.0        # top of the portal, slewing ring
W0, W1 = 4.0, 1.7               # half width at the ground and at the top of the tower
JZ, JD, JW = 32.2, 2.3, 1.2     # lower chord, depth and half width of the jib
FRONT, TAIL = -26.0, 12.0


def half(z):
    return W0 + (2.3 - W0) * z / PORTAL if z < PORTAL else 2.3 + (W1 - 2.3) * (z - PORTAL) / (TOP - PORTAL)


def corner(i, z):
    sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
    w = half(z)
    return V((sx * w, sy * w, z))


def member(b, p, q, w, n, lvl, d=None):
    """Double angle as strut or tie; n is the outside direction."""
    if lvl:
        bar(b, p, q, w, (d or w * .6), "iron", up=n, caps=False)
    else:
        tee(b, p, q, w, d or w * .6, "iron", w * .09 + .006, up=n, caps=False)


def joint(b, c, n, along, w, h, lvl, r=.03, k=(-.34, 0, .34)):
    """Gusset plate centred at c, normal n, its long side along `along`."""
    if lvl:
        return
    m = facing(c, n, up=along)
    with b.at(m):
        sheet(b, T(0, 0, .012), [[(-w / 2, -h * .3), (-w * .3, -h / 2), (w * .3, -h / 2), (w / 2, -h * .3), (w / 2, h * .3), (w * .3, h / 2), (-w * .3, h / 2), (-w / 2, h * .3)]], "iron")
        studs(b, [((0 if abs(i) < .1 else i * w * .9, j * h, .012), (0, 0, 1)) for i in k for j in (-.3, 0, .3) if i or j], r)


def ring(b, c, n, lvl, up=(0, 0, 1)):
    """Grip point: forged bronze ring of 1.3 m in a shackle plate. n points away from the steelwork, c is the middle of the ring."""
    c, n = V(c), V(n).normalized()
    side = n.cross(V(up)).normalized()
    with b.at(aim(c, c + side, up=n)):
        torus(b, T(0, 0, 0), .58, .075, 20 if not lvl else 10, 7 if not lvl else 4, "brass")
    root = c - n * .58
    for s in (-1, 1):            # cheeks and pin
        p = root + side * s * .13
        bar(b, p + n * .16, p - n * .55, .05, .34, "iron", .0 if lvl else .012, up=V(up))
    if not lvl:
        b.cyl(root - side * .24, root + side * .24, .06, segs=8, mat="steel", bevel=0)
    bar(b, root - n * .55, root - n * .47, .62, .62, "iron", up=V(up))


PANELS = [PORTAL, 15.2, 19.4, 23.4, 27.3, TOP]


def tower(lvl):
    def fn(b):
        for i in range(4):
            p, q, r = corner(i, .5), corner(i, PORTAL), corner(i, TOP)
            sx, sy = (1 if p.x > 0 else -1), (1 if p.y > 0 else -1)
            # portal leg: riveted box, above it a heavy angle
            bar(b, p, q, .50, .50, "iron", .0, up=(0, 1, 0))
            if not lvl:
                for n, e in (((sx, 0, 0), Y), ((0, sy, 0), X)):
                    n, e = V(n), V(e)
                    for k in (-.18, .18):
                        studs(b, line(p + n * .25 + e * k, q + n * .25 + e * k, n, .33), .03)
                ang(b, q, r, .30, (-sx, 0, 0), (0, -sy, 0), "iron", .03)
                box(b, (p.x - .62, p.y - .62, .32), (p.x + .62, p.y + .62, .40), "iron", axis=0)
                for d in (X, Y, -X, -Y):
                    side = d.cross(Z)
                    b.add([p + d * .25 + side * .02 - Z * .1, p + d * .60 + side * .02 - Z * .1, p + d * .25 + side * .02 + Z * .7,
                           p + d * .25 - side * .02 - Z * .1, p + d * .60 - side * .02 - Z * .1, p + d * .25 - side * .02 + Z * .7],
                          [[2, 1, 0], [3, 4, 5], [1, 2, 5, 4]], "iron", smooth=10)
                studs(b, [(p + V((kx * .5, ky * .5, -.10)), (0, 0, 1)) for kx in (-1, 1) for ky in (-1, 1)], .05, "iron", 6, 1.1)
            else:
                bar(b, q, r, .26, .26, "iron", up=(0, 1, 0), caps=False)
        for f in range(4):       # four faces
            n = (corner(f, 0) + corner(f + 1, 0)).normalized()
            n.z = 0
            n.normalize()
            a, c = corner(f, PORTAL), corner(f + 1, PORTAL)
            d = (c - a).normalized()
            # portal: cross girder with knee braces, clear opening 6 x 9.5 m
            for z in (PORTAL - .25, 9.6):
                member(b, corner(f, z), corner(f + 1, z), .24, n, lvl, .16)
            m = 4
            pts = [corner(f, PORTAL - .25).lerp(corner(f + 1, PORTAL - .25), i / m) for i in range(m + 1)]
            low = [corner(f, 9.6).lerp(corner(f + 1, 9.6), i / m) for i in range(m + 1)]
            for i in range(m):
                member(b, low[i] if i % 2 == 0 else pts[i], pts[i + 1] if i % 2 == 0 else low[i + 1], .14, n, lvl)
            for s, e in ((f, 1), (f + 1, -1)):
                member(b, corner(s, 6.6) + n * .05, corner(s, 9.5) + d * e * 2.0, .20, n, lvl)
                joint(b, corner(s, 10.3) + n * .25, n, Z, .9, 1.4, lvl)
            for z0, z1 in zip(PANELS, PANELS[1:]):
                p0, q0, p1, q1 = corner(f, z0), corner(f + 1, z0), corner(f, z1), corner(f + 1, z1)
                k = -n * .05
                member(b, p0 + k, q1 + k, .15, n, lvl)
                member(b, q0 + k * 2.4, p1 + k * 2.4, .15, -n, lvl)
                member(b, p1 + k, q1 + k, .16, n, lvl)
                mid = (p0 + q1) / 2
                joint(b, mid + n * .0, n, Z, .5, .5, lvl, .028, (-.3, .3))
                if not lvl:
                    for c0, e in ((p1, 1), (q1, -1)):
                        joint(b, c0 + d * e * .26 + n * .015, n, Z, .56, .8, lvl, .028, (-.3, .3))
        if not lvl:              # inner ladder with three landings
            e = V((-.62, -.55, 0))                   # up the inside of one leg, the portal stays free
            ladder(b, corner(2, .5) + e, corner(2, PORTAL + .1) + e, .5, .4)
            for z0, z1, s in ((PORTAL, 19.4, -1), (19.4, 27.3, 1), (27.3, TOP, -1)):
                x = s * .7
                ladder(b, (x, .6, z0), (x, .6, z1), .5, .4)
            for z in (PORTAL, 19.4, 27.3):
                w = half(z) - .1
                sheet(b, T(0, 0, z + .05), cells([-w, 0, w], [-w, .1, w], {(0, 1)} if z == 19.4 else {(1, 1)}), "gun")
                sheet(b, facing((0, 0, z + .04), (0, 0, -1)), cells([-w, 0, w], [-w, -.1, w], {(1, 0)} if z != 19.4 else {(0, 0)}), "iron")
        n = 24 if not lvl else 10
        b.lathe([(2.0, TOP - .1), (2.15, TOP), (2.15, TOP + .22), (1.9, TOP + .22), (1.9, TOP + .34), (0, TOP + .34)], segs=n, mats=["iron", "iron", "steel", "iron", "iron"],
                caps=(True, False), smooth=30)
        box(b, (-W1 - .2, -W1 - .2, TOP - .3), (W1 + .2, W1 + .2, TOP - .08), "iron", axis=0)
        for i, (pos, n0) in enumerate(A_TOWER):
            ring(b, pos, n0, lvl)
    return fn


def feet(b):
    for i in range(4):
        p = corner(i, .3)
        for k, z0, z1 in ((1.15, -.6, .0), (.95, .0, .32)):
            box(b, (p.x - k, p.y - k, z0), (p.x + k, p.y + k, z1), "limestone", .012, axis=0)


def jib(lvl):
    def fn(b):
        step = 2.0
        ys = [FRONT + step * i for i in range(int((TAIL - FRONT) / step) + 1)]

        def top(y):              # the upper chord falls towards the tip and the tail
            return JZ + (JD if -14 <= y <= 6 else JD * (1 - .55 * ((-14 - y) / 12 if y < 0 else (y - 6) / 6)))
        for s in (-1, 1):
            x, n = s * JW, V((s, 0, 0))
            lo = [V((x, y, JZ)) for y in ys]
            hi = [V((x, y, top(y))) for y in ys]
            if lvl:
                bar(b, lo[0], lo[-1], .2, .2, "iron", caps=False)
                for a, c in zip(hi, hi[1:]):
                    if abs(a.y - -14) < .1 or abs(a.y - 4) < .1 or a.y in (ys[0], 6.0):
                        pass
                for a, c in ((ys[0], -14), (-14, 6), (6, ys[-1])):
                    bar(b, (x, a, top(a)), (x, c, top(c)), .2, .2, "iron", caps=False)
            else:
                channel(b, lo[0], lo[-1], .14, .26, "iron", .022, out=n)
                for a, c in ((ys[0], -14), (-14, 6), (6, ys[-1])):
                    channel(b, (x, a, top(a)), (x, c, top(c)), .14, .24, "iron", .022, out=n)
            for i, y in enumerate(ys):
                member(b, lo[i], hi[i], .12, n, lvl)
                if i + 1 < len(ys):        # ties fall towards the tower
                    a, c = (hi[i], lo[i + 1]) if y < 0 and not y >= -1 else (lo[i], hi[i + 1])
                    if y < -1:
                        a, c = lo[i], hi[i + 1]
                    else:
                        a, c = hi[i], lo[i + 1]
                    member(b, a, c, .11, n, lvl)
                for c0 in (lo[i], hi[i]):
                    joint(b, c0 + n * .01 + Z * (.16 if c0 is lo[i] else -.16), n, Z, .52, .46, lvl, .028, (-.3, .3))
        for i, y in enumerate(ys):        # cross bracing in both planes
            for z in (JZ, top(y)):
                if lvl and i % 2:
                    continue
                bar(b, (-JW, y, z), (JW, y, z), .12, .12, "iron", caps=False)
            if i + 1 < len(ys):
                s = 1 if i % 2 else -1
                bar(b, (-s * JW, y, top(y)), (s * JW, ys[i + 1], top(ys[i + 1])), .09, .05, "iron", caps=False)
                if not lvl:
                    bar(b, (s * JW, y, JZ), (-s * JW, ys[i + 1], JZ), .09, .05, "iron", caps=False)
        for s in (-1, 1):        # trolley rails
            bar(b, (s * .75, FRONT, JZ + .12), (s * .75, -2.5, JZ + .12), .07, .12, "steel", caps=False)
        # mast with tie bars, top at 40 m
        for s in (-1, 1):
            foot, head = V((s * JW, -1.2, top(0))), V((s * .35, 0, 39.3))
            member(b, foot, head, .26, (s, 0, 0), lvl, .18)
            member(b, V((s * JW, 1.2, top(0))), head, .26, (s, 0, 0), lvl, .18)
            for y in (-14, -22, 10):
                e = V((s * JW, y, top(y) + .05))
                bar(b, head, e, .035, .16, "iron", up=Z, caps=False)
                if not lvl:
                    joint(b, e + V((s * .03, 0, -.02)), (s, 0, 0), Z, .5, .42, lvl, .03, (-.3, .3))
            if not lvl:
                for t in (.35, .68):
                    a, c = foot.lerp(head, t), V((s * JW, 1.2, top(0))).lerp(head, t)
                    member(b, a, c, .12, (s, 0, 0), lvl)
        for t in (.35, .68):
            z = top(0) + (39.3 - top(0)) * t
            x = JW + (.35 - JW) * t
            for y in (-1.2 * (1 - t), 1.2 * (1 - t)):
                bar(b, (-x, y, z), (x, y, z), .10, .10, "iron", caps=False)
        box(b, (-.5, -.3, 39.15), (.5, .3, 39.55), "iron")
        b.cyl((-.32, 0, 39.62), (.32, 0, 39.62), .36, segs=14 if not lvl else 8, mat="steel", bevel=0)
        # turntable and king frame
        box(b, (-1.9, -1.9, TOP + .36), (1.9, 1.9, TOP + .72), "iron", axis=1)
        for s in (-1, 1):
            box(b, (s * JW - .14, -1.9, TOP + .7), (s * JW + .14, 1.9, JZ - .05), "iron", axis=1)
        # machinery house over the tail
        x0, x1, y0, y1, z0, z1 = -1.75, 1.75, 2.6, 8.0, JZ + JD + .12, JZ + JD + 2.9
        box(b, (x0 - .1, y0 - .1, z0 - .12), (x1 + .1, y1 + .1, z0), "iron", axis=1)
        for q, n, w in (((0, y0, 0), (0, -1, 0), x1 - x0), ((0, y1, 0), (0, 1, 0), x1 - x0), ((x0, (y0 + y1) / 2, 0), (-1, 0, 0), y1 - y0), ((x1, (y0 + y1) / 2, 0), (1, 0, 0), y1 - y0)):
            m = max(2, round(w / 1.35))
            with b.at(facing(q, n)):
                for i in range(m):
                    a, c = -w / 2 + w * i / m, -w / 2 + w * (i + 1) / m
                    hole = not lvl and i % 2 == (0 if w > 4 else 1)
                    sheet(b, T(0, 0, 0), cells([a, a + .22, c - .22, c], [z0, z0 + 1.1, z0 + 2.15, z1], {(1, 1)} if hole else ()), "iron")
                    if hole:
                        with b.at(R("X", -90)):
                            glazing(b, linspace(a + .22, c - .22, 4), linspace(z0 + 1.1, z0 + 2.15, 4), .04, "glass", 0, 0, i)
                    if not lvl:
                        bar(b, (c, z0, .01), (c, z1, .01), .09, .015, "iron", up=Z, caps=False)
                        studs(b, line((c, z0, .018), (c, z1, .018), Z, .25), .02)
        for s in (-1, 1):        # low arched roof of sheet iron
            p, q = V((s * (x1 + .25), (y0 + y1) / 2, z1 - .05)), V((0, (y0 + y1) / 2, z1 + .55))
            bar(b, p, q, y1 - y0 + .5, .03, "iron", up=(0, 0, 1))
        for y, s in ((y0, -1), (y1, 1)):
            sheet(b, facing((0, y, 0), (0, s, 0)), [[(-1.75, z1), (1.75, z1), (0, z1 + .5)]], "iron")
        with b.at(T(.9, 6.6, z1 + .1)):     # boiler stack
            b.lathe([(.22, 0), (.22, 2.1), (.29, 2.14), (.29, 2.28), (.2, 2.28), (.2, 1.6), (0, 1.6)], segs=12 if not lvl else 7, mats=["iron"] * 4 + ["dark"] * 2, caps=(False, False), smooth=30)
        # counterweight: cast blocks in a cradle under the tail
        for i in range(4):
            y = 8.6 + i * .78
            box(b, (-1.0, y, JZ - 1.15), (1.0, y + .72, JZ + .9), "gun", .012, axis=2)
        for s in (-1, 1):
            box(b, (s * 1.04 - .03, 8.4, JZ - 1.2), (s * 1.04 + .03, 11.8, JZ - .95), "iron", axis=1)
            for y in (8.5, 10.1, 11.7):
                box(b, (s * 1.08 - .04, y - .06, JZ - 1.2), (s * 1.08 + .04, y + .06, JZ + .1), "iron", caps=False)
        box(b, (-1.1, 8.4, JZ - 1.24), (1.1, 11.8, JZ - 1.16), "iron", axis=1)
        if not lvl:              # gallery along the jib
            x = JW + .5
            for i in range(44):
                y = FRONT + .35 + i * .62
                box(b, (JW + .1, y - .27, JZ + .02), (x + .32, y + .27, JZ + .05), "wood", axis=0, caps=False)
            for y in ys[:15]:
                ang(b, (JW, y, JZ + .01), (x + .32, y, JZ + .01), .07, Y, (0, 0, -1), "iron", .01)
            railing(b, [(x + .3, FRONT, JZ + .05), (x + .3, 1.3, JZ + .05)], 1.05, 2.0, kick=False)
            b.cyl((-.5, FRONT + .2, JZ + .55), (.5, FRONT + .2, JZ + .55), .3, segs=12, mat="steel", bevel=0)
        for pos, n0 in A_JIB:
            ring(b, pos, n0, lvl, up=(0, 1, 0))
    return fn


def trolley(lvl):
    def fn(b):
        for s in (-1, 1):
            box(b, (s * .75 - .07, TY - .9, JZ - .22), (s * .75 + .07, TY + .9, JZ + .02), "iron")
            for y in (-.6, .6):
                b.cyl((s * .75 - .09, TY + y, JZ + .30), (s * .75 + .09, TY + y, JZ + .30), .15, segs=12 if not lvl else 6, mat="steel", bevel=0)
                box(b, (s * .98 - .03, TY + y - .06, JZ - .2), (s * .98 + .03, TY + y + .06, JZ + .36), "iron", caps=False)
        for y in (-.84, .84):
            box(b, (-.75, TY + y - .06, JZ - .22), (.75, TY + y + .06, JZ + .0), "iron")
        b.cyl((-.3, TY, JZ - .16), (.3, TY, JZ - .16), .32, segs=14 if not lvl else 7, mat="iron", bevel=0)
    return fn


TY, HZ = -16.0, 20.0            # trolley position and eye of the hook as delivered


def rope(b):
    for x in (-.2, .2):
        for y in (-.26, .26):
            b.tube([(x, TY + y, JZ - .2), (x, TY + y, HZ)], .022, segs=4, mat="steel", caps=(False, False))


def hook(lvl):
    def fn(b):
        n = 14 if not lvl else 7
        for x in (-.2, .2):
            b.cyl((x - .06, TY, HZ), (x + .06, TY, HZ), .34, segs=n, mat="steel", bevel=0)
        for x in (-.31, .31):
            box(b, (x - .03, TY - .28, HZ - .62), (x + .03, TY + .28, HZ + .34), "iron", .01, axis=2)
        box(b, (-.34, TY - .2, HZ - .86), (.34, TY + .2, HZ - .56), "iron", .012)
        b.cyl((0, TY, HZ - 1.15), (0, TY, HZ - .8), .09, segs=8, mat="steel", bevel=0)
        # forged hook: round shank, thick at the root of the bow
        pts = [V((0, TY, HZ - 1.1))] + [V((0, TY + .34 * math.cos(a) * (1.0), HZ - 1.62 + .34 * math.sin(a))) for a in linspace(math.radians(80), math.radians(-200), 13 if not lvl else 7)]
        b.tube(pts, [.09] + [.10 + .05 * math.sin(math.pi * i / (len(pts) - 2)) for i in range(len(pts) - 2)] + [.045], segs=8 if not lvl else 5, mat="iron", squash=.85)
    return fn


A_TOWER = [(corner(i, PORTAL + .6) + V(((1 if i in (1, 2) else -1) * 1.0, (1 if i > 1 else -1) * 1.0, 0)) * .82, ((1 if i in (1, 2) else -1), (1 if i > 1 else -1), 0)) for i in range(4)] \
    + [(corner(i, 23.4) + V(((1 if i in (1, 2) else -1) * 1.0, (1 if i > 1 else -1) * 1.0, 0)) * .82, ((1 if i in (1, 2) else -1), (1 if i > 1 else -1), 0)) for i in (0, 2)]
A_JIB = [((0, y, z), (0, 0, -1)) for y, z in ((FRONT + .1, JZ - 1.2), (-14, JZ - 1.2), (-5, JZ - 1.2))] + [((0, 10.1, JZ - 2.45), (0, 0, -1))]


def crane(lvl):
    n = {"tower": Node(tower(lvl), near=() if lvl else ("feet",)), "feet": Node(feet, material="env.works_brick", near=("tower",)),
         "jib": Node(keep(jib(lvl), False), pivot=(0, 0, TOP + .35)),
         "trolley": Node(trolley(lvl), pivot=(0, TY, JZ), parent="jib"),
         "rope": Node(rope, pivot=(0, TY, JZ - .2), parent="trolley"),
         "hook": Node(hook(lvl), pivot=(0, TY, HZ), parent="trolley")}
    if not lvl:
        n["jib_glass"] = Node(keep(jib(lvl), True), pivot=(0, 0, TOP + .35), parent="jib", material="window_glass")
    for i, (pos, _) in enumerate(A_TOWER + A_JIB, 1):
        n[f"anchor_{i}"] = Node(None, pivot=tuple(pos), parent="tower" if i <= len(A_TOWER) else "jib")
    return n


ASSETS = {
    "crane": Asset(nodes=crane(0), budget=20000, size=(None, None, 40.6), ao=.6),
    "crane_lod1": Asset(nodes=crane(1), budget=4800, ao=.6),
}
works(ASSETS, ("jib", "trolley", "rope", "hook"))
