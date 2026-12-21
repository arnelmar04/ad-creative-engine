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


def align(approved, gwords, off, tin, shift=None, tmap=None):
    """Word times on the output timeline. `shift` = (split_t, seconds): words spoken at or after source time split_t move later by `seconds` (the glide)."""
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
    if tmap:   # pause-cut timeline: source time -> seconds into the line (cuts and the glide already applied)
        return [dict(w=w, t=round(off + tmap(t), 3)) for w, t in zip(approved.split(), times)]
    return [dict(w=w, t=round(off + (t - tin) + (shift[1] if shift and t >= shift[0] else 0.0), 3)) for w, t in zip(approved.split(), times)]


def _seq_len(segs, X):
    return sum(b - a for a, b in segs) - X * (len(segs) - 1)


def leveled_silences(C, p, d, noise_db):
    """Silent intervals of a clip measured on its leveled audio (the same loudnorm gain the final voice gets)."""
    af = level_filter(C, p)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", f"{af},silencedetect=noise={noise_db}dB:d=0.1", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return [(max(0.0, s_), en[i] if i < len(en) else d) for i, s_ in enumerate(st)]


def _fit(C, line_id):
    """Optional per-line crop of the 720x1280 source before the 1080x1920 scale: project.json crop {"<line>": {zoom, anchor_x left|center|right, anchor_y top|center|bottom}}.
    Returns "crop=...," (with trailing comma) or ""."""
    c = (C.get("crop") or {}).get(str(line_id))
    if not c or c.get("zoom", 1) <= 1:
        return ""
    W, H = 720, 1280; z = c["zoom"]; w = int(W / z) // 2 * 2; h = int(H / z) // 2 * 2
    x = {"left": 0, "center": (W - w) // 2, "right": W - w}[c.get("anchor_x", "center")]
    y = {"top": 0, "center": (H - h) // 2, "bottom": H - h}[c.get("anchor_y", "center")]
    return f"crop={w}:{h}:{x}:{y},"


def _xf(C):
    """Cross-dissolve frames at a pause cut. trim.pause_cut.hard = true makes every cut a hard jump cut (0 frames)."""
    pc = C["trim"]["pause_cut"]
    return 0 if pc.get("hard") else pc["xfade_frames"]


def plan_cuts(C, p, d, gwords, split_idx=None, line_id=None):
    """Pause cutting on the frame grid. Every silence longer than trim.pause_cut.min_s keeps `keep_frames` frames each side and the two sides cross-dissolve
    over `xfade_frames` (silence left = 2*keep - xfade frames). Clip edges keep lead_frames / tail_frames. Returns frame numbers relative to the trimmed start."""
    import math
    pc = C["trim"]["pause_cut"]; fps = C["video"]["fps"]; K, X = pc["keep_frames"], _xf(C)
    KA, KB = pc.get("keep_pair") or (K, K)   # optional asymmetric frames kept before / after each cut
    raw = leveled_silences(C, p, d, pc["noise_db"]); last_f = int(d * fps) - 1
    iv = []
    for a_, b_ in raw:   # a blip shorter than 60 ms between two silences does not break the pause
        if iv and a_ - iv[-1][1] < 0.06:
            iv[-1] = (iv[-1][0], b_)
        else:
            iv.append((a_, b_))
    Fin, Fout = 0, last_f
    if iv and iv[0][0] < 0.03:
        Fin = max(0, math.floor(iv[0][1] * fps) - pc["lead_frames"])
    if iv and iv[-1][1] > d - 0.1:
        Fout = min(last_f, math.ceil(iv[-1][0] * fps) + pc["tail_frames"])
    cuts = []
    for s_, e_ in iv:
        if s_ < 0.03 or e_ > d - 0.1 or e_ - s_ <= pc["min_s"]:
            continue
        f0, f1 = math.ceil(s_ * fps), math.floor(e_ * fps)
        if f1 - f0 > KA + KB and Fin < f0 + KA and f1 - KB < Fout:
            cuts.append([f0, f1, s_, e_, KA, KB])
    for mc in C["trim"].get("manual_cuts", []):   # {"line": N, "start_frame": a, "end_frame": b, "audio_xfade_ms": 25}: remove frames [a, b) of the 30 fps clip timeline (hard video cut)
        if mc["line"] == line_id:
            cuts.append([mc["start_frame"], mc["end_frame"], mc["start_frame"] / fps, mc["end_frame"] / fps, 0, 0, mc.get("audio_xfade_ms", 25)])
    cuts.sort(key=lambda c: c[0])
    groups_at = None
    if split_idx is not None:   # the glide sits inside the cut that holds the pause after the split word
        w0, w1 = gwords[split_idx], gwords[split_idx + 1] if split_idx + 1 < len(gwords) else None
        lo = w0["start"] + 0.1; hi = w1["start"] if w1 else w0["end"]
        j = next((i for i, c in enumerate(cuts) if c[0] / fps < hi and c[1] / fps > lo), None)
        if j is None:
            raise SystemExit(f"pause cut: no cuttable pause after the glide word in {p.name} (words {[(w['word'], w['start']) for w in gwords[split_idx:split_idx+2]]})")
        cuts[j][4] = pc.get("glide_pre_frames", K); cuts[j][5] = pc.get("glide_post_frames", K)   # the glide starts right after the last voiced sound
        groups_at = j
    segs, cur = [], Fin
    for f0, f1, _, _, ka, kb, *_ in cuts:
        segs.append([cur, f0 + ka]); cur = f1 - kb
    segs.append([cur, Fout + 1])
    segs = [[a - Fin, b - Fin] for a, b in segs]
    groups = [segs]; glide_ref = None
    if groups_at is not None:
        groups = [segs[:groups_at + 1], segs[groups_at + 1:]]; glide_ref = segs[groups_at][1]
    afx = [(c[6] if len(c) > 6 else 0) for c in cuts]
    return dict(Fin=Fin, Fout=Fout, groups=groups, glide_ref=glide_ref, **({"audio_xf_ms": afx} if any(afx) else {}), silences=[[round(a, 3), round(b, 3)] for a, b in iv],
                cuts=[dict(src_start=round(c[2], 3), src_end=round(c[3], 3), f0=c[0] - Fin, f1=c[1] - Fin) for c in cuts])


def _map_time(groups, X, fps, gl_frames, f):
    """Line-relative source frame (float) -> seconds into the line on the cut timeline (glide frames sit between group 0 and group 1)."""
    base = 0
    for gi, segs in enumerate(groups):
        cum = 0
        for si, (a, b) in enumerate(segs):
            if f < b:
                return (base + cum + max(0.0, f - a)) / fps
            cum += b - a - X
        base += _seq_len(segs, X) + (gl_frames if gi == 0 and len(groups) > 1 else 0)
    return base / fps


def glide_params(C):
    it = C.get("intro")
    if not it:
        return None
    if it.get("glide") is False:   # intro.glide = false: no glide, no shrunken inset (the head numbers stay for the face zone)
        return None
    h = it["head"]; s = it["scale_end"]; k = 1080 / 720   # head positions are measured on the 720x1280 sources, applied at 1080x1920
    return dict(seconds=it["seconds"], frames=it["frames"], scale_end=s,
                tx=h["low_xc"] * k - s * h["centered_xc"] * k, ty=h["low_top"] * k - s * h["centered_top"] * k)


def timing(C):
    P = C["paths"]; fps = C["video"]["fps"]; lk, tk = C["trim"]["lead_keep"], C["trim"]["tail_keep"]
    G = glide_params(C); out_lines, off = [], 0.0
    if C["trim"].get("pause_cut") and G and not C["intro"].get("split_after_word"):
        raise SystemExit("trim.pause_cut needs the split glide (intro.split_after_word)")
    for L in C["lines"]:
        p = P["clips"] / L["clip"]
        g = groq.transcribe(p, P["groq"] / f"{cfgmod.groq_key(L['clip'])}.json")
        a_tok = [cfgmod.norm(w) for w in L["text"].split()]
        g_tok = [cfgmod.norm(w["word"]) for w in g["words"]]
        d = dur(p); lead, trail = speech_bounds(p, d)
        pcut = C["trim"].get("pause_cut"); plan = None
        if pcut:
            si = None
            if G and L["id"] == C["intro"]["line"] and C["intro"].get("split_after_word"):
                key = cfgmod.norm(C["intro"]["split_after_word"])
                si = next((i for i, w in enumerate(g["words"]) if cfgmod.norm(w["word"]) == key), None)
                if si is None:
                    raise SystemExit(f"intro.split_after_word {key!r} not found in the transcript of line {L['id']}")
            plan = plan_cuts(C, p, d, g["words"], si, L["id"])
            tin = plan["Fin"] / fps; tout = (plan["Fout"] + 1) / fps
            n = sum(_seq_len(gs, _xf(C)) for gs in plan["groups"])
        else:
            tin = max(0.0, lead - lk); tout = min(d, trail + tk)
            n = round((tout - tin) * fps)
            if tin + n / fps > d:
                n -= 1
            tout = tin + n / fps
        sm = difflib.SequenceMatcher(None, a_tok, g_tok)
        diffs = [(op, " ".join(a_tok[a1:a2]), " ".join(g_tok[b1:b2])) for op, a1, a2, b1, b2 in sm.get_opcodes() if op != "equal"]
        cutw = [cfgmod.norm(w) for w in L.get("cut_words", [])]   # words in the uploaded clip that the cut removes on purpose (line["cut_words"])
        if cutw:
            diffs = [x for x in diffs if not (x[0] == "insert" and x[2].split() == cutw)]
        split_n, shift = None, None
        if plan:
            X = _xf(C)
            split_n = _seq_len(plan["groups"][0], X) if len(plan["groups"]) > 1 else None
            tmap = lambda t, _p=plan, _tin=tin: _map_time(_p["groups"], X, fps, G["frames"] if G else 0, (t - _tin) * fps)
        elif G and L["id"] == C["intro"]["line"] and C["intro"].get("split_after_word"):
            # the glide happens inside this line, right after this word (speech pauses for the glide); the clip is cut at the pause
            key = cfgmod.norm(C["intro"]["split_after_word"]); gw = g["words"]
            idx = next((i for i, w in enumerate(gw) if cfgmod.norm(w["word"]) == key), None)
            if idx is None:
                raise SystemExit(f"intro.split_after_word {key!r} not found in the transcript of line {L['id']}: {[w['word'] for w in gw]}")
            nxt = gw[idx + 1]["start"] if idx + 1 < len(gw) else gw[idx]["end"]
            split_t = max(gw[idx]["start"] + 0.1, nxt - 0.06)
            split_n = round((split_t - tin) * fps)
            if not 0 < split_n < n:
                raise SystemExit(f"intro split at {split_t:.2f} s falls outside the trimmed clip of line {L['id']}")
            shift = (tin + split_n / fps, G["seconds"])
        words_ = align(L["text"], g["words"], off, tin, shift, tmap if plan else None)
        for ov in C.get("word_time_overrides", []):   # [{"line": 1, "index": 17, "word": "so", "t": 5.80}]: caption onset of one word, seconds on the output timeline
            if ov["line"] == L["id"]:
                w_ = words_[ov["index"]]
                if ov.get("word") and cfgmod.norm(ov["word"]) != cfgmod.norm(w_["w"]):
                    raise SystemExit(f"word_time_overrides: line {L['id']} word {ov['index']} is {w_['w']!r}, not {ov['word']!r}")
                w_["t"] = round(ov["t"], 3)
        out_lines.append(dict(line=L["id"], file=L["clip"], approved=L["text"], whisper=g["text"].strip(), clip_duration=round(d, 3),
                              speech_start=round(lead, 3), speech_end=round(trail, 3), trim_in=round(tin, 3), trim_out=round(tout, 3),
                              offset=round(off, 4), length=round(n / fps, 4), diffs=diffs, words=words_,
                              **({"split_frames": split_n} if split_n else {}),
                              **({"groups": plan["groups"], "glide_ref": plan["glide_ref"], "cuts": plan["cuts"], "silences": plan["silences"]} if plan else {}),
                              **({"audio_xf_ms": plan["audio_xf_ms"]} if plan and plan.get("audio_xf_ms") else {})))
        off += n / fps
        if G and L["id"] == C["intro"]["line"]:
            off += G["seconds"]
    glide = None
    if G:
        l1 = next(x for x in out_lines if x["line"] == C["intro"]["line"])
        gs = l1["offset"] + (l1["split_frames"] / fps if l1.get("split_frames") else l1["length"])
        glide = dict(start=round(gs, 4), end=round(gs + G["seconds"], 4), frames=G["frames"], scale_end=G["scale_end"], tx=round(G["tx"], 2), ty=round(G["ty"], 2),
                     **({"split": True} if l1.get("split_frames") else {}))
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


def _moved(img, e, S, TX, TY, smooth=0):
    """The centered frame scaled to 1+(S-1)e and slid by e*(TX, TY); the wall is extended from the top row with a 48 px feather."""
    s = 1 + (S - 1) * e
    w, h = round(1080 * s), round(1920 * s)
    tx, ty = round(TX * e), round(TY * e)
    rs = np.array(img.resize((w, h), Image.LANCZOS)).astype(np.float32)
    row = rs[0]
    left = np.repeat(row[:1], max(tx, 0), axis=0)
    right = np.repeat(row[-1:], max(1080 - tx - w, 0), axis=0)
    rowfull = np.concatenate([left, row, right], axis=0)[:1080]
    if smooth:  # split mode holds this for seconds: blur the extended wall along x so it has no vertical streaks
        k = np.exp(-0.5 * (np.arange(-3 * smooth, 3 * smooth + 1) / smooth) ** 2); k /= k.sum()
        pad = np.pad(rowfull, ((3 * smooth, 3 * smooth), (0, 0)), mode="edge")
        rowfull = np.stack([np.convolve(pad[:, c], k, mode="valid") for c in range(3)], axis=1)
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
    return canvas


def glide_split_frames(C, tm, work):
    """Glide inside line `intro.line` (intro.split_after_word): a frozen frame at the split slides centered -> low over `frames` frames (no crossfade),
    then the rest of the line plays from the same centered clip held in the low position. Returns (glide dir, rest-of-line dir)."""
    fps = C["video"]["fps"]; g = tm["glide"]; N = g["frames"]; S = g["scale_end"]; TX, TY = g["tx"], g["ty"]
    l1 = next(x for x in tm["lines"] if x["line"] == C["intro"]["line"]); nA = l1["split_frames"]; nB = round(l1["length"] * fps) - nA
    if l1.get("groups"):   # pause cuts: the freeze frame is the last kept frame before the glide, the rest of the line starts at the same frame
        nA = l1["glide_ref"]; nB = max(b for a, b in l1["groups"][1]) - nA
    P = C["paths"]["clips"]; tsplit = l1["trim_in"] + nA / fps
    G = work / "glide"; R = work / "glide_rest"; tmp = work / "g_src"
    for d_ in (G, R, tmp):
        d_.mkdir(parents=True, exist_ok=True)
        for f in d_.glob("*.png"):
            f.unlink()
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{tsplit:.6f}", "-i", str(P / l1["file"]), "-frames:v", "1",
               "-vf", "scale=1080:1920:flags=lanczos", str(tmp / "freeze.png")])
    frozen = Image.open(tmp / "freeze.png").convert("RGB")
    for k in range(N):
        Image.fromarray(np.clip(_moved(frozen, ease(k / N), S, TX, TY, 40) + 0.5, 0, 255).astype(np.uint8)).save(G / f"{k:03d}.png")
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{tsplit:.6f}", "-i", str(P / l1["file"]), "-frames:v", str(nB),
               "-vf", f"fps={fps},scale=1080:1920:flags=lanczos", str(tmp / "%03d.png")])
    for i, f in enumerate(sorted(tmp.glob("[0-9]*.png"))):
        Image.fromarray(np.clip(_moved(Image.open(f).convert("RGB"), 1.0, S, TX, TY, 40) + 0.5, 0, 255).astype(np.uint8)).save(R / f"{i:03d}.png")
    return G, R


