"""Tower shield of the Iron Paladin and its loose shards (ITM-SHARDS).

The shield is the leaf of the castle gate he guarded: charred oak planks in an iron frame, strap hinges, a barred spy hole, and
his sign forged on it, a flame above an anvil. Names of beaten mechs are scratched into the wood; KLINGE is not crossed out yet.

Seven fragments share one triangulation per layer, cut by CRACKS, so they fit without a gap. Frame: X to the viewer's right,
Y up, Z outwards. shard(i) is the light version of a fragment in the axes of its bone.
"""
import math
import random

from mathutils import Matrix, Vector as V

import fracture as FR
from aegis.geo import R, S, T, aim, lerp, linspace
from paladin_base import BR, DK, FA, GN, GRIP, HAND, SF, SH_T, TAU, bolt, rivet
from rigkit import gash
from soldiers import arrow

SW = .82
# whole frame, and what is left of it: the outer upper corner is broken off
FULL = FR.ccw([(-.52, -1.74), (.52, -1.74), (SW, -1.34), (SW, 1.26), (.66, 1.58), (.24, 1.60), (0, 1.68), (-.24, 1.60), (-.66, 1.58), (-SW, 1.26), (-SW, -1.34)])
OUTLINE = FR.ccw([(-.52, -1.74), (.52, -1.74), (SW, -1.34), (SW, 1.14), (.735, 1.17), (.700, 1.29), (.585, 1.315), (.560, 1.43), (.455, 1.47), (.420, 1.591),
                  (.24, 1.60), (0, 1.68), (-.24, 1.60), (-.66, 1.58), (-SW, 1.26), (-SW, -1.34)])


def fine(o, step=.29):
    return [(lerp(p[0], q[0], k / n), lerp(p[1], q[1], k / n)) for p, q in zip(o, o[1:] + o[:1]) for n in [max(1, round(math.hypot(q[0] - p[0], q[1] - p[1]) / step))] for k in range(n)]


OUT, WHOLE = fine(OUTLINE), fine(FULL)
# blows that bend the whole shield: x, y, radius, depth
BLOWS = [(.72, 1.34, .30, .090), (-.84, .30, .17, .040), (-.30, 1.02, .15, .026), (.50, -.30, .16, .050), (.24, -1.16, .15, .022), (.30, -1.78, .26, .050), (.84, -.55, .14, .030)]
NODE = dict(T=(-.12, 1.64), L1=(-SW, .62), L2=(-SW, -.66), R1=(SW, .26), R2=(SW, -1.02), B=(.10, -1.74),
            J1=(-.13, .46), J2=(.27, .10), J3=(-.33, -.52), J4=(.38, -.74), J5=(.06, -.86))
CRACKS = {k: FR.jag(NODE[k[0]], NODE[k[1]], .105, .024, 31 + i) for i, k in enumerate(
    (("J1", "T"), ("J1", "L1"), ("J1", "J2"), ("J2", "R1"), ("J1", "J3"), ("J3", "L2"), ("J3", "J5"), ("J5", "J4"), ("J4", "J2"), ("J4", "R2"), ("J5", "B")))}
HOLE = [(-.27, 1.135), (.27, 1.135), (.27, 1.385), (-.27, 1.385)]          # spy hole, really open
BANDS = ((.92, .085), (-.62, .080), (-1.42, .070))                         # strap irons: height, half width


def _arc(p, q):
    """Outline points from node p counter-clockwise to node q, p included, q not."""
    def at(n):
        x = NODE[n]
        return min(range(len(OUT)), key=lambda k: FR.seg_dist(x, OUT[k], OUT[(k + 1) % len(OUT)]))
    i, j = at(p), at(q)
    out = [NODE[p]]
    k = i
    while k != j:
        k = (k + 1) % len(OUT)
        out.append(OUT[k])
    return out


def _way(*nodes):
    """Crack points along the nodes, first included, last not."""
    out = []
    for p, q in zip(nodes, nodes[1:]):
        out += CRACKS[(p, q)][:-1] if (p, q) in CRACKS else CRACKS[(q, p)][::-1][:-1]
    return out


