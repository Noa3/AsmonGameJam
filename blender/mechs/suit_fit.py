"""Fit of a pilot in a worn suit: what the shell has to clear and how much air is left.

blender/run.sh blender/mechs/suit_fit.py -- klinge need            sections of Kite plus 4 cm, in the axes of the mech
blender/run.sh blender/mechs/suit_fit.py -- klinge space           free space per region against the exported parts (BVH)
blender/run.sh blender/mechs/suit_fit.py -- klinge inner           the same against the lining (mesh suit_inner)
blender/run.sh blender/mechs/suit_fit.py -- klinge doors board     crossings of the moving leaves, strokes of the rams; Kite on the steps
blender/run.sh blender/mechs/suit_fit.py -- bastion lean [dir]     crossings of legs, hips, trunk and arms in the game poses, lean in the spine and in the hips
blender/run.sh blender/mechs/suit_fit.py -- klinge cut out_dir     cut-away side view with Kite
blender/run.sh blender/mechs/suit_fit.py -- klinge gd suit ...     poses of realpilot.py as GDScript for KlingeSuit.gd
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "concepts"), HERE]

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

import realpilot as RP
from aegis import review as RV
from aegis import ship as SH

AIR = .04                                       # free space wanted everywhere, metres
SUITS = {"klinge": dict(pose="suit", at=(0, .022, 2.676))}      # pose of realpilot.py, her origin in the mech
INSIDE = ("helm", "torso", "l_shoulder", "r_shoulder", "l_arm", "r_arm", "l_leg", "r_leg")


def pilot(cls):
    s = SUITS[cls]
    return RP.kite(s["pose"], Matrix.Translation(s["at"]))


def need(cls):
    obs, mk = pilot(cls)
    P = RP.points(obs)
    print("SOLE", round(P[:, 2].min(), 3), "TOP", round(P[:, 2].max(), 3), "eye", [round(c, 3) for c in mk["eye"]])
    for n in ("LeftGrip", "LeftGripAxis", "LeftHand", "LeftLowerArm", "LeftUpperArm", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "LeftToes", "LeftSole", "UpperChest", "Neck", "Head"):
        print("MARK", n, [round(c, 3) for c in mk[n]])
    for z in np.arange(P[:, 2].min(), P[:, 2].max(), .05):
        q = P[(P[:, 2] >= z - .02) & (P[:, 2] < z + .07)]
        if len(q):
            print("NEED z %.2f half width %.3f front %.3f back %.3f" % (z + .025, np.abs(q[:, 0]).max() + AIR, -q[:, 1].min() + AIR, q[:, 1].max() + AIR))


def shell(cls, slots=INSIDE, variant="default", extra=()):
    """Exported parts in the closed rest pose as (vertices, faces, slot per face), Blender axes."""
    vs, fs, tag = [], [], []
    for s in slots:
        for f in [f"{s}/{variant}.glb"] + [e for e in extra if e.startswith(s)]:
            g = SH.read_glb(f"{SH.GAME}/parts/{cls}/{f}")
            for m in g["meshes"]:
                for p in m["primitives"]:
                    x, i = SH.accessor(g, p["attributes"]["POSITION"]), SH.accessor(g, p["indices"]).astype(int).reshape(-1, 3)
                    o = len(vs)
                    vs += [(a[0], -a[2], a[1]) for a in x.tolist()]
                    fs += (i + o).tolist()
                    tag += [s if f.endswith(variant + ".glb") else f] * len(i)
    return vs, fs, tag


def regions(mk):
    near = lambda v, a, r: min((v - mk["Left" + a]).length, (v - mk["Right" + a]).length) < r

    def key(name, v):
        if "hair" in name:
            return "hair"
        if "head" in name or v.z > mk["Head"].z + .02:
            return "head"
        return "hands" if near(v, "Grip", .10) else "feet" if v.z < mk["LeftFoot"].z + .02 else "elbows" if near(v, "LowerArm", .13) else \
            "knees" if near(v, "LowerLeg", .14) else "shoulders" if near(v, "UpperArm", .13) else "trunk"
    return key


def space(cls, variant="default", quiet=False):
    obs, mk = pilot(cls)
    vs, fs, tag = shell(cls, variant=variant)
    tree = BVHTree.FromPolygons(vs, fs)
    key, best, count = regions(mk), {}, {}
    hits = {}
    for o in obs:
        body = BVHTree.FromPolygons([tuple(v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
        for i, j in tree.overlap(body):
            c = sum((V(vs[k]) for k in fs[i]), V()) / 3
            q = (key(o.name, c), tag[i])
            hits.setdefault(q, []).append(c)
        for v in o.data.vertices:
            k = key(o.name, v.co)
            h = tree.find_nearest(v.co, .5)
            if h[0] is not None and h[3] < best.get(k, (9,))[0]:
                best[k] = (h[3], tuple(round(c, 3) for c in v.co), tuple(round(c, 3) for c in h[0]), tag[h[2]])
    print(f"SPACE {cls} {variant}: crossings {sum(map(len, hits.values()))}")
    for k in ("head", "hair", "shoulders", "trunk", "elbows", "hands", "knees", "feet"):
        if k in best:
            d, p, q, t = best[k]
            print(f"SPACE   {k:9s} {d * 100:5.1f} cm  at {p} to {t} {q}")
    for k, c in sorted(hits.items(), key=lambda r: -len(r[1]))[:10]:
        m = sum(c, V()) / len(c)
        print("SPACE   CROSSES", k, len(c), "around", [round(x, 2) for x in m])


def inner_space(cls):
    """Distance to the lining and the fittings that do not hold her (pieces without `touch` of suit_inner)."""
    import importlib
    from aegis.geo import Build
    mod = importlib.import_module(cls)
    b = Build("inner", rivet_segs=5)
    mod.suit_inner(b)
    obs, mk = pilot(cls)
    key, best, cross = regions(mk), {}, 0
    for p in b.pieces:
        if p.get("touch"):
            continue
        tree = BVHTree.FromPolygons([tuple(v) for v in p["v"]], p["f"])
        for o in obs:
            for v in list(o.data.vertices)[::2]:
                h = tree.find_nearest(v.co, .12)
                k = key(o.name, v.co)
                if h[0] is not None and h[3] < best.get(k, (9,))[0]:
                    best[k] = (h[3], tuple(round(c, 3) for c in v.co), p["bone"], b.mats[p["mats"][0]])
    print("INNER", sum(sum(len(f) - 2 for f in p["f"]) for p in b.pieces), "triangles;", "; ".join(f"{k} {d[0] * 100:.1f} cm {d[1:]}" for k, d in best.items()))


# ------------------------------------------------------------------ lean in the hips: crossings of plates in the game poses
def turn(e):
    """Degrees about the model axes (engine order YXZ) -> 4x4."""
    x, y, z = np.radians(e)
    Rx = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    Ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    M = np.eye(4)
    M[:3, :3] = Ry @ Rx @ Rz
    return M


def game_poses():
    """The extremes of MechModel.animate()."""
    st = {"upper_arm.L": (0, 0, -26), "upper_arm.R": (0, 0, 26), "forearm.L": (-14, 0, 0), "forearm.R": (-14, 0, 0)}
    P = {"stand": st}
    for n, s in (("run", 1), ("run2", -1)):
        P[n] = {"thigh.L": (-38 * s, 0, 0), "thigh.R": (38 * s, 0, 0), "shin.L": (8, 0, 0), "shin.R": (8, 0, 0), "upper_arm.L": (30.4 * s, 0, -20), "upper_arm.R": (-30.4 * s, 0, 20),
                "forearm.L": (-44, 0, 0), "forearm.R": (-44, 0, 0), "spine_upper": (15, 9.5 * s, 0)}
    P["land"] = {"thigh.L": (-35, 0, 0), "thigh.R": (-35, 0, 0), "shin.L": (60, 0, 0), "shin.R": (60, 0, 0), "spine_upper": (18, 0, 0), "upper_arm.L": (-20, 0, -4), "upper_arm.R": (-20, 0, 4)}
    P["launch"] = {"thigh.L": (-8, 0, 0), "thigh.R": (-8, 0, 0), "shin.L": (20, 0, 0), "shin.R": (20, 0, 0), "spine_upper": (12, 0, 0), "upper_arm.L": (30, 0, -14), "upper_arm.R": (30, 0, 14)}
    P["glide"] = {"spine_upper": (40, 0, 0), "thigh.L": (12, 0, 0), "thigh.R": (14, 0, 0), "shin.L": (18, 0, 0), "shin.R": (22, 0, 0), "upper_arm.L": (-12, 0, 18), "upper_arm.R": (-12, 0, -18), "forearm.L": (-8, 0, 0), "forearm.R": (-8, 0, 0)}
    P["boost"] = {"spine_lower": (14, 0, 0), "spine_upper": (48, 0, 0), "head": (-42, 0, 0), "thigh.L": (22, 0, 0), "thigh.R": (22, 0, 0), "shin.L": (10, 0, 0), "shin.R": (10, 0, 0), "upper_arm.L": (52, 0, -10), "upper_arm.R": (52, 0, 10), "forearm.L": (-6, 0, 0), "forearm.R": (-6, 0, 0)}
    P["hover"] = {"thigh.L": (-10, 0, 0), "thigh.R": (6, 0, 0), "shin.L": (16, 0, 0), "shin.R": (22, 0, 0), "upper_arm.L": (0, 0, -6), "upper_arm.R": (0, 0, 6)}
    P["heavy"] = dict(st, **{"upper_arm.R": (-125, -10, 22), "forearm.R": (-30, 0, 0), "spine_upper": (3, -24, 0)})
    P["heavy2"] = dict(st, **{"upper_arm.R": (45, -10, 22), "forearm.R": (-10, 0, 0), "spine_upper": (13, 30, 0)})
    return P


def trunk_turns(t):
    """MechModel.trunk_turns: lean into the pelvis, twist into the slewing ring."""
    lo, up = t.get("spine_lower", (0, 0, 0)), t.get("spine_upper", (0, 0, 0))
    lean = lo[0] + up[0]
    o = {k: v for k, v in t.items() if k != "spine_upper"}
    o["spine_lower"], o["pelvis"] = (0, lo[1] + up[1], 0), (lean, 0, 0)
    legs = [t.get("thigh." + s, (0, 0, 0)) for s in "LR"]
    for s, a in zip("LR", legs):
        o["thigh." + s] = (a[0] - lean, a[1], a[2])
    fore, back = min(0, legs[0][0], legs[1][0]), max(0, legs[0][0], legs[1][0])
    o["skirt_front"] = (fore * .9 + (min(back * .5, 8) if fore == 0 else 0) - lean, 0, 0)
    o["skirt_back"] = (back * .9 - lean, 0, 0)
    return o


class Posed:
    """Parts of a mech read from the exported files, one bone per vertex; engine axes."""

    def __init__(s, root, variant="default"):
        s.vs, s.bone, s.fs, s.head, s.parent = [], [], [], {}, {}
        for slot in INSIDE:
            g = SH.read_glb(f"{root}/{slot}/{variant}.glb")
            sk = g["skins"][0]
            names = [g["nodes"][j]["name"] for j in sk["joints"]]
            ibm = SH.accessor(g, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
            for n, m in zip(names, ibm):
                s.head[n] = np.linalg.inv(m)[:3, 3]
            for n in g["nodes"]:
                for c in n.get("children", ()):
                    s.parent[g["nodes"][c]["name"]] = n["name"]
            for p in g["meshes"][0]["primitives"]:
                x, i = SH.accessor(g, p["attributes"]["POSITION"]), SH.accessor(g, p["indices"]).astype(int).reshape(-1, 3)
                j = SH.accessor(g, p["attributes"]["JOINTS_0"])[:, 0]
                o = len(s.bone)
                s.vs.append(x)
                s.bone += [names[k] for k in j]
                s.fs.append(i + o)
        s.vs, s.fs, s.bone = np.concatenate(s.vs), np.concatenate(s.fs), np.array(s.bone)

    def tree(s, turns, want):
        D = {}

        def mat(n):
            if n not in D:
                par = mat(s.parent[n]) if s.parent.get(n) in s.head else np.eye(4)
                A, B = np.eye(4), np.eye(4)
                A[:3, 3], B[:3, 3] = s.head[n], -s.head[n]
                D[n] = par @ A @ turn(turns[n]) @ B if n in turns else par
            return D[n]
        keep = np.isin(s.bone[s.fs[:, 0]], [b for b in set(s.bone) if want(b)])
        v = s.vs.copy()
        for b in set(s.bone):
            k = s.bone == b
            M = mat(b)
            v[k] = s.vs[k] @ M[:3, :3].T + M[:3, 3]
        return BVHTree.FromPolygons(v.tolist(), s.fs[keep].tolist())


OPEN = {"visor": (-76, 0, .35, 0), "chest_door_L": (98, .15, .65, 1), "chest_door_R": (-98, .30, .80, 1), "belly_door": (-112, .45, .90, 1), "harness": (-72, .65, 1, 0)}


def doors(cls):
    """Crossings of every moving leaf with everything that does not hang on it while the suit opens (KlingeSuit.OPEN), and of the two rams over their strokes."""
    m = Posed(f"{SH.GAME}/parts/{cls}")
    mine = {"visor": ("visor",), "chest_door_L": ("chest_door_L", "hatch"), "chest_door_R": ("chest_door_R",), "belly_door": ("belly_door",)}
    for k in (0, .2, .35, .5, .65, .8, 1):
        st = dict(game_poses()["stand"])
        for b, (a, k0, k1, y) in OPEN.items():
            s = min(1, max(0, (k - k0) / (k1 - k0)))
            s = s * s * (3 - 2 * s)
            st[b] = (0, a * s, 0) if y else (a * s, 0, 0)
        print("DOORS k %.2f" % k, ", ".join("%s %d" % (d, len(m.tree(st, lambda q: q in own).overlap(m.tree(st, lambda q: q not in own)))) for d, own in mine.items()))
    for j, (up, a1) in {"elbow": ("forearm.L", -95), "knee": ("shin.L", 75)}.items():
        p, q, c = (m.head[n] for n in (f"ram_{j}.L", f"rod_{j}.L", up))
        L = []
        for a in range(0, abs(a1) + 1, 5):
            r = (turn((math_sign(a1) * a, 0, 0))[:3, :3] @ (q - c)) + c
            L.append(np.linalg.norm(r - p))
        print(f"RAM {j} 0..{a1} degrees: {min(L):.3f} to {max(L):.3f} m, ratio {max(L) / min(L):.2f}")
    for s, e in (("head up 42", {"head": (-42, 0, 0)}), ("head 30 left", {"head": (0, 30, 0)})):
        print("HEAD", s, len(m.tree(e, lambda q: q in ("head", "visor")).overlap(m.tree(e, lambda q: q.startswith(("spine", "chest", "shoulder", "hatch"))))))


def board(cls):
    """Kite on the steps and on the sill of the open suit (places from KlingeSuit.gd): crossings and the way from her soles to the nearest metal."""
    import re
    t = open(os.path.join(HERE, "..", "..", "game", "src", "player", "KlingeSuit.gd"), encoding="utf-8").read()
    m = Posed(f"{SH.GAME}/parts/{cls}")
    st = dict(game_poses()["stand"])
    for b, (a, _, _, y) in OPEN.items():
        st[b] = (0, a, 0) if y else (a, 0, 0)
    tree = m.tree(st, lambda q: True)
    for n, c in (("suit_climb", "CLIMB"), ("suit_step", "STEP")):
        x, z, f = (float(v) for v in re.search(rf"const {c} := Vector3\((.*?)\)", t).group(1).split(","))
        obs, mk = RP.kite(n, Matrix.Translation((x, -f, z)) @ Matrix.Rotation(np.pi, 4, "Z"))
        e = lambda p: (p[0], p[2], -p[1])
        hits = {}
        for o in obs:
            tr = BVHTree.FromPolygons([e(v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
            n_ = len(tree.overlap(tr))
            if n_:
                hits[o.name] = n_
        feet = {s: round(tree.ray_cast(V(e(mk[s + "Sole"])) + V((0, .05, -.01)), V((0, -1, 0)), .4)[3] or 9, 3) for s in ("Left", "Right")}
        grip = {s: round(tree.find_nearest(V(e(mk[s + "Grip"])))[3], 3) for s in ("Left", "Right")}
        print("BOARD", n, "crossings", hits, "| ball of the foot over metal (0.05 = standing)", feet, "| grip to metal", grip, "| soles", [[round(q, 3) for q in e(mk[s + "Sole"])] for s in ("Left", "Right")])


def probe(cls):
    """Would a standing pilot fit another mech? Her sections plus 4 cm air and 4.5 cm wall against today's torso and helm, for every floor height."""
    sp = __import__("aegis.rig", fromlist=["SPECS"]).SPECS[cls]
    vs, fs, _ = shell(cls, ("torso", "helm"))
    tree = BVHTree.FromPolygons(vs, fs)
    top = sp.crown_z

    def outer(z, d):
        h = tree.ray_cast(V((0, 0, z)) + V(d) * 3, -V(d), 3.0)
        return max(0.0, V(h[0]).dot(V(d))) if h[0] is not None else 0.0
    obs, mk = RP.kite("suit")
    P = RP.points(obs)
    rows = [(z - P[:, 2].min(), np.abs(q[:, 0]).max(), -q[:, 1].min(), q[:, 1].max()) for z in np.arange(P[:, 2].min(), P[:, 2].max(), .05) for q in [P[(P[:, 2] >= z - .02) & (P[:, 2] < z + .07)]] if len(q)]
    eye = mk["eye"].z - P[:, 2].min()
    best = []
    for f in np.arange(sp.hip[2], top - 1.2, .02):
        for y in np.arange(-.10, .26, .03):
            lack = []
            for dz, w, a, b_ in rows:
                z = f + dz + .025
                lack.append((max(w + .085 - min(outer(z, (1, 0, 0)), outer(z, (-1, 0, 0))), a - y + .085 - outer(z, (0, -1, 0)), b_ + y + .085 - outer(z, (0, 1, 0))), round(z, 2)))
            best.append((max(l[0] for l in lack), sum(max(0, l[0]) for l in lack) / len(lack), f, y, sorted(lack)[::-1][:4]))
    for name, k in (("smallest largest gap", lambda r: r[0]), ("smallest mean gap", lambda r: r[1])):
        r = min(best, key=k)
        print(f"PROBE {cls} {name}: soles {r[2]:.2f} m, eyes {r[2] + eye:.2f} m, shifted back {r[3]:.2f}; missing at worst {r[0] * 100:.0f} cm per side, mean {r[1] * 100:.1f} cm; worst heights", [(z, round(d * 100)) for d, z in r[4]])
    for z in np.arange(sp.hip[2], top, .2):
        print(f"PROBE {cls} z {z:.2f} half width {outer(z, (1, 0, 0)):.2f} front {outer(z, (0, -1, 0)):.2f} back {outer(z, (0, 1, 0)):.2f}")
    print(f"PROBE {cls} hip bearings: free width between them {2 * (sp.hip[0] - sp.rings['hip'][0] * 1.14):.2f} m, hip z {sp.hip[2]}, neck z {sp.neck_z}, head z {sp.head_z}")


