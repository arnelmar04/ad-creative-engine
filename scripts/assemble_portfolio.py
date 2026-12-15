#!/usr/bin/env python3
"""Assemble the ai-ad-portfolio video (CLAUDE.md "assemble" flow).

    python3 scripts/assemble_portfolio.py analyze   # trims + word timing -> timing.json, card_timings.json
    python3 scripts/assemble_portfolio.py base      # trim, loudness-match and join the 7 clips -> scratch base mp4
    python3 scripts/assemble_portfolio.py compose   # key the HyperFrames overlay over the base -> final mp4

Groq word timings are cached in output/ai-ad-portfolio/timing/groq/<clip>.json (whisper-large-v3).
The approved script lives in briefs/ai-ad-portfolio.md and is never edited here.
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT / "assets" / "ai-ad-portfolio"
TIMING_DIR = ROOT / "output" / "ai-ad-portfolio" / "timing"
GROQ = TIMING_DIR / "groq"
TIMING = TIMING_DIR / "timing.json"
CARDS_JSON = ROOT / "scripts" / "card_timings.json"
WORK = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/claude-0/s/945749014771/scratchpad/asm")
FINAL = ROOT / "output" / "ai-ad-portfolio" / "final" / "ai-ad-portfolio-v1.mp4"

LEAD_KEEP = 0.05   # silence kept before the first word
TAIL_KEEP = 0.10   # silence kept after the last word (lead+tail = ~0.15 s between lines)
END_HOLD = 2.0     # seconds the end card holds after the last line
FPS = 30


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def approved_lines():
    txt = (ROOT / "briefs" / "ai-ad-portfolio.md").read_text()
    sec = txt.split("## Script", 1)[1].split("## End card", 1)[0]
    return [re.sub(r"^- \d+-\d+s:\s*", "", l).strip() for l in sec.splitlines() if re.match(r"^- \d+-\d+s:", l)]


def probe_duration(p):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)


def speech_bounds(p, dur):
    """Leading-silence end and trailing-silence start from energy (not from whisper, whose word ends overshoot)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "silencedetect=noise=-42dB:d=0.12", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    iv = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        iv.append([s, e])
    merged = []
    for s, e in iv:
        if merged and s - merged[-1][1] < 0.03:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    lead = merged[0][1] if merged and merged[0][0] < 0.03 else 0.0
    trail = merged[-1][0] if merged and merged[-1][1] > dur - 0.03 else dur
    return lead, trail


def analyze():
    lines = approved_lines()
    assert len(lines) == 7, lines
    clips = sorted((PROJ / "clips").glob("*.mp4"))
    info = {}
    for c in clips:
        key = c.name.split("_")[0]
        g = json.loads((GROQ / f"{key}.json").read_text())
        spoken = " ".join(norm(w["word"]) for w in g["words"])
        scores = [difflib.SequenceMatcher(None, spoken, " ".join(norm(w) for w in l.split())).ratio() for l in lines]
        line = max(range(7), key=lambda i: scores[i])
        info[line] = dict(file=c.name, key=key, text=g["text"].strip(), words=g["words"], score=scores[line])
    assert sorted(info) == list(range(7)), "clips did not map one-to-one to lines"

    report, tl, off = [], [], 0.0
    for i in range(7):
        c = info[i]
        p = PROJ / "clips" / c["file"]
        dur = probe_duration(p)
        lead, trail = speech_bounds(p, dur)
        tin, tout = max(0.0, lead - LEAD_KEEP), min(dur, trail + TAIL_KEEP)
        n = round((tout - tin) * FPS)          # whole frames, so the join never drifts
        if tin + n / FPS > dur:
            n -= 1
        tout = tin + n / FPS
        approved = lines[i]
        a_tok = [norm(w) for w in approved.split()]
        g_tok = [norm(w["word"]) for w in c["words"]]
        sm = difflib.SequenceMatcher(None, a_tok, g_tok)
        diffs = [(op, " ".join(a_tok[a1:a2]), " ".join(g_tok[b1:b2])) for op, a1, a2, b1, b2 in sm.get_opcodes() if op != "equal"]
        # align approved words to whisper start times (whisper word ENDS overshoot; starts are reliable)
        starts = [w["start"] for w in c["words"]]
        times = [None] * len(a_tok)
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            if op == "equal" or (a2 - a1 == b2 - b1):
                for k in range(a2 - a1):
                    times[a1 + k] = starts[b1 + k]
            else:
                t0 = starts[b1] if b1 < len(starts) else lead
                t1 = starts[b2] if b2 < len(starts) else trail
                for k in range(a2 - a1):
                    times[a1 + k] = t0 + (t1 - t0) * k / max(1, (a2 - a1))
        words = [dict(w=w, t=round(off + (t - tin), 3)) for w, t in zip(approved.split(), times)]
        item = dict(line=i + 1, file=c["file"], approved=approved, whisper=c["text"], clip_duration=round(dur, 3),
                    speech_start=round(lead, 3), speech_end=round(trail, 3), trim_in=round(tin, 3), trim_out=round(tout, 3),
                    offset=round(off, 3), length=round(tout - tin, 3), diffs=diffs, words=words)
        tl.append(item)
        off += tout - tin
    total_speech_end = tl[-1]["offset"] + tl[-1]["length"]
    out = dict(lead_keep=LEAD_KEEP, tail_keep=TAIL_KEEP, end_hold=END_HOLD, speech_end=round(total_speech_end, 3),
               total=round(total_speech_end + END_HOLD, 3), lines=tl)
    TIMING.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for it in tl:
        print(f"line {it['line']} {it['file'][:9]} trim {it['trim_in']}-{it['trim_out']} at {it['offset']} len {it['length']} diffs={it['diffs']}")
    print("speech end", out["speech_end"], "total", out["total"])
    retime(out)


