class_name Skeleton
extends Monster
## One of Haldor's household, up and about. The same bones serve for everyone from a guest with a
## carving knife to the captain of the guard: `kind` says who they were.

const KINDS := {
	"guest": {
		"health": 38.0, "walk": 1.9, "run": 4.3, "poise": 7.0, "nerve": 1.2, "size": 1.0,
		"dress": [["RagsRed"], ["RagsBlue", "Finery"], ["RagsOchre"], ["RagsPlain"], ["RagsRed", "Finery"], ["RagsBlue"]],
		"arms": [["Knife"], ["Candlestick"], ["Knife"]],
		"attacks": [
			{"clip": &"quick", "from": 0.38, "to": 0.50, "far": 1.75, "damage": 9.0, "rest": 0.8, "lunge": 3.2, "weight": 2.0},
			{"clip": &"chop", "from": 0.74, "to": 0.90, "far": 1.8, "damage": 14.0, "rest": 1.1, "lunge": 3.0}],
	},
	"guard": {
		"health": 60.0, "walk": 1.8, "run": 3.9, "poise": 18.0, "nerve": 2.0, "size": 1.04, "shield": true,
		"dress": [["Tabard", "Helmet"]], "arms": [["Sword", "Shield"]],
		"attacks": [
			{"clip": &"slash", "from": 0.60, "to": 0.80, "far": 2.0, "damage": 14.0, "rest": 0.9, "lunge": 3.4, "weight": 2.0},
			{"clip": &"chop", "from": 0.74, "to": 0.92, "far": 2.1, "damage": 20.0, "rest": 1.3, "lunge": 3.2, "heavy": true}],
	},
	"archer": {
		"health": 28.0, "walk": 1.7, "run": 3.3, "poise": 6.0, "size": 1.0, "off": 9.0, "sight": 34.0,
		"dress": [["RagsBlue"], ["RagsPlain", "Helmet"]], "arms": [["Bow"]],
		"attacks": [
			{"clip": &"aim", "from": 0.94, "to": 0.95, "near": 3.0, "far": 32.0, "damage": 10.0, "rest": 1.0, "turn": 9.0, "thrown": true, "free": true},
			{"clip": &"quick", "from": 0.38, "to": 0.50, "far": 1.6, "damage": 6.0, "rest": 1.4}],
	},
	"cook": {
		"health": 150.0, "walk": 2.1, "run": 4.2, "poise": 30.0, "nerve": 3.0, "size": 1.22,
		"dress": [["Apron"]], "arms": [["Cleaver"]],
		"attacks": [
			{"clip": &"quick", "from": 0.38, "to": 0.50, "far": 2.0, "damage": 12.0, "rest": 0.5, "lunge": 3.0, "weight": 2.0},
			{"clip": &"slash", "from": 0.60, "to": 0.80, "far": 2.1, "damage": 15.0, "rest": 0.9, "lunge": 2.6},
			{"clip": &"chop", "from": 0.74, "to": 0.94, "far": 2.3, "damage": 24.0, "rest": 1.8, "lunge": 3.4, "heavy": true}],
	},
	"captain": {
		"health": 210.0, "walk": 2.1, "run": 4.3, "poise": 42.0, "nerve": 3.5, "size": 1.20, "chill": 1.8,
		"dress": [["HornedHelmet", "Mail", "Tabard", "Cape"]], "arms": [["Axe"]],
		"attacks": [
			{"clip": &"slash", "from": 0.60, "to": 0.80, "far": 2.5, "damage": 17.0, "rest": 0.6, "lunge": 3.0, "weight": 2.0},
			{"clip": &"quick", "from": 0.38, "to": 0.50, "far": 2.3, "damage": 13.0, "rest": 0.7, "lunge": 2.4},
			{"clip": &"chop", "from": 0.74, "to": 0.94, "far": 3.6, "damage": 27.0, "rest": 1.6, "lunge": 6.0, "heavy": true}],
	},
}

@export_enum("guest", "guard", "archer", "cook", "captain") var kind := "guest"
## -1 picks clothes at random.
@export var dress := -1

var _chill := 0.0
var _shield := false
var _raised := 0.0

@onready var skeleton: Skeleton3D = find_children("*", "Skeleton3D", true, false)[0]


func _set_up() -> void:
	var data: Dictionary = KINDS[kind]
	max_health = data.health
	walk_speed = data.walk
	run_speed = data.run
	poise = data.poise
	nerve = data.get("nerve", nerve)
	sight = data.get("sight", 16.0)
	stand_off = data.get("off", 1.7)
	_shield = data.get("shield", false)
	_chill = data.get("chill", 0.0)
	scale = Vector3.ONE * data.size
	girth = 0.32 * data.size
	height = 1.75 * data.size
	attacks.assign(data.attacks)
	var outfits: Array = data.dress
	var arms: Array = data.arms
	var worn: Array = ["Body"] + outfits[dress if dress >= 0 else randi() % outfits.size()] + arms[randi() % arms.size()]
	for part in _parts:
		part.visible = part.name in worn
	if _shield:
		clip_walk = &"guard_walk"
		clip_idle = &"guard"


func _show_awake(awake: bool) -> void:
	for part in _parts:
		if part.name == &"Eyes":
			part.visible = awake


func _choose_attack(far: float) -> Dictionary:
	var pick := super(far)
	if kind == "archer" and pick.get("thrown", false) and _unseen > 0.0:
		return {}
	return pick


func _release(what: Dictionary) -> void:
	if not what.get("thrown", false):
		super(what)
		return
	play(&"loose", 0.02)
	var from := global_position + Vector3.UP * height * 0.80 - global_basis.z.normalized() * 0.6
	# Leads a moving target a little, never perfectly.
	var goal := Game.player.eyes() - Vector3.UP * 0.35 + Game.player.velocity * from.distance_to(Game.player.global_position) / 30.0 * randf_range(0.2, 0.9)
	Arrow.loose(self, from, (goal - from).normalized(), what.damage)
	Sound.play(&"bow", from)


func _after_landing() -> void:
	if _chill > 0.0:
		Game.player.hampered = _chill
		Sound.play(&"freeze", Game.player.eyes(), -10.0)


## A raised shield stops light blows from in front.
func take_hit(hit: Hit) -> void:
	if _shield and _frozen <= 0.0 and hit.from and (state == CHASING or state == IDLE):
		var toward := hit.from.global_position - global_position
		toward.y = 0.0
		if (-global_basis.z).angle_to(toward) < deg_to_rad(70.0):
			if not hit.heavy:
				health -= hit.damage * 0.12
				_knock(hit.push, 0.4)
				Sparks.burst(get_tree(), hit.point, false, null)
				Sound.play(&"block", hit.point)
				play(&"block_hit", 0.03)
				_reel(&"block_hit", 0.30)
				_rest = minf(_rest, 0.25)
				if health <= 0.0:
					_fall(hit)
				return
			Sound.play(&"guard_break", hit.point)
	super(hit)


func _collapse(hit: Hit) -> void:
	LooseBones.scatter(self, hit)
	queue_free()