def math_sign(a):
    return -1 if a < 0 else 1


def lean(cls, root=None, variant="default", how=("spine", "hips")):
    m = Posed(root or f"{SH.GAME}/parts/{cls}", variant)
    legs = lambda b: b.startswith(("thigh", "shin", "ram_knee", "rod_knee"))
    hip = lambda b: b in ("pelvis", "skirt_front", "skirt_back")
    trunk = lambda b: b.startswith(("spine", "hatch", "chest", "belly"))
    arms = lambda b: b.startswith(("upper_arm", "forearm", "hand", "ram_elbow", "rod_elbow"))
    for h in how:
        row = []
        for n, t in game_poses().items():
            t = trunk_turns(t) if h == "hips" else t
            a, b, c, d = (m.tree(t, w) for w in (legs, hip, trunk, arms))
            e = m.tree(t, lambda q: trunk(q) or hip(q) or q.startswith("shoulder") or q == "head")
            row.append(f"{n} {len(a.overlap(b))}/{len(c.overlap(b))}/{len(a.overlap(c))}/{len(d.overlap(e))}")
        print("LEAN", cls, variant, h, "legs:hips / trunk:hips / legs:trunk / arms:rest  ", ", ".join(row))


def cut(cls, out):
    """Side view of the closed suit, cut 45 mm beside the middle, with the pilot in it."""
    import importlib
    import realkit as RK
    import realsheets as RS
    from aegis.geo import Build
    mod = importlib.import_module(cls)
    red = RS.cut_paint()
    RV.use_gpu()
    RV.studio(5.0, 1.25)
    parts = {"helm": mod.helm, "torso": mod.torso, "inner": mod.suit_inner, "r_leg": mod.leg}
    for n, fn in parts.items():
        b = Build("cut_" + n, rivet_segs=5)
        b.mech = True
        if n.startswith("r_"):
            with b.mirrored():
                fn(b)
        else:
            fn(b)
        ob = b.to_object()
        if not n.startswith("r_"):
            RK.section(ob, (.045, 0, 0), (1, 0, 0), red)
    pilot(cls)
    for p, e in (((1.6, -.9, 3.9), 46), ((.9, -.1, 3.3), 16), ((.7, -.3, 4.4), 6)):
        RS.glow_at(p, e, r=.25)
    RV.shoot(f"{out}/cut_{cls}.png", (0, 0, 3.62), yaw=90, pitch=2, height=2.75, res=(1100, 1300), samples=48, lens=110)


