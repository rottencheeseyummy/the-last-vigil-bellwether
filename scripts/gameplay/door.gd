class_name Door
extends Node3D
## A door in one of the openings of layout.json: hinged (one or two leaves) or sliding stone.

signal opened
signal closed
signal seal_broken

const SLIDING := ["door_stone_hidden", "door_stone_slab"]
const OPEN_ANGLE := 96.0

var id: StringName
var kind := "door_panel"
var width := 1.1
var height := 2.3
var is_open := false
var locked := false
var key: StringName = &""
var locked_text := "Locked."
var sealed_until := 0.0
var seal_strength := 0.0
## Set while a task depends on the seal; otherwise the caretaker may break it again.
var seal_must_hold := false
var seal_side := 0.0

var _leaves: Array[AnimatableBody3D] = []
var _handle: Interactable
var _tween: Tween
var _link: NavigationLink3D
var _seal_print: Node3D
var _seal_loop: Node


func setup(p_id: StringName, def: Dictionary) -> void:
	id = p_id
	name = String(id)
	kind = def["door"]
	width = def["w"]
	height = def["h"]
	var p: Array = def["pos"]
	position = Vector3(p[0], p[1], p[2])
	rotation_degrees.y = 90.0 if def["normal"] == "x" else 0.0
	add_to_group(&"doors")


func _ready() -> void:
	var is_double := kind.begins_with("door_double")
	for side in ([-1, 1] if is_double else [-1]):
		var body := AnimatableBody3D.new()
		body.sync_to_physics = false
		body.collision_layer = 1 | (1 << 4)
		body.collision_mask = 0
		var leaf_w := width / 2.0 if is_double else width
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(leaf_w - 0.02, height - 0.02, 0.09)
		shape.shape = box
		shape.position = Vector3(leaf_w / 2.0, height / 2.0, 0)
		body.add_child(shape)
		body.add_child(_make_leaf(leaf_w))
		body.position.x = side * width / 2.0
		if side == 1:
			body.rotation_degrees.y = 180.0
		add_child(body)
		_leaves.append(body)
	_handle = Interactable.new()
	_handle.id = StringName("door_" + id)
	_handle.box_size = Vector3(width, height * 0.85, 0.3)
	_handle.position.y = height * 0.5
	_handle.hand_animation = "door_push"
	add_child(_handle)
	_handle.interacted.connect(_on_interact)
	_link = NavigationLink3D.new()
	_link.start_position = Vector3(0, 0.05, 0.62)
	_link.end_position = Vector3(0, 0.05, -0.62)
	add_child(_link)
	_refresh_prompt()


func _make_leaf(leaf_w: float) -> Node3D:
	var model := Assets.prop(kind + "_leaf")
	# The leaf already has its own box shape here; the imported one would double it.
	for body: Node in model.find_children("*", "StaticBody3D", true, false):
		body.queue_free()
	if Assets.scene(kind + "_leaf") == null:
		var mesh: MeshInstance3D = model.get_child(0)
		(mesh.mesh as BoxMesh).size = Vector3(leaf_w, height, 0.06)
		mesh.position = Vector3(leaf_w / 2.0, height / 2.0, 0)
	return model


func _heavy() -> bool:
	return kind in ["door_double_oak", "door_double_iron"]


func _on_interact(player: Player) -> void:
	if is_sealed():
		if seal_must_hold and on_seal_side(player.global_position):
			GameManager.hud.hint("The seal must hold.")
		else:
			remove_seal(true)
		return
	if locked:
		if key != &"" and InventoryManager.has_key(key):
			locked = false
			GameManager.set_flag("unlocked_" + id)
			AudioManager.play_at("door_unlock", global_position + Vector3.UP, 0.0)
			_refresh_prompt()
			return
		AudioManager.play_at("door_locked", global_position + Vector3.UP, -2.0)
		_rattle()
		GameManager.hud.hint(locked_text)
		return
	toggle(player.global_position)


func toggle(from: Vector3) -> void:
	if is_open:
		close()
	else:
		open(from)


func open(from := Vector3.INF, duration := 0.0, silent := false) -> void:
	if is_open or is_sealed():
		return
	is_open = true
	_refresh_prompt()
	if kind in SLIDING:
		_move(func(t: Tween, leaf: AnimatableBody3D) -> void:
			t.tween_property(leaf, "position:x", -width / 2.0 - width * 0.94, duration if duration > 0.0 else 3.6).set_trans(Tween.TRANS_SINE))
		_sound("door_stone_slide", silent)
	else:
		var sign_dir := 1.0
		if from != Vector3.INF:
			sign_dir = 1.0 if to_local(from).z > 0.0 else -1.0
		var time := duration if duration > 0.0 else (1.7 if _heavy() else 1.05)
		_move(func(t: Tween, leaf: AnimatableBody3D) -> void:
			var mirrored := leaf.position.x > 0.0
			var base := 180.0 if mirrored else 0.0
			var turn := OPEN_ANGLE * sign_dir * (-1.0 if mirrored else 1.0)
			t.tween_property(leaf, "rotation_degrees:y", base + turn, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT))
		_sound(_sound_name() + "_open", silent)
	opened.emit()


