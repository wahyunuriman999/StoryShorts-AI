"""Render-space checks, denoising, rain, highlight diffusion, caption layout and delivery."""

import json
import random
import shutil
import subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageEnhance
from direct import require, SPEECH, wrap
from inspect_cut import measure


class Denoiser:
    def __init__(self, use):
        self.device = None
        if use:
            import oidn

            self.o = oidn
            self.device = oidn.NewDevice()
            oidn.CommitDevice(self.device)
            require(not oidn.GetDeviceError(self.device), "Cannot initialize OIDN")

    def __call__(self, image):
        if not self.device:
            return image
        o = self.o
        f = o.NewFilter(self.device, "RT")
        x = np.asarray(image, dtype=np.float32) / 255
        y = np.empty_like(x)
        try:
            for k, buf in [("color", x), ("output", y)]:
                o.SetSharedFilterImage(f, k, buf, o.FORMAT_FLOAT3, *image.size)
            o.CommitFilter(f)
            o.ExecuteFilter(f)
            require(not o.GetDeviceError(self.device) and np.isfinite(y).all(), "OIDN failed")
        finally:
            o.ReleaseFilter(f)
        return Image.fromarray(np.uint8(y.clip(0, 1) * 255))

    def close(self):
        if self.device:
            self.o.ReleaseDevice(self.device)
            self.device = None


def check(raw, idx, j, size):
    path = raw / f"{idx:06d}.png"
    try:
        meta = json.loads(path.with_suffix(".json").read_text())
        with Image.open(path) as image:
            if list(image.size) != size:
                return "incorrect dimensions"
            luma = np.asarray(image.convert("L"))
            if luma.std() < 3 or luma.mean() < 4 or luma.mean() > 251:
                return "blank or clipped frame"
        for subject in j["focus"]:
            name, key = subject.split(".")
            pos = meta[name][key]
            for x, y, d in pos if key == "eyes" else [pos]:
                if not (0.025 < x < 0.975 and 0.03 < y < 0.95 and d > 0):
                    return subject + " outside safe frame"
        return None
    except (OSError, ValueError, TypeError, KeyError):
        return "missing or damaged render"