def glide_frames(C, tm, work):
    fps = C["video"]["fps"]; g = tm["glide"]; N = g["frames"]; S = g["scale_end"]; TX, TY = g["tx"], g["ty"]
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
        canvas = _moved(img, e, S, TX, TY)
        out = canvas * (1 - e) + target * e
        Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(G / f"{k:03d}.png")
    return G


def _vchain(src, segs, X, fps, tag, r0=0, punch=None):
    """Filter strings: cut `segs` (frames, minus r0) from the 30 fps stream [src] and cross-dissolve the joins over X frames. Returns (parts, label, frames)."""
    m = len(segs); parts = []
    if m == 1:
        a, b = segs[0]
        return [f"[{src}]trim=start_frame={a - r0}:end_frame={b - r0},setpts=PTS-STARTPTS[{tag}]"], tag, b - a
    parts.append(f"[{src}]split={m}" + "".join(f"[{tag}i{i}]" for i in range(m)))
    for i, (a, b) in enumerate(segs):
        pf = f",{punch}" if punch and i >= 1 else ""   # punch-in on every segment after the first cut
        parts.append(f"[{tag}i{i}]trim=start_frame={a - r0}:end_frame={b - r0},setpts=PTS-STARTPTS{pf}[{tag}t{i}]")
    if X == 0:   # hard jump cuts
        parts.append("".join(f"[{tag}t{i}]" for i in range(m)) + f"concat=n={m}:v=1:a=0[{tag}]")
        return parts, tag, sum(b - a for a, b in segs)
    cur, ln = f"{tag}t0", segs[0][1] - segs[0][0]
    for i in range(1, m):
        nxt = f"{tag}x{i}" if i < m - 1 else tag
        parts.append(f"[{cur}][{tag}t{i}]xfade=transition=fade:duration={X / fps:.6f}:offset={(ln - X) / fps:.6f}[{nxt}]")
        ln += segs[i][1] - segs[i][0] - X; cur = nxt
    return parts, tag, ln


