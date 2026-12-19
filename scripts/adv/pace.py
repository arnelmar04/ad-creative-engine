"""Word count and clip length checks.

Written lines: words / speaking_pace_wps = estimated seconds. A line is on target at 80% to 100% of clip_seconds
(16 to 20 words at the defaults 2.5 wps and 8 s). Measured clips: speech length (energy-based, as in video.speech_bounds)
against clip_seconds, plus the measured words per second. Everything here reports; it never edits a line or a clip.
"""
import math

LO, HI = 0.8, 1.0


def settings(C):
    return float(C.get("speaking_pace_wps", 2.5)), float(C.get("clip_seconds", 8))


def speech_max(C, line_id=None):
    """Longest speech allowed in one clip. Optional `speech_max_seconds` in project.json (default clip_seconds), and optional
    `speech_max_by_line` {"<line id>": seconds} for single clips that need a different limit. No change for old projects."""
    by = C.get("speech_max_by_line") or {}
    if line_id is not None and str(line_id) in by:
        return float(by[str(line_id)])
    return float(C.get("speech_max_seconds", C.get("clip_seconds", 8)))


def exact_words(C, line_id=None):
    """Optional `words_exact` in project.json: every spoken line must have exactly this many words. None for old projects.
    Optional `words_exact_by_line` {"<line id>": n} for a line with its own count (e.g. 19 after a cut)."""
    by = C.get("words_exact_by_line") or {}
    if line_id is not None and str(line_id) in by:
        return int(by[str(line_id)])
    v = C.get("words_exact")
    return int(v) if v else None


def count_words(text):
    """Spoken words. A [PLACEHOLDER: ...] counts as one word."""
    import re
    return len(re.sub(r"\[PLACEHOLDER[^\]]*\]", "x", text).split())


def word_range(wps, clip):
    return math.ceil(LO * clip * wps - 1e-9), math.floor(HI * clip * wps + 1e-9)


def judge(text, wps, clip):
    """-> (words, est_seconds, ok, advice)."""
    n = count_words(text); est = n / wps; lo, hi = word_range(wps, clip)
    if lo <= n <= hi:
        return n, est, True, ""
    if n < lo:
        return n, est, False, f"add {lo - n} word(s) (target {lo} to {hi}), or the clip will hold a long silence"
    over = n - hi
    if n >= 1.5 * hi:
        return n, est, False, f"{n} words is about {est:.1f} s: split into 2 clips of about {math.ceil(n / 2)} words, or cut {over}"
    return n, est, False, f"cut {over} word(s) (target {lo} to {hi}), or split into 2 clips"


def check_lines(C):
    """Print the per-line table for the written script. Returns the number of lines off target."""
    wps, clip = settings(C); lo, hi = word_range(wps, clip); off = 0; smax = speech_max(C); ex = exact_words(C)
    cap = "" if smax == clip else f", speech must fit in {smax:g} s"
    for k, v in sorted((C.get("speech_max_by_line") or {}).items()):
        cap += f" (line {k}: {float(v):g} s)"
    rng = f"exactly {ex} words per line" if ex else f"{lo} to {hi} words per line (80% to 100% of the clip{cap})"
    print(f"\nword count: {wps:g} words/s, {clip:g} s clips -> {rng}" + (cap if ex else ""))
    print(f"{'line':>4} {'words':>5} {'est s':>6}  status")
    for L in C["lines"]:
        n, est, ok, adv = judge(L["text"], wps, clip)
        ex_l = exact_words(C, L["id"])
        if ex_l:
            ok = n == ex_l; adv = "" if ok else (f"add {ex_l - n} word(s) (must be exactly {ex_l})" if n < ex_l else f"cut {n - ex_l} word(s) (must be exactly {ex_l})")
        sm = speech_max(C, L["id"])
        if ok and est > sm:
            ok, adv = False, f"about {est:.1f} s is over the {sm:g} s speech cap: cut {math.ceil((est - sm) * wps)} word(s)"
        off += not ok
        print(f"{L['id']:>4} {n:>5} {est:>6.1f}  {'OK' if ok else 'OFF: ' + adv}")
    print(f"word count: {'all lines on target' if not off else f'{off} line(s) off target (a warning: the script is yours to decide)'}")
    return off


def check_measured(C, measured):
    """measured: list of (line_id, words_spoken, speech_seconds). Print long/silent lines and the measured pace."""
    wps, clip = settings(C); smax = speech_max(C)
    if not measured:
        return
    print(f"\nmeasured speech vs {clip:g} s clips (speech edges from audio energy; word counts from the Groq transcript)")
    print(f"{'line':>4} {'speech s':>8} {'of clip':>7}  status")
    for i, n, sp in measured:
        r = sp / clip; sm = speech_max(C, i)
        if sp > sm:
            st = f"RUNS LONG: {sp - sm:.1f} s over {sm:g} s; cut about {math.ceil((sp - sm) * wps)} word(s) or split into 2 clips"
        elif r < LO:
            st = f"LONG SILENCE: {clip - sp:.1f} s of the clip has no speech; add about {math.ceil((clip * LO - sp) * wps)} word(s) or trim the clip"
        else:
            st = "OK"
        print(f"{i:>4} {sp:>8.2f} {r:>6.0%}  {st}")
    words = sum(n for _, n, _ in measured); secs = sum(s for _, _, s in measured)
    if secs > 0:
        m = words / secs
        if abs(m - wps) > 0.1:
            print(f"measured pace: {m:.2f} words/s over {len(measured)} clip(s) vs speaking_pace_wps {wps:g}. "
                  f"Update speaking_pace_wps (and the Flow tab setting) to {m:.1f} if you want future lines sized to this voice.")
        else:
            print(f"measured pace: {m:.2f} words/s, matches speaking_pace_wps {wps:g}.")
