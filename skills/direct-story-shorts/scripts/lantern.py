"""Direct a sustained performance, one timed cut at a time."""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from direct import require
from performance import RATE, record
from scipy.io import wavfile
from score import balance, bell, texture

SETS = ["bengkel", "gang", "pasar", "dermaga", "kapal"]
ACTIONS = "signal nod look lift off lean shake sit on stand walk listen run pass distant reply place exit still greet".split()
MOODS = "hope smile worry shock sad".split()

FPS = 24
SAMPLES = RATE // FPS


def read_caption(text):
    import textwrap

    require(
        isinstance(text, str) and not any(x in text for x in "{}\\\r\n"),
        "Invalid subtitle",
    )
    lines = textwrap.wrap(text, 26)
    require(0 < len(lines) <= 2, "Split long dialogue")
    choices = [
        (text[:i], text[i + 1 :])
        for i, c in enumerate(text)
        if c == " " and max(i, len(text) - i - 1) <= 26
    ]
    if len(lines) == 2 and choices:
        lines = min(
            choices,
            key=lambda ab: (
                abs(len(ab[0]) - len(ab[1])) - 6 * ab[0].endswith((".", ",", "!", "?"))
            ),
        )
    return lines


def plan(path):
    doc = json.loads(Path(path).read_text(encoding="utf8"))
    lengths = doc["frames"]
    require(
        len(lengths) == len(doc["shots"])
        and all(type(n) == int and 36 <= n <= 144 for n in lengths),
        "One 36–144 frame duration required per shot",
    )
    require(
        isinstance(doc.get("cast"), dict)
        and all(isinstance(w, str) and w.isalpha() for w in doc["cast"]),
        "Invalid cast name",
    )
    read_caption(doc["title"])
    require(len(doc["title"]) <= 20, "Use a short title")
    for actor in doc["cast"].values():
        require(
            all(
                type(actor.get(k)) in (int, float) and 0.65 <= actor[k] <= 1.35
                for k in ("pace", "pitch")
            ),
            "Pitch and pace must be between 0.65 and 1.35",
        )
    names = {name[0]: name for name in doc["cast"]}
    require(set(names) == set("LBA") and len(doc["cast"]) == 3, "Roles L B A required")
    cues = []
    seated = False
    owner = "L"
    lit = True
    timeline = []
    cursor = 0
    for i, (location, cast, prop, cam, act, mood, speaker, line) in enumerate(
        doc["shots"]
    ):
        n = lengths[i]
        require(
            all(isinstance(field, str) for field in doc["shots"][i]),
            "Every shot field must be text",
        )
        if line:
            read_caption(line)
        require(
            (location == "kapal") == (cast == "A"), "Only Ayah appears on the ferry"
        )
        require(
            act not in ("sit", "stand")
            or (location in ("pasar", "bengkel") and cast == "LB"),
            "Need both children and a bench",
        )
        require(
            not seated or location == doc["shots"][i - 1][0],
            "Cannot leave a bench seated",
        )
        require(
            act != "distant" or location == "kapal", "Distant shore requires a boat"
        )
        require(
            act != "reply" or (location == "dermaga" and not speaker),
            "Reply is a reverse shot without an on-camera speaker",
        )
        require(
            act not in ("signal", "on", "off", "pass", "place", "lift")
            or prop in ("L", "B"),
            "Action requires a held prop",
        )
        require(act != "signal" or lit, "Cannot signal with a broken lantern")
        require(
            act != "on" or (not lit and prop == "L"), "Only Laras can relight the lamp"
        )
        require(act != "off" or lit, "Already dark")
        require(
            act != "exit" or (prop == "rail" and cast == "LB"),
            "Set down the lantern before leaving",
        )
        require(
            prop != "rail" or location in ("dermaga", "kapal"),
            "The landing stays on the pier",
        )
        require(
            cast != "" or (prop == "rail" and act == "still"),
            "Empty stage requires a still prop",
        )
        minimum = {
            "exit": 110,
            "pass": 105,
            "place": 106,
            "signal": 109,
            "reply": 92,
            "distant": 92,
            "sit": 67,
            "stand": 60,
            "on": 60,
        }.get(act, 36)
        require(n >= minimum, f"Cut {i + 1} ends before action completes")
        key = f"s{i + 1:03d}"
        require(
            location in SETS and act in ACTIONS and mood in MOODS,
            key + " unknown stage direction",
        )
        require(
            cast in ("LB", "A", "LAB", "")
            and (not speaker or len(speaker) == 1 and speaker in cast)
            and bool(line) == bool(speaker),
            key + " invalid cast",
        )
        require(cam in ("wide", "hands", "lamp", *cast), key + " camera")
        require(
            prop == ("shore" if location == "kapal" else owner),
            key + " broken ownership",
        )
        require(prop in cast or prop in ("shore", "rail"), key + " missing holder")
        require(
            not seated or act not in ("sit", "walk", "run", "exit"), key + " rise first"
        )
        require(act != "stand" or seated, key + " already standing")
        timeline.append(
            dict(
                cut=key,
                holder=owner,
                seated=seated,
                lit=lit,
                first=cursor,
                frames=n,
            )
        )
        cursor += n
        if act in ("sit", "stand"):
            seated = act == "sit"
        if act in ("on", "off"):
            lit = act == "on"
        if act == "pass":
            require(cast == "LB" and prop == "L", key + " invalid exchange")
            owner = "B"
        if act == "place":
            require(prop == "B" and location == "dermaga", key + " invalid landing")
            owner = "rail"
        if speaker:
            cues.append(
                dict(
                    kind="dialogue",
                    who=names[speaker],
                    id=key,
                    first=0,
                    stop=n - 8,
                    start=0,
                    end=n - 8,
                    length=dict(smile=0.97, shock=0.94, hope=1, worry=1.03, sad=1.09)[
                        mood
                    ],
                    text=line,
                    say=doc.get("pronounce", {}).get(key, line),
                )
            )
    require(timeline, "Empty story")
    return SimpleNamespace(
        doc=doc,
        cues=cues,
        fps=FPS,
        timeline=timeline,
        data=dict(
            studio=dict(actors=doc["cast"]),
            cast={name: dict(voice=name) for name in names.values()},
        ),
    )


