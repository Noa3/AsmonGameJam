"""Procedural surface library. Every material ends in six named nodes that the baker reads:

OUT_color, OUT_rough, OUT_metal, OUT_height (metres), OUT_emis (0..1), OUT_wear (0..1)

Coordinates are object space in metres, so detail has the same size on every part.
"""
import bpy

SCALE = 1.0          # 1 = 5 m mech; larger machines use larger wear patterns
CHIPS = 1.0          # 0 = factory new, 1 = campaign worn, 2 = wreck


def srgb(h):
    """'#rrggbb' -> linear rgba"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)


class G:
    """Tiny node-graph helper. Values may be sockets, numbers or colours."""

    def __init__(self, mat):
        self.t = mat.node_tree
        self.t.nodes.clear()
        self.pos = None

    def n(self, kind, **props):
        nd = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(nd, k, v)
        return nd

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            if hasattr(sock.default_value, "__len__") and not hasattr(v, "__len__"):
                v = (v,) * len(sock.default_value)
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(nd.inputs, (a, b, c)):
            self.put(s, v)
        return nd.outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def inv(self, a): return self.math("SUBTRACT", 1.0, a)

    def step(self, x, lo, hi, a=0.0, b=1.0):
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for s, v in zip(nd.inputs, (x, lo, hi, a, b)):
            self.put(s, v)
        return nd.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        nd = self.n("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        self.put(nd.inputs[0], f)
        self.put(nd.inputs[6], a)
        self.put(nd.inputs[7], b)
        return nd.outputs[2]

    def coords(self):
        if self.pos is None:
            self.pos = self.n("ShaderNodeTexCoord").outputs["Object"]
        return self.pos

    def noise(self, scale, detail=4, rough=.55, stretch=None, seed=0.0, dist=0.0):
        mp = self.n("ShaderNodeMapping")
        self.put(mp.inputs["Vector"], self.coords())
        mp.inputs["Location"].default_value = (seed, seed * 1.7, seed * 2.3)
        if stretch:
            mp.inputs["Scale"].default_value = stretch
        nd = self.n("ShaderNodeTexNoise")
        self.put(nd.inputs["Vector"], mp.outputs[0])
        nd.inputs["Scale"].default_value = scale / SCALE
        nd.inputs["Detail"].default_value = detail
        nd.inputs["Roughness"].default_value = rough
        nd.inputs["Distortion"].default_value = dist
        return nd.outputs[0]

    def ao(self, dist, inside=False, samples=12):
        nd = self.n("ShaderNodeAmbientOcclusion", samples=samples, inside=inside)
        nd.inputs["Distance"].default_value = dist * SCALE
        return nd.outputs["AO"]

    def scratches(self, seed=0.0, density=.5):
        """Sparse fine lines in two directions."""
        out = None
        for k, st in enumerate(((1, 9, 1.5), (8, 1, 2.2))):
            a = self.noise(7, 2, .4, stretch=st, seed=seed + 3.1 * k, dist=.25)
            line = self.step(self.math("ABSOLUTE", self.sub(a, .5)), .0, .012, 1, 0)
            where = self.step(self.noise(1.7, 2, seed=seed + 9 + k), .60 - .1 * density, .70)
            s = self.mul(line, where)
            out = s if out is None else self.math("MAXIMUM", out, s)
        return out

    def finish(self, color, rough, metal, height=0.0, emis=0.0, wear=0.0, bevel=.006,
               emis_color=None, coat=0.0):
        outs = {}
        for name, v in (("color", color),):
            nd = self.n("ShaderNodeMix", data_type="RGBA", name="OUT_color")
            nd.inputs[0].default_value = 0
            self.put(nd.inputs[6], v)
            outs[name] = nd.outputs[2]
        for name, v in (("rough", rough), ("metal", metal), ("height", height), ("emis", emis),
                        ("wear", wear)):
            nd = self.n("ShaderNodeMath", operation="ADD", name="OUT_" + name)
            nd.inputs[1].default_value = 0
            self.put(nd.inputs[0], v)
            outs[name] = nd.outputs[0]
        bs = self.n("ShaderNodeBsdfPrincipled", name="BSDF")
        self.put(bs.inputs["Base Color"], outs["color"])
        self.put(bs.inputs["Roughness"], outs["rough"])
        self.put(bs.inputs["Metallic"], outs["metal"])
        bs.inputs["Coat Weight"].default_value = coat
        bs.inputs["Coat Roughness"].default_value = .25
        bump = self.n("ShaderNodeBump", name="BUMP")
        bump.inputs["Strength"].default_value = 1
        bump.inputs["Distance"].default_value = 1
        self.put(bump.inputs["Height"], outs["height"])
        if bevel:
            bv = self.n("ShaderNodeBevel", samples=8)
            bv.inputs["Radius"].default_value = bevel * SCALE
            self.put(bump.inputs["Normal"], bv.outputs[0])
        self.put(bs.inputs["Normal"], bump.outputs[0])
        if emis_color:
            self.put(bs.inputs["Emission Color"], emis_color)
            self.put(bs.inputs["Emission Strength"], self.mul(outs["emis"], 1.6))
        out = self.n("ShaderNodeOutputMaterial", name="OUT")
        self.put(out.inputs[0], bs.outputs[0])


def _inlay(g, inset=.050, width=.0045):
    """Line that follows the plate border at a fixed inset; 0 on everything that is no plate."""
    a = g.n("ShaderNodeAttribute", attribute_name="plate").outputs["Vector"]
    s = g.n("ShaderNodeAttribute", attribute_name="psize").outputs["Vector"]
    xy = g.n("ShaderNodeSeparateXYZ")
    wh = g.n("ShaderNodeSeparateXYZ")
    g.put(xy.inputs[0], a)
    g.put(wh.inputs[0], s)
    x, y, w, h = xy.outputs[0], xy.outputs[1], wh.outputs[0], wh.outputs[1]
    dx = g.math("MINIMUM", x, g.sub(w, x))
    dy = g.math("MINIMUM", y, g.sub(h, y))
    d = g.math("MINIMUM", dx, dy)
    line = g.step(g.math("ABSOLUTE", g.sub(d, inset * SCALE)), width * .55 * SCALE, width * SCALE, 1, 0)
    big = g.math("MULTIPLY", g.math("GREATER_THAN", w, .17 * SCALE), g.math("GREATER_THAN", h, .17 * SCALE))
    return g.mul(line, big)


def _edges(g, width=.011):
    """Convex edge mask 0..1 (chips and bright wear) and cavity mask 0..1 (dirt)."""
    convex = g.step(g.ao(width, inside=True), .55, .98, 1, 0)
    cavity = g.step(g.ao(.10), .35, .95, 1, 0)
    return convex, cavity


def painted(m, c1, c2, chip="#4a3a2c", rough=.42, dirt="#3a2c1e", wear=1.0, inlay=True):
    """Enamelled armour: two tones, chipped edges, grime in the recesses, rust runs."""
    g = G(m)
    convex, cavity = _edges(g)
    big = g.noise(1.3, 5, seed=1)
    fine = g.noise(26, 5, .65, seed=4)
    runs = g.step(g.noise(6, 4, stretch=(1, 1, .09), seed=7), .52, .80)
    col = g.mix(g.step(big, .35, .68), srgb(c1), srgb(c2))
    col = g.mix(g.mul(runs, .20), col, srgb(dirt))
    col = g.mix(g.mul(g.step(fine, .50, .75), .10), col, srgb(dirt))
    dirtm = g.mul(cavity, g.step(g.add(g.mul(fine, .5), g.mul(big, .5)), .25, .6, .45, 1))
    col = g.mix(g.mul(dirtm, .78), col, srgb(dirt))
    k = CHIPS * wear
    chipn = g.add(g.mul(convex, .62), g.mul(g.noise(11, 6, .7, seed=12), .75))
    chips = g.step(chipn, .98 - .08 * k, 1.02 - .08 * k)
    spots = g.step(g.noise(15, 4, .6, seed=21), .745 - .02 * k, .765 - .02 * k)
    chips = g.math("MAXIMUM", chips, spots)
    scr = g.mul(g.scratches(3, .5 * k), .75)
    col = g.mix(scr, col, g.mix(.5, srgb(c1), srgb(chip)))
    col = g.mix(chips, col, g.mix(g.step(fine, .4, .6), srgb(chip), srgb("#7a6a58")))
    ro = g.add(rough - .07, g.mul(fine, .16))
    ro = g.add(ro, g.mul(dirtm, .28))
    ro = g.math("MINIMUM", g.add(ro, g.mul(chips, .10)), .95)
    metal = g.mul(chips, .75)
    emis = 0.0
    if inlay:
        line = g.mul(_inlay(g), g.step(g.noise(5, 4, seed=40), .30, .36))
        col = g.mix(line, col, g.mix(g.step(fine, .35, .65), srgb("#c68d38"), srgb("#8a5d24")))
        ro = g.mix(line, ro, .36)
        metal = g.math("MAXIMUM", metal, line)
        emis = g.mul(line, .5)
    h = g.add(g.mul(chips, -.0012), g.mul(scr, -.0006))
    if inlay:
        h = g.add(h, g.mul(line, -.0012))
    h = g.add(h, g.mul(g.noise(60, 2, seed=5), .00035))
    wearm = g.step(g.add(g.mul(convex, .55), g.mul(g.noise(7, 6, .7, seed=31), .85)), .38, .95)
    g.finish(col, ro, metal, h, emis, wearm, coat=.25)


def metal(m, base, dark, bright, r=(.28, .55), edge=.8, bump=.0004, patina=None, grime="#1c130b"):
    """Bare metal: tarnish clouds, polished edges, dirt in the recesses."""
    g = G(m)
    convex, cavity = _edges(g, .014)
    big = g.noise(3.0, 5, seed=2)
    fine = g.noise(32, 5, .65, seed=6)
    tar = g.step(g.add(g.mul(big, .7), g.mul(fine, .3)), .38, .66)
    col = g.mix(tar, srgb(base), srgb(dark))
    col = g.mix(g.mul(convex, edge), col, srgb(bright))
    if patina:
        pm = g.mul(cavity, g.step(big, .42, .62))
        col = g.mix(g.mul(pm, .55), col, srgb(patina))
    dm = g.mul(cavity, .8)
    col = g.mix(dm, col, srgb(grime))
    scr = g.mul(g.scratches(14, .6), .5)
    col = g.mix(scr, col, srgb(bright))
    ro = g.step(g.add(g.mul(tar, .6), g.mul(fine, .4)), .1, .9, r[0], r[1])
    ro = g.sub(ro, g.mul(convex, .08))
    ro = g.math("MINIMUM", g.add(ro, g.mul(dm, .35)), .95)
    mt = g.sub(1.0, g.mul(dm, .45))
    h = g.add(g.mul(fine, bump), g.mul(scr, -.0005))
    wearm = g.step(g.add(g.mul(convex, .5), g.mul(g.noise(7, 6, .7, seed=33), .8)), .45, 1.0)
    g.finish(col, ro, mt, h, 0, g.mul(wearm, .7))


def crystal(m, deep, light, core="#eaffff"):
    """Aether crystal: inner clouds and facet veins; the whole surface is in the glow mask."""
    g = G(m)
    a = g.noise(7, 4, seed=3, dist=.8)
    vein = g.step(g.math("ABSOLUTE", g.sub(g.noise(4, 3, seed=8, dist=.5), .5)), 0, .03, 1, 0)
    col = g.mix(g.step(a, .3, .72), srgb(deep), srgb(light))
    col = g.mix(g.mul(vein, .35), col, srgb(core))
    convex = g.step(g.ao(.03, inside=True), .4, .95, 1, 0)
    col = g.mix(g.mul(convex, .55), col, srgb(core))
    g.finish(col, .09, 0.0, 0.0, 1.0, 0.0, bevel=.003, emis_color=col)


def glow(m, c, v=1.0):
    g = G(m)
    g.finish(srgb(c), .3, 0.0, 0.0, v, 0.0, bevel=0, emis_color=srgb(c))


def filigree(m):
    """Gold inlay. Mask value .5 lets the shader light it only for the gold rarity."""
    g = G(m)
    convex, cavity = _edges(g, .01)
    col = g.mix(g.step(g.noise(5, 4, seed=2), .35, .7), srgb("#d9a441"), srgb("#a8742a"))
    col = g.mix(g.mul(convex, .7), col, srgb("#ffe0a0"))
    col = g.mix(g.mul(cavity, .7), col, srgb("#2a1a0a"))
    g.finish(col, .34, 1.0, 0.0, .5, g.mul(convex, .5), bevel=.003)


def soft(m, c1, c2, rough=.75, scale=30, bump=.0015, worn="#8a6a48", edge=.5):
    """Leather and rubber."""
    g = G(m)
    convex, cavity = _edges(g, .012)
    fine = g.noise(scale, 6, .7, seed=3)
    col = g.mix(g.step(g.noise(3, 4, seed=9), .3, .7), srgb(c1), srgb(c2))
    col = g.mix(g.mul(convex, edge), col, srgb(worn))
    col = g.mix(g.mul(cavity, .7), col, srgb("#0b0806"))
    g.finish(col, g.add(rough - .1, g.mul(fine, .2)), 0.0, g.mul(fine, bump), 0, g.mul(convex, .4))


def cloth(m, c1, c2, thread=260, hem="#c9973f"):
    """Heavy wool: woven bump, long folds of dirt, faded ridges. Uses UV for the weave."""
    g = G(m)
    uv = g.n("ShaderNodeUVMap").outputs[0]
    weave = None
    for d in ("X", "Y"):
        w = g.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction=d)
        g.put(w.inputs["Vector"], uv)
        w.inputs["Scale"].default_value = thread / 6.28
        w.inputs["Distortion"].default_value = .6
        weave = w.outputs[1] if weave is None else g.mul(weave, w.outputs[1])
    big = g.noise(1.6, 5, seed=2)
    fine = g.noise(40, 4, .7, seed=5)
    col = g.mix(g.step(big, .2, .8), srgb(c1), srgb(c2))
    col = g.mix(g.mul(g.step(g.noise(3, 5, stretch=(1, 1, .25), seed=6), .5, .9), .15), col,
                srgb("#1f0808"))
    col = g.mix(g.mul(weave, .16), col, srgb("#c8685a"))
    col = g.mix(g.mul(g.step(fine, .55, .8), .18), col, srgb("#2b0d0c"))
    wearm = g.step(g.noise(6, 6, .7, seed=8), .45, .8)
    g.finish(col, g.add(.78, g.mul(fine, .14)), 0.0, g.mul(weave, .0009), 0, wearm, bevel=0)


LIB = {
    "ivory": lambda m: painted(m, "#d8cfbd", "#bdb19c"),
    "ivory2": lambda m: painted(m, "#b9ad99", "#9a8f7d"),
    "gold": lambda m: metal(m, "#c98f3a", "#7f5420", "#ffd98c", (.26, .5)),
    "brass": lambda m: metal(m, "#b98434", "#6e4a1c", "#f3cb7c", (.24, .46)),
    "copper": lambda m: metal(m, "#b8613c", "#70331d", "#f0a983", (.24, .5), patina="#3f8f7d"),
    "dark": lambda m: metal(m, "#2b2c30", "#1a1a1d", "#85858a", (.38, .62), edge=.55),
    "steel": lambda m: metal(m, "#a9aaa8", "#77787a", "#f0f0ee", (.18, .42)),
    "gun": lambda m: metal(m, "#4a4742", "#2e2b28", "#a39c8e", (.36, .6), edge=.6),
    "crystal": lambda m: crystal(m, "#0784ad", "#22cfe2"),
    "crystal_red": lambda m: crystal(m, "#8a0a10", "#ff3b30", "#ffd0c0"),
    "crystal_amber": lambda m: crystal(m, "#a8500a", "#ffb340", "#fff0c8"),
    "glow": lambda m: glow(m, "#4ff0ee"),
    "glow_red": lambda m: glow(m, "#ff2a18"),
    "glow_gold": lambda m: glow(m, "#ffb52e"),
    "heat": lambda m: glow(m, "#ff8a2a", .8),
    "filigree": filigree,
    "rubber": lambda m: soft(m, "#17171a", "#0e0e10", .7, 30, .0008, "#3c3a38", .35),
    "leather": lambda m: soft(m, "#4a2d1c", "#2c1a10", .68),
    "iron": lambda m: painted(m, "#45433f", "#34322f", chip="#8c8375", rough=.5, dirt="#17120d"),
    "crimson": lambda m: painted(m, "#6e1c1f", "#4b1114", chip="#77706a", rough=.46,
                                 dirt="#1a0b0a"),
    "navy": lambda m: painted(m, "#1d2740", "#141b2e", chip="#8f8a80", rough=.36, dirt="#0a0b10",
                              wear=.6),
    "green": lambda m: painted(m, "#1f4a38", "#16372a", chip="#6b5a3c", rough=.45),
    "cloth_red": lambda m: cloth(m, "#6d1a1c", "#4c1012"),
    "cloth_dark": lambda m: cloth(m, "#2b1a22", "#170e14"),
    "bone": lambda m: soft(m, "#cdbfa2", "#a8987a", .5, 24, .0008, "#e6dcc4", .4),
    "fur": lambda m: soft(m, "#4a4038", "#2c2621", .85, 60, .002, "#7a6c5c", .15),
}


def plain(name):
    """Empty material for surfaces that only the engine shades (environment)."""
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def get(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    if name in LIB:
        LIB[name](m)
    else:                          # no Blender look written yet: plain colours from the palette
        from .palette import SURFACES
        m.use_nodes = True
        painted(m, *SURFACES.get(name, (0, 0, "#808080", "#606060"))[2:4])
    m.diffuse_color = {"ivory": (.75, .70, .6, 1), "gold": (.75, .48, .15, 1),
                       "dark": (.06, .06, .07, 1), "copper": (.6, .25, .13, 1),
                       "brass": (.6, .4, .12, 1), "crystal": (.1, .8, .9, 1),
                       "glow": (.2, 1, 1, 1)}.get(name, (.4, .4, .4, 1))
    return m
