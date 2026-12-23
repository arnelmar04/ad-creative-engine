"""studio-manifest: one JSON object describing what the engine can really do, read from the code and config (nothing is hard-coded per project).

    python3 scripts/build.py studio-manifest [project]

Shape and example: docs/studio-manifest.md. Statuses come from markers found in scripts/adv/graphics.py and video.py (see EFFECTS), the
TYPES table in graphics.py (scene types), looks.LOOKS, style/formats.json and, with a project name, projects/<name>/project.json.
"""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import cfgmod, looks

ROOT = cfgmod.ROOT
# The 14 Studio effects (docs/effects-library.md). built: every marker present. partial: some other marker present. Neither: described only.
# Markers are function names / code strings, so a word that only appears in docs or comments never flips a status.
EFFECTS = [
    ("glass-widgets", ["def scene_toolkit("], []),
    ("spotlight", ["def scene_spotlight("], []),
    ("todo", ["def scene_todo("], ["function tickOn("]),            # ticking rows only inside another scene
    ("apple-toggles", ["def scene_toggles("], []),
    ("match-cut", ["def scene_match_cut("], ["def glide_frames("]),  # only the glide intro
    ("timeline", ["def scene_command_timeline("], []),
    ("typewriter", ["function typeText("], []),
    ("thumbnails", ["def scene_thumbnails("], []),
    ("text-behind", ["def scene_text_behind("], []),
    ("news-headline", ["def scene_news_headline("], []),
    ("drag-drop-file", ["def scene_drag_drop_file("], []),
    ("slash-menu", ["def scene_command_stats(", "slash"], []),
    ("typed-command", ["def scene_command_timeline(", "function typeText("], []),
    ("tap-cta", ["def scene_end_card("], []),
]
FORMAT_STATUS = {"ready": "built", "partly-ready": "partial", "needs-build-support": "not_built"}


def _git(*a):
    try:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip() or None
    except Exception:
        return None


def _scene_types(src):
    """TYPES table of graphics.py -> [(type id, function name)], and the set of defined functions."""
    tree = ast.parse(src)
    defs = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "TYPES" for t in n.targets) and isinstance(n.value, ast.Dict):
            return [(k.value, v.id) for k, v in zip(n.value.keys, n.value.values)], defs
    raise SystemExit("studio-manifest: no TYPES table found in scripts/adv/graphics.py")


def _options(src, tid, fn, type_looks):
    """Options of a scene type = keys the scene function branches on (`if sc.get("key")` / `if not sc.get("key")`), each with the looks it works in:
    the looks listed in that branch's `_only_looks(what, (...))` call, else every look of the type. `end` (module-level, any scene) is added when the window code reads it."""
    tree = ast.parse(src)
    f = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fn)
    opts, seen = [], set()
    for n in ast.walk(f):
        if not isinstance(n, ast.If):
            continue
        only = next((c.args[1] for b in n.body for c in ast.walk(b)
                     if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "_only_looks" and len(c.args) > 1), None)
        only = [e.value for e in only.elts] if only is not None else None
        for c in ast.walk(n.test):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "get" and getattr(c.func.value, "id", "") == "sc" and c.args:
                key = c.args[0].value
                neg = any(isinstance(u, ast.UnaryOp) and isinstance(u.op, ast.Not) and c in list(ast.walk(u)) for u in ast.walk(n.test))
                name = f"no_{key}" if neg else key
                if name not in seen:
                    seen.add(name); opts.append({"name": name, "looks": only if only is not None else list(type_looks)})
    if 'sc.get("end")' in src:
        opts.append({"name": "end", "looks": list(type_looks)})
    return opts


def _trigger(start):
    if start.get("at") == "end_hold":
        return "start of the end hold"
    w = start.get("word")
    t = f"word '{w}'" if w else "line start"
    if start.get("nth"):
        t += f" #{start['nth'] + 1}"
    if start.get("offset"):
        t += f" {start['offset']:+g}s"
    return t


def _rects(project, scratch):
    """Run graphics.py for a project with ADV_SCRATCH set (see cfgmod.load): only HTML and sfx.json are written, into `scratch`; nothing in .build/ or output/ changes.
    Returns the per-scene `rects` of that sfx.json: default rectangle = union of the scene's resting capsules, in 1080x1920 output px."""
    env = dict(os.environ, ADV_SCRATCH=str(scratch))
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "adv" / "graphics.py"), project], cwd=ROOT, env=env, capture_output=True, text=True)
    f = Path(scratch) / project / "timing" / "sfx.json"
    if r.returncode or not f.exists():
        return None, (r.stderr or r.stdout)[-300:]
    return json.loads(f.read_text()).get("rects", {}), None


