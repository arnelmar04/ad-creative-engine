#!/usr/bin/env python3
"""First cut, voice = the ORIGINAL audio of the avatar clips (Arnel, Dec 23: the stretched and pitched voice sounded like a robot).
No voice processing at all: no time-stretch, no pitch shift, no tone shelf, no notches, no high-pass, no noise reduction, no downmix (channels as recorded).
Only: trim (0.15 s before the first word, 0.25 s after the last word or the file end, cut on a 24 fps source frame), padded with silence to a whole number of 30 fps frames.
Plain gain per clip and the final-mix limiter happen in firstcut_mix.py. Writes .build/firstcut/audio/clipN.nogain.wav and review/audio-fix-report.json (same keys the video and timeline scripts read)."""
import json, math, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; B = ROOT / ".build/avatar"; O = ROOT / ".build/firstcut/audio"; O.mkdir(parents=True, exist_ok=True); R = ROOT / "projects/creator-reel-sample/review"
CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
LEAD, TAIL, SR = 0.15, 0.25, 48000
def run(a): r = subprocess.run(a, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-600:]; return r
def ebur(f):
    s = run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr; s = s[s.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", s).group(1)); return g("I"), g("Peak")
def dur(f): return float(run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(f)]).stdout)
rep = {}
for n, pre in PRE.items():
    f = next(CL.glob(pre + "*.mp4")); words = json.loads((B / (f.stem + ".json")).read_text())["words"]; a0, b0 = words[0]["start"], words[-1]["end"]; d = dur(f)
    ss = math.floor(max(0.0, a0 - LEAD) * 24) / 24; to = min(d, b0 + TAIL); NF = round((to - ss) * 30)
    out = O / f"clip{n}.nogain.wav"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vn", "-ar", str(SR), "-af", f"atrim=start={ss:.4f}:end={to:.4f},asetpts=PTS-STARTPTS,apad=whole_dur={NF / 30:.5f},atrim=end={NF / 30:.5f}", "-c:a", "pcm_f32le", str(out)])
    i0, p0 = ebur(f); i1, p1 = ebur(out)
    rep[str(n)] = dict(file=f.name, processing="none (original audio, trim only)", trim=dict(start_s=round(ss, 3), end_s=round(to, 3), lead_before_first_word_s=round(a0 - ss, 3), tail_after_last_word_s=round(to - b0, 3), tail_available_s=round(d - b0, 3), note="tail is shorter than 0.25 s because the file ends" if to - b0 < TAIL - 0.01 else None),
        speed=1.0, output_frames_30fps=NF, output_duration_s=round(NF / 30, 4), original_lufs=i0, original_true_peak_dbtp=p0, trimmed_lufs=i1, trimmed_true_peak_dbtp=p1)
    print(n, rep[str(n)]["trim"], i1, p1)
(R / "audio-fix-report.json").write_text(json.dumps(rep, indent=1))
