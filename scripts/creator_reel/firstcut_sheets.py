#!/usr/bin/env python3
"""Phase 1 sheets and numbers for the first cut: timeline.png, scenes-sheet.png (all scene stills with the real avatar), scene9-stills.png, firstcut-checks.json."""
import json, subprocess, os, sys
from pathlib import Path
import numpy as np, cv2
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[2]; O = ROOT / ".build/firstcut"; R = ROOT / "projects/creator-reel-sample/review"; P = ROOT / "projects/creator-reel-sample"
sys.path.insert(0, str(ROOT / "scripts/creator_reel")); import firstcut_stills as FS
T = json.loads((R / "timeline.json").read_text()); stl = json.loads((P / "firstcut.json").read_text())["stl"]
# ---- timeline.png
fig, ax = plt.subplots(figsize=(22, 11), facecolor="#14161a"); ax.set_facecolor("#1b1e23")
rows = []
def bar(name, a, b, col): rows.append((name, a, b, col))
for c in T["clips"]: bar(f'clip {c["clip"]}' + (f' (x{c["speed"]})' if c["speed"] != 1 else ""), c["start"], c["end"], "#3b6ea5")
bar("title: Every line I say", stl["titles"]["hook"]["in"], stl["titles"]["hook"]["out"], "#d4a72c"); bar("reel card", stl["reel"]["in"], stl["reel"]["out"], "#2ca58d")
bar("plan card + label", stl["plan"]["in"], stl["plan"]["out"], "#2ca58d"); bar("GitHub + Claude logos", stl["logos"]["github"]["in"], stl["logos"]["claude"]["out"], "#8e5bd4"); bar("result card + label", stl["result"]["in"], stl["result"]["out"], "#2ca58d")
bar("row of three (scene 3)", stl["row"]["in"], stl["row"]["out"], "#2ca58d")
for i, s in enumerate(stl["row"]["shuffles"]): bar(f"  zoom {i + 1}", s["grow"], s["shrink"], "#7fd6c2")
bar("title: Here are three rules", stl["titles"]["rules"]["in"], stl["titles"]["rules"]["out"], "#d4a72c"); bar("big agent 3 + '1 Real screens'", stl["solo"]["in"], stl["solo"]["out"], "#2ca58d")
bar("row (scene 6) + '2 A few at a time'", stl["row6"]["in"], stl["row6"]["out"], "#2ca58d"); bar("meme", stl["meme"]["in"], stl["meme"]["out"], "#8e5bd4")
bar("row of three (scene 8)", stl["row8"]["in"], stl["row8"]["out"], "#2ca58d")
for i, s in enumerate(stl["row8"]["shuffles"]): bar(f"  zoom {['My repo', 'Change a line', 'The new cut'][i]}", s["grow"], s["shrink"], "#7fd6c2")
bar("title: Want ads like this?", stl["titles"]["want"]["in"], stl["titles"]["want"]["out"], "#d4a72c")
bar("Gmail logo (waiting for file)", stl["logos"]["gmail"]["in"], stl["logos"]["gmail"]["out"], "#555"); bar("WhatsApp logo (waiting for file)", stl["logos"]["whatsapp"]["in"], stl["logos"]["whatsapp"]["out"], "#555")
bar("Portfolio box + cursor", stl["titles"]["portfolio"]["in"], stl["titles"]["portfolio"]["out"], "#e0e0e0")
bar("captions (1-3 words)", 0, T["total_s"], "#555")
for i, (nm, a, b, col) in enumerate(rows):
    ax.barh(len(rows) - i, b - a, left=a, color=col, height=0.7)
    ax.text(a + 0.05, len(rows) - i, nm if b - a > 3 else "", va="center", fontsize=7, color="#fff")
ax.set_yticks([len(rows) - i for i in range(len(rows))]); ax.set_yticklabels([r[0] for r in rows], color="#ddd", fontsize=8); ax.tick_params(axis="x", colors="#ddd")
for tt in T["graphics_tied_to_words"]:
    ax.axvline(tt["t"], color="#ffd60a", lw=0.5, alpha=0.6); ax.text(tt["t"], len(rows) + 1.2 + (hash(tt["graphic"]) % 3) * 0.7, tt["word"], rotation=90, fontsize=6, color="#ffd60a", ha="center")
