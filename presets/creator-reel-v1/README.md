# creator-reel-v1 (saved look)

The creator-reel style system as design tokens only: liquid glass, Dynamic Island capsules, editorial type, soft motion, phone frame, cursor, caption pill, safe zones and the layout rules.

- Use: `python3 scripts/build.py <project> new --preset creator-reel-v1` copies `style.json` into `projects/<project>/style.json` and sets `"preset"` in project.json. Without `--preset` nothing is copied.
- It holds no script, no text, no logo, no avatar, no clips, no voice and no font files (family names only).
- Source: `projects/creator-reel-sample/style.json`, kept there unchanged so that project stays byte-identical; this is a stripped copy.
