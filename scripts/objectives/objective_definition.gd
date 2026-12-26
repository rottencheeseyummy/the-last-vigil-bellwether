class_name ObjectiveDefinition
extends Resource
## One task. Text must never announce a scare.

enum Kind { MAIN, SECONDARY, DISCOVERY }

@export var id: StringName
@export var text: String
@export var kind: Kind = Kind.MAIN
@export var count := 1


static func make(p_id: StringName, p_text: String, p_count := 1, p_kind := Kind.MAIN) -> ObjectiveDefinition:
	var o := ObjectiveDefinition.new()
	o.id = p_id
	o.text = p_text
	o.count = p_count
	o.kind = p_kind
	return o
