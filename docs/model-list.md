---
title: AEGIS – Modellliste für die 3D-Produktion
version: 1.7 (Grundlage: GDD v0.3 und docs/MISSIONS.md, 2027-01-01)
---

# AEGIS – The Thirteenth Strike: 3D-Modellliste

> ## 🆕 Änderungen in v1.2 bis v1.7 (gegenüber v1.0)
> Wer v1.0 schon hat: **Neu oder geändert ist nur Folgendes** (alles ist in der CSV in den Spalten `version` und `aenderung` markiert).
> 1. **Das Spiel hat jetzt 3 Missionen** (Tal des Schwertes, Die Messingschmiede, Der dreizehnte Schlag). Neue Modelle dafür: Abschnitt **12**.
> 2. **Cineastische Bosskämpfe:** Bosse sind in Nahaufnahme zu sehen. Darum höhere Qualität, Abschnitt **12.3**. Geändert: Eisen-Paladin (90k), Crimson Claw und Blue Rapier (80k, jetzt **P0**, Bosse von Mission 3).
> 4. **Keine Rücken-Tanks mehr** an Klinge, Falke und Bastion (Abschnitt **4.4a**). Die Referenzbilder zeigen sie noch, in diesem Punkt gelten sie **nicht**.
> 3. **Look der Spieler-Mechs:** metallisches Elfenbein mit Gold, vom Spieler umfärbbar (Abschnitt **4.7a**, Maskentextur `_mask.png`).
> 5. **Sichtbarer Schaden an allen Mech-Teilen und Reparatur-Gel zum Mitnehmen** (v1.4): Abschnitt **4.7b**. Betrifft jedes Spieler-Mech-Teil (Innenhülle + Schadens-Textur) und 3 neue Modelle.
> 6. **Boss-Belohnungs-Aufsätze** (v1.5): nach jedem Boss wählt der Spieler eins von zwei Mech-Teilen mit Sonderfähigkeit. Umsetzung als **6 kleine goldene Aufsatzstücke** auf den normalen Teilen (Abschnitt **4.7c**). Die Fähigkeiten sind **vorläufig**.
> 7. **Stil bestätigt und präzisiert** (v1.6): Welt, Mechs, Gegner, Kreaturen und Props **realistisch**; **Anime-Shader nur für Kite und NPCs**, im Stil von Zenless Zone Zero (nur als Vorbild). Was Kite und die NPCs dafür brauchen: Abschnitt **5a**. Neue NPC-Modelle: **5b**.
> 8. **Anime-Shader festgelegt** (v1.7): ILM-Map R Glanz, G Schatten, B Material-ID (0 Haut, 1 Stoff, 2 Haare, 3 Metall); Umrissstärke im **R**-Kanal der Vertex-Farbe; Gesichts-Schattenkarte für Licht von rechts; Shape Keys `blink`, `smile`, `angry`, `surprised`, `sad`, `mouth_open` (Abschnitt **5a**). Überschreibt die früheren Vorschläge in v1.6.
> Unverändert bleiben alle übrigen Einträge und die Regeln aus den Abschnitten 1–11.

**Für wen:** den Agenten, der die 3D-Modelle baut. Du kennst das Projekt nicht, deshalb steht hier alles, was du brauchst. Die Liste ist aus dem Game Design Document (`GDD.md`, v0.3) und den Referenzbildern in `art/` abgeleitet. Wo das GDD etwas offen lässt, steht **(Annahme)**. Solche Punkte sind nicht bestätigt: im Zweifel erst kurz mit Noa klären oder eine Skizze zur Wahl vorlegen.

Die gleiche Liste gibt es als Tabelle in `aegis-modelle.csv` (eine Zeile pro Modell, Spalte `status` zum Abhaken).

## 1. Das Spiel in 60 Sekunden

AEGIS ist ein Third-Person-Mech-Actionspiel im Stil eines „Musou“: Die Pilotin **Kite** steuert einen von drei Mechs (**Klinge 5 m**, **Falke 7 m**, **Bastion 9 m**) und kämpft gegen Hunderte Gegner gleichzeitig. Man fliegt und gleitet mit Rückenschubdüsen durch ein Tal, besiegt Gegnerarmeen und baut aus erbeuteten Teilen die eigene Rüstung aus. Die Welt ist **Magitech-Steampunk um 1700**: Fliegende Inseln und Dampfkönigreiche gegen ein industrialisiertes Reich.

- **Engine:** GodotN 4.9 (eigener Godot-Fork). Ausgabeformat ist **glTF 2.0 (.glb)** aus Blender.
- **Plattform:** Windows und Linux. Zielwert **50 FPS** auf einer GTX-1080-Karte. Das Spiel muss in einen Download von ≤ 512 MB passen (entpackt ≤ 2.024 MB). Das gilt für alles zusammen, Modelle und Texturen sind nur ein Teil davon.
- **Zeitrahmen:** Game Jam, Abgabe am 28. Januar 2027. Darum die Prioritäten in Abschnitt 8: **P0 zuerst.**

## 2. Stil – die wichtigste Regel

> **Noa (v1.6): Für Modelle und Welt wird ein realistischer Stil angestrebt. Nur Kite (Spielerfigur) und NPCs bekommen einen Anime-Shader, im Stil ähnlich wie Zenless Zone Zero, wenn möglich.** Das Spiel dient **nur als Stilvorbild**: Es darf **nichts** aus diesem oder einem anderen Spiel kopiert, nachgebaut oder abgepaust werden (keine Figuren, Modelle, Texturen, Shader-Dateien, Logos). Alles wird neu und eigenständig gestaltet.

**Nur Menschen sind Anime, alles andere ist realistisch.**

| Was | Stil |
|---|---|
| Kite, NPCs, Spielerfiguren | 3D-Anime, Cel-Shading (eigener Shader, Modell braucht saubere Flächen und Kantenverlauf) |
| Mechs, Gegner, Kreaturen, Umgebung, Props | Realistisches PBR (Albedo, Normal, Rauheit, Metall) |

**Farbwelt:** warm: Terrakotta, gealtertes Messing, Elfenbein/heller Kalkstein, blauer Äther-Kristall (türkis). Keine gotische Düsternis. Denk an „Escaflowne trifft Skies of Arcadia“.

**Achtung, Widerspruch in den Referenzen:** `art/mechs/mech-comparison-chart.png` zeigt die **verbindlichen** Designs der drei Spieler-Mechs (elfenbeinfarbene Rüstung, Goldkanten, rotes Cape, türkiser Kristall). Die beiden Konzeptbilder `art/concept/gameplay-*.png` zeigen den Mech grau-grün mit goldenen Hörnern. Sie gelten nur als Stimmung (Licht, Tal, Maßstab). Bei Unterschieden gilt das Vergleichsbild.

## 3. Referenzbilder (Ordner `art/`)

| Datei | Zeigt | Gilt für |
|---|---|---|
| `mechs/mech-comparison-chart.png` | Pilotin und die drei Mechs nebeneinander mit Höhenskala | Klinge, Falke, Bastion, Maßstab |
| `characters/pilot-kite.png`, `pilot-kite-cutout.png` | Kite (Anime) neben einem Mech-Kopf | Kite, Kristall-Anhänger |
| `concept/gameplay-combat.png` | Kampf im Tal, Eisensoldaten mit Schild, Hammer-Mech | Tier-0-Soldat, Hammer-Hauptmann, Tal-Stimmung |
| `concept/gameplay-flight.png` | Flug über den Fluss, Wasserfall, Kiefern | Umgebung, Schubdüsen |
| `concept/scale-reference-airship.png` | Größenvergleich: Mensch, Mech, Lok, Haus, Luftschiff | Luftschiff, Maßstab |
| `mechs/enemy-elite-crimson-claw.png` | Rote Elite mit Klauen, Schwanz, Cape | Crimson Claw |
| `mechs/enemy-elite-blue-rapier.png` | Schlanke blau-goldene Elite mit Rapier | Blue Rapier |

## 4. Die drei Spieler-Mechs (größter Posten)

### 4.1 Aufbau: Baukasten aus 8 Teilen

Jeder Mech hat **8 austauschbare Teile**: Helm, Torso, Schulter links, Schulter rechts, Arm links, Arm rechts, Bein links, Bein rechts. Im Spiel tauscht der Spieler Teile live in der Werkstatt, und das Modell ändert sich sofort. Darum müssen **alle Teile derselben Klasse untereinander passen**, egal wie sie aussehen.

- Jeder Mech hat **sein eigenes Skelett** (Klinge, Falke, Bastion). Jedes Teil ist ein **Skinned Mesh**, gebunden an dieses Skelett.
- **Starre Gewichte:** Jeder Vertex folgt genau **einem** Bone (kein Weichzeichnen). Darum beugt sich ein Bein nur am Knie, ein Arm nur am Ellbogen. Plane dort eine Lücke mit überlappenden Platten ein (wie bei einer echten Ritterrüstung).
- Nur starre Einzelteile (Waffen, Schild) hängen per Socket an einem Bone.
- Zuordnung der Körperteile zu Slots **(Annahme):** Die Hüfte gehört zum Torso (es gibt keinen Hüft-Slot). Die Hand gehört zum Arm. Der Fuß gehört zum Bein. Der Helmschmuck (Federbusch) gehört zum Helm.

### 4.2 Anschlüsse („Junctions“) – das ist der kritische Teil

- Jedes Teil endet an einem **identischen Edge-Loop** wie alle anderen Teile desselben Slot-Paares der Klasse. Beispiel: Jeder Klinge-Helm hat unten denselben Loop wie jedes Klinge-Torso oben.
- Lege dazu pro Klasse eine Datei `connector_object.blend` an, die alle Anschlussringe enthält. Alle Teile werden daran gebaut (Blender Library Link).
- Platten **überlappen 3–5 mm** an den Übergängen. So fallen Toleranzfehler nicht auf.
- An Anschlüssen **nur Quads** im Band von 2 Ringen um den Übergang, keine N-Gons.
- Normal-Map-Bake der Anschlussringe mit Cage (Offset 0,02 m), damit die Nähte unsichtbar sind.

### 4.3 Skelett (Annahme für die Bone-Namen)

Alle drei Klassen haben dieselben Bone-Namen, nur andere Proportionen. Dann funktionieren gemeinsame Animationen und Werkzeuge.

- Körper: `root`, `pelvis`, `spine_lower`, `spine_upper`, `neck`, `head`, je Seite `shoulder`, `upper_arm`, `forearm`, `hand`, `thigh`, `shin`, `foot`, `toe`, Suffix `.L` / `.R`.
- **Schubdüsen** (für Effekte): Bones `thruster_back_L`, `thruster_back_R` bei allen drei. Klinge zusätzlich `thruster_hip_L/R`, Falke zusätzlich `thruster_shoulder_L/R`, Bastion zusätzlich `thruster_chest_L/R` (tief, nach unten gerichtet).
- **Sockets:** `socket_weapon_R`, `socket_shield_L` (nur Bastion), `socket_cape`, `socket_core` (Kristall in der Brust).
- **Cape:** Kette von 5 Bones (`cape_1` … `cape_5`), siehe 4.5.
- Die **Animationen** kommen nicht von dir, sie liegen später im Skeleton-Szene. Das Skelett muss aber eine A-Pose-/T-Pose-Ruhepose haben.