FRAG = [_arc("T", "L1") + _way("L1", "J1", "T"), _arc("R1", "T") + _way("T", "J1", "J2", "R1"), _arc("L1", "L2") + _way("L2", "J3", "J1", "L1"),
        _way("J1", "J3", "J5", "J4", "J2", "J1"), _arc("R2", "R1") + _way("R1", "J2", "J4", "R2"), _arc("L2", "B") + _way("B", "J5", "J3", "L2"),
        _arc("B", "R2") + _way("R2", "J4", "J5", "B")]


def shield_pos(x, y, h=0.0):
    """Shield frame: curved like a tower shield; cracks run crooked through the thickness."""
    k = min(1, max(0, -h / SH_T))
    if k > 0:
        m = min(1, FR.dist((x, y), OUT) / .14)
        dx, dy = FR.hash2(x, y, "back" if k >= 1 else round(h, 3))
        x, y = x + dx * .026 * k * m, y + dy * .026 * k * m
    n = V((.44 * x, .06 * y, 1)).normalized()
    z = sum(d * math.exp(-((x - a) ** 2 + (y - c) ** 2) / r ** 2) for a, c, r, d in BLOWS)
    return V((x, y, -.22 * x * x - .03 * y * y - z)) + n * h


def frag_centre(i):
    f = FRAG[i]
    a = FR.area(f)
    cx = cy = 0
    for p, q in zip(f, f[1:] + f[:1]):
        k = p[0] * q[1] - q[0] * p[1]
        cx, cy = cx + (p[0] + q[0]) * k, cy + (p[1] + q[1]) * k
    cx, cy = cx / (6 * a), cy / (6 * a)
    return V((cx, cy, -.22 * cx * cx - .03 * cy * cy - SH_T * .5))


def owner(x, y):
    return next((k for k, f in enumerate(FRAG) if FR.inside((x, y), f)), -1)


_layers = {}


def layer(name, loops, region, lines=(), pts=()):
    """Triangulation of one relief layer, cut by the outline and the cracks and shared by all fragments."""
    if name not in _layers:
        P, F = FR.cdt([OUT] + list(loops), list(CRACKS.values()) + list(lines), pts)
        F = [f for f in F if FR.inside(FR.centre(P, f), OUT) and region(FR.centre(P, f))]
        _layers[name] = P, F, [owner(*FR.centre(P, f)) for f in F]
    return _layers[name]


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ------------------------------------------------------------------ what lies on the field
PLANKS = []
_x = -.735
for _w, _h in ((.235, .026), (.265, .034), (.225, .024), (.270, .036), (.240, .028), (.235, .032)):
    PLANKS.append((_x, _x + _w, _h))
    _x += _w


def field_h(x, y):
    return next((h for a, c, h in PLANKS if a <= x <= c), .03)


FLAME = [(-.10, .015), (-.20, .065), (-.255, .155), (-.240, .245), (-.275, .330), (-.300, .445), (-.205, .365), (-.165, .290), (-.150, .380), (-.105, .470), (-.030, .550), (.020, .665),
         (.075, .560), (.070, .460), (.090, .375), (.128, .305), (.170, .370), (.178, .470), (.232, .350), (.258, .225), (.238, .120), (.170, .045), (.090, .015)]
TONGUE = [(-.030, .075), (-.085, .150), (-.060, .245), (.005, .345), (.030, .245), (.075, .165), (.050, .080)]
RIDGES = [[(-.02, .60), (-.05, .46), (-.085, .36), (-.14, .22), (-.11, .09)], [(.02, .62), (.03, .50), (.045, .40), (.095, .25), (.155, .17), (.12, .07)], [(-.285, .42), (-.245, .32), (-.19, .22)], [(.18, .44), (.20, .33), (.19, .22)]]
ANVIL = [(-.56, -.105), (-.38, -.065), (-.22, -.055), (.35, -.055), (.35, -.165), (.23, -.195), (.135, -.245), (.115, -.335), (.165, -.395), (.305, -.425), (.305, -.505), (-.305, -.505),
         (-.305, -.425), (-.165, -.395), (-.115, -.335), (-.135, -.245), (-.25, -.195), (-.40, -.160)]
