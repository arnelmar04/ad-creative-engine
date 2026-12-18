"""Face track tests: python3 -m pytest tests/test_face_track.py  (needs ffmpeg and opencv-python-headless; the clip tests skip when the clips are absent)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from adv import cfgmod, facetrack  # noqa: E402

CLIPS = ROOT / "assets" / "brief-to-ad" / "clips"


def test_sample_times_every_quarter_second_plus_first_and_last():
    ts = facetrack.sample_times(8.0, 24.0, 192)
    assert ts[0] == 0 and ts[-1] == round(191 / 24, 3)
    assert all(abs((b - a) - 0.25) < 1e-6 for a, b in zip(ts[:-2], ts[1:-1]))
    assert len(ts) == 33


def test_no_face_is_null_and_listed_never_guessed(tmp_path):
    p = tmp_path / "blank.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x203020:s=720x1280:r=24:d=1", "-pix_fmt", "yuv420p", str(p)], check=True)
    r = facetrack.measure_clip(p, tmp_path / "stills", "blank")
    assert r["samples"] and all(s is None for s in r["samples"])
    assert r["missed"] == [0.0, 0.25, 0.5, 0.75, round(23 / 24, 3)]
    assert (tmp_path / "stills" / "blank-first.png").exists()


def test_module_never_downloads():
    src = (ROOT / "scripts" / "adv" / "facetrack.py").read_text()
    assert not any(w in src for w in ("urllib", "requests", "http://", "https://", "urlretrieve"))


@pytest.mark.skipif(not (CLIPS / "line-1.mp4").exists(), reason="clips not present")
def test_real_clips_measured_and_match_intro_head():
    C = cfgmod.load("brief-to-ad")
    tr = facetrack.track(C)
    assert [e["line"] for e in tr] == [1, 2, 3, 4, 5, 6]
    for e in tr:
        assert e["samples"][0]["t"] == 0 and e["samples"][-1]["t"] == round(e["duration"] - 1 / 24, 3)   # first and last frame sampled
        got = [s for s in e["samples"] if s]
        assert len(got) + len(e["missed"]) == len(e["samples"])
        for s in got:
            assert 0 < s["top"] < s["chin"] < 1920 and 0 < s["xc"] < 1080 and s["half_w"] > 50
    assert all(r["status"] == "ok" for r in facetrack.framing(C, tr))   # chin and centre agree with intro.head (x1.5)
    assert json.dumps(tr)
