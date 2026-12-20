# genvideo plan: video clips from this repo on a rented per-second GPU

Status: **PLAN APPROVED (with two additions, section 8). Still nothing has been run; waiting for the owner's setup.**

Original status: **PLAN ONLY.** Nothing here has been run. No account, no spend, no generation, no MCP call, no key was used or looked at. `inbox --confirm` stays held. PR #42 is not merged.

Confidence labels used below: **[sourced]** = from a web search result (third-party or vendor page, not read directly from the vendor's live page); **[assumed]** = my estimate, to be replaced by a measured number from the first test run; **[unverified]** = I could not confirm it.

## 0. Things you should know before approving

1. **Wan 2.2 TI2V-5B makes no audio** [my recollection of the model card, unverified here]. Your goal says "mp4 with audio". Only LTX-2.5 is described by the sources as "AI video with sound". If LTX fails and we fall back to Wan, the clip is silent and the narrator voice would have to come from somewhere else (not ElevenLabs, per your rules).
2. **Model audio is not the narrator voice you approved.** The Flow clips carry the Dana/Juno/narrator voices and the "voice lock". An LTX clip will carry whatever voice and room sound the model invents. The two test shots will show how close it gets; expect to judge it by ear.
3. **I could not confirm that `github.com/Lightricks/LTX-2` and the Hugging Face repo `Lightricks/LTX-2.5` are the official 2.5 locations**, or the "free under $10M revenue" licence term. My searches returned third-party pages and community conversions (for example `guillaume127/LTX-2.5-FP8`). Before any download, someone must read the licence on the official model page. I did not open it.
4. **Resolution:** LTX models normally need width and height divisible by 32 and frame counts of 8n+1 [from memory of LTX-Video, unverified for 2.5]. 720 is not divisible by 32. Plan: generate at 704x1280 (or 736x1280), then scale/crop to exactly 720x1280 with ffmpeg. 8 s at 24 fps = 193 frames (8n+1 with n=24).
5. **Output must not be treated as a drop-in for a Flow clip.** Per the CLAUDE.md truth rules: AI characters are never real customers, and likeness/voice/footage rights of generated output are not checked by this tool.

## 1. Real needs: which LTX-2.5 version fits which GPU

Sources: [willitrunai.com](https://willitrunai.com/blog/ltx-2-5-vram-requirements), [ltx.io hardware guide](https://ltx.io/blog/hardware-for-ai-video-models), [ltx.io on-prem guide](https://ltx.io/blog/deploying-ltx-on-premise), [community FP8 conversion](https://huggingface.co/guillaume127/LTX-2.5-FP8).

| Variant | Size / memory | Fits | Notes |
|---|---|---|---|
| Distilled, bf16 | transformer about 42 GB [sourced]; official guidance "32 GB+ VRAM, 32 GB RAM, 100 GB free disk, CUDA 12.7+" [sourced] | A100 80GB comfortably. L40S 48GB: the transformer alone is 42 GB, so only with `--offload cpu` and a slower run. | Few steps, so fastest per clip. |
| Distilled, fp8 (`--quantization fp8-cast`, on the fly from bf16) | about half of 42 GB in GPU memory [inferred] | **L40S 48GB: yes.** A100 80GB: yes. RTX 4090 24GB: **no** officially. | The sources name 32 GB as the lowest documented tier for distilled with quantization. |
| Community FP8 / INT8 files | about 21.5 GB files [sourced, third-party] | Claimed to fit 24 GB in ComfyUI [third-party claim] | Not official, not supported by LTX. Also needs the text encoder; offload slows it. Not recommended. |
| Non-distilled (dev) | larger and many more steps | A100 80GB only | Not needed for tests. |

Also needed on disk (Volume): transformer checkpoint, text encoder, VAE, audio components, upscaler if used. Total is **[unverified], plan for 70 to 100 GB** (the guide says 100 GB free disk).

**Fit verdict:** L40S 48GB runs the distilled model with fp8-cast and should hold the 8 s, 704x1280 job. A100 80GB runs bf16 with no memory tricks. A 24 GB 4090 only runs community conversions with offload: unsupported and slow.

Wan 2.2 TI2V-5B (backup): 5B dense model with a high-compression VAE, 720p at 24 fps, fits a 24 GB card per its model card [from memory, unverified here]. Its default clip is about 5 s; 8 s means about 193 frames, which is outside its default and may degrade. No audio.

## 2. Cost per 8 s clip

### Rates (all [sourced], third-party rate cards, I did not read modal.com or runpod.io directly)

| Item | Rate |
|---|---|
| Modal L40S | $0.000542 per second (about $1.95/h) |
| Modal A100 80GB | $0.000694 per second (about $2.50/h) (Modal's own older article says $3.40/h; the cheaper figure is from 2026 rate cards) |
| Modal CPU | $0.0000131 per physical core per second (a physical core is 2 vCPU; minimum 0.125 core) |
| Modal memory | $0.00000222 per GiB per second |
| RunPod serverless RTX 4090 | **sources conflict**: $0.00044/s flex ($1.58/h) in one table, $0.74 to $1.10/h in others. I use $0.00044/s as the worst case. |

CPU and memory are billed separately on Modal. I assume 2 physical cores and 32 GiB RAM (the guide asks for 32 GB system RAM): 2 x 0.0000131 + 32 x 0.00000222 = about **$0.000097 per second extra**. Totals per second: **L40S $0.000639 (about $2.30/h)**, **A100 $0.000791 (about $2.85/h)**. RunPod bills the GPU worker only, no separate CPU/RAM line [sourced, unverified].

### Time per clip (all [assumed], the first test run replaces these)

I found **no published benchmark** for an 8 s, 704x1280 LTX-2.5 clip. The numbers below are my guesses, shown so you can see what drives the cost.

| Phase | L40S | A100 80GB | RunPod 4090 |
|---|---|---|---|
| Container cold start | 20 s | 20 s | 30 to 60 s (worker start; billed from start) |
| Weight load from Volume to GPU (about 40 to 60 GB) | 60 s | 40 s | 90 s (and needs offload) |
| Generation, 193 frames, distilled | 240 s | 150 s | 480 s (offload) |
| Encode, write mp4 | 10 s | 10 s | 10 s |
| **Total billed** | **about 330 s** | **about 220 s** | **about 650 s** |
| **Cost per clip** | 330 x 0.000639 = **$0.21** | 220 x 0.000791 = **$0.17** | 650 x 0.00044 = **$0.29** |

Sensitivity: if generation takes 3x longer than I guessed, L40S is about $0.55 and A100 about $0.40 per clip. A first run of both test shots in one container (weights loaded once) should cost roughly $0.30 to $1.00 total. That is the number the script will print before you say go.

If the container stays warm between the two shots, the second clip skips cold start and load. The script runs all shots of one spec file in one container for that reason.

### Recommendation

**Modal L40S 48GB, distilled model, fp8-cast.** It is the cheapest that fits officially. A100 80GB is about the same cost per clip if it really is faster, and it is the fallback if L40S runs out of memory or is too slow. RunPod 4090 is **not recommended** because the model only fits there through unsupported conversions, and its price in the sources is inconsistent. The Wan 2.2 5B backup does fit a 24 GB 4090 and RunPod becomes sensible only for that backup.

### Storage cost (owner's worst-case assumption)

- Weights: roughly 70 to 100 GB in one Modal Volume (`genvideo-weights`), downloaded once from Hugging Face by the Modal container.
- **Worst case used in every estimate: 100 GB x $0.10 per GB-month = $10.00 per month ($0.33 per day, about $0.014 per hour).** I could not find Modal's real Volume price in my sources [unverified]; this is the owner's assumption, not a quote. The script reads the real Volume size after each run and uses the real size if it is under 100 GB.
- `plan` prints a storage line in every estimate: the monthly worst case, and the share charged to this run (worst case divided by 30 days, counted per day the Volume exists, so the first run shows $0.33 for the day). It is shown separately from the GPU total and also added to the "all-in" figure, so the number you say "go" to includes it.
- The monthly storage cost counts against the $10 spend limit suggested in section 7. With the Volume alone at $10.00 a month in the worst case, **raise the suggested monthly limit to $20** (or delete the Volume between test sessions, see 8.1).
- Keeping the weights avoids re-downloading 70+ GB per run.

## 3. Does `modal` install? Network hosts

Checked in a scratch venv outside the repo: `pip install modal` **succeeded**, version **1.7.1**, imports fine. It used PyPI only, which is allowed by default. I did not call any Modal host (no `modal token`, no `modal run`), and I did not probe any other host.

Hosts needed (nothing was contacted; confirm each by approving it, or by the first blocked-host report):

| Host | Why | Status |
|---|---|---|
| `pypi.org`, `files.pythonhosted.org` | install `modal` | allowed by default (package registries) |
| `api.modal.com` | Modal client API (apps, functions, volumes, results) [from my knowledge of the client, unverified] | **not approved yet** |
| `modal.com` | possibly auth/docs, not required at run time [unverified] | not approved, probably not needed |
| `huggingface.co` and the Xet hosts (`cas-server.xethub.hf.co`, `cas-bridge.xethub.hf.co`, `transfer.xethub.hf.co`, `us.aws.cdn.hf.co`) | weights download | already approved earlier in this environment. Note: the download runs on Modal's network, which is **not** governed by this environment's allowlist. These hosts matter here only if we download or inspect model files from the sandbox, which the plan avoids. |
| `github.com` | clone `Lightricks/LTX-2` inside the Modal image build | reached from Modal's builder, not from this sandbox |
| Any host Modal's file-transfer layer uses for large Volume or function results | unknown [unverified] | will be named by the first blocked-host report |

Rule for the run: if any host is blocked, the script stops, prints the exact host, and waits. It never retries through another route and never changes network settings.

## 4. Design of `scripts/genvideo.py`

Not written yet. Written after you approve this plan.

### Spec file (JSON, one file per run, up to 4 shots)

```json
{
  "project": "genvideo-test",
  "platform": "modal",
  "gpu": "L40S",
  "model": "ltx-2.5-distilled-fp8",
  "max_cost_usd": 1.50,
  "shots": [
    {
      "id": "A",
      "start_image": "assets/genvideo-test/start-frames/product-approved.png",
      "prompt_file": "projects/genvideo-test/prompts/shot-A.txt",
      "seconds": 8,
      "size": "720x1280",
      "fps": 24,
      "seed": 1234
    }
  ]
}
```

Required per shot: project, shot id, model, start image path, prompt file, seconds, size, fps, seed, max_cost_usd (as in your brief). `model` is `ltx-2.5-distilled-fp8`, `ltx-2.5-distilled-bf16` or `wan-2.2-ti2v-5b`. The script rejects unknown keys and any value over a cap.

### Flow

1. `plan` (default, free, no network): validate the spec, check the image exists and is under 25 MB, read the prompt, compute frames (8n+1) and the generation size (multiple of 32), print the **cost estimate** (GPU + CPU + memory, cold start + load + generation, **Volume storage worst case**, and the worst case at the timeout) and the caps. Then **stop**.
2. `run --go-token <value>`: runs only if the run's token matches the one printed by `plan` for exactly this spec. Typing "go" in the chat is your approval; I then pass the token. This makes it impossible to run a spec that changed after you approved the estimate.
3. Upload start images and prompts to the job (as function arguments, small files).
4. One Modal function per spec, one GPU container for all shots. Model weights live in a **Modal Volume** (`genvideo-weights`), mounted read-only on runs and written only by a separate one-time `fetch-weights` command, which also needs its own printed estimate and "go".
5. Per shot: generate, extract audio, mux, scale/crop to 720x1280, re-encode if over 25 MB (lower bitrate until under 24 MB; fail if impossible). Return bytes to the sandbox.
6. Write `inbox/<project>/genvideo-<shot id>-<seed>.mp4`. Never overwrites; refuses if the name exists.
7. Print real cost and time per shot and in total (from the container's measured seconds times the rates above, plus the Modal usage page figure as the check that the user does by eye). Append to the run log.

### Safeguards (all required)

| # | Rule | How |
|---|---|---|
| a | Estimate, then wait for "go" | `plan` prints and exits; `run` needs the matching token. No auto-run path exists. |
| b | Caps | Hard-coded ceilings in the script that a spec cannot raise: max 4 clips per run, max 8 s per clip, max 1 retry per clip (a retry is billed and counted in the total), max total spend per run = the spec's `max_cost_usd` and never above $3.00. The estimate must be under the cap or `plan` refuses. |
| c | Token | Only read from the environment variables `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET`. The script checks they are set (reports "set" or "missing", never the value), passes them to the client in memory, never writes them to a file, a log, a spec, an exception message or the command line. No `modal token set`, no `~/.modal.toml`. |
| d | Hard timeout, always stops | Function timeout = (generation estimate x 2) + load time, never over 15 minutes per shot and 30 minutes per run. `scaledown_window` / idle time set to the minimum so the container stops right after the last shot. Everything runs in `with app.run():` so the app is stopped on success, error or Ctrl-C (a `finally` also calls stop). After each run the script lists running containers for the app and prints "0 running" or the container ids it could not stop and exits non-zero. |
| e | Real cost and time reported | Per shot and total, plus the number to compare on the Modal usage page. |
| f | Run log without secrets | `output/genvideo/runs.jsonl`: time, spec hash, shot ids, seeds, GPU, seconds, estimated and measured cost, exit status, host-block report. A filter drops any value matching the token env var content or a `ak-`/`as-` token pattern before write. The log never holds prompts' image bytes. |

Also: no concurrency (one container), `min_containers=0`, no schedules, no web endpoints (`*.modal.run` never opened), no volume deletion code.

### Where things live

- Script: `scripts/genvideo.py`. Modal app definition in `scripts/genvideo_modal.py`, imported only on `run`.
- Specs: `projects/<project>/genvideo/<name>.json`. Prompts: `projects/<project>/prompts/<shot>.txt` (the full prompt, not stripped; the audio sentence stays in because LTX makes audio).
- Add `modal` to `requirements.txt` as an optional line, version pinned after the first successful run.
- Output: `inbox/<project>/`. Nothing in `final/` or `assets/` is touched.

## 5. Test shots (run only after approval)

Project name for the test: **`genvideo-test`**. It is not `kids-pocket-microscope` because that project exists only on the PR #42 branch, not on `origin/main`.

**Upload these two files to the repo (each under 25 MB, PNG or JPG) on the new branch, in this exact folder:**

| Shot | Folder | File name | What it is |
|---|---|---|---|
| A, product reveal | `assets/genvideo-test/start-frames/` | `product-approved.png` | the approved TinyLab product image (step (c) of the Flow prompts) |
| C, mug | `assets/genvideo-test/start-frames/` | `clip4-mug-still.png` | the clip 4 start still (step (h), steaming mug, Juno from behind) |

Both 8 s, 720x1280 (generated at 704x1280, then fitted), 24 fps, seed 1234 for A and 1234 for C (the same seed on purpose, so a later retry changes one thing).

Prompts: shot A uses the printed clip 3 v3 prompt, shot C the printed clip 4 v3 prompt (with the "no music, no tones" ending). I create the two prompt files from the text already shown to you; I do not rewrite them. The LTX prompt format may prefer shorter text; if the first run ignores the long locks, I propose a shortened version and wait for your OK.

### 6-point score sheet (per shot, score 0 to 2: 0 fail, 1 usable with fix, 2 good)

| # | Check | How to judge |
|---|---|---|
| 1 | Product shape holds | Same rounded-rectangle body, coral colour, lens barrel, 3 buttons and screen in every frame. Compare frame 0, middle, last. |
| 2 | No invented text | No letters, logos, labels or numbers on product, mug or screen in any frame. |
| 3 | Smooth motion | No jumps, melting, flicker, extra fingers; the hand and steam move naturally. |
| 4 | Sharp at 720p | Edges and the screen leaf detail are clean at full size, no smear. |
| 5 | Close to the Flow clip | Same look, kitchen, lighting and action as the Flow clip for the same shot; audio is clean voice or silence, no music or tones. |
| 6 | Time and cost | Measured seconds and dollars against the estimate and the cap; a clip is acceptable if cost is within 1.5x of the estimate. |

Total out of 12. Suggested bar: 9 or more and no 0 on points 1 and 2.

## 6. Backups

- **LTX out of memory or too slow on L40S:** the same spec with `"gpu": "A100-80GB"` (plan prints a new estimate and waits for "go" again).
- **LTX unusable:** Wan 2.2 TI2V-5B on Modal L40S, same script, `model: wan-2.2-ti2v-5b`, silent output (flagged in the log).
- **Modal blocked:** RunPod serverless backup. Not designed in detail here. It is built only if Modal is unusable, and it needs its own host list and token secret names, which I would propose first.

## 7. Steps you must do yourself

1. **Read the LTX-2.5 licence** on the official model page and confirm the "free under $10M revenue" term applies to you. Confirm the official repo and Hugging Face names.
2. **Modal sign-up** at modal.com (your own account and payment method).
3. **Set a workspace spend limit** in Modal's billing settings, before any token exists. Suggested: **$10 per month** while testing.
4. **Create an API token** in Modal settings (Token ID and Token Secret). Never paste it in chat.
5. **Add environment secrets** to the Claude Code cloud environment: `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET`. I will not read or print them; I will only report "set" or "missing".
6. **Host approval:** approve `api.modal.com` (and any further exact host the first blocked-host report names), with exact names and no wildcards, through the environment approval card. I will list the exact hosts to you before sending the card.
7. **Upload the two start frames** to `assets/genvideo-test/start-frames/` with the names above.
8. **Read the Modal pricing page** for the Volume storage line and the L40S/A100 rates, and tell me if they differ from this plan.
9. **Approve this plan**, then the one-time weight download estimate ("go" #1), then the test run estimate ("go" #2).

Nothing runs between those steps without your explicit "go".

## 8. Additions approved by the owner

### 8.1 Storage in every estimate, and a command to delete the weights Volume

- Every `plan` output includes the Volume line from section 2 (worst case 100 GB x $0.10 = $10.00 per month) and an all-in total. A `fetch-weights` estimate also shows it, because that command creates the cost.
- New command: `python3 scripts/genvideo.py delete-weights`. Safeguards:
  1. Runs only when the owner says so; I never call it on my own, including after errors or at the end of a session.
  2. First prints the Volume name, its size and files count (read-only listing), and what deleting means: the next run must download the weights again (estimate printed first, "go" needed).
  3. Needs a typed confirmation token printed by that listing (same pattern as the run token). Wrong token or no token: nothing is deleted.
  4. Deletes only the Volume named `genvideo-weights`, never any other volume, app or secret. The name is hard-coded.
  5. After deleting, lists volumes again and prints "genvideo-weights: gone" or the error. It writes a line to the run log. It uses the same token handling as section 4(c).
- It does not delete the run log, the inbox outputs or any repo file.

### 8.2 Can LTX-2.5 take a supplied narrator audio track?

Short answer: **probably yes through an audio-to-video (A2V) mode, but the sources conflict, so it must be tested before we rely on it.** I ran no model.

What the sources say (web search, third-party and vendor docs, none read directly from the model repo):
- **Says yes:** [Runware's LTX-2.5 Pro audio-driven guide](https://runware.ai/docs/models/lightricks-ltx-2-5-pro/guides/audio-driven) describes one reference photo plus your own voice track producing a lip-synced take. [LTX's API](https://ltx.io/blog/audio-in-ai-video-generation) is described as taking an audio file of at least 2 s (max 20 s on the fast 720p/1080p tier), with video length following the audio. A community project, [PortOS PR #11243](https://github.com/atomantic/PortOS/pull/11243), says it lip-syncs locally on LTX-2.5 using an audio slice as the audio-to-video input. An open-source description of the LTX-2 repository says its A2V pipeline passes the original waveform through to the output.
- **Says no:** the [LTX blog on open-source lip sync](https://ltx.io/blog/open-source-lip-sync-models) says LTX-2.5 generates speech jointly with the picture and does **not** take an existing face plus a separate audio file to re-sync the mouth.
- **Not resolved:** whether the open weights we would run on Modal include the A2V path, or whether it is a hosted-API feature only. I could not confirm this.

What it would mean for this project:
- **Best case:** we pass the approved Flow narrator audio (8 s or shorter, WAV, well under the 20 s limit) and the picture is generated to follow it. The voice stays exactly the approved one, and the "model invents its own voice" problem in section 0 goes away. The clip length follows the audio length.
- **Narrator clips (3, 4, 5) have no faces and no lips**, so lip-sync accuracy is not the test. The question is only whether the model accepts the audio as input, keeps it unchanged in the output, and does not add music, tones or sound effects.
- **Dialogue clips (1, 2)** would need real lip-sync, a harder test, and likeness/voice rights are unchecked. Not part of the first tests.
- The audio file is the owner's existing Flow audio. It must be uploaded through the repo like the start frames. Nothing from ElevenLabs is used.

Plan for it (only after the setup is done and a "go" is given):
1. Add an optional spec field `audio_file` (WAV or MP3, 2 to 8 s, under 20 MB). If set, the script uses the A2V path, and `seconds` must equal the audio length (checked with ffprobe); otherwise it refuses.
2. Add **Shot B (audio-led)** to the test set, only if the owner uploads a narrator audio file to `assets/genvideo-test/audio/narrator-3.wav`: same start frame as Shot A, with the clip 3 narrator audio. It runs in the same container as A, so the extra cost is generation time only (the estimate will show it).
3. Add score-sheet point 7, pass/fail: **supplied audio kept unchanged** (same length, no added music or tones, level within 1 dB, checked with the same tone check used on the Flow clips).
4. If the A2V path is not in the open weights, `plan` says so before any spend and Shot B is dropped; the picture-only result of Shots A and C remains the test.

Open questions for the owner (no action needed yet): whether to include Shot B in the first test, and which narrator clip audio to upload for it.
