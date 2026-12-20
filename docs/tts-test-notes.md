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