### 4.4 Die drei Mechs im Detail

| | **Klinge** (5 m) | **Falke** (7 m) | **Bastion** (9 m) |
|---|---|---|---|
| Rolle | Duellant, schnell | Läufer/Springer, Seilwinde | Belagerungspanzer, langsam |
| Silhouette | schlank, athletisch | sehr schlank, hoch, flügelartige Schulterfinnen | massig, breit, schwer |
| Erkennungsmerkmale | goldener Federbusch, rotes Cape, **keine Tanks auf dem Rücken**, Kristall-Raute vorn | Federbusch, **Schulter-Finnen**, rote Stoffbahnen am Schurz, Kristall-Raute | **Kupferkessel auf den Schultern**, Federbusch, rotes Cape, Kristall-Raute |
| Waffe | Schwert (Scheide am Hüftgurt) | **Speer** (überragt den Mech, ca. 8 m) und Kette mit Anker (Winde am Gürtel) | **Kriegshammer** und **Turmschild** mit Adler-Emblem |
| Schubdüsen | Rücken und Hüfte | Rücken und Schultern | Rücken und Brust (tief) |
| Passt durch Haupttor (8 m) | ja | ja | nein (Heck-Laderaum) |

**Gemeinsame Designsprache:** Elfenbeinfarbene Plattenrüstung mit Goldkanten und Nieten, schwarze Gelenke darunter, **türkiser Äther-Kristall** in der Brust (emissiv). Gealtertes Messing, Kupferrohre (nur als Detail an Armen/Beinen/Gelenken, **keine Tanks am Rücken**). Alle drei sehen aus wie eine Familie.

### 4.4a 🆕 Keine Tanks auf dem Rücken (Entscheidung Noa, 2027-01-01, v1.3)

**Die Kupfertanks auf dem Rücken entfallen bei allen drei Spieler-Mechs.** Das Vergleichsbild `mech-comparison-chart.png` zeigt sie bei Klinge (und ähnlich bei Bastion) noch, das gilt hier **nicht mehr**. Bei den Konzeptbildern gilt es sowieso nur als Stimmung.

- **Bleiben:** die **Schubdüsen am Rücken** (Bones `thruster_back_L/R`), weil der Antrieb sie braucht. Modelliere den Rücken als saubere Rüstungsfläche mit zwei gut sichtbaren Düsen und einer Aufnahme für das Cape, also **ohne Zylinder, Tanks oder Rohrbündel** auf dem Rücken.
- **Bastion:** Die **Kupferkessel auf den Schultern bleiben vorerst** (Noa entscheidet später). Modelliere sie als eigenes Objekt auf der Schulterplatte, damit sie sich leicht entfernen lassen.
- Kupferrohre als **Detail** an Gelenken, Armen und Beinen sind weiter erlaubt, nur keine großen Tanks auf dem Rücken.
- Die Silhouette von hinten (Flugkamera!) soll klar und glatt wirken: Cape, Düsen, Rücken.

### 4.5 Cape (Annahme)

Das GDD lässt offen, ob das Cape per Bone-Kette (5 Bones, günstig) oder per GPU-Stoffshader simuliert wird. Liefere ein Cape als **eigenes Mesh** mit feinem Gitter (ca. 8 × 5 Quads), Gewichte sauber entlang der 5-Bone-Kette. So geht beides. Das Cape gehört **zum Torso-Teil** (anderer Torso kann anderes Cape haben). Falke hat statt Cape Stoffbahnen am Schurz, gleiche Technik.

### 4.6 Budgets pro Mech (Ziel, keine harte Grenze)

| Vorgabe | Wert | Quelle |
|---|---|---|
| Draw Calls pro Mech | ≤ 12 (8 Teile, Waffe, Cape, Schild, Düsen) | GDD 5.2.7 |
| Dreiecke Klinge, alle Teile zusammen, nahester LOD | ≤ 80.000 | GDD 5.2.7 |
| Dreiecke Falke / Bastion | **(Annahme)** ≤ 90.000 / ≤ 110.000 | abgeleitet |
| Materialien | **1 Material pro Teil** (Rüstung), Cape eigenes | folgt aus Draw-Call-Limit |

In der Tabelle unten ist die Aufteilung pro Teil vorgerechnet (Torso ist am teuersten).

### 4.7 Rarität kommt aus dem Shader, nicht vom Mesh

Die Stufen Grau, Blau, Gold verwenden **dasselbe Mesh**. Der Shader färbt die Kristall-Felder und das Gold-Filigran. Du modellierst deshalb **eine Version pro Teil** und hilfst dem Shader mit sauberen Masken:

- **Emissive-Maske** (Kristallfelder, Düsen, Filigran) im **Alpha-Kanal der Albedo-Textur**.
- **Wear-Maske** (Abnutzung/Schaden, wird vom Lebenspunkte-Stand gesteuert) als eigene Textur.

### 4.7a Look: metallisches Elfenbein mit Gold, vom Spieler umfärbbar (Entscheidung Noa, 2027-01-01)

Der Look der drei Spieler-Mechs ist **metallisches Elfenbein mit Gold** (Vergleichsbild gilt). Der Spieler kann die Farben **selbst ändern**. Das muss schon im Modell und in den Texturen vorbereitet sein:

- **Metallisch, nicht matt:** Rüstungsflächen sind Metall (ORM-Kanal B hoch, Rauheit niedrig bis mittel, Klarlack-Schicht wird im Shader ergänzt). Elfenbein ist ein **warmes, leicht perlmuttartiges Metall**, kein Kunststoff. Gold ist glänzendes Metall. Schwarze Gelenke und Messing/Kupfer bleiben Metall bzw. dunkles Metall.
- **Drei umfärbbare Farbbereiche** über eine **Farbmasken-Textur `_mask.png`** (512 × 512, BC7, gleiche UVs wie der Rest):
  - **R = Primärfarbe:** die große Rüstungsfläche (im Standard Elfenbein)
  - **G = Sekundärfarbe:** Zierkanten, Filigran, Nieten-Ringe (im Standard Gold)
  - **B = Tertiärfarbe:** Stoff (Cape, Tabard, Bänder), im Standard Rot
  - Schwarz (0,0,0) = **nicht umfärbbar:** schwarze Gelenke, Kupferrohre, Glas, Lederriemen und der **türkise Äther-Kristall** (bleibt immer türkis, ist emissiv, siehe Alpha der Albedo).
- **Albedo der umfärbbaren Bereiche ist neutral:** helles Grau mit Detail (Kratzer, Gravur, Schmutz), **keine eingebrannte Farbe**. Der Shader multipliziert die gewählte Farbe darauf. Das Original-Elfenbein/Gold entsteht also durch die Standardfarben, nicht durch die Textur.
- **Metall bleibt beim Umfärben Metall:** Die Farbe tönt die Reflexion (Metall-Tint), die ORM-Werte bleiben unverändert.
- **Saubere Kanten der Masken:** ein Bereich endet an einer Modellkante oder Materialgrenze, kein Verlauf quer über eine Fläche. Jede Teil-Gruppe (Rüstung/Zier/Stoff) sollte auch im Mesh als getrennte Fläche erkennbar sein, damit die Maske nicht ausfranst.
- **Alle Teile einer Klasse müssen dieselben Bereiche gleich verwenden**, sonst passen gemischte Teile farblich nicht zusammen (Primär = Rüstung, Sekundär = Zier, Tertiär = Stoff, immer).
- **Waffen, Schild und Cape** bekommen dieselbe Maske. Der Adler am Bastion-Schild ist Sekundärfarbe.
- **Gegner sind nicht umfärbbar** (eigener Look), nur Spieler-Mechs. Ob Kite umfärbbar sein soll, ist offen (Annahme: nein).

Rarität (Grau/Blau/Gold) bleibt ein zusätzlicher Effekt (Kristall-Glühen, Filigran) und wirkt nicht auf die Spielerfarben.

### 4.7b 🆕 Schaden und Reparatur (Entscheidung Noa, 2027-01-01, v1.4)

Jedes Mech-Teil kann **einzeln sichtbar beschädigt** werden (ein zerschossener Arm sieht anders aus als ein heiler Torso) und der Spieler kann es unterwegs mit einem mitgenommenen **Reparatur-Gel** (Name offen, Arbeitstitel) **begrenzt wieder reparieren**. Wie viel Schaden was bewirkt, klärt die Spielentwicklung, du lieferst nur das Aussehen.

**Weg mit wenig Modellieraufwand: Schaden kommt aus Textur und Shader, nicht aus Schadens-Meshes.** Es werden **keine** zweiten Mesh-Versionen pro Teil gebaut und **keine** Shape Keys verwendet. Pro Teil brauchst du nur:

1. **Schadens-Textur `_wear.png`** (ersetzt die alte einkanalige Wear-Maske, jetzt **RGB, 512 × 512, BC7**):
   - **R = Abnutzung** (Kratzer, Rußflecken, abgeplatzte Farbe, blankes Metall)
   - **G = Dellen und Risse** (Tiefe, der Shader mischt damit Normalen und verschiebt Details leicht)
   - **B = aufgerissene Stellen** (dort wird die Panzerung „weggeschnitten“ und darunter die Innenhülle sichtbar)
   Die Maske ist **für jede Stelle schon vorgemalt** und wird vom Schadensstand des Teils (0 bis 1) aufgedeckt. Sie ist so angelegt, dass die Schäden zuerst an den exponierten Kanten und Außenflächen erscheinen und erst später an geschützten Stellen.
2. **Innenhülle („Innenleben“)** pro Teil: eine **einfache, verkleinerte Unterschale** (Rohre, Kolben, dunkle Mechanik, Kabel) direkt unter der Panzerung, **im selben Mesh und im selben Material** (UVs in einem reservierten Streifen der Textur, z. B. unten links 64 × 64 oder 128 × 128, neutral dunkles Metall). So kostet sie **keinen zusätzlichen Draw Call**. Sie zählt zum Dreiecksbudget des Teils, **höchstens ca. 10 %** davon.
3. **Lose Plattenstücke:** pro Mech-Klasse **4–6 Panzerplatten-Splitter** (`MECH-<KLASSE>-PLATES`), die bei starkem Schaden abfallen oder wegfliegen. Sie werden von **allen Teilen der Klasse gemeinsam genutzt**, nicht pro Teil.

