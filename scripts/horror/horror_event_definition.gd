class_name HorrorEventDefinition
extends Resource
## When a scripted event may happen. What happens is a coroutine registered together with it.

enum Weight { AMBIENT, MINOR, MAJOR }

@export var id: StringName
@export var night := 1
@export var weight: Weight = Weight.MINOR
## Story flags or completed objectives that must exist first.
@export var requires: Array[StringName] = []
@export var blocked_by: Array[StringName] = []
## Rooms the player must be in; empty = anywhere.
@export var rooms: Array[StringName] = []
## Seconds of calm needed since the last major event.
@export var downtime := 0.0
@export var delay := 0.0
@export var timeout := 60.0
## The event wants this point to be in view / out of view when it starts.
@export var in_view := Vector3.INF
@export var out_of_view := Vector3.INF
@export var near := Vector3.INF
@export var near_distance := 4.0
@export var needs_ghost_free := false


static func make(p_id: StringName, p_night: int, opts: Dictionary) -> HorrorEventDefinition:
	var d := HorrorEventDefinition.new()
	d.id = p_id
	d.night = p_night
	for key: String in opts:
		var value: Variant = opts[key]
		if value is Array:
			var typed: Array[StringName] = []
			typed.assign(value)
			d.set(key, typed)
		else:
			d.set(key, value)
	return d
