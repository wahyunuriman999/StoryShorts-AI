"""Original procedural stereo score and Foley, layered under dialogue."""

import math
import numpy as np
from scipy import signal
from scipy.io import wavfile
from performance import RATE, resample
from direct import require, SPEECH

SOUNDS = {
    "musicbox",
    "waltz",
    "whoosh",
    "rain",
    "alarm",
    "powerdown",
    "click",
    "charge",
    "hum",
    "chime",
}


def balance(x, pan):
    require(-1 <= pan <= 1, "Pan must be in [-1,1]")
    return x[:, None] * np.sqrt([1 - pan, 1 + pan])


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


def texture(n, rng, lo, hi):
    filt = signal.butter(2, [lo, hi], "bandpass", fs=RATE, output="sos")
    return signal.sosfilt(filt, rng.standard_normal(n))


def bell(freq, t, decay):
    a = 2 * np.pi * t * freq
    return (
        (
            np.sin(a)
            + 0.36 * np.sin(2.003 * a) * np.exp(-t * 5)
            + 0.15 * np.sin(a * 3.986) * np.exp(-t * 11)
            + 0.05 * np.sin(6.03 * a) * np.exp(-t * 16)
        )
        * np.exp(-t * decay)
        * ramp(t, 0, 0.006)
    )