def euler(M):
    """Rotation matrix (engine axes) -> degrees x, y, z in Godot's order YXZ."""
    x = np.arcsin(np.clip(-M[1, 2], -1, 1))
    return tuple(round(float(np.degrees(a)), 1) for a in (x, np.arctan2(M[0, 2], M[2, 2]), np.arctan2(M[1, 0], M[1, 1])))


def gd(*names):
    """Poses as GDScript dictionaries for KitePose.apply."""
    for n in names:
        p = RP.pose(n)
        rows = [f'"{b}": Vector3{euler(np.array(q))}' for b, q in p.q.items() if np.abs(np.array(q) - np.eye(3)).max() > 1e-4]
        print("GD", n, [round(float(c), 3) for c in p.shift], "{" + ", ".join(rows) + "}")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    RV.reset()
    if "need" in a:
        need(a[0])
    if "space" in a:
        space(a[0])
    if "inner" in a:
        inner_space(a[0])
    if "board" in a:
        board(a[0])
    if "probe" in a:
        probe(a[0])
    if "doors" in a:
        doors(a[0])
    if "lean" in a:
        root = next((x for x in a if x.startswith("/")), None)
        lean(a[0], root, next((x for x in a if x.startswith(("alt", "default"))), "default"))
    if "cut" in a:
        cut(a[0], a[a.index("cut") + 1])
    if "gd" in a:
        gd(*a[a.index("gd") + 1:])
