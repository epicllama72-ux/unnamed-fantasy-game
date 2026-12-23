extends Node
## Plays the sounds in assets/sounds by name. "hit_blade" picks one of hit_blade_1, hit_blade_2
## and so on. Also keeps the air of each place going underneath, and the music when it is called for.
## M turns it all off and on.

const FOLDER := "res://assets/sounds/"
const VOICES := 28
## How much louder or softer than recorded, in decibels.
const LEVELS := {
	&"step_stone": -4.0, &"step_grass": -6.0, &"whoosh": -5.0, &"blade": -4.0, &"bones_alert": -2.0, &"bones_wake": -1.0,
	&"found": -8.0, &"found_weapon": -5.0, &"discovery": -3.0, &"peace": -3.0, &"page": -8.0, &"bell": 3.0, &"heart": -4.0, &"slam": 2.0,
}
## The loop under each part of the tomb. Outside is the valley.
const AIRS := {"": &"loop_valley", "Court": &"loop_royal", "Gifts": &"loop_royal", "ThroneHall": &"loop_royal", "BellShaft": &"loop_tomb"}
const AIR_LEVELS := {&"loop_valley": -15.0, &"loop_tomb": -9.0, &"loop_royal": -10.0}
## This many hunters at once bring in the drums.
const A_CROWD := 3

var indoors := false:
	set(value):
		indoors = value
		if _echo:
			_echo.wet = 0.26 if value else 0.03

var _takes := {}
var _voices: Array[AudioStreamPlayer3D] = []
var _flat: Array[AudioStreamPlayer] = []
var _next := 0
var _next_flat := 0
var _last := {}
var _loops := {}
var _air := &"loop_valley"
var _boss := false
var _calm := 0.0
var _echo: AudioEffectReverb


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().auto_accept_quit = false
	for file in ResourceLoader.list_directory(FOLDER):
		if not file.ends_with(".wav"):
			continue
		var name := file.get_basename()
		var stem := name.get_slice("_" + name.get_slice("_", name.get_slice_count("_") - 1), 0) if name[-1].is_valid_int() else name
		_takes.get_or_add(StringName(stem), []).append(load(FOLDER + file))
	# A dozen things can land at once in a fight, and together they would crackle.
	var ceiling := AudioEffectHardLimiter.new()
	ceiling.ceiling_db = -0.6
	AudioServer.add_bus_effect(0, ceiling)
	AudioServer.add_bus()
	AudioServer.set_bus_name(1, "World")
	_echo = AudioEffectReverb.new()
	_echo.room_size = 0.72
	_echo.damping = 0.55
	_echo.spread = 0.8
	_echo.wet = 0.03
	_echo.hipass = 0.15
	AudioServer.add_bus_effect(1, _echo)
	for i in VOICES:
		var voice := AudioStreamPlayer3D.new()
		voice.bus = "World"
		voice.unit_size = 7.0
		voice.max_distance = 60.0
		voice.attenuation_filter_db = -14.0
		add_child(voice)
		_voices.append(voice)
	for i in 8:
		var voice := AudioStreamPlayer.new()
		add_child(voice)
		_flat.append(voice)
	Game.boss_changed.connect(func(title: String, _share: float) -> void: _boss = title != "")


func _exit_tree() -> void:
	hush()


# Closing the window waits a moment for the last sounds to be let go, or Godot complains about them.
func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		hush()
		await get_tree().create_timer(0.12, true, false, true).timeout
		get_tree().quit()


## Stops everything at once, the crackle of the fires included.
func hush() -> void:
	set_process(false)
	for voice in _voices + _flat + _loops.values():
		voice.stop()
		voice.stream = null
	for other: AudioStreamPlayer3D in get_tree().root.find_children("*", "AudioStreamPlayer3D", true, false):
		other.stop()


## Plays a sound at a place in the world, or simply at the player's ear if none is given.
func play(name: StringName, at := Vector3.INF, louder := 0.0) -> void:
	if not _takes.has(name):
		push_warning("no sound called %s" % name)
		return
	var now := Time.get_ticks_msec()
	if now - _last.get(name, -1000) < 45:
		return
	_last[name] = now
	var takes: Array = _takes[name]
	var stream: AudioStream = takes[randi() % takes.size()]
	var level: float = louder + LEVELS.get(name, 0.0)
	if at == Vector3.INF:
		var ear := _flat[_next_flat]
		_next_flat = (_next_flat + 1) % _flat.size()
		ear.stream = stream
		ear.volume_db = level
		ear.play()
		return
	var voice := _voices[_next]
	_next = (_next + 1) % VOICES
	voice.stream = stream
	voice.volume_db = level
	voice.pitch_scale = randf_range(0.94, 1.06) if takes.size() > 1 else 1.0
	voice.global_position = at
	voice.play()


## Told which room the player is in, to change the air.
func surroundings(room: String) -> void:
	_air = AIRS.get(room, &"loop_tomb")


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("mute"):
		AudioServer.set_bus_mute(0, not AudioServer.is_bus_mute(0))
		Game.noticed.emit("SOUND OFF" if AudioServer.is_bus_mute(0) else "SOUND ON")


func _process(delta: float) -> void:
	for each: StringName in AIR_LEVELS:
		_loop(each, AIR_LEVELS[each] if each == _air else -80.0, delta * 22.0)
	# Drums linger a little, so a lull in the fight does not chop them off.
	_calm = 4.0 if Game.hunters >= A_CROWD else _calm - delta
	_loop(&"loop_king", -7.0 if _boss else -80.0, delta * 30.0)
	_loop(&"loop_battle", -9.0 if _calm > 0.0 and not _boss else -80.0, delta * 30.0)


func _loop(name: StringName, goal: float, step: float) -> void:
	if not _takes.has(name):
		return
	var player: AudioStreamPlayer = _loops.get(name)
	if player == null:
		if goal <= -80.0:
			return
		player = AudioStreamPlayer.new()
		player.stream = endless(name)
		player.volume_db = -50.0
		add_child(player)
		_loops[name] = player
	if goal > -80.0 and not player.playing:
		player.volume_db = -40.0
		player.play()
	player.volume_db = move_toward(player.volume_db, maxf(goal, -60.0), step)
	if goal <= -80.0 and player.volume_db <= -59.0:
		player.stop()


## The named sound, set to go round and round.
func endless(name: StringName) -> AudioStream:
	var stream: AudioStreamWAV = _takes[name][0].duplicate()
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stream.loop_begin = 0
	stream.loop_end = int(stream.get_length() * stream.mix_rate)
	return stream
