"""Measure an exported video. Never modifies the input or certifies story quality."""
import argparse
import json
from fractions import Fraction
import math
from pathlib import Path
import re
import subprocess
import sys


def run(args):
    p = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise ValueError(p.stderr[-1800:])
    return p


def probe(path):
    cmd = ["ffprobe", "-v", "error", "-show_streams", "-show_format",
           "-of", "json", str(Path(path).resolve(strict=True))]
    return json.loads(run(cmd).stdout)


def timestamp_gaps(src, stream):
    # Stream duration can hide a discontinuity near the last loudnorm buffer.
    raw = run(["ffprobe", "-loglevel", "error", "-select_streams", str(stream["index"]),
               "-show_packets", "-show_entries", "packet=pts,duration", "-of", "csv=p=0", src]).stdout
    unit = float(Fraction(stream["time_base"]))
    expected = None
    issues = []
    for line in raw.splitlines():
        fields = line.split(",")
        if len(fields)<2 or not all(v.lstrip("-").isdigit() for v in fields[:2]):
            continue
        pts, duration = map(int,fields[:2])
        if expected is not None and abs(pts-expected)*unit > .002:
            issues.append({"at_s":round(expected*unit,6),"delta_s":round((pts-expected)*unit,6)})
        expected = pts + duration
    return issues


def measure(path, plan=None):
    src = str(Path(path).resolve(strict=True))
    meta = probe(src)
    v = next((s for s in meta["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in meta["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        raise ValueError("Video stream missing")
    fps = float(Fraction(v["avg_frame_rate"]))
    dur = float(v.get("duration") or meta["format"]["duration"])
    flags = []
    report = {"file": Path(src).name, "width": v["width"], "height": v["height"],
              "fps_avg": round(fps, 5), "seconds_video": dur, "review": flags}
    base = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-i", src]
    log = run(base + ["-map", f"0:{v['index']}", "-an", "-vf",
               "blackdetect=d=0.3:pix_th=0.08,freezedetect=n=-60dB:d=0.8",
               "-f", "null", "-"]).stderr
    events = re.findall(r"(?:black_start|freeze_start):\s*([0-9.]+)", log)
    report["black_or_freeze"] = [l.split("] ")[-1].strip() for l in log.splitlines()
                                 if "black_start:" in l or "lavfi.freezedetect." in l]
    if events:
        flags.append("Review black or still intervals against intentional holds")
    if plan:
        expected = sum(s["frames"] for s in plan["shots"]) / plan["fps"]
        report["duration_error_frames"] = round((dur-expected)*plan["fps"], 3)
        if abs(report["duration_error_frames"]) > 1.01:
            flags.append("Duration differs by over one frame")
        if abs(plan["fps"] - fps) > 0.01:
            flags.append("FPS mismatch")
        if [v["width"], v["height"]] != plan["size"]:
            flags.append("Frame size mismatch")
    if a:
        report["audio_gaps"] = timestamp_gaps(src,a)
        if report["audio_gaps"]:
            flags.append("Check gaps or overlaps in audio timestamps")
        log = run(base + ["-map", f"0:{a['index']}", "-vn", "-af",
                  "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f","null","-"]).stderr
        blocks = re.findall(r'\{\s*"input_i".*?\}', log, re.S)
        if not blocks:
            raise ValueError("Missing loudness report")
        raw = json.loads(blocks[-1])
        def metric(key):
            value = float(raw[key])
            return value if math.isfinite(value) else None
        i, tp = metric("input_i"), metric("input_tp")
        report["audio"] = {"integrated_lufs": i, "true_peak_dbtp": tp,
                           "lra_lu": metric("input_lra"), "channels": a["channels"],
                           "sample_rate": a["sample_rate"]}
        if i is None or abs(i+16) > 2:
            flags.append("Review integrated level against house target -16 +/-2 LUFS")
        if tp is None or tp > -1:
            flags.append("Review peak against house ceiling -1 dBTP")
        if a.get("duration") and abs(dur-float(a["duration"])) > max(0.08, 2/fps):
            flags.append("Check differing stream durations")
    else:
        report["audio"] = None
        flags.append("No audio stream")
    report["human_review_required"] = ["plot and knowledge", "face and hands", "mouth sync",
        "speech clarity on phone", "caption contrast and safe areas", "rights and consent"]
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("video")
    cli.add_argument("--plan", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--strict", action="store_true", help="Exit 2 when any flag is raised")
    args = cli.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8")) if args.plan else None
    result = measure(args.video, plan)
    data = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        if args.out.resolve() in [Path(args.video).resolve(), args.plan and args.plan.resolve()]:
            raise ValueError("Report must not overwrite an input")
        args.out.write_text(data, encoding="utf-8")
    print(data, end="")
    return 2 if args.strict and result["review"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, ZeroDivisionError) as e:
        sys.exit(f"Cannot inspect cut: {e}")
