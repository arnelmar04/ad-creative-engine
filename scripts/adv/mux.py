"""mux: HyperFrames check + render of the generated graphics over base.mp4, then x264 + AAC with the mixed audio."""
import json
import subprocess
from pathlib import Path

from . import cfgmod

CLI = cfgmod.ROOT / ".claude/skills/hyperframes/scripts/plugin-cli.mjs"


def run(C, final=None, mix_name="mix-final.wav", reuse_silent=False):
    P = C["paths"]; g = P["graphics"]; mix = P["build"] / "audio" / mix_name
    for need in (g / "index.html", g / "assets" / "base.mp4", mix):
        if not need.exists():
            raise SystemExit(f"mux: missing {need.relative_to(P['root'])}. Run the earlier stages first (timing, graphics, audio).")
    if reuse_silent and (P["build"] / "silent.mp4").exists():
        return _mux(C, final, mix)
    r = subprocess.run(["node", str(CLI), "check", "--json", "--no-cache"], cwd=g, capture_output=True, text=True)
    try:
        j = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        raise SystemExit("mux: hyperframes check gave no JSON:\n" + (r.stdout + r.stderr)[-800:])
    (P["build"] / "check.json").write_text(json.dumps(j, indent=1))
    errs = [x for x in (j.get("issues") or j.get("errors") or []) if str(x.get("severity", x.get("level", ""))).lower() == "error"] if isinstance(j, dict) else []
    print(f"hyperframes check: {'ok' if j.get('ok', not errs) else 'NOT OK'} ({len(errs)} errors)")
    if errs or j.get("ok") is False:
        raise SystemExit("mux: hyperframes check failed:\n" + json.dumps(errs or j, indent=1)[:1500])
    silent = P["build"] / "silent.mp4"
    print("rendering (several minutes) ...", flush=True)
    r = subprocess.run(["node", str(CLI), "render", ".", "-o", str(silent)], cwd=g, capture_output=True, text=True)
    (P["build"] / "render.log").write_text(r.stdout + r.stderr)
    if r.returncode or not silent.exists():
        raise SystemExit("mux: render failed, see " + str(P["build"] / "render.log") + "\n" + (r.stdout + r.stderr)[-600:])
    return _mux(C, final, mix)


def _mux(C, final, mix):
    P = C["paths"]; silent = P["build"] / "silent.mp4"
    out = Path(final) if final else P["final"]
    out.parent.mkdir(parents=True, exist_ok=True)
    cfgmod.sh(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow",
               "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(C["video"]["fps"]), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
               "-shortest", str(out)])
    print("mux: wrote", out)
