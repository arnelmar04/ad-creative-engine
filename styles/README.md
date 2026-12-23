# Video styles

A style is a named recipe for one kind of video. One folder per style: `styles/<id>/style.json`.
1. Only add a style that a real project already proves; `sample` points at that project.
2. Fields: id, name, description, video_type, platforms, ratio, length_s, preset, effects, needs, checks, sample.
3. `preset` is a saved look in `presets/<id>/`, or null if the style uses an engine look.
4. Every effect has `ready`: true only if the repo already builds it. Give engine scenes a `scene_type`: the manifest then takes `ready` from the engine (built = true), so it cannot be wrong.
5. `needs` is what Arnel must supply; `checks` is what runs on it.
6. `build.py studio-manifest` lists every style under `styles`; `build.py <project> new --style <id>` makes a blank project, copies the preset and writes `style` and `needs` into project.json.
7. Run `build.py <project> carried-over`: it must say LEAKED: 0.
