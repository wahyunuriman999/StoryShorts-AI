"""Use tiny synthetic media. No original reference or network required."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

SKILL = Path(__file__).resolve().parents[1]/"skills"/"direct-story-shorts"
sys.path.insert(0,str(SKILL/"scripts"))
import direct
from assemble import render
from inspect_cut import measure, probe


def execute(*args):
    subprocess.run(["ffmpeg","-v","error","-nostdin","-y",*map(str,args)],check=True)


class TestPlan(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((SKILL/"assets/foto.json").read_text(encoding="utf-8"))

    def test_sample(self):
        t=direct.validate(self.plan)
        self.assertEqual((t.total, len(t.cues), t.warnings), (660,14,[]))
        self.assertEqual(t.offsets["S06"],480)
        self.assertTrue(t.states[-1]["out"]["foto_baru"])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            direct.save(t,out)
            srt=(out/"captions.srt").read_text(encoding="utf-8")
            self.assertEqual(srt.count(" --> "),6)
            self.assertIn("00:00:16,433 --> 00:00:17,467\nTiga!",srt)
            self.assertIn("v_ayah",(out/"sound.csv").read_text(encoding="utf-8"))
            self.assertIn("remote",(out/"shots.md").read_text(encoding="utf-8"))

    def test_laundry(self):
        t=direct.read(SKILL/"assets/laundry.json")
        self.assertEqual((t.total, len(t.cues), t.warnings), (450,12,[]))
        self.assertEqual(t.offsets["S05"]+30,285)
        self.assertTrue(t.states[-1]["out"]["pasangan_berdampingan"])
        with tempfile.TemporaryDirectory() as tmp:
            direct.save(t,Path(tmp))
            self.assertIn("## Properti",(Path(tmp)/"shots.md").read_text(encoding="utf-8"))

    def test_state(self):
        self.plan["shots"][4]["need"]["remote"]="Nara kiri"
        with self.assertRaisesRegex(ValueError,"needs remote"):
            direct.validate(self.plan)

    def test_knowledge(self):
        self.plan["shots"][3]["need"]["ayah_tahu"]=True
        with self.assertRaisesRegex(ValueError,"ayah_tahu"):
            direct.validate(self.plan)

    def test_payoff(self):
        self.plan["shots"][0]["plant"].remove("tombol")
        with self.assertRaisesRegex(ValueError,"without open setup"):
            direct.validate(self.plan)

    def test_overlapping_text(self):
        self.plan["cues"][3].update(shot="S01",start=19)
        with self.assertRaisesRegex(ValueError,"overlapping"):
            direct.validate(self.plan)

    def test_bad_cues(self):
        for key,value in [("end",800),("kind","dialog"),("start",-1),("who","Ibu"),
                          ("id","../file"),("text","A"*66),("db",89),("text","<b>unsafe")]:
            with self.subTest(key=key):
                p=copy.deepcopy(self.plan)
                p["cues"][2][key]=value
                with self.assertRaises(ValueError):
                    direct.validate(p)

    def test_open_setup_and_read_speed(self):
        self.plan["shots"][-1]["pay"]=[]
        self.plan["cues"][2]["end"]=20
        msg=str(direct.validate(self.plan).warnings)
        self.assertIn("unresolved",msg)
        self.assertIn("chars/s",msg)

    def test_caption_clock(self):
        self.assertEqual(direct.stamp(30*3661+29,30),"01:01:01,967")

    def test_duplicate_shot(self):
        self.plan["shots"][2]["id"]="s01"
        with self.assertRaisesRegex(ValueError,"duplicate"):
            direct.validate(self.plan)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg")
class TestMedia(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir=d=Path(temp.name)
        (d/"audio").mkdir()
        (d/"video").mkdir()
        self.p=json.loads((SKILL/"assets/foto.json").read_text(encoding="utf-8"))
        self.p["size"]=[180,320]
        execute("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=4.2","-c:v","libx264",
                "-threads",2,"-pix_fmt","yuv420p",d/"src.mp4")
        for s in self.p["shots"]:
            shutil.copyfile(d/"src.mp4",d/"video"/(s["id"]+".mp4"))
        for cue in self.p["cues"]:
            sec=(cue["end"]-cue["start"])/30
            execute("-f","lavfi","-i",f"sine=frequency=660:sample_rate=48000:duration={sec}",
                    d/"audio"/(cue["id"]+".wav"))

    def test_export_and_flags(self):
        out=self.dir/"cut.mp4"
        result=render(direct.validate(self.p),self.dir,out,True)
        self.assertEqual(int(probe(out)["streams"][0]["nb_frames"]),660)
        self.assertEqual(result["audio"]["channels"],2)
        self.assertEqual(result["duration_error_frames"],0)
        self.assertIsNotNone(result["audio"]["integrated_lufs"])
        with self.assertRaisesRegex(ValueError,"new MP4"):
            render(direct.validate(self.p),self.dir,out)
        flags=measure(self.dir/"src.mp4",self.p)["review"]
        self.assertIn("No audio stream",flags)
        self.assertTrue(any("Duration" in f for f in flags))

    def test_relative_audio_delay(self):
        self.p["cues"]=[self.p["cues"][-3]]
        out=self.dir/"timing.mp4"
        render(direct.validate(self.p),self.dir,out)
        execute("-i",out,"-vn","-ac",1,"-ar",48000,self.dir/"check.wav")
        from array import array
        with wave.open(str(self.dir/"check.wav")) as f:
            samples=array("h",f.readframes(f.getnframes()))
            if sys.byteorder=="big":
                samples.byteswap()
        first=next(i for i,x in enumerate(samples) if abs(x)>250)
        self.assertAlmostEqual(first/48000,(480+53)/30,delta=.01)

    def test_voice_never_truncated(self):
        shutil.copyfile(self.dir/"audio/room.wav",self.dir/"audio/v01.wav")
        with self.assertRaisesRegex(ValueError,"voice overrun"):
            render(direct.validate(self.p),self.dir,self.dir/"cut.mp4")


if __name__=="__main__":
    unittest.main()
