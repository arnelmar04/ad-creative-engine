#!/usr/bin/env python3
"""v4 timeline: clips cut tight (no gap), every graphic tied to a spoken word (Whisper times). Writes projects/creator-reel-sample/v4.json (read by v4_render.mjs),
review/v4-timeline.json, review/v4-cuts-table.json (per cut: last word end, next word start, silence by ffmpeg silencedetect), and .build/v4/global.json + global masks."""
import json, re, subprocess
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[3]; B = ROOT / ".build/avatar"; O = ROOT / ".build/v4"; R = ROOT / "projects/creator-reel-sample/review"; P = ROOT / "projects/creator-reel-sample"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
FPS = 30; rep = json.loads((R / "v4-cuts-report.json").read_text()); SAY = {"2": "Two", "3": "Three"}
CAP = {(2, "brainstormed"): "brainstorm"}
clean = lambda w: SAY.get(w.strip().strip(".,:;!").strip(), w.strip().strip(".,:;!").strip())
W, S, E, D, SS = {}, {}, {}, {}, {}; t = 0.0
for n in range(1, 10):
    words = json.loads(next(B.glob(PRE[n] + "*.json")).read_text())["words"]; a = rep[str(n)]; SS[n] = a["trim"]["start_s"]; D[n] = a["output_frames_30fps"] / FPS
    S[n] = t; E[n] = t + D[n]; t = E[n]
    W[n] = [dict(raw=w["word"].strip(), text=clean(w["word"]), cap=CAP.get((n, clean(w["word"]).lower()), clean(w["word"])), start=S[n] + w["start"] - SS[n], end=S[n] + w["end"] - SS[n]) for w in words]
TOTAL = E[9]; r3 = lambda x: round(float(x), 3); ties = []
def g(n, word, nth=1, end=False):
    k = 0
    for w in W[n]:
        if w["text"].lower() == word.lower():
            k += 1
            if k == nth: return w["end"] if end else w["start"]
    raise KeyError((n, word, nth))
def tie(scene, what, t, clip, word, nth=1):
    ties.append(dict(scene=scene, graphic=what, t=r3(t), clip=clip, word=word, word_time=r3(g(clip, word, nth)), offset_s=r3(t - g(clip, word, nth)))); return t
