# AEGIS — The Thirteenth Strike
## Game Design Document v0.3

**Genre**: Mech Action / Musou Hybrid  
**Engine**: GodotN 4.9.0-dev (fork: [github.com/Noa3/Godot-Noa](https://github.com/Noa3/Godot-Noa))  
**Repo**: [github.com/Noa3/AsmonGameJam](https://github.com/Noa3/AsmonGameJam)  
**Target platforms**: Windows, Linux  
**Players**: 1 (3-player co-op stretch goal)  
**Text languages**: English, German, French, Spanish · **Voice language**: English only  
**Size limits**: release ZIP ≤ 512 MB · exported game folder ≤ 2,024 MB · no other limits (§14.6)  
**Minimum playtime**: 30 min at full quality  
**Target FPS**: 50 (baseline); quality scales up at higher frame-rate budgets  
**Version date**: 2027-01-01 (v0.3: size limits, art style, special enemies, world structure)  
**Marking**: *(proposal)* = suggested, not yet confirmed by Noa3  

---

## 1. Goal

A third-person mech action game where a female pilot controls one of three distinct mech suits —
Klinge (5 m), Falke (7 m), or Bastion (9 m) — flying through a magical-steampunk world circa 1700
to shatter enemy armies in fluid, speed-focused combat and forge a progressively stronger suit
from captured enemy parts.

---

## 2. Setting & Tone

**World**: Magitech meets alternate Earth ~1700. A coalition of flying islands and steam-powered
kingdoms faces an industrializing empire. The palette is warm: terracotta, aged brass, ivory
limestone, blue aether crystal. No gothic darkness — think Escaflowne meets Skies of Arcadia.

**Visual contract** — only people are anime, everything else is realistic:
- Characters, NPCs and players: 3D anime-style, cel-shaded.
- Mechs, enemies, creatures and environments: 3D, realistic PBR
  (see `art/concept/gameplay-flight.png`).

**Player character**: Female pilot — codename *Kite* (see `art/characters/pilot-kite.png`).
Blue-black bob, red bomber jacket, visor headset, turquoise aether crystal pendant.
She pilots all three mechs via a shared Æther-core; every playthrough is the same person in a
different suit.

**World scale** (from `art/concept/scale-reference-airship.png`):
- Human soldier: 1.80 m
- Klinge: 5 m — agile, parry-focused
- Falke: 7 m — hook/winch, spear
- Bastion: 9 m — siege shield, hammer
- Airship hangar door: 8 m → Bastion (9 m) does not fit; it boards through a rear cargo bay *(proposal)*
- Schwerlastluftschiff: 90 m long, 30 m tall — the player's mobile base

---

## 3. Design Pillars

1. **Speed First** — Every mech moves faster than the enemy expects. Klinge feels like a blade
   through silk; even Bastion is a deliberate, unstoppable freight train. Stopping is the real
   punishment.
2. **Scale as Gameplay** — Height difference between mech and enemies IS the feel.
   5–9 m height is never forgotten. The battlefield is designed around it.
3. **Expressive Suit** — Visual customization and part combinations let players communicate
   identity before touching a button.
4. **Momentum Combat** — Attacks that connect build momentum; momentum enables bigger attacks.
   The musou K.O. counter is motivational fuel, not padding.

---

## 4. Core Loop & Meta Loop

### 4.1 Core loop (~5–10 min per combat zone)
```
Approach at speed (fly/glide) → assess enemy formation → engage (hit large groups,
prioritize commanders) → loot fallen mechs/enemies → continue to next objective
```

### 4.2 Meta loop (~30 min per mission)
```
Airship Workshop (equip/upgrade) → Mission briefing → Drop sequence (FTUE/cinematic)
→ Open traversal + optional encounters → Main objectives (3 zones, each 3 waves)
→ Boss → Post-mission loot → Back to airship → Upgrade/craft
```

### 4.3 Why this loop is strong

| Design principle | How this loop applies it |
|---|---|
| **Variable reward** | Loot drops are random quality (grey/blue/gold tier); mission clear gives guaranteed part |
| **Risk vs reward** | Close-range melee = +30% damage; safe hover = −30% |
| **Flow** | Three mech classes produce different flow states (zone focus / tactical range / zone control) |
| **Systemic design** | Mech class × enemy tier produces real matchup advantages |
| **Replayability** | Three mechs feel genuinely different; one full run per mech = ~3× playable content |

---

## 5. Mech Classes

| | **Klinge** | **Falke** | **Bastion** |
|---|---|---|---|
| Height | 5 m | 7 m | 9 m |
| Role | Duelist | Skirmisher | Siege tank |
| Speed | High | Medium | Low |
| Signature | Parry + counter-strike | Hook/winch pull or self-zip | Tower shield + AP-breaking hammer |
| Weapon | Sword | Spear + chain | Hammer |
| Flight | Long low-altitude glide, tight agile boost | Vertical grapple arc, mid-altitude | Heavy hover, short range |
| Thruster origin | Back + hip | Back + shoulders | Back + chest (low exhaust) |
| Advantage | Swarming light infantry, tight corridors | Mixed-height enemies, vertical terrain | Armored mechs, siege emplacements |
| Disadvantage | Armored targets (no pierce without Special) | Speed enemies at close range | Light fast swarmers |
| Skill floor | **High** | Medium | **Low** |
| Sub-caption | "Parade und Tiefflug" | "Seilwinde und Lanze" | "Turmschild und Hammer" |
| Board airship through | Main door | Main door | Rear cargo bay only |

> All three mechs share the same Æther-core (interchangeable). Before each mission, Kite
> seats the core into her chosen suit in the Workshop. This is the narrative justification for
> playthrough reuse.

### 5.1 HUD per mech (same layout, class-specific values)

```
AP  [====8460===] — Armor Points (health)
    [===THRUST==] — Flight fuel (regens on ground)
    [===MANA====] — Special charge (builds from kills; hidden until first use)
                                K.O.  127    — Running kill counter
Target hex reticle:  SECTOR 07 / VALLEY   — sector label + locked target distance
Weapon slots:  L 08 / R 26 / M 12          — ammo or cooldown per slot
```

---

## 5.2 Modular Visual System

> **Pillar 3 — Expressive Suit** depends entirely on this section.
> Every part equip must visually apply immediately — no transition screen,
> no delay, no invisible change.

### 5.2.1 Scene tree — assembled mech

Each mech class has its own skeleton. Every part is a **skinned mesh** bound to it, with rigid
weights (each vertex follows exactly one bone). A leg or arm part therefore bends at knee or elbow.
Only rigid one-piece items (weapons) use `BoneAttachment3D`.

```
MechRoot  (CharacterBody3D)
├── Skeleton3D                          ← one per mech class
│   ├── MeshInstance3D  Helm            ← mesh + skin swapped on equip
│   ├── MeshInstance3D  Torso
│   ├── MeshInstance3D  L_Shoulder / R_Shoulder
│   ├── MeshInstance3D  L_Arm      / R_Arm
│   ├── MeshInstance3D  L_Leg      / R_Leg
│   └── BoneAttachment3D  Weapon        ← sword / spear / hammer
├── MechAssembler  (Node, script)       ← owns the 8 slots
└── ThrusterFX  (Node3D)                ← back exhaust nozzles
```

### 5.2.2 `MechPartData` resource

Each part in the inventory is one `.tres` file (extends `Resource`):

```gdscript
class_name MechPartData extends Resource

enum SlotType  { HELM, TORSO, L_SHOULDER, R_SHOULDER, L_ARM, R_ARM, L_LEG, R_LEG }
enum MechClass { KLINGE, FALKE, BASTION }
enum Rarity    { GREY, BLUE, GOLD }

@export var part_id:       StringName   # e.g. "klinge_helm_heavy_001"
@export var display_name:  StringName
@export var slot:          SlotType
@export var mech_class:    MechClass
@export var rarity:        Rarity
@export var mesh:          Mesh
@export var skin:          Skin         # bind to the class skeleton
@export var stats:         MechPartStats
@export var lore:          String
```

`MechPartStats` (inner class):

```gdscript
class_name MechPartStats extends Resource
@export var ap_bonus:           int    # flat addition to max AP
@export var thrust_bonus:       float  # flat addition to max THRUST
@export var attack_speed_mult:  float  # 1.0 = no change
@export var damage_type:        int    # bitmask: 1=slash, 2=pierce, 4=crush
@export var weight:             float  # affects glide drag and land shockwave
```

### 5.2.3 `MechAssembler.gd` — live swap (sketch, not yet run)

```gdscript
class_name MechAssembler extends Node

signal part_changed(slot: MechPartData.SlotType, new_part: MechPartData)

@export var skeleton: Skeleton3D
var _meshes: Dictionary = {}    # SlotType -> MeshInstance3D
var _equipped: Dictionary = {}  # SlotType -> MechPartData

func equip(part: MechPartData) -> void:
    var mi: MeshInstance3D = _meshes.get(part.slot)
    if mi == null:
        mi = MeshInstance3D.new()
        skeleton.add_child(mi)
        mi.skeleton = mi.get_path_to(skeleton)
        _meshes[part.slot] = mi
    mi.mesh = part.mesh
    mi.skin = part.skin
    var mat: ShaderMaterial = preload("res://assets/shaders/mech_part.material").duplicate()
    mat.set_shader_parameter("rarity", float(part.rarity))
    mi.material_override = mat
    _equipped[part.slot] = part
    part_changed.emit(part.slot, part)

func get_equipped(slot: MechPartData.SlotType) -> MechPartData:
    return _equipped.get(slot)

func set_wear(ratio: float) -> void:   # called by the health system
    for mi: MeshInstance3D in _meshes.values():
        mi.material_override.set_shader_parameter("wear_ratio", ratio)
```

### 5.2.4 Workshop preview — SubViewport

The Workshop renders the mech into a `SubViewport` next to the slot panel.
**No fade, no transition: the preview updates in the same frame as hover.**

```
WorkshopScreen  (Control)
├── SubViewportContainer  (right half of screen)
│   └── SubViewport  (1024×1024, own world)
│       ├── PreviewMech  (MechAssembler — separate instance from gameplay mech)
│       ├── Camera3D  (turntable: orbits, FOV 35°, 3/4 rear view)
│       └── DirectionalLight3D  (key + fill + rim)
│
└── SlotPanel  (left half)
    └── PartList  (4 entries max, Hick's Law)
```

On hover:
```gdscript
func _on_part_hovered(candidate: MechPartData) -> void:
    _preview_assembler.equip(candidate)          # preview updates immediately

func _on_part_confirmed(candidate: MechPartData) -> void:
    _gameplay_assembler.equip(candidate)         # apply to real mech
    GameState.inventory.mark_equipped(candidate)
    _show_stat_delta(candidate)                  # flash "+240 AP / −0.4 THRUST"

func _on_cancelled(slot: MechPartData.SlotType) -> void:
    _preview_assembler.equip(_gameplay_assembler.get_equipped(slot))
```

### 5.2.5 Blender pipeline — part conventions

> Every part must look coherent next to every other part of the same mech class.
> Follow these rules before export.

**Topology rules**:
- Junction edges (where one part meets another) are **identical edge loops** across all parts of the same slot pair. E.g. every Klinge helm has the same bottom edge loop as every Klinge torso's top — enforced by a shared "connector object" in the master Blender file.
- Armor plates overlap slightly (3–5 mm) at junctions. This hides any alignment error at runtime.
- No n-gons at junction edges; quads only for the 2-ring band around the junction.

**Naming convention**:
```
Blender object:   klinge_helm_default
Export file:      game/assets/parts/klinge/helm/default.glb
Part resource:    game/assets/parts/klinge/helm/default.tres
Thumbnail:        game/assets/parts/klinge/helm/default_thumb.png   (256×256)
```

**Texture pack per part** (4 maps):
| Map | Size | Format | Contents |
|---|---|---|---|
| `_albedo.png` | 1024×1024 | BC7 | Base color, aether crystal emissive mask in alpha |
| `_normal.png` | 1024×1024 | BC5 | Tangent-space normal map |
| `_orm.png` | 512×512 | BC7 | R=AO, G=Roughness, B=Metallic |
| `_wear.png` | 512×512 | BC4 | Wear/damage mask (driven by AP ratio in shader) |

**LOD**: use Godot's automatic mesh LOD at import. Where a silhouette breaks, add a hand-made
low mesh and switch it with `visibility_range`.

**Normal map seam bake**:
- Bake with cage (offset 0.02 m) on the junction ring only
- Shared `connector_object.blend` contains the cage geometry; import it via library link before baking each part

**Export settings** (Blender glTF):
- Export mesh together with the class armature (skin weights); keep "+Y Up" on
- Apply modifiers; no shape keys; include vertex colors (AO bake)
- Animations live with the class skeleton scene, not in the part files

### 5.2.6 Rarity visual differences

| Rarity | Visual change | Shader parameter |
|---|---|---|
| Grey | Default albedo, no emissive | `rarity = 0.0` |
| Blue | Aether crystal slots glow blue, slight rim emissive | `rarity = 1.0` |
| Gold | Ornate gold filigree emissive, stronger clear coat | `rarity = 2.0` |

All three use the same mesh — the shader drives the visual difference:
```glsl
// mech_part.gdshader (simplified)
uniform float rarity : hint_range(0.0, 2.0) = 0.0;
uniform float wear_ratio : hint_range(0.0, 1.0) = 0.0;
// ...
vec3 emissive_color = mix(vec3(0.0), vec3(0.2, 0.6, 1.0), step(0.5, rarity));
emissive_color = mix(emissive_color, vec3(1.0, 0.8, 0.1), step(1.5, rarity));
// wear: darken + expose raw metal underneath
albedo = mix(albedo, raw_metal, wear_ratio * texture(wear_map, uv).r);
```

### 5.2.7 Performance targets per assembled mech *(proposal)*

Targets for holding 50 FPS, not hard limits (RAM and VRAM have none).

| Item | Target |
|---|---|
| Draw calls per mech | ≤ 12 |
| Triangles per assembled Klinge (closest LOD) | ≤ 80 k |

---

## 6. Movement System (Anthem reference)

Back thrusters are the **primary** propulsion source — not just feet/legs.

### 6.1 States

| State | Entry | THRUST cost | Notes |
|---|---|---|---|
| Ground | landing or stand | 0 | Full weapon access |
| Launch | hold Jump | medium | Thrusters fire from back |
| Glide | after launch peak | low | Fast horizontal; spread arms/wings |
| Boost | Sprint while airborne | high | Fast travel mode |
| Hover | release all | none | Slow descent, precision aim |
| Land | ground contact | 0 | Stomp animation + possible shockwave (Bastion) |

### 6.2 Feel targets

| Class | Glide character | Max boost speed (target) |
|---|---|---|
| Klinge | Tight agile raptor, low altitude | 40 m/s |
| Falke | Wide arc, grapple mid-glide | 28 m/s |
| Bastion | Heavy descent arc, lands with shockwave | 18 m/s |

**Input responsiveness**: Input → physics response ≤ 1 frame (use `_physics_process`
pre-tick). Turning while boosting: keep momentum, gently redirect — never instant snap.

### 6.3 Thruster VFX

- Color: amber at idle → turquoise cyan at full boost
- Trail: motion-blur ribbon on high boost; spark shower on landing
- Dynamic point light: radius 3 m, intensity scales with THRUST level
- Audio: continuous loop pitched to THRUST bar level (see §11)

---

## 7. Combat System

Combat is **musou-scale**: dozens to hundreds of enemies on screen at once.
K.O. count is a first-class motivational UI element (see §13).

### 7.1 Attack chains

| Input | Attack | Notes |
|---|---|---|
| L | Light (fast, horizontal, cancellable) | Chains into itself or H |
| R | Heavy (slow, wide AoE arc, armor-piercing) | Cannot cancel into itself |
| M | Special (MANA-consuming, class-unique) | Klinge: parry riposte; Falke: chain pull; Bastion: shield bash |
| Aerial L / Aerial R | Separate aerial combos | Important for Klinge air gameplay |

### 7.2 Enemy tier system

| Tier | Description | Scale | Example |
|---|---|---|---|
| 0 — Mob | Human soldiers, automatons | ~1.8 m | Iron soldiers w/ shield (see `gameplay-combat.png`) |
| 1 — Grunt Mech | Smart small mechs | 2–3 m | Steam war-walker |
| 2 — Elite | Mini-boss behaviour | 3–5 m | Hammer captain |
| 3 — Boss | Unique, multiple phases | 6+ m | Iron Paladin (Mission 1) |

### 7.3 Hit feedback (Instant Feedback — critical for action games)

Every hit triggers **all three** within the same frame:
1. **Visual**: impact spark/flash at contact point
2. **Camera**: micro-shake (0.05 s at intensity × severity)
3. **Audio**: layered hit sound (impact body + spark high + bass thud), pitch ±5 % random

Additional:
- Kill: K.O. counter increment with audio cue, brief AP-particle burst
- Parry success (Klinge): 2-frame time-scale 0.05, white flash, riposte auto-queued
- Boss hit: longer screen shake + unique bass impact

### 7.4 Risk vs reward (core economic principle)

| Engagement range | Damage multiplier | Survival difficulty |
|---|---|---|
| Melee (≤2 m) | ×1.3 | Highest (surrounded) |
| Close range (2–8 m) | ×1.0 | Normal |
| Hover/long range | ×0.7 | Lowest |

### 7.5 Class-specific specials

**Klinge — Parry**:
- 0.20 s parry window on M press (10 physics frames at 50 Hz)
- Successful: 2-frame time-scale 0.05, white flash, riposte auto-queued (×2.0 damage)
- Missed: 0.5 s recovery stagger
- The window is defined in seconds, so it stays 0.20 s at any frame rate

**Falke — Hook/Winch**:
- Raycast on M press (range 40 m)
- Hit terrain: self-zip toward contact point
- Hit enemy < 4 m: pull enemy toward self (grapple)
- Hit enemy ≥ 4 m: self-zip to enemy, auto-follow with aerial L combo

**Bastion — Shield + Hammer**:
- Hold M: raise tower shield, −70% incoming damage, −50% movement, cannot glide
- Heavy R attack: armor-breaking (removes shield buff from enemies, stagger Tier 1+)

---

### 7.6 Special enemies

Two concept designs for special (non-mass) enemies. Height, mission placement and abilities are
**open**; the combat ideas below are *(proposal)*.

| Enemy (working name) | Reference | Look | Combat idea *(proposal)* |
|---|---|---|---|
| **Crimson Claw** | `art/mechs/enemy-elite-crimson-claw.png` | Dark red armor, horned helm, red eyes and chest core, long blade claws, segmented tail with spike, torn cape | Brute: claw flurries, tail strike from range or behind |
| **Blue Rapier** | `art/mechs/enemy-elite-blue-rapier.png` | Slim dark-blue and gold automaton, long-beaked mask, golden eyes, rapier, feathered coat tails | Duelist: lunges, ripostes, tests the player's parry |

### 7.7 Creatures

Wild monsters on the way to the mission objective. They can be fought on foot or skipped by
gliding, and drop parts and crafting materials. Designs are open.

---

## 8. World and Mission 1

### 8.0 World structure

- Wide maps, each built for its mission (no seamless open world).
- Maps are assembled from reusable modules (terrain sets, ruins, bridges, village and fortress
  kits) so missions look like parts of one connected world and install size stays small.
- Travel to the fight: glide and boost, otherwise run.

### Mission 1 — "The Valley of Sword"

**Setting**: River valley, cliffs, waterfall, pine forest, ancient ruins on hillside.
Warm but overcast sky. (Reference: `art/concept/gameplay-flight.png`, label "SECTOR 07 / VALLEY")

### 8.1 Objective flow (estimated times for practiced player)

| Phase | Duration | Description |
|---|---|---|
| Drop (cinematic + player) | 3 min | Airship bay → fall → thrusters → land. Teaches THRUST, glide, boost. |
| Zone A — Valley floor | 8 min | 60 enemies (Tier 0 + 1), 3 waves, advance on K.O. threshold |
| Traverse | 3 min | Glide over river; optional creatures and side camp (secret loot) |
| Zone B — Ruins | 10 min | 80 enemies (Tier 0–2), elites and grunt mechs, 3 waves |
| Boss — Iron Paladin | 8 min | Two-phase boss fight |
| **Total** | **~30 min** ✓ | |

### 8.2 Boss — Iron Paladin (Mission 1, Tier 3)

| Property | Value |
|---|---|
| Height | 6 m (between Klinge and Falke — readable as "just bigger than you") |
| Phase 1 (100–50% AP) | Aggressive assault, shield charge, grapple attempt |
| Phase 2 (< 50% AP) | Shield breaks animation (1 s slowdown moment), berserk fast multi-hit flurry |
| Tell system | **Always** 0.6 s glowing limb before dangerous attack — never skips |
| Teaching purpose | Demonstrates parry, aerial advantage, dodge-cancel to new players |

**Phase transition**: 1 s time-scale 0.05 slowdown, camera pull-back, boss shield shatters into
shrapnel (VFX). This is the "oh shit" moment that defines the first mission's narrative arc.

### 8.3 Level design notes

- **Weenies**: castle ruin visible on hilltop from drop point — draws players toward Zone B
- **Breadcrumbing**: enemy group density increases toward objective markers
- **Optional content**: riverside abandoned camp (1 group Tier 1 enemies, blue-tier loot chest)
- **Environmental storytelling**: war-damaged windmill in Zone A, broken mech hulks in Zone B
  (whose mechs? foreshadowing of the enemy faction's power)

### 8.4 Level layouts (all three missions)

Plans, beat tables, measured movement limits and known problems: [`docs/LEVEL_LAYOUTS.md`](docs/LEVEL_LAYOUTS.md).
Missions 2 and 3 are described in [`docs/MISSIONS.md`](docs/MISSIONS.md).

**Rules for every level** *(proposal)*: on the critical path gaps are at most 25 m and steps at most
8 m, so every mech (Bastion included) passes by holding thrust; longer gaps are class shortcuts; no
fall ends in a dead end; zone gates span the full width.

![Mission 1](docs/levels/mission-1.svg)
![Mission 2](docs/levels/mission-2.svg)
![Mission 3](docs/levels/mission-3.svg)

---

## 9. FTUE / Intro Sequence

**Principle**: Player understands their mech BEFORE first combat — no text wall tutorial.

### 9.1 Sequence

| Step | What happens | Skill taught |
|---|---|---|
| 1 | Main Menu inside airship hangar. Three mechs visible behind UI. | First impression, scale |
| 2 | Walk to each mech, camera circles (character select) | Affordance: size = role |
| 3 | "Start Mission" → cutscene: Kite boards, hatch closes | Narrative investment |
| 4 | Bay doors open, mech falls. Prompt: "Hold THRUST". Player must actively glide to dodge cannon fire. | Thrust, glide, dodge |
| 5 | Cinematic hard landing. First enemy group approaches slowly. Prompt: "LIGHT ATTACK" | Basic combat |
| 6 | First 90 seconds: enemies approach but don't attack aggressively (let player experiment) | Combat rhythm |

**Loading masking**: assets for the save state load in the background behind the main menu;
the boarding cutscene (step 3) hides whatever is still missing.
**Progressive disclosure**: MANA bar is hidden until the first time MANA is consumed.
**Teach by doing**: No text at step 4 — first instinct is to hit THRUST when falling; the prompt
only appears if the player hasn't pressed anything after 2 s.

---

## 10. Upgrade & Craft System (Workshop)

Triggered from the airship between missions.

### 10.1 Mech part slots

Each mech has **8 visual/stat slots**: Helm, Torso, Left Shoulder, Right Shoulder,
Left Arm, Right Arm, Left Leg, Right Leg.

- Each slot accepts parts of matching mech type only
- Parts carry stats: AP max, THRUST max, attack speed, damage type bonus
- Visual: each part visually changes the 3D model in real time
- Source: taken from defeated mechs and creatures; crafted from materials; unlocked by missions

### 10.2 Crafting materials (three tiers)

| Material | Source | Use |
|---|---|---|
| Steel Plate | Mob/Tier-0 drops | Basic part upgrades |
| Aether Crystal | Tier-1 mechs, mission rewards | Special ability upgrades |
| Arcane Brass | Boss drops, rare loot | Legendary-tier parts |

Recipe is **visible but locked** until discovered; shows blurred preview with "???" text so
players see what's possible before they can make it (avoids "invisible content" frustration).

### 10.3 Workshop UI rules (from `game-ui-principles` skill)

- Gamepad-first: D-pad cycles slots, A/Enter confirms, B/Esc cancels
- **Hick's Law**: max 4 compatible parts shown per slot at once
- **Progressive disclosure**: "Legendary" tier visible but locked ("Requires mission 3 clear")
- Action receipt: after equip, flash "+240 AP / −0.4 THRUST" delta next to bars
- No dead-end lockouts: always show why something is unavailable and when it unlocks

---

## 11. Audio Design

> **Audio decision (v0.2)**: Own original composition + ElevenLabs voices in a later pass.
> A **Music Director** (§11.1) picks the music from the game situation.
> Music streams from disk (`Load Mode: Streamed From Disk`) — keeps install size small.

| Layer | GodotN implementation |
|---|---|
| **Adaptive music** | Music Director, see §11.1 |
| **Music streaming** | OGG with `Load Mode = Streamed From Disk` (saves RAM, not disk space). Install size depends on bitrate and length. |
| **Spatial audio / HRTF** | `AudioStreamPlayer3D` (standard) + `AudioShapePlayer3D` (module `spatial_audio`) for area sources (river, rain, ambient forest) — one node per zone, not hundreds of point sources. |
| **Doppler** | `AudioStreamPlayer3D.doppler_tracking = DOPPLER_TRACKING_PHYSICS_STEP` |
| **Reverb zones** | Godot's built-in `AudioStreamPlayer3D` area reverb: valley (wide diffuse), ruins (stone chamber), airship (metal resonance) |
| **Occlusion** | Module `spatial_audio` `AudioOcclusion3D`: LPF behind terrain/walls, built-in raycasting |
| **Hit feedback** | Pool of 32 `AudioStreamPlayer3D`. Priority queue. Pitch ±5 % random. Layered: impact body + spark high + bass thud. |
| **Thruster** | Continuous `AudioStreamPlayer3D` loop, pitch tied to THRUST bar level |
| **Voice limiting** | Pool of 32 voices. Priority: boss SFX > player hit > player attack > enemy mob |
| **Audio LOD** | Distant crowd (>40 m): `AudioShapePlayer3D` single crowd ambience; individual voices drop off |
| **Ambient beds** | `AudioShapePlayer3D` per zone (river zone, forest zone, etc.); cross-fade on entry via mixer snapshot |
| **SFX variation** | Every SFX: ±5 % pitch, 3–4 alternating samples via `AudioMixer` named parameter |
| **Voices (later pass)** | English only. ElevenLabs generated, imported as OGG streamed, triggered by cutscene/dialogue events |

### 11.1 Music Director

The director watches the situation and changes the music without cuts. It only reads game state
and never changes gameplay. All numbers here are *(proposal)* and get tuned by ear.

**States** (the higher row wins)

| State | Trigger | Music |
|---|---|---|
| Cutscene | boarding, airship drop, boss entrance | composed cue that fits the scene |
| Victory / Defeat | boss or mission ends, AP reaches 0 | short cue, then the next state |
| Boss phase 2 | boss below 50 % AP | boss theme, all layers |
| Boss phase 1 | boss active | boss theme |
| Combat | player hits or is hit, or enemies attack | combat theme, layers follow intensity |
| Tension | enemies within 60 m, not yet fighting | exploration with a pulse layer |
| Flight | gliding or boosting, no enemies | exploration with a soaring layer |
| Exploration | default | calm theme |
| Hangar | main menu, workshop | hangar theme |

**Intensity** (0–1, inside Combat): from number and tier of nearby enemies, recent hits and the
K.O. rate. It raises the layers: drums → bass → melody → choir/brass.

**Rules against nervous switching**
- Up quickly (next bar), down slowly: leave Combat only after 8 s without contact.
- A state holds at least 8 s, except for boss, cutscene, victory and defeat.
- Clips change on the next beat or bar, never in the middle of a phrase.

**Extras**
- Stingers on the beat: successful parry, every 50 K.O., boss phase change, hard landing.
- Low AP (< 20 %): music is muffled by a mixer snapshot.
- Voices duck the music (`AudioEffectDuck`).
- One extra layer per mech (Klinge strings, Falke horns, Bastion percussion) *(proposal, later)*.

**How it is built**
- `AudioStreamInteractive` holds one clip per state and the transitions between them.
- A clip with layers is an `AudioStreamSynchronized` (up to 32 stems); the director fades stem volumes.
- `MusicRules.gd` decides the state and intensity (pure logic, testable without audio);
  `MusicDirector.gd` only plays what the rules say.
- Each mission has its own music set resource, so new missions need no new code.

**Delivery format for composing**
- All stems of one clip: same tempo, key, length and loop points; loops end on a full bar.
- OGG, with BPM, beat count and beats per bar set in the import settings.
- Size: stereo at 128 kbit/s is about 1 MB per minute **per stem**. Around 40 stem-minutes
  (hangar, exploration, combat, boss) are about 40 MB of the 512 MB ZIP.

---

## 12. Visual Design & Rendering

### 12.1 Rendering pipeline: Godot Forward+

**Baseline (target 50 FPS on a mid-range GPU — GTX 1080 / RX 580 class, unmeasured):**

| Feature | Tier | Notes |
|---|---|---|
| PBR + linear color space + HDR | Baseline | Always on |
| SDFGI (Signed Distance Field GI) | Baseline | Godot's dynamic GI; covers open terrain well |
| Light probes + IBL | Baseline | Static areas |
| SSAO | Baseline | Screen-space ambient occlusion |
| CSM 3 cascades | Baseline | Cascaded shadow maps for terrain |
| Contact shadows (player mech) | Baseline | |
| PCF soft shadows | Baseline | On directional sun; PCSS optional High+ |
| Capsule shadows | Baseline | Player mech on ground |
| Physical sky + exposure auto-adapt | Baseline | |
| AgX tone mapping | Baseline | |
| Color grading LUT per mission | Baseline | Valley = cool overcast; future missions vary |
| TAA | Baseline | MSAA as fallback on Low setting |
| Motion blur | Baseline (toggle) | Especially impactful during boost; off option for accessibility |
| Bloom + emission glow | Baseline | Thruster jets, aether crystal, cockpit HUD |
| SSR | Baseline | River surface, polished metal floors |
| Reflection probes | Baseline | Key interior locations |
| Decals | Baseline | Battle damage marks, insignia on enemies |
| MultiMesh grass + wind shader | Baseline | GPU instancing for crowd grass |
| Foliage translucency | Baseline | Pine trees in valley |
| Triplanar terrain + texture bombing | Baseline | Anti-tiling on cliff faces |
| Normal maps on all surfaces | Baseline | |
| Clear coat on mech armor | Baseline | Wet-weather wet look |
| Emissive (aether crystals, exhausts) | Baseline | |
| Material weathering/wear masks | Baseline | Per mech-part slot |
| Alpha-to-coverage on foliage | Baseline | Avoids sorting artifacts |
| Chromatic aberration | Baseline (on hit) | Heavy impact only |
| Vignette | Baseline | Red vignette below 20 % AP |
| Mip mapping + x16 anisotropic | Baseline | |
| Blue noise dithering | Baseline | Transparent surfaces |

**Deferred to v1.1 (post-MVP):**
- Ray-traced shadows / reflections / ReSTIR
- Path tracing
- Virtual texturing
- Displacement / tessellation
- Strand hair/fur and SSS (anime characters use hair meshes and cel shading)
- Cloth simulation on cape (start with bone-chain physics)
- Photo mode

### 12.2 Mech shader stack

1. PBR base (roughness/metalness)
2. Clear coat layer (armor plate sheen)
3. Emissive mask (aether crystal slots, cockpit window)
4. Wear mask (per-slot weathering, driven by AP ratio)
5. Thruster light (dynamic PointLight3D parented to exhaust nozzles)

---

## 13. HUD & UI Design

Based on `art/concept/gameplay-flight.png` and `gameplay-combat.png`.

```
┌──────────────────────────────────────────────────────────┐
│  SECTOR 07 / VALLEY                    [hex] enemy 624 m │
│                                                          │
│  [3D world]                                              │
│                                                          │
│                                                          │
│  AP  ████████░░  08460                          L  08    │
│      ▓▓▓▓▓▓▓▓░░  THRUST                         R  26    │
│           MANA  ████████░░ (hidden until first use)      │
│                                                 M  12    │
│                                              K.O.  127   │
└──────────────────────────────────────────────────────────┘
```

**Principles applied (from `game-ui-principles` skill):**

| Principle | Implementation |
|---|---|
| **Diegetic UI** | Semi-diegetic: speed lines, crystal glow live in cockpit space; bars live in overlay |
| **Information scent** | Sector name + target distance always visible; no hunting for location |
| **Visual hierarchy** | AP bar = largest, leftmost; K.O. = rightmost motivational counter |
| **Progressive disclosure** | MANA bar hidden on first load; appears one-shot on first MANA use |
| **Contextual prompts** | "PARRY" button prompt only visible for Klinge within 4 m of enemy |
| **Hick's Law** | Max 4 upgrade choices shown per slot in Workshop |
| **Wayfinding** | Hexagonal lock reticle on target (as in concept); sector name top-left |
| **Safe area** | All elements within 5 % overscan boundary |
| **Action receipts** | After kill: K.O. counter pops up with audio cue; after part equip: stat delta flash |
| **Accessibility** | Colorblind modes (AP bar alternate shape, not color-only); font ≥18 pt; full remap; subtitles; motion comfort toggle |
| **Localization** | All strings via `tr("KEY")`; EN/DE/FR/ES at launch |
| **Controller nav** | Full D-pad/analog gamepad support in all menus; A/B/X/Y labeled in prompts |

---

## 14. Technical Architecture & Constraints

### 14.1 Engine & repo

```
GodotN 4.9.0-dev  fork: github.com/Noa3/Godot-Noa  (heavily modified from upstream Godot 4.9)
Game repo:              github.com/Noa3/AsmonGameJam
Language:               GDScript primary; GDExtension if C++ perf needed
```

### 14.2 GodotN-specific modules used in AEGIS

GodotN 4.9 ships built-in modules that replace several systems that would need custom code in
standard Godot. Use these directly:

| Module | Node / API | Used for |
|---|---|---|
| `bb_mesh` | `BBMeshInstance`, `BBMeshData` | GPU-driven cluster LOD for complex static meshes, forests, ruins |
| `bb_mesh` GPU path | indirect draws + compute cull | Crowd rendering (replaces MultiMesh for non-uniform enemies) |
| `terrain` | `BBTerrain`, `BBTerrainData`, `BBTerrainFoliage` | Mission 1 Valley terrain with LOD, 4 texture layers, grass foliage |
| `water` | `BBWater` | River in Mission 1 (waves, refraction, sky reflection, foam) |
| `atmosphere` | `AtmosphereSkyMaterial` | Physical sky — Rayleigh + Mie + ozone, multiple scattering, Hillaire 2020 |
| `audio_mixer` | `AudioMixer.transition_to_snapshot()`, `AudioEffectDuck` | Muffled low-AP and menu mix; music ducks under voices |
| `interactive_music` | `AudioStreamInteractive`, `AudioStreamSynchronized` | Music Director: clip changes on the bar, layered stems |
| `spatial_audio` | `AudioShapePlayer3D`, `AudioOcclusion3D` | Area-based ambient sources (river, forest); wall occlusion LPF |
| `shader_warmup` | `ShaderWarmupScreen` | First-run shader warmup behind loading screen; PSO trace cache |
| `texture_streaming` | Import setting `Texture2D Streamed` | VRAM budget-controlled mip streaming for terrain + environment textures |
| `weather` | `SurfaceWeather` | Wetness / snow on all meshes below the node; rain rings on puddles |
| `room_culling` | `RoomCulling3D` | Airship interior — portal culling so exterior level never renders inside |
| `dynamic_resolution` | module | Maintain 50 FPS target by scaling resolution; scale back up when budget allows |
| `render_quality` | `HardwareTier` | Auto-detect quality tier on first run; set default presets |
| `post_process` | nodes | Post-processing stack (tone map, bloom, CA, vignette, grain) |
| `bblight` | `BBLight` | Real-time indirect light; no lightmap baking needed for mission areas |

> **For crowd rendering specifically**: Tier-0 mob soldiers that are identical use MultiMesh (fast).
> Tier-1+ enemies that have varied parts use `BBMeshInstance` GPU path for culling.
> Profile at Task 2.2 to confirm the 50 FPS budget holds at 100 enemies.

### 14.3 Physics tick rate

Set `physics_ticks_per_second = 50` in `project.godot`.  
This perfectly aligns physics with the render target so there is no frame-interpolation jitter.  
Parry window: 0.20 s = exactly **10 frames** at 50 Hz (clean integer, easier to tune and test).  
Input buffer: 10-frame window at 50 FPS (previously 8 at 60 FPS) — keeps the same 0.20 s feel.

### 14.4 FPS scaling strategy

Hardware classes are targets and have not been measured.

| Setting | Resolution scale | Shadow cascades | Grass density | Expected GPU |
|---|---|---|---|---|
| 50 FPS baseline | 1.0 | 3 | 100 % | GTX 1080 / RX 580 |
| 60 FPS (High) | 1.0 | 3 | 100 % | RTX 2070 / RX 6700 |
| 120 FPS (Ultra) | 0.75 + FSR2 upscale | 3 | 100 % | RTX 3080+ |
| Low (<50 FPS) | DynamicResolution auto | 2 | 50 % | drops to 0.67 scale |

`DynamicResolution` module auto-adjusts render scale to maintain ≥50 FPS. When above budget,
the quality manager scales up in increments.

### 14.5 Project structure

```
AsmonGameJam/
├── GDD.md
├── art/                            ← NOT in export (reference only)
│   ├── characters/
│   ├── mechs/
│   └── concept/
├── game/                           ← GodotN project root
│   ├── project.godot               ← physics_ticks_per_second = 50
│   ├── export_presets.cfg
│   ├── src/
│   │   ├── player/                 ← MechBody.gd, MechCamera.gd, MechCombat.gd
│   │   ├── mechs/                  ← Klinge.gd, Falke.gd, Bastion.gd
│   │   ├── enemies/                ← MobSoldier.gd, GruntMech.gd, IronPaladin.gd
│   │   ├── ui/                     ← MechHUD.gd, WorkshopUI.gd, MainMenu.gd
│   │   ├── mission/                ← WaveDirector.gd, MissionState.gd
│   │   ├── audio/                  ← MusicDirector.gd, MusicRules.gd, SFXPool.gd
│   │   └── systems/                ← InventorySystem.gd, CraftingSystem.gd, SaveSystem.gd, QualityManager.gd
│   ├── assets/
│   │   ├── models/                 ← .glb (classical modelling; Blender → glTF export)
│   │   ├── textures/               ← BC7/BC5/BC4 compressed; terrain = Texture2D Streamed
│   │   ├── audio/                  ← music: OGG streamed-from-disk; sfx: WAV in-memory
│   │   ├── shaders/
│   │   └── ui/
│   ├── scenes/
│   │   ├── ui/
│   │   ├── cutscenes/
│   │   └── mission_01/             ← BBTerrain, BBWater, AtmosphereSkyMaterial
│   └── i18n/
│       ├── strings.en.csv
│       ├── strings.de.csv
│       ├── strings.fr.csv
│       └── strings.es.csv
├── exports/
└── docs/
```

### 14.6 Size limits

These are the only limits. They apply to each platform export (Windows, Linux) separately.

| What | Limit |
|---|---|
| **Release ZIP** of the exported game | **≤ 512 MB** |
| **Exported game folder**, unpacked on disk | **≤ 2,024 MB** |
| Data generated on the player's machine (`user://`), RAM, VRAM, anything else | no limit |

MB is counted as 1,000,000 bytes (the stricter reading).

**Rule**: the game never writes into its own folder. Everything generated on first start goes to
`user://` (Windows `%APPDATA%\Godot\app_userdata\<project>`, Linux
`~/.local/share/godot/app_userdata/<project>`) and can be rebuilt if deleted.

#### Ways to save space (GodotN docs; not yet measured on this game)

Use them in this order, because full quality has priority.

| Step | Lever | Effect according to the docs | Price |
|---|---|---|---|
| 1 | Do not bake shaders; warm them up at first start (`ShaderWarmupScreen`) | Test project pack: 14.4 MB baked vs 0.03 MB unbaked | Wait on first start |
| 2 | Export option `Compress Files` (Zstd) | Lossless; textures shrink to roughly 60–75 % of raw | Only GodotN reads the pack; slower export |
| 3 | Export option `Slim Template` | Leaves unused engine parts out of the binary | First template build 10–40 min |
| 4 | `noa_textures`: ship recipes, generate textures at start (cache `user://noa_texture_cache/`) | Ten test materials: 95 KB of recipes instead of 27 MB | Generation time; suits tiling materials, not hand-painted mech textures |
| 5 | Audio bitrate (OGG) | 30 min at 128 kbit/s ≈ 29 MB | Audible if set too low |
| 6 | Last resort: `godot_noa/texture_scale` on export + `TextureUpscaler` on load | Half size ≈ a quarter of the pixels | Lost detail does not come back; raise `cache_limit_mb` (default 512) |

#### First start

```
1. Warm up shaders (progress screen)
2. Generate textures (and upscale, if used) into user://
3. Render part thumbnails into user://
4. Main menu in the airship hangar; assets for the save state load in the background
```

An interrupted first start must resume or restart safely. Later starts reuse the caches.

#### Size check for every release

```bash
cd exports
(cd linux && zip -q -9 -r ../aegis-linux.zip .)
stat -c %s aegis-linux.zip   # must be <= 512000000
du -sb linux | cut -f1       # must be <= 2024000000
# same two checks for windows/
```

---

## 15. Design Principles — Evaluated

### Fun & Motivation

| Principle | Decision | Reasoning |
|---|---|---|
| Core loop | ✅ Fully designed | §4.1 |
| Meta loop | ✅ Fully designed | §4.2 |
| Flow | ✅ Per-class flow state | Klinge = zone focus, Bastion = zone control |
| Emergence | ✅ Planned | Class × enemy tier interactions produce unexpected moments |
| Systemic design | ✅ Fully designed | Klinge weak vs armour, Bastion weak vs swarms |
| Affordance | ✅ Critical | Size = role — visually read in 1 s |
| Signifiers | ✅ Designed | HUD per §13; thruster color per §6.3 |
| Discoverability / secrets | ⚡ Mission 1: optional side camp | Revisit post-MVP |
| Variable reward | ✅ Loot system | Part rarity drops (grey / blue / gold) |
| Intrinsic vs extrinsic | ✅ Both | Parry mastery = intrinsic; unlock progression = extrinsic |
| Mastery curve | ✅ Class-based | Klinge hardest/most rewarding, Bastion entry-level |
| Difficulty curve | ✅ Zone A → B → Boss | Escalating waves and enemy tiers |
| Rubber-banding | ❌ Skip | Defeats mastery intent; musou games don't rubber-band |
| Risk vs reward | ✅ Melee damage bonus | §7.4 table |
| Meaningful choice | ✅ Mech select + upgrade | Real stats + visual tradeoffs |
| Player agency | ✅ Zone order flexible | Optional objectives available |
| Player expression | ✅ Visual part combos | 8-slot visual system per mech |
| Sandbox / toybox | ❌ Skip | Mission structure; toybox would dilute pacing |
| Environmental storytelling | ✅ Planned | Broken mech hulks, war-damaged windmill |
| Ambient life | ⚡ Post-MVP | Wildlife fleeing battles, background skirmishes |
| Points of interest density | ✅ Planned | 3+ POIs per zone in Mission 1 |
| Weenies / landmarks | ✅ Castle ruin visible from drop | Navigation magnet §8.3 |
| Golden path | ✅ Objective marker | Always visible |
| Breadcrumbing | ✅ Enemy group chains | Density increases toward objective |
| Onboarding / FTUE | ✅ Fully designed | §9 |
| Teach by doing | ✅ Drop sequence | Teaches flight before combat, no text |
| Diegetic UI | ✅ Planned | Cockpit elements + semi-diegetic bars |
| Social presence | ❌ Skip | Singleplayer primary |
| Collections / completionism | ⚡ Natural extension | Part collection emerges from loot system |
| Daily rhythm | ❌ Skip | No live service |
| Photo mode | ❌ Post-MVP | Nice but not in scope for v1 |
| Replayability | ✅ 3 mechs | Genuinely different playstyle per class |

### Responsiveness

| Principle | Decision |
|---|---|
| Perceived latency | ✅ Input response ≤ 1 frame via `_physics_process` |
| Optimistic UI | ✅ Combo timing window (8-frame input buffer) |
| Graceful degradation | ✅ Quality settings auto-detect on first run |
| Progressive enhancement | ✅ First-run shader build + streaming |
| Skeleton screens | ✅ Mech schematic during loading |
| Instant feedback | ✅ Every hit: all 3 layers same frame |
| Debounce / throttle | ✅ Input buffer in MechCombat |
| Prefetching | ✅ Background zone stream during traversal |
| Loading masking | ✅ Boarding cutscene masks asset load |

### Interface

| Principle | Decision |
|---|---|
| Progressive disclosure | ✅ MANA bar hidden until used |
| Information scent | ✅ Sector name + target distance always visible |
| Visual hierarchy | ✅ AP > THRUST > MANA |
| Gestalt principles | ✅ HUD grouping by function |
| Fitts's law | ✅ Large Workshop button targets |
| Hick's law | ✅ Max 4 upgrade options per slot |
| Recognition over recall | ✅ Visual icons for parts, not text lists |
| Consistency / standards | ✅ A/B/X/Y same function in all screens |
| Mental model | ✅ Mech = armor reinforced through boarding animation |
| Wayfinding | ✅ Compass + sector name + hexagonal lock reticle |
| Minimap / compass | ⚡ Compass yes; minimap optional |
| Waypoints / markers | ✅ Objectives + commander markers |
| Contextual prompts | ✅ Class-specific (PARRY only for Klinge) |
| Focus states / controller | ✅ Full gamepad support |
| Readable text at distance | ✅ Min 18 pt at 1080p |
| Safe area / overscan | ✅ 5 % margin |
| Accessibility | ✅ Colorblind + remap + subtitles + motion comfort |
| Localization | ✅ EN / DE / FR / ES |

### Rendering (selected from full list)

| Category | Included | Skipped |
|---|---|---|
| Shadows | CSM 3-cascade, PCF, contact shadows, SSAO, capsule shadows | RT shadows, PCSS, bent normals |
| Materials | PBR R/M, normal maps, clear coat, emissive, decals, weathering, triplanar, texture bombing | Displacement, tessellation, photogrammetry, SSS, sheen |
| Reflections | SSR + probes hybrid | RT reflections, planar reflections |
| GI | SDFGI + light probes + IBL | Path tracing, ReSTIR, surfels |
| Camera | AgX, TAA, bloom, motion blur, chromatic ab., vignette | RT anything, halation, lens distortion |
| Geometry | Alpha-to-coverage, blue noise | Virtualized geometry, cloth sim (v1.1), hair |
| Nature | Foliage translucency, wind shader, MultiMesh grass, triplanar | Erosion, hydrology, tree growth |
| Audio | Spatial, HRTF, occlusion, Doppler, reverb zones, adaptive music, voice pool | HRTF off by default (toggle) |

---

## 16. Implementation Plan

### Build order and quality gates *(proposal)*

1. **Vertical slice first**: Klinge only, one combat zone, one enemy type, one part swap, on both
   platforms, with the size check. Falke, Bastion and the full mission follow once it feels good.
2. Quality order: nothing breaks the flow → the player knows what to do and sees what happened →
   believable from the play camera → holds 50 FPS → detail.
3. A milestone is done when it has been played in an export, not only built.

> Tasks are ordered by dependency. Each task is verified with a concrete command or checklist.
> Follow TDD where logic is testable: write failing test → verify failure → implement → verify pass → commit.

### Milestone 0 — Foundation

**Task 0.1 — Godot project init**
```bash
cd /mnt/Volume/AsmonGameJam/game
# Create project.godot with Forward+ renderer, 1920×1080, 50 physics ticks per second
# (copy from Noa3/Godot-Noa template branch if one exists)
```
Verify: `godot --headless --quit` exits 0.

**Task 0.2 — Export presets (Windows + Linux)**  
File: `game/export_presets.cfg`  
- Windows: MSVC, PCK archive, `max_texture_size=2048`  
- Linux: x86_64, PCK archive  
Verify:
```bash
godot --headless --export-release "Linux" ../exports/linux/aegis.x86_64
# then run the size check from §14.6 (ZIP <= 512 MB, folder <= 2,024 MB)
```

**Task 0.3 — CI stub**  
File: `.github/workflows/build.yml`  
On push: headless export → upload artifact. Verify: green on GitHub Actions.

**Task 0.4 — Git .gitignore**  
Ignore `.godot/`, `exports/`, `*.import`; include `art/` source files.

### Milestone 1 — Mech Controller

**Task 1.1 — CharacterBody3D + state machine**  
File: `game/src/player/MechBody.gd`  
States: GROUND, LAUNCH, GLIDE, BOOST, HOVER, LAND.  
Test: unit test that BOOST → GLIDE → HOVER → LAND transitions fire in correct order.  
Verify: mech launches and glides in empty test scene; THRUST bar depletes and regens.

**Task 1.2 — Camera rig**  
File: `game/src/player/MechCamera.gd`  
SpringArm3D: length 8 m default, 12 m boost. Auto-recover behind mech after 2 s.  
Callable `shake(intensity, duration)`.  
Verify: camera doesn't clip into terrain at any angle; recovers after 2 s idle.

**Task 1.3 — Three mech classes**  
Files: `game/src/mechs/Klinge.gd`, `Falke.gd`, `Bastion.gd` (extend MechBody).  
Override: `thruster_power`, `glide_drag`, `max_thrust`, `mass`.  
Verify: Klinge reaches 40 m/s boost; Bastion caps at 18 m/s. (assert in test scene log)

**Task 1.4 — Thruster VFX + light**  
File: `game/assets/shaders/thruster_trail.gdshader`  
GPUParticles3D on back exhaust nozzles. Color lerp amber → cyan at boost.  
PointLight3D radius 3 m, intensity tied to THRUST float.  
Verify: color changes smoothly across full thrust range at 50 FPS.

### Milestone 2 — Combat System

**Task 2.1 — Attack state machine + combos**  
File: `game/src/player/MechCombat.gd`  
L/R/M, ground + aerial variants. Combo timer 0.4 s chain window.  
Hit detection: Area3D sweep activated per attack frame range.  
Test: ground L → L → R → M chain completes without hanging at 30 FPS.

**Task 2.2 — Mob enemy (Tier 0)**  
File: `game/src/enemies/MobSoldier.gd`  
NavigationAgent3D. States: IDLE, MOVE, ATTACK, STAGGER, DEAD. 50 AP.  
Verify: 100 instances on scene, FPS ≥ 50 (GTX 1080 target). Profile with `--profiling`.

**Task 2.3 — Hit feedback system**  
File: `game/src/systems/HitFeedback.gd`  
`on_hit(position, intensity)` → spark GPUParticles3D + camera shake + audio.  
K.O. counter: `GameState.ko_count += 1`; HUD label animates.  
Test: assert all three layers fire within same physics frame on a dummy enemy.

**Task 2.4 — Klinge parry**  
File: `game/src/mechs/Klinge.gd` — add parry state.  
0.20 s window (10 physics frames at 50 Hz).  
Test: window is 0.20 s with `Engine.max_fps` at 30, 50 and 120.

**Task 2.5 — Falke hook/winch**  
File: `game/src/mechs/Falke.gd` — M action.  
Raycast 40 m. Self-zip on terrain. Pull enemy if < 4 m; self-zip if ≥ 4 m.  
Verify: hook lands on enemies and terrain; correct pull direction in both cases.

**Task 2.6 — Bastion shield + hammer**  
File: `game/src/mechs/Bastion.gd` — M hold + Heavy R override.  
Shield: −70 % incoming, −50 % speed, no glide. Heavy R: removes enemy shield in one hit.  
Verify: shield damage reduction confirmed by `assert` in test; Heavy R removes shield flag.

### Milestone 3 — Mission 1 Level

**Task 3.1 — Valley terrain placeholder**  
File: `game/scenes/mission_01/Valley.tscn`  
CSG placeholder for terrain, river, cliffs. 3 spawn zones (A, B, Boss).  
Verify: player can navigate all zones without geometry collision issues.

**Task 3.2 — Wave director**  
File: `game/src/mission/WaveDirector.gd`  
`trigger_wave(zone, count, types[])`. 3-wave structure per zone. Advance on K.O. threshold.  
Test: wave 1 spawns, K.O. threshold met → wave 2 spawns, no enemy leaks from zone.

**Task 3.3 — Iron Paladin boss**  
File: `game/src/enemies/IronPaladin.gd`  
Phase 1/2 at 50 % AP threshold. Tell system: 0.6 s limb glow signal before dangerous attack.  
Phase transition: 1 s time-scale 0.05 slowdown + shield-break VFX.  
Test: phase transition fires exactly once; tell never skips; both phases reachable.

**Task 3.4 — Drop cutscene + level load**  
File: `game/scenes/cutscenes/MissionDrop.tscn`  
AnimationPlayer: airship bay → fall → thrusters → land. Valley assets stream during boarding.  
Verify: scene loads seamlessly after main menu "Start"; `user://shaders_compiled` check.

### Milestone 4 — UI & FTUE

**Task 4.1 — MechHUD**  
File: `game/src/ui/MechHUD.gd`  
AP bar (largest, left), THRUST, MANA (hidden on load), K.O. counter, sector label, target distance.  
Contextual prompt logic: PARRY label → Klinge + enemy ≤ 4 m only.  
Verify: all elements per §13 layout; MANA hidden on first load; shows on first MANA use (one-shot signal).

**Task 4.2 — Workshop UI**  
File: `game/src/ui/WorkshopUI.gd`  
8-slot grid. Slot click → 4 compatible parts max (Hick's Law). Live mech preview on hover.  
Full gamepad navigation.  
Verify: all slots navigable without mouse; model updates in ≤ 1 frame; stat delta flash on equip.

**Task 4.3 — Airship main menu**  
File: `game/scenes/ui/MainMenu.tscn`  
Animated airship interior background (three mechs visible). Start / Settings / Quit.  
Settings: resolution, quality (Low/Medium/High/Ultra), audio, remap, lang, colorblind.  
Verify: all settings persist across restart via `user://settings.cfg`.

### Milestone 5 — Audio

**Task 5.1 — Music Director**  
Files: `game/src/audio/MusicRules.gd`, `game/src/audio/MusicDirector.gd`  
Test first (headless, no audio): enemies at 50 m → Tension; hit → Combat; 7 s without contact →
still Combat; 8 s → Exploration; boss active beats Combat; boss below 50 % → phase 2.  
Then play it with placeholder stems and check by ear: changes land on the bar, stems stay in sync
(also with streamed-from-disk OGG, which is untested in this combination).

**Task 5.2 — SFXPool (voice limiter)**  
File: `game/src/audio/SFXPool.gd`  
Pool of 32 `AudioStreamPlayer3D`. Priority queue. Pitch ±5 % random.  
Verify: 100 simultaneous hit events → max 32 voices, no crash, no pops.

**Task 5.3 — Doppler + thruster audio**  
Thruster: loop pitched to THRUST. Doppler: `DOPPLER_TRACKING_PHYSICS_STEP`.  
Verify: thruster pitch rises with boost; enemy projectile Doppler shifts when passing.

### Milestone 6 — Polish & Ship

**Task 6.1 — Quality preset system**  
File: `game/src/systems/QualityManager.gd`

| Preset | MSAA | SSAO | CSM | Grass | Motion blur |
|---|---|---|---|---|---|
| Low | Off | Off | 1 cascade | Off | Off |
| Medium | 2x | Low | 2 | 30 % | Off |
| High | TAA | Full | 3 | 100 % | Toggle |
| Ultra | TAA + FSR2 | Full | 3 | 100 % + SSR | Toggle |

Verify: each preset switches without restart; FPS targets met per tier.

**Task 6.2 — First start (shader warm-up and generated data)**  
Scene with `ShaderWarmupScreen` as main scene; then the generation steps of §14.6, all writing to `user://`.  
Verify: delete `user://`, start the export: progress screen, then main menu. Second start is shorter.
The game folder is unchanged afterwards (compare file list and sizes).

**Task 6.3 — Localization**  
Files: `game/i18n/strings.{en,de,fr,es}.csv`.  
All HUD, menu, workshop, cutscene strings via `tr("KEY")`. Zero hardcoded strings.  
Verify: switch language in settings → full UI updates without restart; no raw enum names visible.

**Task 6.4 — Export and size check**
```bash
godot --headless --export-release "Windows" ../exports/windows/aegis.exe
godot --headless --export-release "Linux"   ../exports/linux/aegis.x86_64
# then run the size check from §14.6 for both platforms
```

---

## 17. Resolved Decisions (v0.2)

| # | Question | Answer |
|---|---|---|
| Q1 | Engine version? | **GodotN 4.9.0-dev** — heavily modified fork; ships BBMesh GPU, BBTerrain, BBWater, AtmosphereSky, AudioMixer, spatial_audio, shader_warmup, texture_streaming, weather, room_culling, dynamic_resolution, bblight, render_quality modules. |
| Q2 | Mech 3D models: AI pipeline or classical? | **Classical modelling** — Blender → glTF export → GodotN import. Full artist control over topology, UVs and LOD meshes. |
| Q3 | Audio: original, licensed, or AI? | **Own composition** for music. **ElevenLabs voices** in a later pass for Kite and NPCs. |
| Q4 | Target FPS? | **50 FPS baseline**, scalable up. `physics_ticks_per_second = 50`. DynamicResolution module maintains target. |

> Remaining open: Q5 (co-op networking architecture), Q6 (boss cutscene 3D character model),
> Q7 (special enemies: height, mission, abilities), Q8 (cape simulation budget).

---

## 18. Risks & Open Questions

| # | Risk | Likelihood | Mitigation |
|---|---|---|---|
| R1 | 100+ enemy crowd hits 50 FPS target | Medium (lower than at 60 FPS) | BBMeshInstance GPU path for Tier-1+ enemies; MultiMesh for Tier-0 mobs; AI LOD far enemies; profile early Task 2.2 |
| R2 | Release ZIP over 512 MB or folder over 2,024 MB | Medium | Size check on every release from the first export; levers in §14.6; reusable world modules |
| R3 | Cape cloth physics expensive | Medium | Bone-chain physics first; GPU cloth shader only if needed |
| R4 | GodotN fork diverges from upstream or breaks API | Medium | Pin to specific commit SHA; shim layer for any Noa-specific APIs that differ |
| R5 | Parry timing feels bad | Low | Window defined in seconds (0.20 s); test at 30, 50 and 120 FPS |
| R6 | Bastion (9 m) does not fit the 8 m airship door | Design | Rear cargo bay boarding *(proposal)* |
| R7 | Boss phase transition abrupt | Medium | 1 s time-scale 0.05 slowdown + camera pull-back + shield-break shrapnel VFX |
| R8 | Co-op added mid-development breaks architecture | High | Deterministic game state from day 1; co-op as a post-MVP milestone |
| R9 | Classical modelling workload (3 mechs × 8 slots × variants, enemies, creatures, characters) | High | Vertical slice first; few part variants at start; rarity by shader; shared module kits |

### Open Questions

1. ~~Godot version?~~ → **Resolved: GodotN 4.9.0-dev** (see §17)
2. ~~Mech 3D models: AI or classical?~~ → **Resolved: classical modelling** (see §17)
3. ~~Audio: original/licensed/AI?~~ → **Resolved: own composition + ElevenLabs voices** (see §17)
4. ~~Target FPS?~~ → **Resolved: 50 FPS baseline, scalable** (see §17)
5. **Co-op networking**: Peer-to-peer or relay server? Must decide before any multiplayer systems.
6. **Mission 1 Boss cutscene**: Should Kite appear in the drop cutscene, requiring a 3D character model?
7. **Special enemies**: How tall are Crimson Claw and Blue Rapier, in which mission do they appear, and does one of them replace the placeholder boss "Iron Paladin"?
8. **Cape simulation budget**: Bone chain (5 bones, cheap) or GPU cloth shader (quality but costs ~0.5 ms/frame)?

---

*AEGIS — The Thirteenth Strike · GDD v0.3 · Hermes + Noa3 · 2027-01-01*
