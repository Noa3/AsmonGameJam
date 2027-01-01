"""npckit: standing poses solved on the fitted skeleton, things held in the hand."""
from npc_base import *


# ------------------------------------------------------------------ things in the hand
def grip(side=1, d=.060, b=-.030):
    """Centre of a closed hand and the direction of a staff in it (towards the thumb), finger and back direction."""
    m = A(side, 1, 1)
    return RG.hand(d, 0, b) * m, RG.H_T * m, RG.H_D * m, RG.H_B * m


class Prop:
    """Object built in its own space: z along the grip towards the thumb, x out of the knuckles; carried by a hand."""

    def __init__(s, fig, side=1, shift=0., turn=0., mesh="gear", bone=None, d=.060, b=-.030):
        c, t, dd, bb = grip(side, d, b)
        s.fig, s.mesh = fig, mesh
        x = unit(dd - t * (dd @ t))
        y = np.cross(t, x)
        k = np.radians(turn)
        x, y = x * np.cos(k) + y * np.sin(k), y * np.cos(k) - x * np.sin(k)
        s.M = np.eye(4)
        s.M[:3, 0], s.M[:3, 1], s.M[:3, 2], s.M[:3, 3] = x, y, t, c + t * shift
        s.w = fig.rig.one(bone or ("LeftHand" if side > 0 else "RightHand"))

    def put(s, v, f, mat, col, resp=1., ink=.9, smooth=40):
        v = place(v, s.M)
        s.fig.add(s.mesh, orient(piece(v, f, mat, col, s.w, ink=ink, resp=resp, smooth=smooth, uv=np.stack([v[:, 0] + v[:, 1], v[:, 2]], 1))))

    def turned(s, prof, mat, col, segs=14, at=(0, 0, 0), ax=(0, 0, 1), **kw):
        v, f = lathe(prof, segs, frame(A(*at), A(*ax), (1, 0, 0)))
        c = np.concatenate([np.tile(rgb(q), (1 if r < 1e-7 else segs, 1)) for q, (r, _) in zip(col, prof)]) if isinstance(col, list) else col
        s.put(v, f, mat, c, **kw)

    def rod(s, pts, r, mat, col, segs=8, n=None, **kw):
        P = np.array(pts, float)
        if n:
            P = resample(spline(P, 8), n)
        v, f = tube(P, r, segs, (1, 0, 0) if abs(unit(P[-1] - P[0])[0]) < .9 else (0, 0, 1))
        s.put(v, f, mat, col, **kw)

    def plate(s, outline, depth, mat, col, at=(0, 0, 0), ax=(0, 1, 0), up=(0, 0, 1), bevel=.002, **kw):
        m = frame(A(*at) - unit(A(*ax)) * depth / 2, A(*ax), up)
        v, f = prism(outline, depth, m, bevel)
        s.put(v, f, mat, col, **kw)


# ------------------------------------------------------------------ poses
def axis_rot(ax, deg):
    k, t = unit(np.asarray(ax, float)), np.radians(deg)
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * Kx + (1 - np.cos(t)) * Kx @ Kx