T = {}
# ---- 1: title, then the plan screen rises on "on the screen"; title is gone before the screen arrives
T["s1_title"] = [0.12, 0.20, 0.28, 0.36]; T["s1_title_out"] = tie(1, "title leaves (before the screen)", g(1, "on") - 0.30, 1, "on")
T["s1_screen"] = [tie(1, "plan screen rises", g(1, "on"), 1, "on"), E[1] - 0.25]
# ---- 2a: plan screen, then Claude logo
T["s2_screen"] = [tie("2a", "plan screen rises", g(2, "brainstormed"), 2, "brainstormed"), g(2, "with")]
T["s2_logo"] = [tie("2a", "Claude logo pops", g(2, "Claude", 1), 2, "Claude", 1), E[2] - 0.2]; T["s2_grow"] = tie("2a", "word grows to Claude Code", g(2, "Code"), 2, "Code")
# ---- 2b: result screen, then numbers (from the reports), then Approved
T["s3_screen"] = [tie("2b", "result screen rises", g(3, "I"), 3, "I"), g(3, "I") + 0.64]
T["s3_A"] = dict(kicker=g(3, "I") + 0.86, l1=g(3, "I") + 0.94, l2=g(3, "I") + 1.02, hair=g(3, "I") + 1.10, n=[g(3, "I") + 1.00, g(3, "I") + 1.08, g(3, "I") + 1.16], out=tie("2b", "numbers leave for Approved", g(3, "approve") - 0.17, 3, "approve"))
T["s3_B"] = dict(ring=g(3, "approve") + 0.08, tick=g(3, "approve") + 0.38, text=g(3, "approve") + 0.34, out=E[3] - 0.05)
# ---- 3: title, cascade, fan out on "going off"
T["s4_title"] = [g(4, "three") - 0.08, g(4, "three"), g(4, "three") + 0.08, g(4, "three") + 0.16]; T["s4_title_out"] = g(4, "and") - 0.21
T["s4_cas"] = [g(4, "and") + 0.06, g(4, "and") + 0.21, g(4, "and") + 0.36]; T["s4_fan"] = tie(3, "screens fan out", g(4, "going"), 4, "going"); T["s4_out"] = E[4] - 0.25
# ---- 4+5: Three rules, screen rises on "real screens", outline on "never tiny, never cut off"
T["s5_title"] = [g(5, "Here") + 0.02, g(5, "Here") + 0.10, g(5, "Here") + 0.18, g(5, "Here") + 0.26]; T["s5_title_out"] = g(5, "real") - 0.32
T["s5_screen"] = [tie("4+5", "agent-3 screen rises", g(5, "real"), 5, "real"), E[5] - 0.35]; T["s5_kicker"] = g(5, "real") + 0.10; T["s5_outline"] = tie("4+5", "amber outline on the key rows", g(5, "never", 1), 5, "never", 1)
# ---- 6
T["s6_kicker"] = g(6, "A") - 0.10; T["s6_counter"] = g(6, "A"); T["s6_item"] = tie(6, "one item (Claude logo)", g(6, "things"), 6, "things"); T["s6_clear"] = tie(6, "counter and first kicker leave", g(6, "in") - 0.02, 6, "in")
T["s6_ring"] = tie(6, "ring starts drawing", g(6, "in"), 6, "in"); T["s6_brackets"] = [g(6, "set") - 0.30 + 0.08 * i for i in range(3)]; T["s6_nodes"] = [g(6, "set") + 0.05 + 0.15 * i for i in range(3)]
T["s6_tags_out"] = g(6, "around") - 0.02; T["s6_snap"] = [tie(6, "small screen snaps in", g(6, "around"), 6, "around"), g(6, "around") + 0.10]; T["s6_kicker2"] = g(6, "around") + 0.04; T["s6_out"] = E[6] - 0.25
# ---- 7
T["s7_title"] = [g(7, "Calm") - 0.19, g(7, "Calm") - 0.11, g(7, "Calm") - 0.03]; T["s7_title_out"] = g(7, "Soft") - 0.30
T["s7_caps"] = [tie(7, "capsule card pops", g(7, "Soft") - 0.07, 7, "Soft"), g(7, "Soft") + 0.01, g(7, "Soft") + 0.09]; T["s7_tog"] = [g(7, "Soft") + 0.33, g(7, "Soft") + 0.53, g(7, "Soft") + 0.73]; T["s7_caps_out"] = g(7, "moving") + 0.12
T["s7_sw"] = [tie(7, "app switcher", g(7, "cards") - 0.02, 7, "cards"), g(7, "right") - 0.18]
T["s7_tl"] = g(7, "right") - 0.06; T["s7_tl_t0"] = T["s7_tl"]; mom = g(7, "moment"); T["s7_moment"] = tie(7, "marker lights, meme drops", mom, 7, "moment")
T["s7_tl_t1"] = T["s7_tl_t0"] + (mom - T["s7_tl_t0"]) / 0.68; T["s7_out"] = E[7] - 0.25
# ---- 8
T["s8_logo"] = [tie(8, "GitHub logo and commits screen", g(8, "in"), 8, "in"), g(8, "Change") - 0.36]; T["s8_commits"] = [g(8, "in") + 0.04, g(8, "Change") - 0.36]
T["s8_diff"] = [tie(8, "diff screen", g(8, "Change"), 8, "Change"), g(8, "get") - 0.30]; T["s8_render"] = [tie(8, "render screen", g(8, "get"), 8, "get"), E[8] - 0.28]
# ---- 9
T["s9_title"] = [S[9] + 0.05, S[9] + 0.13, S[9] + 0.21, S[9] + 0.29]; T["s9_title_out"] = g(9, "Contact") - 0.30
T["s9_gmail"] = tie(9, "Gmail logo", g(9, "email") - 0.10, 9, "email"); T["s9_wa"] = tie(9, "WhatsApp logo", g(9, "WhatsApp") - 0.10, 9, "WhatsApp")
T["s9_port"] = tie(9, "Portfolio capsule and cursor", g(9, "check"), 9, "check"); T["s9_press"] = tie(9, "real press", g(9, "portfolio") + 0.05, 9, "portfolio"); T["s9_out"] = T["s9_press"] + 0.12 + 0.2
T["total"] = r3(TOTAL)
# ---- captions: 1 to 3 words at a time, a phrase ends at punctuation or after 3 words; the pill sits on the current word
phr = []
for n in range(1, 10):
    cur = []
    for i, w in enumerate(W[n]):
        cur.append(w)
        if len(cur) == 3 or re.search(r"[.,:?!]$", w["raw"]) or i == len(W[n]) - 1:
            phr.append(dict(words=[x["cap"] for x in cur], starts=[r3(x["start"]) for x in cur], start=r3(cur[0]["start"]), end=r3(cur[-1]["end"]), clip=n)); cur = []
