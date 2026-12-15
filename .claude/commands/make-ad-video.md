---
description: Make a video ad end to end (format and strategy, scripts, Flow prompts, inbox, build, report), or recommend a format and strategy
argument-hint: "[project-name] [format=<id>] [strategy=<id>] [mode=lead|partial|full] [look=D] [reference=...] [notes=...] | recommend [project-name]"
---
Use the `make-ad-video` skill. Arguments: $ARGUMENTS

The Start step accepts: Format, Strategy, Script mode, Look, Reference and Notes (the fields the AI Advertising Studio page sends). If the first word is `recommend`, run only the skill's recommend step: read the brief and return one format, one strategy, reasons, assumptions and runners-up, then stop. If the project name is empty, ask for one lowercase-with-dashes name and the intake answers in a single message. If Format or Strategy is missing, recommend one of each and wait for my approval.

Follow the skill's steps in order and obey its hard rules: I generate all images and videos myself, no MCP generation, no keys, logos unmodified, no portfolio link on screen, no B-roll unless I add it, assembly only with scripts/build.py, never invent facts or present an AI character as a real customer, a fresh branch and a merged PR for the task. Stop at gate 1 (after the strategy), at gate 2 (after the script, before any Flow prompt), and at step (d) waiting for "inbox done".
