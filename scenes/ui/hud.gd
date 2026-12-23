class_name Hud
extends Control
## Everything written over the picture: health and breath, a compass, what can be used, what was
## found, pages to read, and the dark when you fall. Bars show only when they matter.
## The world stands still while a page is open or the game is paused.

const INK := Color("0a0c0c")
const CREAM := Color("e9dfb6")
const GOLD := Color("d79654")
const RED := Color("a8321a")
const RED_DARK := Color("341613")
const GREEN := Color("7d7844")
const GREEN_DARK := Color("28331f")
const PAPER := Color("d4b780")
const PAPER_EDGE := Color("826138")
const COLD := Color("52c4b2")
## What each thing is called on the pause screen, then on the keyboard and mouse, and on a gamepad.
const CONTROLS := [
	["LOOK", "MOUSE", "RIGHT STICK"], ["WALK", "WASD OR ARROWS", "LEFT STICK"], ["RUN", "SHIFT", "PRESS LEFT STICK"], ["JUMP", "SPACE", "A / CROSS"],
	["STRIKE", "LEFT CLICK", "RIGHT TRIGGER"], ["HEAVY BLOW", "HOLD, THEN LET GO", "HOLD, THEN LET GO"], ["GUARD", "RIGHT CLICK", "LEFT TRIGGER"],
	["USE", "E", "X / SQUARE"], ["DRINK A DRAUGHT", "Q", "Y / TRIANGLE"], ["CHANGE WEAPON", "WHEEL, OR 1 TO 6", "SHOULDER BUTTONS"], ["SOUND ON OR OFF", "M", ""],
]
const POINTS := {"N": 0.0, "E": 90.0, "S": 180.0, "W": 270.0}

@export var painting: CanvasItem
@export var font: Font
## Worth walking to: shown on the compass as [x, z].
@export var landmarks: Dictionary = {}

var _show_body := 0.0
var _show_weapon := 0.0
var _last_health := 100.0
var _boss := ""
var _boss_share := 0.0
var _boss_shown := 0.0
var _dark := 0.0
var _queue: Array[Array] = []
var _title_time := 0.0
var _notice_time := 0.0
var _reading := false
var _halted := false
var _on_pad := false
var _heart := 0.0

@onready var _title: Label = _label(2.0)
@onready var _lines: Label = _label(1.0)
@onready var _notice: Label = _label(1.0)
@onready var _prompt: Label = _label(1.0)
@onready var _weapon: Label = _label(1.0)
@onready var _boss_name: Label = _label(1.0)
@onready var _page_title: Label = _label(1.0, INK)
@onready var _page: Label = _label(1.0, INK)
@onready var _fallen: Label = _label(1.0)
@onready var _paused: Label = _label(2.0)
@onready var _go_on_how: Label = _label(1.0)
@onready var _things: Label = _label(1.0, GOLD)
@onready var _keys: Label = _label(1.0)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = MOUSE_FILTER_IGNORE
	_things.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	Game.announced.connect(func(title: String, lines: String) -> void: _queue.append([title, lines]))
	Game.noticed.connect(_on_noticed)
	Game.opened.connect(_open_page)
	Game.boss_changed.connect(_on_boss)
	Game.player.fighter.weapon_changed.connect(func(_w: Weapon) -> void: _show_weapon = 3.5)
	_page.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART


func _label(size_up: float, colour := CREAM) -> Label:
	var label := Label.new()
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", 8)
	label.add_theme_color_override("font_color", colour)
	label.add_theme_constant_override("line_spacing", 2)
	if colour != INK:
		label.add_theme_color_override("font_shadow_color", INK)
		label.add_theme_constant_override("shadow_offset_x", 1)
		label.add_theme_constant_override("shadow_offset_y", 1)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.scale = Vector2.ONE * size_up
	label.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(label)
	return label


func _place(label: Label, text: String, middle: Vector2, alpha := 1.0) -> void:
	if label.text != text:
		label.text = text
		label.reset_size()
	label.visible = text != "" and alpha > 0.02
	label.modulate.a = alpha
	label.position = (middle - Vector2(label.size.x * label.scale.x / 2.0, 0.0)).round()


