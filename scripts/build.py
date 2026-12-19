#!/usr/bin/env python3
"""One entry for the ad-video system.

    python3 scripts/build.py <project> [stage ...] [options]

Stages (default: everything after the inbox, in order):
  new          scaffold projects/<name>/, assets/<name>/ and inbox/<name>/ from projects/_template/
  inbox        sort inbox/<project>/ into assets/<project>/ (plan first; stops and asks if anything is unclear)
  check-clips  one clip per line, 9:16, audio present, Groq transcript matches the script line
  timing       Groq word times + speech bounds -> output/<p>/timing/timing.json (reports the diff against timing_lock)
  graphics     base video + leveled voice + the HyperFrames capsule project (.build/<p>/graphics) + sfx.json
  audio        synthesized 1-4 kHz effects, 21 dB under the voice, no music -> .build/<p>/audio/mix-final.wav
  mux          hyperframes check + render, x264 + AAC -> the final mp4
  report       durations, LUFS / true peak, SFX-to-voice table, numeric safe-zone and face-zone check, marked stills
  safezone     only the numeric safe-zone and face-zone check (needs the graphics stage; no video render): exit 1 on any overlap or box violation

Also: `build.py studio-manifest [project]` prints one JSON object (engine commit, looks, the 14 effects, scene types, the 11 formats and, with a
project, its scene plan), read from the real code and config. Shape: docs/studio-manifest.md.

Options: --final PATH (write/read the final somewhere else), --stills DIR, --confirm (inbox: delete verified originals),
         --assign "<file>=<line>", --ignore "<file>", --replace <line>   (answers to an inbox STOP)
No MCP, nothing generated, no key is read or printed (Groq is reached through the network proxy).
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from adv import cfgmod, clips, inbox, mux, report, video  # noqa: E402

ORDER = ["check-clips", "timing", "graphics", "audio", "mux", "report"]


def sub(script, project):
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "adv" / script), project], cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"{script} failed")


def new_project(name):
    """Scaffold projects/<name>/, assets/<name>/{clips,voiceover,brand,music,broll,images}/ and inbox/<name>/ from projects/_template/."""
    import json
    import re
    import shutil
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise SystemExit("project names are lowercase letters, digits and dashes")
    T = ROOT / "projects" / "_template"; dst = ROOT / "projects" / name
    if dst.exists():
        raise SystemExit(f"{dst} already exists")
    dst.mkdir(parents=True)
    c = json.loads((T / "project.json").read_text())
    txt = json.dumps(c, indent=2, ensure_ascii=False).replace("<name>", name).replace('"_template"', json.dumps(name))
    (dst / "project.json").write_text(txt + "\n")
    for sub_ in ("clips", "voiceover", "brand", "music", "broll", "images"):
        (ROOT / "assets" / name / sub_).mkdir(parents=True, exist_ok=True); (ROOT / "assets" / name / sub_ / ".gitkeep").touch()
    (ROOT / "inbox" / name).mkdir(parents=True, exist_ok=True); (ROOT / "inbox" / name / ".gitkeep").touch()
    print(f"created projects/{name}/project.json, assets/{name}/ and inbox/{name}/. Next: write briefs/{name}.md, fill lines + scenes in project.json, "
          f"upload files to inbox/{name}/, then: build.py {name} inbox")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("stages", nargs="*")
    ap.add_argument("--final"); ap.add_argument("--mix", default="mix-final.wav"); ap.add_argument("--reuse-silent", action="store_true"); ap.add_argument("--stills"); ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--assign", action="append", default=[]); ap.add_argument("--ignore", action="append", default=[])
    ap.add_argument("--replace", action="append", type=int, default=[])
    a = ap.parse_args()
    if a.stages == ["preview-pack"]:
        from adv import preview
        return preview.run(a.project)
    if a.stages == ["preview-pack-test"]:
        from adv import preview
        return preview.test(a.project)
    if a.project == "studio-manifest":
        from adv import manifest
        return manifest.run(a.stages[0] if a.stages else None)
    if a.stages == ["new"]:
        return new_project(a.project)
    C = cfgmod.load(a.project)
    stages = a.stages or ORDER
    for st in stages:
        if st not in ORDER + ["inbox", "safezone"]:
            raise SystemExit(f"unknown stage {st!r}; stages: inbox, {', '.join(ORDER)}, safezone")
    for st in stages:
        print(f"\n=== {a.project}: {st} ===", flush=True)
        if st == "inbox":
            if a.confirm:
                inbox.confirm(C)
            else:
                inbox.run(C, dict(x.rsplit("=", 1) for x in a.assign), a.ignore, a.replace)
        elif st == "check-clips":
            clips.run(C)
        elif st == "timing":
            video.timing(C)
        elif st == "graphics":
            if not C["paths"]["timing_file"].exists():
                video.timing(C)
            video.base(C); video.voice(C)
            sub("graphics.py", a.project)
        elif st == "audio":
            sub("audio.py", a.project)
        elif st == "mux":
            mux.run(C, a.final, a.mix, a.reuse_silent)
        elif st == "safezone":
            if not report.safezone(C):
                raise SystemExit(1)
        elif st == "report":
            if not report.run(C, a.final, a.stills):
                raise SystemExit(1)


if __name__ == "__main__":
    main()