**Damit Umfärben und gemischte Teile weiter gehen:**
- Die Schadens-Textur ist **unabhängig** von der Farbmaske `_mask.png` (4.7a). Beschädigte Stellen zeigen **blankes Metall** (Farbe nicht aus der Maske), die Spielerfarbe bleibt also auf dem Rest der Fläche korrekt.
- **Aufgerissene Stellen (Kanal B) dürfen nie im Anschlussring liegen** (mindestens die 2 Ringe um jeden Anschluss, siehe 4.2), damit Teile verschiedener Varianten nahtlos zusammenpassen.
- Jedes Teil führt seinen **eigenen Schadensstand**, die Teile eines Mechs können verschieden beschädigt sein. Alle Teile einer Klasse müssen dieselben Kanäle gleich belegen (R/G/B wie oben), sonst stimmt die Darstellung bei gemischten Teilen nicht.
- **Nahaufnahme:** G und B sind so zu malen, dass sie auch in der Kamera aus wenigen Metern gut aussehen (Kanten mit Ausbrüchen, Funkenkontakte, gerissene Bleche). Die Innenhülle muss deshalb glaubwürdig aussehen und nicht nur dunkel sein.
- Der **Kristall** in der Brust wird **nie** aufgerissen, er leuchtet bei Schaden höchstens flackernd (Shader).

**Reparatur-Gel** (Arbeitstitel, Name offen): kleine Modelle zum Mitnehmen, siehe Tabelle unten. Das **Auftragen** (Gel überzieht das Teil, Risse schließen sich) ist ein **Shader-Effekt**, kein Modell.

### 4.7c 🆕 Boss-Belohnungen: goldene Aufsatzstücke (v1.5, vorläufig)

Nach jedem Boss wählt der Spieler **eins von zwei** Mech-Teilen mit besonderer Fähigkeit; das Teil wird sofort am Mech ausgerüstet und ist sichtbar. Damit nicht 18 neue Teile (6 × 3 Klassen) nötig sind, ist jedes Belohnungsteil das **normale Teil dieses Slots plus ein kleines goldenes Aufsatzstück („Trophäe“)**, gezeigt mit Gold-Rarität. Du baust also **6 Aufsatzstücke** (`TRO-*`), **nicht** 18 Teile. Die Fähigkeiten und Paarungen sind **vorläufig**, Noa hat sie noch nicht bestätigt. Nur die Formen sind hier gefragt.

| Boss | Option A | Slot | Option B | Slot |
|---|---|---|---|---|
| Mission 1: Eisen-Paladin | **Hammerschlag** | rechtes Bein | **Aufwind** | linkes Bein |
| Mission 2: Schmiede-Koloss | **Glutklinge** | rechter Arm | **Kesseldruck** | Torso |
| Mission 3: Crimson Claw und Blue Rapier | **Letzter Funke** | linke Schulter | **Klingentanz** | linker Arm |

**Formvorschläge (Annahme, Details dürfen abweichen, wenn sie besser erkennbar sind):**

| ID | Fähigkeit | Sitz | Form |
|---|---|---|---|
| `TRO-HAMMERSCHLAG` | Landeschockwelle | rechtes Schienbein, Außenseite | Schienbeinplatte mit Amboss-/Hammerkopf-Emblem und Stoßringen |
| `TRO-AUFWIND` | Start ohne THRUST-Kosten | linke Wade, Außenseite | Flügelartige Goldfedern/-finnen, nach oben geschwungen, kleine Lüftungsschlitze |
| `TRO-GLUTKLINGE` | Schwere Angriffe entzünden | rechter Unterarm, Außenseite | Armschiene mit kurzer Klingenfinne und **glühenden Glutschlitzen** (fest orange emissiv) |
| `TRO-KESSELDRUCK` | THRUST lädt beim Gleiten | Torso **vorn, auf dem Bauch unter der Kristall-Raute** | **Flache Druckplatte** mit rundem Manometer und Ventil, kurze Rohranschlüsse. **Kein Zylinder, kein Tank, nichts Rückenartiges** (Rücken-Tanks sind gestrichen, 4.4a), flach und nicht höher als ca. 10 % der Torsotiefe, nicht über Schulterhöhe |
| `TRO-FUNKE` | Einmal pro Mission überleben | linke Schulter, **Vorderseite der Schulterplatte** | Goldener Funken-/Sternkamm mit eingefasstem **türkisem Kristall-Splitter** (emissiv) |
| `TRO-KLINGENTANZ` | Perfekte Parade bringt Vorteile | linker **Oberarm**, Außenseite | Goldband mit **Fächer aus 3 geschwungenen Klingenfinnen** |

**Regeln, damit sie an allen drei Mechs passen:**
- **Ein Modell pro Aufsatz, einmal gebaut in Klinge-Größe** (Höhe 5 m, Aufsatz ca. 0,3–0,6 m). Die Engine skaliert pro Klasse mit der Mechhöhe (Falke ×1,4, Bastion ×1,8). **Nicht pro Klasse neu modellieren.**
- **Montagefläche:** Jedes Teil der betroffenen Slots (**rechtes Bein, linkes Bein, rechter Arm, Torso, linke Schulter, linker Arm**) reserviert eine **freie, flache bis leicht gebogene Fläche** von ca. 0,25 × 0,25 m (Klinge-Maßstab) **ohne eigenes Detail**, und enthält dort ein **Empty/Bone `trophy_mount`** (an der Stelle, an der der Aufsatz sitzt, Z-Achse zeigt aus der Fläche). Das gilt für **alle** Teile des Slots: Standard und Varianten aller Klassen, sonst passt es bei gemischten Teilen nicht.
- **Rückseite des Aufsatzes:** flacher Sockel mit Schürze (**3–5 mm überlappend**, wie bei Anschlüssen), damit er auf die verschieden geformten Flächen der drei Klassen passt. Keine Skin-Gewichte: Aufsätze sind **starr** und hängen an einem Bone (BoneAttachment).
- **Kollisionen beachten:** Bastions Schild hält die **linke Hand**, darum sitzt Klingentanz am **Oberarm** und nicht am Unterarm. Bastions Kupferkessel auf der Schulter: Funke sitzt vorn an der Schulterplatte, der Kessel dahinter. Falkes Stoffbahnen am Schurz: Kesseldruck sitzt höher, auf dem Bauch.
- **Material:** **ein gemeinsames Material und ein gemeinsamer Textur-Atlas** für alle sechs (1024 Albedo/Normal, 512 ORM, Emissive-Maske im Alpha). Gold ist **fest** (nicht umfärbbar, gehört nicht zur `_mask.png`), die Leuchtflächen (Glut orange, Kristall türkis) sind emissiv. **Tri-Budget je Aufsatz ≤ 2.000.**
- Sie müssen **auf einen Blick erkennbar** sein (Streaming, Workshop-Vorschau): eigene Silhouette, kräftiges Gold.

### 4.8 Texturen pro Teil

| Map | Größe | Format | Inhalt |
|---|---|---|---|
| `_albedo.png` | 1024 × 1024 | BC7 | Grundfarbe, Emissive-Maske im Alpha |
| `_normal.png` | 1024 × 1024 | BC5 | Tangent-Space-Normal |
| `_orm.png` | 512 × 512 | BC7 | R = AO, G = Rauheit, B = Metall |
| `_wear.png` | 512 × 512 | **BC7, RGB** (v1.4) | R Abnutzung, G Dellen/Risse, B aufgerissene Stellen (siehe 4.7b) |
| `_mask.png` | 512 × 512 | BC7 | Umfärb-Maske: R Primär, G Sekundär, B Tertiär (siehe 4.7a) |

Außerdem Vertex-Farben mit gebackenem AO. Liefere die PNGs unkomprimiert, die Kompression macht der Godot-Import.

