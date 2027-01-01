#!/usr/bin/env python3
"""Draws the three mission layout plans (top view + height profile) into docs/levels/*.svg.

World axes are those of game/src/mission/ValleyTerrain.gd: the drop point is (0, 0), the player
moves toward -Z. On the plan the drop is on the left, so world z grows to the left and the
player's right-hand side (+x) is at the bottom. All values are metres.

Usage: python3 tools/levels/make_maps.py
"""

from math import cos, sin
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[2] / "docs" / "levels"

SCALE = 1.4  # pixels per metre, identical on all three plans
WIDTH = 1600
LEFT = 70
TOP = 90

TEXT = "#e8edf2"
MUTED = "#9aa7b4"
PATH = "#ffffff"
ROUTE = {"klinge": "#f2c14e", "falke": "#6fc3ff", "bastion": "#ff6b6b"}
GATE = "#5ee08a"


class Plan:
    def __init__(self, title, subtitle, dist_from, dist_to, half_width, legend_rows):
        self.d0, self.d1, self.half = dist_from, dist_to, half_width
        self.map_w = (dist_to - dist_from) * SCALE
        self.map_h = 2 * half_width * SCALE
        self.profile_top = TOP + self.map_h + 60
        self.profile_h = 150
        self.legend_top = self.profile_top + self.profile_h + 60
        self.height = self.legend_top + legend_rows * 30 + 60
        self.items = [
            f'<rect width="{WIDTH}" height="{self.height:.0f}" fill="#10151c"/>',
            self._text(LEFT, 38, title, 30, TEXT, bold=True),
            self._text(LEFT, 68, subtitle, 18, MUTED),
        ]

    # ---------------------------------------------------------------- coordinates
    def px(self, x, z):
        return LEFT + (-z - self.d0) * SCALE, TOP + (x + self.half) * SCALE

    def _text(self, x, y, s, size=18, fill=TEXT, anchor="start", bold=False, halo=False):
        weight = ' font-weight="bold"' if bold else ""
        outline = ' stroke="#10151c" stroke-width="4" paint-order="stroke"' if halo else ""
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="DejaVu Sans, sans-serif" '
                f'font-size="{size}" fill="{fill}" text-anchor="{anchor}"{weight}{outline}>'
                f'{escape(s)}</text>')

    # ---------------------------------------------------------------- map shapes
    def rect(self, x0, x1, z0, z1, fill, stroke="none", sw=1.5, opacity=1.0, rx=0, dash=""):
        a, b = self.px(x0, z0), self.px(x1, z1)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<rect x="{min(a[0], b[0]):.1f}" y="{min(a[1], b[1]):.1f}" '
            f'width="{abs(a[0] - b[0]):.1f}" height="{abs(a[1] - b[1]):.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}" rx="{rx}"{d}/>')

    def circle(self, x, z, r, fill, stroke="none", sw=1.5, opacity=1.0, dash=""):
        cx, cy = self.px(x, z)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * SCALE:.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}"{d}/>')

    def label(self, x, z, s, size=17, fill=TEXT, anchor="middle"):
        cx, cy = self.px(x, z)
        self.items.append(self._text(cx, cy, s, size, fill, anchor, halo=True))

    def route(self, points, colour, width=3.5, dash="9 7", arrow=True):
        pts = [self.px(x, z) for x, z in points]
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<polyline points="{d}" fill="none" stroke="{colour}" stroke-width="{width}" '
            f'stroke-linejoin="round"{da}/>')
        if arrow:
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1.0
            ux, uy = (bx - ax) / length, (by - ay) / length
            self.items.append(
                f'<polygon points="{bx:.1f},{by:.1f} {bx - 13 * ux - 7 * uy:.1f},'
                f'{by - 13 * uy + 7 * ux:.1f} {bx - 13 * ux + 7 * uy:.1f},'
                f'{by - 13 * uy - 7 * ux:.1f}" fill="{colour}"/>')

    def marker(self, x, z, number):
        cx, cy = self.px(x, z)
        self.items.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="15" fill="#10151c" '
                          f'stroke="{TEXT}" stroke-width="2.5"/>')
        self.items.append(self._text(cx, cy + 6, str(number), 17, TEXT, "middle", bold=True))

    def checkpoint(self, x, z):
        cx, cy = self.px(x, z)
        self.items.append(f'<polygon points="{cx},{cy - 11} {cx + 11},{cy} {cx},{cy + 11} '
                          f'{cx - 11},{cy}" fill="{GATE}" stroke="#10151c" stroke-width="2"/>')

    def gate(self, z, half=None):
        half = self.half if half is None else half
        self.route([(-half, z), (half, z)], GATE, 2.5, "4 5", arrow=False)

    def anchor(self, x, z):
        cx, cy = self.px(x, z)
        self.items.append(f'<path d="M{cx - 7},{cy}H{cx + 7}M{cx},{cy - 7}V{cy + 7}" '
                          f'stroke="{ROUTE["falke"]}" stroke-width="3.5"/>')

    def jet(self, x, z):
        cx, cy = self.px(x, z)
        self.items.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="10" fill="#cfe9f2"/>')
        self.items.append(f'<path d="M{cx},{cy - 6}L{cx + 6},{cy + 4}H{cx - 6}Z" fill="#10151c"/>')

    def loot(self, x, z):
        cx, cy = self.px(x, z)
        self.items.append(self._text(cx, cy + 9, "★", 27, "#f2c14e", "middle", halo=True))

    def new(self, x0, x1, z0, z1, fill, rx=3):
        """A proposed piece: dashed yellow outline."""
        self.rect(x0, x1, z0, z1, fill, "#ffe27a", 2.5, 1.0, rx, "7 5")

    def old(self, x0, x1, z0, z1):
        """Built today and to be changed: dotted red outline."""
        self.rect(x0, x1, z0, z1, "none", "#ff6b6b", 2.5, 1.0, 2, "3 4")

    # ---------------------------------------------------------------- below the map
    def frame(self):
        """Scale ticks every 100 m and the direction note."""
        y = TOP + self.map_h
        d = 0
        while d <= self.d1:
            x = LEFT + (d - self.d0) * SCALE
            self.items.append(f'<path d="M{x:.1f},{y}v8" stroke="{MUTED}" stroke-width="1.5"/>')
            self.items.append(self._text(x, y + 28, f"{d} m", 15, MUTED, "middle"))
            d += 100
        self.items.append(self._text(LEFT + self.map_w, TOP - 10,
                                     "flight direction →   (bottom = player's right)", 15,
                                     MUTED, "end"))

    def profile(self, segments, max_h, notes=()):
        """segments: (dist_from, dist_to, height) of the critical path floor."""
        top, h = self.profile_top, self.profile_h
        base = top + h - 20
        k = (h - 45) / max_h
        self.items.append(self._text(LEFT, top + 2, "Height of the critical path (m)", 16, MUTED))
        self.items.append(f'<path d="M{LEFT},{base}H{LEFT + self.map_w:.0f}" stroke="#2c3947" '
                          f'stroke-width="1"/>')
        for a, b, height in segments:
            x0 = LEFT + (a - self.d0) * SCALE
            x1 = LEFT + (b - self.d0) * SCALE
            y = base - height * k
            self.items.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{x1 - x0:.1f}" '
                              f'height="{max(3.0, base - y + 3):.1f}" fill="#5b6b7c"/>')
        for dist, height, text in notes:
            x = LEFT + (dist - self.d0) * SCALE
            self.items.append(self._text(x, base - height * k - 8, text, 15, TEXT, "middle"))

    def legend(self, rows):
        y = self.legend_top
        keys = [(PATH, "critical path (every mech)"), (ROUTE["klinge"], "Klinge shortcut"),
                (ROUTE["falke"], "Falke hook route"), (ROUTE["bastion"], "Bastion break-through"),
                (GATE, "gate trigger / ◆ checkpoint")]
        x = LEFT
        for colour, text in keys:
            self.items.append(f'<path d="M{x},{y - 28}h34" stroke="{colour}" stroke-width="5"/>')
            self.items.append(self._text(x + 42, y - 22, text, 15, MUTED))
            x += 72 + len(text) * 8.6
        x = LEFT
        for colour, dash, text in (("#ffe27a", "7 5", "proposed change"),
                                   ("#ff6b6b", "3 4", "built today, to be changed"),
                                   (MUTED, "", "everything else: as built")):
            da = f' stroke-dasharray="{dash}"' if dash else ""
            self.items.append(f'<path d="M{x},{y + 2}h34" stroke="{colour}" stroke-width="3"{da}/>')
            self.items.append(self._text(x + 42, y + 8, text, 15, MUTED))
            x += 72 + len(text) * 8.6
        y += 30
        half = (len(rows) + 1) // 2
        for i, (number, text) in enumerate(rows):
            col, row = (0, i) if i < half else (1, i - half)
            self.items.append(self._text(LEFT + col * 760, y + 18 + row * 30,
                                         f"{number}  {text}", 18))

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{self.height:.0f}" '
               f'viewBox="0 0 {WIDTH} {self.height:.0f}">\n' + "\n".join(self.items) + "\n</svg>\n")
        (OUT / name).write_text(svg, encoding="utf-8")


