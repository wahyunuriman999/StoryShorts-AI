"""Join approved local takes and mix timed WAV files into a review MP4."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from direct import read, require, save, SPEECH
from inspect_cut import measure, probe


def render(t, media, output, burn=False):
    width, height = t.data["size"]
    fps = t.fps
    require(output.suffix.lower() == ".mp4" and not output.exists(), "Choose a new MP4 path")
    output.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg","-hide_banner","-v","error","-nostdin","-n","-xerror","-filter_complex_threads","2"]
    filters, video, audio = [], [], []
    for i, shot in enumerate(t.data["shots"]):
        path = (media/"video"/(shot["id"]+".mp4")).resolve(strict=True)
        meta = probe(path)
        v = next((v for v in meta["streams"] if v["codec_type"]=="video"), None)
        require(v and abs(v["width"]/v["height"]/(width/height)-1) < .01,
                f"{path.name}: check aspect, use square pixels and bake rotation")
        duration = float(v.get("duration") or meta["format"]["duration"])
        require(duration*fps >= shot["frames"]-.05, f"{path.name}: short take, extend or replace")
        args += ["-threads","2","-i",str(path)]
        filters.append(f"[{i}:v:0]setpts=PTS-STARTPTS,fps={fps},trim=end_frame={shot['frames']},"
                       f"scale={width}:{height}:flags=lanczos,setsar=1,format=yuv420p,setpts=N/({fps}*TB)[v{i}]")
        video.append(f"[v{i}]")
    chain = "".join(video)+f"concat=n={len(video)}:v=1:a=0,setpts=N/({fps}*TB)"
    if burn and any(c["kind"] in SPEECH for c in t.cues):
        chain += (",subtitles=filename=captions.srt:force_style='FontName=DejaVu Sans,"
                  "Fontsize=12,Outline=1,Shadow=0,MarginV=60,MarginL=22,MarginR=22,Alignment=2'")
    filters.append(chain+"[vid]")
    for j,c in enumerate(t.cues):
        path = (media/"audio"/(c["id"]+".wav")).resolve(strict=True)
        meta = probe(path)
        require(any(a["codec_type"]=="audio" for a in meta["streams"]), f"No audio in {path.name}")
        actual = float(meta["format"]["duration"])
        sec = (c["stop"]-c["first"])/fps
        if c["kind"] in SPEECH:
            require(actual <= sec+1/48000, f"{path.name}: voice overrun {actual-sec:.3f}s, retime plan or retake")
            if sec - actual > .25:
                print(f"REVIEW: {path.name} ends {sec-actual:.2f}s before caption out")
        elif actual+.05 < sec and c["kind"] in ("ambience","music"):
            raise ValueError(f"{path.name}: bed is short, prepare a seamless edit")
        args += ["-i",str(path)]
        delay = round(c["first"]*48000/fps)
        fade = min(.007, min(sec,actual)/4)
        filters.append(f"[{len(video)+j}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                       f"atrim=duration={sec:.9f},asetpts=PTS-STARTPTS,volume={c['db']}dB,"
                       f"afade=t=out:st={min(sec,actual)-fade:.9f}:d={fade:.9f},adelay={delay}S:all=1[a{j}]")
        audio.append(f"[a{j}]")
    if audio:
        filters.append("".join(audio)+f"amix=inputs={len(audio)}:normalize=0:duration=longest,"
                       "alimiter=limit=0.80:level=0:latency=1,apad,"
                       f"atrim=end_sample={round(t.total*48000/fps)}[aud]")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp).resolve()
        save(t,folder)
        (folder/"mix.txt").write_text(";\n".join(filters),encoding="utf-8")
        args += ["-filter_complex_script","mix.txt","-map","[vid]","-c:v","libx264",
                 "-threads","4","-preset","fast","-crf","17","-pix_fmt","yuv420p","-r",str(fps)]
        if audio:
            args += ["-map","[aud]","-c:a","aac","-b:a","192k","-ar","48000"]
        args += ["-movflags","+faststart","review.mp4"]
        subprocess.run(args,cwd=folder,check=True)
        tmp_video = folder/"review.mp4"
        result = measure(tmp_video,t.data)
        require(abs(result["duration_error_frames"]) < .55, "Wrong frame count. Check clip timing.")
        if output.exists():
            raise ValueError("Output already exists")
        tmp_video.rename(output)
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan")
    p.add_argument("--media", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--burn",action="store_true",help="Bake neutral subtitles into the review copy")
    a = p.parse_args()
    t = read(a.plan)
    for note in t.warnings:
        print("REVIEW",note)
    qc = render(t, a.media, a.out, a.burn)
    print(f"Review cut: {a.out} / {qc['seconds_video']:.3f}s / {qc['audio']}")
    for flag in qc["review"]:
        print("REVIEW",flag)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, TypeError, subprocess.CalledProcessError) as e:
        sys.exit(f"Cannot assemble: {e}")
