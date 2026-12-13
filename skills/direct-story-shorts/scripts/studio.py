"""Build an original, voiced 3D short from an explicit StoryShorts stage plan."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from direct import read, require, save, SPEECH
from performance import motion, record, animate
from score import mix, SOUNDS
from finish import Denoiser, check, process, typeface, export

HERE = Path(__file__).resolve().parent


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf8")


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def memory(t, previous):
    st = t.data["studio"]
    ep = st["episode"]
    require(type(ep) is int and ep > 0, "Positive episode number required")
    identity = {
        "actors": st["actors"],
        "voices": {n: a.get("voice") for n, a in t.data["cast"].items()},
        "set": st.get("set", "platform"),
        "seed": st["seed"],
        "floor": st.get("floor", "384062"),
    }
    require(identity["set"] in ("platform", "cafe"), "Choose platform or cafe")
    if previous:
        require(
            previous["series"] == st["series"] and previous["episode"] + 1 == ep,
            "Series/episode mismatch",
        )
        require(
            previous["identity"] == identity, "Character, voice or world changed between episodes"
        )
        for k, v in previous["final"].items():
            got = t.data["initial"].get(k)
            require(type(got) is type(v) and got == v, "Episode continuity mismatch: " + k)
    else:
        require(ep == 1, "Pass --previous from the preceding episode")
    return dict(series=st["series"], episode=ep, identity=identity, final=t.states[-1]["out"])


def indices(t, step):
    return [t.offsets[s["id"]] + i for s in t.data["shots"] for i in range(0, s["frames"], step)]


def draw(out, idx, samples, threads):
    # Bound argument lengths even when compiling a long episode on Windows.
    for first in range(0, len(idx), 1200):
        subset = idx[first : first + 1200]
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "-t",
            str(threads),
            "--python-exit-code",
            "1",
            "-P",
            str(HERE / "stage.py"),
            "--",
            str(out / "job.json"),
            str(out / "raw"),
            json.dumps(subset),
            str(samples),
        ]
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
        with (out / "render.log").open("ab") as log:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        require(result.returncode == 0, "Blender failed. See render.log and resume with --resume")


def render_checked(out, idx, frames, size, samples, threads, draw_fn=draw):
    raw = out / "raw"
    clean = out / "clean"
    retried = []

    def inspect():
        errors = {}
        for i in idx:
            problem = check(raw, i, frames[i], size)
            if problem:
                errors[i] = problem
        return errors

    failures = inspect()
    for attempt in range(2):
        if not failures:
            break
        bad = list(failures)
        if attempt:
            retried = bad
            # Pull back an entire failing shot together to avoid a one-frame jump.
            shots = {frames[i]["shot"] for i, v in failures.items() if "outside" in v}
            if shots:
                for i, j in frames.items():
                    if j["shot"] in shots:
                        j["camera"][6] *= 0.72
                bad = sorted(set(bad) | {i for i in idx if frames[i]["shot"] in shots})
                job = load(out / "job.json")
                job["frames"] = frames
                dump(out / "job.json", job)
        for i in bad:
            (clean / f"{i:06d}.png").unlink(missing_ok=True)
        draw_fn(out, bad, samples * (attempt + 1), threads)
        failures = inspect()
    report = dict(poses=len(idx), retried=retried, failures=failures)
    dump(out / "picture.json", report)
    require(not failures, "Unresolved visual issues. See picture.json and revise the shot")
    return report


def valid_clean(path, size):
    from PIL import Image

    try:
        with Image.open(path) as image:
            if list(image.size) != size:
                return False
            image.verify()
        return True
    except (OSError, ValueError, SyntaxError):
        return False


def options():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--previous", type=Path)
    cli.add_argument(
        "--model", type=Path, help="Local Piper ONNX or directory with <voice>.onnx models"
    )
    cli.add_argument("--takes", type=Path, help="Optional WAV and alignment overrides by cue ID")
    cli.add_argument(
        "--step", type=int, choices=[1, 2], default=1, help="Frames per character pose"
    )
    cli.add_argument("--samples", type=int, default=16)
    cli.add_argument("--threads", type=int, default=0)
    cli.add_argument("--denoise", action="store_true", help="Use CPU oidn after Cycles render")
    cli.add_argument("--font", type=Path)
    cli.add_argument("--clean", action="store_true", help="Omit burned titles and captions")
    cli.add_argument("--strict", action="store_true")
    cli.add_argument(
        "--resume", action="store_true", help="Reuse the locked takes of an unfinished build"
    )
    cli.add_argument(
        "--prepare-only",
        action="store_true",
        help="Generate dialogue, score and animation paths only",
    )
    cli.add_argument(
        "--plan-only",
        action="store_true",
        help="Check motion and series continuity without audio or rendering",
    )
    return cli.parse_args()


def run(a):
    t = read(a.plan)
    require(
        "studio" in t.data,
        "Need a 3D stage plan. See assets/separuh.json or use assemble.py for existing clips",
    )
    st = t.data["studio"]
    require(
        0 <= st.get("rain", 0) <= 2
        and all(
            type(st.get(k, 0)) is int and 0 <= st.get(k, 0) <= t.total
            for k in ("title_frames", "fade")
        ),
        "Check rain, fade or title_frames",
    )
    require(a.samples > 0 and a.threads >= 0, "Invalid samples or thread count")
    for c in t.cues:
        if c["kind"] not in SPEECH:
            require(
                c.get("sound") in SOUNDS
                or (a.takes and (a.takes / (c["id"] + ".wav")).exists())
                or a.resume,
                c["id"] + " needs a sound preset or local WAV",
            )
    for w in t.warnings:
        print("REVIEW", w)
    require(not a.strict or not t.warnings, "Correct plan warnings before rendering")
    frames = motion(t)
    state = memory(t, load(a.previous) if a.previous else None)
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    require(not (out / "film.mp4").exists(), "Do not overwrite an existing cut")
    require(a.resume or not any(out.iterdir()), "Use an empty --out or --resume")
    if a.plan_only:
        require(not a.resume and not a.prepare_only, "Use --plan-only separately")
        save(t, out)
        dump(out / "planned-poses.json", frames)
        dump(out / "planned-state.json", state)
        print(f"Checked {len(frames)} poses / {len(t.offsets)} shots. No media produced.")
        return 0
    signature = hashlib.sha256(a.plan.read_bytes()).hexdigest()
    lock = dict(plan=signature, samples=a.samples, step=a.step, denoise=a.denoise)
    if a.resume:
        require(load(out / "lock.json") == lock, "Plan or render settings changed. Use a new --out")
        frames = {int(i): j for i, j in load(out / "job.json")["frames"].items()}
        mix_stats = load(out / "soundtrack.json")
    else:
        save(t, out)
        takes = record(t, out, a.model, a.takes)
        animate(t, frames, out, takes)
        mix_stats = mix(t, out, a.takes)
        dump(out / "job.json", dict(plan=t.data, frames=frames))
        dump(out / "soundtrack.json", mix_stats)
        dump(out / "lock.json", lock)
    if a.prepare_only:
        print("Audio and poses only. No MP4 yet. Resume with the same settings.")
        return 0
    for name in ["blender", "ffmpeg", "ffprobe"]:
        require(shutil.which(name), name + " is required on PATH")
    font = typeface(a.font) if not a.clean else None
    idx = indices(t, a.step)
    for d in ["raw", "clean"]:
        (out / d).mkdir(exist_ok=True)
    denoiser = Denoiser(a.denoise)
    try:
        print(f"Rendering {len(idx)} poses. See {out / 'render.log'}", flush=True)
        visual = render_checked(out, idx, frames, t.data["size"], a.samples, a.threads)
        for i in idx:
            if not valid_clean(out / "clean" / f"{i:06d}.png", t.data["size"]):
                process(out / "raw", out / "clean", i, denoiser)
    finally:
        denoiser.close()
    qc = export(t, out, a.step, font, not a.clean)
    qc.update(
        visual=visual,
        mix=mix_stats,
        step=a.step,
        frames=t.total,
        sync={k: v["alignment"] for k, v in load(out / "speech.json").items()},
    )
    dump(out / "qc.json", qc)
    dump(out / "memory.json", state)
    for msg in qc["review"]:
        print("REVIEW", msg)
    print(out / "film.mp4", qc["audio"])
    return 2 if a.strict and qc["review"] else 0


if __name__ == "__main__":
    try:
        sys.exit(run(options()))
    except (
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        OSError,
        ImportError,
        subprocess.CalledProcessError,
    ) as e:
        sys.exit(f"Studio error: {e}")