func _on_noticed(text: String) -> void:
	_place(_notice, text, Vector2.ZERO)
	_notice_time = 3.2 + text.length() * 0.035


func _on_boss(title: String, share: float) -> void:
	if title != "":
		_boss = title
	_boss_share = share
	_boss_shown = 1.0 if title != "" else 0.0


# --- pages -----------------------------------------------------------------------------------------


func _open_page(title: String, text: String) -> void:
	_reading = true
	Game.player.busy = true
	_page_title.text = title.to_upper()
	_page.text = text
	get_tree().paused = true
	queue_redraw()


func close_page() -> void:
	_reading = false
	Game.player.busy = false
	get_tree().paused = false
	Sound.play(&"page")


# --- pausing ---------------------------------------------------------------------------------------


func pause() -> void:
	_halted = true
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	AudioServer.set_bus_volume_db(0, -16.0)


func go_on() -> void:
	_halted = false
	get_tree().paused = false
	if not _on_pad:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	AudioServer.set_bus_volume_db(0, 0.0)


func _input(event: InputEvent) -> void:
	if event is InputEventJoypadButton or event is InputEventJoypadMotion and absf(event.axis_value) > 0.5:
		_on_pad = true
	elif event is InputEventKey or event is InputEventMouse:
		_on_pad = false
	if event is InputEventMouseMotion:
		return
	var escape := event.is_action_pressed("release_mouse")
	var agree := escape or event.is_action_pressed("use") or event.is_action_pressed("swing") or event.is_action_pressed("jump")
	if _reading:
		if agree:
			get_viewport().set_input_as_handled()
			close_page()
	elif _halted:
		if agree:
			get_viewport().set_input_as_handled()
			go_on()
	elif escape:
		get_viewport().set_input_as_handled()
		pause()


# Looking away from the game in the middle of a fight should not be the end of anybody.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and not _reading and not _halted and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		pause()


# --- every frame ---------------------------------------------------------------------------------------


func _process(delta: float) -> void:
	var player := Game.player
	if player == null:
		return
	var wide := size.x
	var tall := size.y
	if get_tree().paused:
		delta = 0.0  # titles and notices wait too
	if absf(player.health - _last_health) > 0.05 or player.health < player.max_health * 0.6 or Game.in_danger():
		_show_body = 2.5
	_last_health = player.health
	_show_body = maxf(0.0, _show_body - delta)
	_show_weapon = maxf(0.0, _show_weapon - delta)

	_place(_prompt, ("X   " if _on_pad else "E   ") + player.reach.prompt if player.reach.prompt != "" and not _halted else "", Vector2(wide / 2.0, tall * 0.62))
	_notice_time -= delta
	_place(_notice, _notice.text, Vector2(wide / 2.0, tall - 62.0), clampf(_notice_time * 2.0, 0.0, 1.0))
	_place(_weapon, player.fighter.weapon().title.to_upper(), Vector2(24.0 + _weapon.size.x / 2.0, tall - 40.0), clampf(_show_weapon, 0.0, 1.0))

	# Titles take turns.
	if _title_time <= 0.0 and not _queue.is_empty():
		var next: Array = _queue.pop_front()
		_title.text = next[0].to_upper()
		_lines.text = next[1]
		_title.reset_size()
		_lines.reset_size()
		_title_time = 4.6 + next[1].length() * 0.02
	_title_time = maxf(0.0, _title_time - delta)
	if player.dead:
		_title_time = 0.0
	var alpha := clampf(_title_time * 1.4, 0.0, 1.0)
	_place(_title, _title.text, Vector2(wide / 2.0, tall * 0.20), alpha)
	_place(_lines, _lines.text, Vector2(wide / 2.0, tall * 0.20 + 24.0), alpha)

	_boss_shown = maxf(0.0, _boss_shown - (delta * 0.5 if _boss_share <= 0.0 else 0.0))
	_place(_boss_name, _boss if _boss_shown > 0.0 else "", Vector2(wide / 2.0, 26.0), _boss_shown)

	_page_title.visible = _reading
	_page.visible = _reading
	if _reading:
		var sheet := _sheet()
		_page.size = Vector2(sheet.size.x - 36.0, 0.0)
		_page.position = (sheet.position + Vector2(18.0, 34.0)).round()
		_page_title.reset_size()
		_page_title.position = (sheet.position + Vector2((sheet.size.x - _page_title.size.x) / 2.0, 16.0)).round()

	_list_controls(Vector2(wide / 2.0, tall * 0.16))
	_dark = move_toward(_dark, 1.0 if player.dead else 0.0, delta * (0.55 if player.dead else 0.9))
	_place(_fallen, "THERE IS ALWAYS ROOM AT HALDOR'S TABLE" if Sound.indoors else "YOU FALL", Vector2(wide / 2.0, tall * 0.48), clampf(_dark * 3.0 - 1.6, 0.0, 1.0) if player.dead else 0.0)
	_beat(player, delta)
	if painting:
		var paint: ShaderMaterial = painting.material
		paint.set_shader_parameter("dark", _dark)
		paint.set_shader_parameter("pain", maxf(player.pain, _heart * 0.55))
	queue_redraw()


