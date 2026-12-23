#!/usr/bin/env python3
"""First cut timeline. Every graphic is tied to the real spoken word (Whisper word times of the clips, mapped through trim and speed).
Writes projects/creator-reel-sample/firstcut.json (read by render.mjs, SC=firstcut), review/timeline.json, review/timeline.png,
and .build/firstcut/global.json (which avatar frame is shown at each of the 30 fps output frames) plus global matte/face masks (.bin, 270x480 per frame)."""
import json, re
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; B = ROOT / ".build/avatar"; O = ROOT / ".build/firstcut"; R = ROOT / "projects/creator-reel-sample/review"; P = ROOT / "projects/creator-reel-sample"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
GAP = 0.2; FPS = 30
rep = json.loads((R / "audio-fix-report.json").read_text())
SAY = {"2": "Two", "3": "Three"}
CAPTION_AS_SCRIPT = {(2, "brainstormed"): "brainstorm"}   # Arnel, Dec 23: the caption shows the script word, the audio stays as spoken
def clean(w):
    w = w.strip().strip(".,:;!").strip()
    return SAY.get(w, w)
W = {}; S = {}; D = {}; E = {}; SP = {}; SS = {}
t = 0.0
for n in range(1, 10):
    words = json.loads(next(B.glob(PRE[n] + "*.json")).read_text())["words"]; a = rep[str(n)]
    SP[n] = a["speed"]; SS[n] = a["trim"]["start_s"]; D[n] = a["output_frames_30fps"] / FPS
    S[n] = t if n == 1 else E[n - 1] + GAP; E[n] = S[n] + D[n]; t = E[n]
    W[n] = [dict(raw=w["word"].strip(), text=clean(w["word"]), cap=CAPTION_AS_SCRIPT.get((n, clean(w["word"]).lower()), clean(w["word"])), start=S[n] + (w["start"] - SS[n]) / SP[n], end=S[n] + (w["end"] - SS[n]) / SP[n], rel=(w["start"] - SS[n]) / SP[n]) for w in words]
TOTAL = E[9]
def g(n, word, nth=1, end=False):
    k = 0
    for w in W[n]:
        if w["text"].lower() == word.lower():            # words are found by what was heard
            k += 1
            if k == nth: return w["end"] if end else w["start"]
    raise KeyError((n, word, nth))
r3 = lambda x: round(float(x), 3)
notes = []; ties = []
def tie(scene, what, t, clip, word, nth=1, offset=None):
    ties.append(dict(scene=scene, graphic=what, t=r3(t), clip=clip, word=word, word_time=r3(g(clip, word, nth)), offset_s=r3(t - g(clip, word, nth)))); return t
# ---- scene 1 (clip 1)
hook_out = tie(1, "title hard pop-out starts (before 'real picture')", g(1, "real") - 0.2, 1, "real")
reel_in = tie(1, "reel card enters", g(1, "real") - 0.04, 1, "real"); reel_out = E[1] - 0.1
# ---- scene 2a / 2b
plan_in = tie("2a", "plan card enters", g(2, "brainstormed"), 2, "brainstormed"); plan_out = tie("2a", "plan card leaves (the Claude logo needs its place)", g(2, "with") - 0.1, 2, "with")
logo_cl = tie("2a", "Claude logo pops (icon and word Claude)", g(2, "Claude", 1), 2, "Claude", 1); code_t = tie("2a", "word grows to 'Claude Code' ('Code' pops)", g(2, "Code"), 2, "Code")
claude_out = tie("2a", "Claude logo leaves (soft pop out)", min(g(2, "Code", end=True) + 0.12, E[2] + 0.1), 2, "Code")
res_in = tie("2b", "result card enters", g(3, "check"), 3, "check"); res_out = E[3] - 0.1
# ---- scene 3 (clip 4): zoom holds at least 1.0 s (period 1.35 s = 0.35 grow + 1.0 hold), last shrink done 0.2 s before the clip ends
PER = 1.35
def zooms(clip, anchors, last_shrink):
    G3 = min(anchors[2], last_shrink - PER); G2 = min(anchors[1], G3 - PER); G1 = min(anchors[0], G2 - PER); return [G1, G2, G3]
