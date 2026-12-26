extends Node
## Relics, keys, ritual materials and collected documents.

signal relic_added(id: StringName)
signal resource_changed(id: StringName, amount: int)
signal key_added(id: StringName)
signal document_added(id: StringName)

const RELIC_ORDER: Array[StringName] = [&"bell", &"censer", &"seal", &"lantern", &"ledger"]
const RESOURCE_CAP := {&"incense": 6, &"wax": 5, &"oil": 6, &"candle": 8}

var relics: Array[StringName] = []
var resources: Dictionary = {}
var keys: Array[StringName] = []
var documents: Array[StringName] = []
var secrets: Array[StringName] = []


func reset() -> void:
	relics.clear()
	keys.clear()
	documents.clear()
	secrets.clear()
	resources = {&"incense": 0, &"wax": 0, &"oil": 0, &"candle": 0}


func add_relic(id: StringName) -> void:
	if relics.has(id):
		return
	relics.append(id)
	relics.sort_custom(func(a: StringName, b: StringName) -> bool: return RELIC_ORDER.find(a) < RELIC_ORDER.find(b))
	relic_added.emit(id)


func has_relic(id: StringName) -> bool:
	return relics.has(id)


func add_resource(id: StringName, amount: int) -> void:
	resources[id] = clampi(int(resources.get(id, 0)) + amount, 0, int(RESOURCE_CAP.get(id, 99)))
	resource_changed.emit(id, resources[id])


func spend(id: StringName, amount: int = 1) -> bool:
	if count(id) < amount:
		return false
	add_resource(id, -amount)
	return true


func count(id: StringName) -> int:
	return int(resources.get(id, 0))


func add_key(id: StringName) -> void:
	if not keys.has(id):
		keys.append(id)
		key_added.emit(id)


func has_key(id: StringName) -> bool:
	return keys.has(id)


func add_document(id: StringName) -> void:
	if not documents.has(id):
		documents.append(id)
		document_added.emit(id)


func add_secret(id: StringName) -> void:
	if not secrets.has(id):
		secrets.append(id)


func to_dict() -> Dictionary:
	return {"relics": relics.duplicate(), "resources": resources.duplicate(), "keys": keys.duplicate(),
		"documents": documents.duplicate(), "secrets": secrets.duplicate()}


func from_dict(data: Dictionary) -> void:
	reset()
	for id: String in data.get("relics", []): relics.append(StringName(id))
	for id: String in data.get("keys", []): keys.append(StringName(id))
	for id: String in data.get("documents", []): documents.append(StringName(id))
	for id: String in data.get("secrets", []): secrets.append(StringName(id))
	for id: String in data.get("resources", {}): resources[StringName(id)] = int(data["resources"][id])
