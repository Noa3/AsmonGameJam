"""Figure kit for every person of AEGIS except Kite: one body, face, hair and wardrobe kit on Kite's skeleton.

How it works
- Everything is modelled in Kite's own space (1.75 m, A-pose) with her weight fields, so her hands, boots, trousers,
  buckles and pouches are used as they are. `Fit` then moves each vertex with its bones to the body of the figure
  (height, shoulders, hips, limbs, head size). A new garment therefore fits every body at once.
- The face is Kite's depth-function face (`kite_face`), loaded as a private copy per figure with other numbers: lids,
  nose, jaw, mouth, brows, age lines. Same topology for every expression, so shape keys come for free.
- Poses are solved here (two-bone legs and arms, flat feet, hands by thumb and finger direction) and written as JSON
  for `game/scenes/test/CharacterSheet.gd`.

Units: body in metres, x her left, y back, z up (f = -y = forward). Head parts in millimetres from the eye line (x, f, z).
Use: see `npc_studies.py`.
"""
from npc_base import *
from npc_face import *
from npc_wear import *
from npc_hair import *
from npc_pose import *


# ------------------------------------------------------------------ the figure
class Figure:
    """Collects pieces in Kite's space, fits them to the body and delivers a skinned GLB."""

    def __init__(s, name, build, face, chains=None):
        s.name, s.b = name, build
        s.head = Head(face)
        s.F, s.face = s.head.F, face
        s.torso = Torso(build)
        B = {n: b for n, b in RG.BONES.items() if n[0].isupper()}
        for side, m in (("Left", A(1, 1, 1)), ("Right", A(-1, 1, 1))):
            B[side + "Eye"] = (tuple(s.F.world(s.F.EYE_C)[0] * m), tuple(s.F.world(s.F.EYE_P)[0] * m), "Head", (0, 0, 1))
        s.kind, s.count = {}, 0
        for n, sg in (("l", 1), ("r", -1)):
            for w, pts in (("front", [(.105, -.115, .965), (.115, -.140, .72), (.125, -.155, .46)]), ("back", [(.095, .120, .965), (.105, .150, .72), (.115, .170, .46)])):
                s._chain(B, f"skirt_{w}_{n}", np.array(pts) * A(sg, 1, 1), "Hips", "skirt")
        for n, (pts, parent, kind) in (chains or {}).items():
            s._chain(B, n, np.array(pts, float), parent, kind)
        s.base = B
        s.rig = K.Rig(B)
        s.kit = K.Kit(s.rig)
        s.parts = {}                                # named cloths for rays: "shirt", "coat"
        s.skin, s.warm = face.skin, face.warm

    def _chain(s, B, name, P, parent, kind):
        """kind: skirt, cape or the bone whose size the chain follows."""
        for i in range(len(P) - 1):
            n = f"{name}_{i + 1}"
            d = P[i + 1] - P[i]
            B[n] = (tuple(P[i]), tuple(P[i + 1]), parent, (1, 0, 0) if abs(d[0]) < .9 * np.linalg.norm(d) else (0, 0, 1))
            s.kind[n] = kind
            parent = n

    def add(s, mesh, *ps):
        for p in ps:
            for q in (p if isinstance(p, list) else [p]):
                s.count += 1
                q["order"] = s.count
                s.kit.add("npc_" + mesh, q)

    def cull(s, reach=.030, deep=.006):
        """Removes cloth that lies under later cloth moving with the same bones: nothing pokes through, fewer triangles."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        ps = [p for m in ("npc_wear", "npc_body") for p in s.kit.meshes.get(m, [])]
        vs, fs, own = [], [], []
        for i, p in enumerate(ps):
            b = len(vs)
            vs += [tuple(x) for x in p["v"]]
            fs += [tuple(j + b for j in q) for q in p["f"]]
            own += [i] * len(p["f"])
        tree, W = BVHTree.FromPolygons(vs, fs), np.concatenate([p["w"] for p in ps])
        gone = 0
        for p in ps:
            fn, n = face_normals(p["v"], p["f"]), np.zeros_like(p["v"])
            for q, x in zip(p["f"], fn):
                for i in q:
                    n[i] += x
            n = unit(n)
            hid = np.zeros(len(n), bool)
            for i, (o, d) in enumerate(zip(p["v"], n)):
                o, d, left = Vector(o - d * deep), Vector(d), reach + deep
                for _ in range(6):
                    h = tree.ray_cast(o, d, left)
                    if h[0] is None:
                        break
                    q = ps[own[h[2]]]
                    if q["order"] > p["order"] and h[1].dot(d) > .1 and np.minimum(W[list(fs[h[2]])].mean(0), p["w"][i]).sum() > .55:
                        hid[i] = True
                        break
                    o, left = h[0] + d * 1e-4, left - h[3] - 1e-4
            for _ in range(1):                         # one row stays below every border
                for q in [q for q in p["f"] if not hid[list(q)].all()]:
                    hid[list(q)] &= False
            keep = [q for q in p["f"] if not hid[list(q)].all()]
            gone += sum(len(q) - 2 for q in p["f"]) - sum(len(q) - 2 for q in keep)
            p["f"] = keep
        return gone

    def finish(s, path, rays=20, keys=True):
        """Fits everything, bakes occlusion, writes the GLB. Returns numbers for the report.

        keys: True = the six of the model list, "speech" = also the winks and vowels that Kite has.
        """
        from aegis import ship as SH
        from aegis.assets import armature
        rig, h = s.rig, s.head
        names = rig.names
        fit = s.fit = Fit(s.b, names, {n: s.base[n][2] for n in names}, s.kind)
        rest = h.build(rig, h.rest, h.rest_r)
        for p in rest:
            s.kit.add("npc_head", p)
        raw = [p["v"].copy() for p in rest]
        morphs = {}
        if keys:
            for k in KEYS if keys != "speech" else KEYS + SPEECH:
                if k in ("blink_l", "blink_r"):
                    l, r = (expression(q, MORPH["blink"]) if k[-1] == s_ else q for s_, q in (("l", h.rest), ("r", h.rest_r)))
                else:
                    c = MORPH.get(k) or h.F.MORPHS[k]
                    l, r = expression(h.rest, c), expression(h.rest_r, c)
                ps = h.build(rig, l, r)
                offs = []
                for p, r, q in zip(rest, raw, ps):
                    assert len(r) == len(q["v"]), "expression changed the topology"
                    d = fit.points(q["v"], p["w"]) - fit.points(r, p["w"])
                    offs.append(d if np.abs(d).max() > 1e-6 else None)
                morphs[k] = offs
        used = np.zeros(len(names))
        for ps in s.kit.meshes.values():
            for p in ps:
                p["v"] = fit.points(p["v"], p["w"])
                used = np.maximum(used, p["w"].max(0))
        s.culled = s.cull()
        s.kit.bake_ao(rays=rays)
        need = {n for n in names if n[0].isupper() or n in getattr(s, "keep", ())}      # keep: bones without weights, as sockets
        for n, u in zip(names, used):
            while u > 0 and n not in need:
                need.add(n)
                n = s.base[n][2]
        s.bones = {}
        for n in names:
            if n in need:
                r = s.base[n]
                s.bones[n] = (tuple(fit.one(n, r[0])), tuple(fit.one(n, r[1]))) + tuple(r[2:])
        arm = armature("npc_rig", s.bones)
        obs = s.kit.objects(arm, {"npc_head": morphs} if keys else None)
        K.export(path, obs, arm, morph=bool(keys))
        assert K.write_face_frame(path) >= 1        # the face, and a bald skull that is shaded with it
        rep = SH.report(path, rigid=False)
        rep["culled"] = s.culled
        rep["parts"] = {m: s.kit.tris(m) for m in s.kit.meshes}
        return rep
