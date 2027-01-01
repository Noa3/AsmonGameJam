# AEGIS — The Thirteenth Strike
## Game Design Document v0.2

**Genre**: Mech Action / Musou Hybrid  
**Engine**: GodotN 4.9.0-dev (fork: [github.com/Noa3/Godot-Noa](https://github.com/Noa3/Godot-Noa))  
**Repo**: [github.com/Noa3/AsmonGameJam](https://github.com/Noa3/AsmonGameJam)  
**Target platforms**: Windows, Linux  
**Players**: 1 (3-player co-op stretch goal)  
**Languages**: English, German, French, Spanish  
**Build budget**: 512 MB packed / 2,048 MB unpacked  
**Minimum playtime**: 30 min at full quality  
**Target FPS**: 50 (baseline); quality scales up at higher frame-rate budgets  
**Version date**: 2027-01-01 (v0.1) — 2027-01-01 (v0.2, engine + audio + FPS resolved)  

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

**Visual contract**:
- Characters and pilots: 2D cel-shaded sprites (Billboard or Spatial shader), anime ZZZ style.
- Mech suits: full 3D PBR with a 1-pixel screen-space outline cel pass.
- Enemies: 3D, slightly cartooned for readability at musou scale.
- Environments: full 3D photorealistic (see `art/concept/gameplay-flight.png`).

**Player character**: Female pilot — codename *Kite* (see `art/characters/pilot-kite.png`).
Blue-black bob, red bomber jacket, visor headset, turquoise aether crystal pendant.
She pilots all three mechs via a shared Æther-core; every playthrough is the same person in a
different suit.

**World scale** (from `art/concept/scale-reference-airship.png`):
- Human soldier: 1.80 m
- Klinge: 5 m — agile, parry-focused
- Falke: 7 m — hook/winch, spear
- Bastion: 9 m — siege shield, hammer
- Airship hangar door: 8 m → **Bastion cannot board through the main door** (gameplay implication)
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

```
MechRoot  (CharacterBody3D)
├── Skeleton3D                              ← shared armature per mech class
│   ├── bone: Root, Spine, Chest …
│   ├── bone: HelmSocket
│   ├── bone: TorsoSocket
│   ├── bone: LShoulderSocket / RShoulderSocket
│   ├── bone: LHandSocket    / RHandSocket
│   └── bone: LFootSocket    / RFootSocket
│
├── MechAssembler  (Node3D, script)         ← owns all 8 slots
│   ├── BoneAttachment3D  [Helm]
│   │   └── MeshInstance3D  ← swapped on equip
│   ├── BoneAttachment3D  [Torso]
│   │   └── MeshInstance3D
│   ├── BoneAttachment3D  [L_Shoulder]
│   ├── BoneAttachment3D  [R_Shoulder]
│   ├── BoneAttachment3D  [L_Arm]
│   ├── BoneAttachment3D  [R_Arm]
│   ├── BoneAttachment3D  [L_Leg]
│   └── BoneAttachment3D  [R_Leg]
│
├── ThrusterFX  (Node3D)                    ← exhaust nozzles, stays constant
│   ├── GPUParticles3D [LBack]
│   └── GPUParticles3D [RBack]
│
└── WeaponSocket  (BoneAttachment3D)        ← sword / spear / hammer as child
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
@export var mesh:          Mesh         # LODs baked in via ImporterMeshInstance3D
@export var thumbnail:     Texture2D    # 256×256, pre-rendered in Blender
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

### 5.2.3 `MechAssembler.gd` — live swap

```gdscript
class_name MechAssembler extends Node

signal part_changed(slot: MechPartData.SlotType, new_part: MechPartData)

@export var skeleton: Skeleton3D
@export var bone_attachments: Array[BoneAttachment3D]  # index matches SlotType

var _equipped: Array[MechPartData]  # index matches SlotType; null = default

func equip(part: MechPartData) -> void:
    var attach := bone_attachments[part.slot]
    for child in attach.get_children():       # remove current mesh
        child.queue_free()
    var mi := MeshInstance3D.new()            # add new mesh
    mi.mesh = part.mesh
    _apply_material(mi, part)
    attach.add_child(mi)
    _equipped[part.slot] = part
    emit_signal("part_changed", part.slot, part)

func _apply_material(mi: MeshInstance3D, part: MechPartData) -> void:
    # Override material instance per slot so other slots are unaffected
    var mat := preload("res://assets/shaders/mech_part.material").duplicate()
    mat.set_shader_parameter("rarity",     float(part.rarity))
    mat.set_shader_parameter("wear_ratio", 0.0)   # updated each frame from AP
    mi.material_override = mat

func set_wear(ratio: float) -> void:              # called by health system
    for i in bone_attachments.size():
        var attach := bone_attachments[i]
        for child in attach.get_children():
            if child is MeshInstance3D and child.material_override:
                child.material_override.set_shader_parameter("wear_ratio", ratio)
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

func _on_cancelled() -> void:
    _preview_assembler.equip(_gameplay_assembler.get_equipped(candidate.slot))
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

**Texture pack per part** (3 maps):
| Map | Size | Format | Contents |
|---|---|---|---|
| `_albedo.png` | 1024×1024 | BC7 | Base color, aether crystal emissive mask in alpha |
| `_normal.png` | 1024×1024 | BC5 | Tangent-space normal map |
| `_orm.png` | 512×512 | BC7 | R=AO, G=Roughness, B=Metallic |
| `_wear.png` | 512×512 | BC4 | Wear/damage mask (driven by AP ratio in shader) |

**LOD in Blender**:
- LOD0: full detail (as modelled)
- LOD1: 50 % triangles — remove hidden detail, keep silhouette
- LOD2: 20 % triangles — silhouette only; used beyond 30 m
- All three LODs in the same `.glb` using Godot's LOD node suffix convention (`_LOD0`, `_LOD1`, `_LOD2`)

**Normal map seam bake**:
- Bake with cage (offset 0.02 m) on the junction ring only
- Shared `connector_object.blend` contains the cage geometry; import it via library link before baking each part

**Export settings** (Blender glTF):
- Apply modifiers; no shape keys; include vertex colors (AO bake)
- Y-up → Z-up: let Godot handle the conversion on import
- Animations: none (armature animation lives in the skeleton scene, parts are static meshes)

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

### 5.2.7 Budget per assembled mech

| Budget item | Limit | Reason |
|---|---|---|
| Draw calls per mech | ≤ 12 | 8 slots + weapon + outline + thruster light + decal |
| Triangles per assembled Klinge (LOD0) | ≤ 80 k | In-view; boss fights have 2 mechs on screen |
| VRAM per mech class (all parts) | ≤ 80 MB | 3 mechs × 80 MB = 240 MB headroom in 512 MB budget |
| Thumbnail atlas | 1 per mech class, 2048×2048 | All part thumbnails packed; loaded once for Workshop |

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
- 0.20 s parry window on M press (8-frame input buffer at 60 FPS)
- Successful: 2-frame time-scale 0.05, white flash, riposte auto-queued (×2.0 damage)
- Missed: 0.5 s recovery stagger
- Must feel good at 30 FPS: buffer window widens to 12 frames at 30 FPS

**Falke — Hook/Winch**:
- Raycast on M press (range 40 m)
- Hit terrain: self-zip toward contact point
- Hit enemy < 4 m: pull enemy toward self (grapple)
- Hit enemy ≥ 4 m: self-zip to enemy, auto-follow with aerial L combo

**Bastion — Shield + Hammer**:
- Hold M: raise tower shield, −70% incoming damage, −50% movement, cannot glide
- Heavy R attack: armor-breaking (removes shield buff from enemies, stagger Tier 1+)

---

## 8. Mission 1 — "The Valley of Sword"

**Setting**: River valley, cliffs, waterfall, pine forest, ancient ruins on hillside.
Warm but overcast sky. (Reference: `art/concept/gameplay-flight.png`, label "SECTOR 07 / VALLEY")

### 8.1 Objective flow (estimated times for practiced player)

| Phase | Duration | Description |
|---|---|---|
| Drop (cinematic + player) | 3 min | Airship bay → fall → thrusters → land. Teaches THRUST, glide, boost. |
| Zone A — Valley floor | 8 min | 60 enemies (Tier 0 + 1), 3 waves, advance on K.O. threshold |
| Traverse | 3 min | Glide over river; optional side camp (secret loot room) |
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

**Loading masking**: All Mission 1 assets stream in during step 3 (boarding cutscene, ~12 s).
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
- Source: dropped by Tier 1+ enemies; crafted from materials; unlocked by mission completion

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
> GodotN's `audio_mixer` module (snapshots + named parameters) replaces a custom MusicController.
> Music streams from disk (`Load Mode: Streamed From Disk`) — keeps install size small.

| Layer | GodotN implementation |
|---|---|
| **Adaptive music** | `AudioMixerSnapshot` per zone: `exploration`, `combat`, `boss`. Call `snapshot.blend_to(2.0)` on proximity/trigger. No pop, no custom crossfade code. |
| **Music streaming** | OGG imported with `Load Mode = Streamed From Disk`. Saves ~100 MB from install vs. in-memory. WAV only for short SFX. |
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
| **Voices (later pass)** | ElevenLabs generated, imported as OGG streamed, triggered by cutscene/dialogue events |



---

## 12. Visual Design & Rendering

### 12.1 Rendering pipeline: Godot Forward+

**Baseline (60 FPS on mid-range GPU — GTX 1080 / RX 580 class):**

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
- Virtual texturing / virtualized geometry
- Displacement / tessellation
- Hair/fur (characters are 2D sprites — not needed)
- SSS (no organic 3D characters)
- Cloth simulation on cape (start with bone-chain physics)
- Photo mode

### 12.2 Mech shader stack

1. PBR base (roughness/metalness)
2. Clear coat layer (armor plate sheen)
3. Emissive mask (aether crystal slots, cockpit window)
4. Wear mask (per-slot weathering, driven by AP ratio)
5. **Screen-space outline** (1 px, class color: Klinge gold, Falke silver, Bastion crimson)
6. Thruster light (dynamic PointLight3D parented to exhaust nozzles)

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
| `audio_mixer` | `AudioMixer`, `AudioMixerSnapshot` | Adaptive music: `exploration` / `combat` / `boss` snapshots, `blend_to(2.0)` |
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
│   │   ├── audio/                  ← SFXPool.gd  (AudioMixer replaces MusicController)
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

### 14.6 Build & size constraints

| Constraint | Rule |
|---|---|
| ≤ 512 MB packed | PCK archive with texture compression; OGG music streamed-from-disk; no uncompressed audio |
| ≤ 2,048 MB unpacked | All runtime-decompressed textures in VRAM budget; TextureStreaming handles spikes |
| External data | Saves, cached shaders (PSO trace), streaming audio → `user://` — NEVER in game install dir |
| First-run shader warmup | `ShaderWarmupScreen` node + GodotN's PSO trace cache (`shader_warmup` module). Shows mech-schematic loading screen. Second boot skips it. |
| Texture formats | BC7 for color maps, BC5 for normals, BC4 for grayscale; terrain textures use `Texture2D Streamed` |
| Audio | Music: OGG 160 kbps streamed-from-disk (~80 MB for all music vs ~200 MB in-memory); Short SFX: WAV 44100 Hz 16-bit |
| Crowd rendering | MultiMesh for identical Tier-0 mob units; BBMeshInstance GPU path for Tier-1+ |
| LOD | BBMesh cluster LOD for environments; manual LOD meshes for mechs (3 levels) |
| Mech models | Classical modelling in Blender → glTF export → import into GodotN. No AI pipeline. |
| Co-op ready | Game state deterministic from day 1; P2P co-op as a separate milestone |



```
AsmonGameJam/
├── GDD.md                          ← this document
├── art/                            ← NOT in export (reference only)
│   ├── characters/
│   │   ├── pilot-kite.png          ← 05-Kite source
│   │   └── pilot-kite-cutout.png   ← transparent cutout
│   ├── mechs/
│   │   └── mech-comparison-chart.png
│   └── concept/
│       ├── gameplay-flight.png
│       ├── gameplay-combat.png
│       └── scale-reference-airship.png
├── game/                           ← Godot project root
│   ├── project.godot
│   ├── export_presets.cfg
│   ├── src/
│   │   ├── player/                 ← MechBody.gd, MechCamera.gd, MechCombat.gd
│   │   ├── mechs/                  ← Klinge.gd, Falke.gd, Bastion.gd
│   │   ├── enemies/                ← MobSoldier.gd, GruntMech.gd, IronPaladin.gd
│   │   ├── ui/                     ← MechHUD.gd, WorkshopUI.gd, MainMenu.gd
│   │   ├── mission/                ← WaveDirector.gd, MissionState.gd
│   │   ├── audio/                  ← MusicController.gd, SFXPool.gd
│   │   └── systems/                ← InventorySystem.gd, CraftingSystem.gd, SaveSystem.gd, QualityManager.gd
│   ├── assets/
│   │   ├── models/
│   │   ├── textures/               ← BC7/BC5/BC4 compressed
│   │   ├── audio/                  ← OGG music, WAV SFX
│   │   ├── shaders/
│   │   └── ui/
│   ├── scenes/
│   │   ├── ui/                     ← MainMenu.tscn
│   │   ├── cutscenes/              ← MissionDrop.tscn
│   │   └── mission_01/             ← Valley.tscn
│   └── i18n/
│       ├── strings.en.csv
│       ├── strings.de.csv
│       ├── strings.fr.csv
│       └── strings.es.csv
├── exports/
│   ├── windows/
│   └── linux/
└── docs/
```

### 14.3 Build & size constraints

| Constraint | Rule |
|---|---|
| ≤ 512 MB packed | PCK archive with texture compression; OGG music; no uncompressed audio |
| ≤ 2,048 MB unpacked | All runtime-decompressed textures in VRAM budget |
| External data | Saves, cached shaders, streaming audio → `user://` — NEVER in game install dir |
| First-run shader build | Detect `user://shaders_compiled` flag; show mech-schematic loading screen; write flag after done |
| Texture formats | BC7 for color maps, BC5 for normals, BC4 for grayscale; 512 px for mob enemies, 1024 px for player mechs |
| Audio | Music: OGG 160 kbps; Short SFX: WAV 44100 Hz 16-bit; Long ambience: OGG 96 kbps |
| Crowd rendering | MultiMesh for identical Tier-0 mob units (GPU instancing) |
| LOD | GeometryInstance3D built-in LOD + manual LOD meshes for mechs (3 levels) |
| Co-op ready | Game state must be deterministic from day 1 so P2P can be added later without refactor |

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
| Geometry | Alpha-to-coverage, outline shader, blue noise | Virtualized geometry, cloth sim (v1.1), hair |
| Nature | Foliage translucency, wind shader, MultiMesh grass, triplanar | Erosion, hydrology, tree growth |
| Audio | Spatial, HRTF, occlusion, Doppler, reverb zones, adaptive music, voice pool | HRTF off by default (toggle) |

---

## 16. Implementation Plan

> Tasks are ordered by dependency. Each task is verified with a concrete command or checklist.
> Follow TDD where logic is testable: write failing test → verify failure → implement → verify pass → commit.

### Milestone 0 — Foundation

**Task 0.1 — Godot project init**
```bash
cd /mnt/Volume/AsmonGameJam/game
# Create project.godot with Forward+ renderer, 1920×1080, 60 FPS cap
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
du -sh ../exports/linux/  # must be < 512 MB (will be tiny at this stage)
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
Verify: color changes smoothly across full thrust range at 60 FPS.

### Milestone 2 — Combat System

**Task 2.1 — Attack state machine + combos**  
File: `game/src/player/MechCombat.gd`  
L/R/M, ground + aerial variants. Combo timer 0.4 s chain window.  
Hit detection: Area3D sweep activated per attack frame range.  
Test: ground L → L → R → M chain completes without hanging at 30 FPS.

**Task 2.2 — Mob enemy (Tier 0)**  
File: `game/src/enemies/MobSoldier.gd`  
NavigationAgent3D. States: IDLE, MOVE, ATTACK, STAGGER, DEAD. 50 AP.  
Verify: 100 instances on scene, FPS ≥ 60 (GTX 1080 target). Profile with `--profiling`.

**Task 2.3 — Hit feedback system**  
File: `game/src/systems/HitFeedback.gd`  
`on_hit(position, intensity)` → spark GPUParticles3D + camera shake + audio.  
K.O. counter: `GameState.ko_count += 1`; HUD label animates.  
Test: assert all three layers fire within same physics frame on a dummy enemy.

**Task 2.4 — Klinge parry**  
File: `game/src/mechs/Klinge.gd` — add parry state.  
0.20 s window (8-frame buffer at 60 FPS, 12 at 30 FPS).  
Test: parry window timing consistent at both 60 FPS and 30 FPS (set `Engine.time_scale`).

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

**Task 5.1 — MusicController**  
File: `game/src/audio/MusicController.gd`  
3 OGG stems. Crossfade on enemy proximity + boss scene flag. Crossfade ≤ 2 s, no pop.  
Verify: stems crossfade without audio pop (listen; waveform inspect in Audacity optional).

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

**Task 6.2 — First-run shader compilation**  
Detect `user://shaders_compiled` flag. If missing: show mech-schematic progress screen,
compile all pipeline permutations, write flag. Skip on second boot.  
Verify: second boot skips compilation (<3 s to menu); first boot shows progress screen.

**Task 6.3 — Localization**  
Files: `game/i18n/strings.{en,de,fr,es}.csv`.  
All HUD, menu, workshop, cutscene strings via `tr("KEY")`. Zero hardcoded strings.  
Verify: switch language in settings → full UI updates without restart; no raw enum names visible.

**Task 6.4 — Export and size check**
```bash
godot --headless --export-release "Windows" ../exports/windows/aegis.exe
godot --headless --export-release "Linux"   ../exports/linux/aegis.x86_64
du -sh ../exports/windows/  # Must be < 512 MB
du -sh ../exports/linux/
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
> Q7 (2D pilot sprite depth sorting technique), Q8 (cape simulation budget).

---

## 18. Risks & Open Questions

| # | Risk | Likelihood | Mitigation |
|---|---|---|---|
| R1 | 100+ enemy crowd hits 50 FPS target | Medium (lower than at 60 FPS) | BBMeshInstance GPU path for Tier-1+ enemies; MultiMesh for Tier-0 mobs; AI LOD far enemies; profile early Task 2.2 |
| R2 | 512 MB size constraint too tight for 3 mechs + environment | Medium (lower: OGG disk streaming saves ~100 MB) | 512 px mob textures; terrain uses TextureStreaming; mech LOD assets |
| R3 | Cape cloth physics expensive | Medium | Bone-chain physics first; GPU cloth shader only if needed |
| R4 | GodotN fork diverges from upstream or breaks API | Medium | Pin to specific commit SHA; shim layer for any Noa-specific APIs that differ |
| R5 | Parry timing feels bad at 50 FPS | Low (10 frames = 0.20 s, clean integer) | 10-frame buffer; test by setting `Engine.time_scale = 0.83` |
| R6 | Bastion (9 m) through 8 m airship door | Design decision | Rear cargo bay boarding — already a deliberate design/lore choice |
| R7 | Boss phase transition abrupt | Medium | 1 s time-scale 0.05 slowdown + camera pull-back + shield-break shrapnel VFX |
| R8 | Co-op added mid-development breaks architecture | High | Deterministic game state from day 1; co-op as a post-MVP milestone |

### Open Questions

1. ~~Godot version?~~ → **Resolved: GodotN 4.9.0-dev** (see §17)
2. ~~Mech 3D models: AI or classical?~~ → **Resolved: classical modelling** (see §17)
3. ~~Audio: original/licensed/AI?~~ → **Resolved: own composition + ElevenLabs voices** (see §17)
4. ~~Target FPS?~~ → **Resolved: 50 FPS baseline, scalable** (see §17)
5. **Co-op networking**: Peer-to-peer or relay server? Must decide before any multiplayer systems.
6. **Mission 1 Boss cutscene**: Should Kite appear in the drop cutscene, requiring a 3D character model?
7. **Pilot sprite depth sorting**: 2D sprite on Billboard or Spatial node — which GodotN technique for correct depth sorting with 3D world?
8. **Cape simulation budget**: Bone chain (5 bones, cheap) or GPU cloth shader (quality but costs ~0.5 ms/frame)?

---

*AEGIS — The Thirteenth Strike · GDD v0.2 · Hermes + Noa3 · 2027-01-01*
