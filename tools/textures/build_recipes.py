#!/usr/bin/env python3
"""Writes the procedural surface recipes (.ptex, Material Maker graphs) of AEGIS.

usage: python3 tools/textures/build_recipes.py [name ...]

The game ships only these graphs; the `noa_textures` add-on renders them on the player's GPU at the
first start and caches the result in user://. They open in Material Maker and in GodotN's
"Textures" editor.

Two families:
  detail_*  data for the shared mech shader, not colours: R tone, G grime, B chips (height field
            that the shader thresholds), ORM.g roughness variation, normal. The colours come from
            blender/lib/aegis/palette.py, so four detail layers serve every metal and paint.
  env_*     complete PBR surfaces for rocks, ruins, wood and ground.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "textures", "recipes")
NORMAL, MULT, SCREEN, OVERLAY, SOFT, LIGHTEN, DARKEN, ADD = 0, 2, 3, 4, 6, 9, 10, 12
VALUE, PERLIN = 0, 1


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def gradient(points, interp=1):
    pts = []
    for pos, c in points:
        r, g, b = (c, c, c) if isinstance(c, (int, float)) else (rgb(c) if isinstance(c, str) else c)
        pts.append(dict(pos=pos, r=r, g=g, b=b, a=1))
    return dict(type="Gradient", interpolation=interp, points=pts)


class Graph:
    def __init__(self):
        self.nodes, self.links = [], []

    def add(self, name, kind, **params):
        assert name not in [n["name"] for n in self.nodes], name
        self.nodes.append(dict(name=name, type=kind, parameters=params, node_position=dict(x=0, y=0)))
        return name

    def link(self, src, dst, port=0, out=0):
        self.links.append({"from": src, "from_port": out, "to": dst, "to_port": port})

    def fbm(self, name, sx, sy=None, it=5, p=.55, kind=PERLIN, folds=0):
        return self.add(name, "fbm", noise=kind, scale_x=sx, scale_y=sy or sx, folds=folds,
                        iterations=it, persistence=p)

    def ramp(self, name, src, points, interp=1, out=0):
        self.add(name, "colorize", gradient=gradient(points, interp))
        self.link(src, name, 0, out)
        return name

    def const(self, name, v):
        return self.add(name, "uniform_greyscale", color=v)

    def mix(self, name, back, front, amount=1.0, mode=NORMAL, mask=None):
        self.add(name, "blend", amount=amount, blend_type=mode)
        self.link(front, name, 0)
        self.link(back, name, 1)
        if mask:
            self.link(mask, name, 2)
        return name

    def warp(self, name, src, by, amount):
        self.add(name, "warp", amount=amount, eps=.05, mode=0)
        self.link(src, name, 0)
        self.link(by, name, 1)
        return name

    def cells(self, name, sx, sy=None, rnd=1.0):
        """Ports: 0 distance, 1 borders, 2 colour per cell, 3 fill."""
        return self.add(name, "voronoi", scale_x=sx, scale_y=sy or sx, stretch_x=1, stretch_y=1,
                        intensity=1, randomness=rnd)

    def rgb(self, name, r, g, b):
        self.add(name, "combine")
        for i, s in enumerate((r, g, b)):
            self.link(s, name, i)
        return name

    def scratches(self, name, density=.5, bend=.10, thin=.90):
        """Fine lines in both tile directions, kept only inside random patches."""
        self.fbm(name + "_bend", 3, it=3, p=.5)
        self.fbm(name + "_where", 5, it=4, p=.55)
        self.ramp(name + "_mask", name + "_where", [(.56 - .1 * density, 0), (.66 - .1 * density, 1)])
        out = None
        for k, (sx, sy) in enumerate(((3, 340), (420, 4))):
            n = f"{name}_{k}"
            self.add(n + "_n", "noise_anisotropic", scale_x=sx if k == 0 else 4,
                     scale_y=sy if k == 0 else 420, smoothness=1, interpolation=1)
            src = n + "_n"
            if k:
                self.add(n + "_r", "rotate", cx=0, cy=0, rotate=90)
                self.link(src, n + "_r")
                src = n + "_r"
            self.warp(n + "_w", src, name + "_bend", bend * (1 + .5 * k))
            self.ramp(n + "_l", n + "_w", [(thin, 0), (thin + .055, 1)])
            out = n + "_l" if out is None else self.mix(name + "_both", out, n + "_l", 1, LIGHTEN)
        return self.mix(name, out, name + "_mask", 1, MULT)

    def material(self, albedo, rough, height, normal=.5, metal=None, ao=None, depth=.05):
        self.add("normal_out", "normal_map", param0=11, param1=normal, param2=0, param4=1)
        self.link(height, "normal_out")
        if metal is None:
            metal = self.const("metal_zero", 0.0)
        self.add("Material", "material", albedo_color=dict(type="Color", r=1, g=1, b=1, a=1), ao=1,
                 depth_scale=depth, emission_energy=1, metallic=1, normal=1, roughness=1, size=11, sss=0)
        self.nodes[-1]["export_paths"] = {}
        for port, s in ((0, albedo), (1, metal), (2, rough), (4, "normal_out"), (5, ao)):
            if s:
                self.link(s, "Material", port)

    def save(self, name):
        depth = {n["name"]: 0 for n in self.nodes}
        for _ in self.nodes:
            for c in self.links:
                depth[c["to"]] = max(depth[c["to"]], depth[c["from"]] + 1)
        rows = {}
        for n in self.nodes:
            d = depth[n["name"]]
            n["node_position"] = dict(x=d * 260, y=rows.get(d, 0) * 150)
            rows[d] = rows.get(d, 0) + 1
        os.makedirs(OUT, exist_ok=True)
        data = dict(type="graph", label="Graph", name=name, parameters={}, node_position=dict(x=0, y=0),
                    nodes=self.nodes, connections=self.links)
        with open(os.path.join(OUT, name + ".ptex"), "w") as f:
            json.dump(data, f, indent="\t", sort_keys=True)
            f.write("\n")
        with open(os.path.join(OUT, name + ".tres"), "w") as f:
            f.write('[gd_resource type="Resource" script_class="TextureGraph" load_steps=2 format=3]\n\n'
                    '[ext_resource type="Script" path="res://addons/noa_textures/runtime/texture_graph.gd" id="1"]\n\n'
                    '[resource]\nscript = ExtResource("1")\n'
                    f'recipe_path = "res://assets/textures/recipes/{name}.ptex"\nsize_log2 = 10\n')


# ------------------------------------------------------------------ data layers for the mech shader
def detail_enamel(g):
    """Sprayed and baked paint: faint tone, settled soot, chip field, hairlines (1.25 m tile)."""
    g.fbm("big", 3, it=7, p=.58)
    g.ramp("tone", "big", [(.30, 0), (.70, 1)], 2)
    g.fbm("speck", 26, it=6, p=.68)
    g.fbm("streak", 22, 3, it=5, p=.6)
    g.ramp("streak_r", "streak", [(.45, 0), (.75, 1)])
    g.ramp("speck_r", "speck", [(.32, 0), (.72, 1)])
    g.mix("grime", "speck_r", "streak_r", .45)
    g.fbm("chip_a", 34, it=8, p=.74)
    g.fbm("chip_b", 6, it=5, p=.6)
    g.mix("chip_m", "chip_a", "chip_b", .38)
    g.ramp("chips", "chip_m", [(.26, 0), (.76, 1)])
    g.scratches("scr", .25, bend=.025, thin=.93)
    g.rgb("data", "tone", "grime", "chips")
    g.fbm("wipe", 6, 9, it=7, p=.66)
    g.mix("ro_m", "speck", "wipe", .6)
    g.ramp("ro_a", "ro_m", [(.30, .22), (.70, .74)])
    g.const("ro_s", .85)
    g.mix("rough", "ro_a", "ro_s", .55, NORMAL, "scr")
    g.fbm("peel", 120, it=2, p=.5)
    g.ramp("h_peel", "peel", [(0, .490), (1, .510)])
    g.ramp("h_wave", "big", [(0, .47), (1, .53)])
    g.mix("h0", "h_peel", "h_wave", .5)
    g.ramp("pits_i", "chips", [(.90, 1), (.93, .93)])
    g.ramp("scr_i", "scr", [(0, 1), (1, .985)])
    g.mix("h1", "h0", "pits_i", 1, MULT)
    g.mix("height", "h1", "scr_i", 1, MULT)
    g.material("data", "rough", "height", .50)


def detail_metal(g):
    """Machined and handled metal: tarnish clouds, soot, rubbed field, hairlines (0.9 m tile)."""
    g.fbm("big", 4, it=8, p=.62)
    g.fbm("fine", 40, it=5, p=.66)
    g.mix("t0", "big", "fine", .22)
    g.ramp("tone", "t0", [(.34, 0), (.68, 1)], 2)
    g.ramp("grime", "fine", [(.34, 0), (.76, 1)])
    g.fbm("pol", 7, it=8, p=.70)
    g.ramp("polish", "pol", [(.30, 0), (.70, 1)])
    g.rgb("data", "tone", "grime", "polish")
    g.scratches("scr", .8, bend=.02, thin=.92)
    g.fbm("smear", 5, 11, it=7, p=.68)
    g.mix("ro_m", "t0", "smear", .55)
    g.ramp("ro_a", "ro_m", [(.32, .12), (.68, .86)])
    g.const("ro_s", .80)
    g.mix("rough", "ro_a", "ro_s", .35, NORMAL, "scr")
    g.fbm("grain", 150, it=2, p=.5)
    g.ramp("h_g", "grain", [(0, .485), (1, .515)])
    g.ramp("h_b", "big", [(0, .48), (1, .52)])
    g.mix("h0", "h_g", "h_b", .5)
    g.fbm("pit_n", 60, it=3, p=.6)
    g.ramp("pit", "pit_n", [(.17, .975), (.23, 1)])
    g.mix("h1", "h0", "pit", 1, MULT)
    g.ramp("scr_i", "scr", [(0, 1), (1, .988)])
    g.mix("height", "h1", "scr_i", 1, MULT)
    g.material("data", "rough", "height", .28)


def detail_soft(g):
    """Leather and rubber: pebbled grain with creases (0.5 m tile)."""
    g.cells("grain", 46)
    g.cells("grain2", 21)
    g.fbm("big", 4, it=6, p=.58)
    g.fbm("fine", 50, it=4, p=.6)
    g.ramp("tone", "big", [(.30, 0), (.70, 1)], 2)
    g.ramp("grime", "fine", [(.30, 0), (.70, 1)])
    g.fbm("rub", 8, it=6, p=.65)
    g.ramp("rubbed", "rub", [(.30, 0), (.70, 1)])
    g.rgb("data", "tone", "grime", "rubbed")
    g.ramp("g1", "grain", [(0, 0), (.25, 1)], 2, out=1)
    g.ramp("g2", "grain2", [(0, 0), (.16, 1)], 2, out=1)
    g.mix("g3", "g1", "g2", .45, MULT)
    g.warp("height", "g3", "fine", .03)
    g.ramp("rough", "height", [(0, .75), (1, .40)])
    g.material("data", "rough", "height", .35)


def detail_cloth(g):
    """Heavy wool twill (0.35 m tile)."""
    g.add("weave", "weave2", columns=56, rows=56, width_x=.9, width_y=.9, stitch=2)
    g.fbm("big", 2, it=4, p=.5)
    g.fbm("fuzz", 120, it=4, p=.7)
    g.ramp("tone", "big", [(.15, 0), (.85, 1)], 2)
    g.ramp("fuzz_r", "fuzz", [(.25, 0), (.75, 1)])
    g.mix("grime", "fuzz_r", "weave", .5)
    g.fbm("thin", 7, it=6, p=.65)
    g.ramp("thin_r", "thin", [(.30, 0), (.70, 1)])
    g.rgb("data", "tone", "grime", "thin_r")
    g.ramp("rough", "fuzz", [(0, .45), (1, .8)])
    g.mix("height", "weave", "fuzz_r", .30)
    g.material("data", "rough", "height", .55)


def detail_wood(g):
    """Old oiled oak, grain along U (1.0 m tile): fine pores, soft year rings, few drying cracks."""
    g.fbm("bend", 2, 3, it=4, p=.5)
    g.fbm("rings_raw", 1, 16, it=4, p=.55)
    g.warp("rings", "rings_raw", "bend", .07)
    g.fbm("fibre_raw", 5, 190, it=4, p=.60)
    g.warp("fibre", "fibre_raw", "bend", .03)
    g.fbm("pore_raw", 22, 300, it=2, p=.6)
    g.fbm("split_raw", 2, 46, it=5, p=.58)
    g.warp("split", "split_raw", "bend", .05)
    g.ramp("tone", "rings", [(.28, .15), (.50, .55), (.72, .9)], 2)
    g.ramp("fib", "fibre", [(.28, 0), (.72, 1)])
    g.mix("tone2", "tone", "fib", .30)
    g.ramp("crack", "split", [(.17, 1), (.215, 0)])
    g.ramp("pore", "pore_raw", [(.22, .7), (.36, 0)])
    g.mix("grime", "pore", "crack", 1, LIGHTEN)
    g.fbm("rub", 4, 7, it=7, p=.64)
    g.ramp("rubbed", "rub", [(.30, 0), (.70, 1)])
    g.rgb("data", "tone2", "grime", "rubbed")
    g.ramp("h_f", "fibre", [(.20, .88), (.60, 1)])
    g.ramp("h_p", "pore_raw", [(.22, .90), (.36, 1)])
    g.ramp("h_c", "split", [(.17, .55), (.215, 1)])
    g.mix("h1", "h_f", "h_p", 1, MULT)
    g.mix("height", "h1", "h_c", 1, MULT)
    g.mix("ro_m", "fib", "rub", .5)
    g.ramp("rough", "ro_m", [(.25, .85), (.75, .25)])
    g.material("data", "rough", "height", .22)


RECIPES = {f.__name__: f for f in (detail_enamel, detail_metal, detail_soft, detail_cloth, detail_wood)}

if __name__ == "__main__":
    for n in sys.argv[1:] or RECIPES:
        g = Graph()
        RECIPES[n](g)
        g.save(n)
        print(n, os.path.getsize(os.path.join(OUT, n + ".ptex")), "bytes")
