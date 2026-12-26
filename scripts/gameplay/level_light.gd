class_name LevelLight
extends Node3D
## One light of the building: candle, sconce, lamp, chandelier, cold tube, supernatural glow.

const KINDS := {
	"candle": {"color": Color(1.0, 0.62, 0.3), "energy": 1.1, "range": 5.0, "electric": false, "flicker": 0.22, "shadow": true},
	"candles": {"color": Color(1.0, 0.64, 0.33), "energy": 2.0, "range": 7.5, "electric": false, "flicker": 0.16, "shadow": true},
	"sconce": {"color": Color(1.0, 0.76, 0.5), "energy": 1.4, "range": 6.0, "electric": true, "flicker": 0.02, "shadow": false},
	"lamp": {"color": Color(1.0, 0.78, 0.52), "energy": 2.2, "range": 6.0, "electric": true, "flicker": 0.01, "shadow": true},
	"chandelier": {"color": Color(1.0, 0.8, 0.56), "energy": 3.6, "range": 13.0, "electric": true, "flicker": 0.015, "shadow": true},
	"cold": {"color": Color(0.72, 0.84, 0.95), "energy": 1.8, "range": 7.0, "electric": true, "flicker": 0.05, "shadow": true},
	"moon": {"color": Color(0.5, 0.62, 0.85), "energy": 3.0, "range": 18.0, "electric": false, "flicker": 0.0, "shadow": true, "spot": true},
	"grave": {"color": Color(0.46, 0.62, 0.52), "energy": 1.6, "range": 9.0, "electric": false, "flicker": 0.3, "shadow": true},
	"screen": {"color": Color(0.5, 0.85, 0.65), "energy": 0.5, "range": 2.4, "electric": true, "flicker": 0.08, "shadow": false},
}

var id: StringName
var kind := "candle"
var electric := false
var essential := false
var broken := false
var is_on := true
var night_scale := 1.0
var _light: Light3D
var _base := 1.0
var _flicker := 0.1
var _seed := 0.0
var _level := 1.0
var _disturb := 0.0
var _model: Node3D
var _flames: Array[Node3D] = []


func setup(entry: Dictionary) -> void:
	kind = entry["k"]
	id = StringName(entry.get("id", ""))
	var def: Dictionary = KINDS[kind]
	electric = def["electric"]
	essential = entry.get("essential", false)
	is_on = entry.get("on", true)
	_flicker = def["flicker"]
	_base = float(def["energy"]) * float(entry.get("e", 1.0))
	_seed = randf() * 100.0
	if def.get("spot", false):
		var spot := SpotLight3D.new()
		spot.spot_range = entry.get("range", def["range"])
		spot.spot_angle = entry.get("angle", 26.0)
		_light = spot
		rotation_degrees = Vector3(entry.get("pitch", -50.0), entry.get("yaw", 0.0), 0)
		_light.light_volumetric_fog_energy = 3.0
	else:
		var omni := OmniLight3D.new()
		omni.omni_range = entry.get("range", def["range"])
		omni.omni_attenuation = 1.25
		_light = omni
	_light.light_color = def["color"]
	_light.light_energy = _base
	# A glowing screen or a bare bulb must not leave a hard white spot on the glass around it.
	_light.light_specular = 0.0 if kind == "screen" else 0.55
	_light.light_size = 0.04 if not electric else 0.08
	_light.shadow_enabled = entry.get("shadow", def["shadow"])
	_light.shadow_bias = 0.04
	_light.shadow_blur = 1.4
	_light.distance_fade_enabled = true
	_light.distance_fade_begin = 26.0
	_light.distance_fade_length = 10.0
	_light.distance_fade_shadow = 17.0
	add_child(_light)
	if entry.has("model"):
		_model = Assets.prop(entry["model"])
		add_child(_model)
		_model.rotation_degrees.y = entry.get("r", 0.0)
		_model.scale = Vector3.ONE * float(entry.get("ms", 1.0))
		var offset: Array = entry.get("light_at", [])
		var mark := Assets.find(_model, "mk_light*")
		if not offset.is_empty():
			_light.position = Vector3(offset[0], offset[1], offset[2])
		elif mark:
			_light.position = _model.transform * _local_to(mark, _model)
		else:
			_light.position = Vector3(0, 0.25, 0)
		for node: Node in _model.find_children("flame*", "", true, false):
			if node is Node3D:
				_flames.append(node)
		for node: Node in _model.find_children("*", "GeometryInstance3D", true, false):
			if kind.begins_with("candle"):
				(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_level = 1.0 if is_on else 0.0
	_apply_flames()


func _local_to(node: Node3D, root: Node3D) -> Vector3:
	var t := Transform3D.IDENTITY
	var n: Node3D = node
	while n and n != root:
		t = n.transform * t
		n = n.get_parent() as Node3D
	return t.origin


func light_position() -> Vector3:
	return _light.global_position


func set_on(value: bool) -> void:
	is_on = value
	_apply_flames()


func _apply_flames() -> void:
	for f: Node3D in _flames:
		f.visible = is_on


func disturb(seconds: float) -> void:
	_disturb = maxf(_disturb, seconds)


func _process(delta: float) -> void:
	_level = move_toward(_level, 1.0 if is_on else 0.0, delta * (9.0 if electric else 3.0))
	_light.visible = _level > 0.01
	if not _light.visible:
		return
	var t := Time.get_ticks_msec() * 0.001 + _seed
	var f := 1.0 - _flicker * (0.5 + 0.5 * sin(t * 7.3) * sin(t * 3.1 + 1.0)) - _flicker * 0.4 * sin(t * 17.0)
	if _disturb > 0.0:
		_disturb -= delta
		var calm: bool = SettingsManager.get_value("reduce_flashing")
		# With reduced flashing the lamp sinks and rises slowly instead of cutting in and out.
		f *= 0.45 + 0.35 * sin(t * 2.2) if calm else (0.12 if sin(t * 31.0) * sin(t * 13.7) > 0.05 else 1.0)
	_light.light_energy = _base * _level * f * night_scale
