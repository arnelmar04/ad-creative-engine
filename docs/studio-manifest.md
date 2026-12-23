# Studio manifest

`python3 scripts/build.py studio-manifest [project]` prints one JSON object that says what the engine can really do today. It is read from the code and config at run time; nothing in it is typed by hand per project. Run it after every engine change (see CLAUDE.md, "Studio rules").

## Shape

```json
{
  "studio_manifest": 1,
  "engine": {"commit": "<short git hash>", "date": "<commit date, ISO 8601>"},
  "looks": [{"id": "A|B|C|D", "built": true}],
  "effects": [{"name": "<effect>", "status": "built|partial|described"}],
  "scene_types": [{"id": "<type>", "looks": ["A", "B", "C", "D"], "status": "built|partial",
                   "options": [{"name": "<option>", "looks": ["D"]}]}],
  "formats": [{"id": "<format>", "status": "built|partial|not_built", "aspects": ["9:16"]}],
  "project": null
}
```

With a project name, `project` is `{"name", "look", "glide", "scenes": [{"line", "type", "trigger"}]}`; `glide` is `null` or `{"line", "split_after_word", "seconds"}`.

## Where each part comes from

| key | source | rule |
| --- | --- | --- |
| `engine` | `git` in the repo | `rev-parse --short HEAD` and the date of the last commit |
| `looks` | `scripts/adv/looks.py` and `graphics.py` | D is the built-in layout; A and B need their CSS in `looks.CSS`; C also needs `scene_*_c` layouts |
| `effects` | markers in `graphics.py` and `video.py` (`EFFECTS` in `scripts/adv/manifest.py`) | `built`: all its function markers exist; `partial`: only a part exists (a tick inside another scene, the glide intro); `described`: text only. The 14 are the ones in `docs/audit-effects-looks-formats.md` |
| `scene_types` | the `TYPES` table in `graphics.py` (and its scene functions for `options`) | `looks`: A, B and D for every type (A and B re-skin the D layouts); C only if a `<scene fn>_c` function exists. `status`: `built` if all four looks, else `partial`. `options`: the keys the scene function branches on (`if sc.get("key")`; `no_<key>` when the branch runs on a missing key), each with the looks it works in: `["D"]` when the branch calls `_d_only(...)`, otherwise every look of the type. `end` (an optional end trigger, read by the scene-window code) is listed for every type |
| `formats` | `style/formats.json` | `ready` is `built`, `partly-ready` is `partial`, `needs-build-support` is `not_built`. `aspects` is `["9:16"]` unless the format lists its own, because the safe box and all scene geometry are 9:16 only |
| `project` | `projects/<name>/project.json` | `scenes` come from `scenes[].start`; `trigger` is the spoken word (with `#n` for a repeat and a signed offset) or `line start` |

Limits: a scene type's `looks` says which looks have code, not that each was rendered; Look D is the only one used in a finished video. Options are listed per scene type under `options`: `drag-drop-file` `single_file` is `["A", "D"]`; `toolkit` `together` and `no_pill` (a toolkit without a `pill` is the logo-only tiles) are `["A", "D"]` (built for Look A in the brief-to-ad build, stills only, not yet rendered as a video); `end` works in every look the type has. Effect statuses are marker checks, not renders.

## Example (shortened)

```json
{
  "studio_manifest": 1,
  "engine": {"commit": "c1cc4b0", "date": "2026-12-17T01:02:46+07:00"},
  "looks": [{"id": "A", "built": true}, {"id": "D", "built": true}],
  "effects": [{"name": "apple-toggles", "status": "built"}, {"name": "spotlight", "status": "described"}],
  "scene_types": [{"id": "drag-drop-file", "looks": ["A", "B", "C", "D"], "status": "built",
                   "options": [{"name": "single_file", "looks": ["A", "D"]}, {"name": "end", "looks": ["A", "B", "C", "D"]}]}],
  "formats": [{"id": "talking", "status": "built", "aspects": ["9:16"]}, {"id": "vsl", "status": "not_built", "aspects": ["9:16"]}],
  "project": {"name": "ai-ad-portfolio", "look": "D", "glide": {"line": 1, "split_after_word": null, "seconds": 0.6},
              "scenes": [{"line": 2, "type": "drag-drop-file", "trigger": "line start"}]}
}
```


## Capabilities, rectangles and layout (added)

```json
"capabilities": {"caption_line_override": true, "scene_offset_scale": true, "face_check": true, "marked_stills": true, "url_guard": true},
"scene_types": [{"id": "drag-drop-file", "...": "...", "rect": {"x": 64, "y": 320, "w": 824, "h": 634}, "hides_avatar": false,
                 "rect_from": "ai-ad-portfolio:s1 (resting capsules, no offset or scale)"}],
"project": {"safe_zone": {}, "app_zones": [], "caption": {"y": 1000, "height": 60, "overrides": []}, "face_zone": {},
            "scenes": [{"id": "s2", "rect": {}, "placed": {}, "offset": {"x": 0, "y": 0}, "scale": 1, "hides_avatar": false}]}
```

`rect` is the default rectangle in 1080x1920 output px (the union of the scene's resting capsules; dragged chips, cursors and float are not part of it). `placed` is the rectangle after `offset` and `scale`. `capabilities` values are true only when the code markers are present.

`project.safe_zone` is the one box the checks use. For brief-to-ad it is `{"x0": 64, "x1": 888, "y0": 290, "y1": 1248, "includes_captions": true}`: captions and graphics share it, and the bottom app zone starts at y 1248.

Free width and height: `capabilities.scene_free_resize` is true. Each scene type has `"resize": "free"` (or `"fit"` for toggles), `limits {min_w, min_h, max_w, max_h, from}` (px, taken from a real scene of that type; the type's variants and the project's scene differ, so read the scene's own `limits` too) and `free_looks` (`["A","B","D"]`). Each project scene adds `requested` (the rectangle asked for: x, y, w, h), `placed` (what is drawn and checked), `clamped` (true when width or height was moved to a limit), `free` (true when `width` / `height` were given), `limits`, and `font_scale` (1 at default; smaller when the text steps down). `scale`, `scale_x`, `scale_y` and `fitted` stay for old configs (`capabilities.scene_nonuniform_scale`: a non-uniform scale is fitted, never stretched). The preview pack (`build.py <project> preview-pack`) is described in `docs/ad-video-system.md`.

Face track: `capabilities.face_track` is true. `project.face_track` is a list, one entry per script line: `{line, file, duration, samples: [{t, xc, half_w, top, chin}], missed}`. A sample every 0.25 s from t = 0 plus the last frame, in 1080x1920 px (clip pixels x 1080 / clip width; note `face_zone` and `intro.head` are source px on the 720x1280 clips, x1.5 gives these). A sample with no face is `null` and its time is in `missed` (never guessed). Detector: OpenCV's bundled Haar cascades (opencv-python-headless, pinned in `requirements.txt`; nothing is downloaded at run time); the box runs from the brow to the chin, so `top` is below the skull top. `project.face_track_info` describes the units and lists the misses; `project.clip_checks` is the framing check (median measured face against `intro.head`). `build.py <project> check-clips` prints the same numbers and writes first / middle / last stills with the box and the top and chin lines to `.build/<project>/face-stills/` (not committed).

`presets`: array of saved looks (`id`, `name`, `contains`), read from `presets/*/preset.json`. A preset is never applied by default; `build.py <p> new --preset <id>` copies its style only.

`styles`: array of video styles (`id`, `name`, `description`, `video_type`, `effects` with `name` and `ready`), read from `styles/*/style.json`. For an engine scene type, `ready` comes from the engine status (built = true).
