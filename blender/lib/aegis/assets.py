"""Generic builder for everything that is no player mech.

A category module (blender/<category>/<module>.py) defines

    ASSETS = {
        "chest": Asset(build=fn),                                   # one static mesh
        "gate": Asset(nodes={"frame": Node(fn), "leaf_l": Node(fn2, pivot=(x, y, z))}),
        "soldier": Asset(build=fn, bones={"root": (head, tail, None), ...}),   # skinned, rigid
        "boss": Asset(parts={"torso": fn, "arm_l": fn2, "arm_l_broken": fn3}, bones={...}),
    }

`parts` gives several skinned meshes on one rig. Use it for bosses: the engine can light up each part alone
(instance shader parameter `tell_color`) and swap a part for its damaged version `<part>_broken`, which is
in the file but not counted in the budget.

`fn(b)` fills a geo.Build. Nodes are authored in world position; the exporter moves their origin to
`pivot`, so the engine can turn them (doors, propellers, wheels). Skinned assets use `b.bone(name)`.
Run: blender/run.sh blender/build_assets.py -- <category>/<module> [asset ...]
"""
import importlib.util
import json
import math
import os
import sys
from dataclasses import dataclass, field, replace

import bpy
from mathutils import Vector as V

from . import mats as M
from . import review as RV
from . import ship as SH
from .geo import Build


@dataclass
class Node:
    fn: object                    # None: empty node, an anchor point or socket at `pivot`
    pivot: tuple = (0, 0, 0)
    parent: str = None
    turn: tuple = (0, 0, 0)       # delivered rotation in degrees (Blender XYZ); rotation 0 = as authored
    material: str = None          # other material than the asset, e.g. "env" for the masonry of a hall
    near: tuple = ()              # names of other nodes that also darken this one (ambient occlusion)


@dataclass
class Asset:
    build: object = None
    nodes: dict = None
    parts: dict = None            # name -> fn, several skinned meshes on one rig
    bones: dict = None            # name -> (head, tail, parent[, roll axis])
    soft: dict = None             # bone chains with blended weights: {"cape": ["cape_1", ...]}
    material: str = "machine"     # machine | env | foliage | mech_part | toon; "env.x" still maps to env on import
    budget: int = 0               # triangles, from the model list
    size: tuple = None            # expected (x, y, z) in metres, None entries are not checked
    tol: float = .06
    ao: float = .45               # reach of ambient occlusion in metres
    out: str = None               # folder below game/assets/models, default = category
    custom: object = None         # fn(asset_name, rig) -> [objects] for meshes not made by Build
    extra: dict = field(default_factory=dict)


def armature(name, bones):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, row in bones.items():
        e = arm.edit_bones.new(n)
        e.head, e.tail = V(row[0]), V(row[1])
        e.align_roll(V(row[3]) if len(row) > 3 else V((0, -1, 0)))
        if row[2]:
            e.parent = arm.edit_bones[row[2]]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def chain_weights(ob, rig, chain):
    """Blend vertices that sit on any bone of `chain` between the two nearest bones of it."""
    idx = {g.name: g.index for g in ob.vertex_groups}
    for n in chain:
        if n not in idx:
            idx[n] = ob.vertex_groups.new(name=n).index
    mine = {idx[n] for n in chain}
    mid = [(rig.data.bones[n].head_local + rig.data.bones[n].tail_local) / 2 for n in chain]
    for v in ob.data.vertices:
        if not any(g.group in mine for g in v.groups):
            continue
        # position along the chain: project on the polyline of bone middles
        best = (1e9, 0, 0.0)
        for i in range(len(mid) - 1):
            d = mid[i + 1] - mid[i]
            t = max(0.0, min(1.0, (v.co - mid[i]).dot(d) / max(d.length_squared, 1e-9)))
            best = min(best, ((v.co - mid[i] - d * t).length, i, t))
        _, i, t = best
        for g in list(v.groups):
            if g.group in mine:
                ob.vertex_groups[g.group].remove([v.index])
        for n, w in ((chain[i], 1 - t), (chain[min(i + 1, len(chain) - 1)], t)):
            if w > .002:
                ob.vertex_groups[idx[n]].add([v.index], w, "ADD")


def finish(ob, a, others=()):
    SH.bake_ao(ob, others, dist=a.ao, lift=min(.004, a.ao * .01))
    if a.material == "env":
        SH.smooth_ao(ob)
    SH.single_material(ob, a.material)


def skin(ob, a, rig, name):
    missing = {g.name for g in ob.vertex_groups} - set(a.bones)
    assert not missing, f"{name}: pieces on unknown bones {missing}"
    for chain in (a.soft or {}).values():
        chain_weights(ob, rig, chain)
    ob.modifiers.new("rig", "ARMATURE").object = rig
    ob.parent = rig


