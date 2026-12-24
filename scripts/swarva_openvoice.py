#!/usr/bin/env python3
"""Job 2: OpenVoice V2 tone-colour conversion (MIT code + weights, CPU only) of the Swarva audition file to a Kokoro female reference voice (Apache-2.0).
Only the voice colour changes; OpenVoice does not re-time the speech. Usage: swarva_openvoice.py <src.mp3> <outdir> <ref.wav>... ; run in the Chatterbox venv with OpenVoice cloned to scratch."""
import sys, time, subprocess, os
sys.path.insert(0, "/tmp/claude-0/s/787991654503/scratchpad/voice/OpenVoice")
import torch
from openvoice.api import ToneColorConverter
CK = "/tmp/claude-0/s/787991654503/scratchpad/voice/hf/hub/models--myshell-ai--OpenVoiceV2/snapshots/f36e7edfe1684461a8343844af60babc2efbb727/converter"
src, out, refs = sys.argv[1], sys.argv[2], sys.argv[3:]
tc = ToneColorConverter(f"{CK}/config.json", device="cpu"); tc.load_ckpt(f"{CK}/checkpoint.pth"); tc.watermark_model = None   # no OpenVoice watermark pass (its bit-embedding step errors on an empty message)
s = f"{out}/src.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "22050", s], check=True)
src_se = tc.extract_se([s])
for r in refs:
    name = os.path.basename(r).split("-ref")[0]; tgt = tc.extract_se([r]); t = time.time()
    tc.convert(audio_src_path=s, src_se=src_se, tgt_se=tgt, output_path=f"{out}/{name}.wav", tau=0.3, message="default")
    print(f"{name}: converted in {time.time() - t:.1f} s on CPU", flush=True)
