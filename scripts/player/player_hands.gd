class_name PlayerHands
extends Node3D
## The visible hands: animation playback and the object that is held.

var _model: Node3D
var _anim: AnimationPlayer
var _attach: Dictionary = {}
var _manifest: Dictionary = {}
var _held: Node3D
var _held_name := ""
var _idle := "idle_empty"
var _glow: OmniLight3D
var _offset := Vector3.ZERO


func _ready() -> void:
	var glow := OmniLight3D.new()
	_glow = glow
	glow.omni_range = 1.4
	glow.light_energy = 0.12
	glow.light_color = Color(1.0, 0.92, 0.82)
	glow.light_cull_mask = Mirror.HANDS_LAYER
	glow.position = Vector3(-0.15, 0.35, 0.1)
	add_child(glow)
	_model = Assets.prop("hands")
	add_child(_model)
	if Assets.scene("hands") == null:
		_model.visible = false
	for node: Node in _model.find_children("*", "GeometryInstance3D", true, false):
		_prepare(node as GeometryInstance3D)
	_anim = Assets.find_animation_player(_model)
	if _anim:
		_anim.playback_default_blend_time = 0.18
		_anim.animation_finished.connect(_on_finished)
	for skeleton: Node in _model.find_children("*", "Skeleton3D", true, false):
		for side: String in ["attach_r", "attach_l"]:
			if (skeleton as Skeleton3D).find_bone(side) >= 0:
				var a := BoneAttachment3D.new()
				a.bone_name = side
				skeleton.add_child(a)
				_attach[side] = a
	var path := "res://assets/models/characters/hands_manifest.json"
	if FileAccess.file_exists(path):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if parsed is Dictionary:
			_manifest = parsed
	_play(_idle, 0.0)


## The flashlight beam starts beside the hand; without its own layer the hand would burn out white.
func _prepare(part: GeometryInstance3D) -> void:
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	part.layers = Mirror.HANDS_LAYER


func _play(anim: String, blend := 0.18) -> void:
	if _anim and _anim.has_animation(anim):
		if anim.contains("idle") or anim.ends_with("_hold"):
			_anim.get_animation(anim).loop_mode = Animation.LOOP_LINEAR
		_anim.play(anim, blend)


## One-shot; returns when the key moment is reached (from the manifest), so effects line up with the hand.
func play_action(anim: String) -> void:
	_play(anim)


func key_time(anim: String) -> float:
	var list: Variant = _manifest.get("animations", {})
	if list is Dictionary and (list as Dictionary).has(anim):
		return float((list[anim] as Dictionary).get("key_time", 0.25))
	return 0.25


func length_of(anim: String) -> float:
	return _anim.get_animation(anim).length if _anim and _anim.has_animation(anim) else 0.7


func set_idle(anim: String) -> void:
	_idle = anim
	_play(anim)


func _on_finished(_anim_name: StringName) -> void:
	_play(_idle)


func hold(asset: String, raise: String, idle: String) -> Node3D:
	drop()
	_held_name = asset
	_glow.light_energy = 0.9 if asset == "relic_ledger" else 0.12  # Pages have to be legible.
	_held = Assets.prop(asset)
	for body: Node in _held.find_children("*", "StaticBody3D", true, false):
		body.queue_free()
	var info: Dictionary = (_manifest.get("attachments", {}) as Dictionary).get(asset, {})
	var bone := String(info.get("bone", "attach_r"))
	var parent: Node3D = _attach.get(bone, self)
	parent.add_child(_held)
	if info.has("position"):
		_held.position = Vector3(info["position"][0], info["position"][1], info["position"][2])
	if info.has("rotation_degrees"):
		_held.rotation_degrees = Vector3(info["rotation_degrees"][0], info["rotation_degrees"][1], info["rotation_degrees"][2])
	if parent == self:
		_held.position = Vector3(0.22, -0.25, -0.5)
	for node: Node in _held.find_children("*", "GeometryInstance3D", true, false):
		_prepare(node as GeometryInstance3D)
	_idle = idle
	_play(raise)
	return _held


func drop() -> void:
	if is_instance_valid(_held):
		_held.queue_free()
	_held = null
	_held_name = ""
	_idle = "idle_empty"


func held() -> Node3D:
	return _held


func set_flashlight(on: bool) -> void:
	if on:
		hold("flashlight", "raise_flashlight", "idle_flashlight")
	elif _held_name == "flashlight":
		drop()
		_play("lower")


## A relic can be held while the flashlight stays clipped to the coat; light is unchanged.
func sway(look: Vector2, bob: Vector3, delta: float) -> void:
	var target := Vector3(-look.x * 1.4, look.y * 1.4, 0) + bob * 0.45
	_offset = _offset.lerp(target.limit_length(0.05), 1.0 - exp(-delta * 9.0))
	position = _offset