def mission_1():
    p = Plan("Mission 1 — The Valley of Sword",
             "As built (ValleyTerrain.gd, Mission01.gd) plus proposed fixes. Target about 15 min.",
             -60, 880, 210, 4)
    p.rect(-210, 210, 60, -880, "#2f4029", "#8b857c", 10)
    p.rect(-210, 210, -375, -415, "#1f6178")
    p.label(-165, -395, "river 40 m", 15)
    for x in (-188, 188):
        for z in range(-20, -720, -55):
            p.circle(x, z, 9, "#1c5230")
    p.rect(-60, 60, -810, -870, "#5a5648", "#8b857c")
    # zones
    p.circle(0, -230, 60, "#b8433a", "#ff8a7a", 2, 0.35)
    p.rect(-150, 150, -470, -650, "#8f8a7d", "#c9c3b4", 1.5, 0.22, 10)
    p.circle(0, -560, 60, "#b8433a", "#ff8a7a", 2, 0.35)
    p.rect(-50, 50, -720, -820, "#7a7468", "#e8edf2", 2, 1.0, 6)
    p.label(-28, -230, "Zone A · 34 enemies")
    p.label(-28, -560, "Zone B · 50 enemies")
    p.label(25, -770, "Iron Paladin")
    p.label(-82, -800, "castle hill (weenie)", 15)
    p.label(38, -770, "100 × 100 m", 14, MUTED)
    p.rect(-94, -86, -226, -234, "#8a6a4a")
    p.label(-110, -230, "windmill", 14, MUTED)
    for x, z in ((-70, -520), (-25, -532), (20, -544), (65, -556)):
        p.rect(x - 3, x + 3, z + 4, z - 5, "#4d5566", "#aeb6c4", 1)
    # camp: built position and proposed one
    p.old(142, 158, -387, -403)
    p.label(182, -422, "camp as built: in the river", 14, "#ff9d9d", "start")
    p.loot(150, -350)
    p.label(182, -345, "camp, proposed", 14)
    # bridge proposal
    p.new(-46, -34, -372, -418, "#b9ac92")
    p.label(-62, -395, "bridge (new)", 14)
    p.gate(-440)
    p.gate(-710)
    p.route([(0, -20), (-10, -230), (-40, -375), (-40, -418), (0, -560), (0, -715), (0, -745)],
            PATH, 4.5, "")
    p.route([(0, -250), (70, -330), (140, -350), (60, -450), (20, -520)], ROUTE["klinge"])
    p.checkpoint(0, -30)
    p.checkpoint(0, -440)
    p.checkpoint(0, -710)
    for n, (x, z) in enumerate(((-28, -20), (-58, -185), (150, -320), (22, -440), (-62, -600),
                                (-34, -745)), 1):
        p.marker(x, z, n)
    p.frame()
    p.profile([(-40, 375, 0), (375, 415, -4), (415, 870, 0)], 60,
              [(20, 40, "drop from 260 m ↓"), (395, 0, "river −4")])
    p.legend([(1, "Drop: fall from the airship, learn THRUST, land"),
              (2, "Zone A: 3 waves, first 90 s passive"),
              (3, "Side camp: refill Aether Gel"),
              (4, "Cross the river (gate + checkpoint)"),
              (5, "Zone B: ruins, wrecked mechs, 3 waves"),
              (6, "Checkpoint, then Iron Paladin")])
    p.save("mission-1.svg")