def _punch(C, line_id):
    """intro.punch_in {line, percent, anchor [x, y]}: scale up by `percent` and crop back to 1080x1920 around the anchor (the anchor pixel does not move). Filter string or None."""
    it_ = C.get("intro") or {}
    pi = next((q for q in [it_.get("punch_in")] + list(it_.get("punch_ins") or []) if q and q.get("line", it_.get("line")) == line_id), None)
    if not pi:
        return None
    z = 1 + pi["percent"] / 100.0; W2, H2 = round(1080 * z), round(1920 * z); ax, ay = pi["anchor"]
    x = min(max(round(ax * W2 / 1080 - ax), 0), W2 - 1080); y = min(max(round(ay * H2 / 1920 - ay), 0), H2 - 1920)
    return f"scale={W2}:{H2}:flags=lanczos,crop=1080:1920:{x}:{y},setsar=1"


def _base_cut(C, tm):
    P = C["paths"]; fps = C["video"]["fps"]; X = _xf(C); work = P["build"] / "work"
    G, R = glide_split_frames(C, tm, work) if tm.get("glide") else (None, None)
    inputs, parts, order, k = [], [], [], 0
    for it in tm["lines"]:
        last = it is tm["lines"][-1]; groups = it["groups"]
        mx = max(b for gs in groups for a, b in gs)
        inputs += ["-ss", f"{it['trim_in']:.6f}", "-t", f"{(mx + 8) / fps:.6f}", "-i", str(P["clips"] / it["file"])]
        parts.append(f"[{k}:v]setpts=PTS-STARTPTS,{_fit(C, it['line'])}scale=1080:1920:flags=lanczos,fps={fps},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.3[c{k}]")
        ck = k; k += 1
        outs = []
        p0, l0, n0 = _vchain(f"c{ck}", groups[0], X, fps, f"l{ck}a", punch=_punch(C, it["line"]))
        parts += p0; outs.append((l0, n0))
        if len(groups) > 1:
            gl = tm["glide"]; ref = it["glide_ref"]
            inputs += ["-framerate", str(fps), "-i", str(G / "%03d.png")]
            parts.append(f"[{k}:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p,trim=end_frame={gl['frames']},setpts=PTS-STARTPTS[g{k}]")
            outs.append((f"g{k}", gl["frames"])); k += 1
            inputs += ["-framerate", str(fps), "-i", str(R / "%03d.png")]
            parts.append(f"[{k}:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p[r{k}]")
            p1, l1, n1 = _vchain(f"r{k}", groups[1], X, fps, f"l{ck}b", r0=ref); k += 1
            parts += p1; outs.append((l1, n1))
        if last:
            lab, n_ = outs[-1]; extra = round(tm["end_hold"] * fps)
            parts.append(f"[{lab}]tpad=stop_mode=clone:stop_duration={extra / fps:.6f}[{lab}h]"); outs[-1] = (f"{lab}h", n_ + extra)
        order += [o[0] for o in outs]
    cat = "".join(f"[{o}]" for o in order) + f"concat=n={len(order)}:v=1:a=0[v]"
    out = P["build"] / "base.mp4"
    cfgmod.sh(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(parts + [cat]), "-map", "[v]", "-c:v", "libx264", "-crf", "16",
               "-preset", "medium", "-g", str(fps), "-pix_fmt", "yuv420p", "-r", str(fps), "-an", str(out)])
    end_card(C, tm, out)
    print(f"base: {out.relative_to(P['root'])} {dur(out):.4f} s (expected {tm['total']})")


