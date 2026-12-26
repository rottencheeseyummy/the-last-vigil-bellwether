# The Last Vigil: Seven Nights at Bellwether

A first-person survival horror game set in Bellwether Memorial House, Pennsylvania, in November 1994. As the new caretaker, spend seven nights tending the building, comparing burial records and using relics to survive encounters with the Hollow Mourner.

## Download and play

Take `TheLastVigil-v1.0.0-windows.zip` from the [Releases page](https://github.com/rottencheeseyummy/the-last-vigil-bellwether/releases), unpack it and start `TheLastVigil.exe`. The `.exe` and the `.pck` must stay in the same folder. Windows 10 or 11, 64-bit, with a Vulkan graphics card. Headphones recommended.

## Open and run

Use Godot **4.8 stable** with Forward+ and Jolt Physics. Blender **5.3** is for rebuilding assets. In the Godot Project Manager, import the root `project.godot`, open the project and let the asset import finish. Press **F5** to run `scenes/main_menu/main_menu.tscn`. From the project root, the equivalent commands are below. Substitute your Godot console executable for `godot`.

```powershell
godot --editor --path .
godot --path .
```

## Default controls

| Input | Action |
|---|---|
| Mouse, W / A / S / D | Look, move forward / left / back / right |
| Shift, Ctrl, Alt | Hold to sprint, toggle crouch, slow walk |
| E, F | Interact (hold for timed actions), toggle flashlight |
| 1 / 2 / 3 | Vigil Bell / Ashen Censer / Mortuary Seal |
| 4 / 5 | Lantern / Ledger |
| Left click, Q | Use equipped relic, stow it |
| Right click | Bound to `relic_alt`. No secondary action is wired in the player scripts. |
| Tab, J, Esc | Objectives, documents, pause |

`scripts/core/settings_manager.gd` registers physical keys and saves bindings and preferences in `user://settings.cfg`. Rebinding an occupied key swaps bindings. Sprint and crouch can each use hold or toggle.

## Graphics

High is the default preset. Changing an individual preset value selects Custom.

| Setting | Effect |
|---|---|
| Fullscreen and resolution | Fullscreen keeps the desktop size and multiplies render scale by the selected height divided by desktop height, clamped to 25–100%. Windowed mode sizes and centres the window. Native windowed uses three quarters of the screen. |
| Render scale | 50–100% internal 3D resolution. Effective scales below 99% select FSR2. |
| VSync and FPS limit | Synchronize presentation to the display and cap engine frame rate. Zero removes the engine cap. |
| Shadow quality | Low through Ultra set positional atlas sizes to 1024 / 2048 / 4096 / 8192 and directional sizes to 1024 / 2048 / 4096 / 4096. Positional filtering ranges from hard to high-quality soft shadows. |
| Volumetric fog | Off or Low / Medium / High. Volume size and depth rise from 64/64 to 96/80 to 128/128. Filtering starts at Medium. |
| Ambient occlusion | Off or three SSAO quality levels. High uses full resolution. |
| Reflections | Off, or one baked reflection probe per room plus screen-space reflections with 32 or 96 steps. The mirrors in the hall, corridor and mourning room are always real planar mirrors, drawn only while you are near them. |
| Global illumination | Ambient only, baked light volumes (VoxelGI for nine rooms), or baked volumes plus screen-space indirect light (SSIL). |
| Texture quality | Low / Medium / High use mip biases of 1.5 / 0.6 / 0 and anisotropic filtering of 2× / 4× / 16×. |
| Anti-aliasing | Off, FXAA, TAA or 4× MSAA. TAA requires effective scale of at least 99%. |
| Brightness and field of view | Environment brightness multiplier 0.6–1.6 and player camera FOV 60–95°, default 72°. |

## Project structure and import

- `scenes/` contains scene entry points. `scripts/` contains runtime systems, UI, night scripts and offline tools.
- `resources/` holds night definitions, layout, placements and shared materials. `shaders/` contains rendering code.
- `assets/` holds runtime models, textures and audio. `blender_source/` contains model generators and Blender sources.
- `tests/` contains Godot test scenes and a Bash runner. See [Systems](documentation/SYSTEMS.md), [Asset pipeline](documentation/ASSET_PIPELINE.md) and the [game guide with spoilers](documentation/GAME_GUIDE.md).

In `project.godot`, `[importer_defaults]` enables scene mesh LOD generation and assigns `scripts/tools/post_import.gd`. It walks each imported GLB, skips surfaces without materials and strips everything from the first dot in each material name. For example, `wood_oak.001` resolves to `res://resources/materials/wood_oak.tres`. Missing resources produce a warning and leave the imported material in place. Check the Import dock and reimport affected scenes after changing slots or the hook.

## Tests

After import, run from the project root. Keep the separator before game arguments and give each run a distinct save slot.

```powershell
godot --headless --path . res://tests/compile_check.tscn -- --test --slot=compile
godot --headless --path . res://tests/autoplay.tscn -- --test --slot=n3 --night=3 --reload
godot --headless --path . res://tests/events_test.tscn -- --test --slot=e3 --night=3
godot --headless --path . res://tests/regression_test.tscn -- --test --slot=r3 --night=3
godot --headless --path . res://tests/leak_test.tscn -- --test --slot=leak
godot --path . --resolution 1920x1080 res://tests/perf_probe.tscn -- --test --slot=perf --presets=0,1,2,3
godot --path . --resolution 1280x720 res://tests/capture.tscn -- --test --windowed-test --slot=cap --views=hall,office --night=2
```

The load check prints `CHECKED` and `BAD`. Autoplay checks paths, interaction rays and objectives. Use nights 1–7, `--reload` for stage reloads, `--ghost` to retain the ghost, and on night 7 `--ending=good`, `bad` or `secret`. The secret test seeds all cards. The events scene exercises scripted triggers and encounters. Inspect `RESULT`, problems, engine errors and exit codes. The regression scene replays defects that were fixed before. The leak test walks a body of the player's size through the whole building and reports holes and ways out. `perf_probe` prints frame rates per preset and room. Capture needs a window and writes PNGs to `user://` by default.

In Bash, set `GODOT` to the executable path and run `bash tests/run_nights.sh`. This launches seven processes in parallel. Set `NIGHTS="3 4"` to limit the run, `SCENE=res://tests/events_test.tscn` to switch suites and `OUT` to change the log directory from `/tmp/vigil_tests`.

## Rebaking light and navigation

After moving furniture, walls or lamps (`scripts/tools/gen_placements.py`, then `check_placements.py`), bake again. This needs a window and takes about 20 seconds.

```powershell
godot --path . res://scripts/tools/bake_level.tscn -- --test
```

## Windows export

Use Godot 4.8 stable export templates. Create the `export` directory if needed. Choose **Project → Export → Windows Desktop → Export Project** or run the following from the root.

```powershell
godot --headless --path . --export-release "Windows Desktop" export/TheLastVigil.exe
```

`export_presets.cfg` targets Windows x86-64, includes JSON with project resources and excludes tests, Blender sources, documentation, export output and generator files. Distribute the executable with its separate `.pck` file.

## Known limitations

- **Voices are synthesized.** There is no voice actor. Mrs. Crane and the recordings are formed murmurs that rely on the subtitles.
- **No person has listened to the audio.** All 245 sounds are synthesized and were checked by measurement only (level, clipping, loops). The weakest are probably Mrs. Crane, the weeping and the solo strings. Content below 60 Hz is lost on laptop speakers.
- **No person has played it through.** A bot has completed all seven nights and three endings. Scare timing, difficulty and the 12-18 minutes per night are design estimates, not playtest results.
- **The caretaker has no body.** Only the hands and sleeves are modelled, so looking down shows no legs and mirrors show the room without you.
- **Cloth is simulated with spring bones** on the skirt, veil and hair, not with a full cloth solver. In fast poses strands can cross the body.
- **Mrs. Crane has only two facial movements**, blinking and opening the jaw. Her lips do not form words, and her expression does not change. She only appears on the first night.
- **Censer and lantern hang rigidly** in the hand; their chains do not swing physically.
- **Tested on one computer** (RTX 4060 Laptop, i7-13650HX, Windows 11). At 1080p it measured 113-134 fps on High and 76-96 fps on Ultra. Weaker hardware is untested.
- **Right mouse button** is bound but has no function.
- **The executable is not signed**, so Windows SmartScreen may warn on the first start.