### 4.9 Mech-Modelle

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `MECH-KLINGE-RIG` | Klinge: Skelett + Rig (Klassen-Skeleton) | P0 | 5 m | Armature | art/mechs/mech-comparison-chart.png | Humanoid, alle 8 Teile skinnen darauf. Siehe Abschnitt 4.3 |
| `MECH-KLINGE-HELM-DEF` | Klinge: Helm (Standard) | P0 | 5 m Gesamthöhe | 8.000 | art/mechs/mech-comparison-chart.png | Federbusch/Helmzier gehört zum Helm |
| `MECH-KLINGE-TORSO-DEF` | Klinge: Torso inkl. Hüfte (Standard) | P0 | 5 m Gesamthöhe | 20.000 | art/mechs/mech-comparison-chart.png | Kristall-Raute vorn, Rückenauslässe (Düsen, **keine Tanks**), Brustluke (eigenes Teil, Bone `hatch`) – Cape hängt am Torso |
| `MECH-KLINGE-L_SHOULDER-DEF` | Klinge: Schulter links (Standard) | P0 | 5 m Gesamthöhe | 5.000 | art/mechs/mech-comparison-chart.png | Schulterplatte, sitzt am Schulter-Bone |
| `MECH-KLINGE-R_SHOULDER-DEF` | Klinge: Schulter rechts (Standard) | P0 | 5 m Gesamthöhe | 5.000 | art/mechs/mech-comparison-chart.png | wie links, gespiegelt aber nicht zwingend identisch |
| `MECH-KLINGE-L_ARM-DEF` | Klinge: Arm links inkl. Hand (Standard) | P0 | 5 m Gesamthöhe | 8.000 | art/mechs/mech-comparison-chart.png | Oberarm, Unterarm, Hand; Ellbogen-Überlappung |
| `MECH-KLINGE-R_ARM-DEF` | Klinge: Arm rechts inkl. Hand (Standard) | P0 | 5 m Gesamthöhe | 8.000 | art/mechs/mech-comparison-chart.png | Hand greift Waffe |
| `MECH-KLINGE-L_LEG-DEF` | Klinge: Bein links inkl. Fuß (Standard) | P0 | 5 m Gesamthöhe | 11.000 | art/mechs/mech-comparison-chart.png | Hüftschurz/Tassette, Oberschenkel, Schienbein, Fuß |
| `MECH-KLINGE-R_LEG-DEF` | Klinge: Bein rechts inkl. Fuß (Standard) | P0 | 5 m Gesamthöhe | 11.000 | art/mechs/mech-comparison-chart.png | wie links |
| `MECH-FALKE-RIG` | Falke: Skelett + Rig (Klassen-Skeleton) | P0 | 7 m | Armature | art/mechs/mech-comparison-chart.png | Humanoid, alle 8 Teile skinnen darauf. Siehe Abschnitt 4.3 |
| `MECH-FALKE-HELM-DEF` | Falke: Helm (Standard) | P0 | 7 m Gesamthöhe | 8.800 | art/mechs/mech-comparison-chart.png | Federbusch/Helmzier gehört zum Helm |
| `MECH-FALKE-TORSO-DEF` | Falke: Torso inkl. Hüfte (Standard) | P0 | 7 m Gesamthöhe | 22.000 | art/mechs/mech-comparison-chart.png | Kristall-Raute vorn, Rückenauslässe (Düsen, **keine Tanks**), Brustluke (eigenes Teil, Bone `hatch`) – Cape hängt am Torso |
| `MECH-FALKE-L_SHOULDER-DEF` | Falke: Schulter links (Standard) | P0 | 7 m Gesamthöhe | 5.500 | art/mechs/mech-comparison-chart.png | Schulterplatte, sitzt am Schulter-Bone |
| `MECH-FALKE-R_SHOULDER-DEF` | Falke: Schulter rechts (Standard) | P0 | 7 m Gesamthöhe | 5.500 | art/mechs/mech-comparison-chart.png | wie links, gespiegelt aber nicht zwingend identisch |
| `MECH-FALKE-L_ARM-DEF` | Falke: Arm links inkl. Hand (Standard) | P0 | 7 m Gesamthöhe | 8.800 | art/mechs/mech-comparison-chart.png | Oberarm, Unterarm, Hand; Ellbogen-Überlappung |
| `MECH-FALKE-R_ARM-DEF` | Falke: Arm rechts inkl. Hand (Standard) | P0 | 7 m Gesamthöhe | 8.800 | art/mechs/mech-comparison-chart.png | Hand greift Waffe |
| `MECH-FALKE-L_LEG-DEF` | Falke: Bein links inkl. Fuß (Standard) | P0 | 7 m Gesamthöhe | 12.100 | art/mechs/mech-comparison-chart.png | Hüftschurz/Tassette, Oberschenkel, Schienbein, Fuß |
| `MECH-FALKE-R_LEG-DEF` | Falke: Bein rechts inkl. Fuß (Standard) | P0 | 7 m Gesamthöhe | 12.100 | art/mechs/mech-comparison-chart.png | wie links |
| `MECH-BASTION-RIG` | Bastion: Skelett + Rig (Klassen-Skeleton) | P0 | 9 m | Armature | art/mechs/mech-comparison-chart.png | Humanoid, alle 8 Teile skinnen darauf. Siehe Abschnitt 4.3 |
| `MECH-BASTION-HELM-DEF` | Bastion: Helm (Standard) | P0 | 9 m Gesamthöhe | 10.800 | art/mechs/mech-comparison-chart.png | Federbusch/Helmzier gehört zum Helm |
| `MECH-BASTION-TORSO-DEF` | Bastion: Torso inkl. Hüfte (Standard) | P0 | 9 m Gesamthöhe | 27.000 | art/mechs/mech-comparison-chart.png | Kristall-Raute vorn, Rückenauslässe (Düsen, **keine Tanks**), Brustluke (eigenes Teil, Bone `hatch`) – Cape hängt am Torso |
| `MECH-BASTION-L_SHOULDER-DEF` | Bastion: Schulter links (Standard) | P0 | 9 m Gesamthöhe | 6.750 | art/mechs/mech-comparison-chart.png | Schulterplatte, sitzt am Schulter-Bone |
| `MECH-BASTION-R_SHOULDER-DEF` | Bastion: Schulter rechts (Standard) | P0 | 9 m Gesamthöhe | 6.750 | art/mechs/mech-comparison-chart.png | wie links, gespiegelt aber nicht zwingend identisch |
| `MECH-BASTION-L_ARM-DEF` | Bastion: Arm links inkl. Hand (Standard) | P0 | 9 m Gesamthöhe | 10.800 | art/mechs/mech-comparison-chart.png | Oberarm, Unterarm, Hand; Ellbogen-Überlappung |
| `MECH-BASTION-R_ARM-DEF` | Bastion: Arm rechts inkl. Hand (Standard) | P0 | 9 m Gesamthöhe | 10.800 | art/mechs/mech-comparison-chart.png | Hand greift Waffe |
| `MECH-BASTION-L_LEG-DEF` | Bastion: Bein links inkl. Fuß (Standard) | P0 | 9 m Gesamthöhe | 14.850 | art/mechs/mech-comparison-chart.png | Hüftschurz/Tassette, Oberschenkel, Schienbein, Fuß |
| `MECH-BASTION-R_LEG-DEF` | Bastion: Bein rechts inkl. Fuß (Standard) | P0 | 9 m Gesamthöhe | 14.850 | art/mechs/mech-comparison-chart.png | wie links |
| `MECH-KLINGE-SWORD` | Klinge: Schwert + Scheide | P0 | ca. 3,2 m Klinge | 4.000 | art/mechs/mech-comparison-chart.png | Schwert zieht die Klinge am Hüft-Socket; Scheide am Hüftgurt (P1 als eigenes Teil) |
| `MECH-FALKE-SPEER` | Falke: Speer (überragt den Mech, ca. 8 m) | P0 | ca. 8 m | 4.000 | art/mechs/mech-comparison-chart.png | Lange Stange mit Blattspitze, Messingringen; Höhe zählt nicht zur Mech-Höhe |
| `MECH-FALKE-KETTE` | Falke: Kette + Anker/Haken (Winde) | P0 | Anker ca. 0,8 m | 3.000 | art/mechs/mech-comparison-chart.png | Anker als Einzelteil; Kettenglied als eigene kachelbare Mesh-Schleife für Spline/Partikel; Winde am Hüftgurt |
| `MECH-BASTION-HAMMER` | Bastion: Kriegshammer (Lilien-Kopf) | P0 | ca. 5 m | 5.000 | art/mechs/mech-comparison-chart.png | Schwerer Kopf mit Fleur-de-Lis, Messingringe am Schaft |
| `MECH-BASTION-SCHILD` | Bastion: Turmschild (Adler-Emblem) | P0 | ca. 6 m hoch | 6.000 | art/mechs/mech-comparison-chart.png | Eigenes Attachment am linken Socket; Adler und Goldrand als Relief; Schildhalter auf der Innenseite |
| `MECH-KLINGE-CAPE` | Klinge: Cape | P0 | Breite = Schultern | 3.000 | art/mechs/mech-comparison-chart.png | Gitter mit ausreichend Unterteilung, Gewichte entlang einer Kette von 5 Bones; siehe Abschnitt 4.5 |
| `MECH-FALKE-CAPE` | Falke: Tabard/Bänder (rote Stoffbahnen) | P0 | Breite = Schultern | 3.000 | art/mechs/mech-comparison-chart.png | Gitter mit ausreichend Unterteilung, Gewichte entlang einer Kette von 5 Bones; siehe Abschnitt 4.5 |
| `MECH-BASTION-CAPE` | Bastion: Cape | P0 | Breite = Schultern | 3.000 | art/mechs/mech-comparison-chart.png | Gitter mit ausreichend Unterteilung, Gewichte entlang einer Kette von 5 Bones; siehe Abschnitt 4.5 |
| `MECH-KLINGE-ALT1` | Klinge: Variante 1 je Slot (8 Teile) | P1 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Andere Silhouette, gleiche Anschlüsse. Rarität kommt aus dem Shader, nicht aus dem Mesh |
| `MECH-FALKE-ALT1` | Falke: Variante 1 je Slot (8 Teile) | P1 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Andere Silhouette, gleiche Anschlüsse. Rarität kommt aus dem Shader, nicht aus dem Mesh |
| `MECH-BASTION-ALT1` | Bastion: Variante 1 je Slot (8 Teile) | P1 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Andere Silhouette, gleiche Anschlüsse. Rarität kommt aus dem Shader, nicht aus dem Mesh |
| `MECH-KLINGE-ALT2` | Klinge: Variante 2 je Slot (8 Teile) | P2 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Nur wenn Zeit bleibt; auch Teile, die wie erbeutete Feind-Rüstung aussehen (Annahme) |
| `MECH-FALKE-ALT2` | Falke: Variante 2 je Slot (8 Teile) | P2 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Nur wenn Zeit bleibt; auch Teile, die wie erbeutete Feind-Rüstung aussehen (Annahme) |
| `MECH-BASTION-ALT2` | Bastion: Variante 2 je Slot (8 Teile) | P2 | wie Standard | wie Standard | art/mechs/mech-comparison-chart.png | Nur wenn Zeit bleibt; auch Teile, die wie erbeutete Feind-Rüstung aussehen (Annahme) |
| `MECH-CORE` | Ätherkern (Kristall in Fassung, 0,4 m) | P1 | 0,4 m | 2.000 | art/characters/pilot-kite.png (Anhänger) | Wird in der Werkstatt in den Mech gesetzt; türkis, Emissive-Maske |


**Budget pro Teil (Klinge, Ziel):** Helm 8k, Torso 20k, Schultern je 5k, Arme je 8k, Beine je 11k, Waffe 4k = 80k. Falke ×1,1 und Bastion ×1,35 (Annahme).

## 5. Kite (Spielerfigur, Anime)

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `CHR-KITE` | Kite: Pilotin, Anime, Cel-Shading | P0 | 1,75 m | 40.000 | art/characters/pilot-kite.png, pilot-kite-cutout.png | Siehe Abschnitt 5 und **5a (Anime-Shader-Vorbereitung, v1.6)**. Inkl. Haar-Meshes, Rig, Idle/Walk kommt später |
| `CHR-KITE-HEADSET` | Kite: Headset/Visier als separates Teil | P1 | Kopf | 3.000 | art/characters/pilot-kite.png | Bild zeigt Kopfhörer, GDD nennt Visier-Headset (Annahme: Kopfhörer mit hochklappbarem Visier) |
| `CHR-CREW` | Hangar-Crew: 2 Mechaniker/innen (Anime) | P2 | 1,7–1,8 m | 25.000 | – | Nur Atmosphäre im Hangar; Annahme, Designs sind offen |
| `PRP-COCKPIT` | Cockpit-Sitz mit Steuerung (Boarding-Szene) | P2 | 3 m | 15.000 | – | Nur falls die Boarding-Szene von innen gezeigt wird (offen, GDD Q6) |


Kite ist die Pilotin aller drei Mechs, Codename *Kite*. Sie erscheint im Hauptmenü im Hangar, beim Einstieg in den Mech (Boarding-Szene) und in Zwischensequenzen.

