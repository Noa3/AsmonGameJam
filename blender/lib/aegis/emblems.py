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
