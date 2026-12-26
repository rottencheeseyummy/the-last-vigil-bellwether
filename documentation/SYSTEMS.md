# Runtime systems

## Startup and ownership

`project.godot` registers these autoloads in order. The main scene is the main menu. `scripts/gameplay/gameplay.gd` assembles the level, player, Mourner and HUD and handles capture.

| Autoload | Responsibility | Signals |
|---|---|---|
| SettingsManager | Input actions, window, renderer, bus levels and settings file | `changed` |
| GameManager | Scene transitions, session references, pending load, story flags and named control locks | `flag_changed(id, value)`, `control_changed(has_control)` |
| SaveManager | Current save, night snapshots and profile | `saved` |
| AudioManager | Music, positional sounds, ambience and threat mix | — |
| InventoryManager | Relics, resources, keys, documents and secrets | `relic_added(id)`, `resource_changed(id, amount)`, `key_added(id)`, `document_added(id)` |
| NightManager | Night definition, script, stages, objectives and burden | `night_started(def)`, `stage_entered(id)`, `night_finished(night)`, `burden_changed(value)` |
| HorrorEventDirector | Scripted events, ambient variations and roaming | `event_started(id)`, `event_finished(id)` |

## Night progression

`NightManager.begin()` restores completed objective IDs, burden and stage index, loads `resources/nights/night_N.tres` and attaches `scripts/gameplay/nights/night_N.gd` to the host. After setup, the stage ID selects a `stage_<id>()` method. The objective tracker emits `added(def)`, `progressed(def, value)` and `completed(def)`. A deferred check advances when all main objectives are done, including after a reload. Night 7 locks control before raising the ledger. Choices wait for any open reader or choice to close. The final selection stops the night and routes to `Endings.play()`.

On `caught_player`, gameplay locks control and adds one burden. Below three, it vacates any hiding spot without an exit animation, respawns the player, postpones roaming for 75 seconds and saves. At three, it tries to replay the night and falls back to the menu if that fails.

## Events and encounters

The director owns `EnvironmentalEvents` and `EncounterManager`. During a running night it checks for work every 0.2 seconds when the player has control and is neither hidden nor caught.

1. Check registered scripted events in order. Match night, required and blocking flags or objectives, room, distance, visibility, ghost availability and major-event downtime. Failed conditions clear the accumulated delay.
2. Start the first ready event. Remove it from the queue, set `event_<id>`, record history, emit the start signal and await its action. Only one scripted event is active. Completion or timeout releases only the lock and guided view owned by that event ID. The coffin inspection and capture have separate owners. A token prevents a late return from finishing a newer event.
3. Otherwise update ambient and roaming timers. Ambient choices exclude recent variations, active threats and the first 20 seconds after a major event. Roaming requires a free ghost, an enabled night and at least 25 seconds since a major event. The office suppresses roaming starts before night 6.

`EncounterManager.pick_spawn()` filters for unseen, walkable patrol points 11–34 m away and within 2.5 m vertically. A randomized score favours distances near 18 m. Roaming starts stalking. `glimpse()` stages a sighting that ends with proximity, sustained attention or timeout. `closer_when_unseen()` advances through supplied positions when the player looks away. Proximity can end it even at the first position. The Night 3 mirror interaction cancels the corridor sighting and waits for its fade. The first threat listens for the bell from placement. Static scares check the scene session and actors after waits.

## Mourner states

`scripts/ai/mourner_controller.gd` controls movement, perception and animation. State groups below describe roles. Scripts can place the Mourner directly and set her harmless.

| States | Role |
|---|---|
| DORMANT, HIDDEN | Free for another encounter |
| OBSERVING, DISTANT_APPEARANCE | Watch before stalking or retreating |
| STALKING, APPROACHING | Follow and close distance. Lantern exposure can draw attention. |
| SPECIAL_ATTACK, HUNTING, SEARCHING | Attack, pursue or search after losing contact |
| DISRUPTED, RETREATING, DISAPPEARING | Bell interruption, withdrawal and fade to dormancy |
| SCRIPTED_ENCOUNTER | Night or encounter code controls the scene |

The controller emits `state_changed(state)`, `disrupted_by_bell` and `caught_player`. Smoke offers temporary refuge. Bell effectiveness declines with repeated use in one encounter. Approach and hunt switch to search when the player hid unseen. Witnessed entry can still lead to capture. Every catch, including the scripted corridor threat, requires an unobstructed sweep between the bodies on world collision layer 1. The sweep is wide enough to cover the seam of a double door.

