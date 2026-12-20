# TTS test notes (no audio produced)

Hardware: cloud container, CPU only, 4 cores, 15 GB RAM, no GPU. Packages installed in throw-away venvs outside the repo (Python 3.12; Kokoro pins numpy 1.26.4, which has no Python 3.13 wheel).

| Model | Package | Code license (read from the installed LICENSE file) | Weights | Result |
| --- | --- | --- | --- | --- |
| Kokoro-82M | kokoro 0.9.4 | Apache License 2.0 | huggingface.co/hexgrad/Kokoro-82M, license not read (host blocked) | Install OK. Weights download blocked: huggingface.co, HTTP 403 from the agent proxy. |
| Chatterbox Turbo | chatterbox-tts 0.1.7 | MIT License, Copyright (c) 2025 Resemble AI | huggingface.co, license not read | Install OK. Weights download blocked: same host. |
| Qwen3-TTS | qwen-tts 0.1.1 | Apache-2.0 | huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice, license not read | Install OK. Weights download blocked: same host. |

No voice samples were made. No weights are in the repo. No workaround was tried.
To continue, the environment's network policy needs `huggingface.co` allowed (the weight files may also be served from a related CDN host that the error would name).
