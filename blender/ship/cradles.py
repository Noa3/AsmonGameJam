"""SHP-CRADLE: three service stands for the 5 / 7 / 9 m mechs.

Origin = origin of the mech: put both on the same transform. The plate under the feet ends at z = 0 and the
plinth reaches down to z = -PLINTH, so stand the pair PLINTH metres above the hangar floor. Mech faces -Y.
Nodes: frame (fixed), clamp_l / clamp_r (pivot on the side posts, turn about the vertical axis to let go:
clamp_l by +70, clamp_r by -70 degrees, Godot rotation.y), bridge (boarding bridge in front of the chest
hatch, parked along the left walk; -90 degrees swings it in front of the mech).
"""
import math
from dataclasses import dataclass

from mathutils import Vector as V

from aegis.assets import Asset, Node
from aegis.geo import R, S, T, aim, bezier, lerp, linspace
from kit import (TAU, beam, board, border, circle, crate, gear, ladder, lantern, offset, pendant, pipe, rail, rect, rod, sheet, studs)

PLINTH = .30


@dataclass
class C:
    h: float          # height of the mech
    gap: float        # half width kept free for the mech
    back: float       # y of the rear posts (behind cape and thrusters)
    front: float      # y of the front posts
    cat: float        # height of the service catwalk
    pad: tuple        # middle of the clamp pad on the mech's left side: x, y, z
    pad_s: tuple      # pad length along y, height
    walk: float = 1.15
    post: float = .30


SIZES = {
    "klinge": C(5.0, 1.95, 1.45, -1.15, 2.45, (1.14, .06, 3.72), (.50, .42)),
    "falke": C(7.0, 2.25, 1.75, -1.35, 4.05, (1.53, .06, 5.40), (.60, .50), 1.2, .34),
    "bastion": C(9.0, 3.95, 2.60, -1.90, 5.35, (3.02, .10, 6.75), (.95, .80), 1.3, .42),
}


