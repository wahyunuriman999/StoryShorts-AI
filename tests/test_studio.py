"""Local regression checks. No network, voice model or GPU required."""

import copy
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "direct-story-shorts"
sys.path.insert(0, str(SKILL / "scripts"))
import direct, inspect_cut

try:
    import numpy as np
    from PIL import Image
    from scipy.io import wavfile
    import studio, finish, score, performance

    available = True
except ModuleNotFoundError as e:
    if e.name not in ("numpy", "PIL", "scipy"):
        raise
    available = False


class Timecode(unittest.TestCase):
    def test_packet_discontinuity(self):
        with patch.object(inspect_cut, "run") as ffprobe:
            ffprobe.return_value.stdout = "-1024,1024,Skip Samples\n0,1024\n1024,1024\n5248,1024\n"
            gaps = inspect_cut.timestamp_gaps("dummy", {"index": 1, "time_base": "1/48000"})
            self.assertEqual(len(gaps), 1)
            self.assertAlmostEqual(gaps[0]["delta_s"], 0.066667)


@unittest.skipUnless(available, "Install studio dependencies")
class Studio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.t = direct.read(SKILL / "assets/separuh.json")
        self.cafe = direct.read(SKILL / "assets/kedai.json")

    def test_story_and_stage(self):
        t = self.t
        self.assertEqual((len(t.offsets), t.total, t.warnings), (11, 620, []))
        poses = performance.motion(t)
        self.assertEqual(len(poses), 620)
        self.assertEqual(len(studio.indices(t, 2)), 314)
        self.assertTrue(set(t.offsets.values()) <= set(studio.indices(t, 2)))
        self.assertEqual(poses[t.offsets["Kontak"] + 24]["touch"], 1)
        self.assertEqual([v["energy"] for v in poses[619]["actors"].values()], [2, 2])
        self.assertEqual(len(performance.motion(self.cafe)), 269)

    def test_wrong_power_fails(self):
        self.t.data["shots"][0]["stage"]["pose"]["Piko"]["energy"] = 3
        with self.assertRaisesRegex(ValueError, "battery"):
            performance.motion(self.t)

    def test_camera_and_unknown_channel(self):
        d = self.cafe.data["shots"][0]["stage"]
        d["pose"]["Dito"]["nods"] = 0.4
        with self.assertRaisesRegex(ValueError, "unknown pose"):
            performance.motion(self.cafe)
        del d["pose"]["Dito"]["nods"]
        d["cam"][6] = 0
        with self.assertRaisesRegex(ValueError, "invalid camera"):
            performance.motion(self.cafe)

    def test_bad_keyframes(self):
        self.t.data["shots"][0]["stage"]["pose"]["Piko"]["look"] = [[5, 0], [4, 1]]
        with self.assertRaisesRegex(ValueError, "invalid track"):
            performance.motion(self.t)

    def test_series_continuity(self):
        prev = studio.memory(self.t, None)
        p = copy.deepcopy(self.t.data)
        p["studio"]["episode"] = 2
        p["initial"] = prev["final"].copy()
        p["shots"] = p["shots"][:1]
        p["cues"] = []
        t = direct.validate(p)
        self.assertEqual(studio.memory(t, prev)["episode"], 2)
        p["initial"]["Nara.power"] = 4
        with self.assertRaisesRegex(ValueError, "continuity"):
            studio.memory(t, prev)
        p["studio"]["actors"]["Piko"]["shell"] = "00FF00"
        with self.assertRaisesRegex(ValueError, "world changed"):
            studio.memory(t, prev)
        with self.assertRaisesRegex(ValueError, "previous"):
            studio.memory(t, None)

    def test_voice_windows_and_vo(self):
        t = self.cafe
        t.cues = [next(c for c in t.cues if c["kind"] == "dialogue")]
        loc = self.out / "takes"
        loc.mkdir()
        c = t.cues[0]
        wavfile.write(loc / "vKopi.wav", 48000, np.full(24000, 5000, np.int16))
        (loc / "vKopi.json").write_text('[["p",8000],["a",24000]]')
        takes = performance.record(t, self.out, None, loc)
        poses = performance.motion(t)
        performance.animate(t, poses, self.out, takes)
        self.assertEqual(poses[c["first"]]["mouth"]["Nia"], (0, 0))
        self.assertGreater(poses[c["first"] + 6]["mouth"]["Nia"][1], 0)
        self.assertFalse(poses[c["first"] + 13]["mouth"])
        c["kind"] = "vo"
        poses = performance.motion(t)
        performance.animate(t, poses, self.out, takes)
        self.assertFalse(any(f["mouth"] for f in poses.values()))
        c["stop"] = c["first"] + 3
        with self.assertRaisesRegex(ValueError, "needs"):
            performance.record(t, self.out, None, loc)

    def test_duck_attack_and_recovery(self):
        env = score.duck(60000, [(12000, 20000), (17000, 30000)])
        self.assertAlmostEqual(env[16500], 0.48, places=5)
        self.assertAlmostEqual(env[29999], 0.48, places=5)
        self.assertEqual(env[51000], 1)
        self.assertLess(env[11900], env[7000])

    def test_mix_presets(self):
        for preset in score.SOUNDS:
            stem = score.generate(preset, 48000, np.random.default_rng(8))
            self.assertEqual(stem.shape, (48000, 2))
            self.assertGreater(np.abs(stem).max(), 0.00001)

    def test_visual_retry_and_reframe(self):
        d = self.out
        for name in ["clean", "raw"]:
            (d / name).mkdir()
        frames = {
            i: {"shot": "close", "focus": ["Nia.hand"], "camera": [0, 0, 1, 3, 0, 0.1, 50, 1, 0]}
            for i in range(2)
        }
        studio.dump(d / "job.json", {"frames": frames})
        calls = []

        def renderer(out, indices, samples, threads):
            calls.append(indices)
            for i in indices:
                stem = out / "raw" / f"{i:06d}"
                image = Image.new("RGB", (100, 100), "black")
                image.paste("orange", (40, 10, 60, 40))
                image.save(stem.with_suffix(".png"))
                studio.dump(
                    stem.with_suffix(".json"),
                    {"Nia": {"hand": [1.2 if i == 0 and len(calls) == 1 else 0.5, 0.5, 3]}},
                )

        result = studio.render_checked(d, [0, 1], frames, [100, 100], 2, 1, renderer)
        self.assertEqual(result["retried"], [0])
        self.assertEqual(calls, [[0, 1], [0, 1]])
        self.assertEqual(frames[1]["camera"][6], 36)

    def test_bad_render_blocks_export(self):
        for name in ["clean", "raw"]:
            (self.out / name).mkdir()

        def blank(out, *args):
            Image.new("RGB", (64, 100)).save(out / "raw" / "000000.png")
            studio.dump(out / "raw" / "000000.json", {})

        with self.assertRaisesRegex(ValueError, "Unresolved"):
            studio.render_checked(self.out, [0], {0: {"focus": []}}, [64, 100], 2, 1, blank)

    def test_offscreen_caption(self):
        next(c for c in self.cafe.cues if c["kind"] == "dialogue")["baseline"] = 1.1
        with self.assertRaisesRegex(ValueError, "Caption outside"):
            finish.captions(Image.new("RGB", (360, 640)), self.cafe, 10, finish.typeface(None))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_mux_and_sample_clock(self):
        t = self.cafe
        t.data["size"] = [90, 160]
        out = self.out
        for folder in ["clean", "raw"]:
            (out / folder).mkdir()
        for i in studio.indices(t, 2):
            im = Image.new("RGB", t.data["size"], (i % 240, 130, 99))
            im.save(out / "clean" / f"{i:06d}.png")
            studio.dump(out / "raw" / f"{i:06d}.json", {"Dito": {"eyes": []}, "Nia": {"eyes": []}})
        a = np.sin(2 * np.pi * 330 * np.arange(round(48000 * t.total / t.fps)) / 48000) * 0.19
        wavfile.write(out / "mix.wav", 48000, np.column_stack((a, a)).astype("f"))
        qc = finish.export(t, out, 2, None, False)
        self.assertEqual(qc["audio_gaps"], [])
        self.assertAlmostEqual(qc["duration_error_frames"], 0)
        v, a = inspect_cut.probe(out / "film.mp4")["streams"]
        self.assertEqual(int(v["nb_frames"]), 269)
        self.assertAlmostEqual(float(v["duration"]), float(a["duration"]), delta=0.002)


if __name__ == "__main__":
    unittest.main()
