# THE LAST VIGIL — Technical contract

Engine: Godot 4.8 stable, Forward+, typed GDScript. Assets: Blender 5.3 (Python scripts, `.blend` preserved). Windows.

- Godot console: `Godot_v4.8-stable_win64_console.exe` (set the `GODOT` environment variable to its full path)
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (run `--background --factory-startup --python x.py -- args`)
- System Python 3.12 has numpy, scipy, PIL. Blender's Python 3.13 has numpy.
- Machine: i7-13650HX (20 threads), 24 GB RAM, RTX 4060 Laptop 8 GB, about 30 GB free disk. It is shared by several agents.

## 1. Rules for everyone

1. Write only inside the paths you own (section 2). Read anything. If you need a change in someone else's file, report it at the end.
2. Only the technical director runs Godot against the real project (its `.godot` import cache does not tolerate two writers). To test in Godot, make a throwaway project in your scratch folder and copy files in.
3. No downloads, no internet assets, no third-party copyrighted work. Everything is made here. No git commands.
4. Look at your own work: render previews to your scratch folder, open the PNG with Read, criticise it honestly, fix it, repeat. A script that ran is not a model that looks right.
5. Commands should finish quickly. Split long work into independent parts and run them in parallel, at most 3 heavy processes at a time. Previews: EEVEE or Cycles OptiX at low samples.
6. Stop only processes you started.
7. No blood, gore, or real-world weapons. No imitation of existing games, films or characters. No Egyptian motifs.
8. Report honestly what is weak or missing.

## 2. Ownership

| Owner | Paths |
|---|---|
| Director | `project.godot`, `scenes/`, `scripts/`, `resources/`, `tests/`, `documentation/` (other than below), `README.md`, `export*` |
| Environment | `blender_source/environment/`, `assets/models/environment/` |
| Props | `blender_source/props/`, `assets/models/props/` |
| Relics & Hands | `blender_source/relics/`, `assets/models/relics/`, `blender_source/characters/hands*`, `assets/models/characters/hands*`, `assets/textures/characters/hands*` |
| Ghost | `blender_source/characters/mourner*`, `assets/models/characters/mourner*`, `assets/textures/characters/mourner*` |
| Materials & Shaders | `assets/textures/materials/`, `assets/textures/environment/`, `shaders/`, `resources/materials/`, `scripts/tools/gen_textures/` |
| Audio | `assets/audio/`, `scripts/tools/gen_audio/`, `documentation/AUDIO_CREDITS.md` |

## 3. Space and scale

- 1 unit = 1 m. Layout is `resources/layout.json`, in Godot coordinates. Blender `(X, Y, Z) = (gx, -gz, gy)`. Export glTF with +Y up, transforms applied.
- Room shells are modelled in world position (origin at world origin) so they drop in at (0,0,0). Props have their origin at the floor-contact centre, wall props at the wall-contact centre, hanging props at the ceiling-contact point. **The front of a prop faces Godot +Z (Blender -Y).**
- Door leaves: origin at the hinge line, floor level. In the closed pose a single leaf extends along Godot +X from the hinge, thickness centred on Z. Double doors export one leaf; the director mirrors it.
- Player: 1.75 m tall, eye 1.62 m, radius 0.3 m. The Mourner: 2.3 m tall.

## 4. Materials (decouples modelling from texturing)

GLBs carry **no textures**, only material slots with these exact names. A Godot post-import script replaces each slot by `res://resources/materials/<name>.tres`.

UVs are world-scale: **1 UV unit = 2 metres** for every tiling material (metres / 2). Keep grain along the V axis for wood. Unique (0..1) UVs only for slots marked (U).

`marble_dark_floor` `marble_white` `stone_wall` `stone_floor` `stone_carved` `concrete_damp` `slate_ancient` `timber_rot` `wood_oak` `wood_panel` `wood_floor` `plaster_aged` `wallpaper_damask` `tile_checker` `carpet_runner` `brass_aged` `iron_black` `iron_rust` `gold_leaf` `glass_clear` `glass_frosted` `glass_stained`(U) `velvet_black` `leather_old` `paper_old` `book_cloth` `wax` `ceramic` `metal_painted` `rope` `painting_01..06`(U) `photo_old`(U) `screen_crt`(U) `bulb_warm` `flame`(U) `engraving_dark` (inlay of carved letters)

Vertex colour (`COLOR_0`), default white = pristine: **R** 1 clean → 0 dirty; **G** 1 dry → 0 wet; **B** 1 intact → 0 worn edge. Please paint it procedurally (cavity, height above floor, convexity).

Characters and hands use their own textures and materials (`mourner_*`, `hands_*`) under `assets/textures/characters/`.

## 5. Collision

In Blender, name simple collision meshes `<object>-colonly` (Godot makes a static trimesh/convex body and hides the mesh). Room shells need floor, wall, column, stair-ramp and tomb collision; stairs collide as a smooth ramp. Props: one or a few boxes; none for tiny props.

## 6. Quality bar

Premium first-person horror seen from 0.5 m to 40 m. Bevelled edges, real mouldings, believable construction, wear, asymmetry. Budgets (triangles): room shell 40k–250k; furniture 2k–15k; small prop 500–5k; hero relic 10k–25k; hands 15k–25k; Mourner 60k–110k including hair and cloth. Split big shells into several objects so that culling works.

## 7. Canon (the truth, never stated outright in the game)

The Bellwethers cast bells. Josiah Bellwether built the Memorial House in 1911 in Bellwether, Pennsylvania. The family believed that the dead stay until somebody has grieved for them, and grief was beneath them, so they paid for it: a hired mourner sat seven nights with each coffin and took the grief on herself. In the influenza autumn of 1918 six Bellwethers died in a month and one woman kept every vigil: **Orpha Teague**. On the seventh night of the last vigil the family sealed the chamber with her inside, and struck her name from the ledger, because a mourner without a name can never set the grief down. Constance Bellwether, whose crypt W4 is empty, refused to take part and was written down as dead. Orpha was Josiah's unacknowledged daughter: her birth name was **Orpha Bellwether** (secret ending). Every caretaker's seven-night contract is another vigil. The last caretaker, **Walter Pruitt**, got as far as the sixth night in 1987. The present is November 1994. **Mrs. Edith Crane** manages the building for the Bellwether Trust.

The Hollow Mourner is Orpha: not malicious, but overfull. She comes to whoever is keeping watch in order to hand it over.