func _list_controls(at: Vector2) -> void:
	_place(_paused, "PAUSED" if _halted else "", at)
	_place(_go_on_how, "START TO GO ON" if _on_pad else "CLICK TO GO ON", at + Vector2(0.0, 236.0), 1.0 if _halted else 0.0)
	_things.visible = _halted
	_keys.visible = _halted
	if not _halted:
		return
	var things := PackedStringArray()
	var keys := PackedStringArray()
	for row: Array in CONTROLS:
		var key: String = row[2 if _on_pad else 1]
		if key != "":
			things.append(row[0])
			keys.append(key)
	_things.text = "\n".join(things)
	_keys.text = "\n".join(keys)
	_things.add_theme_constant_override("line_spacing", 7)
	_keys.add_theme_constant_override("line_spacing", 7)
	_things.reset_size()
	_keys.reset_size()
	_things.position = (at + Vector2(-10.0 - _things.size.x, 44.0)).round()
	_keys.position = (at + Vector2(10.0, 44.0)).round()


# Near death the edges redden in time with a heartbeat.
func _beat(player: Player, delta: float) -> void:
	_heart = maxf(0.0, _heart - delta * 1.6)
	if player.health < player.max_health * 0.28 and not player.dead and _heart <= 0.0:
		_heart = 1.0
		Sound.play(&"heart", Vector3.INF, -6.0)


func _sheet() -> Rect2:
	var tall := clampf(56.0 + _page.get_combined_minimum_size().y, 90.0, size.y - 16.0)
	return Rect2(Vector2((size.x - 300.0) / 2.0, (size.y - tall) / 2.0).round(), Vector2(300.0, tall).round())


func _bar(at: Vector2, length: float, share: float, full: Color, empty: Color, alpha: float, from_middle := false) -> void:
	if alpha <= 0.02:
		return
	var box := Rect2((at - Vector2(length / 2.0, 0.0)).round(), Vector2(length, 5.0))
	draw_rect(box.grow(2.0), Color(INK, alpha))
	draw_rect(box.grow(1.0), Color(PAPER_EDGE, alpha), false, 1.0)
	draw_rect(box, Color(empty, alpha))
	var long := roundf(length * clampf(share, 0.0, 1.0))
	var left := box.position.x + ((length - long) / 2.0 if from_middle else 0.0)
	draw_rect(Rect2(left, box.position.y, long, 5.0), Color(full, alpha))
	draw_rect(Rect2(left, box.position.y, long, 1.0), Color(full.lightened(0.35), alpha))


