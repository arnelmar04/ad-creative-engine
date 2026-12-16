"""studio-manifest: one JSON object describing what the engine can really do, read from the code and config (nothing is hard-coded per project).

    python3 scripts/build.py studio-manifest [project]

Shape and example: docs/studio-manifest.md. Statuses come from markers found in scripts/adv/graphics.py and video.py (see EFFECTS), the
TYPES table in graphics.py (scene types), looks.LOOKS, style/formats.json and, with a project name, projects/<name>/project.json.
"""
import ast
import json
import subprocess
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
    w = start.get("word")
    t = f"word '{w}'" if w else "line start"
    if start.get("nth"):
        t += f" #{start['nth'] + 1}"
    if start.get("offset"):
        t += f" {start['offset']:+g}s"
    return t


def build(project=None):
    g = (ROOT / "scripts" / "adv" / "graphics.py").read_text()
    v = (ROOT / "scripts" / "adv" / "video.py").read_text()
    code = g + "\n" + v
    effects = []
    for name, built, partial in EFFECTS:
        st = "built" if all(m in code for m in built) else "partial" if any(m in code for m in partial) else "described"
        effects.append({"name": name, "status": st})
    types, defs = _scene_types(g)
    scene_types = []
    for tid, fn in types:
        # A, B and D share the capsule layouts (A and B re-skin D with CSS in looks.py); C needs its own `<fn>_c` layout.
        lk = [x for x in looks.LOOKS if x != "C" or f"{fn}_c" in defs]
        scene_types.append({"id": tid, "looks": lk, "status": "built" if len(lk) == len(looks.LOOKS) else "partial", "options": _options(g, tid, fn, lk)})
    fmts = [{"id": f["id"], "status": FORMAT_STATUS[f["build_status"]], "aspects": f.get("aspects", ["9:16"])}
            for f in cfgmod.style("formats.json")["formats"]]
    m = {"studio_manifest": 1,
         "engine": {"commit": _git("rev-parse", "--short", "HEAD"), "date": _git("log", "-1", "--format=%cI")},
         "looks": [{"id": x, "built": x == "D" or (x in looks.CSS and (x != "C" or any(d.endswith("_c") for d in defs)))} for x in looks.LOOKS],
         "effects": effects, "scene_types": scene_types, "formats": fmts, "project": None}
    if project:
        c = cfgmod.load(project)
        it = c.get("intro")
        m["project"] = {"name": c["name"], "look": c.get("look", "D"),
                        "glide": ({"line": it["line"], "split_after_word": it.get("split_after_word"), "seconds": it["seconds"]} if it else None),
                        "scenes": [{"line": s["start"]["line"], "type": s["type"], "trigger": _trigger(s["start"])} for s in c.get("scenes", [])]}
    return m


def run(project=None):
    print(json.dumps(build(project), indent=2, ensure_ascii=False))
