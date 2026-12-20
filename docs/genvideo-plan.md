# genvideo plan: video clips from this repo on a rented per-second GPU

Status: **PLAN ONLY.** Nothing here has been run. No account, no spend, no generation, no MCP call, no key was used or looked at. `inbox --confirm` stays held. PR #42 is not merged.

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

### Storage cost

- Weights: roughly 70 to 100 GB in one Modal Volume, downloaded once from Hugging Face by the Modal container (the download runs inside Modal, not from this sandbox).
- **Volume storage price: I did not find it in my sources [unverified].** Do not assume it is free. Read the Volumes line on your Modal pricing page and the usage page after the first download. If it were about $0.05 per GB-month it would be about $3.50 to $5 per month. The script will print the Volume size after each run so the real figure can be checked.
- Keeping the weights is the point: re-downloading 70+ GB for every run costs minutes of billed GPU or CPU time.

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

1. `plan` (default, free, no network): validate the spec, check the image exists and is under 25 MB, read the prompt, compute frames (8n+1) and the generation size (multiple of 32), print the **cost estimate** (GPU + CPU + memory, cold start + load + generation, and the worst case at the timeout) and the caps. Then **stop**.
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