def music(n, bright):
    # D maj9 -> Bm7 -> Gmaj7 -> Asus4. Leave space between the two phrases.
    bed = np.zeros((n, 2))
    beat = 0.292 if bright else 0.474
    chords = [
        [50, 57, 61, 66, 76, 69],
        [47, 54, 57, 62, 73, 66],
        [43, 50, 54, 59, 71, 66],
        [45, 52, 57, 62, 76, 69],
    ]
    motif = [78, 81, 76, 73, 74, 69, 71, 76, 78, 81, 85, 83, 81, 78, 76, 74]

    def strike(at, note, level, damp, pan):
        i = int(at * RATE)
        end = min(n, i + RATE * 3)
        if i >= end:
            return
        t = np.arange(end - i) / RATE
        v = bell(440 * 2 ** ((note - 69) / 12), t, damp)
        bed[i:end] += balance(v * level, pan)

    for i in range(math.ceil(n / RATE / beat)):
        k = i // 6
        at = (i + 0.05) * beat
        chord = chords[k % 4]
        if i % 6 == 0:
            for j, key in enumerate(chord[:4]):
                strike(at + 0.028 * j, key, 0.57 if j == 0 else 0.28, 1.6, j * 0.22 - 0.35)
        if bright or i % 3 == 0:
            strike(at, chord[i % 6], 0.32, 3.7, 0.22 * (-1) ** i)
        if i % 3 == 1:
            strike(at, motif[(i // 3) % len(motif)], 0.64, 2.5, 0.38 * np.sin(k))
        if bright and i % 6 in (0, 3):
            strike(at, chord[0] - 12, 0.55, 6, 0)
    return bed


def generate(name, n, rng):
    require(name in SOUNDS, "Unknown sound " + name)
    t = np.arange(n) / RATE
    tau = 2 * np.pi
    q = np.arange(n) / n
    if name in ("musicbox", "waltz"):
        return music(n, name == "waltz")
    if name == "rain":

        def layer():
            a = texture(n, rng, 135, 1600) * 0.56 + texture(n, rng, 2400, 9200) * 0.16
            for _ in range(int(t[-1] * 24)):
                i = int(rng.uniform(0, n))
                z = t[: min(n - i, 3400)]
                a[i : i + len(z)] += (
                    np.sin(tau * z * (rng.uniform(750, 2300) + z * 4800))
                    * np.exp(-z * 100)
                    * rng.uniform(0.03, 0.15)
                )
            return a * (0.84 + 0.12 * np.sin(2.45 * t) + 0.07 * np.sin(t * 5.7))

        return np.stack([layer(), layer()], axis=1)
    if name == "alarm":
        x = np.zeros(n)
        for at in (0.01, 0.58):
            d = np.maximum(t - at, 0)
            x += np.sin(tau * d * 784) * ramp(d, 0, 0.008) * ramp(d, 0.145, 0.09)
    elif name == "click":
        x = (
            texture(n, rng, 350, 4900) * np.exp(-t * 65)
            + 0.36 * bell(920, t, 38)
            + 0.32 * bell(235, t, 30)
        )
    elif name == "whoosh":
        x = (
            0.7 * texture(n, rng, 60, 1150)
            + 0.15 * texture(n, rng, 1400, 7300)
            + 0.11 * np.sin(tau * t * (490 - 166 * q))
        )
        x *= np.sin(np.pi * q) ** 3
    elif name == "charge":
        x = 0.26 * np.sin(tau * t * (155 + 55 * q)) * np.sin(np.pi * q)
        for i, key in enumerate([62, 69, 74, 78, 81, 86]):
            x += bell(440 * 2 ** ((key - 69) / 12), np.maximum(t - i * 0.195, 0), 2.5) * 0.77
    elif name == "powerdown":
        x = np.sin(tau * t * (530 - 242 * q)) * (1 - q)
    elif name == "chime":
        x = bell(880, t, 4) + 0.6 * bell(1318.51, t, 5)
    else:
        x = np.sin(tau * 95 * t) + 0.32 * np.sin(tau * 190.8 * t)
    return balance(x, 0.0)


def duck(n, spans):
    env = np.ones(n, dtype="f")
    for start, end in spans:
        lo = max(0, start - int(0.11 * RATE))
        hi = min(n, end + int(0.36 * RATE))
        if hi <= lo:
            continue
        env[lo:hi] = np.minimum(
            env[lo:hi],
            np.interp(
                np.arange(lo, hi),
                [start - 0.11 * RATE, start, end, end + 0.36 * RATE],
                [1.0, 0.48, 0.48, 1.0],
            ),
        )
    return env


def mix(t, out, library=None):
    n = round(t.total * RATE / t.fps)
    stems = {k: np.zeros((n, 2), np.float32) for k in ["voice", "fx", "music", "ambience"]}
    rng = np.random.default_rng(t.data["studio"]["seed"])
    spans = []
    for c in t.cues:
        k = c["kind"]
        a = round(c["first"] * RATE / t.fps)
        end = round(c["stop"] * RATE / t.fps)
        m = end - a
        key = c["id"]
        src = out / "audio" / (key + ".wav")
        pan = c.get("pan", 0)
        if k in SPEECH:
            rate, x = wavfile.read(src)
            require(rate == RATE and len(x) <= m + 1, "Speech overrun " + key)
            pan = c.get(
                "pan", 0.13 * t.data["studio"]["actors"][c["who"]]["side"] if k == "dialogue" else 0
            )
            x = balance(x.astype("f") / 32768, pan)
            spans.append((a, a + len(x)))
            k = "voice"
        else:
            ext = library / src.name if library else None
            if ext and ext.is_file():
                rate, x = wavfile.read(ext)
                require(x.dtype == np.int16, "Use 16-bit WAV")
                x = resample(x.astype("f") / 32768, rate, 1)
                if x.ndim == 1:
                    x = balance(x, 0)
                require(x.shape[1] == 2 and (k == "fx" or len(x) >= m), "Check external bed " + key)
                x = x[:m]
            else:
                x = generate(c["sound"], m, rng)
            require(-1 <= pan <= 1, "Invalid pan")
            x = x * np.sqrt([1 - pan, 1 + pan])
            target = {"music": 0.114, "ambience": 0.117, "fx": 0.127}[k]
            rms = np.sqrt(np.mean(x * x))
            require(rms > 0.000001, "Empty sound " + key)
            x = x * min(0.93 / np.max(abs(x)), target / rms)
            u = np.arange(len(x)) / RATE
            x *= (
                ramp(u, 0, 0.12 if k != "fx" else 0.002)
                * ramp(u, u[-1], max(0, u[-1] - (0.66 if k != "fx" else 0.035)))
            )[:, None]
            wavfile.write(src, RATE, np.int16(x * 32767))
        stems[k][a : min(n, a + len(x))] += x[: n - a] * 10 ** (c["db"] / 20)
    env = duck(n, spans)
    stems["music"] *= env[:, None]
    stems["ambience"] *= (0.7 + 0.3 * env)[:, None]
    # Early reflections from the shelter. Never shift the direct syllable.
    dry = stems["voice"].copy()
    for i, gain in [(1031, 0.056), (1639, 0.037), (2357, 0.021)]:
        stems["voice"][i:] += gain * dry[:-i, ::-1]
    for name, x in stems.items():
        wavfile.write(out / (name + ".wav"), RATE, x)
    master = sum(stems.values())
    require(np.max(abs(master)) > 1e-5, "Silent mix")
    wavfile.write(out / "mix.wav", RATE, master)
    return dict(
        voice_intervals=spans, duck_db=round(20 * math.log10(float(env.min())), 2), samples=n
    )