def prepare(t, out, model, library):
    out.mkdir(exist_ok=True, parents=True)
    takes = record(t, out, model, library)
    (out / "align.json").write_text(json.dumps(takes))
    (out / "story.json").write_text(json.dumps(t.doc))
    (out / "continuity.json").write_text(json.dumps(t.timeline, indent=2))


def offset(t, i, takes):
    key = t.timeline[i]["cut"]
    if key not in takes:
        return 0
    row = t.doc["shots"][i]
    lead = {"shock": 0.21, "smile": 0.35, "hope": 0.46, "worry": 0.52, "sad": 0.69}[
        row[5]
    ]
    if row[4] in ("listen", "look", "lean"):
        lead += 0.12
    if row[4] == "signal":
        lead = 0.31
    return min(
        round(RATE * lead),
        t.timeline[i]["frames"] * SAMPLES - takes[key]["samples"] - RATE // 6,
    )


def verify_audio(t, out):
    require(
        json.loads((out / "story.json").read_text()) == t.doc,
        "Story changed after recording",
    )
    takes = json.loads((out / "align.json").read_text())
    require(
        set(takes) == {c["id"] for c in t.cues},
        "Speech manifest does not match current cues",
    )
    for cue in t.cues:
        key = cue["id"]
        rate, x = wavfile.read(out / "audio" / (key + ".wav"))
        data = takes[key]
        require(
            rate == RATE
            and x.dtype == np.int16
            and x.ndim == 1
            and len(x) == data["samples"]
            and len(x) <= cue["stop"] * SAMPLES
            and np.any(x),
            "Changed or invalid voice file " + key,
        )
        last = 0
        for phone, stop in data["marks"]:
            require(
                isinstance(phone, str) and type(stop) == int and last < stop <= len(x),
                "Invalid phone timing " + key,
            )
            last = stop
        require(
            bool(last) == (data["alignment"] == "phonemes"), "Missing alignment " + key
        )
    return takes


