#!/usr/bin/env python3
"""Reference voices for the OpenVoice test: Kokoro-82M American female voices (Apache-2.0 code, model card apache-2.0). Kokoro runs in the kokoro venv."""
import subprocess, sys
import numpy as np, soundfile as sf
from kokoro import KPipeline
OUT = sys.argv[1]; TEXT = "You know, I never really thought much about it. It is just one of those things you notice, and then you can not stop noticing it. I guess that is how life goes sometimes."
p = KPipeline(lang_code="a")
for v in sys.argv[2:]:
    x = np.concatenate([np.asarray(a) for _, _, a in p(TEXT, voice=v, speed=0.95)]); sf.write(f"{OUT}/{v}-ref.wav", x, 24000); print(v, round(len(x) / 24000, 2), "s")
