"""Shared building blocks of Mission 3, the sky fortress (M3-FORTRESS and M3-CLOUDS).

Metres, Z up. Re-uses the rolled sections, rivets, railings and lanterns of Mission 2 and the rock meshes
of the environment kit. Two kinds of construction:
  metal parts  -> material `machine`  (iron, dark, gun, steel, brass, rust, glow_gold, crystal)
  stone parts  -> material `env`      (slate, ashlar, limestone, rock, core, terracotta, planks)
In mixed assets every surface is its own node (`stone` with material env, `metal` with machine).
"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.join(HERE, "..", "mission2") not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "mission2")))
if os.path.join(HERE, "..", "env") not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "env")))

from aegis.geo import R, S, T, aim, bezier, linspace  # noqa: E402,F401
from parts import (TAU, X, Y, Z, ang, around, bar, band, box, cells, channel, facing, gear, ibeam, keep, ladder, lantern,  # noqa: E402,F401
                   line, plate, railing, section, sheet, studs, tee, torus, wheel, flange, pipe, rect, ring_frame, lattice, place, axes, inset, glazing)
import envlib as EL  # noqa: E402

SLATE = "slate"            # dark blue-grey deck slabs
PAVE = "ashlar"            # pale courtyard paving
KERB = "limestone"
RAIL_H = 1.15              # guard rail height above the stone kerb (human scale: 1.61 m above the deck)


# ---------------------------------------------------------------- paved surfaces (env)
def pave(b, x0, x1, y0, y1, z=0.0, mat=SLATE, nx=4, ny=4):
    """Stone paving of a rectangle at height z, facing up. UVs come from the box mapping (metres)."""
    sheet(b, T(0, 0, z), cells(linspace(x0, x1, nx + 1), linspace(y0, y1, ny + 1)), mat)


def strips(b, x0, x1, y0, y1, z=0.0, mat="brass", w=.07, xs=(), ys=(), h=.012):
    """Brass or steel setting strips flush with a paved top: expansion joints that catch the light."""
    for x in xs:
        bar(b, (x, y0, z + h * .5), (x, y1, z + h * .5), w, h, mat, caps=True)
    for y in ys:
        bar(b, (x0, y, z + h * .5), (x1, y, z + h * .5), w, h, mat, caps=True)


def grate(b, x, y, z=0.0, sx=1.4, sy=.9, mat="gun"):
    """Recessed iron drain grate: dark well with three bars."""
    bar(b, (x - sx / 2, y, z - .16), (x + sx / 2, y, z - .16), sy, .04, "dark")
    for k in (-.33, 0.0, .33):
        bar(b, (x, y + k * sy, z - .01), (x, y + k * sy, z - .01), sx, .04, mat, caps=False)


# ---------------------------------------------------------------- stone kerbs and parapets (env node)
def kerb_run(b, x0, x1, y_edge, w=1.25, h=.46, block=2.4, mat=KERB, over=.06, rng=None, z=0.0):
    """Coping of cut stone along an edge at y = y_edge, running towards +Y (interior side).
    Blocks with tight chamfers, a darker joint every block, overhanging the edge slightly."""
    n = max(1, round((x1 - x0) / block))
    ww = (x1 - x0) / n
    for i in range(n):
        a, c = x0 + i * ww, x0 + (i + 1) * ww
        hh = h + ((rng.uniform(-.025, .02)) if rng else 0.0)
        box(b, (a + .02, y_edge - over, z), (c - .02, y_edge + w, z + hh), mat, 0.0, axis=0)
    # projecting bed course under the coping
    box(b, (x0, y_edge - over * .5, z - .10), (x1, y_edge + w * .92, z), mat, 0.0, axis=0)


def corner_block(st, me, x, y, s=1.45, h=1.9, lamp=False, z=0.0, mat=KERB):
    """Stone corner pier that closes the meeting of two kerbs, with a brass cap and an optional warm lamp."""
    box(st, (x - s / 2, y - s / 2, z), (x + s / 2, y + s / 2, z + h), mat, .035, axis=2)
    box(st, (x - s / 2 - .12, y - s / 2 - .12, z + h), (x + s / 2 + .12, y + s / 2 + .12, z + h + .22), mat, .028, axis=0)
    with me.at(T(x, y, z + h + .22)):
        me.lathe([(.36, 0), (.30, .14), (.1, .22), (.08, .34), (0, .36)], segs=6, mat="brass", caps=(False, True), smooth=35)
    if lamp:
        small_lamp(me, (x, y, z + h + .22 + .36), .30, mat="iron")


def sector_stone(b, ri, ro, t0, t1, z0, z1, mat=KERB, ch=.035):
    """One wedge-shaped coping stone between two radii and two angles, top chamfered."""
    def pt(rr, t, zz):
        return V((rr * math.cos(t), rr * math.sin(t), zz))
    lo = [pt(ri, t0, z0), pt(ro, t0, z0), pt(ro, t1, z0), pt(ri, t1, z0)]
    mid = [pt(ri, t0, z1 - ch), pt(ro, t0, z1 - ch), pt(ro, t1, z1 - ch), pt(ri, t1, z1 - ch)]
    hi = [pt(ri + ch, t0 + ch / ro, z1), pt(ro - ch, t0 + ch / ro, z1), pt(ro - ch, t1 - ch / ro, z1), pt(ri + ch, t1 - ch / ro, z1)]
    vs = lo + mid + hi
    fs = []
    for q in range(4):
        q2 = (q + 1) % 4
        fs += [[q, q2, 4 + q2, 4 + q], [4 + q, 4 + q2, 8 + q2, 8 + q]]
    fs += [[3, 2, 1, 0], [8, 9, 10, 11]]
    b.add(vs, fs, mat, smooth=20)


def kerb_arc(b, r, a0, a1, w=1.3, h=.46, mat=KERB, z=0.0, n=12):
    """Curved kerb of coping stones along a sector of radius r (outer edge), from angle a0 to a1."""
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        e = (t1 - t0) * .02
        sector_stone(b, r - w, r + .05, t0 + e, t1 - e, z - .10, z + h, mat)
    # projecting bed course under the coping
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        sector_stone(b, r - w * .92, r + .02, t0, t1, z - .22, z - .10, mat, ch=.01)


# ---------------------------------------------------------------- railings (metal node)
def post(b, p, h, w=.09, mat="iron", cap="brass"):
    """Square guard post with a brass ball cap."""
    bar(b, (p[0], p[1], p[2]), (p[0], p[1], p[2] + h), w, w, mat, 0.0, up=(0, 1, 0))
    with b.at(T(p[0], p[1], p[2] + h)):
        b.lathe([(w * .8, 0), (w * .95, .05), (w * .5, .12), (0, .15)], segs=4, mat=cap, caps=(False, False), smooth=40)


def rail(b, p, q, h=1.15, step=2.5, posts=(True, True), kick=True, mat="iron", top="steel", mid="iron",
         r=.028, at=None, post_h=None, w=.09):
    """Guard rail along p -> q: square posts, a hand-worn top tube, a mid tube and a toe board. 1.15 m = human height."""
    p, q = V((p[0], p[1], p[2] if len(p) > 2 else 0)), V((q[0], q[1], q[2] if len(q) > 2 else 0))
    L = (q - p).length
    if L < .05:
        return
    d = (q - p) / L
    b.tube([p + Z * h, q + Z * h], r, segs=5, mat=top, caps=(False, False))
    b.tube([p + Z * (h * .53), q + Z * (h * .53)], r * .72, segs=4, mat=mid, caps=(False, False))
    if kick:
        bar(b, p + Z * .085 + d * .03, q + Z * .085 - d * .03, .012, .17, mat, caps=False)
    if at is not None:
        xs = list(at)
    else:
        n = max(1, round(L / step))
        xs = [i * L / n for i in range(0 if posts[0] else 1, n + (1 if posts[1] else 0))]
        if not xs:
            xs = [L / 2]
    for x in xs:
        post(b, p + d * x, (post_h or h) - .15, w, mat)


def rail_arc(b, r, a0, a1, h=1.15, npost=7, mat="iron", top="steel", z=0.0):
    """Curved guard rail on a circle of radius r, angles in radians."""
    # rails as short straight tubes between angular stations
    m = max(2, int(round((a1 - a0) / math.radians(4.5))))
    pts = [V((r * math.cos(a0 + (a1 - a0) * i / m), r * math.sin(a0 + (a1 - a0) * i / m), z)) for i in range(m + 1)]
    for a, c in zip(pts, pts[1:]):
        b.tube([a + Z * h, c + Z * h], .028, segs=5, mat=top, caps=(False, False))
        b.tube([a + Z * h * .53, c + Z * h * .53], .020, segs=4, mat=mat, caps=(False, False))
        bar(b, a + Z * .085, c + Z * .085, .012, .17, mat, caps=False)
    for i in range(npost):
        a = a0 + (a1 - a0) * (i + .5) / npost
        post(b, (r * math.cos(a), r * math.sin(a), z), h - .15, .09, mat)


# ---------------------------------------------------------------- small fittings
def small_lamp(b, p, r=.26, down=False, mat="iron", light="glow_gold"):
    """Warm caged lamp: cast cap, glass bulb, guard ring. About 70 triangles."""
    with b.at(T(*p) @ R("X", 180 if down else 0)):
        b.lathe([(r * 1.2, 0), (r * 1.2, r * .26), (r * .62, r * .44), (0, r * .5)], segs=5, mat=mat, caps=(False, False), smooth=40)
        b.lathe([(r * .62, r * .34), (r * .76, r * .60), (0, r * .96)], segs=5, mat=light, caps=(False, False), smooth=50)


def crystal_core(b, p, r=.9, h=2.4, mat="crystal", axis=(0, 0, 1), cage=True, seed=0):
    """Aether crystal: faceted double pyramid with brass bands. Origin at the middle."""
    ax = V(axis).normalized()
    with b.at(aim(V(p), V(p) + ax)):
        k = 6
        ring = [(r * math.cos(TAU * i / k + seed), r * math.sin(TAU * i / k + seed) * .86, 0) for i in range(k)]
        vs = [V((0, 0, -h / 2))] + [V((x, y, 0)) for x, y, _ in ring] + [V((0, 0, h / 2))]
        fs = [[0, 1 + (i + 1) % k, 1 + i] for i in range(k)] + [[1 + i, 1 + (i + 1) % k, k + 1] for i in range(k)]
        b.add(vs, fs, mat, smooth=8)
        if cage:
            for z in (-h * .30, h * .30):
                rr = r * (1 - abs(z) / (h / 2)) * 1.12
                band(b, rr, z - .07, .14, .028, k, "brass", rr)


def chain(b, p, q, link=.34, w=.085, t=.024, mat="iron", twist=True):
    """Hanging chain as forged links: alternating bars, 12 triangles each, 0.34 m pitch."""
    p, q = V(p), V(q)
    L = (q - p).length
    if L < .1:
        return
    n = max(1, round(L / link))
    d = (q - p) / L
    side = d.cross(Z) if abs(d.z) < .95 else X
    side = side.normalized()
    up = d.cross(side).normalized()
    for i in range(n):
        a = p + d * (L * i / n + L / n * .08)
        c = p + d * (L * (i + 1) / n - L / n * .08)
        ww = side if (i % 2 == 0 or not twist) else up
        up2 = up if (i % 2 == 0 or not twist) else side
        section(b, rect(w, t, t * .3), a, c, up=up2, mat=mat, caps=True)


def hatch(b, p, w=1.6, h=1.6, mat="dark", nrm=(0, 0, -1), frame="iron"):
    """Riveted inspection hatch with hinges and a wheel handle."""
    with b.at(facing(p, nrm)):
        plate(b, T(0, 0, 0), w, h, .06, .02, mat)
        for sx in (-1, 1):
            plate(b, T(sx * w * .56, 0, -.02), .12, h * 1.05, .07, .015, frame)
        studs(b, [((sx * w * .42, sy * h * .42, .06), (0, 0, 1)) for sx in (-1, 1) for sy in (-1, 1)], .035, frame, 5)
        torus(b, T(0, 0, .13), w * .16, .025, 10, 4, frame)
        for k in (-.1, .1):
            bar(b, (-w * .16, 0, .10), (w * .16, 0, .10), .03, .03, "steel", up=(0, 1, 0))
            break


# ---------------------------------------------------------------- masonry and paving with laid out UV (env)
def quadgrid(b, a, c, d, e, nu=1, nv=1, mat="ashlar", uv=None, smooth=10, su=None, sv=None):
    """Four-sided face a -> c (bottom), d over c, e over a, split into nu x nv. uv(point, s, t) -> metres on the surface."""
    a, c, d, e = (V(p) for p in (a, c, d, e))
    vs, puv, fs = [], [], []
    su, sv = su or [i / nu for i in range(nu + 1)], sv or [j / nv for j in range(nv + 1)]     # own stations along both sides
    nu, nv = len(su) - 1, len(sv) - 1
    for t in sv:
        for s in su:
            p = a.lerp(c, s).lerp(e.lerp(d, s), t)
            vs.append(p)
            puv.append(uv(p, s, t))
    for j in range(nv):
        for i in range(nu):
            k = j * (nu + 1) + i
            fs.append([k, k + 1, k + nu + 2, k + nu + 1])
    return b.add(vs, fs, mat, smooth=smooth, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))


def ashlar_face(b, a, c, d, e, nu=1, nv=1, mat="ashlar", u0=0.0, k=1.0, pad=0.0):
    """Upright masonry face, outside to the viewer who sees a at the lower left and c at the lower right.
    Courses of half a metre (times k) stay level: v is the height itself. pad: a rim of this width keeps the baked
    occlusion of neighbouring stones out of the middle of the face."""
    L = (V(c) - V(a)).length
    if pad:
        q, r = pad / L, pad / (V(e) - V(a)).length
        n = max(1, round(L / 6))
        return quadgrid(b, a, c, d, e, mat=mat, uv=lambda p, s, t: ((u0 + s * L) / k, p.z / k), su=[0, q] + [q + (1 - 2 * q) * i / n for i in range(1, n)] + [1 - q, 1], sv=[0, r, 1 - r, 1])
    return quadgrid(b, a, c, d, e, nu, nv, mat, lambda p, s, t: ((u0 + s * L) / k, p.z / k))


def ashlar_box(b, x0, x1, y0, y1, z0, z1, mat="ashlar", batter=0.0, dz=4.0, top="limestone", faces="FRBL", u0=0.0, k=1.0, pad=0.0):
    """Masonry body with level courses; batter = metres each side leans in over the height."""
    t = batter
    lo = [(x0 - t, y0 - t, z0), (x1 + t, y0 - t, z0), (x1 + t, y1 + t, z0), (x0 - t, y1 + t, z0)]
    hi = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    nv = max(1, round((z1 - z0) / dz))
    for i, f in enumerate("FRBL"):
        if f in faces:
            j = (i + 1) % 4
            ashlar_face(b, lo[i], lo[j], hi[j], hi[i], 1, nv, mat, u0 + i * 1.7, k, pad)
    if top:
        b.add(hi, [[0, 1, 2, 3]], top, smooth=10)


def slabs(b, x0, x1, y0, y1, z=0.0, mat=SLATE, unit=1.2, rot=0.0, nx=2, ny=2, lane=None, zfn=None):
    """Paving for fortress_stone.gdshader: the UV counts courses, `unit` = height of one course in metres, rot turns the
    bond. lane(x, y) -> 0..1 marks worn walkways (COLOR.g)."""
    c, s = math.cos(math.radians(rot)) / unit, math.sin(math.radians(rot)) / unit
    xs, ys = linspace(x0, x1, nx + 1), linspace(y0, y1, ny + 1)
    vs = [(x, y, z if zfn is None else zfn(x, y)) for y in ys for x in xs]
    puv = [(x * c + y * s, y * c - x * s) for y in ys for x in xs]
    fs = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)]
    pc = b.add(vs, fs, mat, smooth=10, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))
    w = [lane(v[0], v[1]) if lane else 0.0 for v in vs]
    pc["edge_loop"] = np.array([w[i] for f in pc["f"] for i in f])
    return pc


def flat_frame(b, x0, x1, y0, y1, w, z=.012, mat="steel"):
    """Flat ring just inside a rectangle: 8 triangles. Steel angles of an expansion joint, thresholds, borders."""
    o = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    i = [(x0 + w, y0 + w, z), (x1 - w, y0 + w, z), (x1 - w, y1 - w, z), (x0 + w, y1 - w, z)]
    b.add(o + i, [[k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)], mat, smooth=10)


def flat_strip(b, p, q, w, z=.012, mat="steel"):
    """Flat strip on the floor from p to q: 2 triangles."""
    p, q = V((p[0], p[1], z)), V((q[0], q[1], z))
    n = Z.cross((q - p).normalized()) * (w / 2)
    b.add([p - n, q - n, q + n, p + n], [[0, 1, 2, 3]], mat, smooth=10)


def channel_drain(m, p, q, w=.42, mat="gun"):
    """Drain with a cast grating: dark gutter, steel rims, cross bars."""
    p, q = V((*p, 0)), V((*q, 0))
    d = (q - p).normalized()
    L = (q - p).length
    n = Z.cross(d)
    flat_strip(m, p, q, w, .006, "dark")
    for s in (-1, 1):
        flat_strip(m, p + n * s * (w / 2 + .03), q + n * s * (w / 2 + .03), .08, .014, "steel")
    k = max(2, round(L / .85))
    for i in range(k):
        a = p + d * (L * (i + .5) / k)
        flat_strip(m, a - n * w / 2, a + n * w / 2, .34, .012, mat)


def vaults(b, x0, x1, y0, y1, pitch=2.5, crown=-.34, spring=-.80, seg=2, mat="limestone", k=1.0):
    """Jack arches: shallow vaults of pale stone between joists that run along X. Joist lines every `pitch`."""
    n = max(1, round((y1 - y0) / pitch))
    w = (y1 - y0) / n
    arc = lambda t: crown + (spring - crown) * (1 - math.sqrt(max(0.0, 1 - (.94 * t) ** 2))) / (1 - math.sqrt(1 - .94 ** 2))  # noqa: E731
    for i in range(n):
        ym = y0 + (i + .5) * w
        row = [(ym - w / 2 + w / 2 * j / seg, arc(j / seg)) for j in range(seg + 1)]
        row += [(ym + w / 2 * j / seg, arc(1 - j / seg)) for j in range(seg + 1)]
        vs, puv, fs, s = [], [], [], 0.0
        for j, (y, z) in enumerate(row):
            if j:
                s += math.hypot(y - row[j - 1][0], z - row[j - 1][1])
            vs += [(x0, y, z), (x1, y, z)]
            puv += [(x0 / k, s / k), (x1 / k, s / k)]
        for j in range(len(row) - 1):
            if j != seg:
                fs.append([2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1])
        b.add(vs, fs, mat, smooth=50, puv=puv, psize=[None] * len(fs), flat=[True] * len(fs))
    return [y0 + (i + .5) * w for i in range(n)]


def block8(b, p, mat, smooth=15):
    """Hexahedron of 8 corner points: bottom ring p0..p3, top ring p4..p7 (same order, rings counter-clockwise from above)."""
    f = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return b.add([V(q) for q in p], f, mat, smooth=smooth)


# ---------------------------------------------------------------- generic platform edges
def edge_frame(p0, p1, interior):
    """Frame for an edge running p0 -> p1 with the platform interior towards `interior`:
    local X along the edge, local +Y inwards, local y = 0 on the edge, z = 0 on the deck."""
    p0, p1 = V((p0[0], p0[1], 0)), V((p1[0], p1[1], 0))
    d = (p1 - p0).normalized()
    ang = math.atan2(d.y, d.x)
    return Matrix.Translation(p0) @ Matrix.Rotation(ang, 4, "Z"), (p1 - p0).length


def edge_trim(st, me, p0, p1, interior, L=None, kerb=True, rail_=True, w=1.25, z=0.0, rng=None, brass=True, gap=None, lamp=False, trim=True,
              block=2.5, stud_pitch=1.0, rail_step=2.5, post_w=.09):
    """Stone kerb and steel guard rail along one edge of a platform. gap = (a, b) metres along the edge without kerb."""
    m, length = edge_frame(p0, p1, interior)
    runs = [(w if trim else 0.0, length - (w if trim else 0.0))] if gap is None else [(w if trim else 0.0, gap[0]), (gap[1], length - (w if trim else 0.0))]
    if kerb:
        with st.at(m):
            for a, c in runs:
                if c - a > .3:
                    kerb_run(st, a, c, 0.0, w, .46, block, KERB, .06, rng, z)
            if trim and gap is None:
                pass
    with me.at(m):
        for a, c in runs:
            if c - a > .3:
                ra, rc = a + w * (0.0 if trim else .0), c
                n = max(2, round((rc - ra) / rail_step))
                xs = [ra + (rc - ra) * i / n for i in range(1, n)]
                if rail_:
                    rail(me, (ra, w * .5, z + .46), (rc, w * .5, z + .46), RAIL_H, rail_step, (trim, trim), True, "iron", "steel", "iron",
                         at=[x - ra for x in xs], w=post_w)
        # frieze along the full edge
        box(me, (0.0, 0.0, z - .95), (length, .26, z - .02), "iron", .012, axis=0)
        if brass:
            box(me, (0.0, -.04, z - .26), (length, .04, z - .09), "brass", .012, axis=0)
        nn = max(2, round(length / stud_pitch))
        for zz in (z - .80, z - .35):
            studs(me, [(((i + .5) * length / nn, 0.014, zz), (0, 1, 0)) for i in range(nn)], .034, "steel", 3)
    return m, length


