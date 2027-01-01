# Real mechs: Klinge, Falke and Bastion as machines with Kite inside

**Decision (Noa, 2027-01-01): variant B is dropped.** The mechs keep today's design and are worn like suits; Kite stands in the trunk. Klinge is built that way, see "Mechs worn as suits" in `docs/MODELING_GUIDE.md`. The study below stays as a source for construction rules.

Design study, nothing here is in the game. Two blockouts per class: **A** keeps today's outline, **B** starts from the machine.

| Picture | Shows |
|---|---|
| `real_klinge.jpg`, `real_falke.jpg`, `real_bastion.jpg` | row A: today, A, cut, boarding; row B: B from behind, B, cut, boarding |
| `real_silhouettes.jpg` | today, A, B in black from the front and the side, all at one scale |
| `real_lean.jpg` | Klinge B, Falke B, Bastion B with the lean in the hips |
| `real_joints.jpg` | hip (Bastion B), knee and shoulder (Klinge B), with and without plates |

Rebuild: `blender/run.sh blender/concepts/realmech.py -- <out> sheet:klinge,falke,bastion silhouettes joints`; tests: `check`, `board`, `today`.
Code: `realpilot.py` (Kite, poses, space), `realkit.py` (parts), `realmech.py` (limbs, hull, helm), `realsheets.py` (numbers, tests, sheets).

> **Decision by Noa, 2027-01-01:** the mechs stay close to today's designs and are worn like a suit (Iron Man): Kite stands upright inside and the
> machine follows her movement. Variant B, the saddle and the prone pilot are dropped. The construction rules and the lean in the hips stay valid.

## The lean: in the hips, not in the spine

The game leans `spine_upper` forward by up to 48 degrees plus 14 in `spine_lower` (boost). With a person in the chest there is no soft waist
left, and a slewing ring only turns. So `MechModel.gd` has to lean in the **hips**: `pelvis` takes the whole forward lean, both thighs turn back
by the same angle (the legs keep their place in the picture), only the twist stays in the spine. Falke B leans 30 degrees less, its hull is tilted.

Tested with `blender/run.sh blender/concepts/reallean.py` on all six blockouts, pictures of the three B in `real_lean.jpg` (run, glide, boost, heavy
strike). Triangle crossings of hull and hip frame, standing > boost:

| | Klinge A | Klinge B | Falke A | Falke B | Bastion A | Bastion B |
|---|---|---|---|---|---|---|
| lean in the spine | 216 > 842 | 1995 > 2033 | 216 > 593 | 961 > 311 | 72 > 1208 | 72 > 750 |
| lean in the hips | 216 > 216 | 1995 > 1991 | 216 > 216 | 961 > 961 | 72 > 72 | 72 > 72 |

The hip rams keep a possible stroke (longest at most 1.50 x shortest). Left for the finished models: the gimbal of Klinge B and the tilted ring of
Falke B overlap their hip frame already when standing, and Falke's hull touches the thighs. Not tested in the engine yet.

## Construction rules (also for the other machines of the game)

1. **Load path.** Hull ribs and stringers, slewing ring, hip casting, pin, two side plates, pin, cast shank, ankle, foot. It must be visible.
2. **A joint is a pin in a bearing:** split housing with cap bolts, brass thrust washer, grease nipple. A large drum cover where load is high.
3. **A drive has two ends.** Ram between two bolted brackets. Longest length at most 2 x shortest minus 4.2 x barrel radius; measure it over all poses.
4. **Plates only where hits land** (front and outside), a hand's breadth off the limb on tube frames or studs. Behind them the mechanics stay open.
5. **Thickness shows:** chamfered rim, rivet row inside the rim, lap joints or butt straps between rolled plates, angle irons on hull edges.
6. **Brass works:** seals, bushes, wear strips, lamp rims. No gold line around a plate. Ornament in one place per machine: badge, plume, cape.
7. **Things for people keep one size on every machine:** rungs 0.30 m apart, rails 32 mm, three bolt sizes, doors at least 0.60 m wide. They give the scale.
8. **Service:** lifting eyes on hull and shoulder plates, jacking points on flat feet, hinged or pinned plates, worm gear with a square for a crank.
9. **Hoses** have slack for the full stroke and a clamp at both ends.
10. **Three surfaces:** cast (dark, rounded), rolled plate (ivory, flat or bent one way), machined (bright steel at pins, rods, rings).
11. **Heat and core away from the person:** fire wall between, warm air out at the back, door open = contacts apart = machine dead.
12. **Marks by the crew:** yard number, one warning stripe. Wear belongs on rungs, sills, toes and grips. The blockouts only show it on the treads.

