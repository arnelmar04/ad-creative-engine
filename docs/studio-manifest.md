# Studio manifest

`python3 scripts/build.py studio-manifest [project]` prints one JSON object that says what the engine can really do today. It is read from the code and config at run time; nothing in it is typed by hand per project. Run it after every engine change (see CLAUDE.md, "Studio rules").

## Shape

```json
{
  "studio_manifest": 1,
  "engine": {"commit": "<short git hash>", "date": "<commit date, ISO 8601>"},
  "looks": [{"id": "A|B|C|D", "built": true}],
  "effects": [{"name": "<effect>", "status": "built|partial|described"}],
  "scene_types": [{"id": "<type>", "looks": ["A", "B", "C", "D"], "status": "built|partial"}],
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
| `scene_types` | the `TYPES` table in `graphics.py` | `looks`: A, B and D for every type (A and B re-skin the D layouts); C only if a `<scene fn>_c` function exists. `status`: `built` if all four looks, else `partial` |
| `formats` | `style/formats.json` | `ready` is `built`, `partly-ready` is `partial`, `needs-build-support` is `not_built`. `aspects` is `["9:16"]` unless the format lists its own, because the safe box and all scene geometry are 9:16 only |
| `project` | `projects/<name>/project.json` | `scenes` come from `scenes[].start`; `trigger` is the spoken word (with `#n` for a repeat and a signed offset) or `line start` |

Limits: a scene type's `looks` says which looks have code, not that each was rendered; Look D is the only one used in a finished video. Options such as `single_file` on `drag-drop-file` or `together` on `toolkit` are look D only and are not shown in `looks`. Effect statuses are marker checks, not renders.

## Example (shortened)

```json
{
  "studio_manifest": 1,
  "engine": {"commit": "c1cc4b0", "date": "2026-12-17T01:02:46+07:00"},
  "looks": [{"id": "A", "built": true}, {"id": "D", "built": true}],
  "effects": [{"name": "apple-toggles", "status": "built"}, {"name": "spotlight", "status": "described"}],
  "scene_types": [{"id": "toggles", "looks": ["A", "B", "C", "D"], "status": "built"}],
  "formats": [{"id": "talking", "status": "built", "aspects": ["9:16"]}, {"id": "vsl", "status": "not_built", "aspects": ["9:16"]}],
  "project": {"name": "ai-ad-portfolio", "look": "D", "glide": {"line": 1, "split_after_word": null, "seconds": 0.6},
              "scenes": [{"line": 2, "type": "drag-drop-file", "trigger": "line start"}]}
}
```