def make(name, a, category):
    RV.reset()
    rig = armature(name + "_rig", a.bones) if a.bones else None
    obs = []
    if a.custom:
        obs = a.custom(name, rig)
    elif a.parts:
        by = {}
        for n, fn in a.parts.items():
            b = Build(n)
            fn(b)
            by[n] = b.to_object()
        for n, ob in by.items():
            base = n.removesuffix("_broken")
            # extra={"ao_apart": [{names}]}: fragments that touch but fly apart do not darken each other
            near = {m for g in a.extra.get("ao_apart", ()) if base in g for m in g}
            finish(ob, a, [o for m, o in by.items() if not m.endswith("_broken") and m != base and m not in near])
        for n, ob in by.items():
            skin(ob, a, rig, f"{name}/{n}")
        # Godot keeps node names unique: a part called like a bone would rename that bone to "head_2".
        # extra={"part_suffix": "_part"} renames such a part instead, so shared animations find their bone.
        for n, ob in by.items():
            if n in a.bones and a.extra.get("part_suffix"):
                ob.name = n + a.extra["part_suffix"]
        # extra={"no_tears": True}: the game swaps whole `_broken` parts and never sets part_wear, so the tear data
        # (CUSTOM0 of mech_part.gdshader, 16 bytes per vertex) would only make the file larger.
        if a.extra.get("no_tears"):
            for ob in by.values():
                for uv in ("UV3", "UV4"):
                    if uv in ob.data.uv_layers:
                        ob.data.uv_layers.remove(ob.data.uv_layers[uv])
        obs = list(by.values())
    elif a.nodes:
        by = {}
        for n, nd in a.nodes.items():
            if nd.fn is None:
                by[n] = bpy.data.objects.new(n, None)
                bpy.context.scene.collection.objects.link(by[n])
                continue
            b = Build(n, env=(nd.material or a.material).startswith("env"))
            nd.fn(b)
            ob = b.to_object()
            ob.vertex_groups.clear()
            by[n] = ob
        for n, nd in a.nodes.items():
            if nd.fn:
                finish(by[n], replace(a, material=nd.material or a.material), [by[o] for o in nd.near])
        for n, nd in a.nodes.items():
            p = V(nd.pivot)
            if nd.fn:
                by[n].data.transform(__import__("mathutils").Matrix.Translation(-p))
            q = V(a.nodes[nd.parent].pivot) if nd.parent else V()
            if nd.parent:
                by[n].parent = by[nd.parent]
            by[n].location = p - q
            by[n].rotation_euler = [math.radians(x) for x in nd.turn]
        obs = list(by.values())
    else:
        b = Build(name, env=a.material.startswith("env"))
        a.build(b)
        ob = b.to_object()
        finish(ob, a)
        if rig:
            skin(ob, a, rig, name)
        else:
            ob.vertex_groups.clear()
        obs = [ob]
    count = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs if o.data}
    path = f"{SH.GAME}/models/{a.out or category}/{name}.glb"
    SH.export_glb(path, obs, rig)
    rep = SH.report(path, rigid=not a.soft)
    rep["budget"] = a.budget
    if len(obs) > 1:
        rep["parts"] = count
    shown = rep["tris"] - sum(k for n, k in count.items() if n.endswith("_broken"))
    flags = []
    if a.budget and shown > a.budget * 1.05:
        flags.append(f"{shown} tris over the budget of {a.budget}")
    if a.size:
        # report size is glTF x, y up, z; the list gives Blender x, y, z
        have = (rep["size"][0], rep["size"][2], rep["size"][1])
        for want, h, ax in zip(a.size, have, "xyz"):
            if want and abs(h - want) > want * a.tol:
                flags.append(f"size {ax} {h:.2f} m, wanted {want} m")
    rep["flags"] = flags
    SH.save_blend(f"{category}/{name}")
    return rep


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    target, only = args[0], args[1:]
    category = target.split("/")[0]
    folder = os.path.join(SH.ROOT, "blender", category)
    sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location("mod", os.path.join(SH.ROOT, "blender", target + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    f = f"{SH.ROOT}/docs/reports/{target.replace('/', '_')}.json"
    os.makedirs(os.path.dirname(f), exist_ok=True)
    old = {r["file"]: r for r in json.load(open(f))} if os.path.exists(f) else {}
    for n, a in mod.ASSETS.items():
        if only and n not in only:
            continue
        r = make(n, a, category)
        old[r["file"]] = r
        print("ASSET", n, r["tris"], "tris", r["verts"], "verts", r["bytes"] // 1024, "KB size(x, up, depth)", r["size"],
              "up", r["min"][1], r["max"][1], "FLAGS " + "; ".join(r["flags"]) if r["flags"] else "ok")
    json.dump(list(old.values()), open(f, "w"), indent=1)
