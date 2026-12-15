"""inbox: sort everything the owner uploaded to inbox/<project>/ into the project folders. Plan first, copy only if the plan is clean.

Rules (never guess):
  * video  -> Groq transcript matched to the script lines (ratio >= 0.85 AND >= 0.10 ahead of the runner-up) -> assets/<p>/clips/line-<N>.<ext>
              names containing broll/b-roll go to assets/<p>/broll/ (never used unless the owner asks)
  * image  -> logo (name says logo / matches a configured logo) -> the logos folder, else assets/<p>/images/
  * audio  -> assets/<p>/music/ (name says voice / vo -> assets/<p>/voiceover/)
  * names starting with ref- -> reference material: copied to projects/<p>/reference/, NEVER matched to a script line (any file type)
  * > 100 MB -> skipped and reported.   Anything else, an unmatched or ambiguous file, a line without a clip, two clips for one line -> STOP and ask.
Originals are COPIED and stay in the inbox until `inbox --confirm`.
"""
import difflib
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from . import cfgmod, groq
from .clips import score

MAX = 100 * 1024 * 1024
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
CONF, MARGIN = 0.85, 0.10


def sha1(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files(inbox):
    return sorted(p for p in inbox.rglob("*") if p.is_file() and not p.name.startswith(".") and p.name != ".gitkeep" and "_done" not in p.parts)


def plan(C, assigns=None, ignores=None):
    P = C["paths"]; assigns = assigns or {}; ignores = set(ignores or [])
    rows, stops, skipped = [], [], []
    taken = {}                       # line id -> list of inbox files matched to it
    lines = {L["id"]: L for L in C["lines"]}
    logo_names = C.get("logos", {}).get("names", [])
    for f in files(P["inbox"]):
        rel = f.relative_to(P["inbox"]).as_posix(); ext = f.suffix.lower(); size = f.stat().st_size
        if rel in ignores or f.name in ignores:
            rows.append(dict(src=f, dest=None, note="ignored (you told me to)")); continue
        if size > MAX:
            skipped.append(f"{rel} ({size/1e6:.0f} MB > 100 MB)"); rows.append(dict(src=f, dest=None, note="SKIPPED: over 100 MB, tell me how to shrink or split it")); continue
        low = f.stem.lower()
        if f.name.lower().startswith("ref-"):
            rows.append(dict(src=f, dest=P["reference"] / f.name, note="reference (read by the skill, never matched to a line)")); continue
        if ext in VIDEO:
            if re.search(r"b-?roll", low):
                rows.append(dict(src=f, dest=P["assets"] / "broll" / f.name, note="b-roll (stored, never used unless you ask)")); continue
            key = sha1(f)
            try:
                g = groq.transcribe(f, P["build"] / "groq-inbox" / f"{key}.json")
            except SystemExit as e:
                stops.append(f"{rel}: could not be transcribed ({e}). Options: re-upload / tell me which line it is with --assign '{rel}=<line>'"); rows.append(dict(src=f, dest=None, note="UNMATCHED: transcription failed")); continue
            sc = {i: score(g["words"], L["text"]) for i, L in lines.items()} if g["words"] else {}
            if rel in assigns or f.name in assigns:
                ln = int(assigns.get(rel, assigns.get(f.name)))
                rows.append(dict(src=f, line=ln, ratio=sc.get(ln), dest=P["clips"] / f"line-{ln}{ext}", note=f"line {ln} (assigned by you)"))
                taken.setdefault(ln, []).append(f); continue
            if not sc:
                stops.append(f"{rel}: no speech found. Options: tell me the line ('--assign \"{rel}=<line>\"'), mark it b-roll (rename it with broll in the name), or '--ignore \"{rel}\"'.")
                rows.append(dict(src=f, dest=None, note="UNMATCHED: no speech")); continue
            order = sorted(sc, key=lambda i: -sc[i]); b = order[0]; second = sc[order[1]] if len(order) > 1 else 0.0
            if sc[b] >= CONF and sc[b] - second >= MARGIN:
                rows.append(dict(src=f, line=b, ratio=sc[b], dest=P["clips"] / f"line-{b}{ext}", note=f"line {b}"))
                taken.setdefault(b, []).append(f)
            else:
                top = ", ".join(f"line {i} ({sc[i]:.2f})" for i in order[:3])
                stops.append(f"{rel}: not a confident match. Heard: {g['text'].strip()!r}. Closest: {top}. Options: '--assign \"{rel}=<line>\"', '--ignore \"{rel}\"', or re-record it.")
                rows.append(dict(src=f, dest=None, note=f"UNMATCHED (best {sc[b]:.2f}, runner-up {second:.2f})"))
        elif ext in IMAGE:
            hit = next((n for n in logo_names if n.lower() in low), None)
            if hit or "logo" in low:
                if not hit:
                    stops.append(f"{rel}: looks like a logo but no configured logo name appears in the file name ({', '.join(logo_names)}). Options: rename it to include the name, or add it to logos.names in project.json.")
                    rows.append(dict(src=f, dest=None, note="UNMATCHED logo")); continue
                if ext != ".png":
                    stops.append(f"{rel}: logo {hit!r} is {ext}; the graphics use PNG and I never convert logos. Options: upload a PNG, or tell me to allow {ext}.")
                    rows.append(dict(src=f, dest=None, note="UNMATCHED logo format")); continue
                rows.append(dict(src=f, dest=P["logos"] / f"{hit}{ext}", note=f"logo '{hit}' (unmodified)"))
            else:
                rows.append(dict(src=f, dest=P["assets"] / "images" / f.name, note="image"))
        elif ext in AUDIO:
            if re.search(r"voice|\bvo\b|vo[-_ ]", low):
                rows.append(dict(src=f, dest=P["assets"] / "voiceover" / f.name, note="voiceover"))
            else:
                rows.append(dict(src=f, dest=P["assets"] / "music" / f.name, note="music (kept for your editor; NOT mixed in)"))
        else:
            stops.append(f"{rel}: unknown file type {ext!r}. Options: tell me what it is, or '--ignore \"{rel}\"'.")
            rows.append(dict(src=f, dest=None, note="UNMATCHED type"))
    for ln, fs in taken.items():
        if len(fs) > 1:
            stops.append(f"line {ln} has {len(fs)} clips: {', '.join(x.name for x in fs)}. Options: pick one with '--ignore \"<the other>\"', or '--assign' one of them to a different line.")
    for ln, L in lines.items():
        have = ln in taken or (L.get("clip") and (P["clips"] / L["clip"]).exists())
        if not have:
            stops.append(f"line {ln} has no clip: \"{L['text']}\". Options: upload a clip for it and say 'inbox done' again, or tell me which uploaded file is it.")
        elif ln in taken and L.get("clip") and (P["clips"] / L["clip"]).exists() and (P["clips"] / L["clip"]).name != f"line-{ln}{taken[ln][0].suffix.lower()}":
            stops.append(f"line {ln} already has {L['clip']} and the inbox has {taken[ln][0].name} for it too. Options: replace the old one (say 'replace line {ln}'), or ignore the new one with '--ignore \"{taken[ln][0].name}\"'.")
    seen = {}
    for r in rows:
        if r["dest"] is not None:
            if r["dest"] in seen:
                stops.append(f"{r['src'].name} and {seen[r['dest']].name} would both go to {r['dest'].relative_to(P['root'])}. Options: rename one.")
            seen[r["dest"]] = r["src"]
    return rows, stops, skipped


def table(C, rows):
    P = C["paths"]; R = P["root"]
    print(f"{'original name':<46} {'new path':<52} matched line")
    for r in rows:
        d = r["dest"].relative_to(R).as_posix() if r["dest"] else "-"
        print(f"{r['src'].relative_to(P['inbox']).as_posix()[:46]:<46} {d[:52]:<52} {r['note']}" + (f"  [ratio {r['ratio']:.2f}]" if r.get("ratio") is not None and r.get("line") else ""))


def run(C, assigns=None, ignores=None, replace=()):
    P = C["paths"]
    if not P["inbox"].exists() or not files(P["inbox"]):
        print(f"inbox: nothing in inbox/{C['name']}/. Upload every file there and run this again."); return
    rows, stops, skipped = plan(C, assigns, ignores)
    table(C, rows)
    if skipped:
        print("\nSkipped (over 100 MB):", "; ".join(skipped))
    if stops:
        print("\nSTOP. Nothing was copied. I will not guess:")
        for s in stops:
            print(" -", s)
        raise SystemExit(2)
    man = []
    for r in rows:
        if r["dest"] is None:
            continue
        r["dest"].parent.mkdir(parents=True, exist_ok=True)
        h = sha1(r["src"])
        if r["dest"].exists() and sha1(r["dest"]) == h:
            pass
        elif r["dest"].exists() and r.get("line") not in replace:
            raise SystemExit(f"inbox: {r['dest']} already exists with different content. "
                             + (f"Say 'replace line {r['line']}' to overwrite." if r.get("line") else "Rename the new file (a different ref- name) or tell me to overwrite it."))
        else:
            shutil.copy2(r["src"], r["dest"])
        man.append(dict(src=str(r["src"]), dest=str(r["dest"]), sha1=h))
        if r.get("line"):
            for L in C["lines"]:
                if L["id"] == r["line"]:
                    L["clip"] = r["dest"].name
    cfgp = P["root"] / "projects" / C["name"] / "project.json"
    raw = json.loads(cfgp.read_text())
    for L in raw["lines"]:
        for CL in C["lines"]:
            if CL["id"] == L["id"]:
                L["clip"] = CL["clip"]
    cfgp.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n")
    P["build"].mkdir(parents=True, exist_ok=True)
    (P["build"] / "inbox-manifest.json").write_text(json.dumps(man, indent=1))
    refs = [r for r in rows if r["dest"] is not None and r["dest"].parent == P["reference"]]
    if refs:
        print(f"\nreference: {len(refs)} file(s) copied to projects/{C['name']}/reference/ (originals stay). Next: read them and write reference/notes.md (see the make-ad-video skill).")
    print(f"\ninbox: copied {len(man)} file(s). Originals are still in inbox/{C['name']}/ (nothing deleted). "
          f"Next: check-clips. When you are happy, `python3 scripts/build.py {C['name']} inbox --confirm` deletes the originals.")


def confirm(C):
    P = C["paths"]; mf = P["build"] / "inbox-manifest.json"
    if not mf.exists():
        raise SystemExit("inbox --confirm: no manifest; nothing to confirm")
    n = 0
    for m in json.loads(mf.read_text()):
        s, d = Path(m["src"]), Path(m["dest"])
        if s.exists() and d.exists() and sha1(d) == m["sha1"] and sha1(s) == m["sha1"]:
            s.unlink(); n += 1
        elif s.exists():
            print("kept (copy missing or different):", s)
    mf.unlink()
    print(f"inbox: deleted {n} original(s) whose copies are verified.")
