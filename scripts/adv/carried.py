"""`build.py <project> carried-over`: what a project got from outside itself.
ALWAYS ON (engine rules, every project) / SAVED LOOK (preset used or none) / PROJECT ONLY (empty or has content), then a comparison with every other project:
an identical file (sha256, not empty) or an identical non-default setting is LEAKED and the exit code is 1."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALWAYS_ON = [
    "safe zone box (margins) check: every element inside the safe box (build.py <p> safezone)",
    "overlap check: no two counted elements overlap",
    "key-content check: key content never hidden by the head or another element",
    "face-covered check: graphics never cover the face zone (0 px)",
    "loudness: -16 to -14 LUFS target, true peak at most -1 dBTP, measured on the final file",
    "byte check: older projects stay byte-identical after an engine change",
    "voice rule: the original recorded audio only (trim, plain gain, fades; no stretch, pitch, EQ, noise reduction)",
    "truth rules: no invented facts, stats, reviews or offers; unverified = UNVERIFIED",
    "approval gates: stop after strategy and after script; inbox --confirm stays HELD",
]
# engine constants every project has: not a leak when two projects share them
CONST = {"video.width", "video.height", "video.fps", "speaking_pace_wps", "clip_seconds", "mode", "audio.music", "name", "brief", "final", "logos.dir", "preset", "style", "needs"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def files_of(name):
    out = {}
    for base in (ROOT / "projects" / name, ROOT / "assets" / name, ROOT / "inbox" / name):
        if base.exists():
            for p in sorted(base.rglob("*")):
                if p.is_file() and p.name != ".gitkeep" and p.stat().st_size > 0:
                    out[str(p.relative_to(ROOT))] = p
    return out


def flat(o, pre=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if not k.startswith("_"):
                yield from flat(v, f"{pre}{k}.")
    else:
        yield pre[:-1], o


def empty(v):
    return v in (None, "", [], {}, 0)


def settings(cfg):
    return {k: json.dumps(v, sort_keys=True) for k, v in flat(cfg) if k not in CONST and not empty(v)
            and not (isinstance(v, str) and v.startswith("[LINE "))}


def run(name):
    pj = ROOT / "projects" / name / "project.json"
    if not pj.exists():
        raise SystemExit(f"no such project: {pj}")
    cfg = json.loads(pj.read_text()); mine = files_of(name); leaked = []
    print(f"=== carried-over: {name} ===\n\nALWAYS ON (engine rules, run on every project)")
    for x in ALWAYS_ON:
        print(f"  - {x}")
    vs = cfg.get("style")
    preset = cfg.get("preset"); sty = ROOT / "projects" / name / "style.json"
    print("\nSAVED LOOK" + (f"  (video style: {vs}, needs {len(cfg.get('needs', []))} items from you)" if vs else ""))
    if preset:
        pd = ROOT / "presets" / preset / "style.json"
        same = pd.exists() and sty.exists() and sha(pd) == sha(sty)
        print(f"  preset: {preset} -> projects/{name}/style.json ({'identical to the preset' if same else 'DIFFERS from the preset: edited after copying'})")
    elif sty.exists():
        print("  none registered, but projects/%s/style.json exists (LEAKED: a style file with no preset)" % name); leaked.append("style.json without preset")
    else:
        print("  none")
    lines = [l for l in cfg.get("lines", []) if l.get("text") and not l["text"].startswith("[LINE ")]
    af = lambda sub: [k for k in mine if k.startswith(f"assets/{name}/{sub}/")]
    brand = af("brand"); clips = af("clips") + [l["clip"] for l in cfg.get("lines", []) if l.get("clip")]
    rows = [("script (lines)", lines), ("scene plan", cfg.get("scenes")), ("effects", cfg.get("effects")), ("avatar / intro", cfg.get("avatar") or cfg.get("intro")), ("voice", cfg.get("voice") or af("voiceover")),
            ("clips", clips), ("music", af("music")), ("brand / logos", brand + cfg.get("logos", {}).get("names", [])), ("images / b-roll", af("images") + af("broll")),
            ("decisions: format", cfg.get("format")), ("decisions: strategy", cfg.get("strategy")), ("decisions: look", cfg.get("look")), ("reference", cfg.get("reference", {}).get("links") or cfg.get("reference", {}).get("notes")),
            ("other files in projects/" + name, [k for k in mine if k.startswith(f"projects/{name}/") and not k.endswith(("project.json", "style.json"))])]
    print("\nPROJECT ONLY")
    for lab, v in rows:
        print(f"  {lab:34s} {'has content' if not empty(v) else 'empty'}")
    print("\nCOMPARED WITH EVERY OTHER PROJECT")
    others = sorted(p.name for p in (ROOT / "projects").iterdir() if p.is_dir() and not p.name.startswith("_") and p.name != name)
    preset_hash = sha(ROOT / "presets" / preset / "style.json") if preset and (ROOT / "presets" / preset / "style.json").exists() else None
    my_set = settings(cfg); nf = ns = 0
    for o in others:
        theirs = files_of(o); byhash = {}
        for k, p in theirs.items():
            byhash.setdefault(sha(p), k)
        for k, p in mine.items():
            h = sha(p)
            if h == preset_hash:
                continue
            nf += 1
            if h in byhash:
                print(f"  LEAKED file: {k} == {byhash[h]}"); leaked.append(k)
        oc = ROOT / "projects" / o / "project.json"
        if oc.exists():
            for k, v in settings(json.loads(oc.read_text())).items():
                if my_set.get(k) == v:
                    print(f"  LEAKED setting: {k} = {v[:60]} (same in {o})"); leaked.append(k)
        ns += len(my_set)
    print(f"  checked {len(mine)} files and {len(my_set)} settings against {len(others)} other projects ({', '.join(others)})")
    print(f"\nRESULT: {'LEAKED: %d' % len(leaked) if leaked else 'LEAKED: 0 (nothing carried over)'}")
    return 1 if leaked else 0
