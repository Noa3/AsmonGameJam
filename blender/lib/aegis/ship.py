"""From authored objects to delivered files: AO, material merge, GLB export, .blend, checks."""
import json
import math
import os
import struct

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
GAME = os.path.join(ROOT, "game", "assets")


def _rays(n):
    """Cosine-weighted directions around +Z (Fibonacci spiral)."""
    out = []
    for i in range(n):
        r = math.sqrt((i + .5) / n)
        a = i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0, 1 - r * r))))
    return out


def bake_ao(ob, others=(), dist=.45, rays=40, lift=.004):
    """Ray-traced ambient occlusion into the red channel of `surf` (once per vertex and normal)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.data
    vs = [v.co.copy() for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons]
    for o in others:
        m = o.data
        k = len(vs)
        vs += [v.co.copy() for v in m.vertices]
        fs += [tuple(i + k for i in p.vertices) for p in m.polygons]
    tree = BVHTree.FromPolygons(vs, fs)
    R = _rays(rays)
    cache = {}
    ca = me.color_attributes["surf"]
    col = np.empty(len(me.loops) * 4, "f")
    ca.data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    for p in me.polygons:
        n = p.normal
        c = p.center
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
            ao = cache.get(key)
            if ao is None:
                o = vs[vi].lerp(c, .12) + n * lift
                t = n.orthogonal().normalized()
                b = n.cross(t)
                occ = 0.0
                for x, y, z in R:
                    hit = tree.ray_cast(o, t * x + b * y + n * z, dist)
                    if hit[0] is not None:
                        occ += 1 - .55 * hit[3] / dist
                ao = cache[key] = max(0.0, 1 - occ / rays)
            col[li, 0] = ao
    ca.data.foreach_set("color", col.ravel())
    return float(col[:, 0].mean())


def smooth_ao(ob):
    """One occlusion value per vertex and smooth side (rocks): fewer split vertices, no facets."""
    me = ob.data
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg).data
    n = len(me.loops)
    vi, nr, col = np.empty(n, "i"), np.empty(n * 3, "f"), np.empty(n * 4, "f")
    me.loops.foreach_get("vertex_index", vi)
    ev.corner_normals.foreach_get("vector", nr)
    ca = me.color_attributes["surf"]
    ca.data.foreach_get("color", col)
    col = col.reshape(-1, 4)
    key = np.concatenate([vi[:, None], np.round(nr.reshape(-1, 3) * 50).astype("i")], 1)
    _, g = np.unique(key, axis=0, return_inverse=True)
    g = g.ravel()
    col[:, 0] = (np.bincount(g, col[:, 0]) / np.bincount(g))[g]
    ca.data.foreach_set("color", col.ravel())


def single_material(ob, name="mech_part"):
    """The delivered mesh has one surface; the look comes from the vertex data."""
    me = ob.data
    me.materials.clear()
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    me.materials.append(m)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    for nm in ("plate", "psize", "hid", "piece"):
        if nm in me.attributes:
            me.attributes.remove(me.attributes[nm])


def export_glb(path, objects, rig=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in list(objects) + ([rig] if rig else []):
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig or objects[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_animations=False, export_morph=False, export_skins=rig is not None,
        export_influence_nb=4, export_all_influences=False, export_def_bones=False,
        export_rest_position_armature=not (rig and rig.get("stance")),   # a stance is a pose in the node transforms, the bind pose stays
        export_vertex_color="NAME",
        export_vertex_color_name="surf", export_image_format="NONE", export_tangents=False,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_extras=False, export_cameras=False, export_lights=False)
    return read_glb(path)


def read_glb(path):
    with open(path, "rb") as f:
        d = f.read()
    n = struct.unpack("<I", d[12:16])[0]
    g = json.loads(d[20:20 + n])
    g["_bin"] = d[20 + n + 8:]
    g["_bytes"] = len(d)
    return g


def accessor(g, i):
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    dt = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
    nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    o = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    st = bv.get("byteStride")
    sz = np.dtype(dt).itemsize * nc
    if st and st != sz:
        raw = np.frombuffer(g["_bin"], "u1", st * (a["count"] - 1) + sz, o)
        x = np.stack([raw[k * st:k * st + sz] for k in range(a["count"])]).copy().view(dt)
    else:
        x = np.frombuffer(g["_bin"], dt, a["count"] * nc, o)
    return x.reshape(a["count"], nc)


def world_matrices(g):
    """[(mesh index, 4x4 world matrix)] for every node with a mesh; skinned meshes stay put."""
    out = []

    def local(n):
        if "matrix" in n:
            return np.array(n["matrix"]).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = r * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m

    def walk(i, M):
        n = g["nodes"][i]
        M = M @ local(n)
        if "mesh" in n:
            out.append((n["mesh"], np.eye(4) if "skin" in n else M))
        for c in n.get("children", ()):
            walk(c, M)
    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return out


def report(path, rigid=True):
    """Facts read back from the exported file, not from the scene."""
    g = read_glb(path)
    out = dict(file=os.path.relpath(path, ROOT), bytes=g["_bytes"], tris=0, verts=0, surfaces=0,
               images=len(g.get("images", [])), bones=sorted({g["nodes"][j]["name"] for s in g.get("skins", []) for j in s["joints"]}))
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    used = set()
    place = world_matrices(g)
    for m, M in place:
        for p in g["meshes"][m]["primitives"]:
            out["surfaces"] += 1
            out["tris"] += g["accessors"][p["indices"]]["count"] // 3
            A = p["attributes"]
            x = accessor(g, A["POSITION"])
            out["verts"] += len(x)
            x = x @ M[:3, :3].T + M[:3, 3]
            lo, hi = np.minimum(lo, x.min(0)), np.maximum(hi, x.max(0))
            assert np.isfinite(x).all(), "NaN in positions"
            for need in ("NORMAL", "TEXCOORD_0", "TEXCOORD_1", "COLOR_0"):
                assert need in A, f"{path}: {need} missing"
            if "WEIGHTS_0" in A:
                w = accessor(g, A["WEIGHTS_0"]).astype(float)
                if g["accessors"][A["WEIGHTS_0"]]["componentType"] != 5126:
                    w /= np.iinfo(accessor(g, A["WEIGHTS_0"]).dtype).max
                j = accessor(g, A["JOINTS_0"])
                if rigid:
                    assert (w.max(1) > .999).all(), f"{path}: vertex with more than one bone"
                sk = g["skins"][0]["joints"]
                used |= {g["nodes"][sk[a]]["name"] for a in np.unique(j[w > 0])}
    out["size"] = [round(float(v), 3) for v in hi - lo]
    out["min"], out["max"] = [round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]
    out["used_bones"] = sorted(used)
    return out


def save_blend(name):
    """Editable source: blender/<category>/<name>.blend."""
    p = os.path.join(ROOT, "blender", name + ".blend")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True)
    return p
