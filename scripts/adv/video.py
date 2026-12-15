"""timing, base video and leveled voice (generalized from assemble_portfolio.py + assemble_portfolio_v2.py)."""
import difflib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from . import cfgmod, groq
from .clips import probe


def dur(p):
    return float(cfgmod.sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)


def speech_bounds(p, d):
    """Speech start/end from energy (whisper word ends overshoot)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "silencedetect=noise=-42dB:d=0.12", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    iv = [[s, ends[i] if i < len(ends) else d] for i, s in enumerate(starts)]
    merged = []
    for s, e in iv:
        if merged and s - merged[-1][1] < 0.03:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    lead = merged[0][1] if merged and merged[0][0] < 0.03 else 0.0
    trail = merged[-1][0] if merged and merged[-1][1] > d - 0.03 else d
    return lead, trail


def align(approved, gwords, off, tin):
    a = [cfgmod.norm(w) for w in approved.split()]
    g = [cfgmod.norm(w["word"]) for w in gwords]
    sm = difflib.SequenceMatcher(None, a, g)
    st = [w["start"] for w in gwords]; times = [None] * len(a)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal" or (a2 - a1 == b2 - b1):
            for k in range(a2 - a1):
                times[a1 + k] = st[b1 + k]
        else:
            t0 = st[b1] if b1 < len(st) else st[-1]
            t1 = st[b2] if b2 < len(st) else st[-1] + 0.3
            for k in range(a2 - a1):
                times[a1 + k] = t0 + (t1 - t0) * k / max(1, a2 - a1)
    return [dict(w=w, t=round(off + (t - tin), 3)) for w, t in zip(approved.split(), times)]


def glide_params(C):
    it = C.get("intro")
    if not it:
        return None
    h = it["head"]; s = it["scale_end"]; k = 1080 / 720   # head positions are measured on the 720x1280 sources, applied at 1080x1920
    return dict(seconds=it["seconds"], frames=it["frames"], scale_end=s,
                tx=h["low_xc"] * k - s * h["centered_xc"] * k, ty=h["low_top"] * k - s * h["centered_top"] * k)


def timing(C):
    P = C["paths"]; fps = C["format"]["fps"]; lk, tk = C["trim"]["lead_keep"], C["trim"]["tail_keep"]
    G = glide_params(C); out_lines, off = [], 0.0
    for L in C["lines"]:
        p = P["clips"] / L["clip"]
        g = groq.transcribe(p, P["groq"] / f"{cfgmod.groq_key(L['clip'])}.json")
        a_tok = [cfgmod.norm(w) for w in L["text"].split()]
        g_tok = [cfgmod.norm(w["word"]) for w in g["words"]]
        d = dur(p); lead, trail = speech_bounds(p, d)
        tin = max(0.0, lead - lk); tout = min(d, trail + tk)
        n = round((tout - tin) * fps)
        if tin + n / fps > d:
            n -= 1
        tout = tin + n / fps
        sm = difflib.SequenceMatcher(None, a_tok, g_tok)
        diffs = [(op, " ".join(a_tok[a1:a2]), " ".join(g_tok[b1:b2])) for op, a1, a2, b1, b2 in sm.get_opcodes() if op != "equal"]
        out_lines.append(dict(line=L["id"], file=L["clip"], approved=L["text"], whisper=g["text"].strip(), clip_duration=round(d, 3),
                              speech_start=round(lead, 3), speech_end=round(trail, 3), trim_in=round(tin, 3), trim_out=round(tout, 3),
                              offset=round(off, 4), length=round(n / fps, 4), diffs=diffs, words=align(L["text"], g["words"], off, tin)))
        off += n / fps
        if G and L["id"] == C["intro"]["line"]:
            off += G["seconds"]
    glide = None
    if G:
        l1 = next(x for x in out_lines if x["line"] == C["intro"]["line"])
        gs = l1["offset"] + l1["length"]
        glide = dict(start=round(gs, 4), end=round(gs + G["seconds"], 4), frames=G["frames"], scale_end=G["scale_end"], tx=round(G["tx"], 2), ty=round(G["ty"], 2))
    sp = out_lines[-1]["offset"] + out_lines[-1]["length"]
    res = dict(glide=glide, end_hold=C["end_hold_seconds"], speech_end=round(sp, 4), total=round(sp + C["end_hold_seconds"], 4), lines=out_lines)
    P["timing"].mkdir(parents=True, exist_ok=True)
    (P["timing"] / ("timing-fresh.json" if C.get("timing_lock") else "timing.json")).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    print(f"timing: {len(out_lines)} lines, speech end {res['speech_end']} s, total {res['total']} s, glide {glide}")
    for it in out_lines:
        print(f"  line {it['line']} {it['file'][:30]:<30} at {it['offset']:>8} len {it['length']:>7}" + (f"  diffs={it['diffs']}" if it["diffs"] else ""))
    lock = C.get("timing_lock")
    if lock and Path(P["root"] / lock).exists():
        old = json.loads((P["root"] / lock).read_text())
        m = max(max(abs(a["offset"] - b["offset"]), abs(a["length"] - b["length"])) for a, b in zip(out_lines, old["lines"]))
        mt = max(abs(w["t"] - v["t"]) for a, b in zip(out_lines, old["lines"]) for w, v in zip(a["words"], b["words"]))
        print(f"vs locked {lock}: total {res['total']} vs {old['total']}; max offset/length diff {m*1000:.1f} ms; max word-time diff {mt*1000:.1f} ms")
        print("  (graphics/base/audio use the LOCK so the released video stays reproducible; delete timing_lock from project.json to use the fresh timing)")


def load_timing(C):
    return json.loads(C["paths"]["timing_file"].read_text())


def ease(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def glide_frames(C, tm, work):
    fps = C["format"]["fps"]; g = tm["glide"]; N = g["frames"]; S = g["scale_end"]; TX, TY = g["tx"], g["ty"]
    gl = C["intro"]; secs = N / fps
    l1 = next(x for x in tm["lines"] if x["line"] == gl["line"]); l2 = tm["lines"][tm["lines"].index(l1) + 1]
    G = work / "glide"; G.mkdir(parents=True, exist_ok=True)
    tmp = work / "g_src"; tmp.mkdir(exist_ok=True)
    for f in tmp.glob("*.png"):
        f.unlink()
    P = C["paths"]["clips"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(l1["trim_out"]), "-i", str(P / l1["file"]), "-t", str(gl["seconds"]),
                    "-vf", f"fps={fps},scale=1080:1920:flags=lanczos", str(tmp / "%03d.png")], check=True)
    srcs = sorted(tmp.glob("*.png"))
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(l2["trim_in"]), "-i", str(P / l2["file"]), "-frames:v", "1",
               "-vf", "scale=1080:1920:flags=lanczos", str(work / "g_target.png")])
    target = np.array(Image.open(work / "g_target.png").convert("RGB")).astype(np.float32)
    for k in range(N):
        e = ease(k / N)
        img = Image.open(srcs[min(k, len(srcs) - 1)]).convert("RGB")
        s = 1 + (S - 1) * e
        w, h = round(1080 * s), round(1920 * s)
        tx, ty = round(TX * e), round(TY * e)
        rs = np.array(img.resize((w, h), Image.LANCZOS)).astype(np.float32)
        row = rs[0]
        left = np.repeat(row[:1], max(tx, 0), axis=0)
        right = np.repeat(row[-1:], max(1080 - tx - w, 0), axis=0)
        rowfull = np.concatenate([left, row, right], axis=0)[:1080]
        canvas = np.broadcast_to(rowfull[None], (1920, 1080, 3)).copy()
        y0, y1 = max(ty, 0), min(ty + h, 1920); x0, x1 = max(tx, 0), min(tx + w, 1080)
        piece = rs[y0 - ty:y1 - ty, x0 - tx:x1 - tx]
        alpha = np.ones((piece.shape[0], piece.shape[1], 1), np.float32); feather = 48
        if x0 > 0:
            alpha[:, :feather] *= np.linspace(0, 1, feather, dtype=np.float32)[None, :, None]
        if x1 < 1080:
            alpha[:, -feather:] *= np.linspace(1, 0, feather, dtype=np.float32)[None, :, None]
        region = canvas[y0:y1, x0:x1]
        canvas[y0:y1, x0:x1] = region * (1 - alpha) + piece * alpha
        out = canvas * (1 - e) + target * e
        Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(G / f"{k:03d}.png")
    return G


def base(C):
    """Trim + join the clips (+ glide) into .build/<p>/base.mp4 (silent), at exact whole-frame lengths."""
    P = C["paths"]; fps = C["format"]["fps"]; tm = load_timing(C); work = P["build"] / "work"; work.mkdir(parents=True, exist_ok=True)
    inputs, vparts, order, k = [], [], [], 0
    gl = tm.get("glide"); G = glide_frames(C, tm, work) if gl else None
    for it in tm["lines"]:
        n = round(it["length"] * fps); last = it is tm["lines"][-1]
        inputs += ["-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(P["clips"] / it["file"])]
        extra = round(tm["end_hold"] * fps) if last else 0
        v = f"[{k}:v]setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,fps={fps},setsar=1,format=yuv420p,"
        if k == 0:
            v += f"trim=end_frame={n},setpts=PTS-STARTPTS"
        else:
            v += f"tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={n},setpts=PTS-STARTPTS"
        if extra:
            v += f",tpad=stop_mode=clone:stop_duration={extra / fps:.6f}"
        vparts.append(v + f"[v{k}]"); order.append(k); k += 1
        if gl and it["line"] == C["intro"]["line"]:
            inputs += ["-framerate", str(fps), "-i", str(G / "%03d.png")]
            vparts.append(f"[{k}:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p,trim=end_frame={gl['frames']},setpts=PTS-STARTPTS[v{k}]")
            order.append(k); k += 1
    cat = "".join(f"[v{i}]" for i in order) + f"concat=n={len(order)}:v=1:a=0[v]"
    out = P["build"] / "base.mp4"
    cfgmod.sh(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(vparts + [cat]), "-map", "[v]", "-c:v", "libx264", "-crf", "16",
               "-preset", "medium", "-g", str(fps), "-pix_fmt", "yuv420p", "-r", str(fps), "-an", str(out)])
    print(f"base: {out.relative_to(P['root'])} {dur(out):.4f} s (expected {tm['total']})")


def loudnorm_filter(path, i_target=-14.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"loudnorm=I={i_target}:TP=-1.5:LRA=11:print_format=json",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):])
    return (f"loudnorm=I={i_target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def voice(C):
    """Leveled voice (each clip two-pass loudnorm) + silence over the glide, exact length of the video -> .build/<p>/voice.wav."""
    P = C["paths"]; fps = C["format"]["fps"]; tm = load_timing(C); work = P["build"] / "work"; work.mkdir(parents=True, exist_ok=True)
    tgt = C["audio"]["target_lufs"]
    parts = []
    for it in tm["lines"]:
        src = P["clips"] / it["file"]; n = round(it["length"] * fps); last = it is tm["lines"][-1]
        tmp = work / f"line{it['line']}_trim.wav"
        cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000", str(tmp)])
        af = loudnorm_filter(tmp, tgt)
        extra = round(tm["end_hold"] * fps) if last else 0
        da = (n + extra) / fps; o = work / f"line{it['line']}.wav"
        cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(src), "-vn", "-af",
                   f"{af},aresample=48000,apad=whole_len={round(da * 48000)},atrim=end_sample={round(da * 48000)},asetpts=PTS-STARTPTS",
                   "-ac", "2", "-ar", "48000", str(o)])
        parts.append(o)
        if tm.get("glide") and it["line"] == C["intro"]["line"]:
            s = work / "glide.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{C['intro']['seconds']:.6f}", str(s)])
            parts.append(s)
    lst = work / "voice_list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(P["build"] / "voice.wav")])
    print(f"voice: {dur(P['build'] / 'voice.wav'):.4f} s (expected {tm['total']})")