def frame(b, c):
    k = c.h / 5
    w = c.walk
    xo = c.gap + w                      # outer edge of the side walks
    xp = c.gap + w * .5                 # posts stand under the middle of the walks
    top = c.h + .55
    yb, yf = c.back + w, c.front        # rear and front edge of the catwalk
    # --- plinth: two steps, foot plates, brass rim
    o = [(-c.gap * .78, yf - .25), (c.gap * .78, yf - .25), (c.gap, yf + .35), (c.gap, c.back), (-c.gap, c.back), (-c.gap, yf + .35)]
    with b.at(T(0, 0, -PLINTH)):
        b.prism(offset(o, -.34), .14, mat="gun", side_mat="brass", bevel=.02)
        b.prism(o, PLINTH - .012, mat="dark", side_mat="green", bevel=.02)
        border(b, o, .14, PLINTH + .02, "gold", z=.0)
    for s in (-1, 1):
        x = s * (.36, .46, 1.04)[("klinge", "falke", "bastion").index(c.name)]
        b_w = (.60, .70, 1.15)[("klinge", "falke", "bastion").index(c.name)]
        with b.at(T(x, -.16 * k, -.02)):
            b.prism(rect(b_w, 1.0 * k, .10), .02, mat="gun", bevel=0, back=False)
            border(b, rect(b_w + .14, 1.0 * k + .14, .14), .07, .028, "brass", seat=True)
    studs(b, [((*p, .03), (0, 0, 1)) for i in range(6) for a, q in [(V((*offset(o, .07)[i], 0)), V((*offset(o, .07)[(i + 1) % 6], 0)))]
              for p in [tuple(a.lerp(q, (j + .5) / max(1, round((q - a).length / 1.3))).xy) for j in range(max(1, round((q - a).length / 1.3)))]], .025)
    # --- posts
    pw = c.post
    for s in (-1, 1):
        for y, z1 in ((c.back + w * .5, top), (c.front + .35, c.cat - .1)):
            with b.at(T(s * xp, y, -PLINTH)):
                b.box((pw * 1.9, pw * 1.9, .12), mat="brass", bevel=0, center=False)
                with b.at(T(0, 0, .12)):
                    b.box((pw * 1.45, pw * 1.45, .22), mat="brass", bevel=0, center=False, taper=(.8, .8))
            board(b, T(s * xp, y, (z1 - PLINTH) / 2) @ R("Y", 90), z1 + PLINTH, pw, pw, "iron", faces="yYzZ")
            n = int((z1 - .4) / 1.0)
            studs(b, [((s * xp + sx * pw * .505, y, .4 + 1.0 * i), (sx, 0, 0)) for i in range(n) for sx in (-1, 1)], .036, "iron")
        # braces under the walk
        y0, y1 = c.front + .35, c.back + w * .5
        beam(b, (s * xp, y0, c.cat - 1.0 * k), (s * xp, lerp(y0, y1, .42), c.cat - .16), .08, .10, "iron", up=(1, 0, 0))
        beam(b, (s * xp, y1, c.cat - 1.0 * k), (s * xp, lerp(y0, y1, .58), c.cat - .16), .08, .10, "iron", up=(1, 0, 0))
        beam(b, (s * xp, y0, .5), (s * xp, y1, c.cat - 1.0 * k), .045, .05, "iron", up=(1, 0, 0))
        beam(b, (s * xp, y1, .5), (s * xp, y0, c.cat - 1.0 * k), .045, .05, "iron", up=(1, 0, 0))
    # --- head beam with the squad's gear and two lamps
    ym = c.back + w * .5
    board(b, T(0, ym, top + .10), 2 * xp + pw * 1.6, pw * 1.05, .34, "green")
    for z in (top - .06, top + .28):
        board(b, T(0, ym, z), 2 * xp + pw * 2.0, pw * 1.35, .09, "gold")
    studs(b, [((x, ym - pw * .53, top + .11), (0, -1, 0)) for x in linspace(-xp, xp, 11) if abs(x) > .55 * k], .035)
    gear(b, T(0, ym - pw * .5, top + .12) @ R("X", 90), .42 * k, 8, .10, 4)
    for s in (-1, 1):
        pts = [V((s * (xp - .9 * k * math.sin(a)), ym, top - .1 - .9 * k * math.cos(a) * 1.0)) for a in linspace(0, math.pi / 2, 5)]
        for p, q in zip(pts, pts[1:]):
            beam(b, p, q, .09, .10, "iron", up=(0, 1, 0))
        with b.at(T(s * xp, ym, top + .32)):         # finials
            b.lathe([(.16, 0), (.10, .08), (.16, .22), (.05, .40), (0, .42)], segs=8, mat="gold", caps=(False, False))
        # work lamps on arms, above and in front of the shoulders
        q = V((s * (c.gap - .15), ym - .9 * k, top - .05))
        b.tube(bezier([(s * (c.gap - .05), ym - pw * .4, top + .05), (s * (c.gap - .05), ym - .5 * k, top + .30), q], 4), .035, segs=5, mat="brass")
        pendant(b, q, .22, .30, lvl=1)
        lantern(b, (s * xp, c.front + .35, c.cat + 1.12), .55)
    # --- catwalk: two side walks and a rear walk
    def deck(x0, x1, y0, y1, along_y):
        L, W = (y1 - y0, x1 - x0) if along_y else (x1 - x0, y1 - y0)
        m = T((x0 + x1) / 2, (y0 + y1) / 2, 0) @ R("Z", 90 if along_y else 0)
        n = max(3, round(W / .30))
        for i in range(n):
            board(b, m @ T(0, -W / 2 + W / n * (i + .5), c.cat - .03), L, W / n - .015, .05, "wood", faces="xXyYZz")
        for s in (-1, 1):
            board(b, m @ T(0, s * (W / 2 - .03), c.cat - .10), L, .06, .18, "iron", faces="xXyYzZ")
        for t in linspace(-L / 2 + .15, L / 2 - .15, max(2, round(L / 1.6))):
            board(b, m @ T(t, 0, c.cat - .12) @ R("Z", 90), W - .1, .09, .12, "gun", faces="yYz")
    for s in (-1, 1):
        x0, x1 = sorted((s * c.gap, s * xo))
        deck(x0, x1, yf, c.back, True)
    deck(-xo, xo, c.back, yb, False)
    z = c.cat
    e = .06
    gapy = c.front + 1.15                            # opening for the boarding bridge on the left side
    rail(b, [(xo - e, yf + e + .75, z), (xo - e, yb - e, z), (-xo + e, yb - e, z), (-xo + e, yf + e, z), (-c.gap - e, yf + e, z)], 1.0, step=1.9, r=.035)
    rail(b, [(c.gap + e, gapy, z), (c.gap + e, c.back + e, z), (-c.gap - e, c.back + e, z), (-c.gap - e, yf + e, z)], 1.0, step=1.9, r=.03)
    # --- ladder at the left front, service gear
    ladder(b, (xo + .12, yf + .42, -PLINTH), (xo + .12, yf + .42, c.cat + .95), .55, out=(1, 0, 0), step=.38)
    for i, (x, r) in enumerate(((-.40, .075), (.16, .055), (.42, .075))):
        x *= k ** .5                                 # supply hoses hang in arcs behind the mech
        b.hose([(x, ym, top - .05), (x * 1.3, ym + .10, top - .9 * k), (x * 2.2, ym + w * .44, lerp(c.cat, top, .30)), (x * 2.5, ym + w * .40, c.cat + .12)],
               r, segs=5, mat="leather" if i else "copper", ribs=.0, n=4)
    for s in (-1, 1):
        x = s * (c.gap * .5)
        with b.at(T(x, c.back + .30, -PLINTH)):       # pressure bottles beside the plinth
            for j, d in enumerate((-.24, .24)):
                with b.at(T(d * k ** .5, .0, 0)):
                    r = .19 * k ** .5
                    hh = 1.15 * k ** .5
                    b.lathe([(r * 1.1, 0), (r * 1.1, .10), (r, .14), (r, hh), (r * .75, hh + r * .55), (r * .3, hh + r * .8), (r * .3, hh + r * 1.3), (0, hh + r * 1.35)], segs=9,
                            mats=["brass", "brass", "copper" if j else "green", "copper" if j else "green", "copper" if j else "green", "brass", "brass"], caps=(False, False))
    pipe(b, [(-c.gap * .5, c.back + .30, 1.15 * k ** .5), (-c.gap * .5, c.back + .55, c.cat * .55), (-xp + .25, ym, c.cat * .6), (-xp + .25, ym, c.cat - .1)], .05, "copper", segs=5, n=3)
    with b.at(T(-xo + .35, c.back + w * .45, c.cat)):    # tool box on the walk
        b.box((.42, .75, .36), mat="green", bevel=0, center=False)
        with b.at(T(0, 0, .36)):
            b.box((.44, .77, .06), mat="brass", bevel=0, center=False)
    # name plate on the plinth
    with b.at(T(0, yf - .25 - .005, -PLINTH * .5 + .01) @ R("X", 90)):
        b.prism(rect(.9 * k, PLINTH * .62, .03), .03, mat="gold", bevel=.006)


