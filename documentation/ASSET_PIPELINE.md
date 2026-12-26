# Asset pipeline

Run commands from the project root unless a section changes directory. Use Blender 5.3 for scripts that import `bpy`, including the OpenVDB retopology steps. Use system Python 3.12 with NumPy, SciPy and Pillow for the other generators. Audio also uses `ffmpeg` with libvorbis and `ffprobe`. Generators write to the project, so coordinate rebuilds with anyone editing or importing the same assets.

## Rooms, props and relics

These PowerShell examples assume `blender` and `python` resolve to the executables.

```powershell
blender -b --factory-startup -P blender_source/environment/build.py -- entrance hall office archive corridor mourning maintenance
blender -b --factory-startup -P blender_source/environment/build.py -- stair_main stair_service stair_deep crypt passage unnamed sealed doors
blender -b --factory-startup -P blender_source/environment/verify.py --
foreach ($group in 'archive','crypt','documents','entrance','exterior','maintenance','mechanism','office','statues') {
    blender -b --factory-startup -P "blender_source/props/$group.py"
}
blender -b --factory-startup -P blender_source/relics/relics.py -- all
python scripts/tools/gen_placements.py
```

- Environment `build.py` dispatches each ID to `room_<id>.py` and `doors` to `doors.py`. Shared geometry comes from `envlib.py`, `parts.py` and `stairlib.py`. Inspect room markers under `blender_source/environment/markers/`. With no paths after `--`, the verifier selects all environment GLBs.
- Prop scripts use `proplib.py` and `parts.py`. Omit arguments for the whole category or pass individual model names after `--`. Rebuild the complete category to save a complete `props_<category>.blend`. Per-prop metadata lives in `_info/`.
- `relics.py` uses `relic_lib.py`. Replace `all` with keys from `ALL` to rebuild specific items such as `relic_bell` or `flashlight`. Build relics before hands because the poses load their Blender files.
- Model outputs go to the corresponding subdirectories of `assets/models/`. `gen_placements.py` reads crypts from `resources/layout.json` and writes `resources/placements.json`. `check_placements.py` contains offline GLB and marker inspection helpers.

## Geometry and materials

One Godot unit is one metre. East is +X, up is +Y and north is −Z. Convert Godot coordinates to Blender as (x, −z, y) and export glTF with +Y up. Keep room shells in world position. Centre a prop's origin on its contact surface, with the front facing Godot +Z. Door leaves pivot at floor level on the hinge and extend along +X when closed. Use simple `-colonly` meshes for collision and ramps over stairs.

Use one UV unit per two metres for tiling surfaces, with wood grain along V. Use 0–1 UVs for stained glass, paintings, the photograph, CRT and flame. Vertex colour starts white. Lower red for dirt, green for wetness and blue for edge wear.

GLBs refer to material slots by name. Use the stems of `resources/materials/*.tres` as the slot list, for example `stone_wall`, `wood_oak`, `brass_aged`, `painting_01` through `painting_06`, `hands`, `hands_sleeve` and `mourner_face`. Godot's scene importer generates LODs and runs `scripts/tools/post_import.gd`. It strips dot suffixes and replaces matching surface materials. Check missing-slot warnings after reimport.

## Hands

From `blender_source/characters/hands/`, use the following sequence for a mesh and texture rebuild. Supply the desired target quad count and square texture width in pixels as PowerShell variables `$quads` and `$size`. The scripts take these as inputs. For a rig or action change with existing mesh, textures and skeleton, run only the last command.

```powershell
$tex = '../../../assets/textures/characters'
python skeleton_json.py
python hand_sdf.py grid.npz
blender -b --factory-startup -P retopo.py -- grid.npz low.npz $quads
python analyze.py low.npz low2.npz grid.npz
python nails.py nails.npz
blender -b --factory-startup -P uvmap.py -- low2.npz nails.npz hand_mesh.npz
python bake_geo.py hand_mesh.npz geo.npz $size grid.npz
python bake_skin.py geo.npz hand_mesh.npz $tex grid.npz
python sleeve_tex.py $tex
blender -b --factory-startup -P hands_build.py
```

`handrig.py`, `hand_poses.py` and `relic_info.py` support rigging, actions and attachment data. The build saves `characters/hands.blend` under Blender sources and writes `hands.glb` and `hands_manifest.json` under `assets/models/characters/`.

## Hollow Mourner

Work in `blender_source/characters/` with a `mourner_build/` directory for intermediates. Generate the base head before face parts, the body before cloth and the veil after the other garments. Mesh assembly produces the paint data and rig. Load the assembled scene for the animation pass.

```powershell
python mourner_head.py
python mourner_face_parts.py
python mourner_hair.py
blender -b --factory-startup -P mourner_body.py
foreach ($part in 'skirts','top','veil') {
    blender -b --factory-startup -P mourner_cloth.py -- $part
}
blender -b --factory-startup -P mourner_build.py
python mourner_textures.py all
blender -b mourner_mesh.blend -P mourner_anim.py -- all --export
```

`mourner_textures.py` also accepts individual sets such as `face`, `dress` or `veil`. The animation pass saves `mourner.blend` and calls `mourner_export.py` to write the GLB and manifest. Character textures go in `assets/textures/characters/`.

## Shared textures and material resources

From the project root, run the texture jobs and then generate the material resources once character maps are available.

```powershell
$env:TEX_WORKERS = '2'
python scripts/tools/gen_textures/run_all.py
python scripts/tools/gen_textures/gen_materials.py
```

`run_all.py` accepts job or module names for partial builds. The `mat_*` modules cover stone, wood, fabric, metal and miscellaneous surfaces. The `env_*` modules cover paintings, unique surfaces, decals and paper. Check each job's output for tracebacks. Maps live under `assets/textures/materials/` and `assets/textures/environment/`. ORM packs occlusion, roughness and metallic into red, green and blue. `gen_materials.py` connects maps and shaders to shared Godot resources. Set `MAT_OUT` to redirect those resources for inspection.

## Audio

From `scripts/tools/gen_audio/`, run the following commands.

```powershell
python build.py --workers 2
python verify.py
python audit_names.py
python write_credits.py
```

`registry.py` collects ambience, footsteps, ghost, interaction, music, relic, scare and voice generators. `dsp.py`, `phys.py` and `voicebox.py` provide synthesis helpers. The build seeds sounds by path, masters at 48 kHz, encodes Ogg Vorbis and updates `assets/audio/index.json` with paths, loop flags and measurements. Use `python build.py --only bell_ring` for paths containing that substring. Check reported failures, lengths and loop seams. The name audit compares references to audio files. The final command regenerates [audio credits](AUDIO_CREDITS.md).

After rebuilding, let a single Godot editor finish importing changes before running the [project checks](../README.md#tests).
