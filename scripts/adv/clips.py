"""check-clips: one clip per line, present, 9:16, has audio, and its Groq transcript matches the approved line."""
import difflib
import json
import sys
from pathlib import Path

from . import cfgmod, facetrack, groq, pace


def probe(p):
    j = json.loads(cfgmod.sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)]).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return dict(w=v["width"], h=v["height"], dur=float(j["format"]["duration"]), audio=any(s["codec_type"] == "audio" for s in j["streams"]))


def score(spoken_words, line):
    a = " ".join(cfgmod.norm(w["word"]) if isinstance(w, dict) else cfgmod.norm(w) for w in spoken_words)
    return difflib.SequenceMatcher(None, a, " ".join(cfgmod.norm(w) for w in line.split())).ratio()


def run(C, transcribe=True):
    P = C["paths"]; rows, bad = [], 0; measured = []
    pace.check_lines(C)
    for L in C["lines"]:
        p = P["clips"] / L["clip"]
        if not p.exists():
            rows.append((L["id"], L["clip"], "MISSING", "", "")); bad += 1; continue
        i = probe(p)
        res = []
        if (i["w"], i["h"]) != (720, 1280) and i["w"] * 16 != i["h"] * 9:
            res.append(f"not 9:16 ({i['w']}x{i['h']})")
        if not i["audio"]:
            res.append("no audio")
        sc = ""
        if transcribe:
            g = groq.transcribe(p, P["groq"] / f"{cfgmod.groq_key(L['clip'])}.json")
            s = score(g["words"], L["text"]); sc = f"{s:.2f}"
            if s < 0.85:
                res.append(f"transcript differs (ratio {s:.2f}): {g['text'].strip()!r}")
            if g["words"]:
                from .video import speech_bounds
                lead, trail = speech_bounds(p, i["dur"])
                measured.append((L["id"], len(g["words"]), max(trail - lead, 0.0)))
        bad += bool(res)
        rows.append((L["id"], L["clip"], "OK" if not res else "; ".join(res), f"{i['w']}x{i['h']} {i['dur']:.2f}s", sc))
    pace.check_measured(C, measured)
    print(f"\n{'line':>4}  {'clip':<44} {'size/dur':<18} {'match':>5}  status")
    for r in rows:
        print(f"{r[0]:>4}  {r[1][:44]:<44} {r[3]:<18} {r[4]:>5}  {r[2]}")
    names = [L["clip"] for L in C["lines"]]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        print("STOP: one clip used for two lines:", dup); bad += 1
    unused = sorted(x.name for x in P["clips"].glob("*.mp4") if x.name not in names)
    if unused:
        print("note: clips in the folder not used by any line (left alone):", ", ".join(unused))
    face_report(C)
    if bad:
        raise SystemExit(f"check-clips: {bad} problem(s). Fix them (or tell me which clip to use) before building.")
    print("check-clips: OK")


def face_report(C):
    """Measured face in every clip (scripts/adv/facetrack.py): numbers at the start, middle and end, the missed samples, the framing check, and one still per clip position
    (first, middle, last frame with the detected box and the top / chin lines) in .build/<project>/face-stills/ (not committed)."""
    tr = facetrack.track(C, cfgmod.ROOT / ".build" / C["name"] / "face-stills")
    print("\nface track (1080x1920 px, every 0.25 s plus the first and last frame; Haar box: top = brow, chin = chin):")
    print(f"{'line':>4}  {'file':<12} {'samples':>7} {'missed':>6}   {'start top/chin':>15} {'middle top/chin':>16} {'end top/chin':>14}")
    for e in tr:
        s = e["samples"]; g = lambda x: f"{x['top']:.0f}/{x['chin']:.0f}" if x else "none"
        print(f"{e['line']:>4}  {e['file']:<12} {len(s):>7} {len(e['missed']):>6}   {g(s[0]):>15} {g(s[len(s) // 2]):>16} {g(s[-1]):>14}")
        if e["missed"]:
            print(f"      NO FACE at t = {', '.join(str(t) for t in e['missed'])} s (written as null)")
    for r in facetrack.framing(C, tr):
        print(f"  framing line {r['line']}: {r['status']}" + (f"  measured {r['measured']} vs intro.head {r['config']}" if "measured" in r else ""))
    print(f"  stills: .build/{C['name']}/face-stills/line-N-first|middle|last.png")
    return tr