- **Größe:** 1,75 m (laut Vergleichsbild).
- **Aussehen (nach `pilot-kite.png`):** Dunkelblaues Haar mit roten Spitzen, **Bob** laut GDD (das Bild zeigt etwas längeres Haar, Bob ist die Vorgabe), bernsteinfarbene Augen. **Rote Bomberjacke** (kurz, Stehkragen, Reißverschluss, Schulterriemen mit Ringen), schwarzer Anzug darunter, braune Gurte mit Messingschnallen und Taschen am Gürtel, **türkiser Kristall-Anhänger** in Messingfassung (emissiv, derselbe Stil wie der Brustkristall der Mechs). Headset (Bild: Kopfhörer; GDD: Visier-Headset, **Annahme:** Kopfhörer mit hochklappbarem Visier).
- **Stil:** Cel-Shading. Liefere **saubere Flächen**, Haare als Meshes (keine Haar-Strähnen-Simulation), klare Kantenführung für die Umrisslinie. Material-Trennung: Haut, Haar, Jacke, Anzug, Metall (für unterschiedliche Shader).
- **Rig:** Standard-Humanoid (Hüfte bis Finger), Haar und lose Jackenteile mit Sekundär-Bones. **Gesichts-Ausdrücke (Shape Keys)** sind für die Jam nur optional (P2).
- **Budget (Annahme):** ≤ 40.000 Dreiecke, Texturen 2048 für Gesicht und Körper zusammen.


### 5a. 🆕 Anime-Shader: Was du an Kite und den NPCs vorbereiten musst (v1.6)

Der Anime-Look entsteht im **Shader der Engine** (Toon-Schattierung mit Farbverlauf-Rampe, Umrisslinien, Lichtkanten). Du lieferst das Modell und die Masken so, dass der Shader sie nutzen kann. **Nur Kite und NPCs. Mechs, Gegner, Welt, Props, Kreaturen bleiben realistisches PBR**, auch wenn sie im selben Bild stehen.

**Mesh**
- **Geschlossene, saubere Meshes** (keine überlappenden Teile, keine Löcher), weil die Umrisslinie per „umgedrehter Hülle“ (Inverted Hull) entsteht. Konsistente Normalen nach außen.
- **Umriss-Dicke als Vertex-Farbe:** im **R-Kanal** der Vertex-Farben (1 = volle Linienstärke, 0 = keine Linie, z. B. an Lippen, Augenlidern, Innenkanten). *(Festgelegt v1.7, vorher stand hier G.)* Saubere, sparsame Topologie mit gleichmäßigen Quads, besonders im Gesicht und an Gelenken.
- **Eigene Normalen am Gesicht und an den Haaren:** Die Normalen von Gesicht und Haar werden **weich und vereinfacht** gesetzt (z. B. von einer glatten Kopf-Proxy-Kugel übertragen), damit der Schatten wie gezeichnet aussieht und nicht zerfasert. Hartkanten nur, wo sie im Bild sein sollen.
- **Haare als Strähnen-Meshes** (Klumpen, keine Einzelhaare). Haarteile in der Reihenfolge Stirn, Seite, Hinterkopf als getrennte Objekte (für Transparenz über Augen/Brauen).
- **Getrennte Meshes/Materialien** für: Gesicht (Haut), Augen, Mund/Zähne, Haare, Körper, Kleidung (Stoff), Metall/Leder, Accessoires. Jedes Teil bekommt seinen eigenen Toon-Schatten und seine Rampe.

**Texturen (pro Material, Annahme 2048 für Gesicht, Körper, Haare)**
- **Albedo flach gemalt, ohne eingebranntes Licht und ohne AO.** Schatten und Licht macht der Shader.
- **Licht-Map (ILM)** als eigene Textur, **festgelegt in v1.7** (ersetzt die frühere Belegung mit 4 Kanälen):
  - **R = Glanz** (Stärke der Glanzlichter)
  - **G = Schatten** (Schatten-Schwelle: wo früher oder später Schatten entsteht, AO-Ersatz)
  - **B = Material-ID:** **0 = Haut, 1 = Stoff, 2 = Haare, 3 = Metall** (wählt die Zeile der Farbverlauf-Rampe). **Annahme zur Kodierung:** ID ÷ 3 als Grauwert (0, 85, 170, 255), ohne Glättung an den Kanten (Textur ohne Mipmap-Filter-Verlauf zwischen IDs, Flächen klar trennen); bei anderer Kodierung meldet sich die Spieleentwicklung.
  - Alpha wird nicht belegt.
- **Emissive-Maske** (Kristall-Anhänger, Headset-Lämpchen, Augenglanz).
- **Gesichts-Schattenkarte (SDF):** eine **Gesichts-Schatten-Textur** (Graustufenbild in Kopf-UV), die die Schattengrenze je Lichtrichtung beschreibt. **Sie wird für Licht von rechts gezeichnet**, der Shader spiegelt sie für Licht von links. Male sie deshalb **nicht** für beide Seiten. Die Kopf-UV muss dafür **symmetrisch** sein (linke und rechte Gesichtshälfte gespiegelt). Mit dem Gesichts-Mesh zusammen liefern.
- **Augen** als **mehrschichtiges Modell:** Augapfel (Weiß), Iris/Pupille (eigene Textur, flach), Glanzpunkte (eigene Schicht), **Augenbrauen und Wimpern als Schicht, die durch die Haare hindurch sichtbar** bleibt (Shader-Transparenz). Bernsteinfarben bei Kite.

**Rig und Ausdruck**
- Standard-Humanoid plus Sekundär-Bones (Haare, Jackenteile, Gurte, Anhänger). **Gesichts-Ausdrücke per Shape Keys sind für Kite und NPCs erlaubt** (Ausnahme zur Regel „keine Shape Keys“ bei Mech-Teilen). **Festgelegte Namen (v1.7), genau so schreiben:** `blink`, `smile`, `angry`, `surprised`, `sad`, `mouth_open`. `blink` schließt beide Augen, `mouth_open` ist die Sprechbewegung (die Engine mischt sie im Takt der Stimmen, Englisch, ElevenLabs später). Jeder Shape Key geht von 0 (neutral) bis 1 (voll) und ist unabhängig von den anderen mischbar. Weitere Keys nur nach Absprache.
- Proportionen **stilisiert** (größerer Kopf, klare Silhouette), aber **ohne** Übertreibung, die zu Kites Rolle als Mech-Pilotin nicht passt. Höhe 1,75 m.

**Abgrenzung:** Wo Kite neben Mechs steht (Hangar, Boarding), passt das Licht der Welt (PBR) zum Toon-Schatten: **ein einheitliches Licht**, der Toon-Shader liest dieselbe Lichtrichtung.

### 5b. 🆕 NPCs: Lücke in der Modellliste (v1.6)

Bisher stand nur `CHR-CREW` (P2) in der Liste. Die Geschichte hat aber **Gesprächsfiguren** (Briefing, Werkstatt, Kites Trupp), und alle Stimmen kommen später für Kite **und NPCs**. Diese NPCs sind neu aufgenommen. **Alle Designs sind offen (Annahmen)**: vor dem Modellieren 2–3 Skizzen an Noa. Alle im selben **Anime-Stil wie Kite** (5a), gleiche Rig-Konvention, teilen sich wo möglich Körper-Basis und Kleidungsteile.

| ID | Modell | Prio | Größe | Tris LOD0 | Hinweis |
|---|---|---|---|---|---|
| `CHR-CAPTAIN` | Luftschiff-Kapitän/in (Briefing) | P1 | ca. 1,8 m | 40.000 | Gibt Missions-Briefings; Uniform im Stil des Luftschiffs (grün, Messing) |
| `CHR-MECHANIC` | Werkstatt-Meister/in (Werkstatt, Reparatur) | P1 | ca. 1,65 m | 40.000 | Spricht in der Werkstatt, Schürze/Werkzeuggurt, Brille |
| `CHR-SQUAD-A` / `B` | Kites Trupp: 2 Figuren (Mission 1 Story) | P1 | 1,7–1,85 m | 35.000 | Erscheinen in Zwischensequenzen; unterschiedliche Silhouette |
| `CHR-CREW` (Bestand) | Hangar-Crew, 2 Statisten | P2 | 1,7–1,8 m | 25.000 | Statisten ohne Dialog; geteilte Körper und Kleidungsteile |
| `CHR-NPC-EXTRA` | Weitere Story-NPCs nach Bedarf | P2 | – | – | Noa entscheidet; Platzhalter |

**Hinweis:** Der **Widersacher** im Finale ist ein Mech (Crimson Claw, Blue Rapier), kein Mensch. Gibt es einen menschlichen Kommandanten auf der Gegnerseite, fehlt dafür noch ein Modell (Annahme: nein).

## 6. Gegner

Im Spiel gibt es vier Stufen (Tier): Mob (1,8 m, in Massen), Grunt-Mech (2–3 m), Elite (3–5 m), Boss (6+ m). Alle sind **realistisch** (PBR) und dunkler/kantiger als die Spieler-Mechs: gebrochenes Dunkelgrau, Messing-Akzente, schmutziges Metall.

### 6.0 Liste

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `ENM-MOB` | Tier 0: Eisensoldat (Schwert + Schild) | P0 | 1,8 m | 4.000 | art/concept/gameplay-combat.png | Crowd-Gegner, 100+ gleichzeitig. 1 Mesh, 1 Material, vorgebeugte Haltung, Schild mit Runen-Emblem |
| `ENM-MOB-SPEAR` | Tier 0: Speerträger (Variante) | P1 | 1,8 m | 4.000 | art/concept/gameplay-combat.png | Gleiche Basis, anderes Waffen-Attachment |
| `ENM-MOB-CMDR` | Tier 0: Kommandant (Federbusch, Banner) | P1 | 2,0 m | 8.000 | art/concept/gameplay-combat.png | Muss im Getümmel sofort erkennbar sein (Kernschleife: Kommandanten priorisieren) |
| `ENM-GRUNT` | Tier 1: Dampf-Kampfläufer (Grunt Mech) | P0 | 2–3 m | 12.000 | art/concept/gameplay-flight.png (Ziel 624 m) | Annahme: zweibeiniger Läufer mit Kessel und Arm-Waffe; Design offen, erst Konzeptskizze |
| `ENM-HAMMER` | Tier 2: Hammer-Hauptmann | P0 | ca. 4 m | 30.000 | art/concept/gameplay-combat.png (Mech am Fluss) | Schwerer dunkler Mech mit Riesenhammer, Gold-Akzente |
| `ENM-PALADIN` | Tier 3 Boss: Eisen-Paladin (2 Phasen) | P0 | 6 m | 90.000 | – (kein Bild) | Siehe Abschnitt 6.2. Schild zerspringt; Konzept fehlt, vorher Skizze abstimmen **GEÄNDERT v1.2: Hero-Qualität, Nahaufnahme** |
| `ENM-CLAW` | Elite: Crimson Claw | P0 | Annahme 5 m | 80.000 | art/mechs/enemy-elite-crimson-claw.png | Schwanz = Bone-Kette (8), zerfetztes Cape, Klingenklauen. Höhe offen (GDD Q7) **GEÄNDERT v1.2: Boss Mission 3, Hero-Qualität** |
| `ENM-RAPIER` | Elite: Blue Rapier | P0 | Annahme 4 m | 80.000 | art/mechs/enemy-elite-blue-rapier.png | Schlank, Schnabelmaske, Rapier, Mantelschöße als Bone-Ketten. Bild nur Figur verwenden, nicht den Hintergrund **GEÄNDERT v1.2: Boss Mission 3, Hero-Qualität** |
| `ENM-CANNON` | Kanonen-Geschütz / Belagerungsstellung | P0 | ca. 4 m | 8.000 | art/concept/scale-reference-airship.png (Stil) | Schießt beim Absprung auf den Spieler; auch Belagerungsziel für Bastion. Drehbarer Turm als eigener Bone |
| `ENM-HULK` | Zerstörte Mech-Wracks (3 Posen) | P1 | 5–9 m | 15.000 | art/mechs/mech-comparison-chart.png | Aus den Spieler-Teilen zusammengesetzt und beschädigt; Umgebungs-Story in Zone B |


