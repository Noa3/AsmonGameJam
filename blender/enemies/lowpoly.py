"""Cheap building blocks for the enemies: few triangles, still worn edges, gold borders and studs.

Player mechs pay for real chamfers on every plate. A crowd soldier has 4,000 triangles in all, so
here the cross-sections bring their own chamfer faces, and those carry the worn-edge flag.
"""
import math

from mathutils import Matrix, Vector as V

from aegis.geo import R, T, aim, lerp, net


def sides(b):
    """`for s in sides(b):` runs the body for the left side and mirrored for the right one."""
    yield "L"
    with b.mirrored():
        yield "R"


def frame(y_axis, z_axis, at=(0, 0, 0)):
    """Matrix with local -Z along (at -> target) style axes: give the wanted Y and Z directions."""
    z = V(z_axis).normalized()
    x = V(y_axis).cross(z).normalized()
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    m.translation = V(at)
    return m


def limb(p, q):
    """Frame at p whose -Z axis runs to q while -Y keeps facing the front."""
    return frame((0, 1, 0), V(p) - V(q), p)


def worn(piece, faces):
    for i in faces:
        if i < len(piece["edge"]):
            piece["edge"][i] = 1
    return piece


def block(b, rows, mat="iron", mats=None, caps=(True, True), ridge=0.0, bright=(), smooth=30, edges=True):
    """Chamfered box loft. rows bottom to top: (z, half width, front, back, chamfer[, cx, cy]).

    Chamfer faces and the bands listed in `bright` show worn edges. `ridge` pushes a keel out of the
    front. 16 triangles per band (18 with a ridge), 6 per cap.
    """
    rings = []
    for r in rows:
        z, w, f, k, c = r[:5]
        cx, cy = (tuple(r[5:]) + (0, 0))[:2]
        p = [(-w + c, -f), (w - c, -f), (w, -f + c), (w, k - c), (w - c, k), (-w + c, k), (-w, k - c), (-w, -f + c)]
        if ridge:
            p.insert(1, (0, -f - ridge))
        rings.append([V((x + cx, y + cy, z)) for x, y in p])
    pc = b.loft(rings, mat=mat, mats=mats, caps=caps, smooth=smooth)
    n = len(rings[0])
    ch = (2, 4, 6, 8) if ridge else (1, 3, 5, 7)
    if edges:      # broad facets are plates, not edges
        worn(pc, [q * n + k for q in range(len(rows) - 1) for k in ch if max(rows[q][4], rows[q + 1][4]) < .024])
    worn(pc, [q * n + k for q in bright for k in range(n)])
    return pc


def box4(b, rows, mat="iron", mats=None, caps=(True, True), smooth=30):
    """Plain four-sided loft, 8 triangles per band. rows: (z, half width, front, back[, cx, cy])."""
    rings = []
    for r in rows:
        z, w, f, k = r[:4]
        cx, cy = (tuple(r[4:]) + (0, 0))[:2]
        rings.append([V((x + cx, y + cy, z)) for x, y in ((-w, -f), (w, -f), (w, k), (-w, k))])
    return b.loft(rings, mat=mat, mats=mats, caps=caps, smooth=smooth)


def along(b, secs, mat="iron", mats=None, caps=(True, True), smooth=30, bright=()):
    """Loft towards -Y from cross-sections (y, [(x, z), ...]), points counter-clockwise from the front."""
    rings = [[V((x, y, z)) for x, z in pts] for y, pts in secs]
    pc = b.loft(rings, mat=mat, mats=mats, caps=caps, smooth=smooth)
    n = len(rings[0])
    return worn(pc, [q * n + k for q in bright for k in range(n)])


def shell(b, rows, mat="iron", tmat="brass", trim=.018, rise=None, t=.014, sides="LRB", walls=None, flip=False,
          us=None, vs=None, smooth=30, back=False, back_mat="dark", bevel=0, shine=True, inlay=True):
    """Armour plate from a control net without back side and chamfers; its border is worn bright."""
    P = net(rows)
    us = [i / (len(rows[0]) - 1) for i in range(len(rows[0]))] if us is None else us
    vs = [i / (len(rows) - 1) for i in range(len(rows))] if vs is None else vs
    at = b.plate(P, us=us, vs=vs, t=t, trim=trim, rise=rise, mat=mat, tmat=tmat, sides=sides, flip=flip, back=back,
                 back_mat=back_mat, bevel=bevel, smooth=smooth, walls=sides if walls is None else walls, inlay=inlay)
    if shine and not bevel and not trim:      # bordered plates: the library shades the rim as a rolled bead
        pc = b.pieces[-1]
        g = b.mats.index(mat)
        pc["edge"] = [int(m == g and not u) for m, u in zip(pc["mats"], pc["has_uv"])]
    return at