def _shine_setup(C, tm, tmpf, n0, n_hold):
    """Shine sweeps (project.json `shine`, see shine.py): clip sweeps are applied to the speech frames, end-hold sweeps to the held frame before the push-in
    warp (so the mask and the band follow the push-in). Stills of every sweep (start, middle, end) go to .build/<p>/work/shine/."""
    import cv2
    from . import shine
    P = C["paths"]; fps = C["video"]["fps"]; sh = C["shine"]; W, H = 1080, 1920; N = round(sh.get("seconds", 0.6) * fps)
    wd = P["build"] / "work" / "shine"; wd.mkdir(parents=True, exist_ok=True)
    rep = {}; clip = {}; end = {}; grabbed = {}
    def grab(n):
        if n not in grabbed:
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmpf), "-vf", f"select=eq(n\\,{n})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
            grabbed[n] = np.frombuffer(r, np.uint8).reshape(H, W, 3).copy()
        return grabbed[n]
    def save_mask(sid, bgr, m, extra):
        ov = bgr.copy(); sel = m > 0
        ov[sel] = (0.5 * ov[sel] + 0.5 * np.array([0, 200, 0])).astype(np.uint8)
        for k_, col in (("screen", (255, 0, 0)), ("buttons", (0, 0, 255))):
            cc, _ = cv2.findContours(extra[k_], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(ov, cc, -1, col, 2)
        cc, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(ov, cc, -1, (0, 255, 255), 2)
        cv2.imwrite(str(wd / f"mask-{sid}.png"), ov)
    for sw in sh["sweeps"]:
        sid = sw["id"]
        if sw.get("at") == "end_hold":
            end[sid] = dict(sw=sw, start=round(sw["start_s"] * fps))
            continue
        it = next(x for x in tm["lines"] if x["line"] == sw["line"])
        f0 = round((it["offset"] + sw["start_s"] - it["trim_in"]) * fps); fm = round((it["offset"] + sw.get("mask_s", sw["start_s"] + 0.3) - it["trim_in"]) * fps)
        img = grab(fm); m, ex = shine.product_mask(img, sw["mask"]); save_mask(sid, img, m, ex)
        # the product must rest through the sweep: compare the mask at the first and last sweep frame
        m0, _ = shine.product_mask(grab(f0), sw["mask"]); m1, _ = shine.product_mask(grab(f0 + N - 1), sw["mask"])
        iou = lambda a, b: float((a & b).sum()) / float((a | b).sum())
        clip[sid] = dict(sweep=shine.Sweep(m, sh, N), f0=f0, mask=m)
        rep[sid] = dict(kind="clip", line=sw["line"], frames=[f0, f0 + N - 1], t=[round(f0 / fps, 3), round((f0 + N) / fps, 3)], mask_frame=fm,
                        mask_area=int(m.sum()), bbox=list(clip[sid]["sweep"].bbox), mask_iou_first_vs_mid=round(iou(m0, m), 4), mask_iou_last_vs_mid=round(iou(m1, m), 4), outside_mask_max_change=0)
    frames = {}
    for sid, c_ in clip.items():
        for k in range(N):
            frames[c_["f0"] + k] = (sid, k)
    ef = {}
    for sid, e_ in end.items():
        for k in range(N):
            ef[n0 + e_["start"] + k] = (sid, k)
    keep_still = {}
    def apply_clip(i, b):
        sid, k = frames[i]; c_ = clip[sid]
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)
        out = np.clip(img.round() if False else c_["sweep"].apply(img, k) + 0.5, 0, 255).astype(np.uint8)
        outside = np.abs(out.astype(np.int16) - img.astype(np.int16)).max(axis=2)[c_["mask"] == 0].max()
        rep[sid]["outside_mask_max_change"] = max(rep[sid]["outside_mask_max_change"], int(outside))
        if k in (0, 4, N // 2, 13, N - 1):
            cv2.imwrite(str(wd / f"{sid}-{k:02d}.png"), out)
            if k == 0:
                cv2.imwrite(str(wd / f"{sid}-before-{N // 2:02d}.png"), np.frombuffer(b, np.uint8).reshape(H, W, 3))
        return out.tobytes()
    def setup_end(still):
        for sid, e_ in end.items():
            m, ex = shine.product_mask(still, e_["sw"]["mask"]); save_mask(sid, still, m, ex)
            e_["sweep"] = shine.Sweep(m, sh, N); e_["mask"] = m
            rep[sid] = dict(kind="end_hold", hold_frames=[e_["start"], e_["start"] + N - 1], hold_t=[round(e_["start"] / fps, 3), round((e_["start"] + N) / fps, 3)],
                            mask_area=int(m.sum()), bbox=list(e_["sweep"].bbox), outside_mask_max_change=0)
    def apply_end(i, fr):
        sid, k = ef[n0 + i] if False else ef[n0 + i]
        e_ = end[sid]; out = e_["sweep"].apply(fr, k)
        outside = np.abs(np.clip(out, 0, 255).round() - np.clip(fr, 0, 255).round()).max(axis=2)[e_["mask"] == 0].max()
        rep[sid]["outside_mask_max_change"] = max(rep[sid]["outside_mask_max_change"], int(outside))
        return out
    def save_end(i, fr):
        sid, k = ef[n0 + i]
        if k in (0, 4, N // 2, 13, N - 1):
            cv2.imwrite(str(wd / f"{sid}-{k:02d}.png"), fr)
    def report():
        (wd / "shine.json").write_text(json.dumps(rep, indent=1))
        return rep
    return dict(clip_frames=set(frames), end_frames={i - n0 for i in ef}, apply_clip=apply_clip, setup_end=setup_end, apply_end=apply_end, save_end=save_end, report=report)


def end_card(C, tm, out):
    """Optional end hold treatment (project.json end_card): a slow push-in and a soft warm glow around the product, both applied to the held last frame only.
    end_card {push_in: {percent: 3, anchor: [540, 1440]}, glow: {color: "#FFC9B0", opacity: 0.18, radius: 110, fade_s: 0.6, margin: 10, band: 16}}.
    The glow is added OUTSIDE a product mask (colour classes of the held frame, filled and grown by `margin` px) and is exactly zero inside it, so the product's pixels
    are not changed. The speech part of base.mp4 is copied frame for frame. Writes .build/<p>/work/end-card.json (measurements)."""
    ec = C.get("end_card") or {}; sh = C.get("shine")
    if not ec and not sh:
        return
    import cv2
    fps = C["video"]["fps"]; W, H = 1080, 1920
    n_all = round(tm["total"] * fps); n_hold = round(tm["end_hold"] * fps); n0 = n_all - n_hold
    tmpf = out.with_name("base-pre.mp4"); out.replace(tmpf)
    fsz = W * H * 3
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(tmpf), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "16",
                            "-preset", "medium", "-g", str(fps), "-pix_fmt", "yuv420p", "-r", str(fps), "-an", str(out)], stdin=subprocess.PIPE)
    last = None; SH = _shine_setup(C, tm, tmpf, n0, n_hold) if sh else None
    for i in range(n0):
        b = dec.stdout.read(fsz)
        if SH and i in SH["clip_frames"]:
            b = SH["apply_clip"](i, b)
        enc.stdin.write(b); last = b
    dec.stdout.close(); dec.kill(); dec.wait()
    still = np.frombuffer(last, np.uint8).reshape(H, W, 3).copy()
    rep = {}
    gl = ec.get("glow"); Wmap = None
    if gl:
        B, G_, R_ = [still[..., k].astype(int) for k in range(3)]
        coral = (R_ > 200) & (G_ > 90) & (G_ < 150) & (B > 60) & (B < 130) & (R_ - G_ > 70)
        offw = (R_ > 235) & (G_ > 225) & (B > 205)
        screen = (G_ > R_ + 15) & (G_ > B + 15) & (G_ > 110)
        dark = (R_ < 60) & (G_ < 60) & (B < 60)
        roi = np.zeros((H, W), bool); roi[640:1360, :] = True
        m = ((coral | offw | screen | dark) & roi).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        cnt, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        keep = [c_ for c_ in cnt if cv2.contourArea(c_) > 1500]   # the body and the lens barrel are separate pieces: keep every real piece
        mask = np.zeros((H, W), np.uint8); cv2.drawContours(mask, keep, -1, 1, thickness=-1)
        mg = int(gl.get("margin", 10)); grown = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * mg + 1, 2 * mg + 1)))
        dist_out = cv2.distanceTransform((1 - grown).astype(np.uint8), cv2.DIST_L2, 5)          # px outside the grown mask
        band = float(gl.get("band", 16)); rad = float(gl.get("radius", 110))
        ramp = np.clip(dist_out / band, 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)               # 0 at the product edge, smooth
        Wmap = float(gl.get("opacity", 0.18)) * ramp * np.exp(-(dist_out / rad) ** 2)             # 0 inside, soft falloff outside
        Wmap[grown > 0] = 0.0
        col = gl.get("color", "#FFC9B0").lstrip("#"); tint = np.array([int(col[4:6], 16), int(col[2:4], 16), int(col[0:2], 16)], float)   # BGR
        ys, xs = np.nonzero(mask)
        rep["product_mask_bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        rep["glow_peak_alpha"] = round(float(Wmap.max()), 4)
    pi = ec.get("push_in"); T = max(1, n_hold - 1)
    ax, ay = (pi or {}).get("anchor", [W / 2, H])
    zmax = 1 + (pi or {}).get("percent", 0) / 100.0
    fade = int(round(float((gl or {}).get("fade_s", 0.6)) * fps))
    first = last_f = None; inside_max = 0
    if SH:
        SH["setup_end"](still)
    for i in range(n_hold):
        fr = still.astype(np.float32)
        if Wmap is not None:
            a = min(1.0, i / max(1, fade)); a = a * a * (3 - 2 * a)
            w = (Wmap * a)[..., None]
            fr = fr * (1 - w) + tint * w
            if i == n_hold - 1:
                rep["max_pixel_change_inside_product_mask"] = int(np.abs(np.clip(fr, 0, 255).round().astype(np.int16) - still.astype(np.int16))[grown > 0].max())
                rep["max_pixel_change_outside"] = int(np.abs(np.clip(fr, 0, 255).round().astype(np.int16) - still.astype(np.int16)).max())
                rep["coral_mask_pixels_changed_inside_product"] = int(((np.abs(np.clip(fr, 0, 255).round().astype(np.int16) - still.astype(np.int16)).max(axis=2) > 0) & (mask > 0)).sum())
        if SH and i in SH["end_frames"]:
            fr = SH["apply_end"](i, fr)
        fr = np.clip(fr, 0, 255).round().astype(np.uint8)
        if pi:
            e = 0.5 - 0.5 * np.cos(np.pi * i / T); z = 1 + (zmax - 1) * e                         # slow ease in and out
            M = np.array([[z, 0, ax - z * ax], [0, z, ay - z * ay]], np.float32)
            fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        if SH and i in SH["end_frames"]:
            SH["save_end"](i, fr)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait(); tmpf.unlink()
    if SH:
        rep["shine"] = SH["report"]()
    rep.update(frames_copied=n0, hold_frames=n_hold, push_in=pi, glow=gl)
    (out.parent / "work").mkdir(exist_ok=True); (out.parent / "work" / "end-card.json").write_text(json.dumps(rep, indent=1))
    print("end card:", json.dumps({k: v for k, v in rep.items() if k not in ("glow", "push_in")}))


def base(C):
    """Trim + join the clips (+ glide) into .build/<p>/base.mp4 (silent), at exact whole-frame lengths."""
    P = C["paths"]; fps = C["video"]["fps"]; tm = load_timing(C); work = P["build"] / "work"; work.mkdir(parents=True, exist_ok=True)
    if tm["lines"][0].get("groups"):
        return _base_cut(C, tm)
    inputs, vparts, order, k = [], [], [], 0
    gl = tm.get("glide"); split = bool(gl and gl.get("split"))
    if split:
        G, R = glide_split_frames(C, tm, work)
    else:
        G = glide_frames(C, tm, work) if gl else None
    for it in tm["lines"]:
        n = round(it["length"] * fps); last = it is tm["lines"][-1]
        nrest = n - it["split_frames"] if split and it["line"] == C["intro"]["line"] else 0
        if nrest:
            n = it["split_frames"]
        inputs += ["-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(P["clips"] / it["file"])]
        extra = round(tm["end_hold"] * fps) if last else 0
        v = f"[{k}:v]setpts=PTS-STARTPTS,{_fit(C, it['line'])}scale=1080:1920:flags=lanczos,fps={fps},setsar=1,format=yuv420p,"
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
            if nrest:  # rest of the line, from the same clip, held in the low position
                inputs += ["-framerate", str(fps), "-i", str(R / "%03d.png")]
                vparts.append(f"[{k}:v]setpts=PTS-STARTPTS,setsar=1,format=yuv420p,trim=end_frame={nrest},setpts=PTS-STARTPTS[v{k}]")
                order.append(k); k += 1
    cat = "".join(f"[v{i}]" for i in order) + f"concat=n={len(order)}:v=1:a=0[v]"
    out = P["build"] / "base.mp4"
    cfgmod.sh(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(vparts + [cat]), "-map", "[v]", "-c:v", "libx264", "-crf", "16",
               "-preset", "medium", "-g", str(fps), "-pix_fmt", "yuv420p", "-r", str(fps), "-an", str(out)])
    end_card(C, tm, out)
    print(f"base: {out.relative_to(P['root'])} {dur(out):.4f} s (expected {tm['total']})")


def loudnorm_filter(path, i_target=-14.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"loudnorm=I={i_target}:TP=-1.5:LRA=11:print_format=json",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):])
    return (f"loudnorm=I={i_target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


GR_LOG = []   # (path name, gain dB, gain reduction dB) for every limiter-leveled piece


def level_filter(C, path):
    """Voice leveling: by default the two-pass loudnorm. With audio.limiter {ceiling_db, max_gr_db}: one plain gain to audio.target_lufs and a limiter at the
    ceiling (no loudnorm dynamics). The sample-peak gain reduction of the piece is logged in GR_LOG."""
    tgt = C["audio"]["target_lufs"]; lim = C["audio"].get("limiter")
    if not lim:
        return loudnorm_filter(path, tgt)
    # optional audio.line_compress {"<line id>": "<ffmpeg filter>"}: a gentle compressor on one line before the gain (absent = unchanged behaviour)
    lc = C["audio"].get("line_compress") or {}
    m_ = re.match(r"line[_-]?(\d+)", Path(path).name)
    comp = lc.get(m_.group(1)) if m_ else None
    pre = f"{comp}," if comp else ""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"{pre}loudnorm=I={tgt}:print_format=json", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    gain = round(tgt - float(json.loads(r[r.rindex("{"):])["input_i"]), 2)
    v = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"{pre}aformat=sample_fmts=fltp,volume={gain}dB:precision=float,astats=measure_perchannel=none:measure_overall=Peak_level", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    peak = float(re.findall(r"Peak level dB: (-?[\d.]+)", v)[-1]); ceil = lim.get("ceiling_db", -1.5)
    GR_LOG.append((Path(path).name, gain, round(max(0.0, peak - ceil), 2)))
    return f"{pre}volume={gain}dB,alimiter=limit={10 ** (ceil / 20):.5f}:attack=5:release=50:level=disabled"


def _achain(segs, X, fps, gain=None, total=None, axf=None):
    """filter_complex string cutting `segs` (frames) from [0:a] (48 kHz) and cross-fading the joins over X frames."""
    m = len(segs); parts = [f"[0:a]aresample=48000,asplit={m}" + "".join(f"[i{i}]" for i in range(m)) if m > 1
                             else f"[0:a]aresample=48000[i0]"]
    xf = (axf or []) if X == 0 else []
    for i, (a, b) in enumerate(segs):   # joins with audio_xf_ms: each side is extended by half the fade so the picture cut and the audio cut stay on the same frame
        lo = max(0.0, a / fps - (xf[i - 1] / 2000.0 if i >= 1 and i - 1 < len(xf) else 0.0))
        hi = b / fps + (xf[i] / 2000.0 if i < len(xf) else 0.0)
        parts.append(f"[i{i}]atrim=start={lo:.6f}:end={hi:.6f},asetpts=PTS-STARTPTS[t{i}]")
    cur = "t0"
    if any(xf) and m > 1:
        for i in range(1, m):
            nxt = f"x{i}"
            if xf[i - 1]:
                parts.append(f"[{cur}][t{i}]acrossfade=d={xf[i - 1] / 1000.0:.6f}:c1=tri:c2=tri[{nxt}]")
            else:
                parts.append(f"[{cur}][t{i}]concat=n=2:v=0:a=1[{nxt}]")
            cur = nxt
    elif X == 0 and m > 1:   # hard jump cuts (the cut sits inside a silence)
        parts.append("".join(f"[t{i}]" for i in range(m)) + f"concat=n={m}:v=0:a=1[x{m - 1}]"); cur = f"x{m - 1}"
    for i in range(1, m if X else 1):
        nxt = f"x{i}"
        parts.append(f"[{cur}][t{i}]acrossfade=d={X / fps:.6f}:c1=tri:c2=tri[{nxt}]"); cur = nxt
    if total:
        parts.append(f"[{cur}]{gain + ',aresample=48000,' if gain else ''}apad=whole_len={total},atrim=end_sample={total},asetpts=PTS-STARTPTS[o]")
    else:
        parts.append(f"[{cur}]anull[o]")
    return ";".join(parts)


def _voice_cut(C, tm):
    P = C["paths"]; fps = C["video"]["fps"]; work = P["build"] / "work"; X = _xf(C); tgt = C["audio"]["target_lufs"]
    parts = []
    for it in tm["lines"]:
        last = it is tm["lines"][-1]; src = P["clips"] / it["file"]; groups = it["groups"]; raws = []
        for gi, segs in enumerate(groups):
            mx = max(b for a, b in segs); r = work / f"line{it['line']}_g{gi}_raw.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{it['trim_in']:.6f}", "-t", f"{(mx + 8) / fps:.6f}", "-i", str(src), "-vn", "-filter_complex",
                       _achain(segs, X, fps, axf=it.get("audio_xf_ms")), "-map", "[o]", "-ac", "2", "-ar", "48000", str(r)])
            raws.append(r)
        lst = work / f"line{it['line']}_raw_list.txt"; lst.write_text("".join(f"file '{r}'\n" for r in raws))
        joined = work / f"line{it['line']}_raw.wav"
        cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
        af = level_filter(C, joined)
        for gi, segs in enumerate(groups):
            mx = max(b for a, b in segs); n = _seq_len(segs, X) + (round(tm["end_hold"] * fps) if last and gi == len(groups) - 1 else 0)
            o = work / f"line{it['line']}_g{gi}.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{it['trim_in']:.6f}", "-t", f"{(mx + 8) / fps:.6f}", "-i", str(src), "-vn", "-filter_complex",
                       _achain(segs, X, fps, af, round(n / fps * 48000), axf=it.get("audio_xf_ms")), "-map", "[o]", "-ac", "2", "-ar", "48000", str(o)])
            parts.append(o)
            if gi == 0 and len(groups) > 1:
                s_ = work / "glide.wav"
                cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{C['intro']['seconds']:.6f}", str(s_)])
                parts.append(s_)
    lst = work / "voice_list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(P["build"] / "voice.wav")])
    print(f"voice: {dur(P['build'] / 'voice.wav'):.4f} s (expected {tm['total']})")


