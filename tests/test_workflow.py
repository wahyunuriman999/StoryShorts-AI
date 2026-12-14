"""End-to-end gate regressions. Ballots here are isolated test data, never audience reviews."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "direct-story-shorts"
sys.path.insert(0, str(SKILL / "scripts"))
import workflow as w

ASSETS = SKILL / "assets"
read = w.ab.read


class Standard(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.home = Path(space.name)
        self.root = self.home / "project"
        self.planfile = ASSETS / "foto.json"

    def call(self, *argv):
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            code = w.main([argv[0], str(self.root), *map(str, argv[1:])])
        state = self.root / "status.json"
        self.state = read(state) if state.exists() else {}
        return code

    def begin(self, *argv):
        self.assertEqual(self.call("init", "--plan", self.planfile, *argv), 0)
        brief = read(self.root / "brief.json")
        for k in ["audience", "question", "cause", "payoff", "look", "sound"]:
            brief[k] = "Unique description for field " + k
        if "reference" in brief:
            for i, (k, beat) in enumerate(brief["reference"].items()):
                beat.update(
                    second=i * 0.30,
                    observed="Observed action in " + k,
                    target="New requirement for " + k,
                )
        w.save(self.root / "brief.json", brief)

    def test_brief_is_required_and_existing_project_preserved(self):
        self.assertEqual(self.call("init", "--plan", self.planfile), 0)
        self.assertEqual(self.call("run", "--render"), 2)
        self.assertEqual(self.state["stage"], "BRIEF")
        self.assertEqual(self.call("init", "--plan", self.planfile), 1)
        self.assertFalse((self.root / "versions").exists())

    def test_plan_only_and_plan_mutation(self):
        self.begin("--goal", "plan")
        self.assertEqual(self.call("run"), 0)
        self.assertEqual(self.state["status"], "PLAN_READY")
        self.assertEqual(self.state["passed"], ["BRIEF", "PLAN"])
        where = Path(self.state["folder"])
        self.assertTrue((where / "shots.md").exists())
        plan = read(self.root / "plan.json")
        plan["shots"][0]["need"] = {"unknown": True}
        w.save(self.root / "plan.json", plan)
        self.assertEqual(self.call("run"), 1)
        self.assertEqual(self.state["stage"], "PLAN")
        self.assertNotEqual(Path(self.state["folder"]), where)
        self.assertTrue((where / "schedule.json").is_file())

    def test_locked_goal_cannot_be_switched(self):
        self.begin()
        dst = self.root / "project.json"
        w.save(dst, dict(read(dst), goal="preview"))
        self.assertEqual(self.call("run"), 1)
        self.assertEqual(self.state["passed"], [])

    def test_ref_must_have_real_timestamps_and_matching_hash(self):
        ref = self.home / "reference.mp4"
        ref.write_bytes(b"mock")
        with patch.object(w, "duration", return_value=22):
            self.begin("--reference", ref)
        brief = read(self.root / "brief.json")
        for value in [-1, 22, "3", True, None]:
            brief["reference"]["cause"]["second"] = value
            w.save(self.root / "brief.json", brief)
            self.assertEqual(self.call("run"), 2)
            self.assertIn("reference.cause", self.state["actions"])
        ref.write_bytes(b"changed")
        self.assertEqual(self.call("run"), 1)
        self.assertIn("acuan berubah", self.state["actions"][0])

    def test_duration_mismatch_prevents_expensive_render(self):
        ref = self.home / "ref.mp4"
        ref.write_bytes(b"fake")
        with patch.object(w, "duration", return_value=248.63):
            self.begin("--reference", ref)
        with patch.object(w.subprocess, "run") as runner:
            self.assertEqual(self.call("run", "--render"), 2)
            runner.assert_not_called()
        self.assertEqual(self.state["status"], "REWORK")
        self.assertEqual(self.state["stage"], "PLAN")

    def test_invalid_pilot_or_failed_cut_never_advance(self):
        self.begin()
        example = self.home / "trial.mp4"
        example.write_bytes(b"trial")
        with patch.object(w, "duration", return_value=2):
            self.assertEqual(self.call("run", "--pilot", example), 2)
            f = next(Path(self.state["folder"]).glob("pilot-*.json"))
            row = dict(
                read(f),
                shot="S01",
                take_a="Keep the prop near the lens",
                take_b="Cut to the reaction immediately",
                second=2,
                chosen="B",
                observation="A finger covers the price tag",
                verdict="pass",
            )
            w.save(f, row)
            self.assertEqual(self.call("run"), 2)
            self.assertEqual(self.state["stage"], "PILOT")
            w.save(f, dict(row, second=1, verdict="fail"))
            self.assertEqual(self.call("run"), 2)
            self.assertEqual(self.state["status"], "REWORK")
            w.save(f, dict(row, second=1))
            self.assertEqual(self.call("run"), 2)
            self.assertEqual(self.state["stage"], "PILOT")
            self.assertEqual(self.state["status"], "REWORK")

    def test_registered_pilot_and_plan_expire(self):
        self.begin()
        trial = self.home / "test.mp4"
        trial.write_bytes(b"test")
        with patch.object(w, "duration", return_value=1):
            self.call("run", "--pilot", trial)
            trial.write_bytes(b"changed")
            self.assertEqual(self.call("run"), 1)
            self.assertIn("berubah", self.state["actions"][0])
            p = self.root / "plan.json"
            w.save(p, dict(read(p), title="New story"))
            self.assertEqual(self.call("run"), 2)
            self.assertEqual(self.state["stage"], "PILOT")

    def test_all_existing_plans(self):
        for path in [*ASSETS.glob("*.json"), ROOT / "examples/cutroom/struk.json"]:
            with self.subTest(path=path):
                record = w.plan(
                    path, dict(width=None, previous=None), self.home / path.stem
                )
                self.assertEqual(record["shots"][0]["start"], 0)
                self.assertEqual(record["shots"][-1]["stop"], record["frames"])
                self.assertEqual(record["seconds"], record["frames"] / record["fps"])
                self.assertTrue((self.home / path.stem / "continuity.json").is_file())

    def test_demo_cannot_be_promoted_with_source_flag(self):
        fake = self.home / "film.mp4"
        fake.write_bytes(b"movie")
        w.save(self.home / "speech.json", dict(line=dict(source="piper")))
        self.assertEqual(w.detect_source(fake, "production", {})["source"], "prototype")
        w.save(self.home / "job.json", dict(plan={"title": "changed"}))
        with self.assertRaisesRegex(ValueError, "berbeda"):
            w.detect_source(fake, "production", {})

    def test_pending_duplicate_out_of_range_and_retake(self):
        sch = dict(
            fps=24,
            shots=[dict(id="id24", start=0, stop=24)],
            warnings=["Voice over the cut"],
        )
        item = dict(sha256="abc")
        s = w.sheet_for(item, sch)
        s["axes"]["voices"].update(
            verdict="pass", second=0.25, observation="Two people sound alike"
        )
        s["axes"]["sound"].update(s["axes"]["voices"])
        s["axes"]["payoff"].update(
            verdict="pass", second=1, observation="The child changes course"
        )
        s["axes"]["story"].update(
            verdict="fail", second=0.9, observation="Someone sees an invisible clue"
        )
        failed, missing = w.check_review(s, item, sch, 1)
        self.assertIn("id24", failed[0])
        for k in (
            "reviewer",
            "rights",
            "axes.sound",
            "axes.payoff",
            "warnings.Voice over the cut",
            "playback.audio_mono",
        ):
            self.assertIn(k, missing)
        with self.assertRaises(ValueError):
            w.check_review(s, dict(sha256="xyz"), sch, 1)

    def test_no_review_bypass(self):
        self.begin()
        self.assertEqual(
            self.call("run", "--candidate", "absent.mp4", "--source", "production"), 2
        )
        self.assertEqual(self.state["stage"], "PILOT")
        self.assertEqual(self.call("run", "--candidate", "absent.mp4"), 1)

    def test_missing_take_or_preview_model_for_production(self):
        from types import SimpleNamespace

        args = SimpleNamespace(clips=self.home, takes=self.home, model=None)
        sch = dict(engine="clips", size=[1080, 1920], voices=["isi"])
        for model, message in [(None, "isi.wav"), ("model.onnx", "preview")]:
            args.model = model
            with self.assertRaisesRegex(ValueError, message):
                w.render_command(
                    args,
                    self.home,
                    sch,
                    dict(goal="delivery"),
                    self.planfile,
                    self.home,
                )

    def test_24fps_retake_and_ballot_history(self):
        for name in ("ref", "candidate"):
            (self.home / name).write_bytes(name.encode())

        def video(name):
            p = self.home / name
            return dict(
                path=str(p),
                sha256=w.ab.sha(p),
                seconds_video=2,
                audio=dict(integrated_lufs=-16),
            )

        ref, item = video("ref"), video("candidate")
        info = dict(reference=ref, candidate=item, scope="film", blockers=[])
        info["tickets"] = [w.ab.ticket(info, k, k % 2) for k in range(3)]
        panel = self.home / "panel"
        panel.mkdir()
        w.save(panel / "pair.json", info)
        w.save(self.home / "panel-lock.json", dict(pair=w.key(info)))
        sch = dict(
            fps=24,
            shots=[dict(id="one", start=0, stop=24), dict(id="two", start=24, stop=48)],
        )
        args = (self.home, ref, item, sch, "film")
        self.assertEqual(w.panel(*args)["status"], "UNVERIFIED")
        f = panel / "ballots" / "synthetic.json"
        w.save(
            f,
            dict(
                ticket=info["tickets"][0]["id"],
                reviewer="Fixture 1",
                critical=False,
                watched=True,
                order=[ref["sha256"], item["sha256"]],
                votes={
                    k: dict(A=0.5, B=0.91, why="Unit test only", winner="A")
                    for k in w.ab.AXES
                },
            ),
        )
        self.assertEqual(w.panel(*args)["retakes"][0]["shot"], "one")
        f.unlink()
        with self.assertRaisesRegex(ValueError, "hilang"):
            w.panel(*args)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg"
    )
    def test_real_render_resume_review_and_revision(self):
        # Synthetic technical fixtures only. No votes or external audience.
        self.planfile = self.home / "input.json"
        p = read(ASSETS / "foto.json")
        p.update(
            size=[180, 320],
            shots=[
                dict(
                    id="S01", frames=60, camera="Close", action="Move", check="Visible"
                )
            ],
            cues=[
                dict(
                    id="bed",
                    shot="S01",
                    kind="music",
                    db=0,
                    description="Tone",
                    start=0,
                    end=60,
                )
            ],
        )
        w.save(self.planfile, p)
        for sub in ("video", "audio"):
            (self.home / sub).mkdir()
        trial = self.home / "video/S01.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=180x320:r=30:d=2",
                "-c:v",
                "libx264",
                str(trial),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=850:duration=2:sample_rate=48000",
                "-af",
                "volume=6dB",
                str(self.home / "audio/bed.wav"),
            ],
            check=True,
        )
        self.begin()
        self.assertEqual(self.call("run", "--pilot", trial), 2)
        f = next(Path(self.state["folder"]).glob("pilot-*.json"))
        w.save(
            f,
            dict(
                read(f),
                shot="S01",
                take_a="Clip with movement",
                take_b="Keep the camera fixed",
                chosen="A",
                second=1,
                observation="Moving shapes at center",
                verdict="pass",
            ),
        )
        self.assertEqual(
            self.call("run", "--render", "--clips", self.home), 2, self.state
        )
        self.assertEqual(self.state["stage"], "REVIEW", self.state)
        folder = Path(self.state["evidence"])
        self.assertTrue((folder / "silent.mp4").is_file())
        self.assertEqual(
            w.probe(folder / "audio_mono.wav")["streams"][0]["channels"], 1
        )
        self.assertFalse(
            any(
                x["codec_type"] == "audio"
                for x in w.probe(folder / "silent.mp4")["streams"]
            )
        )
        sheet = folder / "review.json"
        review = read(sheet)
        review.update(
            reviewer="Fixture", rights=dict(verdict="pass", basis="Test patterns only")
        )
        for group in ("axes", "playback"):
            for k, v in review[group].items():
                v.update(
                    second=0.7,
                    observation="Automated test fixture for " + k,
                    verdict="pass",
                )
        w.save(sheet, review)
        self.assertEqual(self.call("run"), 0, self.state)
        self.assertEqual(self.state["status"], "READY_FOR_DELIVERY")
        self.assertNotIn("PANEL", self.state["passed"])
        review["axes"]["visual"]["verdict"] = "fail"
        w.save(sheet, review)
        self.assertEqual(self.call("run"), 2)
        self.assertEqual(self.state["status"], "REWORK")
        self.assertIn("S01", read(folder / "retakes.json")["issues"][0])
        review["axes"]["visual"]["verdict"] = "pass"
        w.save(sheet, review)
        self.assertEqual(self.call("run"), 2)
        self.assertEqual(self.state["status"], "REWORK")
        media = Path(self.state["candidate"]["path"])
        media.write_bytes(b"changed")
        self.assertEqual(self.call("run"), 1)
        self.assertIn("berubah", self.state["actions"][0])
        self.assertGreaterEqual(
            len((self.root / "history.jsonl").read_text().splitlines()), 6
        )

    def test_brief_and_plan_example(self):
        example = ROOT / "examples/workflow"
        self.assertEqual(
            self.call(
                "init",
                "--plan",
                example / "plan.json",
                "--brief",
                example / "brief.json",
                "--goal",
                "plan",
            ),
            0,
        )
        self.assertEqual(self.call("run"), 0)
        self.assertEqual(self.state["status"], "PLAN_READY")
        self.assertEqual((self.state["seconds"], self.state["shots"]), (15, 6))
        snapshot = read(Path(self.state["folder"]) / "inputs.json")
        self.assertEqual(snapshot["plan"]["title"], "Dua Ongkos")
        continuity = read(Path(self.state["folder"]) / "continuity.json")
        self.assertEqual(continuity[-1]["out"]["baki"], 2)
        self.assertEqual(continuity[-1]["out"]["ongkos_terutang"], 0)

    def test_plan_warnings_need_disposition(self):
        self.begin("--goal", "plan")
        path = self.root / "plan.json"
        p = read(path)
        p["shots"][-1].setdefault("plant", []).append("intentional_cliffhanger")
        w.save(path, p)
        self.assertEqual(self.call("run"), 2)
        self.assertEqual(self.state["status"], "WAITING")
        sheet = Path(self.state["folder"]) / "warnings.json"
        w.save(
            sheet,
            {
                warning: "Deliberately left open for the next episode"
                for warning in read(sheet)
            },
        )
        self.assertEqual(self.call("run"), 0)
        self.assertEqual(self.state["status"], "PLAN_READY")

    def test_reference_required_for_reference_brief(self):
        self.begin()
        path = self.root / "brief.json"
        w.save(path, dict(read(path), reference={}))
        self.assertEqual(self.call("run"), 1)
        self.assertIn("--reference", self.state["actions"][0])

    def test_panel_and_preview_scopes(self):
        # Isolate gate transitions. No real votes or creative judgments.
        from contextlib import ExitStack

        for goal, scope in [
            ("preview", "scene"),
            ("delivery", "scene"),
            ("delivery", "film"),
        ]:
            with self.subTest(goal=goal, scope=scope), ExitStack() as stack:
                self.root = self.home / (goal + scope)
                ref = self.home / "ref.mp4"
                ref.write_bytes(b"simulated input")
                media = self.home / "candidate.mp4"
                media.write_bytes(b"simulated candidate")
                stack.enter_context(patch.object(w, "duration", return_value=22))
                stack.enter_context(
                    patch.object(w, "pilot_check", return_value=("pilot", []))
                )
                stack.enter_context(
                    patch.object(
                        w, "quality", return_value={"seconds_video": 22, "blockers": []}
                    )
                )
                stack.enter_context(patch.object(w, "review_media", return_value={}))
                stack.enter_context(
                    patch.object(w, "check_review", return_value=([], []))
                )
                mockpanel = stack.enter_context(
                    patch.object(
                        w,
                        "panel",
                        return_value=dict(status="UNVERIFIED", reviewers=0, pending=3),
                    )
                )
                self.begin("--reference", ref, "--goal", goal, "--scope", scope)
                code = self.call("run", "--candidate", media, "--source", "production")
                if goal == "preview":
                    mockpanel.assert_not_called()
                    self.assertEqual(code, 0)
                    self.assertEqual(self.state["status"], "PREVIEW_ONLY")
                    self.assertNotIn("DELIVERY", self.state["passed"])
                    continue
                self.assertEqual(code, 2)
                self.assertEqual(self.state["status"], "UNVERIFIED")
                mockpanel.return_value = dict(
                    status="PANEL_PREFERRED_"
                    + ("FILM" if scope == "scene" else "SCENE"),
                    reviewers=3,
                )
                self.assertEqual(self.call("run"), 1)
                mockpanel.return_value = dict(
                    status="PANEL_PREFERRED_" + scope.upper(), reviewers=3
                )
                self.assertEqual(self.call("run"), 0)
                self.assertEqual(self.state["passed"], list(w.STAGES))

    def test_same_duration_threshold_at_all_gates(self):
        for seconds in (90.0, 100.0, 110.0):
            self.assertTrue(w.ab.comparable_duration(seconds, 100))
        for seconds in (89.9, 110.01, float("nan"), float("inf")):
            self.assertFalse(w.ab.comparable_duration(seconds, 100))

    def test_old_pilot_review_cannot_be_copied_to_new_plan(self):
        self.begin()
        video = self.home / "pilot.mp4"
        video.write_bytes(b"fixture")
        with patch.object(w, "duration", return_value=10):
            self.call("run", "--pilot", video)
            old = next(Path(self.state["folder"]).glob("pilot-*.json"))
            path = self.root / "plan.json"
            w.save(path, dict(read(path), title="Different story"))
            self.call("run", "--pilot", video)
            new = next(Path(self.state["folder"]).glob("pilot-*.json"))
            shutil.copyfile(old, new)
            self.assertEqual(self.call("run"), 1)
            self.assertEqual(self.state["stage"], "PILOT")