func _draw() -> void:
	var player := Game.player
	if player == null:
		return
	var wide := size.x
	var tall := size.y
	var shown := clampf(_show_body, 0.0, 1.0)
	_bar(Vector2(wide / 2.0, tall - 20.0), 130.0, player.health / player.max_health, RED, RED_DARK, shown, true)
	_bar(Vector2(wide - 78.0, tall - 20.0), 100.0, player.stamina / player.max_stamina, GREEN, GREEN_DARK, maxf(shown if player.stamina < player.max_stamina - 1.0 else 0.0, 0.0))
	_draughts(Vector2(24.0, tall - 22.0), player.potions, maxf(shown, clampf(_show_weapon, 0.0, 1.0)))
	if _boss_shown > 0.0:
		_bar(Vector2(wide / 2.0, 40.0), 260.0, _boss_share, COLD, Color("06282c"), _boss_shown, true)
	if _halted:
		draw_rect(Rect2(Vector2.ZERO, size), Color(INK, 0.72))
	elif not _reading and not player.dead:
		_compass(Vector2(wide / 2.0, 12.0), player)
		var middle := (size / 2.0).round()
		draw_rect(Rect2(middle - Vector2(1, 1), Vector2(2, 2)), Color(CREAM, 0.9 if player.reach.prompt != "" else 0.35))
	if _title_time > 0.0:
		var alpha := clampf(_title_time * 1.4, 0.0, 1.0)
		var half := maxf(70.0, _title.size.x + 14.0)
		for s: float in [-1.0, 1.0]:
			draw_rect(Rect2((Vector2(wide / 2.0 + s * half - (0.0 if s > 0.0 else 40.0), tall * 0.20 + 9.0)).round(), Vector2(40, 1)), Color(GOLD, alpha))
	if _reading:
		var sheet := _sheet()
		draw_rect(sheet.grow(3.0), INK)
		draw_rect(sheet, PAPER)
		draw_rect(sheet.grow(-3.0), PAPER_EDGE, false, 1.0)
		for corner: Vector2 in [sheet.position, sheet.position + Vector2(sheet.size.x - 5.0, 0), sheet.position + Vector2(0, sheet.size.y - 5.0), sheet.end - Vector2(5, 5)]:
			draw_rect(Rect2(corner, Vector2(5, 5)), PAPER_EDGE)


func _draughts(at: Vector2, count: int, alpha: float) -> void:
	for i in mini(count, 8):
		var p := at + Vector2(i * 9.0, 0.0)
		draw_rect(Rect2(p + Vector2(2, -3), Vector2(2, 3)), Color(CREAM, alpha))
		draw_rect(Rect2(p, Vector2(6, 6)), Color(INK, alpha))
		draw_rect(Rect2(p + Vector2(1, 1), Vector2(4, 4)), Color(RED, alpha))
		draw_rect(Rect2(p + Vector2(1, 1), Vector2(1, 2)), Color("ff9c34", alpha))


func _compass(at: Vector2, player: Player) -> void:
	var half := 92.0
	draw_rect(Rect2(at + Vector2(-half - 2.0, 9.0), Vector2(half * 2.0 + 4.0, 1.0)), Color(PAPER_EDGE, 0.8))
	draw_rect(Rect2(at + Vector2(-0.5, 9.0), Vector2(1.0, 3.0)), Color(CREAM, 0.9))
	var heading := -rad_to_deg(player.yaw)
	for i in 24:
		var x := wrapf(i * 15.0 - heading, -180.0, 180.0) * 1.05
		if absf(x) < half and i % 6 != 0:
			draw_rect(Rect2((at + Vector2(x, 6.0)).round(), Vector2(1, 3)), Color(PAPER_EDGE, 0.9 * (1.0 - absf(x) / half)))
	for letter: String in POINTS:
		var x := wrapf(POINTS[letter] - heading, -180.0, 180.0) * 1.05
		if absf(x) < half:
			draw_string(font, (at + Vector2(x - 2.0, 8.0)).round(), letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(CREAM, 1.15 - absf(x) / half))
	if Sound.indoors:
		return
	for name: String in landmarks:
		var spot: Vector2 = landmarks[name]
		var gap := spot - Vector2(player.global_position.x, player.global_position.z)
		var x := wrapf(rad_to_deg(atan2(gap.x, -gap.y)) - heading, -180.0, 180.0) * 1.05
		if absf(x) < half and gap.length() > 30.0:
			_crown((at + Vector2(x - 3.0, 12.0)).round(), Color(COLD if name == "tomb" else GOLD, 1.1 - absf(x) / half))


func _crown(at: Vector2, colour: Color) -> void:
	draw_rect(Rect2(at + Vector2(0, 3), Vector2(7, 2)), colour)
	for x: float in [0.0, 3.0, 6.0]:
		draw_rect(Rect2(at + Vector2(x, 0), Vector2(1, 3)), colour)
	draw_rect(Rect2(at + Vector2(1, 2), Vector2(5, 1)), colour)
