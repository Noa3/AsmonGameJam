"""Tiny numpy synth used by gen_sfx.py and gen_music.py. Original work, CC0."""
import numpy as np, subprocess, wave, os

SR = 44100
_rng = np.random.default_rng(1313)  # fixed seed -> reproducible files


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def noise(sec):
    return _rng.uniform(-1, 1, int(sec * SR))


def lowpass(x, cutoff, order=2.0):
    """Smooth FFT low-pass (cutoff Hz, scalar)."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X *= 1.0 / (1.0 + (f / cutoff) ** (2 * order))
    return np.fft.irfft(X, n)


def highpass(x, cutoff, order=2.0):
    return x - lowpass(x, cutoff, order)


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


def env_ad(n, attack, decay_tau):
    t = np.arange(n) / SR
    a = np.minimum(t / max(attack, 1e-4), 1.0)
    return a * np.exp(-t / decay_tau)


def env_adsr(n, a, d, s, r):
    t = np.arange(n) / SR
    tot = n / SR
    e = np.where(t < a, t / max(a, 1e-4), 1 - (1 - s) * np.minimum((t - a) / max(d, 1e-4), 1))
    rel = np.clip((tot - t) / max(r, 1e-4), 0, 1)
    return e * rel


def osc(freq, sec, kind="saw", detune=0.0):
    """freq can be a scalar or per-sample array."""
    n = int(sec * SR)
    f = np.full(n, freq, dtype=float) if np.isscalar(freq) else np.asarray(freq, float)
    f = f * (1 + detune)
    ph = np.cumsum(f) / SR
    if kind == "sine":
        return np.sin(2 * np.pi * ph)
    if kind == "square":
        return np.sign(np.sin(2 * np.pi * ph)) * 0.8
    if kind == "tri":
        return 2 * np.abs(2 * (ph % 1) - 1) - 1
    # saw
    return 2 * (ph % 1) - 1


def normalize(x, peak=0.89):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def fade_edges(x, ms=4):
    n = int(ms / 1000 * SR)
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def reverb(x, sec=1.2, wet=0.25):
    n = int(sec * SR)
    ir = noise(sec) * np.exp(-np.arange(n) / SR / (sec / 4))
    ir = lowpass(ir, 5000)
    out = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n))
    out = out[: len(x)]
    out = out / (np.max(np.abs(out)) or 1) * (np.max(np.abs(x)) or 1)
    return x * (1 - wet) + out * wet


def write_wav(path, x, stereo=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def write_ogg(path, left, right, quality=4):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp.wav"
    st = np.stack([left, right], axis=1).reshape(-1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-c:a", "libvorbis",
                    "-q:a", str(quality), "-map_metadata", "-1", path], check=True)
    os.remove(tmp)
