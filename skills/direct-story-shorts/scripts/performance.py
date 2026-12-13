"""Convert the shot score to world poses, and measured speech durations to visemes."""

import re
import json
import math
import numpy as np
from scipy import signal
from scipy.io import wavfile

from direct import require, SPEECH, valid_id

RATE = 48000
DEFAULTS = dict(
    y=0.0,
    z=0.18,
    lean=0.0,
    bank=0.0,
    turn=0.0,
    nod=0.0,
    tilt=0.0,
    yaw=0.0,
    awake=1.0,
    boost=0.0,
    surprise=0.0,
    smile=0.0,
    look=0.0,
    energy=4.0,
    wave=0.0,
    reach=0.0,
)
BOUNDS = dict(
    energy=(0, 4),
    awake=(0, 1),
    wave=(0, 1),
    reach=(0, 1),
    look=(-1, 1),
    smile=(-1, 1),
    boost=(0, 1),
    surprise=(0, 1),
    touch=(0, 1),
    pulse=(0, 2),
)


def number(v):
    return type(v) in (float, int) and math.isfinite(v)


def sample(points, f, start):
    last = 0
    if number(points):
        return points
    for frame, value in points:
        if f < frame:
            q = (f - last) / (frame - last)
            return start + (value - start) * q * q * (3 - 2 * q)
        last, start = frame, value
    return start


def motion(t):
    st = t.data["studio"]
    actors = st["actors"]
    require(valid_id(st["series"]) and type(st["seed"]) is int, "Invalid series or seed")
    require(
        actors.keys() == t.data["cast"].keys()
        and sorted(a["side"] for a in actors.values()) == [-1, 1],
        "Transit stage requires a left and right actor matching cast",
    )
    poses = {}
    for name, a in actors.items():
        require(
            name != "fx" and re.fullmatch(r"[\w -]{1,22}", name), "Use a short plain speaker name"
        )
        kind = a.get("kind", "robot")
        require(kind in ("doll", "robot") and 0.5 <= a["scale"] <= 1.5, "Invalid silhouette")
        if kind == "doll":
            require(
                a["crest"] in ("bun", "crop")
                and all(re.fullmatch("[A-Fa-f0-9]{6}", a[k]) for k in ["skin", "hair"]),
                "Invalid doll profile",
            )
        else:
            require(a["crest"] in ("leaf", "orb"), "Invalid robot profile")
        for k in ["led", "shell", "accent"]:
            require(re.fullmatch("[A-Fa-f0-9]{6}", a[k]), "Use RRGGBB")
        require(
            0.65 <= a["pitch"] <= 1.45 and 0.6 <= a["pace"] <= 1.6, "Voice profile out of bounds"
        )
        poses[name] = dict(DEFAULTS, x=0.77 * a["side"])
        if kind == "robot" and name + ".power" in t.data["initial"]:
            charge = t.data["initial"][name + ".power"]
            require(
                type(charge) is int and 0 <= charge <= 4,
                "Initial power must be an integer from 0 to 4",
            )
            poses[name]["energy"] = charge
    if "floor" in st:
        require(re.fullmatch("[A-Fa-f0-9]{6}", st["floor"]), "Invalid floor color")
    fx = {"touch": 0, "pulse": 0}
    socket = st.get("socket", [0, -0.45, 0.96])
    require(len(socket) == 3 and all(map(number, socket)), "Bad contact point")
    frames = {}
    for s, story in zip(t.data["shots"], t.states):
        sid = s["id"]
        d = s["stage"]
        n = s["frames"]
        tracks = d.get("pose", {})
        require(tracks.keys() <= actors.keys(), sid + " unknown performer")
        require(
            set(d) <= set("cam to pose touch pulse focus".split()), sid + " unknown stage field"
        )
        for who, keyframes in [*tracks.items(), ("fx", {k: d[k] for k in fx if k in d})]:
            require(
                keyframes.keys() <= (fx if who == "fx" else poses[who]).keys(),
                sid + " unknown pose key",
            )
            for k, v in keyframes.items():
                prior = -1
                for f, b in [(0, v)] if number(v) else v:
                    lo, hi = BOUNDS.get(k, (-360, 360))
                    require(
                        type(f) is int and prior < f < n and number(b) and lo <= b <= hi,
                        sid + " invalid track " + k,
                    )
                    prior = f
                require(prior >= 0, "Empty track")
        start = d["cam"]
        end = d.get("to", start)
        for cam in [start, end]:
            require(
                len(cam) == 9 and all(map(number, cam)) and min(cam[3], cam[6], cam[7]) > 0,
                sid + " invalid camera",
            )
        for target in d.get("focus", []):
            who, zone = target.split(".")
            require(who in actors and zone in ("hand", "eyes", "gauge"), sid + " invalid focus")
            require(
                zone != "gauge" or actors[who].get("kind", "robot") == "robot",
                sid + " gauge requires a robot",
            )
        for f in range(n):
            q = f / max(1, n - 1)
            h = q * q * (3 - 2 * q)
            v = {
                name: {k: sample(tracks.get(name, {}).get(k, b), f, b) for k, b in pose.items()}
                for name, pose in poses.items()
            }
            active = {k: sample(d.get(k, b), f, b) for k, b in fx.items()}
            j = dict(
                actors=v,
                **active,
                socket=socket,
                camera=[a + (b - a) * h for a, b in zip(start, end)],
                mouth={},
                shot=sid,
                focus=d.get("focus", []),
            )
            frames[t.offsets[sid] + f] = j
        poses, fx = v, active
        for who, b in poses.items():
            key = who + ".power"
            if key in story["out"] and actors[who].get("kind", "robot") == "robot":
                require(
                    round(b["energy"]) == story["out"][key],
                    sid + " battery disagrees with story for " + who,
                )
    return frames