def word_t(line, key, nth=0, after=None):
    """Start time of the nth approved word matching key (substring, case-insensitive)."""
    hits = [w for w in line["words"] if key.lower() in norm(w["w"])]
    return hits[nth]["t"]


def retime(tm):
    L = {x["line"]: x for x in tm["lines"]}
    cards = json.loads(CARDS_JSON.read_text())
    byid = {c["id"]: c for c in cards["cards"]}

    def beat(card, rel):
        return round(max(0.0, rel), 2)

    # card windows: each card starts with its line's first word and ends where the next line starts
    spec = {"c1": 2, "c2": 3, "c3": 4, "c4": 5, "c5": 6}
    for cid, ln in spec.items():
        start = L[ln]["words"][0]["t"]
        end = L[ln + 1]["words"][0]["t"] if ln < 7 else tm["total"]
        c = byid[cid]
        c["start"], c["end"] = round(start, 2), round(end, 2)
    # end card: appears at "Got" in the last line, holds END_HOLD s after the line
    c6 = byid["c6"]
    c6["start"] = round(word_t(L[7], "got"), 2)
    c6["end"] = round(tm["total"], 2)
    cards["total_duration_s"] = round(tm["total"], 2)

    def rel(cid, ln, key, nth=0, dx=0.0):
        return beat(cid, word_t(L[ln], key, nth) + dx - byid[cid]["start"])

    b = byid["c1"]["beats"]
    b.update(chip_product=rel("c1", 2, "product", 0), chip_website=rel("c1", 2, "website"),
             chip_image=rel("c1", 2, "product", 1), chip_audience=rel("c1", 2, "who"))
    b = byid["c2"]["beats"]
    b.update(tile=rel("c2", 3, "claude"), chat_in=rel("c2", 3, "in", 0, 0.0),
             hooks=rel("c2", 3, "multiple"), scripts=rel("c2", 3, "scripts"), shots=rel("c2", 3, "prompt"))
    b["chat_in"] = round(b["tile"] + 0.45, 2)
    b["type_start"] = round(b["chat_in"] + 0.3, 2)
    b["type_end"] = round(max(b["type_start"] + 1.0, b["hooks"] - 0.05), 2)
    b["count_s"] = 0.9
    b = byid["c3"]["beats"]
    b.update(s1=0.55, s2=0.7, s3=0.85, pick=rel("c3", 4, "pick", 0, -0.05),
             clips=rel("c3", 4, "clips"), voiceover=rel("c3", 4, "voiceover"), images=rel("c3", 4, "visuals"))
    b["check"] = round(max(rel("c3", 4, "strongest", 0, 0.1), b["pick"] + 0.75), 2)
    b["label"] = round(b["check"] + 0.3, 2)
    b = byid["c4"]["beats"]
    b.update(folder=rel("c4", 5, "paste", 0, -0.1), f1=rel("c4", 5, "asset"), f2=rel("c4", 5, "one", 0), f3=rel("c4", 5, "folder"),
             chat_in=rel("c4", 5, "and", 0), type_start=rel("c4", 5, "type"), swap=rel("c4", 5, "claude", 0, -0.05))
    b["chat_in"] = round(max(b["f3"] + 0.3, b["chat_in"]), 2)
    b["type_start"] = round(max(b["chat_in"] + 0.35, b["type_start"]), 2)
    b["type_end"] = round(rel("c4", 5, "command", 0, 0.45), 2)
    b["swap"] = round(max(b["type_end"] + 0.3, rel("c4", 5, "claude") - 0.45), 2)
    b["finished"] = round(b["swap"] + 0.25, 2)
    b["captions"] = round(b["finished"] + 0.3, 2)
    b["cuts"] = round(b["captions"] + 0.22, 2)
    b["sound"] = round(b["cuts"] + 0.22, 2)
    b["real_product"] = round(b["sound"] + 0.22, 2)
    b = byid["c5"]["beats"]
    b.update(claude=rel("c5", 6, "claude"), mcp=rel("c5", 6, "mcp"), ffmpeg=rel("c5", 6, "ffmpeg"),
             hyperframes=rel("c5", 6, "hyperframes", 0, -0.1), groq=rel("c5", 6, "groq", 0, -0.2))
    # captions from the aligned approved words (inside x 65-888, one line, below the cards, above his face)
    cap = []
    for ln in range(1, 8):
        ws = L[ln]["words"]
        groups, cur = [], []
        for w in ws:
            cur.append(w)
            if len(cur) >= 3 or re.search(r"[.?!,]$", w["w"]):
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        # merge a lone trailing word into the previous group
        if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) < 3:
            groups[-2] += groups.pop()
        line_end = L[ln]["offset"] + L[ln]["length"] - TAIL_KEEP + 0.05
        for gi, g in enumerate(groups):
            gend = groups[gi + 1][0]["t"] if gi + 1 < len(groups) else line_end
            cap.append(dict(start=g[0]["t"], end=round(gend, 3), words=[dict(w=x["w"], t=x["t"]) for x in g]))
    cards["captions"] = cap
    cards["_note"] = ("Timings re-derived from the real voice (Groq whisper-large-v3 word starts) by "
                      "scripts/assemble_portfolio.py analyze. Beats are seconds RELATIVE to the card start. "
                      "Edit then run: python3 scripts/build_cards.py")
    CARDS_JSON.write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
    for c in cards["cards"]:
        print(c["id"], c["start"], c["end"], round(c["end"] - c["start"], 2), c["beats"])


