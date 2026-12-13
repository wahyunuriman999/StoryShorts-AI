"""Production and failure cases for the original lantern film."""

import json
import shutil
import tempfile
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "direct-story-shorts"
sys.path.insert(0, str(SKILL / "scripts"))
try:
    import numpy as np
    from scipy.io import wavfile
    import lantern, signals
except ModuleNotFoundError as error:
    if error.name not in ("scipy", "numpy"):
        raise
    raise unittest.SkipTest("Install production dependencies") from error


class Lantern(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.doc = json.loads((SKILL / "assets" / "pulang.json").read_text())

    def make(self):
        src = self.out / "script.json"
        src.write_text(json.dumps(self.doc))
        return lantern.plan(src)

    def test_sequence(self):
        t = self.make()
        self.assertEqual((len(t.timeline), len(t.cues)), (70, 56))
        self.assertEqual(t.timeline[-1]["first"] + t.timeline[-1]["frames"], 5760)
        self.assertEqual(set(s[0] for s in t.doc["shots"]), set(lantern.SETS))
        self.assertEqual(
            [t.timeline[i]["holder"] for i in (37, 38, 64, 65, 69)],
            ["L", "B", "B", "rail", "rail"],
        )
        self.assertTrue(t.timeline[37]["seated"])
        self.assertFalse(t.timeline[40]["seated"])

    def test_broken_exchange(self):
        self.doc["shots"][37][4] = "look"
        with self.assertRaisesRegex(ValueError, "ownership"):
            self.make()

    def test_sitting_walk(self):
        self.doc["shots"][33][4] = "walk"
        with self.assertRaisesRegex(ValueError, "rise first"):
            self.make()

    def test_short_cut(self):
        self.doc["frames"][37] = 72
        with self.assertRaisesRegex(ValueError, "ends before"):
            self.make()

    def test_offscreen_speaker(self):
        self.doc["shots"][0][6] = "A"
        with self.assertRaisesRegex(ValueError, "invalid cast"):
            self.make()

    def test_failed_lamp(self):
        self.doc["shots"][15][4] = "look"
        with self.assertRaisesRegex(ValueError, "broken lantern"):
            self.make()

    def test_caption(self):
        self.assertEqual(
            lantern.read_caption("Dua pendek. Satu panjang."),
            ["Dua pendek. Satu panjang."],
        )
        for line in ("{tag}", "la\nla", "x" * 55):
            with self.assertRaises(ValueError):
                lantern.read_caption(line)

    def test_flash_count(self):
        x = np.zeros(120)
        x[11:20] = 1
        x[28:37] = 1
        x[48:88] = 1
        self.assertTrue(signals.evaluate(x, 0.5)["passes"])
        x[108:] = 1
        self.assertFalse(signals.evaluate(x, 0.5)["passes"])
        x[11:20] = 0
        self.assertFalse(signals.evaluate(x, 0.5)["passes"])

    def narrow(self):
        self.doc["shots"] = self.doc["shots"][:1]
        self.doc["frames"] = [120]
        t = self.make()
        records = self.out / "takes"
        records.mkdir()
        y = np.arange(48000) / 48000
        wavfile.write(
            records / "s001.wav",
            48000,
            (6000 * np.sin(2 * np.pi * y * 227)).astype("int16"),
        )
        (records / "s001.json").write_text('[["a",20000],["m",48000]]')
        lantern.prepare(t, self.out, None, records)
        return t

    def test_bad_phone_timing(self):
        t = self.narrow()
        takes = lantern.verify_audio(t, self.out)
        takes["s001"]["marks"][1][1] = 1
        (self.out / "align.json").write_text(json.dumps(takes))
        with self.assertRaisesRegex(ValueError, "phone timing"):
            lantern.verify_audio(t, self.out)

    def test_score_changed(self):
        t = self.narrow()
        t.doc["title"] = "Changed"
        with self.assertRaisesRegex(ValueError, "Story changed"):
            lantern.verify_audio(t, self.out)

    def test_speech_sample_clock(self):
        import importlib.util

        if not importlib.util.find_spec("parselmouth"):
            self.skipTest("Praat required")
        from delivery import direct_voice

        a = np.sin(2 * np.pi * 196 * np.arange(48000) / 48000) * 0.11
        b = direct_voice(a, 48000, "A", "Kalian?", "hope")
        self.assertEqual(len(a), len(b))
        self.assertTrue(np.isfinite(b).all())
        self.assertGreater(np.std(b), 0.02)

    @unittest.skipUnless(
        all(shutil.which(x) for x in ("g++", "ffmpeg", "ffprobe")),
        "C++ and FFmpeg required",
    )
    def test_decode_light_cues(self):
        t = self.narrow()
        lantern.score(t, self.out)
        lantern.render(t, self.out, 360, 1)
        qc = lantern.finish(t, self.out, 360)
        self.assertEqual(qc["duration_error_frames"], 0)
        self.assertEqual(qc["audio_gaps"], [])
        self.assertEqual(qc["phoneme_cues"], 1)
        result = signals.review(self.out / "film.mp4", t)
        self.assertTrue(result["s001"]["passes"], result)
