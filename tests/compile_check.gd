extends Node
## Loads every script, scene, shader and resource of the project and reports what fails.

func _ready() -> void:
	var bad := 0
	var count := 0
	var stack := ["res://scripts", "res://scenes", "res://shaders", "res://resources", "res://tests"]
	while not stack.is_empty():
		var dir: String = stack.pop_back()
		for d: String in DirAccess.get_directories_at(dir): stack.append(dir + "/" + d)
		for f: String in DirAccess.get_files_at(dir):
			if f.get_extension() in ["gd", "tscn", "tres", "gdshader", "res"]:
				count += 1
				var r := ResourceLoader.load(dir + "/" + f)
				if r == null or r is GDScript and not (r as GDScript).can_instantiate() and not f.begins_with("compile"):
					bad += 1
					print("BAD ", dir, "/", f)
	print("CHECKED %d, BAD %d" % [count, bad])
	get_tree().quit(1 if bad else 0)
