class_name HiddenMark
extends Node3D
## Writing or footprints that only smoke or the lantern can bring out.

signal revealed

enum Kind { SMOKE, LANTERN, FOOTPRINT }

var kind: Kind = Kind.SMOKE
var symbol := 0
var mark_size := 0.6
var visibility := 0.0
var was_revealed := false
var _mat: ShaderMaterial


func _ready() -> void:
	add_to_group(&"hidden_marks")
	var quad := MeshInstance3D.new()
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * mark_size
	quad.mesh = mesh
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if kind == Kind.FOOTPRINT:
		quad.rotation_degrees.x = -90.0
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/ritual_mark.gdshader")
	_mat.set_shader_parameter("symbol", symbol)
	_mat.set_shader_parameter("footprint", kind == Kind.FOOTPRINT)
	_mat.set_shader_parameter("tint", Color(0.95, 0.72, 0.42) if kind == Kind.LANTERN else Color(0.75, 0.82, 0.86))
	_mat.set_shader_parameter("amount", 0.0)
	quad.material_override = _mat
	add_child(quad)


func _process(delta: float) -> void:
	var target := RelicField.lantern_at(global_position) if kind == Kind.LANTERN else RelicField.smoke_at(global_position)
	visibility = move_toward(visibility, target, delta * (0.9 if target > visibility else 0.35))
	_mat.set_shader_parameter("amount", visibility)
	if visibility > 0.7 and not was_revealed:
		was_revealed = true
		revealed.emit()
