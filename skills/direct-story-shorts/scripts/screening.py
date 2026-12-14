"""Measure two local files, prepare balanced screenings and turn ballots into a retake list."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import secrets
import subprocess
import sys

from direct import require
from inspect_cut import measure

HERE = Path(__file__).resolve().parent
AXES = {
    "visual": "Komposisi, cahaya dan ruang yang terasa utuh",
    "performance": "Arah mata, tangan dan perubahan ekspresi",
    "story": "Tujuan, alasan tindakan dan bukti di layar",
    "timing": "Irama, jeda dan kapan penonton memahami maksudnya",
    "voices": "Ciri suara, pengucapan dan intonasi tiap peran",
    "sound": "Kejelasan dialog, ruang, efek dan sinkronisasi",
    "reading": "Keterbacaan benda, angka dan takarir di ponsel",
    "payoff": "Kekuatan akibat atau lelucon terakhir",
}
REPAIR = {
    "visual": "Uji tata cahaya dan posisi kamera dengan pemeran di latar depan. Bandingkan siluet pada 360 px.",
    "performance": "Ambil ulang arah tatapan, tumpuan tubuh dan sentuhan. Bandingkan tiga frame di sekitar kontak.",
    "story": "Periksa siapa menyaksikan petunjuk dan kapan. Sisipkan bukti sebelum reaksi dan hilangkan penjelasan ganda.",
    "timing": "Bandingkan dua edit di sekitar keputusan. Ubah masuknya reaksi tanpa memotong napas.",
    "voices": "Rekam ulang kalimat bersama lawan main. Uji tanpa gambar dan tanpa efek.",
    "sound": "Solo dialog lalu bangun lagi room tone, Foley saat sentuhan dan musik. Periksa mono.",
    "reading": "Pisahkan nama dari dialog, tunda bocoran, pindahkan takarir dari bukti dan uji pada 360 px.",
    "payoff": "Tunjukkan konsekuensi yang kembali ke petunjuk pembuka. Uji tanpa kalimat penjelas terakhir.",
}


def dump(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
    )


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sample_motion(path):
    """A proxy for large luma changes. Omit common subtitle and logo bands."""
    import numpy as np

    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-threads",
        "2",
        "-i",
        str(path.resolve()),
        "-an",
        "-vf",
        "fps=6,scale=54:96:flags=area,crop=54:54:0:10,format=gray",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    data = subprocess.run(cmd, capture_output=True, check=True).stdout
    frames = np.frombuffer(data, dtype="uint8").reshape(-1, 54, 54)
    require(len(frames) > 1, "Clip too short")
    delta = np.abs(np.diff(frames.astype(np.int16), axis=0)).mean(axis=(1, 2))
    # A dissolve, flash, fast pan or crossing can look like a cut here.
    events = []
    for i, d in enumerate(delta):
        if (
            d >= 22
            and d > 2.35 * np.median(delta[max(0, i - 4) : i + 5])
            and (not events or (i + 1) / 6 - events[-1] > 0.32)
        ):
            events.append(round((i + 1) / 6, 3))
    return dict(
        sample_fps=6,
        central_luma_change_median=round(float(np.median(delta)), 3),
        near_still_fraction=round(float(np.mean(delta < 1.15)), 3),
        large_changes_s=events,
    )


def profile(src):
    report = measure(src)
    report.pop("file", None)
    report.pop("human_review_required", None)
    report["sha256"] = sha(src)
    report["motion"] = sample_motion(src)
    return report


def ticket(info, seq, reverse):
    order = ["reference", "candidate"]
    if reverse:
        order.reverse()
    pair = [info[k] for k in order]
    floor = min(-16, *[p["audio"]["integrated_lufs"] for p in pair])
    return dict(
        id=secrets.token_hex(12),
        screen=seq,
        scope=info["scope"],
        axes=AXES,
        files=[
            dict(
                sha256=p["sha256"],
                seconds=p["seconds_video"],
                gain=10 ** ((floor - p["audio"]["integrated_lufs"]) / 20),
            )
            for p in pair
        ],
    )


def comparable_duration(candidate, reference):
    """Include the exact 90% and 110% boundaries despite floating point rounding."""
    return (
        math.isfinite(candidate)
        and math.isfinite(reference)
        and reference > 0
        and (abs(candidate - reference) <= 0.1 * reference + 1e-9)
    )


def prepare(ref, candidate, out, count, scope, prototype):
    require(3 <= count <= 31 and count % 2 == 1, "Use 3 to 31 voters, odd count")
    require(
        not out.exists() or not list(out.iterdir()), "Use a fresh folder per screening"
    )
    require(sha(ref) != sha(candidate), "Same file on both sides")
    info = dict(
        reference=profile(ref),
        candidate=profile(candidate),
        scope=scope,
        prototype=prototype,
    )
    a, b = info["reference"], info["candidate"]
    require(
        all(x["audio"] and x["audio"]["integrated_lufs"] is not None for x in (a, b)),
        "Both files need audible sound",
    )
    issues = list(b["review"])
    if prototype:
        issues.append("Declared prototype or synthetic stand-in")
    if not comparable_duration(b["seconds_video"], a["seconds_video"]):
        issues.append("Running times differ by over 10%. Compare equivalent edits")
    if abs(b["width"] / b["height"] - a["width"] / a["height"]) > 0.025:
        issues.append("Aspect ratios differ")
    info["blockers"] = issues
    info["status"] = "REWORK" if issues else "UNVERIFIED"
    info["tickets"] = []
    out.mkdir(parents=True, exist_ok=True)
    template = (HERE.parent / "assets" / "screen.html").read_text(encoding="utf8")
    first = secrets.randbelow(2)
    for n in range(count):
        t = ticket(info, n + 1, (first + n) % 2)
        info["tickets"].append(t)
        (out / f"screen-{n + 1}.html").write_text(
            template.replace("__TICKET__", json.dumps(t, ensure_ascii=False)),
            encoding="utf8",
        )
    dump(out / "pair.json", info)
    return info


def interpret(info, ballots, shots=()):
    r, c = info["reference"], info["candidate"]
    targets = {t["id"]: t for t in info["tickets"]}
    identities = set()
    results = {k: dict(better=0, equal=0, worse=0) for k in AXES}
    retakes = []
    blockers = info["blockers"].copy()
    for v in ballots:
        require(v["ticket"] in targets, "Stale, duplicate or unknown ticket")
        t = targets.pop(v["ticket"])
        require(isinstance(v["reviewer"], str), "Missing reviewer")
        person = " ".join(v["reviewer"].casefold().split())
        require(
            len(person) >= 2 and person not in identities,
            "Missing or duplicate reviewer",
        )
        identities.add(person)
        require(
            v.get("watched") is True and type(v["critical"]) is bool,
            "Incomplete viewing",
        )
        require(
            v["order"] == [item["sha256"] for item in t["files"]]
            and set(v["order"]) == {r["sha256"], c["sha256"]},
            "Wrong screening files",
        )
        require(set(v["votes"]) == set(AXES), "Incomplete ballot")
        k = v["order"].index(c["sha256"])
        if v["critical"]:
            require(
                isinstance(v.get("reason"), str) and len(v["reason"].strip()) >= 10,
                "Explain critical issue",
            )
            blockers.append("Review critical issue · " + v["reason"])
        for axis, item in v["votes"].items():
            win = item["winner"]
            require(
                win in ("A", "B", "=")
                and isinstance(item["why"], str)
                and len(item["why"].strip()) >= 12,
                "Missing evidence " + axis,
            )
            for j, label in enumerate("AB"):
                value = item[label]
                require(
                    type(value) in (int, float)
                    and math.isfinite(value)
                    and 0 <= value < t["files"][j]["seconds"],
                    "Bad timestamp " + axis,
                )
            result = (
                "equal" if win == "=" else ("better" if win == "AB"[k] else "worse")
            )
            results[axis][result] += 1
            if result != "better":
                sec = item["AB"[k]]
                shot = next(
                    (s["id"] for s in shots if s["start"] <= sec * 30 < s["stop"]), None
                )
                retakes.append(
                    dict(
                        axis=axis,
                        candidate_s=sec,
                        reference_s=item["AB"[1 - k]],
                        shot=shot,
                        why=item["why"],
                        try_next=REPAIR[axis],
                    )
                )
    unresolved = [
        axis
        for axis, x in results.items()
        if x["better"] <= len(ballots) / 2 or x["worse"]
    ]
    status = (
        "REWORK"
        if blockers
        else "UNVERIFIED"
        if targets
        else "REWORK"
        if unresolved
        else "PANEL_PREFERRED_" + info["scope"].upper()
    )
    return dict(
        status=status,
        scope=info["scope"],
        candidate_sha256=c["sha256"],
        reference_sha256=r["sha256"],
        reviewers=len(identities),
        pending=len(targets),
        blockers=blockers,
        results=results,
        unresolved=unresolved,
        retakes=retakes,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    a = commands.add_parser("prepare")
    b = commands.add_parser("judge")
    for sub in (a, b):
        sub.add_argument("reference", type=Path)
        sub.add_argument("candidate", type=Path)
        sub.add_argument("--out", type=Path, required=True)
    a.add_argument("--count", type=int, default=3)
    a.add_argument("--scope", choices=["film", "scene"], default="film")
    a.add_argument("--prototype", action="store_true")
    b.add_argument("--ballots", nargs="*", type=Path, default=[])
    b.add_argument("--plan", type=Path)
    args = cli.parse_args()
    if args.command == "prepare":
        sidecar = args.candidate.parent / "report.json"
        demo = args.prototype
        if sidecar.is_file():
            meta = read(sidecar)
            demo |= meta.get("label") == "PROTOTYPE" and meta.get("sha256") == sha(
                args.candidate
            )
        report = prepare(
            args.reference, args.candidate, args.out, args.count, args.scope, demo
        )
    else:
        info = read(args.out / "pair.json")
        require(
            sha(args.reference) == info["reference"]["sha256"]
            and sha(args.candidate) == info["candidate"]["sha256"],
            "Media changed. Prepare new screening",
        )
        shots = []
        if args.plan:
            p = read(args.plan)
            require(
                p["fps"] == 30
                and abs(
                    p["shots"][-1]["stop"] / 30 - info["candidate"]["seconds_video"]
                )
                < 0.05,
                "Use matching 30 fps plan",
            )
            shots = p["shots"]
        report = interpret(info, [read(x) for x in args.ballots], shots)
        dump(args.out / "decision.json", report)
    print(report["status"], *report["blockers"], sep="\n")
    return 0 if report["status"].startswith("PANEL_PREFERRED") else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (
        ValueError,
        TypeError,
        OSError,
        KeyError,
        IndexError,
        subprocess.CalledProcessError,
    ) as e:
        sys.exit("Cannot screen: " + str(e))
