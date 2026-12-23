# Starting a new project (blank by default)

1. `python3 scripts/build.py <name> new` creates a blank project from `projects/_template/` only: minimum config, empty script, empty scene plan, no look, no effects, no avatar, no voice, no clips, and empty folders in `assets/<name>/` and `inbox/<name>/`. Nothing is read from another project.
2. Choose format, strategy and look yourself (a stage that needs a look stops until `look` is set).
3. Saved looks are optional: `new <name> --preset creator-reel-v1` copies that preset's `style.json` only (`presets/<id>/README.md` says what it holds). No script, assets, avatar, clips or voice come with it.
4. `python3 scripts/build.py <name> carried-over` prints ALWAYS ON (engine rules), SAVED LOOK (preset or none) and PROJECT ONLY (each item `empty` or `has content`).
5. The same report compares your files (sha256) and non-default settings with every other project. A match is marked LEAKED and the exit code is 1.
6. Presets are listed in `build.py studio-manifest` under `presets`.