**Kreaturen:**

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `CRT-A` | Kreatur A: Wolf-/Bestien-Typ (realistisch) | P1 | ca. 1,2 m Schulterhöhe | 15.000 | – | Design offen (GDD 7.7). Erst 2–3 Skizzen zur Wahl |
| `CRT-B` | Kreatur B: große Bestie | P2 | ca. 4 m | 35.000 | – | wie oben |


### 6.1 Besonderheiten für die Menge

- **Tier 0 (Mob)** erscheint in Hunderten. Eine Figur = **1 Mesh, 1 Material**, möglichst wenig Dreiecke. Unterschiede (Farbe, Waffe) macht die Engine über Attachments und Shader. Rigge sie einfach (ca. 20 Bones), weil die Animation für die Menge später günstig gemacht werden muss. **(Annahme:** Die Engine nutzt Vertex-Animation oder MultiMesh, das wird im Spiel-Teil entschieden.)
- Alle Gegner brauchen einen **Emissive-Bereich** an Augen und Kernen, sonst sieht man in der Menge nicht, wer gefährlich ist.

### 6.2 Boss „Eisen-Paladin“ (Mission 1)

6 m, „knapp größer als der Spieler“. Phase 1 mit Schild-Ansturm und Greifversuch, Phase 2 nach dem **Schildbruch** mit schnellen Mehrfachangriffen. Es gibt **kein Konzeptbild**, deshalb vor dem Modellieren zwei bis drei Skizzen/Silhouetten zur Wahl an Noa schicken (Annahme: schwerer Plattenritter im Stil der Spieler-Mechs, aber dunkler, mit Schild und zwei Waffen).

Besondere Anforderungen:
- **Schild aus zerspringenden Teilen:** das Schild besteht aus **6–8 vorgeschnittenen Bruchstücken**, die zusammen die Schildform ergeben (Splitter-Modelle `ITM-SHARDS` nutzen dieselbe Form).
- **Warn-Leuchten:** Vor jedem gefährlichen Angriff leuchtet **0,6 Sekunden lang ein Körperteil**. Jedes Körperteil (beide Arme, Beine, Waffen) braucht darum **eine eigene Emissive-Maske**, einzeln ansteuerbar (z. B. Vertex-Farbe oder getrennte UV-Insel pro Teil).

### 6.3 Crimson Claw und Blue Rapier

Zwei Sonder-Gegner (keine Massenware). **Höhe, Mission und Fähigkeiten sind offen** (GDD Frage 7). Annahme: Claw 5 m, Rapier 4 m. Details stehen in der Tabelle, beide Bilder sind sehr genau:
- **Crimson Claw:** dunkelrote Rüstung, gehörnter Helm, rot leuchtende Augen und Brustkern, lange Klingenklauen, **segmentierter Schwanz mit Stachel** (Bone-Kette), zerfetztes Cape.
- **Blue Rapier:** schlanker Automat in Dunkelblau und Gold, langer Schnabel-Maskenkopf, goldene Augen, Rapier, gefiederte Mantelschöße (Bone-Ketten). Das Bild hat einen Hintergrund (Uhr, Balkon), der gehört nicht zum Modell.

### 6.4 Kreaturen

Wilde Monster auf dem Weg zum Missionsziel, man kann sie bekämpfen oder überfliegen, sie lassen Teile und Material fallen. **Designs sind offen.** Bitte vorher Skizzen abstimmen. Die Tabellen führen nur Platzhalter.

## 7. Luftschiff, Umgebung und Items

### Luftschiff

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `SHP-EXT` | Schwerlastluftschiff außen (90 × 30 m) | P0 | 90 × 30 m | 150.000 | art/concept/scale-reference-airship.png | Ballonhülle, Gondel, 3 Propeller (drehbar, eigene Objekte), Bugspitze, Flossen, Landebeine, Hangartor (8 m hoch), Laderampe. Mit LODs |
| `SHP-DOORS` | Hangartor-Flügel + Laderampe (animierbar) | P0 | 8 m Tor | 5.000 | art/concept/scale-reference-airship.png | Eigene Objekte mit Drehpunkt-Bones |
| `SHP-HANGAR` | Hangar-Innenraum: modularer Kit | P0 | ca. 40 × 20 × 14 m | 40.000 | art/concept/scale-reference-airship.png | Boden, Wand, Decke, Träger, Fenster, Pfeiler, Tor 8 m hoch (Breite Annahme 12 m). Für Raum-Culling in Portalen denken |
| `SHP-CRADLE` | 3 Mech-Ständer (5/7/9 m) mit Laufsteg | P0 | bis 10 m | 20.000 | art/mechs/mech-comparison-chart.png | Hängen/Stehen die drei Mechs, Werkstatt-Menü nutzt sie |
| `SHP-PROPS` | Werkstatt-Props (Werkbank, Kran, Regale, Kisten, Fässer, Rohre, Lampen, Banner) | P1 | div. | 30.000 | – | ca. 20 Einzelobjekte, teilen sich 2–3 Material-Sets |
| `SHP-CARGO` | Heck-Laderaum für Bastion (Rampe, Bucht) | P1 | ca. 12 m hoch | 20.000 | – | Bastion (9 m) passt nicht durch das Haupttor (Annahme) |

### Umgebung (Mission 1)

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `ENV-PINE` | Kiefern (3 Varianten + tote Kiefer) | P0 | 8–18 m | 6.000 | art/concept/gameplay-flight.png | Für BBMesh-Cluster-LOD; Nadelbüschel als Alpha-Karten; Billboard als letzte Stufe |
| `ENV-BUSH` | Büsche, Farn, Heidekraut (5) | P0 | 0,3–1,5 m | 1.500 | art/concept/gameplay-flight.png | Für Gras-/Foliage-Streuung |
| `ENV-GRASS` | Grasbüschel (3) + Blumen (2) | P0 | 0,3–0,6 m | 300 | art/concept/gameplay-combat.png | Für BBTerrainFoliage/MultiMesh, Wind-Gewichte per Vertex-Farbe |
| `ENV-ROCK` | Felsen: Findlinge (6) + Flusssteine (4) | P0 | 0,5–4 m | 3.000 | art/concept/gameplay-flight.png | Kachelnde Material, keine eigenen Texturen |
| `ENV-CLIFF` | Klippenteile (6 Stück) | P0 | 5–25 m | 10.000 | art/concept/gameplay-flight.png | Ergänzen das BBTerrain an Wasserfall und Steilwänden |
| `ENV-LOG` | Baumstämme, Stümpfe (4) | P1 | 1–6 m | 1.500 | – |  |
| `ENV-RUINS` | Ruinen-Kit (Mauern, Bögen, Säulen, Treppe, Tor, Schutt, ca. 20 Teile) | P0 | 2–15 m | 8.000 | art/concept/gameplay-flight.png, gameplay-combat.png | Heller Kalkstein (Palette Terrakotta/Messing/Elfenbein); für Zone B; Module rasten im 2-m-Raster ein |
| `ENV-CASTLE` | Burgruine auf dem Hügel (Blickfang) | P0 | ca. 60 m | 60.000 | art/concept/gameplay-flight.png | Muss vom Absprung aus sichtbar sein; starke Silhouette; mit Fern-LOD |
| `ENV-BRIDGE` | Steinbogenbrücke (Fluss) | P1 | ca. 30 m | 10.000 | – | Optionaler Weg beim Übergang |
| `ENV-WINDMILL` | Kriegsbeschädigte Windmühle | P0 | ca. 14 m | 12.000 | – | Umgebungs-Story Zone A; Flügel drehbar/zerbrochen |
| `ENV-CAMP` | Verlassenes Lager am Fluss (Zelte, Kisten, Fässer, Feuerstelle, Wagen) | P1 | div. | 15.000 | – | Optionaler Fund mit Truhe |
| `ENV-FENCE` | Zäune, Pfosten, Karren (je 3) | P2 | 1–3 m | 1.500 | – |  |

### Items

| ID | Modell | Prio | Größe | Tris LOD0 (Ziel) | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `ITM-CHEST` | Beute-Truhe (blaue Stufe) | P0 | 1 m | 4.000 | – | Rarität per Shader (Grau/Blau/Gold); Öffnen-Animation als Bone |
| `ITM-PICKUP` | Teile-Drop (Bergungskiste/Ätherkugel) | P0 | 0,6 m | 1.500 | – | Leuchtet, gut sichtbar aus der Luft |
| `ITM-MATS` | Materialien: Stahlplatte, Ätherkristall, Arkanmessing | P0 | 0,3–0,5 m | 800 | – | Je 1 Mesh, deutlich unterscheidbare Silhouetten, überhöhte Größe |
| `ITM-SHARDS` | Schild-Splitter des Paladins (6–8) | P0 | 0,3–2 m | 300 | – | Für Phasenwechsel-Effekt; Teile der echten Schildform |
| `ITM-DEBRIS` | Schrott und Trümmer von zerstörten Gegnern (8–10) | P1 | 0,1–1 m | 300 | – | Platten, Zahnräder, Gliedmaßen |
| `ITM-PROJ` | Geschosse: Kanonenkugel, Bolzen | P1 | 0,2–0,6 m | 400 | – |  |


- **Luftschiff:** Die „Schwerlastluftschiff“ ist 90 m lang und 30 m hoch, die mobile Basis des Spielers. Man sieht sie beim Absprung von außen, innen liegen Hangar und Werkstatt. Hangartor **8 m hoch**. Das Bild zeigt Ballonhülle mit Goldrippen, grüner Gondel, Messingbeschlägen, 3 Propellern, Laderampe.
- **Hangar-Innenraum:** wird im Spiel per Portal-Culling vom Außenbereich getrennt, baue ihn also als **abgeschlossenen Innenraum**.
- **Umgebung** (Mission 1, „Tal der Schwerter“): Flussental mit Klippen, Wasserfall, Kiefernwald, Ruinen am Hang. Das **Gelände selbst, das Wasser und der Himmel werden von Engine-Modulen erzeugt** (nicht modellieren). Du baust nur die **wiederverwendbaren Module** (Bäume, Felsen, Ruinen, Brücke, Windmühle …). Spätere Missionen nutzen dieselben Module in anderer Anordnung, darum bitte **modular und ohne Unikat-Texturen**.
- **Texturen für Umgebung:** Kachelnde Materialien (Kalkstein, Granit, Moos, Erde, Rinde, Holz, Stoff, Rost, Messing, Ziegel). Ein Teil davon erzeugt der Fork als **Rezepte zur Laufzeit** (spart Speicher). Darum: **UVs für kachelnde Texturen auslegen** (Trimsheets/Tiling), keine einzelnen 2K-Unikat-Texturen pro Ruinenstück.

