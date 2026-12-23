#!/usr/bin/env python3
"""v4 Phase 1 report: collects every number (cuts, jumps, layout, face, screens, text sizes, audio) into review/v4-phase1-checks.json and review/v4-guesses.json."""
import json, subprocess
from pathlib import Path
import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent)); from plan import PLAN, PRJ_DIR, WORK, REVIEW, NAME
ROOT = Path(__file__).resolve().parents[3]; R = REVIEW; O = ROOT / ".build/v4"; P = WORK
ld = lambda f: json.loads(Path(f).read_text())
chk = ld(O / "chk-layout.json"); cuts = ld(R / "v4-cuts-table.json"); jump = ld(R / "v4-cutjump.json"); mix = ld(R / "v4-audio-mix-report.json"); facts = ld(P / "v4-facts.json"); rep = ld(R / "v4-cuts-report.json")
SRC = 51   # iOS body text 17 pt at 3x = 51 px font size in the 1170 px wide recording; footnote 13 pt = 39 px
scr = {"wide screens 875x598 (scenes 1, 2a, 2b, 4+5, 8)": 841, "scene 3 cascade/fan 600x410": 566, "scene 7 switcher centre 700x478": 680, "scene 7 switcher sides 470x321": 450, "scene 8 commits 530x362": 504, "scene 6 small screen 560x383": 524}
stext = {k: dict(scale=round(v / 1170, 3), body_text_px=round(SRC * v / 1170, 1), footnote_px=round(39 * v / 1170, 1), reaches_30=SRC * v / 1170 >= 30) for k, v in scr.items()}
minsz = dict(caption=96, title="92 / 96 / 104 / 80 (the 2b title is 80 by spec)", numbers=150, capsule_title=44, capsule_sub=32, kicker=30, number_labels=28, time_label=28, right_moment_label=26, tags=26, voice_label=24, portfolio=84)
guesses = [
 "Sheets A-H were not received: every layout comes from the text spec; this sheet is the first time you see it.",
 "Screen 'rises from behind the avatar's back': the 7% top squeeze is a perspective tilt (rotateX 20.6 deg to 0), the top y goes 1210 -> 330 as specified.",
 "Caption 'y 1262' is read as the TOP of the first line box (line step 104, two lines end at 1470, inside the safe bottom 1480). Read as the centre it covers the chin in 1327 of 1352 frames.",
 "Caption pill: 16 px side padding as specified, 96 px high (text box 104 px), radius 28.",
 "Scene 2a: the plan screen is up only ~1.0 s (it must leave before the Claude logo at 'Claude'); the screen rise (0.6 s) takes most of it.",
 "Scene 2b: the numbers can only be on screen ~0.45 s (clip 3 is 2.4 s long); 'Approved' follows on 'approve it' as specified.",
 "Scene 3: cascade screens appear one by one 0.15 s apart on the second 'and ... three agents'; the title leaves before them.",
 "Scene 4+5: agent-3 recording is shown from its frame 80 (before that the crop is empty) so the Top and Bottom rows are in view.",
 "Scene 6: the counter and the first kicker leave when the ring starts (the TOP tag and bracket would overlap them); the counter does not count up; tags leave on 'around'.",
 "Scene 7: toggle x = right edge 30 px inside the capsule (the spec formula would run past the safe right edge); capsule ring turns amber when its toggle is on.",
 "Scene 7 app switcher contents: centre = diff screen, left = plan, right = render screen (not specified); it comes up with a soft rise, no slide.",
 "Scene 7 timeline: spans 31.75-33.25 s so the 0.68 marker is exactly the word 'moment'; label shows the reel time; meme drops 200 px from the marker.",
 "Scene 8: commits screen 530x362 at x 410 (accepted by Arnel). Side screens at about 25 px text and the jump cuts as they are (accepted).",
 "Kickers are at y 270 (safe top); the content below them (screens of scenes 4+5 and 8, scene 6 counter, small screen, TOP bracket and tag, amber outline, scene 7 timeline) moved down 8 px. Those three wide screens are 590 px high (bottom stays at y 928) so the head never covers their key area.",
 "Silence cap 0.30 s: clip 5 ends 4 frames earlier (0.133 s, audio under -45 dB), clips 6 and 8 start 1 frame later (lead 0.027 s). Total 44.867 s.",
 "Logos keep the earlier 3D look, tilt -4 deg, no shine sweep or idle motion; pop in 0.8 -> 1, fade out.",
 "Approved tick and ring are amber #FFC440 ('gold').",
]
out = dict(total_s=facts["total_s"], frames=chk["numbers"]["frames"], layout_ok=chk["ok"], violation_frames=chk["violation_frames"], numbers=chk["numbers"], facts_on_cards=dict(clips=facts["clips"], overlaps=facts["overlaps"], face_px=facts["face_px"], length_s=facts["length"], loop=facts["loop"], loop_exact=facts["loop_exact"]),
  cuts=cuts["cuts"], cut_jumps=jump, clip_ends=dict((n, dict(mouth_open_at_end_pct=rep[n]["mouth_open_at_clip_end_pct"], tail_after_last_word_s=rep[n]["trim"]["tail_after_last_word_s"], file_ends_before_tail_by_s=rep[n]["trim"]["file_ends_before_tail_by_s"], note=rep[n]["mouth_note"])) for n in rep),
  screen_text=dict(note="text height = recording body text 17 pt (51 px at 1170 wide) x crop scale; footnote text 13 pt (39 px)", per_screen=stext), min_text_sizes_px=minsz, audio=dict(final=mix["final_mix"], limiter=mix["limiter"], sfx_vs_voice_peak_db=mix["sfx_peak_minus_voice_peak_db"], sfx_ok=mix["sfx_ok"], per_clip_gain=mix["voice"]["per_clip"]))
(R / "v4-phase1-checks.json").write_text(json.dumps(out, indent=1)); (R / "v4-guesses.json").write_text(json.dumps(guesses, indent=1)); print("written")