def clamp(b, c, s):
    """Padded arm from the front of the rear post to the outside of the shoulder."""
    k = c.h / 5
    px, py, pz = c.pad
    x0, y0 = s * (c.gap + .02), c.back - .10
    L, H_ = c.pad_s
    b.cyl((x0, y0, pz - .45 * k ** .5), (x0, y0, pz + .30 * k ** .5), .10 * k ** .5, segs=10, mat="gun", bevel=0)
    for dz in (-.42, .27):
        b.cyl((x0, y0, pz + dz * k ** .5 - .05), (x0, y0, pz + dz * k ** .5 + .05), .15 * k ** .5, segs=10, mat="gold", bevel=0)
    elbow = (s * (c.gap - .02), lerp(y0, py, .55), pz)
    hand = (s * (px + .07), py, pz)               # ends inside the pad's back plate
    beam(b, (x0, y0, pz), elbow, .13 * k ** .5, .20 * k ** .5, "green")
    beam(b, elbow, hand, .11 * k ** .5, .17 * k ** .5, "green")
    with b.at(T(*elbow), S(k ** .5)):
        b.lathe([(.05, -.17), (.11, -.15), (.14, -.12), (.14, .12), (.11, .15), (.05, .17)], segs=12, mats=["brass", "gold", "gun", "gold", "brass"], smooth=20)
    rod(b, (x0, y0 - .05, pz - .32 * k ** .5), (s * (px + .22), py + .05, pz - .13 * k ** .5), .05 * k ** .5, "copper", "steel", segs=7)
    # pad: curved shell with leather lining, clear of the armour
    def P(u, v, d):
        y = py + (u - .5) * L
        bow = (2 * (u - .5)) ** 2 * L * .22 + (2 * (v - .5)) ** 2 * H_ * .10
        return V((s * (px - bow + d), y, pz + (v - .5) * H_))
    sheet(b, lambda u, v: P(u, v, .0), 5, 4, "leather", flip=s > 0)
    sheet(b, lambda u, v: P(u, v, .09), 5, 4, "brass", flip=s < 0)
    for u in (0, 1):
        sheet(b, lambda q, v: P(u, v, .09 * q), 2, 4, "gold", flip=(u == 0) == (s > 0))
    for v in (0, 1):
        sheet(b, lambda u, q: P(u, v, .09 * q), 5, 2, "gold", flip=(v == 1) == (s > 0))
    studs(b, [(P(u, v, .09), (s, 0, 0)) for u in (.12, .5, .88) for v in (.14, .86)], .022 * k ** .5)


