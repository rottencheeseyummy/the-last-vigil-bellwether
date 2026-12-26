class_name NightDefinition
extends Resource
## Tuning for one night. The .tres files live in resources/nights/.

@export var number := 1
@export var title := ""
@export var date_line := ""
@export var music := "mus_night1"
@export_group("Building")
## 0 = the building as it is by day, 1 = fully awake.
@export_range(0.0, 1.0) var dread := 0.0
@export var light_energy := 1.0
@export var failing_lights := 0.0
@export var fog_density := 0.012
@export var fog_tint := Color(0.55, 0.6, 0.7)
@export var ambient_energy := 0.35
@export_group("Mourner")
@export var roaming := false
@export var can_hunt := false
@export var roam_interval := Vector2(90, 150)
@export var hunt_speed := 2.9
@export var stalk_speed := 1.0
@export var sight_range := 13.0
@export var hearing := 1.0
@export var patience := 1.0
@export var seal_strength := 60.0
@export_group("Ambient events")
@export var ambient_interval := Vector2(60, 110)
@export var ambient_events: Array[StringName] = []
