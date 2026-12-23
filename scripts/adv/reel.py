"""build.py <project> reel [--only STAGE | --from STAGE] [--clean]: the Creator Reel chain, driven by projects/<project>/plan.json.
Stages in order: check, cut, cutout, graphics, audio, mux, report. Work files go to .build/reel/<project>/, the project folder is not written.
The scripts it runs are in scripts/creator_reel/v4/ (they read plan.json through plan.py)."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
V4 = ROOT / "scripts/creator_reel/v4"
STAGES = ["check", "cut", "cutout", "graphics", "audio", "mux", "report"]


def _plan(name):
    f = ROOT / "projects" / name / "plan.json"
    return json.loads(f.read_text()) if f.exists() else None


def missing_inputs(name, plan):
    """Every input the chain needs and does not find. Returns a list of 'what: where'."""
    P = ROOT / "projects" / name; miss = []
    need = lambda what, path: miss.append(f"{what}: {path}") if not Path(path).exists() else None
    for t in ("ffmpeg", "ffprobe", "node"):
        if not shutil.which(t): miss.append(f"tool: {t} not installed")
    for m in ("cv2", "numpy", "mediapipe", "PIL"):
        r = subprocess.run([sys.executable, "-c", f"import {m}"], capture_output=True)
        if r.returncode: miss.append(f"python module: {m}")
    for k in ("lines", "scene_timings", "captions", "sfx", "mix", "encode", "screens", "media", "logos", "cut", "output", "duration_s"):
        if k not in plan: miss.append(f"plan.json key: {k}")
    if miss: return miss
    for l in plan["lines"]:
        need(f"line {l['n']} avatar clip", P / "assets/avatar-clips" / l["clip"])
        need(f"line {l['n']} transcript (word times)", ROOT / ".build/avatar" / (Path(l["clip"]).stem + ".json"))
    for p in plan["cutout"]["models"] + [plan["cutout"]["static_mask"]]: need("cutout input", ROOT / p)
    for k, s in plan["screens"].items(): need(f"screen recording for '{k}'", P / "assets/recordings" / s["file"])
    need("key-rows recording", P / "assets/recordings" / plan["keyrows"]["recording"])
    for k, f in plan["media"].get("logos", {}).items(): need(f"logo '{k}'", P / f)
    for k in ("meme", "logo_code_word"):
        if plan["media"].get(k): need(k, P / plan["media"][k])
    for k in plan["sfx"]["kinds"]: need(f"sound effect '{k}'", ROOT / plan["sfx"]["sounds_dir"] / f"{k}.wav")
    need("intake report (clip count)", P / "review/avatar-intake-report.json")
    need("caption font", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
    return miss


def _env(name):
    return {**os.environ, "REEL_PROJECT": name, "REEL_WORK": "1"}


def _run(name, *cmd):
    print("  $", " ".join(str(c) for c in cmd)[:150], flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=ROOT, env=_env(name))
    if r.returncode: raise SystemExit(f"STOP: {' '.join(str(c) for c in cmd[:3])} failed (exit {r.returncode})")


def _py(name, script, *args): _run(name, sys.executable, V4 / script, *args)


def _ebur(f):
    s = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = s[s.rindex("Summary:"):]
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", s).group(1)); return g("I"), g("Peak")


def run(name, only=None, from_=None, clean=False):
    plan = _plan(name)
    if plan is None: print(f"no plan: projects/{name}/plan.json does not exist (schema: docs/creator-reel-plan.md)"); return 2
    O = ROOT / ".build/v4"; W = ROOT / ".build/reel" / name
    stages = [only] if only else STAGES[STAGES.index(from_):] if from_ else STAGES
    if clean:
        for d in (O, ROOT / ".build/v5", W): shutil.rmtree(d, ignore_errors=True)
    miss = missing_inputs(name, plan)
    print(f"== reel {name}: stage check ({'missing ' + str(len(miss)) if miss else 'all inputs found'})")
    if miss:
        print("MISSING INPUTS:"); [print("  -", m) for m in miss]; return 2
    if stages == ["check"]: return 0
    (W / "review").mkdir(parents=True, exist_ok=True); O.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "projects" / name / "review/avatar-intake-report.json", W / "review/avatar-intake-report.json")
    shutil.copy(ROOT / plan["cutout"]["static_mask"], O / "static-mask.png")
    for st in stages:
        if st == "check": continue
        print(f"== reel {name}: stage {st}", flush=True)
        if st == "cut": _py(name, "v4_audio.py"); _py(name, "v4_video.py")
        elif st == "cutout": _py(name, "v4_matte.py")
        elif st == "graphics":
            _py(name, "v4_screens.py"); _py(name, "v5_keyrows.py"); _py(name, "v4_timeline.py"); _py(name, "v4_facts.py")
            for rnd in (1, 2, 3):    # the numbers on the cards come from the layout check of the render: render, check, and if they changed render again (max 3)
                before = (W / "v4-facts.json").read_bytes()
                _run(name, "node", V4 / "v4_render.mjs", "layers", O / "render")
                _py(name, "v4_checks.py", O / "render/rects.json", "--pixels", O / "render"); _py(name, "v4_facts.py")
                if (W / "v4-facts.json").read_bytes() == before: break
                print(f"  card numbers changed after render {rnd}: rendering again")
            else: raise SystemExit("STOP: the card numbers did not settle after 3 renders")
        elif st == "audio": _py(name, "v4_mix.py")
        elif st == "mux": _py(name, "v4_final.py")
        elif st == "report":
            _py(name, "v4_capface.py"); _py(name, "v4_cutjump.py")
            out = ROOT / plan["output"]; mix = json.loads((W / "review/v4-audio-mix-report.json").read_text())
            pr = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration", "-of", "json", str(out)], capture_output=True, text=True).stdout
            v = json.loads(pr)["streams"][0]; I, TP = _ebur(out)
            rep = dict(file=plan["output"], width=v["width"], height=v["height"], fps=v["r_frame_rate"], frames=int(v["nb_read_frames"]), duration_s=float(v["duration"]),
                       lufs=I, true_peak_dbtp=TP, limiter_max_reduction_db=mix["limiter"]["max_gain_reduction_db"], silence_at_end_s=mix["final_mix"]["silence_at_end_s"],
                       in_window=15 <= float(v["duration"]) <= 60)
            (W / "review/reel-report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
    return 0