## 8. Prioritäten und Reihenfolge

**P0** = nötig für die spielbare Mission 1 (mindestens 30 Minuten). **P1** = macht die Mission abwechslungsreicher. **P2** = nur bei Zeit. Die Jam dauert bis 28. Januar, Klassen-Teile sind der größte Posten, darum:

1. **Pipeline-Test zuerst (klein anfangen):** Klinge-Skelett, Helm und Torso bauen, in Godot importieren, Teile tauschen, Anschlüsse prüfen. Erst wenn das sitzt, die übrigen Teile bauen. (Das GDD nennt die Modellier-Arbeit als hohes Risiko, Risiko R9.)
2. Klinge komplett (P0), dann Eisensoldat, Tal-Umgebung, Hammer-Hauptmann.
3. Falke und Bastion komplett (P0).
4. Boss, Kanone, Luftschiff und Hangar (P0).
5. P1 und P2.

Anzahl in der Liste (v1.0): 82 Einträge, davon 57 P0, 18 P1, 7 P2. Mit dem Nachtrag v1.2 siehe Abschnitt 12.4. P1/P2-Mech-Varianten sind je ein Eintrag für 8 Teile einer Klasse.

## 9. Was du **nicht** bauen musst

Gelände (`BBTerrain`), Wasser (`BBWater`), Himmel, Wasserfall, Partikel-Effekte (Funken, Schubdüsen-Flamme, Rauch), UI und HUD, Vorschaubilder der Teile (werden beim ersten Start im Spiel gerendert, **nicht** als `_thumb.png` liefern; das GDD widerspricht sich hier, dies ist die spätere Festlegung), Animationen (kommen gesondert), Audio.

## 10. Lieferumfang und Regeln

**Einheiten und Achsen:** 1 Blender-Einheit = 1 m, Maßstab nach Anwendung (Scale = 1). **+Y Up** beim glTF-Export. Ursprung bei Figuren und Mechs **zwischen den Füßen am Boden**. Blickrichtung: Blender −Y (Standard), die Engine dreht beim Import.

**Ordner und Namen:**
```
Blender-Objekt:   klinge_helm_default
Export:           game/assets/parts/klinge/helm/default.glb
Teil-Ressource:   game/assets/parts/klinge/helm/default.tres    (legt das Spiel-Team an)
Andere Modelle:   game/assets/models/<kategorie>/<name>.glb
Quelldateien:     blender/<kategorie>/<name>.blend              (zum Weiterarbeiten mitliefern)
```
Slots im Dateinamen: `helm`, `torso`, `l_shoulder`, `r_shoulder`, `l_arm`, `r_arm`, `l_leg`, `r_leg`.

**Export-Einstellungen (Blender glTF):** Mesh zusammen mit dem Klassen-Skelett exportieren (wegen der Skin-Gewichte). Modifier anwenden. **Keine Shape Keys.** Vertex-Farben einschließen. Animationen nicht in den Teilen, sondern im Skeleton-Szene.

**LOD:** Godot erzeugt LODs beim Import automatisch. Wo dabei die Silhouette bricht (Federbusch, Klauen, dünne Stangen), eine **eigene Low-Version** anlegen und mitliefern (`_lod1`).

**Abnahme pro Modell (Checkliste):**
- [ ] Maßstab stimmt (Höhe aus der Tabelle, Bild als Maßstab)
- [ ] Origin/Achsen wie oben, Scale = 1, Transform angewendet
- [ ] Dreieckszahl im Ziel (Tabelle), Draw-Call-Budget eingehalten
- [ ] UVs ohne Überlappung (außer gewollt kachelnd), Texel-Dichte einheitlich innerhalb eines Mechs
- [ ] Teile einer Klasse: Anschluss-Loops identisch (mit `connector_object` geprüft)
- [ ] Rig: Starre Gewichte, jede Vertex-Gruppe genau ein Bone, Bone-Namen aus 4.3
- [ ] Texturen benannt und im richtigen Format (4.8)
- [ ] Teile der Slots r/l Bein, r/l Arm, Torso, l Schulter: `trophy_mount` + freie Montagefläche (4.7c)
- [ ] Spieler-Mechs: Innenhülle im selben Mesh/Material (≤ 10 % der Tris), `_wear.png` RGB, keine aufgerissenen Stellen am Anschlussring (4.7b)
- [ ] Spieler-Mechs: `_mask.png` vorhanden, Albedo der Farbbereiche neutral grau, Kristall nicht in der Maske (4.7a)
- [ ] Im Godot-Import geprüft (nicht nur in Blender)

**Herkunft und KI-Werkzeuge (Jam-Regel):** Die Jam verlangt, **alle verwendeten KI-Werkzeuge anzugeben** und **fremdes Material offenzulegen**. Führe deshalb pro Modell ein kurzes Protokoll (`docs/asset-log.md`): Datum, Modell-ID, womit erstellt (Werkzeug, Version, Prompt), ob Fremdmaterial (Lizenz, Quelle) verwendet wurde. Keine Assets ohne klare Lizenz übernehmen. Die Commit-Historie bleibt unverändert, sie dient als Zeitnachweis.

## 11. Offene Punkte (Annahmen, die Noa bestätigen sollte)

1. Höhe, Mission und Fähigkeiten von Crimson Claw und Blue Rapier (GDD Frage 7), auch ob einer den Boss ersetzt.
2. Designs der Kreaturen, des Grunt-Mechs und des Eisen-Paladins (kein Bild vorhanden).
3. Dreiecks-Budgets für Falke und Bastion (nur Klinge ist im GDD beziffert).
4. Zuordnung Hüfte → Torso, Hand → Arm, Fuß → Bein und Cape → Torso.
5. Ob Kite im Cockpit gezeigt wird (GDD Frage 6) und ob Bastions Schild ein zweites Attachment bekommt (GDD kennt nur einen Waffen-Socket).
6. Breite des Haupttors im Hangar (nur Höhe 8 m bekannt).
7. Visier oder Kopfhörer bei Kite.

## 12. Nachtrag v1.2 (NEU): Missionen 2 und 3 und cineastische Bosse

### 12.1 Die drei Missionen

| | Mission 1 | Mission 2 | Mission 3 |
|---|---|---|---|
| Name | Tal des Schwertes | Die Messingschmiede | Der dreizehnte Schlag |
| Ort | Flusstal, Ruinen (Abschnitt 7) | Industrieschlucht: Gießereien, Schienen, Kräne, Fluss aus flüssiger Schlacke | Feindliche Himmelsfestung in Sturmwolken, Anflug per Luftschiff |
| Boss | Eisen-Paladin (6 m) | **Schmiede-Koloss (12 m)**, langsam, Schwachstellen an Rohren und Beinen | **Crimson Claw und Blue Rapier** als Duell in zwei Phasen, danach der Äther-Kern |
| Neue Gegner | – | Schildsoldaten, Laufsteg-Geschütze (Dampf-Kampfläufer = `ENM-GRUNT`, schon in der Liste) | Flugdrohnen, beide Elite-Gegner |
| Spielzeit | ca. 15 min | ca. 12 min | ca. 13 min |

Jede Mission ist **eine breite Karte aus wiederverwendbaren Modulen**. Bestehende Module (Felsen, Ruinen, Gegner) werden wiederverwendet, darum nur **zusätzliche** Modelle unten. Der Fluss aus Schlacke ist ein Shader, kein Modell. Die Story (kurz): Die Truppe findet die neuen Äther-Läufer des Reichs, zerstört deren Quelle (die Gießerei) und besiegt in der Himmelsfestung den „dreizehnten Schlag“. Am Ende zerspringt der Kern, das Luftschiff fliegt aus dem Sturm.

### 12.2 Neue Modelle
Die Tabellen zeigen nur neue Einträge. Die drei geänderten Bosse stehen oben in ihren alten Tabellen (mit „GEÄNDERT v1.2“).

**Mission 2 und zugehörige Gegner:**

| ID | Modell | Prio | Größe | Tris LOD0 | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `M2-FOUNDRY` | Gießerei-Halle: modularer Kit (Wände, Laufstege, Rohre, Treppen, Lüfter, Tore) | P0 | Halle ca. 80 × 40 × 30 m | 60.000 | – | Messing, Kupfer, rußiges Metall; Module im 2-m-Raster; Laufstege tragen Geschütze |
| `M2-CRANE` | Kranturm (für Falkes Haken) | P0 | ca. 40 m | 20.000 | – | Haken greift an Ausleger und Gitterwerk: klare, stabile Ankerpunkte |
| `M2-RAIL` | Schienen-Kit + Zugwagen (bewegliche Plattform) + Lok | P0 | Wagen 12 m | 25.000 | art/concept/scale-reference-airship.png (Dampflok als Stilbezug) | Wagen als eigene Objekte, Räder drehbar |
| `M2-RAILBRIDGE` | Eisenbahnbrücke über die Schlucht (modular) | P0 | ca. 60 m | 15.000 | – |  |
| `M2-FURNACE` | Hochofen / Schmelzofen (groß, mit Schlackeausfluss) | P0 | ca. 20 m | 25.000 | – | Glut als Emissive-Maske; flüssige Schlacke ist ein Shader, kein Modell |
| `M2-STACKS` | Schornsteine, Rohrbrücken, Silos, Schuppen (ca. 10 Teile) | P1 | 5–40 m | 15.000 | – | Kulisse der Schlucht |
| `M2-SMELTER` | Seitengebäude Schmelze (Fund mit Beute) | P1 | ca. 15 m | 15.000 | – | Optionaler Bereich |
| `M2-ROCKS` | Klippenteile der Schlucht (dunkler, rußig, 4 Stück) | P1 | 5–25 m | 8.000 | art/concept/gameplay-flight.png (Form) | Variante von ENV-CLIFF |
| `ENM-MOB-SHIELD` | Tier 0: Schildsoldat (großes Turmschild) | P0 | 1,9 m | 5.000 | art/concept/gameplay-combat.png | Schild ist die Schwachstelle für Bastions Hammer; Schild als Attachment |
| `ENM-TURRET` | Laufsteg-Geschütz (klein, drehbar) | P0 | ca. 2 m | 6.000 | – | Sitzt auf Laufstegen; anders als die große Kanone ENM-CANNON; Drehbone + Rohr-Rückstoß-Bone |
| `ENM-COLOSSUS` | Boss Mission 2: Schmiede-Koloss | P0 | 12 m | 150.000 | – | Langsam, Schwachstellen an Rohren und Beinen. Kein Bild: erst Skizzen. Schwachstellen als **getrennte, zerstörbare Teile** mit Schadens-Variante; Nahaufnahme-tauglich; Glut-Emissive; Details unten |