def voice(C):
    GR_LOG.clear()
    _voice(C)
    if GR_LOG:
        lim = C["audio"]["limiter"]; worst = max(g for _, _, g in GR_LOG)
        for n_, g_, r_ in GR_LOG:
            print(f"limiter: {n_}: gain {g_:+.2f} dB, gain reduction {r_:.2f} dB")
        print(f"limiter: worst gain reduction {worst:.2f} dB (STOP limit {lim.get('max_gr_db', 3)} dB)" + ("  ** OVER LIMIT: STOP **" if worst > lim.get("max_gr_db", 3) else ""))


def _voice(C):
    """Leveled voice (each clip two-pass loudnorm) + silence over the glide, exact length of the video -> .build/<p>/voice.wav."""
    P = C["paths"]; fps = C["video"]["fps"]; tm = load_timing(C); work = P["build"] / "work"; work.mkdir(parents=True, exist_ok=True)
    tgt = C["audio"]["target_lufs"]
    if tm["lines"][0].get("groups"):
        return _voice_cut(C, tm)
    parts = []
    for it in tm["lines"]:
        src = P["clips"] / it["file"]; n = round(it["length"] * fps); last = it is tm["lines"][-1]
        tmp = work / f"line{it['line']}_trim.wav"
        cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000", str(tmp)])
        af = level_filter(C, tmp)
        extra = round(tm["end_hold"] * fps) if last else 0
        da = (n + extra) / fps; o = work / f"line{it['line']}.wav"
        cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(it["trim_in"]), "-t", f"{n / fps:.6f}", "-i", str(src), "-vn", "-af",
                   f"{af},aresample=48000,apad=whole_len={round(da * 48000)},atrim=end_sample={round(da * 48000)},asetpts=PTS-STARTPTS",
                   "-ac", "2", "-ar", "48000", str(o)])
        gl = tm.get("glide")
        if gl and gl.get("split") and it["line"] == C["intro"]["line"]:   # speech, silence over the glide, rest of the speech
            nA = it["split_frames"]; oA, oB = work / f"line{it['line']}_a.wav", work / f"line{it['line']}_b.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-t", f"{nA / fps:.6f}", str(oA)])
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-ss", f"{nA / fps:.6f}", str(oB)])
            s = work / "glide.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{C['intro']['seconds']:.6f}", str(s)])
            parts += [oA, s, oB]
            continue
        parts.append(o)
        if gl and it["line"] == C["intro"]["line"]:
            s = work / "glide.wav"
            cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{C['intro']['seconds']:.6f}", str(s)])
            parts.append(s)
    lst = work / "voice_list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(P["build"] / "voice.wav")])
    print(f"voice: {dur(P['build'] / 'voice.wav'):.4f} s (expected {tm['total']})")
