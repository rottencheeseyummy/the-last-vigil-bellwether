class_name UITheme
## Shared look: old book faces, bone white on near black, brass accents.

const BONE := Color(0.87, 0.84, 0.77)
const DIM := Color(0.62, 0.59, 0.53)
const BRASS := Color(0.78, 0.62, 0.36)
const INK := Color(0.13, 0.1, 0.08)

static var _theme: Theme
static var _serif: SystemFont
static var _italic: SystemFont
static var _type: SystemFont


static func serif() -> SystemFont:
	if _serif == null:
		_serif = SystemFont.new()
		_serif.font_names = PackedStringArray(["Garamond", "EB Garamond", "Palatino Linotype", "Book Antiqua", "Georgia", "serif"])
	return _serif


static func italic() -> SystemFont:
	if _italic == null:
		_italic = serif().duplicate()
		_italic.font_italic = true
	return _italic


static func typewriter() -> SystemFont:
	if _type == null:
		_type = SystemFont.new()
		_type.font_names = PackedStringArray(["Courier New", "Consolas", "monospace"])
	return _type


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = serif()
	t.default_font_size = 26
	t.set_color("font_color", "Label", BONE)
	for state: String in ["font_color", "font_focus_color"]:
		t.set_color(state, "Button", DIM if state == "font_color" else BONE)
	t.set_color("font_hover_color", "Button", BONE)
	t.set_color("font_pressed_color", "Button", BRASS)
	t.set_color("font_disabled_color", "Button", Color(0.35, 0.34, 0.32))
	var empty := StyleBoxEmpty.new()
	empty.content_margin_left = 14
	empty.content_margin_right = 14
	empty.content_margin_top = 6
	empty.content_margin_bottom = 6
	var line := StyleBoxFlat.new()
	line.bg_color = Color(0.78, 0.62, 0.36, 0.08)
	line.border_color = BRASS
	line.border_width_left = 2
	line.content_margin_left = 14
	line.content_margin_right = 14
	line.content_margin_top = 6
	line.content_margin_bottom = 6
	t.set_stylebox("normal", "Button", empty)
	t.set_stylebox("disabled", "Button", empty)
	t.set_stylebox("hover", "Button", line)
	t.set_stylebox("focus", "Button", line)
	t.set_stylebox("pressed", "Button", line)
	var panel := StyleBoxFlat.new()
	panel.bg_color = Color(0.035, 0.034, 0.036, 0.94)
	panel.border_color = Color(0.78, 0.62, 0.36, 0.35)
	panel.set_border_width_all(1)
	panel.set_content_margin_all(30)
	t.set_stylebox("panel", "PanelContainer", panel)
	for kind: String in ["OptionButton", "CheckButton"]:
		t.set_color("font_color", kind, BONE)
		t.set_stylebox("normal", kind, empty)
		t.set_stylebox("hover", kind, line)
		t.set_stylebox("focus", kind, line)
		t.set_stylebox("pressed", kind, line)
	var popup := panel.duplicate() as StyleBoxFlat
	popup.set_content_margin_all(10)
	t.set_stylebox("panel", "PopupMenu", popup)
	t.set_font_size("font_size", "PopupMenu", 24)
	_theme = t
	return t


static func button(text: String, action: Callable, size := 30) -> Button:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", size)
	b.mouse_entered.connect(func() -> void:
		if not b.disabled: AudioManager.play("ui_hover", -16.0, "UI"))
	b.pressed.connect(func() -> void:
		AudioManager.play("ui_click", -10.0, "UI")
		action.call())
	return b


static func label(text: String, size := 26, color := BONE, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font:
		l.add_theme_font_override("font", font)
	return l
