# TTS test notes (no audio produced)

Hardware: cloud container, CPU only, 4 cores, 15 GB RAM, no GPU. Packages installed in throw-away venvs outside the repo (Python 3.12; Kokoro pins numpy 1.26.4, which has no Python 3.13 wheel).

| Model | Package | Code license (read from the installed LICENSE file) | Weights | Result |
| --- | --- | --- | --- | --- |
| Kokoro-82M | kokoro 0.9.4 | Apache License 2.0 | huggingface.co/hexgrad/Kokoro-82M, license not read (host blocked) | Install OK. Weights download blocked: huggingface.co, HTTP 403 from the agent proxy. |
| Chatterbox Turbo | chatterbox-tts 0.1.7 | MIT License, Copyright (c) 2025 Resemble AI | huggingface.co, license not read | Install OK. Weights download blocked: same host. |
| Qwen3-TTS | qwen-tts 0.1.1 | Apache-2.0 | huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice, license not read | Install OK. Weights download blocked: same host. |

No voice samples were made. No weights are in the repo. No workaround was tried.
To continue, the environment's network policy needs `huggingface.co` allowed (the weight files may also be served from a related CDN host that the error would name).

## Update: Kokoro via kokoro-onnx (GitHub release assets)
- Project: `thewh1teagle/kokoro-onnx` 0.6.1 (PyPI package; repo commit 41d70e0). Code license: MIT (read from its LICENSE file).
- Model files (GitHub release `model-files-v1.1`, downloaded from github.com release URLs, served by GitHub's own release-assets CDN): `kokoro-v1.0.onnx` 325,505,369 bytes, `voices-v1.0.bin` 28,214,398 bytes. Model license: Apache 2.0, **unverified, from the project README only** (the model's own license file lives on huggingface.co, which is blocked).
- Voices tested: af_heart (female), am_michael (male), af_bella (warm, friendly). Speed on 4-core CPU: about 2.1 to 2.5 s per 10 s of audio.
- Note: the phonemizer pulls in espeak-ng (GPL); not reviewed for commercial use.
- Weights stay outside the repo (scratchpad). Previews are in review/voices/ (not committed).

## Update: Chatterbox Turbo, Chatterbox, Qwen3-TTS on CPU (4 cores, 15 GB RAM, no GPU)
Hosts needed beyond huggingface.co (all approved by the owner, exact names): cas-server.xethub.hf.co, cas-bridge.xethub.hf.co, transfer.xethub.hf.co, us.aws.cdn.hf.co. Weights are in the scratchpad, not in the repo. Previews were loudness-normalised (loudnorm, -18 LUFS) so they play at similar volume.

| Model | Version | Weights license (model card) | Commercial | Watermark | Download | Seconds per 10 s of audio |
| --- | --- | --- | --- | --- | --- | --- |
| Chatterbox Turbo (350M) | chatterbox-tts 0.1.7, ResembleAI/chatterbox-turbo | `license: mit` | yes | yes (Resemble PerTh, imperceptible, survives MP3) | 4.04 GB | about 16 to 22 (first line 35 incl. warm-up) |
| Chatterbox (500M) | chatterbox-tts 0.1.7, ResembleAI/chatterbox | `license: mit` | yes | yes (PerTh) | 3.19 GB | about 34 to 46 |
| Qwen3-TTS 0.6B CustomVoice | qwen-tts 0.1.1, Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice | `license: apache-2.0` | yes | not mentioned in the model card | 2.50 GB | about 35 to 40 |
| Qwen3-TTS 1.7B CustomVoice | qwen-tts 0.1.1 | `license: apache-2.0` | yes | not mentioned in the model card | 4.52 GB | about 39 to 49 |

Settings used (same seed 7, built-in voice, no reference clip):
- Turbo default: temperature 0.8, top_p 0.95, top_k 1000, repetition_penalty 1.2. Turbo expressive: temperature 1.0, top_p 0.98, repetition_penalty 1.1. Turbo IGNORES exaggeration, cfg_weight and min_p (its own code says so); it has paralinguistic tags such as [laugh], [chuckle] that were NOT used because they change the line.
- Chatterbox default: exaggeration 0.5, cfg_weight 0.5, temperature 0.8. Expressive: exaggeration 0.8, cfg_weight 0.3.
- Qwen3-TTS: speaker `ryan`, language English. The 0.6B model IGNORES `instruct` (the package code sets it to None for 0.6B), so its "expressive" file would be bit-identical to default and was not saved. The 1.7B model takes the instruction "Speak like a warm, excited friend talking to a phone camera: lively, expressive, smiling, with natural emphasis and energy." for the expressive version.
- Chatterbox Multilingual V3 was not tested (not requested in the latest instruction).
- The Perth watermark needed `setuptools<81` in the scratch venv (pkg_resources); weights license lines are from each model card's front matter (no separate LICENSE file in the snapshots).
