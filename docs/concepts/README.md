# Concept decisions

Silhouette studies made with `blender/concepts/blockouts.py` (left to right: A, B, C). Noa chose on 2027-01-01:

| Model | Choice | Picture |
|---|---|---|
| `ENM-PALADIN` Iron Paladin, 6 m | **A** tower knight: crowned great helm, tower shield, mace | paladin.png |
| `ENM-COLOSSUS` Forge Colossus, 12 m | **C** anvil beast: four legs, upright torso, chimney on the back | colossus.png |
| `ENM-GRUNT` steam war-walker, 2.8 m | **C** lancer: slender, digitigrade legs, pile bunker, round shield | grunt.png |
| `ENM-DRONE` flying drone, 2 m | **C** wasp: ball body, four blades, stinger gun | drone.png |
| `CRT-A` creature A, 1.2 m at the shoulder | **C** iron boar: war plates grown into the hide, tusks | beast.png |

The studies fix silhouette, proportions and signature features only. Detail and quality follow the
finished models (`docs/MODELING_GUIDE.md`).

## Open choices: `ENM-AETHERCORE` and `CRT-B` (no reference yet)

Same blockout method (`blender/concepts/blockouts.py`, groups `aethercore`, `aetherpulse`, `beastb`), 2,000–6,000
triangles each. Every sheet is 1400 × 700, same light and scale, with the 1.80 m pilot and a flat 5 m Klinge
silhouette for scale, letters A/B/C in the picture.

### `ENM-AETHERCORE` Æther core, about 8 m — final target of the game

Pictures: `aethercore.jpg` (idle), `aethercore_pulse.jpg` (the same three in the moment before the pulse).
All three carry the pendant of Kite as a 4.4–5 m double-terminated hexagonal crystal in blue-turquoise,
clamped by rolled brass collars, with glowing seams along the six edges and cut rings for the 20–30 prepared
fragments. All three leave the front of the crystal open so the hit spot reads from the arena, and all three
have a readable build-up (the second sheet): seams widen, the frame opens, the glow rises.

- **A — armillary cradle.** A vertical brass meridian ring on a lathe pedestal, two gimbaled rings turning
  around the crystal on the polar axis: an instrument built to hold the most precious thing in the world.
  What moves: the three rings turn; before a pulse the outer ring leans 46°, the middle ring swings flat and
  forward, the inner back, and a cyan halo gathers at the girdle; the low arc of the outer ring (2 m above
  the ground) is what sweeps `lash` and `spin_beam`. What breaks: the crystal in 24 shards, then the three
  rings as rigid parts; the pedestal stays. Effort low (lathe and three hoops), risk: the calmest of the
  three between attacks, an attack reads only once the ring moves.
- **B — furnace reliquary.** A squat vented brass drum with six claw prongs hinged on its rim, closed into a
  bud around the crystal: the heaviest, most aggressive silhouette. What moves: the six claws hinge open by
  17° before the pulse, like a flower opening over the exposed crystal; the drum's vent bands glow. What
  breaks: each claw is its own part and is torn off, the drum stays as a smoking bowl, the crystal bursts in
  24 shards. Effort medium (six hinged parts need bones or a shader pivot), risk: the closed bud hides the
  sides of the crystal in idle, and a front opening must always stay clear.
- **C — suspended heart.** Two brass pylons on a stepped rail, the crystal hanging free on four sagging
  chains, two copper pipes running from the pylons into the lower collar. What moves: the crystal turns on
  its chains; before the pulse it rises 0.3 m, the chains pull taut, the pylon tips glow and zigzag arcs
  strike the caps. What breaks: chains snap, the crystal drops and bursts, the pylon caps break off. Effort
  medium (chains, arcs and pylon tips are extra animated and FX parts), risk: the least obvious `ring`
  sweep, the pylon attacks have to be sold by arcs rather than by a moving body.

**Recommendation: B (furnace reliquary).** Its build-up is a whole-body motion that reads from 30 m away on a
130 m platform, the bud is the strongest silhouette as the last thing on the arena, and the six separate claws
give the engine easy hit spots and easy breakage. A is the safe fallback if the core cannot be animated; C is
the most open hit zone but leans hardest on light shows.

