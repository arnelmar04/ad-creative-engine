#!/usr/bin/env python3
"""Real facts for the scene 7 glass card (never typed by hand). Reads: clip count from review/avatar-intake-report.json, overlap frames and face px from the layout check
(.build/firstcut/chk-layout.json), length from review/timeline.json. Writes projects/creator-reel-sample/facts.json. If a number is missing it stops.
usage: firstcut_facts.py [--verify]   (--verify: stop if facts.json differs from what the latest check says)"""
import json, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; P = ROOT / "projects/creator-reel-sample"; R = P / "review"
def need(path):
    if not Path(path).exists(): sys.exit(f"STOP: {path} is missing, so a number for the glass card is not available")
    return json.loads(Path(path).read_text())
intake = need(R / "avatar-intake-report.json"); chk = need(ROOT / ".build/firstcut/chk-layout.json"); tl = need(R / "timeline.json")
clips = sum(1 for k in intake if k.isdigit())
ph1 = need(R / "firstcut-phase1-checks.json")
mo = subprocess.run([sys.executable, str(ROOT / "scripts/creator_reel/check.py"), "motion", str(ROOT / ".build/firstcut/measure/layout.json")], capture_output=True, text=True, env=dict(os.environ, FIRSTCUT="1")).stdout
facts = dict(margin=chk["violation_frames"]["margin"], motion="pass" if json.loads(mo)["ok"] else "FAIL", loop="%.1f" % (json.loads((R / "final-render-loop.json").read_text())["loop_full_frame_mean_abs_diff"] if (R / "final-render-loop.json").exists() else ph1["loop_last_frame_clip9_vs_first_frame_clip1"]["full_frame_mean_abs_diff"]), clips=clips, overlaps=chk["violation_frames"]["overlap"], face_px=chk["numbers"]["face_covered_px_max"], length="%.1f" % tl["total_s"], total_s=tl["total_s"],
             sources=dict(margin="layout check, violation_frames.margin (this reel)", motion="check.py motion on this reel", loop="review/firstcut-phase1-checks.json full_frame_mean_abs_diff (this reel, last frame vs first frame)", clips="review/avatar-intake-report.json (numbered clips)", overlaps="layout check, violation_frames.overlap", face_px="layout check, numbers.face_covered_px_max", length="review/timeline.json total_s"))
f = P / "facts.json"
if "--verify" in sys.argv:
    old = json.loads(f.read_text()) if f.exists() else {}
    if any(old.get(k) != facts[k] for k in ("margin", "motion", "loop", "clips", "overlaps", "face_px", "length")): sys.exit(f"STOP: facts.json {old} does not match the latest check {facts}")
    print("facts verified", {k: facts[k] for k in ("margin", "motion", "loop", "clips", "overlaps", "face_px", "length")})
else:
    f.write_text(json.dumps(facts, indent=1)); print(facts)
