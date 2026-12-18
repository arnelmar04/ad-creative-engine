#!/usr/bin/env python3
"""Sync audit: every scene trigger and every sound effect against the onset of the spoken word it belongs to, on the final timeline.
usage: python3 scripts/sync_audit.py <project>      (reads output/<p>/timing/timing.json, sfx.json and projects/<p>/project.json)
A trigger is on time when it falls from 0.15 s before to 0.10 s after its word."""
import json, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
p = sys.argv[1]
cfg = json.loads((ROOT / "projects" / p / "project.json").read_text())
tm = json.loads((ROOT / "output" / p / "timing" / "timing.json").read_text())
sf = json.loads((ROOT / "output" / p / "timing" / "sfx.json").read_text())
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
words = {l["line"]: l["words"] for l in tm["lines"]}
allw = [(l["line"], w) for l in tm["lines"] for w in l["words"]]
LO, HI = -0.15, 0.10
def wt(spec):
    ws = words[spec["line"]]
    if spec.get("word") is None:
        return ws[0]["w"], ws[0]["t"]
    m = [w for w in ws if spec["word"].lower() in norm(w["w"])][spec.get("nth", 0)]
    return m["w"], m["t"]
rows, bad = [], 0
def flag(d):
    return "FIX" if d > HI + 1e-6 or d < LO - 1e-6 else "ok"
for sc in cfg["scenes"]:
    specs = [("start", sc["start"])] + sorted((sc.get("triggers") or {}).items())
    for k, v in specs:
        for i, s in enumerate(v if isinstance(v, list) else [v]):
            w, t = wt(s); tt = t + s.get("offset", 0.0); d = tt - t
            rows.append(("graphic", sc["id"], sc["type"] + ":" + k + (str(i + 1) if isinstance(v, list) else ""), s["line"], w, t, tt, d))
trig_times = {r[1]: [(r[2], r[6]) for r in rows if r[1] == r[1] and r[0] == "graphic" and r[1] == r[1]] for r in rows}
for e in sf["events"]:
    sid = e["label"].split(":")[0]; t = e["t"]
    near = min(allw, key=lambda lw: abs(lw[1]["t"] - t))
    # the word it belongs to: the trigger of that scene closest in time
    cand = [r for r in rows if r[0] == "graphic" and r[1] == sid]
    best = min(cand, key=lambda r: abs(r[6] - t)) if cand else None
    w = best[4] if best else near[1]["w"]; wtime = best[5] if best else near[1]["t"]
    rows.append(("sfx", sid, e["label"] + " (" + e["kind"] + ")", best[3] if best else near[0], w, wtime, t, t - wtime))
print(f"{'kind':8}{'scene':6}{'item':44}{'line':>4} {'word':14}{'word t':>8}{'trigger':>9}{'diff':>8}  verdict")
for r in rows:
    v = flag(r[7]); bad += v == "FIX"
    print(f"{r[0]:8}{r[1]:6}{r[2][:43]:44}{r[3]:>4} {r[4][:13]:14}{r[5]:8.3f}{r[6]:9.3f}{r[7]:+8.3f}  {v}")
print("to fix:", bad)