## Pilot space, measured on Kite's skinned mesh

Body = posed mesh with jacket, hair and headset. Smallest chest = body + 8 cm free + 3 padding + 5 frame + 2 armour on every side.

| | Position | Body w x h x d | Smallest chest | Hull A | Hull B |
|---|---|---|---|---|---|
| Klinge | half standing, post saddle, harness | 0.64 x 1.67 x 0.53 | 1.00 x 2.03 x 0.89 | 1.06 x 1.39 x 0.92 + helm | 1.24 x 1.85 x 1.07 |
| Falke A | riding forward on a belly pad | 0.64 x 1.46 x 1.02 | 1.00 x 1.82 x 1.38 | 1.02 x 1.70 x 1.44 | |
| Falke B | prone, hull tilted by 30 degrees | 0.66 x 1.03 x 1.34 | 1.02 x 1.39 x 1.70 | | 1.02 x 2.05 x 1.55 (along the hull) |
| Bastion | saddle of the finished cockpit | 0.78 x 1.58 x 0.63 | 1.14 x 1.94 x 0.99 | 2.16 x 2.14 x 1.84 | 2.54 x 2.70 x 3.16 |

Free space in cm (BVH, body without hair; the eyepiece of the periscope is left out). Crossings of her body with walls: **0 in all six**.

| | head | trunk | elbows | hands | knees | feet |
|---|---|---|---|---|---|---|
| Klinge A / B | 6.5 / 9.7 | 6.4 / 11.2 | 13.2 / 17.5 | 9.8 / 15.5 | 11.2 / 14.5 | 4.0 / 2.5 |
| Falke A / B | 13.3 / 9.2 | 10.6 / 7.4 | 15.9 / 9.2 | 10.4 / 5.7 | 13.6 / 13.6 | 8.7 / 6.8 |
| Bastion A / B | 13.9 / 32.9 | 15.1 / 17.5 | 16.3 / 38.3 | 17.5 / 25.2 | 27.7 / 18.9 | 3.3 / 16.3 |

Below the wanted 6 cm: feet over the floor (Klinge, Bastion A) and hands in Falke B. In Klinge A her hair touches the wall behind the shoulder.
The finished cockpit (2.06 x 2.30 x 2.73 m) sits in Bastion B unchanged, 0 crossings with the hull.

| | Sight | Core | Drive and heat | Way in | Second way out |
|---|---|---|---|---|---|
| Klinge A | own eyes, glass block in the visor | lantern in the breast door | behind a wall at her back, louvres | left leg, breast door 0.60 x 0.90 | helm tips back |
| Klinge B | slit in the hull, periscope in the helm | same | same | left leg, door 0.62 x 0.80 | roof plate with the helm |
| Falke A, B | slit under the collar, periscope | in the keel, service door 0.41 x 0.54 | pump in the keel, ducts to the back | rear of the left leg, back canopy 0.60 x 0.92 | canopy slides off its pins |
| Bastion A | slit, periscope | lantern in the door | both sides of a cell on rubber blocks | left leg, door 0.94 x 1.00 | roof plate |
| Bastion B | slit with flap, periscope | below the floor line, own door | behind and below the cockpit | left leg, door 0.94 x 0.90 | roof plate |

Arms: follower grips, her hand leads the arm. Feet: plates for gait and lean. Thumb wheel: throttle. Finger lever: weapon. Air: mushroom vents.
Modelled: grips, foot plates, gauges, vents on Klinge and Bastion. Only described: throttle, trigger, and how the roof plates and the helm unlock.

## Recommendation of the study: B for all three

