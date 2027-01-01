"""Procedural original music stems for AEGIS (placeholder-quality but shippable, CC0).
Every theme = 8 bars, 5 synced stems (pad, bass, drums, melody, brass), stereo OGG, seamless loop.
Usage: python3 tools/audio/gen_music.py  -> game/assets/audio/music/<theme>_<stem>.ogg (+ stingers)"""
import os, numpy as np
from synth import *
from synth import _rng

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "audio", "music")
BARS = 8

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

# chord = (root midi, minor?) ; scale degrees used for melody derive from chord tones
THEMES = {
    "hangar":  dict(bpm=84,  prog=[(57, 1), (53, 0), (50, 1), (52, 0)], mel_oct=12, drive=0.2, seed=1),
    "explore": dict(bpm=96,  prog=[(57, 1), (53, 0), (48, 0), (55, 0)], mel_oct=12, drive=0.4, seed=2),
    "combat":  dict(bpm=140, prog=[(57, 1), (57, 1), (53, 0), (55, 0)], mel_oct=12, drive=0.9, seed=3),
    "boss":    dict(bpm=150, prog=[(50, 1), (46, 0), (48, 0), (57, 0)], mel_oct=12, drive=1.0, seed=4),
}

def chord_tones(root, minor):
    return [root, root + (3 if minor else 4), root + 7, root + 12]

def place(buf, x, at_sec):
    i = int(at_sec * SR)
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i]

def render_theme(name, cfg):
    bpm = cfg["bpm"]; beat = 60.0 / bpm; bar = beat * 4
    total = bar * BARS
    tail = bar  # rendered past the loop end, folded back onto the start
    N = int((total + tail) * SR)
    rng = np.random.default_rng(cfg["seed"])
    stems = {k: [np.zeros(N), np.zeros(N)] for k in ("pad", "bass", "drums", "melody", "brass")}

    def stereo(stem, x, at, pan=0.0):
        place(stems[stem][0], x * (1 - max(pan, 0)), at)
        place(stems[stem][1], x * (1 + min(pan, 0)), at)

    for b in range(BARS):
        root, minor = cfg["prog"][(b // 2) % len(cfg["prog"])]
        tones = chord_tones(root, minor)
        t0 = b * bar
        # --- pad: detuned saws, soft attack, low-passed
        dur = bar + 0.6
        n = int(dur * SR)
        pad = sum(osc(mtof(m), dur, "saw", d) for m in tones[:3] for d in (-0.004, 0.004)) / 6
        pad = lowpass(pad, 1400 if cfg["drive"] < 0.7 else 2200) * env_adsr(n, 0.5, 0.3, 0.8, 0.6)
        stereo("pad", pad * 0.5, t0, 0.15); stereo("pad", pad * 0.0, t0)
        # --- bass: pattern depends on drive
        steps = 8 if cfg["drive"] > 0.7 else 4
        for s in range(steps):
            st = t0 + s * bar / steps
            d = bar / steps * 0.9
            f = mtof(root - 12 + (7 if (s % 4 == 3 and cfg["drive"] > 0.7) else 0))
            bn = lowpass(osc(f, d, "saw") + osc(f, d, "sine") * 1.2, 500 + 700 * cfg["drive"])
            stereo("bass", bn * env_adsr(len(bn), 0.01, 0.08, 0.6, 0.05) * 0.55, st)
        # --- drums
        kick_beats = [0, 1, 2, 3] if cfg["drive"] > 0.7 else ([0, 2] if cfg["drive"] > 0.3 else [0])
        for kb in kick_beats:
            d = 0.3; t = t_axis(d)
            k = np.sin(2 * np.pi * np.cumsum(50 * (1 + 3 * np.exp(-t / 0.04))) / SR) * np.exp(-t / 0.12)
            stereo("drums", k * 0.9, t0 + kb * beat)
        for sb in ([1, 3] if cfg["drive"] > 0.3 else [2]):
            d = 0.25; t = t_axis(d)
            sn = bandpass(noise(d), 1500, 7000) * np.exp(-t / 0.07) * 0.5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05) * 0.4
            stereo("drums", sn, t0 + sb * beat)
        hats = 8 if cfg["drive"] > 0.5 else 4
        for h in range(hats):
            d = 0.06; t = t_axis(d)
            hh = highpass(noise(d), 7000) * np.exp(-t / 0.018) * (0.25 if h % 2 else 0.4)
            stereo("drums", hh, t0 + h * bar / hats, 0.3 if h % 2 else -0.3)
        # --- melody: motif from chord tones, new each 2 bars, arpeggio-ish
        pattern = rng.choice(len(tones), size=8)
        for s in range(8):
            if rng.random() < 0.25 and cfg["drive"] < 0.7:
                continue
            m = tones[pattern[s]] + cfg["mel_oct"]
            d = bar / 8 * 1.4
            tone = lowpass(osc(mtof(m), d, "square") * 0.6 + osc(mtof(m), d, "saw", 0.003) * 0.4, 3500)
            stereo("melody", tone * env_adsr(len(tone), 0.01, 0.1, 0.5, 0.15) * 0.5, t0 + s * bar / 8, 0.25 if s % 2 else -0.25)
        # --- brass: long chord stabs, strong at the start of each 2-bar block
        if b % 2 == 0:
            d = bar * 1.6
            br = sum(osc(mtof(m + 12), d, "saw", dd) for m in tones[:3] for dd in (-0.003, 0.003)) / 6
            swell = env_adsr(int(d * SR), 0.18, 0.3, 0.7, 0.5)
            stereo("brass", lowpass(br, 2600) * swell * 0.6, t0)

    # fold tail onto the start -> seamless loop, then trim
    L = int(total * SR)
    for k in stems:
        for ch in (0, 1):
            s = stems[k][ch]
            s[: N - L] += s[L:]
            stems[k][ch] = s[:L]
    for k in stems:
        l, r = stems[k]
        l, r = reverb(l, 1.0, 0.18), reverb(r, 1.0, 0.18)
        peak = max(np.max(np.abs(l)), np.max(np.abs(r)), 1e-6)
        write_ogg(os.path.join(OUT, f"{name}_{k}.ogg"), l / peak * 0.5, r / peak * 0.5, 3)

def stinger(name, notes, sec, wave="saw", shape=0.4):
    t = t_axis(sec)
    x = np.zeros(len(t))
    for i, m in enumerate(notes):
        at = i * 0.09
        d = sec - at
        seg = lowpass(osc(mtof(m), d, wave), 3000)
        seg = seg * env_ad(len(seg), 0.01, shape)
        i0 = int(at * SR)
        k = min(len(seg), len(x) - i0)
        x[i0:i0 + k] += seg[:k]
    x = reverb(x, 1.2, 0.3)
    x = normalize(x, 0.6)
    write_ogg(os.path.join(OUT, name + ".ogg"), x, x, 4)

if __name__ == "__main__":
    for n, c in THEMES.items():
        render_theme(n, c); print("theme", n)
    stinger("stinger_parry", [81, 88], 0.9, "square", 0.25)
    stinger("stinger_ko50", [64, 68, 71, 76], 1.6)
    stinger("stinger_boss_phase", [45, 48, 52, 57, 60], 2.5, "saw", 0.8)
    stinger("stinger_hard_landing", [38, 26], 1.2, "sine", 0.4)
    stinger("cue_victory", [64, 68, 71, 76, 80, 83], 4.0, "saw", 0.9)
    stinger("cue_defeat", [57, 55, 52, 45], 4.0, "saw", 1.0)
