#!/usr/bin/env python3
"""v4 cuts, original audio only. Per clip: start 0.06 s before the first Whisper word, end 0.10 s after the last word (or the file end), 10 ms fades at both edges
(click protection), no stretch / pitch / shelf / notch / high-pass / noise reduction, channels as recorded. No gap between clips, no frozen frame.
Writes .build/v4/audio/clipN.nogain.wav and projects/creator-reel-sample/review/v4-cuts-report.json (per clip trim numbers, loudness, mouth-at-end note)."""
import json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; B = ROOT / ".build/avatar"; O = ROOT / ".build/v4/audio"; O.mkdir(parents=True, exist_ok=True); R = ROOT / "projects/creator-reel-sample/review"
CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
LEAD, TAIL, SR, FADE = 0.06, 0.10, 48000, 0.010
# silence cap 0.30 s per cut (silencedetect -45 dB): trims in whole frames, original audio only (cuts only content that is below -45 dB)
LEAD_CUT = {6: 1 / 30, 8: 1 / 30}   # shorter lead before the first word (0.06 -> 0.027 s)
END_CUT = {5: 4 / 30}               # clip 5 ends 4 frames earlier: the last 'off' is already under -45 dB there
def run(a): r = subprocess.run(a, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-600:]; return r
def ebur(f):
    s = run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr; s = s[s.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", s).group(1)); return g("I"), g("Peak")
def dur(f): return float(run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(f)]).stdout)
rep = {}
for n, pre in PRE.items():
    f = next(CL.glob(pre + "*.mp4")); words = json.loads((B / (f.stem + ".json")).read_text())["words"]; a0, b0 = words[0]["start"], words[-1]["end"]; d = dur(f)
    ss = max(0.0, a0 - LEAD + LEAD_CUT.get(n, 0)); to = min(d, b0 + TAIL) - END_CUT.get(n, 0); NF = round((to - ss) * 30); L = NF / 30; out = O / f"clip{n}.nogain.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vn", "-ar", str(SR), "-af", f"atrim=start={ss:.4f}:end={to:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={L:.5f},atrim=end={L:.5f},afade=t=in:d={FADE},afade=t=out:st={L - FADE:.5f}:d={FADE}", "-c:a", "pcm_f32le", str(out)])
    i0, p0 = ebur(f); i1, p1 = ebur(out); short = round(b0 + TAIL - d, 3)
    rep[str(n)] = dict(file=f.name, processing="none (original audio: trim and 10 ms edge fades only)", trim=dict(start_s=round(ss, 3), end_s=round(to, 3), lead_before_first_word_s=round(a0 - ss, 3), tail_after_last_word_s=round(to - b0, 3), tail_wanted_s=TAIL, file_ends_before_tail_by_s=max(0.0, short), first_word_s=round(a0, 3), last_word_end_s=round(b0, 3)),
        speed=1.0, output_frames_30fps=NF, output_duration_s=round(L, 4), original_lufs=i0, original_true_peak_dbtp=p0, trimmed_lufs=i1, trimmed_true_peak_dbtp=p1,
        mouth_note=("the recording ends before the 0.10 s tail: the cut is the end of the file, the mouth may still be open" if short > 0.001 else "tail is the full 0.10 s"))
    print(n, rep[str(n)]["trim"], NF)
(R / "v4-cuts-report.json").write_text(json.dumps(rep, indent=1))
