# AEGIS — Level layouts for the three missions

State of `main` at `c5496e2` (2027-01-01). On the plans, **solid = built**, **yellow dashed =
proposed**, **red dotted = built today but should change**. World axes are those of the code: the
drop is at (0, 0), the player flies toward −Z, and "distance" below means −Z in metres. Plans are
drawn to one common scale.

## 1. Fix these first

Found while measuring the built levels (`tools/levels/check_missions.gd`), except 4 and 7.

| # | Mission | Problem | Suggested fix |
|---|---|---|---|
| 1 | M2 | **Bastion cannot cross from the rail yard to the hall.** The gap is 120 m; it fell short both holding thrust and using boost. | Rail bridge with 20 m gaps (plan below) |
| 2 | M2 | On both sides of the slag river a 35 m strip has no floor and no fall reset: the fall never ends. | Extend the slag to both banks; damage and throw back |
| 3 | all | **Passing a zone gate too early locks the mission.** The trigger is used up although the zone is not finished. Confirmed for M1 (river and boss gate), M2 (hall gate), M3 (courtyard gate). | Use up a trigger only when it is accepted; make gates span the full width |
| 4 | all | The boss part "Updraft" makes climbing endless: 1 s of free launch is longer than the 0.7 s launch. Klinge reached 1,004 m in 72 s, over every wall. "Boiler Pressure" (+9/s against 6/s glide cost, from the code) means gliding never drains THRUST. | Free only for the first launch from the ground; regeneration below 6/s |
| 5 | M3 | Bastion holding thrust falls at the second bridge and restarts on the first deck. | Gaps 20 m, step 6 m, checkpoint on the first bridge |
| 6 | M1 | The riverside camp floats 4 m above the river bed, in the river. | Move it to the near bank |
| 7 | all | I found no code that reacts when the player's AP reaches 0. | Death, then restart at the checkpoint |

M1 also does not start Zone B when the river is crossed far from the middle (tested at x = 150).

## 2. What the mechs can do (measured)

One full THRUST bar on flat ground, 50 Hz, no parts (`tools/levels/measure_envelope.gd`).

| Mech | Distance, only holding thrust | Best distance | Best height (tapping thrust) |
|---|---|---|---|
| Klinge | 306 m | 306 m | 51 m |
| Falke | 138 m | 163 m | 54 m |
| Bastion | **33 m** | 102 m | 42 m |

### Layout rules that follow *(proposal)*

1. Critical path: gaps ≤ 25 m, steps up ≤ 8 m, so every mech passes by just holding thrust.
2. Longer gaps only as shortcuts: up to 80 m with boost, above 100 m for Klinge and Falke.
3. Falke hook anchors at most 35 m apart (range 40 m).
4. Outer walls at least 70 m above the highest floor.
5. Every fall ends on ground or resets to the last checkpoint.
6. Boss arenas at least 100 m across.
7. A checkpoint before each fight, and one landmark visible from the drop.

## 3. Mission 1 — The Valley of Sword

![Mission 1 layout](levels/mission-1.svg)

| # | Beat | Distance | Content |
|---|---|---|---|
| 1 | Drop | 0–20 m | Fall from 260 m, learn THRUST, land |
| 2 | Zone A, valley floor | 230 m | Waves of 8 / 12 / 14 enemies, passive for 90 s; windmill |
| 3 | Side camp (optional) | 350 m, 150 m to the right | Refill Aether Gel |
| 4 | River | 375–415 m | Gate and checkpoint at 440 m |
| 5 | Zone B, ruins | 560 m | Waves of 14 / 16 / 20; wall cover, four wrecked mechs |
| 6 | Iron Paladin | 770 m | Checkpoint at 710 m, arena 100 × 100 m below the castle hill |

Proposed: the stone bridge from the model list (`ENV-BRIDGE`) at x = −40 as a dry route; camp on the
bank at (150, −350).