def mission_2():
    p = Plan("Mission 2 — The Brass Foundry",
             "Built blockout (FoundryTerrain.gd, Mission02.gd) plus proposed fixes. Target about 12 min.",
             -50, 945, 150, 4)
    p.rect(-150, 150, 60, -940, "#15110f", "#6f655c", 10)
    p.rect(-150, 150, 60, -360, "#453c35")
    p.rect(-150, 150, -480, -920, "#4a423c")
    # slag: built river in the middle, proposed to reach both banks
    p.rect(-150, 150, -360, -480, "#a8481a")
    p.rect(-150, 150, -395, -445, "#d9621e")
    p.old(-148, 148, -361, -394)
    p.old(-148, 148, -446, -479)
    p.label(105, -378, "no floor today", 14)
    p.label(105, -462, "no floor today", 14)
    for z0, z1 in ((-355, -390), (-410, -440), (-460, -485)):
        p.new(-12, 12, z0, z1, "#b9ac92")
    p.label(-34, -425, "rail bridge, 20 m gaps", 14)
    for i in range(6):   # crane towers, 60 m
        x, z = -110 + i * 44, -420 + (28 if i % 2 == 0 else -28)
        p.rect(x - 3, x + 3, z + 3, z - 3, "#a07a24", "#e8edf2", 1)
        p.anchor(x, z - 9)
    # rail yard
    for x in (-12, 12):
        p.route([(x, -100), (x, -355)], "#b7a892", 3, "3 6", arrow=False)
    for i in range(6):
        x, z = (-12 if i % 2 == 0 else 12), -230 + 70 - i * 28
        p.rect(x - 2.5, x + 2.5, z + 7, z - 7, "#8a5a38", "#e8edf2", 1)
    p.circle(0, -230, 60, "#b8433a", "#ff8a7a", 2, 0.35)
    p.label(-40, -230, "Zone A · 34 enemies (plan: 70)")
    # smelter
    p.new(100, 138, -305, -345, "#6b5642")
    p.loot(119, -325)
    p.label(119, -288, "smelter (new)", 14)
    # hall
    p.circle(0, -600, 60, "#b8433a", "#ff8a7a", 2, 0.35)
    p.label(-26, -600, "Zone B · 50 (plan: 90)")
    for x in (-82, 82):
        p.new(x - 3, x + 3, -515, -700, "#c58b4b", 1)
        for z in (-545, -610, -675):
            p.rect(x - 4, x + 4, z + 4, z - 4, "#ff6b6b")
    p.label(-96, -608, "catwalks 8 m + turrets (new)", 14)
    # boss floor
    p.rect(-60, 60, -760, -880, "#5d4f44", "#e8edf2", 2, 1.0, 6)
    for i in range(8):
        a = i / 8 * 6.283185
        x, z = 62 * cos(a), -820 + 62 * sin(a)
        p.rect(x - 2.5, x + 2.5, z + 2.5, z - 2.5, "#2a2724", "#c9b59c", 1.5)
    p.rect(-20, 20, -810, -850, "#262019", "#d9621e", 2)
    p.label(-38, -820, "Colossus, 12 m")
    p.label(36, -820, "120 × 120 m", 14, MUTED)
    # routes and gates
    p.gate(-510)
    p.gate(-750)
    p.route([(0, -20), (0, -355), (0, -490), (0, -640), (0, -755), (0, -795)], PATH, 4.5, "")
    p.route([(35, -270), (45, -340), (45, -520)], ROUTE["klinge"])
    p.route([(-30, -340), (-66, -383), (-110, -455), (-100, -500)], ROUTE["falke"])
    p.route([(20, -285), (70, -320), (104, -325)], ROUTE["bastion"])
    p.checkpoint(0, -30)
    p.checkpoint(0, -510)
    p.checkpoint(0, -750)
    for n, (x, z) in enumerate(((-26, -30), (-70, -170), (-62, -420), (128, -365), (40, -565),
                                (-54, -745)), 1):
        p.marker(x, z, n)
    p.frame()
    p.profile([(-30, 355, 0), (355, 390, 0), (410, 440, 0), (460, 485, 0), (485, 920, 0)], 60,
              [(20, 30, "drop from 240 m ↓"), (422, 8, "bridge over slag"),
               (607, 14, "catwalks +8"), (820, 14, "arena")])
    p.legend([(1, "Drop into the gorge"),
              (2, "Zone A: rail yard, train cars as cover"),
              (3, "Slag crossing: bridge, cranes, or long glide"),
              (4, "Smelter loot (break in or hook to roof)"),
              (5, "Zone B: foundry hall"),
              (6, "Checkpoint, Colossus rises from the hatch")])
    p.save("mission-2.svg")


