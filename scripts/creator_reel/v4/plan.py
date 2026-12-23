"""Creator Reel plan loader. The scripts in this folder read everything that changes between two reels from projects/<project>/plan.json.
REEL_PROJECT picks the project (default creator-reel-sample). REEL_WORK=1 sends every generated work file (v4.json, review/*.json, facts) to
.build/reel/<project>/ so the project folder stays untouched; without it the files go next to the project as before."""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
NAME = os.environ.get("REEL_PROJECT", "creator-reel-sample")
PRJ_DIR = ROOT / "projects" / NAME
WORK = ROOT / ".build/reel" / NAME if os.environ.get("REEL_WORK") else PRJ_DIR
REVIEW = WORK / "review"; REVIEW.mkdir(parents=True, exist_ok=True)
PLAN = json.loads((PRJ_DIR / "plan.json").read_text())
