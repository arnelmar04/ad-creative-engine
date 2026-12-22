#!/usr/bin/env python3
"""First cut, picture: processed copies of the avatar video (originals untouched). Trim to the same window as the audio, stretch clips 1 and 5 with the same speed,
resample to 30 fps (nearest frame, no blending), lossless FFV1, still 720x1280 (the Lanczos scale to 1080x1920 happens once, in the render). Writes
.build/firstcut/video/clipN.mkv and adds video/audio duration numbers to projects/creator-reel-sample/review/audio-fix-report.json."""
import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; CL = ROOT / "projects/creator-reel-sample/assets/avatar-clips"; V = ROOT / ".build/firstcut/video"; R = ROOT / "projects/creator-reel-sample/review"
PRE = {1: "ea1a4b72", 2: "ac4ef5af", 3: "f0874a92", 4: "3a1df545", 5: "7653202a", 6: "fc6d11ce", 7: "9b254350", 8: "c5cf4ca4", 9: "b98bb671"}
rep = json.loads((R / "audio-fix-report.json").read_text()); sync = {}
def dur(f, stream):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-count_packets", "-show_entries", "stream=nb_read_packets,duration:packet=pts_time,duration_time", "-of", "json", str(f)], capture_output=True, text=True); return json.loads(r.stdout)
for n, pre in PRE.items():
    a = rep[str(n)]; f = next(CL.glob(pre + "*.mp4")); sp = a["speed"]; ss, to = a["trim"]["start_s"], a["trim"]["end_s"]
    vf = f"trim=start={ss}:end={to},setpts=(PTS-STARTPTS)/{sp},fps=30:round=near,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={a['output_frames_30fps']}"
    out = V / f"clip{n}.mkv"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-an", "-vf", vf, "-c:v", "ffv1", "-pix_fmt", "yuv420p", str(out)], check=True)
    nb = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip())
    vd = nb / 30; ad = a["output_duration_s"]
    sync[n] = dict(frames_30fps=nb, video_duration_s=round(vd, 4), audio_duration_s=ad, video_minus_audio_s=round(vd - ad, 4), under_one_frame=abs(vd - ad) < 1 / 30)
    a["video_audio_sync"] = sync[n]; print(n, sync[n])
(R / "audio-fix-report.json").write_text(json.dumps(rep, indent=1))