def resample(x, rate, pitch):
    factor = round(rate * pitch)
    g = math.gcd(RATE, factor)
    return signal.resample_poly(x, RATE // g, factor // g).astype(np.float32)


def shape(ph):
    if ph in ("p", "b", "m", " ", "^", "$", ".", "!", ",", "?", "ˈ", "ˌ"):
        return (0.0, 0.0)
    if ph in ("u", "ʊ", "o", "ɔ", "w"):
        return (0.037, 0.044)
    if ph in ("a", "ɑ", "ɐ", "æ"):
        return (0.071, 0.057)
    if ph in ("i", "ɪ", "e", "ɛ", "ə"):
        return (0.082, 0.027)
    return (0.049, 0.019)


def record(t, out, model, library=None):
    """Use one aligned Piper instance per model path. External WAVs are never overwritten."""
    folder = out / "audio"
    folder.mkdir(parents=True, exist_ok=True)
    voices = {}
    takes = {}
    from scipy.io.wavfile import write

    for c in t.cues:
        if c["kind"] not in SPEECH:
            continue
        actor = t.data["studio"]["actors"][c["who"]]
        require(0.45 <= c.get("length", 1) <= 2, "Cue length multiplier must be 0.45 to 2")
        require(0.08 <= c.get("baseline", 0.848) <= 0.90, "Caption baseline outside layout range")
        key = c["id"]
        limit = round((c["stop"] - c["first"]) * RATE / t.fps)
        path = library / (key + ".wav") if library else None
        marks = []
        if path and path.is_file():
            rate, x = wavfile.read(path)
            require(x.dtype == np.int16, "Provide PCM16 WAV for " + key)
            x = resample(x.astype("f") / 32768, rate, 1)
            if x.ndim == 2:
                x = x.mean(axis=1)
            if path.with_suffix(".json").exists():
                marks = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
                require(
                    marks
                    and all(
                        isinstance(ph, str) and type(stop) is int and 0 < stop <= len(x)
                        for ph, stop in marks
                    )
                    and all(a[1] < b[1] for a, b in zip(marks, marks[1:])),
                    "Bad alignment " + key,
                )
            origin = "take"
        else:
            import onnxruntime

            onnxruntime.disable_telemetry_events()
            from piper_tts import PiperVoice, SynthesisConfig

            voice = t.data["cast"][c["who"]]["voice"]
            m = model / str(voice + ".onnx") if model and model.is_dir() else model
            require(m and m.is_file(), "Missing --model or WAV for " + key)
            if m not in voices:
                voices[m] = PiperVoice.load(m, include_alignments=True)
            pitch = actor["pitch"]
            config = SynthesisConfig(
                length_scale=actor["pace"] * pitch * c.get("length", 1.0),
                noise_scale=0.34,
                noise_w_scale=0.16,
                speaker_id=actor.get("speaker"),
            )
            chunks = []
            offset = 0
            for chunk in voices[m].synthesize(
                c.get("say", c["text"]), config, include_alignments=True
            ):
                part = resample(chunk.audio_float_array, chunk.sample_rate, pitch)
                chunks.append(part)
                require(chunk.phoneme_alignments, "Use a duration-compatible Piper model")
                dur = sum(a.num_samples for a in chunk.phoneme_alignments)
                cursor = 0
                for a in chunk.phoneme_alignments:
                    cursor += a.num_samples
                    if a.num_samples > 0:
                        marks.append([a.phoneme, offset + int(round(len(part) * cursor / dur))])
                offset += len(part)
            x = np.concatenate(chunks)
            origin = "piper"
        require(np.isfinite(x).all() and np.max(abs(x)) > 0.0001, key + " silent or invalid voice")
        require(
            len(x) <= limit,
            f"{key} needs {math.ceil(len(x) * t.fps / RATE)} frames, available {c['end'] - c['start']}",
        )
        rms = np.sqrt(np.mean(x * x))
        x = np.tanh(x * (0.162 / rms))
        write(folder / (key + ".wav"), RATE, np.int16(x * 32767))
        takes[key] = dict(
            source=origin, samples=len(x), alignment="phonemes" if marks else "energy", marks=marks
        )
        print(f"{key}: {len(x) / RATE:.2f}s / {limit / RATE:.2f}s", flush=True)
    (out / "speech.json").write_text(json.dumps(takes, ensure_ascii=False), encoding="utf8")
    return takes


def animate(t, frames, out, takes):
    for c in t.cues:
        if c["kind"] != "dialogue":
            continue
        key = c["id"]
        take = takes[key]
        rate, w = wavfile.read(out / "audio" / (key + ".wav"))
        for i in range(c["first"], c["stop"]):
            pos = round((i - c["first"] + 0.5) * rate / t.fps)
            rms = w[max(0, pos - rate // 50) : pos + rate // 50].astype("f") / 32768
            if len(rms) and np.mean(rms * rms) > 0.00008:
                ph = next(
                    (k for k, stop in take["marks"] if pos < stop),
                    "ə" if not take["marks"] else " ",
                )
                width, h = shape(ph)
                frames[i]["mouth"][c["who"]] = (
                    width,
                    float(h * min(1.17, 0.6 + np.sqrt(np.mean(rms * rms)) * 3.7)),
                )