def loudnorm_filter(path, i_target=-14.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"loudnorm=I={i_target}:TP=-1.5:LRA=11:print_format=json",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):])
    return (f"loudnorm=I={i_target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def base():
    tm = json.loads(TIMING.read_text())
    WORK.mkdir(parents=True, exist_ok=True)
    inputs, vparts, aparts = [], [], []
    for k, it in enumerate(tm["lines"]):
        src = PROJ / "clips" / it["file"]
        n = round(it["length"] * FPS)
        tmp = WORK / f"line{it['line']}_trim.wav"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / FPS:.6f}", "-i", str(src),
            "-vn", "-ac", "2", "-ar", "48000", str(tmp)])
        af = loudnorm_filter(tmp)
        inputs += ["-ss", str(it["trim_in"]), "-t", f"{n / FPS:.6f}", "-i", str(src)]
        extra = round(tm["end_hold"] * FPS) if it["line"] == 7 else 0
        v = (f"[{k}:v]setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps={FPS},setsar=1,format=yuv420p,"
             f"trim=end_frame={n},setpts=PTS-STARTPTS")
        if extra:  # hold the final frame for the end card
            v += f",tpad=stop_mode=clone:stop_duration={extra / FPS:.6f}"
        vparts.append(v + f"[v{k}]")
        dur_a = (n + extra) / FPS
        aparts.append(f"[{k}:a]asetpts=PTS-STARTPTS,{af},aresample=48000,apad=whole_dur={dur_a:.6f},atrim=end={dur_a:.6f},"
                      f"asetpts=PTS-STARTPTS[a{k}]")
    cat = "".join(f"[v{k}][a{k}]" for k in range(7)) + "concat=n=7:v=1:a=1[v][a]"
    graph = ";".join(vparts + aparts + [cat])
    sh(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", graph, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(WORK / "base.mp4")])
    print("base duration", probe_duration(WORK / "base.mp4"), "expected", tm["total"])


def compose():
    overlay = ROOT / "output" / "cards" / "cards-overlay.mp4"
    graph = ("[1:v]colorkey=0x00FE00:0.07:0.0,format=yuva420p,"
             "alphaextract,erosion,erosion,format=gray[m];"
             "[1:v]format=yuv420p[ov];[ov][m]alphamerge[ova];"
             "[0:v][ova]overlay=0:0:format=auto,format=yuv420p[v]")
    FINAL.parent.mkdir(parents=True, exist_ok=True)
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(WORK / "base.mp4"), "-i", str(overlay), "-filter_complex", graph,
        "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(FINAL)])
    print("wrote", FINAL, probe_duration(FINAL))


if __name__ == "__main__":
    {"analyze": analyze, "base": base, "compose": compose}[sys.argv[1]]()
