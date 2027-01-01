"""Gold relief emblems as 2D outlines (unit height, centred), used by prisms and projections."""
import math

from mathutils import Vector as V

from .geo import T, bezier


def _curve(points, n=5):
    return [(p.x, p.y) for p in bezier([(x, y, 0) for x, y in points], n)]


def fleur_de_lis():
    """Closed outlines (counter-clockwise) of a heraldic lily, height 1, origin at its centre."""
    petal = _curve([(0, .52), (.075, .36), (.118, .20), (.085, .04), (.045, -.08)], 4)
    centre = petal + [(-x, y) for x, y in reversed(petal[1:])] if petal[0][0] == 0 else petal
    side = (_curve([(.065, -.08), (.11, .04), (.19, .16), (.29, .22), (.38, .16), (.41, .05),
                    (.36, -.04)], 3)
            + _curve([(.29, -.045), (.315, .03), (.285, .075), (.225, .05), (.185, -.03),
                      (.165, -.10)], 3))
    band = [(-.215, -.10), (.215, -.10), (.215, -.155), (-.215, -.155)]
    stem = _curve([(.05, -.155), (.055, -.26), (.0, -.50)], 4)
    tail = stem + [(-x, y) for x, y in reversed(stem[:-1])]
    curl = (_curve([(.075, -.155), (.11, -.24), (.20, -.30), (.27, -.26)], 3)
            + _curve([(.245, -.225), (.20, -.235), (.165, -.20), (.155, -.155)], 3))

    def m(o):
        return [(-x, y) for x, y in o]
    return [centre, side, m(side), band, tail, curl, m(curl)]


def star4(r=.5, k=.16):
    o = []
    for i in range(8):
        a = math.pi / 4 * i + math.pi / 2
        q = r if i % 2 == 0 else r * k * 1.6
        o.append((q * math.cos(a), q * math.sin(a)))
    return [o]


def _mx(o):
    return [(-x, y) for x, y in o]


def crown():
    """Open crown, height 1, origin at its centre."""
    half = [(0, .26), (.10, .00), (.20, .24), (.30, -.02), (.47, .20), (.40, -.24)]
    body = [(-x, y) for x, y in reversed(half)] + half[1:]
    out = [body, [(-.42, -.50), (.42, -.50), (.44, -.34), (-.44, -.34)]]
    for x, y, r in ((0, .34, .085), (.20, .30, .060), (-.20, .30, .060), (.48, .26, .060), (-.48, .26, .060)):
        out.append([(x + r * math.cos(math.pi / 3 * i), y + r * math.sin(math.pi / 3 * i)) for i in range(6)])
    return out


def eagle():
    """Heraldic eagle, wings raised, head in profile to the viewer's left; height about 1.

    Returns (outlines, leaves): outlines are flat prisms, leaves are (root, tip, half width, bend,
    base height, ridge height) for `relief`, heights in units of the relief depth.
    """
    half = _curve([(0, .30), (.060, .25), (.088, .15), (.088, .04), (.066, -.07), (.030, -.15), (0, -.19)], 2)
    body = [(-x, y) for x, y in reversed(half[1:-1])] + half
    head = [(.050, .22), (.056, .31), (.050, .385), (.022, .435), (-.020, .448), (-.052, .432), (-.086, .414),
            (-.114, .386), (-.114, .352), (-.092, .374), (-.060, .372), (-.042, .340), (-.050, .28), (-.060, .22)]
    edge = bezier([(.045, .195, 0), (.13, .232, 0), (.215, .305, 0), (.285, .405, 0), (.335, .515, 0)], 4)

    def at(t):
        i = min(int(t * 16), 15)
        return edge[i].lerp(edge[i + 1], t * 16 - i)
    tips = [(.405, .560), (.450, .455), (.458, .345), (.440, .235), (.400, .135), (.345, .050), (.278, -.015), (.205, -.055)]
    leaves = []
    for i, tip in enumerate(tips):
        r = at(.96 - .118 * i)
        leaves.append(((r.x, r.y), tip, .041, -.016, 0, .9))
    for i, tip in enumerate(tips[:7]):
        r = at(.93 - .125 * i)
        q = r.lerp(V((*tip, 0)), .56)
        leaves.append(((r.x, r.y), (q.x, q.y), .037, -.010, .55, 1.6))
    for p, q, w in (((.055, -.06), (.150, -.185), .034), ((.145, -.175), (.225, -.165), .013),
                    ((.145, -.180), (.215, -.228), .013), ((.140, -.185), (.160, -.262), .013)):
        leaves.append((p, q, w, .0, 0, 1.0))
    for q, w in (((.060, -.50), .030), ((.118, -.415), .028)):
        leaves.append(((.018, -.15), q, w, -.012, 0, .9))
    leaves += [((-a[0], a[1]), (-c[0], c[1]), w, -k, h0, h1) for a, c, w, k, h0, h1 in leaves]
    leaves.append(((0, -.13), (0, -.57), .032, 0, .3, 1.3))
    for x, y in ((0, .10), (-.042, .05), (.042, .05), (0, -.02)):      # breast feathers
        leaves.append(((x, y + .09), (x * .8, y - .07), .032, 0, 1.0, 1.7))
    # wing arm on top of the feathers
    arm = [(p.x - .014 * i / 16, p.y + .030 * (1 - .7 * i / 16)) for i, p in enumerate(edge) if i % 2 == 0]
    low = [(p.x + .024 * i / 16, p.y - .046 * (1 - .75 * i / 16)) for i, p in enumerate(edge) if i % 2 == 0]
    band = low + arm[::-1]
    return [body, head, band, _mx(band)], leaves


