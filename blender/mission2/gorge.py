"""M2-ROCKS: dark, blasted cliff pieces of the Mission 2 gorge and its rough floor.

Four cliffs (gorge_cliff_a..d) face -Y in Blender (+Z in the engine) like ENV-CLIFF. Origin on the
ground at the centre, the face starts at y = 0 and the body runs back into the bank (depth 7 m).
Each piece is 1.5 m longer than its nominal width at both ends and tapers back over that overlap, so
pieces placed at their nominal widths (12, 18, 12, 18, 18, 12, 18 m ... -> any bank) close without gaps.
Height above the origin reaches 18-20 m, the foot reaches 2.5 m below it; place the origin at the
gorge floor + 18 m so the top stands about 1 m above the bank.

gorge_floor is a 124 x 68 m slab of blasted rock for the bottom of the gorge (origin at centre, y up; top
around 0, place it at the gorge floor plus 1.1 m so its low rims and surface stand just above the flat bottom).

Surfaces: env kit `rock`; the sooty colour, slag dust on ledges and rust streaks come from
game/assets/models/mission2/materials/gorge_rock.tres (works_materials.gd puts it on all env models).
Run: blender/run.sh blender/build_assets.py -- mission2/gorge [name ...]
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "env"))
from aegis.assets import Asset
from envlib import add_rock, cells, fbm, facets, n1, simplify, smoothstep

RNG = np.random.default_rng


def gorge_cliff(length, height, tris, seed, foot=2.5, depth=7.0, res=.17, benches=(.22, .46, .68, .86), ledges=(1.5, 1.1, .8, .45),
                ov=1.5, batter=.10, drill=(.28, .62), scar=3):
    """Steep quarried and blasted rock face with benches, vertical drill marks and blast scars."""
    S = length + 2 * ov

    def fn(b):
        rng = RNG(seed)
        ns = int(S / res)
        nf = int((height + foot) / res)
        s = np.linspace(0, 1, ns)
        X = -S / 2 + S * s
        # top edge: blasted rim, a few blocks missing
        topz = height + .22 * fbm(np.stack([X, np.zeros(ns), np.zeros(ns)], 1), .21, 3, .5, seed)
        xj = np.cumsum(rng.uniform(2.0, 5.0, int(S)))
        cellv = rng.uniform(0, 1, len(xj) + 2)
        topz = topz - np.where(cellv[np.searchsorted(xj, np.clip(X, -S * .42, S * .42))] > .66, height * .055, 0)
        t = np.linspace(0, 1, nf)
        Z = -foot + t[None, :] * (topz[:, None] + foot)
        XX = np.repeat(X[:, None], nf, 1)
        flat = np.stack([XX, Z, np.zeros_like(Z)], 2).reshape(-1, 3)
        # ---- benches: the face steps back at every blasted bench level
        hl = height
        wander = .55 * fbm(np.stack([X, np.zeros(ns), np.zeros(ns)], 1), .13, 3, .5, seed + 11)[:, None]
        Zb = Z + wander + .06 * height * fbm(flat * (.16, .1, .1), .9, 2, .5, seed + 12).reshape(Z.shape)
        D = np.zeros_like(Z)
        for j, (bz, lg) in enumerate(zip(benches, ledges)):
            gate = .75 + .55 * fbm(np.stack([X, np.full(ns, j * 5.3), np.zeros(ns)], 1), .09, 2, .5, seed + 30 + j)[:, None]
            step = smoothstep(bz * hl - .06, bz * hl + .06, Zb)
            D = D - lg * np.clip(gate, .35, 1.35) * step
            # rounded lip of the ledge: the top of each bed is worn and broken
            lip = np.exp(-((Zb - bz * hl) / .22) ** 2)
            D = D + .16 * lip * smoothstep(-.2, .4, fbm(flat * (.4, .3, .1), 1.1, 2, .5, seed + 40 + j).reshape(Z.shape))
        D = D - batter * np.maximum(Zb, 0)
        # ---- big fracture planes and quarry blocks
        big = (facets(flat * (1, .55, .0), .17, seed + 2, .95, .70)
               + .55 * fbm(flat * (.7, .35, .1), .16, 3, .5, seed + 5)).reshape(Z.shape)
        D = D - 1.15 * big
        # vertical column joints: alternating blocks between two heights
        for lev, (sp, off, gw, gd) in enumerate(((3.0, .55, .10, .26), (1.35, .30, .06, .12))):
            xs = np.cumsum(rng.uniform(sp * .55, sp * 1.5, int(S / sp * 1.5) + 4)) - sp
            wob = .35 * fbm(flat * (.5, .25, .0), .25, 2, .5, seed + 20 + lev).reshape(Z.shape)
            ss = XX + wob + .18 * Zb * (1 if lev else -.5)
            i = np.clip(np.searchsorted(xs, ss), 1, len(xs) - 1)
            l, r_ = xs[i - 1], xs[i]
            dj = np.maximum(np.minimum(ss - l, r_ - ss), 0)
            o = rng.uniform(-1, 1, len(xs)) * off
            part = o[i] - gd * rng.uniform(.3, 1.0, len(xs))[i] * np.exp(-(dj / gw) ** 1.2)
            if lev:
                zc = np.floor(Zb / 1.25 + np.sin(i * 4.7))
                part = (part + np.sin(zc * 8.3 + i * 2.9) * .16) * smoothstep(.0, .2, fbm(flat * (.2, .2, .0), .2, 2, .5, seed + 77).reshape(Z.shape))
            D = D + part
        # ---- horizontal bedding seams, thin and wandering
        for k in range(4):
            zk = height * (rng.uniform(.10, .92))
            seam = Zb - zk - .35 * fbm(flat * (.3, .0, .0), .5, 2, .5, seed + 50 + k).reshape(Z.shape)
            D = D - .14 * np.exp(-(seam / .045) ** 2) * smoothstep(-.1, .3, fbm(flat * (.22, .22, .1), .4, 2, .5, seed + 60 + k).reshape(Z.shape))
        # ---- vertical drill marks: rows of bore marks at the foot of two benches
        for j, bz in enumerate(drill):
            zc = bz * hl
            sp = 1.12
            ph = rng.uniform(0, sp)
            band = np.exp(-((Zb - zc) / 1.25) ** 4)
            gx = ((XX + ph + .04 * Z) / sp) % 1.0 - .5
            groove = np.exp(-(gx / .085) ** 2)
            D = D - .11 * groove * band * smoothstep(-.2, .35, fbm(flat * (.9, .9, .0), .5, 2, .5, seed + 70 + j).reshape(Z.shape))
        # ---- blast scars: shallow bowls blown out of the face
        for k in range(scar):
            cx, cz = rng.uniform(-S * .42, S * .42), rng.uniform(height * .15, height * .9)
            rx, rz = rng.uniform(.9, 1.9), rng.uniform(.7, 1.4)
            q = ((XX - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2
            D = D + rng.uniform(.35, .75) * np.exp(-q * 1.6)
        # ---- small surface roughness, then the end overlap: both ends taper back into the bank
        D = D + (facets(flat * (1, 1, .0), .75, seed + 3, .22, .09) + .05 * fbm(flat * (.9, .9, .1), 1.4, 3, .55, seed + 4)).reshape(Z.shape)
        ends = np.minimum(smoothstep(0, ov / S, s), smoothstep(0, ov / S, 1 - s))[:, None]
        D = D + (1 - ends) * 1.1
        # foot flares out a little (fallen debris at the wall foot)
        D = D - .25 * smoothstep(.25, -.35, Z)
        # close the grid: x->X, y->-D (face to -Y), z->Z
        Y = -D + depth * .45
        idx = np.arange(ns * nf).reshape(ns, nf)
        quads = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], 2).reshape(-1, 4)
        front = np.stack([XX, Y, Z], 2)
        # top runs back into the slope, rising slightly so the bank meets it
        nc = 12
        edgep = front[:, -1]
        u = (np.arange(1, nc + 1) / nc) ** 1.25
        cap = np.zeros((ns, nc, 3))
        back_y = np.full(ns, depth)
        for j in range(nc):
            cap[:, j, 0] = edgep[:, 0] * (1 - u[j] * .12)
            cap[:, j, 1] = edgep[:, 1] * (1 - u[j]) + np.maximum(back_y, edgep[:, 1]) * u[j]
            smooth_top = np.convolve(np.pad(edgep[:, 2], 28, mode="edge"), np.ones(57) / 57, "valid")
            q = np.stack([cap[:, j, 0], cap[:, j, 1], cap[:, j, 0] * 0], 1)
            cap[:, j, 2] = (edgep[:, 2] * (1 - min(1, u[j] * 3)) + smooth_top * min(1, u[j] * 3) + .55 * u[j]
                            + .42 * fbm(q, .3, 4, .5, seed + 8) * min(1, u[j] * 2.5))
        G = np.concatenate([front, cap], 1)
        nt = nf + nc
        idx = np.arange(ns * nt).reshape(ns, nt)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], 2).reshape(-1, 4)
        v, fc = simplify(G.reshape(-1, 3), q.tolist(), tris)
        add_rock(b, v, fc, "rock", smooth=32)
    return fn


def gorge_floor(tris, seed, size=(124.0, 68.0), rut=True, res=.55):
    """Rough blasted rock floor of the gorge with a shallow drainage channel and debris near both banks."""
    W, D = size

    def fn(b):
        rng = RNG(seed)
        nx, nz = int(W / res), int(D / res)
        xs = np.linspace(-W / 2, W / 2, nx)
        zs = np.linspace(-D / 2, D / 2, nz)
        X, Z = np.meshgrid(xs, zs)
        flat = np.stack([X.ravel(), Z.ravel(), np.zeros(X.size)], 1)
        h = .28 * fbm(flat, .10, 4, .55, seed) + .18 * facets(flat * (1, 1, 0), .28, seed + 1, .55, .32)
        # a shallow worn channel with a low ridge of spilled slag on one side of it
        if rut:
            c = .45 * np.sin(X.ravel() * .045 + .6)
            ch = np.exp(-((Z.ravel() - c) / 2.4) ** 2)
            h = h - .55 * ch + .22 * np.exp(-((Z.ravel() - c - 2.9) / .9) ** 2) * smoothstep(-.2, .3, fbm(flat, .3, 2, .5, seed + 3))
        # debris heaps along both banks (|z| near D/2)
        bank = smoothstep(D * .34, D * .5, np.abs(Z.ravel()))
        h = h + np.abs(.55 * fbm(flat * (.6, .6, 0), .18, 3, .5, seed + 4)) * bank
        # rim sinks below the banks so no seam shows
        rim = smoothstep(D * .47, D * .5, np.abs(Z.ravel())) + smoothstep(W * .48, W * .5, np.abs(X.ravel()))
        h = h - .35 * rim
        P = np.stack([X.ravel(), Z.ravel(), h], 1)
        idx = np.arange(nx * nz).reshape(nz, nx)
        quads = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], 2).reshape(-1, 4)
        # rotate so that the grid lies in the X/Z plane of the engine: add via mesh directly
        # Blender: floor plane X/Y, height Z; glTF y-up turns this into the engine's X/Z ground plane
        v, fc = simplify(P, quads.tolist(), tris)
        add_rock(b, v, fc, "rock", smooth=40, wear=.8)
    return fn


def _asset(fn, budget=8000, size=None, tol=.25):
    return Asset(build=fn, material="env", budget=budget, ao=2.4, size=size, tol=tol, out="env")


ASSETS = {
    # nominal widths 18 + 18 + 12 + 12 = 60 m; geometry adds 1.5 m overlap at each end
    "gorge_cliff_a": _asset(gorge_cliff(18, 18.5, 7800, 401, benches=(.20, .44, .66, .85), ledges=(1.6, 1.2, .85, .45), drill=(.25, .60)),
                            size=(21.0, None, None)),
    "gorge_cliff_b": _asset(gorge_cliff(18, 19.5, 7800, 402, benches=(.18, .40, .64, .82), ledges=(1.3, 1.5, .95, .5), drill=(.30, .66), scar=4, batter=.07),
                            size=(21.0, None, None)),
    "gorge_cliff_c": _asset(gorge_cliff(12, 17.5, 7600, 403, benches=(.24, .52, .78), ledges=(1.4, 1.0, .6), drill=(.30, .68), scar=2, batter=.12),
                            size=(15.0, None, None)),
    "gorge_cliff_d": _asset(gorge_cliff(12, 18.8, 7600, 404, benches=(.20, .46, .72, .88), ledges=(1.2, 1.3, .75, .4), drill=(.22, .58), scar=3),
                            size=(15.0, None, None)),
    "gorge_floor": _asset(gorge_floor(7200, 405), budget=8000, size=(124.0, None, None), tol=.05),
}
