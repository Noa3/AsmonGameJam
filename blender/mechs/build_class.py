"""Build, check and export one mech class.

usage: blender/run.sh blender/mechs/build_class.py -- klinge [slot ...]
Writes game/assets/parts/<class>/..., blender/mechs/<class>.blend and docs/reports/<class>.json

Alternative armour set: `-- klinge:alt1 [slot ...]` takes the eight part functions from klinge_alt1.py and writes
<slot>/alt1.glb, klinge_alt1.blend and klinge_alt1.json. Skeleton, cape, weapons, loose plates and the trophy mounts stay
those of the class, so the seats of the mounts must be in the same place.
"""
import importlib
import json
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(__file__))
from aegis import review as RV
from aegis import rig as RIG
from aegis import ship as SH
from aegis.geo import Build, aim

SLOTS = ("helm", "torso", "l_shoulder", "r_shoulder", "l_arm", "r_arm", "l_leg", "r_leg")


def make(name, fn, mirror=False, sp=None, guards=(), mounts=None, wounds=True):
    """One Build -> object. Right-hand parts come from the left-hand function, mirrored."""
    b = Build(name, rivet_segs=5)      # 5-sided rivets save triangles on the player mechs
    b.mech = True
    for g in guards:
        b.guard.append(g)
    if sp is not None and mounts:      # keep tears off the free trophy mounting patch
        k = sp.height / 5
        for p, n, up in mounts.values():
            b.guard.append((aim(p, p + n, up=up), .17 * k, 10.0))
    if mirror:
        with b.mirrored():
            fn(b)
        for p in b.pieces:
            p["bone"] = p["bone"].replace(".L", ".R").replace("_L", "_R")
    else:
        fn(b)
    if wounds and not b.wounds:        # the module placed no tears with b.wound(): choose exposed plates
        b.auto_wounds(sp.height / 5 if sp else 1.0)
    for w in b.wounds:
        print("WOUND", name, [round(x, 2) for x in w["M"].translation], round(w["rx"], 3), round(w["ry"], 3), "late", w["late"])
    return b.to_object()


def part_table(mod, base_mod=None):
    """slot -> (function, mirrored). A module may define its own *_l / *_r versions."""
    def torso(b):
        mod.torso(b)
        getattr(mod, "torso_arm_rings", getattr(base_mod, "torso_arm_rings", None))(b)
    g = lambda n, d: getattr(mod, n, d)
    return {"helm": (mod.helm, False), "torso": (torso, False),
            "l_shoulder": (g("shoulder_l", g("shoulder", None)), False), "r_shoulder": (g("shoulder_r", g("shoulder", None)), True),
            "l_arm": (g("arm_l", g("arm", None)), False), "r_arm": (g("arm_r", g("arm", None)), True),
            "l_leg": (g("leg_l", g("leg", None)), False), "r_leg": (g("leg_r", g("leg", None)), True)}


