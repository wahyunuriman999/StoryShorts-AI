"""Direct Blender acting or assemble selected shots on a shared picture and sound clock."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from scipy.io import wavfile
from PIL import Image, ImageDraw
from direct import require, valid_id, fields
from performance import RATE, record, shape
from inspect_cut import measure, probe
from finish import typeface, label, Denoiser, grade
from score import bell, texture, balance

HERE = Path(__file__).resolve().parent
FPS = 30
STEP = RATE // FPS


def write(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate(p, stage=True):
    require(p["fps"] == FPS and p["shots"], "Supply 30 fps shots")
    cast = p["cast"]
    require(
        cast
        and all(
            valid_id(n)
            and valid_id(a["voice"])
            and 0.65 <= a["pace"] <= 1.35
            and 0.65 <= a["pitch"] <= 1.35
            for n, a in cast.items()
        ),
        "Invalid actor or model ID",
    )
    require("viewer" not in cast, "Reserved viewer ID")
    people = set(cast) | {"viewer"}
    knows = {k: set() for k in people}

    def give(facts):
        for fact, names in facts.items():
            require(
                valid_id(fact)
                and isinstance(names, list)
                and names
                and set(names) <= people,
                "Unknown witness or fact " + fact,
            )
            for person in names:
                knows[person].add(fact)

    give(p["facts"])
    timeline = []
    total = 0
    ids = set()
    for x in p["shots"]:
        fields(x, "id purpose acting", "shot")
        key = x["id"]
        require(valid_id(key) and key not in ids, "Bad or repeated shot " + key)
        ids.add(key)
        require(
            type(x["start"]) is type(x["stop"]) is int
            and total == x["start"] < x["stop"],
            "Gap, overlap or invalid duration " + key,
        )
        for who, needs in x.get("needs", {}).items():
            require(
                who in people and isinstance(needs, list) and set(needs) <= knows[who],
                key + " relies on unseen evidence for " + who,
            )
        if stage:
            require(
                len(x["camera"]) == 2
                and all(
                    len(v) == 9
                    and np.isfinite(v).all()
                    and min(v[6:]) > 0
                    and v[:3] != v[3:6]
                    for v in x["camera"]
                ),
                "Invalid camera " + key,
            )
        for beat in x.get("evidence", []):
            cue = next((c for c in p["cues"] if c["id"] == beat["cue"]), None)
            require(
                cue
                and cue["who"] in x["show"].get(beat["fact"], [])
                and type(beat["ready"]) is int
                and x["start"] <= beat["ready"] < x["stop"]
                and cue["first"] >= beat["ready"],
                "Speech anticipates evidence " + key,
            )
        give(x.get("show", {}))
        timeline.append(
            dict(shot=key, after={k: sorted(knows[k]) for k in sorted(people)})
        )
        total = x["stop"]
    if stage:
        require(
            len(p["card"]) == 2 and all(0 < len(line) <= 22 for line in p["card"]),
            "Keep the sign short",
        )
        require(
            set(p["rig"]) == {"guest", "baker"}
            and {d["actor"] for d in p["rig"].values()} == set(cast)
            and len(cast) == 2,
            "Shop needs two actors",
        )
        for rig in p["rig"].values():
            keys = rig["keys"]
            require(
                keys
                and keys[0][0] == 0
                and all(
                    len(k) == 11
                    and np.isfinite(k).all()
                    and 0 <= k[9] <= 1
                    and 0 <= k[0] < total
                    for k in keys
                )
                and all(i[0] < j[0] for i, j in zip(keys, keys[1:])),
                "Invalid performance keys",
            )
        a, b, c = p["disguise"]
        require(
            0 <= a < a + 6 <= b < b + 8 <= c < c + 8 <= total,
            "Disguise must go on, slip, then straighten",
        )
        require(
            any(
                c <= key[0] <= c + 9 and key[9] >= 0.9
                for key in p["rig"]["guest"]["keys"]
            ),
            "No hand contact at correction",
        )
    last = 0
    known = set()
    for c in p["cues"]:
        fields(c, "id who text", "speech")
        key = c["id"]
        require(
            valid_id(key) and key not in known and c["who"] in cast,
            "Invalid cue " + key,
        )
        known.add(key)
        require(
            -1 <= c.get("pan", 0) <= 1 and -48 <= c.get("db", 0) <= 8,
            "Invalid speech gain " + key,
        )
        require(0.45 <= c.get("length", 1) <= 2, "Invalid speech pace " + key)
        if "pronounce" in c:
            raise ValueError("Use say for pronunciation")
        if "prosody" in c:
            hz, curve = c["prosody"]
            require(
                88 <= hz <= 360
                and 2 <= len(curve) <= 12
                and all(-8 <= d <= 8 for d in curve),
                "Invalid prosody " + key,
            )
        if "breaks" in c:
            require(
                len(c["breaks"]) == len(c.get("phrases", [c["text"]])) - 1
                and all(
                    type(n) is int and 0 < n < c["stop"] - c["first"]
                    for n in c["breaks"]
                ),
                "Invalid phrase boundaries " + key,
            )
        require(
            type(c["first"]) is type(c["stop"]) is int
            and last <= c["first"] < c["stop"] <= total,
            "Speech overlap or overrun " + key,
        )
        phrases = c.get("phrases", [c["text"]])
        require(
            " ".join(phrases) == c["text"]
            and all(0 < len(x.split()) <= 5 and len(x) <= 26 for x in phrases),
            "Caption does not match speech or is long " + key,
        )
        require(0.12 <= c.get("baseline", 0.773) <= 0.83, "Caption outside safe area")
        last = c["stop"]
    for f, note, duration, level in p.get("score", []):
        require(
            type(f) is int
            and 0 <= f < total
            and type(duration) is int
            and 0 < duration <= 300
            and 24 <= note <= 99
            and 0 <= level <= 0.20,
            "Invalid music note",
        )
    for f, kind in p.get("fx", []):
        require(
            type(f) is int
            and 0 <= f < total
            and kind in ("bell", "cloth", "pop", "tape", "tick"),
            "Invalid effect",
        )
    return total, timeline


def split_words(c, take):
    words = c.get("phrases", [c["text"]])
    marks = take["marks"]
    # Recover space boundaries and sentence transitions in the aligned waveform.
    borders = []
    for i, (symbol, t) in enumerate(marks):
        if symbol == " " or (symbol == "^" and i > 0 and marks[i - 1][0] == "$"):
            borders.append(round(t / STEP))
    if "breaks" in c:
        offsets = c["breaks"]
    elif len(borders) == len(c["text"].split()) - 1:
        offsets = [
            borders[sum(len(w.split()) for w in words[:i]) - 1]
            for i in range(1, len(words))
        ]
    else:
        require(len(words) == 1, "Supply relative phrase breaks for " + c["id"])
        offsets = []
    times = (
        [0]
        + offsets
        + [min(c["stop"] - c["first"], max(14, math.ceil(take["samples"] / STEP) + 2))]
    )
    require(
        all(0 < off < math.ceil(take["samples"] / STEP) for off in offsets),
        "Caption outside recording " + c["id"],
    )
    require(
        len(times) == len(words) + 1
        and all(type(a) is int and b - a >= 9 for a, b in zip(times, times[1:])),
        "Re-time phrases " + c["id"],
    )
    return [
        dict(
            who=c["who"],
            label=c.get("label", c["who"]),
            text=t,
            start=c["first"] + a,
            stop=c["first"] + b,
            baseline=c.get("baseline", 0.773),
        )
        for t, a, b in zip(words, times, times[1:])
    ]


def perform(p, out, model, takes):
    t = SimpleNamespace(
        cues=[
            dict(c, kind="dialogue", start=c["first"], end=c["stop"]) for c in p["cues"]
        ],
        fps=FPS,
        data=dict(studio=dict(actors=p["cast"]), cast=p["cast"]),
    )
    tracks = record(t, out, model, takes)
    lips = {n: {} for n in p["cast"]}
    subs = []
    for c in p["cues"]:
        key = c["id"]
        take = tracks[key]
        marks = take["marks"]
        subs.extend(split_words(c, take))
        _, audio = wavfile.read(out / "audio" / (key + ".wav"))
        for j in range(math.ceil(len(audio) / STEP)):
            center = (j + 0.5) * STEP
            rms = np.linalg.norm(
                audio[j * STEP : (j + 1) * STEP].astype("f") / 32768
            ) / math.sqrt(STEP)
            ph = next((ph for ph, end in marks if end > center), "$")
            w, h = shape(ph) if marks else (0.061, 0.05)
            if rms > 0.009 and w:
                lips[c["who"]][str(c["first"] + j)] = [
                    w,
                    h * float(min(1, rms * 10 + 0.15)),
                ]
    return lips, subs, tracks


def indices(p, step):
    return [i for x in p["shots"] for i in range(x["start"], x["stop"], step)]


def draw(out, todo, args):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
    for a in range(0, len(todo), 800):
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            str(args.threads),
            "--python-exit-code",
            "1",
            "-P",
            str(HERE / "bakery.py"),
            "--",
            str(out / "job.json"),
            str(out / "raw"),
            json.dumps(todo[a : a + 800]),
            str(args.samples),
        ]
        with (out / "render.log").open("ab") as log:
            subprocess.run(
                cmd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True
            )


def design_audio(p, out, tracks, take_folder=None):
    from score import duck

    n = p["shots"][-1]["stop"] * STEP
    rng = np.random.default_rng(987)
    speech, room, foley, music = [np.zeros((n, 2), "f") for _ in range(4)]
    spans = []
    for c in p["cues"]:
        a = c["first"] * STEP
        rate, v = wavfile.read(out / "audio" / (c["id"] + ".wav"))
        require(
            rate == RATE and len(v) <= STEP * (c["stop"] - c["first"]),
            "Re-record " + c["id"],
        )
        v = v.astype("f") / 32768
        # A character impersonation belongs to the script. Never transform actors' WAVs.
        if tracks[c["id"]]["source"] == "piper" and "prosody" in c:
            from delivery import direct_voice

            hz, curve = c["prosody"]
            require(88 <= hz <= 360, "Invalid pitch target")
            v = direct_voice(
                v,
                RATE,
                "A" if hz < 165 else "L",
                c["text"],
                "hope",
                hz=hz,
                contour=curve,
            )
        speech[a : a + len(v)] = balance(v, c.get("pan", 0)) * 10 ** (
            c.get("db", 0) / 20
        )
        spans.append((a, a + len(v)))

    def lay(bus, i, x, pan=0):
        if i >= n:
            return
        x = x[: n - i]
        bus[i : i + len(x)] += balance(x, pan)

    # Shop ventilation, glass entry chime, paper, dry adhesive and a slipping moustache.
    for j in range(2):
        room[:, j] = (
            texture(n, rng, 83, 370) * 0.052 + texture(n, rng, 910, 3600) * 0.005
        )
    for frame, kind in p.get("fx", []):
        t = np.arange(round(RATE * (0.95 if kind == "bell" else 0.32))) / RATE
        if kind == "bell":
            x = 0.054 * (
                bell(1132, t, 6.2) + 0.65 * bell(1567, np.maximum(0, t - 0.096), 8.4)
            )
        elif kind == "cloth":
            x = 0.24 * texture(len(t), rng, 127, 1053) * np.sin(np.pi * t / 0.32) ** 3
        elif kind == "tape":
            x = (
                0.091
                * texture(len(t), rng, 990, 6780)
                * (0.4 + np.sin(431 * t) ** 4)
                * np.exp(-14 * t)
            )
        elif kind == "pop":
            x = 0.14 * np.sin(2 * np.pi * (775 * t - 1480 * t**2)) * np.exp(-21 * t)
        else:
            x = 0.09 * bell(322, t, 17) + 0.041 * bell(975, t, 26)
        lay(foley, frame * STEP, x, -0.19 if kind != "bell" else 0.34)
    # Optional external stems override the corresponding synthetic bus.
    for f, note, duration, level in p.get("score", []):
        require(
            type(f) is int
            and 0 <= f < n // STEP
            and type(duration) is int
            and 0 < duration <= 300
            and 24 <= note <= 99
            and 0 <= level <= 0.20,
            "Invalid music note",
        )
        t = np.arange(STEP * duration) / RATE
        x = (
            level
            * bell(440 * 2 ** ((note - 69) / 12), t, 6)
            * np.clip((t[-1] - t) * 20, 0, 1)
        )
        lay(music, f * STEP, x, 0.19 if note > 60 else -0.21)
    stems = {"speech": speech, "music": music, "room": room, "foley": foley}
    for name in ("room", "foley", "music"):
        f = take_folder / (name + ".wav") if take_folder else None
        if f and f.exists():
            rate, v = wavfile.read(f)
            require(
                rate == RATE and v.dtype == np.int16 and v.shape == (n, 2),
                "Supply full-length 48 kHz stereo PCM16 " + name,
            )
            stems[name][:] = v.astype("f") / 32768
    ducking = duck(n, spans)
    music *= ducking[:, None]
    room *= 0.67 + 0.33 * ducking[:, None]
    for j in range(2):
        for taps, level in [(809, 0.054), (1433, 0.034)]:
            delay = taps + 112 * j
            speech[delay:, j] += speech[:-delay, j] * level
    for name, stem in stems.items():
        wavfile.write(out / (name + ".wav"), RATE, stem)
    mix = speech + room + music + foley
    mix[:480] *= np.linspace(0, 1, 480)[:, None]
    mix[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    wavfile.write(
        out / "mix.wav", RATE, (mix / max(1, np.max(np.abs(mix)) / 0.93)).astype("f")
    )


def select(p, clips, out, size):
    """Accept only exact-size, full-length, selected video takes. Never freeze a short source."""
    for shot in p["shots"]:
        key = shot["id"]
        take = shot.get("take", key)
        require(valid_id(take), "Invalid take name")
        src = (clips / (take + ".mp4")).resolve(strict=True)
        v = next(x for x in probe(src)["streams"] if x["codec_type"] == "video")
        require(
            [v["width"], v["height"]] == size
            and v.get("sample_aspect_ratio") in (None, "1:1"),
            "Reframe " + key,
        )
        handle = shot.get("trim", 0)
        frames = shot["stop"] - shot["start"]
        require(type(handle) is int and handle >= 0, "Negative or fractional handle")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-nostdin",
                "-i",
                str(src),
                "-an",
                "-vf",
                f"fps=30,trim=start_frame={handle}:end_frame={handle + frames},setpts=PTS-STARTPTS",
                "-fps_mode",
                "passthrough",
                "-frames:v",
                str(frames),
                "-start_number",
                str(shot["start"]),
                str(out / "raw" / "%06d.png"),
            ],
            check=True,
        )
        require(
            (out / "raw" / f"{shot['stop'] - 1:06}.png").exists(),
            "Take ends early " + key,
        )


def captions(image, job, frame):
    active = next((q for q in job["subs"] if q["start"] <= frame < q["stop"]), None)
    if not active:
        return
    w, h = image.size
    draw = ImageDraw.Draw(image)
    y = round(h * active["baseline"])
    col = job["plan"]["cast"][active["who"]].get("color", "#FFE095")
    label(
        draw,
        job["font"],
        w,
        active.get("label", active["who"]).upper(),
        y - 0.067 * w,
        0.039,
        col,
        stroke=0.006,
    )
    label(
        draw,
        job["font"],
        w,
        active["text"].upper(),
        y,
        0.066,
        "#FFF9EC",
        stroke=0.007,
        limit=0.81,
    )


def export(out, job, denoise):
    w, h = job["size"]
    p = job["plan"]
    n = p["shots"][-1]["stop"]
    output = out / "film.mp4"
    require(not output.exists(), "Output already exists")
    raw = out / "raw"
    filters = f"loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,asetpts=N/SR/TB,apad,atrim=end_sample={n * STEP}"
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        f"{w}x{h}",
        "-r",
        "30",
        "-i",
        "-",
        "-i",
        str(out / "mix.wav"),
        "-af",
        filters,
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "fast",
        "-threads",
        "4",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(out / "encode.mp4"),
    ]
    dn = Denoiser(denoise)
    try:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            try:
                for shot in p["shots"]:
                    for f in range(shot["start"], shot["stop"]):
                        if (f - shot["start"]) % job["step"] == 0:
                            clean = out / "clean" / f"{f:06d}.png"
                            if clean.is_file() and clean.stat().st_size > 0:
                                with Image.open(clean) as image:
                                    base = image.convert("RGB")
                            else:
                                with Image.open(raw / clean.name) as image:
                                    base = image.convert("RGB")
                                if job.get("backend") != "clips":
                                    base = grade(dn(base))
                                clean.parent.mkdir(exist_ok=True)
                                base.save(clean, compress_level=1)
                            require(base.size == (w, h), f"Frame size changed at {f}")
                        final = base.copy()
                        captions(final, job, f)
                        proc.stdin.write(final.tobytes())
            finally:
                proc.stdin.close()
        require(proc.returncode == 0, "Encoding failed")
    finally:
        dn.close()
    (out / "encode.mp4").rename(output)
    report = measure(output, dict(size=job["size"], fps=FPS, shots=[{"frames": n}]))
    report["sha256"] = digest(output)
    report["label"] = "PROTOTYPE" if job.get("prototype", True) else "REVIEW_REQUIRED"
    report["unique_pose_budget"] = len(indices(p, job["step"]))
    write(out / "report.json", report)
    return report


def brief(p, out):
    lines = ["# " + p["title"], "", p.get("style", ""), ""]
    for shot in p["shots"]:
        a, b = shot["start"], shot["stop"]
        lines.extend(
            [
                f"## {shot['id']} · {a / FPS:.2f}–{b / FPS:.2f} s",
                shot["purpose"],
                shot["acting"],
                shot.get("camera_note", ""),
                shot.get("take_b", ""),
            ]
        )
        for key, name in (("needs", "Sudah diketahui"), ("show", "Bukti baru")):
            if key in shot:
                lines.append(name + " · " + json.dumps(shot[key], ensure_ascii=False))
        for c in p["cues"]:
            if c["first"] < b and c["stop"] > a:
                visible = f"{(c['first'] - a) / FPS:+.2f} s · {c['who']} · {c['text']}"
                lines.append(visible + " · " + c.get("direction", ""))
        lines.extend(
            [
                "",
                "A · Rekam gerak utama sekali utuh. Pertahankan tangan, arah layar, busana dan benda hingga keluar frame.",
                "B · Ubah penekanan atau ukuran gambar. Pertahankan waktu bukti, reaksi, kontak dan posisi akhir. Sisakan ruang takarir. Simpan tanpa teks atau musik.",
                "",
            ]
        )
    (out / "takes.md").write_text("\n\n".join(lines), encoding="utf8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("story", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--backend", choices=["bakery", "clips"], default="bakery")
    for name in ("takes", "model", "clips", "font"):
        cli.add_argument("--" + name, type=Path)
    for name in ("check", "denoise", "resume", "boards", "recorded"):
        cli.add_argument("--" + name, action="store_true")
    cli.add_argument("--width", type=int, default=432)
    cli.add_argument("--samples", type=int, default=6)
    cli.add_argument("--threads", type=int, default=6)
    cli.add_argument("--step", type=int, choices=(1, 2, 3), default=1)
    a = cli.parse_args()
    p = json.loads(a.story.read_text(encoding="utf8"))
    stage = a.backend == "bakery"
    total, timeline = validate(p, stage)
    require(
        a.width % 18 == 0
        and 180 <= a.width <= 2160
        and a.threads >= 1
        and a.samples > 0,
        "Use an even 9:16 resolution and positive threads, samples",
    )
    require(stage or (a.step == 1 and not a.boards), "Clips use full motion")
    if not a.check and not a.resume and not stage:
        require(a.clips, "Supply --clips")
    out = a.out.resolve()
    require(not (a.resume and a.check), "Use a new directory to check")
    if not a.resume:
        require(
            not out.exists() or not list(out.iterdir()), "Choose an empty output folder"
        )
        out.mkdir(exist_ok=True, parents=True)
        brief(p, out)
        write(out / "continuity.json", timeline)
    if a.check:
        print(
            len(timeline), "shots", total, "frames. Check takes.md and continuity.json"
        )
        return
    locked = dict(
        plan=p,
        step=a.step,
        size=[a.width, a.width * 16 // 9],
        backend=a.backend,
        font=str(Path(typeface(a.font)).resolve(strict=True)),
        samples=a.samples,
        denoise=a.denoise,
        recorded=a.recorded,
        renderer=digest(HERE / "bakery.py"),
        editor=digest(Path(__file__)),
    )
    if a.resume:
        require(
            stage and not (out / "film.mp4").exists(),
            "Only resume incomplete Blender jobs",
        )
        job = json.loads((out / "job.json").read_text())
        require(
            all(job[k] == v for k, v in locked.items()),
            "Plan or rendering settings changed",
        )
        require(job["mix_sha"] == digest(out / "mix.wav"), "Mix changed")
    else:
        (out / "raw").mkdir()
        if a.recorded and p["cues"]:
            require(
                a.takes
                and all((a.takes / (c["id"] + ".wav")).is_file() for c in p["cues"]),
                "Supply every recorded line. No demo substitution",
            )
        lips, subs, tracks = perform(p, out, a.model, a.takes)
        design_audio(p, out, tracks, a.takes)
        job = dict(
            **locked,
            lips=lips,
            subs=subs,
            prototype=(a.step > 1 or not a.recorded),
            mix_sha=digest(out / "mix.wav"),
        )
        write(out / "job.json", job)
    if stage:
        frames = indices(p, a.step)
        if a.boards:
            frames = sorted(
                {
                    g
                    for x in p["shots"]
                    for g in (
                        x["start"],
                        x["start"]
                        + ((x["stop"] - 1 - x["start"]) // (2 * a.step)) * a.step,
                    )
                }
            )

        def valid(i):
            path = out / "raw" / f"{i:06d}.png"
            try:
                with Image.open(path) as im:
                    if list(im.size) != job["size"]:
                        return False
                    im.verify()
                return True
            except (OSError, ValueError, SyntaxError):
                return False

        todo = [i for i in frames if not valid(i)]
        for i in todo:
            (out / "clean" / f"{i:06d}.png").unlink(missing_ok=True)
        draw(out, todo, a)
        if a.boards:
            print("Boards only. Review raw frames and continue with --resume.")
            return
    else:
        require(a.clips, "Supply --clips")
        select(p, a.clips, out, job["size"])
    report = export(out, job, a.denoise)
    print(report["label"], out / "film.mp4", report["review"])
    if report["review"]:
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        StopIteration,
        subprocess.CalledProcessError,
    ) as e:
        sys.exit("Cannot render: " + str(e))
