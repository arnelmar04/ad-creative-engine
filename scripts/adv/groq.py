"""Groq speech-to-text through the network proxy. No Authorization header, no key, nothing read or printed."""
import json
import subprocess
from pathlib import Path

URL = "https://api.groq.com/openai/v1/audio/transcriptions"


def transcribe(media, cache=None, force=False):
    """Word-level transcript (whisper-large-v3). Cached as JSON at `cache` when given. Audio is extracted to a small mono mp3 first."""
    media = Path(media)
    if cache and Path(cache).exists() and not force:
        return json.loads(Path(cache).read_text())
    tmp = Path(cache).with_suffix(".tmp.mp3") if cache else media.with_suffix(".tmp.mp3")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(tmp)], check=True)
    r = subprocess.run(["curl", "-sS", "--fail-with-body", URL, "--form-string", "model=whisper-large-v3",
                        "--form-string", "response_format=verbose_json", "--form-string", "timestamp_granularities[]=word",
                        "-F", f"file=@{tmp}"], capture_output=True, text=True)
    tmp.unlink(missing_ok=True)
    if r.returncode:
        raise SystemExit(f"Groq transcription failed for {media.name}: {r.stdout[:300]} {r.stderr[:300]}")
    d = json.loads(r.stdout)
    d = {"text": d.get("text", ""), "words": d.get("words", []), "duration": d.get("duration")}
    if cache:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        Path(cache).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    return d
