"""The tables of surface looks, shared by Blender previews and the Godot shaders.

SURFACES belongs to machines (mech_part.gdshader), ENV to rocks, ruins, wood and ground (env_part.gdshader).

`python3 blender/lib/aegis/palette.py` writes game/assets/shaders/aegis_palette.gdshaderinc
and env_palette.gdshaderinc from them.
Row: id, kind, colour 1, colour 2, edge/chip colour, dirt colour, (roughness lo, hi), metallic,
     edge strength, glow (0 none, 1 crystal, 2 filigree, 3 eye, 4 heat, 5 coals), detail layer
Detail layers: 0 enamel, 1 metal, 2 leather and rubber, 3 cloth, 4 wood (grain along U, so along the longer
side of a box face; lay boards out accordingly).
"""
import os

K = {"paint": 0, "metal": 1, "soft": 2, "cloth": 3, "glow": 4}

SURFACES = {
    # name: (id, kind, c1, c2, edge, dirt, (r0, r1), metallic, edge gain, glow, layer)
    "ivory":     (0, "paint", "#e4ddd0", "#c6bcab", "#6a5a48", "#3a2c1e", (.26, .52), .70, 1.0, 0, 0),
    "ivory2":    (1, "paint", "#c4bbab", "#a39a89", "#6a5a48", "#33271b", (.30, .56), .70, 1.0, 0, 0),
    "gold":      (2, "metal", "#c6a468", "#8c6a3c", "#e9d3a0", "#1c130b", (.18, .50), 1, .80, 0, 1),
    "brass":     (3, "metal", "#b08f58", "#6c5232", "#dcc593", "#1c130b", (.20, .54), 1, .80, 0, 1),
    "copper":    (4, "metal", "#b27a62", "#6b4031", "#e3b49c", "#1d2a25", (.20, .54), 1, .80, 0, 1),
    "dark":      (5, "metal", "#2b2c30", "#1a1a1d", "#85858a", "#0d0b09", (.38, .62), 1, .55, 0, 1),
    "steel":     (6, "metal", "#a9aaa8", "#77787a", "#f0f0ee", "#1c1812", (.16, .48), 1, .80, 0, 1),
    "gun":       (7, "metal", "#4a4742", "#2e2b28", "#a39c8e", "#0f0d0a", (.36, .60), 1, .60, 0, 1),
    "crystal":   (8, "glow", "#0784ad", "#22cfe2", "#eaffff", "#04536e", (.08, .12), 0, .55, 1, 1),
    "crystal_red": (9, "glow", "#8a0a10", "#ff3b30", "#ffd0c0", "#4a0508", (.08, .12), 0, .55, 1, 1),
    "crystal_amber": (10, "glow", "#a8500a", "#ffb340", "#fff0c8", "#5a2a04", (.08, .12), 0, .55, 1, 1),
    "glow":      (11, "glow", "#4ff0ee", "#4ff0ee", "#eaffff", "#4ff0ee", (.30, .30), 0, 0, 3, 1),
    "glow_red":  (12, "glow", "#ff2a18", "#ff2a18", "#ffd0c0", "#ff2a18", (.30, .30), 0, 0, 3, 1),
    "glow_gold": (13, "glow", "#ffb52e", "#ffb52e", "#fff0c8", "#ffb52e", (.30, .30), 0, 0, 3, 1),
    "heat":      (14, "glow", "#ff8a2a", "#ff8a2a", "#ffd9a0", "#ff8a2a", (.60, .60), 0, 0, 4, 1),
    "filigree":  (15, "metal", "#cfb074", "#98763f", "#ecd8a8", "#2a1a0a", (.20, .46), 1, .70, 2, 1),
    "rubber":    (16, "soft", "#17171a", "#0e0e10", "#3c3a38", "#060505", (.60, .80), 0, .35, 0, 2),
    "leather":   (17, "soft", "#4a2d1c", "#2c1a10", "#8a6a48", "#0b0806", (.56, .80), 0, .50, 0, 2),
    "iron":      (18, "paint", "#45433f", "#34322f", "#8c8375", "#17120d", (.42, .66), 0, 1.0, 0, 0),
    "crimson":   (19, "paint", "#6e1c1f", "#4b1114", "#77706a", "#1a0b0a", (.38, .62), 0, 1.0, 0, 0),
    "navy":      (20, "paint", "#1d2740", "#141b2e", "#8f8a80", "#0a0b10", (.28, .50), 0, .60, 0, 0),
    "green":     (21, "paint", "#1f4a38", "#16372a", "#6b5a3c", "#0b1410", (.36, .60), 0, .90, 0, 0),
    "cloth_red": (22, "cloth", "#6d1a1c", "#4c1012", "#8a3a34", "#1f0808", (.72, .90), 0, .10, 0, 3),
    "cloth_dark": (23, "cloth", "#2b1a22", "#170e14", "#4a3440", "#0a0608", (.72, .90), 0, .10, 0, 3),
    "canvas":    (24, "cloth", "#c9b795", "#a8946f", "#e0d2b4", "#4a3a24", (.78, .92), 0, .10, 0, 3),
    "wood":      (25, "soft", "#6b5240", "#46352a", "#8d7660", "#17110c", (.46, .82), 0, .60, 0, 4),
    "bone":      (26, "soft", "#cdbfa2", "#a8987a", "#e6dcc4", "#3c2f20", (.42, .62), 0, .50, 0, 2),
    "fur":       (27, "cloth", "#4a4038", "#2c2621", "#7a6c5c", "#14100d", (.80, .95), 0, .10, 0, 3),
    "glass":     (28, "glow", "#e8b25a", "#ffcf7a", "#fff0c8", "#7a4a14", (.06, .14), 0, .30, 3, 1),
    "rust":      (29, "paint", "#6b3a22", "#4a2616", "#8a6a50", "#1c0f08", (.70, .92), 0, .80, 0, 0),
    "envelope":  (30, "cloth", "#e6cba2", "#c9a67a", "#f2dfc0", "#6f4f39", (.62, .82), 0, .10, 0, 3),   # airship hull
    "lacquer":   (31, "paint", "#181c2e", "#0e111d", "#a08a62", "#07070b", (.14, .36), .30, .55, 0, 0),   # Blue Rapier
    "bristle":   (32, "soft", "#4f4337", "#281f1a", "#94846d", "#0c0907", (.58, .86), 0, .75, 0, 4),   # animals: hair along U, COLOR.g = pale tips
    "hide":      (33, "soft", "#4b3f39", "#2b2320", "#7d6b5f", "#0c0908", (.42, .74), 0, .40, 0, 2),   # bare skin
    "mud":       (34, "soft", "#6a5a46", "#473a2b", "#8f7f67", "#1a130d", (.80, .97), 0, .40, 0, 2),   # dried mud
    "pane":      (35, "glow", "#40301d", "#4c3a24", "#a58452", "#1c130b", (.05, .16), 0, .30, 3, 1),   # old window glass, room behind it lit by lamps
    "daylight":  (36, "glow", "#8c949a", "#b9b3a4", "#e8e4d8", "#4a4a48", (.05, .16), 0, .30, 3, 1),   # window glass seen from inside, cloudy day
    "oxide":     (37, "paint", "#57292b", "#391a1c", "#8a7f76", "#140c0a", (.46, .76), .10, 1.25, 0, 0),   # Crimson Claw: old red lead
    "cloth_wine": (38, "cloth", "#42191d", "#240d11", "#6a3c3a", "#0e0506", (.78, .95), 0, .10, 0, 3),   # Crimson Claw: cape
    "old_iron":  (39, "soft", "#423c37", "#54301f", "#8b7f70", "#140c08", (.52, .88), .25, .55, 0, 2),   # pitted iron, half rusted
    "enamel":    (40, "paint", "#19352a", "#10231b", "#7d6a48", "#0a0f0c", (.28, .58), 0, 1.0, 0, 0),   # aged machine enamel, bottle green
    "coal":      (41, "glow", "#ff6a1c", "#3a0a04", "#ffd9a0", "#120806", (.80, .95), 0, 0, 5, 1),   # bed of coals: black crust, glowing cracks (kind glow 5)
    "mail":      (42, "metal", "#55514b", "#35302b", "#b9b2a4", "#100d0a", (.34, .60), 1, .60, 0, 3),   # chain mail: metal with the weave of the cloth layer
    "temper":    (43, "metal", "#8a6a4a", "#4b3f63", "#9db4cf", "#120c10", (.20, .48), 1, .85, 0, 1),   # steel with heat colours, straw to violet: where Aether light leaves a machine
    "oxblood":   (44, "cloth", "#390c0c", "#1f0707", "#4c211d", "#0a0504", (.84, .97), 0, .10, 0, 3),   # iron soldiers: dark, fine weave (grain in mech_part.gdshader)
    "harness":   (45, "soft", "#291a12", "#180f0a", "#523b28", "#080504", (.58, .78), 0, .45, 0, 2),   # smooth dark strap leather, fine grain
    "old_plate": (46, "paint", "#35322f", "#3a2a22", "#857868", "#120b08", (.54, .86), .30, 1.0, 0, 0),   # iron soldiers: scorched plate, rust in the chips, no pitting
    "bronze":    (47, "metal", "#86613a", "#5c4429", "#dcb878", "#304a3f", (.26, .58), 1, .95, 0, 1),   # old gun bronze, verdigris in the recesses
    "ochre":     (48, "soft", "#946a1c", "#4e3a16", "#9a8f80", "#1a120a", (.52, .84), 0, .55, 0, 1),   # worn warning paint of the enemy army, no rarity rim
    "oak":       (49, "soft", "#4e3e30", "#30251c", "#8a765c", "#130e09", (.52, .88), 0, .65, 0, 4),   # dark, smoked oak of gun carriages (grain along U)
    "scorched":  (50, "soft", "#37322e", "#402b20", "#8b7e6e", "#120b08", (.50, .84), .35, .60, 0, 1),   # old_plate for machines: no rarity rim on large faces
    "saddle":    (51, "soft", "#571614", "#2f0b0a", "#a0614a", "#0d0504", (.34, .62), 0, .70, 0, 2),   # oxblood saddle leather of the cockpit: half gloss, paler where it is rubbed
    "black_iron": (52, "paint", "#2e2c2b", "#1d1c1d", "#9a8f80", "#0d0a08", (.44, .72), .42, 1.0, 0, 0),   # looted boiler plate on the player mechs: fixed colour, tears and scratches like armour
}
COUNT = 53
# Colour areas the player can change (model list 4.7a): 1 primary, 2 secondary, 3 tertiary.
# Only the player material switches recolouring on; enemies use the same ids in fixed colours.
GROUP = {"ivory": 1, "ivory2": 1, "gold": 2, "filigree": 2, "cloth_red": 3}


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def gdshaderinc():
    rows = [None] * COUNT
    for name, r in SURFACES.items():
        rows[r[0]] = (name,) + r
    fill = ("unused", 31, "metal", "#ff00ff", "#ff00ff", "#ff00ff", "#ff00ff", (.5, .5), 0, 0, 0, 1)
    rows = [r or fill for r in rows]

    def vec3(i):
        return ",\n".join("\tvec3(%.4f, %.4f, %.4f)" % linear(r[i]) for r in rows)

    def vec4(fn):
        return ",\n".join("\tvec4(%.3f, %.3f, %.3f, %.3f)" % fn(r) for r in rows)
    out = ["// Generated by blender/lib/aegis/palette.py. Edit the table there, not this file."]
    out += [f"// {r[1] if r[0] == 'unused' else r[1]:2} {r[0]}" for r in rows if r[0] != "unused"]
    out += [f"const int SURFACE_COUNT = {COUNT};"]
    for nm, i in (("C1", 3), ("C2", 4), ("CEDGE", 5), ("CDIRT", 6)):
        out.append(f"const vec3 {nm}[{COUNT}] = {{\n{vec3(i)}\n}};")
    out.append(f"// roughness low, roughness high, metallic, edge strength\nconst vec4 PHYS[{COUNT}] = {{\n"
               + vec4(lambda r: (r[7][0], r[7][1], r[8], r[9])) + "\n};")
    out.append(f"// kind (0 paint, 1 metal, 2 soft, 3 cloth, 4 glow), glow type, detail layer, colour group\n"
               f"const vec4 KIND[{COUNT}] = {{\n" + vec4(lambda r: (K[r[2]], r[10], r[11], GROUP.get(r[0], 0))) + "\n};")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- environment