def render(t, out, width, jobs, selected=None):
    import tempfile
    from concurrent.futures import ThreadPoolExecutor

    from performance import animate
    from sets import paint

    require(width in [360, 540, 720, 1080], "Unsupported width")
    takes = json.loads((out / "align.json").read_text())
    require(
        json.loads((out / "story.json").read_text()) == t.doc,
        "Changed score, use a new folder",
    )
    for name in {("laut" if r[4] == "reply" else r[0]) for r in t.doc["shots"]}:
        paint(name, out / (name + ".raw"))
    with tempfile.TemporaryDirectory() as temp:
        binary = Path(temp) / "stage"
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-ffast-math",
                str(Path(__file__).with_suffix(".cpp")),
                "-o",
                str(binary),
            ],
            check=True,
        )

        def shot(i):
            row = t.doc["shots"][i]
            state = t.timeline[i]
            key = state["cut"]
            frames = [dict(mouth={}) for _ in range(state["frames"])]
            cue = [c for c in t.cues if c["id"] == key]
            animate(SimpleNamespace(cues=cue, fps=FPS), frames, out, takes)
            delay = round(offset(t, i, takes) / SAMPLES)
            cmd = (
                " ".join(x or "-" for x in row[:7])
                + f" {int(state['seated'])} {int(state['lit'])} {i} {state['frames'] / FPS}\n"
            )
            for f in range(state["frames"]):
                a, b = (
                    next(iter(frames[f - delay]["mouth"].values()), (0, 0))
                    if f >= delay
                    else (0, 0)
                )
                cmd += f"{f} {a:.4f} {b:.4f}\n"
            output = out / (key + ".mp4")
            with subprocess.Popen(
                [
                    binary,
                    str(width),
                    out / (("laut" if row[4] == "reply" else row[0]) + ".raw"),
                    "-",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            ) as proc:
                proc.stdin.write(cmd.encode())
                proc.stdin.close()
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-y",
                        "-threads",
                        "1",
                        "-f",
                        "rawvideo",
                        "-pixel_format",
                        "rgb24",
                        "-video_size",
                        f"{width}x{width * 16 // 9}",
                        "-framerate",
                        "24",
                        "-i",
                        "-",
                        "-filter_threads",
                        "1",
                        "-pix_fmt",
                        "yuv420p",
                        "-threads",
                        "1",
                        "-preset",
                        "ultrafast",
                        "-crf",
                        "16",
                        output,
                    ],
                    stdin=proc.stdout,
                    check=True,
                )
                require(proc.wait() == 0, key + " stage failed")
            print(key, flush=True)

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            list(
                pool.map(shot, range(len(t.timeline)) if selected is None else selected)
            )
    (out / "join.txt").write_text(
        "".join("file " + m["cut"] + ".mp4\n" for m in t.timeline)
    )