def mission_3():
    p = Plan("Mission 3 — The Thirteenth Strike",
             "Built blockout (FortressTerrain.gd, Mission03.gd) plus proposed fixes. Target about 13 min.",
             -60, 885, 130, 4)
    p.rect(-130, 130, 60, -885, "#1b2436")
    deck, edge = "#6b7488", "#d5dbe6"
    p.rect(-45, 45, 45, -45, deck, edge, 1.5, 1.0, 6)
    p.rect(-110, 110, -40, -240, deck, edge, 1.5, 1.0, 6)
    p.circle(0, -140, 70, "#b8433a", "#ff8a7a", 2, 0.35)
    p.label(-36, -140, "Zone A · 44 enemies (plan: 80)")
    for x in (-82, 82):
        for z in (-75, -140, -205):
            p.anchor(x, z)
    p.label(96, -140, "towers = hooks", 14)
    # bridges: today and proposed
    p.old(-20, 20, -270, -330)
    p.old(5, 55, -365, -415)
    p.old(-45, 5, -445, -495)
    p.new(-32, 32, -260, -318, "#3f6b55")
    p.label(50, -288, "resupply: swap mech", 14)
    p.new(-5, 45, -338, -385, deck)
    p.label(62, -362, "+6 m", 14)
    p.new(-35, 15, -405, -441, deck)
    # courtyard becomes zone B
    p.rect(-100, 100, -460, -660, "#59617a", edge, 4, 1.0, 4)
    p.circle(0, -560, 60, "#b8433a", "#ff8a7a", 2, 0.35)
    p.label(-34, -560, "Zone B: courtyard (new waves)")
    p.old(-14, 14, -606, -646)
    p.label(-34, -626, "finale today", 14)
    # new finale platform
    p.new(-9, 9, -660, -737, "#8b8474", 1)
    p.circle(0, -800, 65, "#4a4260", "#ffe27a", 2.5, dash="7 5")
    for x, z in ((-40, -762), (40, -762), (-52, -800), (52, -800), (-36, -848), (36, -848)):
        p.rect(x - 3, x + 3, z + 3, z - 3, edge)
    p.circle(0, -816, 5, "#6fc3ff", "#ffffff", 2)
    p.label(-30, -800, "Claw + Rapier", 16)
    p.label(30, -800, "then the core", 16)
    # routes and gates
    p.gate(-288, 45)
    p.gate(-490, 100)
    p.gate(-728, 30)
    p.route([(0, -10), (0, -250), (0, -288), (20, -360), (-10, -423), (0, -480), (0, -660),
             (0, -745), (0, -780)], PATH, 4.5, "")
    p.route([(35, -190), (75, -235), (75, -470)], ROUTE["klinge"])
    p.route([(-40, -100), (-82, -140), (-82, -205), (-45, -265)], ROUTE["falke"])
    p.route([(-20, -150), (-60, -195), (-88, -225)], ROUTE["bastion"])
    p.loot(-96, -226)
    p.label(-110, -215, "cannon (new)", 14)
    p.checkpoint(0, -10)
    p.checkpoint(0, -288)
    p.checkpoint(0, -490)
    p.checkpoint(0, -728)
    for n, (x, z) in enumerate(((-28, 10), (-86, -55), (-42, -320), (-52, -385), (-62, -510),
                                (-44, -750)), 1):
        p.marker(x, z, n)
    p.frame()
    p.profile([(-45, 240, 0), (260, 318, 0), (338, 385, 6), (405, 441, 0), (460, 660, 0),
               (660, 737, 4), (737, 865, 8)], 60,
              [(0, 30, "drop from 200 m ↓"), (360, 10, "+6"), (560, 6, "courtyard"),
               (800, 13, "core +8")])
    p.legend([(1, "Drop onto the first dock"),
              (2, "Zone A: docks, optional cannon"),
              (3, "Resupply: change mech, checkpoint"),
              (4, "Bridge chain: 20 m gaps, one step of 6 m"),
              (5, "Zone B: courtyard with every enemy type"),
              (6, "Finale on its own platform")])
    p.save("mission-3.svg")


if __name__ == "__main__":
    mission_1()
    mission_2()
    mission_3()
    print("written to", OUT)