# Texture layers in the order of SurfaceLibrary.ENV_LAYERS: (recipe, size of one tile in metres).
ENV_LAYERS = [("env_cliff", 4.0), ("env_limestone", 2.5), ("env_ashlar", 4.0), ("env_rooftile", 2.0),
              ("env_plaster", 3.0), ("env_planks", 2.0), ("env_bark", 1.2), ("env_moss", 2.0),
              ("env_soil", 3.0), ("env_rubble", 2.5), ("env_marble", 2.5)]
TRI, FLAT = 1, 0     # triplanar in object space, or the UV of the model (metres)
ENV = {
    # name: (id, layer, mapping, tile size factor, colour, recolour 0..1, rough offset, metallic,
    #        normal depth, edge wear, moss, dirt, tone steps between pieces)
    "rock":      (0, 0, TRI, 1.25, "#dfe4ea", 0, 0, 0, .8, .25, 1.0, .5, .10),
    "rock_wet":  (1, 0, TRI, .7, "#d4d1cb", 0, -.12, 0, .8, .25, .30, .5, .22),
    "limestone": (2, 1, TRI, 1.0, "#eee9e0", 0, 0, 0, .65, .35, .75, .8, .36),
    "core":      (3, 9, TRI, .8, "#f2ece0", 0, 0, 0, 1.0, .20, .62, .8, .20),
    "ashlar":    (4, 2, FLAT, 1.0, "#eee9e0", 0, 0, 0, 1.0, .30, .75, .8, .0),
    "roof":      (5, 3, FLAT, 1.0, "#ffffff", 0, 0, 0, 1.0, .30, .55, .8, .34),
    "plaster":   (6, 4, FLAT, 1.0, "#ffffff", 0, 0, 0, 1.0, .30, .35, .9, .06),
    "planks":    (7, 5, FLAT, 1.0, "#ffffff", 0, 0, 0, 1.0, .35, .30, .8, .40),
    "timber":    (8, 5, FLAT, 1.0, "#bcaa98", 0, 0, 0, .9, .45, .30, .9, .34),
    "bark":      (9, 6, FLAT, 1.0, "#dcdedc", 0, 0, 0, 1.0, .20, .45, .7, .10),
    "turf":      (10, 7, TRI, 1.0, "#ffffff", 0, 0, 0, 1.0, .0, .0, .3, .08),
    "soil":      (11, 8, TRI, 1.0, "#ffffff", 0, 0, 0, 1.0, .10, .6, .3, .10),
    "brass":     (12, 1, TRI, .5, "#a8783a", 1, -.38, 1, .5, .90, .10, 1.0, .10),
    "iron":      (13, 1, TRI, .5, "#4a423b", 1, -.12, .7, .7, .50, .10, .8, .16),
    "canvas":    (14, 1, FLAT, .9, "#a89c86", 1, .05, 0, .30, .20, .15, .9, .14),
    "deadwood":  (15, 5, FLAT, 1.3, "#d8d6d2", 0, .03, 0, 1.0, .30, .40, .6, .12),
    "char":      (16, 5, FLAT, 1.0, "#1c1917", 1, .05, 0, 1.2, .25, .05, .3, .20),
    "terracotta": (17, 1, TRI, .7, "#7f5646", 1, 0, 0, .6, .30, .45, .9, .40),
    "straw":     (18, 5, FLAT, .6, "#a8935a", 1, .08, 0, 1.1, .20, .35, .7, .16),
    "plaster_red": (19, 4, FLAT, 1.0, "#a86a4e", 1, 0, 0, 1.0, .30, .35, .9, .06),
    "ember":     (20, 8, TRI, .5, "#2a2624", 1, .05, 0, 1.0, .10, .0, .2, .10),
    "gravel":    (23, 8, TRI, .6, "#77797a", .6, 0, 0, 1.0, .10, .40, .25, .06),
    "mortar":    (25, 1, TRI, .45, "#cfc6b8", 0, .04, 0, 1.0, .0, .45, .45, .0),
    "scree":     (24, 0, TRI, .8, "#d3d7db", 0, 0, 0, .8, .20, .42, .35, .22),
    "cloth":     (21, 4, FLAT, .6, "#6e2a22", 1, .05, 0, .3, .20, .05, .8, .12),
    # foundry brick: the ashlar courses at a quarter of their size; tone steps stay below .11 so that courses line up
    "brick":     (22, 2, FLAT, .28, "#a4583c", 1, .02, 0, .9, .45, .12, .9, .09),
    # Mission 3 sky fortress: dark blue-grey ashlar slabs of the deck (ashlar courses at full size)
    "slate":     (26, 2, FLAT, 1.0, "#6b7079", 1, -.04, 0, 1.0, .42, .18, .72, .12),
    # duel court floor (M3-ARENA): ivory marble, polish worn dull so that attack warnings stay readable; veins from the env_marble tile; tone steps move each slab
    "marble":    (27, 10, FLAT, 1.0, "#ffffff", 0, .18, 0, .30, .16, .0, .42, .13),
}