def quat(R):
    """Rotation matrix -> x, y, z, w."""
    w = np.sqrt(max(0, 1 + np.trace(R))) / 2
    x = np.sqrt(max(0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = np.sqrt(max(0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = np.sqrt(max(0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    return [float(np.copysign(x, R[2, 1] - R[1, 2])), float(np.copysign(y, R[0, 2] - R[2, 0])), float(np.copysign(z, R[1, 0] - R[0, 1])), float(w)]


def g3(p):
    """Blender -> engine axes: x her left, y up, z front."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


CURL = {"open": (4, 4, 2, 0), "relax": (14, 18, 10, 8), "grip": (52, 66, 34, 30), "fist": (72, 84, 46, 34), "point": (60, 80, 40, 30), "thumb": (72, 84, 46, -30), "flat": (-8, -10, -8, 14)}


class Pose:
    """Standing pose solved on the fitted skeleton, in engine axes. Angles: degrees about x (nod), y (turn), z (lean)."""

    def __init__(s, fig):
        s.fig = fig
        s.B = {n: (g3(b[0]), g3(b[1]), b[2]) for n, b in fig.bones.items()}
        s.q = {n: np.eye(3) for n in s.B}
        s.keys, s.marks = {}, {}                   # expression for the sheet, named places (ends of a rope)
        s.shift = np.zeros(3)

    def turn(s, **kw):
        """Bone=(x, y, z) as in KitePose: about the model axes, parents first."""
        for n, e in kw.items():
            s.q[n] = axis_rot((0, 1, 0), e[1]) @ axis_rot((1, 0, 0), e[0]) @ axis_rot((0, 0, 1), e[2])
        return s

    def glob(s, n):
        R, p, chain = np.eye(3), np.zeros(3), []
        while n:
            chain.append(n)
            n = s.B[n][2]
        last = np.zeros(3)
        for c in chain[::-1]:
            h = s.B[c][0]
            p = p + R @ (h - last) + (s.shift if c == "Hips" else 0)
            R = R @ s.q[c]
            last = h
        return R, p

    def spot(s, bone, p):
        """Place on the posed body: (x, f, z) in Kite's space, carried by a bone."""
        P = g3(s.fig.fit.one(bone, fw(*p)))
        R, o = s.glob(bone)
        return o + R @ (P - s.B[bone][0])

    def _limb(s, up, lo, end, T, hint, nrest=None):
        Rp, S = s.glob(s.B[up][2])
        S = s.glob(up)[1]
        a, b, c = s.B[up][0], s.B[lo][0], s.B[end][0]
        d1, d2 = b - a, c - b
        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
        d1, d2 = d1 / l1, d2 / l2
        v = T - S
        L = min(np.linalg.norm(v), (l1 + l2) * .9985)
        u = unit(v)
        T = S + u * L
        ca = np.clip((l1 ** 2 + L ** 2 - l2 ** 2) / (2 * l1 * L), -1, 1)
        h = np.asarray(hint, float)
        h = unit(h - u * (h @ u))
        E = S + u * l1 * ca + h * l1 * np.sqrt(1 - ca ** 2)
        u1, u2 = unit(E - S), unit(T - E)
        n0 = unit(np.cross(d1, d2)) if nrest is None else unit(nrest - d1 * (nrest @ d1))
        n1 = np.cross(u1, u2)
        n1 = unit(n1) if np.linalg.norm(n1) > 1e-4 else unit(np.cross(u1, -h))

        def to(d, u_):
            n_ = unit(n0 - d * (n0 @ d))
            m_ = unit(n1 - u_ * (n1 @ u_))
            return np.stack([u_, m_, np.cross(u_, m_)], 1) @ np.stack([d, n_, np.cross(d, n_)], 1).T
        R1, R2 = to(d1, u1), to(d2, u2)
        s.q[up] = Rp @ np.eye(3)
        s.q[up] = Rp.T @ R1
        s.q[lo] = R1.T @ R2
        return R2

    def legs(s, left, right, lift=(0, 0)):
        """Feet: (x, f, turn outwards in degrees) on the floor; lift: heel angle."""
        for side, (x, f, yaw), sg, hl in (("Left", left, 1, lift[0]), ("Right", right, -1, lift[1])):
            an = s.B[side + "Foot"][0]
            toe = s.B[side + "Toes"][0]
            Ry = axis_rot((0, 1, 0), yaw * sg)
            T = A(x, an[1], f)
            Rf = Ry @ axis_rot((1, 0, 0), hl)
            if hl:                                     # the ball of the foot stays down
                T = T + Ry @ (toe - an) - Rf @ (toe - an)
            R2 = s._limb(side + "UpperLeg", side + "LowerLeg", side + "Foot", T, Ry @ A(0, 0, 1) + A(0, .1, 0), A(1., 0, 0))
            s.q[side + "Foot"] = R2.T @ Rf
            s.q[side + "Toes"] = axis_rot((1, 0, 0), -hl)
        for w, k in (("front", .75), ("back", .45)):
            for side, c in (("Left", "l"), ("Right", "r")):
                n = f"skirt_{w}_{c}_1"
                if n in s.B:
                    s.q[n] = blend(s.q[side + "UpperLeg"], k)
        return s

    def arm(s, side, T, hint, fingers=None, thumb=None, curl="relax", palm=(.060, -.030), wrist=False):
        """Hand to a place (engine axes). fingers, thumb: wanted directions of the hand; without them it follows the forearm."""
        m = 1 if side == "Left" else -1
        M = A(m, 1, 1)
        D, Tt, Bk = (g3(q) * M for q in (RG.H_D, RG.H_T, RG.H_B))
        T = np.asarray(T, float)
        up, lo, hd = side + "UpperArm", side + "LowerArm", side + "Hand"
        Rh = None
        if fingers is not None:
            a = unit(np.asarray(fingers, float))
            t = np.asarray(thumb, float)
            t = unit(t - a * (t @ a))
            Rh = np.stack([a, t, np.cross(a, t)], 1) @ np.stack([D, Tt, np.cross(D, Tt)], 1).T
            if not wrist:
                T = T - Rh @ ((D * palm[0] + Bk * palm[1]) * s.fig.b.hand)
        R2 = s._limb(up, lo, hd, T, hint)
        if Rh is not None:
            # half of the twist goes into the forearm
            rel = R2.T @ Rh
            d0 = unit(s.B[hd][0] - s.B[lo][0])
            x = unit(np.cross(d0, A(0, 0, 1.)))
            tw = rel @ x
            tw = tw - d0 * (tw @ d0)
            ang = np.degrees(np.arctan2(np.cross(x, tw) @ d0, x @ tw))
            Q = axis_rot(d0, ang * .5)
            s.q[lo] = s.q[lo] @ Q
            s.q[hd] = (R2 @ Q).T @ Rh
        ax = np.cross(D, -Bk)
        c = CURL[curl] if isinstance(curl, str) else curl
        for k, f in enumerate(("Index", "Middle", "Ring", "Little")):
            straight = curl == "point" and k == 0
            for j, n in enumerate(("Proximal", "Intermediate", "Distal")):
                s.q[f"{side}{f}{n}"] = axis_rot(ax, 2 if straight else c[j] * (1 + .06 * k))
        s.q[side + "ThumbProximal"] = axis_rot(unit(ax * .5 + D * .6 * m * -1 + Bk * .0), c[3])
        s.q[side + "ThumbDistal"] = axis_rot(ax, c[3] * .8)
        return s

    def json(s):
        return {"turns": {n: quat(R) for n, R in s.q.items() if np.abs(R - np.eye(3)).max() > 1e-5}, "shift": [float(x) for x in s.shift],
                "keys": s.keys, "marks": {k: [float(x) for x in v] for k, v in s.marks.items()}}


def blend(R, k):
    """Share k of a rotation."""
    a = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    if a < 1e-3:
        return np.eye(3)
    ax = A(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1])
    return axis_rot(ax, a * k)


def write_pose(path, data):
    json.dump(data, open(path, "w"), indent=0)
