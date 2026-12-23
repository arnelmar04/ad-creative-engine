#!/usr/bin/env python3
"""Real facts for the scene 7 glass card (never typed by hand). Reads: clip count from review/avatar-intake-report.json, overlap frames and face px from the layout check
(.build/firstcut/chk-layout.json), length from review/timeline.json. Writes projects/creator-reel-sample/facts.json. If a number is missing it stops.
usage: firstcut_facts.py [--verify]   (--verify: stop if facts.json differs from what the latest check says)"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "projects/creator-reel-sample"; R = P / "review"
def need(path):
    if not Path(path).exists(): sys.exit(f"STOP: {path} is missing, so a number for the glass card is not available")
    return json.loads(Path(path).read_text())
intake = need(R / "avatar-intake-report.json"); chk = need(ROOT / ".build/firstcut/chk-layout.json"); tl = need(R / "timeline.json")
clips = sum(1 for k in intake if k.isdigit())
facts = dict(clips=clips, overlaps=chk["violation_frames"]["overlap"], face_px=chk["numbers"]["face_covered_px_max"], length="%.1f" % tl["total_s"], total_s=tl["total_s"],
             sources=dict(clips="review/avatar-intake-report.json (numbered clips)", overlaps="layout check, violation_frames.overlap", face_px="layout check, numbers.face_covered_px_max", length="review/timeline.json total_s"))
f = P / "facts.json"
if "--verify" in sys.argv:
    old = json.loads(f.read_text()) if f.exists() else {}
    if any(old.get(k) != facts[k] for k in ("clips", "overlaps", "face_px", "length")): sys.exit(f"STOP: facts.json {old} does not match the latest check {facts}")
    print("facts verified", {k: facts[k] for k in ("clips", "overlaps", "face_px", "length")})
else:
    f.write_text(json.dumps(facts, indent=1)); print(facts)