### `CRT-B` creature B, about 4 m — opponent for the 5–9 m mechs

Picture: `beast_b.jpg`. Realistic animal first, same world as the iron boar: old war gear sunk into the hide,
fur hide, iron plates with brass trim, amber eyes.

- **A — war bear** (3.9 m at the shoulder). Heavy shoulder hump, broad low head, plantigrade paws with claws;
  a torn iron cuirass sunk into the back, a spiked brass collar with a snapped chain. Attack: rears on the
  hind legs and slams down with both forepaws (slow wind-up, area hit), or shoves with the shoulder. What
  breaks: back plate, then collar. Effort low (bulk and few parts), risk: closest to the iron boar in
  silhouette (another armoured four-legged tank) and the slowest attacker.
- **B — ram-harnessed aurochs** (4.0 m at the hump). Deep chest, high hump falling to the hips, low head with
  long forward-swept horns, a gunmetal ram beam strapped along the skull and ending in an iron ram head
  between the horns, saddle plate and girth. Attack: straight charge down the arena with the ram head and
  horns; the ram beam is the first thing to shoot off. What breaks: ram head and beam, then the saddle plate;
  without the harness it still gores. Effort medium (the harness is its own rigged part and has to follow the
  head), risk: the busiest head — the harness must never bury the horns.
- **C — sabre-toothed cat** (3.5 m at the shoulder, long and low). Deep chest, tucked waist, short tufted
  tail, two long sabres; a spiked war collar with a broken chain, a chamfron with a rivet row and one
  shoulder plate grown into the hide. Attack: crouches, leaps and pins the mech under both forepaws — it
  closes distance, unlike the boar, which only charges. What breaks: collar, chamfron, shoulder plate.
  Effort medium-low (a crouch and a leap are rig poses; not much armour to build), risk: a leaping animal
  needs a landing/animation budget on the arena platform.

**Recommendation: C (sabre-toothed cat).** CRT-A is already a heavy armoured charger; the cat adds a second
combat role (pounce) and a clearly different picture — sloped back, tucked waist and sabres read at a glance
from a distance — while needing the least new armour. B is the pick if a mid-boss-like living battering ram
is wanted; A is the cheapest to build and the most alike the boar.

## Open choices: alternative armour sets `MECH-*-ALT1` and `MECH-*-ALT2`

Three directions per class, Noa picks two each. Every set has all eight parts (helm, torso, shoulders, arms, legs) on the
skeleton, connector positions and trophy mounts of the finished mech, 5,900 to 8,000 triangles, in the standing pose.
Cape, tabard, weapons and shield are the standard ones; the alternatives are drawn without Bastion's shield so that the
body stays visible.

| Picture | Shows |
|---|---|
| `alt_klinge.jpg`, `alt_falke.jpg`, `alt_bastion.jpg` | standard mech, A, B, C in the same light |
| `alt_silhouettes_klinge.jpg`, `alt_silhouettes_falke.jpg`, `alt_silhouettes_bastion.jpg` | the same four as black front views, cloth in grey, no weapons |
| `alt_mixed.jpg` | standard mech with helm and left shoulder of A, B and C (rows: Klinge, Falke, Bastion) |

Rebuild: `blender/run.sh blender/concepts/blockouts.py -- out_dir altklinge altfalke altbastion altmixed`. The designs are in
`altklinge.py`, `altfalke.py`, `altbastion.py`, the shared frame in `altkit.py`. The standard mechs come from the same
builders as the exported parts, but with Blender materials, so the surface looks a little different from the engine.

Measured: the six real trophies cross no armour on any of the nine sets in the standing pose. **Not** checked: stride, raised
arms, cape against coat skirts, and the exact connector loops (the blockouts only end at their position and radius).

### Klinge (5 m, duellist)

- **A, Tiltmaster.** Tournament armour with a closed guard side and a free sword side. Helm: frog-mouth visor, low comb, one
  long swept plume. Torso: keeled breastplate, hooped skirt. Left: one large shoulder plate with a raised neck guard, a big
  elbow shell and a long tasset; right: narrow lames and short tassets. Legs: smooth greaves with a side wing at the knee.
  Effort medium to high (left and right are separate models), risk: the neck guard must stay clear of the turning helm.
