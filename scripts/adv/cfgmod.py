"""Project config loader shared by every stage of scripts/build.py."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def groq_key(clip_name):
    """Cache key of a clip's Groq transcript: the part before the first underscore of the stem (hash-named Flow files) or the stem."""
    return Path(clip_name).stem.split("_")[0]


def load(name):
    p = ROOT / "projects" / name / "project.json"
    if not p.exists():
        raise SystemExit(f"no such project: {p}")
    c = json.loads(p.read_text())
    assert c["name"] == name, f"project.json name {c['name']!r} != folder {name!r}"
    out = ROOT / "output" / name
    build = ROOT / ".build" / name
    logos = ROOT / c.get("logos", {}).get("dir", f"assets/{name}/brand")
    c["paths"] = dict(
        root=ROOT, assets=ROOT / "assets" / name, clips=ROOT / "assets" / name / "clips", timing=out / "timing", groq=out / "timing" / "groq",
        build=build, graphics=build / "graphics", logos=logos, inbox=ROOT / "inbox" / name,
        final=ROOT / c.get("final", f"output/{name}/final/{name}.mp4"),
        timing_file=ROOT / c["timing_lock"] if c.get("timing_lock") else out / "timing" / "timing.json")
    return c


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)
