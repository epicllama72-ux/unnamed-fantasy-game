@tool
extends ColorRect
## Feeds the palette image to the pixel-painting shader. Swap `palette` to restyle the game.

@export var palette: Texture2D:
	set(value):
		palette = value
		_send_palette()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_send_palette()


func _send_palette() -> void:
	var shader := material as ShaderMaterial
	if shader == null or palette == null:
		return
	var image := palette.get_image()
	if image.is_compressed():
		image.decompress()
	var rgb := PackedVector3Array()
	var lab := PackedVector3Array()
	for x in mini(image.get_width(), 96):
		var c := image.get_pixel(x, 0)
		rgb.append(Vector3(c.r, c.g, c.b))
		lab.append(_to_oklab(c.srgb_to_linear()))
	shader.set_shader_parameter("palette_size", rgb.size())
	rgb.resize(96)
	lab.resize(96)
	shader.set_shader_parameter("palette_rgb", rgb)
	shader.set_shader_parameter("palette_lab", lab)


func _to_oklab(c: Color) -> Vector3:
	var l := pow(0.4122214708 * c.r + 0.5363325363 * c.g + 0.0514459929 * c.b, 1.0 / 3.0)
	var m := pow(0.2119034982 * c.r + 0.6806995451 * c.g + 0.1073969566 * c.b, 1.0 / 3.0)
	var s := pow(0.0883024619 * c.r + 0.2817188376 * c.g + 0.6299787005 * c.b, 1.0 / 3.0)
	return Vector3(
			0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
			1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
			0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)