def grade(im):
    w, h = im.size
    im = ImageEnhance.Color(im).enhance(1.07)
    highlights = im.point([max(0, int((k - 159) * 1.65)) for k in range(256)] * 3)
    small = highlights.resize((max(w // 4, 1), max(h // 4, 1)))
    bloom = small.filter(ImageFilter.GaussianBlur(w * 0.008)).resize(
        im.size, Image.Resampling.BICUBIC
    )
    im = ImageChops.screen(im, bloom)
    return ImageChops.multiply(im, vignette(w, h))


@lru_cache(maxsize=2)
def vignette(w, h):
    x = np.linspace(-1, 1, w)
    y = np.linspace(-1, 1, h)[:, None]
    v = np.clip(1 - 0.095 * (x * x + y * y) ** 1.38, 0, 1)
    return Image.fromarray(np.uint8(v * 255)).convert("RGB")


def drizzle(im, t, seed, amount):
    if not amount:
        return
    rng = random.Random(seed)
    w, h = im.size
    layer = Image.new("RGBA", im.size)
    dr = ImageDraw.Draw(layer)
    for _ in range(round(188 * amount)):
        speed = rng.uniform(0.7, 1.84)
        y = ((rng.random() + t * speed) % 1.1 - 0.05) * h
        x = ((rng.random() - t * speed * 0.34) % 1.1 - 0.05) * w
        size = speed * rng.uniform(0.008, 0.022) * h
        dr.line(
            (x, y, x - size * 0.19, y + size),
            fill=(172, 214, 255, rng.randrange(15, 65)),
            width=max(1, round(w / 720)),
        )
    for _ in range(45):
        x = rng.random() * w
        y = rng.uniform(0.718, 0.98) * h
        age = (t * 2.4 + rng.random()) % 1
        r = w * 0.025 * age
        dr.ellipse(
            (x - r, y - r * 0.14, x + r, y + r * 0.14), outline=(173, 222, 255, int(62 * (1 - age)))
        )
    im.paste(layer, (0, 0), layer)


def typeface(path):
    if path:
        return str(Path(path).resolve(strict=True))
    if shutil.which("fc-match"):
        return subprocess.check_output(
            ["fc-match", "-f", "%{file}", "Poppins:style=Bold"], text=True
        )
    for f in [
        "DejaVuSans-Bold.ttf",
        "arialbd.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]:
        try:
            ImageFont.truetype(f, 12)
            return f
        except OSError:
            continue
    raise ValueError("Specify a bold TTF using --font")


@lru_cache(maxsize=128)
def font(path, size):
    return ImageFont.truetype(path, max(6, size))


def label(draw, path, w, txt, y, scale, fill, stroke=0.005, limit=0.86):
    size = round(w * scale)
    while size > 6 and draw.textlength(txt, font=font(path, size)) > w * limit:
        size -= 1
    f = font(path, size)
    outline = max(1, int(w * stroke))
    bbox = draw.textbbox((w * 0.5, y), txt, font=f, anchor="mm", stroke_width=outline)
    require(bbox[0] > 0.025 * w and bbox[2] < 0.975 * w, "Text outside margins: " + txt)
    draw.text(
        (w * 0.5, y + outline),
        txt,
        font=f,
        anchor="mm",
        fill="#081229",
        stroke_width=outline,
        stroke_fill="#081229",
    )
    draw.text(
        (w * 0.5, y),
        txt,
        font=f,
        anchor="mm",
        fill=fill,
        stroke_width=outline,
        stroke_fill="#10172B",
    )
    return bbox


def captions(im, t, idx, path):
    p = t.data
    w, h = im.size
    draw = ImageDraw.Draw(im)
    st = p["studio"]
    if idx < st.get("title_frames", 0):
        label(draw, path, w, p["title"].upper(), h * 0.213, 0.094, "#FFF7E0", 0.008)
        label(draw, path, w, "  +  ".join(p["cast"]).upper(), h * 0.16, 0.036, "#FFC865", 0.004)
    boxes = []
    for c in t.cues:
        if c["kind"] not in SPEECH or not c["first"] <= idx < c["stop"]:
            continue
        lines = wrap(c["text"])
        y = h * c.get("baseline", 0.848) - (len(lines) - 1) * w * 0.067
        delta = min(1, (idx - c["first"]) / max(1, t.fps * 0.08))
        y += w * 0.014 * (1 - delta) ** 2
        col = st["actors"][c["who"]]["led"]
        boxes.append(label(draw, path, w, c["who"].upper(), y - w * 0.069, 0.036, "#" + col, 0.005))
        for i, txt in enumerate(lines):
            boxes.append(label(draw, path, w, txt, y + i * w * 0.067, 0.058, "#FFFFFF", 0.006))
    for b in boxes:
        require(b[1] > 0.04 * h and b[3] < 0.94 * h, "Caption outside safe area")
    return boxes


def process(raw, clean, i, dn):
    path = f"{i:06d}.png"
    with Image.open(raw / path) as frame:
        rgb = frame.convert("RGB")
    out = grade(dn(rgb))
    out.save(clean / path, compress_level=1)


def export(t, out, step, path, subs=True):
    dst = out / "film.mp4"
    require(not dst.exists(), "Choose a new output directory")
    w, h = t.data["size"]
    fps = t.fps
    st = t.data["studio"]
    commands = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{w}x{h}",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-i",
        str(out / "mix.wav"),
        "-af",
        f"loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,asetpts=N/SR/TB,apad,atrim=end_sample={round(t.total * 48000 / fps)}",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-threads",
        "4",
        "-crf",
        "16",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(out / "encoding.mp4"),
    ]
    overlap = set()
    with subprocess.Popen(commands, stdin=subprocess.PIPE) as proc:
        try:
            for shot in t.data["shots"]:
                for f in range(shot["frames"]):
                    i = t.offsets[shot["id"]] + f
                    if f % step == 0:
                        key = f"{i:06d}"
                        with Image.open(out / "clean" / (key + ".png")) as frame:
                            base = frame.convert("RGB")
                        points = json.loads((out / "raw" / (key + ".json")).read_text())
                    im = base.copy()
                    drizzle(im, i / fps, st["seed"], st.get("rain", 0))
                    boxes = captions(im, t, i, path) if subs else []
                    for subject in shot["stage"].get("focus", []):
                        name, part = subject.split(".")
                        pts = points[name][part]
                        for x, y, _ in pts if part == "eyes" else [pts]:
                            if any(x1 < x * w < x2 and y1 < y * h < y2 for x1, y1, x2, y2 in boxes):
                                overlap.add(shot["id"] + " " + subject)
                    if i >= t.total - st.get("fade", 0):
                        im = Image.blend(
                            Image.new("RGB", im.size, "#080F24"),
                            im,
                            (t.total - 1 - i) / max(1, st["fade"]),
                        )
                    proc.stdin.write(im.tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait() == 0, "Encoder failed")
    qc = measure(out / "encoding.mp4", t.data)
    qc["review"].extend("Check caption overlap " + s for s in sorted(overlap))
    require(abs(qc["duration_error_frames"]) < 0.55, "Duration error")
    require(qc["audio"] and qc["audio"]["integrated_lufs"] is not None, "Audio missing")
    (out / "encoding.mp4").rename(dst)
    qc["file"] = dst.name
    return qc
