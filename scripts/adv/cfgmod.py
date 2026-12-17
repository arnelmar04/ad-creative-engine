"""Project config loader shared by every stage of scripts/build.py."""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def groq_key(clip_name):
    """Cache key of a clip's Groq transcript: the part before the first underscore of the stem (hash-named Flow files) or the stem."""
    return Path(clip_name).stem.split("_")[0]


def style(name):
    return json.loads((ROOT / "style" / name).read_text())


def check_ids(c):
    """format, strategy and mode must be known ids (style/formats.json, style/strategies.json). Empty or missing is allowed: the skill recommends one."""
    fmts = {f["id"] for f in style("formats.json")["formats"]}
    strs = {s["id"] for s in style("strategies.json")["strategies"]}
    for key, ok in (("format", fmts), ("strategy", strs)):
        v = c.get(key)
        if v and v not in ok:
            raise SystemExit(f"project.json {key} {v!r} is not one of: {', '.join(sorted(ok))}")
    from .looks import LOOKS
    if c.get("look", "D") not in LOOKS:
        raise SystemExit(f"project.json look {c.get('look')!r} must be one of {', '.join(LOOKS)}")
    if c["mode"] not in ("lead", "partial", "full"):
        raise SystemExit(f"project.json mode {c['mode']!r} must be lead, partial or full")


def load(name):
    p = ROOT / "projects" / name / "project.json"
    if not p.exists():
        raise SystemExit(f"no such project: {p}")
    c = json.loads(p.read_text())
    assert c["name"] == name, f"project.json name {c['name']!r} != folder {name!r}"
    # `format` is the ad format id (a string). Older configs used `format` for the video size; that now lives in `video`.
    if isinstance(c.get("format"), dict):
        c["video"] = c.pop("format")
    c.setdefault("video", {"width": 1080, "height": 1920, "fps": 30})
    c.setdefault("speaking_pace_wps", 2.5)
    c.setdefault("clip_seconds", 8)
    c.setdefault("mode", "lead")
    c.setdefault("reference", {"links": [], "notes": ""})
    check_ids(c)
    out = ROOT / "output" / name
    build = ROOT / ".build" / name
    logos = ROOT / c.get("logos", {}).get("dir", f"assets/{name}/brand")
    c["paths"] = dict(
        root=ROOT, assets=ROOT / "assets" / name, clips=ROOT / "assets" / name / "clips", timing=out / "timing", groq=out / "timing" / "groq",
        build=build, graphics=build / "graphics", logos=logos, inbox=ROOT / "inbox" / name, reference=ROOT / "projects" / name / "reference",
        final=ROOT / c.get("final", f"output/{name}/final/{name}.mp4"),
        timing_file=ROOT / c["timing_lock"] if c.get("timing_lock") else out / "timing" / "timing.json")
    if os.environ.get("ADV_SCRATCH"):   # rects mode (studio-manifest): graphics and sfx.json go to a scratch folder, nothing in .build/ or output/ is touched
        sc = Path(os.environ["ADV_SCRATCH"]) / name
        c["paths"]["graphics"], c["paths"]["timing"] = sc / "graphics", sc / "timing"
    if c.get("inserts"):
        from . import inserts
        inserts.validate(c)
    return c


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)