def _xywh(a):
    return {"x": round(a[0], 1), "y": round(a[1], 1), "w": round(a[2], 1), "h": round(a[3], 1)}


def _capabilities(g):
    """What the engine can do, read from markers in the code (true only when every marker is present)."""
    rp = (ROOT / "scripts" / "adv" / "report.py").read_text()
    sz = (ROOT / "scripts" / "adv" / "safezone.js").read_text()
    fc = ROOT / "scripts" / "adv" / "face.py"
    return {"caption_line_override": 'def cap_y(' in g and '"until" not in o' in g,
            "scene_offset_scale": "def _caps_rect(" in g and "XF[sid] =" in g,
            "face_check": fc.exists() and "def box_at(" in fc.read_text() and "faceAt" in sz,
            "marked_stills": "def draw_marks(" in rp and "stills_marked(" in rp,
            "url_guard": "def url_guard(" in g,
            "scene_nonuniform_scale": '"scale_x"' in g and "fitted=(sx != sy)" in g,
            "face_track": (ROOT / "scripts" / "adv" / "facetrack.py").exists() and "face_track" in (ROOT / "scripts" / "adv" / "manifest.py").read_text(),
            "scene_free_resize": "def build_scene(" in g and 'sc.get("width"' in g and "MINMAX" in g}


def _presets():
    """Saved looks: presets/<id>/preset.json (id, name, contains). Never applied by default."""
    out = []
    for f in sorted((ROOT / "presets").glob("*/preset.json")):
        d = json.loads(f.read_text()); out.append({"id": d["id"], "name": d["name"], "contains": d["contains"]})
    return out


def _styles(scene_types):
    """Video styles: styles/<id>/style.json. An effect with a scene_type takes `ready` from the engine (status built), so the flag cannot be wrong."""
    built = {st["id"]: st["status"] == "built" for st in scene_types}
    out = []
    for f in sorted((ROOT / "styles").glob("*/style.json")):
        d = json.loads(f.read_text())
        eff = [{"name": e["name"], "ready": built.get(e["scene_type"], False) if e.get("scene_type") else bool(e["ready"])} for e in d["effects"]]
        out.append({"id": d["id"], "name": d["name"], "description": d["description"], "video_type": d["video_type"], "effects": eff})
    return out


