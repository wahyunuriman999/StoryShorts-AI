"""Run one StoryShorts project. Recompute gates from evidence, never from the last status."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import direct
import screening as ab
from direct import require
from inspect_cut import measure, probe

HERE = Path(__file__).resolve().parent
VERSION = "4.1"
STAGES = ("BRIEF", "PLAN", "PILOT", "RENDER", "QC", "REVIEW", "PANEL", "DELIVERY")
REF_BEATS = ("opening", "cause", "dialogue", "turn", "payoff")
MODES = ("silent", "audio_mono", "combined_1x")
READY = {
    "PLAN_READY",
    "PREVIEW_ONLY",
    "READY_FOR_DELIVERY",
    "PANEL_PREFERRED_SCENE",
    "PANEL_PREFERRED_FILM",
}


def key(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def save(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(
        dir=path.parent, encoding="utf8", mode="w", delete=False
    ) as f:
        f.write(text)
    os.replace(f.name, path)


def template(path, data):
    if not path.exists():
        save(path, data)
    return ab.read(path)


def note(value):
    return (
        isinstance(value, str)
        and len(" ".join(value.split())) >= 12
        and len(set(value.lower())) >= 5
        and not value.strip().lower().startswith(("todo", "placeholder", "belum diuji"))
    )


def at(value, seconds):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value < seconds


def duration(path):
    meta = probe(path)
    stream = next(
        (
            v
            for v in meta["streams"]
            if v["codec_type"] == "video"
            and not v.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    require(stream, "Media membutuhkan video")
    seconds = float(stream.get("duration") or meta["format"]["duration"])
    require(0 < seconds < float("inf"), "Durasi video tidak sah")
    return seconds


def init(a):
    root = a.project
    require(
        not root.exists() or (root.is_dir() and not any(root.iterdir())),
        "Pilih folder proyek kosong",
    )
    require(a.width is None or a.width > 0, "Gunakan lebar positif")
    require(isinstance(ab.read(a.plan), dict), "Gunakan rencana JSON")
    cfg = dict(
        version=VERSION,
        goal=a.goal,
        scope=a.scope,
        width=a.width,
        reference=None,
        previous=None,
    )
    if a.reference:
        ref = a.reference.resolve(strict=True)
        cfg["reference"] = dict(
            path=str(ref), sha256=ab.sha(ref), seconds=duration(ref)
        )
    if a.previous:
        cfg["previous"] = ab.read(a.previous)
    brief = dict(audience="", question="", cause="", payoff="", look="", sound="")
    if a.reference:
        brief["reference"] = {
            k: dict(second=None, observed="", target="") for k in REF_BEATS
        }
        brief["reference_sha256"] = cfg["reference"]["sha256"]
    if a.brief:
        supplied = ab.read(a.brief)
        require(isinstance(supplied, dict), "Brief harus berupa objek JSON")
        if a.reference:
            require(
                supplied.get("reference_sha256") == cfg["reference"]["sha256"],
                "Brief lama memakai acuan berbeda. Bedah acuan ini dahulu",
            )
        else:
            require(
                "reference" not in supplied and "reference_sha256" not in supplied,
                "Berikan acuan yang cocok untuk brief ini",
            )
        brief.update(supplied)
    root.mkdir(parents=True, exist_ok=True)
    (root / "plan.json").write_bytes(a.plan.read_bytes())
    save(root / "project.json", cfg)
    save(root / "brief.json", brief)
    save(root / "lock.json", dict(project=key(cfg)))
    (root / ".gitignore").write_text("*\n", encoding="utf8")
    print("Proyek dibuat. Periksa brief.json lalu jalankan run.")
    return 0


def brief_errors(brief, ref):
    missing = [
        k
        for k in ("audience", "question", "cause", "payoff", "look", "sound")
        if not note(brief.get(k))
    ]
    if not ref:
        require(
            "reference" not in brief and "reference_sha256" not in brief,
            "Brief menyebut acuan. Gunakan init dengan --reference",
        )
    if ref:
        require(
            brief.get("reference_sha256") == ref["sha256"], "Catatan acuan tidak cocok"
        )
        seen = set()
        for name in REF_BEATS:
            beat = brief.get("reference", {}).get(name, {})
            sec = beat.get("second")
            if not (
                at(sec, ref["seconds"])
                and note(beat.get("observed"))
                and note(beat.get("target"))
            ):
                missing.append("reference." + name)
            else:
                seen.add(sec)
        if not missing:
            require(
                len(seen) >= 3
                and brief["reference"]["opening"]["second"]
                < brief["reference"]["payoff"]["second"],
                "Tinjau beberapa momen dari awal sampai akhir",
            )
    return missing


def plan(path, cfg, out):
    """Normalize all supported time bases without inventing knowledge for missing beats."""
    p = ab.read(path)
    width = cfg["width"]
    warnings = []
    shots = []
    out.mkdir(parents=True, exist_ok=True)
    if "frames" in p and isinstance(p["frames"], list):
        import lantern

        t = lantern.plan(path)
        engine = "lantern"
        fps = t.fps
        width = width or 1080
        require(width in (360, 540, 720, 1080), "Pilih lebar 360, 540, 720 atau 1080")
        cues = t.cues
        continuity = t.timeline
        for q in t.timeline:
            shots.append(
                dict(id=q["cut"], start=q["first"], stop=q["first"] + q["frames"])
            )
    elif (
        "facts" in p
        or "rig" in p
        or (
            p.get("shots")
            and isinstance(p["shots"][0], dict)
            and "stop" in p["shots"][0]
        )
    ):
        import cutroom

        engine = "bakery" if "rig" in p else "clips"
        _, continuity = cutroom.validate(p, engine == "bakery")
        cutroom.brief(p, out)
        fps = p["fps"]
        width = width or p.get("size", [1080])[0]
        require(
            type(width) is int and 180 <= width <= 2160 and width % 18 == 0,
            "Lebar 9:16 harus kelipatan 18 dari 180 sampai 2160",
        )
        cues = p["cues"]
        shots = [{k: s[k] for k in ("id", "start", "stop")} for s in p["shots"]]
    else:
        t = direct.validate(p)
        engine = "studio" if "studio" in p else "assemble"
        if engine == "studio":
            import studio

            save(out / "next-episode.json", studio.memory(t, cfg["previous"]))
            studio.motion(t)
        direct.save(t, out)
        continuity = t.states
        fps = t.fps
        warnings = t.warnings
        width = width or p["size"][0]
        require(width == p["size"][0], "Ubah size di plan.json untuk panggung ini")
        cues = [c for c in t.cues if c["kind"] in direct.SPEECH]
        for s in p["shots"]:
            start = t.offsets[s["id"]]
            shots.append(dict(id=s["id"], start=start, stop=start + s["frames"]))
    require(
        not cfg["previous"] or engine == "studio", "Memori episode hanya untuk studio"
    )
    size = p["size"] if engine in ("studio", "assemble") else [width, width * 16 // 9]
    save(out / "continuity.json", continuity)
    record = dict(
        engine=engine,
        fps=fps,
        size=size,
        shots=shots,
        frames=shots[-1]["stop"],
        seconds=shots[-1]["stop"] / fps,
        voices=[c["id"] for c in cues],
        warnings=warnings,
    )
    save(out / "schedule.json", record)
    return record


def pilot_check(folder, schedule, pilot_file):
    ids = [x["id"] for x in schedule["shots"]]
    if pilot_file:
        f = pilot_file.resolve(strict=True)
        trial = dict(path=str(f), sha256=ab.sha(f), seconds=duration(f))
        save(folder / "trial.json", trial)
    if not (folder / "trial.json").exists():
        return None, ["Jalankan run dengan --pilot cuplikan.mp4 untuk shot tersulit"]
    trial = ab.read(folder / "trial.json")
    src = Path(trial["path"])
    require(
        ab.sha(src) == trial["sha256"],
        "Cuplikan uji berubah. Pasang lagi dengan --pilot",
    )
    sheet = folder / ("pilot-" + trial["sha256"][:16] + ".json")
    binding = key([folder.name, trial["sha256"]])
    p = template(
        sheet,
        dict(
            sha256=trial["sha256"],
            binding=binding,
            shot="",
            take_a="",
            take_b="",
            chosen="",
            second=None,
            observation="",
            verdict="pending",
        ),
    )
    require(
        p["sha256"] == trial["sha256"] and p.get("binding") == binding,
        "Periksa ulang cuplikan dan versi rencana yang benar",
    )
    failed = sheet.with_suffix(".failed.json")
    if p["verdict"] == "fail" and not failed.exists():
        save(failed, p)
    if failed.exists():
        p = ab.read(failed)
        return False, [
            "Revisi shot " + str(p.get("shot")) + " dan pasang cuplikan baru",
            str(p.get("observation", "")),
        ]
    good = (
        p["verdict"] == "pass"
        and p["shot"] in ids
        and p["chosen"] in ("A", "B")
        and at(p["second"], duration(src))
        and all(note(p[k]) for k in ("take_a", "take_b", "observation"))
        and p["take_a"].strip().casefold() != p["take_b"].strip().casefold()
    )
    if not good:
        return None, [
            f"Lengkapi {sheet.name} dari cuplikan yang ditonton. Pilih ID shot di schedule.json"
        ]
    return key(p), []


def render_command(a, folder, sch, cfg, plan_path, dest):
    engine = sch["engine"]
    delivery = cfg["goal"] == "delivery"
    require(not (delivery and a.model), "Model demo hanya untuk preview")
    script = "cutroom" if engine in ("bakery", "clips") else engine
    cmd = [
        sys.executable,
        str(HERE / (script + ".py")),
        str(plan_path),
        "--out",
        str(dest),
    ]
    if engine == "assemble":
        require(
            a.clips and not a.model and not a.takes,
            "Berikan --clips folder_media yang memiliki video/ dan audio/",
        )
        cmd[-1] = str(dest / "film.mp4")
        return cmd + ["--media", str(a.clips), "--burn"]
    if engine == "clips":
        require(a.clips, "Tambahkan --clips folder_klip")
        cmd += ["--clips", str(a.clips)]
    else:
        require(not a.clips, "Mesin ini membuat gambar sendiri")
    if engine in ("clips", "bakery"):
        cmd += ["--backend", engine]
        if delivery:
            cmd += ["--recorded"]
    if engine in ("clips", "bakery", "lantern"):
        cmd += ["--width", str(sch["size"][0])]
    if engine == "studio" and cfg["previous"]:
        save(folder / "previous.json", cfg["previous"])
        cmd += ["--previous", str(folder / "previous.json")]
    if a.takes:
        cmd += ["--takes", str(a.takes)]
    if a.model:
        cmd += ["--model", str(a.model)]
    if not a.model:
        missing = [
            name + ".wav"
            for name in sch["voices"]
            if not a.takes or not (a.takes / (name + ".wav")).is_file()
        ]
        require(not missing, "Lengkapi rekaman --takes " + ", ".join(missing))
    return cmd


def detect_source(path, requested, p):
    """Check matching render metadata. A missing sidecar cannot establish provenance."""
    digest = ab.sha(path)
    demo = requested == "prototype"
    if path.name == "film.mp4":
        job = path.with_name("job.json")
        if job.is_file():
            meta = ab.read(job)
            require(meta.get("plan") == p, "Rencana render berbeda dari plan.json")
            demo |= bool(meta.get("prototype")) or meta.get("step", 1) > 1
        story = path.with_name("story.json")
        if story.is_file():
            require(ab.read(story) == p, "Rencana episode berbeda dari plan.json")
        speech = path.with_name("speech.json")
        if speech.is_file():
            demo |= any(x.get("source") == "piper" for x in ab.read(speech).values())
        qc = path.with_name("qc.json")
        if qc.is_file():
            demo |= ab.read(qc).get("step", 1) > 1
    report = path.with_name("report.json")
    if report.is_file():
        meta = ab.read(report)
        if path.name == "film.mp4" and meta.get("sha256"):
            require(meta["sha256"] == digest, "Laporan render kedaluwarsa")
        if meta.get("sha256") == digest and meta.get("label") == "PROTOTYPE":
            demo = True
    return dict(
        path=str(path), sha256=digest, source="prototype" if demo else "production"
    )


def get_candidate(a, folder, sch, cfg, plan_path):
    state = folder / "candidate.json"
    if a.render:
        dest = Path(tempfile.mkdtemp(prefix="render-", dir=folder))
        cmd = render_command(a, folder, sch, cfg, plan_path, dest)
        path = dest / "film.mp4"
        result = subprocess.run(cmd)
        require(
            result.returncode in (0, 2) and path.is_file(),
            "Render gagal. Periksa log, perbaiki aset dan jalankan --render lagi",
        )
        source = "prototype" if cfg["goal"] == "preview" else "production"
    elif a.candidate:
        path = a.candidate.resolve(strict=True)
        source = a.source
    elif state.exists():
        old = ab.read(state)
        path = Path(old["path"])
        require(
            ab.sha(path) == old["sha256"],
            "Video berubah. Daftarkan ulang --candidate dan --source",
        )
        source = old["source"]
    else:
        return None
    require(path.suffix.lower() == ".mp4", "Gunakan MP4")
    item = detect_source(path, source, ab.read(plan_path))
    sticky = a.project / ("prototype-" + item["sha256"] + ".json")
    if item["source"] == "prototype":
        save(sticky, dict(prototype=True))
    if sticky.exists():
        item["source"] = "prototype"
    save(state, item)
    return item


def quality(path, sch, goal, item, ref):
    report = measure(
        path, dict(size=sch["size"], fps=sch["fps"], shots=[dict(frames=sch["frames"])])
    )
    report.update(sha256=item["sha256"], source=item["source"])
    issues = list(report["review"])
    if goal == "delivery" and item["source"] != "production":
        issues.append(
            "Suara atau gambar sementara. Ganti take dan ekspor versi produksi"
        )
    if ref and goal == "delivery":
        if not ab.comparable_duration(report["seconds_video"], ref["seconds"]):
            issues.append("Durasi di luar batas 10 persen dari acuan")
        if item["sha256"] == ref["sha256"]:
            issues.append("Acuan dan hasil identik")
    report["blockers"] = issues
    return report


def review_media(path, folder):
    """Produce small screening copies only. Keep original for full-speed A/V review."""
    outputs = {
        "silent.mp4": [
            "-map",
            "0:V:0",
            "-an",
            "-vf",
            "scale=360:-2:flags=lanczos",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "veryfast",
        ],
        "audio_mono.wav": [
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            "24000",
            "-c:a",
            "pcm_s16le",
        ],
    }
    manifest = folder / "screening-copies.json"
    known = ab.read(manifest) if manifest.exists() else {}
    ids = {}
    for name, args in outputs.items():
        dest = folder / name
        if not dest.is_file() or ab.sha(dest) != known.get(name):
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                draft = Path(tmp) / name
                subprocess.run(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-xerror",
                        "-i",
                        str(path),
                        *args,
                        str(draft),
                    ],
                    check=True,
                )
                os.replace(draft, dest)
        ids[name] = ab.sha(dest)
    save(manifest, ids)
    return ids


def sheet_for(item, sch):
    return dict(
        sha256=item["sha256"],
        reviewer="",
        rights=dict(verdict="pending", basis=""),
        playback={mode: dict(second=None, observation="") for mode in MODES},
        axes={
            axis: dict(verdict="pending", second=None, observation="", criterion=label)
            for axis, label in ab.AXES.items()
        },
        warnings={w: "" for w in sch["warnings"]},
    )


def check_review(sheet, item, sch, seconds):
    require(sheet["sha256"] == item["sha256"], "Tinjauan milik video lain")
    missing = []
    failed = []
    if not isinstance(sheet["reviewer"], str) or len(sheet["reviewer"].strip()) < 2:
        missing.append("reviewer")
    rights = sheet["rights"]
    if rights["verdict"] == "fail":
        failed.append("Perbaiki izin atau ganti aset yang bermasalah")
    elif rights["verdict"] != "pass" or not note(rights["basis"]):
        missing.append("rights")
    seen = set()
    for group, keys in (("playback", MODES), ("axes", ab.AXES)):
        for name in keys:
            row = sheet[group].get(name, {})
            observation = row.get("observation", "")
            signature = (
                " ".join(observation.lower().split())
                if isinstance(observation, str)
                else ""
            )
            sec = row.get("second")
            if group == "axes" and row.get("verdict") == "fail":
                shot = next(
                    (
                        s["id"]
                        for s in sch["shots"]
                        if at(sec, seconds)
                        and s["start"] <= sec * sch["fps"] < s["stop"]
                    ),
                    "?",
                )
                failed.append(
                    f"{name} · {shot} · {sec} s · {observation} · {ab.REPAIR[name]}"
                )
            elif not (
                note(observation)
                and signature not in seen
                and at(sec, seconds)
                and (group == "playback" or row.get("verdict") == "pass")
            ):
                missing.append(group + "." + name)
            seen.add(signature)
    for w in sch["warnings"]:
        if not note(sheet["warnings"].get(w)):
            missing.append("warnings." + w)
    return failed, missing


def panel(folder, ref, item, sch, scope):
    src = Path(ref["path"])
    film = Path(item["path"])
    out = folder / "panel"
    if not (out / "pair.json").exists():
        tmp = Path(tempfile.mkdtemp(dir=folder))
        info = ab.prepare(src, film, tmp, 3, scope, False)
        save(folder / "panel-lock.json", dict(pair=key(info)))
        tmp.rename(out)
    info = ab.read(out / "pair.json")
    require(
        key(info) == ab.read(folder / "panel-lock.json")["pair"]
        and info["scope"] == scope
        and info["candidate"]["sha256"] == item["sha256"]
        and info["reference"]["sha256"] == ref["sha256"]
        and len(info["tickets"]) == 3,
        "Pasangan panel berubah. Gunakan folder proyek baru",
    )
    box = out / "ballots"
    box.mkdir(exist_ok=True)
    votes = [ab.read(f) for f in sorted(box.glob("*.json"))]
    # screening.interpret uses 30 fps. Convert only the lookup boundaries.
    cuts = [
        dict(
            id=s["id"],
            start=s["start"] * 30 / sch["fps"],
            stop=s["stop"] * 30 / sch["fps"],
        )
        for s in sch["shots"]
    ]
    result = ab.interpret(info, votes, cuts)
    archive = folder / "accepted-ballots.json"
    old = ab.read(archive) if archive.exists() else {}
    submitted = {v["ticket"]: key(v) for v in votes}
    require(
        old.items() <= submitted.items(),
        "Jawaban penonton terdahulu hilang atau berubah. Pulihkan dokumen asli",
    )
    save(archive, submitted)
    save(out / "decision.json", result)
    return result


class Run:
    def __init__(self, root):
        self.root = root.resolve()
        self.data = dict(
            version=VERSION,
            passed=[],
            stage="BRIEF",
            status="RUNNING",
            project=str(self.root),
            actions=[],
        )
        self.file = self.root / "status.json"

    def mark(self, stage):
        self.data.update(
            stage=stage,
            passed=[
                s
                for s in STAGES[: STAGES.index(stage)]
                if s not in self.data.get("skipped", [])
            ],
        )
        save(self.file, self.data)

    def finish(self, status, *actions):
        if status in READY:
            self.data["passed"].append(self.data["stage"])
        self.data.update(
            status=status,
            actions=list(actions),
            updated=datetime.now(UTC).isoformat(),
        )
        save(self.file, self.data)
        with (self.root / "history.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps(self.data, ensure_ascii=False, allow_nan=False) + "\n")
        print(json.dumps(self.data, indent=2, ensure_ascii=False))
        return 0 if status in READY else (1 if status == "ERROR" else 2)

    def execute(self, a):
        root = self.root
        cfg = ab.read(root / "project.json")
        require(
            cfg["version"] == VERSION
            and ab.read(root / "lock.json")["project"] == key(cfg),
            "Sasaran, acuan atau versi berubah. Buat proyek baru",
        )
        self.data.update(goal=cfg["goal"], scope=cfg["scope"])
        self.mark("BRIEF")
        ref = cfg["reference"]
        if ref:
            require(
                ab.sha(Path(ref["path"])) == ref["sha256"],
                "Video acuan berubah. Buat proyek baru dan bedah ulang",
            )
        brief = ab.read(root / "brief.json")
        missing = brief_errors(brief, ref)
        if missing:
            return self.finish("WAITING", "Lengkapi brief.json", *missing)
        self.mark("PLAN")
        path = root / "plan.json"
        version = key([cfg, brief, ab.read(path)])
        folder = root / "versions" / version[:20]
        self.data.update(folder=str(folder), revision=version)
        if not folder.exists():
            folder.mkdir(parents=True)
        save(folder / "inputs.json", dict(plan=ab.read(path), brief=brief))
        sch = plan(path, cfg, folder)
        self.data.update(
            engine=sch["engine"],
            seconds=sch["seconds"],
            shots=len(sch["shots"]),
            warnings=sch["warnings"],
        )
        if ref and not ab.comparable_duration(sch["seconds"], ref["seconds"]):
            if cfg["goal"] != "preview":
                return self.finish(
                    "REWORK",
                    f"Durasi rencana {sch['seconds']:.2f} s dan acuan {ref['seconds']:.2f} s. Samakan cakupan dalam 10 persen atau gunakan preview untuk eksperimen",
                )
            self.data["warnings"] = [
                *sch["warnings"],
                "Durasi pratinjau tidak sebanding dengan acuan",
            ]
        if cfg["goal"] == "plan" and sch["warnings"]:
            notes = template(folder / "warnings.json", {w: "" for w in sch["warnings"]})
            missing = [w for w in sch["warnings"] if not note(notes.get(w))]
            if missing:
                return self.finish(
                    "WAITING",
                    "Perbaiki rencana atau tanggapi tiap peringatan di warnings.json",
                    *missing,
                )
        if cfg["goal"] == "plan":
            require(
                not (a.render or a.candidate or a.pilot), "Proyek ini khusus rencana"
            )
            return self.finish(
                "PLAN_READY", "Rencana terstruktur. Video dan akting belum dinilai"
            )
        self.mark("PILOT")
        pilot, needs = pilot_check(folder, sch, a.pilot)
        if needs:
            return self.finish("REWORK" if pilot is False else "WAITING", *needs)
        self.mark("RENDER")
        work = folder / pilot[:20]
        work.mkdir(exist_ok=True)
        self.data.update(production=str(work))
        item = get_candidate(a, work, sch, cfg, path)
        if not item:
            return self.finish(
                "WAITING",
                "Jalankan run --render dengan aset yang diperlukan atau --candidate film.mp4 --source prototype|production",
            )
        media = Path(item["path"])
        self.data["candidate"] = item
        prior = root / ("rejected-" + item["sha256"] + ".json")
        if prior.exists():
            self.data["evidence"] = ab.read(prior)["evidence"]
            return self.finish(
                "REWORK",
                "Ekspor revisi baru untuk video yang telah gagal",
                *ab.read(prior)["issues"],
            )
        self.mark("QC")
        folder = work / item["sha256"]
        folder.mkdir(exist_ok=True)
        self.data.update(evidence=str(folder))
        report = quality(media, sch, cfg["goal"], item, ref)
        save(folder / "qc.json", report)
        if report["blockers"]:
            return self.finish("REWORK", *report["blockers"])
        self.mark("REVIEW")
        copies = review_media(media, folder)
        binding = key([version, pilot, item["sha256"], copies])
        sheet = template(
            folder / "review.json", dict(**sheet_for(item, sch), binding=binding)
        )
        require(
            sheet.get("binding") == binding,
            "Lembar tinjauan tidak cocok dengan versi rencana, pilot dan salinan tinjauan",
        )
        failed, missing = check_review(sheet, item, sch, report["seconds_video"])
        if failed:
            save(folder / "retakes.json", dict(sha256=item["sha256"], issues=failed))
            save(prior, dict(evidence=str(folder), issues=failed))
        if (folder / "retakes.json").exists():
            return self.finish(
                "REWORK",
                "Perbaiki lalu ekspor versi baru",
                *ab.read(folder / "retakes.json")["issues"],
            )
        if missing:
            return self.finish(
                "WAITING", "Tinjau MP4 dan lengkapi review.json", *missing
            )
        require(
            ab.sha(media) == item["sha256"]
            and key(ab.read(folder / "review.json")) == key(sheet),
            "Video atau tinjauan berubah. Jalankan ulang",
        )
        if cfg["goal"] == "preview":
            return self.finish(
                "PREVIEW_ONLY",
                "Pratinjau saja. Jangan menyebutnya hasil akhir atau pemenang panel",
            )
        verdict = "READY_FOR_DELIVERY"
        if ref:
            self.mark("PANEL")
            decision = panel(folder, ref, item, sch, cfg["scope"])
            verdict = decision["status"]
            self.data["reviewers"] = decision["reviewers"]
            if verdict == "REWORK":
                save(folder / "panel-retakes.json", decision)
                save(
                    prior,
                    dict(
                        evidence=str(folder),
                        issues=[
                            "Periksa panel-retakes.json",
                            *decision["blockers"],
                            *decision["unresolved"],
                        ],
                    ),
                )
            if (folder / "panel-retakes.json").exists():
                return self.finish(
                    "REWORK",
                    "Baca panel-retakes.json dan revisi film",
                    *decision["blockers"],
                    *decision["unresolved"],
                )
            if verdict == "UNVERIFIED":
                return self.finish(
                    verdict,
                    f"Sisa {decision['pending']} penonton independen. Simpan formulir asli di panel/ballots",
                )
            require(
                verdict == "PANEL_PREFERRED_" + cfg["scope"].upper(),
                "Putusan tidak valid",
            )
        else:
            self.data["skipped"] = ["PANEL"]
        self.mark("DELIVERY")
        require(
            ab.sha(media) == item["sha256"]
            and (not ref or ab.sha(Path(ref["path"])) == ref["sha256"])
            and key(
                [
                    ab.read(root / "project.json"),
                    ab.read(root / "brief.json"),
                    ab.read(path),
                ]
            )
            == version,
            "Masukan berubah saat diproses. Jalankan run ulang",
        )
        require(
            key(ab.read(folder / "review.json")) == key(sheet)
            and pilot_check(Path(self.data["folder"]), sch, None)[0] == pilot,
            "Tinjauan berubah saat diproses",
        )
        self.data["review_sha256"] = key(sheet)
        return self.finish(
            verdict, "Serahkan versi yang hash-nya cocok. Tidak ada publikasi otomatis"
        )


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    start = sub.add_parser(
        "init", help="Make a separate project. The original plan is left untouched."
    )
    start.add_argument("project", type=Path)
    start.add_argument("--plan", type=Path, required=True)
    start.add_argument(
        "--brief",
        type=Path,
        help="Optional prepared brief, bound to the same reference if any",
    )
    start.add_argument(
        "--goal", choices=("plan", "preview", "delivery"), default="delivery"
    )
    start.add_argument("--scope", choices=("scene", "film"), default="film")
    start.add_argument("--width", type=int)
    start.add_argument("--reference", type=Path)
    start.add_argument("--previous", type=Path)
    run = sub.add_parser(
        "run",
        help="Check every dependency again. Continue to the first unresolved gate.",
    )
    run.add_argument("project", type=Path)
    run.add_argument("--pilot", type=Path)
    group = run.add_mutually_exclusive_group()
    group.add_argument("--render", action="store_true")
    group.add_argument("--candidate", type=Path)
    run.add_argument("--source", choices=("prototype", "production"))
    for name in ("takes", "clips", "model"):
        run.add_argument("--" + name, type=Path)
    a = cli.parse_args(argv)
    tracker = None
    try:
        if a.action == "init":
            return init(a)
        require(
            (a.project / "lock.json").is_file()
            or (a.project / "project.json").is_file(),
            "Gunakan init dahulu",
        )
        tracker = Run(a.project)
        require(
            bool(a.candidate) == bool(a.source), "Pasangkan --candidate dengan --source"
        )
        require(
            a.render or not (a.model or a.clips or a.takes),
            "Berikan --render untuk merakit aset",
        )
        return tracker.execute(a)
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        ImportError,
        RuntimeError,
        ArithmeticError,
        OSError,
        subprocess.SubprocessError,
    ) as e:
        if tracker:
            return tracker.finish("ERROR", str(e))
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