func close(duration := 0.0, silent := false) -> void:
	if not is_open:
		return
	is_open = false
	_refresh_prompt()
	var time := duration if duration > 0.0 else (1.5 if _heavy() else 0.9)
	if kind in SLIDING:
		_move(func(t: Tween, leaf: AnimatableBody3D) -> void:
			t.tween_property(leaf, "position:x", -width / 2.0, time * 3.0).set_trans(Tween.TRANS_SINE))
		_sound("door_stone_slide", silent)
	else:
		_move(func(t: Tween, leaf: AnimatableBody3D) -> void:
			t.tween_property(leaf, "rotation_degrees:y", 180.0 if leaf.position.x > 0.0 else 0.0, time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN))
		_sound(_sound_name() + "_close", silent)
	closed.emit()


func _sound_name() -> String:
	if kind.contains("iron"):
		return "door_iron"
	return "door_heavy" if _heavy() else "door_wood"


func _sound(sound: String, silent: bool) -> void:
	if not silent:
		AudioManager.play_at(sound, global_position + Vector3.UP * 1.2, 0.0, 34.0)


func _move(step: Callable) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	for leaf: AnimatableBody3D in _leaves:
		step.call(_tween, leaf)


func _rattle() -> void:
	if _tween and _tween.is_running():
		return
	for leaf: AnimatableBody3D in _leaves:
		var base := leaf.rotation.y
		var t := leaf.create_tween()
		for a: float in [0.012, -0.008, 0.006, 0.0]:
			t.tween_property(leaf, "rotation:y", base + a, 0.05)


## Something on the other side is testing the door.
func pound() -> void:
	AudioManager.play_at("knock_slow", global_position + Vector3.UP * 1.3, 2.0, 40.0)
	_rattle()


func set_locked(value: bool, text := "Locked.", p_key: StringName = &"") -> void:
	locked = value and not GameManager.flag("unlocked_" + id)
	locked_text = text
	key = p_key
	if locked and is_open:
		close()
	_refresh_prompt()


func set_usable(value: bool) -> void:
	_handle.enabled = value
	_refresh_prompt()


func _refresh_prompt() -> void:
	if _handle == null:
		return
	if _link:
		_link.enabled = is_open or (not locked and _handle.enabled)
	if is_sealed():
		_handle.prompt = "Sealed" if seal_must_hold and on_seal_side(GameManager.player.global_position) else "Break the seal"
	else:
		_handle.prompt = "Close" if is_open else "Open"


# --- Mortuary Seal --------------------------------------------------------------

## A checkpoint or respawn can put the caretaker outside a held position.
func on_seal_side(point: Vector3) -> bool:
	return seal_side == 0.0 or to_local(point).z * seal_side > 0.0


func is_sealed() -> bool:
	return seal_strength > 0.0


func apply_seal(strength: float) -> void:
	if is_open:
		close(0.5)
	seal_strength = strength
	_seal_print = Assets.prop("seal_wax_print")
	add_child(_seal_print)
	var side := 1.0 if to_local(GameManager.player.global_position).z > 0.0 else -1.0
	_seal_print.position = Vector3(width * 0.32, 1.35, side * 0.07)
	_seal_print.rotation_degrees.y = 0.0 if side > 0.0 else 180.0
	_seal_loop = AudioManager.loop_on("seal_hold", _seal_print, -10.0, 8.0)
	_refresh_prompt()


## Pressure from the Mourner wears a seal down. Returns true when it gives way.
func strain(amount: float) -> bool:
	if not is_sealed():
		return true
	seal_strength -= amount
	if seal_strength <= 0.0:
		remove_seal(true)
		return true
	return false


func remove_seal(broken := false) -> void:
	if not is_sealed() and _seal_print == null:
		return
	seal_strength = 0.0
	seal_must_hold = false
	AudioManager.stop_loop(_seal_loop)
	if is_instance_valid(_seal_print):
		_seal_print.queue_free()
	_seal_print = null
	if broken:
		AudioManager.play_at("seal_break", global_position + Vector3.UP * 1.3, 2.0, 40.0)
		seal_broken.emit()
	_refresh_prompt()


func _physics_process(delta: float) -> void:
	if is_sealed():
		seal_strength -= delta * 0.5
		if seal_strength <= 0.0:
			remove_seal(true)
