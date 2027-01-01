"""Generates all AEGIS sound effects from scratch (no samples, no AI service).
Usage: python3 tools/audio/gen_sfx.py   -> game/assets/audio/sfx/*.wav
Original work, CC0 (see game/assets/audio/CREDITS.md)."""
import os, numpy as np
from synth import *
from synth import _rng

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "audio", "sfx")
made = []

def save(name, x, peak=0.89):
    x = fade_edges(normalize(x, peak))
    write_wav(os.path.join(OUT, name + ".wav"), x)
    made.append(name)

def pad(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out

# --- hits: body thump + metal clang + spark hiss (GDD 7.3 layered). 3 variants each.
def hit(heavy, v):
    dur = 0.55 if heavy else 0.32
    n = int(dur * SR)
    t = np.arange(n) / SR
    base = (70 if heavy else 110) * (1 + 0.08 * v)
    body = np.sin(2 * np.pi * np.cumsum(base * (1 + 2.5 * np.exp(-t / 0.03))) / SR) * np.exp(-t / (0.12 if heavy else 0.07))
    clang_f = [830, 1240, 1770, 2430] if v % 2 == 0 else [910, 1310, 1960, 2710]
    clang = sum(np.sin(2 * np.pi * f * (1 + 0.01 * v) * t) * np.exp(-t / (0.18 if heavy else 0.09)) * (0.5 / (i + 1))
                for i, f in enumerate(clang_f))
    sparks = highpass(noise(dur), 5000) * np.exp(-t / 0.05) * 0.6
    crack = noise(dur) * np.exp(-t / 0.006)
    return body * (1.3 if heavy else 0.9) + clang * 0.6 + sparks + crack * 0.7

for v in range(3):
    save(f"hit_light_{v+1}", hit(False, v))
    save(f"hit_heavy_{v+1}", hit(True, v))

# --- sword swings (whoosh: band-passed noise with sweeping center)
def swing(dur, lo, hi, v):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise(dur)
    sweep = bandpass(x, lo * (1 + 0.1 * v), hi * (1 + 0.1 * v))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return sweep * env

for v in range(3):
    save(f"swing_light_{v+1}", swing(0.28, 900, 4200, v), 0.6)
    save(f"swing_heavy_{v+1}", swing(0.5, 250, 2200, v) + 0.4 * swing(0.5, 90, 400, v), 0.75)

# --- parry: bright metal ring + click
t = t_axis(0.9)
ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) * a for f, d, a in
           [(1480, .5, 1), (2210, .35, .7), (3330, .25, .5), (4970, .15, .3)])
save("parry", ring + noise(0.9) * np.exp(-t / 0.01) + np.sin(2 * np.pi * 90 * t) * np.exp(-t / 0.08))

# --- thruster loop: rumble + filtered noise; pitched by the game via pitch_scale. Seamless loop.
dur = 2.0
n = int(dur * SR)
t = np.arange(n) / SR
rum = sum(np.sin(2 * np.pi * f * t) for f in (55, 82.5, 110)) * 0.4  # integer cycles in 2 s -> loops clean
hiss = lowpass(noise(dur), 2600) * 0.9
hiss = hiss * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * t))
loop = rum + hiss
xf = int(0.05 * SR)  # crossfade the seam
loop[:xf] = loop[:xf] * np.linspace(0, 1, xf) + loop[-xf:] * np.linspace(1, 0, xf)
loop = loop[:-xf]
write_wav(os.path.join(OUT, "thruster_loop.wav"), normalize(loop, 0.7)); made.append("thruster_loop")

# --- boost ignition: sweep up + whoomph
dur = 0.7
t = t_axis(dur)
sweepf = 120 + 900 * (t / dur) ** 2
sw = osc(sweepf, dur, "saw") * np.minimum(t / 0.05, 1) * np.exp(-t / 0.5)
save("boost_start", lowpass(sw, 2500) + lowpass(noise(dur), 1800) * np.exp(-t / 0.3) * 1.2)

# --- glide start / hover pulse
dur = 0.45
t = t_axis(dur)
save("glide_start", bandpass(noise(dur), 500, 3500) * np.sin(np.pi * t / dur) ** 2, 0.5)