Kit: `ENV-ROCK`, `ENV-CLIFF`, `ENV-PINE`, `ENV-RUINS`, `ENV-CASTLE`, `ENV-BRIDGE`, `ENV-WINDMILL`,
`ENV-CAMP`.

## 4. Mission 2 — The Brass Foundry

![Mission 2 layout](levels/mission-2.svg)

| # | Beat | Distance | Content |
|---|---|---|---|
| 1 | Drop | 20 m | Fall from 240 m into the gorge (300 m wide, 110 m walls) |
| 2 | Zone A, rail yard | 230 m | 34 enemies today (concept: 70); six train cars as cover |
| 3 | Slag crossing | 360–480 m | Rail bridge, x = 0, from 355 to 485 m, gaps at 390–410 and 440–460 m *(new)* |
| 4 | Smelter loot *(new)* | 325 m, 120 m to the right | Bastion breaks the wall, Falke hooks onto the roof |
| 5 | Zone B, foundry hall | 600 m | 50 enemies today (concept: 90); two 8 m catwalks with turrets *(new)* |
| 6 | Foundry Colossus | 820 m | Checkpoint at 750 m, arena 120 × 120 m, boss rises from the hatch |

Routes over the slag: **everyone** takes the bridge, **Klinge** and **Falke** can glide straight
across, **Falke** can also swing along the six 60 m crane towers.

Kit: `M2-RAIL`, `M2-RAILBRIDGE`, `M2-CRANE`, `M2-SMELTER`, `M2-FOUNDRY`, `M2-FURNACE`,
`M2-STACKS`, `M2-ROCKS`.

## 5. Mission 3 — The Thirteenth Strike

![Mission 3 layout](levels/mission-3.svg)

| # | Beat | Distance | Content |
|---|---|---|---|
| 1 | Drop | 0 m | Fall from 200 m onto a 90 × 90 m deck |
| 2 | Zone A, docks | 140 m | 44 enemies today (concept: 80); towers as hook anchors; optional cannon *(new)* |
| 3 | Resupply *(new)* | 288 m | First bridge widened to 64 × 58 m: change mech, checkpoint |
| 4 | Bridge chain | 338–441 m | Platforms at +6 m and 0 m, gaps of 19–20 m *(changed)* |
| 5 | Zone B, courtyard *(new role)* | 560 m | Waves with every enemy type; the finale takes place here today |
| 6 | Finale *(new platform)* | 800 m | Round platform, 130 m across, +8 m: Claw and Rapier together, then the core |

Why move the finale: as built there is only one regular fight (the docks) before the bosses. A second
zone in the existing courtyard matches `docs/MISSIONS.md` and costs one platform and one bridge;
`FinaleEncounter.start()` already takes any position.

Kit: `M3-FORTRESS`, `M3-CLOUDS`, `M3-DOCKPROPS`, `M3-ARENA` (as inlay and backdrop of the finale
platform).

## 6. Length

Targets are 15 / 12 / 13 minutes. Built regular enemies are 84 / 84 / 44, below the concept
(GDD: 140 in M1; `MISSIONS.md`: 160 in M2, at least 80 in M3). **Nobody has timed a full run yet**,
so the jam's 30 minutes are not proven. Time each mission before adding content.

## 7. Open question

`MISSIONS.md` mentions a separate Blue Rapier duel in M3 Zone B, but also says Claw and Rapier are
the two-phase final fight, which is what is built. These layouts follow the built version.

## 8. Update and re-check

```bash
python3 tools/levels/make_maps.py        # redraws docs/levels/*.svg
G=/path/to/GodotN
XDG_DATA_HOME=/tmp/aegis-check $G --headless --path game -s "$PWD/tools/levels/check_missions.gd"
XDG_DATA_HOME=/tmp/aegis-check $G --headless --path game -s "$PWD/tools/levels/measure_envelope.gd"
```
