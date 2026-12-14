"""Production regression fixtures, never audience votes."""

from copy import deepcopy
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "direct-story-shorts"
sys.path.insert(0, str(SKILL / "scripts"))
import screening as sc

try:
    import numpy as np
    from scipy.io import wavfile
    import cutroom as cr

    MEDIA = True
except ModuleNotFoundError as e:
    if e.name not in ("numpy", "PIL", "scipy"):
        raise
    MEDIA = False


def plan(name="jatah"):
    return json.loads((SKILL / "assets" / (name + ".json")).read_text(encoding="utf8"))


@unittest.skipUnless(MEDIA, "Install render dependencies")
class Production(unittest.TestCase):
    def setUp(self):
        self.p = plan()

    def test_timeline(self):
        n, w = cr.validate(self.p)
        self.assertEqual((n, len(w)), (504, 11))
        self.assertNotIn("identity", w[4]["after"]["Nina"])
        self.assertIn("identity", w[6]["after"]["Nina"])
        self.assertEqual(len(cr.indices(self.p, 1)), 504)
        self.assertTrue(
            all(x["start"] in cr.indices(self.p, 3) for x in self.p["shots"])
        )

    def test_other_cast(self):
        n, w = cr.validate(plan("peron-hujan"), False)
        self.assertEqual((n, len(w)), (360, 5))
        self.assertIn("gift", w[-1]["after"]["Mira"])

    def test_revelation_before_knowledge(self):
        self.p["shots"][0]["needs"] = {"Nina": ["identity"]}
        with self.assertRaisesRegex(ValueError, "unseen"):
            cr.validate(self.p)

    def test_same_shot_does_not_unlock_itself(self):
        self.p["shots"][0]["needs"] = {"viewer": ["rule"]}
        with self.assertRaisesRegex(ValueError, "unseen"):
            cr.validate(self.p)

    def test_continuity_and_foley(self):
        for path, key, value in [
            (("shots", 1), "start", 51),
            (("shots", 4), "stop", 227),
            (("cues", 2), "first", 80),
            (("cues", 1), "who", "ghost"),
            (("cues", 0), "phrases", ["spoiler"]),
            (("cues", 1), "pan", 2),
        ]:
            with self.subTest(field=key):
                p = deepcopy(self.p)
                p[path[0]][path[1]][key] = value
                with self.assertRaises(ValueError):
                    cr.validate(p)
        self.p["fx"].append([504, "bell"])
        with self.assertRaisesRegex(ValueError, "effect"):
            cr.validate(self.p)

    def test_line_before_visible_evidence(self):
        self.p["shots"][7]["evidence"][0]["ready"] = 350
        with self.assertRaisesRegex(ValueError, "anticipates"):
            cr.validate(self.p)

    def test_contact(self):
        self.p["disguise"][-1] = 381
        with self.assertRaisesRegex(ValueError, "contact"):
            cr.validate(self.p)

    def test_phrase_boundaries(self):
        c = dict(
            first=100,
            stop=161,
            id="cue",
            text="Saya pulang. Boleh?",
            phrases=["Saya pulang.", "Boleh?"],
            who="Kak",
        )
        take = dict(
            samples=cr.STEP * 51,
            marks=[["^", 120], [" ", 1800], ["$", cr.STEP * 30], ["^", cr.STEP * 34]],
        )
        sub = cr.split_words(c, take)
        self.assertEqual(sub[0]["stop"], 134)
        self.assertEqual(sub[1]["start"], 134)
        take["marks"] = []
        with self.assertRaisesRegex(ValueError, "breaks"):
            cr.split_words(c, take)
        c["breaks"] = [23]
        self.assertEqual(cr.split_words(c, take)[1]["start"], 123)
        c["breaks"] = [52]
        with self.assertRaisesRegex(ValueError, "outside"):
            cr.split_words(c, take)

    def test_missing_recorded_take(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [
                    sys.executable,
                    str(SKILL / "scripts/cutroom.py"),
                    str(SKILL / "assets/jatah.json"),
                    "--out",
                    tmp,
                    "--recorded",
                    "--takes",
                    tmp,
                ],
                capture_output=True,
                text=True,
            )
            self.assertIn("No demo substitution", result.stderr)
            self.assertFalse((Path(tmp) / "film.mp4").exists())

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires ffmpeg"
    )
    def test_selected_clips_and_j_cut(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            p = plan("peron-hujan")
            for x in p["shots"]:
                x["take"] = "longB"
                x["trim"] = 3
            cr.write(path / "plan.json", p)
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=s=180x320:r=30:d=3",
                    "-c:v",
                    "libx264",
                    str(path / "longB.mp4"),
                ],
                check=True,
            )
            for c in p["cues"]:
                t = np.arange(cr.RATE) / cr.RATE
                wavfile.write(
                    path / (c["id"] + ".wav"),
                    cr.RATE,
                    np.int16(np.sin(2 * np.pi * 285 * t) * 12000),
                )
            out = path / "out"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SKILL / "scripts/cutroom.py"),
                    str(path / "plan.json"),
                    "--out",
                    str(out),
                    "--backend",
                    "clips",
                    "--width",
                    "180",
                    "--clips",
                    tmp,
                    "--takes",
                    tmp,
                    "--recorded",
                ],
                capture_output=True,
                text=True,
            )
            self.assertIn(result.returncode, [0, 2], result.stderr)
            rep = sc.read(out / "report.json")
            self.assertEqual(
                (rep["seconds_video"], rep["label"]), (12, "REVIEW_REQUIRED")
            )
            self.assertEqual(rep["audio_gaps"], [])
            self.assertEqual(len(list((out / "raw").glob("*.png"))), 360)
            p["shots"][0]["trim"] = 80
            (path / "raw").mkdir()
            with self.assertRaisesRegex(ValueError, "short|early"):
                cr.select(p, path, path, [180, 320])


