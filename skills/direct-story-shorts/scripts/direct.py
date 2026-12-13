"""Compile frame-accurate shot instructions, voice cues, subtitles and review notes."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import textwrap

SPEECH = {"vo", "dialogue"}
KINDS = SPEECH | {"fx", "ambience", "music"}


@dataclass
class Timeline:
    data: dict
    fps: int
    total: int
    offsets: dict
    cues: list
    states: list
    warnings: list


def require(ok, message):
    if not ok:
        raise ValueError(message)


def valid_id(key):
    return (isinstance(key, str)
            and re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,48}", key)
            and not re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", key, re.I))


def fields(item, names, at):
    require(isinstance(item, dict), f"{at} must be an object")
    for key in names.split():
        require(isinstance(item.get(key), str) and item[key].strip(), f"{at} missing {key}")


def simple_map(obj):
    return isinstance(obj, dict) and all(k.strip() and type(v) in (str, int, bool)
                                          for k, v in obj.items())


def wrap(text):
    return textwrap.wrap(text, width=32, break_long_words=False, break_on_hyphens=False)


def validate(p):
    fields(p, "title style question", "project")
    fps = p.get("fps")
    require(type(fps) is int and 12 <= fps <= 60, "fps must be an integer 12..60")
    size = p.get("size")
    require(isinstance(size, list) and len(size) == 2 and
            all(type(v) is int and 64 <= v <= 8192 and v % 2 == 0 for v in size),
            "size must be [even width, even height]")
    props = p.get("props", {})
    require(isinstance(props, dict) and all(k.strip() and isinstance(v, str) and v.strip()
                                           for k, v in props.items()), "Invalid props")
    cast = p.get("cast")
    require(isinstance(cast, dict), "cast must be an object")
    voices = []
    for name, card in cast.items():
        require(name.strip(), "Empty character name")
        fields(card, "look direction", name)
        if card.get("voice") is not None:
            require(valid_id(card["voice"]), f"{name} invalid voice")
            voices.append(card["voice"])
    warn = [f"Shared voice {v}: confirm intentional casting" for v,n in Counter(voices).items() if n > 1]
    require(simple_map(p.get("initial")), "initial must map names to strings, integers or booleans")
    state = p["initial"].copy()
    shots = p.get("shots")
    require(isinstance(shots, list) and shots, "Provide shots")
    offsets, by_id, states, plants = {}, {}, [], {}
    total = 0
    for i, shot in enumerate(shots):
        fields(shot, "id camera action check", f"shot {i+1}")
        sid = shot["id"]
        require(valid_id(sid) and sid.lower() not in {s.lower() for s in offsets}, f"Invalid/duplicate shot {sid}")
        require(type(shot.get("frames")) is int and shot["frames"] > 0, f"{sid} invalid frames")
        for k in ["cast", "plant", "pay"]:
            val = shot.get(k, [])
            require(isinstance(val, list) and all(isinstance(x, str) and x.strip() for x in val)
                    and len(val) == len(set(val)), f"{sid} invalid {k}")
        require(set(shot.get("cast", [])) <= cast.keys(), f"{sid} unknown character")
        for k in ["need", "set"]:
            require(simple_map(shot.get(k, {})), f"{sid} invalid {k}")
            require(shot.get(k, {}).keys() <= state.keys(), f"{sid} undeclared state in {k}")
        for key, value in shot.get("need", {}).items():
            require(type(value) is type(state[key]) and value == state[key],
                    f"{sid} needs {key}={value!r}, found {state[key]!r}")
        for key, value in shot.get("set", {}).items():
            require(type(state[key]) is type(value), f"{sid} changed type of {key}")
        for key in shot.get("pay", []):
            require(key in plants, f"{sid} payoff without open setup: {key}")
            del plants[key]
        for key in shot.get("plant", []):
            require(key not in plants, f"{sid} already open: {key}")
            plants[key] = sid
        before = state.copy()
        state.update(shot.get("set", {}))
        states.append({"shot": sid, "in": before, "out": state.copy()})
        offsets[sid], by_id[sid] = total, shot
        total += shot["frames"]
    warn += [f"{sid} unresolved setup: {key}" for key,sid in plants.items()]
    cues, ids = [], set()
    require(isinstance(p.get("cues"), list), "cues must be a list, [] for silent video")
    for cue in p["cues"]:
        fields(cue, "id shot kind description", "cue")
        key, sid, kind = cue["id"], cue["shot"], cue["kind"]
        require(valid_id(key) and key.lower() not in ids, f"Invalid/duplicate cue {key}")
        ids.add(key.lower())
        require(kind in KINDS and sid in offsets, f"{key} invalid kind or shot")
        a, b = cue.get("start"), cue.get("end")
        require(type(a) is int and type(b) is int and 0 <= a < b and a < by_id[sid]["frames"]
                and offsets[sid]+b <= total, f"{key} invalid cue window")
        db = cue.get("db")
        require(type(db) in (float, int) and -96 <= db <= 12, f"{key} invalid gain db")
        if kind in SPEECH:
            fields(cue, "who text", key)
            who, line = cue["who"], cue["text"]
            require(who in cast and cast[who].get("voice"), f"{key} unknown or silent voice {who}")
            require(not re.search(r"[<>{}\\\r\n]", line), f"{key} use plain text")
            if kind == "dialogue" and who not in by_id[sid].get("cast", []):
                warn.append(f"{key} confirm offscreen dialogue")
            sec = (b-a)/fps
            cps = len(line)/sec
            lines = wrap(line)
            require(len(lines)<=2 and max(map(len,lines))<=32, f"{key} split caption into smaller cues")
            if sec < .8 or cps > 17:
                warn.append(f"{key} caption {cps:.1f} chars/s, {sec:.2f}s")
            if len(line.split())*60/sec > 195:
                warn.append(f"{key} read aloud and check pace")
            if b > by_id[sid]["frames"]:
                warn.append(f"{key} check cross-cut sync")
        else:
            require("text" not in cue and "who" not in cue, f"{key} non-speech cue has speaker or text")
        cues.append(dict(cue, first=offsets[sid]+a, stop=offsets[sid]+b))
    cues.sort(key=lambda c:c["first"])
    last = 0
    for c in cues:
        if c["kind"] in SPEECH:
            require(c["first"] >= last, f"{c['id']} overlapping speakers on single caption track")
            last = c["stop"]
    return Timeline(p, fps, total, offsets, cues, states, warn)


def read(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))


def stamp(frame, fps):
    ms = (frame*1000+fps//2)//fps
    sec, ms = divmod(ms, 1000)
    minute, sec = divmod(sec, 60)
    hour, minute = divmod(minute, 60)
    return f"{hour:02}:{minute:02}:{sec:02},{ms:03}"


def compact(obj):
    return json.dumps(obj, ensure_ascii=False)


def save(t, out):
    out.mkdir(parents=True, exist_ok=True)
    p, cast, fps = t.data, t.data["cast"], t.fps
    page = [f"# {p['title']}", p["question"], f"{p['size'][0]} × {p['size'][1]} · {fps} fps · {t.total/fps:.3f} s",
            "## Perlu ditinjau", "\n".join("- "+w for w in t.warnings) or "Tidak ada peringatan struktur. Tinjau hasil render."]
    if p.get("props"):
        page += ["## Properti", "\n".join(f"- {k} — {v}" for k,v in p["props"].items())]
    for shot, state in zip(p["shots"], t.states):
        sid = shot["id"]
        a = t.offsets[sid]
        b = a + shot["frames"]
        page += [f"## {sid} · {stamp(a,fps)} → {stamp(b,fps)} · {shot['frames']} frame",
                 p["style"], "\n".join(f"- {k} — {cast[k]['look']}" for k in shot.get("cast", [])),
                 shot["camera"], shot["action"], "Awal · "+compact(state["in"]),
                 "Akhir · "+compact(state["out"]), "Cek · "+shot["check"],
                 "Tanam · "+compact(shot.get("plant", []))+" / Bayar · "+compact(shot.get("pay", []))]
        for c in t.cues:
            if c["first"] < b and c["stop"] > a:
                act = "ikuti rekaman bila mulut pembicara terlihat" if c["kind"]=="dialogue" else "tanpa gerak bibir"
                page.append(f"- {c['id']} · {c['kind']} · f{max(0,c['first']-a)}–{min(b,c['stop'])-a} · "
                            f"{c.get('who','')} {c.get('text','')} {c['description']}"+
                            (f" ({act})" if c["kind"] in SPEECH else ""))
    (out/"shots.md").write_text("\n\n".join(filter(None,page))+"\n", encoding="utf-8")
    srt = []
    with (out/"sound.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow("file,kind,frame_in,frame_out,start_s,duration_s,gain_db,speaker,voice,spoken,casting,performance".split(","))
        for c in t.cues:
            who = c.get("who","")
            voice = cast.get(who, {})
            row = [f"audio/{c['id']}.wav", c["kind"], c["first"], c["stop"], f"{c['first']/fps:.4f}",
                   f"{(c['stop']-c['first'])/fps:.4f}", c["db"], who, voice.get("voice",""), c.get("text",""),
                   voice.get("direction",""), c["description"]]
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row])
            if c["kind"] in SPEECH:
                srt.append(f"{len(srt)+1}\n{stamp(c['first'],fps)} --> {stamp(c['stop'],fps)}\n"+
                           "\n".join(wrap(c["text"]))+"\n")
    (out/"captions.srt").write_text("\n".join(srt), encoding="utf-8")
    (out/"timeline.json").write_text(json.dumps({"fps":fps, "frames":t.total, "offsets":t.offsets,
        "states": t.states, "cues":t.cues, "warnings":t.warnings}, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    t = read(args.plan)
    if Path(args.plan).resolve() in [(args.out/x).resolve() for x in ("timeline.json","shots.md","sound.csv","captions.srt")]:
        raise ValueError("Use a separate output directory")
    save(t, args.out)
    print(f"{len(t.offsets)} shots / {len(t.cues)} cues / {t.total} frames / {t.total/t.fps:.3f}s")
    for w in t.warnings:
        print("REVIEW", w)
    return 2 if args.strict and t.warnings else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError) as e:
        sys.exit(f"Plan error: {e}")