def laurel(pairs=5, spread=.40):
    """Two laurel branches crossing at the foot, height about 1."""
    line = bezier([(-.13, -.50, 0), (.06, -.34, 0), (.25, -.12, 0), (spread - .02, .14, 0), (spread, .36, 0)], 4)
    L = len(line) - 1
    stem = [(p.x - .010, p.y + .008) for p in line[::3]] + [(p.x + .010, p.y - .008) for p in line[::3]][::-1]
    leaves = []
    for i in range(pairs):
        k = .24 + .70 * i / (pairs - 1) * .95
        j = min(int(k * L), L - 1)
        p, d = line[j], (line[j + 1] - line[j]).normalized()
        for s in (-1, 1):
            a = math.radians(s * 42)
            e = V((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), 0))
            q = p + e * .215
            leaves.append(((p.x, p.y), (q.x, q.y), .046, s * .014, 0, 1.0))
    q = line[-1] + (line[-1] - line[-2]).normalized() * .20
    leaves.append(((line[-1].x, line[-1].y), (q.x, q.y), .042, 0, 0, 1.0))
    leaves += [((-a[0], a[1]), (-c[0], c[1]), w, -k, h0, h1) for a, c, w, k, h0, h1 in leaves]
    return [stem, _mx(stem)], leaves


def sprig():
    """Heraldic sprig for embroidery: three leafy stems from one foot, height about 1."""
    leaves, stems = [], []
    for s, top in ((0, .30), (1, .10), (-1, .10)):
        line = bezier([(0, -.46, 0), (s * .10, -.24, 0), (s * .30, -.04, 0), (s * .44, top, 0)], 3)
        stems.append([(p.x - .011, p.y + .004 * s) for p in line] + [(p.x + .011, p.y - .004 * s) for p in reversed(line)])
        L = len(line) - 1
        for k in (.42, .72):
            p = line[int(k * L)]
            d = (line[int(k * L) + 1] - p).normalized()
            for q in (-1, 1):
                a = math.radians(q * 46)
                e = V((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), 0)) * .19
                leaves.append(((p.x, p.y), (p.x + e.x, p.y + e.y), .048, 0, 0, 1))
        d = (line[-1] - line[-2]).normalized() * .22
        leaves.append(((line[-1].x, line[-1].y), (line[-1].x + d.x, line[-1].y + d.y), .052, 0, 0, 1))
    return stems, leaves


def relief(b, emblem, project, size, depth=.02, mat="filigree", bevel=.0016):
    """Emblem made of (outlines, leaves) bent onto a surface by project(x, y) -> (point, normal).

    Leaves are roof-shaped: cheap, and their two slopes catch the light like carved feathers.
    """
    outlines, leaves = emblem
    stamp(b, outlines, None, size, depth, mat=mat, bevel=bevel, project=project)
    for p, q, w, bend, h0, h1 in leaves:
        p, q = V((*p, 0)), V((*q, 0))
        d = q - p
        s = V((-d.y, d.x, 0)).normalized()
        rows = []
        for t, k in ((0, .45), (.35, .95), (.72, .85)):
            c = p + d * t + s * (bend * 4 * t * (1 - t))
            rows.append((c - s * (w * k), c, c + s * (w * k)))

        def up(x, h):
            o, n = project(x.x * size, x.y * size)
            return o + n * (h * depth)
        vs = [up(x, h) for r in rows for x, h in zip(r, (h0, h1, h0))] + [up(q, h0 + .15)]
        fs = [[3 * i + 3, 3 * i + 4, 3 * i + 1, 3 * i] for i in range(2)] \
            + [[3 * i + 4, 3 * i + 5, 3 * i + 2, 3 * i + 1] for i in range(2)] + [[9, 7, 6], [9, 8, 7]]
        b.add(vs, fs, mat, smooth=15)


def stamp(b, outlines, place, size, depth=.008, mat="filigree", bevel=.0016, project=None):
    """Put a relief on a surface. `place` is a matrix with +Z on the normal and +Y up.

    project(x, y) -> (point, normal) in builder space bends it onto a curved plate instead.
    """
    for o in outlines:
        pts = [(x * size, y * size) for x, y in o]
        if project:
            def bend(p):
                q, n = project(p.x, p.y)
                return q + n * p.z
            b.prism(pts, depth, mat=mat, bevel=bevel, back=False, project=bend)
        else:
            with b.at(place):
                b.prism(pts, depth, mat=mat, bevel=bevel, back=False)