for i, p in enumerate(phr):
    nxt = phr[i + 1]["start"] if i + 1 < len(phr) and phr[i + 1]["clip"] == p["clip"] else 9e9; p["end"] = r3(min(p["end"] + 0.15, nxt, E[p["clip"]]))
phr[-1]["end"] = r3(min(phr[-1]["end"], E[9] - 0.2))   # the last frame is bare so the loop restarts clean
for k, v in list(T.items()):
    if isinstance(v, float): T[k] = r3(v)
    elif isinstance(v, list): T[k] = [r3(x) for x in v]
    elif isinstance(v, dict): T[k] = {a: ([r3(x) for x in b] if isinstance(b, list) else r3(b)) for a, b in v.items()}
words9 = {n: [dict(text=w["text"], start=r3(w["start"]), end=r3(w["end"])) for w in W[n]] for n in W}
(P / "v4.json").write_text(json.dumps(dict(duration=r3(TOTAL), T=T, captions=phr, moment_word_time=r3(mom)), indent=1))
# ---- cuts table: word gap at every cut and the silence ffmpeg measures in the voice-only track
cuts = []; voice = O / "voice-only.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", *sum([["-i", str(O / f"audio/clip{n}.nogain.wav")] for n in range(1, 10)], []), "-filter_complex", "".join(f"[{i}:a]" for i in range(9)) + "concat=n=9:v=0:a=1", "-ac", "1", str(voice)], check=True)
sd = subprocess.run(["ffmpeg", "-nostats", "-i", str(voice), "-af", "silencedetect=n=-45dB:d=0.03", "-f", "null", "-"], capture_output=True, text=True).stderr
sil = []; cur = None
for l in sd.splitlines():
    m = re.search(r"silence_start: (-?[\d.]+)", l)
    if m: cur = max(0.0, float(m.group(1)))
    m = re.search(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", l)
    if m and cur is not None: sil.append((cur, float(m.group(1)))); cur = None
for n in range(1, 9):
    cut = E[n]; le = W[n][-1]["end"]; ns = W[n + 1][0]["start"]; ov = [s for s in sil if s[0] <= cut + 0.001 and s[1] >= cut - 0.001]
    sl = round(ov[0][1] - ov[0][0], 3) if ov else 0.0
    cuts.append(dict(cut=n, at_s=r3(cut), last_word=W[n][-1]["text"], last_word_end_s=r3(le), next_word=W[n + 1][0]["text"], next_word_start_s=r3(ns), word_gap_s=r3(ns - le), silence_measured_s=sl, silence_window_s=[round(ov[0][0], 3), round(ov[0][1], 3)] if ov else None,
        clip_end_note=rep[str(n)]["mouth_note"], next_clip_start_note="starts 0.06 s before the first word"))
(R / "v4-cuts-table.json").write_text(json.dumps(dict(total_s=r3(TOTAL), frames=int(round(TOTAL * FPS)), cuts=cuts, silencedetect="ffmpeg silencedetect n=-45dB d=0.03 on the voice-only concat (original audio, trim + 10 ms fades)"), indent=1))
(R / "v4-timeline.json").write_text(json.dumps(dict(total_s=r3(TOTAL), clips=[dict(clip=n, start=r3(S[n]), end=r3(E[n]), frames=int(round(D[n] * FPS)), first_word=r3(W[n][0]["start"]), last_word_end=r3(W[n][-1]["end"])) for n in range(1, 10)], graphics_tied_to_words=ties, T=T), indent=1))
N = int(round(TOTAL * FPS)); idx = []
for i in range(N):
    tt = i / FPS; k = max(n for n in range(1, 10) if tt >= S[n] - 1e-9); f = max(0, min(int(round(D[k] * FPS)) - 1, int(np.floor((tt - S[k]) * FPS + 1e-6)))); idx.append((k, f))
(O / "global.json").write_text(json.dumps(idx))
for nm in ("", "-face"):
    with open(O / f"global{nm or '-matte'}.bin", "wb") as fh:
        cache = {}
        for k, f in idx:
            if k not in cache:
                fn = O / f"matte/clip{k}{nm}-lo.npy"; cache = {k: np.unpackbits(np.load(fn), axis=-1)[:, :, :270]} if fn.exists() else {k: None}
            a = cache[k]; fh.write((a[min(f, len(a) - 1)] if a is not None else np.zeros((480, 270), np.uint8)).astype(np.uint8).tobytes())
print("total", r3(TOTAL), "frames", N)
for c in cuts: print(c["cut"], c["last_word"], c["last_word_end_s"], "->", c["next_word"], c["next_word_start_s"], "gap", c["word_gap_s"], "silence", c["silence_measured_s"])