a4 = [g(4, "and"), g(4, "three", 2), g(4, "going")]; row_in = S[4]; Z = zooms(4, a4, E[4] - 0.2)
for i, (z, nm, w, nth) in enumerate(zip(Z, ["zoom 1 typing grows", "zoom 2 searching grows", "zoom 3 results grows"], ["and", "three", "going"], [1, 2, 1])): tie(3, nm, z, 4, w, nth)
shuf3 = [dict(agent=i, grow=r3(Z[i]), shrink=r3(Z[i] + PER)) for i in range(3)]; row_out = Z[2] + PER + 0.2
# ---- scenes 4 and 5 (clip 5)
rules_in = S[5] + 0.17; rules_out = tie(4, "title hard pop-out starts (before 'One')", g(5, "One") - 0.2, 5, "One")
solo_in = tie(5, "big agent 3 screen enters", g(5, "One") - 0.05, 5, "One"); lab_solo_in = tie(5, "label '1 Real screens' on", g(5, "real"), 5, "real"); solo_out = E[5] - 0.1
# ---- scene 6 (clip 6)
row6_in = S[6] + 0.05; lab6_in = tie(6, "label '2 A few at a time' on", g(6, "A"), 6, "A"); row6_out = E[6] - 0.12
# ---- scene 7 (clip 7)
gl_in = tie(7, "glass label '3  Calm and sharp' pops", g(7, "Three"), 7, "Three")
gc_in = tie(7, "glass card pops (3 switches off)", g(7, "Soft") - 0.3, 7, "Soft"); TOG = [gc_in + 0.3 + 0.32 * i for i in range(3)]; gc_out = TOG[2] + 0.22
sw_in = tie(7, "app switcher: cards come up", g(7, "cards") - 0.07, 7, "cards"); sw_swipe = sw_in + 0.28; sw_out = sw_swipe + 0.33
bub_in = tie(7, "message bubble with the meme pops", g(7, "right", 1) + 0.1, 7, "right", 1); meme_in = tie(7, "meme pops above the head", g(7, "right", 2) - 0.04, 7, "right", 2)
bub_out = meme_in - 0.25; gl_out = bub_out - 0.12; meme_out = E[7] - 0.05
# ---- scene 8 (clip 8)
gh_in = tie(8, "GitHub logo pops on 'in a repo'", g(8, "in"), 8, "in"); row8_in = tie(8, "row of three rises on 'Change a line'", g(8, "Change") - 0.05, 8, "Change"); gh_out = row8_in - 0.36
G3 = min(g(8, "get"), E[8] - 0.25 - PER); G2 = min(g(8, "line"), G3 - PER); Z8 = [None, G2, G3]    # 'My repo' has no zoom any more: the GitHub logo takes its place
for z, nm, w in zip(Z8[1:], ["zoom 'Change a line' grows", "zoom 'The new cut' grows"], ["line", "get"]): tie(8, nm, z, 8, w)
shuf8 = [dict(agent=i, grow=r3(Z8[i]), shrink=r3(Z8[i] + PER)) for i in (1, 2)]; row8_out = Z8[2] + PER + 0.2
# ---- scene 9 (clip 9)
want_in = S[9] + 0.12; want_out = tie(9, "title 'Want ads like this?' hard pop-out starts (before 'Contact')", g(9, "Contact") - 0.2, 9, "Contact")
g_email = tie(9, "Gmail logo pops out", g(9, "email"), 9, "email"); g_wa = tie(9, "WhatsApp logo pops out", g(9, "WhatsApp"), 9, "WhatsApp")
pf_in = tie(9, "Portfolio box pops in, cursor starts", g(9, "check") - 0.1, 9, "check"); pf_land = pf_in + 0.5; pf_press = tie(9, "Portfolio pressed (click)", max(g(9, "portfolio"), pf_land + 0.04), 9, "portfolio"); pf_out = pf_press + 0.2
logos9_out = pf_out - 0.03        # Gmail and WhatsApp stay up (small float continues) and leave together with the Portfolio box and cursor
stl = dict(duration=r3(TOTAL), titles=dict(hook=dict({"in": 0.0, "out": r3(hook_out)}), rules=dict({"in": r3(rules_in), "out": r3(rules_out)}), want={"in": r3(want_in), "out": r3(want_out)}, portfolio={"in": r3(pf_in), "out": r3(pf_out)}),
    reel={"in": r3(reel_in), "out": r3(reel_out)}, plan={"in": r3(plan_in), "out": r3(plan_out), "label": {"in": r3(plan_in + 0.1), "out": r3(plan_out - 0.05)}},
    logos={"github": {"in": r3(gh_in), "out": r3(gh_out)}, "claude": {"in": r3(logo_cl), "out": r3(claude_out), "grow": r3(code_t)}, "gmail": {"in": r3(g_email), "out": r3(logos9_out)}, "whatsapp": {"in": r3(g_wa), "out": r3(logos9_out + 0.03)}},
    result={"in": r3(res_in), "out": r3(res_out), "label": {"in": r3(res_in + 0.1), "out": r3(res_out - 0.05)}},
    row={"in": r3(row_in), "out": r3(row_out), "label_window": [r3(row_in + 0.05), r3(min(row_in + 0.45, Z[0] - 0.1))], "idle": [r3(row_in + 0.5), r3(row_out - 0.1)], "shuffles": shuf3},
    solo={"in": r3(solo_in), "out": r3(solo_out), "agent": 2, "label": {"in": r3(lab_solo_in), "out": r3(solo_out - 0.05)}},
    row6={"in": r3(row6_in), "out": r3(row6_out), "label": {"in": r3(lab6_in), "out": r3(row6_out - 0.1)}},
    meme={"in": r3(meme_in), "out": r3(meme_out)},
    glass=dict(label={"in": r3(gl_in), "out": r3(gl_out)}, card={"in": r3(gc_in), "out": r3(gc_out), "toggles": [r3(x) for x in TOG]}, switcher={"in": r3(sw_in), "swipe": r3(sw_swipe), "out": r3(sw_out)}, bubble={"in": r3(bub_in), "out": r3(bub_out)}),
    row8={"in": r3(row8_in), "out": r3(row8_out), "agents_key": "agents8", "labels8": True, "label_window": [r3(row8_in + 0.05), r3(row8_in + 0.45)], "idle": [r3(row8_in + 0.5), r3(row8_out - 0.1)], "shuffles": shuf8},
    portfolio={"land": r3(pf_land), "press": r3(pf_press)},
    scene_changes=[r3(x) for x in (reel_in, plan_in, logo_cl, res_in, row_in, solo_in, row6_in, meme_in, row8_in, g_email)])
