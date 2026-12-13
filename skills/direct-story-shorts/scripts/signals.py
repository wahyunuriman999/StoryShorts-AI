"""Check the three visible light pulses in the encoded Tiga Kedipan cut.

The crops below are calibrated to this production's camera moves at 180x320.
Other productions must define and verify their own visual evidence.
"""

import json
import argparse
from pathlib import Path
import subprocess
import numpy as np

# x0 y0 x1 y1 and a minimum green-channel mean for the luminous region.
WINDOWS = {
    ("signal", "bengkel"): (63, 180, 116, 219, 134),
    ("signal", "dermaga"): (70, 120, 110, 211, 133),
    ("distant", "kapal"): (32, 138, 76, 171, 151),
    ("reply", "dermaga"): (84, 140, 110, 160, 154),
}


def rising_intervals(above):
    edges = np.flatnonzero(np.diff(np.r_[False, above, False].astype("i1")))
    return [[int(start), int(end)] for start, end in edges.reshape(-1, 2)]


def evaluate(trace, threshold):
    spans = rising_intervals(np.asarray(trace) >= threshold)
    valid = (
        len(spans) == 3
        and all(abs(start - ref) <= 1 for (start, _), ref in zip(spans, (11, 28, 48)))
        and all(7 <= end - start <= 11 for start, end in spans[:2])
        and spans[2][1] - spans[2][0] >= 37
    )
    return {"lit_frames_exclusive": spans, "passes": bool(valid)}


def review(movie, t):
    checks = {}
    for state, row in zip(t.timeline, t.doc["shots"]):
        lookup = (row[4], row[0])
        if lookup not in WINDOWS:
            continue
        x, y, xx, yy, threshold = WINDOWS[lookup]
        n = state["frames"]
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-ss",
                f"{state['first'] / 24:.8f}",
                "-i",
                str(movie),
                "-an",
                "-vf",
                "scale=180:320",
                "-frames:v",
                str(n),
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        frames = np.frombuffer(raw, dtype=np.uint8).reshape(n, 320, 180, 3)
        trace = frames[:, y:yy, x:xx, 1].mean(axis=(1, 2))
        checks[state["cut"]] = {
            "action": row[4],
            "start_frame": state["first"],
            **evaluate(trace, threshold),
        }
    return checks


if __name__ == "__main__":
    from lantern import plan

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = review(
        args.movie, plan(Path(__file__).resolve().parents[1] / "assets" / "pulang.json")
    )
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(
        0 if len(result) == 4 and all(v["passes"] for v in result.values()) else 2
    )
