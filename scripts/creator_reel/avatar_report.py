#!/usr/bin/env python3
"""Avatar intake: merges the audio and picture measurements into review/avatar-intake-report.json and draws review/avatar-intake-sheet.png. Measure only."""
import json
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; B = ROOT / ".build/avatar"; R = ROOT / "projects/creator-reel-sample/review"
A = json.loads((B / "audio.json").read_text()); V = json.loads((B / "video.json").read_text())
REF = dict(head_top=40, eyes=52, chin=63)
med = lambda k: float(np.median([A[n][k] for n in A]))
f0m, cm = med("pitch_median_hz"), med("spectral_centroid_hz"); lum = float(np.median([A[n]["loudness"]["integrated_lufs"] for n in A])); wpsm = med("words_per_second")
rep = {}; lights = {}
for n in A:
    a, v = A[n], V[n]; fr = v["framing"]; fm = lambda k: round(float(np.median([fr[w][k] for w in fr])), 1)
    head, eyes, chin = fm("head_top_pct"), fm("eyes_pct"), fm("chin_pct")
    framing = dict(head_top_pct=head, eyes_pct=eyes, chin_pct=chin, reference=REF, off_by_points=dict(head_top=round(head - 40, 1), eyes=round(eyes - 52, 1), chin=round(chin - 63, 1)), head_centre_x_px=fr["middle"]["head_centre_x_px"], head_centre_x_pct=fr["middle"]["head_centre_x_pct"], note="head top = top of the bald head from the person mask; eyes and chin from face landmarks; median of first, middle, last frame")
    gap = a["gap_to_expected_end_s"]; tail = round(a["duration_s"] - a["last_word_end_s"], 2)
    L = {}
    L["file"] = "pass" if a["size_mb"] < 25 else "fail"
    L["words"] = "pass" if not a["differences"] else "fail"
    if n == 8: L["timing"] = "pass" if a["last_word_end_s"] <= 7.2 else "warn" if a["last_word_end_s"] <= 7.4 else "fail"
    else: L["timing"] = "pass" if abs(gap) <= 0.5 else "warn" if abs(gap) <= 1.0 else "fail"
    if tail < 0.15 and L["timing"] == "pass": L["timing"] = "warn"
    L["pauses"] = "pass" if not a["pauses_over_0_5s"] else "warn"
    d = abs(a["loudness"]["integrated_lufs"] - lum); L["loudness"] = "pass" if d <= 1.5 and a["loudness"]["true_peak_dbtp"] < -1 else "warn" if d <= 3 else "fail"
    nf = [x for x in (a["noise_floor_before_dbfs"], a["noise_floor_after_dbfs"]) if x is not None]; hum = [h.get("peak_above_neighbours_db", 0) for h in (a["hum_before"], a["hum_after"])]
    L["noise_hum"] = "pass" if (not nf or max(nf) <= -50) and max(hum) < 15 else "warn"
    dp, dc = abs(a["pitch_median_hz"] / f0m - 1), abs(a["spectral_centroid_hz"] / cm - 1); L["voice"] = "pass" if dp <= 0.10 and dc <= 0.15 else "warn" if dp <= 0.2 and dc <= 0.3 else "fail"
    off = max(abs(framing["off_by_points"][k]) for k in framing["off_by_points"]); L["framing"] = "pass" if off <= 3 else "fail"
    cam = v["camera"]; L["camera"] = "pass" if max(c["mean_abs_diff_max"] for c in cam.values()) <= 3 and max((c["shift_px_max"] or 0) for c in cam.values()) <= 1.0 else "warn"
    L["mouth"] = "pass" if max(v["mouth_opening_first"], v["mouth_opening_last"]) < 0.02 else "fail"
    L["movement"] = "pass" if v["max_roll_deg"] <= 2 and v["max_head_drift_px"] <= 12 and v["head_nods"] == 0 else "warn" if v["max_roll_deg"] <= 4 and v["max_head_drift_px"] <= 20 else "fail"
    lights[n] = L
    rep[n] = dict(file=dict(name=a["file"], duration_s=a["duration_s"], resolution=f'{v["width"]}x{v["height"]}', fps=v["fps"], audio_sample_rate_hz=48000, size_mb=a["size_mb"]),
        words=dict(expected=a["expected_text"], heard=a["heard_text"], expected_count=a["word_count_expected"], heard_count=a["word_count_heard"], differences=a["differences"]),
        speech_timing=dict(first_word_start_s=a["first_word_start_s"], last_word_end_s=a["last_word_end_s"], words_per_second=a["words_per_second"], expected_end_s=a["expected_end_s"], gap_to_expected_end_s=gap, tail_after_last_word_s=tail),
        pauses_over_0_5s=a["pauses_over_0_5s"],
        loudness=dict(**a["loudness"], silence_before_s=a["silence_before_s"], silence_after_s=a["silence_after_s"], noise_floor_before_dbfs=a["noise_floor_before_dbfs"], noise_floor_after_dbfs=a["noise_floor_after_dbfs"], gaps_spectral_check=dict(before=a["hum_before"], after=a["hum_after"])),
        voice=dict(median_pitch_hz=a["pitch_median_hz"], spectral_centroid_hz=a["spectral_centroid_hz"], speaking_rate_wps=a["speaking_rate_wps"]),
        framing=framing, camera_and_background=v["camera"], mouth=dict(opening_first_frame=v["mouth_opening_first"], opening_last_frame=v["mouth_opening_last"], opening_max=v["mouth_opening_max"], unit="inner lip gap as a fraction of face height (forehead to chin)"),
        head_first_to_last_px=v["head_first_to_last_px"],
        movement=dict(max_roll_deg_vs_first_frame=v["max_roll_deg"], max_roll_abs_deg=v["max_roll_abs_deg"], max_head_drift_px=v["max_head_drift_px"], vertical_range_px=v["vertical_range_px"], head_nods=v["head_nods"], face_size_change_pct=v["face_scale_change_pct"],
                      nod_definition="a dip of at least 6 px below the 0.6 s moving average of the face centre, with at least 10 px peak-to-trough"),
        face_detector=dict(frames_without_face=v["frames_without_face"], frames_with_more_than_one_face=v["frames_with_more_than_one_face"]), traffic_lights=L)
    if n == "9": rep[n]["glance"] = v["glance"]