ax.set_xlim(0, T["total_s"]); ax.set_title(f"First cut timeline, {T['total_s']} s, {T['frames']} frames at 30 fps. Yellow lines: the spoken word each graphic is tied to (word shown at the top).", color="#ffd60a")
ax.set_xlabel("seconds", color="#ddd"); fig.tight_layout(); fig.savefig(R / "timeline.png", dpi=75, facecolor=fig.get_facecolor()); plt.close(fig)
# ---- stills
tt = {"1 title": 1.0, "1 reel card": 4.0, "2a plan card": 7.8, "2a logos": 11.0 - 0.3, "2b result card": 12.4, "3 row": 13.9, "3 zoom 1": 15.0, "3 zoom 2": 16.4, "3 zoom 3": 17.8, "4 title rules": 19.1, "5 big screen + label": 22.8,
      "6 row + label": 27.5, "7 meme": 35.2, "8 row": 36.6, "8 zoom My repo": 37.8, "8 zoom Change a line": 39.4, "8 zoom The new cut": 41.5,
      "9 title": 43.2, "9 logos (email, WhatsApp)": 46.3, "9 Portfolio in": stl["titles"]["portfolio"]["in"] + 0.3, "9 hover": stl["portfolio"]["land"] + 0.2, "9 click": stl["portfolio"]["press"] + 0.12, "9 last frame": T["frames"] / 30 - 1 / 30, "loop: first frame": 0.0}
tt = {k: round(v + 0.0004, 2) for k, v in tt.items()}; times = sorted(set(tt.values())); d = O / "stills"; env = dict(os.environ, SC="firstcut")
subprocess.run(["node", str(ROOT / "scripts/creator_reel/render.mjs"), "stills", str(d), ",".join(f"{t:.4f}" for t in times)], env=env, check=True, capture_output=True)
imgs = {}
for t in times:
    fn = f"{round(t * 30) / 30:.2f}"; 
    # render.mjs names files with t.toFixed(2); composite with the same name
    cv2.imwrite(str(d / f"cut-{t:.2f}.png"), FS.composite(t, d)); imgs[t] = cv2.imread(str(d / f"cut-{t:.2f}.png"))
def label(im, txt): im = im.copy(); cv2.rectangle(im, (0, 0), (im.shape[1], 30), (20, 20, 20), -1); cv2.putText(im, txt, (6, 21), 0, 0.55, (0, 255, 255), 1); return im
cells = [label(cv2.resize(imgs[t], (270, 480), interpolation=cv2.INTER_AREA), f"{k} {t:.2f}s") for k, t in tt.items()]
cols = 6; rows_ = [np.hstack(cells[i:i + cols] + [np.zeros_like(cells[0])] * (cols - len(cells[i:i + cols]))) for i in range(0, len(cells), cols)]
cv2.imwrite(str(R / "firstcut-scenes-sheet.png"), np.vstack(rows_))
s9 = [label(cv2.resize(imgs[tt[k]], (405, 720), interpolation=cv2.INTER_AREA), f"{k} {tt[k]:.2f}s") for k in ("9 title", "9 logos (email, WhatsApp)", "9 Portfolio in", "9 hover", "9 click", "9 last frame")]
cv2.imwrite(str(R / "scene9-stills.png"), np.vstack([np.hstack(s9[:3]), np.hstack(s9[3:])]))
# ---- phone movement sheet (reel card and plan card, entering, turning to front, sway, glint)
ri, pi_ = stl["reel"]["in"], stl["plan"]["in"]; ptimes = [(k, round(ri + dt + 0.0004, 2)) for k, dt in (("reel +0.10", .10), ("reel +0.30", .30), ("reel +0.70", .70), ("reel +1.00 (glint)", 1.0), ("reel +2.30", 2.3))]
subprocess.run(["node", str(ROOT / "scripts/creator_reel/render.mjs"), "stills", str(d), ",".join(f"{t:.4f}" for _, t in ptimes)], env=env, check=True, capture_output=True)
pc = []
for k, t in ptimes:
    im = FS.composite(t, d); cv2.imwrite(str(d / f"cut-{t:.2f}.png"), im); pc.append(label(cv2.resize(im[250:1250, 40:1040], (500, 500), interpolation=cv2.INTER_AREA), f"{k} {t:.2f}s"))