def bridge(b, c):
    """Boarding bridge, parked along the front of the left side walk; hinge at its outer front corner."""
    x0, y0 = c.gap + .06, c.front + .04
    L, W = c.gap + .35, .80                          # reaches past the middle of the chest
    z = c.cat + .02
    b.cyl((x0, y0, z - .30), (x0, y0, z + 1.0), .05, segs=8, mat="gold", bevel=0)
    # authored in the parked position: pointing away from the mech (-Y), beside the left walk
    n = 4
    for i in range(n):
        board(b, T(x0 + W / n * (i + .5), y0 - L / 2, z) @ R("Z", 90), L - .06, W / n - .015, .05, "wood", faces="xXyYzZ")
    for x in (x0 + .02, x0 + W - .02):
        board(b, T(x, y0 - L / 2, z - .06) @ R("Z", 90), L, .05, .16, "iron", faces="xXyYzZ")
        rail(b, [(x, y0 - .12, z), (x, y0 - L + .08, z)], .95, step=1.1, r=.028)
    beam(b, (x0 + W / 2, y0 - .1, z - .75), (x0 + W / 2, y0 - L * .7, z - .1), .08, .10, "copper", up=(1, 0, 0))
    beam(b, (x0 + .02, y0, z - .75), (x0 + W / 2 + .05, y0 - .1, z - .75), .08, .08, "gun")
    with b.at(T(x0 + W / 2, y0 - L + .05, z - .02)):
        b.box((W * .9, .10, .12), mat="leather", bevel=.02)


def asset(name):
    c = SIZES[name]
    c.name = name
    y0 = c.back - .10
    return Asset(nodes={
        "frame": Node(lambda b: frame(b, c)),
        "clamp_l": Node(lambda b: clamp(b, c, 1), pivot=(c.gap + .02, y0, c.pad[2])),
        "clamp_r": Node(lambda b: clamp(b, c, -1), pivot=(-c.gap - .02, y0, c.pad[2])),
        "bridge": Node(lambda b: bridge(b, c), pivot=(c.gap + .06, c.front + .04, c.cat)),
    }, budget=7000, ao=.6)


ASSETS = {"cradle_" + n: asset(n) for n in SIZES}