def score(t, out, direct=False):
    from score import duck

    rng = np.random.default_rng(27)
    takes = json.loads((out / "align.json").read_text())
    total = sum(t.doc["frames"]) * SAMPLES
    mix = np.zeros((total, 2), dtype="f")
    spans = []
    subs = []

    def stamp(s):
        return f"0:{int(s) // 60:02}:{int(s) % 60:02}.{int(s * 100) % 100:02}"

    def caption(a, b, style, text):
        lines = read_caption(text)
        subs.append(
            f"Dialogue: 0,{stamp(a)},{stamp(b)},{style},,0,0,0,," + r"\N".join(lines)
        )

    def add(at, x, pan=0):
        i = int(at * RATE)
        if i < total:
            mix[i : i + len(x)] += balance(x[: total - i], pan)

    def tone(at, freq, gain, pan=0, decay=2.2):
        a = np.arange(3 * RATE) / RATE
        add(at, bell(freq, a, decay) * gain, pan)

    for i, row in enumerate(t.doc["shots"]):
        loc, cast, holder, cam, act, mood, speaker, line = row
        k = t.timeline[i]["first"] / FPS
        seconds = t.timeline[i]["frames"] / FPS
        key = t.timeline[i]["cut"]
        if line:
            begin = t.timeline[i]["first"] * SAMPLES + offset(t, i, takes)
            end = begin + takes[key]["samples"]
            spans.append((begin, end))
            caption(
                begin / RATE,
                min(k + seconds - 0.06, max(begin / RATE + 1.25, end / RATE + 0.24)),
                "Speech",
                line,
            )
        # Soft, phase-continuous environmental bed with overlapped edges.
        sea = loc in ("kapal", "dermaga")
        dur = t.timeline[i]["frames"] * SAMPLES + RATE
        x = np.arange(dur) / RATE
        surf = texture(dur, rng, 105, 2050 if sea else 800)
        surf *= (
            np.minimum(1, np.minimum(x, seconds + 1 - x))
            * (0.034 if sea else 0.017)
            * (0.72 + 0.28 * np.sin(x * 1.5))
        )
        add(k, surf, 0.27 * (-1) ** i)
        if act in ("walk", "run", "exit"):
            pace = 1.78 if act == "run" else 1.6 if act == "exit" else 1.09
            for start in np.arange(0.25 / pace, seconds - 0.25, 0.5 / pace):
                for delay, pan in [(0, -0.45), (0.081, 0.44)]:
                    u = np.arange(9000) / RATE
                    add(
                        k + start + delay,
                        (
                            texture(len(u), rng, 80, 1150) * 0.096
                            + 0.041 * np.sin(u * 773)
                        )
                        * np.exp(-u * 30),
                        pan,
                    )
        if act in ("pass", "place", "on", "off", "stand", "sit", "lift"):
            when = k + {"place": 3, "off": 1, "on": 1.95, "pass": 2.5}.get(act, 1.83)
            u = np.arange(12000) / RATE
            add(when, texture(len(u), rng, 260, 3750) * 0.15 * np.exp(-u * 28), 0.17)
            tone(when, 270 if act == "place" else 803, 0.061, 0.23, 12)
        if act in ("signal", "distant", "reply"):
            for j, pos in enumerate((0.43, 1.15, 1.96)):
                tone(
                    k + pos,
                    [659, 830, 988][j] * (0.5 if act == "reply" else 1),
                    0.077,
                    -0.26,
                    5 if j < 2 else 1.74,
                )
        if act == "listen" and loc == "gang":
            u = np.arange(3 * RATE) / RATE
            add(
                k + 0.47,
                (np.sin(2 * np.pi * 123 * u) + 0.47 * np.sin(2 * np.pi * 185 * u))
                * np.sin(np.pi * u / 3) ** 2
                * 0.099,
                -0.52,
            )
    # A recurring three-note call, reharmonised after the crossing.
    quiet = [
        (m["first"] / FPS - 1, (m["first"] + m["frames"]) / FPS)
        for m, row in zip(t.timeline, t.doc["shots"])
        if row[4] in ("listen", "signal", "reply", "distant")
    ]
    for i in range(math.ceil(total / RATE / 4)):
        root = [50, 47, 43, 45, 50, 42, 43, 45][i % 8]
        if any(left <= i * 4 <= right for left, right in quiet):
            continue
        for j, note in enumerate([0, 7, 14 if i % 4 != 1 else 15, 19, 26, 21, 19, 14]):
            if j % 2 and i % 3:
                continue
            tone(
                i * 4 + 0.5 * j,
                440 * 2 ** ((root + note - 69) / 12),
                0.063 if j == 0 else 0.034,
                0.26 * (-1) ** j,
                1.4 if j < 3 else 2.7,
            )
    mix *= duck(total, spans)[:, None]
    for cue, (start, end) in zip(t.cues, spans, strict=True):
        rate, a = wavfile.read(out / "audio" / (cue["id"] + ".wav"))
        require(rate == RATE and len(a) == end - start, "Voice file changed")
        row = t.doc["shots"][int(cue["id"][1:]) - 1]
        voice = a.astype("f") / 32768
        if direct:
            from delivery import direct_voice

            voice = direct_voice(voice, RATE, row[6], row[7], row[5])
        mix[start:end] += balance(voice, {"A": 0, "L": -0.078, "B": 0.078}[row[6]])
        # Distant early reflections give interior dialogue its own space.
        if row[0] in ("bengkel", "kapal"):
            for delay, pan in [(0.023, -0.52), (0.041, 0.56)]:
                add(start / RATE + delay, voice * 0.057, pan)
    mix[-RATE:] *= np.linspace(1, 0, RATE)[:, None]
    wavfile.write(out / "score.wav", RATE, (np.tanh(mix) * 32767).astype("int16"))
    caption(0.22, min(3.94, total / RATE - 0.12), "Title", t.doc["title"].upper())
    (out / "words.ass").write_text(
        """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Speech,DejaVu Sans,63,&H00FFFFFF,&H0,&H00281816,&H70200000,-1,0,0,0,100,100,0,0,1,6,3,2,55,55,282,1
Style: Title,DejaVu Serif,86,&H00C0E8FF,&H0,&H00281816,&H70200000,-1,0,0,0,100,100,6,0,1,4,3,8,40,40,206,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
        + "\n".join(subs)
        + "\n",
        encoding="utf8",
    )


def finish(t, out, width):
    import re

    from inspect_cut import measure

    pre = ["ffmpeg", "-nostdin", "-y", "-hide_banner"]
    r = subprocess.run(
        pre
        + [
            "-i",
            "score.wav",
            "-af",
            "loudnorm=I=-16:TP=-2:LRA=10:print_format=json",
            "-f",
            "null",
            "-",
        ],
        cwd=out,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    data = json.loads(re.findall(r'\{\s*"input_i".*?\}', r.stderr, re.S)[-1])
    filt = "loudnorm=I=-16:TP=-2:LRA=10:linear=true" + "".join(
        ":" + a + "=" + data[b]
        for a, b in [
            ("measured_I", "input_i"),
            ("measured_TP", "input_tp"),
            ("measured_LRA", "input_lra"),
            ("measured_thresh", "input_thresh"),
            ("offset", "target_offset"),
        ]
    )
    subprocess.run(
        pre
        + [
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-i",
            "join.txt",
            "-i",
            "score.wav",
            "-vf",
            "ass=words.ass,fade=in:d=0.22,fade=out:st="
            + str(sum(t.doc["frames"]) / FPS - 0.84)
            + ":d=0.84",
            "-af",
            filt + ",aresample=48000,asetpts=N/SR/TB",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "film.mp4",
        ],
        cwd=out,
        check=True,
    )
    report = measure(
        out / "film.mp4",
        dict(
            shots=t.timeline,
            fps=24,
            size=[width, width * 16 // 9],
        ),
    )
    alignment = json.loads((out / "align.json").read_text())
    report.update(
        phoneme_cues=sum(bool(item["marks"]) for item in alignment.values()),
        audio_cues=len(alignment),
        cuts_min_frames=min(t.doc["frames"]),
        cuts_max_frames=max(t.doc["frames"]),
        sets=sorted({r[0] for r in t.doc["shots"]}),
        shots=len(t.timeline),
        dialogues=len(t.cues),
        frames_planned=sum(t.doc["frames"]),
    )
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["review"])
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("story", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", type=Path)
    p.add_argument(
        "--direct-voice",
        action="store_true",
        help="Shape all takes with Praat. Use only when permitted.",
    )
    p.add_argument("--takes", type=Path)
    p.add_argument("--width", type=int, choices=(360, 540, 720, 1080), default=1080)
    p.add_argument("--jobs", type=int, choices=range(1, 10), default=3)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--resume", action="store_true")
    args = p.parse_args()
    t = plan(args.story)
    out = args.out
    print(
        len(t.timeline),
        "shots,",
        len(t.cues),
        "lines,",
        sum(t.doc["frames"]) / FPS,
        "seconds",
    )
    if args.check:
        return 0
    if args.resume:
        require(not args.model and not args.takes, "Resume uses existing audio")
    else:
        require(
            not out.exists() or not any(out.iterdir()),
            "Choose an empty output directory",
        )
        prepare(t, out, args.model, args.takes)
    verify_audio(t, out)
    if args.prepare:
        return 0
    score(t, out, args.direct_voice)
    render(t, out, args.width, args.jobs)
    return 2 if finish(t, out, args.width)["review"] else 0


if __name__ == "__main__":
    sys.exit(main())