# captions: 1 to 3 words at a time from the real words, a phrase ends at punctuation or after 3 words
phr = []
for n in range(1, 10):
    cur = []
    for i, w in enumerate(W[n]):
        cur.append(w)
        if len(cur) == 3 or re.search(r"[.,:?!]$", w["raw"]) or i == len(W[n]) - 1:
            phr.append(dict(words=[x["cap"] for x in cur], starts=[r3(x["start"]) for x in cur], start=r3(cur[0]["start"]), end=r3(cur[-1]["end"]), clip=n)); cur = []
for i, p in enumerate(phr):
    nxt = phr[i + 1]["start"] if i + 1 < len(phr) and phr[i + 1]["clip"] == p["clip"] else 9e9; p["end"] = r3(min(p["end"] + 0.15, nxt, E[p["clip"]]))
# is the scene 6 / 7 row clash with the previous? (reported by the layout check)
(P / "firstcut.json").write_text(json.dumps(dict(stl=stl, captions=phr), indent=1))
clips = [dict(clip=n, start=r3(S[n]), end=r3(E[n]), duration=r3(D[n]), speed=SP[n], frozen_first_frame_before_s=0.0 if n == 1 else GAP, first_word=r3(W[n][0]["start"]), last_word_end=r3(W[n][-1]["end"]), words=[dict(text=w["text"], start=r3(w["start"])) for w in W[n]]) for n in range(1, 10)]
(R / "timeline.json").write_text(json.dumps(dict(total_s=r3(TOTAL), frames=int(round(TOTAL * FPS)), clip_gap_s=GAP, gap_shows="the first frame of the next clip, still, in silence", clips=clips, scenes={k: v for k, v in stl.items() if k != "duration"}, graphics_tied_to_words=ties, expected_total_s=48, why_expected="clips keep their original speed (no stretch): sum of trimmed clips %.2f s plus 8 gaps of 0.2 s" % sum(D.values()), captions=phr), indent=1))
clips = [dict(clip=n, start=r3(S[n]), end=r3(E[n]), duration=r3(D[n]), speed=SP[n], frozen_first_frame_before_s=0.0 if n == 1 else GAP, first_word=r3(W[n][0]["start"]), last_word_end=r3(W[n][-1]["end"]), words=[dict(text=w["text"], start=r3(w["start"])) for w in W[n]]) for n in range(1, 10)]
(R / "timeline.json").write_text(json.dumps(dict(total_s=r3(TOTAL), frames=int(round(TOTAL * FPS)), clip_gap_s=GAP, gap_shows="the first frame of the next clip, still, in silence", clips=clips, scenes={k: v for k, v in stl.items() if k != "duration"}, graphics_tied_to_words=ties, expected_total_s=45.5,
    why_longer_than_45_5="trimmed clips run 2.5 to 6.5 s (0.15 s lead, up to 0.25 s tail) and clips 1 and 5 are stretched; sum of clips %.2f s plus 8 gaps of 0.2 s" % sum(D.values()), captions=phr), indent=1))
# global frame index: which clip and source frame is shown at each output frame; masks
N = int(round(TOTAL * FPS)); idx = []
for i in range(N):
    t = i / FPS; k = max(n for n in range(1, 10) if t >= S[n] - (GAP if n > 1 else 0) - 1e-9); f = max(0, min(int(round(D[k] * FPS)) - 1, int(np.floor((t - S[k]) * FPS + 1e-6)))); idx.append((k, f))
(O / "global.json").write_text(json.dumps(idx))
import os
for nm in ("", "-face"):
    with open(O / f"global{nm or '-matte'}.bin", "wb") as fh:
        cache = {}
        for k, f in idx:
            if k not in cache:
                fn = O / f"matte/clip{k}{nm}-lo.npy"
                cache = {k: np.unpackbits(np.load(fn), axis=-1)[:, :, :270]} if fn.exists() else {k: None}
            a = cache[k]; fh.write((a[min(f, len(a) - 1)] if a is not None else np.zeros((480, 270), np.uint8)).astype(np.uint8).tobytes())
print("total", r3(TOTAL), "frames", N)
for t_ in ties: print(t_["scene"], t_["graphic"], t_["t"], t_["word"], t_["offset_s"])