- **Klinge B.** She has real room, and plates cross each other less in the game poses than today. Price: shoulders 0.42 m further out per side and no knight's face.
  Take A if the visor must stay; then she sits tight and the helm is 0.6 m wide.
- **Falke B.** Best idea of the study: she lies as she flies, and the bird leg suits the name. A looks stiff and is the weakest of the six.
  B needs 30 degrees less forward lean in every flight pose, because its hull is tilted already.
- **Bastion B.** Keeps the finished cockpit and is the clearest machine. Price: a hull 3.16 m deep, seen from the side a boiler on legs.

Heights stay at 5, 7 and 9 m including the plume. What the seven pictures of Noa gave to B (principles only, no shape or marking copied):

| Picture | Taken over |
|---|---|
| road-year-green | drum covers with bolts at hip and knee, block plates with chamfered rims |
| paper-mind-lake | breast hatch with rungs, slewing rings at the shoulders, tube frames, separate claws (Bastion, Klinge) |
| earth-page-cup | dark frame against light plates, round bearings at knee and ankle |
| gift-space-root | chest as capsule, tiny head, wide shoulders, bundles of rams and hoses (Klinge, Falke) |
| middle-green-chip | riveted hull edges, slit with flap, lamps, tool box, ankle springs (Bastion) |
| book-line-paper | shield as a thick wall of three slabs, core low in the chest (Bastion) |
| frog-print-rose | plates only in front, mechanics open behind (Klinge, Falke) |

## Changes to rig.py (bone names, sockets, mounts and the eight slots stay)

| today > B, metres | Klinge | Falke | Bastion |
|---|---|---|---|
| shoulder x / z | .58 > 1.00 / 3.72 > 3.66 | .56 > .78 / 5.40 > 5.82 | 1.50 > 1.84 / 6.70 > 6.96 |
| hip x / z | .27 > .50 / 2.66 > 2.52 | .29 > .40 / 4.04 > 4.60 | .70 > 1.06 / 4.60 > 4.44 |
| `spine_upper` z / neck z | 3.28 > 2.90 / 3.93 > 4.29 | 4.84 > 4.89 / 5.68 > 6.20 | 5.86 > 5.12 / 7.14 > 7.80 |
| upper arm / forearm | .66 > .74 / .56 > .64 | .82 > .86 / .80 > .82 | 1.30 > 1.34 / 1.06 > 1.10 |
| thigh / shin / foot | 1.04 > 1.08 / 1.22 > 1.04 / .42 > .34 | 1.52 > 1.32 / 1.90 > 1.97 / .56 > 1.64 | 1.70 > 1.62 / 2.12 > 1.99 / .86 > .74 |

- `Spec` needs free places for neck, head and the joints of a bird leg (today all lie on one line), a new bone `canopy` for Falke, a hatch pivot outside the hull.
- `socket_hip_R` of Klinge is a fixed number in `bone_table` and must follow the hip. Connector loops need new radii; the blockouts have none.
- Poses, triangle crossings summed over all poses, today > B: forearm and weapon against the rest Klinge 0 > 0, Falke 446 > 182, Bastion 1004 > 636.

## What can stay of the finished work (judgement, no refit was tried)

- **Stays:** weapons, winch, six trophies, loose plates, cockpit, materials, damage and colour system. Bastion's shield can stay, the thick one is an offer.
- **Refit:** plates of thigh, shin and forearm of `default` and `alt1` for Klinge and Bastion, cut back to front and outer side, on tube frames. Capes: new upper edge.
- **Rebuild:** all nine torsos, all helms and shoulders, all hands and feet, the shared frame, all legs of Falke.
- So none of the nine sets survives as a whole. Loot sets (`alt2`) lose least: looted plates may look bolted on. With A the list is the same except for Falke's legs.
- **Not tested:** the engine, capes against legs, her way through the door, legs against each other. Small contacts of Kite with plates remain while boarding Klinge B and Bastion B.
- **Budget:** blockouts B have 126,000 to 139,000 triangles, today's eight parts 75,000 to 90,000. Open mechanics cost triangles; far versions become necessary.
