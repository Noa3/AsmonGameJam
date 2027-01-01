# AEGIS — Mission concept (draft for Noa, easy to change)

Status: **approved by Noa 2027-01-01** (Mission 1 shortened to ~15 min, Foundry Colossus, Crimson Claw + Blue Rapier as Mission 3 bosses). Details below are still proposals. Mission 1 is in GDD §8. Missions 2 and 3 below are new.
Jam rule: at least 30 min of play with a clear start and end. Three missions at
~12–15 min each give ~40 min and a finished story arc, so Mission 1 should be tightened from
its GDD estimate (30 min) to about 15 min. If you prefer to keep Mission 1 at 30 min, missions
2 and 3 can be shorter (~8 min) and the game is ~45 min.

Each mission is one wide map built from reusable kits (GDD §8.0), so install size stays small.

| | Mission 1 | Mission 2 | Mission 3 |
|---|---|---|---|
| Name | The Valley of Sword | The Brass Foundry | The Thirteenth Strike |
| Place | River valley, ruins | Industrial gorge with smoking foundries, rail bridges, crane towers | Enemy sky fortress in the clouds, reached by airship drop |
| Fantasy | Learn to fly and fight | Verticality: chains, hooks, narrow lines | Everything at once, finale |
| Enemies | Mobs, grunts, elites | + steam war-walkers, shielded mobs, turrets | + all earlier, Crimson Claw, Blue Rapier |
| Boss | Iron Paladin (6 m) | Foundry Colossus (12 m, slow, weak points on pipes/legs) | Commander: Crimson Claw + Blue Rapier as a two-phase duel, then the core |
| Teaches | Thrust, glide, parry | Hook, aerial combos, Bastion breaking shields | Mastery, class swap mid-mission |
| Length | ~15 min | ~12 min | ~13 min |

## Story arc (short)
1. Valley: Kite's squad retakes a pass and finds the empire's new Æther-powered walkers.
2. Foundry: the source of the walkers. Destroying the foundry removes the empire's supply.
3. Fortress: the empire's last answer, "the Thirteenth Strike". Ending: the core shatters and
   the airship flies out of the storm.

## Mission 2 layout (proposal)
- Drop into a gorge; glide along a river of molten slag (hazard, not water).
- Zone A: rail yard, 70 enemies, trains as moving platforms.
- Traverse: crane towers for Falke's hook, optional side loot in the smelter.
- Zone B: the main foundry hall, shield mobs, turrets on catwalks, 90 enemies.
- Boss: Foundry Colossus.

## Mission 3 layout (proposal)
- Airship drop into storm clouds; glide between floating fortress platforms.
- Zone A: outer docks, flying enemies (new), 80 enemies.
- Zone B: inner courtyard, Blue Rapier duel to test parry.
- Boss: Crimson Claw, then the Æther core as a final short phase.

## Extra 3D models needed (beyond the current model list)
Mission 2: foundry hall kit (walls, catwalks, pipes), crane tower, rail track + train car,
furnace, slag-river material (shader, no model), steam war-walker (Tier 1, ~3 m),
shielded mob variant, turret, Foundry Colossus (boss, 12 m).
Mission 3: sky fortress kit (platforms, bridges, docks, towers), storm cloud cards,
flying drone enemy (Tier 1), Crimson Claw and Blue Rapier as full 3D models (concepts exist),
Æther core (final target).
Shared: extra rock/ruin kit pieces for reuse.

## Open questions for Noa
1. Mission length split: shorten Mission 1 to ~15 min (recommended) or keep it at 30?
2. Boss for Mission 2: Foundry Colossus (new) or something else?
3. Should Crimson Claw / Blue Rapier replace the Iron Paladin (GDD open question 7)?

## Cinematic direction (Noa's wish: impressive cinematic fights and scenes)
Proposal, to be built after the core combat feels good:
- **Boss entrances**: every boss gets a short scripted entrance (camera cut, slow push-in, roar/title card), playable in under 10 s and skippable.
- **Phase changes** (GDD §8.2): time-scale dip, camera pull-back, shrapnel; reuse for all bosses.
- **Finishers**: the last hit on a boss or elite triggers a short slow-motion finisher camera (orbit, 1–2 s). Player keeps control afterwards.
- **Parry and riposte** (Klinge): 2-frame freeze, white flash, camera punch-in.
- **Drop sequences** at the start of each mission as in-engine cutscenes (AnimationPlayer + camera paths).
- **Set-piece moments**: Mission 2 boss rises out of the foundry hall; Mission 3 duel on a floating platform with the camera framing the two duelists.
- Camera tooling needed: `CinematicCamera` (path + look-at targets, blend in/out of MechCamera), a `TimeScaleFX` helper, letterbox bars in the HUD.