class Screening(unittest.TestCase):
    def setUp(self):
        def media(key):
            return dict(sha256=key, seconds_video=9, audio=dict(integrated_lufs=-12))

        self.info = dict(
            reference=media("ref"), candidate=media("film"), scope="scene", blockers=[]
        )
        self.info["tickets"] = [sc.ticket(self.info, i, i % 2) for i in range(3)]
        self.votes = []
        for i, t in enumerate(self.info["tickets"]):
            order = [m["sha256"] for m in t["files"]]
            votes = {
                a: dict(
                    winner="AB"[order.index("film")],
                    why="Synthetic test fixture",
                    A=1,
                    B=2,
                )
                for a in sc.AXES
            }
            self.votes.append(
                dict(
                    ticket=t["id"],
                    reviewer=f"test{i}",
                    watched=True,
                    critical=False,
                    order=order,
                    votes=votes,
                )
            )

    def test_no_ratings_no_claim(self):
        self.assertEqual(sc.interpret(self.info, [])["status"], "UNVERIFIED")
        self.assertEqual(
            sc.interpret(self.info, self.votes[:2])["status"], "UNVERIFIED"
        )

    def test_scope_and_balance(self):
        self.assertEqual(
            sc.interpret(self.info, self.votes)["status"], "PANEL_PREFERRED_SCENE"
        )
        self.assertLess(self.info["tickets"][0]["files"][0]["gain"], 1)
        self.info["blockers"] = ["proxy"]
        self.assertEqual(sc.interpret(self.info, self.votes)["status"], "REWORK")

    def test_retakes(self):
        self.votes[0]["votes"]["sound"]["winner"] = "A"
        r = sc.interpret(self.info, self.votes, [dict(id="name", start=60, stop=140)])
        self.assertEqual(r["status"], "REWORK")
        self.assertEqual(r["retakes"][0]["shot"], "name")
        self.assertEqual(r["unresolved"], ["sound"])

    def test_tie(self):
        for v in self.votes:
            v["votes"]["story"]["winner"] = "="
        self.assertEqual(sc.interpret(self.info, self.votes)["status"], "REWORK")

    def test_incomplete_duplicate_stale_and_bad_timestamps(self):
        for key, value in [
            ("ticket", "old"),
            ("reviewer", "  TEST0"),
            ("watched", False),
            ("votes", {}),
            ("order", self.votes[0]["order"]),
        ]:
            votes = deepcopy(self.votes)
            votes[1][key] = value
            with self.assertRaises(ValueError):
                sc.interpret(self.info, votes)
        for v in (9, True, -1, float("nan")):
            self.votes[1]["votes"]["sound"]["A"] = v
            with self.assertRaises(ValueError):
                sc.interpret(self.info, self.votes)
        with self.assertRaises(ValueError):
            sc.interpret(self.info, [self.votes[0]] * 2)

    def test_critical(self):
        self.votes[0].update(critical=True, reason="Missing footage at 3s")
        self.assertEqual(sc.interpret(self.info, self.votes)["status"], "REWORK")