SIGN_K, SIGN_Y = 1.20, .10


def on_sign(o):
    return [(x * SIGN_K, y * SIGN_K + SIGN_Y) for x, y in o]


# strokes on a 4 x 6 grid
LETTERS = {"A": ((0, 0, 2, 6), (2, 6, 4, 0), (.8, 2.2, 3.2, 2.4)), "F": ((0, 0, .2, 6), (.2, 6, 3.6, 5.8), (.1, 3.2, 2.8, 3.3)), "L": ((.2, 6, 0, 0), (0, 0, 3.4, .2)),
           "K": ((0, 0, .2, 6), (3.6, 6, .1, 2.6), (1.2, 3.4, 3.8, 0)), "E": ((.2, 6, 0, 0), (.2, 6, 3.4, 5.9), (.1, 3.1, 2.6, 3.2), (0, 0, 3.5, .1)),
           "I": ((1.2, 6, 1, 0),), "N": ((0, 0, .1, 6), (.1, 6, 3.4, 0), (3.4, 0, 3.6, 6)), "B": ((0, 0, .1, 6), (.1, 6, 3, 4.7), (3, 4.7, .1, 3.2), (.1, 3.2, 3.4, 1.5), (3.4, 1.5, 0, 0)),
           "S": ((3.3, 5.3, .4, 4.9), (.4, 4.9, 3.2, 1.7), (3.2, 1.7, 0, .6)), "T": ((0, 5.9, 3.8, 6), (1.9, 6, 1.8, 0)), "O": ((1.7, 6, 0, 3), (0, 3, 1.8, 0), (1.8, 0, 3.5, 3.1), (3.5, 3.1, 1.7, 6)),
           "G": ((3.4, 5.2, .3, 4.6), (.3, 4.6, .4, .9), (.4, .9, 3.4, .3), (3.4, .3, 3.3, 2.7), (3.3, 2.7, 2, 2.6))}