def build(project=None):
    g = (ROOT / "scripts" / "adv" / "graphics.py").read_text()
    v = (ROOT / "scripts" / "adv" / "video.py").read_text()
    code = g + "\n" + v
    effects = []
    for name, built, partial in EFFECTS:
        st = "built" if all(m in code for m in built) else "partial" if any(m in code for m in partial) else "described"
        effects.append({"name": name, "status": st})
    types, defs = _scene_types(g)
    mm_types = [t for t, _ in types if re.search(rf'"{re.escape(t)}": \(([^)]*)\)', g) and t != "toggles" and re.search(rf'"{re.escape(t)}": \((?!1\.0, 1\.0, 1\.0, 1\.0)', g)] or []
    free_looks_ = re.search(r'FREE_LOOKS = \(([^)]*)\)', g)
    free_looks_ = [x.strip(' "') for x in free_looks_.group(1).split(",") if x.strip()] if free_looks_ else []
    scene_types = []
    for tid, fn in types:
        # A, B and D share the capsule layouts (A and B re-skin D with CSS in looks.py); C needs its own `<fn>_c` layout.
        lk = [x for x in looks.LOOKS if x != "C" or f"{fn}_c" in defs]
        scene_types.append({"id": tid, "looks": lk, "status": "built" if len(lk) == len(looks.LOOKS) else "partial", "options": _options(g, tid, fn, lk)})
    fmts = [{"id": f["id"], "status": FORMAT_STATUS[f["build_status"]], "aspects": f.get("aspects", ["9:16"])}
            for f in cfgmod.style("formats.json")["formats"]]
    # default rectangle and hides_avatar of every scene type: from a real graphics run of the first project that has a scene of that type
    projs = [p.parent.name for p in sorted((ROOT / "projects").glob("*/project.json")) if not p.parent.name.startswith("_")]
    by_type, notes = {}, {}
    with tempfile.TemporaryDirectory() as tmpd:
        for pn in projs:
            cfg = json.loads((ROOT / "projects" / pn / "project.json").read_text())
            if not any(sc["type"] not in by_type for sc in cfg.get("scenes", [])):
                continue
            rc, err = _rects(pn, tmpd)
            if rc is None:
                notes[pn] = err; continue
            for sc in cfg.get("scenes", []):
                if sc["type"] not in by_type and sc["id"] in rc:
                    by_type[sc["type"]] = (pn, sc["id"], rc[sc["id"]])
        proj_rects = None
        if project:
            proj_rects, perr = _rects(project, tmpd)
            if perr:
                notes[project] = perr
    free_types = set(mm_types); free_looks = free_looks_
    for st in scene_types:
        hit = by_type.get(st["id"])
        st["rect"] = _xywh(hit[2]["default"]) if hit else None
        st["hides_avatar"] = hit[2]["hides_avatar"] if hit else None
        st["resize"] = "free" if "def build_scene(" in g and st["id"] in free_types else "fit"   # free: scenes[].width / .height lay the scene out in that rectangle; fit: only scale (uniform)
        lim = hit[2].get("limits") if hit else None
        st["limits"] = ({**lim, "from": f"{hit[0]}:{hit[1]} (limits follow the scene's own default size and variant)"} if lim and st["resize"] == "free" else
                        {**lim, "note": "fixed size: not part of the free layout"} if lim else None)
        st["free_looks"] = list(free_looks) if st["resize"] == "free" else []
        st["rect_from"] = f"{hit[0]}:{hit[1]} (resting capsules, no offset or scale)" if hit else "no project has a scene of this type"
    m = {"studio_manifest": 1,
         "engine": {"commit": _git("rev-parse", "--short", "HEAD"), "date": _git("log", "-1", "--format=%cI")},
         "looks": [{"id": x, "built": x == "D" or (x in looks.CSS and (x != "C" or any(d.endswith("_c") for d in defs)))} for x in looks.LOOKS],
         "capabilities": _capabilities(g), "effects": effects, "scene_types": scene_types, "formats": fmts, "project": None, "presets": _presets(), "styles": _styles(scene_types)}
    if notes:
        m["rect_notes"] = notes
    if project:
        c = cfgmod.load(project)
        from . import facetrack
        ft = facetrack.track(c)
        ft_checks = facetrack.framing(c, ft)
        ft_info = {"units": "px at 1080x1920 (clip pixels x 1080 / clip width); intro.head / face_zone numbers in this manifest are source px on the 720x1280 clips (x1.5 = these)",
                   "every_seconds": facetrack.SAMPLE_STEP, "plus": "first and last frame", "detector": "OpenCV Haar cascades (bundled with opencv-python-headless)",
                   "box": "xc = centre x, half_w = half the face width, top = top of the Haar box (brow), chin = bottom of the box; null = no face found, never guessed",
                   "missed": {str(e["line"]): e["missed"] for e in ft if e["missed"]}}
        it = c.get("intro")
        m["project"] = {"name": c["name"], "look": c.get("look", "D"),
                        "glide": ({"line": it["line"], "split_after_word": it.get("split_after_word"), "seconds": it["seconds"]} if it else None),
                        "safe_zone": c.get("safe_zone"), "app_zones": c.get("app_zones", []),
                        "caption": {"y": c["caption"]["y"], "height": c["caption"]["height"], "overrides": c["caption"].get("overrides", [])},
                        "face_zone": ({k: v for k, v in it["head"].items() if k != "source_height"} if it and "centered_chin" in it.get("head", {}) else None),
                        "face_track": ft, "face_track_info": ft_info, "clip_checks": ft_checks,
                        "scenes": [dict({"id": s["id"], "line": s["start"].get("line"), "type": s["type"], "trigger": _trigger(s["start"])},
                                        **({"rect": _xywh(proj_rects[s["id"]]["default"]), "placed": _xywh(proj_rects[s["id"]]["final"]),
                                            "offset": proj_rects[s["id"]]["offset"], "scale": proj_rects[s["id"]]["scale"],
                                            "scale_x": proj_rects[s["id"]]["scale_x"], "scale_y": proj_rects[s["id"]]["scale_y"],
                                            "requested": _xywh(proj_rects[s["id"]]["requested"]), "fitted": proj_rects[s["id"]]["fitted"],
                                            "clamped": proj_rects[s["id"]]["clamped"], "free": proj_rects[s["id"]]["free"], "limits": proj_rects[s["id"]]["limits"],
                                            "font_scale": proj_rects[s["id"]].get("font_scale", 1),
                                            "hides_avatar": proj_rects[s["id"]]["hides_avatar"]} if proj_rects and s["id"] in proj_rects else {}))
                                   for s in c.get("scenes", [])]}
    return m


def run(project=None):
    print(json.dumps(build(project), indent=2, ensure_ascii=False))