## Doors and navigation

`BellwetherLevel` combines `resources/layout.json` (rooms and openings) with `resources/placements.json` (props, lights, anchors and patrol points). It loads `resources/navmesh.res` when available outside greybox mode. Otherwise it bakes world collision on layer 1 with doorways blocked. Physics layers 2–5 are player, Mourner, interactable and door.

A hinged single or double door or sliding stone connects both sides with a `NavigationLink3D`. The link is enabled when open or when unlocked with an enabled handle. A closed, usable door can therefore be on a route. Key unlocks set `unlocked_<id>`. Seals are handled separately. The Mourner pounds a sealed door and applies strain before opening it. Night 5 accepts objective seals only from the memorial hall. The hall side holds during the task. A player stranded on the other side can break the seal, including after loading an older checkpoint. Strain and decay still apply.

Doors emit `opened`, `closed` and `seal_broken`. The level emits `power_changed(on)`. Interactables report `hold_progress(value)` and `interacted(player)`. The player reports `prompt_changed(text, hold_ratio, quiet)`, `stamina_changed(value)` and `room_changed(room)`.

## Relics and reveal fields

`RelicManager` owns and ticks five relics, checks ownership on equip and emits `equipped_changed(relic)` and `used(id)`. The base `Relic` stores ID, title, model name and node, raise and idle animation names, resource ID, cooldown and cooldown length. It exposes status, readiness and movement slowdown. The bell emits `rung(where)`. The seal emits `sealed(door)` and the ritual socket emits `sealed` without arguments.

`RelicField` stores smoke clouds as position (`pos`), radius and strength, plus one lantern position, radius and strength. Smoke lasts 26 seconds with a 4.2 m radius. The lantern radius is 5.5 m with 55 seconds per oil unit. Point queries use smooth falloff starting at 70% of the smoke radius or 65% of the lantern radius. Overlapping clouds use the strongest local result. Hidden marks emit `revealed` to enable interactions.

A mandatory reveal can supply one physical replacement after the last regular pickup and usable charge run out. The passage corner and mourning room hold emergency incense. Night 6 uses the maintenance oil shelf for leaves and the crypt entrance for the central mark. Night 5 can replace exhausted task wax at the statue. Night 7 uses the crypt entrance for the marked graves and the sealed entrance for the current ritual step. Each reserve stops once the corresponding reveal or step succeeds. Night 7 rejects premature seals before spending wax and disables an accepted socket. Starting allotments do not refill on Continue.

Closing a document resumes the equipped relic's idle animation and retains its model and light. The subtitle setting hides voiced lines. Thoughts and lines without playable voice audio remain visible. Looping emitters change loop mode on a private stream so positional one-shots can still finish.

Shaders receive one cloud, selected by maximum `strength / (1 + viewer distance)`, through `reveal_position`, `reveal_radius` and `reveal_strength`. The lantern uses the matching `reveal_light_*` globals. Director reset clears the fields.

## Save format

`scripts/save_system/save_manager.gd` writes JSON under `user://saves/`. A sanitized `--slot=name` selects `user://saves_test_name/`. Settings remain separate.

- `current.json` contains `version` (1), `night`, zero-based `stage`, `objectives_done`, `flags`, `inventory`, `burden` and system datetime `time`. The `checkpoint` value is `continue` even at stage zero. Optional `lantern_fuel` stores seconds left in the current charge and defaults to zero for old saves. Optional `player` is [safe x, safe y, safe z, yaw]. Inventory contains `relics`, `resources`, `keys`, `documents` and `secrets`.
- `night_N.json` captures night entry with stage zero, empty completed objectives and no player transform. The `checkpoint` value is `night_start`. Only a fresh night writes this snapshot. Night selection and Continue preserve it. Older saves remain distinguishable by their source file.
- `profile.json` tracks `max_night` and unique ending IDs.

Stage entry saves immediately. Non-discovery objective completion schedules a deferred save. Saves requested after the night stops are ignored. Ending selection clears both the current save and its backup. Writes check the temporary file after writing, flushing and closing it. The previous destination moves to `.bak` before replacement. A failed rename attempts rollback, and a missing destination loads from its backup. Invalid JSON, non-dictionary roots and versions newer than 1 load as empty dictionaries.

## Regression scene

Run `res://tests/regression_test.tscn` headless with `-- --test --slot=r5 --night=5`, using a dedicated test slot for each night. The scene prints individual results and a final `REGRESSION night N: PASS|FAIL`. Its wall-clock watchdog requests exit at 47 seconds.