def words():
    """All scratches on the wood: (x0, y0, x1, y1, width)."""
    out = []
    r = random.Random(3)
    for text, x0, y0, h, slope, struck in (("BASTION", -.63, -.895, .115, -.02, True), ("FALKE", -.60, -1.075, .125, .03, True), ("KLINGE", -.62, -1.270, .135, .01, False)):
        u = h / 6
        x = x0
        for c in text:
            dy, k = r.uniform(-.010, .010), r.uniform(.9, 1.08)
            for a, e, f, g in LETTERS[c]:
                out.append((x + a * u * k, y0 + (x - x0) * slope + dy + e * u, x + f * u * k, y0 + (x - x0) * slope + dy + g * u, .0062))
            x += (5.3 if c != "I" else 3.0) * u
        if struck:
            out.append((x0 - .03, y0 + h * .45, x - .01, y0 + h * .62 + (x - x0) * slope, .0085))
            out.append((x0 + .02, y0 + h * .70, x + .02, y0 + h * .36 + (x - x0) * slope, .0070))
    for g in range(4):                 # tally marks beside the spy hole
        for k in range(4):
            x = -.66 + .165 * (g % 2) + .030 * k
            y = 1.37 - .175 * (g // 2)
            out.append((x, y, x + r.uniform(-.008, .010), y - .115 + r.uniform(-.012, .012), .0062))
        if g < 3:
            x = -.68 + .165 * (g % 2)
            out.append((x, y - .020, x + .135, y - .090, .0062))
    return out


def scratches(b, i):
    for x0, y0, x1, y1, w in words():
        d = V((x1 - x0, y1 - y0))
        n = max(1, round(d.length / .075))
        s = V((-d.y, d.x)).normalized() * w
        for k in range(n):
            a, c = (x0 + d.x * k / n, y0 + d.y * k / n), (x0 + d.x * (k + 1) / n, y0 + d.y * (k + 1) / n)
            m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            if owner(*m) != i:
                continue
            h = field_h(*m) + .003
            ka, kc = (.5 if k == 0 else 1), (.3 if k == n - 1 else 1)
            p = [shield_pos(a[0] + s.x * ka, a[1] + s.y * ka, h), shield_pos(a[0] - s.x * ka, a[1] - s.y * ka, h), shield_pos(c[0] - s.x * kc, c[1] - s.y * kc, h), shield_pos(c[0] + s.x * kc, c[1] + s.y * kc, h)]
            b.add(p, [[0, 1, 2, 3]], "bone", smooth=60)


def shield(i):
    def fn(b):
        with b.bone(f"shield_{i + 1}"), b.at(SF):
            k = len(b.pieces)
            fragment(b, i)
            inv = b.matrix.inverted()
            for pc in b.pieces[k:]:         # mud and soot of the siege, equal on both sides of a crack
                if "dirt" not in pc:
                    pc["dirt"] = [grime(*(inv @ V(p)).xy) for p in pc["v"]]
    return fn


def grime(x, y):
    low = min(1, max(0, (-1.02 - y) / .72))
    burn = max(0, 1 - math.hypot((x - .50) / .42, (y + .25) / .50))
    top = max(0, 1 - math.hypot((x + .05) / .55, (y - 1.50) / .22)) * .4
    return (1 - .55 * low) * (1 - .65 * burn) * (1 - top)


def fragment(b, i):
    TT = SH_T

    def put(name, loops, region, top, base, mat, lines=(), pts=(), grain=False, **kw):
        P, F, own = layer(name, loops, region, lines, pts)
        pc = FR.solid(b, shield_pos, P, F, lambda k, c: own[k] == i, top, base, mat, tone=random.Random(name).random(), **kw)
        if pc and mat == BR:           # the sign: tarnished, only the ridges are rubbed
            inv = b.matrix.inverted()
            pc["dirt"] = [(.24 + .44 * min(1, max(0, (q.z - shield_pos(q.x, q.y).z) - .060) / .035)) * (1 - .35 * math.sin(q.x * 31 + q.y * 17) ** 2) for q in (inv @ V(p) for p in pc["v"])]
        if pc and grain:               # charred oak; the grain of the wood runs along U
            inv = b.matrix.inverted()
            pc["dirt"] = [grime(q.x, q.y) * (.40 + .22 * math.sin(name_seed * 5 + 1.3)) * (1 + .25 * math.sin(q.y * 2.6 + name_seed)) for name_seed in (int(name[5:]),) for q in (inv @ V(p) for p in pc["v"])]
            pc["plate"] = [(q[1], q[0], q[2], q[3]) for q in pc["plate"]]
        return pc

    def free(c):
        return not FR.inside(c, HOLE)
    A = FR.inset(WHOLE, .088)
    core = FR.inset(WHOLE, .16)
    # 1. slab: two layers of boards, seen only at the cracks, in the hole and from behind
    put("slab", [HOLE, core], free, lambda x, y: 0, -TT, DK, rim=GN, cut="wood", bands=(-.022,), band_mats=(GN, "wood"), back="wood", cover=lambda c: FR.inside(c, core))
    # 2. iron frame with a step, broken off at the corner
    a1, a2 = FR.inset(WHOLE, .012), FR.inset(WHOLE, .074)

    def rim_h(x, y):
        d = FR.dist((x, y), WHOLE)
        return .020 + .024 * min(1, d / .012) if d < .043 else .008 + .036 * min(1, max(0, .088 - d) / .014)
    put("rim", [WHOLE, a1, a2, A], lambda c: FR.inside(c, WHOLE) and not FR.inside(c, A), rim_h, 0, GN, rim=GN, cut="steel", edge=lambda c: not .014 < FR.dist(c, WHOLE) < .072, smooth=34)
    # 3. oak planks
    for k, (x0, x1, h) in enumerate(PLANKS):
        q = box(x0, -1.70, x1, 1.66)
        put(f"plank{k}", [q, A, HOLE] + ([FR.inset(q, .010)]), lambda c, q=q: FR.inside(c, q) and FR.inside(c, A) and free(c), lambda x, y, h=h, x0=x0, x1=x1: h - .016 * (min(x - x0, x1 - x) < .004), 0,
            "wood", cut="wood", rim="wood", grain=True, pts=[(x0 + (x1 - x0) * .5, -1.5 + .24 * j) for j in range(13)], smooth=34)
    # 4. strap irons with forked ends, the spy hole in its frame
    for k, (y, w) in enumerate(BANDS):
        o = FR.ccw([(-.735, y - w), (.735, y - w), (.735, y + w), (-.735, y + w)])
        put(f"band{k}", [o, FR.inset(o, .012), A], lambda c, o=o: FR.inside(c, o) and FR.inside(c, A), lambda x, y_, o=o: .062 if FR.dist((x, y_), o) > .006 else .050, .01, GN,
            cut="steel", rim=GN, edge=lambda c, o=o: FR.dist(c, o) < .011, pts=[(x, y) for x in linspace(-.6, .6, 7)], smooth=30)
    fr = FR.ccw(box(-.335, 1.07, .335, 1.45))
    put("frame", [fr, FR.inset(fr, .012), HOLE], lambda c: FR.inside(c, fr) and free(c), lambda x, y: .075 if FR.dist((x, y), fr) > .006 else .060, .01, "old_plate", rim=GN, cut="steel",
        edge=lambda c: FR.dist(c, fr) < .011, smooth=30)
    # 5. the sign, forged: a flame above an anvil
    for name, o, holes, ridges, h, m in (("flame", on_sign(FLAME), [on_sign(TONGUE)], [on_sign(q) for q in RIDGES], .050, BR), ("anvil", on_sign(ANVIL), [], [], .046, BR)):
        o = FR.ccw(o)
        holes = [FR.ccw(q) for q in holes]
        rim = [o] + holes
        ins = FR.inset(o, .018)
        put(name, rim + [ins], lambda c, o=o, holes=holes: FR.inside(c, o) and not any(FR.inside(c, q) for q in holes),
            lambda x, y, rim=rim, h=h: .046 + h * min(1, (min(FR.dist((x, y), q) for q in rim) / .034)) ** .8, .012, m, lines=ridges, rim=m, cut="steel", smooth=52,
            edge=lambda c, o=o: FR.dist(c, o) < .016, pts=[(x, SIGN_Y + y * SIGN_K) for x, y in ((-.2, -.11), (0, -.11), (.2, -.11), (0, -.22), (0, -.32), (-.15, -.455), (.15, -.455))] if name == "anvil" else ())

    # 6. nails and bolts, each on the fragment that carries it
    def stud(x, y, h, r, mat=GN):
        if owner(x, y) == i:
            p = shield_pos(x, y, h)
            rivet(b, aim(p, shield_pos(x, y, h + .2)), r, mat)
    mid = FR.inset(FULL, .043)
    for p, q in zip(mid, mid[1:] + mid[:1]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, round(L / .30))
        for k in range(n):
            x, y = lerp(p[0], q[0], (k + .5) / n), lerp(p[1], q[1], (k + .5) / n)
            if FR.inside((x, y), OUT) and FR.dist((x, y), OUT) > .03:
                stud(x, y, .043, .023, "steel")
    for y, w in BANDS:
        for x in linspace(-.62, .62, 6):
            stud(x + .012 * math.sin(x * 37 + y * 11), y, .060, .030, "steel" if y > 0 else GN)
    for x, y in ((-.30, 1.10), (.30, 1.10), (-.30, 1.42), (.30, 1.42)):
        stud(x, y, .073, .017, BR)
    for x, y in ((-.24, -.455), (.24, -.455)):
        stud(x * SIGN_K, y * SIGN_K + SIGN_Y, .09, .022, "steel")
    for x, y in ((-.44, .62), (.52, .62), (.56, .05), (-.60, .10), (.60, -1.10), (-.10, -1.58), (.42, -1.60)):
        stud(x, y, field_h(x, y) - .002, .016, "old_iron")
    for x in (-.175, -.045, .085, .180):   # bars of the spy hole
        if owner(x, 1.10) == i:
            b.cyl(shield_pos(x, 1.085, .035), shield_pos(x, 1.435, .035), .0165, segs=7, mat=GN, bevel=0)
    for y in (.92, -.62):              # knuckles of the hinges the gate once hung on
        x = SW + .030
        if owner(SW - .05, y) == i:
            for k, (dy, m) in enumerate(((-.085, GN), (.030, GN))):
                with b.at(T(*shield_pos(x, y + dy, -.030)) @ R("X", -90) @ R("Y", 0)):
                    b.lathe([(.038, .055), (.052, .045), (.052, -.045), (.038, -.055)][::-1], segs=10, mat=m, smooth=40)
            b.cyl(shield_pos(x, y - .17, -.030), shield_pos(x, y + .12, -.030), .024, segs=8, mat="old_iron", bevel=0)
    for x, L in ((-.40, .24), (-.06, .20), (.36, .27)):        # spikes he plants in the ground
        if owner(x, -1.66) == i:
            p = shield_pos(x, -1.66, -.045)
            b.loft([[p + V((dx * w, dy, dz * w * .7)) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, dy in ((.060, .07), (.062, -.06), (.044, -.10), (.004, -.10 - L))], mat=GN, smooth=20, bevel=.004)
    scratches(b, i)
    # 7. claw marks through the planks, arrows, a broken lance
    def place(x, y):
        return shield_pos(x, y, field_h(x, y) + .001), (shield_pos(x, y, .2) - shield_pos(x, y, .1)).normalized()
    if i == 2:
        for k in range(3):
            gash(b, [(-.755 + .105 * k, .42 - .03 * k), (-.70 + .105 * k, .02), (-.60 + .085 * k, -.34 - .05 * k)], place, .0135, lips="bone", groove="rubber", n=7)
    for x, y, d, L in ((-.50, .78, (-.25, .22, 1), .34), (.56, .46, (.35, .30, 1), .30), (-.18, -1.12, (.10, .45, 1), .32), (.47, .70, (.1, .55, 1), .22)):
        if owner(x, y) == i:
            with b.at(T(*shield_pos(x, y, .02)) @ S(2.1)):
                arrow(b, V(), V(d).normalized(), L)
    if i == 6:                         # lance: socket, splintered shaft, rest of its pennant
        p, d = shield_pos(.50, -1.20, .0), V((.30, .34, 1)).normalized()
        with b.at(aim(p, p + d)):
            b.lathe([(.052, -.02), (.036, .16), (.040, .17), (.040, .24), (.030, .25)], segs=8, mats=["steel", BR, BR, "wood"], caps=(False, False))
            b.lathe([(.030, .24), (.032, .60)], segs=7, mat="wood", caps=(False, False))
            for k in range(7):
                a = TAU * k / 7
                c, s = .024 * math.cos(a), .024 * math.sin(a)
                b.loft([[V((c * q + w * math.cos(e), s * q + w * math.sin(e), z)) for e in (0, 2.1, 4.2)] for q, w, z in ((1, .012, .58), (1.15, .001, .66 + .05 * (k * 37 % 5)))], mat="wood", caps=(False, False), smooth=10)
            n = [[V((.034 + .30 * u, .012 * math.sin(9 * u + v), .56 - v * (.24 - .10 * u) - .05 * u)) for v in (0, .5, 1)] for u in (0, .35, .7, 1)]
            vs = [p for r in n for p in r]
            fs = [[3 * a + c, 3 * a + c + 1, 3 * a + c + 4, 3 * a + c + 3] for a in range(3) for c in range(2)]
            b.add(vs + [p + V((0, .003, 0)) for p in vs], fs + [[q + 12 for q in f[::-1]] for f in fs], "canvas", smooth=70)
    # 8. back: frame of iron bars, riveted, handle and forearm loop
    for k, (x0, y0, x1, y1, h) in enumerate(((-.50, -1.40, -.40, 1.05, .035), (.40, -1.40, .50, 1.05, .035), (-.70, .84, .70, .94, .050), (-.70, -1.10, .70, -1.00, .050))):
        bx = box(x0, y0, x1, y1)
        put(f"bar{k}", [bx], lambda c, bx=bx: FR.inside(c, bx), lambda x, y, h=h: -TT - h, -TT, GN, rim=GN, cut="steel", side=-1)
    for x in (-.45, .45):
        for y in (-1.05, .89):
            if owner(x, y) == i:
                p = shield_pos(x, y, -TT - .05)
                rivet(b, aim(p, p + (p - shield_pos(x, y, 0)).normalized()), .026, GN)
    straps(b, i)


def straps(b, i):
    """Handle bar and forearm loop on the back, placed where the left arm is."""
    inv = SF.inverted()
    g = inv @ HAND["L"] @ GRIP
    if owner(g.x, g.y) == i:
        b.cyl((g.x - .20, g.y, g.z), (g.x + .20, g.y, g.z), .046, segs=12, mat="leather")
        for s in (-1, 1):
            x = g.x + s * .21
            e = shield_pos(x, g.y, -SH_T + .01)
            b.cyl((x - .018, g.y, g.z), (x + .018, g.y, g.z), .062, segs=10, mat=GN, bevel=.006)
            b.loft([[V((x + dx * .022, g.y + dy * w, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((g.z - .05, .045), (e.z - .05, .060), (e.z, .11))], mat=GN, bevel=.006)
    M = inv @ FA
    c = M @ V((0, 0, -.36))
    if owner(c.x, c.y) == i:
        # strap around the vambrace, riveted to two arms
        ring = []
        for k in range(17):
            a = TAU * k / 16
            s, co = math.sin(a), math.cos(a)
            q = (abs(s) ** 3 + abs(co) ** 3) ** (-1 / 3)
            ring.append([M @ V((rr * s * q, -rr * co * q, -.36 + dz)) for rr, dz in ((.300, .055), (.322, .055), (.322, -.055), (.300, -.055))])
        b.loft(ring, mat="leather", closed=True, caps=(False, False), smooth=30)
        for s in (-1, 1):
            p = V((c.x + s * .31, c.y, c.z))
            e = shield_pos(p.x, c.y, -SH_T + .01)
            b.loft([[V((p.x + dx * .020, c.y + dy * w, z)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((p.z - .04, .05), (e.z - .05, .055), (e.z, .11))], mat=GN, bevel=.006)
            bolt(b, T(p.x + s * .020, p.y, p.z) @ R("Y", 90 * s), .034, .022, BR)


# ------------------------------------------------------------------ shards (ITM-SHARDS)
def shard(i):
    """Light version of a fragment in the axes of its bone: Blender (x, y, z) = (-right, -up, out)."""
    def fn(b):
        M = T(*frag_centre(i)) @ Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        with b.at(M.inverted()):
            A = FR.inset(FULL, .088)
            sign = [FR.ccw(on_sign(FLAME[::2])), FR.ccw(on_sign(ANVIL[::1]))]
            bands = [FR.ccw(box(-.76, y - w, .76, y + w)) for y, w in BANDS]
            P, F = FR.cdt([OUTLINE, A, HOLE] + sign + bands, list(CRACKS.values()))
            F = [f for f in F if FR.inside(FR.centre(P, f), OUTLINE) and not FR.inside(FR.centre(P, f), HOLE)]
            own = [owner(*FR.centre(P, f)) for f in F]

            def mat(c):
                if not FR.inside(c, A) or any(FR.inside(c, q) for q in bands):
                    return GN
                return BR if any(FR.inside(c, o) for o in sign) else "wood"
            pc = FR.solid(b, shield_pos, P, F, lambda k, c: own[k] == i, lambda x, y: .036, -SH_T, mat, rim=GN, cut="wood", bands=(-.004,), band_mats=(GN, "wood"), back="wood")
            pc["plate"] = [(q[1], q[0], q[2], q[3]) for q in pc["plate"]]
    return fn
