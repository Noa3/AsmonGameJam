"""KITE, pilot of the three mechs (CHR-KITE, 1.75 m) and her headset (CHR-KITE-HEADSET).

Run: blender/run.sh blender/characters/kite.py [-- fast | draft | out=<abs dir>]   (fast: no expressions, coarse occlusion; draft: over budget allowed; out: trial build)
Writes game/assets/models/characters/kite.glb (headset as its own mesh) and kite_headset.glb.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import charkit as K
import kite_face as FACE
from aegis import review as RV
from aegis import ship as SH
from aegis.assets import armature
from kite_rig import BONES

OUT = f"{SH.GAME}/models/characters"


def parts(kit):
    """Every module fills the kit: mesh name -> pieces."""
    import importlib
    for name in ("kite_hair", "kite_body", "kite_jacket", "kite_gear", "kite_headset"):
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")
        if os.path.exists(f):
            importlib.import_module(name).build(kit)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    trial = "out" in opt                            # out=<abs dir>: nothing in the game folder, the docs or the .blend is touched
    dest = opt.get("out", OUT)
    t0 = time.time()
    RV.reset()
    rig = K.Rig(BONES)
    kit = K.Kit(rig)
    face = FACE.build(rig)
    for p in face:
        kit.add("kite_head", p)
    keys = {} if "fast" in args else FACE.morphs(rig, face)
    parts(kit)
    kit.bake_ao(rays=20 if "fast" in args else 56, skip=("kite_headset",))
    if "count" in args:
        for m, ps in kit.meshes.items():
            print("COUNT", m, [(i, sum(len(q) - 2 for q in p["f"])) for i, p in enumerate(ps) if sum(len(q) - 2 for q in p["f"]) > 150])
    print("built", round(time.time() - t0, 1), "s")
    arm = armature("kite_rig", BONES)
    obs = kit.objects(arm, {"kite_head": keys} if keys else None)
    for o in obs:                                   # every vertex held, by four bones at most
        for v in o.data.vertices:
            assert 1 <= len(v.groups) <= 4 and abs(sum(g.weight for g in v.groups) - 1) < 1e-3, (o.name, v.index)
    path = f"{dest}/kite.glb"
    K.export(path, obs, arm, morph=bool(keys))
    assert K.write_face_frame(path) == 1
    rep = SH.report(path, rigid=False)
    rep["budget"] = 40000
    rep["parts"] = {m: kit.tris(m) for m in kit.meshes}
    rep["tris_without_headset"] = rep["tris"] - rep["parts"].get("kite_headset", 0)
    assert rep["tris_without_headset"] <= rep["budget"] or "draft" in args, rep["tris_without_headset"]
    crown = FACE.world((0, -8, 146))[0][2]
    assert abs(crown - 1.75) < .01, f"height {crown}"
    out = [rep]
    if "kite_headset" in kit.meshes and "fast" not in args:
        only = [o for o in obs if o.name == "kite_headset"]
        keep = {"Root", "Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "visor"}
        small = armature("headset_rig", {n: b for n, b in BONES.items() if n in keep})
        for o in only:
            o.parent = small
            o.modifiers["rig"].object = small
        K.export(f"{dest}/kite_headset.glb", only, small)
        r = SH.report(f"{dest}/kite_headset.glb", rigid=False)
        r["budget"] = 3000
        assert r["tris"] <= 3000, r["tris"]
        out.append(r)
        for o in only:
            o.parent = arm
            o.modifiers["rig"].object = arm
        import bpy
        bpy.data.objects.remove(small)
    if not trial:
        SH.save_blend("characters/kite")
    print("HALF", rep["size"][0] / 2)
    if "fast" not in args and not trial:
        json.dump(out, open(f"{SH.ROOT}/docs/reports/characters_kite.json", "w"), indent=1)
    for r in out:
        print("ASSET", r["file"], r["tris"], "tris", r["verts"], "verts", r["bytes"] // 1024, "KB", r["surfaces"], "surfaces", len(r["bones"]), "bones",
              "up", r["min"][1], r["max"][1], "size", r["size"])
    print("PARTS", rep["parts"], "without headset", rep["tris_without_headset"], "unused bones", len(set(BONES) - set(rep["used_bones"])), round(time.time() - t0, 1), "s")


main()
