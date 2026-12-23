#!/usr/bin/env python3
"""One entry for the ad-video system.

    python3 scripts/build.py <project> [stage ...] [options]

Stages (default: everything after the inbox, in order):
  new          scaffold projects/<name>/, assets/<name>/ and inbox/<name>/ from projects/_template/ ONLY (blank). `--preset <id>` also copies presets/<id>/style.json (style only); `--style <id>` (styles/<id>/) also copies that style's preset and writes style + needs into project.json
  reel          Creator Reel chain from projects/<p>/plan.json: check, cut, cutout, graphics, audio, mux, report (--only STAGE, --from STAGE, --clean); no plan.json = "no plan"
  carried-over print what the project got from outside itself (ALWAYS ON / SAVED LOOK / PROJECT ONLY) and compare it with every other project; any identical file or setting is LEAKED (exit 1)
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


def new_project(name, preset=None, style=None):
    """Scaffold a BLANK project from projects/_template/ only: project.json (minimum config) and the empty folders listed under projects/_template/{assets,inbox}.
    Nothing is read from any other project. `preset` (presets/<id>/) copies that preset's style.json and nothing else."""
    import json
    import re
    import shutil
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise SystemExit("project names are lowercase letters, digits and dashes")
    T = ROOT / "projects" / "_template"; dst = ROOT / "projects" / name
    if dst.exists():
        raise SystemExit(f"{dst} already exists")
    sty = None
    if style:
        sf = ROOT / "styles" / style / "style.json"
        if not sf.exists():
            raise SystemExit(f"no such video style: styles/{style}/style.json")
        sty = json.loads(sf.read_text())
        if preset and sty.get("preset") and preset != sty["preset"]:
            raise SystemExit(f"--preset {preset} conflicts with style {style} (its preset is {sty['preset']})")
        preset = preset or sty.get("preset")
    if preset and not (ROOT / "presets" / preset / "style.json").exists():
        raise SystemExit(f"no such preset: presets/{preset}/style.json")
    dst.mkdir(parents=True)
    c = json.loads((T / "project.json").read_text())
    if preset:
        c["preset"] = preset
    if sty:
        c["style"] = style; c["needs"] = sty["needs"]
    txt = json.dumps(c, indent=2, ensure_ascii=False).replace("<name>", name).replace('"_template"', json.dumps(name))
    (dst / "project.json").write_text(txt + "\n")
    if preset:
        shutil.copyfile(ROOT / "presets" / preset / "style.json", dst / "style.json")
    for d in sorted(p for p in (T / "assets").iterdir() if p.is_dir()):
        (ROOT / "assets" / name / d.name).mkdir(parents=True, exist_ok=True); (ROOT / "assets" / name / d.name / ".gitkeep").touch()
    (ROOT / "inbox" / name).mkdir(parents=True, exist_ok=True); (ROOT / "inbox" / name / ".gitkeep").touch()
    print(f"created BLANK projects/{name}/project.json, assets/{name}/ and inbox/{name}/" + (f", video style {style}" if style else "") + (f", plus the saved look {preset} (projects/{name}/style.json)" if preset else " (no saved look)")
          + f". Next: write briefs/{name}.md, choose format, strategy, look, then fill lines + scenes; upload files to inbox/{name}/, then: build.py {name} inbox. Report: build.py {name} carried-over")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("stages", nargs="*")
    ap.add_argument("--final"); ap.add_argument("--mix", default="mix-final.wav"); ap.add_argument("--reuse-silent", action="store_true"); ap.add_argument("--stills"); ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--assign", action="append", default=[]); ap.add_argument("--ignore", action="append", default=[])
    ap.add_argument("--replace", action="append", type=int, default=[]); ap.add_argument("--preset"); ap.add_argument("--style"); ap.add_argument("--only"); ap.add_argument("--from", dest="from_"); ap.add_argument("--clean", action="store_true")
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
    if (a.preset or a.style) and a.stages != ["new"]:
        raise SystemExit("--preset and --style only go with the new stage")
    if a.stages == ["new"]:
        return new_project(a.project, a.preset, a.style)
    if a.stages == ["carried-over"]:
        from adv import carried
        raise SystemExit(carried.run(a.project))
    if a.stages == ["reel"]:
        from adv import reel
        raise SystemExit(reel.run(a.project, a.only, a.from_, a.clean))
    C = cfgmod.load(a.project)
    if any(st in ("graphics", "audio", "mux", "report", "safezone") for st in (a.stages or ORDER)) and "look" not in C:
        raise SystemExit(f"projects/{a.project}/project.json has no look chosen: set look to A, B, C or D (nothing is chosen by default)")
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
