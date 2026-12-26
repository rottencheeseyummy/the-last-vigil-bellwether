class_name Endings
## The three endings. They play in the sealed chamber and then in the empty house.


static func play(id: String, choice: int) -> void:
	var host := GameManager.gameplay
	SaveManager.record_ending(id)
	SaveManager.delete_current()
	GameManager.lock(&"ending")
	HorrorEventDirector.roam_enabled = false
	var seq := EndingSequence.new()
	match id:
		"good": await seq.good(host)
		"secret": await seq.secret(host)
		_: await seq.bad(host, choice)
	GameManager.set_flag(&"finished", id)
	GameManager.to_menu()