cv2.imwrite(str(R / "phone-movement-sheet.png"), np.hstack(pc))
big = FS.composite(ptimes[2][1], d); cv2.imwrite(str(R / "phone-edge-zoom.png"), big[340:760, 560:960])   # edge close-up at 1:1
# ---- scene 2 logos close-up at rest
lt_ = round(stl["logos"]["claude"]["in"] + 0.9004, 2); subprocess.run(["node", str(ROOT / "scripts/creator_reel/render.mjs"), "stills", str(d), f"{lt_:.4f}"], env=env, check=True, capture_output=True)
cv2.imwrite(str(R / "scene2-logos.png"), FS.composite(lt_, d))
# ---- loop: last frame of clip 9 against first frame of clip 1 (hard cut)
a = imgs[tt["9 last frame"]].astype(int); b = imgs[0.0].astype(int); dd = np.abs(a - b)
Fa, _ = FS.avatar(tt["9 last frame"]); Fb, _ = FS.avatar(0.0); da = np.abs(Fa.astype(int) - Fb.astype(int))
loop = dict(full_frame_max_abs_diff=int(dd.max()), full_frame_mean_abs_diff=round(float(dd.mean()), 3), avatar_only_max_abs_diff=int(da.max()), avatar_only_mean_abs_diff=round(float(da.mean()), 3), note="difference only, no judgement; the last frame carries the three buttons and a caption, the first frame is the bare avatar")
# ---- numbers from the layout run
L = json.loads((O / "measure/layout.json").read_text()); mx = 0; mn_top = 1e9; mx_bot = 0; mn_left = 1e9; who = None
for fr in L:
    for k, v in fr["els"].items():
        if v["kind"] in ("person", "bg", "meta") or v["op"] < 0.02 or not v["margin"]: continue
        if v["rect"][2] > mx: mx = v["rect"][2]; who = (k, fr["t"])
        mn_top = min(mn_top, v["rect"][1]); mx_bot = max(mx_bot, v["rect"][3]); mn_left = min(mn_left, v["rect"][0])
chk = json.loads((O / "chk-layout.json").read_text()); mo = json.loads(subprocess.run([sys.executable, str(ROOT / "scripts/creator_reel/check.py"), "motion", str(O / "measure/layout.json")], capture_output=True, text=True, env=dict(os.environ, FIRSTCUT="1")).stdout)
st = json.loads(subprocess.run([sys.executable, str(ROOT / "scripts/creator_reel/check.py"), "static", str(O / "measure/layout.json")], capture_output=True, text=True, env=dict(os.environ, FIRSTCUT="1")).stdout)
# captions equal the spoken words
sp = []; cap = []
for c in T["clips"]: sp += [w["text"] for w in c["words"]]
for p in T["captions"]: cap += p["words"]
tsz = {}
for fr in L:
    for k, v in fr["els"].items():
        if v["op"] >= 0.02 and v["kind"] not in ("person", "bg", "meta"): tsz[v["kind"]] = min(tsz.get(v["kind"], 1e9), v["fs"])
off = [dict(scene=t_["scene"], graphic=t_["graphic"], offset_s=t_["offset_s"]) for t_ in T["graphics_tied_to_words"] if abs(t_["offset_s"]) > 0.3]
res = dict(total_s=T["total_s"], frames=T["frames"], layout_ok=chk["ok"], layout_violation_frames=chk["violation_frames"], key_content_covered_by_head_px_at_hold=chk["numbers"]["key_covered_px_max_at_hold"], key_content_covered_by_head_px_by_row_at_hold=chk["numbers"].get("key_covered_px_by_row_at_hold"),
  key_content_covered_px_any_frame_incl_grow=chk["numbers"]["key_covered_px_max_any_frame"], face_covered_by_front_graphic_px_max=chk["numbers"]["face_covered_px_max"],
  safe_box=dict(top=270, left=65, right_limit_x=940, bottom_limit_y=1480), max_right_edge_px_incl_overshoot=round(mx, 2), max_right_edge_element=who, min_top_px=round(mn_top, 2), min_left_px=round(mn_left, 2), max_bottom_px=round(mx_bot, 2),
  overlaps_frames=chk["violation_frames"]["overlap"], motion_ok=mo["ok"], motion_failures=mo["failures"], smallest_appear_disappear_move_px=mo["smallest_move_px"], graphics_checked=mo["graphics"],
  longest_static_any_element_s=st["longest_static_any_element_s"], longest_frames_with_nothing_moving_s=st["longest_frames_with_nothing_moving_s"], min_text_px_by_kind=tsz, 
  captions_equal_spoken_words=cap == sp, caption_differences_from_whisper=[(a, b) for a, b in zip(sp, cap) if a != b], phone_note='bezel 11 px + rim 3 px, outer width as before; sway included in the right-edge number', caption_words=len(cap), spoken_words=len(sp), loop_last_frame_clip9_vs_first_frame_clip1=loop,
  graphics_more_than_0_3_s_from_their_word=off)
(R / "firstcut-phase1-checks.json").write_text(json.dumps(res, indent=1)); print(json.dumps({k: v for k, v in res.items() if k not in ("graphics_checked", "key_content_covered_by_head_px_by_row_at_hold")}, indent=1)[:3500])
