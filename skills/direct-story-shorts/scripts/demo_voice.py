"""Fetch a pinned non-commercial demo voice. No script, recording or prompt is sent."""

import argparse
import hashlib
from pathlib import Path
import tempfile
from urllib.request import urlopen
import shutil

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/id/id_ID/news_tts/medium/"
FILES = {
    "id_ID-news_tts-medium.onnx": "8c57c071ceef15308b56d7a6860b096d4c85d18195ad62fb118bfa7e7e48163f",
    "id_ID-news_tts-medium.onnx.json": "aaf5db003f2cfcd478340b52abe7cdea2f68dbdfe503c677f03470fa4f90b8fd",
}


def install(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = folder / name
        if not path.exists():
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                dest = Path(tmp) / name
                with urlopen(BASE + name, timeout=100) as stream, dest.open("wb") as out:
                    shutil.copyfileobj(stream, out)
                if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
                    raise ValueError("Unexpected model checksum. Review the model card.")
                dest.rename(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Existing file differs. Choose an empty directory: {name}")
        print("Verified", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print("news_tts / data_indsp_news_tts | CC BY-NC-SA 4.0 dataset | noncommercial demo")
    print(BASE + "MODEL_CARD")
    install(args.out)