- **B, Grenadier Guard.** Armour in the cut of a guard uniform. Helm: tall mitre plate. Torso: turned-back lapels, high
  collar, coat tails. Shoulders: flat epaulettes with hanging tabs. Arms: wide cuffs. Legs: coat skirt and bucket-top boots.
  Effort medium, risk: the mitre can look comical, and the coat is split between torso and legs, so it is cut in half when mixed.
- **C, Lancer loot.** Parts of the steam lancers, refitted. Helm: faceted pointed skull with an iron snout. Torso: faceted
  barrel, box belt. Shoulders: a round lancer shield on each. Arms and legs: angular sleeves, knee pyramids, three-toed iron
  shoes. Effort low to medium (flat faces), risk: from the front the shields are seen nearly edge-on, so this is the
  weakest of the three as a black front view.

### Falke (7 m, flying scout)

- **A, Swift.** The bird, faster. Helm: beak and crests lying back. Torso: two shells that meet in a keel. Shoulders: two
  sickle feathers that stand up instead of hanging down. Arms: elbow fins. Legs: trailing hip blades and heel fins. Effort
  low to medium (the fin builder of the standard set can be reused), risk: closest in character to the standard set.
- **B, Storm rigger.** Weather gear of an airship rigger, no wings at all. Helm: storm hat with a brim. Torso: lapped
  strakes, high collar. Shoulders: two-layered shoulder cape in steel. Arms: rope guards at the wrist. Legs: long coat panels
  and sea boots. Effort medium, risk: heavier look for the lightest class; the coat panels need room in flight poses.
- **C, Wasp loot.** Plates of the wasp drones. Helm: two lenses, feelers, mandibles. Torso: round thorax and banded belly.
  Shoulders: two narrow rotor blades each. Arms: elbow sting, banded cuffs. Legs: banded thighs, barbs, claw toes. Effort
  medium to high (many bands), risk: insect-like, the furthest from a knight; the thin blades need a far version.

### Bastion (9 m, siege armour)

- **A, Glacis.** A star fortress to wear. Helm: turret with a sloped wall and merlons. Torso: prow-shaped chest, breast walls
  beside the neck, arrowhead apron. Shoulders: arrowhead bastions with a parapet. Arms and legs: wedge gauntlets, pointed hip
  plates, greaves that widen to the ground. Effort low to medium (flat faces), risk: the helm can read as a chess rook.
- **B, Bell founder.** Cast and turned instead of forged. Helm, shoulders, cuffs and greaves are bells with a thick gold lip;
  round breast, closed bell skirt, ball knees. Effort low (mostly lathe shapes), risk: smooth round faces show every
  shading fault, the skirt looks like a dress from some angles and limits the stride.
- **C, Anvil loot.** Parts of the Forge Colossus. Helm: smith's mask with a hammer head across the crown. Torso: bolted slabs
  and a furnace arch around the crystal. Shoulders: an anvil with its horn to the outside. Arms: press blocks. Legs:
  fluted pillars on stepped feet with claws. Effort medium, risk: the horns are the widest part in standing pose, and the set
  is the darkest.

**Recommendation**

| Class | ALT1 | ALT2 | Reason |
|---|---|---|---|
| Klinge | **A** | **C** | A is the only asymmetric set and shows from every side; C is clearly loot beside the standard parts |
| Falke | **B** | **C** | no wings and insect blades both differ from the standard at first sight; A is the safe choice if the bird must stay |
| Bastion | **A** | **C** | A fits the tower shield and mixes well; the anvils of C give the strongest silhouette of all nine |

ALT1 would then always be a set from the own workshop and ALT2 always loot, one simple rule for the player.

**To decide**

1. Two variants per class.
2. The loot sets (all three C) use dark **iron** on part of the plates. Iron is not one of the recolourable groups, so a player
   colour covers less of them. Keep it dark, or make those plates part of the primary colour?
3. The alternative shoulders of Bastion have **no copper boilers**. Keep it that way, or hang them on as with the standard?