vt = lambda k: [A[n][k] for n in A]
def spread(k):
    x = np.array(vt(k)); m = float(np.median(x)); return dict(median=round(m, 1), min=float(x.min()), max=float(x.max()), spread_pct=round(100 * float(x.max() - x.min()) / m, 1), outliers_over_10pct_from_median=[n for n in A if abs(A[n][k] / m - 1) > 0.10])
rep["voice_table"] = dict(per_clip={n: dict(pitch_hz=A[n]["pitch_median_hz"], centroid_hz=A[n]["spectral_centroid_hz"], rate_wps=A[n]["words_per_second"], lufs=A[n]["loudness"]["integrated_lufs"]) for n in A}, pitch=spread("pitch_median_hz"), centroid=spread("spectral_centroid_hz"), rate=spread("words_per_second"), note="measure only; Arnel listens")
(R / "avatar-intake-report.json").write_text(json.dumps(rep, indent=1))
# sheet
S = B / "stills"; font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17) if Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf").exists() else ImageFont.load_default()
fs = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 14) if Path("/usr/share/fonts/opentype/inter/Inter-Bold.otf").exists() else font
RW, TH = 340, 320; WID = 4 * 180 + 700
sheet = Image.new("RGB", (WID, 10 * (TH + 24) + 40), (20, 20, 22)); d = ImageDraw.Draw(sheet)
COL = dict(pass_=(60, 200, 90), warn=(240, 190, 40), fail=(230, 70, 60))
names = dict(file="files", words="words", timing="timing", pauses="pauses", loudness="loudness", noise_hum="noise/hum", voice="voice", framing="framing", camera="camera", mouth="mouth", movement="movement")
d.text((8, 8), "Avatar intake (measure only). Stills: first, middle, mid-speech, last. Light: green pass, amber check, red off the stated limit.", fill=(235, 235, 235), font=font)
for i, n in enumerate(A):
    y = 40 + i * (TH + 24); r = rep[n]
    d.text((8, y), f"Clip {n}  {r['file']['name'][:12]}  {r['file']['duration_s']} s  speech {r['speech_timing']['first_word_start_s']}-{r['speech_timing']['last_word_end_s']} s", fill=(255, 214, 10), font=font)
    for j, nm in enumerate(("first", "middle", "mid_speech", "last")):
        sheet.paste(Image.open(S / f"clip{n}-{nm}.jpg").convert("RGB"), (j * 180, y + 22))
    L = lights[n]; x0 = 4 * 180 + 14
    for k, (key, st) in enumerate(L.items()):
        cx, cy = x0 + (k % 2) * 350, y + 28 + (k // 2) * 26
        d.ellipse([cx, cy, cx + 16, cy + 16], fill=COL["pass_" if st == "pass" else st]); d.text((cx + 24, cy), f"{names[key]}", fill=(235, 235, 235), font=fs)
    info = [f"words/s {r['speech_timing']['words_per_second']}  end gap {r['speech_timing']['gap_to_expected_end_s']:+} s  tail {r['speech_timing']['tail_after_last_word_s']} s",
            f"LUFS {r['loudness']['integrated_lufs']}  TP {r['loudness']['true_peak_dbtp']}  floor {r['loudness']['noise_floor_before_dbfs']}",
            f"head top/eyes/chin {r['framing']['head_top_pct']}/{r['framing']['eyes_pct']}/{r['framing']['chin_pct']} (ref 40/52/63)",
            f"roll {r['movement']['max_roll_deg_vs_first_frame']} deg  drift {r['movement']['max_head_drift_px']} px  nods {r['movement']['head_nods']}  mouth {r['mouth']['opening_first_frame']}/{r['mouth']['opening_last_frame']}",
            f"word differences: {[ (x['expected'], x['heard']) for x in r['words']['differences']] or 'none'}   pauses>0.5 s: {[p['seconds'] for p in r['pauses_over_0_5s']] or 'none'}"]
    for k, t in enumerate(info): d.text((x0, y + 190 + k * 22), t, fill=(200, 200, 205), font=fs)
y = 40 + 9 * (TH + 24); g = rep["9"]["glance"]
d.text((8, y), f"Clip 9 glance stills at 2.8, 3.4, 4.0, 4.6 s.  eyes down {g['eyes_down_segments_s']}  back on lens {g['eyes_back_on_lens_s']} s  last frame on lens: {g['last_frame_on_lens']}  head first to last {g['last_vs_first_head_px']} px", fill=(255, 214, 10), font=font)
for j, t in enumerate((2.8, 3.4, 4.0, 4.6)): sheet.paste(Image.open(S / f"clip9-glance-{t}.jpg").convert("RGB"), (j * 180, y + 22))
sheet.save(R / "avatar-intake-sheet.png"); print(sheet.size)
print(json.dumps(lights))
print(json.dumps({k: rep["voice_table"][k] for k in ("pitch", "centroid", "rate")}))
