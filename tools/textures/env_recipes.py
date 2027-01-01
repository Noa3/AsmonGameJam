#!/usr/bin/env python3
"""Writes the tiling environment surfaces (env_*.ptex, Material Maker graphs) of AEGIS.

usage: python3 tools/textures/env_recipes.py [name ...]

Complete PBR surfaces: albedo with the height in its alpha channel (for blending), normal and ORM.
Look at them: tools/review_surfaces.sh /abs/folder
The order and the size of a tile in metres stand in blender/lib/aegis/palette.py (ENV_LAYERS).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_recipes import (ADD, DARKEN, LIGHTEN, MULT, NORMAL, OUT, OVERLAY, SCREEN, SOFT, Graph)  # noqa: E402,F401


class Env(Graph):
    def shades(self, name, src, colours, lo=.2, hi=.8, out=0):
        """Ramp through a list of sRGB colours, spread evenly between lo and hi."""
        n = len(colours) - 1
        return self.ramp(name, src, [(lo + (hi - lo) * i / n, c) for i, c in enumerate(colours)], out=out)

    def grey(self, name, src, a, b, va=0., vb=1., smooth=False, out=0):
        return self.ramp(name, src, [(a, va), (b, vb)], 2 if smooth else 1, out=out)

    def cell(self, name, sx, sy=None, stx=1., sty=1.):
        """Voronoi with stretch. Ports: 0 distance, 1 borders, 3 fill."""
        return self.add(name, "voronoi", scale_x=sx, scale_y=sy or sx, stretch_x=stx, stretch_y=sty,
                        intensity=1, randomness=1)

    def cell_id(self, name, cells, port=3):
        self.add(name, "fill_to_random_grey", edgecolor=1)
        self.link(cells, name, 0, port)
        return name

    def stones(self, name, sx, pick=.5, dome=.45, sy=None, shape=None, amount=.02, sty=1.):
        """Scattered stones: a dome per Voronoi cell, `pick` is the share of empty cells."""
        self.cell(name + "_vc", sx, sy, sty=sty)
        self.ramp(name + "_d", name + "_vc", [(0, 0), (dome, 1)], 2, out=1)
        self.cell_id(name + "_i", name + "_vc")
        self.ramp(name + "_p", name + "_i", [(pick, 0), (pick + .02, 1)], 0)
        self.ramp(name + "_s", name + "_i", [(0, .45), (1, 1)])
        self.mix(name + "_sz", name + "_d", name + "_s", 1, MULT)
        self.mix(name + "_x", name + "_sz", name + "_p", 1, MULT)
        if shape:
            return self.warp(name, name + "_x", shape, amount)
        return self.ramp(name, name + "_x", [(0, 0), (1, 1)])

    def blur(self, name, src, sigma):
        self.add(name, "gaussian_blur", param0=10, param1=sigma, param2=0, param3=False)
        self.link(src, name)
        return name

    def buffers(self):
        """Renders shared nodes once. Without this every user repeats the whole branch in its own shader,
        and a warp repeats its source five times: the first start takes several times longer."""
        kind = {n["name"]: n["type"] for n in self.nodes}
        warps = {n["name"] for n in self.nodes if n["type"] == "warp"}
        for n in list(kind):
            if kind[n] not in ("fbm", "blend", "colorize", "warp", "rotate", "transform", "fill_to_random_grey"):
                continue
            use = [c for c in self.links if c["from"] == n]
            if len(use) + 3 * sum(c["to"] in warps for c in use) < 2:
                continue
            self.add(n + "_buf", "buffer", size=10, lod=0)
            for c in use:
                c["from"] = n + "_buf"
            self.link(n, n + "_buf")

    def done(self, albedo, rough, height, normal, ao=(.15, .55, .55)):
        """ao: height below which the cavity is dark, height where it ends, darkness."""
        self.fbm("dither", 300, it=2, p=.6)
        self.mix("height_d", height, "dither", .02, NORMAL)
        self.ramp("ao_out", height, [(ao[0], ao[2]), (ao[1], 1)])
        self.material(albedo, rough, "height_d", normal, ao="ao_out")
        self.link("height_d", "Material", 7)      # opacity input: the height ends up in the albedo's alpha


def env_cliff(g):
    """Grey layered rock: tilted slabs, bedding bands, cracks, pale lichen (4 m tile)."""
    g.fbm("relief", 3, it=9, p=.60)
    g.fbm("bend", 4, it=4, p=.5)
    g.fbm("fine", 34, it=5, p=.68)
    g.fbm("bed0", 2, 17, it=6, p=.58)
    g.warp("bed", "bed0", "bend", .05)
    g.cell("slab_c", 5, 6, sty=.62)
    g.cell_id("slab_i0", "slab_c")
    g.warp("slab_i", "slab_i0", "bend", .05)
    g.ramp("slab_b0", "slab_c", [(0, 0), (.05, 1)], out=1)
    g.cell("facet_c", 8, 9)
    g.grey("facet0", "facet_c", 0, .75)
    g.warp("facet", "facet0", "bend", .07)
    g.cell("facet2_c", 19, 21)
    g.grey("facet20", "facet2_c", 0, .8)
    g.warp("facet2", "facet20", "fine", .03)
    g.mix("facets", "facet", "facet2", .34)
    g.warp("slab_b", "slab_b0", "bend", .05)
    g.cell("chip_c", 11, 17, sty=.6)
    g.cell_id("chip_i0", "chip_c")
    g.warp("chip_i", "chip_i0", "fine", .03)
    g.cell("crack_c", 3, 2)
    g.ramp("crack0", "crack_c", [(0, 0), (.006, 1)], out=1)
    g.warp("crack", "crack0", "bend", .09)
    g.grey("slab_l", "slab_i", 0, 1, .25, .85)
    g.mix("h0", "slab_l", "bed", .42)
    g.mix("h1", "h0", "relief", .40)
    g.mix("h1b", "h1", "facets", .42)
    g.mix("h2", "h1b", "chip_i", .14)
    g.mix("h3", "h2", "fine", .20)
    g.grey("slab_g", "slab_b", 0, 1, .90, 1)
    g.fbm("micro", 150, it=3, p=.7)
    g.mix("h4", "h3", "slab_g", 1, MULT)
    g.grey("crack_g", "crack", 0, 1, .66, 1)
    g.mix("h5", "h4", "crack_g", 1, MULT)
    g.mix("height", "h5", "micro", .10)
    g.mix("t0", "relief", "bed", .45)
    g.mix("t1", "t0", "fine", .35)
    g.mix("t2", "t1", "slab_i", .10)
    g.shades("col0", "t2", ["#5f5d5a", "#777570", "#8a8782", "#9b9892", "#aeaaa2"], .28, .72)
    g.grey("cav", "height", .12, .42, .62, 1)
    g.mix("col1", "col0", "cav", .9, MULT)
    g.fbm("lich_n", 9, it=7, p=.68)
    g.ramp("lich", "lich_n", [(.60, 0), (.68, 1)])
    g.add("lich_c", "uniform", color=dict(type="Color", r=.66, g=.66, b=.60, a=1))
    g.mix("albedo", "col1", "lich_c", .30, NORMAL, "lich")
    g.mix("ro_n", "relief", "micro", .4)
    g.grey("rough", "ro_n", .3, .7, .96, .66)
    g.done("albedo", "rough", "height", 1.0, (.15, .45, .45))


def env_limestone(g):
    """Pale, weathered limestone for single dressed stones and columns (2.5 m tile)."""
    g.fbm("relief", 5, it=9, p=.58)
    g.fbm("fine", 46, it=5, p=.66)
    g.fbm("bed0", 3, 20, it=5, p=.55)
    g.warp("bed", "bed0", "relief", .04)
    g.fbm("pit_c", 62, 76, it=4, p=.60)
    g.fbm("pit_w", 7, it=4, p=.6)
    g.ramp("pit_0", "pit_c", [(.26, 1), (.40, 0)], 2)
    g.grey("pit_m", "pit_w", .42, .60)
    g.cell("flake_c", 9, 11)
    g.grey("flake0", "flake_c", 0, .8)
    g.warp("flake", "flake0", "fine", .03)
    g.mix("pits", "pit_0", "pit_m", 1, MULT)
    g.mix("h0", "relief", "bed", .35)
    g.mix("h0b", "h0", "flake", .30)
    g.fbm("micro", 140, it=3, p=.7)
    g.mix("h1a", "h0b", "fine", .20)
    g.mix("h1", "h1a", "micro", .16)
    g.grey("pits_i", "pits", 0, 1, 1, .60)
    g.mix("height", "h1", "pits_i", 1, MULT)
    g.mix("t0", "relief", "fine", .30)
    g.mix("t1", "t0", "bed", .25)
    g.shades("col0", "t1", ["#938a7d", "#9f9688", "#a99f90", "#b2a999", "#bdb5a6"], .26, .76)
    g.fbm("stain_n", 3, 2, it=7, p=.62)
    g.ramp("stain", "stain_n", [(.50, 0), (.72, 1)])
    g.add("stain_c", "uniform", color=dict(type="Color", r=.49, g=.43, b=.34, a=1))
    g.mix("col1", "col0", "stain_c", .28, NORMAL, "stain")
    g.grey("pit_d", "pits", 0, 1, 1, .78)
    g.mix("col2", "col1", "pit_d", .6, MULT)
    g.fbm("algae_n", 13, it=7, p=.7)
    g.ramp("algae", "algae_n", [(.58, 0), (.70, 1)])
    g.add("algae_c", "uniform", color=dict(type="Color", r=.36, g=.35, b=.30, a=1))
    g.mix("albedo", "col2", "algae_c", .16, NORMAL, "algae")
    g.mix("ro_n", "relief", "micro", .4)
    g.grey("rough", "ro_n", .3, .7, .95, .66)
    g.done("albedo", "rough", "height", .50, (.10, .40, .55))


def env_ashlar(g):
    """Limestone ashlar in eight courses of 0.5 m (4 m tile)."""
    g.fbm("relief", 7, it=8, p=.60)
    g.fbm("fine", 60, it=5, p=.66)
    g.fbm("wob", 14, it=5, p=.6)
    g.add("wall", "bricks_uneven3", rows=8, iterations=14, min_size=.17, mortar=.03, bevel=.06, round=.04, corner=.1)
    g.add("blk0", "fill_to_random_grey", edgecolor=.5)
    g.link("wall", "blk0", 0, 1)
    g.warp("blk", "blk0", "wob", .006)
    g.warp("face", "wall", "wob", .010)
    g.grey("lvl", "blk", 0, 1, .72, 1)
    g.mix("h0", "face", "lvl", 1, MULT)
    g.grey("rel_s", "relief", .25, .75, .62, 1)
    g.mix("h1", "h0", "rel_s", 1, MULT)
    g.mix("height", "h1", "fine", .10)
    g.mix("t0", "relief", "fine", .30)
    g.mix("t1", "t0", "blk", .34)
    g.shades("col0", "t1", ["#8f8679", "#9c9385", "#a79e8e", "#b1a898", "#bcb4a5"], .26, .76)
    g.shades("mortar", "fine", ["#6b6254", "#8d8473"], .3, .7)
    g.grey("m_mask", "face", .10, .42)
    g.mix("col1", "mortar", "col0", 1, NORMAL, "m_mask")
    g.fbm("stain_n", 5, 2, it=7, p=.64)
    g.ramp("stain", "stain_n", [(.50, 0), (.72, 1)])
    g.add("stain_c", "uniform", color=dict(type="Color", r=.45, g=.40, b=.33, a=1))
    g.mix("albedo", "col1", "stain_c", .24, NORMAL, "stain")
    g.grey("rough", "t1", .3, .7, .92, .76)
    g.done("albedo", "rough", "height", .75, (.06, .40, .40))


def env_rooftile(g):
    """Terracotta barrel tiles, ridges along V (2 m tile: 8 columns, 6 courses)."""
    g.fbm("relief", 8, it=7, p=.6)
    g.fbm("fine", 60, it=4, p=.66)
    g.add("tile", "bricks", pattern=0, repeat=1, rows=6, columns=8, row_offset=0, mortar=.02, bevel=.02, round=0, corner=.1)
    g.add("uvs", "decompose")
    g.link("tile", "uvs", 0, 4)
    g.ramp("barrel", "uvs", [(0, .10), (.12, .55), (.30, .90), (.5, 1), (.70, .90), (.88, .55), (1, .10)], 2, out=0)
    g.ramp("lap", "uvs", [(0, .62), (.90, 1), (.96, .95), (1, .30)], out=1)
    g.mix("h0", "barrel", "lap", 1, MULT)
    g.add("id_s", "decompose")
    g.link("tile", "id_s", 0, 1)
    g.grey("id", "id_s", 0, 1)
    g.grey("rel_s", "relief", .2, .8, .80, 1)
    g.mix("h1", "h0", "rel_s", 1, MULT)
    g.mix("height", "h1", "fine", .06)
    g.mix("t0", "relief", "fine", .35)
    g.mix("t1", "t0", "id", .35)
    g.shades("col0", "t1", ["#5a4236", "#745244", "#876252", "#977665", "#a78f7e"], .25, .78)
    g.grey("cav", "height", .15, .55, .38, 1)
    g.mix("col1", "col0", "cav", 1, MULT)
    g.fbm("lich_n", 11, it=7, p=.7)
    g.ramp("lich", "lich_n", [(.56, 0), (.68, 1)])
    g.add("lich_c", "uniform", color=dict(type="Color", r=.52, g=.49, b=.38, a=1))
    g.mix("albedo", "col1", "lich_c", .55, NORMAL, "lich")
    g.grey("rough", "t1", .3, .7, .92, .74)
    g.done("albedo", "rough", "height", .85, (.10, .55, .35))


def env_plaster(g):
    """Old lime plaster, cracked, with patches where the wall shows through (3 m tile)."""
    g.fbm("relief", 4, it=8, p=.58)
    g.fbm("fine", 70, it=5, p=.64)
    g.cell("crack_c", 5)
    g.ramp("crack0", "crack_c", [(0, 0), (.010, 1)], out=1)
    g.warp("crack", "crack0", "relief", .10)
    g.fbm("loss_n", 3, it=8, p=.62)
    g.ramp("loss", "loss_n", [(.565, 0), (.585, 1)])
    g.stones("rub", 11, pick=.0, dome=.30, shape="relief", amount=.03)
    g.grey("trowel", "relief", .2, .8, .62, .90)
    g.mix("h0", "trowel", "fine", .08)
    g.grey("crack_g", "crack", 0, 1, .70, 1)
    g.mix("h1", "h0", "crack_g", 1, MULT)
    g.grey("rub_h", "rub", 0, 1, .05, .45)
    g.mix("height", "h1", "rub_h", 1, NORMAL, "loss")
    g.mix("t0", "relief", "fine", .25)
    g.shades("col0", "t0", ["#978a72", "#aa9d84", "#b8ac94", "#c5bba6"], .28, .72)
    g.fbm("streak_n", 16, 2, it=6, p=.62)
    g.ramp("streak", "streak_n", [(.50, 0), (.75, 1)])
    g.add("streak_c", "uniform", color=dict(type="Color", r=.40, g=.34, b=.25, a=1))
    g.mix("col1", "col0", "streak_c", .45, NORMAL, "streak")
    g.mix("col2", "col1", "crack_g", .7, MULT)
    g.shades("rub_c", "rub", ["#4e4435", "#8b7d66", "#b3a489"], .05, .8)
    g.mix("albedo", "col2", "rub_c", 1, NORMAL, "loss")
    g.grey("rough", "t0", .3, .7, .95, .82)
    g.done("albedo", "rough", "height", .55, (.05, .40, .45))


def env_planks(g):
    """Weathered boards, grain along V, eight boards of 0.25 m (2 m tile)."""
    g.add("grain_n", "noise_anisotropic", scale_x=5, scale_y=230, smoothness=1, interpolation=1)
    g.add("grain_r", "rotate", cx=0, cy=0, rotate=90)
    g.link("grain_n", "grain_r")
    g.fbm("bend", 6, 2, it=4, p=.55)
    g.warp("grain", "grain_r", "bend", .035)
    g.fbm("ring0", 38, 2, it=6, p=.62)
    g.warp("ring", "ring0", "bend", .10)
    g.fbm("fine", 90, 30, it=3, p=.6)
    g.add("board", "bricks", pattern=0, repeat=1, rows=1, columns=8, row_offset=0, mortar=.035, bevel=.05, round=.0, corner=.1)
    g.cell("bid_c", 8, 1)
    g.add("uvs", "decompose")
    g.link("board", "uvs", 0, 1)
    g.grey("bid", "uvs", 0, 1, .15, .85)
    g.ramp("check_n", "ring", [(.26, 0), (.36, 1)])
    g.mix("h0", "ring", "grain", .45)
    g.grey("h0s", "h0", .2, .8, .55, 1)
    g.mix("h1", "h0s", "check_n", .45, MULT)
    g.mix("h2", "h1", "bid", .12)
    g.mix("height", "h2", "board", 1, MULT)
    g.mix("t0", "ring", "grain", .40)
    g.mix("t1", "t0", "bid", .30)
    g.shades("col0", "t1", ["#40362c", "#5b4e41", "#746759", "#8a7e70", "#9f9587"], .25, .75)
    g.grey("cav", "height", .05, .45, .28, 1)
    g.mix("albedo", "col0", "cav", 1, MULT)
    g.grey("rough", "t1", .25, .75, .93, .74)
    g.done("albedo", "rough", "height", .60, (.05, .45, .40))


def env_bark(g):
    """Spruce bark: thin scales that lift off, furrows along V (1.2 m tile)."""
    g.fbm("sway", 5, 3, it=5, p=.6)
    g.cell("big_c", 7, 5, stx=.5)
    g.ramp("big_d", "big_c", [(0, 0), (.20, 1)], 2, out=1)
    g.cell_id("big_i", "big_c")
    g.cell("sm_c", 18, 15, stx=.6)
    g.ramp("sm_d", "sm_c", [(0, 0), (.22, 1)], 2, out=1)
    g.cell_id("sm_i", "sm_c")
    g.fbm("fine", 60, 36, it=5, p=.66)
    g.grey("big_l", "big_i", 0, 1, .45, 1)
    g.mix("big", "big_d", "big_l", 1, MULT)
    g.grey("sm_l", "sm_i", 0, 1, .35, 1)
    g.mix("small", "sm_d", "sm_l", 1, MULT)
    g.mix("p0", "big", "small", .55)
    g.warp("p1", "p0", "sway", .07)
    g.mix("height", "p1", "fine", .20)
    g.fbm("tone_n", 6, 4, it=6, p=.6)
    g.mix("t0", "tone_n", "fine", .35)
    g.mix("t1", "t0", "height", .35)
    g.shades("col0", "t1", ["#2b2622", "#443b34", "#5c524a", "#756b62", "#8d857b"], .22, .72)
    g.grey("cav", "height", .08, .45, .35, 1)
    g.mix("albedo", "col0", "cav", .9, MULT)
    g.grey("rough", "height", 0, .7, .97, .84)
    g.done("albedo", "rough", "height", .70, (.05, .45, .35))


def env_moss(g):
    """Moss cushions with short grass and dead blades, for ledges and wall tops (2 m tile)."""
    g.fbm("clump", 7, it=7, p=.62)
    g.fbm("fuzz", 110, it=4, p=.72)
    g.cell("cush_c", 13)
    g.ramp("cush0", "cush_c", [(0, 0), (.5, 1)], 2, out=1)
    g.warp("cush", "cush0", "clump", .05)
    for k, (sx, sy, rot) in enumerate(((90, 11, 0), (100, 13, 33), (95, 12, -38))):
        g.fbm(f"bl{k}_n", sx, sy, it=3, p=.55)
        g.add(f"bl{k}_r", "transform", translate_x=0, translate_y=0, rotate=0, scale_x=1, scale_y=1, repeat=True)
        g.link(f"bl{k}_n", f"bl{k}_r")
        g.warp(f"bl{k}", f"bl{k}_r", "clump", .05 + .05 * k)
    g.mix("bl_a", "bl0", "bl1", 1, LIGHTEN)
    g.mix("blades0", "bl_a", "bl2", 1, LIGHTEN)
    g.grey("blades", "blades0", .45, .78)
    g.mix("h0", "clump", "cush", .40)
    g.mix("h1", "h0", "blades", .40)
    g.mix("height", "h1", "fuzz", .25)
    g.mix("t0", "height", "clump", .35)
    g.shades("col0", "t0", ["#23271c", "#333927", "#434a31", "#54593c", "#6c6a4e"], .28, .72)
    g.fbm("dry_n", 6, it=6, p=.66)
    g.ramp("dry", "dry_n", [(.50, 0), (.70, 1)])
    g.add("dry_c", "uniform", color=dict(type="Color", r=.47, g=.42, b=.25, a=1))
    g.mix("albedo", "col0", "dry_c", .45, NORMAL, "dry")
    g.grey("rough", "fuzz", .2, .8, .98, .88)
    g.done("albedo", "rough", "height", .55, (.22, .50, .45))


def env_soil(g):
    """Brown earth with gravel and a few river pebbles (3 m tile)."""
    g.fbm("relief", 4, it=9, p=.62)
    g.fbm("shape", 40, it=3, p=.55)
    g.fbm("fine", 90, it=3, p=.7)
    g.stones("st", 15, pick=.72, dome=.38, shape="relief", amount=.03)
    g.stones("gr", 38, pick=.45, dome=.45, shape="shape", amount=.006)
    g.stones("gr2", 90, pick=.35, dome=.5)
    g.grey("rel", "relief", .2, .8, .1, .55)
    g.mix("h0", "rel", "gr2", .10, ADD)
    g.mix("h1", "h0", "gr", .22, ADD)
    g.mix("h2", "h1", "st", .42, ADD)
    g.mix("height", "h2", "fine", .06)
    g.mix("t0", "relief", "fine", .45)
    g.shades("soil", "t0", ["#33261a", "#4a3928", "#604c37", "#776249"], .28, .72)
    g.shades("gr_c", "gr", ["#4b4136", "#7c7264", "#a29a8c"], .05, .9)
    g.grey("gr_m", "gr", .05, .15)
    g.mix("c1", "soil", "gr_c", .85, NORMAL, "gr_m")
    g.shades("st_c", "st", ["#4c463e", "#7f7a71", "#a8a49a"], .05, .9)
    g.grey("st_m", "st", .04, .12)
    g.mix("c2", "c1", "st_c", .9, NORMAL, "st_m")
    g.mix("albedo", "c2", "fine", .25, SOFT)
    g.grey("rough", "t0", .3, .7, .97, .84)
    g.done("albedo", "rough", "height", .60, (.10, .40, .50))


def env_rubble(g):
    """Rubble masonry: the lime-bound core of broken walls and cobbled yards (2.5 m tile)."""
    g.fbm("relief", 6, it=8, p=.6)
    g.fbm("shape", 22, it=4, p=.55)
    g.fbm("fine", 80, it=4, p=.68)
    g.stones("big", 9, pick=.0, dome=.24, shape="relief", amount=.035)
    g.stones("mid", 20, pick=.25, dome=.34, shape="shape", amount=.010)
    g.stones("gr", 52, pick=.35, dome=.45)
    g.grey("mid_l", "mid", 0, 1, 0, .55)
    g.mix("s0", "big", "mid_l", 1, LIGHTEN)
    g.grey("mort", "relief", .2, .8, .02, .24)
    g.mix("m1", "mort", "gr", .10, ADD)
    g.mix("s1", "s0", "m1", 1, LIGHTEN)
    g.grey("rel_s", "relief", .2, .8, .75, 1)
    g.mix("s2", "s1", "rel_s", 1, MULT)
    g.mix("height", "s2", "fine", .09)
    g.warp("id", "big_i", "relief", .035)
    g.mix("t0", "relief", "fine", .40)
    g.mix("t1", "t0", "id", .40)
    g.shades("st_c", "t1", ["#766d5f", "#8c8273", "#a0968500"[:7], "#b4ab9b"], .25, .75)
    g.shades("mo_c", "fine", ["#665d50", "#7f7566", "#948a78"], .25, .75)
    g.grey("st_m", "s0", .16, .32)
    g.mix("c0", "mo_c", "st_c", 1, NORMAL, "st_m")
    g.grey("cav", "height", .03, .35, .40, 1)
    g.mix("albedo", "c0", "cav", .9, MULT)
    g.grey("rough", "t1", .3, .7, .95, .80)
    g.done("albedo", "rough", "height", .70, (.04, .35, .40))


def env_marble(g):
    """Polished ivory marble, faintly cloudy, with fine grey veins and a few warm ones (2.5 m tile)."""
    g.fbm("cloud", 3, it=8, p=.56)
    g.fbm("patch", 1.6, 2, it=6, p=.60)
    g.fbm("bend", 5, it=4, p=.55)
    g.fbm("fine", 90, it=4, p=.66)
    # thin winding veins: the iso-line at .5 of a warped cloud
    g.fbm("v0a", 2.1, 3.0, it=6, p=.62)
    g.warp("v0", "v0a", "bend", .22)
    g.ramp("vein_a", "v0", [(.484, 0), (.497, 1), (.509, 0)], 2)
    g.fbm("v1a", 4.6, 5.4, it=6, p=.60)
    g.warp("v1", "v1a", "bend", .12)
    g.ramp("vein_b", "v1", [(.492, 0), (.502, 1), (.512, 0)], 2)
    g.fbm("v2a", 2.7, 1.9, it=5, p=.60)
    g.warp("v2", "v2a", "bend", .16)
    g.ramp("vein_c", "v2", [(.505, 0), (.513, 1), (.522, 0)], 2)
    g.mix("veins_g", "vein_a", "vein_b", .55)
    g.mix("t0", "cloud", "patch", .40)
    g.ramp("tone", "t0", [(.30, .42), (.48, .56), (.70, .68)], 2)
    g.shades("col0", "tone", ["#b4ab9b", "#bdb4a4", "#c6bdae", "#cdc5b6", "#d6cec0"], .0, 1.0)
    g.add("vein_gc", "uniform", color=dict(type="Color", r=.27, g=.27, b=.28, a=1))
    g.mix("col1", "col0", "vein_gc", .72, NORMAL, "veins_g")
    g.add("vein_wc", "uniform", color=dict(type="Color", r=.50, g=.39, b=.27, a=1))
    g.mix("albedo", "col1", "vein_wc", .55, NORMAL, "vein_c")
    # nearly flat: the polish is only broken by the veins and a faint ripple of the stone
    g.ramp("h0", "cloud", [(0, .485), (1, .515)])
    g.ramp("h1", "veins_g", [(0, 1.0), (1, .985)])
    g.mix("h2", "h0", "h1", 1, MULT)
    g.mix("height", "h2", "fine", .10)
    # polished, with dull worn patches and tiny scuffs; roughness stays low
    g.fbm("wear", 3.5, 4.5, it=6, p=.62)
    g.mix("ro_n", "wear", "patch", .45)
    g.grey("rough", "ro_n", .30, .74, .16, .44)
    g.done("albedo", "rough", "height", .26, (.12, .45, .50))


RECIPES = {f.__name__: f for f in (env_cliff, env_limestone, env_ashlar, env_rooftile, env_plaster, env_planks,
                                   env_bark, env_moss, env_soil, env_rubble, env_marble)}

if __name__ == "__main__":
    for n in sys.argv[1:] or RECIPES:
        g = Env()
        RECIPES[n](g)
        g.buffers()
        g.save(n)
        print(n, len(g.nodes), "nodes", os.path.getsize(os.path.join(OUT, n + ".ptex")), "bytes")