**Mission 3, Gegner und Sonstiges:**

| ID | Modell | Prio | Größe | Tris LOD0 | Referenz | Hinweis |
|---|---|---|---|---|---|---|
| `M3-FORTRESS` | Himmelsfestung: Kit (Plattformen, Brücken, Docks, Türme, Mauern, Hof) | P0 | Plattformen 30–100 m | 80.000 | art/concept/scale-reference-airship.png (Stil) | Schwebende Inseln mit Messing- und Stahlbauten, dunkler als die Spieler-Welt; Unterseite modellieren (man fliegt darunter) |
| `M3-CLOUDS` | Sturmwolken-Karten / Wolkenwand (8 Stück) | P0 | groß | 500 | – | Karten mit Alpha; Volumen macht evtl. die Engine, Karten als Fallback |
| `ENM-DRONE` | Tier 1: fliegende Drohne (Flugeinheit) | P0 | ca. 2 m | 8.000 | art/concept/gameplay-flight.png (Ziel 624 m: kleine Flugeinheit) | Neu in Mission 3; Rotoren/Düsen als Bones; Emissive an Auge und Düse |
| `ENM-AETHERCORE` | Äther-Kern (finales Ziel, in Bruchstücken zerspringend) | P0 | ca. 8 m | 50.000 | art/characters/pilot-kite.png (Kristall-Stil) | Riesiger Kristall in Messinghalterung, Phase-Ende: **vorgeschnittene Bruchstücke** (20–30) für die Zerstörung; Emissive |
| `M3-ARENA` | Duell-Hof für Blue Rapier (Uhrenturm, Marmorboden mit Stern, Geländer) | P1 | ca. 40 × 40 m | 40.000 | art/mechs/enemy-elite-blue-rapier.png (Hintergrund als Stimmung) | Ornamentaler Kampfplatz; im Bild sieht man große Uhr, Säulen, Balkon |
| `M3-DOCKPROPS` | Andockstation: Feind-Luftschiff (nur Hülle), Kräne, Kisten (ca. 10 Teile) | P2 | div. | 30.000 | – | Kulisse beim Absprung |
| `SHARED-RUINKIT2` | Zusätzliche Fels-/Ruinen-Teile (wiederverwendbar, ca. 10) | P1 | 2–15 m | 8.000 | – | Für alle Missionen |
| `CIN-SHATTER` | Zerstörungs-Teile für Finishing-Moves (Boss-Schildsplitter, Rüstungsstücke, 20 Stück) | P1 | 0,2–2 m | 400 | – | Für cineastische Todesszenen der Bosse |

### 12.3 Cineastische Bosse (Nahaufnahme)

Noa will **beeindruckende, filmische Kämpfe und Szenen**. Bosse (Eisen-Paladin, Schmiede-Koloss, Crimson Claw, Blue Rapier, Äther-Kern) und auch die Spieler-Mechs werden in Zwischensequenzen und Kampfkameras **aus wenigen Metern gezeigt**. Darum gilt für sie:

- **Hero-Qualität** am nächsten LOD: höhere Dreiecksbudgets (Tabellen oben), echte Modellierung von Kleindetails (Nieten, Rohre, Gravuren, Fugen), keine Detail-nur-im-Normalmap-Tricks bei sichtbaren Silhouetten.
- **Texturen:** Bosse dürfen **2 × 2048** pro Hauptteil haben (Albedo, Normal, ORM). Annahme, das Speicherlimit (512 MB Download) beachten und Boss-Texturen dafür auf das Nötigste beschränken.
- **Rig für Nahaufnahme:** Finger, Kiefer/Maske, Augen-Emissive, Cape- und Schwanzketten, Nebenbones für Federn und Mantelschöße. Bosse müssen auch **ruhig stehen** (Idle) überzeugend aussehen.
- **Aufbau in zerstörbare Teile:** Schilde, Rohre, Hörner und Schwachstellen sind eigene Objekte mit **Schadens-Variante** (abgebrochen, aufgerissen) für Phasenwechsel und Finishing-Moves. Dazu die Splitter `CIN-SHATTER`.
- **Emissive-Steuerung pro Körperteil** (Warn-Leuchten, Glut, Kristall) wie beim Eisen-Paladin (6.2).
- **Schmiede-Koloss (12 m):** Vor dem Modellieren **2–3 Silhouetten-Skizzen** an Noa. Größenvergleich: 12 m, also gut ein Drittel höher als Bastion (9 m). Schwachstellen (Rohre, Beingelenke) müssen **gut lesbar** sein (Glühen, Dampf, Messingfarbe).
- **Crimson Claw und Blue Rapier** sind jetzt Hauptbosse, ihre Referenzbilder sind die Vorlage; in der Nahaufnahme zählen Gesicht/Maske, Klauen und Rapier-Details. Wenn ein Detail im Bild unscharf ist: nachfragen statt raten.
- Die **Spieler-Mechs** bleiben bei ihren Budgets (Klinge 80k). Helm und Torso dürfen am nächsten LOD die Detaildichte eines Bosses haben (Annahme), wenn sie im Budget bleiben.

### 12.4 Neue Reihenfolge

Gilt zusätzlich zu Abschnitt 8. Reihenfolge nach Mission: **Mission 1 zuerst** (alle P0 wie bisher). Dann Mission 2, dann Mission 3. Bosse (besonders Koloss, Claw, Rapier) brauchen Konzeptskizzen vorab, damit keine Arbeit verloren geht. Die Modelllisten-Summe ist jetzt **101 Einträge** (P0: 71, P1: 22, P2: 8). Bei Zeitnot kann Mission 3 kleiner ausfallen (z. B. ohne `M3-ARENA` und `M3-DOCKPROPS`).

### 12.5 Neue offene Punkte (Annahmen)
1. Aussehen des Schmiede-Kolosses, der Flugdrohne und des Schildsoldaten (keine Bilder).
2. Crimson Claw 5 m, Blue Rapier 4 m (Höhen unbestätigt).
3. Ob der Äther-Kern ein eigenes Gegner-Objekt ist oder Teil der Festungs-Kulisse (Annahme: eigenes Objekt).
4. Boss-Texturen 2 × 2048 sind eine Annahme und hängen vom Speicherbudget ab.

### 12.6 🆕 Nachtrag v1.4: Modelle für Schaden und Reparatur

| ID | Modell | Prio | Größe | Tris LOD0 | Hinweis |
|---|---|---|---|---|---|
| `ITM-REPAIR` | Reparatur-Gel-Behälter (Arbeitstitel, Name offen), zum Mitnehmen | P0 | 0,4 m | 1.500 | Dose/Spritze oder Kartusche, türkis-durchscheinendes Gel, Messing/Elfenbein-Stil der Mechs; als Pickup in der Welt und als Gegenstand im Menü lesbar; Gel-Füllstand per Shader |
| `ITM-REPAIR-EMPTY` | leerer Behälter / Verbrauchs-Stufen | P1 | 0,4 m | 1.200 | gleiche Form, leer; Variante mit Füllstandsanzeige |
| `SHP-REPAIRSTATION` | Reparatur-Station im Hangar (Arm mit Düse) | P1 | ca. 3 m | 8.000 | Für Werkstatt und Zwischensequenzen; Düsen-Bone, Schlauch als Bone-Kette |
| `MECH-KLINGE-PLATES` | Klinge: lose Panzerplatten-Splitter (4–6) | P1 | 0,2–0,8 m | 300 | von allen Klinge-Teilen gemeinsam genutzt |
| `MECH-FALKE-PLATES` | Falke: lose Panzerplatten-Splitter (4–6) | P1 | 0,2–0,8 m | 300 | wie oben |
| `MECH-BASTION-PLATES` | Bastion: lose Panzerplatten-Splitter (4–6) | P1 | 0,3–1,2 m | 400 | wie oben |

**Geändert (keine neuen Zeilen):** Alle 24 Standard-Mech-Teile (`MECH-*-DEF`) und die Varianten `MECH-*-ALT1/ALT2` bekommen **Innenhülle** und **Schadens-Textur**. In der CSV steht dort „GEÄNDERT v1.4“.

**Offen (Annahmen):** Name des Gels. Ob auch Waffen, Schild und Cape Schaden zeigen (Annahme: Waffen und Schild ja, nur als Textur, ohne Innenhülle; Cape reißt per Shader).

### 12.7 🆕 Nachtrag v1.5: Boss-Belohnungs-Aufsätze

| ID | Modell | Prio | Größe | Tris LOD0 | Hinweis |
|---|---|---|---|---|---|
| `TRO-HAMMERSCHLAG` | Aufsatz: Hammerschlag (r. Bein, Mission 1) | P0 | 0,3–0,6 m | 2.000 | vorläufig; Details in 4.7c |
| `TRO-AUFWIND` | Aufsatz: Aufwind (l. Bein, Mission 1) | P0 | 0,3–0,6 m | 2.000 | vorläufig |
| `TRO-GLUTKLINGE` | Aufsatz: Glutklinge (r. Arm, Mission 2) | P0 | 0,3–0,6 m | 2.000 | vorläufig; Glut emissiv |
| `TRO-KESSELDRUCK` | Aufsatz: Kesseldruck (Torso, Mission 2) | P0 | 0,3–0,6 m | 2.000 | vorläufig; flach, **kein Tank** |
| `TRO-FUNKE` | Aufsatz: Letzter Funke (l. Schulter, Mission 3) | P0 | 0,3–0,6 m | 2.000 | vorläufig; türkiser Splitter emissiv |
| `TRO-KLINGENTANZ` | Aufsatz: Klingentanz (l. Oberarm, Mission 3) | P0 | 0,3–0,6 m | 2.000 | vorläufig |

**Reihenfolge:** Für den ersten Test (nur Klinge) genügen `TRO-HAMMERSCHLAG` und `TRO-AUFWIND` plus die `trophy_mount` an Klinge-Beinen. Die anderen vier folgen mit den Missionen 2 und 3.

**Geändert (keine neuen Zeilen):** Die Standard-Teile (und Varianten) von rechtem Bein, linkem Bein, rechtem Arm, Torso, linker Schulter und linkem Arm aller drei Klassen bekommen Montagefläche und `trophy_mount`. In der CSV „GEÄNDERT v1.5“.

**Nicht zu modellieren:** der goldene Schubdüsen-Schweif nach dem letzten Boss (Effekt).