def cape_weights(ob, sp):
    """Two neighbouring bones per vertex along the five-bone chain, by height."""
    zs = [p[2] for p in sp.cape]
    ob.vertex_groups.clear()
    vg = [ob.vertex_groups.new(name=f"cape_{i + 1}") for i in range(5)]
    for v in ob.data.vertices:
        z = v.co.z
        mids = [(zs[i] + zs[i + 1]) / 2 for i in range(5)]
        if z >= mids[0]:
            w = {0: 1}
        elif z <= mids[4]:
            w = {4: 1}
        else:
            i = next(k for k in range(4) if mids[k] >= z >= mids[k + 1])
            t = (mids[i] - z) / (mids[i] - mids[i + 1])
            w = {i: 1 - t, i + 1: t}
        for k, x in w.items():
            vg[k].add([v.index], x, "REPLACE")


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    (cls, _, variant), only = args[0].partition(":"), args[1:]
    variant = variant or "default"
    alt = variant != "default"
    t0 = time.time()
    base_mod, sp = importlib.import_module(cls), RIG.SPECS[cls]
    mod = importlib.import_module(f"{cls}_{variant}") if alt else base_mod
    k = sp.height / 5
    RV.reset()
    mounts = getattr(base_mod, "mounts", lambda: {})()     # bones of the shared skeleton
    guards = RIG.guard_zones(sp)
    rig = RIG.build_rig(sp, mounts=mounts)
    reports = []
    base = f"{SH.GAME}/parts/{cls}"
    for slot, (fn, mir) in part_table(mod, base_mod).items():
        if only and slot not in only:
            continue
        ob = make(f"{cls}_{slot}_{variant}", fn, mir, sp, guards, mounts)
        ob.modifiers.new("rig", "ARMATURE").object = rig
        ob.parent = rig
        SH.bake_ao(ob, dist=.45 * k, lift=.004 * k)
        SH.single_material(ob)
        SH.export_glb(f"{base}/{slot}/{variant}.glb", [ob], rig)
        reports.append(SH.report(f"{base}/{slot}/{variant}.glb"))
    if alt:
        if not only:
            SH.save_blend(f"mechs/{cls}_{variant}")
        finish(reports, f"{cls}_{variant}", only, t0)
        return
    if not only or "cape" in only:
        ob = make(f"{cls}_cape_default", mod.cape, sp=sp, wounds=False)
        cape_weights(ob, sp)
        ob.modifiers.new("rig", "ARMATURE").object = rig
        ob.parent = rig
        SH.bake_ao(ob, dist=.45 * k, lift=.006 * k)
        SH.single_material(ob)
        SH.export_glb(f"{base}/torso/default_cape.glb", [ob], rig)
        reports.append(SH.report(f"{base}/torso/default_cape.glb", rigid=False))
    # optional skinned pieces that can be left out, e.g. {"l_shoulder/default_boiler": (fn, mirrored)}
    for path, (fn, mir) in getattr(mod, "EXTRAS", {}).items():
        slot, name = path.split("/")
        if only and slot not in only and name.replace("default_", "") not in only:
            continue
        ob = make(f"{cls}_{slot}_{name}", fn, mir, sp, guards, mounts)
        ob.modifiers.new("rig", "ARMATURE").object = rig
        ob.parent = rig
        SH.bake_ao(ob, dist=.45 * k, lift=.004 * k)
        if name.endswith("_inner"):    # inside of a suit: the shell around it is not in the bake, so take the light down
            ca = ob.data.color_attributes["surf"]
            for c in ca.data:
                c.color = (c.color[0] * .72, *c.color[1:])
        SH.single_material(ob)
        SH.export_glb(f"{base}/{path}.glb", [ob], rig)
        reports.append(SH.report(f"{base}/{path}.glb"))
    for name, fn in getattr(mod, "ATTACHMENTS", {}).items():
        if only and name not in only:
            continue
        b = Build(f"{cls}_{name}")
        b.mech = True                  # scratches and gouges, no tears
        fn(b)
        ob = b.to_object()
        ob.vertex_groups.clear()
        SH.bake_ao(ob, dist=.3 * k, lift=.004 * k)
        SH.single_material(ob)
        SH.export_glb(f"{base}/weapon/{name}.glb", [ob])
        reports.append(SH.report(f"{base}/weapon/{name}.glb"))
    # loose plates: shared by all parts of the class, origin in the centre (model list 12.6)
    for i, fn in enumerate(getattr(mod, "PLATES", [])):
        if only and "plates" not in only:
            continue
        b = Build(f"{cls}_plate_{i + 1}", rivet_segs=5)
        b.mech = True
        fn(b)
        ob = b.to_object()
        ob.vertex_groups.clear()
        SH.bake_ao(ob, dist=.25 * k, lift=.003 * k)
        SH.single_material(ob)
        SH.export_glb(f"{base}/plates/plate_{i + 1}.glb", [ob])
        reports.append(SH.report(f"{base}/plates/plate_{i + 1}.glb", rigid=False))
    if not only:
        SH.export_glb(f"{base}/{cls}_skeleton.glb", [rig], rig)
        SH.save_blend(f"mechs/{cls}")
    finish(reports, cls, only, t0)


def finish(reports, name, only, t0):
    os.makedirs(f"{SH.ROOT}/docs/reports", exist_ok=True)
    if not only:
        json.dump(reports, open(f"{SH.ROOT}/docs/reports/{name}.json", "w"), indent=1)
    for r in reports:
        print("REPORT", r["file"], r["tris"], "tris", r["verts"], "verts", r["bytes"] // 1024, "KB size", r["size"], "minmax z", r["min"][1], r["max"][1], r["used_bones"])
    print("TOTAL tris", sum(r["tris"] for r in reports), "KB", sum(r["bytes"] for r in reports) // 1024, "sec", round(time.time() - t0))


main()
