"""Concept sheets of the people, rendered in GodotN with the toon shader.

Run: python3 blender/characters/npc_sheets.py /abs/folder [captain mechanic squad crew silhouettes] [out=docs/concepts]
The folder holds <id>.glb and <id>.json from npc_studies.py. Writes JPG of 1600 x 900 below 400 KB.
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FONT = "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf"
# role -> [(letter, [(id, name, x offset, turn), ...]), ...]; turn: degrees, + = towards her left
SHEETS = {
    "captain": [("A", [("captain_a", "Aurelie Voss", 0, -10)]), ("B", [("captain_b", "Bastien Okoro", 0, -8)]), ("C", [("captain_c", "Matteo Serra", 0, 12)])],
    "mechanic": [("A", [("mechanic_a", "Hedda Amboss", 0, -8)]), ("B", [("mechanic_b", "Tobias Krugg", 0, -4)]), ("C", [("mechanic_c", "Zola Nkemi", 0, 6)])],
    "squad": [("A", [("squad_a1", "Ragna Holt", -.34, 6), ("squad_a2", "Jory Finch", .30, 0)]), ("B", [("squad_b1", "Anselm Rook", -.33, 0), ("squad_b2", "Tilly Wren", .33, -6)]),
              ("C", [("squad_c1", "Sanaa Adeyemi", -.30, -32), ("squad_c2", "Dayo Adeyemi", .32, 30)])],
    "crew": [("A", [("crew_a1", "marshaller", -.42, 10), ("crew_a2", "line hand", .72, -8)]), ("B", [("crew_b1", "loader", -.46, 8), ("crew_b2", "lamp trimmer", .46, -8)])],
}
CLOSE = {"mechanic_b": (.46, .045), "captain_b": (.43, .085), "mechanic_a": (.40, .12), "mechanic_c": (.40, .115)}      # height and centre of the head pictures
TITLE = {"captain": "CHR-CAPTAIN", "mechanic": "CHR-MECHANIC", "squad": "CHR-SQUAD-A / B", "crew": "CHR-CREW"}
WIDE = {"captain": (1, 1, 1, .82), "mechanic": (1, 1, 1, .82), "squad": (2.05, 1.9, 2.05, 1.0), "crew": (2.25, 2.2, 1.)}
TOP, HEAD = 610, 290                       # pixels for the figures, for the heads
TALLS = {"captain": 2.24, "mechanic": 2.14, "squad": 2.42, "crew": 2.44}      # metres in the upper part


def figures(folder, ids):
    out = [dict(id="kite", file="res://assets/models/characters/kite.glb", pose="relaxed")]
    for i in ids:
        out.append(dict(id=i, file=f"{folder}/{i}.glb", pose=json.load(open(f"{folder}/{i}.json"))))
    return out


def render(folder, job):
    path = f"{folder}/sheet_job.json"
    json.dump(job, open(path, "w"))
    r = subprocess.run(["tools/review_surfaces.sh", f"job={path}"], cwd=ROOT, env=dict(os.environ, SCENE="res://scenes/test/CharacterSheet.tscn", TMO="280"), capture_output=True, text=True)
    for s in job["shots"]:
        assert os.path.exists(s["path"]), r.stdout[-2000:]


def save(img, path):
    q = 93
    while True:
        img.save(path, quality=q, optimize=True, subsampling=0)
        if os.path.getsize(path) <= 395_000 or q < 60:
            return print(path, img.size, os.path.getsize(path) // 1024, "KB, quality", q)
        q -= 3


def letter(d, x, y, text, r=25):
    d.ellipse([x - r, y - r, x + r, y + r], fill="#1f5a46", outline="#c8a044", width=3)
    d.text((x, y - 1), text, font=ImageFont.truetype(FONT, int(r * 1.2)), fill="#f4ecd8", anchor="mm")


def role(folder, name, out):
    V, TALL = SHEETS[name], TALLS[name]
    total = sum(WIDE[name])
    m = TALL * 1600 / TOP                     # metres over the whole width
    show, labels, heads, x0 = [], [], [], -m / 2
    for (let, ps), w in zip(V + [("", [("kite", "Kite", 0, -8)])], WIDE[name]):
        ww = m * w / total
        xc = x0 + ww / 2
        labels.append((let, (x0 + m / 2) / m * 1600, (xc + m / 2) / m * 1600))
        for i, n, dx, yaw in ps:
            show.append(dict(id=i, x=xc + dx, yaw=yaw))
            heads.append((i, n, yaw))
        x0 += ww
    tmp = f"{folder}/sheet_"
    shots = [dict(path=f"{tmp}{name}.png", size=[3200, TOP * 2], show=show, frame=[0, TALL / 2 - .10, TALL], pitch=2.0)]
    hw = 1600 / len(heads)
    for i, n, yaw in heads:
        shots.append(dict(path=f"{tmp}{name}_{i}.png", size=[int(hw * 2), HEAD * 2], show=[dict(id=i, yaw=yaw)], head=i, height=CLOSE.get(i, (.40 if hw < 260 else .36,))[0], up=CLOSE.get(i, (0, .09 if i == "kite" else .105))[1], yaw=-16 if yaw < 0 else 16, pitch=1.0))
    render(folder, dict(figures=figures(folder, [s["id"] for s in show if s["id"] != "kite"]), shots=shots))
    img = Image.new("RGB", (1600, 900), "#d8d5cc")
    img.paste(Image.open(f"{tmp}{name}.png").convert("RGB").resize((1600, TOP), Image.LANCZOS), (0, 0))
    d = ImageDraw.Draw(img)
    f1, f2 = ImageFont.truetype(FONT, 17), ImageFont.truetype(FONT, 15)
    for let, xl, xc in labels:
        if let:
            letter(d, xl + 40, 40, let)
        if xl > 1:
            d.line([(xl, 14), (xl, TOP - 14)], fill="#a8a59b", width=1)
    d.text((1586, 16), TITLE[name], font=f2, fill="#4a473f", anchor="ra")
    k = 0
    for (let, ps) in V + [("", [("kite", "Kite", 0, 0)])]:
        for i, n, *_ in ps:
            x = k * hw
            img.paste(Image.open(f"{tmp}{name}_{i}.png").convert("RGB").resize((round(hw) - 4, HEAD - 2), Image.LANCZOS), (round(x) + 2, TOP + 2))
            h = 1.75 if i == "kite" else json.load(open(f"{folder}/{i}.json"))["height"]
            d.rectangle([x + 2, 873, x + hw - 3, 900], fill="#26352f")
            d.text((x + hw / 2, 886), (f"{let}  " if let else "") + f"{n}, {h:.2f} m", font=f1 if hw > 260 else f2, fill="#f4ecd8", anchor="mm")
            k += 1
    save(img, f"{out}/npc_{name}.jpg")


ROOM = {"squadA": 2.05, "squadB": 1.5, "squadC": 1.6, "crewA": 2.55, "crewB": 2.05}      # width of the pairs in the black sheet


def silhouettes(folder, out):
    rows = [[("captain", "CAPTAIN"), ("mechanic", "MECHANIC")], [("squad", "SQUAD"), ("crew", "CREW")]]
    shots, marks, ids = [], [], []
    for j, groups in enumerate(rows):
        seq = [(let, i, dx, yaw, t) for g, t in groups for let, ps in SHEETS[g] for i, _, dx, yaw in ps]
        m = 2.85 * 1600 / 440
        ws = []
        for g, t in groups:
            for let, ps in SHEETS[g]:
                ws.append((t if let == "A" else "", let, ps, ROOM.get(g + let, 1.0)))
        ws.insert(3, ("Kite", "", [("kite", "Kite", 0, 0)], .95))
        tot, x0, show = sum(w[3] for w in ws), -m / 2, []
        for t, let, ps, w in ws:
            ww = m * w / tot
            marks.append((t, let, (x0 + m / 2) / m * 1600, 450 * j))
            for i, _, dx, yaw in ps:
                show.append(dict(id=i, x=x0 + ww / 2 + dx, yaw=yaw))
                ids.append(i)
            x0 += ww
        shots.append(dict(path=f"{folder}/sheet_black{j}.png", size=[3200, 880], show=show, frame=[0, 1.29, 2.85], pitch=1.0, black=True))
    render(folder, dict(figures=figures(folder, [i for i in dict.fromkeys(ids) if i != "kite"]), shots=shots))
    img = Image.new("RGB", (1600, 900), Image.open(f"{folder}/sheet_black0.png").convert("RGB").getpixel((4, 4)))
    d = ImageDraw.Draw(img)
    for j in range(2):
        img.paste(Image.open(f"{folder}/sheet_black{j}.png").convert("RGB").resize((1600, 440), Image.LANCZOS), (0, 450 * j + 8))
    for t, let, x, y in marks:
        if let:
            letter(d, x + 24, y + 28, let, 17)
        if t:
            d.text((x + (48 if let else 30), y + 28), t, font=ImageFont.truetype(FONT, 15), fill="#4a473f", anchor="lm")
    d.line([(0, 450), (1600, 450)], fill="#b8b5ab", width=1)
    save(img, f"{out}/npc_silhouettes.jpg")


if __name__ == "__main__":
    a = sys.argv[1:]
    out = next((x[4:] for x in a if x.startswith("out=")), ROOT + "/docs/concepts")
    for n in [x for x in a[1:] if "=" not in x] or list(SHEETS) + ["silhouettes"]:
        silhouettes(a[0], out) if n == "silhouettes" else role(a[0], n, out)