def strip(b, rows, mat, mats=None, smooth=30, bright=(), flip=False):
    """Bare one-sided quads from a net (rows top to bottom, each to the character's left); mats per row."""
    n = len(rows[0])
    vs = [V(p) for r in rows for p in r]
    fs = [[q * n + k, (q + 1) * n + k, (q + 1) * n + k + 1, q * n + k + 1] for q in range(len(rows) - 1) for k in range(n - 1)]
    if flip:
        fs = [f[::-1] for f in fs]
    pc = b.add(vs, fs, [m for m in mats for _ in range(n - 1)] if mats else mat, smooth=smooth)
    return worn(pc, [q * (n - 1) + k for q in bright for k in range(n - 1)])


def stud(b, m, r, mat="brass", n=5):
    with b.at(m):
        b.lathe([(r, 0), (0, r * .62)], segs=n, mat=mat, caps=(False, False), smooth=60)


def disc(b, m, r, h, mat="dark", n=8, cap=True, r2=None, mats=None):
    """Short drum standing on the surface, +Z outwards."""
    with b.at(m):
        b.lathe([(r, 0), (r, h), (r2 or r * .72, h * 1.12)], segs=n, mat=mat, mats=mats, caps=(False, cap))


def rod(b, p, q, r, mat="dark", n=8, caps=(True, True), r2=None):
    b.cyl(p, q, r, r2, segs=n, mat=mat, bevel=0, caps=caps)


def core(b, m, r, glow="glow_red", ring="brass", n=8, depth=.02):
    """Glowing round core in a metal ring, +Z outwards."""
    with b.at(m):
        b.lathe([(r * 1.5, -depth), (r * 1.5, depth * .5), (r * 1.12, depth), (r, depth * .3), (0, depth * .55)], segs=n,
                mats=[ring, ring, "dark", glow], caps=(False, False), smooth=30)


def socket_matrix(bones, name):
    """Places an attachment on its socket: +Z of the model runs along the bone, -Y along the bone's Z axis.

    This is what BoneAttachment3D does with an exported .glb, so crowd mesh and attachment agree."""
    h, t, _, z = bones[name]
    y = (V(t) - V(h)).normalized()
    z = V(z)
    z = (z - y * z.dot(y)).normalized()
    m = Matrix((y.cross(z), -z, y)).transposed().to_4x4()
    m.translation = V(h)
    return m


# Sign of the enemy army: a flame above an anvil (Noa replaced the old rune on 2027-01-01). Height 1, centred.
# One outline per closed shape, counter-clockwise. Every model that carries the sign reads it from here.
RUNE = [      # convex pieces: the arena banner cuts them along the folds of the cloth
    [(.07, .02), (.14, .09), (.15, .19), (.11, .30), (.07, .40), (.05, .50), (-.04, .40), (-.11, .30), (-.16, .19), (-.14, .09), (-.06, .02)],
    [(-.46, -.13), (-.28, -.20), (.30, -.20), (.30, -.06), (-.28, -.06), (-.46, -.10)],
    [(-.10, -.39), (.10, -.39), (.10, -.20), (-.10, -.20)],
    [(-.28, -.50), (.28, -.50), (.28, -.43), (.10, -.39), (-.10, -.39), (-.28, -.43)],
]


def halves(o):
    """The two parts of a convex outline left and right of x = 0."""
    out = []
    for s in (-1, 1):
        q = []
        for (x0, y0), (x1, y1) in zip(o, o[1:] + o[:1]):
            if x0 * s >= 0:
                q.append((x0, y0))
            if x0 * x1 < 0:
                q.append((0, y0 + (y1 - y0) * x0 / (x0 - x1)))
        if len(q) > 2:
            out.append(q)
    return out


def rune(b, size, depth, place=None, project=None, mat="brass", ridge=False):
    """Relief of the army sign: +Z outwards on `place`, or bent onto a surface with project(x, y) -> (point, normal);
    `ridge` cuts it at x = 0 for shields with a fold in the middle."""
    for o in [h for o in RUNE for h in halves(o)] if ridge else RUNE:
        pts = [(x * size, y * size) for x, y in o]
        if project:
            def bend(p):
                q, n = project(p.x, p.y)
                return V(q) + V(n) * p.z
            pc = b.prism(pts, depth, mat=mat, bevel=0, back=False, project=bend)
        else:
            with b.at(place):
                pc = b.prism(pts, depth, mat=mat, bevel=0, back=False)
        worn(pc, range(1, len(pc["edge"])))
