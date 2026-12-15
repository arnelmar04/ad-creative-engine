#!/usr/bin/env python3
"""ai-ad-portfolio v2: centered intro + glide, glass graphics, synthesized sound and music.

    python3 scripts/assemble_portfolio_v2.py analyze   # timeline + word times + effect beats -> timing-v2.json
    python3 scripts/assemble_portfolio_v2.py base      # glide frames + avatar video (assets/base-v2.mp4 in the v2 project)
    python3 scripts/assemble_portfolio_v2.py voice     # leveled voice track (voice-v2.wav)
    python3 scripts/assemble_portfolio_v2.py audio     # sfx + music + final mix (mix-v2.wav)   [see audio section]

v1 is never touched. Groq word times for lines 2-7 are reused from v1 (same clips); line 1 is the new centered clip.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("v1", ROOT / "scripts" / "assemble_portfolio.py")
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)

PROJ = ROOT / "assets" / "ai-ad-portfolio"
TIMING_DIR = ROOT / "output" / "ai-ad-portfolio" / "timing"
V1 = json.loads((TIMING_DIR / "timing.json").read_text())
T2 = TIMING_DIR / "timing-v2.json"
V2DIR = ROOT / "output" / "ai-ad-portfolio" / "v2"
WORK = Path("/tmp/claude-0/s/945749014771/scratchpad/v2")
FPS = 30
GLIDE_S = 0.6
GLIDE_N = 18
L1_CLIP = "108286137_1797338483551231.mp4"   # new centered line 1
# glide target, measured on the 720x1280 sources (skin-mask head detection):
#   centered clip: head top y=326, cranium width ~205, centre x ~314
#   low clips 2-7: head top y=766, cranium width ~154, centre x ~306   -> scale 0.75
S_END = 0.75
HEAD_TOP_C, HEAD_XC_C = 326 * 1.5, 314.5 * 1.5     # in 1080x1920 coordinates
HEAD_TOP_L, HEAD_XC_L = 766 * 1.5, 306.0 * 1.5
TY = HEAD_TOP_L - S_END * HEAD_TOP_C
TX = HEAD_XC_L - S_END * HEAD_XC_C


def sh(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def ease(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def align_words(approved, gwords, off, tin):
    a_tok = [v1.norm(w) for w in approved.split()]
    g_tok = [v1.norm(w["word"]) for w in gwords]
    import difflib
    sm = difflib.SequenceMatcher(None, a_tok, g_tok)
    starts = [w["start"] for w in gwords]
    times = [None] * len(a_tok)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal" or (a2 - a1 == b2 - b1):
            for k in range(a2 - a1):
                times[a1 + k] = starts[b1 + k]
        else:
            t0 = starts[b1] if b1 < len(starts) else starts[-1]
            t1 = starts[b2] if b2 < len(starts) else starts[-1] + 0.3
            for k in range(a2 - a1):
                times[a1 + k] = t0 + (t1 - t0) * k / max(1, (a2 - a1))
    return [dict(w=w, t=round(off + (t - tin), 3)) for w, t in zip(approved.split(), times)], sm


def analyze():
    lines = v1.approved_lines()
    p = PROJ / "clips" / L1_CLIP
    g = json.loads((TIMING_DIR / "groq" / "108286137.json").read_text())
    approved = lines[0]
    a_tok = [v1.norm(w) for w in approved.split()]
    g_tok = [v1.norm(w["word"]) for w in g["words"]]
    assert a_tok == g_tok, ("line 1 centered clip does not match the approved line", a_tok, g_tok)
    dur = v1.probe_duration(p)
    lead, trail = v1.speech_bounds(p, dur)
    tin = max(0.0, lead - v1.LEAD_KEEP)
    tout = min(dur, trail + v1.TAIL_KEEP)
    n = round((tout - tin) * FPS)
    if tin + n / FPS > dur:
        n -= 1
    tout = tin + n / FPS
    words, _ = align_words(approved, g["words"], 0.0, tin)
    l1 = dict(line=1, file=L1_CLIP, approved=approved, whisper=g["text"].strip(), clip_duration=round(dur, 3),
              speech_start=round(lead, 3), speech_end=round(trail, 3), trim_in=round(tin, 3), trim_out=round(tout, 3),
              offset=0.0, length=round(n / FPS, 4), words=words)
    glide_start = l1["length"]
    glide_end = glide_start + GLIDE_S
    delta = glide_end - V1["lines"][1]["offset"]
    out_lines = [l1]
    for it in V1["lines"][1:]:
        it2 = json.loads(json.dumps(it))
        it2["offset"] = round(it["offset"] + delta, 4)
        for w in it2["words"]:
            w["t"] = round(w["t"] + delta, 3)
        out_lines.append(it2)
    speech_end = out_lines[-1]["offset"] + out_lines[-1]["length"]
    total = speech_end + v1.END_HOLD
    out = dict(glide=dict(start=round(glide_start, 4), end=round(glide_end, 4), frames=GLIDE_N, scale_end=S_END,
                          tx=round(TX, 2), ty=round(TY, 2)),
               end_hold=v1.END_HOLD, speech_end=round(speech_end, 4), total=round(total, 4), lines=out_lines)
    T2.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("glide", out["glide"])
    for it in out_lines:
        print(it["line"], it["offset"], it["length"])
    print("speech end", out["speech_end"], "total", out["total"])


def load():
    return json.loads(T2.read_text())


def glide_frames(tm):
    G = WORK / "glide"
    G.mkdir(parents=True, exist_ok=True)
    l1 = tm["lines"][0]
    l2 = tm["lines"][1]
    src1 = PROJ / "clips" / l1["file"]
    src2 = PROJ / "clips" / l2["file"]
    # real frames of line 1 after its speech (then the last one is held)
    tmp = WORK / "g_src"
    tmp.mkdir(exist_ok=True)
    for f in tmp.glob("*.png"):
        f.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(l1["trim_out"]), "-i", str(src1), "-t", str(GLIDE_S),
                    "-vf", f"fps={FPS},scale=1080:1920:flags=lanczos", str(tmp / "%03d.png")], check=True)
    srcs = sorted(tmp.glob("*.png"))
    sh(["ffmpeg", "-v", "error", "-y", "-ss", str(l2["trim_in"]), "-i", str(src2), "-frames:v", "1",
        "-vf", "scale=1080:1920:flags=lanczos", str(WORK / "g_target.png")])
    target = np.array(Image.open(WORK / "g_target.png").convert("RGB")).astype(np.float32)
    for k in range(GLIDE_N):
        u = k / GLIDE_N
        e = ease(u)
        img = Image.open(srcs[min(k, len(srcs) - 1)]).convert("RGB")
        s = 1 + (S_END - 1) * e
        w, h = round(1080 * s), round(1920 * s)
        tx, ty = round(TX * e), round(TY * e)
        rs = np.array(img.resize((w, h), Image.LANCZOS)).astype(np.float32)
        # wall extension: the clip's own top row, extended across the width and repeated upward (no seam)
        row = rs[0]
        left = np.repeat(row[:1], max(tx, 0), axis=0)
        right = np.repeat(row[-1:], max(1080 - tx - w, 0), axis=0)
        rowfull = np.concatenate([left, row, right], axis=0)[:1080]
        canvas = np.broadcast_to(rowfull[None], (1920, 1080, 3)).copy()
        # paste the moving clip, feathering its left/right edges where it no longer reaches the frame edge
        y0, y1 = max(ty, 0), min(ty + h, 1920)
        x0, x1 = max(tx, 0), min(tx + w, 1080)
        piece = rs[y0 - ty:y1 - ty, x0 - tx:x1 - tx]
        alpha = np.ones((piece.shape[0], piece.shape[1], 1), np.float32)
        feather = 48
        if x0 > 0:
            alpha[:, :feather] *= np.linspace(0, 1, feather, dtype=np.float32)[None, :, None]
        if x1 < 1080:
            alpha[:, -feather:] *= np.linspace(1, 0, feather, dtype=np.float32)[None, :, None]
        region = canvas[y0:y1, x0:x1]
        canvas[y0:y1, x0:x1] = region * (1 - alpha) + piece * alpha
        out = canvas * (1 - e) + target * e
        Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(G / f"{k:03d}.png")
    return G


def base():
    tm = load()
    WORK.mkdir(parents=True, exist_ok=True)
    G = glide_frames(tm)
    inputs, vparts = [], []
    k = 0
    l1 = tm["lines"][0]
    n1 = round(l1["length"] * FPS)
    inputs += ["-ss", str(l1["trim_in"]), "-t", f"{n1 / FPS:.6f}", "-i", str(PROJ / "clips" / l1["file"])]
    vparts.append(f"[0:v]setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps={FPS},setsar=1,format=yuv420p,"
                  f"trim=end_frame={n1},setpts=PTS-STARTPTS[v0]")
    inputs += ["-framerate", str(FPS), "-i", str(G / "%03d.png")]
    vparts.append(f"[1:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p,trim=end_frame={GLIDE_N},setpts=PTS-STARTPTS[v1]")
    for j, it in enumerate(tm["lines"][1:], start=2):
        n = round(it["length"] * FPS)
        inputs += ["-ss", str(it["trim_in"]), "-t", f"{n / FPS:.6f}", "-i", str(PROJ / "clips" / it["file"])]
        extra = round(tm["end_hold"] * FPS) if it["line"] == 7 else 0
        v = (f"[{j}:v]setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps={FPS},setsar=1,format=yuv420p,"
             f"tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={n},setpts=PTS-STARTPTS")
        if extra:
            v += f",tpad=stop_mode=clone:stop_duration={extra / FPS:.6f}"
        vparts.append(v + f"[v{j}]")
    cat = "".join(f"[v{i}]" for i in range(8)) + "concat=n=8:v=1:a=0[v]"
    out = V2DIR / "assets" / "base-v2.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    sh(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(vparts + [cat]), "-map", "[v]",
        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-g", str(FPS), "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-an", str(out)])
    print("base", out, v1.probe_duration(out), "expected", tm["total"])


def voice():
    tm = load()
    WORK.mkdir(parents=True, exist_ok=True)
    parts = []
    def silence(dur, name):
        p = WORK / name
        sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{dur:.6f}", str(p)])
        return p
    for it in tm["lines"]:
        src = PROJ / "clips" / it["file"]
        n = round(it["length"] * FPS)
        tmp = WORK / f"v2line{it['line']}_trim.wav"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / FPS:.6f}", "-i", str(src),
            "-vn", "-ac", "2", "-ar", "48000", str(tmp)])
        af = v1.loudnorm_filter(tmp)
        extra = round(tm["end_hold"] * FPS) if it["line"] == 7 else 0
        dur_a = (n + extra) / FPS
        out = WORK / f"v2line{it['line']}.wav"
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / FPS:.6f}", "-i", str(src), "-vn",
            "-af", f"{af},aresample=48000,apad=whole_len={round(dur_a * 48000)},atrim=end_sample={round(dur_a * 48000)},asetpts=PTS-STARTPTS",
            "-ac", "2", "-ar", "48000", str(out)])
        parts.append(out)
        if it["line"] == 1:
            parts.append(silence(GLIDE_S, "v2glide.wav"))
    lst = WORK / "v2voice_list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(WORK / "voice-v2.wav")])
    print("voice", v1.probe_duration(WORK / "voice-v2.wav"), "expected", tm["total"])


if __name__ == "__main__":
    {"analyze": analyze, "base": base, "voice": voice}[sys.argv[1]]()