def surface_id(name, env=None):
    """Id for COLOR.b. env None: look in the machine table first, as every mech does."""
    if env is None:
        env = name not in SURFACES
    return (ENV if env else SURFACES)[name][0]


def env_gdshaderinc():
    fill = ("unused", 31, 0, TRI, 1, "#ff00ff", 1, 0, 0, 1, 0, 0, 0, 0)
    rows = [fill] * COUNT
    for name, r in ENV.items():
        assert rows[r[0]] is fill, f"id {r[0]} used twice"
        rows[r[0]] = (name,) + r

    def vec4(fn):
        return ",\n".join("\tvec4(%.4f, %.4f, %.4f, %.4f)" % fn(r) for r in rows)
    out = ["// Generated by blender/lib/aegis/palette.py. Edit the table ENV there, not this file."]
    out += [f"// {r[1]:2} {r[0]}" for r in rows if r[0] != "unused"]
    out += [f"const int ENV_COUNT = {COUNT};", f"const int ENV_LAYER_COUNT = {len(ENV_LAYERS)};"]
    out += [f"const float LAYER_{n[4:].upper()} = {i}.0;" for i, (n, _) in enumerate(ENV_LAYERS)]
    out += [f"const float SIZE_{n[4:].upper()} = {m};" for n, m in ENV_LAYERS]
    for head, nm, fn in (
            ("colour (linear), 1 = replaces the colour of the texture", "ETINT", lambda r: (*linear(r[5]), r[6])),
            ("layer, triplanar, tiles per metre, normal depth", "EMAP",
             lambda r: (r[2], r[3], 1 / (ENV_LAYERS[r[2]][1] * r[4]), r[9])),
            ("roughness offset, metallic, edge wear, tone steps", "EPHYS", lambda r: (r[7], r[8], r[10], r[13])),
            ("moss, dirt, share of a second, 4.3 times larger sample against tiling", "EGROW",
             lambda r: (r[11], r[12], {"rock": .42, "turf": .55, "soil": .5, "gravel": .5, "core": .25}.get(r[0], 0), 0))):
        out.append(f"// {head}\nconst vec4 {nm}[{COUNT}] = {{\n{vec4(fn)}\n}};")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    for name, text in (("aegis_palette", gdshaderinc()), ("env_palette", env_gdshaderinc())):
        p = os.path.join(root, "game", "assets", "shaders", name + ".gdshaderinc")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(text)
        print(p)