# --- landing: soft and hard
for name, vol, f0, dec in (("land_soft", 0.6, 90, 0.10), ("land_hard", 1.0, 55, 0.28)):
    dur = 0.2 + dec * 3
    t = t_axis(dur)
    x = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 2 * np.exp(-t / 0.05))) / SR) * np.exp(-t / dec)
    x += lowpass(noise(dur), 1200) * np.exp(-t / (dec * 0.6)) * 0.8
    x += (bandpass(noise(dur), 800, 3000) * np.exp(-t / 0.08) * 0.5 if name == "land_hard" else 0)
    save(name, x, 0.6 + 0.3 * vol)

# --- footsteps: heavy mech stomp, 4 variants
for v in range(4):
    dur = 0.4
    t = t_axis(dur)
    f0 = 62 + 6 * v
    x = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.5 * np.exp(-t / 0.04))) / SR) * np.exp(-t / 0.11)
    x += lowpass(noise(dur), 900 + 150 * v) * np.exp(-t / 0.05) * 0.9
    x += bandpass(noise(dur), 1500, 5000) * np.exp(-t / 0.02) * 0.25  # servo/metal tick
    save(f"step_{v+1}", x, 0.7)

# --- Aether Gel repair: bubbling rising shimmer, then a soft chime
dur = 1.5
t = t_axis(dur)
bub = np.zeros(len(t))
for i in range(28):
    at = 0.04 * i + _rng.uniform(0, 0.03)
    f = _rng.uniform(300, 900) * (1 + 0.8 * at)
    m = (t >= at)
    bub += np.sin(2 * np.pi * f * (t - at)) * np.exp(-(t - at) / 0.04) * m * 0.3
shimmer = sum(np.sin(2 * np.pi * f * t) * np.minimum(t / 0.8, 1) * 0.1 for f in (880, 1320, 1760)) * np.exp(-np.maximum(t - 1.0, 0) / 0.25)
chime = np.sin(2 * np.pi * 1760 * t) * np.exp(-np.maximum(t - 1.05, 0) / 0.2) * (t > 1.05) * 0.4
save("gel_repair", bub + shimmer + chime, 0.7)

# --- part damaged / destroyed
for name, dur, big in (("part_damaged", 0.5, 0.6), ("part_destroyed", 0.9, 1.0)):
    t = t_axis(dur)
    x = hit(True, 1)[: int(dur * SR)] if len(hit(True, 1)) >= int(dur * SR) else np.pad(hit(True, 1), (0, int(dur * SR) - len(hit(True, 1))))
    x = x * big + highpass(noise(dur), 2500) * np.exp(-t / 0.2) * 0.4 * big
    if big >= 1.0:
        x += np.sin(2 * np.pi * 45 * t) * np.exp(-t / 0.35) * 1.2
    save(name, x)

# --- K.O. cue, low-AP warning beep (soft, not annoying), UI click/confirm
t = t_axis(0.35)
save("ko", (np.sin(2 * np.pi * 660 * t) + np.sin(2 * np.pi * 990 * t) * 0.6) * np.exp(-t / 0.12) + noise(0.35) * np.exp(-t / 0.005) * 0.4, 0.6)
t = t_axis(0.25)
save("warn_low_ap", np.sin(2 * np.pi * 440 * t) * np.exp(-t / 0.1) * (np.sin(2 * np.pi * 8 * t) > -0.3), 0.5)
t = t_axis(0.08)
save("ui_click", np.sin(2 * np.pi * 1200 * t) * np.exp(-t / 0.02), 0.5)
t = t_axis(0.4)
save("ui_confirm", (np.sin(2 * np.pi * 880 * t) + np.sin(2 * np.pi * 1320 * np.maximum(t - 0.08, 0)) * (t > 0.08)) * np.exp(-t / 0.15), 0.5)

# --- projectile / shot whoosh for the Doppler test tone: a steady buzz loop
dur = 1.0
t = t_axis(dur)
write_wav(os.path.join(OUT, "projectile_loop.wav"),
          normalize(np.sin(2 * np.pi * 440 * t) * 0.5 + lowpass(noise(dur), 2000) * 0.3, 0.6)); made.append("projectile_loop")

print(len(made), "sfx written:", ", ".join(made))
